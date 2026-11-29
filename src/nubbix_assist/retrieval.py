"""BM25, búsqueda vectorial y fusión RRF sobre un índice ya persistido."""

import math
import re
import unicodedata
from dataclasses import dataclass
from time import perf_counter

from rank_bm25 import BM25Okapi

from ingest.chunking import ChunkingConfig
from ingest.corpus import PROJECT_ROOT, load_corpus, stable_hash
from src.nubbix_assist.embeddings import OpenAIEmbedder
from src.nubbix_assist.vector_store import persistent_client


def lexical_tokens(text: str) -> list[str]:
    """Aplica la misma normalización a documentos y consultas para BM25."""
    normalized = unicodedata.normalize("NFKD", text.casefold())
    normalized = "".join(c for c in normalized if not unicodedata.combining(c))
    return re.findall(r"[^\W_]+", normalized, flags=re.UNICODE)


@dataclass(frozen=True)
class RetrievalConfig:
    """Parámetros compartidos por consulta y comparación de estrategias."""
    top_k: int = 5
    candidates: int = 10
    rrf_constant: int = 60

    def __post_init__(self):
        if self.top_k <= 0 or self.candidates < self.top_k or self.rrf_constant <= 0:
            raise ValueError("Se requiere candidates >= top_k > 0 y rrf_constant > 0")


def reciprocal_rank_fusion(rankings: list[list[str]], constant: int = 60) -> list[dict]:
    """Suma aportes por posición (desde 1); desempata por ID, no por score léxico."""
    if constant <= 0:
        raise ValueError("La constante RRF debe ser positiva")
    scores = {}
    for ranking in rankings:
        if len(ranking) != len(set(ranking)):
            raise ValueError("Un ranking no puede contener IDs duplicados")
        for position, cid in enumerate(ranking, 1):
            scores[cid] = scores.get(cid, 0.0) + 1 / (constant + position)
    return [dict(chunk_id=cid, score=score) for cid, score in
            sorted(scores.items(), key=lambda item: (-item[1], item[0]))]


class HybridRetriever:
    """Abre una colección existente; nunca indexa ni genera vectores del corpus."""

    def __init__(self, settings, strategy: str, strategy_id: str | None = None,
                 config: RetrievalConfig | None = None, embedder_factory=None):
        self.config = config or RetrievalConfig()
        self.settings = settings
        self.embedder_factory = embedder_factory or (lambda: OpenAIEmbedder(settings))
        # El buscador cierra su cliente propio; la caché inyectada pertenece al runner.
        self._owns_embedder = embedder_factory is None
        self._embedder = None
        if strategy not in {"sections", "fixed_tokens"}:
            raise ValueError("Estrategia inválida")
        default = ChunkingConfig(strategy, 200 if strategy == "sections" else 120,
                                 0 if strategy == "sections" else 24)
        self.strategy_id = strategy_id or default.strategy_id
        if not settings.chroma_path.exists():
            raise ValueError("Falta el índice local. Ejecutar ingest.ingest --index primero")
        documents, fingerprint = load_corpus(PROJECT_ROOT / "data/corpus")
        sources = {d.source: d for d in documents}
        self.client = persistent_client(settings.chroma_path)
        try:
            matches = []
            for item in self.client.list_collections():
                c = self.client.get_collection(item.name, embedding_function=None)
                metadata = c.metadata or {}
                if all(metadata.get(k) == v for k, v in dict(
                        strategy_id=self.strategy_id, corpus_fingerprint=fingerprint,
                        embedding_provider=settings.embedding_provider,
                        embedding_model=settings.embedding_model, distance="cosine",
                        schema_version=1).items()):
                    matches.append(c)
            if len(matches) != 1:
                raise ValueError("Se necesita una única colección compatible con corpus, modelo "
                                 "y estrategia. Revisar ingest.status e indexar si falta.")
            self.collection = matches[0]
            if not self.collection.name.startswith(f"nubbix_{strategy}_"):
                raise ValueError("La colección no corresponde a la estrategia pedida")
            stored = self.collection.get(include=["documents", "metadatas"])
            self.chunks = {}
            for cid, text, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"]):
                source = sources.get(metadata.get("source"))
                if (source is None or metadata.get("source_sha256") != source.source_sha256
                        or metadata.get("strategy_id") != self.strategy_id
                        or metadata.get("corpus_fingerprint") != fingerprint
                        or source.text[metadata["start_char"]:metadata["end_char"]] != text):
                    raise ValueError("El índice contiene chunks incompatibles con el corpus actual")
                self.chunks[cid] = dict(chunk_id=cid, content=text, **metadata)
            if not self.chunks:
                raise ValueError("La colección está vacía; completar la ingesta")
            ordered = sorted(self.chunks.values(), key=lambda c: (c["source"], c["start_char"]))
            if stable_hash(ordered) != self.collection.metadata.get("chunks_fingerprint"):
                raise ValueError("El índice está incompleto o fue modificado; revisar la ingesta")
            # Mismo orden de IDs en cada apertura, incluidos los desempates BM25.
            self.ids = sorted(self.chunks)
            self.tokenized = [lexical_tokens(self.chunks[cid]["content"]) for cid in self.ids]
            self.bm25 = BM25Okapi(self.tokenized, k1=1.5, b=0.75, epsilon=0.25)
        except Exception:
            self.client.close()
            raise

    def close(self):
        """Libera Chroma y el cliente de embeddings creado por este buscador."""
        try:
            if self._embedder is not None:
                self._embedder.client.close()
                self._embedder = None
        finally:
            self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def search(self, question: str, mode: str = "hybrid", result_limit: int | None = None,
               measure: bool = False) -> dict:
        """Recupera chunks del índice existente; no modifica documentos ni vectores."""
        # Instrumentación opcional: no agrega campos al resultado normal ni al JSON público.
        started = perf_counter() if measure else 0
        timings = {}
        # EXTRA CREDIT: permite recuperar un pool mayor para re-ranking opcional.
        limit = self.config.top_k if result_limit is None else result_limit
        if not 0 < limit <= 2 * self.config.candidates:
            raise ValueError("result_limit debe estar entre 1 y 2 * candidates")
        if mode not in {"bm25", "vector", "hybrid"}:
            raise ValueError("Modo inválido")
        tokens = lexical_tokens(question)
        if not tokens:
            raise ValueError("La pregunta debe contener palabras o números")
        lexical = []
        if mode in {"bm25", "hybrid"}:
            stage = perf_counter() if measure else 0
            # Etapa léxica: conservar solo candidatos con algún término compartido.
            scores = self.bm25.get_scores(tokens)
            query_terms = set(tokens)
            lexical = sorted(
                [(cid, float(score)) for cid, score, terms in zip(self.ids, scores, self.tokenized)
                 if query_terms.intersection(terms) and math.isfinite(score)],
                key=lambda item: (-item[1], item[0]))[:self.config.candidates]
            if measure:
                timings["bm25_ms"] = (perf_counter() - stage) * 1000
        vector = []
        api_tokens = 0
        if mode in {"vector", "hybrid"}:
            stage = perf_counter() if measure else 0
            if self._owns_embedder:
                if self._embedder is None:
                    self._embedder = self.embedder_factory()
                embedder = self._embedder
            else:
                embedder = self.embedder_factory()
            embedded = embedder.embed([question])
            api_tokens = embedded.tokens_used
            if measure:
                timings["query_embedding_ms"] = (perf_counter() - stage) * 1000
            stage = perf_counter() if measure else 0
            found = self.collection.query(
                query_embeddings=embedded.vectors,
                n_results=min(self.config.candidates, len(self.ids)),
                include=["distances"])
            vector = sorted(zip(found["ids"][0], found["distances"][0]),
                            key=lambda item: (item[1], item[0]))
            if measure:
                timings["vector_search_ms"] = (perf_counter() - stage) * 1000
        stage = perf_counter() if measure else 0
        lexical_ranks = {cid: i for i, (cid, _) in enumerate(lexical, 1)}
        vector_ranks = {cid: i for i, (cid, _) in enumerate(vector, 1)}
        bm25_scores = dict(lexical)
        distances = dict(vector)
        if mode == "hybrid":
            # Etapa híbrida: combinar posiciones; no sumar BM25 y coseno directamente.
            ranked = reciprocal_rank_fusion([list(lexical_ranks), list(vector_ranks)],
                                            self.config.rrf_constant)
            score_type = "rrf"
        elif mode == "bm25":
            ranked = [dict(chunk_id=cid, score=score) for cid, score in lexical]
            score_type = "bm25"
        else:
            ranked = [dict(chunk_id=cid, score=1 - float(distance)) for cid, distance in vector]
            score_type = "cosine_similarity"
        results = []
        for item in ranked[:limit]:
            cid = item["chunk_id"]
            if cid not in self.chunks:
                raise ValueError("El buscador devolvió un ID ausente del índice")
            results.append(dict(
                **self.chunks[cid], score=item["score"],
                bm25_rank=lexical_ranks.get(cid), vector_rank=vector_ranks.get(cid),
                bm25_score=bm25_scores.get(cid), cosine_distance=distances.get(cid)))
        response = dict(user_question=question, mode=mode, collection=self.collection.name,
                    strategy_id=self.strategy_id, top_k=self.config.top_k,
                    candidates=self.config.candidates, rrf_constant=self.config.rrf_constant,
                    score_type=score_type, api_tokens_this_query=api_tokens,
                    results=results)
        if measure:
            timings["ranking_and_context_ms"] = (perf_counter() - stage) * 1000
            timings["retrieval_total_ms"] = (perf_counter() - started) * 1000
            response["timings_ms"] = timings
        return response

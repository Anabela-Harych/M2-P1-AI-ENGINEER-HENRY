"""Ejecuta retrieval o la evaluación completa de ambas estrategias.

Entrada: dataset revisado e índices persistentes compatibles de Chroma.
Evalúa: precision y recall por pregunta y promedios macro sobre las respondibles.
Modos: hybrid (RRF), bm25 y vector; usa el mismo top_k en ambas estrategias.
--stage retrieval: excluye preguntas sin respuesta de precision/recall.
--stage all: genera sobre 30 preguntas y mide groundedness y rechazo por separado.
Salida: retrieval_<modo>_summary.json y retrieval_<modo>_details.jsonl en evals/results/.
Consumo: bm25 es local; vector/hybrid usan embeddings de preguntas, reutilizados
en memoria entre estrategias. No vuelve a generar embeddings de documentos.
Ejemplo: python -m evals.runner --mode hybrid --top-k 5
"""

import argparse
import json
import sys
from contextlib import ExitStack
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock

from openai import APIError

from evals.retrieval_metrics import aggregate_metrics, retrieval_metrics
from ingest.corpus import PROJECT_ROOT, digest, load_corpus
from src.config import load_settings
from src.nubbix_assist.embeddings import EmbeddingBatch, OpenAIEmbedder
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


class QueryEmbeddingCache:
    """Reutiliza el vector de cada pregunta solo durante esta ejecución."""

    def __init__(self, factory):
        self.factory = factory
        self.embedder = None
        self.cache = {}
        self.api_calls = 0
        self.tokens_used = 0
        self.lock = Lock()

    def embed(self, texts):
        with self.lock:
            return self._embed_once(texts)

    def _embed_once(self, texts):
        key = tuple(texts)
        if key in self.cache:
            return EmbeddingBatch(self.cache[key], 0)
        if self.embedder is None:
            self.embedder = self.factory()
        result = self.embedder.embed(texts)
        self.cache[key] = result.vectors
        self.api_calls += 1
        self.tokens_used += result.tokens_used
        return result

    def close(self):
        if self.embedder is not None:
            self.embedder.client.close()


def load_dataset(path: Path) -> list[dict]:
    """Valida formato, revisión humana, versión del corpus y evidencias."""
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]
    if len(rows) < 25:
        raise ValueError("El golden dataset debe contener al menos 25 preguntas")
    ids = [r["question_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("Hay question_id duplicados")
    documents, fingerprint = load_corpus(PROJECT_ROOT / "data/corpus")
    sources = {d.source: d for d in documents}
    for r in rows:
        label = r["question_id"]
        if (r.get("labeling_status") != "reviewed" or
                not isinstance(r.get("answerable"), bool) or
                not r.get("question", "").strip()):
            raise ValueError(f"Pregunta no revisada o inválida: {label}")
        if r.get("corpus_fingerprint") != fingerprint:
            raise ValueError(f"Versión de corpus incompatible: {label}")
        if not r["answerable"]:
            if r.get("evidence") or r.get("expected_chunks"):
                raise ValueError(f"Caso sin respuesta tiene fuentes o chunks esperados: {label}")
            continue
        if not r.get("evidence"):
            raise ValueError(f"Falta evidencia: {label}")
        for evidence in r["evidence"]:
            doc = sources.get(evidence["source"])
            start, end = evidence["start_char"], evidence["end_char"]
            if (doc is None or evidence["source_sha256"] != doc.source_sha256
                    or not isinstance(start, int) or not isinstance(end, int)
                    or not 0 <= start < end <= len(doc.text)
                    or doc.text[start:end] != evidence["excerpt"]):
                raise ValueError(f"Evidencia desactualizada o inválida: {label}")
    if not any(r["answerable"] for r in rows):
        raise ValueError("No hay preguntas respondibles")
    return rows


def validate_expected_chunks(rows, retriever):
    """Comprueba que los IDs esperados estén revisados y existan en el índice."""
    sid = retriever.strategy_id
    for r in rows:
        if not r["answerable"]:
            continue
        expected = r.get("expected_chunks", {}).get(sid, [])
        if (sid not in r.get("reviewed_strategies", []) or not expected
                or len(expected) != len(set(expected))):
            raise ValueError(f"Falta etiquetado revisado de {r['question_id']} para {sid}")
        if any(cid not in retriever.chunks for cid in expected):
            raise ValueError(f"Chunks esperados ausentes del índice: {r['question_id']}")


def run_retrieval(rows, retrievers, mode="hybrid", progress=None):
    """Evalúa las mismas preguntas y conserva rankings, aciertos y omisiones."""
    # Validar todas las estrategias antes de cualquier solicitud al proveedor.
    for retriever in retrievers.values():
        validate_expected_chunks(rows, retriever)
    answerable = [r for r in rows if r["answerable"]]
    details = []
    summaries = {}
    for strategy, retriever in retrievers.items():
        results = []
        for i, r in enumerate(answerable, 1):
            search = retriever.search(r["question"], mode)
            retrieved = [c["chunk_id"] for c in search["results"]]
            if len(retrieved) > retriever.config.top_k or any(cid not in retriever.chunks for cid in retrieved):
                raise ValueError("El buscador devolvió un ranking inválido")
            expected = r["expected_chunks"][retriever.strategy_id]
            metrics = retrieval_metrics(retrieved, expected)
            row = dict(question_id=r["question_id"], question=r["question"],
                       kind=r["kind"], strategy=strategy, strategy_id=retriever.strategy_id,
                       expected_ids=expected, retrieved_ids=retrieved,
                       ranking=[dict(chunk_id=c["chunk_id"], source=c["source"],
                                     score=c["score"], bm25_rank=c["bm25_rank"],
                                     vector_rank=c["vector_rank"]) for c in search["results"]],
                       api_tokens_this_query=search["api_tokens_this_query"], **metrics)
            results.append(row)
            details.append(row)
            if progress:
                progress(strategy, i, len(answerable), r["question_id"])
        summaries[strategy] = dict(
            **aggregate_metrics(results), collection=retriever.collection.name,
            strategy_id=retriever.strategy_id, indexed_chunks=len(retriever.chunks),
            by_kind={kind: aggregate_metrics([r for r in results if r["kind"] == kind])
                     for kind in sorted({r["kind"] for r in results})})
    return summaries, details


def run_full_evaluation(args, config, rows, settings, cache, retrievers, stack):
    """Conecta generador y juez, ejecuta los casos y guarda evidencia y consumo."""
    from evals.generation_evaluation import evaluate_all
    from evals.groundedness import GroundednessJudge
    from src.nubbix_assist.llm.openai import OpenAIGenerator

    generator = stack.enter_context(OpenAIGenerator(settings))
    judge = stack.enter_context(GroundednessJudge(settings))
    identity = dict(dataset_sha256=digest(args.dataset.read_bytes()),
                    corpus_fingerprint=rows[0]["corpus_fingerprint"], config=asdict(config),
                    mode=args.mode, embedding_model=settings.embedding_model,
                    generator_model=generator.model, generator_prompt_sha256=generator.prompt_hash,
                    judge_model=judge.model, judge_prompt_sha256=judge.prompt_hash,
                    collections={s: r.collection.name for s, r in retrievers.items()},
                    evaluation_version=1)
    for retriever in retrievers.values():
        validate_expected_chunks(rows, retriever)
    summaries, details = evaluate_all(
        rows, retrievers, generator, judge,
        args.output_dir / "full_hybrid_checkpoint.jsonl", identity,
        workers=args.workers, resume=args.resume,
        progress=lambda i, n, key: print(f"Completa: {i}/{n} ({key[0]} {key[1]})",
                                        file=sys.stderr, flush=True))
    usage = {}
    for name in ("generation", "groundedness"):
        called = [r[name] for r in details if r[name]["called_api"]]
        usage[name] = dict(successful_calls=len(called), **{
            token: sum(r["usage"].get(token) or 0 for r in called)
            for token in ("input_tokens", "output_tokens", "total_tokens")})
    report = dict(stage="full_pipeline", completed=True,
                  created_at_utc=datetime.now(timezone.utc).isoformat(), **identity,
                  questions_in_dataset=len(rows), strategy_runs=len(details),
                  retrieval_evaluated_answerable=sum(r["answerable"] for r in rows),
                  generation_evaluated=True, strategies=summaries,
                  definitions=dict(groundedness="supported_claims / generated_claims; null for no claims",
                                   rejection_accuracy="correct_rejections / out_of_scope_questions",
                                   answerability_accuracy="predicted_answerable matches golden answerable"),
                  shared_generator_judge_model=generator.model == judge.model,
                  successful_call_usage_including_resumed_cases=usage,
                  query_embeddings_current_process=dict(calls=cache.api_calls, tokens=cache.tokens_used),
                  limitations=["LLM judge, not a human ground truth",
                               "Groundedness does not measure completeness or answer correctness",
                               "Refusals are excluded from groundedness and reported separately"])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / "full_hybrid_summary.json").write_text(
        json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    (args.output_dir / "full_hybrid_details.jsonl").write_text("".join(
        json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in details), encoding="utf-8")
    for strategy, summary in summaries.items():
        retrieval, generation = summary["retrieval"], summary["generation"]
        print(f"{strategy}: precision={retrieval['macro_precision']:.4f}, "
              f"recall={retrieval['macro_recall']:.4f}, "
              f"groundedness={generation['macro_groundedness']}, "
              f"rechazo={generation['correct_rejections']}/{generation['out_of_scope_questions']}, "
              f"falsos_rechazos={generation['false_rejections']}")
    print(f"Evaluación completa guardada en {args.output_dir}")


def main():
    """Selecciona la etapa solicitada: retrieval local/híbrido o evaluación completa."""
    # La consigna pide un runner por comando, separado de unittest.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=PROJECT_ROOT / "evals/dataset.jsonl")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "evals/results")
    parser.add_argument("--mode", choices=["hybrid", "bm25", "vector"], default="hybrid")
    parser.add_argument("--stage", choices=["retrieval", "all"], default="retrieval")
    parser.add_argument("--workers", type=int, default=2, help="Concurrencia de evaluación completa, entre 1 y 4")
    parser.add_argument("--resume", action="store_true", help="Reanudar evaluación completa compatible")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--rrf-constant", type=int, default=60)
    args = parser.parse_args()
    if (args.stage == "all" and args.mode != "hybrid") or (args.resume and args.stage != "all"):
        parser.error("La etapa all requiere modo hybrid; --resume solo se usa con all")
    try:
        config = RetrievalConfig(args.top_k, args.candidates, args.rrf_constant)
        rows = load_dataset(args.dataset)
        settings = load_settings()
        cache = QueryEmbeddingCache(lambda: OpenAIEmbedder(settings))
        with ExitStack() as stack:
            stack.callback(cache.close)
            retrievers = {strategy: stack.enter_context(HybridRetriever(
                settings, strategy, config=config, embedder_factory=lambda: cache))
                for strategy in ("sections", "fixed_tokens")}
            if args.stage == "all":
                run_full_evaluation(args, config, rows, settings, cache, retrievers, stack)
                return
            summaries, details = run_retrieval(
                rows, retrievers, args.mode,
                progress=lambda strategy, i, n, qid:
                    print(f"{strategy}: {i}/{n} ({qid})", file=sys.stderr, flush=True))
        report = dict(
            stage="retrieval_only", created_at_utc=datetime.now(timezone.utc).isoformat(),
            dataset_sha256=digest(args.dataset.read_bytes()),
            corpus_fingerprint=rows[0]["corpus_fingerprint"], mode=args.mode,
            config=asdict(config), embedding_model=settings.embedding_model,
            embedding_provider=settings.embedding_provider,
            questions_in_dataset=len(rows), evaluated_answerable=sum(r["answerable"] for r in rows),
            skipped_out_of_scope=[r["question_id"] for r in rows if not r["answerable"]],
            aggregation="macro_average_per_question",
            precision_definition="correct_unique_ids / retrieved_unique_ids; 0 for empty ranking",
            recall_definition="correct_unique_ids / expected_unique_ids",
            generation_evaluated=False, groundedness=None, rejection_accuracy=None,
            query_embedding_cache="in_memory_per_run_same_model", api_calls=cache.api_calls,
            api_tokens=cache.tokens_used, strategies=summaries)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        summary_path = args.output_dir / f"retrieval_{args.mode}_summary.json"
        details_path = args.output_dir / f"retrieval_{args.mode}_details.jsonl"
        summary_path.write_text(
            json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        details_path.write_text("".join(
            json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n" for row in details),
            encoding="utf-8")
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"Evaluación cancelada: {error}\n")
    except APIError as error:
        parser.exit(1, f"OpenAI: {type(error).__name__} "
                    f"(estado {getattr(error, 'status_code', None)}). No se completó la evaluación.\n")
    print(f"Retrieval {args.mode}, top_k={config.top_k}; promedio sobre preguntas respondibles")
    for strategy, result in summaries.items():
        print(f"{strategy}: precision={result['macro_precision']:.4f}, "
              f"recall={result['macro_recall']:.4f}, preguntas={result['questions']}")
    print(f"API: {cache.api_calls} llamadas de embeddings, {cache.tokens_used} tokens")
    print(f"Resultados: {summary_path} y {details_path}")
    print("Esta ejecución mide solo retrieval; para groundedness y rechazo usar --stage all.")


if __name__ == "__main__":
    main()

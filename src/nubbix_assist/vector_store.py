"""Índices persistentes, separados por corpus, estrategia y modelo."""

import chromadb
from time import perf_counter
from chromadb.config import Settings as ChromaSettings

from ingest.corpus import stable_hash


def persistent_client(path):
    """Abre la base local sin telemetría; el llamador debe cerrar el cliente."""
    return chromadb.PersistentClient(
        path=str(path), settings=ChromaSettings(anonymized_telemetry=False))


def index_chunks(chunks: list[dict], settings, embedder_factory, batch_size=64, measure=False) -> dict:
    """Identifica una colección compatible y agrega únicamente registros faltantes."""
    started = perf_counter() if measure else 0
    if not chunks:
        raise ValueError("No hay chunks para indexar")
    if batch_size <= 0:
        raise ValueError("batch_size debe ser positivo")
    first = chunks[0]
    ids = [c["chunk_id"] for c in chunks]
    if len(ids) != len(set(ids)):
        raise ValueError("IDs de chunks duplicados")
    for c in chunks:
        if any(c[key] != first[key] for key in
               ("strategy_id", "strategy", "corpus_fingerprint")):
            raise ValueError("No se pueden mezclar corpus o estrategias en una colección")
    identity = dict(strategy_id=first["strategy_id"],
                    corpus_fingerprint=first["corpus_fingerprint"],
                    embedding_provider=settings.embedding_provider,
                    embedding_model=settings.embedding_model,
                    distance="cosine", schema_version=1,
                    chunks_fingerprint=stable_hash(chunks))
    name = f"nubbix_{first['strategy']}_{stable_hash(identity)[:32]}"
    with persistent_client(settings.chroma_path) as client:
        report = _index_collection(client, name, identity, chunks, settings,
                                  embedder_factory, batch_size, measure)
    if measure:
        timings = report["timings_ms"]
        timings["index_total_ms"] = (perf_counter() - started) * 1000
        timings["index_other_ms"] = timings["index_total_ms"] - timings["document_embedding_ms"] - timings["persist_ms"]
    return report


def _index_collection(client, name, identity, chunks, settings,
                      embedder_factory, batch_size, measure=False):
    """Valida antes de reutilizar: un registro alterado no se acepta por tener el ID."""
    collection = client.get_or_create_collection(
        name=name, embedding_function=None, metadata=identity,
        configuration={"hnsw": {"space": "cosine"}})
    if collection.metadata != identity:
        raise ValueError("Metadatos de colección incompatibles")
    # Validar lo persistido antes de reutilizarlo, sin llamar a OpenAI.
    stored = collection.get(include=["documents", "metadatas"])
    by_id = {c["chunk_id"]: c for c in chunks}
    for cid, content, metadata in zip(stored["ids"], stored["documents"], stored["metadatas"]):
        if cid not in by_id:
            raise ValueError("La colección contiene IDs inesperados")
        expected = {k: v for k, v in by_id[cid].items() if k not in {"chunk_id", "content"}}
        if content != by_id[cid]["content"] or metadata != expected:
            raise ValueError("Contenido persistido incompatible; no se reutiliza")
    existing = set(stored["ids"])
    missing = [c for c in chunks if c["chunk_id"] not in existing]
    tokens_used = 0
    embedding_ms = persist_ms = 0
    embedder = embedder_factory() if missing else None
    try:
        for start in range(0, len(missing), batch_size):
            batch = missing[start:start + batch_size]
            stage = perf_counter() if measure else 0
            result = embedder.embed([c["content"] for c in batch])
            if measure:
                embedding_ms += (perf_counter() - stage) * 1000
            stage = perf_counter() if measure else 0
            collection.add(
                ids=[c["chunk_id"] for c in batch],
                documents=[c["content"] for c in batch],
                metadatas=[{k: v for k, v in c.items() if k not in {"chunk_id", "content"}}
                           for c in batch],
                embeddings=result.vectors,
            )
            tokens_used += result.tokens_used
            if measure:
                persist_ms += (perf_counter() - stage) * 1000
    finally:
        # También cerrar la conexión HTTP si embeddings o persistencia fallan.
        if embedder is not None:
            embedder.client.close()
    if collection.count() != len(chunks):
        raise ValueError("Cantidad indexada incompleta")
    report = dict(collection=name, chroma_path=str(settings.chroma_path),
                embedding_provider=settings.embedding_provider,
                embedding_model=settings.embedding_model, distance="cosine",
                indexed_chunks=collection.count(), new_embeddings=len(missing),
                reused_embeddings=len(existing), api_tokens_this_run=tokens_used)
    if measure:
        report["timings_ms"] = dict(document_embedding_ms=embedding_ms, persist_ms=persist_ms)
    return report

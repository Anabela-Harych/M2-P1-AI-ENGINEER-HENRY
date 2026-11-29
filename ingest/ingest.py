"""Ingesta reproducible: corpus, chunks y, con --index, embeddings y Chroma."""

import argparse
import json
from collections import Counter
from dataclasses import asdict
from pathlib import Path

from ingest.chunking import ChunkingConfig, chunk_document
from ingest.corpus import PROJECT_ROOT, load_corpus


def main():
    """Guarda chunks y reporte; solo --index habilita embeddings y persistencia."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strategy", required=True, choices=["sections", "fixed_tokens"])
    parser.add_argument("--max-tokens", type=int)
    parser.add_argument("--overlap-tokens", type=int)
    parser.add_argument("--encoding", default="cl100k_base")
    parser.add_argument("--index", action="store_true", help="Generar embeddings e indexar en Chroma")
    parser.add_argument("--corpus-dir", type=Path, default=PROJECT_ROOT / "data/corpus")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_ROOT / "data/chunks")
    args = parser.parse_args()
    # Los defaults identifican los mismos cortes usados al etiquetar el golden.
    fixed = args.strategy == "fixed_tokens"
    try:
        config = ChunkingConfig(
            args.strategy,
            args.max_tokens if args.max_tokens is not None else (120 if fixed else 200),
            args.overlap_tokens if args.overlap_tokens is not None else (24 if fixed else 0),
            args.encoding,
        )
        documents, fingerprint = load_corpus(args.corpus_dir)
        chunks = [chunk for doc in documents
                  for chunk in chunk_document(doc, config, fingerprint)]
    except ValueError as error:
        parser.error(str(error))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    path = args.output_dir / f"{config.strategy}_{config.strategy_id}.jsonl"
    path.write_text("".join(json.dumps(c, ensure_ascii=False, separators=(",", ":")) + "\n" for c in chunks),
                    encoding="utf-8")
    report = dict(config=asdict(config), strategy_id=config.strategy_id,
                  corpus_fingerprint=fingerprint, total_chunks=len(chunks),
                  chunks_by_document=dict(Counter(c["source"] for c in chunks)),
                  meets_minimum_20=len(chunks) >= 20, output=str(path))
    if args.index:
        from openai import APIError
        from src.config import load_settings
        from src.nubbix_assist.embeddings import OpenAIEmbedder
        from src.nubbix_assist.vector_store import index_chunks

        settings = load_settings()
        if settings.embedding_provider != "openai" or not settings.embedding_model:
            parser.error("Configurar EMBEDDING_PROVIDER=openai y EMBEDDING_MODEL en .env")
        try:
            report["index"] = index_chunks(
                chunks, settings, lambda: OpenAIEmbedder(settings))
        except APIError as error:
            parser.exit(1, f"OpenAI: {type(error).__name__} (estado {getattr(error, 'status_code', None)}). "
                        "Revisar conexión, credenciales, saldo y límites. No se mostró la clave.\n")
        except ValueError as error:
            parser.error(str(error))
    path.with_suffix(".summary.json").write_text(
        json.dumps(report, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

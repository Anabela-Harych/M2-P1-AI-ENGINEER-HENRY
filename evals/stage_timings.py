"""Mide etapas reales del RAG; no sustituye la evaluación de calidad.

Indexa ambas estrategias en Chroma temporal (consume embeddings del corpus),
y consulta HR01, MX01 y OS02 sobre el índice persistido del proyecto. Usa APIs
reales para embeddings y generación; no ejecuta juez ni extras. No altera el
golden ni los índices de trabajo. Una muestra pequeña no es un benchmark de producción.
"""

import argparse
from dataclasses import asdict, replace
from datetime import datetime, timezone
import json
from pathlib import Path
import platform
from statistics import mean
import tempfile
from time import perf_counter

from evals.runner import load_dataset
from ingest.chunking import ChunkingConfig, chunk_document
from ingest.corpus import PROJECT_ROOT, digest, load_corpus
from src.config import load_settings
from src.nubbix_assist.embeddings import OpenAIEmbedder
from src.nubbix_assist.llm.openai import OpenAIGenerator
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig
from src.nubbix_assist.vector_store import index_chunks


def main():
    """Guarda muestras, límites de la medición y consumo para poder auditarlos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--strategy', choices=['sections', 'fixed_tokens'], default='sections')
    parser.add_argument('--output-dir', type=Path, default=PROJECT_ROOT / 'evals/results/stage_timings')
    args = parser.parse_args()
    settings = load_settings()
    settings.validate_generation()
    settings.validate_embeddings()
    dataset = PROJECT_ROOT / 'evals/dataset.jsonl'
    rows = load_dataset(dataset)
    config = RetrievalConfig()

    started = perf_counter()
    documents, fingerprint = load_corpus(PROJECT_ROOT / 'data/corpus')
    read_ms = (perf_counter() - started) * 1000
    ingestion = {}
    # Base desechable: garantiza que se mide indexación nueva, no reutilización.
    with tempfile.TemporaryDirectory(prefix='nubbix_stage_timings_') as directory:
        temporary_settings = replace(settings, chroma_path=Path(directory) / 'chroma')
        for strategy in ('sections', 'fixed_tokens'):
            chunk_config = ChunkingConfig(strategy, 200 if strategy == 'sections' else 120,
                                          0 if strategy == 'sections' else 24)
            started = perf_counter()
            chunks = [chunk for document in documents
                      for chunk in chunk_document(document, chunk_config, fingerprint)]
            chunk_ms = (perf_counter() - started) * 1000
            indexed = index_chunks(chunks, temporary_settings,
                                   lambda: OpenAIEmbedder(settings), measure=True)
            ingestion[strategy] = dict(config=asdict(chunk_config), chunks=len(chunks),
                chunking_ms=chunk_ms, new_embeddings=indexed['new_embeddings'],
                embedding_tokens=indexed['api_tokens_this_run'], timings_ms=indexed['timings_ms'])
            print(f"Ingesta nueva {strategy}: {len(chunks)} chunks medida", flush=True)

    details = []
    for row in rows:
        if row['question_id'] not in {'HR01', 'MX01', 'OS02'}:
            continue
        # Mismo orden del servicio compartido: preparar, recuperar, cerrar índice y generar.
        total_started = perf_counter()
        stage = perf_counter()
        with OpenAIGenerator(settings) as generator:
            setup_ms = (perf_counter() - stage) * 1000
            stage = perf_counter()
            with HybridRetriever(settings, args.strategy, config=config) as retriever:
                open_ms = (perf_counter() - stage) * 1000
                retrieval = retriever.search(row['question'], measure=True)
            stage = perf_counter()
            generated = generator.generate(row['question'], retrieval['results'])
            generation_ms = (perf_counter() - stage) * 1000
        total_ms = (perf_counter() - total_started) * 1000
        timings = dict(generator_setup_ms=setup_ms, index_open_ms=open_ms,
                       **retrieval['timings_ms'], generation_ms=generation_ms, total_ms=total_ms)
        timings['cleanup_and_other_ms'] = total_ms - setup_ms - open_ms - timings['retrieval_total_ms'] - generation_ms
        details.append(dict(question_id=row['question_id'], question=row['question'],
            expected_answerable=row['answerable'], timings_ms=timings,
            query_embedding_tokens=retrieval['api_tokens_this_query'],
            generation=generated.trace, response=generated.response))
        print(f"Consulta {row['question_id']}: {total_ms:.1f} ms", flush=True)

    report = dict(completed=True, created_at_utc=datetime.now(timezone.utc).isoformat(),
        strategy=args.strategy, config=asdict(config), corpus_fingerprint=fingerprint,
        dataset_sha256=digest(dataset.read_bytes()), embedding_model=settings.embedding_model,
        generator_model=settings.openai_model, generator_prompt_sha256=generator.prompt_hash,
        environment=dict(platform=platform.platform(), processor=platform.processor()),
        read_corpus_ms=read_ms, ingestion=ingestion, query_samples=len(details),
        mean_query_timings_ms={key: mean(r['timings_ms'][key] for r in details) for key in details[0]['timings_ms']},
        usage=dict(document_embedding_tokens=sum(r['embedding_tokens'] for r in ingestion.values()),
                   query_embedding_tokens=sum(r['query_embedding_tokens'] for r in details),
                   generation={key: sum(r['generation']['usage'].get(key) or 0 for r in details)
                               for key in ('input_tokens', 'output_tokens', 'total_tokens')}),
        limitations=['Single run per strategy for indexing; three distinct sequential queries, no warmup or load test.',
            'Ingestion excludes CLI startup, writing chunk/report files; corpus read is shared, chunking includes tokenizer loading.',
            'Embedding and generation stages include API/network; local stages do not. Total query excludes Python startup and UI rendering.',
            'retrieval_total_ms contains BM25, embedding, vector search and ranking: do not add it again to its components.',
            'No judge or extras in this measurement; historical quality reports were not overwritten.'])
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'stage_timings_summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output_dir / 'stage_timings_details.jsonl').write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in details), encoding='utf-8')


if __name__ == '__main__':
    main()

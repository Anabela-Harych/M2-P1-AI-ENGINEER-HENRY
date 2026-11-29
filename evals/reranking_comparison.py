"""EXTRA CREDIT: mide delta de precision/recall y latencia del cross-encoder.

Compara RRF top-5 con cross-encoder top-5 sobre el mismo pool RRF top-10.
Evalúa las 24 preguntas respondibles, ambas estrategias y el golden sin cambios.
No ejecuta generación ni juez. Consume embeddings de preguntas una vez por run.
"""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
import platform
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from evals.runner import QueryEmbeddingCache, load_dataset, validate_expected_chunks
from evals.retrieval_metrics import aggregate_metrics, retrieval_metrics
from ingest.corpus import PROJECT_ROOT, digest
from src.config import load_settings
from src.nubbix_assist.embeddings import OpenAIEmbedder
from src.nubbix_assist.reranking import CrossEncoderReranker, MODEL_ID, REVISION, MODEL_DIR, MODEL_FILE
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


def latency(values):
    """Resume milisegundos medidos en la misma máquina, sin estimar latencia de red."""
    return dict(mean_ms=mean(values), p50_ms=float(np.percentile(values, 50)),
                p95_ms=float(np.percentile(values, 95)))


def main():
    """Compara dos rankings sobre el mismo pool y publica diferencias y costos."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=PROJECT_ROOT / 'evals/results/extra_reranking')
    args = parser.parse_args()
    dataset = PROJECT_ROOT / 'evals/dataset.jsonl'
    rows = load_dataset(dataset)
    config = RetrievalConfig()
    settings = load_settings()
    started = perf_counter()
    reranker = CrossEncoderReranker()
    load_ms = (perf_counter() - started) * 1000
    # EXTRA CREDIT: calentamiento excluido de las latencias por pregunta.
    reranker.rerank('licencia por matrimonio', [dict(chunk_id='warmup', content='Diez días de licencia.', score=0)])
    details, summaries = [], {}
    cache = QueryEmbeddingCache(lambda: OpenAIEmbedder(settings))
    with ExitStack() as stack:
        stack.callback(cache.close)
        retrievers = {strategy: stack.enter_context(HybridRetriever(settings, strategy, config=config,
                      embedder_factory=lambda: cache)) for strategy in ('sections', 'fixed_tokens')}
        for retriever in retrievers.values():
            validate_expected_chunks(rows, retriever)
        # Precalentar embeddings: comparación de latencia local sin variabilidad de red.
        for row in rows:
            if row['answerable']:
                cache.embed([row['question']])
        # Medición pareada: ambos métodos comparten búsqueda y preguntas.
        for strategy, retriever in retrievers.items():
            cases = []
            for row in rows:
                if not row['answerable']:
                    continue
                started = perf_counter()
                pool = retriever.search(row['question'], result_limit=10)['results']
                retrieval_ms = (perf_counter() - started) * 1000
                ranked, extra_ms = reranker.rerank(row['question'], pool, top_k=5)
                expected = row['expected_chunks'][retriever.strategy_id]
                baseline = retrieval_metrics([c['chunk_id'] for c in pool[:5]], expected)
                reranked = retrieval_metrics([c['chunk_id'] for c in ranked], expected)
                case = dict(question_id=row['question_id'], strategy=strategy, expected_ids=expected,
                    pool_ids=[c['chunk_id'] for c in pool], baseline=baseline, reranked=reranked,
                    baseline_ids=[c['chunk_id'] for c in pool[:5]], reranked_ids=[c['chunk_id'] for c in ranked],
                    scores=[dict(chunk_id=c['chunk_id'], logit=c['score'], rrf_score=c['rrf_score']) for c in ranked],
                    retrieval_ms=retrieval_ms, reranking_ms=extra_ms, total_reranked_ms=retrieval_ms + extra_ms)
                cases.append(case)
                details.append(case)
                print(f"{strategy} {row['question_id']}: recall {baseline['recall']:.3f} -> {reranked['recall']:.3f}; +{extra_ms:.1f} ms", flush=True)
            base = aggregate_metrics([c['baseline'] for c in cases])
            extra = aggregate_metrics([c['reranked'] for c in cases])
            summaries[strategy] = dict(baseline=base, reranked=extra,
                delta_precision=extra['macro_precision'] - base['macro_precision'],
                delta_recall=extra['macro_recall'] - base['macro_recall'],
                baseline_local_latency=latency([c['retrieval_ms'] for c in cases]),
                additional_latency=latency([c['reranking_ms'] for c in cases]),
                reranked_local_latency=latency([c['total_reranked_ms'] for c in cases]))
        # Guardar identidad y alcance para no confundir tiempos locales con el chatbot.
        report = dict(extra_credit=True, completed=True, timestamp=datetime.now(timezone.utc).isoformat(),
            model=MODEL_ID, revision=REVISION, model_file=MODEL_FILE, model_sha256=digest((MODEL_DIR / MODEL_FILE).read_bytes()),
            dataset_sha256=digest(dataset.read_bytes()), corpus_fingerprint=rows[0]['corpus_fingerprint'],
            top_k=5, reranking_pool=10, candidates_per_search=10, rrf_constant=60,
            backend='ONNX Runtime CPU, quint8 AVX2, 2 threads, batch 4, max_length 512, longest_first truncation',
            environment=dict(platform=platform.platform(), processor=platform.processor()),
            model_load_ms=load_ms, query_embedding_calls=cache.api_calls, query_embedding_tokens=cache.tokens_used,
            latency_scope='Single pass after model warmup; query embeddings precached, network and model loading excluded. Paired retrieval reused: reranked latency = retrieval + cross-encoder. Not a production benchmark.',
            excluded_out_of_scope=6, strategies=summaries)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir / 'reranking_summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output_dir / 'reranking_details.jsonl').write_text(''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in details), encoding='utf-8')


if __name__ == '__main__':
    main()

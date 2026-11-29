"""EXTRA CREDIT: mide query rewriting/multi-query sobre ruido ortográfico controlado.

Mantiene el golden original intacto. Hereda etiquetas de 24 preguntas respondibles
para un diagnóstico sintético, no un nuevo golden validado por una persona.
Compara original, noisy, rewrite y multi_query en ambas estrategias a top_k=5.
No genera respuestas ni llama al juez. Guarda reformulaciones para poder auditar.
"""

import argparse
from contextlib import ExitStack
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from statistics import mean
from time import perf_counter

from evals.runner import QueryEmbeddingCache, load_dataset, validate_expected_chunks
from evals.retrieval_metrics import aggregate_metrics, retrieval_metrics
from ingest.corpus import PROJECT_ROOT, digest, stable_hash
from src.config import load_settings
from src.nubbix_assist.embeddings import OpenAIEmbedder
from src.nubbix_assist.query_rewriting import QueryRewriter, expanded_search
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


TYPOS = {'vacaciones':'vacasiones', 'examenes':'esamenes', 'oficina':'ofisina',
    'enfermedad':'enfermdad', 'certificado':'sertificado', 'cumpleaños':'cumpleaos',
    'horas':'oras', 'acceso':'acseso', 'notebook':'notebok', 'contraseñas':'contraseas',
    'backups':'bakcups', 'incidente':'insidente', 'accesos':'acsesos', 'comidas':'comdias',
    'reintegro':'reintrego', 'licencia':'lisencia', 'software':'sofware', 'sueldo':'sule do',
    'facturas':'faturas', 'capacitacion':'capasitacion', 'estipendio':'estipendyo',
    'aprobaciones':'aprovaciones', 'reemplazo':'remplaso', 'presencialidad':'presensialidad'}


def noisy_question(question):
    """Crea una variante de escritura determinista sin alterar el golden."""
    # EXTRA CREDIT: cambios mecánicos; conserva ñ, números, condiciones y negaciones.
    text = question.lower().translate(str.maketrans('áéíóúü', 'aeiouu')).replace('¿', '').replace('?', '')
    return re.sub(r'\w+', lambda match: TYPOS.get(match.group(), match.group()), text)


def main():
    """Reutiliza variantes compatibles y compara cuatro condiciones de búsqueda."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=PROJECT_ROOT / 'evals/results/extra_query_expansion')
    parser.add_argument('--resume', action='store_true', help='Reutiliza reformulaciones guardadas si la identidad coincide; retrieval vuelve a medirse')
    args = parser.parse_args()
    dataset = PROJECT_ROOT / 'evals/dataset.jsonl'
    rows = load_dataset(dataset)
    cases = [r for r in rows if r['answerable']]
    config = RetrievalConfig()
    settings = load_settings()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    plans_path = args.output_dir / 'query_variants.jsonl'
    if plans_path.exists() and not args.resume:
        raise ValueError('La carpeta contiene variantes: usar --resume o una carpeta nueva')
    cache = QueryEmbeddingCache(lambda: OpenAIEmbedder(settings))
    details, summaries = [], {}
    with ExitStack() as stack:
        stack.callback(cache.close)
        rewriter = stack.enter_context(QueryRewriter(settings))
        retrievers = {strategy: stack.enter_context(HybridRetriever(settings, strategy, config=config,
            embedder_factory=lambda: cache)) for strategy in ('sections', 'fixed_tokens')}
        for retriever in retrievers.values():
            validate_expected_chunks(rows, retriever)
        identity = stable_hash(dict(dataset=digest(dataset.read_bytes()), prompt=rewriter.prompt_hash,
                                    model=rewriter.model, typos=TYPOS, noise_version=1))
        # Guardar las variantes permite auditar su intención y no regenerarlas al reanudar.
        plans = {}
        if args.resume and plans_path.exists():
            for line in plans_path.read_text(encoding='utf-8').splitlines():
                plan = json.loads(line)
                if plan['identity'] != identity or plan['question_id'] in plans:
                    raise ValueError('Variantes incompatibles o duplicadas')
                plans[plan['question_id']] = plan
        new_rewrite_calls = 0
        for row in cases:
            if row['question_id'] not in plans:
                noisy = noisy_question(row['question'])
                variants = rewriter.rewrite(noisy)
                plan = dict(question_id=row['question_id'], original_question=row['question'], noisy_question=noisy,
                    variants=variants, identity=identity, labeling_status='synthetic_inherited_not_human_reviewed')
                with plans_path.open('a', encoding='utf-8') as output:
                    output.write(json.dumps(plan, ensure_ascii=False) + '\n')
                plans[row['question_id']] = plan
                new_rewrite_calls += 1
                print(f"Reformulación {row['question_id']} guardada", flush=True)
        # EXTRA CREDIT: precache compartida para separar latencia local del tiempo API.
        embedding_started = perf_counter()
        for row in cases:
            plan = plans[row['question_id']]
            for q in [row['question'], plan['noisy_question'], plan['variants']['rewritten'], plan['variants']['alternative']]:
                cache.embed([q.strip()])
        embedding_wall_ms = (perf_counter() - embedding_started) * 1000
        # Mismas etiquetas y top_k por condición; el ruido es un diagnóstico sintético.
        for strategy, retriever in retrievers.items():
            strategy_cases = []
            for row in cases:
                plan = plans[row['question_id']]
                measured = {}
                for condition in ('original', 'noisy', 'rewrite', 'multi_query'):
                    started = perf_counter()
                    if condition in {'original', 'noisy'}:
                        question = row['question'] if condition == 'original' else plan['noisy_question']
                        search = retriever.search(question)
                    else:
                        search = expanded_search(retriever, plan['noisy_question'], plan['variants'], condition)
                    elapsed = (perf_counter() - started) * 1000
                    ids = [c['chunk_id'] for c in search['results']]
                    measured[condition] = dict(**retrieval_metrics(ids, row['expected_chunks'][retriever.strategy_id]),
                        retrieved_ids=ids, local_retrieval_ms=elapsed)
                case = dict(question_id=row['question_id'], strategy=strategy,
                    expected_ids=row['expected_chunks'][retriever.strategy_id], conditions=measured)
                details.append(case)
                strategy_cases.append(case)
            summary = {condition: dict(**aggregate_metrics([c['conditions'][condition] for c in strategy_cases]),
                mean_local_retrieval_ms=mean(c['conditions'][condition]['local_retrieval_ms'] for c in strategy_cases))
                for condition in ('original', 'noisy', 'rewrite', 'multi_query')}
            baseline = summary['noisy']
            for condition in ('rewrite', 'multi_query'):
                summary[condition].update(delta_precision_vs_noisy=summary[condition]['macro_precision'] - baseline['macro_precision'],
                    delta_recall_vs_noisy=summary[condition]['macro_recall'] - baseline['macro_recall'])
            summaries[strategy] = summary
        ordered_plans = [plans[r['question_id']] for r in cases]
        report = dict(extra_credit=True, completed=True, timestamp=datetime.now(timezone.utc).isoformat(),
            dataset_sha256=digest(dataset.read_bytes()), variants_sha256=digest(plans_path.read_bytes()),
            corpus_fingerprint=rows[0]['corpus_fingerprint'], model=rewriter.model, prompt_sha256=rewriter.prompt_hash,
            labeling_status='synthetic_inherited_not_human_reviewed',
            limitation='Controlled spelling stress test with inherited golden labels, not independently human-reviewed. Rewriting can change intent; variants are public for inspection. No generation/groundedness claims.',
            top_k=5, candidates_per_search=10, rrf_constant=60,
            multi_query='Deduplicated noisy + rewritten + alternative; top-10 hybrid per query fused with equal-weight RRF, then top-5.',
            rewrite_calls_total=len(ordered_plans), rewrite_calls_this_run=new_rewrite_calls,
            rewrite_usage={key: sum(p['variants']['usage'][key] for p in ordered_plans) for key in ('input_tokens','output_tokens','total_tokens')},
            mean_rewrite_api_ms=mean(p['variants']['elapsed_ms'] for p in ordered_plans),
            embedding_calls_this_run=cache.api_calls, embedding_tokens_this_run=cache.tokens_used,
            embedding_precache_wall_ms=embedding_wall_ms,
            latency_scope='Rewrite latency includes API. Retrieval timings exclude query embeddings via shared precache; sequential single pass, no end-to-end latency claim. Extra embedding network cost is reported separately.',
            excluded_out_of_scope=6, strategies=summaries)
    (args.output_dir / 'query_expansion_summary.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    (args.output_dir / 'query_expansion_details.jsonl').write_text(''.join(json.dumps(r, ensure_ascii=False) + '\n' for r in details), encoding='utf-8')
    print(json.dumps(summaries, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()

"""Evalúa generación, groundedness y rechazo; conserva checkpoints reanudables.

Usa las 30 preguntas y ambas estrategias sin modificar sus etiquetas.
Retrieval se mide solo en respondibles; rechazo en los seis casos fuera de alcance.
Un fallo técnico interrumpe el reporte final, nunca cuenta como rechazo correcto.
"""

import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from statistics import mean

from evals.retrieval_metrics import aggregate_metrics, retrieval_metrics
from ingest.corpus import stable_hash


def generation_metrics(rows):
    """Groundedness excluye respuestas sin afirmaciones y reporta su cobertura."""
    judged = [r for r in rows if r["groundedness"]["score"] is not None]
    expected_yes = [r for r in rows if r["expected_answerable"]]
    expected_no = [r for r in rows if not r["expected_answerable"]]
    claims = sum(r["groundedness"]["total_claims"] for r in rows)
    supported = sum(r["groundedness"]["supported_claims"] for r in rows)
    correct_rejections = sum(not r["predicted_answerable"] for r in expected_no)
    return dict(
        questions=len(rows), answers_with_claims=len(judged),
        macro_groundedness=mean(r["groundedness"]["score"] for r in judged) if judged else None,
        claim_groundedness=supported/claims if claims else None,
        supported_claims=supported, total_claims=claims,
        answered_answerable=sum(r["predicted_answerable"] for r in expected_yes),
        answerable_questions=len(expected_yes),
        answerable_response_rate=sum(r["predicted_answerable"] for r in expected_yes)/len(expected_yes) if expected_yes else None,
        false_rejections=sum(not r["predicted_answerable"] for r in expected_yes),
        out_of_scope_questions=len(expected_no), correct_rejections=correct_rejections,
        rejection_accuracy=correct_rejections/len(expected_no) if expected_no else None,
        false_acceptances=sum(r["predicted_answerable"] for r in expected_no),
        answerability_accuracy=mean(r["expected_answerable"] == r["predicted_answerable"] for r in rows))


def evaluate_case(question, strategy, retriever, generator, judge):
    """Evalúa un caso conservando retrieval, respuesta, afirmaciones y juicio."""
    retrieval = retriever.search(question["question"], "hybrid")
    generated = generator.generate(question["question"], retrieval["results"])
    internal = generated.trace["generated"]
    judgment = judge.evaluate(question["question"], internal["claims"], generated.response["chunks_related"])
    metrics = None
    if question["answerable"]:
        metrics = retrieval_metrics(
            [c["chunk_id"] for c in retrieval["results"]],
            question["expected_chunks"][retriever.strategy_id])
    return dict(question_id=question["question_id"], strategy=strategy,
                strategy_id=retriever.strategy_id, expected_answerable=question["answerable"],
                predicted_answerable=internal["answerable"],
                response=generated.response, retrieval=retrieval,
                retrieval_metrics=metrics, generation=generated.trace, groundedness=judgment)


def evaluate_all(rows, retrievers, generator, judge, checkpoint_path, run_identity,
                 workers=2, resume=False, progress=None):
    """Ejecuta o reanuda casos compatibles y solo resume si están todos completos."""
    if not 1 <= workers <= 4:
        raise ValueError("workers debe estar entre 1 y 4")
    fingerprint = stable_hash(run_identity)
    expected_keys = {(s, r["question_id"]) for s in retrievers for r in rows}
    done = {}
    if resume and checkpoint_path.exists():
        # Un checkpoint de otro corpus/prompt/configuración no es reutilizable.
        for line in checkpoint_path.read_text(encoding="utf-8").splitlines():
            entry = json.loads(line)
            key = (entry["result"]["strategy"], entry["result"]["question_id"])
            if entry["run_fingerprint"] != fingerprint or key not in expected_keys or key in done:
                raise ValueError("Checkpoint incompatible o duplicado; usar otra carpeta sin --resume")
            done[key] = entry["result"]
    elif checkpoint_path.exists():
        raise ValueError("Ya existe un checkpoint; usar --resume o una carpeta nueva")
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    jobs = [(r, s, retriever) for s, retriever in retrievers.items()
            for r in rows if (s, r["question_id"]) not in done]
    executor = ThreadPoolExecutor(max_workers=workers)
    futures = {}
    try:
        with checkpoint_path.open("a", encoding="utf-8") as output:
            for r, strategy, retriever in jobs:
                future = executor.submit(evaluate_case, r, strategy, retriever, generator, judge)
                futures[future] = (strategy, r["question_id"])
            for future in as_completed(futures):
                key = futures[future]
                result = future.result()
                done[key] = result
                output.write(json.dumps(dict(run_fingerprint=fingerprint, result=result),
                                        ensure_ascii=False, separators=(",", ":")) + "\n")
                output.flush()
                if progress:
                    progress(len(done), len(expected_keys), key)
    finally:
        executor.shutdown(wait=True, cancel_futures=True)
    if set(done) != expected_keys:
        raise ValueError("Evaluación incompleta; no se publica un resumen final")
    details = [done[(s, r["question_id"])] for s in retrievers for r in rows]
    summaries = {}
    # El rechazo se calcula contra respondibilidad; groundedness, contra evidencia.
    for strategy in retrievers:
        selected = [r for r in details if r["strategy"] == strategy]
        summaries[strategy] = dict(
            retrieval=aggregate_metrics([r["retrieval_metrics"] for r in selected if r["retrieval_metrics"] is not None]),
            generation=generation_metrics(selected))
    return summaries, details

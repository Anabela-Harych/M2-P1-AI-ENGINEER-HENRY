"""Calcula precision, recall y promedios de recuperación por IDs de chunks.

Compara un ranking recuperado con los IDs esperados ya revisados.
No llama a modelos ni bases de datos y no evalúa el contenido de respuestas.
Los casos sin respuesta no se envían aquí: su conjunto esperado está vacío.
Este módulo lo utiliza evals.runner; no es un comando independiente.
"""

from statistics import mean


def retrieval_metrics(retrieved: list[str], expected: list[str]) -> dict:
    """Calcula aciertos/recuperados y aciertos/esperados para una pregunta."""
    if not expected or len(expected) != len(set(expected)):
        raise ValueError("Los chunks esperados deben ser únicos y no vacíos")
    if len(retrieved) != len(set(retrieved)):
        raise ValueError("El ranking recuperado contiene IDs duplicados")
    relevant = set(expected)
    correct = [cid for cid in retrieved if cid in relevant]
    return dict(retrieved_count=len(retrieved), expected_count=len(expected),
                correct_count=len(correct), correct_ids=correct,
                missing_ids=sorted(relevant - set(retrieved)),
                precision=len(correct) / len(retrieved) if retrieved else 0.0,
                recall=len(correct) / len(expected))


def aggregate_metrics(rows: list[dict]) -> dict:
    """Promedia por pregunta (macro); todas las preguntas tienen igual peso."""
    if not rows:
        raise ValueError("No hay preguntas evaluadas")
    return dict(questions=len(rows),
                macro_precision=mean(r["precision"] for r in rows),
                macro_recall=mean(r["recall"] for r in rows))

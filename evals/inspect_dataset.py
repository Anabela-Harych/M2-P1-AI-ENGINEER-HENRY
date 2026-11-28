"""Inspecciona una pregunta del golden dataset y sus chunks candidatos.

Lee dataset.jsonl y data/chunks/*.jsonl. Muestra la respuesta esperada,
las evidencias y su superposición con cada chunk de ambas estrategias.
No calcula precision/recall, no ejecuta el chatbot y no consume APIs.
No modifica archivos ni aprueba etiquetas: sirve para revisión humana.
Ejemplo: python -m evals.inspect_dataset --question HR04
"""

import argparse
import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def read_jsonl(path):
    """Lee registros JSONL sin modificar su contenido."""
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def main():
    # Solo inspección: un solapamiento de caracteres no decide relevancia.
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True, help="Ejemplo: HR04")
    args = parser.parse_args()
    rows = read_jsonl(PROJECT_ROOT / "evals/dataset.jsonl")
    question = next((r for r in rows if r["question_id"] == args.question.upper()), None)
    if question is None:
        parser.error("ID inexistente. Disponibles: " + ", ".join(r["question_id"] for r in rows))
    print(f"PREGUNTA {question['question_id']}: {question['question']}")
    print(f"RESPUESTA ESPERADA: {question['expected_answer']}")
    print(f"ESTADO: {question['labeling_status']}")
    evidence = question["evidence"]
    if not evidence:
        print("Sin evidencias etiquetadas: revisar ausencia de respuesta en todo el corpus.")
        print("MOTIVO:", question.get("unanswerable_reason", "No especificado"))
        return
    for i, e in enumerate(evidence, 1):
        print(f"\nEVIDENCIA {i}: {e['source']} / {e['section']}")
        print(e["excerpt"])
    files = sorted((PROJECT_ROOT / "data/chunks").glob("*.jsonl"))
    if not files:
        parser.error("No hay chunks. Ejecutar primero python -m ingest.ingest para ambas estrategias.")
    for path in files:
        print(f"\n=== {path.name} ===")
        found = False
        for chunk in read_jsonl(path):
            if chunk["corpus_fingerprint"] != question["corpus_fingerprint"]:
                parser.error(f"Corpus incompatible con el dataset en {path.name}; revisar versiones.")
            matches = []
            for i, e in enumerate(evidence, 1):
                if chunk["source"] != e["source"]:
                    continue
                if chunk["source_sha256"] != e["source_sha256"]:
                    parser.error(f"Hash de documento incompatible: {e['source']}")
                shared = min(chunk["end_char"], e["end_char"]) - max(chunk["start_char"], e["start_char"])
                if shared > 0:
                    matches.append(f"E{i}: {shared}/{e['end_char'] - e['start_char']} caracteres de evidencia")
            if matches:
                found = True
                print(f"\nID: {chunk['chunk_id']}")
                print(f"Seccion: {chunk['section']} | Tokens: {chunk['token_count']}")
                print("Coincidencias: " + "; ".join(matches))
                print(chunk["content"])
        if not found:
            print("Sin candidatos que se superpongan con las evidencias.")
    print("\nSolo inspeccion: la superposicion no demuestra relevancia. No se modificaron etiquetas.")


if __name__ == "__main__":
    main()

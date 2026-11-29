"""Pregunta -> búsqueda híbrida -> respuesta OpenAI con citas validadas."""

import argparse
import json
from dataclasses import asdict
from pathlib import Path

from openai import APIError as OpenAIAPIError
from pydantic import ValidationError

from src.nubbix_assist.retrieval import RetrievalConfig
from src.nubbix_assist.service import answer_question


def main():
    """Traduce argumentos de consola al servicio y publica solo el JSON público."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True)
    parser.add_argument("--strategy", choices=["sections", "fixed_tokens"], default="sections")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--rrf-constant", type=int, default=60)
    # EXTRA CREDIT: re-ranking optativo; el pipeline publicado sigue siendo RRF.
    parser.add_argument("--rerank", action="store_true", help="Extra credit: cross-encoder local sobre el pool RRF")
    parser.add_argument("--query-expansion", choices=["none", "rewrite", "multi_query"], default="none",
                        help="Extra credit: corregir la consulta o buscar con variantes")
    parser.add_argument("--trace", type=Path, help="Guardar detalle de retrieval y generación fuera del JSON público")
    args = parser.parse_args()
    try:
        config = RetrievalConfig(args.top_k, args.candidates, args.rrf_constant)
        result = answer_question(args.question, args.strategy, config=config,
                                 rerank=args.rerank, query_expansion=args.query_expansion)
        if args.trace:
            args.trace.parent.mkdir(parents=True, exist_ok=True)
            args.trace.write_text(json.dumps(asdict(result), ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8")
    except ValidationError:
        parser.exit(1, "La salida de OpenAI no cumple el esquema requerido. No se publica una respuesta inválida.\n")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Consulta cancelada: {error}\n")
    except OpenAIAPIError as error:
        parser.exit(1, f"OpenAI: {type(error).__name__} (estado {getattr(error, 'status_code', None)}).\n")
    print(json.dumps(result.response, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

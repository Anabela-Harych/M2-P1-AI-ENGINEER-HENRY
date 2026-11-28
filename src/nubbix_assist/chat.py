"""Pregunta -> búsqueda híbrida -> respuesta OpenAI con citas validadas."""

import argparse
import json
from pathlib import Path

from openai import APIError as OpenAIAPIError
from pydantic import ValidationError

from src.config import load_settings
from src.nubbix_assist.llm.openai import OpenAIGenerator
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True)
    parser.add_argument("--strategy", choices=["sections", "fixed_tokens"], default="sections")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--rrf-constant", type=int, default=60)
    parser.add_argument("--trace", type=Path, help="Guardar detalle de retrieval y generación fuera del JSON público")
    args = parser.parse_args()
    try:
        config = RetrievalConfig(args.top_k, args.candidates, args.rrf_constant)
        settings = load_settings()
        settings.validate_generation()
        with OpenAIGenerator(settings) as generator:
            with HybridRetriever(settings, args.strategy, config=config) as retriever:
                retrieval = retriever.search(args.question)
            generated = generator.generate(args.question, retrieval["results"])
        if args.trace:
            args.trace.parent.mkdir(parents=True, exist_ok=True)
            args.trace.write_text(json.dumps(dict(retrieval=retrieval, generation=generated.trace,
                response=generated.response), ensure_ascii=False, separators=(",", ":")) + "\n",
                encoding="utf-8")
    except ValidationError:
        parser.exit(1, "La salida de OpenAI no cumple el esquema requerido. No se publica una respuesta inválida.\n")
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f"Consulta cancelada: {error}\n")
    except OpenAIAPIError as error:
        parser.exit(1, f"OpenAI: {type(error).__name__} (estado {getattr(error, 'status_code', None)}).\n")
    print(json.dumps(generated.response, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

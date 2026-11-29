"""CLI de retrieval: muestra chunks, no genera la respuesta del chatbot."""

import argparse
import json

from openai import APIError

from src.config import load_settings
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


def main():
    """Publica un diagnóstico de búsqueda; no es el contrato JSON del chatbot."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--question", required=True)
    parser.add_argument("--strategy", choices=["sections", "fixed_tokens"], required=True)
    parser.add_argument("--strategy-id", help="ID completo para parámetros de chunking no predeterminados")
    parser.add_argument("--mode", choices=["bm25", "vector", "hybrid"], default="hybrid")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--candidates", type=int, default=10)
    parser.add_argument("--rrf-constant", type=int, default=60)
    args = parser.parse_args()
    try:
        config = RetrievalConfig(args.top_k, args.candidates, args.rrf_constant)
        with HybridRetriever(load_settings(), args.strategy, args.strategy_id, config) as retriever:
            result = retriever.search(args.question, args.mode)
    except ValueError as error:
        parser.error(str(error))
    except APIError as error:
        parser.exit(1, f"OpenAI: {type(error).__name__} "
                    f"(estado {getattr(error, 'status_code', None)}). "
                    "Revisar conexión, credenciales, saldo y límites.\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

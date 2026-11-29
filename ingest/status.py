"""Lista colecciones de Chroma local sin usar APIs ni reindexar."""

import argparse
import json

from src.config import load_settings
from src.nubbix_assist.vector_store import persistent_client


def main():
    """Inspecciona lo persistido; la prueba con un vector guardado no mide retrieval."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check-vectors", action="store_true",
                        help="Mostrar dimensión y probar recuperación con un vector guardado")
    args = parser.parse_args()
    settings = load_settings()
    if not settings.chroma_path.exists():
        raise SystemExit("No existe el índice local. Ejecutar ingest.ingest con --index.")
    report = []
    with persistent_client(settings.chroma_path) as client:
        for item in client.list_collections():
            c = client.get_collection(item.name, embedding_function=None)
            entry = dict(collection=c.name, count=c.count(), metadata=c.metadata)
            if args.check_vectors:
                if not c.count():
                    entry["vector_check"] = {"status": "empty_collection"}
                else:
                    sample = c.get(limit=1, include=["embeddings"])
                    vector = sample["embeddings"][0].tolist()
                    result = c.query(query_embeddings=[vector], n_results=1,
                                     include=["distances"])
                    entry["vector_check"] = dict(
                        dimensions=len(vector),
                        same_chunk_retrieved=result["ids"][0][0] == sample["ids"][0],
                        cosine_distance=result["distances"][0][0],
                    )
            report.append(entry)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

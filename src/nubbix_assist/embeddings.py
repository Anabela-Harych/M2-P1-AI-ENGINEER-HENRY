"""Cliente explícito de embeddings: Chroma no descarga un modelo por defecto."""

import math
from dataclasses import dataclass

from openai import OpenAI

from src.config import Settings


@dataclass(frozen=True)
class EmbeddingBatch:
    vectors: list[list[float]]
    tokens_used: int


class OpenAIEmbedder:
    def __init__(self, settings: Settings):
        settings.validate_embeddings()
        self.model = settings.embedding_model
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=60, max_retries=0)

    def embed(self, texts: list[str]) -> EmbeddingBatch:
        if not texts or any(not text.strip() for text in texts):
            raise ValueError("Se necesitan textos no vacíos para generar embeddings")
        response = self.client.embeddings.create(
            model=self.model, input=texts, encoding_format="float")
        data = sorted(response.data, key=lambda item: item.index)
        if [item.index for item in data] != list(range(len(texts))):
            raise ValueError("OpenAI devolvió índices de embeddings incompletos")
        vectors = [item.embedding for item in data]
        dimensions = len(vectors[0])
        if not dimensions or any(len(v) != dimensions or
                                 not all(math.isfinite(x) for x in v) or
                                 not any(x != 0 for x in v) for v in vectors):
            raise ValueError("OpenAI devolvió vectores inválidos")
        return EmbeddingBatch(vectors, response.usage.total_tokens)

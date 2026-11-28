"""Contrato de embeddings comprobado sin solicitudes a OpenAI."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.config import Settings
from src.nubbix_assist.embeddings import OpenAIEmbedder


class EmbeddingTests(unittest.TestCase):
    def setUp(self):
        settings = Settings("test-key", "", "", "", "openai", "text-embedding-3-small")
        with patch("src.nubbix_assist.embeddings.OpenAI") as constructor:
            self.embedder = OpenAIEmbedder(settings)
        self.client = constructor.return_value

    def test_order_and_usage_follow_api_indices(self):
        self.client.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(index=1, embedding=[0.0, 1.0]),
                  SimpleNamespace(index=0, embedding=[1.0, 0.0])],
            usage=SimpleNamespace(total_tokens=12))
        result = self.embedder.embed(["Matrimonio", "Vacaciones"])
        self.assertEqual(result.vectors, [[1.0, 0.0], [0.0, 1.0]])
        self.assertEqual(result.tokens_used, 12)

    def test_empty_input_and_invalid_responses_are_rejected(self):
        with self.assertRaises(ValueError):
            self.embedder.embed([" "])
        self.client.embeddings.create.assert_not_called()
        for data in ([SimpleNamespace(index=1, embedding=[1.0])],
                     [SimpleNamespace(index=0, embedding=[float("nan")])],
                     [SimpleNamespace(index=0, embedding=[0.0, 0.0])]):
            self.client.embeddings.create.return_value = SimpleNamespace(
                data=data, usage=SimpleNamespace(total_tokens=1))
            with self.assertRaises(ValueError):
                self.embedder.embed(["Matrimonio"])


if __name__ == "__main__":
    unittest.main()

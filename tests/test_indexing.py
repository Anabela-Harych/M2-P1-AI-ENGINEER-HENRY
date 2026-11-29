"""Pruebas locales de persistencia y reutilización con embeddings simulados."""

import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import Mock

from ingest.chunking import ChunkingConfig, chunk_document
from ingest.corpus import Document, digest
from src.config import Settings
from src.nubbix_assist.embeddings import EmbeddingBatch
from src.nubbix_assist.vector_store import index_chunks, persistent_client


class IndexingTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.settings = Settings("", "", "", "", "openai", "test-model",
                                 Path(self.directory.name) / "chroma")
        text = "# HR\n\n## Licencias\nMatrimonio: 10 días corridos.\n\n## Vacaciones\n14 días.\n"
        doc = Document("example.md", text, digest(text.encode()))
        self.chunks = chunk_document(doc, ChunkingConfig("sections", 200), "test-corpus")
        self.embedder = Mock()
        self.embedder.embed.return_value = EmbeddingBatch([[1.0, 0.0], [0.0, 1.0]], 20)

    def test_persistence_reuse_and_query_without_reindexing(self):
        report = index_chunks(self.chunks, self.settings, lambda: self.embedder, measure=True)
        timings = report["timings_ms"]
        self.assertTrue(all(value >= 0 for value in timings.values()))
        self.assertAlmostEqual(timings["index_total_ms"], timings["document_embedding_ms"] +
                               timings["persist_ms"] + timings["index_other_ms"])
        self.assertEqual(report["new_embeddings"], 2)
        self.assertEqual(report["api_tokens_this_run"], 20)
        client = persistent_client(self.settings.chroma_path)
        self.addCleanup(client.close)
        collection = client.get_collection(report["collection"], embedding_function=None)
        result = collection.query(query_embeddings=[[1.0, 0.0]], n_results=1)
        self.assertEqual(result["ids"][0], [self.chunks[0]["chunk_id"]])
        self.assertEqual(collection.count(), 2)
        forbidden_factory = Mock(side_effect=AssertionError("No debe llamar al proveedor"))
        repeated = index_chunks(self.chunks, self.settings, forbidden_factory)
        self.assertEqual(repeated["new_embeddings"], 0)
        self.assertEqual(repeated["reused_embeddings"], 2)
        self.assertEqual(repeated["api_tokens_this_run"], 0)
        forbidden_factory.assert_not_called()
        self.embedder.embed.assert_called_once()

    def test_incompatible_model_creates_separate_collection(self):
        first = index_chunks(self.chunks, self.settings, lambda: self.embedder)
        second = index_chunks(self.chunks, replace(self.settings, embedding_model="other-model"),
                              lambda: self.embedder)
        self.assertNotEqual(first["collection"], second["collection"])

    def test_corrupted_documents_are_not_reused(self):
        report = index_chunks(self.chunks, self.settings, lambda: self.embedder)
        client = persistent_client(self.settings.chroma_path)
        self.addCleanup(client.close)
        collection = client.get_collection(
            report["collection"], embedding_function=None)
        collection.update(ids=[self.chunks[0]["chunk_id"]],
                          documents=["Contenido modificado"], embeddings=[[1.0, 0.0]])
        with self.assertRaisesRegex(ValueError, "incompatible"):
            index_chunks(self.chunks, self.settings, lambda: self.embedder)

    def test_embedding_client_closed_when_provider_fails(self):
        self.embedder.embed.side_effect = ValueError("Proveedor falló")
        with self.assertRaisesRegex(ValueError, "Proveedor falló"):
            index_chunks(self.chunks, self.settings, lambda: self.embedder)
        self.embedder.client.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()

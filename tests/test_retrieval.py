"""Retrieval local con vectores simulados; no son métricas del golden dataset."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from ingest.chunking import ChunkingConfig, chunk_document
from ingest.corpus import PROJECT_ROOT, load_corpus
from src.config import Settings
from src.nubbix_assist.embeddings import EmbeddingBatch
from src.nubbix_assist.retrieval import (
    HybridRetriever, RetrievalConfig, lexical_tokens, reciprocal_rank_fusion)
from src.nubbix_assist.vector_store import index_chunks, persistent_client


class RankingTests(unittest.TestCase):
    def test_rrf_combines_positions_and_handles_one_list(self):
        result = reciprocal_rank_fusion([["A", "B", "C"], ["B", "D", "A"]])
        self.assertEqual([r["chunk_id"] for r in result], ["B", "A", "D", "C"])
        self.assertAlmostEqual(result[0]["score"], 1/62 + 1/61)
        self.assertEqual(reciprocal_rank_fusion([[], ["B"]])[0]["chunk_id"], "B")
        with self.assertRaises(ValueError):
            reciprocal_rank_fusion([["A", "A"]])

    def test_parameters_and_lexical_normalization(self):
        self.assertEqual(lexical_tokens("POLÍTICAS 24 #it-help"),
                         ["politicas", "24", "it", "help"])
        for args in [(0, 10, 60), (5, 4, 60), (5, 10, 0)]:
            with self.assertRaises(ValueError):
                RetrievalConfig(*args)


class RetrievalIntegrationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.settings = Settings("", "", "", "", "openai", "test-model",
                                 Path(directory.name) / "chroma")
        docs, fingerprint = load_corpus(PROJECT_ROOT / "data/corpus")
        config = ChunkingConfig("sections", 200)
        chunks = [c for d in docs for c in chunk_document(d, config, fingerprint)]
        self.expected = next(c["chunk_id"] for c in chunks if "Matrimonio:" in c["content"])
        index_embedder = Mock()
        index_embedder.embed.return_value = EmbeddingBatch(
            [[1.0, 0.0] if c["chunk_id"] == self.expected else [0.0, 1.0]
             for c in chunks], 0)
        self.report = index_chunks(chunks, self.settings, lambda: index_embedder)

    def test_modes_and_query_cost_do_not_reindex(self):
        embedder = Mock()
        embedder.embed.return_value = EmbeddingBatch([[1.0, 0.0]], 4)
        factory = Mock(return_value=embedder)
        with HybridRetriever(self.settings, "sections", embedder_factory=factory) as retriever:
            count = retriever.collection.count()
            lexical = retriever.search("matrimonio", "bm25")
            self.assertEqual(lexical["results"][0]["chunk_id"], self.expected)
            self.assertEqual(lexical["api_tokens_this_query"], 0)
            factory.assert_not_called()
            self.assertEqual(retriever.search("xyzsincoincidencias", "bm25")["results"], [])
            hybrid = retriever.search("matrimonio", "hybrid")
            self.assertEqual(hybrid["results"][0]["chunk_id"], self.expected)
            self.assertEqual(hybrid["results"][0]["bm25_rank"], 1)
            self.assertEqual(hybrid["results"][0]["vector_rank"], 1)
            self.assertEqual(hybrid["api_tokens_this_query"], 4)
            self.assertLessEqual(len(hybrid["results"]), 5)
            self.assertNotIn("timings_ms", hybrid)
            measured = retriever.search("matrimonio", "hybrid", measure=True)
            self.assertEqual([c["chunk_id"] for c in measured["results"]],
                             [c["chunk_id"] for c in hybrid["results"]])
            timings = measured["timings_ms"]
            self.assertTrue(all(value >= 0 for value in timings.values()))
            self.assertGreaterEqual(timings["retrieval_total_ms"],
                sum(timings[key] for key in ("bm25_ms", "query_embedding_ms", "vector_search_ms", "ranking_and_context_ms")))
            self.assertEqual(len({r["chunk_id"] for r in hybrid["results"]}), len(hybrid["results"]))
            vector = retriever.search("casamiento", "vector")
            self.assertEqual(vector["results"][0]["chunk_id"], self.expected)
            self.assertEqual(retriever.collection.count(), count)
            with self.assertRaises(ValueError):
                retriever.search("   ")

    def test_incomplete_index_rejected_before_api_call(self):
        with persistent_client(self.settings.chroma_path) as client:
            collection = client.get_collection(self.report["collection"], embedding_function=None)
            cid = collection.get(limit=1, include=[])["ids"][0]
            collection.delete(ids=[cid])
        factory = Mock(side_effect=AssertionError("No llamar al proveedor"))
        with self.assertRaisesRegex(ValueError, "incompleto"):
            HybridRetriever(self.settings, "sections", embedder_factory=factory)
        factory.assert_not_called()

    def test_owned_embedding_client_is_reused_and_closed(self):
        with patch("src.nubbix_assist.retrieval.OpenAIEmbedder") as constructor:
            embedder = constructor.return_value
            embedder.embed.return_value = EmbeddingBatch([[1.0, 0.0]], 4)
            with HybridRetriever(self.settings, "sections") as retriever:
                retriever.search("matrimonio")
                retriever.search("casamiento")
                constructor.assert_called_once()
                embedder.client.close.assert_not_called()
            embedder.client.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()

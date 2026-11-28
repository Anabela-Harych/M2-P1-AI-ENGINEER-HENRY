"""Verifica cálculos y controles del runner; no llama a proveedores."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from evals.retrieval_metrics import aggregate_metrics, retrieval_metrics
from evals.runner import QueryEmbeddingCache, load_dataset, run_retrieval
from ingest.corpus import PROJECT_ROOT
from src.nubbix_assist.embeddings import EmbeddingBatch


class MetricTests(unittest.TestCase):
    def test_known_metrics_and_empty_ranking(self):
        result = retrieval_metrics(["X", "A", "Y"], ["A", "B"])
        self.assertAlmostEqual(result["precision"], 1/3)
        self.assertEqual(result["recall"], 0.5)
        self.assertEqual(result["missing_ids"], ["B"])
        empty = retrieval_metrics([], ["A"])
        self.assertEqual((empty["precision"], empty["recall"]), (0, 0))
        for retrieved, expected in [(["A", "A"], ["A"]), (["A"], []), ([], ["A", "A"])]:
            with self.assertRaises(ValueError):
                retrieval_metrics(retrieved, expected)

    def test_macro_average_is_per_question(self):
        rows = [retrieval_metrics(["A"], ["A"]),
                retrieval_metrics(["A", "B", "X", "Y"], ["A", "B", "C", "D"])]
        macro = aggregate_metrics(rows)
        self.assertEqual(macro["questions"], 2)
        self.assertEqual(macro["macro_precision"], 0.75)
        self.assertEqual(macro["macro_recall"], 0.75)


class RunnerTests(unittest.TestCase):
    def test_current_dataset_and_query_cache(self):
        rows = load_dataset(PROJECT_ROOT / "evals/dataset.jsonl")
        self.assertEqual(len(rows), 30)
        self.assertEqual(sum(r["answerable"] for r in rows), 24)
        embedder = Mock()
        embedder.embed.return_value = EmbeddingBatch([[1.0, 0.0]], 8)
        cache = QueryEmbeddingCache(lambda: embedder)
        first = cache.embed(["Pregunta"])
        second = cache.embed(["Pregunta"])
        self.assertEqual(first.vectors, second.vectors)
        self.assertEqual((first.tokens_used, second.tokens_used), (8, 0))
        self.assertEqual((cache.api_calls, cache.tokens_used), (1, 8))
        embedder.embed.assert_called_once()

    def test_all_labels_checked_before_search(self):
        rows = [dict(question_id="Q1", answerable=True,
                     expected_chunks={"s1": ["A"]}, reviewed_strategies=["s1"])]
        first = SimpleNamespace(strategy_id="s1", chunks={"A": {}}, search=Mock())
        second = SimpleNamespace(strategy_id="s2", chunks={"B": {}}, search=Mock())
        with self.assertRaisesRegex(ValueError, "Falta etiquetado"):
            run_retrieval(rows, {"sections": first, "fixed_tokens": second})
        first.search.assert_not_called()
        second.search.assert_not_called()

    def test_out_of_scope_skipped_and_errors_not_hidden(self):
        question = dict(question_id="Q1", question="Pregunta", kind="directa",
                        answerable=True, expected_chunks={"s1": ["A"]},
                        reviewed_strategies=["s1"])
        outside = dict(question_id="OS1", answerable=False)
        retriever = SimpleNamespace(
            strategy_id="s1", chunks={"A": {}}, config=SimpleNamespace(top_k=5),
            collection=SimpleNamespace(name="test"), search=Mock(return_value=dict(
                api_tokens_this_query=0, results=[dict(chunk_id="A", source="test.md",
                score=1.0, bm25_rank=1, vector_rank=1)])))
        summaries, details = run_retrieval([question, outside], {"sections": retriever})
        self.assertEqual(summaries["sections"]["questions"], 1)
        self.assertEqual(summaries["sections"]["macro_recall"], 1)
        self.assertEqual(len(details), 1)
        retriever.search.assert_called_once_with("Pregunta", "hybrid")
        retriever.search.side_effect = ValueError("fallo del buscador")
        with self.assertRaisesRegex(ValueError, "fallo del buscador"):
            run_retrieval([question], {"sections": retriever})


if __name__ == "__main__":
    unittest.main()

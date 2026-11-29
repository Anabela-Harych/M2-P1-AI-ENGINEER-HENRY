"""Flujo común de CLI/UI: contexto, extras y errores con proveedores simulados."""

import unittest
from dataclasses import asdict
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.nubbix_assist.service import answer_question


class ChatServiceTests(unittest.TestCase):
    def setUp(self):
        self.settings = Mock()
        self.chunks = [dict(chunk_id="a", content="Diez días.", source="hr.md", score=.03)]
        self.response = dict(user_question="pregunta", system_answer="Diez días. [a]",
                             chunks_related=self.chunks)
        self.retriever_patch = patch("src.nubbix_assist.service.HybridRetriever")
        self.generator_patch = patch("src.nubbix_assist.service.OpenAIGenerator")
        self.retriever_class = self.retriever_patch.start()
        self.generator_class = self.generator_patch.start()
        self.addCleanup(self.retriever_patch.stop)
        self.addCleanup(self.generator_patch.stop)
        self.retriever = self.retriever_class.return_value.__enter__.return_value
        self.generator = self.generator_class.return_value.__enter__.return_value
        self.retriever.search.return_value = dict(results=self.chunks, score_type="rrf")
        self.generator.generate.return_value = SimpleNamespace(response=self.response, trace={"called_api": False})

    def test_base_keeps_public_contract_and_optional_trace_separate(self):
        result = answer_question("pregunta", settings=self.settings)
        self.retriever.search.assert_called_once_with("pregunta", result_limit=None)
        self.generator.generate.assert_called_once_with("pregunta", self.chunks)
        self.assertEqual(result.response, self.response)
        self.assertEqual(set(asdict(result)), {"retrieval", "generation", "response"})
        self.assertNotIn("retrieval", result.response)

    def test_invalid_input_does_not_open_clients(self):
        for question, mode in [(" ", "none"), ("pregunta", "invalid")]:
            with self.assertRaises(ValueError):
                answer_question(question, settings=self.settings, query_expansion=mode)
        self.retriever_class.assert_not_called()
        self.generator_class.assert_not_called()

    def test_rewrite_keeps_received_question_for_generation(self):
        with patch("src.nubbix_assist.query_rewriting.QueryRewriter") as constructor, \
                patch("src.nubbix_assist.query_rewriting.expanded_search") as search:
            rewriter = constructor.return_value.__enter__.return_value
            rewriter.model = "test-model"
            rewriter.prompt_hash = "test-hash"
            rewriter.rewrite.return_value = dict(rewritten="corregida", alternative="sinónimo")
            search.return_value = dict(results=self.chunks)
            result = answer_question("pregunta", settings=self.settings, query_expansion="rewrite")
        self.generator.generate.assert_called_once_with("pregunta", self.chunks)
        self.assertEqual(result.retrieval["rewrite_trace"]["rewritten"], "corregida")
        self.retriever.search.assert_not_called()

    def test_reranker_receives_pool_and_generator_receives_reordered_chunks(self):
        reordered = [dict(self.chunks[0], score=2.0)]
        with patch("src.nubbix_assist.reranking.CrossEncoderReranker") as constructor:
            constructor.return_value.rerank.return_value = (reordered, 12.0)
            result = answer_question("pregunta", settings=self.settings, rerank=True)
            constructor.return_value.rerank.assert_called_once_with("pregunta", self.chunks, 5)
        self.retriever.search.assert_called_once_with("pregunta", result_limit=10)
        self.generator.generate.assert_called_once_with("pregunta", reordered)
        self.assertEqual(result.retrieval["score_type"], "cross_encoder_logit")

    def test_provider_error_is_not_returned_as_honest_rejection(self):
        self.generator.generate.side_effect = ValueError("Salida inválida")
        with self.assertRaisesRegex(ValueError, "Salida inválida"):
            answer_question("pregunta", settings=self.settings)
        self.generator_class.return_value.__exit__.assert_called_once()
        self.retriever_class.return_value.__exit__.assert_called_once()


if __name__ == "__main__":
    unittest.main()

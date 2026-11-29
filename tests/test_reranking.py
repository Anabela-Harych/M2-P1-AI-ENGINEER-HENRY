"""EXTRA CREDIT: verifica orden, trazabilidad y rechazo de scores inválidos sin descargar modelos."""

import unittest
from unittest.mock import Mock

import numpy as np

from src.nubbix_assist.reranking import CrossEncoderReranker


class RerankingTests(unittest.TestCase):
    def setUp(self):
        self.reranker = CrossEncoderReranker.__new__(CrossEncoderReranker)
        self.reranker.tokenizer = Mock()
        token = Mock(ids=[1, 2], attention_mask=[1, 1], type_ids=[0, 0])
        self.reranker.tokenizer.encode_batch.return_value = [token, token]
        self.reranker.session = Mock()
        self.reranker.session.get_inputs.return_value = [Mock(name='unused')]
        self.reranker.session.get_inputs.return_value[0].name = 'input_ids'
        self.chunks = [dict(chunk_id='a', content='A', score=.03), dict(chunk_id='b', content='B', score=.02)]

    def test_reorders_and_preserves_rrf_without_mutation(self):
        self.reranker.session.run.return_value = [np.array([[-2.], [3.]])]
        results, elapsed = self.reranker.rerank('pregunta', self.chunks, 1)
        self.assertEqual(results[0]['chunk_id'], 'b')
        self.assertEqual(results[0]['rrf_score'], .02)
        self.assertEqual(results[0]['score'], 3.)
        self.assertEqual(self.chunks[1]['score'], .02)
        self.assertGreaterEqual(elapsed, 0)

    def test_nonfinite_score_is_error(self):
        self.reranker.session.run.return_value = [np.array([[np.nan], [1.]])]
        with self.assertRaises(ValueError):
            self.reranker.rerank('pregunta', self.chunks)

    def test_duplicate_ids_are_error(self):
        with self.assertRaises(ValueError):
            self.reranker.rerank('pregunta', [self.chunks[0], self.chunks[0]])


if __name__ == '__main__':
    unittest.main()

"""EXTRA CREDIT: valida fusión, deduplicación y ruido controlado sin APIs."""

import unittest
from unittest.mock import Mock

from evals.query_expansion_comparison import noisy_question
from src.nubbix_assist.query_rewriting import expanded_search
from src.nubbix_assist.retrieval import RetrievalConfig


class QueryRewritingTests(unittest.TestCase):
    def retriever(self):
        r = Mock(config=RetrievalConfig())
        r.search.side_effect = lambda q, **kwargs: dict(user_question=q, results=[
            dict(chunk_id=cid, content=cid, score=.03) for cid in
            ({'original':['a','b'], 'corregida':['b','c'], 'alternativa':['b','a']}[q])],
            score_type='rrf', api_tokens_this_query=3)
        return r

    def test_multi_query_fuses_and_keeps_original_question(self):
        r = self.retriever()
        result = expanded_search(r, 'original', dict(rewritten='corregida', alternative='alternativa'))
        self.assertEqual(result['results'][0]['chunk_id'], 'b')
        self.assertEqual(result['user_question'], 'original')
        self.assertEqual(result['api_tokens_this_query'], 9)
        self.assertEqual(len({c['chunk_id'] for c in result['results']}), 3)

    def test_duplicate_queries_search_once(self):
        r = self.retriever()
        expanded_search(r, 'original', dict(rewritten='original', alternative='original'))
        self.assertEqual(r.search.call_count, 1)

    def test_rewrite_does_not_search_original(self):
        r = self.retriever()
        result = expanded_search(r, 'original', dict(rewritten='corregida', alternative='alternativa'), 'rewrite')
        self.assertEqual(result['results'][0]['chunk_id'], 'b')
        self.assertEqual(r.search.call_args.args, ('corregida',))

    def test_noise_preserves_numbers_negation_and_enye(self):
        result = noisy_question('¿No tengo 20 días al año por vacaciones?')
        self.assertIn('no', result.split())
        self.assertIn('20', result.split())
        self.assertIn('año', result.split())
        self.assertIn('vacasiones', result.split())

    def test_invalid_limit_is_rejected_before_search(self):
        r = self.retriever()
        for limit in (0, -1, 11):
            with self.assertRaises(ValueError):
                expanded_search(r, 'original', dict(rewritten='corregida', alternative='alternativa'), result_limit=limit)
        r.search.assert_not_called()


if __name__ == '__main__':
    unittest.main()

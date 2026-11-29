"""Verifica el contrato del juez sin llamar a OpenAI."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from evals.groundedness import (
    ClaimVerdict, GroundednessJudge, JudgeOutput, SupportingQuote, validate_judgments)
from src.config import Settings


class JudgeTests(unittest.TestCase):
    def setUp(self):
        self.claims = [dict(text="10 días por matrimonio", citation_ids=["a"])]
        self.sources = [dict(chunk_id="a", content="Matrimonio: 10 días corridos.")]

    def test_supported_requires_literal_cited_evidence(self):
        output = JudgeOutput(judgments=[ClaimVerdict(claim_index=0, verdict="supported",
            explanation="Coincide", supporting_quotes=[SupportingQuote(
                chunk_id="a", quote="Matrimonio: 10 días corridos.")])])
        self.assertEqual(validate_judgments(self.claims, self.sources, output)["score"], 1)
        for cid, quote in [("fake", "Matrimonio"), ("a", "30 días")]:
            output.judgments[0].supporting_quotes = [SupportingQuote(chunk_id=cid, quote=quote)]
            with self.assertRaises(ValueError):
                validate_judgments(self.claims, self.sources, output)

    def test_uncertain_and_unsupported_are_not_supported(self):
        for verdict in ["uncertain", "unsupported"]:
            output = JudgeOutput(judgments=[ClaimVerdict(claim_index=0, verdict=verdict,
                explanation="Sin respaldo suficiente", supporting_quotes=[])])
            self.assertEqual(validate_judgments(self.claims, self.sources, output)["score"], 0)
        with self.assertRaises(ValueError):
            validate_judgments(self.claims, self.sources, JudgeOutput(judgments=[]))

    def test_refusal_is_not_perfect_groundedness_and_uses_no_api(self):
        settings = Settings("test-key", "", "gpt-6-luna", "", "openai", "test")
        with patch("evals.groundedness.OpenAI") as constructor:
            with GroundednessJudge(settings) as judge:
                result = judge.evaluate("Pregunta", [], [])
            self.assertIsNone(result["score"])
            self.assertFalse(result["called_api"])
            constructor.return_value.responses.parse.assert_not_called()

    def test_judge_only_sees_cited_sources_not_golden(self):
        settings = Settings("test-key", "", "gpt-6-luna", "", "openai", "test")
        output = JudgeOutput(judgments=[ClaimVerdict(claim_index=0, verdict="supported",
            explanation="Coincide", supporting_quotes=[SupportingQuote(chunk_id="a", quote="10 días")])])
        with patch("evals.groundedness.OpenAI") as constructor:
            constructor.return_value.responses.parse.return_value = SimpleNamespace(
                status="completed", output_parsed=output,
                usage=SimpleNamespace(input_tokens=10, output_tokens=5, total_tokens=15))
            with GroundednessJudge(settings) as judge:
                result = judge.evaluate("Pregunta", self.claims, self.sources)
            self.assertEqual(result["score"], 1)
            payload = constructor.return_value.responses.parse.call_args.kwargs["input"]
            self.assertNotIn("expected_answer", payload)
            self.assertIn("Matrimonio", payload)


if __name__ == "__main__":
    unittest.main()

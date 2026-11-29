"""Controla agregación, rechazo y reanudación de la evaluación completa."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from evals.generation_evaluation import evaluate_all, generation_metrics


def case(q, strategy, *_):
    yes = q["answerable"]
    return dict(question_id=q["question_id"], strategy=strategy,
                expected_answerable=yes, predicted_answerable=yes,
                groundedness=dict(score=0.5 if yes else None,
                                  supported_claims=1 if yes else 0, total_claims=2 if yes else 0),
                retrieval_metrics=dict(precision=1.0, recall=1.0) if yes else None)


class FullEvaluationTests(unittest.TestCase):
    def test_refusals_do_not_inflate_groundedness(self):
        yes = case(dict(question_id="Q", answerable=True), "s")
        no = case(dict(question_id="OS", answerable=False), "s")
        result = generation_metrics([yes, no])
        self.assertEqual(result["macro_groundedness"], 0.5)
        self.assertEqual(result["answers_with_claims"], 1)
        self.assertEqual(result["rejection_accuracy"], 1)
        yes["predicted_answerable"] = False
        yes["groundedness"] = dict(score=None, supported_claims=0, total_claims=0)
        result = generation_metrics([yes, no])
        self.assertIsNone(result["macro_groundedness"])
        self.assertEqual(result["false_rejections"], 1)
        self.assertEqual(result["answerable_response_rate"], 0)

    def test_checkpoint_resume_and_configuration_guard(self):
        rows = [dict(question_id="Q", answerable=True), dict(question_id="OS", answerable=False)]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.jsonl"
            with patch("evals.generation_evaluation.evaluate_case", side_effect=case):
                summaries, details = evaluate_all(rows, {"s": object()}, None, None,
                    path, {"version": 1}, workers=2)
            self.assertEqual(len(details), 2)
            self.assertEqual(summaries["s"]["generation"]["rejection_accuracy"], 1)
            with patch("evals.generation_evaluation.evaluate_case") as generate:
                resumed = evaluate_all(rows, {"s": object()}, None, None,
                    path, {"version": 1}, resume=True)
                generate.assert_not_called()
                self.assertEqual(resumed, (summaries, details))
            with self.assertRaises(ValueError):
                evaluate_all(rows, {"s": object()}, None, None, path, {"version": 2}, resume=True)

    def test_technical_error_does_not_become_correct_rejection(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch("evals.generation_evaluation.evaluate_case", side_effect=ValueError("fallo técnico")):
                with self.assertRaisesRegex(ValueError, "fallo técnico"):
                    evaluate_all([dict(question_id="OS", answerable=False)],
                        {"s": object()}, None, None, Path(tmp)/"checkpoint.jsonl", {}, workers=1)


if __name__ == "__main__":
    unittest.main()

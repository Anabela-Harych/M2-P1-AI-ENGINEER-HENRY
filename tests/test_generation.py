"""Contrato y citas del generador; llamadas OpenAI simuladas."""

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from pydantic import ValidationError

from src.config import Settings
from src.nubbix_assist.llm.schema import Claim, GeneratedAnswer, build_response
from src.nubbix_assist.llm.openai import OpenAIGenerator


class CitationTests(unittest.TestCase):
    def setUp(self):
        self.chunks = [dict(chunk_id="a", source="hr.md", section="Licencias",
                            content="Matrimonio: 10 días corridos.", score=0.03),
                       dict(chunk_id="b", source="it.md", section="VPN",
                            content="Usar VPN.", score=0.02)]

    def test_contract_and_only_cited_chunks(self):
        generated = GeneratedAnswer(answerable=True, refusal_reason="", claims=[
            Claim(text="Por matrimonio corresponden 10 días corridos.", citation_ids=["a"])])
        result = build_response("¿Matrimonio?", self.chunks, generated)
        self.assertEqual(set(result), {"user_question", "system_answer", "chunks_related"})
        self.assertEqual(result["user_question"], "¿Matrimonio?")
        self.assertIn("[a]", result["system_answer"])
        self.assertEqual(result["chunks_related"], [dict(
            chunk_id="a", source="hr.md", content="Matrimonio: 10 días corridos.", score=0.03)])

    def test_invalid_citations_and_inconsistent_answers_rejected(self):
        for generated in [
            GeneratedAnswer(answerable=True, claims=[Claim(text="Dato", citation_ids=["fake"])], refusal_reason=""),
            GeneratedAnswer(answerable=True, claims=[Claim(text="Dato [fake]", citation_ids=["a"])], refusal_reason=""),
            GeneratedAnswer(answerable=True, claims=[], refusal_reason=""),
            GeneratedAnswer(answerable=False, claims=[Claim(text="Dato", citation_ids=["a"])], refusal_reason="Falta"),
            GeneratedAnswer(answerable=True, claims=[Claim(text="Dato", citation_ids=["a", "a"])], refusal_reason=""),
        ]:
            with self.assertRaises(ValueError):
                build_response("Pregunta", self.chunks, generated)
        with self.assertRaises(ValidationError):
            Claim(text="Dato sin citas", citation_ids=[])

    def test_rejection_has_no_sources(self):
        generated = GeneratedAnswer(answerable=False, claims=[], refusal_reason="Falta información")
        result = build_response("¿Estacionamiento?", self.chunks, generated)
        self.assertEqual(result["chunks_related"], [])
        self.assertIn("documentación disponible", result["system_answer"])


class OpenAIAdapterTests(unittest.TestCase):
    def setUp(self):
        self.settings = Settings("test-key", "", "gpt-6-luna", "", "openai", "text-embedding-3-small")
        self.chunks = [dict(chunk_id="a", source="hr.md", section="Licencias",
                            content="Matrimonio: 10 días corridos.", score=0.03)]

    def test_schema_usage_and_client_close(self):
        with patch("src.nubbix_assist.llm.openai.OpenAI") as constructor:
            client = constructor.return_value
            client.responses.parse.return_value = SimpleNamespace(
                status="completed", output_parsed=GeneratedAnswer(answerable=True, claims=[Claim(
                    text="10 días corridos.", citation_ids=["a"])], refusal_reason=""),
                usage=SimpleNamespace(input_tokens=20, output_tokens=13, total_tokens=33))
            with OpenAIGenerator(self.settings) as generator:
                result = generator.generate("¿Matrimonio?", self.chunks)
            self.assertEqual(result.trace["usage"]["total_tokens"], 33)
            self.assertEqual(result.trace["model"], "gpt-6-luna")
            kwargs = client.responses.parse.call_args.kwargs
            self.assertIn("Matrimonio: 10 días corridos.", kwargs["input"])
            self.assertEqual(kwargs["text_format"], GeneratedAnswer)
            self.assertFalse(kwargs["store"])
            client.close.assert_called_once()

    def test_empty_context_does_not_call_openai(self):
        with patch("src.nubbix_assist.llm.openai.OpenAI") as constructor:
            with OpenAIGenerator(self.settings) as generator:
                result = generator.generate("Pregunta", [])
            constructor.return_value.responses.parse.assert_not_called()
            self.assertFalse(result.trace["called_api"])
            self.assertEqual(result.response["chunks_related"], [])

    def test_truncated_response_not_published_as_rejection(self):
        with patch("src.nubbix_assist.llm.openai.OpenAI") as constructor:
            constructor.return_value.responses.parse.return_value = SimpleNamespace(
                status="incomplete", output_parsed=None)
            with OpenAIGenerator(self.settings) as generator:
                with self.assertRaisesRegex(ValueError, "no completó"):
                    generator.generate("Pregunta", self.chunks)


if __name__ == "__main__":
    unittest.main()

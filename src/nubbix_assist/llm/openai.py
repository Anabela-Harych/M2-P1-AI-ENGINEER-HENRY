"""Generación OpenAI con salida estructurada y citas rastreables."""

import json
from pathlib import Path

import yaml
from openai import OpenAI

from ingest.corpus import PROJECT_ROOT, digest
from src.nubbix_assist.llm.schema import GeneratedAnswer, GenerationResult, build_response


class OpenAIGenerator:
    """Usa prompt externo y esquema estricto; no recibe respuestas del golden."""
    def __init__(self, settings, prompt_path: Path | None = None):
        settings.validate_generation()
        self.model = settings.openai_model
        path = prompt_path or PROJECT_ROOT / "prompts/generation.yaml"
        raw = path.read_bytes()
        self.prompt_hash = digest(raw)
        self.prompt = yaml.safe_load(raw.decode("utf-8"))
        if (not isinstance(self.prompt, dict) or
                not isinstance(self.prompt.get("system_instruction"), str) or
                not self.prompt["system_instruction"].strip()):
            raise ValueError("Prompt de generación inválido")
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=60, max_retries=0)

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def generate(self, question: str, chunks: list[dict]) -> GenerationResult:
        """Genera desde el contexto o rechaza sin API cuando no hay fragmentos."""
        if not question.strip():
            raise ValueError("La pregunta no puede estar vacía")
        if not chunks:
            generated = GeneratedAnswer(answerable=False, claims=[],
                                        refusal_reason="No se recuperaron chunks")
            return GenerationResult(build_response(question, chunks, generated),
                                    dict(model=self.model, called_api=False,
                                         prompt_sha256=self.prompt_hash,
                                         generated=generated.model_dump(), usage={}))
        context = [dict(chunk_id=c["chunk_id"], source=c["source"],
                        section=c["section"], content=c["content"]) for c in chunks]
        result = self.client.responses.parse(
            model=self.model,
            instructions=self.prompt["system_instruction"],
            input=json.dumps(dict(user_question=question, retrieved_chunks=context),
                             ensure_ascii=False),
            text_format=GeneratedAnswer,
            max_output_tokens=self.prompt["max_output_tokens"],
            reasoning={"effort": self.prompt["reasoning_effort"]},
            store=False,
        )
        if result.status != "completed" or result.output_parsed is None:
            raise ValueError("OpenAI no completó una respuesta estructurada: revisar bloqueo o límite de salida")
        generated = result.output_parsed
        response = build_response(question, chunks, generated)
        usage = result.usage
        return GenerationResult(response, dict(
            provider="openai", model=self.model, called_api=True,
            prompt_sha256=self.prompt_hash, generated=generated.model_dump(),
            usage={name: getattr(usage, name, None) for name in
                   ("input_tokens", "output_tokens", "total_tokens")}))

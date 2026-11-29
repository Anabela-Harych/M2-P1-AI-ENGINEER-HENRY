"""Juez de respaldo de afirmaciones contra sus fuentes citadas.

Evalúa solo afirmaciones generadas, sin acceso al golden ni a otras fuentes.
Exige citas textuales verificables para supported y calcula respaldadas/total.
Rechazos sin afirmaciones tienen score=None, no un 100 % automático.
Usa una llamada OpenAI separada del generador y guarda modelo, prompt y consumo.
"""

import json
from pathlib import Path
from typing import Literal

import yaml
from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field

from ingest.corpus import PROJECT_ROOT, digest


class SupportingQuote(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    chunk_id: str
    quote: str = Field(min_length=1)


class ClaimVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    claim_index: int = Field(ge=0)
    verdict: Literal["supported", "unsupported", "uncertain"]
    explanation: str = Field(min_length=1)
    supporting_quotes: list[SupportingQuote]


class JudgeOutput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    judgments: list[ClaimVerdict]


def validate_judgments(claims: list[dict], sources: list[dict], output: JudgeOutput) -> dict:
    """Valida índices y citas literales; no sustituye el juicio semántico del modelo."""
    indices = [j.claim_index for j in output.judgments]
    if sorted(indices) != list(range(len(claims))):
        raise ValueError("El juez omitió o duplicó afirmaciones")
    chunks = {c["chunk_id"]: c for c in sources}
    for j in output.judgments:
        allowed = set(claims[j.claim_index]["citation_ids"])
        if j.verdict == "supported" and not j.supporting_quotes:
            raise ValueError("Supported requiere al menos una cita literal")
        for q in j.supporting_quotes:
            if (q.chunk_id not in allowed or q.chunk_id not in chunks or
                    not q.quote.strip() or q.quote not in chunks[q.chunk_id]["content"]):
                raise ValueError("El juez devolvió una cita inexistente o ajena a la afirmación")
    supported = sum(j.verdict == "supported" for j in output.judgments)
    return dict(score=supported / len(claims) if claims else None,
                supported_claims=supported, total_claims=len(claims),
                judgments=[j.model_dump() for j in sorted(output.judgments, key=lambda j: j.claim_index)])


class GroundednessJudge:
    def __init__(self, settings, prompt_path: Path | None = None):
        self.model = settings.judge_model or settings.openai_model
        if not settings.openai_api_key or not self.model:
            raise ValueError("Configurar OPENAI_API_KEY y JUDGE_MODEL")
        path = prompt_path or PROJECT_ROOT / "prompts/groundedness.yaml"
        raw = path.read_bytes()
        self.prompt_hash = digest(raw)
        self.prompt = yaml.safe_load(raw.decode("utf-8"))
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=60, max_retries=0)

    def close(self):
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def evaluate(self, question: str, claims: list[dict], sources: list[dict]) -> dict:
        if not claims:
            return dict(score=None, supported_claims=0, total_claims=0,
                        judgments=[], called_api=False, model=self.model,
                        prompt_sha256=self.prompt_hash, usage={})
        by_id = {c["chunk_id"]: c for c in sources}
        payload = []
        for i, claim in enumerate(claims):
            if not claim["citation_ids"] or any(cid not in by_id for cid in claim["citation_ids"]):
                raise ValueError("La afirmación tiene citas inválidas antes de llamar al juez")
            payload.append(dict(claim_index=i, text=claim["text"], cited_chunks=[
                dict(chunk_id=cid, content=by_id[cid]["content"])
                for cid in claim["citation_ids"]]))
        result = self.client.responses.parse(
            model=self.model, instructions=self.prompt["system_instruction"],
            input=json.dumps(dict(question=question, claims=payload), ensure_ascii=False),
            text_format=JudgeOutput, max_output_tokens=self.prompt["max_output_tokens"],
            reasoning={"effort": self.prompt["reasoning_effort"]}, store=False)
        if result.status != "completed" or result.output_parsed is None:
            raise ValueError("El juez no completó una evaluación estructurada")
        return dict(**validate_judgments(claims, sources, result.output_parsed),
                    called_api=True, model=self.model, prompt_sha256=self.prompt_hash,
                    usage={name: getattr(result.usage, name, None) for name in
                           ("input_tokens", "output_tokens", "total_tokens")})

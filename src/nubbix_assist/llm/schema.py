"""Esquema interno y contrato público con citas verificadas."""

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field



# Una afirmación factual y los IDs del contexto que el modelo cita.
class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str = Field(min_length=1)
    citation_ids: list[str] = Field(min_length=1)


# Salida interna del LLM; el cliente recibe el JSON construido posteriormente.
class GeneratedAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    answerable: bool
    claims: list[Claim]
    refusal_reason: str


@dataclass(frozen=True)
class GenerationResult:
    """Separa el contrato público de la traza de auditoría y consumo."""
    response: dict
    trace: dict


def build_response(question: str, chunks: list[dict], generated: GeneratedAnswer) -> dict:
    """Valida consistencia e IDs, inserta citas y adjunta solo sus fuentes reales.

    La pertenencia de un ID no demuestra respaldo semántico; eso lo evalúa el juez.
    """
    ids = [c["chunk_id"] for c in chunks]
    if len(ids) != len(set(ids)):
        raise ValueError("El contexto contiene IDs duplicados")
    available = set(ids)
    cited = set()
    if generated.answerable:
        if not generated.claims or generated.refusal_reason.strip():
            raise ValueError("Respuesta inconsistente: requiere afirmaciones y sin rechazo")
        sentences = []
        for claim in generated.claims:
            text = claim.text.strip()
            if not text or "[" in text or "]" in text:
                raise ValueError("Una afirmación debe tener texto sin citas inline")
            if len(claim.citation_ids) != len(set(claim.citation_ids)):
                raise ValueError("Una afirmación repite IDs de citas")
            if any(cid not in available for cid in claim.citation_ids):
                raise ValueError("El modelo citó un ID que no pertenece al contexto recuperado")
            cited.update(claim.citation_ids)
            sentences.append(text + " " + " ".join(f"[{cid}]" for cid in claim.citation_ids))
        answer = " ".join(sentences)
    else:
        if generated.claims or not generated.refusal_reason.strip():
            raise ValueError("Rechazo inconsistente: debe indicar un motivo y no afirmar políticas")
        # No se publica un motivo libre que pueda introducir afirmaciones sin citas.
        answer = "No encuentro una respuesta a esa pregunta en la documentación disponible."
    related = [dict(chunk_id=c["chunk_id"], source=c["source"],
                    content=c["content"], score=c["score"])
               for c in chunks if c["chunk_id"] in cited]
    return dict(user_question=question, system_answer=answer, chunks_related=related)


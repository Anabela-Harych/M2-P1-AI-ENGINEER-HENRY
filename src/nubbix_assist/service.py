"""Flujo compartido por CLI y UI: recuperar contexto, generar y devolver evidencia.

La presentación queda fuera de este módulo: no imprime, no escribe trazas y no
depende de Streamlit. El índice debe existir; consultar nunca ejecuta la ingesta.
"""

from dataclasses import dataclass

from src.config import Settings, load_settings
from src.nubbix_assist.llm.openai import OpenAIGenerator
from src.nubbix_assist.retrieval import HybridRetriever, RetrievalConfig


@dataclass(frozen=True)
class ChatResult:
    """Respuesta pública y detalles internos para una traza opcional."""

    retrieval: dict
    generation: dict
    response: dict


def answer_question(question: str, strategy: str = "sections", *,
                    settings: Settings | None = None, config: RetrievalConfig | None = None,
                    rerank: bool = False, query_expansion: str = "none") -> ChatResult:
    """Ejecuta un turno RAG; los extras son explícitos y están apagados por defecto.

    Conserva la pregunta recibida para responder y citar, incluso si se generan
    variantes solo para buscar. Los errores se propagan a la interfaz que llamó.
    """
    if not question.strip():
        raise ValueError("La pregunta no puede estar vacía")
    if query_expansion not in {"none", "rewrite", "multi_query"}:
        raise ValueError("Modo de expansión inválido")
    settings = settings or load_settings()
    config = config or RetrievalConfig()
    settings.validate_generation()

    with OpenAIGenerator(settings) as generator:
        with HybridRetriever(settings, strategy, config=config) as retriever:
            # EXTRA CREDIT: ampliar el pool solo si se reordena después.
            pool_limit = config.candidates if rerank else None
            if query_expansion == "none":
                retrieval = retriever.search(question, result_limit=pool_limit)
            else:
                # EXTRA CREDIT: importación local; el flujo base no usa el reformulador.
                from src.nubbix_assist.query_rewriting import QueryRewriter, expanded_search

                with QueryRewriter(settings) as rewriter:
                    variants = rewriter.rewrite(question)
                    retrieval = expanded_search(retriever, question, variants,
                                                query_expansion, pool_limit)
                    retrieval["rewrite_trace"] = dict(
                        variants, model=rewriter.model, prompt_sha256=rewriter.prompt_hash)

        if rerank:
            # EXTRA CREDIT: el cross-encoder solo ordena los candidatos recuperados.
            from src.nubbix_assist.reranking import CrossEncoderReranker, MODEL_ID, REVISION

            retrieval["results"], elapsed = CrossEncoderReranker().rerank(
                question, retrieval["results"], config.top_k)
            retrieval.update(score_type="cross_encoder_logit", reranking_ms=elapsed,
                             reranker_model=MODEL_ID, reranker_revision=REVISION)

        generated = generator.generate(question, retrieval["results"])
    return ChatResult(retrieval, generated.trace, generated.response)

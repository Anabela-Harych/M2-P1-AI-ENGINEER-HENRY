"""EXTRA CREDIT: query rewriting y multi-query, sin cambiar la pregunta pública."""

import json
from time import perf_counter

from openai import OpenAI
from pydantic import BaseModel, ConfigDict, Field
import yaml

from ingest.corpus import PROJECT_ROOT, digest
from src.nubbix_assist.retrieval import reciprocal_rank_fusion


# Dos formas de buscar la misma intención; nunca una respuesta documental.
class QueryVariants(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    rewritten: str = Field(min_length=1, max_length=1500)
    alternative: str = Field(min_length=1, max_length=1500)


class QueryRewriter:
    """Reformula solo la pregunta: no recibe corpus, hechos esperados ni etiquetas."""
    def __init__(self, settings):
        settings.validate_generation()
        self.model = settings.openai_model
        raw = (PROJECT_ROOT / 'prompts/query_rewriting.yaml').read_bytes()
        self.prompt_hash = digest(raw)
        self.prompt = yaml.safe_load(raw)
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=60, max_retries=0)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.client.close()

    def rewrite(self, question):
        """Devuelve variantes estructuradas con consumo y latencia de la llamada."""
        if not question.strip():
            raise ValueError('La pregunta no puede estar vacía')
        started = perf_counter()
        result = self.client.responses.parse(model=self.model, instructions=self.prompt['system_instruction'],
            input=json.dumps({'question': question}, ensure_ascii=False), text_format=QueryVariants,
            max_output_tokens=self.prompt['max_output_tokens'],
            reasoning={'effort': self.prompt['reasoning_effort']}, store=False)
        if result.status != 'completed' or result.output_parsed is None:
            raise ValueError('La reformulación no terminó con una salida estructurada válida')
        variants = result.output_parsed.model_dump()
        if any(not text.strip() for text in variants.values()):
            raise ValueError('Reformulación vacía')
        return dict(**variants, elapsed_ms=(perf_counter() - started) * 1000,
                    usage={key: getattr(result.usage, key, 0) for key in ('input_tokens', 'output_tokens', 'total_tokens')})


def expanded_search(retriever, question, variants, mode='multi_query', result_limit=None):
    """EXTRA CREDIT: multi-query fusiona rankings híbridos con RRF de igual peso."""
    if mode not in {'rewrite', 'multi_query'}:
        raise ValueError('Modo de expansión inválido')
    queries = ([variants['rewritten']] if mode == 'rewrite'
               else [question, variants['rewritten'], variants['alternative']])
    queries = list(dict.fromkeys(q.strip() for q in queries))
    if not all(queries):
        raise ValueError('Consulta expandida vacía')
    limit = retriever.config.top_k if result_limit is None else result_limit
    if not 0 < limit <= retriever.config.candidates:
        raise ValueError('El límite expandido debe estar entre 1 y candidates')
    # Pool igual por consulta; fusión posterior y corte final en el mismo top_k.
    searches = [retriever.search(q, result_limit=retriever.config.candidates) for q in queries]
    if mode == 'rewrite':
        response = dict(searches[0], results=searches[0]['results'][:limit])
    else:
        chunks = {c['chunk_id']: c for search in searches for c in search['results']}
        rankings = [[c['chunk_id'] for c in search['results']] for search in searches]
        ranked = reciprocal_rank_fusion(rankings, retriever.config.rrf_constant)
        results = [dict(chunks[item['chunk_id']],
                        hybrid_score=chunks[item['chunk_id']]['score'], score=item['score'])
                   for item in ranked[:limit]]
        response = dict(searches[0], results=results, score_type='multi_query_rrf')
    response.update(user_question=question, expansion_mode=mode, expanded_queries=queries,
                    top_k=limit, api_tokens_this_query=sum(s['api_tokens_this_query'] for s in searches))
    return response

"""Integración completa por CLI, sin API real: corpus -> índice -> búsqueda -> JSON.

Se usan archivos reales, ambos chunkers, embeddings adaptados, Chroma temporal,
BM25, RRF, servicio y validación de citas. Solo se simulan las respuestas del SDK
OpenAI: no mide calidad del modelo ni sustituye evals o pruebas reales de la UI.
"""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from ingest.ingest import main as ingest_cli
from src.config import Settings
from src.nubbix_assist.chat import main as chat_cli
from src.nubbix_assist.llm.schema import Claim, GeneratedAnswer
from src.nubbix_assist.vector_store import persistent_client


class FullFlowTests(unittest.TestCase):
    def test_both_strategies_answer_and_reject_without_reindexing(self):
        def embed_response(*, input, **kwargs):
            # Vectores deterministas de prueba; no representan un modelo semántico.
            data = [SimpleNamespace(index=i, embedding=[1., 0.] if 'matrimonio' in text.lower()
                                    else [0., 1.]) for i, text in enumerate(input)]
            return SimpleNamespace(data=data, usage=SimpleNamespace(total_tokens=len(input)))

        def generation_response(*, input, **kwargs):
            payload = json.loads(input)
            if 'acumulan' in payload['user_question']:
                parsed = GeneratedAnswer(answerable=False, claims=[], refusal_reason='Falta esa regla en el corpus.')
            else:
                chunk = next(c for c in payload['retrieved_chunks']
                             if 'Matrimonio: 10 días corridos.' in c['content'])
                parsed = GeneratedAnswer(answerable=True, refusal_reason='', claims=[
                    Claim(text='Corresponden 10 días corridos por matrimonio.', citation_ids=[chunk['chunk_id']])])
            return SimpleNamespace(status='completed', output_parsed=parsed,
                                   usage=SimpleNamespace(input_tokens=10, output_tokens=10, total_tokens=20))

        with tempfile.TemporaryDirectory(prefix='nubbix_flow_test_') as folder, \
                patch('src.nubbix_assist.embeddings.OpenAI') as embedding_sdk, \
                patch('src.nubbix_assist.llm.openai.OpenAI') as generation_sdk:
            embedding_sdk.return_value.embeddings.create.side_effect = embed_response
            generation_sdk.return_value.responses.parse.side_effect = generation_response
            settings = Settings(openai_api_key='test-key', gemini_api_key='',
                openai_model='test-generator', gemini_model='', embedding_provider='openai',
                embedding_model='test-embedding', chroma_path=Path(folder) / 'chroma')
            for strategy, size, overlap, expected_count in [('sections', 200, 0, 18), ('fixed_tokens', 120, 24, 24)]:
                with self.subTest(strategy=strategy):
                    # Comando completo de ingesta, incluidos JSONL, reporte y Chroma temporal.
                    ingestion_output = io.StringIO()
                    arguments = ['ingest', '--strategy', strategy, '--max-tokens', str(size),
                                 '--overlap-tokens', str(overlap), '--index',
                                 '--output-dir', str(Path(folder) / 'chunks')]
                    with patch('src.config.load_settings', return_value=settings), \
                            patch.object(sys, 'argv', arguments), contextlib.redirect_stdout(ingestion_output):
                        ingest_cli()
                    ingestion_report = json.loads(ingestion_output.getvalue())
                    chunks = [json.loads(line) for line in
                              Path(ingestion_report['output']).read_text(encoding='utf-8').splitlines()]
                    indexed = ingestion_report['index']
                    self.assertEqual(indexed['new_embeddings'], expected_count)
                    self.assertEqual(len(chunks), expected_count)
                    ids = {c['chunk_id'] for c in chunks}
                    for question, answerable in [('¿Cuántos días tengo por matrimonio?', True),
                                                ('¿Se acumulan las vacaciones no utilizadas?', False)]:
                        output = io.StringIO()
                        with patch('src.nubbix_assist.service.load_settings', return_value=settings), \
                                patch.object(sys, 'argv', ['chat', '--question', question, '--strategy', strategy]), \
                                contextlib.redirect_stdout(output):
                            chat_cli()
                        response = json.loads(output.getvalue())
                        self.assertEqual(set(response), {'user_question', 'system_answer', 'chunks_related'})
                        self.assertEqual(response['user_question'], question)
                        if answerable:
                            self.assertIn('10 días corridos', response['system_answer'])
                            self.assertTrue(response['chunks_related'])
                            for cited in response['chunks_related']:
                                self.assertIn(cited['chunk_id'], ids)
                                actual = next(c for c in chunks if c['chunk_id'] == cited['chunk_id'])
                                self.assertEqual(cited['source'], actual['source'])
                                self.assertEqual(cited['content'], actual['content'])
                        else:
                            self.assertEqual(response['chunks_related'], [])
                            self.assertIn('No encuentro una respuesta', response['system_answer'])
                    with persistent_client(settings.chroma_path) as client:
                        self.assertEqual(client.get_collection(indexed['collection'], embedding_function=None).count(), expected_count)
            # Dos lotes de ingesta y cuatro preguntas: no hubo una segunda ingesta al consultar.
            self.assertEqual(embedding_sdk.return_value.embeddings.create.call_count, 6)
            self.assertEqual(generation_sdk.return_value.responses.parse.call_count, 4)


if __name__ == '__main__':
    unittest.main()

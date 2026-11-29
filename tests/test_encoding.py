"""Previene UTF-8 inválido y mojibake en código, documentos y datos de entrega."""

from pathlib import Path
import re
import unittest

from ingest.corpus import PROJECT_ROOT


def project_text_files():
    """Revisa archivos del proyecto, excluyendo entornos, índices y pesos binarios."""
    suffixes = {'.py', '.md', '.yaml', '.txt', '.json', '.jsonl'}
    roots = ['src', 'ingest', 'evals', 'tests', 'docs', 'prompts', 'data/corpus', 'data/chunks']
    paths = {PROJECT_ROOT / 'README.md', PROJECT_ROOT / '.env.example'}
    paths.update(PROJECT_ROOT.glob('requirements*.txt'))
    for root in roots:
        paths.update(p for p in (PROJECT_ROOT / root).rglob('*')
                     if p.is_file() and p.suffix in suffixes and '__pycache__' not in p.parts)
    return sorted(paths)


class EncodingTests(unittest.TestCase):
    def test_project_text_decodes_as_utf8(self):
        for path in project_text_files():
            with self.subTest(path=str(path.relative_to(PROJECT_ROOT))):
                path.read_bytes().decode('utf-8-sig', errors='strict')

    def test_no_replacement_characters_or_common_mojibake(self):
        # Patrones escapados: la propia prueba no incorpora caracteres corruptos.
        suspect = re.compile(r'\ufffd|\u00c3[\u0080-\u00bf]|\u00c2[\u0080-\u00bf]|\u00e2\u20ac[\u0080-\uffff]')
        for path in project_text_files():
            with self.subTest(path=str(path.relative_to(PROJECT_ROOT))):
                self.assertIsNone(suspect.search(path.read_text(encoding='utf-8-sig')))


if __name__ == '__main__':
    unittest.main()

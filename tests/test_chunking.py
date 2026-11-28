"""Controles de integridad del chunking; no sustituyen la suite de evals RAG."""

import json
import unittest

from ingest.chunking import ChunkingConfig, chunk_document
from ingest.corpus import Document, PROJECT_ROOT, digest, load_corpus


class ChunkingTests(unittest.TestCase):
    def test_corpus_traceability_and_minimum(self):
        documents, fingerprint = load_corpus(PROJECT_ROOT / "data/corpus")
        rows = [json.loads(line) for line in
                (PROJECT_ROOT / "evals/dataset.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(all(r["corpus_fingerprint"] == fingerprint for r in rows))
        counts = []
        for config in (ChunkingConfig("sections", 200),
                       ChunkingConfig("fixed_tokens", 120, 24)):
            all_chunks = []
            for doc in documents:
                chunks = chunk_document(doc, config, fingerprint)
                self.assertEqual(chunks, chunk_document(doc, config, fingerprint))
                covered = set()
                for chunk in chunks:
                    a, b = chunk["start_char"], chunk["end_char"]
                    self.assertEqual(doc.text[a:b], chunk["content"])
                    self.assertLessEqual(chunk["token_count"], config.max_tokens)
                    self.assertTrue(chunk["section"])
                    covered.update(range(a, b))
                self.assertTrue(all(i in covered for i, c in enumerate(doc.text) if not c.isspace()))
                all_chunks.extend(chunks)
            self.assertEqual(len({c["chunk_id"] for c in all_chunks}), len(all_chunks))
            counts.append(len(all_chunks))
        self.assertGreaterEqual(max(counts), 20)

    def test_unicode_round_trip_and_section_boundaries(self):
        text = "# Política\n\n## Primera\n" + "Matrimonio, ñ y café 🙂. " * 40 + "\n## Segunda\nFin.\n"
        doc = Document("example.md", text, digest(text.encode("utf-8")))
        chunks = chunk_document(doc, ChunkingConfig("sections", 30), "test")
        self.assertEqual("".join(c["content"] for c in chunks), text)
        self.assertTrue(all(" | " not in c["section"] for c in chunks))
        fixed = chunk_document(doc, ChunkingConfig("fixed_tokens", 30, 6), "test")
        self.assertTrue(any(b["start_char"] < a["end_char"] for a, b in zip(fixed, fixed[1:])))
        self.assertTrue(all(c["content"] == text[c["start_char"]:c["end_char"]] for c in fixed))

    def test_invalid_parameters(self):
        for args in (("fixed_tokens", 0, 0), ("fixed_tokens", 20, 20),
                     ("sections", 200, 10), ("unknown", 120, 0)):
            with self.assertRaises(ValueError):
                ChunkingConfig(*args)


if __name__ == "__main__":
    unittest.main()

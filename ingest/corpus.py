"""Lectura reproducible del corpus, compatible con las evidencias del dataset."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def stable_hash(value: object) -> str:
    return digest(json.dumps(value, ensure_ascii=False, sort_keys=True,
                             separators=(",", ":")).encode("utf-8"))


@dataclass(frozen=True)
class Document:
    source: str
    text: str
    source_sha256: str


def load_corpus(directory: Path) -> tuple[list[Document], str]:
    paths = sorted(directory.glob("*.md"))
    if not paths:
        raise ValueError(f"No hay documentos Markdown en {directory}")
    documents = []
    for path in paths:
        source = path.resolve().relative_to(PROJECT_ROOT).as_posix()
        text = path.read_text(encoding="utf-8-sig")
        if not text.strip():
            raise ValueError(f"Documento vacío: {source}")
        documents.append(Document(source, text, digest(path.read_bytes())))
    manifest = [dict(source=d.source, source_sha256=d.source_sha256) for d in documents]
    return documents, stable_hash(manifest)

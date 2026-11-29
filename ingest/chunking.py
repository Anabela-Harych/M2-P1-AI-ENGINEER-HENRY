"""Dos estrategias locales, con offsets de caracteres y límites UTF-8 seguros."""

import re
from dataclasses import asdict, dataclass

import tiktoken

from ingest.corpus import Document, stable_hash


@dataclass(frozen=True)
class ChunkingConfig:
    """Define corte y solapamiento; su hash identifica el etiquetado por estrategia."""
    strategy: str
    max_tokens: int
    overlap_tokens: int = 0
    encoding: str = "cl100k_base"
    version: int = 1

    def __post_init__(self):
        if self.strategy not in {"sections", "fixed_tokens"}:
            raise ValueError("Estrategia inválida")
        if self.max_tokens <= 0 or not 0 <= self.overlap_tokens < self.max_tokens:
            raise ValueError("Se requiere max_tokens > overlap_tokens >= 0")
        if self.strategy == "sections" and self.overlap_tokens:
            raise ValueError("La estrategia por secciones no usa overlap")

    @property
    def strategy_id(self) -> str:
        return stable_hash(asdict(self))


def section_spans(text: str) -> list[tuple[int, int, str]]:
    """Delimita secciones Markdown y conserva título y preámbulo en la primera."""
    headings = list(re.finditer(r"^##[ \t]+(.+)$", text, re.MULTILINE))
    if not headings:
        return [(0, len(text), "Documento completo")]
    # El título y el preámbulo permanecen en el primer chunk; no se pierde texto.
    return [(0 if i == 0 else h.start(),
             headings[i + 1].start() if i + 1 < len(headings) else len(text),
             h.group(1).strip()) for i, h in enumerate(headings)]


def token_windows(text: str, config: ChunkingConfig):
    """Devuelve intervalos de caracteres; no corta bytes dentro de una letra.

    El overlap es nominal: puede ajustarse por límites Unicode. La longitud
    del texto re-tokenizado se comprueba antes de emitir cada ventana.
    """
    enc = tiktoken.get_encoding(config.encoding)
    tokens = enc.encode(text, disallowed_special=())
    raw = text.encode("utf-8")
    offsets = [0]
    for token in tokens:
        offsets.append(offsets[-1] + len(enc.decode_single_token_bytes(token)))
    char_at_byte = {0: 0}
    byte = 0
    for char, value in enumerate(text, 1):
        byte += len(value.encode("utf-8"))
        char_at_byte[byte] = char
    valid = {i for i, offset in enumerate(offsets) if offset in char_at_byte}
    start = 0
    while start < len(tokens):
        end = min(start + config.max_tokens, len(tokens))
        while end > start:
            if end in valid:
                content = raw[offsets[start]:offsets[end]].decode("utf-8")
                if len(enc.encode(content, disallowed_special=())) <= config.max_tokens:
                    break
            end -= 1
        if end == start:
            raise ValueError("El tamaño es demasiado pequeño para un corte Unicode seguro")
        yield char_at_byte[offsets[start]], char_at_byte[offsets[end]]
        if end == len(tokens):
            break
        next_start = max(start + 1, end - config.overlap_tokens)
        while next_start not in valid:
            next_start += 1
        start = min(next_start, end)


def chunk_document(document: Document, config: ChunkingConfig,
                   corpus_fingerprint: str) -> list[dict]:
    """Genera contenido, intervalos e IDs trazables para una única fuente."""
    sections = section_spans(document.text)
    ranges = []
    if config.strategy == "fixed_tokens":
        ranges.extend(token_windows(document.text, config))
    else:
        for start, end, _ in sections:
            ranges.extend((start + a, start + b)
                          for a, b in token_windows(document.text[start:end], config))
    enc = tiktoken.get_encoding(config.encoding)
    chunks = []
    for start, end in ranges:
        content = document.text[start:end]
        if not content.strip():
            continue
        names = [name for a, b, name in sections if a < end and start < b]
        identity = dict(source=document.source, source_sha256=document.source_sha256,
                        strategy_id=config.strategy_id, start_char=start, end_char=end)
        chunks.append(dict(
            chunk_id=stable_hash(identity), **identity, content=content,
            section=" | ".join(names), strategy=config.strategy,
            token_count=len(enc.encode(content, disallowed_special=())),
            corpus_fingerprint=corpus_fingerprint,
        ))
    return chunks

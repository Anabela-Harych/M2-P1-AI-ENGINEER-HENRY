"""EXTRA CREDIT: cross-encoder multilingüe ONNX local, separado del pipeline base."""

import argparse
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

from ingest.corpus import PROJECT_ROOT

MODEL_ID = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
REVISION = "1427fd652930e4ba29e8149678df786c240d8825"
MODEL_FILE = "onnx/model_quint8_avx2.onnx"
MODEL_SHA256 = "6c2513767fb63d008a4377bef7a7a3555433d9436342bb53e35a3a72ffc52d4b"
MODEL_DIR = PROJECT_ROOT / "data/models/mmarco-cross-encoder"


def download_model():
    """EXTRA CREDIT: descarga explícita y fijada; nunca al importar o consultar."""
    import urllib.request
    import hashlib
    from time import time_ns
    for name in ("tokenizer.json", "config.json", MODEL_FILE):
        target = MODEL_DIR / name
        if target.is_file():
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_suffix(target.suffix + '.partial')
        url = f"https://huggingface.co/{MODEL_ID}/resolve/{REVISION}/{name}?download=true&fresh={time_ns()}"
        print(f"Descargando {name}…", flush=True)
        with urllib.request.urlopen(url, timeout=60) as response, partial.open('wb') as output:
            while block := response.read(1024 * 1024):
                output.write(block)
        partial.replace(target)
    with (MODEL_DIR / MODEL_FILE).open('rb') as model_file:
        if hashlib.file_digest(model_file, 'sha256').hexdigest() != MODEL_SHA256:
            raise ValueError('El SHA256 de los pesos no coincide con el modelo fijado')
    print(f"Modelo descargado en {MODEL_DIR}")


class CrossEncoderReranker:
    def __init__(self, model_dir: Path = MODEL_DIR):
        if not (model_dir / MODEL_FILE).is_file():
            raise ValueError("Descargar primero: python -m src.nubbix_assist.reranking --download")
        self.tokenizer = Tokenizer.from_file(str(model_dir / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=512, strategy="longest_first")
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        self.session = ort.InferenceSession(str(model_dir / MODEL_FILE),
                                           sess_options=options, providers=["CPUExecutionProvider"])

    def rerank(self, question: str, chunks: list[dict], top_k: int = 5):
        """Puntúa pares pregunta/pasaje; logits de relevancia, no probabilidades."""
        if not question.strip() or top_k <= 0:
            raise ValueError("Pregunta vacía o top_k inválido")
        if len({c['chunk_id'] for c in chunks}) != len(chunks):
            raise ValueError("Chunks duplicados en el pool")
        started = perf_counter()
        ranked = []
        for offset in range(0, len(chunks), 4):
            batch = chunks[offset:offset + 4]
            encoded = self.tokenizer.encode_batch([(question, c["content"]) for c in batch])
            values = {"input_ids": np.array([e.ids for e in encoded], dtype=np.int64),
                      "attention_mask": np.array([e.attention_mask for e in encoded], dtype=np.int64),
                      "token_type_ids": np.array([e.type_ids for e in encoded], dtype=np.int64)}
            scores = self.session.run(None, {i.name: values[i.name] for i in self.session.get_inputs()})[0].reshape(-1)
            if len(scores) != len(batch) or not np.isfinite(scores).all():
                raise ValueError("Scores inválidos del cross-encoder")
            ranked.extend(dict(c, rrf_score=c["score"], score=float(score))
                          for c, score in zip(batch, scores))
        ranked.sort(key=lambda c: (-c["score"], c["chunk_id"]))
        return ranked[:top_k], (perf_counter() - started) * 1000


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true", required=True)
    parser.parse_args()
    download_model()

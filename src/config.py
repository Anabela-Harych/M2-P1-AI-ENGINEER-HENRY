"""Configuración local: no realiza llamadas a APIs."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    """Configuración local; las claves quedan fuera de su representación de texto."""
    openai_api_key: str = field(repr=False)
    gemini_api_key: str = field(repr=False)
    openai_model: str
    gemini_model: str
    embedding_provider: str
    embedding_model: str
    chroma_path: Path = Path(__file__).resolve().parents[1] / "data/chroma"
    judge_model: str = ""

    def validate_generation(self) -> None:
        if not self.openai_api_key:
            raise ValueError("Completar OPENAI_API_KEY en .env")
        if not self.openai_model:
            raise ValueError("Completar OPENAI_MODEL en .env")

    def validate_embeddings(self) -> None:
        if self.embedding_provider != "openai":
            raise ValueError("EMBEDDING_PROVIDER debe ser openai")
        if not self.embedding_model:
            raise ValueError("Completar EMBEDDING_MODEL en .env")
        if not self.openai_api_key:
            raise ValueError("Completar OPENAI_API_KEY en .env")

    def validate_credentials(self) -> None:
        """Comprueba la clave del flujo activo; no autenticación ni saldo."""
        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if missing:
            raise ValueError("Completar en .env: " + ", ".join(missing))


def load_settings() -> Settings:
    """Carga .env sin sobreescribir variables del proceso y resuelve rutas locales."""
    root = Path(__file__).resolve().parents[1]
    load_dotenv(root / ".env", override=False)
    chroma_path = Path(os.getenv("CHROMA_PATH", "data/chroma").strip() or "data/chroma")
    if not chroma_path.is_absolute():
        chroma_path = root / chroma_path
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "").strip(),
        embedding_provider=os.getenv("EMBEDDING_PROVIDER", "openai").strip(),
        embedding_model=os.getenv("EMBEDDING_MODEL", "text-embedding-3-small").strip(),
        chroma_path=chroma_path,
        judge_model=os.getenv("JUDGE_MODEL", os.getenv("OPENAI_MODEL", "")).strip(),
    )


if __name__ == "__main__":
    try:
        load_settings().validate_credentials()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print("Clave OpenAI configurada. Conexión con la API todavía no verificada.")

"""Configuración local: no realiza llamadas a APIs."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    openai_api_key: str = field(repr=False)
    gemini_api_key: str = field(repr=False)
    openai_model: str
    gemini_model: str
    embedding_provider: str
    embedding_model: str

    def validate_credentials(self) -> None:
        """Comprueba presencia de claves; no autenticación ni saldo."""
        missing = []
        if not self.openai_api_key:
            missing.append("OPENAI_API_KEY")
        if not self.gemini_api_key:
            missing.append("GEMINI_API_KEY")
        if missing:
            raise ValueError("Completar en .env: " + ", ".join(missing))


def load_settings() -> Settings:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env", override=False)
    return Settings(
        openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
        gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
        openai_model=os.getenv("OPENAI_MODEL", "").strip(),
        gemini_model=os.getenv("GEMINI_MODEL", "").strip(),
        embedding_provider=os.getenv("EMBEDDING_PROVIDER", "").strip(),
        embedding_model=os.getenv("EMBEDDING_MODEL", "").strip(),
    )


if __name__ == "__main__":
    try:
        load_settings().validate_credentials()
    except ValueError as error:
        raise SystemExit(str(error)) from None
    print("Claves configuradas. Conexión con las APIs todavía no verificada.")

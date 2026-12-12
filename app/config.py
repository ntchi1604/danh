import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Settings:
    database_url: str
    api_key: str
    session_secret: str
    gemini_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    production: bool = False

    @classmethod
    def from_env(cls):
        load_dotenv(ROOT / ".env")
        production = os.getenv("VERCEL") == "1" or os.getenv("APP_ENV") == "production"
        result = cls(
            database_url=os.getenv("DATABASE_URL", "sqlite:///./orders.db"),
            api_key=os.getenv("APP_API_KEY", ""),
            session_secret=os.getenv("SESSION_SECRET", ""),
            gemini_key=os.getenv("GEMINI_API_KEY", ""),
            gemini_model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
            production=production,
        )
        if len(result.api_key) < 24 or len(result.session_secret) < 32:
            raise RuntimeError("Set APP_API_KEY (24+ chars) and SESSION_SECRET (32+ chars). Run python scripts/setup_local.py locally.")
        if production and not result.database_url.startswith(("postgres://", "postgresql://", "postgresql+psycopg://")):
            raise RuntimeError("Production requires a persistent PostgreSQL DATABASE_URL.")
        return result

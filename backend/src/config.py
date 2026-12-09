from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    GEMINI_API_KEY: str = ""
    GROQ_API_KEY: str = ""

    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_PHONE_NUMBER: str = ""
    PUBLIC_HOST: str = "localhost:8000"

    DATA_GOV_API_KEY: str = ""

    DATABASE_URL: str = f"sqlite+aiosqlite:///{(ROOT_DIR / 'kisanvani.db').as_posix()}"
    CHROMA_PERSIST_DIR: str = str(ROOT_DIR / "chroma_data")

    MANDI_FALLBACK_PATH: str = str(ROOT_DIR / "database" / "seeds" / "mandi_fallback.json")
    AGRI_SEEDS_PATH: str = str(ROOT_DIR / "database" / "seeds" / "agri_knowledge.json")
    USERS_CSV_PATH: str = str(Path.home() / ".kisanvani" / "users.csv")
    AUTH_SECRET: str = "kisanvani-local-dev-secret-change-in-prod"


settings = Settings()

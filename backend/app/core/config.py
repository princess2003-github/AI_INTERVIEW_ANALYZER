"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    """Typed application settings backed by `.env` and environment variables."""

    model_config = SettingsConfigDict(
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "SkillPulse AI - Emerging Skill Analysis & Adaptive Interview Platform"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "dev-insecure-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    JWT_ALGORITHM: str = "HS256"

    DATABASE_URL: str = f"sqlite:///{(PROJECT_ROOT / 'backend' / 'app.db').as_posix()}"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # LLM settings
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-2.0-flash"
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    LLM_BASE_URL: str = ""
    LLM_TIMEOUT_SECONDS: int = 30
    LLM_MAX_RETRIES: int = 3

    # ML & dataset paths
    BERT_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
    BERT_SIMILARITY_THRESHOLD: float = 0.65
    LSTM_MODEL_PATH: str = str(PROJECT_ROOT / "trained_models" / "lstm_skill_forecaster.pt")
    DATASETS_DIR: str = str(PROJECT_ROOT / "datasets")
    TRAINED_MODELS_DIR: str = str(PROJECT_ROOT / "trained_models")
    SEED_ON_STARTUP: bool = True
    SEED_MAX_JOBS: int = 150

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_llm_configured(self) -> bool:
        provider = self.LLM_PROVIDER.lower().strip()
        if provider == "gemini":
            return bool(self.GEMINI_API_KEY.strip())
        if provider == "openai":
            return bool(self.OPENAI_API_KEY.strip())
        if provider == "ollama":
            return bool(self.LLM_BASE_URL.strip())
        return False


@lru_cache()
def get_settings() -> Settings:
    return Settings()

from pathlib import Path
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "AccountIQ"
    APP_ENV: str = "development"
    OPERATING_MODE: Literal["demo", "local", "live"] = "demo"
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'accountiq.db').as_posix()}"
    LOG_LEVEL: str = "INFO"

    # Research Settings
    RESEARCH_TIMEOUT_SECONDS: int = 10
    RESEARCH_MAX_RETRIES: int = 2
    RESEARCH_MAX_ARTICLES: int = 10
    RESEARCH_MAX_DOC_LENGTH: int = 20000
    RESEARCH_CACHE_TTL_HOURS: int = 24
    RESEARCH_MAX_CONCURRENT: int = 3
    RESEARCH_RATE_LIMIT_SECONDS: float = 1.0

    # Local AI (Ollama)
    OLLAMA_BASE_URL: str = "http://127.0.0.1:11434"
    OLLAMA_MODEL: str = "llama3.1"
    OLLAMA_TIMEOUT_SECONDS: int = 60
    OLLAMA_MAX_TOKENS: int = 1500

    # Live AI (OpenAI-compatible)
    LIVE_AI_BASE_URL: str = "https://api.openai.com/v1"
    LIVE_AI_API_KEY: str = ""
    LIVE_AI_MODEL: str = "gpt-4o-mini"
    LIVE_AI_MAX_TOKENS: int = 1500
    LIVE_AI_TIMEOUT_SECONDS: int = 30
    LIVE_AI_MAX_RETRIES: int = 2
    LIVE_AI_MAX_REQUESTS_PER_JOB: int = 10
    LIVE_AI_MAX_REQUESTS_PER_SESSION: int = 50
    LIVE_AI_COST_LIMIT_USD: float = 5.0

    # Security & Exports
    MAX_UPLOAD_SIZE_MB: int = 5
    EXPORTS_DIR: Path = BASE_DIR / "exports"
    DATA_DIR: Path = BASE_DIR / "data"
    PROMPTS_DIR: Path = BASE_DIR / "app" / "prompts"


settings = Settings()
settings.EXPORTS_DIR.mkdir(parents=True, exist_ok=True)

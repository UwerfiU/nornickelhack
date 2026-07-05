from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int

    LLM_BASE_URL: str
    LLM_API_KEY: str
    LLM_MODEL: str
    UPLOADS_MD: Path
    UPLOADS_RAW: Path

    SYSTEM_PROMPTS: dict[str, str]

@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
from pydantic_settings import BaseSettings
from pathlib import Path

class Settings(BaseSettings):
    LLM_BASE_URL: str
    LLM_API_KEY: str
    LLM_MODEL: str
    UPLOADS_MD: Path
    UPLOADS_RAW: Path

    class Config:
        env_file = ".env"

settings = Settings()
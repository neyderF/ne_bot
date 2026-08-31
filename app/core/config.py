from __future__ import annotations
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")
    api_key: str
    database_url: str = "sqlite+aiosqlite:///./messages.db"
    cors_origins: list[str] = ["*"]
    log_level: str = "INFO"


settings = Settings()

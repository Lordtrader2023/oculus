from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    vertex_project_id: str = Field(default="")
    vertex_location: str = Field(default="us-central1")
    vertex_model: str = Field(default="gemini-2.5-flash")
    newsapi_key: str = Field(default="")

    slack_webhook_url: str = Field(default="")

    timezone: str = Field(default="America/Bogota")
    report_hour: int = Field(default=6, ge=0, le=23)
    report_minute: int = Field(default=30, ge=0, le=59)

    database_url: str = Field(default="postgresql+asyncpg://postgres:postgres@localhost:5432/oculus")

    app_base_url: str = Field(default="http://localhost:8000")


@lru_cache
def get_settings() -> Settings:
    return Settings()


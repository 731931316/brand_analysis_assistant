from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def resolve_database_url(database_url: str, project_root: Path = PROJECT_ROOT) -> str:
    sqlite_prefix = "sqlite:///"
    sqlite_absolute_prefix = "sqlite:////"

    if not database_url.startswith(sqlite_prefix):
        return database_url

    if database_url == "sqlite:///:memory:" or database_url.startswith(sqlite_absolute_prefix):
        return database_url

    raw_path = database_url.removeprefix(sqlite_prefix)
    sqlite_path = Path(raw_path)
    if not sqlite_path.is_absolute():
        sqlite_path = project_root / sqlite_path

    return f"sqlite:///{sqlite_path}"


class Settings(BaseSettings):
    app_env: str = "development"
    app_name: str = "brand_analysis_assistant"
    database_url: str = "sqlite:///runtime/fabric_assistant.db"
    llm_provider: str = "fake"
    llm_model: str = "fake-model"
    llm_base_url: str = "https://api.deepseek.com"
    llm_timeout_seconds: int = 30
    openai_api_key: str = ""
    deepseek_api_key: str = ""
    log_level: str = "INFO"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / "backend" / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("database_url")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        return resolve_database_url(value)

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: Any) -> list[str]:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

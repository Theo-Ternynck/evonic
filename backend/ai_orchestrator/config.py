from functools import lru_cache
import os

from pydantic import BaseModel, Field

try:
    from pydantic_settings import BaseSettings, SettingsConfigDict
except ModuleNotFoundError:
    SettingsConfigDict = dict

    class BaseSettings(BaseModel):  # type: ignore[no-redef]
        def __init__(self, **data: object) -> None:
            env_values = {}
            for field_name in self.__class__.model_fields:
                env_name = field_name.upper()
                if env_name in os.environ:
                    env_values[field_name] = os.environ[env_name]
            env_values.update(data)
            super().__init__(**env_values)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "ai-orchestrator"
    app_env: str = "local"
    log_level: str = "INFO"

    postgres_dsn: str = "postgresql://orchestrator:orchestrator@localhost:5432/orchestrator"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "orchestrator"
    qdrant_url: str = "http://localhost:6333"
    redis_url: str = "redis://localhost:6379/0"

    object_store_endpoint: str = "http://localhost:9000"
    object_store_access_key: str = "minioadmin"
    object_store_secret_key: str = "minioadmin"
    object_store_bucket: str = "ai-orchestrator-raw"

    crawler_user_agent: str = "Evonik-AI-Orchestrator-MVP/0.1"
    crawler_rate_limit_per_domain: int = 1

    openai_api_key: str | None = Field(default=None, repr=False)
    openai_api_key_backup: str | None = Field(default=None, repr=False)
    openai_model: str = "gpt-4o"
    anthropic_api_key: str | None = Field(default=None, repr=False)
    anthropic_model: str = "claude-sonnet-4-20250514"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not settings.openai_api_key and settings.openai_api_key_backup:
        settings.openai_api_key = settings.openai_api_key_backup
    return settings

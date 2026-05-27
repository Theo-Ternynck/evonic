import os
from functools import lru_cache
from typing import Optional

from pydantic import AliasChoices, BaseModel, Field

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
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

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

    openai_api_key: Optional[str] = Field(
        default=None,
        repr=False,
        validation_alias=AliasChoices("OPENAI_API_KEY", "LLM_API_KEY"),
    )
    openai_api_key_backup: Optional[str] = Field(default=None, repr=False)
    openai_api_base_url: Optional[str] = Field(
        default=None,
        validation_alias=AliasChoices("OPENAI_API_BASE_URL", "LLM_API_BASE_URL"),
    )
    openai_model: str = Field(
        default="gpt-4o",
        validation_alias=AliasChoices("OPENAI_MODEL", "LLM_MODEL"),
    )
    enable_llm_classification: bool = False
    enable_live_source_discovery: bool = False


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if not settings.openai_api_key and settings.openai_api_key_backup:
        settings.openai_api_key = settings.openai_api_key_backup
    return settings

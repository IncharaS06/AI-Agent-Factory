from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = Field(default="AI Agent Factory", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    app_version: str = Field(default="0.1.0", alias="APP_VERSION")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    jwt_secret: str = Field(default="change-me-in-local-env", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=1440,
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )

    sqlite_db_path: str = Field(default="./data/app.sqlite", alias="SQLITE_DB_PATH")
    checkpoint_db_path: str = Field(default="./data/checkpoints.sqlite", alias="CHECKPOINT_DB_PATH")
    data_root: str = Field(default="./data/projects", alias="DATA_ROOT")
    chroma_persist_dir: str = Field(default="./data/chroma", alias="CHROMA_PERSIST_DIR")

    embedding_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        alias="EMBEDDING_MODEL",
    )

    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_requirements_model: str = Field(default="llama3.1:8b", alias="OLLAMA_REQUIREMENTS_MODEL")
    ollama_planning_model: str = Field(default="qwen2.5:14b", alias="OLLAMA_PLANNING_MODEL")
    ollama_code_model: str = Field(default="qwen2.5-coder:14b", alias="OLLAMA_CODE_MODEL")
    ollama_review_model: str = Field(default="llama3.1:8b", alias="OLLAMA_REVIEW_MODEL")

    max_upload_mb: int = Field(default=25, alias="MAX_UPLOAD_MB")
    max_clarification_rounds: int = Field(default=3, alias="MAX_CLARIFICATION_ROUNDS")
    max_critic_iterations: int = Field(default=3, alias="MAX_CRITIC_ITERATIONS")
    max_code_review_retries: int = Field(default=3, alias="MAX_CODE_REVIEW_RETRIES")

    run_token_limit: int = Field(default=250_000, alias="RUN_TOKEN_LIMIT")
    run_cost_limit_usd: float = Field(default=0.0, alias="RUN_COST_LIMIT_USD")

    @property
    def data_root_path(self) -> Path:
        return Path(self.data_root)

    @property
    def sqlite_url(self) -> str:
        return f"sqlite+aiosqlite:///{self.sqlite_db_path}"


@lru_cache
def get_settings() -> Settings:
    return Settings()

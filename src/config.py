from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # ── Database ─────────────────────────────────────────────
    database_url: str
    db_pool_min_size: int = 2
    db_pool_max_size: int = 10

    # ── Redis ────────────────────────────────────────────────
    redis_url: str

    # ── OpenAI / LLM ─────────────────────────────────────────
    llm_base_url: str
    llm_api_key: str
    llm_model: str = "gpt-4o"

    embedding_base_url: str
    embedding_api_key: str
    embedding_model: str = "text-embedding-3-small"

    # ── App / Security ───────────────────────────────────────
    secret_key: str
    environment: str = "development"

    # ── Agent behavior ───────────────────────────────────────
    max_retries: int = 3
    execution_timeout_s: int = 10

    # ── Rate limiting ────────────────────────────────────────
    rate_limit_per_hour: int = 10

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
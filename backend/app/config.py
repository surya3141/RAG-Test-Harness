"""
RAG Test Harness — Configuration Module
Centralized settings management using pydantic-settings.
"""

from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Application ──────────────────────────────────────────
    app_name: str = "RAGTestHarness"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "change-me-in-production"
    api_v1_prefix: str = "/api/v1"

    # ── PostgreSQL ───────────────────────────────────────────
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "rth_user"
    postgres_password: str = "rth_secret_password"
    postgres_db: str = "rag_test_harness"
    database_url: str = "postgresql+asyncpg://rth_user:rth_secret_password@localhost:5432/rag_test_harness"
    database_url_sync: str = "postgresql+psycopg2://rth_user:rth_secret_password@localhost:5432/rag_test_harness"

    # ── Redis / Celery ───────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    # ── OpenTelemetry ────────────────────────────────────────
    otel_service_name: str = "rag-test-harness"
    otel_exporter_otlp_endpoint: str = "http://localhost:4317"

    # ── JWT Auth ─────────────────────────────────────────────
    jwt_secret_key: str = "change-me-jwt-secret-key"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 30

    # ── Frontend ─────────────────────────────────────────────
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://localhost:8000",
    ]

    # ── LLM / RAG Configuration ─────────────────────────────
    openai_api_key: Optional[str] = None
    rag_model: str = "gpt-4"
    rag_embedding_model: str = "text-embedding-3-small"
    rag_temperature: float = 0.0
    rag_max_tokens: int = 2048

    # ── Vector Store ─────────────────────────────────────────
    chroma_host: str = "localhost"
    chroma_port: int = 8001
    chroma_collection: str = "rag_test_harness_docs"

    # ── Evaluation Thresholds ────────────────────────────────
    eval_grounding_threshold: float = 0.7
    eval_correctness_threshold: float = 0.8
    eval_hallucination_threshold: float = 0.3
    eval_relevancy_threshold: float = 0.7
    eval_tool_accuracy_threshold: float = 0.9

    # ── Quality Gate ─────────────────────────────────────────
    quality_gate_enabled: bool = True
    quality_gate_block_on_failure: bool = True

    # ── GCP (optional) ──────────────────────────────────────
    gcp_project_id: Optional[str] = None
    gcp_region: str = "us-central1"


@lru_cache
def get_settings() -> Settings:
    return Settings()

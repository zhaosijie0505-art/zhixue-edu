from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Postgres
    database_url: str = "postgresql+psycopg2://saas:saas@db:5432/mathsaas"

    # Auth
    secret_key: str = "change-me-in-prod-super-secret-key"
    access_token_expire_minutes: int = 60 * 24 * 7

    # MinIO
    minio_endpoint: str = "minio:9000"
    minio_access_key: str = "minioadmin"
    minio_secret_key: str = "minioadmin"
    minio_bucket: str = "knowledge"
    minio_secure: bool = False
    minio_public_endpoint: str = "http://localhost:9000"

    # LLM (optional). If no key, AI explanation falls back to a deterministic template.
    llm_provider: str = "none"  # "openai" | "anthropic" | "minimax" | "none"
    llm_api_key: str = ""
    llm_base_url: str = "https://api.openai.com/v1"
    llm_model: str = "gpt-4o-mini"        # 讲解等推理任务（可用 M3）
    llm_gen_model: str = ""               # 批量出题用的快速模型（如 MiniMax-Text-01）；空则同 llm_model

    class Config:
        env_file = ".env"
        extra = "ignore"


settings = Settings()

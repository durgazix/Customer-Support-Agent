from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings

_BACKEND_DIR = Path(__file__).resolve().parent.parent
_PROJECT_ROOT = _BACKEND_DIR.parent


class Settings(BaseSettings):
    app_name: str = "AI Refund Agent"
    debug: bool = True
    api_prefix: str = "/api"

    mongodb_uri: str = "mongodb://localhost:27017"
    mongodb_db: str = "refund_agent"

    chroma_persist_dir: str = "./chroma_db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"

    groq_api_key: str = ""
    llm_model: str = "llama-3.3-70b-versatile"

    elevenlabs_api_key: str = ""
    elevenlabs_voice_id: str = "21m00Tcm4TlvDq8ikWAM"

    jwt_secret: str = "change-me-in-production-use-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    upload_dir: str = "./uploads"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    refund_window_days: int = 15
    premium_extra_days: int = 5

    admin_email: str = "admin@refundagent.com"
    admin_password: str = "admin123"
    customer_email: str = "customer@example.com"
    customer_password: str = "customer123"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    class Config:
        # Load from project root .env first, then backend/.env (uvicorn cwd)
        env_file = (
            _PROJECT_ROOT / ".env",
            _BACKEND_DIR / ".env",
            ".env",
        )
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    return Settings()

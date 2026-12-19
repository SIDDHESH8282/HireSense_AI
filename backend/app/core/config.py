from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
REPO_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "HireSense AI"
    API_V1_PREFIX: str = "/api/v1"
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"

    DATABASE_URL: str = f"sqlite:///{(REPO_ROOT / 'data' / 'hiresense.db').as_posix()}"
    UPLOAD_DIR: str = str(REPO_ROOT / "uploads")
    MAX_UPLOAD_SIZE_MB: int = 10

    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    USE_SENTENCE_TRANSFORMERS: bool = True

    DEFAULT_WEIGHT_REQUIRED: float = 0.45
    DEFAULT_WEIGHT_PREFERRED: float = 0.15
    DEFAULT_WEIGHT_SEMANTIC: float = 0.20
    DEFAULT_WEIGHT_EXPERIENCE: float = 0.15
    DEFAULT_WEIGHT_PROJECTS: float = 0.05

    LLM_API_KEY: str = ""
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_TIMEOUT_SECONDS: int = 30

    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.UPLOAD_DIR)
        if not p.is_absolute():
            p = (BASE_DIR / p).resolve()
        p.mkdir(parents=True, exist_ok=True)
        return p

    @property
    def resolved_database_url(self) -> str:
        url = self.DATABASE_URL
        if url.startswith("sqlite:///") and not url.startswith("sqlite:////"):
            rel = url[len("sqlite:///"):]
            if not Path(rel).is_absolute():
                db_path = (BASE_DIR / rel).resolve()
                db_path.parent.mkdir(parents=True, exist_ok=True)
                return f"sqlite:///{db_path.as_posix()}"
            Path(rel).parent.mkdir(parents=True, exist_ok=True)
        return url

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024

    @property
    def llm_configured(self) -> bool:
        return bool(self.LLM_API_KEY and self.LLM_API_KEY.strip())

    @property
    def default_weights(self) -> dict[str, float]:
        return {
            "required_skills": self.DEFAULT_WEIGHT_REQUIRED,
            "preferred_skills": self.DEFAULT_WEIGHT_PREFERRED,
            "semantic_similarity": self.DEFAULT_WEIGHT_SEMANTIC,
            "experience": self.DEFAULT_WEIGHT_EXPERIENCE,
            "projects": self.DEFAULT_WEIGHT_PROJECTS,
        }


@lru_cache
def get_settings() -> Settings:
    return Settings()

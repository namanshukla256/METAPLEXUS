from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.enums import RunnerMode


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"
DEFAULT_DATABASE_URL = f"sqlite:///{(DEFAULT_DATA_DIR / 's2a-bio.db').resolve()}"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development", alias="APP_ENV")
    data_dir: Path = Field(default=DEFAULT_DATA_DIR, alias="DATA_DIR")
    database_url: str = Field(default=DEFAULT_DATABASE_URL, alias="DATABASE_URL")
    runner_mode: RunnerMode = Field(default=RunnerMode.MOCK, alias="RUNNER_MODE")
    kraken2_db_root: Path = Field(default=DEFAULT_DATA_DIR, alias="KRAKEN2_DB_ROOT")
    kraken2_threads: int = Field(default=8, alias="KRAKEN2_THREADS")
    kraken2_image: str = Field(default="staphb/kraken2:latest", alias="KRAKEN2_IMAGE")
    kraken2_platform: str | None = Field(default=None, alias="KRAKEN2_PLATFORM")

    # EsViritu settings
    esviritu_db_path: Path | None = Field(default=None, alias="ESVIRITU_DB_PATH")
    esviritu_image: str = Field(
        default="s2a-bio/esviritu:latest",
        alias="ESVIRITU_IMAGE",
    )
    esviritu_platform: str | None = Field(default=None, alias="ESVIRITU_PLATFORM")
    default_analysis_tools: str = Field(default="kraken2", alias="DEFAULT_ANALYSIS_TOOLS")

    worker_poll_seconds: float = Field(default=2.0, alias="WORKER_POLL_SECONDS")
    worker_idle_sleep_seconds: float = Field(
        default=3.0,
        alias="WORKER_IDLE_SLEEP_SECONDS",
    )
    worker_heartbeat_seconds: float = Field(
        default=2.0,
        alias="WORKER_HEARTBEAT_SECONDS",
    )
    api_host: str = Field(default="127.0.0.1", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://127.0.0.1:5173",
            "http://localhost:5173",
            "http://127.0.0.1:4173",
            "http://localhost:4173",
        ],
        alias="CORS_ORIGINS",
    )

    # JWT / Auth settings
    jwt_secret_key: str = Field(default="CHANGE-ME-IN-PRODUCTION", alias="JWT_SECRET_KEY")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(default=30, alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    jwt_refresh_token_expire_days: int = Field(default=7, alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS")

    # LLM / Agent settings
    llm_provider: str = Field(default="groq", alias="LLM_PROVIDER")
    groq_api_key: str | None = Field(default=None, alias="GROQ_API_KEY")
    groq_model: str = Field(default="llama-3.3-70b-versatile", alias="GROQ_MODEL")
    ollama_base_url: str = Field(default="http://localhost:11434", alias="OLLAMA_BASE_URL")
    ollama_model: str = Field(default="llama3.2:3b", alias="OLLAMA_MODEL")
    openrouter_api_key: str | None = Field(default=None, alias="OPENROUTER_API_KEY")
    openrouter_model: str = Field(default="meta-llama/llama-3.3-70b", alias="OPENROUTER_MODEL")
    agent_max_iterations: int = Field(default=8, alias="AGENT_MAX_ITERATIONS")
    agent_temperature: float = Field(default=0.1, alias="AGENT_TEMPERATURE")

    def resolve_database_path(self) -> Path:
        if not self.database_url.startswith("sqlite:///"):
            raise ValueError("Only sqlite:/// DATABASE_URL is supported for MVP.")
        return Path(self.database_url.removeprefix("sqlite:///")).resolve()

    def resolve_database_root(self, database_key: str) -> Path:
        root = self.kraken2_db_root.resolve()
        candidate = (root / database_key).resolve()
        if root not in candidate.parents and candidate != root:
            raise ValueError("Resolved database path escapes KRAKEN2_DB_ROOT.")
        return candidate

    def resolve_esviritu_db(self) -> Path | None:
        if self.esviritu_db_path is None:
            return None
        resolved = self.esviritu_db_path.resolve()
        if not resolved.exists():
            return None
        return resolved


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()

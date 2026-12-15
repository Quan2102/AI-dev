"""Environment contract (PRD §12). Invalid or unsafe combinations stop startup."""

from functools import lru_cache
from typing import Literal, Self
from urllib.parse import urlsplit

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# The vector column has this fixed size. A different model needs a re-embedding migration.
SCHEMA_EMBEDDING_DIMENSION = 768
LIVE_ENVIRONMENTS = ("staging", "production")


class Settings(BaseSettings):
    # hide_input_in_errors keeps secret values out of startup logs.
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True, env_ignore_empty=True
    )

    app_env: Literal["local", "test", "staging", "production"] = "local"
    database_url: str = "postgresql+psycopg://studyflow:studyflow@localhost:5432/studyflow"
    migration_database_url: str = ""
    cors_origins: str = "http://localhost:3000"
    public_api_url: str = "http://localhost:8000"

    auth_adapter: Literal["demo", "supabase"] = "demo"
    storage_adapter: Literal["local", "supabase"] = "local"
    ai_provider: Literal["mock", "gemini"] = "mock"

    demo_data_dir: str = "./data"
    # Only signs demo tokens and demo file links. Live environments reject the demo adapters.
    demo_signing_key: SecretStr = SecretStr("local-demo-signing-key-not-for-production")

    supabase_url: str = ""
    supabase_service_role_key: SecretStr = SecretStr("")
    supabase_jwt_issuer: str = ""
    supabase_jwt_audience: str = "authenticated"
    storage_bucket: str = "documents"

    gemini_api_key: SecretStr = SecretStr("")
    ai_generation_model: str = ""
    ai_embedding_model: str = ""
    ai_timeout_seconds: float = Field(default=30, gt=0, le=120)
    embedding_dimension: int = SCHEMA_EMBEDDING_DIMENSION

    global_daily_generation_limit: int = Field(default=200, ge=0)
    global_daily_embedding_limit: int = Field(default=500, ge=0)
    user_daily_generation_limit: int = Field(default=20, ge=0)
    max_upload_bytes: int = Field(default=5 * 1024 * 1024, gt=0)

    @field_validator("database_url", "migration_database_url")
    @classmethod
    def use_psycopg(cls, value: str) -> str:
        for prefix in ("postgres://", "postgresql://"):
            if value.startswith(prefix):
                return "postgresql+psycopg://" + value.removeprefix(prefix)
        return value

    @field_validator("supabase_url", "supabase_jwt_issuer", "supabase_jwt_audience")
    @classmethod
    def trim_pasted_value(cls, value: str) -> str:
        """The issuer must equal the one in the token, which has no slash at the end."""
        return value.strip().rstrip("/")

    @property
    def is_live(self) -> bool:
        return self.app_env in LIVE_ENVIRONMENTS

    @property
    def is_demo(self) -> bool:
        return (
            self.auth_adapter == "demo"
            or self.storage_adapter == "local"
            or self.ai_provider == "mock"
        )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @model_validator(mode="after")
    def check_combination(self) -> Self:
        if self.embedding_dimension != SCHEMA_EMBEDDING_DIMENSION:
            raise ValueError(
                f"EMBEDDING_DIMENSION must be {SCHEMA_EMBEDDING_DIMENSION} to match the schema"
            )
        if self.is_live and self.is_demo:
            raise ValueError("demo adapters are forbidden when APP_ENV is staging or production")

        required: dict[str, str] = {}
        if "supabase" in (self.auth_adapter, self.storage_adapter):
            required["SUPABASE_URL"] = self.supabase_url
            required["SUPABASE_SERVICE_ROLE_KEY"] = (
                self.supabase_service_role_key.get_secret_value()
            )
        if self.auth_adapter == "supabase":
            required["SUPABASE_JWT_ISSUER"] = self.supabase_jwt_issuer
        if self.ai_provider == "gemini":
            required["GEMINI_API_KEY"] = self.gemini_api_key.get_secret_value()
            required["AI_GENERATION_MODEL"] = self.ai_generation_model
            required["AI_EMBEDDING_MODEL"] = self.ai_embedding_model
        missing = [name for name, value in required.items() if not value]
        if missing:
            raise ValueError(f"missing configuration: {', '.join(missing)}")

        for origin in self.cors_origin_list:
            parts = urlsplit(origin)
            exact = parts.netloc and not (parts.path or parts.query) and "*" not in origin
            if not exact or (self.is_live and parts.scheme != "https"):
                raise ValueError("CORS_ORIGINS must list exact origins, https when live")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

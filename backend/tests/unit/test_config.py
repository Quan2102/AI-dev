from pathlib import Path

import pytest
from pydantic import ValidationError

from app.core.config import Settings

CLOUD = {
    "app_env": "production",
    "database_url": "postgresql+psycopg://api:pw@db.example.com/app",
    "auth_adapter": "supabase",
    "storage_adapter": "supabase",
    "ai_provider": "gemini",
    "supabase_url": "https://project.supabase.co",
    "supabase_service_role_key": "service",
    "supabase_jwt_issuer": "https://project.supabase.co/auth/v1",
    "gemini_api_key": "key",
    "ai_generation_model": "gen-model",
    "ai_embedding_model": "embed-model",
    "cors_origins": "https://app.example.com",
}


def make(**values: object) -> Settings:
    return Settings(_env_file=None, **values)


def test_local_defaults_need_no_credentials(monkeypatch: pytest.MonkeyPatch):
    for name in Settings.model_fields:
        monkeypatch.delenv(name.upper(), raising=False)
    settings = make()
    assert settings.app_env == "local"
    assert settings.ai_provider == "mock"
    assert settings.embedding_dimension == 768
    assert settings.is_demo


def test_complete_cloud_configuration_is_accepted():
    settings = make(**CLOUD)
    assert not settings.is_demo
    assert settings.cors_origin_list == ["https://app.example.com"]


def test_a_pasted_slash_or_space_does_not_break_sign_in():
    """Supabase issues tokens without the slash, so the API would reject every session."""
    settings = make(
        **CLOUD
        | {
            "supabase_url": "https://project.supabase.co/ ",
            "supabase_jwt_issuer": " https://project.supabase.co/auth/v1/",
            "supabase_jwt_audience": "authenticated ",
        }
    )
    assert settings.supabase_url == "https://project.supabase.co"
    assert settings.supabase_jwt_issuer == "https://project.supabase.co/auth/v1"
    assert settings.supabase_jwt_audience == "authenticated"


@pytest.mark.parametrize("env", ["staging", "production"])
@pytest.mark.parametrize(
    "override", [{"auth_adapter": "demo"}, {"storage_adapter": "local"}, {"ai_provider": "mock"}]
)
def test_live_environments_reject_demo_adapters(env: str, override: dict[str, str]):
    with pytest.raises(ValidationError, match="demo adapters"):
        make(**{**CLOUD, "app_env": env, **override})


@pytest.mark.parametrize(
    "missing",
    ["supabase_url", "supabase_service_role_key", "supabase_jwt_issuer", "gemini_api_key"],
)
def test_cloud_adapters_require_their_credentials(missing: str):
    with pytest.raises(ValidationError, match=missing.upper()):
        make(**{**CLOUD, missing: ""})


@pytest.mark.parametrize("origins", ["*", "https://app.example.com/path", "http://app.example.com"])
def test_live_cors_must_be_exact_https_origins(origins: str):
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        make(**{**CLOUD, "cors_origins": origins})


def test_embedding_dimension_must_match_the_schema():
    with pytest.raises(ValidationError, match="EMBEDDING_DIMENSION"):
        make(embedding_dimension=1536)


def test_validation_errors_do_not_print_secrets():
    with pytest.raises(ValidationError) as caught:
        make(**{**CLOUD, "gemini_api_key": "", "supabase_service_role_key": "TOP-SECRET"})
    assert "TOP-SECRET" not in str(caught.value)
    assert "TOP-SECRET" not in repr(make(**{**CLOUD, "supabase_service_role_key": "TOP-SECRET"}))


def test_provider_urls_are_normalized_to_the_psycopg_driver():
    settings = make(database_url="postgres://u:p@host/db")
    assert settings.database_url.startswith("postgresql+psycopg://")


def test_env_example_documents_every_setting():
    template = (Path(__file__).parents[3] / ".env.example").read_text(encoding="utf-8")
    documented = {line.split("=")[0].lower() for line in template.splitlines() if "=" in line}
    assert set(Settings.model_fields) <= documented

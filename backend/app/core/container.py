"""Builds the adapters that the configuration selects."""

from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory

from app.adapters.ai.base import AIProvider
from app.adapters.ai.gemini import GeminiProvider
from app.adapters.ai.mock import MockAIProvider
from app.adapters.auth import DemoIdentityService, IdentityProvider, SupabaseIdentity
from app.adapters.storage import LocalStorage, ObjectStorage, SupabaseStorage
from app.core.config import Settings
from app.core.db import Database

BACKEND_ROOT = Path(__file__).parents[2]


@dataclass
class Services:
    settings: Settings
    database: Database
    identity: IdentityProvider
    storage: ObjectStorage
    ai: AIProvider

    @cached_property
    def schema_head(self) -> str | None:
        config = Config(str(BACKEND_ROOT / "alembic.ini"))
        return ScriptDirectory.from_config(config).get_current_head()


def build_services(settings: Settings) -> Services:
    data_dir = Path(settings.demo_data_dir)
    demo_key = settings.demo_signing_key.get_secret_value()
    service_key = settings.supabase_service_role_key.get_secret_value()

    identity: IdentityProvider
    if settings.auth_adapter == "demo":
        identity = DemoIdentityService(data_dir, demo_key)
    else:
        identity = SupabaseIdentity(
            url=settings.supabase_url,
            service_key=service_key,
            issuer=settings.supabase_jwt_issuer,
            audience=settings.supabase_jwt_audience,
        )

    storage: ObjectStorage
    if settings.storage_adapter == "local":
        storage = LocalStorage(data_dir, demo_key, settings.public_api_url)
    else:
        storage = SupabaseStorage(settings.supabase_url, service_key, settings.storage_bucket)

    return Services(
        settings=settings,
        database=Database(settings.database_url),
        identity=identity,
        storage=storage,
        ai=build_ai(settings),
    )


def build_ai(settings: Settings) -> AIProvider:
    if settings.ai_provider == "mock":
        return MockAIProvider()
    return GeminiProvider(
        api_key=settings.gemini_api_key.get_secret_value(),
        generation_model=settings.ai_generation_model,
        embedding_model=settings.ai_embedding_model,
        timeout=settings.ai_timeout_seconds,
    )

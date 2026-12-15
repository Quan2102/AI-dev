"""Profile and consent."""

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Profile


def update_profile(
    session: Session,
    user_id: UUID,
    *,
    locale: str | None = None,
    theme: str | None = None,
    consent: bool | None = None,
) -> Profile:
    profile = session.get_one(Profile, user_id)
    if locale is not None:
        profile.locale = locale
    if theme is not None:
        profile.theme = theme
    if consent is True and profile.consent_at is None:
        profile.consent_at = datetime.now(UTC)
    elif consent is False:
        profile.consent_at = None
    return profile


def require_consent(session: Session, user_id: UUID) -> Profile:
    """Documents and questions may reach an external AI provider, so consent comes first."""
    profile = session.get_one(Profile, user_id)
    if profile.consent_at is None:
        raise AppError(409, "consent_required", "Accept the data notice first")
    return profile

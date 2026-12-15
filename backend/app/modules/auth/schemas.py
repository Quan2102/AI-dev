from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.core.schemas import StrictModel


class QuotaOut(BaseModel):
    """AI generation calls of one learner today. A day starts at 00:00 UTC."""

    model_config = ConfigDict(from_attributes=True)

    limit: int
    used: int
    remaining: int
    resets_at: datetime


class ProfileOut(BaseModel):
    user_id: UUID
    email: str
    locale: Literal["vi", "en"]
    theme: Literal["system", "light", "dark"]
    consent_at: datetime | None
    demo: bool
    quota: QuotaOut


class ProfilePatch(StrictModel):
    locale: Literal["vi", "en"] | None = None
    theme: Literal["system", "light", "dark"] | None = None
    consent: bool | None = None


Email = Annotated[
    str,
    StringConstraints(strip_whitespace=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
]
Password = Annotated[str, Field(min_length=8, max_length=128)]


class SignInBody(StrictModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class SignUpBody(StrictModel):
    email: Email
    password: Password


class EmailBody(StrictModel):
    email: Email


class ResetBody(StrictModel):
    token: Annotated[str, Field(max_length=2000)]
    password: Password


class SessionOut(BaseModel):
    access_token: str
    expires_at: datetime


class ResetOut(BaseModel):
    reset_token: str | None

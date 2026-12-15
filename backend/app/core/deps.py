"""Request dependencies shared by every module."""

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.adapters.auth import invalid_token
from app.core.container import Services
from app.models import Profile


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    email: str


def get_services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(get_services)]


def get_session(services: ServicesDep) -> Iterator[Session]:
    with services.database.session() as session:
        yield session


# Function scope commits before the response is sent, so a client can read its own write.
SessionDep = Annotated[Session, Depends(get_session, scope="function")]

IdempotencyKey = Annotated[str | None, Header(min_length=1, max_length=100)]

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    services: ServicesDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> CurrentUser:
    if credentials is None:
        raise invalid_token()
    identity = services.identity.verify(credentials.credentials)
    with services.database.session() as session:
        known = session.scalar(select(Profile.user_id).where(Profile.user_id == identity.user_id))
        if known is None:
            session.execute(
                insert(Profile).values(user_id=identity.user_id).on_conflict_do_nothing()
            )
    return CurrentUser(identity.user_id, identity.email)


UserDep = Annotated[CurrentUser, Depends(get_current_user)]

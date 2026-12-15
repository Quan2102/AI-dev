"""Workspaces and the ownership check that every nested resource reuses."""

from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import AppError, not_found
from app.models import Profile, Workspace

MAX_WORKSPACES = 3


def owned_workspace(session: Session, user_id: UUID, workspace_id: UUID) -> Workspace:
    workspace = session.scalar(
        select(Workspace).where(Workspace.id == workspace_id, Workspace.owner_id == user_id)
    )
    if workspace is None:
        raise not_found()
    return workspace


def lock_owner(session: Session, user_id: UUID) -> None:
    """Serialize limit checks for one learner, so parallel requests cannot pass together."""
    session.execute(select(Profile.user_id).where(Profile.user_id == user_id).with_for_update())


def create_workspace(session: Session, user_id: UUID, title: str) -> Workspace:
    lock_owner(session, user_id)
    count = session.scalar(
        select(func.count()).select_from(Workspace).where(Workspace.owner_id == user_id)
    )
    if (count or 0) >= MAX_WORKSPACES:
        raise AppError(409, "limit_reached", f"At most {MAX_WORKSPACES} workspaces")
    workspace = Workspace(owner_id=user_id, title=title)
    session.add(workspace)
    session.flush()
    session.refresh(workspace)
    return workspace

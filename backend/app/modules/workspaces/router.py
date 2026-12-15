from datetime import datetime
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, StringConstraints
from sqlalchemy import select

from app.core.deps import ServicesDep, SessionDep, UserDep
from app.core.pagination import Cursor, Limit, Page, paginate
from app.core.schemas import StrictModel
from app.models import Workspace
from app.modules.documents.service import purge_workspace
from app.modules.workspaces import service

router = APIRouter(prefix="/workspaces", tags=["workspaces"])

Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class WorkspaceBody(StrictModel):
    title: Title


class WorkspaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    title: str
    created_at: datetime


@router.get("")
def list_workspaces(
    user: UserDep, session: SessionDep, cursor: Cursor = None, limit: Limit = 20
) -> Page[WorkspaceOut]:
    query = select(Workspace).where(Workspace.owner_id == user.id)
    rows, next_cursor = paginate(session, query, Workspace, cursor, limit)
    return Page(items=[WorkspaceOut.model_validate(row) for row in rows], next_cursor=next_cursor)


@router.post("", status_code=201)
def create_workspace(body: WorkspaceBody, user: UserDep, session: SessionDep) -> WorkspaceOut:
    return WorkspaceOut.model_validate(service.create_workspace(session, user.id, body.title))


@router.get("/{workspace_id}")
def read_workspace(workspace_id: UUID, user: UserDep, session: SessionDep) -> WorkspaceOut:
    return WorkspaceOut.model_validate(service.owned_workspace(session, user.id, workspace_id))


@router.patch("/{workspace_id}")
def rename_workspace(
    workspace_id: UUID, body: WorkspaceBody, user: UserDep, session: SessionDep
) -> WorkspaceOut:
    workspace = service.owned_workspace(session, user.id, workspace_id)
    workspace.title = body.title
    return WorkspaceOut.model_validate(workspace)


@router.delete("/{workspace_id}", status_code=204)
def delete_workspace(workspace_id: UUID, user: UserDep, services: ServicesDep) -> None:
    with services.database.session() as session:
        service.owned_workspace(session, user.id, workspace_id)
    purge_workspace(services, workspace_id)

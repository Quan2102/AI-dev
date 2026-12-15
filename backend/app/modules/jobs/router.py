from typing import Literal
from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict

from app.core.deps import SessionDep, UserDep
from app.modules.jobs import service

router = APIRouter(prefix="/jobs", tags=["jobs"])


class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    document_id: UUID
    state: Literal["queued", "processing", "done", "failed"]
    attempts: int
    error_code: str | None


@router.get("/{job_id}")
def read_job(job_id: UUID, user: UserDep, session: SessionDep) -> JobOut:
    return JobOut.model_validate(service.owned_job(session, user.id, job_id))

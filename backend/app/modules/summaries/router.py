from uuid import UUID

from fastapi import APIRouter

from app.core.deps import IdempotencyKey, ServicesDep, UserDep
from app.core.schemas import StrictModel
from app.modules.summaries import service
from app.modules.summaries.schemas import SummaryOut, summary_out

router = APIRouter(tags=["summaries"])


class SummaryBody(StrictModel):
    mode: service.Mode


@router.post("/documents/{document_id}/summaries", status_code=201)
def create_summary(
    document_id: UUID,
    body: SummaryBody,
    user: UserDep,
    services: ServicesDep,
    idempotency_key: IdempotencyKey = None,
) -> SummaryOut:
    summary = service.create_summary(services, user.id, document_id, body.mode, idempotency_key)
    with services.database.session() as session:
        return summary_out(session, summary)

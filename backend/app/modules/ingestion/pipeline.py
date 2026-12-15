"""Process one uploaded document."""

from app.core.container import Services
from app.models import Document
from app.modules.ingestion.parsing import parse
from app.modules.jobs.service import ClaimedJob, complete, heartbeat


def ingest(services: Services, claimed: ClaimedJob) -> None:
    with services.database.session() as session:
        document = session.get_one(Document, claimed.document_id)
    data = services.storage.get(document.object_key)
    parsed = parse(data, document.mime)
    heartbeat(services.database, claimed)
    with services.database.session() as session:
        complete(session, claimed)
        session.get_one(Document, document.id).page_count = parsed.page_count

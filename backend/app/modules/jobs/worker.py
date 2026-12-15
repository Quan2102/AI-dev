"""Runs queued jobs inside the API process while the host is awake."""

import logging
import threading

from sqlalchemy.exc import SQLAlchemyError

from app.core.container import Services
from app.core.errors import AppError
from app.modules.documents.service import purge_document
from app.modules.ingestion.parsing import ParseError
from app.modules.ingestion.pipeline import ingest
from app.modules.jobs import service as jobs

logger = logging.getLogger("studyflow.worker")


def run_next_job(services: Services) -> bool:
    """Process one due job. Return False when nothing is due."""
    claimed = jobs.claim(services.database)
    if claimed is None:
        return False
    try:
        if claimed.kind == "delete":
            purge_document(services, claimed.document_id)
        else:
            ingest(services, claimed)
    except jobs.LeaseLost:
        logger.info("job %s: lease lost", claimed.id)
    except Exception as exc:
        _record_failure(services, claimed, exc)
    else:
        logger.info("job %s: %s done, attempt %d", claimed.id, claimed.kind, claimed.attempt)
    return True


def _record_failure(services: Services, claimed: jobs.ClaimedJob, exc: Exception) -> None:
    code, permanent, retry_after = "processing_failed", False, None
    if isinstance(exc, ParseError):
        code, permanent = exc.code, True
    elif isinstance(exc, AppError):
        code, retry_after = exc.code, exc.retry_after
        # 429 and 5xx pass with time. Anything else needs the learner to act.
        permanent = exc.status < 500 and exc.status != 429
    # The message may quote document text, so only the type is logged.
    logger.warning("job %s: %s (%s)", claimed.id, code, type(exc).__name__)
    try:
        jobs.fail(services.database, claimed, code, permanent=permanent, retry_after=retry_after)
    except jobs.LeaseLost:
        logger.info("job %s: lease lost", claimed.id)


class Worker:
    """Polling threads. The database enforces the global limit across processes."""

    POLL_SECONDS = 1.0

    def __init__(self, services: Services) -> None:
        self._services = services
        self._stop = threading.Event()
        self._threads = [
            threading.Thread(target=self._loop, name=f"worker-{n}", daemon=True)
            for n in range(jobs.MAX_CONCURRENT)
        ]

    def start(self) -> None:
        for thread in self._threads:
            thread.start()

    def stop(self) -> None:
        """Let running jobs finish briefly. An unfinished job is reclaimed after its lease."""
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=10)

    def _loop(self) -> None:
        while not self._stop.is_set():
            try:
                busy = run_next_job(self._services)
            except SQLAlchemyError as exc:
                logger.warning("queue unavailable (%s)", type(exc).__name__)
                busy = False
            if not busy:
                self._stop.wait(self.POLL_SECONDS)

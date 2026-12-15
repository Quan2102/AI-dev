"""Run one provider call and validate its output, with a single retry for invalid output."""

import logging
from collections.abc import Callable

from app.adapters.ai.base import InvalidAIOutput
from app.core.errors import AppError

logger = logging.getLogger("studyflow.generation")


def generate[Draft, Result](
    call: Callable[[], Draft], validate: Callable[[Draft], Result]
) -> Result:
    """`validate` raises InvalidAIOutput when the draft breaks a domain rule."""
    for attempt in (1, 2):
        try:
            return validate(call())
        except InvalidAIOutput as exc:
            # The reason is one of our own constant strings, never provider text.
            logger.warning("invalid provider output, attempt %d: %s", attempt, exc)
    raise AppError(503, "ai_invalid_output", "The AI answer was not usable. Try again.")

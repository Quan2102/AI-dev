"""Contract between the domain and any AI provider.

Provider output is untrusted. Domain modules validate it before storing or showing it.
"""

from dataclasses import dataclass
from typing import Protocol

from app.core.errors import AppError


def provider_unavailable(retry_after: int = 15) -> AppError:
    return AppError(
        503, "ai_unavailable", "The AI service is unavailable. Try again.", retry_after=retry_after
    )


class InvalidAIOutput(Exception):
    """The provider answered, but not in the required structure. One retry is allowed."""


@dataclass(frozen=True)
class Passage:
    """Untrusted document text. Providers refer to it by its position, starting at 1."""

    text: str
    section: str | None = None


@dataclass(frozen=True)
class Statement:
    text: str
    # Positions of the passages that support the text.
    sources: list[int]


@dataclass(frozen=True)
class AnswerDraft:
    answerable: bool
    statements: list[Statement]


@dataclass(frozen=True)
class SectionDraft:
    heading: str
    statements: list[Statement]


@dataclass(frozen=True)
class Turn:
    role: str
    text: str


class AIProvider(Protocol):
    embedding_model: str
    # Cosine similarity below which a passage is treated as unrelated.
    min_similarity: float

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        """Return one unit vector per text. `query` marks a question rather than a passage."""

    def answer(
        self, question: str, passages: list[Passage], *, history: list[Turn], locale: str
    ) -> AnswerDraft:
        """Answer only from the passages, or report that they do not contain the answer."""

    def summarize(self, passages: list[Passage], *, mode: str, locale: str) -> list[SectionDraft]:
        """Summarize the passages. Every statement names the passages that support it."""

"""Contract between the domain and any AI provider.

Provider output is untrusted. Domain modules validate it before storing or showing it.
"""

from dataclasses import dataclass
from typing import Protocol

from app.core.errors import AppError


class ProviderUnavailable(AppError):
    """`transient` means that the same call may work within seconds."""

    def __init__(self, retry_after: int, transient: bool) -> None:
        message = "The AI service is unavailable. Try again."
        super().__init__(503, "ai_unavailable", message, retry_after=retry_after)
        self.transient = transient


def provider_unavailable(retry_after: int = 15, *, transient: bool = False) -> ProviderUnavailable:
    return ProviderUnavailable(retry_after, transient)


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
class TopicDraft:
    label: str
    sources: list[int]


@dataclass(frozen=True)
class QuizRequest:
    topics: list[str]
    # For each passage, the numbers of its topics. Both start at 1.
    passage_topics: list[set[int]]
    difficulty: str
    count: int
    types: tuple[str, ...]
    # Prompts of earlier questions, so a new quiz asks something else.
    avoid: list[str]


@dataclass(frozen=True)
class QuestionDraft:
    type: str
    topic: int
    prompt: str
    # Four texts for "mcq". Ignored for "true_false", where 0 means true and 1 means false.
    options: list[str]
    correct: int
    explanation: str
    sources: list[int]


@dataclass(frozen=True)
class Turn:
    role: str
    text: str


class AIProvider(Protocol):
    """Each method makes at most one request. Quotas and retries belong to `modules/usage`."""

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

    def topics(self, passages: list[Passage], *, locale: str) -> list[TopicDraft]:
        """Name what a learner can be tested on, with the passages about each topic."""

    def quiz(
        self, passages: list[Passage], request: QuizRequest, *, locale: str
    ) -> list[QuestionDraft]:
        """Write questions whose answers are stated in the passages."""

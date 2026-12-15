"""Rank what to study next, from evidence only (PRD section 5)."""

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.modules.learning.mastery import band

Kind = Literal["review", "diagnose", "develop", "refresh"]

# Weak topics first, then unknown ones. PRD section 5 does not place "developing" topics;
# they come before the strong topics, which need the least attention.
ORDER: tuple[Kind, ...] = ("review", "diagnose", "develop", "refresh")
KINDS: dict[str | None, Kind] = {
    "needs_review": "review",
    None: "diagnose",
    "developing": "develop",
    "strong": "refresh",
}
DIFFICULTY: dict[Kind, Literal["easy", "medium", "hard"]] = {
    "review": "easy",
    "diagnose": "medium",
    "develop": "medium",
    "refresh": "hard",
}


@dataclass(frozen=True)
class TopicState:
    id: UUID
    score: float | None
    assessed_at: datetime | None


@dataclass(frozen=True)
class Recommendation:
    topic: TopicState
    kind: Kind
    difficulty: Literal["easy", "medium", "hard"]


def rank(topics: list[TopicState]) -> list[Recommendation]:
    """Order by need, then weakest, then oldest assessment, then stable identifier."""

    def key(topic: TopicState) -> tuple[int, float, float, int]:
        kind = KINDS[band(topic.score)]
        # Strong topics are refreshed by age alone.
        score = 0.0 if topic.score is None or kind == "refresh" else topic.score
        age = topic.assessed_at.timestamp() if topic.assessed_at else 0.0
        return ORDER.index(kind), score, age, topic.id.int

    ranked = []
    for topic in sorted(topics, key=key):
        kind = KINDS[band(topic.score)]
        ranked.append(Recommendation(topic, kind, DIFFICULTY[kind]))
    return ranked

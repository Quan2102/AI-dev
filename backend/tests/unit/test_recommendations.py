from datetime import UTC, datetime
from uuid import UUID

from app.modules.learning.recommendations import TopicState, rank


def topic(number: int, score: float | None, day: int = 1) -> TopicState:
    assessed = None if score is None else datetime(2026, 12, day, tzinfo=UTC)
    return TopicState(id=UUID(int=number), score=score, assessed_at=assessed)


def order(*topics: TopicState) -> list[tuple[int, str]]:
    return [(item.topic.id.int, item.kind) for item in rank(list(topics))]


def test_weak_then_unknown_then_developing_then_strong():
    assert order(topic(1, 95), topic(2, None), topic(3, 65), topic(4, 20)) == [
        (4, "review"),
        (2, "diagnose"),
        (3, "develop"),
        (1, "refresh"),
    ]


def test_the_weakest_topic_comes_first():
    assert [number for number, _ in order(topic(1, 40), topic(2, 10), topic(3, 30))] == [2, 3, 1]


def test_ties_are_broken_by_the_oldest_assessment_then_by_identifier():
    assert [n for n, _ in order(topic(1, 30, 9), topic(2, 30, 2))] == [2, 1]
    assert [n for n, _ in order(topic(3, 30, 2), topic(2, 30, 2))] == [2, 3]
    assert [n for n, _ in order(topic(9, None), topic(4, None))] == [4, 9]


def test_the_oldest_strong_topic_is_refreshed_first_whatever_its_score():
    assert [n for n, _ in order(topic(1, 81, 9), topic(2, 99, 2))] == [2, 1]


def test_zero_is_weak_and_not_unknown():
    assert order(topic(1, 0)) == [(1, "review")]
    assert rank([]) == []


def test_the_quiz_difficulty_follows_the_need():
    kinds = {
        item.kind: item.difficulty
        for item in rank([topic(1, 95), topic(2, None), topic(3, 65), topic(4, 20)])
    }
    assert kinds == {
        "review": "easy",
        "diagnose": "medium",
        "develop": "medium",
        "refresh": "hard",
    }

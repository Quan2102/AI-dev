import pytest

from app.modules.learning.mastery import Result, band, is_low_confidence, next_score, topic_accuracy


def test_accuracy_weights_harder_questions_more():
    assert topic_accuracy([Result(True, "easy"), Result(False, "easy")]) == 0.5
    # 2 of the 3 weighted points come from the hard question.
    assert topic_accuracy([Result(True, "hard"), Result(False, "easy")]) == pytest.approx(2 / 3)
    assert topic_accuracy([Result(False, "medium"), Result(True, "easy")]) == pytest.approx(0.4)
    assert topic_accuracy([Result(False, "hard")]) == 0


def test_the_first_assessment_sets_the_score():
    assert next_score(None, 0.6) == pytest.approx(60)
    assert next_score(None, 0) == 0


def test_later_assessments_move_the_score_by_thirty_percent():
    assert next_score(30, 0.8) == pytest.approx(45)  # the example in PRD section 5
    assert next_score(0, 1) == pytest.approx(30)  # a known zero is not "unknown"
    assert next_score(100, 1) == pytest.approx(100)
    assert next_score(0, 0) == 0


@pytest.mark.parametrize(
    ("score", "expected"),
    [
        (0, "needs_review"),
        (49.9, "needs_review"),
        (50, "developing"),
        (79.9, "developing"),
        (80, "strong"),
        (100, "strong"),
        (None, None),
    ],
)
def test_bands(score: float | None, expected: str | None):
    assert band(score) == expected


def test_the_band_agrees_with_the_displayed_score():
    assert band(49.96) == "developing"  # shown as 50


def test_confidence_needs_five_distinct_questions():
    assert is_low_confidence(4)
    assert not is_low_confidence(5)

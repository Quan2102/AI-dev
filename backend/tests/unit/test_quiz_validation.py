from dataclasses import replace

import pytest

from app.adapters.ai.base import InvalidAIOutput, QuestionDraft
from app.modules.quiz.validation import QuizRules, fingerprint, validate_quiz

RULES = QuizRules(
    count=5,
    types=("mcq", "true_false"),
    # Passage 1 belongs to topic 1, passages 2 and 3 to topic 2.
    passage_topics=[{1}, {2}, {2}],
    locale="vi",
)
MCQ = QuestionDraft(
    type="mcq",
    topic=1,
    prompt="Khóa công khai gồm gì?",
    options=["n và e", "n và d", "p và q", "chỉ d"],
    correct=0,
    explanation="Khóa công khai gồm n và e.",
    sources=[1],
)
TRUE_FALSE = QuestionDraft(
    type="true_false",
    topic=2,
    prompt="AES là mã đối xứng.",
    options=[],
    correct=0,
    explanation="AES dùng một khóa chung.",
    sources=[2],
)


def quiz(*changed: QuestionDraft) -> list[QuestionDraft]:
    """Five valid questions, with the first ones replaced."""
    filler = [replace(MCQ, prompt=f"Câu {n}?") for n in range(5 - len(changed))]
    return [*changed, *filler]


def test_a_valid_quiz_is_accepted():
    questions = validate_quiz(quiz(MCQ, TRUE_FALSE), RULES)
    assert len(questions) == 5
    first = questions[0]
    assert [option["id"] for option in first.options] == ["a", "b", "c", "d"]
    correct = next(option for option in first.options if option["id"] == first.correct_answer)
    assert correct["text"] == "n và e"
    assert (first.topic, first.sources) == (1, [1])


def test_true_false_options_come_from_the_server():
    question = validate_quiz(quiz(replace(TRUE_FALSE, options=["Có", "Không"], correct=1)), RULES)[
        0
    ]
    assert question.options == [{"id": "true", "text": "Đúng"}, {"id": "false", "text": "Sai"}]
    assert question.correct_answer == "false"


def test_the_correct_option_is_not_always_first():
    answers = {
        question.correct_answer for _ in range(20) for question in validate_quiz(quiz(), RULES)
    }
    assert len(answers) > 1


def test_extra_questions_are_cut():
    assert len(validate_quiz([*quiz(), replace(MCQ, prompt="Thừa?")], RULES)) == 5


@pytest.mark.parametrize(
    "draft",
    [
        replace(MCQ, options=["n và e", "N  và e", "p", "q"]),
        replace(MCQ, options=["n và e", "p", "q"]),
        replace(MCQ, options=["n và e", "p", "q", "  "]),
        replace(MCQ, correct=4),
        replace(MCQ, correct=-1),
        replace(MCQ, prompt="  "),
        replace(MCQ, prompt="x" * 1001),
        replace(MCQ, explanation=""),
        replace(MCQ, sources=[]),
        replace(MCQ, sources=[99]),
        replace(MCQ, topic=0),
        replace(MCQ, topic=3),
        replace(MCQ, sources=[2]),
        replace(MCQ, type="essay"),
        replace(TRUE_FALSE, correct=2),
        replace(MCQ, prompt="Câu 1?"),
    ],
    ids=[
        "duplicate option",
        "three options",
        "blank option",
        "correct out of range",
        "negative correct",
        "blank prompt",
        "long prompt",
        "no explanation",
        "no source",
        "unknown source",
        "topic zero",
        "unknown topic",
        "source of another topic",
        "unknown type",
        "true or false out of range",
        "repeated question",
    ],
)
def test_one_invalid_question_rejects_the_quiz(draft: QuestionDraft):
    with pytest.raises(InvalidAIOutput):
        validate_quiz(quiz(draft), RULES)


def test_too_few_questions_or_a_type_that_was_not_requested_is_rejected():
    with pytest.raises(InvalidAIOutput):
        validate_quiz(quiz()[:4], RULES)
    with pytest.raises(InvalidAIOutput):
        validate_quiz(quiz(TRUE_FALSE), replace(RULES, types=("mcq",)))


def test_unknown_sources_are_dropped_when_a_valid_one_remains():
    assert validate_quiz(quiz(replace(MCQ, sources=[99, 1, 1])), RULES)[0].sources == [1]


def test_options_that_differ_only_in_symbols_are_distinct():
    draft = replace(MCQ, options=["x + 1", "x - 1", "C++", "C#"])
    assert len(validate_quiz(quiz(draft), RULES)[0].options) == 4


def test_fingerprint_ignores_case_spacing_and_final_punctuation():
    assert fingerprint("RSA là gì?") == fingerprint("  rsa  là gì ")
    assert fingerprint("x + 1 bằng mấy?") != fingerprint("x - 1 bằng mấy?")

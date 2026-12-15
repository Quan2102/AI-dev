"""Accept a generated quiz only when every question can be graded and traced to a source."""

import random
import re
from dataclasses import dataclass

from app.adapters.ai.base import InvalidAIOutput, QuestionDraft

OPTION_IDS = ("a", "b", "c", "d")
TRUE_FALSE = {"vi": ("Đúng", "Sai"), "en": ("True", "False")}
MAX_PROMPT = 1000
MAX_OPTION = 300
MAX_EXPLANATION = 1500


@dataclass(frozen=True)
class QuizRules:
    count: int
    types: tuple[str, ...]
    # For each passage, the numbers of the topics it belongs to. Both start at 1.
    passage_topics: list[set[int]]
    locale: str


@dataclass(frozen=True)
class ValidQuestion:
    type: str
    topic: int
    prompt: str
    options: list[dict[str, str]]
    correct_answer: str
    explanation: str
    sources: list[int]
    fingerprint: str


def fingerprint(text: str) -> str:
    """Equality key for prompts and options. Symbols count: "x + 1" is not "x - 1"."""
    return re.sub(r"[\s.?!:…]+$", "", " ".join(text.casefold().split()))


def _text(value: str, limit: int, name: str) -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > limit:
        raise InvalidAIOutput(f"{name} is blank or too long")
    return cleaned


def _options(draft: QuestionDraft, locale: str) -> tuple[list[dict[str, str]], str]:
    if draft.type == "true_false":
        # Fixed here, so the provider cannot produce a third or a misleading option.
        ids = ("true", "false")
        if not 0 <= draft.correct < len(ids):
            raise InvalidAIOutput("correct answer out of range")
        texts = TRUE_FALSE[locale]
        options = [{"id": key, "text": text} for key, text in zip(ids, texts, strict=True)]
        return options, ids[draft.correct]
    texts = [_text(option, MAX_OPTION, "option") for option in draft.options]
    if len(texts) != len(OPTION_IDS) or len({fingerprint(text) for text in texts}) != len(texts):
        raise InvalidAIOutput("options are not four distinct texts")
    if not 0 <= draft.correct < len(texts):
        raise InvalidAIOutput("correct answer out of range")
    # Providers tend to put the correct option first.
    order = random.sample(range(len(texts)), len(texts))
    options = [
        {"id": key, "text": texts[index]} for key, index in zip(OPTION_IDS, order, strict=True)
    ]
    return options, OPTION_IDS[order.index(draft.correct)]


def _question(draft: QuestionDraft, rules: QuizRules) -> ValidQuestion:
    if draft.type not in rules.types:
        raise InvalidAIOutput("question type was not requested")
    prompt = _text(draft.prompt, MAX_PROMPT, "prompt")
    sources = [n for n in dict.fromkeys(draft.sources) if 1 <= n <= len(rules.passage_topics)]
    if not any(draft.topic in rules.passage_topics[n - 1] for n in sources):
        raise InvalidAIOutput("no source supports the topic")
    options, correct_answer = _options(draft, rules.locale)
    return ValidQuestion(
        type=draft.type,
        topic=draft.topic,
        prompt=prompt,
        options=options,
        correct_answer=correct_answer,
        explanation=_text(draft.explanation, MAX_EXPLANATION, "explanation"),
        sources=sources,
        fingerprint=fingerprint(prompt),
    )


def validate_quiz(drafts: list[QuestionDraft], rules: QuizRules) -> list[ValidQuestion]:
    if len(drafts) < rules.count:
        raise InvalidAIOutput("too few questions")
    questions = [_question(draft, rules) for draft in drafts[: rules.count]]
    if len({question.fingerprint for question in questions}) != len(questions):
        raise InvalidAIOutput("repeated question")
    return questions

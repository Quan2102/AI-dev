"""Deterministic, extractive stand-in for tests and the labeled demo.

It copies and rearranges words from the supplied passages. It shows that the pipeline
works; it says nothing about the quality of a real model.
"""

import hashlib
import math
import re
from collections import Counter

from app.adapters.ai.base import AnswerDraft, Passage, Statement, Turn
from app.core.config import SCHEMA_EMBEDDING_DIMENSION
from app.core.text import fold, sentences, words

# Folded function words that would make unrelated sentences look alike.
STOPWORDS = frozenset(
    """a an and are as at be by can do does for from how in is it its of on or that the their this
    to was what when where which who why with
    ai bao bang bi boi cac cai can cho chi co con cua cung da dang de den di do duoc gi giua hay
    hoac khi khong la lam len lai mot moi nao nay nen neu nhu nhung o qua ra rang rat sao se so su
    tai tat tham the theo thi thong tren trong truoc tu tung va vao ve vi viec voi""".split()  # noqa: SIM905
)


def content_words(text: str) -> list[str]:
    return [word for word in words(text) if word not in STOPWORDS and len(word) > 1]


def exact_words(text: str) -> set[str]:
    """Content words with their diacritics, because "thủ" and "thứ" are different words."""
    return {
        word
        for word in re.findall(r"\w+", text.lower())
        if fold(word) not in STOPWORDS and len(word) > 1
    }


def without_markers(text: str) -> str:
    return re.sub(r"\s*\[\d+\]", "", text)


class MockAIProvider:
    embedding_model = "mock-hash-768"
    min_similarity = 0.02

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        return [self._vector(text) for text in texts]

    @staticmethod
    def _vector(text: str) -> list[float]:
        vector = [0.0] * SCHEMA_EMBEDDING_DIMENSION
        for word, count in Counter(content_words(text)).items():
            digest = hashlib.sha256(word.encode()).digest()
            sign = 1 if digest[4] % 2 else -1
            index = int.from_bytes(digest[:4]) % SCHEMA_EMBEDDING_DIMENSION
            vector[index] += sign * (1 + math.log(count))
        length = math.hypot(*vector)
        if length == 0:
            vector[0] = 1.0
            return vector
        return [value / length for value in vector]

    def answer(
        self, question: str, passages: list[Passage], *, history: list[Turn], locale: str
    ) -> AnswerDraft:
        """Quote the sentences that contain most of the question's words."""
        typed_without_marks = question.isascii()

        def keywords(text: str) -> set[str]:
            return set(content_words(text)) if typed_without_marks else exact_words(text)

        wanted = keywords(question)
        if not wanted:
            return AnswerDraft(False, [])
        needed = max(min(2, len(wanted)), math.ceil(0.6 * len(wanted)))
        matches = [
            (len(wanted & keywords(sentence)), position, sentence)
            for position, passage in enumerate(passages, start=1)
            for sentence in sentences(passage.text)
        ]
        best = max((score for score, _, _ in matches), default=0)
        if best < needed:
            return AnswerDraft(False, [])
        chosen = [match for match in matches if match[0] == best][:3]
        return AnswerDraft(
            True, [Statement(without_markers(text), [position]) for _, position, text in chosen]
        )

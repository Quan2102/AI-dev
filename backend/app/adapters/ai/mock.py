"""Deterministic, extractive stand-in for tests and the labeled demo.

It copies and rearranges words from the supplied passages. It shows that the pipeline
works; it says nothing about the quality of a real model.
"""

import hashlib
import math
import re
from collections import Counter

from app.adapters.ai.base import (
    AnswerDraft,
    Passage,
    QuestionDraft,
    QuizRequest,
    SectionDraft,
    Statement,
    TopicDraft,
    Turn,
)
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


def phrases(text: str) -> list[str]:
    """Pairs of neighboring content words, such as "số nguyên"."""
    pairs = re.findall(r"(?=\b(\w+ \w+)\b)", text)
    return [
        pair
        for pair in dict.fromkeys(pairs)
        if all(len(word) > 1 and fold(word) not in STOPWORDS for word in pair.split())
    ]


def main_term(text: str) -> str:
    """An abbreviation such as RSA, else the most frequent phrase, else the first words."""
    for found in (re.findall(r"\b[A-Z][A-Z0-9]+\b", text), re.findall(r"(?=\b(\w+ \w+)\b)", text)):
        usable = [term for term in found if len(content_words(term)) == len(term.split())]
        if usable:
            return Counter(usable).most_common(1)[0][0]
    return " ".join(text.split()[:6])[:80]


def without_markers(text: str) -> str:
    return re.sub(r"\s*\[\d+\]", "", text)


# Passages to use and sentences to copy from each one.
SUMMARY_SIZE = {
    "quick": (5, 1),
    "detailed": (20, 3),
    "key_concepts": (12, 1),
    "exam_review": (12, 2),
}
DEFINITION = re.compile(r"\b(là|gồm|is|are|means)\b")
EXAM_FACT = re.compile(r"\d|\b(phải|không|nếu|vì|must|not|if|because)\b", re.IGNORECASE)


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

    def summarize(self, passages: list[Passage], *, mode: str, locale: str) -> list[SectionDraft]:
        """Copy sentences, preferring definitions or facts when the mode asks for them."""
        most_passages, per_passage = SUMMARY_SIZE[mode]
        preferred = {"key_concepts": DEFINITION, "exam_review": EXAM_FACT}.get(mode)
        default_heading = "Nội dung chính" if locale == "vi" else "Main points"
        step = max(1, math.ceil(len(passages) / most_passages))
        sections: list[SectionDraft] = []
        for position in range(1, len(passages) + 1, step):
            passage = passages[position - 1]
            found = sentences(passage.text)
            if preferred:
                found.sort(key=lambda sentence: not preferred.search(sentence))
            heading = passage.section or default_heading
            if not sections or sections[-1].heading != heading:
                sections.append(SectionDraft(heading, []))
            sections[-1].statements.extend(
                Statement(without_markers(text), [position]) for text in found[:per_passage]
            )
        return sections

    def topics(self, passages: list[Passage], *, locale: str) -> list[TopicDraft]:
        """Use section titles, or the main term of a passage without one."""
        sources: dict[str, list[int]] = {}
        for position, passage in enumerate(passages, start=1):
            label = (passage.section or main_term(passage.text))[:80]
            sources.setdefault(label, []).append(position)
        return [TopicDraft(label, positions) for label, positions in sources.items()]

    def quiz(
        self, passages: list[Passage], request: QuizRequest, *, locale: str
    ) -> list[QuestionDraft]:
        """Blank out a phrase, or replace it to make a false statement."""
        vietnamese = locale == "vi"
        blank_label = "Điền vào chỗ trống" if vietnamese else "Fill in the blank"
        quote_label = "Tài liệu viết" if vietnamese else "The document says"
        quoted = [
            (order, position, sentence)
            for position, passage in enumerate(passages, start=1)
            for order, sentence in enumerate(sentences(passage.text))
            if len(sentence.split()) > 6
        ]
        # Take turns between passages, and use a sentence again only when all have been used.
        candidates = [
            (rank, order, position, sentence, phrase)
            for order, position, sentence in quoted
            for rank, phrase in enumerate(reversed(phrases(sentence)))
        ]
        candidates.sort(key=lambda item: item[:3])
        pool = list(dict.fromkeys(item[4] for item in candidates))
        used = set(request.avoid)
        drafts: list[QuestionDraft] = []
        for index, (_, _, position, sentence, phrase) in enumerate(candidates):
            if len(drafts) == request.count:
                break
            rotated = pool[index % len(pool) :] + pool[: index % len(pool)]
            others = [item for item in rotated if item.lower() not in sentence.lower()][:3]
            if len({item.lower() for item in others}) < 3:
                continue
            kind = request.types[len(drafts) % len(request.types)]
            correct = 0
            if kind == "mcq":
                blank = sentence.replace(phrase, "_____", 1)
                prompt = f"{blank_label}: {blank}"
            else:
                correct = int(index % 3 != 0)
                prompt = sentence.replace(phrase, others[0], 1) if correct else sentence
            if prompt in used:
                continue
            used.add(prompt)
            drafts.append(
                QuestionDraft(
                    type=kind,
                    topic=min(request.passage_topics[position - 1]),
                    prompt=prompt,
                    options=[phrase, *others] if kind == "mcq" else [],
                    correct=correct,
                    explanation=f"{quote_label}: {sentence}",
                    sources=[position],
                )
            )
        return drafts

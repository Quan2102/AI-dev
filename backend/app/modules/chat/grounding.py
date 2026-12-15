"""Keep only statements that cite a retrieved passage, and locate the supporting text."""

import re
from dataclasses import dataclass

from app.adapters.ai.base import AnswerDraft
from app.core.text import sentence_spans, words

MAX_QUOTE = 320
_MARKER = re.compile(r"\s*\[\d+(?:\s*,\s*\d+)*\]")


@dataclass(frozen=True)
class GroundedAnswer:
    text: str
    # Passage positions in citation order: the first one is shown as [1].
    passages: list[int]


def with_markers(text: str, numbers: list[int]) -> str:
    """Put "[1] [2]" before the closing punctuation."""
    body = text.rstrip()
    end = re.search(r"[.!?…:;]+$", body)
    stop = end.group() if end else ""
    body = body[: len(body) - len(stop)]
    return " ".join([body, *(f"[{number}]" for number in numbers)]) + stop


def clean_statement(text: str) -> str:
    """Remove bracketed numbers that came from the provider. Return "" when no words remain."""
    cleaned = _MARKER.sub("", text).strip()
    return cleaned if words(cleaned) else ""


def ground(draft: AnswerDraft, passage_count: int) -> GroundedAnswer | None:
    """Return None when nothing in the draft is supported. The caller then abstains."""
    if not draft.answerable:
        return None
    order: list[int] = []
    parts: list[str] = []
    for statement in draft.statements:
        sources = [n for n in dict.fromkeys(statement.sources) if 1 <= n <= passage_count]
        # Only the numbers added below count as citations, so others are removed first.
        text = clean_statement(statement.text)
        if not sources or not text:
            continue
        order += [source for source in sources if source not in order]
        parts.append(with_markers(text, [order.index(source) + 1 for source in sources]))
    return GroundedAnswer(" ".join(parts), order) if parts else None


def claim_before(text: str, number: int) -> str:
    """The sentence that carries the citation [number]."""
    end = text.find(f"[{number}]")
    if end < 0:
        return ""
    previous = [match.end() for match in re.finditer(r"[.!?…]\s", text[:end])]
    return _MARKER.sub("", text[previous[-1] if previous else 0 : end])


def excerpt(passage: str, claim: str) -> str:
    """The part of a passage closest to the claim, cut at sentence boundaries."""
    if len(passage) <= MAX_QUOTE:
        return passage
    spans = sentence_spans(passage)
    wanted = set(words(claim))
    scores = [len(wanted & set(words(passage[start:end]))) for start, end in spans]
    first = last = scores.index(max(scores))
    while True:
        # Add the next sentence, then the previous one, while both the quote and "…" fit.
        if last + 1 < len(spans) and spans[last + 1][1] - spans[first][0] <= MAX_QUOTE - 4:
            last += 1
        elif first > 0 and spans[last][1] - spans[first - 1][0] <= MAX_QUOTE - 4:
            first -= 1
        else:
            break
    start, end = spans[first][0], min(spans[last][1], spans[first][0] + MAX_QUOTE - 4)
    return ("… " if start > 0 else "") + passage[start:end] + (" …" if end < len(passage) else "")

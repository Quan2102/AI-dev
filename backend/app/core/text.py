"""Text helpers shared by topic merging, question fingerprints and the mock provider."""

import re
import unicodedata


def fold(text: str) -> str:
    """Lower-case and strip diacritics, so "Mật mã" equals "mat ma"."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def words(text: str) -> list[str]:
    return re.findall(r"\w+", fold(text))


_SENTENCE = re.compile(r"[^\n]+?(?:[.!?…]+(?=\s)|(?=\n)|\Z)")


def sentence_spans(text: str) -> list[tuple[int, int]]:
    """Start and end of each sentence, without surrounding spaces."""
    spans = []
    for match in _SENTENCE.finditer(text):
        sentence = match.group()
        start = match.start() + len(sentence) - len(sentence.lstrip())
        if sentence.strip():
            spans.append((start, match.start() + len(sentence.rstrip())))
    return spans


def sentences(text: str) -> list[str]:
    return [text[start:end] for start, end in sentence_spans(text)]


def normalized(text: str) -> str:
    """Canonical form for equality: case, marks, punctuation and spacing are ignored."""
    return " ".join(words(text))

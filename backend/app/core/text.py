"""Text helpers shared by topic merging, question fingerprints and the mock provider."""

import re
import unicodedata


def fold(text: str) -> str:
    """Lower-case and strip diacritics, so "Mật mã" equals "mat ma"."""
    decomposed = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def words(text: str) -> list[str]:
    return re.findall(r"\w+", fold(text))


def normalized(text: str) -> str:
    """Canonical form for equality: case, marks, punctuation and spacing are ignored."""
    return " ".join(words(text))

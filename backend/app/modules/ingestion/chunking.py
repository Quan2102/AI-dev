"""Split a document into overlapping passages that each belong to one page or section."""

import re
from dataclasses import dataclass

from app.modules.ingestion.parsing import Segment

# About 500 and 80 tokens for Vietnamese and English prose.
TARGET_WORDS = 350
OVERLAP_WORDS = 56

# Text between segments in the document-wide character offsets.
SEPARATOR = "\n\n"

_SENTENCE = re.compile(r".+?(?:[.!?…]+(?=\s)|\n\n|\Z)", re.DOTALL)


@dataclass(frozen=True)
class ChunkDraft:
    ordinal: int
    text: str
    char_start: int
    char_end: int
    page: int | None
    section: str | None


def chunk(segments: list[Segment]) -> list[ChunkDraft]:
    chunks: list[ChunkDraft] = []
    offset = 0
    for segment in segments:
        for start, end in _windows(segment.text):
            chunks.append(
                ChunkDraft(
                    ordinal=len(chunks),
                    text=segment.text[start:end],
                    char_start=offset + start,
                    char_end=offset + end,
                    page=segment.page,
                    section=segment.section,
                )
            )
        offset += len(segment.text) + len(SEPARATOR)
    return chunks


def _units(text: str) -> list[tuple[int, int, int]]:
    """Sentences as (start, end, words). An overlong one is cut between words."""
    units = []
    for match in _SENTENCE.finditer(text):
        words = list(re.finditer(r"\S+", match.group()))
        for first in range(0, len(words), TARGET_WORDS):
            piece = words[first : first + TARGET_WORDS]
            units.append(
                (match.start() + piece[0].start(), match.start() + piece[-1].end(), len(piece))
            )
    return units


def _windows(text: str) -> list[tuple[int, int]]:
    units = _units(text)
    windows: list[tuple[int, int]] = []
    first = 0
    while first < len(units):
        last, size = first, 0
        while last < len(units) and size + units[last][2] <= TARGET_WORDS:
            size += units[last][2]
            last += 1
        windows.append((units[first][0], units[last - 1][1]))
        if last == len(units):
            break
        # Repeat the closing sentences, as long as the next one still fits after them.
        following, shared = last, 0
        while following - 1 > first and shared + units[following - 1][2] <= OVERLAP_WORDS:
            following -= 1
            shared += units[following][2]
        first = following if shared + units[last][2] <= TARGET_WORDS else last
    return windows

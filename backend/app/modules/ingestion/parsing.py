"""Turn a stored file into normalized text with real source locations.

PDF text is tied to pages. DOCX and TXT have no reliable page numbers, so they carry sections.
"""

import io
import re
import threading
import unicodedata
from collections.abc import Iterator
from dataclasses import dataclass

import docx
import pymupdf
from docx.table import Table
from docx.text.paragraph import Paragraph

from app.core.errors import AppError
from app.modules.documents.validation import DOCX, PDF, decode_text

MAX_PAGES = 50
MAX_CHARACTERS = 100_000
MIN_CHARACTERS = 3

# MuPDF keeps global state and must not run in two threads at once.
_mupdf_lock = threading.Lock()
pymupdf.TOOLS.mupdf_display_errors(False)
pymupdf.TOOLS.mupdf_display_warnings(False)


class ParseError(Exception):
    """The file itself is the problem. Processing it again cannot help."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Segment:
    """Continuous text from one page or one section."""

    text: str
    page: int | None = None
    section: str | None = None


@dataclass(frozen=True)
class ParsedDocument:
    segments: list[Segment]
    page_count: int | None


def clean(text: str) -> str:
    """One paragraph: NFC, no control characters, single spaces."""
    text = unicodedata.normalize("NFC", text)
    text = "".join(" " if char.isspace() else char for char in text)
    text = "".join(char for char in text if unicodedata.category(char) not in ("Cc", "Cs", "Co"))
    return re.sub(r" +", " ", text).strip()


def parse(data: bytes, mime: str) -> ParsedDocument:
    if mime == PDF:
        with _mupdf_lock:
            parsed = _parse_pdf(data)
    elif mime == DOCX:
        parsed = ParsedDocument(_by_section(_docx_paragraphs(data)), None)
    else:
        parsed = ParsedDocument(_by_section(_txt_paragraphs(data)), None)
    length = sum(len(segment.text) for segment in parsed.segments)
    if length < MIN_CHARACTERS:
        raise ParseError("no_text_layer" if mime == PDF else "empty_text")
    if length > MAX_CHARACTERS:
        raise ParseError("too_much_text")
    return parsed


def _parse_pdf(data: bytes) -> ParsedDocument:
    try:
        with pymupdf.open(stream=data, filetype="pdf") as document:
            if document.needs_pass:
                raise ParseError("encrypted_file")
            if document.page_count > MAX_PAGES:
                raise ParseError("too_many_pages")
            if document.page_count == 0:
                raise ParseError("malformed_file")
            segments = []
            for number, page in enumerate(document, start=1):
                blocks = page.get_text("blocks", sort=True)
                # Block type 0 is text; type 1 is an image.
                paragraphs = [clean(block[4]) for block in blocks if block[6] == 0]
                text = "\n\n".join(filter(None, paragraphs))
                if text:
                    segments.append(Segment(text, page=number))
            return ParsedDocument(segments, document.page_count)
    except (pymupdf.FileDataError, pymupdf.EmptyFileError, RuntimeError, ValueError):
        raise ParseError("malformed_file") from None


# A paragraph is (is_heading, text).
Marked = tuple[bool, str]


def _docx_paragraphs(data: bytes) -> Iterator[Marked]:
    try:
        blocks = list(docx.Document(io.BytesIO(data)).iter_inner_content())
    except Exception:
        # python-docx and lxml raise many types for damaged packages; all mean the same here.
        raise ParseError("malformed_file") from None
    for block in blocks:
        if isinstance(block, Paragraph):
            style = (block.style.name or "") if block.style else ""
            yield style.startswith(("Heading", "Title")), clean(block.text)
        elif isinstance(block, Table):
            for row in block.rows:
                yield False, " | ".join(filter(None, (clean(cell.text) for cell in row.cells)))


def _txt_paragraphs(data: bytes) -> Iterator[Marked]:
    try:
        text = decode_text(data)
    except AppError:
        raise ParseError("malformed_file") from None
    blocks = [block for block in re.split(r"\r?\n\s*\n", text) if block.strip()]
    for index, block in enumerate(blocks):
        line = clean(block)
        is_heading = (
            index + 1 < len(blocks)
            and "\n" not in block.strip()
            and len(line) <= 80
            and line[-1:] not in ".,:;?!…"
        )
        yield is_heading, line


def _by_section(paragraphs: Iterator[Marked]) -> list[Segment]:
    segments: list[Segment] = []
    section: str | None = None
    current: list[str] = []

    def close() -> None:
        if current:
            segments.append(Segment("\n\n".join(current), section=section))
            current.clear()

    for is_heading, text in paragraphs:
        if not text:
            continue
        if is_heading:
            close()
            section = text[:200]
        else:
            current.append(text)
    close()
    return segments

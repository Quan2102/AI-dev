"""Checks on an uploaded file before it is stored. Content is never trusted to match its name."""

import io
import unicodedata
import zipfile
from pathlib import PurePosixPath

from app.core.errors import AppError

PDF = "application/pdf"
DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
PPTX = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
TXT = "text/plain"

MAX_ZIP_ENTRIES = 2_000
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_FILENAME = 200


def rejected(code: str, message: str) -> AppError:
    return AppError(422, code, message)


def unsupported() -> AppError:
    return rejected("unsupported_file", "Use a PDF, DOCX, PPTX or TXT file")


def clean_filename(raw: str) -> str:
    """Keep the last path component and drop control and bidirectional characters."""
    name = PurePosixPath(raw.replace("\\", "/")).name
    name = "".join(char for char in name if unicodedata.category(char)[0] != "C").strip()
    if len(name) > MAX_FILENAME:
        suffix = PurePosixPath(name).suffix[:10]
        name = name[: MAX_FILENAME - len(suffix)] + suffix
    return name


def decode_text(data: bytes) -> str:
    encoding = "utf-16" if data[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        return data.decode(encoding)
    except UnicodeDecodeError:
        raise rejected("text_encoding", "Save the text file as UTF-8") from None


def detect_type(filename: str, data: bytes) -> str:
    """Return the MIME type when extension and content agree, otherwise raise 422."""
    if not data:
        raise rejected("empty_file", "The file is empty")
    match PurePosixPath(filename).suffix.lower():
        case ".pdf":
            if not data.startswith(b"%PDF-"):
                raise unsupported()
            return PDF
        case ".docx":
            _check_office(data, "word/document.xml")
            return DOCX
        case ".pptx":
            _check_office(data, "ppt/presentation.xml")
            return PPTX
        case ".txt":
            if "\x00" in decode_text(data):
                raise unsupported()
            return TXT
        case _:
            raise unsupported()


def _check_office(data: bytes, main_part: str) -> None:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
    except (zipfile.BadZipFile, ValueError, NotImplementedError):
        raise unsupported() from None
    names = {entry.filename.lower() for entry in entries}
    if not {"[content_types].xml", main_part} <= names:
        raise unsupported()
    # Binary parts hold macros or embedded programs, except the printer settings of PowerPoint.
    binary = (n for n in names if not n.startswith("ppt/printersettings/"))
    if any("vbaproject" in name or name.endswith(".bin") for name in binary):
        raise unsupported()
    # Declared sizes bound the work; zipfile fails if an entry expands past its declared size.
    if len(entries) > MAX_ZIP_ENTRIES or sum(e.file_size for e in entries) > MAX_ZIP_BYTES:
        raise unsupported()

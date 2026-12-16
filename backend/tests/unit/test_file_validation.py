import io
import zipfile

import pytest

from app.core.errors import AppError
from app.modules.documents.validation import DOCX, PDF, PPTX, TXT, clean_filename, detect_type
from tests import files


@pytest.mark.parametrize(
    ("name", "data", "mime"),
    [
        ("bai-giang.pdf", files.pdf(["x"]), PDF),
        ("BAI.PDF", files.pdf(["x"]), PDF),
        ("ghi-chu.docx", files.docx_file(), DOCX),
        # Contains a printerSettings1.bin, like many ordinary files from PowerPoint.
        ("slide.pptx", files.pptx_file(), PPTX),
        ("ghi-chu.txt", "Mật mã".encode(), TXT),
        ("bom.txt", "Mật mã".encode("utf-8-sig"), TXT),
        ("utf16.txt", "Mật mã".encode("utf-16"), TXT),
    ],
)
def test_supported_files_are_recognized(name: str, data: bytes, mime: str):
    assert detect_type(name, data) == mime


def empty_zip() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("readme.txt", "x")
    return buffer.getvalue()


@pytest.mark.parametrize(
    ("name", "data", "code"),
    [
        ("empty.txt", b"", "empty_file"),
        ("notes.exe", b"MZ\x90", "unsupported_file"),
        ("no-extension", b"text", "unsupported_file"),
        ("renamed.pdf", b"MZ\x90\x00", "unsupported_file"),
        ("renamed.docx", files.pdf(["x"]), "unsupported_file"),
        ("archive.docx", empty_zip(), "unsupported_file"),
        ("truncated.docx", files.docx_file()[:200], "unsupported_file"),
        ("renamed.pptx", files.docx_file(), "unsupported_file"),
        ("renamed-slides.docx", files.pptx_file(), "unsupported_file"),
        ("truncated.pptx", files.pptx_file()[:200], "unsupported_file"),
        ("old.ppt", b"\xd0\xcf\x11\xe0", "unsupported_file"),
        (
            "macro.pptx",
            files.with_zip_entry(files.pptx_file(), "ppt/vbaProject.bin", b"x"),
            "unsupported_file",
        ),
        (
            "bomb.pptx",
            files.with_zip_entry(files.pptx_file(), "ppt/media/zeros", bytes(60 * 1024 * 1024)),
            "unsupported_file",
        ),
        ("binary.txt", b"abc\x00def", "unsupported_file"),
        ("latin.txt", "déjà".encode("latin-1"), "text_encoding"),
        (
            "macro.docx",
            files.with_zip_entry(files.docx_file(), "word/vbaProject.bin", b"x"),
            "unsupported_file",
        ),
        (
            "bomb.docx",
            files.with_zip_entry(files.docx_file(), "word/media/zeros", bytes(60 * 1024 * 1024)),
            "unsupported_file",
        ),
    ],
)
def test_unsafe_or_mislabeled_files_are_rejected(name: str, data: bytes, code: str):
    with pytest.raises(AppError) as caught:
        detect_type(name, data)
    assert (caught.value.status, caught.value.code) == (422, code)


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("../../etc/passwd.txt", "passwd.txt"),
        ("C:\\Users\\me\\bài giảng.pdf", "bài giảng.pdf"),
        ("a\r\nb\u202e.txt", "ab.txt"),
        ("x" * 300 + ".pdf", "x" * 196 + ".pdf"),
    ],
)
def test_file_names_are_reduced_to_a_safe_display_name(raw: str, clean: str):
    assert clean_filename(raw) == clean

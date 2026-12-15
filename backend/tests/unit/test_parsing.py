import docx
import pymupdf
import pytest

from app.modules.documents.validation import DOCX, PDF, TXT
from app.modules.ingestion.parsing import ParseError, parse
from tests import files


def test_pdf_text_keeps_its_page_numbers():
    parsed = parse(files.pdf(), PDF)
    assert parsed.page_count == 3
    assert [segment.page for segment in parsed.segments] == [1, 2, 3]
    assert "Khóa công khai của RSA gồm modulus n" in parsed.segments[0].text
    assert {segment.section for segment in parsed.segments} == {None}


def test_blank_pdf_pages_are_skipped_without_renumbering():
    parsed = parse(files.pdf([files.RSA_PAGES[0], "", files.RSA_PAGES[2]]), PDF)
    assert [segment.page for segment in parsed.segments] == [1, 3]


def test_docx_text_has_sections_and_no_page_numbers():
    parsed = parse(files.docx_file(), DOCX)
    assert parsed.page_count is None
    assert [(s.section, s.page) for s in parsed.segments] == [("RSA", None), ("AES", None)]


def test_docx_tables_are_read_in_document_order():
    document = docx.Document()
    document.add_heading("Khóa", level=1)
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text, table.cell(0, 1).text = "AES", "256 bit"
    document.add_paragraph("Sau bảng.")
    import io

    buffer = io.BytesIO()
    document.save(buffer)
    assert parse(buffer.getvalue(), DOCX).segments[0].text == "AES | 256 bit\n\nSau bảng."


def test_txt_headings_become_sections():
    text = "Mở đầu không có tiêu đề.\n\nHàm băm\n\nSHA-256 dài 256 bit.\n\nMD5 đã bị phá."
    segments = parse(text.encode(), TXT).segments
    assert [(s.section, s.text) for s in segments] == [
        (None, "Mở đầu không có tiêu đề."),
        ("Hàm băm", "SHA-256 dài 256 bit.\n\nMD5 đã bị phá."),
    ]


def test_text_is_normalized():
    segment = parse("Mã  hóa khối\r\ntiếp\x07 theo.".encode(), TXT).segments[0]
    assert segment.text == "Mã hóa khối tiếp theo."


def scanned_pdf() -> bytes:
    document = pymupdf.open()
    page = document.new_page()
    image = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 50, 50))
    image.clear_with(200)
    page.insert_image(pymupdf.Rect(50, 50, 300, 300), pixmap=image)
    return document.tobytes()


@pytest.mark.parametrize(
    ("data", "mime", "code"),
    [
        (scanned_pdf(), PDF, "no_text_layer"),
        (files.pdf(["Nội dung"], password="secret"), PDF, "encrypted_file"),
        (b"%PDF-1.7\nnot really a pdf", PDF, "malformed_file"),
        (files.pdf(["x"] * 51), PDF, "too_many_pages"),
        (b" \n\n ", TXT, "empty_text"),
        (("chữ " * 30_000).encode(), TXT, "too_much_text"),
        (b"PK\x03\x04broken", DOCX, "malformed_file"),
    ],
)
def test_unreadable_documents_fail_with_a_specific_code(data: bytes, mime: str, code: str):
    with pytest.raises(ParseError) as caught:
        parse(data, mime)
    assert caught.value.code == code

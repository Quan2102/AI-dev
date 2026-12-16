import docx
import pptx
import pymupdf
import pytest
from pptx.util import Inches

from app.modules.documents.validation import DOCX, PDF, PPTX, TXT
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


def test_pptx_text_keeps_its_slide_numbers():
    parsed = parse(files.pptx_file(), PPTX)
    assert parsed.page_count == 3
    # The second slide is empty. It is skipped and the third keeps its number.
    assert [(s.page, s.section) for s in parsed.segments] == [(1, "RSA"), (3, "AES")]
    assert parsed.segments[0].text.startswith("RSA\n\nMật mã khóa công khai RSA.")


def test_pptx_reads_text_boxes_groups_tables_and_notes():
    presentation = pptx.Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])  # title only
    box = [Inches(1)] * 4
    slide.shapes.add_textbox(*box).text_frame.text = "Ô chữ một.\nDòng hai."
    group = slide.shapes.add_group_shape()
    group.shapes.add_textbox(*box).text_frame.text = "Trong nhóm."
    group.shapes.add_group_shape().shapes.add_textbox(*box).text_frame.text = "Nhóm lồng nhau."
    table = slide.shapes.add_table(1, 2, *box).table
    table.cell(0, 0).text, table.cell(0, 1).text = "AES", "256 bit"
    slide.shapes.title.text = "Khóa"
    slide.notes_slide.notes_text_frame.text = "Nhắc sinh viên về độ dài khóa."
    segments = parse(files.saved(presentation), PPTX).segments
    assert [(s.page, s.section, s.text) for s in segments] == [
        (
            1,
            "Khóa",
            "Khóa\n\nÔ chữ một.\n\nDòng hai.\n\nTrong nhóm.\n\nNhóm lồng nhau.\n\n"
            "AES | 256 bit\n\nNhắc sinh viên về độ dài khóa.",
        )
    ]


def test_a_slide_without_a_title_has_no_section():
    segment = parse(files.pptx_file([(None, "Chỉ có nội dung.")]), PPTX).segments[0]
    assert (segment.page, segment.section, segment.text) == (1, None, "Chỉ có nội dung.")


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
        (b"PK\x03\x04broken", PPTX, "malformed_file"),
        (files.docx_file(), PPTX, "malformed_file"),
        (files.pptx_file([("", "")]), PPTX, "empty_text"),
        (files.pptx_file([("", "x")] * 51), PPTX, "too_many_pages"),
    ],
)
def test_unreadable_documents_fail_with_a_specific_code(data: bytes, mime: str, code: str):
    with pytest.raises(ParseError) as caught:
        parse(data, mime)
    assert caught.value.code == code

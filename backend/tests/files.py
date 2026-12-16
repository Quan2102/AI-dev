"""Synthetic files built in memory. No real learner document is used in tests."""

import io
import zipfile

import docx
import pptx
import pymupdf

RSA_PAGES = [
    "Mật mã khóa công khai RSA. RSA là hệ mật mã khóa công khai được công bố năm 1977. "
    "Khóa công khai của RSA gồm modulus n và số mũ công khai e. "
    "Khóa bí mật của RSA là số mũ bí mật d được giữ kín.",
    "Độ an toàn của RSA. Độ an toàn của RSA dựa trên độ khó của bài toán phân tích số nguyên. "
    "Modulus n là tích của hai số nguyên tố lớn p và q. "
    "Kẻ tấn công phân tích được n sẽ tính được khóa bí mật d.",
    "Mã hóa đối xứng AES. AES là thuật toán mã hóa khối đối xứng với khối dữ liệu 128 bit. "
    "Khóa AES có độ dài 128, 192 hoặc 256 bit. "
    "AES dùng cùng một khóa bí mật cho mã hóa và giải mã.",
]


def pdf(pages: list[str] | None = None, *, password: str | None = None) -> bytes:
    document = pymupdf.open()
    for text in RSA_PAGES if pages is None else pages:
        page = document.new_page()
        if text:
            page.insert_htmlbox(pymupdf.Rect(50, 50, 545, 790), f"<p>{text}</p>")
    options = (
        {"encryption": pymupdf.PDF_ENCRYPT_AES_256, "user_pw": password, "owner_pw": "owner"}
        if password
        else {}
    )
    return document.tobytes(**options)


def docx_file(paragraphs: list[tuple[str | None, str]] | None = None) -> bytes:
    """Paragraphs are (heading, text) pairs; heading may be None."""
    document = docx.Document()
    for heading, text in paragraphs or [("RSA", RSA_PAGES[0]), ("AES", RSA_PAGES[2])]:
        if heading:
            document.add_heading(heading, level=1)
        document.add_paragraph(text)
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def pptx_file(slides: list[tuple[str | None, str]] | None = None, *, notes: str = "") -> bytes:
    """Slides are (title, text) pairs. The notes belong to the last slide."""
    presentation = pptx.Presentation()
    layout = presentation.slide_layouts[1]  # title and content
    for title, text in slides or [("RSA", RSA_PAGES[0]), ("", ""), ("AES", RSA_PAGES[2])]:
        slide = presentation.slides.add_slide(layout)
        slide.shapes.title.text = title or ""
        slide.placeholders[1].text = text
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return saved(presentation)


def saved(document: object) -> bytes:
    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def with_zip_entry(data: bytes, name: str, content: bytes) -> bytes:
    buffer = io.BytesIO(data)
    with zipfile.ZipFile(buffer, "a", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr(name, content)
    return buffer.getvalue()


def text_file() -> bytes:
    return "\n\n".join(RSA_PAGES).encode()

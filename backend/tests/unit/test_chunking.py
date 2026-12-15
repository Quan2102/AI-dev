import itertools

from app.modules.ingestion.chunking import OVERLAP_WORDS, TARGET_WORDS, chunk
from app.modules.ingestion.parsing import Segment


def sentences(count: int) -> str:
    return " ".join(f"Câu số {n} nói về mật mã khóa công khai." for n in range(count))


def test_a_chunk_never_crosses_a_page_or_section():
    chunks = chunk([Segment("Trang một.", page=1), Segment("Trang hai.", page=2)])
    assert [(c.text, c.page, c.ordinal) for c in chunks] == [
        ("Trang một.", 1, 0),
        ("Trang hai.", 2, 1),
    ]


def test_long_text_is_split_at_sentences_with_overlap():
    text = sentences(200)
    chunks = chunk([Segment(text, section="RSA")])
    assert len(chunks) > 3
    for current in chunks:
        assert len(current.text.split()) <= TARGET_WORDS
        assert current.text.endswith(".")
        assert current.text == text[current.char_start : current.char_end]
        assert current.section == "RSA"
    for before, after in itertools.pairwise(chunks):
        shared = text[after.char_start : before.char_end]
        assert 0 < len(shared.split()) <= OVERLAP_WORDS
    assert chunks[-1].char_end == len(text)


def test_offsets_continue_across_segments():
    first, second = Segment("Một.", page=1), Segment("Hai.", page=2)
    chunks = chunk([first, second])
    assert (chunks[1].char_start, chunks[1].char_end) == (6, 10)


def test_text_without_sentences_is_still_bounded():
    chunks = chunk([Segment("từ " * 2000)])
    assert max(len(c.text.split()) for c in chunks) <= TARGET_WORDS
    assert sum(len(c.text.split()) for c in chunks) >= 2000


def test_numbers_and_abbreviations_do_not_lose_text():
    text = "Phiên bản 1.3 ra năm 2018. TLS 1.2 vẫn dùng được."
    assert chunk([Segment(text)])[0].text == text

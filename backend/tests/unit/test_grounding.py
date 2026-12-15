from app.adapters.ai.base import AnswerDraft, Statement
from app.modules.chat.grounding import excerpt, ground


def draft(*statements: tuple[str, list[int]], answerable: bool = True) -> AnswerDraft:
    return AnswerDraft(answerable, [Statement(text, sources) for text, sources in statements])


def test_citations_are_renumbered_in_reading_order():
    grounded = ground(draft(("Một.", [3]), ("Hai.", [1, 3])), passage_count=3)
    assert grounded is not None
    assert grounded.text == "Một [1]. Hai [2] [1]."
    assert grounded.passages == [3, 1]


def test_unknown_citations_are_dropped():
    grounded = ground(draft(("Một.", [1, 99, 0, -1])), passage_count=2)
    assert grounded is not None
    assert (grounded.text, grounded.passages) == ("Một [1].", [1])


def test_statements_without_a_valid_source_are_removed():
    grounded = ground(draft(("Có nguồn.", [1]), ("Bịa thêm.", [9]), ("Cũng bịa.", [])), 2)
    assert grounded is not None
    assert grounded.text == "Có nguồn [1]."


def test_no_grounded_statement_means_abstention():
    assert ground(draft(("Bịa.", [9])), 2) is None
    assert ground(draft(), 2) is None
    assert ground(draft(("Có nguồn.", [1]), answerable=False), 2) is None


def test_bracketed_numbers_inside_the_text_cannot_pose_as_citations():
    grounded = ground(draft(("Xem thêm [7] và [1].", [2])), passage_count=2)
    assert grounded is not None
    assert grounded.text == "Xem thêm và [1]."
    assert grounded.passages == [2]


def test_excerpt_selects_the_sentences_that_support_the_statement():
    text = "AES là mã khối. " * 30 + "Modulus n là tích của hai số nguyên tố. " + "Hết. " * 30
    quote = excerpt(text, "Modulus n là tích của p và q")
    assert "Modulus n là tích của hai số nguyên tố." in quote
    assert len(quote) <= 320
    assert quote.strip("… ") in text
    assert excerpt("Ngắn.", "bất kỳ") == "Ngắn."

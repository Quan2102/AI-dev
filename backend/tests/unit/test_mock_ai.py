import math

from app.adapters.ai.mock import MockAIProvider


def cosine(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_embeddings_are_deterministic_unit_vectors_of_the_schema_size():
    first = MockAIProvider().embed(["Khóa công khai RSA", ""])
    second = MockAIProvider().embed(["Khóa công khai RSA", ""])
    assert first == second
    for vector in first:
        assert len(vector) == 768
        assert math.isclose(math.hypot(*vector), 1, abs_tol=1e-6)


def test_related_text_is_closer_than_unrelated_text():
    question, related, unrelated = MockAIProvider().embed(
        [
            "Vì sao RSA an toàn?",
            "Độ an toàn của RSA dựa trên bài toán phân tích số nguyên.",
            "Giao thức TCP bắt tay ba bước.",
        ]
    )
    assert cosine(question, related) > cosine(question, unrelated) + 0.1


def test_embeddings_ignore_vietnamese_diacritics():
    with_marks, without = MockAIProvider().embed(["mật mã đối xứng", "mat ma doi xung"])
    assert math.isclose(cosine(with_marks, without), 1, abs_tol=1e-6)

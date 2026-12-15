"""The evaluation tool must not report a success that was not measured."""

import importlib.util
import sys
from collections import Counter
from pathlib import Path

import pytest

FOLDER = Path(__file__).parents[3] / "tests" / "evaluation"
spec = importlib.util.spec_from_file_location("evaluate", FOLDER / "evaluate.py")
evaluate = importlib.util.module_from_spec(spec)
sys.modules["evaluate"] = evaluate
spec.loader.exec_module(evaluate)


def chat(number: int, *, answerable: bool = True, answered: bool = True) -> dict:
    return {
        "id": f"q{number}",
        "kind": "chat",
        "answerable": answerable,
        "answered": answered,
        "evidence_cited": answerable and answered,
        "seconds": float(number),
        "question": "q",
        "answer": "=1+1",
        "evidence": "e",
    }


def test_the_labeled_set_has_the_required_size_and_real_evidence():
    cases = evaluate.load_cases()
    assert Counter(case.answerable for case in cases) == {True: 50, False: 20}
    assert len({case.question for case in cases}) == 70
    for case in cases:
        if case.answerable:
            text = (FOLDER / "corpus" / case.document).read_text(encoding="utf-8")
            assert case.evidence in text, case.question


def test_a_sample_is_fixed_spread_out_and_keeps_both_kinds():
    cases = evaluate.load_cases()
    sample = evaluate.take_sample(cases, 15)
    assert sample == evaluate.take_sample(cases, 15)
    assert Counter(case.answerable for case in sample) == {True: 11, False: 4}
    assert {case.document for case in sample if case.answerable} == {
        case.document for case in cases if case.answerable
    }
    assert evaluate.take_sample(cases, 70) == cases


def test_a_perfect_sample_is_still_incomplete():
    items = [chat(number) for number in range(11)]
    items += [chat(number, answerable=False, answered=False) for number in range(11, 15)]
    result = evaluate.score(items, {f"q{number}": "y" for number in range(11)})
    assert result["grounded_answers"]["result"] == "INCOMPLETE"
    assert result["correct_abstentions"]["result"] == "INCOMPLETE"


def test_missing_labels_are_incomplete_and_never_a_pass():
    result = evaluate.score([chat(number) for number in range(50)], {})
    assert result["grounded_answers"]["result"] == "INCOMPLETE"
    assert result["grounded_answers"]["rate"] is None
    assert result["quiz_quality"]["result"] == "INCOMPLETE"


@pytest.mark.parametrize(("good", "verdict"), [(45, "PASS"), (44, "FAIL")])
def test_the_target_is_ninety_percent_of_all_questions(good: int, verdict: str):
    items = [chat(number) for number in range(50)]
    labels = {f"q{number}": "y" if number < good else "n" for number in range(50)}
    assert evaluate.score(items, labels)["grounded_answers"]["result"] == verdict


def test_abstaining_from_an_answerable_question_is_a_miss():
    items = [chat(number, answered=number < 44) for number in range(50)]
    labels = {f"q{number}": "y" for number in range(44)}
    assert evaluate.score(items, labels)["grounded_answers"]["result"] == "FAIL"


def test_answering_an_outside_question_is_a_miss():
    items = [chat(number, answerable=False, answered=number < 3) for number in range(20)]
    assert evaluate.score(items, {})["correct_abstentions"]["result"] == "FAIL"


def test_labels_survive_and_text_cannot_become_a_formula(tmp_path: Path):
    evaluate.write_sheet(tmp_path, [chat(1)])
    sheet = (tmp_path / "labels.csv").read_text(encoding="utf-8-sig")
    assert "'=1+1" in sheet
    (tmp_path / "labels.csv").write_text(sheet.replace("chat,,", "chat,y,"), encoding="utf-8-sig")
    evaluate.write_sheet(tmp_path, [chat(1), chat(2)])
    assert evaluate.read_labels(tmp_path) == {"q1": "y", "q2": ""}


def test_percentile_uses_a_measured_value():
    assert evaluate.percentile([1, 2, 3, 100], 0.95) == 100
    assert evaluate.percentile([], 0.95) is None

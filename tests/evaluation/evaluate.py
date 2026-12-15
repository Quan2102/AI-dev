"""Measure the AI features against the targets of PRD section 2, outside CI.

    cd backend
    DATABASE_URL=postgresql+psycopg://…/studyflow_eval AI_PROVIDER=gemini … \
        python ../tests/evaluation/evaluate.py run ../tests/evaluation/results/<name>
    # A person fills the "label" column of labels.csv with y or n.
    python ../tests/evaluation/evaluate.py score ../tests/evaluation/results/<name>

`run` stores every finished item at once. Repeat the same command to continue after a quota or
provider failure. `score` reports only what was run and labeled.
"""

import argparse
import csv
import json
import math
import os
import subprocess
import sys
import time
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).parent
ROOT = HERE.parents[1]
CORPUS = HERE / "corpus"
QUIZZES = 10
COLUMNS = ["id", "kind", "label", "question", "answer", "evidence", "comment"]


@dataclass(frozen=True)
class Case:
    id: str
    question: str
    document: str
    evidence: str

    @property
    def answerable(self) -> bool:
        return bool(self.document)


def load_cases() -> list[Case]:
    rows = (HERE / "questions.tsv").read_text(encoding="utf-8").splitlines()
    return [
        Case(f"q{number:02}", *(part.strip() for part in row.split("\t")))
        for number, row in enumerate(rows, start=1)
    ]


def take_sample(cases: list[Case], size: int) -> list[Case]:
    """Spread a smaller run over both kinds of question, the same way every time."""
    answerable = [case for case in cases if case.answerable]
    outside = [case for case in cases if not case.answerable]
    first = round(size * len(answerable) / len(cases))
    chosen = []
    for group, count in ((answerable, first), (outside, size - first)):
        chosen += [group[(2 * index + 1) * len(group) // (2 * count)] for index in range(count)]
    return chosen


def percentile(values: list[float], share: float) -> float | None:
    """Nearest rank, which never invents a value between two measurements."""
    if not values:
        return None
    return sorted(values)[max(0, math.ceil(share * len(values)) - 1)]


def metric(passed: int, total: int, expected: int, target: float) -> dict[str, Any]:
    complete = total == expected
    rate = passed / total if total else None
    verdict = "INCOMPLETE" if not complete else "PASS" if passed >= target * total else "FAIL"
    return {
        "passed": passed, "total": total, "expected": expected, "rate": rate, "result": verdict
    }  # fmt: skip


def score(items: Iterable[dict[str, Any]], labels: dict[str, str]) -> dict[str, Any]:
    """Abstaining is checked by code. Support and correctness need the label of a person."""
    items = list(items)
    chats = [item for item in items if item["kind"] == "chat"]
    answerable = [item for item in chats if item["answerable"]]
    outside = [item for item in chats if not item["answerable"]]
    questions = [item for item in items if item["kind"] == "quiz"]
    # An abstention on an answerable question is a miss that needs no label.
    judged = [item for item in answerable if not item["answered"] or labels.get(item["id"])]
    labeled = [item for item in questions if labels.get(item["id"])]
    return {
        "grounded_answers": metric(
            sum(item["answered"] and labels.get(item["id"]) == "y" for item in judged),
            len(judged), 50, 0.9,
        ),
        "correct_abstentions": metric(
            sum(not item["answered"] for item in outside), len(outside), 20, 0.9
        ),
        "quiz_quality": metric(
            sum(labels[item["id"]] == "y" for item in labeled), len(labeled), 50, 0.9
        ),
        "evidence_cited": {
            "passed": sum(item["evidence_cited"] for item in answerable),
            "total": len(answerable),
        },
        "answer_seconds_p95": percentile([item["seconds"] for item in chats], 0.95),
    }  # fmt: skip


def read_items(folder: Path) -> list[dict[str, Any]]:
    path = folder / "items.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def read_labels(folder: Path) -> dict[str, str]:
    path = folder / "labels.csv"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        labels = {row["id"]: row["label"].strip().lower() for row in csv.DictReader(file)}
    wrong = sorted(name for name, label in labels.items() if label not in ("", "y", "n"))
    if wrong:
        raise SystemExit(f"labels must be y or n: {', '.join(wrong)}")
    return labels


def write_sheet(folder: Path, items: list[dict[str, Any]]) -> None:
    """Rewrite the sheet with new items and keep the labels that a person already gave."""
    path = folder / "labels.csv"
    kept: dict[str, dict[str, str]] = {}
    if path.exists():
        with path.open(encoding="utf-8-sig", newline="") as file:
            kept = {row["id"]: row for row in csv.DictReader(file)}
    # The byte order mark makes Excel read Vietnamese correctly.
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, COLUMNS)
        writer.writeheader()
        for item in items:
            needs_label = item["kind"] == "quiz" or (item["answerable"] and item["answered"])
            if needs_label:
                old = kept.get(item["id"], {})
                row = {name: item.get(name, "") for name in COLUMNS}
                # Document or AI text must not run as a spreadsheet formula.
                row = {k: f"'{v}" if v[:1] in ("=", "+", "-", "@") else v for k, v in row.items()}
                writer.writerow(
                    row | {"label": old.get("label", ""), "comment": old.get("comment", "")}
                )


class Session:
    """One synthetic learner in the real application, with the configured provider."""

    def __init__(self, folder: Path, delay: float) -> None:
        sys.path.insert(0, str(ROOT / "backend"))
        from alembic import command
        from alembic.config import Config
        from fastapi.testclient import TestClient

        from app.core.config import Settings
        from app.main import create_app
        from app.modules.jobs.worker import run_next_job

        # "test" keeps the background worker off, so that jobs run one at a time here.
        settings = Settings(
            _env_file=None,
            app_env="test",
            demo_data_dir=str(folder / "data"),
            user_daily_generation_limit=100_000,
        )
        if not settings.database_url.rsplit("/", 1)[-1].endswith("_eval"):
            raise SystemExit("DATABASE_URL must name a separate database that ends in _eval")
        os.environ["DATABASE_URL"] = settings.database_url
        command.upgrade(Config(str(ROOT / "backend" / "alembic.ini")), "head")

        self.provider = settings.ai_provider
        self.models = [settings.ai_generation_model, settings.ai_embedding_model]
        self.delay = delay
        app = create_app(settings)
        self.services = app.state.services
        self._client = TestClient(app)
        email = f"eval-{time.time_ns()}@example.com"
        token = self.services.identity.sign_up(email, "evaluation-only").access_token
        self._headers = {"Authorization": f"Bearer {token}"}
        self.call("PATCH", "/me", json={"consent": True})
        self.workspace = self.call("POST", "/workspaces", json={"title": "Evaluation"})["id"]
        for path in sorted(CORPUS.glob("*.txt")):
            files = {"file": (path.name, path.read_bytes())}
            document = self.call("POST", f"/workspaces/{self.workspace}/documents", files=files)
            while run_next_job(self.services):
                time.sleep(delay)
            state = self.call("GET", f"/documents/{document['document']['id']}")
            if state["status"] != "ready":
                raise SystemExit(f"{path.name}: {state['status']} {state['error_code']}")

    def call(self, method: str, path: str, *, allow: str = "", **options: Any) -> Any:
        """Return None for the one error code that the caller allows."""
        response = self._client.request(method, f"/api/v1{path}", headers=self._headers, **options)
        if response.status_code in (429, 503):
            raise SystemExit(f"stopped: {response.json()['code']}. Run again to continue.")
        if response.is_error and response.json()["code"] == allow:
            return None
        response.raise_for_status()
        return response.json()


def ask(session: Session, case: Case) -> dict[str, Any]:
    path = f"/workspaces/{session.workspace}/conversations"
    conversation = session.call("POST", path, json={})["id"]
    started = time.perf_counter()
    answer = session.call(
        "POST", f"/conversations/{conversation}/messages", json={"text": case.question}
    )["answer"]
    seconds = time.perf_counter() - started
    cited = [item["chunk_id"] for item in answer["citations"]]
    return {
        "id": case.id,
        "kind": "chat",
        "question": case.question,
        "answerable": case.answerable,
        "answered": answer["status"] == "answered",
        "answer": answer["text"],
        "evidence": " ‖ ".join(item["quote"] for item in answer["citations"]),
        "evidence_cited": case.answerable and evidence_in(session, cited, case.evidence),
        "seconds": round(seconds, 2),
    }


def evidence_in(session: Session, chunk_ids: list[str], evidence: str) -> bool:
    from sqlalchemy import select

    from app.models import Chunk

    with session.services.database.session() as database:
        texts = database.scalars(select(Chunk.text).where(Chunk.id.in_(chunk_ids))).all()
    return any(evidence in text for text in texts)


def review_quiz(session: Session, number: int, topics: list[dict]) -> list[dict[str, Any]]:
    """Answer even quizzes right and odd ones wrong, so that the suggestions have work to do."""
    from sqlalchemy import select

    from app.models import Question

    options = {
        "difficulty": ("easy", "medium", "hard")[number % 3],
        "count": 5,
        "types": ["mcq", "true_false"],
    }
    quiz = None
    for shift in range(len(topics)):
        # A topic with little text cannot fill a quiz. The next one takes its place.
        topic = topics[(number + shift) % len(topics)]["id"]
        quiz = session.call(
            "POST",
            f"/workspaces/{session.workspace}/quizzes",
            allow="not_enough_content",
            json=options | {"topic_id": topic},
        )
        if quiz:
            break
    if not quiz:
        raise SystemExit("no topic has enough text for a quiz")
    quiz = quiz["id"]
    attempt = session.call("POST", f"/quizzes/{quiz}/attempts")["id"]
    if number % 2 == 0:
        with session.services.database.session() as database:
            rows = database.scalars(select(Question).where(Question.quiz_id == quiz))
            key = {str(row.id): row.correct_answer for row in rows}
        session.call("PATCH", f"/attempts/{attempt}", json={"answers": key})
    graded = session.call("POST", f"/attempts/{attempt}/submit")
    return [
        {
            "id": f"z{number:02}-{position}",
            "kind": "quiz",
            "question": question["prompt"]
            + "".join(f"\n{option['id']}) {option['text']}" for option in question["options"]),
            "answer": f"{question['correct_answer']}. {question['explanation']}",
            "evidence": " ‖ ".join(item["quote"] for item in question["citations"]),
        }
        for position, question in enumerate(graded["questions"], start=1)
    ]


def check_adaptation(session: Session) -> dict[str, Any]:
    """Weak topics must come before untested, developing and strong ones."""
    items = session.call("GET", f"/workspaces/{session.workspace}/recommendations")["items"]
    order = ["review", "diagnose", "develop", "refresh"]
    ranks = [order.index(item["kind"]) for item in items]
    return {
        "passed": bool(items) and ranks == sorted(ranks),
        "ranking": [[item["kind"], item["topic"]["label"], item["score"]] for item in items],
    }


def run(folder: Path, delay: float, questions: int, quizzes: int) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    items = read_items(folder)
    done = {item["id"] for item in items}
    session = Session(folder, delay)
    meta = {"provider": session.provider, "models": session.models, "commit": commit()}
    path = folder / "meta.json"
    if path.exists() and json.loads(path.read_text(encoding="utf-8")) != meta:
        raise SystemExit("this folder holds results of another provider, model or commit")
    path.write_text(json.dumps(meta), encoding="utf-8")

    def store(new: list[dict[str, Any]]) -> None:
        with (folder / "items.jsonl").open("a", encoding="utf-8") as file:
            file.writelines(json.dumps(item, ensure_ascii=False) + "\n" for item in new)
        items.extend(new)
        write_sheet(folder, items)
        print(new[0]["id"], flush=True)
        time.sleep(delay)

    for case in take_sample(load_cases(), questions):
        if case.id not in done:
            store([ask(session, case)])
    topics = [
        item["topic"]
        for item in session.call("GET", f"/workspaces/{session.workspace}/mastery")["items"]
    ]
    for number in range(1, quizzes + 1):
        if f"z{number:02}-1" not in done:
            store(review_quiz(session, number, topics))
    adaptation = json.dumps(check_adaptation(session), ensure_ascii=False)
    (folder / "adaptation.json").write_text(adaptation, encoding="utf-8")
    print(f"finished: {folder}")


def commit() -> str:
    command = ["git", "describe", "--always", "--dirty", "--abbrev=40"]
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)  # noqa: S603
    return result.stdout.strip()


def report(folder: Path) -> dict[str, Any]:
    meta = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    result = meta | score(read_items(folder), read_labels(folder))
    adaptation = folder / "adaptation.json"
    result["adaptation"] = (
        json.loads(adaptation.read_text(encoding="utf-8")) if adaptation.exists() else "NOT RUN"
    )
    if meta["provider"] == "mock":
        result["warning"] = (
            "Mock output. This proves the tool works and says nothing about quality."
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["run", "score"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("--delay", type=float, default=0, help="seconds between provider requests")
    parser.add_argument("--questions", type=int, default=70, help="smaller runs stay INCOMPLETE")
    parser.add_argument("--quizzes", type=int, default=QUIZZES)
    arguments = parser.parse_args()
    if not (0 < arguments.questions <= 70 and 0 <= arguments.quizzes <= QUIZZES):
        parser.error("use 1 to 70 questions and 0 to 10 quizzes")
    if arguments.command == "run":
        run(
            arguments.folder.resolve(),
            arguments.delay,
            arguments.questions,
            arguments.quizzes,
        )
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(report(arguments.folder), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

"""Maintain docs/TRACEABILITY.md from real git history.

sync  fill in commit SHA and date for every step whose subject exists in git log
set   record paths, tests and status for one step
check fail when a recorded SHA does not match history
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TABLE = ROOT / "docs" / "TRACEABILITY.md"
REPO = "Quan2102/AI-dev"
# Column indexes in a step row.
STEP, PLANNED, SUBJECT, COMMIT, PATHS, TESTS, CI, STATUS = range(8)


def history() -> dict[str, tuple[str, str, str]]:
    log = subprocess.run(
        ["git", "log", "--reverse", "--format=%H%x09%ad%x09%s", "--date=format:%d/%m/%Y"],
        cwd=ROOT, check=True, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    commits: dict[str, tuple[str, str, str]] = {}
    for line in log.splitlines():
        sha, date, subject = line.split("\t", 2)
        commits.setdefault(subject, (sha, sha[:7], date))
    return commits


def ci_runs() -> dict[str, tuple[str, str]]:
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/ci.yml/runs?per_page=100"
    request = urllib.request.Request(url, headers={"User-Agent": "traceability-script"})
    with urllib.request.urlopen(request, timeout=20) as response:
        runs = json.load(response)["workflow_runs"]
    return {
        run["head_sha"]: (run["conclusion"] or run["status"], run["html_url"])
        for run in reversed(runs)
    }


def cells(line: str) -> list[str] | None:
    if not re.match(r"^\| \d{2} \|", line):
        return None
    return [part.strip() for part in line.strip().strip("|").split(" | ")]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    sync = commands.add_parser("sync")
    sync.add_argument("--ci", action="store_true", help="also read CI results from GitHub")
    update = commands.add_parser("set")
    update.add_argument("step", type=int)
    update.add_argument("--paths")
    update.add_argument("--tests")
    update.add_argument("--status")
    commands.add_parser("check")
    args = parser.parse_args()

    commits = history()
    runs = ci_runs() if args.command == "sync" and args.ci else {}
    problems: list[str] = []
    output: list[str] = []
    for line in TABLE.read_text(encoding="utf-8").splitlines():
        row = cells(line)
        if row is None:
            output.append(line)
            continue
        commit = commits.get(row[SUBJECT].strip("`"))
        if args.command == "check":
            if commit and commit[1] not in row[COMMIT] and row[COMMIT] != "pending":
                problems.append(f"step {row[STEP]}: recorded {row[COMMIT]}, history {commit[1]}")
        elif args.command == "set" and int(row[STEP]) == args.step:
            for index, value in ((PATHS, args.paths), (TESTS, args.tests), (STATUS, args.status)):
                if value:
                    row[index] = value.replace("|", "/")
        elif args.command == "sync" and commit:
            row[COMMIT] = f"`{commit[1]}` {commit[2]}"
            if commit[0] in runs:
                row[CI] = "[{}]({})".format(*runs[commit[0]])
        output.append("| " + " | ".join(row) + " |")
    if args.command != "check":
        TABLE.write_text("\n".join(output) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(problems) or "ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

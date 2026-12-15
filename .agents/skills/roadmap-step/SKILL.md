---
name: roadmap-step
description: Use when starting, implementing or closing one of the 36 steps in PRD section 13.
---
# Roadmap step

1. Run `git status` and `git log --oneline`; find the first step whose subject is missing from history.
2. Read its PRD row, the F IDs in §4 and the failure cases in `docs/TASKS.md`.
3. Write the failing test, watch it fail for the expected reason, implement, then run the whole suite.
4. Inspect `git diff --staged`. Remove unrelated changes, caches and secrets.
5. Record evidence, then commit with the exact planned subject:
   ```
   python scripts/traceability.py set <step> --paths "..." --tests "..." --status "..."
   python scripts/traceability.py sync --ci
   ```
6. Push. If the planned subject would be untrue, for example a deployment that did not happen, stop and ask the owner.

A commit cannot contain its own SHA. `sync` fills in each SHA on the following commit by reading `git log`.

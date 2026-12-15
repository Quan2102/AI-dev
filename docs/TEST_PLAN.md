# Test plan

Failure cases are written before the code (see [`TASKS.md`](TASKS.md)). Results of each run belong in [`TRACEABILITY.md`](TRACEABILITY.md) and the linked CI run, never here.

## Levels

| Level | Where | Runs against | Command |
|---|---|---|---|
| Unit | `backend/tests/unit` | Pure functions and adapters with a fake transport | `pytest tests/unit` |
| Integration | `backend/tests/integration` | The application with PostgreSQL and pgvector, mock AI, demo auth and storage | `pytest` |
| Component | `frontend/tests` | Pages in jsdom with a fake API | `npm test` |
| End to end | `tests/e2e` | The packaged Compose demo in Chromium | `npx playwright test` in `tests/` |
| Smoke | `scripts/smoke.sh` | Any running deployment | `bash scripts/smoke.sh <app-url> <api-url>` |
| AI evaluation | `tests/evaluation` | A real provider and human labels, outside CI | See [`AI_PIPELINE.md`](AI_PIPELINE.md) |

The mock provider proves the plumbing: ownership, citations, quotas and storage. It says nothing about the quality of real answers.

## Required scenarios (PRD §14)

| Scenario | Test |
|---|---|
| Auth → workspace → upload → chat → quiz → mastery → recommendation | `learning-loop.spec.ts` |
| Two users cannot reach each other's IDs, jobs, citations or files | `isolation.spec.ts` (22 routes plus upload and export), ownership tests of each module |
| Signed file link cannot be changed | `isolation.spec.ts`, `test_storage.py` |
| Malformed, spoofed, encrypted or scanned upload | `test_file_validation.py`, `test_parsing.py`, `vertical-slice.spec.ts` |
| Provider rate limit, timeout and invalid output | `test_gemini.py`, `test_usage.py`, `resilience.spec.ts` |
| A lost answer is not generated twice | `test_usage.py`, `resilience.spec.ts` |
| Quota under concurrency, retries and day rollover | `test_usage.py` |
| Restart while a job waits; expired lease; duplicate worker | `resilience.spec.ts`, `test_ingestion.py` |
| Answer key hidden until submission; one grading | `quiz.spec.ts`, `test_attempts.py` |
| Deletion of document, workspace and account | `account.spec.ts`, `test_privacy.py`, `test_documents.py` |
| Prompt injection in a document | `test_chat.py`, `test_gemini.py` |
| 360, 768 and 1440 px without sideways scrolling | `smoke.spec.ts`, `learning-loop.spec.ts` |
| Keyboard only | `account.spec.ts`, `quiz.spec.ts` |
| Migrations up, down and without drift | `test_migrations.py` |

## Rules

- Every test creates its own account or truncated database, so order does not matter.
- No mandatory test is skipped, retried or allowed to fail. CI has no `continue-on-error`.
- The integration suite refuses a database whose name does not end in `_test`.
- A bug fix starts with a test that fails.

## Not covered by automation

| Area | Why | Where it is recorded |
|---|---|---|
| Quality of real Gemini answers | 20 items tried; the complete set and human labels are missing | `docs/evidence/ai-evaluation.md` |
| Supabase Auth and Storage against a real project | Needs owner credentials; adapters are tested with a fake transport | `docs/evidence/deployment.md` |
| Screen reader use by a person | Needs a person | Release checklist |
| Firefox and Safari | Only Chromium runs in CI | Release checklist |

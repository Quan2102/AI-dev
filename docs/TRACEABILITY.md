# Traceability

One row per PRD §13 step. `scripts/traceability.py` reads SHAs, dates and CI results from Git and GitHub; they are not typed by hand. The scope in each commit subject gives the F IDs, and [`TASKS.md`](TASKS.md) gives their acceptance checks.

## Global deviations

| Deviation | Reason |
|---|---|
| All steps were committed on their actual dates, starting 15/12/2026, not on the planned dates | Work started on that date. Commits are not backdated |
| Steps are pushed directly to `main`, without one PR per step | Owner instruction: push each step so it appears on GitHub. CI runs on every push to `main` |
| A step's own SHA appears from the next commit onwards | A commit cannot contain its own hash |

## Steps

| Step | Planned | Commit subject | Actual commit | Changed paths | Tests and result | CI | Status and deviation |
|---|---|---|---|---|---|---|---|
| 01 | 12/11/2026 | `docs(F01-F13): establish PRD and acceptance baseline` | `2e97881` 15/12/2026 | `PRD.md`, `docs/TASKS.md` | Documentation only | – | Done |
| 02 | 12/11/2026 | `docs(F01-F13): define agent workflow and traceability` | `9d17597` 15/12/2026 | `AGENTS.md`, `CLAUDE.md`, `.agents/skills/`, `docs/TRACEABILITY.md`, `scripts/traceability.py` | Documentation; `traceability.py sync` run against real history | – | Done. Added project skills and the sync script at owner request |
| 03 | 13/11/2026 | `docs(F11): approve UI prototype and design tokens` | `b4135f8` 15/12/2026 | `docs/DESIGN_SYSTEM.md`, `docs/design/`, `.gitattributes` | Prototype rendered in Chromium at 360, 768 and 1440 px with no horizontal overflow; token contrast computed | – | Done. Explicit owner sign-off on the prototype is still pending |
| 04 | 14/11/2026 | `docs(F01-F13): specify modular architecture and threat model` | `5d7c078` 15/12/2026 | `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/adr/` | Documentation, checked against PRD §7, §8, §11 and PKG-01 | – | Done. ADR 0003 awaits owner approval |
| 05 | 15/11/2026 | `docs(F02-F10): define schema and API contracts` | `f9ffdad` 15/12/2026 | `docs/DATABASE.md`, `docs/API_SPEC.md` | Documentation, checked against PRD §8 and §9 | – | Done. An extra summaries route drafted here was removed in step 06; the route list matches PRD §9 |
| 06 | 16/11/2026 | `chore(F01-F13): initialize frontend and backend scaffolds` | `d3a8391` 15/12/2026 | `backend/pyproject.toml`, `backend/app/main.py`, `backend/app/core/`, `frontend/` | pytest 6 passed; ruff clean; Vitest 6 passed; `npm run typecheck` and static build passed, `out/index.html` present | – | Done. `.gitignore` arrived here rather than in step 07 so that caches were never tracked |
| 07 | 17/11/2026 | `chore(F01-F13): configure environment and dependency locks` | `d0e1068` 15/12/2026 | `.env.example`, `.gitattributes`, `backend/requirements.txt`, `backend/requirements-dev.txt`, `backend/app/core/config.py` | pytest 25 passed, covering rejected demo adapters in live environments; `pip-audit` on the lock: no known vulnerabilities | – | Done. PyMuPDF held at 1.x: version 2 adds onnxruntime and layout packages the product does not use |
| 08 | 18/11/2026 | `build(F01-F13): package backend and frontend images` | `51609ee` 15/12/2026 | `backend/Dockerfile`, `frontend/Dockerfile`, both `.dockerignore` files, `frontend/nginx.conf`, `frontend/scripts/csp.mjs`, `backend/alembic.ini` | Both images built; containers healthy and non-root (uid 10001 and 101); Vitest 8 passed; landing page checked in Chromium with no CSP violation | – | Done. Alembic configuration arrived here because the backend image copies it |
| 09 | 19/11/2026 | `build(F01-F13): orchestrate pgvector and migrations` | `90edd7b` 15/12/2026 | `docker-compose.yml`, `backend/alembic/`, `backend/app/models.py`, `backend/app/core/db.py` | pytest 29 passed (schema equals models, RLS on every table, downgrade and upgrade round trip); `docker compose up --build -d`: db, backend and frontend healthy, migrations exited 0 | – | Done |
| 10 | 20/11/2026 | `test(F01-F13): establish deterministic demo and test adapters` | `995f83c` 15/12/2026 | `backend/app/adapters/`, `backend/app/core/container.py`, `backend/app/main.py`, `backend/tests/` | pytest 66 passed: token forgery cases, signed links, unsafe object keys, deterministic 768-dimension vectors, readiness | – | Done. Supabase adapters are tested against a fake transport only; live behaviour NOT RUN |
| 11 | 21/11/2026 | `ci(F01-F13): configure mandatory quality and Docker checks` | `9fbdaa5` 15/12/2026 | `.github/workflows/ci.yml`, `.gitleaks.toml`, `frontend/scripts/verify-export.mjs`, `tests/` | Locally: actionlint clean, gitleaks found no leaks, Playwright smoke 4 passed against Compose. GitHub result in the CI column | [success](https://github.com/Quan2102/AI-dev/actions/runs/49504540144) | Done |
| 12 | 22/11/2026 | `ci(F01-F13): configure gated deployment and smoke workflow` | `c0631e3` 15/12/2026 | `.github/workflows/deploy.yml`, `scripts/smoke.sh`, `docs/DEPLOYMENT.md`, `frontend/vercel.json` | actionlint clean; `smoke.sh` run against Compose: 7 checks passed, 7 failed as expected because auth and app routes did not exist yet. Deployment NOT RUN | [success](https://github.com/Quan2102/AI-dev/actions/runs/49504818483) | Done (configuration only) |
| 13 | 23/11/2026 | `feat(F01): implement account and session flows` | `61d76ea` 15/12/2026 | `backend/app/modules/auth/`, `backend/app/core/deps.py`, `backend/app/core/rate_limit.py`, `frontend/app/login/`, `frontend/app/register/`, `frontend/app/reset/`, `frontend/lib/auth/` | pytest 82 passed, incl. `test_auth.py`; Vitest 17 passed; static build passed in demo and Supabase configurations | [success](https://github.com/Quan2102/AI-dev/actions/runs/49506637854) | Done. Account deletion (F01) arrives with the data cleanup in step 28 |
| 14 | 24/11/2026 | `feat(F02): implement workspace ownership and CRUD` | `b1bdf19` 15/12/2026 | `backend/app/modules/workspaces/`, `backend/app/core/pagination.py`, `frontend/app/workspaces/`, `frontend/app/workspace/`, `frontend/components/shell/`, `frontend/components/ui/` | pytest 92 passed, incl. `test_workspaces.py` (two-user 404s, concurrent limit); Vitest 24 passed; static build passed | [success](https://github.com/Quan2102/AI-dev/actions/runs/49507771409) | Done |
| 15 | 25/11/2026 | `feat(F03): implement private document upload and preview` | `653599a` 15/12/2026 | `backend/app/modules/documents/`, `backend/app/core/middleware.py`, `frontend/app/document/`, `frontend/components/documents/`, `frontend/public/samples/` | pytest 126 passed, incl. `test_documents.py` and `test_file_validation.py` (spoofed, macro, ZIP-bomb, oversized and streamed bodies); Vitest 31 passed; upload walked through in Chromium against Compose at 360 and 1440 px | [success](https://github.com/Quan2102/AI-dev/actions/runs/49509042521) | Done. The text preview arrives in step 17, when passages exist |
| 16 | 26/11/2026 | `feat(F04): implement durable ingestion and retry` | `251dc60` 15/12/2026 | `backend/app/modules/jobs/`, `backend/app/modules/ingestion/`, `backend/tests/integration/test_ingestion.py` | pytest 150 passed, incl. lease takeover and fencing, crash loop, backoff, two-job limit, deletion during processing, scanned and encrypted PDF | [success](https://github.com/Quan2102/AI-dev/actions/runs/49509467311) | Done |
| 17 | 27/11/2026 | `feat(F04): persist chunks and deterministic embeddings` | pending | `backend/app/modules/ingestion/`, `backend/app/adapters/ai/gemini.py`, `backend/alembic/versions/0002_chunk_embeddings.py`, `frontend/components/documents/document-reader.tsx` | pytest 169 passed, incl. `test_embeddings.py` (no duplicate chunks, fenced worker); Vitest 33 passed; sample document processed and read in Chromium against Compose | – | Done. Gemini embeddings tested against a fake transport; live call NOT RUN |
| 18 | 28/11/2026 | `feat(F05): implement scoped retrieval and grounded chat API` | pending | – | – | – | Not started |
| 19 | 29/11/2026 | `feat(F05): build chat interface and citation navigation` | pending | – | – | – | Not started |
| 20 | 30/11/2026 | `test(F01-F05): verify packaged vertical slice and CI baseline` | pending | – | – | – | Not started |
| 21 | 01/12/2026 | `feat(F06): implement source-linked summaries` | pending | – | – | – | Not started |
| 22 | 02/12/2026 | `feat(F07): generate validated grounded quizzes` | pending | – | – | – | Not started |
| 23 | 03/12/2026 | `feat(F08): persist attempts and atomic grading` | pending | – | – | – | Not started |
| 24 | 04/12/2026 | `feat(F07-F08): build quiz session and results UI` | pending | – | – | – | Not started |
| 25 | 05/12/2026 | `feat(F09): calculate topic mastery and evidence` | pending | – | – | – | Not started |
| 26 | 06/12/2026 | `feat(F10): rank personalized learning recommendations` | pending | – | – | – | Not started |
| 27 | 07/12/2026 | `feat(F11): implement dashboard and analytics` | pending | – | – | – | Not started |
| 28 | 08/12/2026 | `feat(F12): implement settings consent export and deletion` | pending | – | – | – | Not started |
| 29 | 09/12/2026 | `feat(F13): enforce atomic usage quotas and retry guidance` | pending | – | – | – | Not started |
| 30 | 10/12/2026 | `test(F01-F13): verify end-to-end learning and isolation` | pending | – | – | – | Not started |
| 31 | 11/12/2026 | `fix(F01-F13): resolve accessibility and security review findings` | pending | – | – | – | Not started |
| 32 | 12/12/2026 | `test(F04-F10): evaluate real-provider grounding and adaptation` | pending | – | – | – | Not started |
| 33 | 13/12/2026 | `docs(F01-F13): verify free hosting and release readiness` | pending | – | – | – | Not started |
| 34 | 14/12/2026 | `chore(F01-F13): deploy approved green revision and verify smoke` | pending | – | – | – | Not started |
| 35 | 15/12/2026 | `docs(F01-F13): finalize handover and traceability evidence` | pending | – | – | – | Not started |
| 36 | 15/12/2026 | `chore(F01-F13): prepare versioned release package` | pending | – | – | – | Not started |

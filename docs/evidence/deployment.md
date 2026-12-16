# Deployment evidence

## Cloud, 16/12/2026

**Deployed and working.** On 16/12/2026 every check of the public smoke test (15 of 15) and of the signed-in flow passed on the live addresses, with real accounts, storage and Gemini. The checks that were not run are listed below.

| Item | Value |
|---|---|
| App (Vercel) | <https://ai-dev-frontend-psi.vercel.app> |
| API (Render) | <https://ai-dev-2euy.onrender.com> |
| Database, accounts, files | Supabase, region `eu-west-1` |
| App revision | `c780b0a`: its dark theme script was seen on the live page |
| API revision | `dd4710f` or later: a malformed token is answered with `error_description="malformed"` |
| CI | [`c780b0a`](https://github.com/Quan2102/AI-dev/actions/runs/49609492364) and [`03c6647`](https://github.com/Quan2102/AI-dev/actions/runs/49704000792): success, all required checks |
| Database schema | Revision `0002`: 22 tables, all with row level security, 47 indexes, `pgvector` 0.8.2, `vector(768)` |
| Deployed by | The owner, from the Render and Vercel dashboards. The gated workflow `deploy.yml` was not used |

### Results

| Check | Result |
|---|---|
| `/health/live` | 200 |
| `/health/ready` | 200 `ready`. It was 503 until the API used the IPv4 session pooler |
| `scripts/smoke.sh` on both addresses | **Pass**, 15 of 15: health, missing and forged token, CORS, no demo accounts, pages, 404, framing |
| Storage bucket `studyflow-documents` | Private, created on 16/12/2026 |

Signed-in flow, run twice with the sample document: through the API with two temporary accounts, then in Chromium through the live page with a third.

| Check | API | Browser |
|---|---|---|
| Sign in; the session survives a reload | Pass | Pass |
| Consent; create a workspace | Pass, also rename | Pass |
| Upload and process a document | Pass, 18 s | Pass |
| Gemini answers with a citation; the citation opens its source | Pass, 10 s | Pass |
| Gemini abstains when the document has no answer | Pass, 8 s | – |
| Create, answer and submit a quiz; mastery changes | Pass | Pass, 5 questions |
| No answer, explanation or source before submission | – | Pass, 15 question payloads |
| A second account cannot read, change or open the data | Pass, 404 | – |
| Delete the workspace | Pass | – |
| Delete the account in the app; it is gone from Supabase | Pass | Pass |

Afterwards Supabase held no test account and the bucket held no object.

**PowerPoint files**, added in `694c00d` ([CI success, run on the identical tree `02bbf95`](https://github.com/Quan2102/AI-dev/actions/runs/49711425282)). On the live API a synthetic three-slide `.pptx` was processed in 23 s; Gemini answered with a citation, a quiz was graded, and the accounts were deleted. Local results: pytest 367, Vitest 77, Playwright 20 of 20, and a citation from speaker notes that named slide 3. One of nine live answers on that day came back in Vietnamese without diacritics; eight repeats were correct.

### Limits of this test

- The temporary accounts were created as confirmed through the Supabase admin API. **Sign-up with a confirmation email and password reset by email were NOT RUN** in the cloud.
- The browser logged one 403 during the flow. Its source was not traced; no step failed.
- Cold-start time, backup and restore: **NOT RUN**.
- One document and two questions show that the parts work together. They say nothing about the quality of the answers.

### Problem solved on the way

Until the morning of 16/12/2026 the API answered 401 to every valid session. Render had neither `APP_ENV=production` nor `AUTH_ADAPTER=supabase`, so the API ran with simulated accounts; `/openapi.json` listed the demo routes. The first two explanations recorded here, a slash in the issuer and an old build, were wrong. The owner corrected the variables, and `scripts/smoke.sh` now fails when a public address offers demo accounts.

## Local acceptance of 15/12/2026

| Item | Value |
|---|---|
| Commit | `9c61695655160ba6a17dc78894abbe52747891ae` |
| Source | Archive `0.1.0-rc.2` from `scripts/package.sh`, extracted into an empty folder |
| Start | `docker compose up --build` on new volumes, without an `.env` file |
| AI and accounts | Simulated, as labeled in the app. Gemini was tested [separately](ai-evaluation.md) |

| Check | Result |
|---|---|
| Services | Database, API and frontend healthy; migrations finished with exit code 0 |
| `scripts/smoke.sh` | All checks passed |
| Playwright | 20 of 20 passed: learning loop, isolation, restart, deletion, accessibility |
| Backend | ruff clean, pytest 343 passed |
| Frontend | Type check and build passed, Vitest 74 passed, `npm audit` found 0 vulnerabilities |

The first Playwright run passed 19 of 20. The restart test called `docker compose restart` for the default project name, while this copy ran under another name. With `COMPOSE_PROJECT_NAME` set, the complete set passed.

# Deployment evidence

## Cloud, 16/12/2026

**Deployed, but not yet usable after sign-in.** The public checks pass. The API rejects valid Supabase sessions, so no learner can open a workspace in the cloud yet.

| Item | Value |
|---|---|
| App (Vercel) | <https://ai-dev-frontend-psi.vercel.app> |
| API (Render) | <https://ai-dev-2euy.onrender.com> |
| Database, accounts, files | Supabase, region `eu-west-1` |
| App revision | `c780b0ae`: its dark theme script was seen on the live page |
| API revision | Older than `dd4710f3` at 01:18 (UTC+7). That revision answers a malformed token with `error_description="malformed"`; the live API answers without it |
| CI of `c780b0ae` | [success](https://github.com/Quan2102/AI-dev/actions/runs/49609492364), all required checks |
| Database schema | Revision `0002`: 22 tables, all with row level security, 47 indexes, `pgvector` 0.8.2, `vector(768)` |
| Deployed by | The owner, from the Render and Vercel dashboards. The gated workflow `deploy.yml` was not used |

### Results

| Check | Result |
|---|---|
| `/health/live` | 200 |
| `/health/ready` | 200 `ready`. It was 503 until the API used the IPv4 session pooler |
| `scripts/smoke.sh` on both addresses | 14 of 14 passed: health, missing and forged token, CORS, pages, 404, framing |
| Browser | Home, sign-in and sign-up pages open without console errors. The dashboard sends a visitor to sign-in. No demo bar |
| Sign-in at Supabase | Pass, with two temporary accounts |
| `GET /me`, `PATCH /me`, `POST /workspaces` with a valid session | **FAIL**, 401 `unauthenticated`. Repeated after the owner changed the variables on Render: the same |
| Signing in through the live page | **FAIL**: Supabase accepts the password, the API answers 401 and the page returns to sign-in |
| Storage bucket `studyflow-documents` | Created on 16/12/2026, private |
| Upload, answer, quiz, mastery, isolation, deletion | **NOT RUN**, because they need the step above |
| Cold-start time | **NOT RUN** |

All temporary accounts were removed. No document was uploaded.

### Open problems

1. **Session rejected.** The application code accepts the same kind of token when the issuer is exactly `https://<project>.supabase.co/auth/v1`. With a slash at the end it gives the same 401. `SUPABASE_JWT_ISSUER` or `SUPABASE_JWT_AUDIENCE` on Render is therefore the likely cause. The values on Render have not been seen. Since `1e00d1d6` the API removes such a slash itself, and since `dd4710f3` the 401 names the failed check in `WWW-Authenticate`.
2. **Render runs an older build.** Changing a variable can restart the existing build. The fixes above need a manual deployment of the latest commit.
3. **Model names.** With the project's key, Google answers 404 for `gemini-2.5-flash` and `text-embedding-004`. `gemini-3.5-flash-lite` and `gemini-embedding-001` work. The values on Render have not been seen.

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

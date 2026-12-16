# Deployment

**Status on 16/12/2026: deployed to the cloud. The API still runs with demo accounts, so use after sign-in does not work yet.** Results and open problems are in [`evidence/deployment.md`](evidence/deployment.md).

| Part | Address |
|---|---|
| App (Vercel) | <https://ai-dev-frontend-psi.vercel.app> |
| API (Render) | <https://ai-dev-2euy.onrender.com> |
| Database, accounts, files | Supabase, `eu-west-1` |

The owner deployed from the dashboards, and Vercel now publishes every push to `main` **without waiting for CI**. To restore the gate described below, switch off automatic deployment in Vercel and Render and use the Deploy workflow.

## Local demo

If the root `.env` holds cloud values, add `--env-file .env.example` after `docker compose` in every command, so that the demo stays simulated.

```bash
docker compose up --build        # start; the app is at http://localhost:3000
docker compose ps --all          # status; "migrations" should show Exited (0)
docker compose down              # stop and keep data
```

| Port, loopback only | Service |
|---|---|
| 3000 | Frontend |
| 8000 | API |

PostgreSQL is not published to the host. To open a console: `docker compose exec db psql -U studyflow`.

**Back up** (documents and database):

```bash
docker compose exec -T db pg_dump -U studyflow -Fc studyflow > studyflow.dump
docker run --rm -v studyflow_demo-data:/data:ro -v "$PWD":/backup alpine tar czf /backup/demo-data.tgz -C /data .
```

**Restore** into an empty stack, after `docker compose up`:

```bash
docker compose stop backend
docker compose exec -T db pg_restore -U studyflow -d studyflow --clean --if-exists --no-owner < studyflow.dump
docker run --rm -v studyflow_demo-data:/data -v "$PWD":/backup alpine tar xzf /backup/demo-data.tgz -C /data
docker compose start backend
```

**Delete all local data.** This cannot be undone: `docker compose down --volumes`

## Cloud: one-time setup

Target: Supabase (database, auth, files), Render (API), Vercel (frontend). Check current limits and terms in [`HOSTING_CHECK.md`](HOSTING_CHECK.md) first, and enable no paid plan without owner approval.

1. **Supabase.** Create the project. Enable the `vector` extension. Create a *private* bucket with the name in `STORAGE_BUCKET`. Under Auth, keep email confirmation on, set the site URL to the Vercel address and allow only `<app>/reset/` as a redirect. Use asymmetric JWT signing keys; the API rejects the legacy shared secret.
2. **Gemini.** Create a key in an eligible project. Verify model IDs and the 768-dimension output with one small request, then set the global limits below **half** of the daily limits shown in AI Studio. Use `gemini-embedding-001`. [`HOSTING_CHECK.md`](HOSTING_CHECK.md) explains both rules.
3. **Render.** Create a Docker web service from `backend/`, with one instance, health path `/health/live` and auto-deploy **off**. Enter the backend variables from `.env.example` with `APP_ENV=production`, `AUTH_ADAPTER=supabase`, `STORAGE_ADAPTER=supabase`, `AI_PROVIDER=gemini` and `CORS_ORIGINS=<app origin>`. Four values are easy to get wrong:
   - `APP_ENV` and `AUTH_ADAPTER`: without them the API starts with simulated accounts and answers 401 to every real session. With `APP_ENV=production` it refuses to start in that state.
   - `DATABASE_URL`: use the **session pooler** address from Supabase (port 5432, user `postgres.<project>`). The direct address `db.<project>.supabase.co` has only IPv6, which Render cannot reach; `/health/ready` then answers 503. The same applies to `MIGRATION_DATABASE_URL` in GitHub Actions and on networks without IPv6.
   - `SUPABASE_JWT_ISSUER`: exactly `https://<project>.supabase.co/auth/v1`, without a slash at the end. Otherwise every signed-in request answers 401.
   - `AI_GENERATION_MODEL=gemini-3.5-flash-lite` and `AI_EMBEDDING_MODEL=gemini-embedding-001`.
4. **Vercel.** Create an empty project and leave Git auto-deploy disconnected.
5. **GitHub.** Create the `production` environment, add a required reviewer, and set:

| Secrets | Variables |
|---|---|
| `MIGRATION_DATABASE_URL`, `RENDER_API_KEY`, `VERCEL_TOKEN` | `APP_URL`, `API_URL`, `RENDER_SERVICE_ID`, `VERCEL_ORG_ID`, `VERCEL_PROJECT_ID`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` |

6. **Branch protection.** Protect `main` and require the `release-gate` check. If the plan lacks it, the owner confirms a green SHA before each merge; that is weaker than technical protection.

## Release

1. Confirm that CI is green on the exact `main` commit.
2. Back up the database and the bucket.
3. Run **Actions → Deploy** on `main` with the full SHA and the word `deploy`. The workflow rejects a commit that is not on `main` or has no successful CI run, then migrates, deploys both services and runs `scripts/smoke.sh`.
4. Run the signed-in smoke test by hand with a public PDF: upload, cited answer, quiz, mastery, access from a second account, deletion.
5. Record SHA, run URL, addresses, model IDs, cold-start time and screenshots.

## Rollback

Migrations only expand the schema within a release, so the previous application version keeps working.

1. Run **Deploy** again with the last good SHA. `alembic upgrade head` in an older commit fails when the database is newer; in that case redeploy that commit from the Render and Vercel dashboards.
2. Never run `alembic downgrade` in production: it deletes data.
3. Restore a backup only with owner approval, after writing down which data will be lost.

If a quota or privacy condition fails, pause the pilot by suspending the Render service; the frontend then shows that the service is unavailable.

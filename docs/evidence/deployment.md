# Deployment evidence

On 15/12/2026 the owner decided to accept the project locally with Docker Compose, without an external cloud. **Cloud deployment: NOT RUN.** There is no public address, cloud smoke result or cold-start time.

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

## If the project is deployed later

The gated workflow `.github/workflows/deploy.yml` and the runbook in [`DEPLOYMENT.md`](../DEPLOYMENT.md) are ready. The workflow has been checked with actionlint and never executed. Record here: commit SHA, workflow run, addresses, model IDs, regions, smoke output, signed-in test, cold-start time and rollback target.

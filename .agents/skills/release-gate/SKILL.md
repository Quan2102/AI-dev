---
name: release-gate
description: Use when changing Docker, Compose, CI, deployment, smoke tests or release packaging.
---
# Release gate

- `docker compose up --build` must work from a clean checkout with no `.env` and no credentials.
- Pin base images, actions and dependencies. Containers run as non-root. Demo ports bind to loopback.
- Mandatory CI jobs: backend-lint, backend-tests, frontend-check, docker-build, e2e-security, release-gate. No `continue-on-error`, no skipped tests.
- Deployment accepts only a commit on `main` whose CI run succeeded, after owner approval.
- Evidence names the exact SHA, run URL, date and environment. Missing evidence blocks the release.

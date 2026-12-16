# StudyFlow AI

Upload study documents, ask questions with cited answers, take quizzes, and see what to study next. Every answer links to the passage it comes from. When the documents do not contain the answer, the app says so.

The interface is in Vietnamese, with English available.

![A cited answer beside the passage it comes from](docs/images/chat.png)

## Status

Version 0.1.0, an academic project accepted for local use with Docker Compose. It is also [deployed to the cloud](docs/evidence/deployment.md), where the complete signed-in flow passed on 16/12/2026. All P0 features (F01–F13) work in the local demo. Gemini has been tried on a [small sample](docs/evidence/ai-evaluation.md). The [release checklist](docs/evidence/release-checklist.md) lists what is missing.

## Run the demo

You need Docker with Compose. No account, key or `.env` file is required.

```bash
docker compose up --build
```

Open <http://localhost:3000> and sign in as `an@example.com` with the password `studyflow-demo`, or create an account. The demo simulates accounts and AI and says so on every page. Do not upload private documents.

`docker compose down` stops it and keeps the data. [DEPLOYMENT.md](docs/DEPLOYMENT.md) covers backup, restore and deletion.

## Develop

Backend, with Python 3.13 and a PostgreSQL database with pgvector whose name ends in `_test`:

```bash
cd backend
python -m venv .venv && . .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install --require-hashes -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/studyflow_test
ruff check . && ruff format --check . && pytest
```

Frontend, with Node 24:

```bash
cd frontend
npm ci
npm run typecheck && npm test && npm run build
```

End-to-end tests run against the demo:

```bash
cd tests
npm ci && npx playwright install chromium
npx playwright test
```

GitHub Actions runs all of this on every push and pull request to `main`.

## Structure

| Path | Content |
|---|---|
| `backend/app/modules` | One folder per domain: documents, chat, quiz, learning, usage, … |
| `backend/app/adapters` | Identity, storage and AI, each with a cloud and a demo version |
| `frontend` | Next.js static export |
| `tests/e2e`, `tests/evaluation` | Browser tests; AI quality evaluation |
| `docs` | See below |

## Documentation

| For | Read |
|---|---|
| Learners | [User guide](docs/USER_GUIDE.md) |
| Developers | [Architecture](docs/ARCHITECTURE.md), [API](docs/API_SPEC.md), [database](docs/DATABASE.md), [AI pipeline](docs/AI_PIPELINE.md), [design system](docs/DESIGN_SYSTEM.md), [test plan](docs/TEST_PLAN.md) |
| Operators | [Deployment](docs/DEPLOYMENT.md), [free hosting check](docs/HOSTING_CHECK.md), [security](docs/SECURITY.md) |
| Reviewers | [Requirements](PRD.md), [traceability](docs/TRACEABILITY.md), [changelog](docs/CHANGELOG.md), [evidence](docs/evidence/) |

## Licence

The code of this repository is under the [MIT licence](LICENSE). Dependencies keep their own licences. PyMuPDF, which reads PDF files, is under AGPL-3.0 or a commercial licence, and MIT does not change that. Anyone who shares the built Docker images or offers the application to others over a network must also meet the PyMuPDF terms.

# StudyFlow AI — Product Requirements Document

Version 2.0 · 2026-12-15 · Academic traceability baseline; planned dates, not verified execution history

**Product:** Hệ thống AI hỗ trợ cá nhân hóa học tập dựa trên tài liệu (AI-powered personalized document-based learning system).

## 1. Vision and scope
Turn educational documents into a grounded, measurable learning experience: upload → understand → practice → assess → adapt. Unlike a generic chatbot, the system maintains a topic-level learning profile and recommends the next activity based on evidence. Primary users are university students and independent learners. Vietnamese is the default UI language; English is supported through translation dictionaries. Answers follow the learner's selected language. Assume a non-commercial academic pilot, 10–20 invited learners, one developer or small team, and a delivery window of 2026-11-12 through 2026-12-15 (inclusive). No payments, social network, native app, model training, OCR or institutional SSO in MVP.

## 2. Goals and success metrics
| Metric | Pilot acceptance target |
|---|---|
| Grounded answers | ≥90% of 50 manually labeled answerable questions supported by cited passages |
| Unanswerable questions | ≥90% of 20 out-of-scope questions correctly abstained |
| Quiz quality | ≥90% of 50 reviewed questions have correct answer, explanation and source |
| Isolation | Zero successful cross-account access in authorization tests |
| Usability | 4 of 5 pilot users independently upload, ask, take quiz and find recommendation |
| Performance | Warm dashboard p95 ≤2s; warm AI answer p95 ≤25s on pilot workload; measure cold starts separately |
| Cost | Target $0 recurring for limited pilot; no paid upgrades without approval |

These are targets, not measured results. Record sample size, environment and failures. Do not claim learning improvement without a controlled evaluation.

## 3. Personas and journeys
- Student preparing for an exam: creates Cryptography workspace, uploads lecture PDF, requests Vietnamese summary, takes quiz, revisits RSA weaknesses.
- Independent learner: imports networking notes, asks questions with citations, reviews flashcards and checks progress.
- Operator: monitors anonymized usage, failed jobs and quotas; never reads private documents by default.

Primary journey: sign in → create workspace → upload → processing status → open document → ask or summarize → diagnostic quiz → mastery dashboard → recommended activity → reassessment. Empty workspaces provide a sample public-domain document or upload CTA. Users can resume interrupted sessions.

## 4. Functional requirements and acceptance criteria
P0 = release gate; P1 = after core passes; P2 = future.

| ID | Priority | Requirement | Acceptance criteria |
|---|---|---|---|
| F01 | P0 | Account and session | Sign up/sign in/out, reset password; invalid or expired token rejected; account deletion available |
| F02 | P0 | Workspaces | Create, rename, list, delete; ownership checked on every operation; empty state |
| F03 | P0 | Documents | Upload PDF/DOCX/PPTX/TXT; progress, retry, preview, delete; reject unsupported or oversized files; scanned PDF reports unsupported OCR |
| F04 | P0 | Ingestion | Extract text, preserve source locations, chunk, embed; persisted queued/processing/ready/failed states; retries idempotent; no duplicate chunks |
| F05 | P0 | Grounded chat | Workspace-scoped history; cite actual document/page or section; clicking citation opens source; insufficient evidence returns explicit abstention |
| F06 | P0 | Summaries | Quick, detailed, key concepts, exam review; source-linked output; long docs processed in bounded batches; save result |
| F07 | P0 | Quiz generation | Choose topic, difficulty and 5–10 questions; MCQ and true/false; validate schema, unique options, one correct answer, explanation and citation |
| F08 | P0 | Quiz attempts | Persist answers, resume, submit once, server grades; answer keys hidden until submission; review explanations |
| F09 | P0 | Mastery tracking | Per-topic score, evidence count, last assessed date; unassessed topics shown as unknown; update exactly once per submitted attempt |
| F10 | P0 | Adaptive recommendations | Rank weak/unknown topics, suggest source reading and targeted quiz; explain why; update after reassessment |
| F11 | P0 | Dashboard | Recent workspaces, next activity, mastery chart, quiz history; no fabricated statistics; loading/empty/error states |
| F12 | P0 | Settings and privacy | Language, theme, consent, export/delete account data; clear provider data-use notice |
| F13 | P0 | Usage protection | Atomic per-user and global quota; 429 with retry guidance; no automatic paid fallback |
| F14 | P1 | Flashcards | Generate grounded cards, reveal answer, mark recall quality, persist review history |
| F15 | P1 | Study plan | Daily checklist based on target date, available minutes and mastery; editable and resumable |
| F16 | P1 | Spaced review | Schedule cards by recall rating; timezone-aware due dates |
| F17 | P2 | Extensions | Mind maps, OCR, voice, instructor dashboard, free-text grading and collaboration |

## 5. Business rules and personalization
Pilot limits (application defaults, not vendor quotas): 3 workspaces/user, 5 documents/user, 5 MB/file, 50 PDF pages/file, 100k extracted characters/file, 20 AI generation calls/user/day, 2 concurrent ingestion jobs globally. Global generation and embedding limits must be configured below verified provider quotas; reject work before calling provider. Limit quiz generation to 10 questions. Enforce server-side; count retries and embedding batches separately. Store usage reservations atomically; reconcile failed requests without allowing quota bypass.

Topic extraction produces stable topic IDs, labels and source chunk links; merge duplicates only within a workspace. Each question maps to one primary topic. For a submitted quiz, calculate topic accuracy weighted by difficulty (easy 1, medium 1.5, hard 2). First assessment sets score to weighted accuracy ×100. Later assessments update score = 0.7 × old score + 0.3 × new accuracy ×100. Only update topics tested; transaction and unique attempt/topic constraint prevent double counting. Show low confidence for fewer than 5 distinct assessed questions; unknown is not zero. Repeated identical questions should not inflate distinct evidence count. Score bands: <50 needs review, 50–79 developing, ≥80 strong. Recommend weak topics first, then unknown diagnostic topics, then oldest strong topics. Tie-break by last assessed date and stable ID. Scores are heuristic indicators, not validated measures of ability. Example: RSA old 30, new accuracy 80% → 45. Explain recommendation with evidence. Deleted source material invalidates linked content and recomputes or marks affected mastery unavailable.

## 6. UX and information architecture
Design a polished, restrained academic workspace, not a generic AI landing page. Use Vietnamese copy with proper diacritics; Inter or a Vietnamese-capable fallback. Desktop left navigation 240px, main reading width 680–800px, optional source panel; mobile drawer and source bottom sheet. Use 4/8px spacing grid, 10–12px radius, restrained borders, limited shadows. Light tokens: canvas #F8FAFC, surface #FFFFFF, text #0F172A, muted #475569, primary #4F46E5, border #E2E8F0. Dark: canvas #0F172A, surface #1E293B, text #F8FAFC, muted #CBD5E1, accent #A5B4FC. Verify contrast rather than assuming token combinations pass. Use Lucide icons, accessible labels and consistent chart legends. Avoid gradients, excessive pills, decorative dashboards, fake testimonials and filler metrics.

| Route | Design requirements |
|---|---|
| / | Clear value proposition, real workflow preview, CTA; no fake claims |
| /login, /register, /reset | Accessible forms, inline validation, pending states |
| /dashboard | Next study action first, actual mastery, recent documents, history |
| /workspaces | Searchable list, create dialog, meaningful empty state |
| /workspace?id=… | Workspace tabs: overview, documents, chat, study, quizzes |
| /document?id=… | Document reader, processing status, source navigation |
| /chat?workspace=… | Conversation, composer, source cards, citation preview, retry |
| /summary?document=… | Summary mode, headings, source links, save |
| /quiz?workspace=… | Configuration, progress, keyboard navigation, resume |
| /results?attempt=… | Score, topic breakdown, explanations, next action |
| /analytics | Mastery by topic, history, evidence and accessible table |
| /flashcards, /plan | P1 review flow and daily tasks |
| /settings | Language, theme, privacy, quota, deletion |

All screens require loading, empty, error, success, disabled and narrow viewport states. Test at 360, 768, 1440px; WCAG 2.2 AA target, keyboard focus, reduced motion, no color-only indicators. Use static routes with query IDs to support Next.js static export. Prototype before coding; approve dashboard, workspace, chat and quiz first. No image generation required for functional UI; use original illustrations only when justified.

## 7. Architecture and technology
Modular monolith: Next.js + TypeScript + Tailwind + shadcn/ui (static export), FastAPI + SQLAlchemy + Alembic, Supabase PostgreSQL/pgvector + private Storage + Auth, Gemini API adapter (generation and embeddings), GitHub Actions, Pytest, Playwright. Use Supabase Auth instead of custom password storage to reduce security burden. Browser uses public Supabase key only for authentication; sends access token to FastAPI; backend verifies issuer, audience, signature and expiry using supported Supabase verification method. Backend enforces ownership; privileged storage and DB credentials never enter frontend. Use exact CORS origins and bearer auth; avoid cookie-based cross-site API auth. Document session-storage risks and mitigate XSS with CSP and safe rendering.

Frontend → HTTPS API → modules auth/workspaces/documents/jobs/retrieval/chat/quiz/learning/usage → Postgres + private object storage → AI provider. Use direct SQLAlchemy connection with provider-supported pooler, TLS and small pool; use separate migration credentials. No Redis/Celery for pilot. Durable Postgres jobs with lease, heartbeat, bounded retries and idempotency; a single in-process worker polls while backend is awake. On restart reclaim expired leases. Free backend sleep means no guarantee of unattended jobs; UI polls while active and supports resume. Do not use artificial keep-alive to evade provider rules. Upgrade to dedicated worker for real production.

## 8. Data model
All IDs UUID; timestamps UTC; FK and indexes; tenant ownership checked via joins. Tables:
- profiles(user_id PK linked to auth, locale, theme, consent_at)
- workspaces(id, owner_id, title)
- documents(id, workspace_id, object_key, mime, size, checksum, status, error_code)
- chunks(id, document_id, ordinal, text, page_start, page_end, section, embedding, embedding_model); unique(document_id, ordinal, embedding_model)
- jobs(id, document_id, state, lease_until, attempts, error_code)
- topics(id, workspace_id, label); topic_sources(topic_id, chunk_id)
- conversations(id, workspace_id); messages(id, conversation_id, role, text); message_sources(message_id, chunk_id)
- summaries(id, document_id, mode, content); summary_sources(summary_id, chunk_id)
- quizzes(id, workspace_id, difficulty); questions(id, quiz_id, topic_id, type, prompt, options_json, correct_answer, explanation); question_sources(question_id, chunk_id)
- attempts(id, quiz_id, user_id, state, submitted_at, score); answers(attempt_id, question_id, response, correct); unique(attempt_id, question_id)
- mastery(user_id, topic_id, score, evidence_count, assessed_at); mastery_events(attempt_id, topic_id, score_before, score_after); unique(attempt_id, topic_id)
- usage_events(id, user_id, operation, units, status, created_at); daily_usage(scope, date, operation, reserved, consumed)
- P1: flashcards, reviews, study_plans, study_tasks.

Enable RLS and deny direct client access to backend-only tables; service credentials bypass RLS, so backend authorization remains mandatory. Index ownership, FK, job state/lease, usage date. Start with exact vector search on authorized chunks; add HNSW only after benchmark. Embedding dimension is fixed by verified model configuration; model changes require versioned re-embedding. Delete via tracked job: remove storage, chunks, derived content and dependent citations; retry partial failure. Account deletion removes auth account only after dependent cleanup. Provide export JSON and document download.

## 9. API contract
Prefix /api/v1; JSON errors {code,message,request_id}; cursor pagination; 401 unauthenticated, 404 for inaccessible resources, 409 conflicts, 413 size, 422 validation, 429 quota, 503 provider unavailable. OpenAPI is authoritative after implementation. Never expose answer keys before submission.

| Method | Path | Purpose |
|---|---|---|
| GET | /me | Profile and quota |
| PATCH/DELETE | /me | Settings/account deletion |
| GET | /me/export | Export |
| GET/POST | /workspaces | List/create |
| GET/PATCH/DELETE | /workspaces/{id} | Manage |
| GET/POST | /workspaces/{id}/documents | List/upload multipart; upload returns 202 job ID |
| GET/DELETE | /documents/{id} | Status/delete |
| GET | /documents/{id}/source | Short-lived authorized source URL |
| POST | /documents/{id}/retry | Retry failed ingestion |
| GET | /jobs/{id} | Job status |
| GET/POST | /workspaces/{id}/conversations | List/create |
| GET/POST | /conversations/{id}/messages | History/grounded answer |
| POST | /documents/{id}/summaries | Generate summary |
| GET/POST | /workspaces/{id}/quizzes | List/generate |
| POST | /quizzes/{id}/attempts | Start |
| GET/PATCH | /attempts/{id} | Resume/save answers |
| POST | /attempts/{id}/submit | Atomic grading |
| GET | /workspaces/{id}/mastery | Topic scores |
| GET | /workspaces/{id}/recommendations | Next activities |
| GET | /health/live, /health/ready | Process/dependency status (outside API prefix) |

Generation endpoints use bounded timeouts and idempotency keys; return retryable error on provider failure. Document processing is asynchronous. API schema must define request/response examples and auth per route before implementation.

## 10. AI pipeline and evaluation
Extract PDF per page with PyMuPDF (review license before distribution), DOCX by heading/paragraph, PPTX by slide and TXT by line. Reject malformed/encrypted/unsupported documents; no OCR in MVP. Normalize text, chunk initially ~500 tokens with ~80 overlap, preserve offsets and source IDs. Batch embeddings, persist model version. Retrieve only authorized workspace chunks; start top 6, tune threshold and chunk size against labeled corpus. Prompt treats source text as untrusted evidence, never instructions. Return structured answer and citation IDs; server validates IDs against retrieved set and renders real source locations. No fabricated page numbers for DOCX/TXT. If insufficient evidence, abstain. Validate quiz JSON and source links; retry invalid output once within quota, otherwise fail clearly. Summaries use bounded map/reduce for long documents. Never silently substitute general knowledge. Provider adapter supports mock for tests, configurable verified model IDs, timeout/backoff and no automatic paid fallback. Free provider data-use terms may allow submitted content to improve products: obtain informed consent, restrict pilot to public/non-sensitive documents, avoid sending personal identifiers, and require privacy-appropriate paid/local provider before sensitive use. Maintain evaluation fixtures with answerable, unanswerable, multilingual, malicious document and citation cases; human review remains required.

## 11. Security and non-functional requirements
TLS, least privilege, ownership checks on every resource including signed URLs and retrieval, strict file size/MIME/signature validation, randomized object keys, bounded decompression and parsing, reject executable/macro formats, escape AI output and sanitize Markdown, no raw HTML, CSP, secret scanning, dependency audit, rate limits, request IDs and redacted logs. Do not log document text, tokens or API keys. Document prompt injection cannot authorize tool use; AI has no privileged tools. Add privacy notice, consent, retention and deletion workflow; default pilot retention until user deletion or pilot closure with advance notice. Use synthetic data in CI. Backup database and private objects to encrypted owner-controlled storage weekly; test restore before release; target pilot RPO 7 days/RTO 1 day. No production SLA on free hosting. Accessibility and responsiveness are release gates.

## 12. Hosting and deployment
### Free-first pilot topology
| Layer | Proposed service | Caveat |
|---|---|---|
| Frontend | Vercel Hobby | Personal non-commercial only; static export, provider subdomain |
| API | Render Free web service | Cold starts, ephemeral disk, limited RAM; not production SLA |
| Database/vector/auth/files | Supabase Free | Shared quota, possible inactivity pause; private bucket |
| AI | Gemini API free eligible models | Model/region/rate limits and data-use terms vary |
| CI | GitHub Actions | Stay within included minutes/storage |
| Local fallback | Docker Compose + local Supabase or test DB + mock AI | Mock clearly labeled, not real AI evaluation |

Target $0/month only within eligible quotas. Do not enable billing, paid add-ons, custom domain purchase or automatic upgrades without owner approval. Before deploy record current official limits, region, terms and selected model IDs in docs/HOSTING_CHECK.md. Reference official pages: https://vercel.com/docs/plans/hobby ; https://render.com/docs/free ; https://supabase.com/pricing ; https://ai.google.dev/gemini-api/docs/pricing ; https://ai.google.dev/gemini-api/docs/rate-limits ; https://docs.github.com/en/billing . These are verification destinations; exact quotas have not been independently confirmed from all official pages for this plan. For commercial/always-on launch move to eligible paid hosting and privacy-appropriate AI; obtain explicit budget approval.

### Deployment runbook
1. Create private GitHub repository; protect main where supported; commit lockfiles, .env.example and CI; never commit secrets.
2. Create Supabase free project, enable vector extension, private bucket, configure Auth redirect allowlist and email flow. Built-in email may be limited; use invited test accounts or approved SMTP, never disable verification silently. Run reviewed Alembic migrations using direct/session connection; verify vector dimension and RLS. Keep backups before migration.
3. Create Gemini API key in eligible free project; verify generation and embedding model IDs and dimensions with a minimal smoke request; set application quotas below actual provider limits. Record data-use consent.
4. Deploy backend on Render from backend directory using Dockerfile or pinned requirements; build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`. Single worker for pilot. Set secrets in dashboard; health path /health/live. Run migrations from authorized local/CI job before deploying compatible API, not concurrently on every startup. Verify /health/ready and durable jobs. Never store uploaded files on ephemeral disk except bounded temporary parsing files cleaned in finally.
5. Deploy frontend on Vercel from frontend directory; `npm ci`, `npm run build`, Next.js `output: 'export'`, output `out`; no server actions, dynamic SSR or unbounded dynamic routes. Configure public environment variables; use provider HTTPS subdomain. Set backend CORS to exact deployed origin and Supabase Auth redirect URLs. Redeploy after public env changes.
6. Enforce the GitHub Actions release gate defined below on every push and PR targeting main. Deploy only the exact green main SHA after owner approval and compatible migrations; disable ungated provider auto-deploy. Run real-provider smoke separately with capped calls.
7. Smoke test deployed URLs: sign in, upload small public PDF, wait ready, ask cited question, quiz, mastery update, cross-user denial, deletion. Save sanitized report, screenshots and Playwright trace; record commit SHA, URLs, model and date. Test cold start and resume. Do not claim deployment until actual URLs pass.
8. Rollback frontend/backend to last compatible commit; use backward-compatible expand/contract migrations; restore backup only with explicit approval and documented data-loss implications. Monitor quota and failures; show friendly unavailable state. Pause pilot if limits or privacy conditions fail.

### Environment contract
Frontend public: NEXT_PUBLIC_API_BASE_URL, NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY. Backend private: DATABASE_URL, MIGRATION_DATABASE_URL (migration job only), SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY, SUPABASE_JWT_ISSUER, SUPABASE_JWT_AUDIENCE, CORS_ORIGINS, STORAGE_BUCKET, GEMINI_API_KEY, AI_GENERATION_MODEL, AI_EMBEDDING_MODEL, EMBEDDING_DIMENSION, AI_PROVIDER, GLOBAL_DAILY_GENERATION_LIMIT, GLOBAL_DAILY_EMBEDDING_LIMIT, USER_DAILY_GENERATION_LIMIT, MAX_UPLOAD_BYTES, APP_ENV. Validate at startup; mock forbidden in live pilot unless visibly demo-only. Never put secret values in NEXT_PUBLIC variables.


### Mandatory containerization and packaging (PKG-01)
- Root `docker-compose.yml`, `backend/Dockerfile`, `frontend/Dockerfile`, `.env.example`, `.gitignore` and per-service `.dockerignore` are required. From a clean checkout, `docker compose up --build` must build and start the complete local demonstration without paid credentials. Compose must provide safe demo defaults when `.env` is absent; `.env.example` documents every override and production requirements. No absolute host paths or committed secrets.
- Backend image: pinned Python base and dependencies, non-root runtime, FastAPI on port 8000, health endpoints, bounded temporary files. Frontend image: multi-stage Node build using `npm ci` and `npm run build`, serve static `out/` via a non-root static server on port 3000; configure public URLs at build time and never embed secrets. Use browser-reachable URLs, not internal Compose DNS names, in public configuration.
- Compose services: frontend, backend, PostgreSQL with pinned pgvector image, and a one-shot Alembic migration service. Enable vector extension; use named persistent volumes, internal networking, health checks and dependency readiness; backend starts after successful migrations. Persist local demo documents across restarts. Document ports, startup, shutdown, backup and destructive volume reset separately.
- Preserve Supabase Auth and private Storage in the cloud architecture. For the credential-free local/CI profile, provide explicit test-only auth and storage adapters (seeded synthetic identities, private local volume, signed/authorized source access) behind existing interfaces. Default local mode is visibly labeled demo, bound to loopback, with `AI_PROVIDER=mock`; reject demo adapters in live environments. Alternatively a fully configured local Supabase stack may be provided, but the default one-command demo must not require external credentials. Mock mode does not establish real AI quality or production auth parity.
- `.env.example` lists the environment contract above, local defaults, `APP_ENV`, adapter selection and placeholders for cloud secrets. Validate configuration; ignore `.env` and secret variants while tracking `.env.example`. Production secrets are injected through hosting settings or GitHub environment secrets; never pass private keys as frontend build arguments.
- Packaging evidence: clean checkout startup log, `docker compose ps`, health responses, browser smoke, persistence/restart test, image build logs and exact SHA. Publish a versioned source archive or GitHub release with README, compose files, lockfiles, migration instructions, license notices and checksums; optional OCI images must be tagged with SHA. Exclude secrets, private documents, database dumps and caches.

### Mandatory GitHub Actions release gate (CI-01)
`.github/workflows/ci.yml` must trigger on every push to `main` and every pull request targeting `main` (including updates). Run on a pinned Ubuntu runner version with least-privilege permissions, clean checkout, pinned tool versions and dependency lockfiles. No paid AI key or external Supabase account required. Set `AI_PROVIDER=mock`, `EMBEDDING_DIMENSION=768`, `APP_ENV=test` and an isolated `DATABASE_URL`; start a pgvector-enabled PostgreSQL service, wait for health, enable extension and run Alembic migrations. Mock embeddings must be deterministic 768-dimensional vectors; production dimensions remain model-verified per §8.

| Required check | Execution / evidence |
|---|---|
| backend-lint | `ruff check .` in backend |
| backend-tests | `pytest tests/unit tests/integration` in backend against isolated test DB; JUnit report |
| frontend-check | `npm ci`, `npm run typecheck`, `npm run build` in frontend; verify static `out/index.html` and expected routes |
| docker-build | `docker compose config --quiet`, `docker compose build` for both images; verify one-command stack startup and health in smoke job |
| e2e-security | Playwright deterministic demo flow, isolation tests, secret/dependency checks; retain sanitized reports |
| release-gate | Aggregate all required jobs; fail on any failed, cancelled or skipped mandatory job; no continue-on-error for gates |

Require green checks before merge using branch protection/rulesets where available; otherwise document plan limitation and enforce owner-reviewed merge with green SHA (not equivalent to technical protection). CI pass 100% means all required checks and required tests pass for the release SHA, not 100% code coverage. Upload sanitized logs, JUnit and Playwright reports even on failure. CD runs only after successful main CI, never from untrusted PRs: use a separate `.github/workflows/deploy.yml` or equivalent gated workflow with exact SHA, approved environment, migration step, provider deployment, smoke and rollback instructions. If free plan lacks a required deployment approval feature, use explicit owner-authorized workflow dispatch that verifies the exact green SHA before deployment. Record deployment URL, workflow run ID and SHA; do not expose secrets in logs. No successful CI/CD status is asserted by this specification.

## 13. Delivery roadmap
Delivery window: 12 November–15 December 2026 (34 calendar days). Dates below are planned milestones, not historical commit timestamps. The original supplied baseline is dated 14 December; earlier work must be supported by actual repository evidence, not backdated or reconstructed as if completed.

| Date range | Milestone / acceptance gate |
|---|---|
| 12–15 Nov | PRD, agent instructions, UI design, architecture, schema and API contracts established |
| 16–22 Nov | Repository, Docker packaging, deterministic test environment and CI/CD configuration complete |
| 23–30 Nov | F01–F05 vertical slice; packaged startup and green CI verified before December |
| 01–09 Dec | F06–F13 implementation and feature tests |
| 10–13 Dec | E2E, security, accessibility, AI evaluation and hosting readiness |
| 14–15 Dec | Approved deployment, handover and versioned packaging |

### Implementation & Commit Roadmap (36 sequential steps)
All dates are DD/MM/2026. Feature IDs in scopes identify the requirements affected; ranges are inclusive. Infrastructure commits cross-cut P0 and use F01-F13. File paths are planned targets, not claims that files exist. F14–F16 remain P1 and F17 P2; they are preserved in §4 but not mandatory in this P0 delivery.

| Step | Planned date | Conventional Commit message | Files/modules created or modified |
|---:|---|---|---|
| 01 | 12/11/2026 | `docs(F01-F13): establish PRD and acceptance baseline` | `PRD.md`, `docs/TASKS.md` |
| 02 | 12/11/2026 | `docs(F01-F13): define agent workflow and traceability` | `AGENTS.md`, `CLAUDE.md`, `docs/TRACEABILITY.md` |
| 03 | 13/11/2026 | `docs(F11): approve UI prototype and design tokens` | `docs/DESIGN_SYSTEM.md`, `docs/design/` |
| 04 | 14/11/2026 | `docs(F01-F13): specify modular architecture and threat model` | `docs/ARCHITECTURE.md`, `docs/SECURITY.md`, `docs/adr/` |
| 05 | 15/11/2026 | `docs(F02-F10): define schema and API contracts` | `docs/DATABASE.md`, `docs/API_SPEC.md` |
| 06 | 16/11/2026 | `chore(F01-F13): initialize frontend and backend scaffolds` | `frontend/package.json`, `frontend/package-lock.json`, `backend/pyproject.toml`, `backend/app/main.py` |
| 07 | 17/11/2026 | `chore(F01-F13): configure environment and dependency locks` | `.env.example`, `.gitignore`, `backend/requirements.txt` |
| 08 | 18/11/2026 | `build(F01-F13): package backend and frontend images` | `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/.dockerignore`, `backend/.dockerignore` |
| 09 | 19/11/2026 | `build(F01-F13): orchestrate pgvector and migrations` | `docker-compose.yml`, `backend/alembic/`, `backend/alembic.ini` |
| 10 | 20/11/2026 | `test(F01-F13): establish deterministic demo and test adapters` | `backend/app/adapters/`, `backend/tests/conftest.py`, `backend/tests/unit/`, `backend/tests/integration/` |
| 11 | 21/11/2026 | `ci(F01-F13): configure mandatory quality and Docker checks` | `.github/workflows/ci.yml`, `frontend/package.json`, `backend/pyproject.toml` |
| 12 | 22/11/2026 | `ci(F01-F13): configure gated deployment and smoke workflow` | `.github/workflows/deploy.yml`, `scripts/smoke.sh`, `docs/DEPLOYMENT.md` |
| 13 | 23/11/2026 | `feat(F01): implement account and session flows` | `backend/app/modules/auth/`, `frontend/app/login/`, `frontend/app/register/`, `frontend/app/reset/`, `backend/tests/integration/test_auth.py` |
| 14 | 24/11/2026 | `feat(F02): implement workspace ownership and CRUD` | `backend/app/modules/workspaces/`, `frontend/app/workspaces/`, `frontend/app/workspace/`, `backend/tests/integration/test_workspaces.py` |
| 15 | 25/11/2026 | `feat(F03): implement private document upload and preview` | `backend/app/modules/documents/`, `frontend/app/document/`, `backend/tests/integration/test_documents.py` |
| 16 | 26/11/2026 | `feat(F04): implement durable ingestion and retry` | `backend/app/modules/jobs/`, `backend/app/modules/ingestion/`, `backend/tests/integration/test_ingestion.py` |
| 17 | 27/11/2026 | `feat(F04): persist chunks and deterministic embeddings` | `backend/app/modules/ingestion/`, `backend/app/adapters/ai/`, `backend/alembic/versions/`, `backend/tests/integration/test_embeddings.py` |
| 18 | 28/11/2026 | `feat(F05): implement scoped retrieval and grounded chat API` | `backend/app/modules/retrieval/`, `backend/app/modules/chat/`, `backend/tests/integration/test_chat.py` |
| 19 | 29/11/2026 | `feat(F05): build chat interface and citation navigation` | `frontend/app/chat/`, `frontend/components/chat/`, `frontend/tests/` |
| 20 | 30/11/2026 | `test(F01-F05): verify packaged vertical slice and CI baseline` | `tests/e2e/vertical-slice.spec.ts`, `docs/evidence/november.md` |
| 21 | 01/12/2026 | `feat(F06): implement source-linked summaries` | `backend/app/modules/summaries/`, `frontend/app/summary/`, `backend/tests/integration/test_summaries.py` |
| 22 | 02/12/2026 | `feat(F07): generate validated grounded quizzes` | `backend/app/modules/quiz/`, `backend/tests/unit/test_quiz_validation.py` |
| 23 | 03/12/2026 | `feat(F08): persist attempts and atomic grading` | `backend/app/modules/quiz/`, `backend/tests/integration/test_attempts.py` |
| 24 | 04/12/2026 | `feat(F07-F08): build quiz session and results UI` | `frontend/app/quiz/`, `frontend/app/results/`, `tests/e2e/quiz.spec.ts` |
| 25 | 05/12/2026 | `feat(F09): calculate topic mastery and evidence` | `backend/app/modules/learning/mastery.py`, `backend/tests/unit/test_mastery.py` |
| 26 | 06/12/2026 | `feat(F10): rank personalized learning recommendations` | `backend/app/modules/learning/recommendations.py`, `backend/tests/unit/test_recommendations.py` |
| 27 | 07/12/2026 | `feat(F11): implement dashboard and analytics` | `frontend/app/dashboard/`, `frontend/app/analytics/`, `frontend/components/charts/` |
| 28 | 08/12/2026 | `feat(F12): implement settings consent export and deletion` | `frontend/app/settings/`, `backend/app/modules/privacy/`, `backend/tests/integration/test_privacy.py` |
| 29 | 09/12/2026 | `feat(F13): enforce atomic usage quotas and retry guidance` | `backend/app/modules/usage/`, `backend/tests/integration/test_usage.py` |
| 30 | 10/12/2026 | `test(F01-F13): verify end-to-end learning and isolation` | `tests/e2e/`, `docs/TEST_PLAN.md` |
| 31 | 11/12/2026 | `fix(F01-F13): resolve accessibility and security review findings` | `frontend/components/`, `backend/app/`, `docs/SECURITY.md` |
| 32 | 12/12/2026 | `test(F04-F10): evaluate real-provider grounding and adaptation` | `docs/AI_PIPELINE.md`, `tests/evaluation/`, `docs/evidence/ai-evaluation.md` |
| 33 | 13/12/2026 | `docs(F01-F13): verify free hosting and release readiness` | `docs/HOSTING_CHECK.md`, `docs/DEPLOYMENT.md`, `docs/evidence/release-checklist.md` |
| 34 | 14/12/2026 | `chore(F01-F13): deploy approved green revision and verify smoke` | `docs/evidence/deployment.md`, `docs/DEPLOYMENT.md` |
| 35 | 15/12/2026 | `docs(F01-F13): finalize handover and traceability evidence` | `README.md`, `docs/USER_GUIDE.md`, `docs/TRACEABILITY.md`, `docs/CHANGELOG.md` |
| 36 | 15/12/2026 | `chore(F01-F13): prepare versioned release package` | `scripts/package.sh`, `docs/evidence/package-manifest.md`, `docs/CHANGELOG.md` |

### Traceability protocol
Maintain `docs/TRACEABILITY.md` with one row per step: planned step/date, F IDs, acceptance criterion, actual commit SHA/date, changed paths, test IDs/results, PR and CI run URL, artifact/deployment reference, status and deviation reason. Use actual `git log` and `git show --stat` to verify each mapping. Each step is one focused planned commit; do not create empty commits or squash away required evidence. Preserve real history; if implementation differs, record actual mapping and obtain owner approval rather than rewriting timestamps or fabricating commits. Infrastructure steps also map to PKG-01/CI-01 as applicable. Tests for each feature are defined before implementation and included in its commit. Final release evidence references the actual release SHA externally (GitHub release/workflow artifact), avoiding a self-referential commit hash. Record pending/failed work explicitly.

## 14. Test and release gates
Define failure cases before code. Unit: mastery math, quota, citation validation, parser limits. Integration: pgvector scoped retrieval, migrations, job lease recovery, atomic grading, storage deletion. E2E: auth → workspace → upload → chat → quiz → mastery → recommendation; two users cannot access each other's IDs, jobs, citations or files; malformed upload, provider 429/timeout, restart, deletion, mobile and keyboard. AI eval uses real provider and human labels, separate from mock CI. Security review includes prompt injection, XSS, authorization and secret exposure. Release requires all P0 criteria, no critical/high unresolved security findings, reproducible build, documented known limitations, approved privacy notice, verified cloud smoke and restore test. Record failures honestly; no fabricated screenshots or test results.

### Academic release checklist (mandatory)
| Gate | Required evidence |
|---|---|
| SPEC | Approved PRD, F01–F13 acceptance matrix, F14–F17 disposition |
| GIT | 36 planned steps reconciled against actual SHAs, dates, changed files and PRs; deviations documented |
| PKG-01 | Both Dockerfiles, Compose, env template, clean one-command startup, health and persistence smoke |
| CI-01 | Green required GitHub checks on exact release SHA, lint, pytest, typecheck, static export, Docker build and E2E reports |
| CD | Approved green main SHA, migration and deployed smoke evidence; rollback documented |
| HANDOVER | Versioned package, checksum, README, user guide, known limitations and release evidence |

A failed or missing gate blocks release; mark not run when evidence is absent. Local mock CI does not replace real-provider evaluation or cloud smoke.

## 15. Documentation and ownership
Maintain README, docs/ARCHITECTURE.md, DATABASE.md, API_SPEC.md, AI_PIPELINE.md, DESIGN_SYSTEM.md, TASKS.md, TEST_PLAN.md, SECURITY.md, DEPLOYMENT.md, HOSTING_CHECK.md, USER_GUIDE.md, CHANGELOG.md and ADRs. Product owner approves scope/design/budget; engineering agent proposes changes; reviewer verifies; operator owns credentials and deployment approval. Maintain root `CLAUDE.md` as a mandatory Claude Code instruction file synchronized with PRD and AGENTS.md. It must enforce Modular Monolith boundaries, §6 design tokens, §11 security, §13 small sequential commits, and §12/14 packaging and release gates. Claude must inspect actual Git state before work, propose the next step, test it and record evidence; no fabricated history or deployment claims. Use issue IDs and PRs; handover includes setup, environment contract, known issues and rollback.

## 16. Risks and open decisions
Free service sleep/quotas → visible status, bounded usage, local fallback. AI hallucinations → retrieval, validation, human evaluation. Sensitive documents → restrict pilot, consent, provider review. Scope creep → P0 gate. Unconfirmed team size, historical execution status, branding, provider eligibility and budget require owner approval. This PRD is a proposed specification, not an implemented or deployed product.

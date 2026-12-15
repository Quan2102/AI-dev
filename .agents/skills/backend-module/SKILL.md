---
name: backend-module
description: Use when changing FastAPI routes, domain logic, SQLAlchemy models or Alembic migrations.
---
# Backend module

- Layout: `router.py` (HTTP only), `service.py` (domain and transactions), `schemas.py` (wire types). Services raise `AppError`; they never import FastAPI.
- Load records through the ownership helpers. Add a two-user test for every new resource path.
- Errors are `{code, message, request_id}`. Statuses: 401, 404, 409, 413, 422, 429, 503.
- Lists are cursor paginated.
- Do not hold a database transaction open across a provider or storage call.
- Integration tests run against real PostgreSQL with pgvector. Do not substitute SQLite.
- New table: UUID key, UTC timestamps, FK index, RLS enabled with no client policy.
- Run `ruff check .` and `pytest tests/unit tests/integration`.

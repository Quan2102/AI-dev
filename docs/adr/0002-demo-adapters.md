# ADR 0002: Demo adapters behind production interfaces

Status: accepted (PRD PKG-01)

**Context.** `docker compose up --build` and CI must work without credentials, while the cloud design keeps Supabase and Gemini.

**Decision.** Auth, storage and AI each have one interface with two implementations, chosen by `AUTH_ADAPTER`, `STORAGE_ADAPTER` and `AI_PROVIDER`. Demo implementations are rejected in `staging` and `production`. Demo identity routes live under `/demo/auth` and accounts are kept in the demo volume, not in the product schema.

**Consequences.** Demo mode exercises the real API, database and authorization code. It does not prove Supabase or Gemini behaviour; those need their own contract tests and a live smoke test. The interface shows a permanent demo notice.

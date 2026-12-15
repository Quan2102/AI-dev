# Architecture

StudyFlow is a modular monolith: one FastAPI process, one PostgreSQL database and one static frontend.

```mermaid
flowchart LR
  B[Browser<br/>static Next.js export] -->|bearer token, JSON| A[FastAPI]
  B -->|sign in| I[Identity: Supabase Auth or demo]
  B -->|short-lived signed URL| S[(Private storage)]
  A --> D[(PostgreSQL + pgvector)]
  A --> S
  A --> P[AI provider: Gemini or mock]
  W[Worker thread inside FastAPI] --> D
  W --> S
  W --> P
```

## Backend modules

| Module | Owns | May call |
|---|---|---|
| `auth` | Token verification, current user, profile | – |
| `workspaces` | Workspace CRUD and the ownership helpers | documents (deletion) |
| `documents` | Upload validation, status, preview, source URL | jobs, storage |
| `jobs` | Durable queue: claim, lease, heartbeat, retry | ingestion, documents |
| `ingestion` | Parsing, chunking, embedding, topics | AI, storage |
| `retrieval` | Scoped vector search | AI |
| `chat`, `summaries`, `quiz` | Grounded generation and its validation | retrieval, usage, AI |
| `learning` | Mastery and recommendations | – |
| `usage` | Atomic quotas and idempotency | – |
| `privacy` | Export and account deletion | documents, auth |

`app/core` holds configuration, the database session, errors and request middleware. `app/models.py` holds the SQLAlchemy mapping. Routers translate HTTP; services hold rules and transactions; adapters talk to the outside.

## Adapters

| Interface | Cloud | Demo and test |
|---|---|---|
| `TokenVerifier` | Supabase JWKS with issuer, audience, signature and expiry checks | HS256 tokens issued by the local demo identity service |
| `ObjectStorage` | Supabase private bucket, signed URLs | Local volume, HMAC-signed URLs |
| `AIProvider` | Gemini REST | Deterministic extractive mock |

Configuration validation refuses any demo adapter when `APP_ENV` is `staging` or `production`. Demo-only routes live under `/demo`, outside the `/api/v1` contract, and are not registered in other modes.

## Request flow for a grounded answer

1. Verify the token, load the conversation through its owner.
2. Reserve quota in its own short transaction.
3. Embed the question and search `ready` chunks of that workspace only.
4. Call the provider with no database transaction open.
5. Drop citation IDs outside the retrieved set. With none left, store an abstention.
6. Store both messages and their sources, then settle the reservation.

## Ingestion

Upload writes the object, then inserts the document and a queued job in one transaction. A worker thread claims jobs with `FOR UPDATE SKIP LOCKED`, at most two at a time across all processes. Each claim increments `attempts`, which also acts as a fencing token: a worker whose lease was taken over can no longer write. Chunks are replaced in one transaction, so a retry cannot duplicate them. Transient failures wait and retry up to three attempts; permanent ones store an error code for the learner.

On a sleeping free host, no job runs. The next request wakes the process, expired leases are reclaimed and the interface resumes polling.

## Frontend

Static export with fixed routes; record IDs travel in the query string. TanStack Query owns server state. The access token stays in `sessionStorage`: it survives reload and ends with the tab. A script injected into the page could read it, so the build writes a hash-based CSP into every page and no AI or document text is ever rendered as HTML.

## Decisions

- [ADR 0001: modular monolith with a database-backed worker](adr/0001-modular-monolith.md)
- [ADR 0002: demo adapters behind production interfaces](adr/0002-demo-adapters.md)
- [ADR 0003: additive columns beyond PRD §8](adr/0003-additive-schema.md)

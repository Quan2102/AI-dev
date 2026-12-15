# Database

PostgreSQL 17 with pgvector. The migrations in `backend/alembic/versions/` are authoritative; this file explains intent. Columns that PRD §8 does not list are justified in [ADR 0003](adr/0003-additive-schema.md).

All IDs are UUIDs and all timestamps are `timestamptz` in UTC.

```mermaid
erDiagram
  profiles ||--o{ workspaces : owns
  workspaces ||--o{ documents : contains
  documents ||--o{ chunks : has
  documents ||--o{ jobs : "processed by"
  documents ||--o{ summaries : has
  workspaces ||--o{ topics : groups
  topics }o--o{ chunks : topic_sources
  workspaces ||--o{ conversations : has
  conversations ||--o{ messages : has
  messages }o--o{ chunks : message_sources
  summaries }o--o{ chunks : summary_sources
  workspaces ||--o{ quizzes : has
  quizzes ||--o{ questions : has
  questions }o--|| topics : tests
  questions }o--o{ chunks : question_sources
  quizzes ||--o{ attempts : taken
  attempts ||--o{ answers : records
  topics ||--o{ mastery : scored
  attempts ||--o{ mastery_events : changes
```

## Rules enforced by the database

| Rule | Constraint |
|---|---|
| No duplicate chunks | `unique(document_id, ordinal, embedding_model)` |
| One topic per label in a workspace | `unique(workspace_id, normalized_label)` |
| One answer per question and attempt | primary key `(attempt_id, question_id)` |
| One open attempt per learner and quiz | partial unique index where `state = 'in_progress'` |
| Mastery moves once per attempt and topic | primary key `(attempt_id, topic_id)` on `mastery_events` |
| Quota counters cannot go negative | check constraints on `daily_usage` |
| One effect per idempotency key | `unique(user_id, operation, idempotency_key)` |
| Fixed states | check constraints on every state column |

## States

- Document: `queued → processing → ready` or `failed`; `deleting` hides it at once.
- Job: `queued → processing → done` or `failed`. While queued, `lease_until` is the earliest time to run; while processing, it is the lease expiry.
- Attempt: `in_progress → submitted`.

## Deletion

Deleting a document removes, in order: the stored object, quizzes whose questions used it (with attempts), its chunks, summaries and topic links, topics left without a source, and the text of answers that cited it. Mastery for the topics that remain is recomputed from surviving attempts. If storage fails, the job stays queued and the document stays hidden.

## Vector search

Search is exact cosine distance over the chunks of one workspace, so recall is complete at pilot size (at most five documents per learner). Add HNSW only after a benchmark shows the need. The dimension is fixed at 768; the application refuses to start with another value.

## Access

RLS is enabled on every table and no policy is defined, so Supabase's public keys can read nothing. The API's role bypasses RLS, which makes the ownership checks in the code mandatory.

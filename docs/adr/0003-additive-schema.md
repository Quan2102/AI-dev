# ADR 0003: Additive columns beyond PRD §8

Status: accepted by the owner on 15/12/2026

**Context.** PRD §8 names tables and key columns. Some acceptance criteria cannot be met with those columns alone, for example showing a document by name or enforcing an idempotency key.

**Decision.** Add columns only. No table is added, removed or renamed, and no listed column changes meaning. P1 tables are not created until F14–F16 start.

| Addition | Needed for |
|---|---|
| `created_at` on user-visible records, `attempts.started_at` | Ordering, cursors, history |
| `documents.filename`, `documents.page_count` | F03 list and preview |
| `chunks.char_start`, `chunks.char_end` | §10 "preserve offsets", overlap-free preview |
| `jobs.kind` | §8 deletion "via tracked job" |
| `topics.normalized_label` | §5 merging duplicates within a workspace |
| `conversations.title`, `quizzes.title` | Readable lists |
| `messages.status`, `message_sources.ordinal` | F05 abstention and citation numbers |
| `questions.ordinal`, `questions.fingerprint` | Stable order; §5 distinct evidence |
| `usage_events.idempotency_key`, `usage_events.resource_id` | §9 idempotency keys |

**Consequences.** Reverting any of these is a drop-column migration.

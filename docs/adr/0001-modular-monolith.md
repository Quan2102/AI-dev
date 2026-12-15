# ADR 0001: Modular monolith with a database-backed worker

Status: accepted (PRD §7)

**Context.** The pilot serves 10–20 learners on free hosting and is run by one developer. Ingestion must survive restarts.

**Decision.** One FastAPI process with explicit module boundaries. Jobs are rows in PostgreSQL, claimed with row locks and leases by a thread in the same process.

**Consequences.** There is no broker to operate, and a document and its job commit together. Jobs do not run while a free host sleeps. Parsing shares the API's CPU, which is bounded by file limits and by two concurrent jobs. A dedicated worker can later run the same loop unchanged.

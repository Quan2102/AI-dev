# Task board

Product contract: [`PRD.md`](../PRD.md) v2.0. Execution evidence: [`TRACEABILITY.md`](TRACEABILITY.md).
This file lists scope and acceptance checks; it never claims that work is done.

## P0 acceptance baseline (F01–F13)

| ID | Acceptance check | Failure cases that must be tested | Steps |
|---|---|---|---|
| F01 | Sign up, sign in, sign out, reset, delete account | missing, malformed, expired, wrong-issuer and wrong-audience tokens; unknown user | 13, 28 |
| F02 | Create, rename, list, delete workspace | other owner's ID returns 404; fourth workspace rejected; blank title | 14 |
| F03 | Upload PDF/DOCX/TXT, preview, retry, delete | oversized, spoofed extension, macro file, encrypted or scanned PDF, sixth document | 15 |
| F04 | Durable ingestion with source locations | crash during lease, repeated retry, duplicate chunks, provider failure | 16, 17 |
| F05 | Grounded, cited chat | no evidence, forged citation ID, cross-workspace retrieval, prompt injection | 18, 19 |
| F06 | Four summary modes with source links | long document, invalid source ID, document not ready | 21 |
| F07 | Quiz of 5–10 validated questions | duplicate options, missing key, unknown source, invalid output twice | 22, 24 |
| F08 | Resume, submit once, server grading | key leaked before submit, double submit, concurrent submit | 23, 24 |
| F09 | Topic mastery with evidence | double count, repeated question, unknown shown as zero | 25 |
| F10 | Explained recommendations | no topics, ties, stale strong topics | 26 |
| F11 | Dashboard built from real records | empty account, partial API failure | 27 |
| F12 | Language, theme, consent, export, deletion | partial storage failure, export leaking another user's data | 28 |
| F13 | Atomic user and global quotas | concurrent reservations, failed provider call, day rollover | 29 |

Cross-cutting: PKG-01 (steps 08, 09, 20, 36) and CI-01 (steps 11, 12, 20, 34).

## Disposition of non-P0 scope

| ID | Priority | Disposition |
|---|---|---|
| F14 Flashcards | P1 | Deferred until every P0 gate passes |
| F15 Study plan | P1 | Deferred until every P0 gate passes |
| F16 Spaced review | P1 | Deferred; depends on F14 |
| F17 Extensions | P2 | Future; out of MVP |

## Owner inputs required

| Needed for | Input |
|---|---|
| Complete evaluation, after this submission | A human reviewer for labels, and enough daily quota for the complete set. The key was provided on 15/12/2026 |
| Cloud deployment, after this submission. Step 34 was closed with local acceptance on 15/12/2026 | Supabase, Render and Vercel projects, GitHub environment secrets, explicit approval |

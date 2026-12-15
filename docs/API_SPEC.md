# API specification

Base path `/api/v1`. Every route needs `Authorization: Bearer <token>`; only `/health/*` is public. The generated OpenAPI document at `/openapi.json` is authoritative for field types.

## Conventions

- Errors: `{"code": "quota_exceeded", "message": "…", "request_id": "…"}`. `code` is stable; the interface translates it.
- Lists: `{"items": […], "next_cursor": "…" | null}` with `?cursor=&limit=` (1–50, default 20), newest first.
- Generation routes accept `Idempotency-Key` (up to 100 characters). Repeating a completed key returns the stored result and costs no quota. A key still in progress returns 409.
- `429` and retryable `503` responses carry `Retry-After` in seconds.

| Status | Meaning |
|---|---|
| 401 | Missing, malformed or expired token |
| 404 | Not found, or owned by someone else |
| 409 | Conflict: `limit_reached`, `document_not_ready`, `already_submitted`, `consent_required`, … |
| 413 | File above the limit |
| 422 | Validation: `unsupported_file`, `invalid_request`, … |
| 429 | Quota or rate limit |
| 503 | Provider or storage unavailable |

## Routes

| Method and path | Request | Success |
|---|---|---|
| GET `/me` | – | Profile and quota |
| PATCH `/me` | `{locale?, theme?, consent?}` | Profile |
| DELETE `/me` | – | 204 after data and account are removed |
| GET `/me/export` | – | JSON of the learner's data |
| GET, POST `/workspaces` | `{title}` | List; 201 |
| GET, PATCH, DELETE `/workspaces/{id}` | `{title}` | Workspace; 204 |
| GET, POST `/workspaces/{id}/documents` | multipart `file` | List; 202 `{document, job_id}` |
| GET `/documents/{id}` | `?include=content` | Status, and extracted passages when asked |
| DELETE `/documents/{id}` | – | 204 |
| GET `/documents/{id}/source` | – | `{url, expires_at}` |
| POST `/documents/{id}/retry` | – | 202 `{document, job_id}` |
| GET `/jobs/{id}` | – | `{id, document_id, state, attempts, error_code}` |
| GET, POST `/workspaces/{id}/conversations` | `{title?}` | List; 201 |
| GET, POST `/conversations/{id}/messages` | `{text}` | History; 201 `{question, answer}` |
| GET, POST `/documents/{id}/summaries` | `{mode}` | Saved summaries; 201 |
| GET, POST `/workspaces/{id}/quizzes` | `{topic_id?, difficulty, count, types}` | List; 201 without keys |
| POST `/quizzes/{id}/attempts` | – | 201, or 200 with the open attempt |
| GET, PATCH `/attempts/{id}` | `{answers: {question_id: option_id \| null}}` | Attempt; keys only after submission |
| POST `/attempts/{id}/submit` | – | Graded attempt |
| GET `/workspaces/{id}/mastery` | – | Topics with score, evidence, history |
| GET `/workspaces/{id}/recommendations` | – | Ranked activities with reasons |
| GET `/health/live`, `/health/ready` | outside the prefix | Process; database and schema |

`GET /documents/{id}/summaries` is the one addition to PRD §9: F06 requires a saved summary to be readable again. It awaits owner approval with ADR 0003.

## Examples

`POST /conversations/{id}/messages`

```json
{"text": "Vì sao RSA an toàn?"}
```

```json
{
  "question": {"id": "…", "role": "user", "text": "Vì sao RSA an toàn?", "status": "answered", "citations": []},
  "answer": {
    "id": "…", "role": "assistant", "status": "answered",
    "text": "Độ an toàn của RSA dựa trên bài toán phân tích số nguyên [1].",
    "citations": [{
      "number": 1, "chunk_id": "…", "document_id": "…", "filename": "mat-ma-hoc.pdf",
      "page_start": 4, "page_end": 4, "section": null, "quote": "…"
    }]
  }
}
```

An abstention has `"status": "abstained"` and no citations. DOCX and TXT citations have `section` or a null location, never a page.

`GET /attempts/{id}` before submission

```json
{
  "id": "…", "quiz_id": "…", "state": "in_progress", "score": null,
  "questions": [{"id": "…", "type": "mcq", "prompt": "…", "topic": "RSA",
                 "options": [{"id": "a", "text": "…"}], "response": null}]
}
```

After submission each question also has `correct_answer`, `correct`, `explanation` and `citations`.

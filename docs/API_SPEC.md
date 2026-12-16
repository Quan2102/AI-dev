# API specification

Base path `/api/v1`. Every route needs `Authorization: Bearer <token>`; only `/health/*` is public. The generated OpenAPI document at `/openapi.json` is authoritative for field types.

## Conventions

- Errors: `{"code": "quota_exceeded", "message": "…", "request_id": "…"}`. `code` is stable; the interface translates it.
- Lists: `{"items": […], "next_cursor": "…" | null}` with `?cursor=&limit=` (1–50, default 20), newest first.
- Generation routes accept `Idempotency-Key` (up to 100 characters). Repeating a completed key returns the stored result and costs no quota. A key still in progress returns 409 `request_in_progress`. A key belongs to one learner, operation and target; a failed request may be repeated with the same key.
- `429` and retryable `503` responses carry `Retry-After` in seconds.

| Status | Meaning |
|---|---|
| 401 | Missing, malformed or expired token |
| 404 | Not found, or owned by someone else |
| 409 | Conflict: `limit_reached`, `document_not_ready`, `no_ready_documents`, `not_enough_content`, `source_changed`, `already_submitted`, `consent_required`, `request_in_progress` |
| 413 | File above the limit |
| 422 | Validation: `unsupported_file`, `invalid_request`, … |
| 429 | `quota_exceeded` (the learner), `service_quota_exceeded` (everyone), `rate_limited` |
| 503 | `ai_unavailable`, `ai_invalid_output`, `request_expired`, `storage_unavailable`, `auth_unavailable` |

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
| GET `/documents/{id}` | `?include=content,summaries` | Status; extracted passages and saved summaries when asked |
| DELETE `/documents/{id}` | – | 204 |
| GET `/documents/{id}/source` | – | `{url, expires_at}` |
| POST `/documents/{id}/retry` | – | 202 `{document, job_id}` |
| GET `/jobs/{id}` | – | `{id, document_id, state, attempts, error_code}` |
| GET, POST `/workspaces/{id}/conversations` | `{title?}` | List; 201 |
| GET, POST `/conversations/{id}/messages` | `{text}` | History; 201 `{question, answer}` |
| POST `/documents/{id}/summaries` | `{mode}` | 201 summary |
| GET, POST `/workspaces/{id}/quizzes` | `{topic_id?, difficulty, count, types}` | List with the attempts of each quiz, newest first; 201 without keys |
| POST `/quizzes/{id}/attempts` | – | 201, or 200 with the open attempt |
| GET, PATCH `/attempts/{id}` | `{answers: {question_id: option_id \| null}}` | Attempt; keys only after submission |
| POST `/attempts/{id}/submit` | – | Graded attempt |
| GET `/workspaces/{id}/mastery` | – | Topics with score, evidence, history |
| GET `/workspaces/{id}/recommendations` | – | Ranked activities with reasons |
| GET `/health/live`, `/health/ready` | outside the prefix | Process; database and schema |

Saved summaries and extracted text are read through `GET /documents/{id}?include=…`, so the route list is exactly PRD §9.

## Quotas

One unit is one call to the AI provider, including every retry. A day starts at 00:00 UTC.

- Generation: 20 calls per learner and a shared limit. The calls a request needs are reserved before any work starts. Calls that reached the provider stay counted even when they fail; the rest are released.
- Embedding: one unit per batch or question, with a shared limit only.
- A crash leaves its reservation behind. After 15 minutes it is counted as used.
- `GET /me` returns `quota: {limit, used, remaining, resets_at}` for generation.
- A document uploaded after the limit is reached stays `queued` with that `error_code` until the next day.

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

An abstention has `"status": "abstained"` and no citations. For PPTX, `page_start`, `page_end` and `page_count` count slides and `section` is the slide title. DOCX and TXT citations have `section` or a null location, never a page.

`GET /attempts/{id}` before submission

```json
{
  "id": "…", "quiz_id": "…", "state": "in_progress", "score": null,
  "questions": [{"id": "…", "type": "mcq", "prompt": "…", "topic": "RSA",
                 "options": [{"id": "a", "text": "…"}], "response": null}]
}
```

After submission each question also has `correct_answer`, `correct`, `explanation` and `citations`.

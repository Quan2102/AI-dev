# Security and threat model

Status: design baseline. Review findings and their resolution are added in step 31.

## Assets and trust boundaries

Assets: learner documents, accounts, answer keys, provider and storage credentials, the shared free quota. Untrusted inputs: every request body, uploaded files, text inside documents, and everything the AI provider returns.

## Threats and controls

| Threat | Control | Verified by |
|---|---|---|
| Reading another learner's record by ID | Every lookup joins to the owner; a miss returns 404 | `test_isolation.py`, two-user E2E |
| Forged, expired or foreign token | Signature, issuer, audience and expiry checks with pinned algorithms | `test_tokens.py` |
| Malicious upload | Size cap while reading, extension and signature match, no macro formats, bounded ZIP expansion, page and character limits | `test_file_validation.py` |
| Guessing a file URL | Random object keys, private storage, signed URLs valid for 5 minutes | `test_documents.py` |
| Instructions hidden in a document | Text is delimited as data; the model has no tools; citations are checked against the retrieved set | `test_chat.py` |
| Script injection through AI or document text | Rendered as text nodes; hash-based CSP; `nosniff` and attachment download | component and E2E tests |
| Answer key disclosure | Keys are absent from every pre-submission response | `test_attempts.py` |
| Quota exhaustion or concurrent bypass | One conditional SQL update reserves units before the call; failed provider calls stay counted | `test_usage.py` |
| Secrets in the repository or bundle | Secret scan in CI; only `NEXT_PUBLIC_*` values reach the browser | CI e2e-security |
| Direct database access with the public key | RLS enabled with no client policy on every table | `test_migrations.py` |
| Password guessing in demo mode | Attempt limit, scrypt hashes, loopback binding | `test_auth.py` |

## Accepted risks

- `sessionStorage` is readable by injected script. CSP and text-only rendering reduce the likelihood; short token lifetime reduces the impact.
- Supabase access tokens remain valid until expiry after sign-out or account deletion. Keep the token lifetime at one hour or less.
- A free AI provider may use submitted text to improve its products. Consent is required first, and the pilot allows only public, non-sensitive documents.

## Logging

Logs contain request ID, method, route template, status and duration. They never contain document text, questions, tokens, email addresses or keys.

## Reporting

Report a vulnerability privately to the repository owner. Do not include learner documents.

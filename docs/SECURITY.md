# Security and threat model

Status: reviewed by the author on 15/12/2026. No independent review has taken place.

## Assets and trust boundaries

Assets: learner documents, accounts, answer keys, provider and storage credentials, the shared free quota. Untrusted inputs: every request body, uploaded files, text inside documents, and everything the AI provider returns.

## Threats and controls

| Threat | Control | Verified by |
|---|---|---|
| Reading another learner's record by ID | Every lookup joins to the owner; a miss returns 404 | `isolation.spec.ts`, ownership tests of each module |
| Forged, expired or foreign token | Signature, issuer, audience and expiry checks with pinned algorithms | `test_tokens.py` |
| Malicious upload | Size cap while reading, extension and signature match, no macro formats, bounded ZIP expansion, page and character limits | `test_file_validation.py` |
| Guessing a file URL | Random object keys, private storage, signed URLs valid for 5 minutes | `test_storage.py`, `isolation.spec.ts` |
| Instructions hidden in a document | Text is delimited as data; the model has no tools; citations are checked against the retrieved set | `test_chat.py` |
| Script injection through AI or document text | Rendered as text nodes; hash-based CSP; `nosniff` and attachment download | component and E2E tests |
| Answer key disclosure | Keys are absent from every pre-submission response | `test_attempts.py` |
| Quota exhaustion or concurrent bypass | One conditional SQL update reserves units before the call; failed provider calls stay counted | `test_usage.py` |
| Secrets in the repository or bundle | Secret scan in CI; only `NEXT_PUBLIC_*` values reach the browser | CI e2e-security |
| Direct database access with the public key | RLS enabled with no client policy on every table | `test_migrations.py` |
| Password guessing in demo mode | Attempt limit, scrypt hashes, loopback binding | `test_auth.py` |

## Review of 15/12/2026

Scope: every route, upload and parsing, token handling, quotas, deletion, browser policy, containers and dependencies. Tools: ruff security rules, pip-audit, npm audit, gitleaks, axe-core.

| Finding | Severity | Resolution | Test |
|---|---|---|---|
| A file uploaded while its workspace or account was being deleted could stay in storage without an owner | High | Deletion locks the parent row and repeats until no document is left; a late upload fails and removes its file | `test_privacy.py` |
| A NUL character in a title or question caused a 500 response | Low | Rejected with 422; the same text from the AI provider counts as invalid output | `test_workspaces.py`, `test_gemini.py` |
| Form dialogs put the focus on the close button, so Enter discarded what was typed | Accessibility | The first field receives the focus | `account.spec.ts` |
| Every page had the same title | Accessibility | Each page is named after its main heading | `accessibility.spec.ts` |
| The demo notice was outside every landmark | Accessibility | It is a labeled region | `accessibility.spec.ts` |

No critical or high finding is open.

## Accepted risks

- An unauthenticated request body is read up to the size limit before the token is checked.
- PDF parsing runs inside the API process. Size and page limits bound the work, but a hostile file can still keep one of the two workers busy. The pilot is limited to invited learners.
- Deleting an account and registering again gives a new daily allowance. The shared limit still applies.
- A Supabase token that is still valid after account deletion can create a new, empty profile.

- `sessionStorage` is readable by injected script. CSP and text-only rendering reduce the likelihood; short token lifetime reduces the impact.
- Supabase access tokens remain valid until expiry after sign-out or account deletion. Keep the token lifetime at one hour or less.
- A free AI provider may use submitted text to improve its products. Consent is required first, and the pilot allows only public, non-sensitive documents.

## Logging

Logs contain request ID, method, route template, status and duration. They never contain document text, questions, tokens, email addresses or keys.

## Reporting

Report a vulnerability privately to the repository owner. Do not include learner documents.

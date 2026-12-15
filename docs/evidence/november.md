# F01–F05 vertical slice evidence

PRD §12 planned this gate for 30/11/2026. It was reached on **15/12/2026**; nothing here is backdated.

| Requirement | Evidence | Result |
|---|---|---|
| Packaged demo starts without credentials | `docker compose up --build --wait`: `db`, `backend` and `frontend` healthy, `migrations` exited 0 at revision `0002` | Pass |
| Data survives a restart | `docker compose down`, then `up`: 3 ready documents and 14 messages still stored | Pass |
| Account, workspace, upload, processing, cited answer | `tests/e2e/vertical-slice.spec.ts`, "from a new account to a cited answer" | Pass |
| A citation opens the passage it names | Same test: the marked passage contains the cited sentence | Pass |
| A question outside the documents is declined | Same test | Pass |
| A scanned PDF fails with an explanation and can be deleted | Same file, second test | Pass |
| Another account cannot open a workspace by its address | Same file, third test; API checks in `backend/tests/integration/` | Pass |
| CI is green | [Run 49511484657](https://github.com/Quan2102/AI-dev/actions/runs/49511484657) on `5dcb784`: all six jobs succeeded | Pass |

## Known limits on this date

- AI answers come from the labeled mock. The Gemini adapter is tested against a fake transport; a live call is **NOT RUN**.
- Supabase Auth and Storage are tested against fakes; a live project is **NOT RUN**.
- `scripts/smoke.sh` reports two failures, `/dashboard/` and `/settings/`. Steps 27 and 28 add those pages.

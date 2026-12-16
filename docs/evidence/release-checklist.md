# Release checklist

State on 16/12/2026. **Accepted by the owner for academic submission, running locally with Docker Compose.** It is also deployed to the cloud, where use after sign-in does not work yet. It is **not** released for real learners: the gates listed at the end stay open.

| Gate (PRD §14) | Evidence | Result |
|---|---|---|
| SPEC: acceptance matrix, disposition of F14–F17 | `docs/TASKS.md` | Done. The owner approved the prototype and ADR 0003 on 15/12/2026 |
| GIT: steps reconciled with real commits | `docs/TRACEABILITY.md`, `scripts/traceability.py check` | Done. All work is dated 15/12/2026 |
| PKG-01: images, Compose, one-command start, persistence | CI `docker-build` and `e2e-security`, `docs/evidence/november.md` | Pass |
| CI-01: all required checks | Latest run in `docs/TRACEABILITY.md` | Pass on each listed commit. The release commit needs its own run |
| Security: no open critical or high finding | `docs/SECURITY.md` | Pass by self-review. Independent review **NOT RUN** |
| Accessibility | axe on every screen, keyboard tests | Pass. Screen reader test by a person **NOT RUN** |
| Isolation between accounts | `tests/e2e/isolation.spec.ts` | Pass locally. Cloud **NOT RUN** |
| Backup and restore | See below | Pass for the local demo. Cloud **NOT RUN** |
| Dashboard p95 ≤ 2 s | 40 loads on a local machine: p50 0.26 s, p95 0.28 s | Pass locally. Cloud **NOT RUN** |
| AI quality and answer time | `docs/evidence/ai-evaluation.md` | Academic sample passed: 16 of 16 in the AI assistant's review, 4 of 4 abstentions. PRD target **INCOMPLETE**: 20 of 120 items, no human labels |
| Usability: 4 of 5 pilot users | – | **NOT RUN** |
| Privacy notice approved | Settings and upload screen | Approved by the owner on 15/12/2026 |
| CD: deployment and cloud smoke | `docs/evidence/deployment.md` | Deployed to Vercel, Render and Supabase. Public smoke test: **FAIL**, 14 of 15, the API still offers demo accounts. Signed-in test: **FAIL**, the API rejects valid sessions. Local acceptance: Pass |
| HANDOVER: package, checksum, guides | Steps 35 and 36 | See `docs/evidence/package-manifest.md` |

## Restore test of 15/12/2026

The demo database was dumped with `pg_dump -Fc` and restored into an empty database on a second server. Row counts (120 profiles, 80 documents, 272 passages, 40 attempts, 114 mastery rows), a checksum over all passages and the migration revision were identical. The file archive contained all 80 stored files.

## Open before a release for real learners

1. The daily limits of the Gemini project, a complete evaluation run and a person to label it.
2. Cloud: the three open problems in [`deployment.md`](deployment.md), then the signed-in smoke test, a backup and the cold-start time. Deployment through the gated workflow.
3. An independent security review, a screen reader test by a person and the usability test with five learners.
4. The PyMuPDF licence terms (see `docs/HOSTING_CHECK.md`).

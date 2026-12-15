# Release checklist

State on 15/12/2026. **The product is not ready for release.** Blocked gates are listed at the end.

| Gate (PRD §14) | Evidence | Result |
|---|---|---|
| SPEC: acceptance matrix, disposition of F14–F17 | `docs/TASKS.md` | Done. Owner approval of the prototype and ADR 0003 is **pending** |
| GIT: steps reconciled with real commits | `docs/TRACEABILITY.md`, `scripts/traceability.py check` | Done. All work is dated 15/12/2026 |
| PKG-01: images, Compose, one-command start, persistence | CI `docker-build` and `e2e-security`, `docs/evidence/november.md` | Pass |
| CI-01: all required checks | Latest run in `docs/TRACEABILITY.md` | Pass on each listed commit. The release commit needs its own run |
| Security: no open critical or high finding | `docs/SECURITY.md` | Pass by self-review. Independent review **NOT RUN** |
| Accessibility | axe on every screen, keyboard tests | Pass. Screen reader test by a person **NOT RUN** |
| Isolation between accounts | `tests/e2e/isolation.spec.ts` | Pass |
| Backup and restore | See below | Pass for the local demo. Cloud **NOT RUN** |
| Dashboard p95 ≤ 2 s | 40 loads on a local machine: p50 0.26 s, p95 0.28 s | Pass locally. Cloud **NOT RUN** |
| AI quality and answer time | `docs/evidence/ai-evaluation.md` | **NOT RUN** |
| Usability: 4 of 5 pilot users | – | **NOT RUN** |
| Privacy notice approved | Settings and upload screen | Owner approval **pending** |
| CD: deployment and cloud smoke | `docs/evidence/deployment.md` | **NOT RUN** |
| HANDOVER: package, checksum, guides | Steps 35 and 36 | See `docs/evidence/package-manifest.md` |

## Restore test of 15/12/2026

The demo database was dumped with `pg_dump -Fc` and restored into an empty database on a second server. Row counts (120 profiles, 80 documents, 272 passages, 40 attempts, 114 mastery rows), a checksum over all passages and the migration revision were identical. The file archive contained all 80 stored files.

## Blocked by the owner

1. A Gemini key, its real daily limits and a person to label the evaluation.
2. Supabase, Render and Vercel projects, the GitHub `production` environment and approval to deploy.
3. A licence decision (see `docs/HOSTING_CHECK.md`).
4. Approval of the prototype, ADR 0003 and the data notice.

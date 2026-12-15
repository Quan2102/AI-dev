# Package manifest

`bash scripts/package.sh <version> [commit]` writes three files to `dist/`, which Git ignores:

| File | Content |
|---|---|
| `studyflow-ai-<version>.tar.gz` | Every tracked file of the commit, and nothing else |
| `studyflow-ai-<version>.manifest.txt` | Version, commit, commit date and number of files |
| `studyflow-ai-<version>.sha256` | Checksums. Check them with `sha256sum -c` |

Without a commit, the script refuses to run while there are local changes. The same commit gives the same archive with the same versions of Git and gzip.

## Release candidate trial of 15/12/2026

| Item | Value |
|---|---|
| Version | `0.1.0-rc.1` |
| Commit | `923816e95104f24b2ca8c6e17559f842c2bf0eeb` |
| Files | 290 |
| SHA-256 of the archive | `5fa5c42aace2a84b83b8ba6402863ba6c6b627d86b02f7b56eab8774484f6ab9` |

The archive was built twice with identical bytes, extracted into an empty folder and started with `docker compose up --build` on new volumes. The smoke test passed, and so did the learning and isolation tests in the browser (4 of 4).

## Accepted candidate of 15/12/2026

| Item | Value |
|---|---|
| Version | `0.1.0-rc.2` |
| Commit | `9c61695655160ba6a17dc78894abbe52747891ae` |
| Files | 293 |
| SHA-256 of the archive | `f9d78f3a3b979d329ba52e90a43f4d46a706e4c8686dc7b6bb3d811397782ec6` |

This archive passed the [local acceptance](deployment.md). Later commits change documentation only.

## Not a release

No version has been tagged or published. Several gates of the [release checklist](release-checklist.md) are still open for real learners. The final package must be built from the approved green commit. Its checksum belongs in the GitHub release, because a commit cannot contain its own hash.

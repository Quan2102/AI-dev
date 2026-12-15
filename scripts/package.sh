#!/usr/bin/env bash
# Build a versioned source package from a commit: scripts/package.sh <version> [commit]
# Only tracked files are included, so local secrets and caches cannot get in.
set -euo pipefail

version=${1:?usage: package.sh <version> [commit]}
[[ $version =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9a-z.]+)?$ ]] || { echo "invalid version: $version" >&2; exit 2; }

cd "$(dirname "$0")/.."
sha=$(git rev-parse --verify "${2:-HEAD}^{commit}")
if [[ -z ${2:-} && -n $(git status --porcelain) ]]; then
  echo "commit or remove local changes first" >&2
  exit 1
fi

name="studyflow-ai-$version"
mkdir -p dist
# No timestamp in the gzip header: the same commit always gives the same checksum.
git -c core.autocrlf=false archive --format=tar --prefix="$name/" "$sha" | gzip -n -9 > "dist/$name.tar.gz"
if tar -tzf "dist/$name.tar.gz" | grep -E '(^|/)(\.env|node_modules|\.venv)(/|$)'; then
  echo "forbidden file in the package" >&2
  exit 1
fi

cd dist
{
  echo "version: $version"
  echo "commit: $sha"
  echo "committed: $(git show -s --format=%cI "$sha")"
  echo "files: $(tar -tzf "$name.tar.gz" | grep -vc '/$')"
} > "$name.manifest.txt"
sha256sum "$name.tar.gz" "$name.manifest.txt" > "$name.sha256"
cat "$name.manifest.txt" "$name.sha256"

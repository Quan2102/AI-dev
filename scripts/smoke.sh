#!/usr/bin/env bash
# Read-only checks against a running StudyFlow. It creates no data and calls no AI provider.
# Usage: scripts/smoke.sh <app-url> <api-url>
set -euo pipefail

app=${1:?usage: smoke.sh <app-url> <api-url>}
api=${2:?usage: smoke.sh <app-url> <api-url>}
app=${app%/}
api=${api%/}
failures=0

check() {
  local name=$1
  shift
  if "$@"; then
    echo "ok    $name"
  else
    echo "FAIL  $name"
    failures=$((failures + 1))
  fi
}

status() { curl --silent --output /dev/null --max-time 20 --write-out '%{http_code}' "$@" || true; }
has_status() { local want=$1; shift; [ "$(status "$@")" = "$want" ]; }
header() { curl --silent --max-time 20 --dump-header - --output /dev/null "$@" | tr -d '\r'; }
has_header() { local pattern=$1; shift; header "$@" | grep -iE "$pattern" >/dev/null; }
lacks_header() { ! has_header "$@"; }
uses_real_accounts() {
  local schema
  schema=$(curl --silent --fail --max-time 20 "$api/openapi.json") || return 1
  [[ $schema != *'"/demo/'* ]]
}

# A free host may need a minute to wake up. Measure the cold start separately.
started=$SECONDS
for _ in $(seq 24); do
  has_status 200 "$api/health/live" && break
  sleep 5
done
echo "info  API answered after $((SECONDS - started))s"

check "API is live" has_status 200 "$api/health/live"
check "API is ready: database and migrations" has_status 200 "$api/health/ready"
check "API rejects a missing token" has_status 401 "$api/api/v1/me"
check "API rejects a forged token" has_status 401 -H "Authorization: Bearer forged" "$api/api/v1/me"
check "API allows the app origin" has_header "^access-control-allow-origin: $app\$" -H "Origin: $app" "$api/health/live"
check "API refuses other origins" lacks_header "^access-control-allow-origin:" -H "Origin: https://example.org" "$api/health/live"
# The local demo runs on http. A public address must never offer simulated accounts.
case "$app" in https://*) check "API has no demo accounts" uses_real_accounts ;; esac
for route in / /login/ /register/ /dashboard/ /workspaces/ /settings/; do
  check "App serves $route" has_status 200 "$app$route"
done
check "App returns 404 for an unknown page" has_status 404 "$app/no-such-page/"
check "App cannot be framed" has_header "^x-frame-options: deny" "$app/"

[ "$failures" -eq 0 ] || { echo "$failures check(s) failed" >&2; exit 1; }
echo "All smoke checks passed"

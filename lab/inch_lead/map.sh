#!/usr/bin/env bash
# checks the shared map; with a folder it also writes the plans and the list there
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d); [ $# -gt 0 ] && mkdir -p "$1"
(cd "$R/game" && npx rolldown "$R/lab/inch_lead/map.ts" --platform node --format esm -o "$T/map.mjs" --log-level warn >/dev/null); node "$T/map.mjs" ${1:-}

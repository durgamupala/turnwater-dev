#!/usr/bin/env bash
# robots play three-ball: bash lab/inch_lead/bots.sh 60 | bash lab/inch_lead/bots.sh 1 log usual 7
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p /tmp/inch; (cd "$R/game" && npx rolldown "$R/lab/inch_lead/three_bots.ts" --platform node --format esm -o /tmp/inch/three_bots.mjs --log-level warn >/dev/null); node /tmp/inch/three_bots.mjs "$@"

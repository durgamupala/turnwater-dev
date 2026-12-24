#!/usr/bin/env bash
# The Wall played 300 times by each kind of player made of code: bash lab/wall/run.sh. ring.cjs <w> <h> <round> checks the throw ring in the real page (vite on 5202).
set -euo pipefail
cd "$(dirname "$0")"; O=$(mktemp -d); (cd ../../game && npx esbuild ../lab/wall/bots.ts --bundle --format=esm --platform=node --outfile="$O/b.mjs" --log-level=error); node "$O/b.mjs"

#!/bin/bash
# who wins the two fights
cd "$(dirname "$0")/../../game" && npx esbuild ../lab/warmap/bots.ts --bundle --platform=node --format=esm --log-level=error --outfile=/tmp/bots.mjs && node /tmp/bots.mjs

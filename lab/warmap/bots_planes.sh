#!/bin/bash
# who wins the planes of day 5
cd "$(dirname "$0")/../../game" && npx esbuild ../lab/warmap/bots_planes.ts --bundle --platform=node --format=esm --log-level=error --outfile=/tmp/bots_planes.mjs && node /tmp/bots_planes.mjs "$@"

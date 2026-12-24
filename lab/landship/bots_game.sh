#!/bin/bash
# bots on the real rules: N=40 EASE=0 FROM=legs bash bots_game.sh
cd "$(dirname "$0")"; mkdir -p /tmp/ls; npx --yes esbuild ../../game/src/war/ship_rules.ts --format=esm --outfile=/tmp/ls/ship_rules.mjs --log-level=error && node bots_game.mjs

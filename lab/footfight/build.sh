#!/usr/bin/env bash
# the bots of the walking gun fight: bash build.sh, then node /tmp/ff/bots.js 60
cd "$(dirname "$0")/../../game"; node -e "import('vite').then((v) => v.build({ configFile: false, publicDir: false, logLevel: 'error', build: { ssr: '../lab/footfight/bots.ts', outDir: '/tmp/ff', emptyOutDir: false } }))"

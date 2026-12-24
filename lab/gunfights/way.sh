#!/bin/bash
O=$(realpath -m "$1"); T=$(mktemp -d); cd "$(dirname "$0")/../../game" && node -e "import('vite').then((v) => v.build({ configFile: false, publicDir: false, logLevel: 'warn', build: { ssr: '../lab/gunfights/way.ts', outDir: process.argv[1], emptyOutDir: false } }))" "$T" && node "$T/way.js" "$O" "${2:-}"

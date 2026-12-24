#!/bin/bash
# the bots of the first street, without the page's pictures: bash build_first.sh <new folder>, then ADV=1 node <folder>/first.js 200
cd "$(dirname "$0")/../../game" && node -e "import('vite').then((v) => v.build({ configFile: false, publicDir: false, logLevel: 'warn', build: { ssr: '../lab/gunfights/first.ts', outDir: process.argv[1], emptyOutDir: false } }))" "$1"

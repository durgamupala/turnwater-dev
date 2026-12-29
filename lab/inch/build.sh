#!/bin/bash
# makes the ready-to-run folder: build.sh [OUT]   (npm ci in game/ first)
set -e; cd "$(dirname "$0")"; H=$PWD; OUT=${1:-/mnt/project-files/turnwater/an_inch/checks}; mkdir -p "$OUT/basis"; cd ../../game
for f in touch bench; do NODE_PATH=node_modules npx esbuild "$H/$f.ts" --bundle --format=iife --minify --outfile="$OUT/$f.js" --define:import.meta.url=location.href --log-level=warning; done
cp public/basis/basis_transcoder.* "$OUT/basis/"; cp ../lab/footwalk/memory_hook.js "$H"/{check.cjs,GUIDE.md,allowed.json} "$OUT/"; cp public/foot/hero11.glb "$OUT/you.glb"

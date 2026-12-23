#!/usr/bin/env bash
# Builds the kitchen alone: bash lab/preview/build_kitchen.sh <new empty out folder>. The joined page adds kitchen.html to its own build and runs pack_kitchen.py.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd)
cat > "$G/.kitchen.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['kitchen.html'] } } }
C
(cd "$G" && npx vite build --config .kitchen.config.mjs --logLevel error); rm "$G/.kitchen.config.mjs"
python3 "$R/lab/preview/pack_kitchen.py" "$OUT"; cp "$OUT/kitchen.html" "$OUT/index.html"; du -sh "$OUT"

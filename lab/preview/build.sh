#!/usr/bin/env bash
# Builds the private preview folder: bash lab/preview/build.sh <deadstill game/ folder> <out folder>. Pictures come from lab/preview/art.
set -euo pipefail
L=$(cd "$(dirname "$0")/.." && pwd); DS=$(cd "$1" && pwd); mkdir -p "$2"; OUT=$(cd "$2" && pwd)
(cd "$L" && npx vite build --outDir "$OUT" --emptyOutDir --logLevel warn)
rm -rf "$OUT"/{sky,tex,m}
cat > "$DS/.preview.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT/deadstill', emptyOutDir: true, rollupOptions: { input: 'deadstill.html' } } }
C
(cd "$DS" && npx vite build --config .preview.config.mjs --logLevel warn); rm "$DS/.preview.config.mjs"
mv "$OUT/deadstill/deadstill.html" "$OUT/deadstill/index.html"; mkdir -p "$OUT/deadstill/tex/pbr" "$OUT/art"
cp -r "$DS/public/next" "$OUT/deadstill/"; for t in dry_riverbed_rock_d dry_riverbed_rock_n burned_ground_01_d rock_face_03_d rock_face_03_n; do cp "$DS/public/tex/pbr/$t.webp" "$OUT/deadstill/tex/pbr/"; done
cp "$L"/preview/art/* "$OUT/art/"; cp "$L/preview/index.html" "$L/preview/shim.js" "$OUT/"
for g in "deadstill Deadstill" "shearline Shearline" "noonfall Noonfall"; do set -- $g; python3 - "$OUT/$1/index.html" "$1" "$2" <<'P'
import sys, re
f, g, n = sys.argv[1:]; s = open(f).read()
tag = f'<script src="../shim.js" data-name="{n}" data-art="{g}_tile.jpg"></script>'
s = re.sub(r'<body[^>]*>', lambda m: m.group(0) + tag, s, count=1); assert tag in s; open(f, 'w').write(s if s.lower().startswith('<!doctype') else '<!DOCTYPE html>' + s)
P
done

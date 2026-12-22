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
cp -r "$DS/public/next" "$OUT/deadstill/"; # every ground texture the built game names, by its base name
for f in "$DS"/public/tex/pbr/*_[dn].webp; do n=$(basename "$f"); if grep -q "${n%_?.webp}" "$OUT"/deadstill/assets/*.js; then cp "$f" "$OUT/deadstill/tex/pbr/"; fi; done
# the page host refuses .bin, .glb and .lod files: they travel as text and shim.js turns them back
python3 - "$OUT/deadstill/next" <<'P'
import base64, glob, json, os, sys
for f in glob.glob(sys.argv[1] + '/*.bin') + glob.glob(sys.argv[1] + '/*.glb') + glob.glob(sys.argv[1] + '/*.lod'):
    json.dump([{'b64': base64.b64encode(open(f, 'rb').read()).decode()}], open(f + '.json', 'w')); os.remove(f)
P
rm "$OUT/deadstill/next/font/OFL.txt"
cp "$L"/preview/art/* "$OUT/art/"; cp "$L/preview/index.html" "$L/preview/shim.js" "$OUT/"
rm -rf "$OUT"/{shearline,noonfall,assets,sky,m} "$OUT"/art/{shearline,noonfall}*   # the owner chose Deadstill; the other two stay in lab/ but not on the page
for g in "deadstill Deadstill"; do set -- $g; python3 - "$OUT/$1/index.html" "$1" "$2" <<'P'
import sys, re
f, g, n = sys.argv[1:]; s = open(f).read()
tag = f'<script src="../shim.js" data-name="{n}" data-art="{g}_tile.jpg"></script>'
s = re.sub(r'<body[^>]*>', lambda m: m.group(0) + tag, s, count=1); assert tag in s; open(f, 'w').write(s if s.lower().startswith('<!doctype') else '<!DOCTYPE html>' + s)
P
done

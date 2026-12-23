#!/usr/bin/env bash
# Builds the private speed test page of the airship strike: bash lab/preview/build_proof.sh <new empty out folder> <poster.jpg>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd)
cp "$R/lab/preview/proof/index.html" "$G/proof_page.html"
cat > "$G/.proof.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['proof_page.html'] } } }
C
(cd "$G" && npx vite build --config .proof.config.mjs --logLevel error); rm "$G/.proof.config.mjs" "$G/proof_page.html"
mv "$OUT/proof_page.html" "$OUT/index.html"; rm -f "$OUT"/assets/basis_transcoder-*;   # the copy in proof/basis is the one used
 cp -r "$G/public/proof" "$OUT/proof"; cp "$2" "$OUT/poster.jpg"; cp "$R/lab/preview/proof/shim.js" "$OUT/shim.js"
python3 - "$OUT" <<'P'
import base64, json, os, sys
o = sys.argv[1]; size = {}
for d, _, fs in os.walk(o + '/proof'):
    for f in fs:
        p = os.path.join(d, f); size[f] = os.path.getsize(p)
        if f.endswith(('.glb', '.ktx2', '.wasm', '.hdr')): json.dump([{'b64': base64.b64encode(open(p, 'rb').read()).decode()}], open(p + '.json', 'w')); os.remove(p)
for f in [*size]:
    if f.endswith(('.webp', '.jpg')): del size[f]   # these load as pictures, not through fetch
s = open(o + '/shim.js').read(); assert '/*SIZES*/{}' in s; open(o + '/shim.js', 'w').write(s.replace('/*SIZES*/{}', json.dumps(size)))
assert '<script src="shim.js">' in open(o + '/index.html').read()
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

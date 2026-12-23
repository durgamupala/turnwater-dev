#!/usr/bin/env bash
# Builds the private page of the home and the rides: bash lab/preview/build_live.sh <out folder>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir -p "$1"; OUT=$(cd "$1" && pwd); rm -rf "${OUT:?}"/{assets,next,scatter,tex,audio,index.html}
cat > "$G/.live.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, rollupOptions: { input: 'live.html' } } }
C
(cd "$G" && npx vite build --config .live.config.mjs --logLevel warn); rm "$G/.live.config.mjs"; mv "$OUT/live.html" "$OUT/index.html"
mkdir -p "$OUT"/{next,scatter,tex/pbr,audio/music}; cp -r "$G/public/next/home" "$OUT/next/"; for f in tree_small_02 shrub_02 shrub_04; do cp "$G/public/scatter/$f.glb" "$OUT/scatter/"; done
for f in leafy_grass_d leafy_grass_n sparse_grass_d rock_face_03_d; do cp "$G/public/tex/pbr/$f.webp" "$OUT/tex/pbr/"; done; cp "$G/public/audio/music/valley.mp3" "$OUT/audio/music/"
if [ -f "$G/public/invent/now/index.json" ]; then rm -rf "$OUT/invent"; mkdir "$OUT/invent"; cp -r "$G/public/invent/"{now,scans,stuff.json} "$OUT/invent/"; rm -f "$OUT/invent/now/refused.json"; fi   # the newest inventions, seen only with ?inventions
# the page host refuses .glb files: they travel as text, and the few lines below turn them back
python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
o = sys.argv[1]
for f in glob.glob(o + '/**/*.glb', recursive=True): json.dump([{'b64': base64.b64encode(open(f, 'rb').read()).decode()}], open(f + '.json', 'w')); os.remove(f)
s = open(o + '/index.html').read(); shim = '''<script>window.createImageBitmap=undefined;const realFetch=window.fetch.bind(window);window.fetch=async(u,o)=>{const at=String(u?.url??u);if(!/\\.glb$/.test(at))return realFetch(u,o);const r=await realFetch(at+'.json');if(!r.ok)return r;const[{b64}]=await r.json(),s=atob(b64);return new Response(Uint8Array.from(s,c=>c.charCodeAt(0)))}</script>'''
s = s.replace('<title>Home</title>', '<title>A day at home</title><meta name="claude:search" content="A playable first-person 3D day at home: cook breakfast, serve it, eat and drink, then drive a car, a train, ride a horse and fly a small plane, and sleep. Tap the dots to use things and tap the floor to walk.">' + shim)
if not s.lower().startswith('<!doctype'): s = '<!DOCTYPE html>' + s
open(o + '/index.html', 'w').write(s)
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

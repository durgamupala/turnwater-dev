#!/usr/bin/env bash
# Builds the private phone page of the one merged battle (catch and throw plus our own rifles, machine gun and cannon): bash lab/preview/build_arms.sh <out folder>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir -p "$1"; OUT=$(cd "$1" && pwd); rm -rf "${OUT:?}"/{assets,next,scatter,tex,audio,film,basis,*.html,shim.js}
cat > "$G/.arms.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['firefight.html'] } } }
C
(cd "$G" && npx vite build --config .arms.config.mjs --logLevel error); rm "$G/.arms.config.mjs"
mkdir -p "$OUT"/{next/font,tex/pbr,film,basis}; for f in "$G"/public/next/*.{bin,glb,lod,webp}; do if grep -q "$(basename "$f")" "$OUT"/assets/*.js; then cp "$f" "$OUT/next/"; fi; done; cp "$G"/public/next/font/*.woff2 "$OUT/next/font/"
cp "$G"/public/film/trees* "$OUT/film/"; cp "$G"/public/basis/* "$OUT/basis/"
if grep -q 'next/sfx' "$OUT"/assets/*.js; then cp -r "$G/public/next/sfx" "$OUT/next/"; fi
if grep -q "next/arms_sfx" "$OUT"/assets/*.js; then mkdir -p "$OUT/next/arms_sfx"; cp "$G"/public/next/arms_sfx/*.mp3 "$OUT/next/arms_sfx/"; fi
for f in "$G"/public/tex/pbr/*_[dn].webp; do n=$(basename "$f" .webp); if grep -q "$n" "$OUT"/assets/*.js; then cp "$f" "$OUT/tex/pbr/"; fi; done
cp "$R/lab/preview/day_shim.js" "$OUT/shim.js"
python3 - "$OUT" <<'P'
import base64, glob, json, os, re, sys
o = sys.argv[1]
for f in [*glob.glob(o + '/**/*.glb', recursive=True), *glob.glob(o + '/**/*.bin', recursive=True), *glob.glob(o + '/**/*.lod', recursive=True), *glob.glob(o + '/film/*.ktx2'), *glob.glob(o + '/basis/*.wasm')]: json.dump([{'b64': base64.b64encode(open(f, 'rb').read()).decode()}], open(f + '.json', 'w')); os.remove(f)
f = f'{o}/firefight.html'; s = open(f).read(); s = re.sub(r'(<title>)', lambda m: '<script src="shim.js"></script>' + m.group(1), s, count=1); assert 'shim.js' in s; open(f, 'w').write(s if s.lower().startswith('<!doctype') else '<!DOCTYPE html>' + s)
miss = [x for j in glob.glob(o + '/assets/*.js') for x in re.findall(r'''["'`]((?:next|tex|scatter|audio)/[\w/.-]+\.(?:glb|bin|lod|webp|mp3|woff2))''', open(j).read()) if not (os.path.exists(f'{o}/{x}') or os.path.exists(f'{o}/{x}.json'))]
print('missing (ok if only other pages use them):', miss)
open(o + '/index.html', 'w').write('<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no"><title>Firefight</title><meta name="claude:search" content="A one-minute battle on a phone between two rifle lines. Catch the enemy volley when its ring turns green and send it back, tap their line to fire your rifles and their gun to fire your cannon, and stop cavalry charges."><style>html,body{margin:0;height:100%;background:#0b0f15}iframe{border:0;width:100%;height:100%;display:block}#wait{z-index:2;background:#0b0f15}</style></head><body><div id="wait" style="position:fixed;inset:0;display:flex;align-items:center;justify-content:center;color:#cfe3f2;font:600 18px system-ui">Loading the battle…</div><iframe src="firefight.html?day&arms&easy" allow="autoplay; fullscreen"></iframe><script>addEventListener("message",(e)=>{if(e.data&&e.data.day==="ready")document.getElementById("wait").remove()})</script></body></html>')
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

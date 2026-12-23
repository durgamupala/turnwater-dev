#!/usr/bin/env bash
# One page of the square and both fights, sharing one save: bash lab/preview/build_town.sh <new empty out folder> <wall checkout> <street checkout>
# The checkouts are work trees of the two fights' own branches; each is built by its own script into its own folder.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd)
cat > "$G/.town.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['square.html'] } } }
C
(cd "$G" && npx vite build --config .town.config.mjs --logLevel error); rm "$G/.town.config.mjs"
cp -r "$G/public/town" "$OUT/town"; mkdir -p "$OUT/next/font" "$OUT/next/arms_sfx"; cp "$G"/public/next/font/bc{600,800}.woff2 "$OUT/next/font/"
for n in wood_1 wood_2 wood_3 wood_4 metal_1 earth_1 cannon_1 cannon_2 cannon_3 hurrah_1 bell_2; do cp "$G/public/next/arms_sfx/$n.mp3" "$OUT/next/arms_sfx/"; done
cp "$R/lab/preview/town_shell.html" "$OUT/index.html"
if [ -z "${KEEP:-}" ]; then bash "$2/lab/preview/build_battle.sh" "$OUT/wall"
bash "$3/lab/gunfights/build_guns.sh" "$OUT/street"; else cp -r "$KEEP/wall" "$KEEP/street" "$OUT/"; fi  # KEEP=<earlier out> takes the fights from it
python3 - "$OUT" <<'P'
import base64, glob, json, os, re, sys
o = sys.argv[1]
# an artifact takes 256 files at a time: each fight's recordings travel as one file, unpacked by its fetch when the first one is asked for
SND = '<script>(()=>{const real=window.fetch.bind(window);let all;window.fetch=async(u,o)=>{const url=String(u?.url??u),m=/([^?]*\\.mp3)$/.exec(url);if(!m)return real(u,o);all??=real("sounds.json").then((r)=>r.json());const b=(await all)[0][m[1].replace(/^\\.\\//,"")];return b?new Response(Uint8Array.from(atob(b),(c)=>c.charCodeAt(0))):new Response("",{status:404})}})()</script>'
for k in ('wall', 'street'):
    d = f'{o}/{k}'; fs = glob.glob(d + '/**/*.mp3', recursive=True)
    if not fs: continue
    json.dump([{os.path.relpath(f, d): base64.b64encode(open(f, 'rb').read()).decode() for f in fs}], open(d + '/sounds.json', 'w')); [os.remove(f) for f in fs]
    h = open(d + '/index.html').read(); assert '<title>' in h; i = h.index('<title>'); open(d + '/index.html', 'w').write(h[:i] + SND + h[i:])
s = open(o + '/square.html').read(); assert s.lower().startswith('<!doctype')
js = open(glob.glob(o + '/assets/square-*.js')[0]).read(); used = set(re.findall(r'next/[\w/]+\.(?:mp3|woff2)', js + s)); miss = [f for f in used if not os.path.exists(f'{o}/{f}')]; assert not miss, miss
P
du -sh "$OUT"/*; find "$OUT" -type f | wc -l

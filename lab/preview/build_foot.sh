#!/usr/bin/env bash
# The walkable street as one private page: bash lab/preview/build_foot.sh <new empty out folder> <file list>
# The list holds the public files the page asks for, one a line (tests/foot_files.txt; made by watching the page load).
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd); LIST=${2:-$G/tests/foot_files.txt}
cat > "$G/.foot.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: 'foot.html' } } }
C
(cd "$G" && npx vite build --config .foot.config.mjs --logLevel error); rm "$G/.foot.config.mjs"; mv "$OUT/foot.html" "$OUT/index.html"
while read -r f; do mkdir -p "$OUT/$(dirname "$f")"; cp "$G/public/$f" "$OUT/$f"; done < "$LIST"
# the page host refuses .glb and .bin: they travel as text, sounds as one file; the lines below turn them back
python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
o = sys.argv[1]; b = lambda f: base64.b64encode(open(f, 'rb').read()).decode()
for f in glob.glob(o + '/**/*.glb', recursive=True) + glob.glob(o + '/**/*.bin', recursive=True): json.dump([{'b64': b(f)}], open(f + '.json', 'w')); os.remove(f)
fs = glob.glob(o + '/audio/**/*.mp3', recursive=True)
if fs: json.dump([{os.path.relpath(f, o): b(f) for f in fs}], open(o + '/sounds.json', 'w')); [os.remove(f) for f in fs]
SHIM = '''<script>window.createImageBitmap=undefined;(()=>{const real=window.fetch.bind(window),un=(b)=>new Response(Uint8Array.from(atob(b),(c)=>c.charCodeAt(0)));let snd;window.fetch=async(u,o)=>{const at=String(u?.url??u),m=/(audio\\/[^?]*\\.mp3)$/.exec(at);if(m){snd??=real("sounds.json").then((r)=>r.json());const b=(await snd)[0][m[1]];return b?un(b):new Response("",{status:404})}if(!/\\.(glb|bin)$/.test(at))return real(u,o);const r=await real(at+".json");if(!r.ok)return r;const[{b64}]=await r.json();return un(b64)}})()</script>'''
p = o + '/index.html'; s = open(p).read(); i = s.index('</title>') + 8; open(p, 'w').write(s[:i] + '<meta name="claude:search" content="Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.">' + SHIM + s[i:])
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

#!/usr/bin/env bash
# Builds the private page of one whole day (home, ride, the battle at the tower or the bridge, evening, town): bash lab/preview/build_day.sh <out folder>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir -p "$1"; OUT=$(cd "$1" && pwd); rm -rf "${OUT:?}"/{assets,next,scatter,tex,audio,*.html,shim.js}
cat > "$G/.day.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['day.html', 'firefight.html', 'deadstill.html', 'grow.html'] } } }
C
(cd "$G" && npx vite build --config .day.config.mjs --logLevel error); rm "$G/.day.config.mjs"
mkdir -p "$OUT"/{next/font,scatter,tex/pbr,audio/music}; cp -r "$G/public/next/home" "$OUT/next/"; for f in "$G"/public/next/*.{bin,glb,lod,webp}; do if grep -q "$(basename "$f")" "$OUT"/assets/*.js; then cp "$f" "$OUT/next/"; fi; done; cp "$G"/public/next/{jet,car_hero}.lod "$OUT/next/"; cp "$G"/public/next/font/*.woff2 "$OUT/next/font/"
mkdir -p "$OUT"/{film,basis}; cp "$G"/public/film/trees* "$OUT/film/"; cp "$G"/public/basis/* "$OUT/basis/"   # the painted trees and their unpacker
if grep -q 'next/sfx' "$OUT"/assets/*.js; then cp -r "$G/public/next/sfx" "$OUT/next/"; fi
for f in tree_small_02 shrub_02 shrub_04; do cp "$G/public/scatter/$f.glb" "$OUT/scatter/"; done; cp "$G/public/audio/music/valley.mp3" "$OUT/audio/music/"
for f in "$G"/public/tex/pbr/*_[dn].webp; do n=$(basename "$f" .webp); if grep -q "$n" "$OUT"/assets/*.js; then cp "$f" "$OUT/tex/pbr/"; fi; done   # every ground picture the code names
cp "$R/lab/preview/day_shim.js" "$OUT/shim.js"
python3 - "$OUT" "$R/lab/preview/day_shell.html" <<'P'
import base64, glob, json, os, re, sys
o, shell = sys.argv[1:]
for f in [*glob.glob(o + '/**/*.glb', recursive=True), *glob.glob(o + '/**/*.bin', recursive=True), *glob.glob(o + '/**/*.lod', recursive=True), *glob.glob(o + '/film/*.ktx2'), *glob.glob(o + '/basis/*.wasm')]: json.dump([{'b64': base64.b64encode(open(f, 'rb').read()).decode()}], open(f + '.json', 'w')); os.remove(f)
for n in ('day', 'firefight', 'deadstill', 'grow'):
    f = f'{o}/{n}.html'; s = open(f).read(); s = re.sub(r'(<title>)', lambda m: '<script src="shim.js"></script>' + m.group(1), s, count=1); assert 'shim.js' in s; open(f, 'w').write(s if s.lower().startswith('<!doctype') else '<!DOCTYPE html>' + s)
js = lambda n: re.findall(r'assets/[\w.-]+\.js', open(f'{o}/{n}.html').read()); first = set(js('day')); nxt = [f for n in ('firefight', 'grow') for f in js(n) if f not in first] + ['next/army.bin.json', 'next/kit.glb.json']
# the bridge is a second-day part: nothing of it is fetched ahead. view.ts makes the .lod names itself. A missing file fails quietly in the game, so it fails loudly here
miss = [f for j in glob.glob(o + '/assets/*.js') for f in re.findall(r'''["'`]((?:next|tex|scatter|audio)/[\w/.-]+\.(?:glb|bin|lod|webp|mp3|woff2))''', open(j).read()) if not (os.path.exists(f'{o}/{f}') or os.path.exists(f'{o}/{f}.json'))]; assert not miss, miss
s = open(shell).read(); assert '/*NEXT*/' in s; open(o + '/index.html', 'w').write(s.replace('/*NEXT*/', ','.join(json.dumps(x) for x in dict.fromkeys(nxt))))
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

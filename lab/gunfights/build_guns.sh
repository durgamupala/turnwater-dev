#!/usr/bin/env bash
# Builds the private phone page of the gun fight test: bash lab/gunfights/build_guns.sh <out folder>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir -p "$1"; OUT=$(cd "$1" && pwd); rm -rf "${OUT:?}"/{assets,next,scatter,tex,audio,film,basis,*.html,shim.js}
cat > "$G/.guns.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['guns.html'] } } }
C
(cd "$G" && npx vite build --config .guns.config.mjs --logLevel error); rm "$G/.guns.config.mjs"
mkdir -p "$OUT"/{next/font,tex/pbr,film,basis}; for f in "$G"/public/next/*.{bin,glb,lod,webp}; do if grep -q "$(basename "$f")" "$OUT"/assets/*.js; then cp "$f" "$OUT/next/"; fi; done; cp "$G"/public/next/font/*.woff2 "$OUT/next/font/"
if grep -q 'next/sfx' "$OUT"/assets/*.js; then cp -r "$G/public/next/sfx" "$OUT/next/"; fi
if grep -q 'next/arms_sfx' "$OUT"/assets/*.js; then cp -r "$G/public/next/arms_sfx" "$OUT/next/"; fi
mkdir -p "$OUT/ui/kit"; cp "$G"/public/ui/kit/{rifle,mg,gun}.webp "$OUT/ui/kit/"  # the shared weapon pictures
for f in "$G"/public/tex/pbr/*_[dn].webp; do n=$(basename "$f" .webp); if grep -q "$n" "$OUT"/assets/*.js; then cp "$f" "$OUT/tex/pbr/"; fi; done
mkdir -p "$OUT/next/home"; for n in cobble plaster brick slate; do cp "$G"/public/next/home/${n}_[dn].webp "$OUT/next/home/"; done  # named in code by template, so the grep above can't see them
mkdir -p "$OUT/next/plate" "$OUT/proof"; cp "$G"/public/next/plate/* "$OUT/next/plate/"; rm -f "$OUT"/next/plate/walk_[uw].bin; for f in "$G"/public/proof/fx_*.webp; do cp "$f" "$OUT/proof/"; done  # (walk_*: only for ?stay, not in the page) the painted places, the true weapons, smoke and fire
mkdir -p "$OUT/audio/steps"; cp "$G"/public/audio/steps/{steps.json,cobble.mp3,civil.mp3,kit.mp3} "$OUT/audio/steps/"  # boots on the stones
cp "$R/lab/preview/day_shim.js" "$OUT/shim.js"
python3 - "$OUT" <<'P'
import base64, glob, json, os, re, sys
o = sys.argv[1]
for f in [*glob.glob(o + '/**/*.glb', recursive=True), *glob.glob(o + '/**/*.bin', recursive=True), *glob.glob(o + '/**/*.lod', recursive=True), *glob.glob(o + '/film/*.ktx2'), *glob.glob(o + '/basis/*.wasm')]: json.dump([{'b64': base64.b64encode(open(f, 'rb').read()).decode()}], open(f + '.json', 'w')); os.remove(f)
f = f'{o}/guns.html'; s = open(f).read(); s = re.sub(r'(<title>)', lambda m: '<script src="shim.js"></script>' + m.group(1), s, count=1); assert 'shim.js' in s; open(f, 'w').write(s if s.lower().startswith('<!doctype') else '<!DOCTYPE html>' + s)
miss = [x for j in glob.glob(o + '/assets/*.js') for x in re.findall(r'''["'`]((?:next|tex|scatter|audio)/[\w/.-]+\.(?:glb|bin|lod|webp|mp3|woff2))''', open(j).read()) if not (os.path.exists(f'{o}/{x}') or os.path.exists(f'{o}/{x}.json'))]
print('missing (ok if only other pages use them):', miss)
s = open(f).read(); s = s.replace('viewport-fit=cover,', ''); s = re.sub(r'(<title>.*?</title>)', lambda m: m.group(1) + '<meta name="claude:search" content="A street gun fight for a phone, around 1905. Tap enemies to fire a rifle, a machine gun or a cannon, and stop time to send bullets back. Before a fight, build a lookout, barbed wire, a cannon and a soup tent where the enemy comes. Save neighbours, break their cannon, stop wagons or fight in the dark; each win adds something to your town. In the story fight Pia runs home with the radio and you can save only one of two brothers. Then Colonel Osk brings his cannon, you search a hut in his camp, they come for four neighbours by name, and an iron machine gun sweeps the street.">', s, count=1); open(o + '/index.html', 'w').write(s); os.remove(f)
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

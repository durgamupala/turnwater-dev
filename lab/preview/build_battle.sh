#!/usr/bin/env bash
# Builds the private page of the one-minute battle: bash lab/preview/build_battle.sh <new empty out folder>
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd)
sed 's#<script type="module"#<script src="shim.js"></script><script type="module"#' "$G/battle.html" > "$G/battle_page.html"
cat > "$G/.battle.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['battle_page.html'] } } }
C
(cd "$G" && npx vite build --config .battle.config.mjs --logLevel error); rm "$G/.battle.config.mjs" "$G/battle_page.html"
mv "$OUT/battle_page.html" "$OUT/index.html"; rm -f "$OUT"/assets/basis_transcoder-*
python3 - "$OUT" "$G/public" "$R/lab/preview/battle/shim.js" <<'P'
import base64, glob, json, os, re, shutil, sys
o, pub, shim = sys.argv[1:]; size = {}
stage = open(pub + '/../src/battle/stage.ts').read()
want = ['scene.json', 'crowd.json', 'env.hdr', 'sky.jpg', 'fx_steam_a.webp', 'fx_steam_b.webp', 'fx_fire_a.webp', 'fx_fire_b.webp', 'basis/basis_transcoder.js', 'basis/basis_transcoder.wasm']
lists = re.findall(r"await Promise\.all\('([a-z_ ]+)'", stage); assert len(lists) == 3
want += [n + '.glb' for n in lists[0].split()] + [n + '.ktx2' for n in (lists[1] + ' ' + lists[2]).split()]
files = ['proof/' + w for w in want] + [os.path.relpath(f, pub) for d in ('battle/*', 'ui/kit/*', 'next/font/bc600.woff2', 'next/font/bc800.woff2', 'next/arms_sfx/*.mp3', 'audio/steps/steps.json', *(f'audio/steps/{g}.mp3' for g in ('dirt', 'boards', 'civil', 'kit'))) for f in glob.glob(f'{pub}/{d}')]
for f in files:
    b = open(f'{pub}/{f}', 'rb').read(); p = f'{o}/{f}'; os.makedirs(os.path.dirname(p), exist_ok=True)
    if f.endswith(('.glb', '.ktx2', '.wasm', '.hdr', '.bin.json', '.bin')):
        if not f.endswith('.bin'): size[os.path.basename(f)] = len(b)  # the films up the hill come after the start card
        json.dump([{'b64': base64.b64encode(b).decode()}], open(p if p.endswith('.json') else p + '.json', 'w'))
    else: shutil.copy(f'{pub}/{f}', p)
s = open(shim).read(); assert '/*SIZES*/{}' in s; open(o + '/shim.js', 'w').write(s.replace('/*SIZES*/{}', json.dumps(size)))
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

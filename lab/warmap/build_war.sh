#!/usr/bin/env bash
# One page of the valley map and all its fights: bash lab/warmap/build_war.sh <new empty out folder>. FAST=1 keeps the wall and street already in it.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir -p "$1"; OUT=$(cd "$1" && pwd); rm -rf "$OUT"/{assets,war,next,ui,proof,index.html}
cat > "$G/.war.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['war.html'] } } }
C
(cd "$G" && npx vite build --config .war.config.mjs --logLevel error); rm "$G/.war.config.mjs"
mkdir -p "$OUT"/{next/font,ui/kit,proof}; cp -r "$G/public/war" "$OUT/war"; cp "$G"/public/next/font/bc{600,800}.woff2 "$OUT/next/font/"; cp -r "$G/public/next/arms_sfx" "$OUT/next/"; cp "$G"/public/ui/kit/{gun,rifle,mg,guns4}.webp "$OUT/ui/kit/"; cp "$G"/public/proof/fx_{steam,fire}_{a,b}.webp "$OUT/proof/"
if [ -z "${FAST:-}" ]; then rm -rf "$OUT"/{wall,street}; bash "$R/lab/preview/build_battle.sh" "$OUT/wall"; bash "$R/lab/gunfights/build_guns.sh" "$OUT/street"; fi
# the valley only fights in the street and the village: the other grounds and the street's own town stay out
rm -f "$OUT"/street/next/plate/{t_,tw_,town,quay,mill,camp,door,yard}*
python3 - "$OUT" <<'P'
import glob, os, re, sys
o = sys.argv[1]; [f] = glob.glob(o + '/assets/war-*.js'); s = open(f).read()
for a, b in (('battle.html?', 'wall/index.html?'), ('guns.html?', 'street/index.html?')): assert a in s; s = s.replace(a, b)
open(f, 'w').write(s); h = open(o + '/war.html').read().replace('viewport-fit=cover,', '')
h = re.sub(r'(<title>.*?</title>)', lambda m: m.group(1) + '<meta name="claude:search" content="A phone war game around 1905 on one valley seen from above. Drag and pinch to look around, then choose between two places that need you: a gorge bridge with an armoured train, farms, a street, a wall, a clock tower under airships. The place you leave falls and burns on the map. Each fight takes about a minute and is played with taps.">', h, count=1)
open(o + '/index.html', 'w').write(h if h.lower().startswith('<!doctype') else '<!DOCTYPE html>' + h); os.remove(o + '/war.html')
miss = [x for x in set(re.findall(r'''["'`]((?:next|ui|proof|war)/[\w/.-]+\.(?:webp|mp3|woff2|json))''', s + h)) if not os.path.exists(f'{o}/{x}')]; assert not miss, miss
# the wall and the street use the page's own copy of what all three share: fewer files to load and to publish
import shutil
for sub in ('wall', 'street'):
    for d in ['next/arms_sfx/', 'next/font/', 'ui/kit/'] + (['proof/fx_'] if sub == 'street' else []):
        same = glob.glob(f'{o}/{sub}/{d}*')
        if not same: continue
        for x in same:
            top = o + x[len(f'{o}/{sub}'):]
            if os.path.exists(top): assert open(top, 'rb').read() == open(x, 'rb').read(), x
            else: shutil.copy(x, top)
            os.remove(x)
        for x in glob.glob(f'{o}/{sub}/assets/*.js') + [f'{o}/{sub}/index.html']:
            t = open(x).read(); u = re.sub(r'(?<![\w/.])' + d, '../' + d, t)
            if u != t: open(x, 'w').write(u)
P
python3 "$R/lab/preview/squeeze.py" "$OUT"
du -sh "$OUT" "$OUT"/*; find "$OUT" -type f | wc -l; find "$OUT" -size +16M

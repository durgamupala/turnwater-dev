#!/usr/bin/env bash
# One page of the square, both fights and the valley map, sharing one save: bash lab/preview/build_town.sh <new empty out folder>
# All parts live in this checkout; each fight is built by its own script into its own folder, and the valley uses the same two.
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd)
cat > "$G/.town.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['square.html', 'war.html', 'bakery.html', 'kitchen.html', 'planes.html', 'camp.html', 'ship.html', 'tove.html', 'house.html'] } } }
C
(cd "$G" && npx vite build --config .town.config.mjs --logLevel error); rm "$G/.town.config.mjs"
cp -r "$G/public/town" "$OUT/town"; cp -r "$G/public/war" "$OUT/war"; mkdir -p "$OUT"/{next/font,ui/kit,proof}; cp -r "$G/public/next/arms_sfx" "$OUT/next/"; rm -f "$OUT/next/arms_sfx/credits.json"; cp "$G"/public/ui/kit/{gun,rifle,mg,guns4}.webp "$OUT/ui/kit/"; cp "$G"/public/proof/fx_{steam,fire}_{a,b}.webp "$OUT/proof/"; cp "$G"/public/next/font/bc{600,800}.woff2 "$OUT/next/font/"
mkdir -p "$OUT/audio"; cp -r "$G"/public/audio/{movers,steps} "$OUT/audio/"; rm -f "$OUT"/audio/*/[Cc][Rr][Ee][Dd][Ii][Tt][Ss]*
mkdir -p "$OUT/next/plate"; cp "$G"/public/next/plate/door_{u,w}.webp "$OUT/next/plate/"; cp "$R/lab/preview/town_shell.html" "$OUT/index.html"
if [ -z "${KEEP:-}" ]; then bash "$R/lab/preview/build_battle.sh" "$OUT/wall"
bash "$R/lab/gunfights/build_guns.sh" "$OUT/street"; else cp -r "$KEEP/wall" "$KEEP/street" "$OUT/"; fi  # KEEP=<earlier out> takes the fights from it
rm -f "$OUT"/street/next/plate/{town,town_w}{.json,.webp,_s.webp,_z.webp} "$OUT"/street/next/plate/{t,tw}_*.webp  # the street's own old town: here the square is the town (home() in guns.ts), nobody sees it
python3 - "$OUT" <<'P'
import base64, glob, json, os, re, sys
o = sys.argv[1]
# an artifact takes 256 files at a time: each fight's recordings travel as one file, unpacked by its fetch when the first one is asked for
SND = '<script>(()=>{const real=window.fetch.bind(window);let all;window.fetch=async(u,o)=>{const url=String(u?.url??u),m=/([^?]*\\.mp3)$/.exec(url);if(!m)return real(u,o);all??=real("sounds.json").then((r)=>r.json());const b=(await all)[0][m[1].replace(/^\\.\\//,"")];return b?new Response(Uint8Array.from(atob(b),(c)=>c.charCodeAt(0))):new Response("",{status:404})}})()</script>'
[w] = glob.glob(o + '/assets/war-*.js'); t = open(w).read()
for a, b in (('battle.html?', 'wall/index.html?'), ('guns.html?', 'street/index.html?')): assert a in t; t = t.replace(a, b)
open(w, 'w').write(t)
for k in ('', 'wall', 'street'):
    d = f'{o}/{k}'.rstrip('/'); fs = glob.glob(d + '/next/**/*.mp3', recursive=True) + (glob.glob(d + '/audio/**/*.mp3', recursive=True) if k else [])
    if not fs: continue
    json.dump([{os.path.relpath(f, d): base64.b64encode(open(f, 'rb').read()).decode() for f in fs}], open(d + '/sounds.json', 'w')); [os.remove(f) for f in fs]
    for p in (['index.html'] if k else ['square.html', 'war.html', 'bakery.html', 'planes.html', 'camp.html', 'ship.html', 'tove.html', 'house.html']): h = open(f'{d}/{p}').read(); assert '<title>' in h; i = h.index('<title>'); open(f'{d}/{p}', 'w').write(h[:i] + SND + h[i:])
s = open(o + '/square.html').read(); assert s.lower().startswith('<!doctype')
js = open(glob.glob(o + '/assets/square-*.js')[0]).read(); js += t + open(o + '/war.html').read(); have = json.load(open(o + '/sounds.json'))[0]; used = set(re.findall(r'''(?<![\w/.])(?:next|ui|proof|war)/[\w/.-]+\.(?:mp3|woff2|webp|json)''', js + s)); miss = [f for f in used if f not in have and not os.path.exists(f'{o}/{f}')]; assert not miss, miss
P
# engines and footsteps (src/audio): one file each, unpacked by their fetch when a fight first asks
python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
o = sys.argv[1]; SHIM = '<script>(()=>{const real=window.fetch.bind(window),all={};window.fetch=async(u,q)=>{const m=/(^|\\/)audio\\/(movers|steps)\\/([^?\\/]*\\.mp3)$/.exec(String(u?.url??u));if(!m)return real(u,q);const j=await(all[m[2]]??=real(`audio/${m[2]}.json`).then((r)=>r.json())),b=j[0][m[3]];return b?new Response(Uint8Array.from(atob(b),(c)=>c.charCodeAt(0))):new Response("",{status:404})}})()</script>'
for k in ('movers', 'steps'):
    fs = sorted(glob.glob(f'{o}/audio/{k}/*.mp3')); json.dump([{os.path.basename(f): base64.b64encode(open(f, 'rb').read()).decode() for f in fs}], open(f'{o}/audio/{k}.json', 'w')); [os.remove(f) for f in fs]
for p in ('war', 'planes', 'camp', 'ship'): h = open(f'{o}/{p}.html').read(); i = h.index('</title>') + 8; open(f'{o}/{p}.html', 'w').write(h[:i] + SHIM + h[i:])
P
# what the fights and the square share lies in the page once: a phone loads it once
python3 - "$OUT" <<'P'
import glob, os, re, sys
o = sys.argv[1]
for k in ('wall', 'street'):
    d = f'{o}/{k}'; pages = glob.glob(d + '/assets/*.js') + [d + '/index.html']; text = {p: open(p).read() for p in pages}; gone = []
    for f in sorted(glob.glob(d + '/proof/fx_*.webp') + glob.glob(d + '/next/font/*.woff2') + glob.glob(d + '/ui/kit/*.webp') + [d + '/sounds.json']):
        r = os.path.relpath(f, d); top = f'{o}/{r}'
        if not os.path.exists(top) or open(top, 'rb').read() != open(f, 'rb').read(): continue
        n = os.path.basename(r); full = re.compile(r'(?<![\w/.])' + re.escape(r)); part = re.compile(r'(?<=["\'`])' + re.escape(n)); hits = 0
        for p in pages:
            t, a = full.subn('../' + r, text[p]); b = 0
            if not a and r.startswith('proof/'): t, b = part.subn('../../proof/' + n, t)  # the page puts "proof/" before the name itself
            text[p] = t; hits += a + b
        if hits: os.remove(f); gone.append(r)
    # names that a page puts together itself: only when every file of the group is shared
    for g in ('proof/fx_', 'ui/kit/'):
        fs = [os.path.relpath(f, d) for f in glob.glob(f'{d}/{g}*')]; ok = fs and all(os.path.exists(f'{o}/{r}') and open(f'{o}/{r}', 'rb').read() == open(f'{d}/{r}', 'rb').read() for r in fs)
        if ok and any(re.search(r'(?<=["\'`])' + g + r'(?=["\'`$])', t) for t in text.values()):
            for p in pages: text[p] = re.sub(r'(?<=["\'`])' + g, '../' + g, text[p])
            for r in fs: os.remove(f'{d}/{r}'); gone.append(r)
    for p in pages: open(p, 'w').write(text[p])
    print(k, 'shares', len(gone), 'files:', ' '.join(gone))
P
# SCORE: the music, played by the outer page (src/audio/score.ts): its engine as score.js, its files packed by phrase like sounds.json (an artifact
# serves text; each phrase's pack is fetched when that phrase may come next), the stingers in one pack, score.json told where each file went
(cd "$G" && npx rolldown src/audio/score.ts --format iife --name TownScore --minify -o "$OUT/score.js" >/dev/null)
python3 - "$OUT" "$G/public/audio/score" <<'P'
import base64, json, os, sys
o, src = sys.argv[1], sys.argv[2]; M = json.load(open(src + '/score.json')); os.makedirs(o + '/audio/score', exist_ok=True); M['pack'] = {}
packs = {f'{g}_{k}.json': sorted({f for fs in S['stems'].values() for f in fs}) for g, G in M['groups'].items() for k, S in G['sections'].items()}
packs['war_sting.json'] = [s['file'] for s in M['stingers'].values()]
for p, fs in packs.items():
    json.dump({f: base64.b64encode(open(f'{src}/{f}', 'rb').read()).decode() for f in fs}, open(f'{o}/audio/score/{p}', 'w')); M['pack'].update({f: p for f in fs})
json.dump(M, open(o + '/audio/score/score.json', 'w'))
P
python3 "$R/lab/preview/pack_kitchen.py" "$OUT"
python3 "$R/lab/preview/pack_planes.py" "$OUT"
python3 "$R/lab/preview/squeeze.py" "$OUT"
# a page may hold 512 files: the shade picture of every painted place travels inside its .json (Plate.load in gunplate.ts)
python3 - "$OUT" <<'P'
import base64, glob, json, os, re, sys
o = sys.argv[1]; n = 0
for d in ('war', 'street/next/plate'):
    for s in glob.glob(f'{o}/{d}/*_s.webp'):
        j = s[:-7] + '.json'
        if not os.path.exists(j): continue
        i = json.load(open(j)); assert 'shade' in i, j
        i['shadePic'] = 'data:image/webp;base64,' + base64.b64encode(open(s, 'rb').read()).decode(); json.dump(i, open(j, 'w'), separators=(',', ':')); os.remove(s); n += 1
# every place but the first day's street (way*, street) carries its depth there too
for s in glob.glob(f'{o}/street/next/plate/*_z.webp') + glob.glob(f'{o}/war/*_z.webp'):
    j = s[:-7] + '.json'
    if not os.path.exists(j) or re.match(r'(way\d|street)(_w)?_z', os.path.basename(s)): continue
    i = json.load(open(j)); i['depthPic'] = 'data:image/webp;base64,' + base64.b64encode(open(s, 'rb').read()).decode(); json.dump(i, open(j, 'w'), separators=(',', ':')); os.remove(s); n += 1
print('pictures packed into .json:', n)
P
# pause, settings, the save's spare copies (src/basics): hold.js runs before anything else in every page of the game, menu.js in the outer one
(cd "$G" && npx rolldown src/basics/hold.ts --format iife --name TownHold --minify -o "$OUT/hold.js" >/dev/null && npx rolldown src/basics/menu.ts --format iife --name TownMenu --minify -o "$OUT/menu.js" >/dev/null); cp "$R/lab/preview/icon.png" "$OUT/icon.png"
python3 - "$OUT" <<'P'
import glob, os, re, sys
o = sys.argv[1]
for f in glob.glob(o + '/*.html') + glob.glob(o + '/*/index.html'):
    if f == o + '/index.html': continue
    h = open(f).read(); m = re.search(r'<meta charset="?utf-8"?\s*/?>', h, re.I) or re.search(r'<head>', h, re.I); assert m, f; up = '../' if os.path.dirname(f) != o else ''
    h = h[:m.end()] + f'<script src="{up}hold.js"></script>' + h[m.end():]; assert h.count('<script', 0, h.index('hold.js')) == 1, f; open(f, 'w').write(h)
P
du -sh "$OUT"/*; find "$OUT" -type f | wc -l

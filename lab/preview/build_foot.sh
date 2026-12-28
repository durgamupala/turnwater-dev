#!/usr/bin/env bash
# The walkable street as one private page: bash lab/preview/build_foot.sh <new empty out folder> <file list>
# The list holds the public files the page asks for, one a line (tests/foot_files.txt; made by watching the page load).
set -euo pipefail
R=$(cd "$(dirname "$0")/../.." && pwd); G=$R/game; mkdir "$1"; OUT=$(cd "$1" && pwd); LIST=${2:-$G/tests/foot_files.txt}; KIND=${3:-town}   # "sample" = the short story from the shell to the last film
cat > "$G/.foot.config.mjs" <<C
export default { base: './', publicDir: false, build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$OUT', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: 'foot.html', output: { entryFileNames: 'assets/foot.js', chunkFileNames: 'assets/[name].js' } } } }
C
(cd "$G" && npx vite build --config .foot.config.mjs --logLevel error); rm "$G/.foot.config.mjs"; mv "$OUT/foot.html" "$OUT/index.html"; rm -f "${OUT:?}"/assets/basis_transcoder-*
while read -r f; do mkdir -p "$OUT/$(dirname "$f")"; cp "$G/public/$f" "$OUT/$f"; done < <(if [ "$KIND" = sample ]; then grep -v "^foot/\(train\|bridge\|bags/more\)/" "$LIST"; else cat "$LIST"; fi)
if [ "$KIND" = sample ]; then # what this story never shows, and small versions of the pictures for later places: the full ones come while you play (src/foot/late.ts)
  rm -f "$OUT"/next/home/era4_locomotive.glb "$OUT"/next/m_heavy.* "$OUT"/next/m_young.* "$OUT"/next/w_young.* "$OUT"/next/sol_c.bin "$OUT"/next/sol05.webp
  while read -r f k; do [ -f "$OUT/$f" ] || { echo "no $f"; exit 1; }; mkdir -p "$OUT/full/$(dirname "$f")"; mv "$OUT/$f" "$OUT/full/$f"; node "$R/lab/preview/mips.mjs" "$OUT/full/$f" "$OUT/$f" "$k"; done < "$R/lab/preview/late.txt"
fi
SMALLP="$R/game/small"; if [ "$KIND" = sample ]; then # pictures packed for the graphics chip (tools/game/small_pictures.mjs) in place of ordinary ones
  : > "$OUT/.small"; while read -r f; do o="$OUT/$f"; if [ "${f##*.}" = glb ]; then [ -f "$o" ] && cp "$SMALLP/$f" "$o" || true; elif [ -f "$OUT/${f%ktx2}webp" ]; then cp "$SMALLP/$f" "$o"; rm "$OUT/${f%ktx2}webp"; echo "${f%ktx2}webp" >> "$OUT/.small"; fi; done < <(cd "$SMALLP" && find . -type f \( -name '*.glb' -o -name '*.ktx2' \) | cut -c3- | sort)
fi
if [ "$KIND" = sample ]; then sed -i "s/<html lang=\"en\">/<html lang=\"en\" data-sample>/" "$OUT/index.html"; fi
# the page host refuses .glb and .bin: they travel as text, sounds as one file; the lines below turn them back
SHIMJS="$R/lab/preview/foot_shim.js" LATE="$R/lab/preview/late.txt" python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
sample = os.path.isdir(sys.argv[1] + '/full'); late = [l.split()[0] for l in open(os.environ['LATE'])] if sample else []
o = sys.argv[1]; b = lambda f: base64.b64encode(open(f, 'rb').read()).decode()
packs = {'home': [], 'props': [], 'town': [], 'people': [], 'men': [], 'street': [], 'stones': [], 'rooms': [], 'houses': []}; where = {}
# packs that come while you play: the men, the two people, the full pictures in the order of late.txt, about 2 MB each
FIGHT = ('next/film_a.bin', 'next/film_b.bin', 'next/film_c.bin', 'next/film_moves.bin'); PEOPLE = ('foot/bram3.glb', 'foot/senior.glb', 'foot/pia.glb', 'foot/tove.glb'); after = {}; size = 0; no = 0
# not needed for the first picture: they come right after it (firstIn in foot_shim.js), the sacks first: the last step of the start waits for them
SOON = ('foot/bags/', 'foot/blast_', 'next/film_', 'foot/bakery/light_')
if sample:
    packs.update({'fight': [], 'folk': [], 'soon': []})
    for n in late:
        s = os.path.getsize(f'{o}/full/{n}')
        if not no or size + s > 2.4e6: no += 1; size = 0; packs[f'full{no}'] = []
        size += s; after['full/' + n] = f'full{no}'
for f in sorted(set(glob.glob(o + '/**/*.glb', recursive=True) + glob.glob(o + '/**/*.bin', recursive=True) + glob.glob(o + '/**/*.ktx2', recursive=True) + glob.glob(o + '/audio/steps/*.json') + glob.glob(o + '/street/*') + [f for f in glob.glob(o + '/street_deep/*') if not f.endswith('.webp')] + glob.glob(o + '/basis/*'))):
    r = os.path.relpath(f, o); k = after[r] if r in after else 'fight' if sample and r in FIGHT else 'folk' if sample and r in PEOPLE else 'soon' if sample and r.startswith(SOON) else 'rooms' if r.startswith(('foot/bakery/', 'foot/train/', 'foot/bridge/')) else 'stones' if r.endswith('detail.ktx2') else 'houses' if r.startswith('street_deep/') else 'street' if r.startswith('street/') or r.startswith('basis/') else 'men' if r.startswith('next/man_') or r.startswith('next/sol_') else 'home' if r.startswith('next/home') else 'props' if r.startswith('foot/p_') else 'town' if r.startswith('foot/town') or r.endswith('shade.bin') else 'people'; packs[k].append(f); where[r] = k
# a pack is one line of text: each file as base64, one after the other. places = [name, letters, bytes] in their order: the page turns the text into files while it comes in and keeps no text
places = {}
if sample: packs['soon'].sort(key=lambda f: next(i for i, s in enumerate(SOON) if os.path.relpath(f, o).startswith(s)))
for k, fs in packs.items():
    places[k] = []
    with open(f'{o}/{k}.json', 'w') as h:
        h.write('"')
        for f in fs: x = b(f); h.write(x); places[k].append([os.path.relpath(f, o), len(x), os.path.getsize(f)])
        h.write('"')
    [os.remove(f) for f in fs]
small = open(o + '/.small').read().split() if os.path.exists(o + '/.small') else []
if os.path.exists(o + '/.small'): os.remove(o + '/.small')
for d, _, x in os.walk(o, topdown=False):
    if not os.listdir(d): os.rmdir(d)
fs = glob.glob(o + '/audio/**/*.mp3', recursive=True) + glob.glob(o + '/next/arms_sfx/*.mp3')
if fs: # the long music by itself, so that a door is heard at once
    long = [f for f in fs if os.path.getsize(f) > 1e6]
    for i, f in enumerate(long): json.dump([{os.path.relpath(f, o): b(f)}], open(o + f'/music{i + 1}.json', 'w'))
    songs = {os.path.relpath(f, o): f'music{i + 1}.json' for i, f in enumerate(long)}; talk = [f for f in fs if '/audio/voice/' in f]; songs.update({os.path.relpath(f, o): 'voice.json' for f in talk}); json.dump([{os.path.relpath(f, o): b(f) for f in talk}], open(o + '/voice.json', 'w')); json.dump([{os.path.relpath(f, o): b(f) for f in fs if f not in long and f not in talk}], open(o + '/sounds.json', 'w'))
    [os.remove(f) for f in fs]
SHIM = '<script>' + open(os.environ['SHIMJS']).read() + '</script>'
p = o + '/index.html'; s = open(p).read(); i = s.index('</title>') + 8; open(p, 'w').write(s[:i] + '<meta name="claude:search" content="Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.">' + SHIM.replace('%%', json.dumps(late)).replace('$$', json.dumps(small)).replace('&&', json.dumps(songs if fs else {}), 1).replace('@@', json.dumps(places)).replace('##', str(sum(os.path.getsize(f'{o}/{k}.json') for k in packs if k not in ('soon', 'fight', 'folk') and not k.startswith('full')))) + s[i:])
if os.path.exists(p) and 'data-sample' in open(p).read(): s = open(p).read().replace('Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.', 'Hearthlow: a short playable 3D story in an animated-film look. Walk an old street, stop a shell, win one short fight, take a loaf from the baker and see what is still there in the morning. Played with two thumbs on a phone.'); open(p, 'w').write(s)
P
mkdir "$OUT/k3"; for f in "$OUT"/*.json; do mv "$f" "$OUT/k3/"; done; mkdir "$OUT/k2"; for f in full1 full2 full5 full6 full7 full8 music1 props stones town men; do mv "$OUT/k3/$f.json" "$OUT/k2/"; done; mkdir "$OUT/k4"; mv "$OUT/k3/home.json" "$OUT/k4/"; mkdir "$OUT/k7"; mv "$OUT/k3/rooms.json" "$OUT/k7/"; mkdir "$OUT/k10"; mv "$OUT/k3/people.json" "$OUT/k10/"; mkdir "$OUT/k11"; mv "$OUT/k3/sounds.json" "$OUT/k11/"; mkdir "$OUT/k12"; mv "$OUT/k3/voice.json" "$OUT/k3/houses.json" "$OUT/k12/"; mkdir "$OUT/k8"; mv "$OUT/k3/soon.json" "$OUT/k8/"; mkdir "$OUT/k5"; mv "$OUT/k3/folk.json" "$OUT/k5/" # the same list as IN in foot_shim.js; k2 and k3 must be byte for byte what the page has; in a folder of their own: a new form of the packs can lie beside the old one while the page is being changed
[ "$KIND" = sample ] && cp -r "$G/public/lang" "$OUT/lang" # the other languages (lab/lang/make.py): only the chosen one is ever fetched
du -sh "$OUT"; find "$OUT" -type f | wc -l

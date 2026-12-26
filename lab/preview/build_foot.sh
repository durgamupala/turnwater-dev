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
if [ "$KIND" = sample ]; then sed -i "s/<html lang=\"en\">/<html lang=\"en\" data-sample>/" "$OUT/index.html"; fi
# the page host refuses .glb and .bin: they travel as text, sounds as one file; the lines below turn them back
LATE="$R/lab/preview/late.txt" python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
sample = os.path.isdir(sys.argv[1] + '/full'); late = [l.split()[0] for l in open(os.environ['LATE'])] if sample else []
o = sys.argv[1]; b = lambda f: base64.b64encode(open(f, 'rb').read()).decode()
packs = {'home': [], 'props': [], 'town': [], 'people': [], 'men': [], 'street': [], 'stones': [], 'rooms': [], 'houses': []}; where = {}
# packs that come while you play: the men, the two people, the full pictures in the order of late.txt, about 2 MB each
FIGHT = ('next/film_a.bin', 'next/film_b.bin', 'next/film_c.bin', 'next/film_moves.bin'); PEOPLE = ('foot/bram3.glb', 'foot/senior.glb'); after = {}; size = 0; no = 0
if sample:
    packs.update({'fight': [], 'folk': []})
    for n in late:
        s = os.path.getsize(f'{o}/full/{n}')
        if not no or size + s > 2.4e6: no += 1; size = 0; packs[f'full{no}'] = []
        size += s; after['full/' + n] = f'full{no}'
for f in sorted(set(glob.glob(o + '/**/*.glb', recursive=True) + glob.glob(o + '/**/*.bin', recursive=True) + glob.glob(o + '/foot/**/*.ktx2', recursive=True) + glob.glob(o + '/full/**/*.ktx2', recursive=True) + glob.glob(o + '/audio/steps/*.json') + glob.glob(o + '/street/*') + [f for f in glob.glob(o + '/street_deep/*') if not f.endswith('.webp')] + glob.glob(o + '/basis/*'))):
    r = os.path.relpath(f, o); k = after[r] if r in after else 'fight' if sample and r in FIGHT else 'folk' if sample and r in PEOPLE else 'rooms' if r.startswith(('foot/bakery/', 'foot/train/', 'foot/bridge/')) else 'stones' if r.endswith('detail.ktx2') else 'houses' if r.startswith('street_deep/') else 'street' if r.startswith('street/') or r.startswith('basis/') else 'men' if r.startswith('next/man_') or r.startswith('next/sol_') else 'home' if r.startswith('next/home') else 'props' if r.startswith('foot/p_') else 'town' if r.startswith('foot/town') or r.endswith('shade.bin') else 'people'; packs[k].append(f); where[r] = k
for k, fs in packs.items(): json.dump([{'name': os.path.relpath(f, o), 'b64': b(f)} for f in fs], open(f'{o}/{k}.json', 'w')); [os.remove(f) for f in fs]
for d, _, x in os.walk(o, topdown=False):
    if not os.listdir(d): os.rmdir(d)
fs = glob.glob(o + '/audio/**/*.mp3', recursive=True) + glob.glob(o + '/next/arms_sfx/*.mp3')
if fs: # the long music by itself, so that a door is heard at once
    long = [f for f in fs if os.path.getsize(f) > 1e6]
    for i, f in enumerate(long): json.dump([{os.path.relpath(f, o): b(f)}], open(o + f'/music{i + 1}.json', 'w'))
    songs = {os.path.relpath(f, o): f'music{i + 1}.json' for i, f in enumerate(long)}; json.dump([{os.path.relpath(f, o): b(f) for f in fs if f not in long}], open(o + '/sounds.json', 'w'))
    [os.remove(f) for f in fs]
SHIM = '''<script>window.createImageBitmap=undefined;(()=>{const real=window.fetch.bind(window),un=(b)=>{if(Uint8Array.fromBase64)return new Response(Uint8Array.fromBase64(b));const s=atob(b),a=new Uint8Array(s.length);for(let i=0;i<a.length;i++)a[i]=s.charCodeAt(i);return new Response(a)};window.__late=%%;const SONGS=&&,WHERE=@@,packs={},N=window.__bytes={got:0,all:##};/* counted as it comes in; a line that breaks off is picked up again */const whole=async(f,count)=>{for(let i=0;;i++){let n=0;try{const r=await real(f);if(!r.ok)throw Error('pack '+f);if(!r.body)return await r.json();const d=r.body.getReader(),t=new TextDecoder(),s=[];for(;;){let timer;const q=await Promise.race([d.read(),new Promise((_,no)=>{timer=setTimeout(()=>no(Error('silent')),25000)})]);clearTimeout(timer);if(q.done)break;n+=q.value.length;if(count)N.got+=q.value.length;s.push(t.decode(q.value,{stream:true}))}s.push(t.decode());return JSON.parse(s.join(''))}catch(e){if(count)N.got-=n;if(i>5)throw e;await new Promise((y)=>setTimeout(y,800*(i+1)))}}};const snd={},LATER=/^(fight|folk|full\\d+)$/;window.fetch=async(u,o)=>{const at=String(u?.url??u),m=/((?:audio|next\\/arms_sfx)\\/[^?]*\\.mp3)$/.exec(at);if(m){const f=SONGS[m[1]]??"sounds.json",b=(await(snd[f]??=whole(f)))[0][m[1]];return b?un(b):new Response("",{status:404})}const k=Object.keys(WHERE).find((r)=>at===r||at.endsWith('/'+r));if(!k)return real(u,o);const w=WHERE[k],late=LATER.test(w),L=packs[w]??=whole(w+'.json',!late).catch((e)=>{delete packs[w];throw e});const l=await L,i=l.findIndex((x)=>x.name===k),r=un(l[i].b64);if(late){/* asked for once: its text need not stay */l.asked=(l.asked??new Set).add(k);if(l.asked.size===l.length)delete packs[w]}return r}})()</script>'''
p = o + '/index.html'; s = open(p).read(); i = s.index('</title>') + 8; open(p, 'w').write(s[:i] + '<meta name="claude:search" content="Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.">' + SHIM.replace('%%', json.dumps(late)).replace('&&', json.dumps(songs if fs else {}), 1).replace('@@', json.dumps(dict(sorted(where.items(), key=lambda q: not q[0].startswith('full/'))))).replace('##', str(sum(os.path.getsize(f'{o}/{k}.json') for k in packs if k not in ('fight', 'folk') and not k.startswith('full')))) + s[i:])
if os.path.exists(p) and 'data-sample' in open(p).read(): s = open(p).read().replace('Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.', 'Hearthlow: a short playable 3D story in an animated-film look. Walk an old street, stop a shell, win one short fight, take a loaf from the baker and see what is still there in the morning. Played with two thumbs on a phone.'); open(p, 'w').write(s)
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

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
if [ "$KIND" = sample ]; then sed -i "s/<html lang=\"en\">/<html lang=\"en\" data-sample>/" "$OUT/index.html"; fi
# the page host refuses .glb and .bin: they travel as text, sounds as one file; the lines below turn them back
python3 - "$OUT" <<'P'
import base64, glob, json, os, sys
o = sys.argv[1]; b = lambda f: base64.b64encode(open(f, 'rb').read()).decode()
packs = {'home': [], 'props': [], 'town': [], 'people': [], 'men': [], 'street': [], 'stones': [], 'rooms': [], 'houses': []}; where = {}
for f in sorted(set(glob.glob(o + '/**/*.glb', recursive=True) + glob.glob(o + '/**/*.bin', recursive=True) + glob.glob(o + '/foot/**/*.ktx2', recursive=True) + glob.glob(o + '/audio/steps/*.json') + glob.glob(o + '/street/*') + [f for f in glob.glob(o + '/street_deep/*') if not f.endswith('.webp')] + glob.glob(o + '/basis/*'))):
    r = os.path.relpath(f, o); k = 'rooms' if r.startswith(('foot/bakery/', 'foot/train/', 'foot/bridge/')) else 'stones' if r.endswith('detail.ktx2') else 'houses' if r.startswith('street_deep/') else 'street' if r.startswith('street/') or r.startswith('basis/') else 'men' if r.startswith('next/man_') or r.startswith('next/sol_') else 'home' if r.startswith('next/home') else 'props' if r.startswith('foot/p_') else 'town' if r.startswith('foot/town') or r.endswith('shade.bin') else 'people'; packs[k].append(f); where[r] = k
for k, fs in packs.items(): json.dump([{'name': os.path.relpath(f, o), 'b64': b(f)} for f in fs], open(f'{o}/{k}.json', 'w')); [os.remove(f) for f in fs]
for d, _, x in os.walk(o, topdown=False):
    if not os.listdir(d): os.rmdir(d)
fs = glob.glob(o + '/audio/**/*.mp3', recursive=True) + glob.glob(o + '/next/arms_sfx/*.mp3')
if fs: json.dump([{os.path.relpath(f, o): b(f) for f in fs}], open(o + '/sounds.json', 'w')); [os.remove(f) for f in fs]
SHIM = '''<script>window.createImageBitmap=undefined;(()=>{const real=window.fetch.bind(window),un=(b)=>new Response(Uint8Array.from(atob(b),(c)=>c.charCodeAt(0)));const WHERE=@@,packs={},N=window.__bytes={got:0,all:##};/* counted as it comes in; a line that breaks off is picked up again */const whole=async(f)=>{for(let i=0;;i++){let n=0;try{const r=await real(f);if(!r.ok)throw Error('pack '+f);if(!r.body)return await r.json();const d=r.body.getReader(),t=new TextDecoder(),s=[];for(;;){let timer;const q=await Promise.race([d.read(),new Promise((_,no)=>{timer=setTimeout(()=>no(Error('silent')),25000)})]);clearTimeout(timer);if(q.done)break;n+=q.value.length;N.got+=q.value.length;s.push(t.decode(q.value,{stream:true}))}s.push(t.decode());return JSON.parse(s.join(''))}catch(e){N.got-=n;if(i>5)throw e;await new Promise((y)=>setTimeout(y,800*(i+1)))}}};let snd;window.fetch=async(u,o)=>{const at=String(u?.url??u),m=/((?:audio|next\\/arms_sfx)\\/[^?]*\\.mp3)$/.exec(at);if(m){snd??=real("sounds.json").then((r)=>r.json());const b=(await snd)[0][m[1]];return b?un(b):new Response("",{status:404})}const k=Object.keys(WHERE).find((r)=>at===r||at.endsWith('/'+r));if(!k)return real(u,o);const w=WHERE[k],L=packs[w]??=whole(w+'.json');return un((await L).find((x)=>x.name===k).b64)}})()</script>'''
p = o + '/index.html'; s = open(p).read(); i = s.index('</title>') + 8; open(p, 'w').write(s[:i] + '<meta name="claude:search" content="Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.">' + SHIM.replace('@@', json.dumps(where)).replace('##', str(sum(os.path.getsize(f'{o}/{k}.json') for k in packs))) + s[i:])
if os.path.exists(p) and 'data-sample' in open(p).read(): s = open(p).read().replace('Hearthlow: a playable 3D street you walk freely, with a house to enter and things to use.', 'Hearthlow: a short playable 3D story in an animated-film look. Walk an old street, stop a shell, win one short fight, take a loaf from the baker and see what is still there in the morning. Played with two thumbs on a phone.'); open(p, 'w').write(s)
P
du -sh "$OUT"; find "$OUT" -type f | wc -l

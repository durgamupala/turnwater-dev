#!/bin/bash
# The new game's first piece as a folder for its private page: bash lab/first/pack.sh NEW_EMPTY_FOLDER . The host refuses .glb and .bin, so files travel as text (base85) in packs.
# files.txt = every file the page asks for (lab/first/files.txt); SMALL = pictures that travel without their largest size.
set -e; H=$(cd "$(dirname "$0")" && pwd); mkdir -p "$1"; OUT=$(cd "$1" && pwd); [ -z "$(ls -A "$OUT")" ] || { echo "$OUT is not empty"; exit 1; }; cd "$H/../.."; T=$(mktemp -d); npx rolldown src/first/main.ts --format iife --platform browser --minify --no-codeSplitting -o $T/p.js >$T/log 2>&1 || { cat $T/log; exit 1; }
python3 - "$T/p.js" "$OUT" "$H" <<'P'
import sys, os, json, gzip, hashlib, re, numpy as np
js, out, here = sys.argv[1:4]; sys.path.insert(0, here); from smaller import smaller
SMALL = {f'foot/things/{n}.ktx2' for n in ('counter_col', 'counter_nor', 'breads_nor', 'given_col', 'given_nor', 'cloths_col', 'cloths_nor', 'wicker_nor')} | {'foot/bakery/thing_col.ktx2', 'foot/bakery/tiles_nr.ktx2', 'foot/things/breads_col.ktx2', 'street_deep/far_light.ktx2', 'street_deep/far2_light.ktx2'}
ABC = np.frombuffer(b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~', np.uint8)
def b85(b, fold):
    pad = -len(b) % 4; v = np.frombuffer(b + bytes(pad), '>u4').astype(np.uint64); o = np.empty((len(v), 5), np.uint8)
    for k in range(4, -1, -1): o[:, k] = ABC[v % 85]; v = v // 85
    return str(pad + 4 * fold) + o.tobytes().decode('ascii')
LESS = {'foot/bakery/light_upper.webp': 256, 'foot/bakery/light_ground.webp': 1024, 'foot/bakery/light_outside.webp': 1024, 'foot/bags/folds.webp': 1024, 'next/home/fire.webp': 1200} # pictures for the browser itself: width they travel with
def shrink(f):
    from PIL import Image; import io
    i = Image.open('public/' + f); w = LESS[f]; o = io.BytesIO(); i.resize((w, round(i.height * w / i.width)), Image.LANCZOS).save(o, 'WEBP', quality=88, method=6); return o.getvalue()
def text(f):
    b = shrink(f) if f in LESS else open('public/' + f, 'rb').read(); b = smaller(b) if f in SMALL else b; z = gzip.compress(b, 9, mtime=0); return b85(z, 1) if len(z) < 0.92 * len(b) else b85(b, 0)
read = lambda q: [l.strip() for l in open(q) if l.strip()]
def pack(L):
    packs, now, size = [], {}, 0
    for f in L:
        t = text(f)
        if now and size + len(t) > 3.2e6: packs.append(now); now, size = {}, 0
        now[f] = t; size += len(t)
    return packs + ([now] if now else [])
# a later mission: its sounds and movements are needed at the start, everything else travels in packs of its own
L = read(here + '/files.txt'); own = {}; early = []; keep = set()
for q in sorted(d for d in os.listdir(here) if re.fullmatch('m[0-9]+', d) and os.path.exists(f'{here}/{d}/files.txt')):
    keep |= {f for f in read(f'{here}/{q}/files.txt') if not f.endswith('.mp3')}; m = [f for f in dict.fromkeys(read(f'{here}/{q}/files.txt')) if f not in L and f not in early]; early += [f for f in m if f.endswith(('.mp3', '.bin'))]; own[q[1:]] = [f for f in m if not f.endswith(('.mp3', '.bin'))]
packs = pack(L) + pack(early); late = {}; os.makedirs(out + '/p'); W, S = {}, {}; seen = set()
for m, l in own.items(): l = [f for f in l if f not in seen]; seen |= set(l); late[m] = pack(l)
where = {}
for p, m in [(p, None) for p in packs] + [(p, m) for m, l in late.items() for p in l]:
    t = json.dumps(p); n = hashlib.sha1(t.encode()).hexdigest()[:10]; open(f'{out}/p/{n}.json', 'w').write(t); S[n] = len(t)
    for f in p: W[f] = n
    if m: where.setdefault(m, []).append(n)
# a mission that uses something of an earlier one (6 rides the horses of 2) asks for those packs too
lateP = {n for l in where.values() for n in l}
for q in own:
    for f in read(f'{here}/m{q}/files.txt'):
        n = W.get(f)
        if n in lateP and n not in where.setdefault(q, []): where[q].append(n)
h = open('first.html').read(); h = __import__('re').sub(r'/first/name/(\w+)\.webp', lambda m: 'data:image/webp;base64,' + __import__('base64').b64encode(open(f'public/first/name/{m.group(1)}.webp', 'rb').read()).decode(), h); assert h.count('data:image/webp') == 2; j = open(js).read().replace('</script', '<\\/script').replace('{}.url', 'document.baseURI').replace('{}.env.DEV', 'false').replace('{}.env.BASE_URL', '"./"'); assert '{}.env' not in j
a = '<script type="module" src="/src/first/main.ts"></script>'; assert a in h; shim = open(here + '/shim.js').read().replace('@@', json.dumps(W)).replace('$$', json.dumps(S)).replace('%%', json.dumps(where)).replace('~~', json.dumps(sorted(keep)))
import shutil; shutil.copytree('public/first/pic', out + '/first/pic'); open(out + '/index.html', 'w').write(h.replace(a, '<script>' + shim + '</script><script type="module">' + j + '</script>')); print(len(S), 'packs, later', {m: round(sum(S[n] for n in l) / 1e6, 1) for m, l in where.items()}, round(sum(S.values()) / 1e6, 1), 'MB; page', os.path.getsize(out + '/index.html') // 1000, 'kB')
P

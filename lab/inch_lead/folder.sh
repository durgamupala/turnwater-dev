#!/bin/bash
# The whole page with its real places as a folder for the private link: bash lab/inch_lead/folder.sh NEW_EMPTY_FOLDER
# The host refuses .glb, .bin and the like, so files travel as text in packs of about 5 MB, in the order the game asks for them (files.txt, made by files.cjs).
# TRY=1 (default): parts that were handed in but not yet passed are shown too.
# MORE=1: the scenes after S7 too. VOICES="en hi te": only these voices (the others have captions), for room on the link.
set -e; R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p "$1"; OUT=$(cd "$1" && pwd); [ -z "$(ls -A "$OUT")" ] || { echo "$OUT is not empty"; exit 1; }
cd "$R/game"; T=$(mktemp -d); npx rolldown src/inch/page.ts --format iife --platform browser --minify --no-codeSplitting -o $T/p.js >/dev/null 2>&1
TRY=${TRY-1} python3 - "$T/p.js" "$OUT" "$R/lab/inch_lead" <<'P'
import sys, os, base64, json, glob, re, hashlib
js, out, here = sys.argv[1:4]; L = [l.strip() for l in open(here + '/' + os.environ.get('LIST', 'files.txt')) if l.strip()]; L += [f for f in sorted(os.path.relpath(f, 'public') for f in glob.glob('public/inch/talk/*') if os.path.isfile(f)) if f not in L]
V = os.environ.get('VOICES', '').split(); L = [f for f in L if not (V and f.startswith('inch/talk/') and f.endswith('.mp3') and f[10:-4] not in V)]
FIRST = [f for f in open(here + '/first.txt').read().split() if f in L]; L = FIRST + [f for f in L if f not in FIRST] # what the first scene needs comes first, in small packs of its own
b64 = lambda f: base64.b64encode(open('public/' + f, 'rb').read()).decode()
import gzip, numpy as np # five signs for four bytes (base85), a sixteenth smaller than base64; what gets a twelfth smaller travels folded. The first sign: how many bytes were added at the end, plus 4 if folded
ABC = np.frombuffer(b'0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz!#$%&()*+-;<=>?@^_`{|}~', np.uint8)
def b85(b, fold):
    pad = -len(b) % 4; v = np.frombuffer(b + bytes(pad), '>u4').astype(np.uint64); o = np.empty((len(v), 5), np.uint8)
    for k in range(4, -1, -1): o[:, k] = ABC[v % 85]; v = v // 85
    return str(pad + 4 * fold) + o.tobytes().decode('ascii')
def text(f):
    b = open('public/' + f, 'rb').read(); z = gzip.compress(b, 9, mtime=0)
    return b85(z, 1) if len(z) < 0.92 * len(b) else b85(b, 0)
packs, now, size = [], [], 0; where = {}
for f in L:
    if not os.path.exists('public/' + f): print('missing', f); continue
    if f.endswith('.woff2'): continue
    s = os.path.getsize('public/' + f)
    first = f in FIRST
    if now and (size + s > (3e6 if first else 5e6) or (now[0] in FIRST) != first): packs.append(now); now, size = [], 0
    now.append(f); size += s
packs.append(now); os.makedirs(out + '/p'); total = 0; SIZE = {}; EARLY = []
for p in packs: # named by what is in it: a pack that did not change keeps its name and is not sent again
    t = json.dumps({f: text(f) for f in p}); n = hashlib.sha1(t.encode()).hexdigest()[:10]; open(f'{out}/p/{n}.json', 'w').write(t); total += len(t); SIZE[n] = len(t); (n in EARLY or EARLY.append(n)) if p[0] in FIRST else 0
    for f in p: where[f] = n
h = open('inch.html').read(); j = open(js).read().replace('</script', '<\\/script').replace('{}.url', 'document.baseURI').replace('{}.env.DEV', 'false').replace('{}.env.BASE_URL', '"./"'); assert '{}.env' not in j, j[j.index('{}.env') - 80:][:160]; a = '<script type="module" src="/src/inch/page.ts"></script>'; assert a in h
shim = open(here + '/folder_shim.js').read().replace('@@', json.dumps(where)).replace('##', json.dumps({n: SIZE[n] for n in EARLY})).replace('$$', json.dumps(SIZE)).replace('%%', json.dumps({s: list(dict.fromkeys(where[f] for f in l if f in where)) for s, l in (json.load(open(here + '/needs.json')) if os.path.exists(here + '/needs.json') else {}).items()}))
h, j = [re.sub(r'\.?/?next/font/([a-z0-9]+)\.woff2', lambda m: 'data:font/woff2;base64,' + b64('next/font/' + m[1] + '.woff2'), t) for t in (h, j)]
open(out + '/index.html', 'w').write(h.replace(a, '<script>INCH_ALL=true;' + ('INCH_MORE=true;' if os.environ.get('MORE') else '') + (f"INCH_TO='{os.environ['TO']}';" if os.environ.get('TO') else '') + ('INCH_TRY=true;' if os.environ['TRY'] else '') + shim + '</script><script type="module">' + j + '</script>')); print(len(packs), 'packs', round(total / 1e6), 'MB of text; page', os.path.getsize(out + '/index.html') // 1000, 'kB')
P

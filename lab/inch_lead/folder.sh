#!/bin/bash
# The whole page with its real places as a folder for the private link: bash lab/inch_lead/folder.sh NEW_EMPTY_FOLDER
# The host refuses .glb, .bin and the like, so files travel as text in packs of about 5 MB, in the order the game asks for them (files.txt, made by files.cjs).
# TRY=1 (default): parts that were handed in but not yet passed are shown too.
set -e; R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p "$1"; OUT=$(cd "$1" && pwd); [ -z "$(ls -A "$OUT")" ] || { echo "$OUT is not empty"; exit 1; }
cd "$R/game"; T=$(mktemp -d); npx rolldown src/inch/page.ts --format iife --platform browser --minify --no-codeSplitting -o $T/p.js >/dev/null 2>&1
TRY=${TRY-1} python3 - "$T/p.js" "$OUT" "$R/lab/inch_lead" <<'P'
import sys, os, base64, json, glob, re, hashlib
js, out, here = sys.argv[1:4]; L = [l.strip() for l in open(here + '/files.txt') if l.strip()]; L += [f for f in sorted(os.path.relpath(f, 'public') for f in glob.glob('public/inch/talk/*') if os.path.isfile(f)) if f not in L]
b64 = lambda f: base64.b64encode(open('public/' + f, 'rb').read()).decode()
import gzip # what gets a tenth smaller travels folded; a '~' in front says so
def text(f):
    b = open('public/' + f, 'rb').read(); z = gzip.compress(b, 9, mtime=0)
    return '~' + base64.b64encode(z).decode() if len(z) < 0.92 * len(b) else base64.b64encode(b).decode()
packs, now, size = [], [], 0; where = {}
for f in L:
    if not os.path.exists('public/' + f): print('missing', f); continue
    if f.endswith('.woff2'): continue
    s = os.path.getsize('public/' + f)
    if now and size + s > 5e6: packs.append(now); now, size = [], 0
    now.append(f); size += s
packs.append(now); os.makedirs(out + '/p'); total = 0
for p in packs: # named by what is in it: a pack that did not change keeps its name and is not sent again
    t = json.dumps({f: text(f) for f in p}); n = hashlib.sha1(t.encode()).hexdigest()[:10]; open(f'{out}/p/{n}.json', 'w').write(t); total += len(t)
    for f in p: where[f] = n
h = open('inch.html').read(); j = open(js).read().replace('</script', '<\\/script').replace('{}.url', 'document.baseURI').replace('{}.env.DEV', 'false').replace('{}.env.BASE_URL', '"./"'); assert '{}.env' not in j, j[j.index('{}.env') - 80:][:160]; a = '<script type="module" src="/src/inch/page.ts"></script>'; assert a in h
shim = open(here + '/folder_shim.js').read().replace('@@', json.dumps(where))
h, j = [re.sub(r'\.?/?next/font/([a-z0-9]+)\.woff2', lambda m: 'data:font/woff2;base64,' + b64('next/font/' + m[1] + '.woff2'), t) for t in (h, j)]
open(out + '/index.html', 'w').write(h.replace(a, '<script>INCH_ALL=true;' + ('INCH_TRY=true;' if os.environ['TRY'] else '') + shim + '</script><script type="module">' + j + '</script>')); print(len(packs), 'packs', round(total / 1e6), 'MB of text; page', os.path.getsize(out + '/index.html') // 1000, 'kB')
P

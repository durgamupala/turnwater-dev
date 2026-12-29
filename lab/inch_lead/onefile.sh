#!/bin/bash
# The whole page as one file, for a private link: bash lab/inch_lead/onefile.sh OUT.html
# What the page would fetch (FILES) travels inside it as text; the lines before the game hand it over when it is asked for.
set -e; cd "$(dirname "$0")/../../game"; T=$(mktemp -d); npx rolldown src/inch/page.ts --format iife --platform browser --minify --no-codeSplitting -o $T/p.js >/dev/null 2>&1
python3 - "$T/p.js" "$1" <<'P'
import sys, os, base64, json, glob
FILES = ['foot/hero11.glb', 'basis/basis_transcoder.js', 'basis/basis_transcoder.wasm', 'inch/sound/sounds.json', 'inch/sound/sounds.mp3', 'audio/steps/steps.json'] + ['audio/steps/%s.mp3' % k for k in ('boards', 'cobble', 'dirt', 'civil', 'hooves', 'kit')] + sorted(os.path.relpath(f, 'public') for f in glob.glob('public/inch/talk/en.*'))
h = open('inch.html').read(); j = open(sys.argv[1]).read().replace('</script', '<\\/script').replace('{}.url', 'document.baseURI'); a = '<script type="module" src="/src/inch/page.ts"></script>'; assert a in h
box = json.dumps({f: base64.b64encode(open('public/' + f, 'rb').read()).decode() for f in FILES})
shim = '''(() => { const F = JSON.parse(document.getElementById('files').textContent), real = window.fetch.bind(window), KIND = { mp3: 'audio/mpeg', json: 'application/json', js: 'text/javascript', wasm: 'application/wasm' };
window.createImageBitmap = undefined; window.fetch = (q, o) => { const u = typeof q === 'string' ? q : q.url, k = Object.keys(F).find((n) => u.split('?')[0].endsWith(n)); if (!k) return real(q, o); const s = atob(F[k]), b = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) b[i] = s.charCodeAt(i); return Promise.resolve(new Response(b, { status: 200, headers: { 'Content-Type': KIND[k.split('.').pop()] || 'application/octet-stream', 'Content-Length': String(b.length) } })); }; })();'''
import re
h, j = [re.sub(r'\.?/?next/font/([a-z0-9]+)\.woff2', lambda m: 'data:font/woff2;base64,' + base64.b64encode(open('public/next/font/' + m[1] + '.woff2', 'rb').read()).decode(), t) for t in (h, j)]
open(sys.argv[2], 'w').write(h.replace(a, '<script id="files" type="application/json">' + box + '</script><script>INCH_ALL=true;' + shim + '</script><script type="module">' + j + '</script>'))
P
ls -la "$1"

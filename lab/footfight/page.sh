#!/usr/bin/env bash
# the rough walking fight as a page: bash page.sh <out folder>. The soldiers travel as .json (a page host refuses .bin)
set -e; R=$(cd "$(dirname "$0")/../.." && pwd); mkdir -p "$1"; O=$(cd "$1" && pwd); rm -rf "${O:?}"/{assets,next,index.html,shim.js}
cd "$R/game"; node -e "import('vite').then((v) => v.build({ configFile: false, base: './', publicDir: false, logLevel: 'error', build: { target: 'es2022', assetsInlineLimit: 0, outDir: '$O', emptyOutDir: false, modulePreload: { polyfill: false }, rollupOptions: { input: ['footfight.html'] } } }))"
mkdir -p "$O/next/font"; cp public/next/font/bc800.woff2 "$O/next/font/"; cp public/next/{man_a,man_b}.webp public/next/sol05.webp "$O/next/"; cp "$R/lab/preview/day_shim.js" "$O/shim.js"
python3 - "$O" public/next <<'P'
import base64, json, sys, os
o, src = sys.argv[1:]
for f in ('army.bin', 'man_a.bin', 'man_b.bin', 'sol_c.bin'): json.dump([{'b64': base64.b64encode(open(f'{src}/{f}', 'rb').read()).decode()}], open(f'{o}/next/{f}.json', 'w'))
s = open(o + '/footfight.html').read(); s = s.replace('<title>', '<script src="shim.js"></script><title>', 1).replace('viewport-fit=cover,', ''); open(o + '/index.html', 'w').write(s); os.remove(o + '/footfight.html')
P
find "$O" -type f | wc -l; du -sh "$O" | cut -f1

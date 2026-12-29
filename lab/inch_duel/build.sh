#!/bin/bash
# one single page file: build.sh <duel|city> <out.html>; needs esbuild + three (NODE_PATH)
set -e; cd "$(dirname "$0")/../.."; K=$1; O=$2; N=${LIBS:-$HOME/b/node_modules}
T=$(mktemp -d); NODE_PATH=$N $N/.bin/esbuild game/src/inch/$K/page.ts --bundle --minify --format=iife --target=es2021 --outfile=$T/a.js --log-level=warning
python3 - "$T/a.js" "$O" "$K" <<'P'
import sys; js=open(sys.argv[1]).read().replace('</script','<\\/script'); t={'duel':'Short battles in grey','city':'The city on the hill in grey'}[sys.argv[3]]
open(sys.argv[2],'w').write('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,user-scalable=no"><title>'+t+'</title></head><body><script>'+js+'</script></body></html>')
P
ls -la $O

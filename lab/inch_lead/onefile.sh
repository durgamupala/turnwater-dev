#!/bin/bash
# The grey page as one file, for a private link: bash lab/inch_lead/onefile.sh OUT.html
set -e; cd "$(dirname "$0")/../../game"; T=$(mktemp -d); npx rolldown src/inch/page.ts --format iife --platform browser --minify --no-codeSplitting -o $T/p.js >/dev/null 2>&1
python3 - "$T/p.js" "$1" <<'P'
import sys
h=open('inch.html').read(); j=open(sys.argv[1]).read().replace('</script','<\\/script'); a='<script type="module" src="/src/inch/page.ts"></script>'; assert a in h
open(sys.argv[2],'w').write(h.replace(a,'<script>INCH_ALL=true</script><script type="module">'+j+'</script>'))
P
ls -la "$1"

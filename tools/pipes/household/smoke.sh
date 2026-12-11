#!/bin/bash
# Build every household.json recipe locally (CPU) before pushing: a NameError in one recipe made the pod skip it (hh2).
#   BL="/tmp/bpyenv/bin/python" bash smoke.sh   (or BL=blender with -b -P handled below)
P=$(cd "$(dirname "$0")" && pwd); OUT=${OUT:-/tmp/hh_smoke}; mkdir -p $OUT; fail=0
for r in $(python3 -c "import json;print(' '.join(sorted({i['recipe'] for i in json.load(open('$P/household.json'))['items']})))"); do
  if [ -n "$BL" ]; then $BL $P/make.py -- $r $r $OUT 1 > $OUT/$r.log 2>&1; else blender -b -P $P/make.py -- $r $r $OUT 1 > $OUT/$r.log 2>&1; fi
  grep -q '^MAKE_DONE' $OUT/$r.log && echo "OK $r" || { echo "FAIL $r: $(grep -m1 -E 'Error' $OUT/$r.log)"; fail=1; }
done
exit $fail

#!/bin/bash
# Build every devices.json recipe locally (CPU) and run the use check before pushing (a NameError in one recipe made the
# household pod skip it, hh2).   BL=/tmp/bpyenv/bin/python bash smoke.sh   (BL unset: blender -b -P)
P=$(cd "$(dirname "$0")" && pwd); OUT=${OUT:-/tmp/dev_smoke}; mkdir -p $OUT; fail=0
run() { if [ -n "$BL" ]; then $BL "$@"; else blender -b -P "$@"; fi; }
for f in $P/*.py; do python3 -m py_compile $f || fail=1; done
python3 $P/../qa/lint_pipes.py $P $P/../qa | grep -E '^ERROR|^lint_pipes' || true; python3 $P/../qa/lint_pipes.py $P $P/../qa > /dev/null 2>&1 || fail=1   # the pod lint caught a comment swallowing the laptop keyboard well (12 Dec)
for r in $(python3 -c "import json;print(' '.join(i['recipe'] for i in json.load(open('$P/devices.json'))['items']))"); do
  run $P/make.py -- $r $r $OUT 1 > $OUT/$r.log 2>&1
  grep -q '^MAKE_DONE' $OUT/$r.log || { echo "FAIL $r: $(grep -m1 -E 'Error' $OUT/$r.log)"; fail=1; continue; }
  wx=$(python3 -c "import json;print(next((i.get('weather','') for i in json.load(open('$P/devices.json'))['items'] if i['recipe']=='$r'),''))")
  if [ "${WEATHER:-1}" = 1 ] && [ -n "$wx" ]; then   # (CPU bake: 6 samples, ~1 min/item; pods keep 24) gates judge the weathered glb, as on the pod
    run $P/../common/weathering.py -- $OUT/${r}_bl.glb $OUT/${r}_wx_bl.glb $wx ${WX_CPU:-samples=6} > $OUT/$r.wx.log 2>&1
    [ -s $OUT/${r}_wx_bl.glb ] && grep -q '^WEATHER' $OUT/$r.wx.log && mv $OUT/${r}_wx_bl.glb $OUT/${r}_bl.glb || { echo "WEATHER FAIL $r: $(grep -m1 Error $OUT/$r.wx.log)"; fail=1; }
  fi
  a_=$(python3 $P/../qa/glb_audit.py $OUT/${r}_bl.glb 2>&1); grep -E 'FAIL|PASS' <<<"$a_" | head -2 | cut -c1-300 | sed "s/^/$r /"; grep -q '0 not PASS' <<<"$a_" || fail=1
  run $P/use_check.py -- $OUT/${r}_bl.glb $OUT/${r}_use.json 2>&1 | grep '^USE_CHECK' | cut -c1-400 | sed "s/^/$r /"
  BLENDER_CMD=${BLENDER_CMD:-$([ -n "$BL" ] && echo $P/blwrap.sh || echo blender)} run $P/../qa/world_rules.py -- $OUT/${r}_world.json $OUT/${r}_bl.glb $(python3 -c "import json;print(next((i.get('world_kind','item') for i in json.load(open('$P/devices.json'))['items'] if i['recipe']=='$r'),'item'))") 2>&1 | grep '^WORLD_RULES' | cut -c1-300 | sed "s/^/$r /"
  python3 $P/../qa/use_gate.py $OUT/${r}_bl.glb | cut -c1-300
  run $P/placed.py -- $OUT/${r}_bl.glb $OUT/${r}_placed.glb > /dev/null 2>&1; run $P/../qa/coincident.py -- $OUT/${r}_placed.glb $OUT/${r}_placed.json > /dev/null 2>&1
  python3 -c "import json;d=json.load(open('$OUT/${r}_placed.json'));print('$r PLACED', d.get('verdict'), d.get('pairs'), d.get('by_objects', [])[:2])" 2>/dev/null | grep -v 'PLACED PASS' && fail=1
done
# planted faults: each must fail the gate for its own reason, untouched copies must pass (use_faults.py)
BL=${BL:-blender} python3 $P/use_faults.py $OUT $OUT/faults | tail -1; [ ${PIPESTATUS[0]} -eq 0 ] || fail=1
exit $fail

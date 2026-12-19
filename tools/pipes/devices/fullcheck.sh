#!/bin/bash
# FULL CPU gate set for devices items, as the pod judges them (19 Dec rule: queue a pod line only when this passes).
#   BL=/tmp/bpyenv/bin/python bash tools/pipes/devices/fullcheck.sh id[,id...] OUT
# = devices/precheck.sh with PRE_VIEWS=3 (make + wear + 3 room views of item and real control -> photo_ref on the
# eye-checked refs) + the pod's field shots (prop_shot UPMASK, late_afternoon 640) of item and control + colour_gate
# (object stats vs the same refs, control-relative; tops vs the control's field shot) + paste_gate (field + room).
# Prints one line per item: FULL PASS|FIX id photo=.. colour=.. top=.. paste=..
P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; BL=${BL:-/tmp/bpyenv/bin/python}; R=${2:-/tmp/devfull}
ROOT=$(cd $P/../../.. && pwd); TEX=$ROOT/public/tex/pbr; SKY=$ROOT/public/sky
export PRE_VIEWS=3 REFCACHE_GLOB=${REFCACHE_GLOB:-"/tmp/refcache_agole/pipes/*/results/refcache"} REFCACHE_MAX_AGE_S=${REFCACHE_MAX_AGE_S:-999999} COMMONS_BUDGET_S=${COMMONS_BUDGET_S:-20}
bash $P/precheck.sh $1 $R > $R.precheck.log 2>&1
while read id rec room place ctl wx shotenv; do
  UPMASK=1 $BL $Q/prop_shot.py -- $R/final/${id}_bl.glb $TEX $SKY $R/final/shots/${id}_field.png late_afternoon 640 > $R/final/shots/${id}_field.log 2>&1
  cg=$(ls $R/controls/$ctl/$ctl.posed_*.glb 2>/dev/null | head -1); [ -n "$cg" ] || cg=$R/controls/$ctl/$ctl.gltf
  [ "$ctl" != "-" ] && [ -f $cg ] && UPMASK=1 $BL $Q/prop_shot.py -- $cg $TEX $SKY $R/final/shots/control_${ctl}_field.png late_afternoon 640 > /dev/null 2>&1
done < $R/items.txt
python3 - $R > $R/colour_items.json <<'EOF'
import json, os, sys
R = sys.argv[1]; out = []
for s in json.load(open(R + '/subjects.json')):
  own = [r for r in s['renders'] if '/control_' not in r and '_room' in os.path.basename(r)]
  d = dict(id=s['id'], query=s['query'], n=s.get('n', 30), subject=s.get('subject'), glbs=['%s/final/%s_bl.glb' % (R, s['id'])], renders=own,
           **{k: s[k] for k in ('not', 'not_title') if k in s})
  c = s.get('control')
  if c: d['control'] = c
  cb = os.path.basename(c or ''); cf = '%s/final/shots/%s_field.png' % (R, cb.split('_' + s['id'] + '_room')[0]) if cb.startswith('control_') else ''
  f = '%s/final/shots/%s_field.png' % (R, s['id'])
  d['tops'] = [f] if os.path.exists(f) else []
  if cf and os.path.exists(cf): d['top_control'] = cf
  out.append(d)
print(json.dumps(out))
EOF
${PYCLIP:-/tmp/clipenv/bin/python} $Q/colour_gate.py $R/colour_items.json $R/colour.json > $R/colour.log 2>&1
python3 $Q/paste_gate.py $R/final/shots/*_field.png $R/final/shots/*_room.png --json $R/paste.json > $R/paste.log 2>&1
python3 - $R <<'EOF'
import json, os, sys
R = sys.argv[1]; pc = {}
for l in open(R + '/photo/precheck.txt') if os.path.exists(R + '/photo/precheck.txt') else []:
  w = l.split();  pc[w[1]] = l.strip() if len(w) > 1 else ''
col = json.load(open(R + '/colour.json')) if os.path.exists(R + '/colour.json') else {}
pst = json.load(open(R + '/paste.json')) if os.path.exists(R + '/paste.json') else {}
for s in json.load(open(R + '/subjects.json')):
  i = s['id']; ph = pc.get(i, 'NONE'); photo = ph.split()[0] if ph != 'NONE' else 'NONE'
  c = col.get(i, {}); cv = [x.get('verdict') for x in c.get('renders', [])]
  cv = c['verdict'] if c.get('verdict') else 'FIX' if any(v != 'PASS' for v in cv) else 'PASS' if cv else 'NONE'
  tv = [t.get('verdict') for t in c.get('tops', [])]
  tv = 'FIX' if any(v not in ('PASS', 'NO_TOPS', None) for v in tv) else 'PASS' if tv else 'NONE'
  pv = [p.get('verdict') for p in pst if isinstance(p, dict) and os.path.basename(str(p.get('render', ''))).startswith(i + '_')]
  pv = 'FIX' if any(v not in ('PASS', 'NO_MASK', None) for v in pv) else 'PASS' if pv else 'NONE'
  ok = photo == 'PASS' and cv == 'PASS' and tv in ('PASS', 'NONE') and pv in ('PASS', 'NONE')
  print('FULL', 'PASS' if ok else 'FIX', i, 'photo=%s colour=%s top=%s paste=%s' % (photo, cv, tv, pv))
EOF
grep -h '^COLOUR\|^TOP' $R/colour.log | cut -c1-240; grep -v '^ *$' $R/paste.log | cut -c1-240 | head -12; cat $R/photo/precheck.txt 2>/dev/null | cut -c1-300

#!/bin/bash
# minds: the shared gates that need a GPU pod and Commons photos, on run.sh output. Inventions are never compared
# with known objects (owner 11 Dec): only their MATERIALS go against real photos (close-up crops of each surface vs
# real close-ups of that stuff), plus object colour vs that stuff, tops, and not-pasted in a real photographed place.
#   bash tools/pipes/minds/pod_gates.sh RUN_DIR          (RUN_DIR = run.sh OUT; items with a built <id>.glb)
#   Shots an earlier job left are kept (RESHOOT=1 renders again): a timed-out job is re-queued as gates-only.
# Writes <id>/shot.png (studio), field.png (+ .up.png), crop_*.png, and updates <id>/verdict.json with
# photo (material crops), colour, top, paste, then use_gate (the item checklist).
set -u
H=$(cd "$(dirname "$0")" && pwd); Q=$H/../qa; P=$H/../invent; R=$1; BL=${BLENDER:-$([ -x /workspace/blender/blender ] && echo /workspace/blender/blender || echo blender)}
SRC=${SRC:-$(cd $H/../../.. && pwd)}
for s in $H/*.py; do python3 -m py_compile $s || exit 1; done
for d in $R/*/; do
  id=$(basename $d); g=$d/$id.glb; [ -f $g ] || continue
  # shots already rendered by an earlier job on this pod (a job that hit JOB_TIMEOUT in the photo step): judge only
  if [ -z "${RESHOOT:-}" ] && [ -f $d/shot.png ] && [ -f $d/field.png.up.png ] && ls $d/crop_*.png >/dev/null 2>&1; then echo "SHOTS $id kept"; continue; fi
  UPMASK=1 UPMASK_SKIP="$(python3 -c "import sys,json; sys.path.insert(0,'$H'); import top_mask as t; print(t.main_regex(json.load(open('$d/design.json'))))")" $BL -b -P $Q/prop_shot.py -- $g $SRC/public/tex/pbr $SRC/public/sky $d/shot.png late_afternoon 640 studio > $d/shot.log 2>&1 || echo "SHOT FAIL $id"
  UPMASK=1 UPMASK_SKIP="$(python3 $H/top_mask.py skip $d/design.json)" $BL -b -P $Q/prop_shot.py -- $g $SRC/public/tex/pbr $SRC/public/sky $d/field.png late_afternoon 640 > $d/field.log 2>&1 || echo "FIELD FAIL $id"
  rm -f $d/crop_targets.json; [ "$(python3 $H/crop_targets.py $d/design.json $d/crop_targets.json)" = "0" ] || export CROP_TARGETS=$d/crop_targets.json   # crops on the main stuff's broad parts
  $BL -b -P $P/crops.py -- $g $d/crop 3 512 > $d/crops.log 2>&1 || echo "CROPS FAIL $id"; unset CROP_TARGETS
  echo "SHOTS $id $(ls $d/*.png 2>/dev/null | wc -l) images"
done
# real-material controls: the stuff's own photo scan, ungraded, on a 0.6 m slab, through the same crop camera. A
# control that fails the photo bar says the RENDERER is off (qa/photo_ref: 'fix the renderer first'), not the build.
python3 - $R $H > $R/stuffs.txt <<'PY'
import json, sys, glob, os
R, H = sys.argv[1:3]; sys.path.insert(0, H); import shapes as S; from main_stuff import main_stuff
LK = json.load(open(os.path.join(H, 'looks.json')))['looks']; seen = set()
for d in sorted(x for x in glob.glob(R + '/*/design.json') if not os.path.basename(os.path.dirname(x)).startswith('_')):
  D = json.load(open(d)); m = main_stuff(D); L = LK.get(m, {})
  for m in (m, __import__('top_mask').top_stuff(D)):   # main stuff (crops, colour) and the tops' stuff (top control)
    L = LK.get(m, {})
    if m not in seen and L.get('scan') and not L.get('clear') and L.get('albedo') != 'f0': seen.add(m); print(m)
PY
for m in $(cat $R/stuffs.txt); do
  c=$R/_control_$m; [ -z "${RESHOOT:-}" ] && ls $c/control_crop_*.png >/dev/null 2>&1 && [ -f $c/field.png.up.png ] && continue; mkdir -p $c
  echo "{\"id\": \"control_$m\", \"parts\": [{\"id\": \"slab\", \"material\": \"$m\", \"finish\": \"raw\", \"shape\": {\"kind\": \"box\", \"x\": 0.6, \"y\": 0.6, \"z\": 0.3}, \"at\": [0, 0, 0.15]}], \"joints\": []}" > $c/design.json
  if [[ "$BL" == *python* ]]; then $BL $H/build.py $c/design.json $c/slab.glb > $c/build.log 2>&1; else WEATHER=0 $BL -b -P $H/build.py -- $c/design.json $c/slab.glb > $c/build.log 2>&1; fi
  $BL -b -P $P/crops.py -- $c/slab.glb $c/control_crop 2 512 > $c/crops.log 2>&1 || echo "CONTROL CROPS FAIL $m"
  # the same scan's field shot (+ UPMASK) is the top check's control: skylight really cools and greys a real
  # surface's tops (raw oak scan, CPU 13 Dec: top/side sat 0.18), so tops are judged against it, not absolute ratios
  UPMASK=1 $BL -b -P $Q/prop_shot.py -- $c/slab.glb $SRC/public/tex/pbr $SRC/public/sky $c/field.png late_afternoon 640 > $c/field.log 2>&1 || echo "CONTROL FIELD FAIL $m"
  echo "CONTROL $m $(ls $c/control_crop_*.png 2>/dev/null | wc -l) crops"
done
# real close-up photos of each item's main stuff (the part with the most surface)
python3 - $R $H > $R/photo_items.json <<'PY'
import json, sys, os, glob
R, H = sys.argv[1:3]; sys.path.insert(0, H); import shapes as S; from main_stuff import main_stuff
LK = json.load(open(os.path.join(H, 'looks.json'))); Q = LK.get('photo_query', {}); NOT = LK.get('photo_not', {}); SUBJ = LK.get('photo_subject', {})
out = []
for d in sorted(x for x in glob.glob(R + '/*/design.json') if not os.path.basename(os.path.dirname(x)).startswith('_')):
  D = json.load(open(d)); i = D['id']; m = main_stuff(D); q = Q.get(m, '%s surface close up' % m.replace('_', ' '))
  crops = sorted(glob.glob('%s/%s/crop_*.png' % (R, i)))
  ctl = sorted(glob.glob('%s/_control_%s/control_crop_*.png' % (R, m)))[:1]
  if crops: out.append(dict({'id': 'crops_' + i, 'query': q, 'n': 24, 'renders': crops + ctl, 'stuff': m}, **({'control': ctl[0]} if ctl else {}), **({'not': NOT[m]} if m in NOT else {}), **({'subject': SUBJ[m]} if m in SUBJ else {})))
print(json.dumps(out))
PY
if [ -n "${PRECHECK:-}" ]; then bash $Q/precheck.sh $R/photo_items.json $R/photo > $R/photo_ref.log 2>&1   # CPU pre-check (cpu_precheck.sh): cached pod refs, no rate limits
else for t in 1 2 3; do python3 $Q/photo_ref.py $R/photo_items.json $R/photo > $R/photo_ref.log 2>&1 && break; sleep $((t * 120)); done; fi
grep -h "^PHOTO_REF" $R/photo_ref.log || true
python3 -c "
import json,sys,glob,os; R=sys.argv[1]; sys.path.insert(0, sys.argv[2]); import top_mask as tm; it=json.load(open(R+'/photo_items.json'))
print(json.dumps([{'id': x['id'][6:], 'query': x['query'], 'renders': [tm.main_shot('%s/%s' % (R, x['id'][6:]))] if os.path.exists('%s/%s/shot.png' % (R, x['id'][6:])) else [], 'tops': [tm.pick('%s/%s' % (R, x['id'][6:]))] if os.path.exists('%s/%s/field.png' % (R, x['id'][6:])) and not tm.metal_only('%s/%s' % (R, x['id'][6:])) else [], 'glbs': glob.glob('%s/%s/*.glb' % (R, x['id'][6:])), **tm.top_ctl(R, x['id'][6:])} for x in it]))" $R $H > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
python3 - $R $Q $H <<'PY'
import json, sys, os, glob
R, Q = sys.argv[1:3]; sys.path.insert(0, Q); sys.path.insert(0, sys.argv[3]); import paste_gate as pg, use_gate as ug
ph = json.load(open(R + '/photo/photo_ref.json')) if os.path.exists(R + '/photo/photo_ref.json') else {}
col = json.load(open(R + '/photo/colour.json')) if os.path.exists(R + '/photo/colour.json') else {}
for vf in sorted(glob.glob(R + '/*/verdict.json')):
  d = os.path.dirname(vf); i = os.path.basename(d); v = json.load(open(vf))
  cr = ph.get('crops_' + i, {}); rs = cr.get('renders', [])
  v['photo'] = 'PASS' if rs and all(x.get('verdict') == 'PASS' for x in rs) else ('NO_REFS' if cr.get('verdict') == 'NO_REFS' else 'FAIL' if rs else None)
  c = col.get(i, {}); rr = c.get('renders') or []; tp = c.get('tops') or []
  v['colour'] = c.get('verdict') if c.get('verdict') == 'NO_REFS' else ('PASS' if rr and all(x['verdict'] == 'PASS' for x in rr) else 'FAIL' if rr else None)
  v['top'] = 'PASS' if tp and all(x.get('verdict') == 'PASS' for x in tp) else 'FAIL' if tp else None
  if not tp and __import__('top_mask').metal_only(d): v['top'] = 'N/A'   # all metal: tops mirror the sky (top_mask.metal_only)
  f = d + '/field.png'
  if os.path.exists(f + '.up.png'): v['paste'] = pg.check(f).get('verdict')
  g = glob.glob(d + '/*.glb')
  if g: r = ug.check(g[0], 'invention', v); v['use_gate'] = r['verdict']; v['use_gate_fails'] = r['fails']
  json.dump(v, open(vf, 'w'), indent=1)
  print('POD_VERDICT', i, json.dumps({k: v.get(k) for k in ('physics', 'photo', 'colour', 'top', 'sheen', 'paste', 'patches', 'use_gate')}))
PY

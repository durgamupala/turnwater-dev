#!/bin/bash
# Ruins and abandoned buildings (catalog ruins_wonders): house.py base -> ruin.py -> world_rules (rest, solids,
# surfaces) + coincident + glb_audit -> field shot (prop_shot) -> photo bar vs real photos of ruins (Open Images
# 'Ruins' / 'Archaeological site' labels) -> verdict -> final/.
#   bash run_ruins.sh RESULTS_DIR ["ID ID ..."]
export REF_SOURCE=${REF_SOURCE:-commons}   # 13 Dec: Commons with the turnwater.app contact (owner OK) for text alternatives, Open Images for oi:/oil: ones
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1
IDS=${2:-$(python3 -c "import json;print(' '.join(r['id'] for r in json.load(open('$P/ruins.json'))['ruins']))")}
B=${BLENDER:-$W/blender/blender}; mkdir -p $R/final $R/shots $R/verdict; export B BLENDER_CMD=$B
[ -x "$B" ] || { echo "NO_BLENDER $B"; exit 3; }
$B -b --python-expr "import sys; sys.path.insert(0, '$Q'); import cycles_gpu; cycles_gpu.use_gpu()" 2>/dev/null | grep '^CYCLES_DEVICE' | tee /dev/stderr | grep -qv 'CYCLES_DEVICE CPU' || [ "${ALLOW_CPU:-0}" = 1 ] || { echo "NO_GPU"; exit 5; }
export TEXRES=${TEXRES:-2k}
J() { python3 -c "import json;r=next(r for r in json.load(open('$P/ruins.json'))['ruins'] if r['id']=='$1');print(eval('$2'))"; }
for id in $IDS; do
  base=$(J $id "r['base']"); mode=$(J $id "r['mode']"); seed=$(J $id "r['seed']"); bp=$(J $id "r.get('photo',{}).get('backplate','epping_forest_01')")
  rm -f $R/${id}_base.glb $R/$id.glb
  FORM_E2=0 $B -b -P $P/house.py -- $P/buildings.json $base $R/${id}_base.glb $R/tex $seed > $R/${id}_base.log 2>&1 || true
  grep -q HOUSE_DONE $R/${id}_base.log || { echo "HOUSE FAIL $id"; tail -3 $R/${id}_base.log; continue; }
  $B -b -P $P/ruin.py -- $R/${id}_base.glb $R/$id.glb $seed $mode > $R/$id.log 2>&1 || true
  grep -q RUIN_DONE $R/$id.log || { echo "RUIN FAIL $id"; tail -3 $R/$id.log; continue; }
  grep -E '^RUBBLE|^RUIN_DONE' $R/$id.log | tr '\n' ' '; echo
  $B -b -P $Q/world_rules.py -- $R/verdict/$id.world.json $R/$id.glb item > /dev/null 2>&1 || true
  $B -b -P $Q/coincident.py -- $R/$id.glb $R/verdict/$id.coincident.json > /dev/null 2>&1 || true
  python3 $Q/glb_audit.py $R/$id.glb > $R/verdict/$id.audit.txt 2>&1 || true
  SINK=${HOUSE_SINK:-0.255} METER=${HOUSE_METER:-0.55} BACKPLATE=$bp GROUND=leafy_grass UPMASK=1 FRONT_TURN=${FRONT_TURN:-25} $B -b -P $Q/prop_shot.py -- $R/$id.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${id}_field.png late_afternoon 960 > $R/shots/${id}_field.log 2>&1 || true
done
python3 - $R $P/ruins.json "$IDS" > $R/photo_items.json <<'PY'
import json, sys, os
R, S, IDS = sys.argv[1], json.load(open(sys.argv[2])), sys.argv[3].split(); by = {r['id']: r for r in S['ruins']}
X = {'not': ['a scale model', 'a drawing or map', 'a painting', 'the inside of a room', 'a ruined cathedral or abbey', 'a castle ruin', 'a whole city skyline'], 'not_title': ['modell', '.png', 'map', 'plan']}
print(json.dumps([{'id': i, 'query': by[i]['photo']['out'], 'n': 30, **X, 'renders': ['%s/shots/%s_field.png' % (R, i)]} for i in IDS if os.path.exists('%s/shots/%s_field.png' % (R, i))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 - $R "$IDS" <<'PY'
import json, sys, os
R, IDS = sys.argv[1], sys.argv[2].split()
def J(p):
  try: return json.load(open(p))
  except Exception: return None
ph = J(R + '/photo/photo_ref.json') or {}
for i in IDS:
  w = J('%s/verdict/%s.world.json' % (R, i)) or {}; c = J('%s/verdict/%s.coincident.json' % (R, i)) or {}
  a = open('%s/verdict/%s.audit.txt' % (R, i)).read() if os.path.exists('%s/verdict/%s.audit.txt' % (R, i)) else ''
  p = ph.get(i) or {}
  v = {'world': w.get('verdict'), 'coincident_pairs': c.get('pairs'), 'audit': 'PASS' if 'GLB_AUDIT PASS' in a else ('FAIL' if a else None), 'photo': p.get('verdict'),
       'photo_detail': [(r.get('p_photo'), r.get('clip_rank'), r.get('issues')) for r in p.get('renders', [])]}
  v['verdict'] = 'PASS' if v['world'] == 'PASS' and v['coincident_pairs'] == 0 and v['audit'] == 'PASS' and v['photo'] == 'PASS' else 'FIX'
  json.dump(v, open('%s/verdict/%s.json' % (R, i), 'w'), indent=1)
  if v['verdict'] == 'PASS': os.system('cp %s/%s.glb %s/final/' % (R, i, R))
  print('VERDICT', i, json.dumps(v)[:400])
PY
echo RUINS_DONE

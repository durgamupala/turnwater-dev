#!/bin/bash
# Buildings pipeline (era I roundhouse) on the pod: build N seeds -> usability gate (qa/usable.py) -> exterior shot
# -> photo bar vs real reconstructed roundhouses -> final/ (only seeds that pass usability)
#   bash run.sh RESULTS_DIR [N_SEEDS]
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; N=${2:-3}
B=$W/blender/blender; mkdir -p $R/final $R/shots
for s in $(seq 1 $N); do
  $B -b -P $P/hut.py -- $R/hut_$s.glb $R/tex $s 6.$((s+3)) > $R/hut_$s.log 2>&1 || { echo "HUT FAIL $s"; continue; }
  python3 $Q/low_spec.py $R/hut_$s.glb
  $B -b -P $Q/usable.py -- $R/hut_$s.glb $R/hut_$s.usable.json $R/hut_${s}_map.png > $R/hut_${s}_usable.log 2>&1 || true
  grep '^USABLE' $R/hut_${s}_usable.log || true
  FIELD_GRASS=grass_medium_01,grass_medium_02 FIELD_EDGE=3500 FIELD_GRASS_N=${HUT_GRASS_N:-1500} FIELD_DRY=${HUT_DRY:-0.6} FRONT_TURN=${HUT_TURN:-3} BACKPLATE=${HUT_BP:-epping_forest_01} GROUND=leafy_grass UPMASK=1 $B -b -P $Q/prop_shot.py -- $R/hut_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/hut_${s}_field.png late_afternoon 720 > $R/shots/hut_${s}_field.log 2>&1 || true
done
# longhouses (door in the east gable; seeds vary length/width) and hide tents (door flap on a slanted pole)
for s in $(seq 1 $N); do
  for k in long tent; do
    if [ $k = long ]; then $B -b -P $P/longhouse.py -- $R/long_$s.glb $R/tex $s $((12 + 3 * s)) 6.$((s + 1)) > $R/long_$s.log 2>&1 || { echo "LONG FAIL $s"; continue; }
    else $B -b -P $P/tent.py -- $R/tent_$s.glb $R/tex $s $(python3 -c "print(2.6 + 0.4 * $s)") > $R/tent_$s.log 2>&1 || { echo "TENT FAIL $s"; continue; }; fi
    python3 $Q/low_spec.py $R/${k}_$s.glb
    $B -b -P $Q/usable.py -- $R/${k}_$s.glb $R/${k}_$s.usable.json $R/${k}_${s}_map.png > $R/${k}_${s}_usable.log 2>&1 || true
    grep '^USABLE' $R/${k}_${s}_usable.log || true
    GROUND=leafy_grass UPMASK=1 $B -b -P $Q/prop_shot.py -- $R/${k}_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${k}_${s}_field.png late_afternoon 720 > $R/shots/${k}_${s}_field.log 2>&1 || true
  done
done
python3 - $R $N > $R/photo_items.json <<'PY'
import json, sys, os
R, N = sys.argv[1], int(sys.argv[2])
# our shots are outside views: 9 of 29 roundhouse refs were interiors (11 Dec), which dragged the centroid to dark rooms
X = {'not': ['the dark inside of a hut or house', 'a scale model', 'a standing stone'], 'not_title': ['interior', 'inside', 'sleeping area', 'modell', 'model ', '.png']}
print(json.dumps([{'id': 'roundhouse_%d' % s, 'query': 'iron age roundhouse', 'n': 30, **X,
  'renders': ['%s/shots/hut_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/hut_%d_field.png' % (R, s))]
  + [{'id': 'longhouse_%d' % s, 'query': 'reconstructed neolithic longhouse', 'n': 30, **X,
  'renders': ['%s/shots/long_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/long_%d_field.png' % (R, s))]
  + [{'id': 'hide_tent_%d' % s, 'query': 'skin tent', 'n': 30, **X,
  'renders': ['%s/shots/tent_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/tent_%d_field.png' % (R, s))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
# owner 11 Dec ("good check for all"): the building's own colour vs real photos, and sunlit tops (roof) vs its sides
python3 -c "import json,os;print(json.dumps([dict(id=i['id'],query=i['query'],n=30,renders=i['renders'],tops=i['renders'],glbs=['$R/%s.glb' % os.path.basename(i['renders'][0]).replace('_field.png','')]) for i in json.load(open('$R/photo_items.json'))]))" > $R/colour_items.json
python3 $Q/colour_gate.py $R/colour_items.json $R/photo/colour.json > $R/colour.log 2>&1 || echo "COLOUR_GATE FAIL $(tail -1 $R/colour.log)"
grep -h '^COLOUR' $R/colour.log || true
python3 $Q/paste_gate.py $R/shots/*_field.png --json $R/photo/paste.json | cut -c1-260 || true
# white-patch / gloss / metal audit on every building's materials (qa/blotch_audit.py); final needs usable + audit
for s in $(seq 1 $N); do for k in hut long tent; do [ -f $R/${k}_$s.glb ] || continue
  $B -b -P $Q/blotch_audit.py -- $R/${k}_$s.audit.json $R/${k}_$s.glb 2>&1 | grep -E '^AUDIT|FAIL' | cut -c1-240 | sed "s/^/${k}_$s /" || true
  ok=$(python3 -c "import json;print(int(all(x.get('ok',True) for x in json.load(open('$R/${k}_$s.audit.json')))))" 2>/dev/null || echo 0)
  grep -q '"verdict": "PASS"' $R/${k}_$s.usable.json 2>/dev/null && [ "$ok" = 1 ] && cp $R/${k}_$s.glb $R/final/ || true
done; done
echo BUILDINGS_DONE

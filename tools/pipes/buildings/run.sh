#!/bin/bash
# Buildings pipeline (era I roundhouse) on the pod: build N seeds -> usability gate (qa/usable.py) -> exterior shot
# -> photo bar vs real reconstructed roundhouses -> final/ (only seeds that pass usability)
#   bash run.sh RESULTS_DIR [N_SEEDS]
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; N=${2:-3}
B=$W/blender/blender; mkdir -p $R/final $R/shots
for s in $(seq 1 $N); do
  $B -b -P $P/hut.py -- $R/hut_$s.glb $R/tex $s 6.$((s+3)) > $R/hut_$s.log 2>&1 || { echo "HUT FAIL $s"; continue; }
  $B -b -P $Q/usable.py -- $R/hut_$s.glb $R/hut_$s.usable.json $R/hut_${s}_map.png > $R/hut_${s}_usable.log 2>&1 || true
  grep '^USABLE' $R/hut_${s}_usable.log || true
  GROUND=leafy_grass $B -b -P $Q/prop_shot.py -- $R/hut_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/hut_${s}_field.png late_afternoon 720 > /dev/null 2>&1 || true
done
# longhouses (door in the east gable; seeds vary length/width) and hide tents (door flap on a slanted pole)
for s in $(seq 1 $N); do
  for k in long tent; do
    if [ $k = long ]; then $B -b -P $P/longhouse.py -- $R/long_$s.glb $R/tex $s $((12 + 3 * s)) 6.$((s + 1)) > $R/long_$s.log 2>&1 || { echo "LONG FAIL $s"; continue; }
    else $B -b -P $P/tent.py -- $R/tent_$s.glb $R/tex $s 2.$((4 + 2 * s)) > $R/tent_$s.log 2>&1 || { echo "TENT FAIL $s"; continue; }; fi
    $B -b -P $Q/usable.py -- $R/${k}_$s.glb $R/${k}_$s.usable.json $R/${k}_${s}_map.png > $R/${k}_${s}_usable.log 2>&1 || true
    grep '^USABLE' $R/${k}_${s}_usable.log || true
    GROUND=leafy_grass $B -b -P $Q/prop_shot.py -- $R/${k}_$s.glb $W/src/public/tex/pbr $W/src/public/sky $R/shots/${k}_${s}_field.png late_afternoon 720 > /dev/null 2>&1 || true
  done
done
python3 - $R $N > $R/photo_items.json <<'PY'
import json, sys, os
R, N = sys.argv[1], int(sys.argv[2])
print(json.dumps([{'id': 'roundhouse_%d' % s, 'query': 'reconstructed iron age roundhouse thatched', 'n': 30,
  'renders': ['%s/shots/hut_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/hut_%d_field.png' % (R, s))]
  + [{'id': 'longhouse_%d' % s, 'query': 'reconstructed neolithic longhouse', 'n': 30,
  'renders': ['%s/shots/long_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/long_%d_field.png' % (R, s))]
  + [{'id': 'hide_tent_%d' % s, 'query': 'skin tent', 'n': 30,
  'renders': ['%s/shots/tent_%d_field.png' % (R, s)]} for s in range(1, N + 1) if os.path.exists('%s/shots/tent_%d_field.png' % (R, s))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
for s in $(seq 1 $N); do for k in hut long tent; do grep -q '"verdict": "PASS"' $R/${k}_$s.usable.json 2>/dev/null && cp $R/${k}_$s.glb $R/final/ || true; done; done
echo BUILDINGS_DONE

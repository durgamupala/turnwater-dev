#!/bin/bash
# Full check: every vehicle spec crafted at a low texture size, then each raw_N.motion.json must read PASS (the drive
# check at 60 fps, the door frame tests, the wheel fit and seat tests). CPU only; Blender 4.5 (bpy 4.5.4 from pip works the same).
# Planted faults that each of those must catch: test_vehicle_faults.py (VEHICLE_FAULTS=1).
#   bash run_vehicles.sh OUTDIR [seed ...]          BL="blender -b -P" by default; PY=python with bpy also works
set -e; H=$(cd "$(dirname "$0")/.." && pwd); P=$H/../invent; SRC=$(cd "$H/../../.." && pwd)
O=${1:?OUTDIR}; shift; SEEDS=${*:-1 2}; mkdir -p $O/blk
python3 $P/brief.py $H/specs $O/items.json > /dev/null
python3 - "$O" <<'PY'
import json, sys
for it in json.load(open(sys.argv[1] + '/items.json'))['props']: json.dump(it, open('%s/blk/%s.json' % (sys.argv[1], it['id']), 'w'))
PY
RUN=${PY:+$PY}; RUN=${RUN:-${BL:-blender -b -P}}; bad=0
for s in $SEEDS; do for f in $O/blk/*.json; do id=$(basename $f .json)
  $RUN $P/craft.py -- $f $SRC/public/tex/pbr $O/${id}_raw_$s.glb $s 64 > $O/${id}_$s.log 2>&1 || { echo "CRAFT FAIL $id $s"; bad=1; continue; }
  m=$O/${id}_raw_$s.motion.json; [ -f $m ] || { echo "$id $s: no moving parts or seats"; continue; }
  v=$(python3 -c "import json; r=json.load(open('$m')); print(r['verdict'], ' '.join('%s %s' % (k, r.get(k, {}).get('verdict', '-')) for k in ('door_frames', 'wheels', 'seats')))")
  echo "$id $s: all $v"; case "$v" in PASS*) ;; *) bad=1; python3 -c "import json; [print('   ', i) for i in json.load(open('$m'))['issues']]";; esac
done; done; exit $bad

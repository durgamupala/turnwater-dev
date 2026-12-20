#!/bin/bash
# Highward towers on the pod. Towers are buildings: the buildings pipeline (branch u3aduz: plan.py, house.py, furnish.py,
# building_gate, photo bar, colour/paste/world/use gates) builds and judges them, furnished with household-pipeline items
# (branch j3sr4e). Our specs (towers.json) are merged into its buildings.json; then tower_physics.py weighs the built
# model as a Highward building (lift-cell volume its island must give, wind at 2,000 m, bearing on the island deck).
#   bash run.sh RESULTS_DIR [IDS]
# FURNISH=0: build + gates + tower physics without household items (13 Dec: the furnished 712-slot tower hit the pod's 1 h
# JOB_TIMEOUT inside furnish.py before physics ran; physics needs only the shell, so it gets its own quick job).
set -e; W=/workspace; H=$(cd "$(dirname "$0")" && pwd); R=$1; IDS=${2:-e8_highward_tower}; mkdir -p $R/verdict
B=${BLENDER:-$W/blender/blender}; BS=${BSRC:-$W/bsrc}; HS=${HHSRC:-$W/hhsrc}
for x in "$BS claude/project-thread-u3aduz" "$HS claude/project-thread-j3sr4e"; do set -- $x
  [ -d $1/tools/pipes ] || git clone -q --depth 1 -b $2 https://github.com/durgamupala/turnwater-dev.git $1 || { echo "CLONE FAIL $2"; exit 3; }
done
BP=$BS/tools/pipes/buildings
# 20 Dec: curtain-wall variety (kit skin_vary: panes off-plane, tint variety, roller blinds, spandrel tones) until the
# buildings branch carries it
grep -q skin_vary $BP/house.py || git -C $BS apply $H/skin_vary.diff || echo "SKIN_VARY patch did not apply"
python3 $H/merge.py $BP/buildings.json $H/towers.json $BP/buildings.json   # the clone is ours to change
if [ "${FURNISH:-1}" = 0 ]; then HH= bash $BP/run_houses.sh $R "$IDS" 1; else HH=$HS bash $BP/run_houses.sh $R "$IDS" 1; fi
for id in $IDS; do
  g=$R/${id}_1.glb; [ -s $g ] || { echo "NO_BUILD $id"; continue; }
  $B -b -P $H/tower_physics.py -- $g $H/towers.json $id $R/verdict/${id}_1.tower_physics.json > $R/verdict/${id}_1.tower_physics.log 2>&1 || true
  grep -h '^TOWER_PHYSICS' $R/verdict/${id}_1.tower_physics.log || echo "TOWER_PHYSICS FAIL $id (no result)"
  python3 - $R/verdict/${id}_1.json $R/verdict/${id}_1.tower_physics.json <<'PY'
import json, sys
try: v = json.load(open(sys.argv[1]))
except Exception: v = {}
try: t = json.load(open(sys.argv[2]))
except Exception: t = {'verdict': 'FAIL'}
v['tower_physics'] = t.get('verdict'); json.dump(v, open(sys.argv[1], 'w'), indent=1)
print('TOWER_VERDICT', sys.argv[1], {k: v.get(k) for k in ('use', 'photo', 'colour', 'paste', 'world', 'tower_physics')})
PY
done

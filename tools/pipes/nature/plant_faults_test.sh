#!/bin/bash
# Planted faults on REAL plant builds, end to end on CPU (Blender, no GPU, no network). A wild apple tree is grown by
# grow.py and a field of emmer wheat sown by crop.py (leaf atlas, apple scan and bark are local stand-ins), plant.py
# judges each good build (must PASS), then one fault at a time is planted on the built base and plant.py must FIX it
# with the named issue. Last, the numpy tests (plant_checks_test.py) run.
#   BL=/workspace/blender/blender bash nature/plant_faults_test.sh OUTDIR
#   BPY=python3.11 bash nature/plant_faults_test.sh OUTDIR     (Blender as a Python module: pip install bpy==4.5.4)
set -e
P=$(dirname $(readlink -f $0)); O=$1; mkdir -p $O; BL=${BL:-/workspace/blender/blender}; TEX=$(dirname $(dirname $(dirname $P)))/public/tex/pbr
run() { if [ -n "$BPY" ]; then $BPY "$@"; else $BL -b -P "$@"; fi; }
for f in $P/plant.py $P/plant_checks.py $P/plant_fault_fixture.py $P/grow.py $P/crop.py; do python3 -m py_compile $f; done
run $P/plant_fault_fixture.py -- atlas $O/atlas.png > $O/atlas.log 2>&1 || { tail -5 $O/atlas.log; exit 1; }
run $P/plant_fault_fixture.py -- fruit $O/ph/food_apple_01/food_apple_01.gltf > $O/fruit.log 2>&1 || { tail -5 $O/fruit.log; exit 1; }
# bark: the apple's bark scan is committed with the game's materials
python3 -c "import json; b=next(p['grow']['bark'] for p in json.load(open('$P/species.json'))['plants'] if p['id']=='wild_apple_tree'); import os; assert os.path.exists('$TEX/'+b+'_d.webp'), b"
python3 - $P/species.json $O <<'PY'
import json, sys, copy
d = json.load(open(sys.argv[1])); O = sys.argv[2]
a = next(p for p in d['plants'] if p['id'] == 'wild_apple_tree'); bad = copy.deepcopy(d)
b = next(p for p in bad['plants'] if p['id'] == 'wild_apple_tree'); b['stages'][3][2] = 0.2   # tree shrinks when 'young'
json.dump(bad, open(O + '/species_shrink.json', 'w'))
PY
run $P/grow.py -- $P/species.json wild_apple_tree $O/atlas.png $TEX $O/apple.glb > $O/grow.log 2>&1 || { tail -5 $O/grow.log; exit 1; }
run $P/crop.py -- $P/species.json emmer_wheat $O/atlas.png $O/wheat.glb > $O/crop.log 2>&1 || { tail -5 $O/crop.log; exit 1; }
FAILS=0; N=0
judge() {   # judge NAME SPECIES ID BASE EXPECT [needle]
  local name=$1 spec=$2 id=$3 base=$4 want=$5 needle=$6; N=$((N + 1))
  run $P/plant.py -- $spec $id $base $O/ph $O/$name > $O/$name.log 2>&1 || true
  local got=$(python3 -c "import json; f=json.load(open('$O/$name/fit.json'))['fit']; print(f['verdict']); print('; '.join(f['issues']))" 2>/dev/null || echo "NO_FIT")
  local v=$(echo "$got" | head -1) iss=$(echo "$got" | tail -n +2)
  if [ "$v" = "$want" ] && { [ -z "$needle" ] || echo "$iss" | grep -q "$needle"; }; then echo "ok   $name: $v ${iss:0:160}"
  else echo "BAD  $name: wanted $want${needle:+ ($needle)}, got $v ${iss:0:300}"; FAILS=$((FAILS + 1)); fi
}
fault() { run $P/plant_fault_fixture.py -- fault $1 $2 $3 > $O/fault_$1.log 2>&1 || { tail -5 $O/fault_$1.log; exit 1; }; }
judge good_apple $P/species.json wild_apple_tree $O/apple.glb PASS
judge good_wheat $P/species.json emmer_wheat $O/wheat.glb PASS
fault lean $O/apple.glb $O/apple_lean.glb;               judge apple_lean $P/species.json wild_apple_tree $O/apple_lean.glb FIX 'leans'
fault scale3 $O/apple.glb $O/apple_scale3.glb;           judge apple_scale3 $P/species.json wild_apple_tree $O/apple_scale3.glb FIX 'species 5.00'
fault float_trunk $O/apple.glb $O/apple_float.glb;       judge apple_float $P/species.json wild_apple_tree $O/apple_float.glb FIX 'trunk floats'
fault leaves_off $O/apple.glb $O/apple_leaves_off.glb;   judge apple_leaves_off $P/species.json wild_apple_tree $O/apple_leaves_off.glb FIX 'float off the branches'
judge apple_shrinks $O/species_shrink.json wild_apple_tree $O/apple.glb FIX 'shrinks'
fault crop_float $O/wheat.glb $O/wheat_float.glb;        judge wheat_float $P/species.json emmer_wheat $O/wheat_float.glb FIX 'float above the ground'
fault crop_sparse $O/wheat.glb $O/wheat_sparse.glb;      judge wheat_sparse $P/species.json emmer_wheat $O/wheat_sparse.glb FIX 'sown at'
fault crop_scatter $O/wheat.glb $O/wheat_scatter.glb;    judge wheat_scatter $P/species.json emmer_wheat $O/wheat_scatter.glb FIX 'not in rows'
# wind on the built glbs: every LOD's values read back from the exported file must hold together
for x in good_apple:wild_apple_tree:tree good_wheat:emmer_wheat:crop; do IFS=: read d id k <<< "$x"; N=$((N + 1))
  r=$(run $P/plant_fault_fixture.py -- sway $k $O/$d/${id}_bl.glb 2>&1 | grep '^SWAY_CHECK' || echo 'SWAY_CHECK {"error": ["no output"]}')
  if python3 -c "import json,sys; d=json.loads(sys.argv[1].split(' ',1)[1]); sys.exit(1 if any(d.values()) else 0)" "$r"; then echo "ok   wind $d: ${r:11:200}"
  else echo "BAD  wind $d: ${r:11:400}"; FAILS=$((FAILS + 1)); fi
done
echo "PLANT_FAULTS $([ $FAILS = 0 ] && echo PASS || echo FAIL) $((N - FAILS)) of $N"
python3 $P/plant_checks_test.py
[ $FAILS = 0 ]

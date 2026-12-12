#!/bin/bash
# Why does the roundhouse read as a render (realness ~ -11) when the longhouse with the same shot reads -4.5?
# One hut, many shot variants, one photo_ref pass:  bash hut_lab.sh OUT_DIR
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$P/../qa; O=$1; mkdir -p $O/tex
B=$W/blender/blender; [ -x $B ] || B=blender
$B -b -P $P/hut.py -- $O/hut.glb $O/tex 2 6.5 > $O/hut.log 2>&1
$B -b -P $P/longhouse.py -- $O/long.glb $O/tex 1 15 6.2 > $O/long.log 2>&1
BASE="FIELD_GRASS=grass_medium_01,grass_medium_02;FIELD_EDGE=3500;FIELD_GRASS_N=1500;FIELD_DRY=0.6;FRONT_TURN=3;GROUND=leafy_grass"
VARS=${VARS:-"base|$BASE nodof|$BASE;DOF=0 turn40|$BASE;DOF=0;FRONT_TURN=40 side|$BASE;DOF=0;SUN_OFF_DEG=90 far|$BASE;DOF=0;FILL=0.6 bare|FIELD_GRASS=none;DOF=0;FRONT_TURN=3 hills|$BASE;DOF=0;BACKPLATE=rolling_hills shut|$BASE;DOF=0;OPEN_DOORS=0"}
rs=''
for v in $VARS; do n=${v%%|*}; e=${v#*|}
  env $(echo $e | tr ';' ' ') HDRI_CACHE=$W/hdri $B -b -P $Q/prop_shot.py -- $O/hut.glb $W/src/public/tex/pbr $W/src/public/sky $O/hut_$n.png late_afternoon 720 > $O/hut_$n.log 2>&1
  rs="$rs\"$O/hut_$n.png\","
done
env $(echo "$BASE;DOF=0" | tr ';' ' ') HDRI_CACHE=$W/hdri $B -b -P $Q/prop_shot.py -- $O/long.glb $W/src/public/tex/pbr $W/src/public/sky $O/long_nodof.png late_afternoon 720 > $O/long_nodof.log 2>&1
echo "[{\"id\": \"roundhouse\", \"query\": \"iron age roundhouse\", \"n\": 30, \"renders\": [${rs%,}]}, {\"id\": \"longhouse\", \"query\": \"reconstructed neolithic longhouse\", \"n\": 30, \"renders\": [\"$O/long_nodof.png\"]}]" > $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
for k, x in r.items():
  for v in x.get('renders', []): print('LAB', k, v['render'].split('/')[-1], 'realness_z', v.get('realness_z'), 'rank', v['clip_rank'], v['stat_z'])
PY
trap - ERR; if [ $F = 0 ]; then echo HUT_LAB_DONE; else echo HUT_LAB_DONE "with $F failed step(s)"; exit 1; fi

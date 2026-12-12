#!/bin/bash
# hutlab1 showed the shot does not matter (-10.5..-11.3 across 8 shot variants): vary the MODEL instead.
#   bash hut_lab2.sh OUT_DIR
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$P/../qa; O=$1; mkdir -p $O/tex
B=$W/blender/blender; [ -x $B ] || B=blender
SHOT="FIELD_GRASS=grass_medium_01,grass_medium_02;FIELD_EDGE=3500;FIELD_GRASS_N=1500;FIELD_DRY=0.6;FRONT_TURN=3;GROUND=leafy_grass;DOF=0"
VARS="base|X=1 nocourse|HUT_COURSE=0 nostreak|HUT_STREAK=0 fine|HUT_S=240;HUT_ROWS=160 clean|HUT_COURSE=0;HUT_STREAK=0;HUT_S=240;HUT_ROWS=160 bigcourse|HUT_COURSE=0.12;HUT_S=240;HUT_ROWS=160"
rs=''
for v in $VARS; do n=${v%%|*}; e=${v#*|}
  env $(echo $e | tr ';' ' ') $B -b -P $P/hut.py -- $O/hut_$n.glb $O/tex 2 6.5 > $O/hut_$n.log 2>&1
  env $(echo $SHOT | tr ';' ' ') HDRI_CACHE=$W/hdri $B -b -P $Q/prop_shot.py -- $O/hut_$n.glb $W/src/public/tex/pbr $W/src/public/sky $O/shot_$n.png late_afternoon 720 > $O/shot_$n.log 2>&1
  rs="$rs\"$O/shot_$n.png\","
done
echo "[{\"id\": \"roundhouse\", \"query\": \"iron age roundhouse\", \"n\": 30, \"renders\": [${rs%,}]}]" > $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
for k, x in r.items():
  for v in x.get('renders', []): print('LAB', k, v['render'].split('/')[-1], 'realness_z', v.get('realness_z'), 'rank', v['clip_rank'], v['stat_z'])
PY
trap - ERR; if [ $F = 0 ]; then echo HUT_LAB_DONE; else echo HUT_LAB_DONE "with $F failed step(s)"; exit 1; fi

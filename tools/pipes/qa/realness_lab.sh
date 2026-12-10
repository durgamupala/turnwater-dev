#!/bin/bash
# Which shot settings make REAL scanned objects read as photos (CLIP realness z vs real photos)?
#   bash realness_lab.sh CONTROLS_DIR OUT_DIR   (CONTROLS_DIR has <id>_bl.glb or <id>.glb from props run.sh)
W=/workspace; Q=$(cd "$(dirname "$0")" && pwd); C=$1; O=$2; mkdir -p $O
declare -A QRY=([boulder_01]='boulder in a field' [dead_tree_trunk]='fallen tree trunk' [stone_fire_pit]='stone campfire ring')
VARS="base| bp_meadow_post|BACKPLATE=meadow_2;CAMERA_POST=1 bp_meadow_post_grass|BACKPLATE=meadow_2;CAMERA_POST=1;FIELD_GRASS=grass_medium_01,grass_medium_02 bp_meadow_post_bare|BACKPLATE=meadow_2;CAMERA_POST=1;FIELD_GRASS=none bp_hills_post_grass|BACKPLATE=rolling_hills;CAMERA_POST=1;FIELD_GRASS=grass_medium_01,grass_medium_02"
items='['
for id in boulder_01 dead_tree_trunk stone_fire_pit; do
  g=$(ls $C/${id}_bl.glb $C/$id.glb $C/$id/$id.gltf 2>/dev/null | head -1); [ -n "$g" ] || { echo "no control $id"; continue; }
  rs=''
  for v in $VARS; do n=${v%%|*}; e=${v#*|}
    env $(echo $e | tr ';' ' ') HDRI_CACHE=$W/hdri $W/blender/blender -b -P $Q/prop_shot.py -- $g $W/src/public/tex/pbr $W/src/public/sky $O/${id}_$n.png late_afternoon 640 > $O/${id}_$n.log 2>&1
    rs="$rs\"$O/${id}_$n.png\","
  done
  items="$items{\"id\": \"$id\", \"query\": \"${QRY[$id]}\", \"n\": 30, \"renders\": [${rs%,}]},"
done
echo "${items%,}]" > $O/items.json
python3 $Q/photo_ref.py $O/items.json $O/photo
python3 - $O/photo/photo_ref.json <<'PY'
import json, sys
r = json.load(open(sys.argv[1]))
for k, x in r.items():
  for v in x.get('renders', []): print('LAB', k, v['render'].split('/')[-1], 'realness_z', v.get('realness_z'), 'rank', v['clip_rank'], v['stat_z'])
PY

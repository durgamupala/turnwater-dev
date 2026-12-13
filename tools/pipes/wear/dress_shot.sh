#!/bin/bash
# Dressed field shot of any people-pipeline body (people thread, 13 Dec: humans3 D bodies through the people photo bar).
#   bash dress_shot.sh BODY_BL.glb NAME OUT_DIR [items, default cotton_tee,denim_jeans,trainers] [MOTION.glb]
# Builds each item on the body (make.py, 2 clips: this is a look, the fit gates run elsewhere), layers them with
# outfit.py, exports one Idle-posed glb (body + hair/extras + garments) and shoots it with qa/prop_shot.py
# -> OUT_DIR/NAME/dressed_field.png (+ dressed_idle.glb). BLENDER as in run.sh.
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; SRC=$(cd $P/../../.. && pwd)
BG=$1; NM=$2; OD=$3/$2; IT=${4:-cotton_tee,denim_jeans,trainers}; MO=${5:-$P/bodies/game_motion_fit.glb}
RUN=${BLENDER:-"${W:-/workspace}/blender/blender -b -P"}   # same runner convention as run.sh (CPU: BLENDER=$P/bpy_run.sh)
mkdir -p $OD; glbs=()
for id in ${IT//,/ }; do o=$OD/$id; mkdir -p $o
  CLIPS=Idle_Loop,Walk_Loop CLIP_FPS=0 $RUN $P/make.py -- $BG $P/wear.json $id $o $MO > $o/make.log 2>&1 || true
  grep -E '^WEAR ' $o/make.log | cut -c1-120 || true
  [ -f $o/${id}_worn_bl.glb ] && glbs+=($o/${id}_bl.glb) || echo "DRESS_MAKE_FAIL $NM $id"
done
OUTFIT_IDLE=$OD/dressed_idle.glb OUTFIT_SHEET=${OUTFIT_SHEET:-0} $RUN $P/outfit.py -- $BG $MO $OD/outfit ${glbs[@]} > $OD/outfit.log 2>&1 || true
grep -E '^(LAYER|OUTFIT_IDLE)' $OD/outfit.log || true
[ -f $OD/dressed_idle.glb ] || { echo "DRESS_FAIL $NM"; exit 1; }
UPMASK=1 CAM_ELEV=${WEAR_ELEV:-6} $RUN $Q/prop_shot.py -- $OD/dressed_idle.glb $SRC/public/tex/pbr $SRC/public/sky $OD/dressed_field.png late_afternoon ${RES:-640} > $OD/field.log 2>&1 || true
[ -f $OD/dressed_field.png ] && echo "DRESS_DONE $OD/dressed_field.png" || echo "DRESS_FIELD_FAIL $NM"

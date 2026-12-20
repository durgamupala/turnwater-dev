#!/bin/bash
# Ama era I figure: hair shell + dressed rig -> composed judge glb (all whole-body fixes, 20 Dec).
#   ama_full.sh SHELL DRESSED LM3D TEX_PAD CLSMAP CLSNPY OUT.glb      (TEX_PAD = pad_tex.py output of the neck-fixed texture)
set -e; H=$(dirname $(readlink -f $0)); B=${BLENDER:-/tmp/blw}; SWAP=${SWAP:-/tmp/hide/swap_tex.py}
SH=$1; DR=$2; LM=$3; TX=$4; CM=$5; CN=$6; OUT=$7; W=$(mktemp -d)
HAIR_MATTE=${HAIR_MATTE:-1} NECK_D_CM=${NECK_D_CM:-2.5} NECK_TOP_CM=${NECK_TOP_CM:-6} HAIR_THROAT_CM=${HAIR_THROAT_CM:-10} HAIR_THROAT_BACK=${HAIR_THROAT_BACK:-0.07} CLOTH_CUT=1 FRAG_MIN=400 HAND_KEEP=.15 DBODY_RGB=${DBODY_RGB:-64,44,34} NECK_KEEP_CM=18 CLSNPY=$CN BACK_KEEP_CM=-2 \
  $B -b -P $H/compose_dressed.py -- $SH $DR $LM $W/a.glb | grep -E "COMPOSE|NECK_KEEP|HAND_KEEP"
$B -b -P $SWAP -- $W/a.glb $TX $CM $W/b.glb | grep SWAP_DONE
$B -b -P $H/hand_mirror.py -- $W/b.glb $W/c.glb | grep HAND_MIRROR
HOLE_SIDES=12 WRAP_TEX=$TX WRAP_START=-.05 WRAP_LEN=.1 $B -b -P $H/wrist_wrap.py -- $W/c.glb $W/d.glb | grep -E "WRAP |BLUE|HOLE"
UVS_DARK=.7 UVS_TEX=$TX $B -b -P $H/uv_shards.py -- $W/d.glb $OUT | grep UV_SHARDS
rm -rf $W; echo AMA_FULL $OUT

#!/bin/bash
# Ama era I figure: hair shell + dressed rig -> composed judge glb (all whole-body fixes, 20 Dec).
# chain: compose -> swap_tex -> hand_swap (D-body hands; HAND_SWAP=0: hand_mirror) -> wrist_wrap -> uv_shards -> neck_resurf (torn scan throat -> clean baked patch) -> hand_shape
#   ama_full.sh SHELL DRESSED LM3D TEX_PAD CLSMAP CLSNPY OUT.glb      (TEX_PAD = pad_tex.py output of the neck-fixed texture)
set -e; H=$(dirname $(readlink -f $0)); B=${BLENDER:-/tmp/blw}; SWAP=${SWAP:-/tmp/hide/swap_tex.py}
SH=$1; DR=$2; LM=$3; TX=$4; CM=$5; CN=$6; OUT=$7; W=$(mktemp -d)
ARM_CUT=${ARM_CUT:-.5} ARM_CUT_HAND=${ARM_CUT_HAND:-.3} HAIR_MATTE=${HAIR_MATTE:-1} NECK_D_CM=${NECK_D_CM:-0} CLOTH_TOP_CM=${CLOTH_TOP_CM:-0} NECK_TOP_CM=${NECK_TOP_CM:-6} HAIR_THROAT_CM=${HAIR_THROAT_CM:-10} HAIR_THROAT_BACK=${HAIR_THROAT_BACK:-1} CLOTH_CUT=1 FRAG_MIN=400 HAND_KEEP=.15 DBODY_RGB=${DBODY_RGB:-72,52,42} NECK_KEEP_CM=18 CLSNPY=$CN BACK_KEEP_CM=-2 \
  $B -b -P $H/compose_dressed.py -- $SH $DR $LM $W/a.glb | grep -E "COMPOSE|NECK_KEEP|HAND_KEEP"
$B -b -P $SWAP -- $W/a.glb $TX $CM $W/b.glb | grep SWAP_DONE
if [ "${HAND_SWAP:-1}" = 1 ]; then HS_DROP_W=${HS_DROP_W:-.01} HS_KEEP_W=${HS_KEEP_W:-.02} HS_TIP_SHORT=${HS_TIP_SHORT:-.8} $B -b -P $H/hand_swap.py -- $W/b.glb ${HAND_SRC:-$DR} $W/c.glb | grep -E "HAND_SWAP|HS_"  # D-body hands (clean fingers) in place of the scan hands
else HM_W=${HM_W:-.85} HM_DROP_W=${HM_DROP_W:-.05} $B -b -P $H/hand_mirror.py -- $W/b.glb $W/c.glb | grep HAND_MIRROR; fi
WRAP_TUBE=${WRAP_TUBE:-0} WRAP_MAT_FROM=${WRAP_MAT_FROM:-hide_coat_ama_long} WRAP_TINT=${WRAP_TINT:-.48,.36,.27} WRAP_CUT_UP=${WRAP_CUT_UP:-.04} WRAP_CUT_IN=${WRAP_CUT_IN:-.014} WRAP_OFS=${WRAP_OFS:-.004} HOLE_SIDES=12 WRAP_TEX=$TX WRAP_START=${WRAP_START:--.067} WRAP_LEN=${WRAP_LEN:-.072} $B -b -P $H/wrist_wrap.py -- $W/c.glb $W/d.glb | grep -E "WRAP |BLUE|HOLE"
UVS_DARK=.7 UVS_TEX=$TX $B -b -P $H/uv_shards.py -- $W/d.glb $W/e.glb | grep UV_SHARDS
LOCK_ZMAX_CM=${LOCK_ZMAX_CM:-100} $B -b -P $H/lock_weights.py -- $W/e.glb $LM $W/e2.glb | grep LOCK_WEIGHTS  # hair shell skinned to the shoulder swung onto the tunic as a black sheet (arms down)
$B -b -P $H/neck_resurf.py -- $W/e2.glb $LM $W/f.glb | grep -E "NR_(SCAN|GAIN|BAKE)"
if [ "${HAND_SHAPE:-1}" = 1 ] && [ "${HAND_SWAP:-1}" = 1 ]; then $B -b -P $H/hand_shape.py -- $W/f.glb $OUT | grep HAND_SHAPE; else cp $W/f.glb $OUT; fi  # D fingers: thicker, shorter, fan closed, relaxed curl
[ -n "$KEEP" ] && cp $W/e2.glb $KEEP; rm -rf $W; echo AMA_FULL $OUT  # KEEP: pre-neck_resurf figure (neck/jaw iterations)

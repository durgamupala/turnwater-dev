#!/bin/bash
# Ama phone game glbs, v2 (face/skin thread, 20 Dec 14:00 UTC). Blender collapse-decimate smeared texture across UV seams
# (flat wrong-colour shards on shirt/arms in game LODs); meshoptimizer simplify keeps attribute seams. The face skin is
# split off (split_head.py) and kept dense; everything else is thinned harder, borders locked so the cut stays closed.
#   build_phone2.sh FIG_SHELL.glb LM3D.json TEX CLSMAP CARDS_LOD0 CARDS_LOD1 OUTDIR
#   env SWAP (people gpu/swap_tex.py), BLENDER, GT (gltf-transform), LOCKW 1 (lock_weights.py), PAD 1 (pad_tex.py),
#       H0 1.0 / R0 0.31 (LOD0 head/rest ratio), H1 0.35 / R1 0.11 (LOD1), G0/G1 garment thin ratio (thin_rest.py, default off)
set -e; H=$(cd "$(dirname "$0")" && pwd); B=${BLENDER:-blender}; GT=${GT:-gltf-transform}
FIG=$1; LM=$2; TEX=$3; CLS=$4; C0=$5; C1=$6; O=$7; mkdir -p $O
if [ "${LOCKW:-1}" = 1 ]; then $B -b -P $H/lock_weights.py -- $FIG $LM $O/fig_lw.glb | grep LOCK_WEIGHTS; FIG=$O/fig_lw.glb; fi
if [ "${PAD:-1}" = 1 ]; then $B -b -P $H/pad_tex.py -- $FIG $TEX $O/tex_pad.jpg | grep PAD_TEX; TEX=$O/tex_pad.jpg; fi
$B -b -P ${SWAP:-$H/../gpu/swap_tex.py} -- $FIG $TEX $CLS $O/f0.glb | grep -E "SWAP_DONE"
$B -b -P $H/split_head.py -- $O/f0.glb $LM $O/head.glb $O/rest.glb | grep SPLIT
$GT weld $O/head.glb $O/head_w.glb > /dev/null; $GT weld $O/rest.glb $O/rest_w.glb > /dev/null
for L in 0 1; do
  if [ $L = 0 ]; then C=$C0; RH=${H0:-1.0}; RR=${R0:-0.31}; DL=0; else C=$C1; RH=${H1:-0.35}; RR=${R1:-0.11}; DL=1; fi
  if [ "$RH" = "1.0" ]; then cp $O/head_w.glb $O/h$L.glb; else $GT simplify $O/head_w.glb $O/h$L.glb --ratio $RH --error 0.01 --lock-border true > /dev/null; fi
  NODE_PATH=${GT_MODULES:-$(dirname $(dirname $(readlink -f $(command -v $GT))))/..} node $H/simplify_sel.cjs $O/rest_w.glb $O/r$L.glb $RR 0.05 | cut -c1-300
  $B -b -P $H/glb2blend.py -- $O/r$L.glb $O/r$L.blend | grep -c SAVED > /dev/null
  $B -b -P $H/join_cards.py -- $O/r$L.blend $O/h$L.glb $O/rh$L.blend | grep -E "JOINED"
  DROP_LASHES=$DL $B -b -P $H/join_cards.py -- $O/rh$L.blend $C $O/full$L.blend | grep -E "JOINED"
  if [ $L = 0 ]; then GR=${G0:-1}; DS=0; else GR=${G1:-1}; DS=1; fi
  if [ "$GR" != "1" ]; then THIN_DROP_SEWN=$DS THIN_DROP=$([ $L = 0 ] && echo "${DROP0:-}" || echo "${DROP1:-}") $B -b -P $H/thin_rest.py -- $O/full$L.blend $O/full$L.blend $GR | grep THIN_REST; fi
  $B -b -P $H/game_pack.py -- $O/full$L.blend $O/raw_lod$L.glb 2048 1024 | grep GAME_PACK
  $GT meshopt $O/raw_lod$L.glb $O/ama_phone_lod$L.glb | tail -1
done

#!/bin/bash
# Ama phone game glbs (face/skin thread, 20 Dec): shell figure + era texture + roughness -> LOD0/LOD1 bodies (normal baked)
# -> hair cards joined -> 2K/1K webp -> meshopt.  build_phone.sh FIG_SHELL.glb TEX CLSMAP ROUGH CARDS_LOD0 CARDS_LOD1 OUTDIR
# env SWAP (people thread gpu/swap_tex.py), BLENDER (blender CLI), GT (gltf-transform CLI), BODY0 38000, BODY1 14000
set -e; H=$(cd "$(dirname "$0")" && pwd); B=${BLENDER:-blender}; GT=${GT:-gltf-transform}
FIG=$1; TEX=$2; CLS=$3; RO=$4; C0=$5; C1=$6; O=$7; mkdir -p $O/lod
$B -b -P ${SWAP:-$H/../gpu/swap_tex.py} -- $FIG $TEX $CLS $O/f0.glb | grep -E "SWAP_DONE"
if [ "$RO" = "-" ]; then cp $O/f0.glb $O/f1.glb; else $B -b -P $H/set_scan_tex.py -- $O/f0.glb $TEX $O/f1.glb $RO | grep -E "SET_SCAN_TEX"; fi   # ROUGH "-": keep the figure's own maps
$B -b -P $H/game_lod.py -- $O/f1.glb $O/lod ${BODY0:-38000} ${BODY1:-14000} | grep GAME_LOD
for L in 0 1; do C=$C0; [ $L = 1 ] && C=$C1
  $B -b -P $H/join_cards.py -- $O/lod/body_lod$L.blend $C $O/lod/full_lod$L.blend | grep -E "JOINED|SHELL_TEX"
  $B -b -P $H/game_pack.py -- $O/lod/full_lod$L.blend $O/raw_lod$L.glb 2048 1024 | grep GAME_PACK
  $GT meshopt $O/raw_lod$L.glb $O/ama_phone_lod$L.glb | tail -1
done

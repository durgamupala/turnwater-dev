#!/bin/bash
# Ama phone pack, launch v8 settings (21 Dec): composed judge glb (ama_full.sh) -> LOD0/LOD1 game glbs.
#   ama_pack.sh FIG.glb LM3D TEX_PAD CLSMAP COILS_LOD0 COILS_LOD1 OUTDIR     (coils: coil_cut.py output)
# shell_dec thins the matte hair shell (meshopt can't); SEL includes ama_wrap; LOD1 THIN_MIN keeps neck and neckline.
set -e; H=$(dirname $(readlink -f $0)); B=${BLENDER:-/tmp/blw}; FIG=$1; LM=$2; TX=$3; CM=$4; C0=$5; C1=$6; O=$7; mkdir -p $O
$B -b -P $H/shell_dec.py -- $FIG $O/s4.glb .4 > /dev/null; $B -b -P $H/shell_dec.py -- $FIG $O/s25.glb .25 > /dev/null
C="BLENDER=$B GT=${GT:-/tmp/gt/node_modules/.bin/gltf-transform} GT_MODULES=${GT_MODULES:-/tmp/gt/node_modules} SWAP=${SWAP:-/tmp/hide/swap_tex.py} PAD=0 LOCKW=0 SEL=^ama_(hands|back|wrap) R0=.26 H1=.3 G0=.13 G1=.035"
env $C R1=.3 THIN_MIN='skirt:.13' bash $H/build_phone2.sh $O/s4.glb $LM $TX $CM $C0 $C1 $O/a | grep -E "GAME_PACK" | cut -c1-80
env $C R1=.06 THIN_MIN=${THIN_MIN1:-'skirt:.04,neck_skin:.7,coat_ama_long:.09,ama_long_cuffband:.035,belt:.12'} bash $H/build_phone2.sh $O/s25.glb $LM $TX $CM $C0 $C1 $O/b | grep -E "GAME_PACK" | cut -c1-80
cp $O/a/ama_phone_lod0.glb $O/ama_phone_lod0.glb; cp $O/b/ama_phone_lod1.glb $O/ama_phone_lod1.glb; echo AMA_PACK $O

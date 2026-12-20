#!/bin/bash
# Ch1 tribe hair (20 Dec): per person, strands from the hair_styles.json preset on the head-grafted rigged figure, then
# phone cards (LOD0 ~5k tris, LOD1 ~1k, 512 atlas) skinned to the same skeleton, plus the figure with its baked hair shell
# pulled in + darkened (the cards need it: the image-to-3D hair is a solid mesh).
#   bash tribe_hair.sh FIG_head_bl.glb ID OUT_DIR [style colour]    (style/colour default: hair_styles.json "tribe"[ID])
set -e; H=$(cd "$(dirname "$0")" && pwd); FIG=$1; ID=$2; OUT=$3; mkdir -p $OUT; W=/tmp/tribe_hair_$ID; mkdir -p $W
B=${BPY:-/tmp/bpyenv/bin/python}
read STY COL < <(python3 -c "import json,sys;j=json.load(open('$H/hair_styles.json'));print(*(sys.argv[1:3] if len(sys.argv)>2 else j['tribe']['$ID']))" ${4:-} ${5:-})
case $STY in tied_back|short_crop|messy|short_coils) HUGD=0.75;; *) HUGD=0.3;; esac
echo "TRIBE_HAIR $ID $STY $COL"
$B $H/coil_fibres.py -- $FIG - $W/s.blend --style $STY --colour $COL --front ${FRONT:-0,-1} ${SHOT:+--shot $OUT/${ID}_hair_shot --spp 32 --dist 1.1 --views front,q34,back} | grep COIL_FIBRES
N=$(python3 -c "import numpy as np;print(len(np.load('$W/s_rings.npy')))")
# LOD0: ~5k tris = rings x 2 crossed cards x 4 segments x 2; LOD1: ~1k = rings x 1 card x 4 x 2. Fewer rings -> wider cards.
K0=$(( ${TRIS0:-5000} / 16 )); K1=$(( ${TRIS1:-1000} / 8 ))
W0=$(python3 -c "import math;print(round(min(3.0,max(1.0,1.1*math.sqrt($N/$K0))),2))"); W1=$(python3 -c "import math;print(round(min(4.0,max(1.0,1.2*math.sqrt($N/$K1))),2))")
$B $H/coil_cards.py -- $W/s_rings.npy $OUT --style $STY --colour $COL --atlas 512 --rig $FIG ${TONE:+--tone $TONE} --rim 2.5 --hug ${HUG:-$HUGD} --stand-max ${STAND:-0.015} --keep $K0 --wmul $W0 --seg 4 --name ${ID}_hair --glb ${ID}_hair.glb | grep COIL_CARDS
$B $H/coil_cards.py -- $W/s_rings.npy $W/l1 --style $STY --colour $COL --atlas 512 --rig $FIG ${TONE:+--tone $TONE} --rim 2.5 --hug ${HUG:-$HUGD} --stand-max ${STAND:-0.015} --keep $K1 --wmul $W1 --seg 4 --cross 0 --name ${ID}_hair_lod1 --glb ${ID}_hair_lod1.glb | grep COIL_CARDS
cp $W/l1/${ID}_hair_lod1.glb $OUT/
$B $H/coil_cards.py -- $W/s_rings.npy $W/fig --fig-blend $W/s.blend --no-cards 1 --atlas 64 --spp 1 --glb ${ID}_fig_shell.glb | grep COIL_CARDS
cp $W/fig/${ID}_fig_shell.glb $OUT/; echo "TRIBE_HAIR_DONE $ID rings=$N lod0=$K0 lod1=$K1"

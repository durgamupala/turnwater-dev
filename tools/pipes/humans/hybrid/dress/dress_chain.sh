#!/bin/bash
# usage: dchain.sh NAME  (env DRESS_* passed through)
set -e; N=$1; H=/home/user/turnwater-dev/tools/pipes/humans; cd $H
DRESS_LEATHER_DIR=/tmp/wear_tex timeout 900 /tmp/blw -b -P hybrid/scan_dress.py -- /tmp/gp/r7_hide1.glb /tmp/hs/R/ama42/D/ama_base_bl.glb /tmp/gp/clsmap4.png ${OUTDIR:-/tmp/gp}/$N.glb ${GARMENTS:-/tmp/gp/wd/hide_coat_ama_bl.glb /tmp/gp/wd/hide_leggings_bl.glb /tmp/gp/wd/hide_shoes_bl.glb} 2>&1 | grep "DRESS_DONE\|DRESS band\|Error\|Traceback"
POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.25 timeout 600 /tmp/blw -b -P param/pose_idle.py -- ${OUTDIR:-/tmp/gp}/$N.glb motion/mocap_fit.glb /tmp/gp/${N}_it.glb 2>&1 | grep POSE_IDLE
cd hair; timeout 900 /tmp/blw -b -P scan_fibres.py -- /tmp/gp/${N}_it.glb ${OUTDIR:-/tmp/gp}/$N.blend --rig ${OUTDIR:-/tmp/gp}/$N.glb --n 60000 --curl 0.005 --facew 0.38 2>&1 | grep -c SCAN_FIBRES
cd ../gpu; for y in -26 154; do GPU=0 timeout 900 /tmp/blw -b -P shot.py -- ${OUTDIR:-/tmp/gp}/$N.blend /tmp/gp/r/${N}_$y.png $y 2.0 50 0.6 48 >/dev/null 2>&1; done
/workspace/mpenv/bin/python -c "
from PIL import Image; a=[Image.open('/tmp/gp/r/${N}_%d.png'%y).convert('RGB') for y in (-26,154)]; w,h=a[0].size; o=Image.new('RGB',(2*w,h)); [o.paste(x,(i*w,0)) for i,x in enumerate(a)]; o.save('/tmp/gp/r/${N}_chk.jpg')"
echo DONE /tmp/gp/r/${N}_chk.jpg

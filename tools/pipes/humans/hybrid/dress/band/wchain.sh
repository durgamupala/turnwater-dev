#!/bin/bash
# wchain.sh NAME : band man (walker scan 042-018) dress chain
N=$1; H=/home/user/turnwater-dev/tools/pipes/humans; cd $H; source /tmp/bm/wenv.sh
SKIRT_SLIT_CM=0 SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=${SOV:-3} /tmp/blw -b -P hybrid/hide_skirt.py -- ${COAT:-$W/hide_coat_ama_long_bl.glb} /tmp/hs/R/walkerK/D/walker_base_bl.glb $W/hide_coat_skirt_bl.glb 2>&1 | grep SKIRT_DONE
DRESS_LEATHER_DIR=/tmp/wear_tex timeout 900 /tmp/blw -b -P hybrid/scan_dress.py -- ${RIG:-/tmp/bm/w5_bl.glb} /tmp/bm/walker_D_toned_bl.glb /tmp/bm/clsmap.png /tmp/bm/$N.glb $GARMENTS 2>&1 | grep "DRESS_DONE\|DRESS moc\|DRESS neck\|DRESS jaw\|DRESS belt\|DRESS cuff\|Error\|Traceback"
POSE_FINGERS_CURL=12 HEAD_LIFT_DEG=${HL:-0} POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.25 timeout 600 /tmp/blw -b -P param/pose_idle.py -- /tmp/bm/$N.glb motion/mocap_fit.glb /tmp/bm/${N}_it.glb 2>&1 | grep POSE_IDLE
cd hair; timeout 900 /tmp/blw -b -P scan_fibres.py -- /tmp/bm/${N}_it.glb /tmp/bm/$N.blend --rig /tmp/bm/$N.glb --n ${HAIRN:-30000} ${FOPT:---curl 0.003 --facew 0.38 --len 0.04 --luma 0.16 --sh-luma 0 --crown-z -0.015 --shell-smooth 24 --shell-in 0.012} 2>&1 | grep -oE "\"(strands|crown_faces)\": [0-9]+|Error.*"
cd ../gpu; mkdir -p /tmp/bm/r; for y in -26 154; do GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/bm/$N.blend /tmp/bm/r/${N}_$y.png $y 2.2 50 0.65 48 >/dev/null 2>&1; done
/workspace/mpenv/bin/python -c "
from PIL import Image; a=[Image.open('/tmp/bm/r/${N}_%d.png'%y).convert('RGB') for y in (-26,154)]; w,h=a[0].size; o=Image.new('RGB',(2*w,h)); [o.paste(x,(i*w,0)) for i,x in enumerate(a)]; o.save('/tmp/bm/r/${N}_chk.jpg')"
echo WCHAIN_DONE /tmp/bm/r/${N}_chk.jpg

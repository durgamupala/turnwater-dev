#!/bin/bash
# post.sh IN.glb NAME : pose + fibres + neck renders
IN=$1; N=$2; H=/home/user/turnwater-dev/tools/pipes/humans; cd $H
HEAD_LIFT_DEG=${HL:-0} HEAD_YAW_DEG=${HY:-0} HEAD_ROLL_DEG=${HR:-0} HEAD_UP_CM=${HU:-0} CLAV_DOWN_DEG=${CD:-0} POSE_FINGERS_REST=1 POSE_FINGERS_CURL=12 POSE_ARM_OUT_DEG=8 POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.25 timeout 600 /tmp/blw -b -P param/pose_idle.py -- $IN motion/mocap_fit.glb /tmp/bm/${N}_it.glb 2>&1 | grep POSE_IDLE
cd hair; timeout 900 /tmp/blw -b -P scan_fibres.py -- /tmp/bm/${N}_it.glb /tmp/bm/$N.blend --rig $IN --n 30000 --curl 0.003 --facew 0.38 --len 0.04 --luma 0.16 --sh-luma 0 --crown-z -0.015 --shell-smooth 24 --shell-in 0.012 2>&1 | grep -oE '"strands": [0-9]+|Error.*'
cd ../gpu; for y in -26 64 154; do /tmp/blw -b -P shot.py -- /tmp/bm/$N.blend /tmp/bm/r/${N}n_$y.png $y 0.75 50 0.22 48 >/dev/null 2>&1; done
/workspace/mpenv/bin/python -c "
from PIL import Image
ims=[Image.open('/tmp/bm/r/${N}n_%d.png'%y).convert('RGB') for y in (-26,64,154)]
w,h=ims[0].size; c=Image.new('RGB',(w*3,h))
for i,im in enumerate(ims): c.paste(im,(i*w,0))
c.thumbnail((2400,900)); c.save('/tmp/bm/r/${N}n.jpg')"
echo POST_DONE

#!/bin/bash
# jchain.sh NAME : adult woman (Jade HSR0028-058) dress chain with Ama v10 garments
set -e; N=$1; H=/home/user/turnwater-dev/tools/pipes/humans; cd $H
source /tmp/gp/v7env.sh; source $H/hybrid/dress/v9w_moc_env.sh; source $H/hybrid/dress/v10_env.sh
export DRESS_BAND_WSRC=dress_body DRESS_BANDMASK= DRESS_DROP_HANDS=${DROPH:-0}
W=/tmp/jd/wd; GARMENTS="$W/hide_coat_ama_long_bl.glb $W/hide_coat_skirt_bl.glb $W/hide_leggings_ama_bl.glb $W/hide_shoes_ama_bl.glb $W/belt_pouch_bl.glb"
DRESS_LEATHER_DIR=/tmp/wear_tex timeout 900 /tmp/blw -b -P hybrid/scan_dress.py -- ${RIG:-/tmp/jd/r1_bl.glb} /tmp/jd/jade_D_toned_bl.glb /tmp/jd/clsmap.png /tmp/jd/$N.glb $GARMENTS 2>&1 | grep "DRESS_DONE\|Error\|Traceback"
if [ "${HL:-1}" = 1 ]; then HL_FMT=AUTO timeout 1200 /tmp/blw -b -P /mnt/project-files/turnwater/people/factory/hide_look.py -- /tmp/jd/$N.glb /tmp/jd/${N}_hl.glb 2>&1 | grep -i "error\|trace\|done" | head -5; mv /tmp/jd/${N}_hl.glb /tmp/jd/$N.glb; fi
POSE_FINGERS_CURL=12 HEAD_LIFT_DEG=${HLIFT:-0} HEAD_YAW_DEG=${HY:-0} HEAD_ROLL_DEG=${HR:-0} HEAD_UP_CM=${HU:-0} CLAV_DOWN_DEG=${CD:-0} POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.25 timeout 600 /tmp/blw -b -P param/pose_idle.py -- /tmp/jd/$N.glb motion/mocap_fit.glb /tmp/jd/${N}_it.glb 2>&1 | grep POSE_IDLE
cd hair; timeout 900 /tmp/blw -b -P scan_fibres.py -- /tmp/jd/${N}_it.glb /tmp/jd/$N.blend --rig /tmp/jd/$N.glb --n ${HAIRN:-60000} ${FOPT:---curl 0.0 --facew 0.38} 2>&1 | grep -oE "\"(strands|crown_faces)\": [0-9]+|Error.*"
cd ../gpu; mkdir -p /tmp/jd/r/${N}_8
for y in 0 45 90 135 180 225 270 315; do GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/jd/$N.blend /tmp/jd/r/${N}_8/y$y.png $((y-26)) 2.6 50 0.9 48 >/dev/null 2>&1; done
/workspace/mpenv/bin/python -c "
from PIL import Image
ims=[Image.open('/tmp/jd/r/${N}_8/y%d.png'%y).convert('RGB') for y in range(0,360,45)]
w,h=ims[0].size; c=Image.new('RGB',(w*4,h*2),'grey')
for i,im in enumerate(ims): c.paste(im,((i%4)*w,(i//4)*h))
c.save('/tmp/jd/r/${N}_8sides.jpg',quality=88); c.resize((c.width//3,c.height//3)).save('/tmp/jd/r/${N}_8sides_6m.jpg',quality=90)"
echo JCHAIN_DONE $N

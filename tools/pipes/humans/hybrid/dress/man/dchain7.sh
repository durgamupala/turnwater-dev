#!/bin/bash
# jchain.sh NAME : adult woman (Jade HSR0028-058) dress chain with Ama v10 garments
set -e; N=$1; H=/home/user/turnwater-dev/tools/pipes/humans; cd $H
source /tmp/gp/v7env.sh; source $H/hybrid/dress/v9w_moc_env.sh; source $H/hybrid/dress/v10_env.sh
export DRESS_DROP_BONES=${DDB:-Head} DRESS_BAND_WSRC=dress_body DRESS_BANDMASK= DRESS_DROP_HANDS=${DROPH:-0}
W=${WD:-/tmp/dv/wd}; GARMENTS="$W/hide_coat_ama_long_bl.glb $W/hide_coat_skirt_bl.glb $W/hide_leggings_ama_bl.glb $W/hide_shoes_ama_bl.glb $W/belt_pouch_bl.glb"
DRESS_LEATHER_DIR=/tmp/wear_tex timeout 900 /tmp/blw -b -P hybrid/scan_dress.py -- ${RIG:-/tmp/dv/r1_bl.glb} /tmp/dv/D_toned_bl.glb /tmp/dv/clsmap.png /tmp/dv/$N.glb $GARMENTS 2>&1 | grep "DRESS_DONE\|Error\|Traceback"
if [ "${HL:-1}" = 1 ]; then HL_FMT=AUTO timeout 1200 /tmp/blw -b -P /mnt/project-files/turnwater/people/factory/hide_look.py -- /tmp/dv/$N.glb /tmp/dv/${N}_hl.glb 2>&1 | grep -i "error\|trace\|done" | head -5; mv /tmp/dv/${N}_hl.glb /tmp/dv/$N.glb; fi
POSE_FINGERS_CURL=12 HEAD_LIFT_DEG=${HLIFT:-0} HEAD_YAW_DEG=${HY:-0} HEAD_ROLL_DEG=${HR:-0} HEAD_UP_CM=${HU:-0} CLAV_DOWN_DEG=${CD:-0} POSE_CLIP=Idle_Talk_Loop_cmu18_08 POSE_FRAC=0.25 timeout 600 /tmp/blw -b -P param/pose_idle.py -- /tmp/dv/$N.glb motion/mocap_fit.glb /tmp/dv/${N}_it.glb 2>&1 | grep POSE_IDLE
echo DCHAIN_DONE $N

#!/bin/bash
# usage: dress.sh NAME  (env TUNIC LEGS override colours)
N=$1; R=/home/user/el; H=$R/pp/tools/pipes/humans; BL=$R/blw; d=$R/e; W=${WD:-$d/wd}; E=/mnt/project-files/turnwater/tribe/scan_band/elder_inputs/D/elder_base_bl.glb
source <(sed "s#^W=.*#W=$W#" $H/hybrid/dress/v7env.sh)
[ -n "$LEGG" ] && GARMENTS=${GARMENTS//hide_leggings_ama_bl/$LEGG}
[ -n "$XENV" ] && export $XENV
export SKIRT_EASE_CM=${SEASE:-3.0} DRESS_UNDER_ERODE=${ERODE:-0} DRESS_DROP_BONES=${DROPB-Head} DRESS_BAND_WSRC=body DRESS_UNDER=${UNDER-dress_body:hide_leggings} DRESS_DROP_HANDS=${DROPH:-0} DRESS_BANDMASK= DRESS_PLAIN=${TUNIC:-98,80,60} DRESS_HIDE_RGB=${LEGS:-66,56,46}
cd $H/hybrid
[ -s $W/hide_coat_skirt_bl.glb ] || SKIRT_KNEE_FRAC=${KNEE:-0.65} SKIRT_SLIT_CM=0 SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=3 $BL hide_skirt.py -- $W/hide_coat_ama_long_bl.glb $E $W/hide_coat_skirt_bl.glb > $d/skirt.log 2>&1
grep -E "SKIRT_DONE|Error" $d/skirt.log | cut -c1-160
$BL scan_dress.py -- ${RIG:-$d/elder_rig_hf_bl.glb} $E $d/cls.png $d/$N.glb $GARMENTS ${EXTRA:-} > $d/dress_$N.log 2>&1
grep -E "DRESS_DONE|Error|Trace" $d/dress_$N.log | cut -c1-220 | tail -5

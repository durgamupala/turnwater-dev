#!/bin/bash
# band man v10c chain: skirt -> scan_dress -> hide_look   chain.sh NAME
N=$1; [ -n "$WDIR" ] && W0=$WDIR; I=/mnt/project-files/turnwater/tribe/scan_band/man_inputs; H=/tmp/gg/tools/pipes/humans; D=$H/hybrid/dress; W=${W0:-/tmp/bm/wd}
cd $H; sed "s#^W=.*#W=$W#" $I/wenv.sh > /tmp/bm/wenv_l.sh; source /tmp/bm/wenv_l.sh; source $D/v9w_moc_env.sh; source $D/v10_env.sh; [ -n "$XENV" ] && eval "export $XENV"
[ -f $W/hide_coat_skirt_bl.glb ] || SKIRT_SLIT_CM=0 SKIRT_EASE_CM=${SEASE:-2.2} SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=${SOV:-3} SKIRT_HEM_CM=1.0 /tmp/blw -b -P hybrid/hide_skirt.py -- $W/hide_coat_ama_long_bl.glb $I/walker_base_bl.glb $W/hide_coat_skirt_bl.glb 2>&1 | grep SKIRT_DONE
[ -f $W/belt_pouch_bl.glb ] || cp $I/wd/belt_pouch_bl.glb $W/
GARMENTS="$W/hide_coat_ama_long_bl.glb $W/hide_coat_skirt_bl.glb $W/hide_leggings_ama_bl.glb $W/hide_shoes_ama_bl.glb $W/belt_pouch_bl.glb"
mkdir -p /tmp/wear_tex; DRESS_LEATHER_DIR=/tmp/wear_tex timeout 1500 /tmp/blw -b -P hybrid/scan_dress.py -- ${RIG:-$I/w5_bl.glb} $I/walker_D_toned_bl.glb $I/clsmap.png /tmp/bm/$N.glb $GARMENTS 2>&1 | grep -E "DRESS_DONE|Error|Traceback|rror:"
cd /tmp/hl && HL_FMT=AUTO HL_NSTR=${HLN:-1.0} HL_MOTTLE=${HLM:-0.15} /tmp/blw -b -P hide_look.py -- /tmp/bm/$N.glb /tmp/bm/${N}_hl.glb 2>&1 | grep -E "HL wrote|rror"
echo CHAIN_DONE /tmp/bm/${N}_hl.glb

#!/bin/bash
# garments on david body
H=/home/user/turnwater-dev/tools/pipes/humans; W=/tmp/dv/wd; B=/tmp/hs/R/davidK/D/david_base_bl.glb; cd $H
source /tmp/gp/v7env.sh; source hybrid/dress/v9w_moc_env.sh; source hybrid/dress/v10_env.sh
R="bash /tmp/w8/tools/pipes/wear/bpy_run.sh"
cd /tmp/w8/tools/pipes/wear
$R make.py -- $B /tmp/jd/wear_jade_v10c.json hide_coat_ama_long $W > $W/coat.log 2>&1 &
$R make.py -- $B /tmp/jd/wear_jade_v10c.json hide_leggings_ama $W > $W/leg.log 2>&1 &
$R make.py -- $B $H/hybrid/dress/wear_ama_moc_v9w.json hide_shoes_ama $W > $W/shoes.log 2>&1 &
$R make.py -- $B /tmp/jd/wear_jade_v10c.json belt_pouch $W > $W/belt.log 2>&1 &
wait; ls $W/*_bl.glb
cd $H; SKIRT_SLIT_CM=0 SKIRT_EASE_CM=2.2 SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=3 SKIRT_HEM_CM=1.0 /tmp/blw -b -P hybrid/hide_skirt.py -- $W/hide_coat_ama_long_bl.glb $B $W/hide_coat_skirt_bl.glb 2>&1 | grep SKIRT_DONE
echo GARM_DONE

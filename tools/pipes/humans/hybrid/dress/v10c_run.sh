#!/bin/bash
# Ama v10c garments: wear_ama_v10c.json (coat convex .35 bridge 40 ease .022; leggings ease .012) + v10 env
N=${1:-v10c}; H=/home/user/turnwater-dev/tools/pipes/humans; W=/tmp/gp/wd10c; cd $H
source /tmp/gp/v7env.sh; source hybrid/dress/v9w_moc_env.sh; source hybrid/dress/v10_env.sh
[ -f $W/hide_coat_skirt_bl.glb ] || SKIRT_SLIT_CM=0 SKIRT_EASE_CM=2.2 SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=3 SKIRT_HEM_CM=1.0 /tmp/blw -b -P hybrid/hide_skirt.py -- $W/hide_coat_ama_long_bl.glb /tmp/hs/R/ama42/D/ama_base_bl.glb $W/hide_coat_skirt_bl.glb 2>&1 | grep SKIRT_DONE
GARMENTS="$W/hide_coat_ama_long_bl.glb $W/hide_coat_skirt_bl.glb $W/hide_leggings_ama_bl.glb $W/hide_shoes_ama_bl.glb /tmp/gp/wd/belt_pouch_bl.glb" /tmp/gp/dchain.sh $N 2>&1 | tail -1

#!/bin/bash
# usage: v7run.sh NAME  -> dress chain + 8 sides + close-ups into /tmp/gp/r/NAME/
N=$1; H=/home/user/turnwater-dev/tools/pipes/humans
cd $H && SKIRT_SLIT_CM=0 SKIRT_EASE_CM=${SKIRT_EASE_CM:-2.2} SKIRT_FLARE_CM=1.0 SKIRT_OVERLAP_CM=3 SKIRT_HEM_CM=${SKIRT_HEM_CM:-0.3} /tmp/blw -b -P hybrid/hide_skirt.py -- /tmp/gp/wd/hide_coat_ama_long_bl.glb /tmp/hs/R/ama42/D/ama_base_bl.glb /tmp/gp/wd/hide_coat_skirt_bl.glb 2>&1 | grep SKIRT_DONE
/tmp/gp/dchain.sh $N 2>&1 | tail -1
cd $H/gpu; mkdir -p /tmp/gp/r/$N
for y in -26 19 64 109 154 199 244 289; do GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/gp/$N.blend /tmp/gp/r/$N/s_$y.png $y 3.0 50 0.85 64 >/dev/null 2>&1; done
for spec in "neck_f -26 0.7 50 0.25" "neck_s 64 0.7 50 0.25" "neck_b 154 0.7 50 0.3" "wristL 30 0.7 50 0.78" "wristR -80 0.7 50 0.78" "hipL 64 0.9 50 0.85" "hipR 244 0.9 50 0.85" "hemB 154 0.9 50 0.9" "legsF -26 1.2 50 1.25" "legsB 154 1.2 50 1.25" "feet 19 1.0 50 1.5"; do set -- $spec; GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/gp/$N.blend /tmp/gp/r/$N/c_$1.png $2 $3 $4 $5 96 >/dev/null 2>&1; done
echo RUN_DONE $N $(ls /tmp/gp/r/$N | wc -l)

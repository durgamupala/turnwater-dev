#!/bin/bash
# mrun.sh NAME : band man dress chain + 8 sides + close-ups into /tmp/bm/r/NAME/
N=$1; H=/home/user/turnwater-dev/tools/pipes/humans
bash /tmp/bm/wchain.sh $N 2>&1 | tail -3
cd $H/gpu; mkdir -p /tmp/bm/r/$N
for y in -26 19 64 109 154 199 244 289; do GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/bm/$N.blend /tmp/bm/r/$N/s_$y.png $y 3.2 50 0.95 64 >/dev/null 2>&1; done
for spec in "neck_f -26 0.75 50 0.22" "neck_s 64 0.75 50 0.22" "neck_b 154 0.75 50 0.26" "wristL 30 0.75 50 0.86" "wristR -80 0.75 50 0.86" "hipL 64 0.95 50 0.95" "hipR 244 0.95 50 0.95" "hemB 154 0.95 50 1.0" "legsF -26 1.3 50 1.4" "legsB 154 1.3 50 1.4" "feet 19 1.0 50 1.65" "feetB 154 1.0 50 1.65"; do set -- $spec; GPU=0 timeout 900 /tmp/blw -b -P shot.py -- /tmp/bm/$N.blend /tmp/bm/r/$N/c_$1.png $2 $3 $4 $5 96 >/dev/null 2>&1; done
echo RUN_DONE $N $(ls /tmp/bm/r/$N | wc -l)

#!/bin/bash
# Planted faults for the spinning wheel drive sweep (use_check "drive"): each one must turn it FIX.
# Run: bash household/drive_faults.sh   (about 1 min per fault, CPU, WEATHER=0 SCAN_OFFLINE=1)
H=$(cd "$(dirname "$0")" && pwd); B=${BLENDER:-blender}
plant(){ name=$1; old=$2; new=$3; D=/tmp/fault_$name; rm -rf $D; mkdir -p $D
  mkdir -p $D/pp; cp -r $H/../. $D/pp/; ln -sfn $D/pp/household $D/hh; python3 - "$D/hh/make.py" "$old" "$new" <<'PY'
import sys; p,o,n=sys.argv[1:4]; s=open(p).read(); assert s.count(o)==1, o; open(p,'w').write(s.replace(o,n))
PY
  (cd $D/hh && WEATHER=0 SCAN_OFFLINE=1 $B -b -P make.py -- spinning_wheel spinning_wheel $D 1 > $D/make.log 2>&1)
  (cd $D/hh && $B -b -P use_check.py -- $D/spinning_wheel_bl.glb $D/use.json 2>&1 | grep -o 'USE_CHECK [A-Z]*') | tr '\n' ' '
  python3 -c "import json;d=json.load(open('$D/use.json'))['checks']['drive'];print('$name', 'drive pass', d['pass'], 'n_coll', d['n_collisions'], d['collisions'][:2], 'open', d['loop_open_at_deg'][:2], 'band', d['band_gap_m'])"
}
plant bore_tight "bushing((FX, my, FZ), Y_, 0.0103 if my < 0 else 0.0068," "bushing((FX, my, FZ), Y_, 0.0103 if my < 0 else 0.0045,"
plant eye_tight "bushing((0, 0, FL_), Y_, 0.0052, 0.011, 0.010)" "bushing((0, 0, FL_), Y_, 0.0035, 0.011, 0.010)"
plant arm_long "bm_turned((sx * 0.054, -0.113, 0), (sx * 0.054, -0.028, 0), AP, 12)" "bm_turned((sx * 0.054, -0.113, 0), (sx * 0.054, 0.065, 0), AP, 12)"
plant band_deep "rA, rB, rW = 0.0348, 0.0268, RW - 0.0042" "rA, rB, rW = 0.0330, 0.0268, RW - 0.0042"
plant band_loose "rA, rB, rW = 0.0348, 0.0268, RW - 0.0042" "rA, rB, rW = 0.0348, 0.0268, RW + 0.004"
plant footman_len "footman_len=round(FL_, 5)" "footman_len=round(FL_ + 0.03, 5)"
plant axle_solid "bushing((WX, sy * 0.06, WZ), Y_, 0.0098, 0.025, 0.03)" "bm_turned((WX, sy * 0.06 - 0.015, WZ), (WX, sy * 0.06 + 0.015, WZ), [(0.0, 0.05), (1.0, 0.05)], 20)"

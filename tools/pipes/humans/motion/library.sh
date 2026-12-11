#!/bin/bash
# Build the CMU motion library for the game skeleton: sparse-fetch the BVH clips in library.json, retarget all of
# them into one motion glb (same format as people/assets/motion.glb) + per-clip gate JSON.
#   bash library.sh OUT_DIR [BLENDER]
set -e; H=$(cd "$(dirname "$0")" && pwd); O=$1; BL=${2:-${BLENDER:-/workspace/blender/blender}}; mkdir -p $O
C=$O/cmu-src
if [ ! -d $C/.git ]; then git clone -q --depth 1 --filter=blob:none --no-checkout https://github.com/una-dinosauria/cmu-mocap.git $C; fi
ARGS=$(python3 - $H/library.json <<'PY'
import json, sys
L = json.load(open(sys.argv[1]))['clips']
f = lambda c: 'data/%03d/%s.bvh' % (int(c.split('_')[0]), c)
out = []
for slot, cs in L.items():
  for c in cs:
    up, _, low = c.partition('@')   # '79_12@13_04#600': upper body of 79_12 on the seated legs of 13_04 frame 600
    out.append('%s:%s_cmu%s' % (f(up), slot, up) + ('@%s#%s' % (f(low.split('#')[0]), low.split('#')[1]) if low else ''))
print(' '.join(out))
PY
)
FILES=$(for a in $ARGS; do echo ${a%%:*}; l=${a#*@}; [ "$l" != "$a" ] && echo ${l%%#*}; done | sort -u)
( cd $C && git checkout -q HEAD -- $FILES )
SPECS=$(for a in $ARGS; do b=$C/$a; echo ${b/@/@$C/}; done)
$BL -b -P $H/retarget.py -- $(dirname $H)/../people/assets/skeleton.glb $O/cmu_motion.glb $SPECS 2>&1 | grep -E '^RETARGET|Error' | cut -c1-260
# clips no mocap has (sleep on the side, hug): key poses on the same skeleton, added to the library
$BL -b -P $H/procedural.py -- $(dirname $H)/../people/assets/skeleton.glb $O/cmu_motion.glb $O/cmu_motion_p.glb 2>&1 | grep -E '^PROC|Error' | cut -c1-200
mv $O/cmu_motion_p.glb $O/cmu_motion.glb; mv $O/cmu_motion_p.json $O/cmu_motion.json

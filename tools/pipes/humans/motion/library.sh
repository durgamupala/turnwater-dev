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
print(' '.join('%s:%s_cmu%s' % ('data/%03d/%s.bvh' % (int(c.split('_')[0]), c), slot, c) for slot, cs in L.items() for c in cs))
PY
)
FILES=$(for a in $ARGS; do echo ${a%%:*}; done)
( cd $C && git checkout -q HEAD -- $FILES )
SPECS=$(for a in $ARGS; do echo $C/$a; done)
$BL -b -P $H/retarget.py -- $(dirname $H)/../people/assets/skeleton.glb $O/cmu_motion.glb $SPECS 2>&1 | grep -E '^RETARGET|Error' | cut -c1-260

#!/bin/bash
# Water pipeline on the pod: render sea / shore / river at N seeds (GPU Cycles), then the photo bar against real
# Commons photos of the same subject (qa/photo_ref.py: typicality, image stats, realness z).
#   bash water/run.sh OUT_DIR [N] [RES]
R=$1; N=${2:-3}; RES=${3:-1280}; W=/workspace; P=$(dirname $(readlink -f $0)); Q=$P/../qa
B=$W/blender/blender; [ -x $B ] || B=blender
mkdir -p $R/shots
for scene in ${SCENES:-sea shore river}; do for s in $(seq 1 $N); do
  SAMPLES=${SAMPLES:-160} GPU=1 $B -b -P $P/water.py -- $scene $R/shots/${scene}_$s.png $s $RES > $R/shots/${scene}_$s.log 2>&1 || true
  grep -h '^WATER_DONE\|^OCEAN\|Error' $R/shots/${scene}_$s.log | cut -c1-300
done; done
python3 - $R $N > $R/photo_items.json <<'PY'
import json, sys, os
R, N = sys.argv[1], int(sys.argv[2])
Q = {'sea': 'open sea surface', 'shore': 'waves on a sandy beach', 'river': 'lowland river'}   # sea = open water seen from a boat, not breaking surf (that is the shore scene)
print(json.dumps([{'id': '%s_%d' % (k, s), 'query': q, 'n': 30, 'renders': ['%s/shots/%s_%d.png' % (R, k, s)]}
                  for k, q in Q.items() for s in range(1, N + 1) if os.path.exists('%s/shots/%s_%d.png' % (R, k, s))]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo WATER_RUN_DONE

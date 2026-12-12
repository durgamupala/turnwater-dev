#!/bin/bash
# Real-person CONTROL for the people photo bar: real scans through the SAME field shot as our people, judged by the
# same photo_ref. If a real scan fails, the shot/bar is wrong, not the asset (LESSONS: control must pass first).
#   bash control.sh RESULTS_DIR [lod1]          (pod; SRC = checkout of this branch)
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); R=$1; LOD=${2:-lod1}; S=${SRC:-$(cd $P/../../../.. && pwd)}
Q=$(dirname $(dirname $P))/qa; mkdir -p $R/scans $R/shots
python3 $P/fetch.py $P/scans.json $R/scans $LOD
python3 - $P/scans.json > $R/scan_list.txt <<'PY'
import json, sys
for s in json.load(open(sys.argv[1]))['scans']: print(s['id'], s['height'])
PY
while read id h; do
  $W/blender/blender -b -P $P/to_glb.py -- $R/scans/$id $h $R/shots/$id.glb 0 > $R/shots/$id.glb.log 2>&1; grep -E '^SCAN_GLB|Error' $R/shots/$id.glb.log | cut -c1-300
  [ -s $R/shots/$id.glb ] || echo "GLB FAIL $id"
  python3 $Q/low_spec.py $R/shots/$id.glb > /dev/null || true
  UPMASK=1 CAM_ELEV=${PEOPLE_ELEV:-6} $W/blender/blender -b -P $Q/prop_shot.py -- $R/shots/$id.glb $S/public/tex/pbr $S/public/sky $R/shots/$id.field.png late_afternoon 640 > $R/shots/$id.field.log 2>&1 || echo "FIELD FAIL $id"
  rm -rf $R/scans/$id/*.zip   # 100s of MB each; the glb is kept
done < $R/scan_list.txt
python3 - $P/scans.json $R > $R/photo_items.json <<'PY'
import json, sys, os
S = json.load(open(sys.argv[1]))['scans']; R = sys.argv[2]
print(json.dumps([{'id': 'scan_' + s['id'], 'query': s['query'], 'n': 30, 'renders': [R + '/shots/%s.field.png' % s['id']]} for s in S if os.path.exists(R + '/shots/%s.field.png' % s['id'])]))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
python3 $Q/paste_gate.py $R/shots/*.field.png --json $R/photo/paste.json > $R/paste.log 2>&1; grep -h '^PASTE' $R/paste.log | cut -c1-200 || true
echo CONTROL_DONE

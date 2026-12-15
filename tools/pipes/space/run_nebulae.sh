#!/bin/bash
# Space pipeline, nebula stage:  bash run_nebulae.sh RESULTS [RES] [BODIES]
#   nebula.py (Stromgren front, turbulent gas, line layers, dust) -> nebula_gates.py -> real-photo bar against
#   telescope colour photos of real emission nebulae
# RES 1024 (14 Dec): the photo bar compares against 640 px reference photos; the same scene at 1536 scored realness ~1 sd lower on CPU
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; RES=${2:-1024}; BODIES=${3:-nebula_blister nebula_shell}
PY=${PY:-python3}; mkdir -p $R/neb
# 15 Dec: three views per nebula (NEB_VIEW v1 along z as before, v2 along x, v3 along y: the same cloud from other
# sides); photo_ref judges each nebula on its MEDIAN view. VIEWS='' renders the single NAME.png as before.
VIEWS=${VIEWS-v1 v2 v3}
for b in $BODIES; do
  if [ -z "$VIEWS" ]; then NEB_N=${NEB_N:-256} $PY $P/nebula.py $b $R/neb $RES; $PY $P/nebula_gates.py $R/neb $b --json $R/neb/${b}_gates.json || true; fi
  for v in $VIEWS; do
    NEB_VIEW=$v NEB_N=${NEB_N:-256} $PY $P/nebula.py $b $R/neb $RES
    $PY $P/nebula_gates.py $R/neb $b.$v --json $R/neb/$b.${v}_gates.json || true
  done
done
$PY - $R "$BODIES" "$VIEWS" > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]; BODIES = sys.argv[2].split(); VIEWS = sys.argv[3].split() or ['']
ex = lambda L: [x for x in L if os.path.exists(x)]
it = [{'id': 'emission_nebula', 'query': 'emission nebula telescope photograph | H II region nebula astrophotography | star forming nebula Hubble true colour | nasa:emission nebula Hubble', 'n': 30,
       'renders': ex(['%s/neb/%s%s.png' % (R, b, '.' + v if v else '') for b in BODIES for v in VIEWS]), 'not': ['an artist impression', 'a diagram', 'a planetarium']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_NEBULAE_DONE

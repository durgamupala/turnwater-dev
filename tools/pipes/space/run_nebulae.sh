#!/bin/bash
# Space pipeline, nebula stage:  bash run_nebulae.sh RESULTS [RES] [BODIES]
#   nebula.py (Stromgren front, turbulent gas, line layers, dust) -> nebula_gates.py -> real-photo bar against
#   telescope colour photos of real emission nebulae
# RES 1024 (14 Dec): the photo bar compares against 640 px reference photos; the same scene at 1536 scored realness ~1 sd lower on CPU
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; RES=${2:-1024}; BODIES=${3:-nebula_blister nebula_shell}
PY=${PY:-python3}; mkdir -p $R/neb
for b in $BODIES; do
  NEB_N=${NEB_N:-256} $PY $P/nebula.py $b $R/neb $RES
  $PY $P/nebula_gates.py $R/neb $b --json $R/neb/${b}_gates.json || true
done
$PY - $R > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]
ex = lambda L: [x for x in L if os.path.exists(x)]
it = [{'id': 'emission_nebula', 'query': 'emission nebula telescope photograph | H II region nebula astrophotography | star forming nebula Hubble true colour | nasa:emission nebula Hubble', 'n': 30,
       'renders': ex(['%s/neb/nebula_blister.png' % R, '%s/neb/nebula_shell.png' % R]), 'not': ['an artist impression', 'a diagram', 'a planetarium']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_NEBULAE_DONE

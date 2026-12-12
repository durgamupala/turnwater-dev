#!/bin/bash
# Space pipeline, comet stage:  bash run_comets.sh RESULTS [RES] [COMETS]
#   comet.py (Haser coma, aberrated ion tail, Finson-Probstein dust tail, integrated on the sky) -> comet_gates.py
#   -> real-photo bar against long-exposure photos of real comets
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; RES=${2:-1536}; COMETS=${3:-comet_great}
PY=${PY:-python3}; mkdir -p $R/comets
for c in $COMETS; do
  $PY $P/comet.py $c $R/comets $RES
  $PY $P/comet_gates.py $R/comets $c --json $R/comets/${c}_gates.json || true
done
$PY - $R > $R/photo_items.json <<'PY'
import json, sys, os, glob; R = sys.argv[1]
it = [{'id': 'comet', 'query': 'comet long exposure photograph | comet ion tail dust tail astrophotography | bright comet night sky telescope | nasa:comet NEOWISE | nasa:comet Hale-Bopp', 'n': 30,
       'renders': sorted(glob.glob('%s/comets/*_wide.png' % R) + glob.glob('%s/comets/*_head.png' % R)), 'not': ['an artist impression', 'a diagram', 'a meteor']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_COMETS_DONE

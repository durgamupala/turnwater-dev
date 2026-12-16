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
# wide sky view and telescope head close-up are judged apart (13 Dec: one item mixed them, so the close-up's
# lack of matching refs failed the wide view that passes the CPU pre-check on its own)
it = [{'id': 'comet', 'query': 'comet long exposure photograph | comet ion tail dust tail astrophotography | bright comet night sky telescope | nasa:comet NEOWISE | nasa:comet Hale-Bopp', 'n': 30,
       'renders': sorted(glob.glob('%s/comets/*_wide.png' % R)), 'not': ['an artist impression', 'a diagram', 'a meteor']},
      {'id': 'comet_head', 'query': 'comet coma telescope close-up | green comet astrophotography | comet nucleus coma ion tail telescope image | nasa:comet coma', 'n': 30,
       'renders': sorted(glob.glob('%s/comets/*_head.png' % R)), 'not': ['an artist impression', 'a diagram', 'a meteor', 'an emission nebula', 'a false-colour space telescope image']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_COMETS_DONE

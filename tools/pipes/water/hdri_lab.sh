#!/bin/bash
# Water controls: real photographed seas/shores/rivers (Poly Haven HDRIs) seen through our camera + post, scored by the
# same photo bar as our water scenes. Their realness is the ceiling: water gates become control - 0.5 once measured.
#   bash hdri_lab.sh RESULTS_DIR
F=0; trap 'F=$((F+1)); echo "STEP_FAILED line $LINENO"' ERR   # lint S7: a failed step must not end in a clean DONE (pod would log rc=0)
W=/workspace; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; mkdir -p $R/shots
SEA=${SEA:-cape_hill blouberg_sunrise_1 secluded_beach spiaggia_di_mondello fish_hoek_beach}
RIV=${RIV:-near_the_river_01 monbachtal_riverbank spree_bank}; [ "$RIV" = none ] && RIV=
for h in $SEA $RIV; do for y in ${YAWS:-0 90 180 270}; do for pt in ${PITCHES:-8 30}; do
  $W/blender/blender -b -P $P/hdri_view.py -- $h $R/shots/${h}_${y}_${pt}.png $y $pt 1280 > /dev/null 2>&1 || echo "VIEW FAIL $h $y"
done; done; done
python3 - $R "$SEA" "$RIV" > $R/photo_items.json <<'PY'
import json, sys, os, glob
R, SEA, RIV = sys.argv[1], sys.argv[2].split(), sys.argv[3].split()
Q = {'sea': 'open sea surface | ocean waves | sea waves sunlight | open ocean water', 'shore': 'waves on a sandy beach | beach waves | surf on a sandy beach', 'river': 'lowland river | river bank trees | slow river'}
NOT = ['frozen sea ice', 'a map, chart or satellite image', 'a ship or boat', 'a city or buildings']
NT = ['ice', 'frozen', 'temperature', 'anomaly', 'map', 'missile', 'nasa', 'satellite', 'chart', 'diagram', 'hyperwall', 'swot', 'port of']
out = []
for f in sorted(glob.glob(R + '/shots/*.png')):
  h = os.path.basename(f)[:-4].rsplit('_', 2)[0]
  for k in (['sea', 'shore'] if h in SEA else ['river']):
    out.append({'id': '%s_%s' % (k, os.path.basename(f)[:-4]), 'query': Q[k], 'n': 30, 'not': NOT, 'not_title': NT, 'renders': [f]})
print(json.dumps(out))
PY
python3 $Q/photo_ref.py $R/photo_items.json $R/photo || true
trap - ERR; if [ $F = 0 ]; then echo HDRI_LAB_DONE; else echo HDRI_LAB_DONE "with $F failed step(s)"; exit 1; fi

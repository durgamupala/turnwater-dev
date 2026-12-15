#!/bin/bash
# Space pipeline, galaxy stage:  bash run_galaxies.sh RESULTS [RES] [GALAXIES]
#   galaxy.py (exponential disk, de Vaucouleurs bulge, density-wave arms, dust layer, ray-marched) -> galaxy_gates.py
#   -> real-photo bar against telescope photos of real spiral galaxies
# RES 768: tuned and pre-checked at this size (star PSF and grain scale with size, but the photo bar compares at 640 px refs)
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; RES=${2:-768}; GALS=${3:-galaxy_tilted_spiral galaxy_open_spiral}
PY=${PY:-python3}; mkdir -p $R/gal
for g in $GALS; do
  $PY $P/galaxy.py $g $R/gal $RES
  $PY $P/galaxy_gates.py $R/gal $g --json $R/gal/${g}_gates.json || true
done
$PY - $R > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]
ex = lambda L: [x for x in L if os.path.exists(x)]
it = [{'id': 'spiral_galaxy', 'query': 'spiral galaxy telescope photograph | spiral galaxy astrophotography | nasa:spiral galaxy Hubble | oil:Galaxy', 'subject': 'spiral galaxy', 'n': 30,
       'renders': ex(['%s/gal/galaxy_tilted_spiral.png' % R, '%s/gal/galaxy_open_spiral.png' % R]), 'not': ['the Milky Way over a landscape', 'an artist impression', 'a diagram', 'a planetarium']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_GALAXIES_DONE

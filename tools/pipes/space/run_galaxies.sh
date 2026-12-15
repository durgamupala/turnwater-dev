#!/bin/bash
# Space pipeline, galaxy stage:  bash run_galaxies.sh RESULTS [RES] [GALAXIES]
#   galaxy.py (exponential disk, de Vaucouleurs bulge, density-wave arms, dust layer, ray-marched) -> galaxy_gates.py
#   -> real-photo bar against telescope photos of real spiral galaxies
# RES 768: tuned and pre-checked at this size (star PSF and grain scale with size, but the photo bar compares at 640 px refs)
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; RES=${2:-768}; GALS=${3:-galaxy_tilted_spiral galaxy_open_spiral}
PY=${PY:-python3}; mkdir -p $R/gal
# 15 Dec: three views per galaxy (GAL_VIEW v1 as built, v2 framed wider, v3 disk 8 deg more tilted); photo_ref judges
# each galaxy on its MEDIAN view. VIEWS='' renders the single NAME.png as before.
VIEWS=${VIEWS-v1 v2 v3}
for g in $GALS; do
  if [ -z "$VIEWS" ]; then $PY $P/galaxy.py $g $R/gal $RES; $PY $P/galaxy_gates.py $R/gal $g --json $R/gal/${g}_gates.json || true; fi
  for v in $VIEWS; do
    GAL_VIEW=$v $PY $P/galaxy.py $g $R/gal $RES
    $PY $P/galaxy_gates.py $R/gal $g.$v --json $R/gal/$g.${v}_gates.json || true
  done
done
$PY - $R "$GALS" "$VIEWS" > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]; GALS = sys.argv[2].split(); VIEWS = sys.argv[3].split() or ['']
ex = lambda L: [x for x in L if os.path.exists(x)]
it = [{'id': 'spiral_galaxy', 'query': 'spiral galaxy telescope photograph | spiral galaxy astrophotography | nasa:spiral galaxy Hubble | oil:Galaxy', 'subject': 'spiral galaxy', 'n': 30,
       'renders': ex(['%s/gal/%s%s.png' % (R, g, '.' + v if v else '') for g in GALS for v in VIEWS]), 'not': ['the Milky Way over a landscape', 'an artist impression', 'a diagram', 'a planetarium']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_GALAXIES_DONE

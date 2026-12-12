#!/bin/bash
# Space pipeline, giant-planet stage:  bash run_giants.sh RESULTS [W] [BODIES]
#   giants.py cloud maps -> giant_gates.py (bands from the Rhines scale, spin, Roche rings, albedo) -> render_giant.py
#   -> real-photo bar against spacecraft photos of real giant planets (Jupiter, Saturn, Uranus/Neptune).
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; W=${2:-4096}; BODIES=${3:-giant_warm giant_ringed giant_ice}
PY=${PY:-python3}; mkdir -p $R/maps $R/renders
BL=${BL:-/workspace/blender/blender}; [ -x $BL ] && BLR="$BL -b -P" || BLR="$PY"
for b in $BODIES; do
  $PY $P/giants.py $b $R/maps $W
  $PY $P/giant_gates.py $R/maps $b --json $R/maps/${b}_gates.json
  $BLR $P/render_giant.py -- $R/maps $b $R/renders/$b 1024 > $R/blender_$b.log 2>&1; tail -1 $R/blender_$b.log
done
$PY - $R > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]; rr = lambda n: '%s/renders/%s.png' % (R, n)
ex = lambda L: [x for x in L if os.path.exists(x)]
it = [{'id': 'giant_banded', 'query': 'Jupiter Cassini spacecraft | Jupiter Hubble OPAL | Jupiter Juno JunoCam full disk | nasa:Jupiter Cassini | nasa:Jupiter Hubble', 'n': 30,
       'renders': ex([rr('giant_warm_full'), rr('giant_warm_crescent')]), 'not': ['an artist impression', 'a diagram']},
      {'id': 'giant_ringed', 'query': 'Saturn Cassini spacecraft rings | Saturn Hubble | Saturn Voyager | nasa:Saturn Cassini | nasa:Saturn Hubble', 'n': 30,
       'renders': ex([rr('giant_ringed_full'), rr('giant_ringed_rings')]), 'not': ['an artist impression', 'a diagram']},
      {'id': 'giant_ice', 'query': 'Neptune Voyager 2 | Uranus Voyager 2 | Neptune Hubble | nasa:Neptune Voyager | nasa:Uranus Voyager', 'n': 30,
       'renders': ex([rr('giant_ice_full'), rr('giant_ice_crescent')]), 'not': ['an artist impression', 'a diagram', 'an infrared image']}]
print(json.dumps([x for x in it if x['renders']]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_GIANTS_DONE

#!/bin/bash
# Space pipeline, moons stage:  bash run.sh RESULTS [W] [BODIES]
#   maps from impact physics -> physics/map gates -> renders (lunar light law) beside the REAL Moon rendered through
#   the same set-up (NASA LRO colour map + LOLA heights, public domain, used only as the control) -> real-photo bar.
# GPU pod or CPU (SAMPLES/SUBDIV lower on CPU). Needs blender (pod: /workspace/blender/blender, else bpy python).
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; W=${2:-4096}; BODIES=${3:-great_moon small_moon}
mkdir -p $R/maps $R/renders; PY=${PY:-python3}
BL=${BL:-/workspace/blender/blender}; [ -x $BL ] && BLR="$BL -b -P" || BLR="$PY"
pip install -q scipy > /dev/null 2>&1 || true
REF=${REF:-/workspace/moonref}; mkdir -p $REF
# the real Moon (control): NASA SVS CGI Moon Kit
for f in lroc_color_poles_4k.tif ldem_16.tif; do
  [ -s $REF/$f ] || curl -sfL -A tidewright-pipeline -o $REF/$f https://svs.gsfc.nasa.gov/vis/a000000/a004700/a004720/$f || echo "NO_CONTROL $f"
done
if [ -s $REF/lroc_color_poles_4k.tif ]; then
  $PY -c "import sys;from PIL import Image;Image.MAX_IMAGE_PIXELS=None;Image.open(sys.argv[1]).convert('RGB').save(sys.argv[2])" $REF/lroc_color_poles_4k.tif $REF/moon_albedo.png
  H=none; [ -s $REF/ldem_16.tif ] && $PY -c "import sys,numpy as np;from PIL import Image;Image.MAX_IMAGE_PIXELS=None;np.save(sys.argv[2],np.asarray(Image.open(sys.argv[1]),np.float32)*1000)" $REF/ldem_16.tif $REF/moon_height.npy && H=$REF/moon_height.npy   # km -> m (Blender's python has no PIL)
  $BLR $P/render_body.py -- $REF/moon_albedo.png $H 1737.4 $R/renders/realmoon 1024 > $R/blender_realmoon.log 2>&1 || true
  tail -1 $R/blender_realmoon.log
fi
for b in $BODIES; do
  $PY $P/body_maps.py $b $R/maps $W
  $PY $P/gates.py $R/maps $b --json $R/maps/${b}_gates.json
  RK=$($PY -c "import json,sys;print(json.load(open(sys.argv[1]))['radius_km'])" $R/maps/${b}_stats.json)
  # worlds with air: matte dust law, a dusty air shell, and the globe turned to its most telling face (bodies.json)
  ENV=$($PY -c "import json,sys;b=json.load(open(sys.argv[1]))['bodies'][sys.argv[2]];a=b.get('atmosphere');print(('LAW=lambert ATMO=%s,%s,%s,%s,%s ' % (a['scale_height_km'],a['dust_tau'],*a['haze_rgb']) if a else '') + 'YAW_DEG=%s TILT_DEG=%s FILL=%s' % (b.get('view_yaw_deg',0), b.get('view_tilt_deg',0), b.get('view_fill',0.88)))" $P/bodies.json $b)
  env $ENV $BLR $P/render_body.py -- $R/maps/${b}_albedo.png $R/maps/${b}_height.npy $RK $R/renders/$b 1024 > $R/blender_$b.log 2>&1; tail -1 $R/blender_$b.log
done
# real-photo bar: our moons beside real photographs of the Moon (and of small cratered bodies for the small moon);
# the real Moon through the same renderer is the control and must pass first
$PY - $R > $R/photo_items.json <<'PY'
import json, sys, os; R = sys.argv[1]; rr = lambda n: '%s/renders/%s.png' % (R, n)
ex = lambda L: [x for x in L if os.path.exists(x)]
it = []
for v, q in (('full', 'full moon photograph | full moon telescope | nasa:full moon'), ('half', 'first quarter moon | half moon telescope photograph | nasa:first quarter moon'),
             ('crescent', 'crescent moon telescope photograph | waxing crescent moon | nasa:crescent moon')):
  it.append({'id': 'moon_' + v, 'query': q, 'n': 30, 'renders': ex([rr('realmoon_' + v), rr('great_moon_' + v)]),
             'control': 'realmoon_%s.png' % v, 'not': ['a moon over a landscape or city', 'the moon low in a coloured sky']})
it.append({'id': 'smallbody_full', 'query': 'Vesta Dawn spacecraft | Mimas Cassini | Ceres Dawn | Phobos | nasa:Vesta Dawn | nasa:Mimas | nasa:Ceres', 'n': 30,
           'renders': ex([rr('small_moon_full'), rr('small_moon_half')])})
# ice moons and the dark moon against spacecraft photos of real icy moons; the asteroid against asteroid flybys
it.append({'id': 'icymoon_full', 'query': 'Europa Galileo spacecraft | Enceladus Cassini | Ariel Voyager | nasa:Europa Galileo | nasa:Enceladus Cassini', 'n': 30,
           'renders': ex([rr('warm_giant_ice_moon_full'), rr('ringed_giant_ice_moon_full')])})
it.append({'id': 'darkmoon_full', 'query': 'Ganymede Juno | Ganymede Galileo spacecraft | Callisto Galileo | nasa:Ganymede | nasa:Callisto', 'n': 30,
           'renders': ex([rr('warm_giant_dark_moon_full'), rr('warm_giant_dark_moon_half')])})
it.append({'id': 'asteroid', 'query': 'asteroid spacecraft image Eros | Bennu OSIRIS-REx | Ryugu Hayabusa2 | Itokawa | nasa:Bennu OSIRIS-REx | nasa:Eros NEAR', 'n': 30,
           'renders': ex([rr('asteroid_rubble_gibbous'), rr('asteroid_rubble_half')])})   # flybys are never at zero phase
it.append({'id': 'redplanet_full', 'query': 'Mars Hubble Space Telescope | Mars globe Viking orbiter mosaic | Mars Rosetta OSIRIS | Mars Emirates Hope probe | nasa:Mars Hubble | nasa:Mars Viking global', 'n': 30,
           'renders': ex([rr('ember_sister_full'), rr('ember_sister_gibbous')]), 'not': ['an artist impression', 'a map or diagram']})
it.append({'id': 'firemoon_full', 'query': 'Io Galileo spacecraft | Io Juno JunoCam | Io New Horizons | nasa:Io Galileo | nasa:Io Juno', 'n': 30,
           'renders': ex([rr('warm_giant_fire_moon_full'), rr('warm_giant_fire_moon_half')]), 'not': ['an artist impression', 'an infrared image']})
it = [x for x in it if x['renders']]
print(json.dumps(it))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_MOONS_DONE

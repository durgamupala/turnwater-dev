#!/bin/bash
# Planet pipeline end to end (CPU for the maps, GPU for the renders):  bash run.sh RESULTS [SEED]
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); R=$1; SEED=${2:-1209}; mkdir -p $R/maps $R/renders
pip install -q scipy > /dev/null 2>&1 || true
python3 $P/veyra_height.py $R/veyra_height_8192.npy 8192 $SEED
python3 $P/surface.py $R/veyra_height_8192.npy $W/earth $R/maps 8192
python3 $P/planet_gates.py $R/veyra_height_8192.npy $R/maps $W/earth --json $R/planet_gates.json || true   # land, hypsometry, relief spectrum, coast, ice, clouds, ocean vs Earth
python3 $P/climate.py $R/veyra_height_8192.npy $R/maps/climate_2048.npz 2048          # Koppen zones, rain, temperature
python3 $P/landcover.py $R/maps/climate_2048.npz $R/maps --json $R/landcover_gates.json || true   # what grows where (biomes, tree cover) vs Earth land cover
python3 $P/rivers.py $R/maps/climate_2048.npz $R/maps/rivers_2048.npz                     # drainage, rivers, lakes, inland basins
python3 $P/hydro_gates.py $R/maps/climate_2048.npz $R/maps/rivers_2048.npz --json $R/hydro_gates.json || true   # deserts, tropics, treeline, rain shadow, water, Koppen shares, basins, lakes, Hack, Horton
python3 $P/settle.py $R/maps/climate_2048.npz $R/maps/rivers_2048.npz $R/maps                # towns + night lights (patches mask B)
python3 $P/lights_gates.py $R/maps/climate_2048.npz $R/maps/rivers_2048.npz $R/maps --json $R/lights_gates.json || true   # Zipf, coast, rivers, lowland, sparse, dark
$W/blender/blender -b -P $P/render.py -- $R/maps $R/renders/veyra 1400 > $R/blender_veyra.log 2>&1; tail -2 $R/blender_veyra.log
$W/blender/blender -b -P $P/render.py -- $R/maps $R/renders/earth earth $W/earth 1400 > $R/blender_earth.log 2>&1; tail -2 $R/blender_earth.log
python3 - $R > $R/qa_items.json <<'PY'
import json, sys; R = sys.argv[1]
print(json.dumps([{'id': 'veyra_' + v, 'name': 'planet seen from orbit', 'ref': '%s/renders/earth_%s.png' % (R, v), 'renders': ['%s/renders/veyra_%s.png' % (R, v)]} for v in ('full', 'crescent', 'limb')]))
PY
python3 $(dirname $P)/qa/score.py $R/qa_items.json $R/qa
python3 - $R > $R/photo_items.json <<'PY'
import json, sys; R = sys.argv[1]
print(json.dumps([{'id': 'planet_full', 'query': 'Earth full disk from space blue marble | nasa:Blue Marble Earth DSCOVR EPIC', 'n': 30, 'renders': ['%s/renders/earth_full.png' % R, '%s/renders/veyra_full.png' % R], 'control': 'earth_full.png'},
                  {'id': 'planet_crescent', 'query': 'Earth crescent from orbit astronaut photograph | nasa:Earth crescent', 'n': 30, 'renders': ['%s/renders/earth_crescent.png' % R, '%s/renders/veyra_crescent.png' % R], 'control': 'earth_crescent.png'}]))
PY
python3 $(dirname $P)/qa/photo_ref.py $R/photo_items.json $R/photo || true
rm -f $R/veyra_height_8192.npy
echo PLANET_DONE

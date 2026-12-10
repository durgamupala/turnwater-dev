#!/bin/bash
# Terrain pipeline on a pod: bash run.sh OUT LAT LON SIZE_KM   (then a Cycles aerial render + photo bar)
set -e; P=$(cd "$(dirname "$0")" && pwd); R=$1; mkdir -p $R
pip install -q tifffile imagecodecs scipy > /dev/null 2>&1 || true
python3 $P/terrain.py $2 $3 $4 $R 1025
/workspace/blender/blender -b -P $P/render.py -- $R /workspace/src/public/tex/pbr /workspace/src/public/sky $R/aerial.png > $R/blender.log 2>&1; tail -1 $R/blender.log
python3 - $R > $R/photo_items.json <<'PY'
import json, sys; R = sys.argv[1]
print(json.dumps([{'id': 'terrain_aerial', 'query': 'aerial view green hills river valley Scottish Borders', 'n': 30, 'renders': [R + '/aerial.png']}]))
PY
python3 $(dirname $P)/qa/photo_ref.py $R/photo_items.json $R/photo || true
echo TERRAIN_DONE

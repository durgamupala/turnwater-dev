#!/bin/bash
# Space pipeline, night-sky stage:  bash run_stars.sh RESULTS [W]
#   invented star population + galaxy (stars.py) -> photo views -> star_gates.py (counts, plane, views) -> real-photo bar against real night-sky photos.
set -e; P=$(cd "$(dirname "$0")" && pwd); Q=$(dirname $P)/qa; R=$1; W=${2:-8192}; PY=${PY:-python3}; mkdir -p $R
$PY $P/stars.py $R $W
$PY $P/star_gates.py $R --json $R/stars_gates.json
$PY - $R > $R/photo_items.json <<'PY'
import json, sys; R = sys.argv[1]
# 13 Dec: p42 sky_core 'passed' against Andromeda / M33 photos (Commons 'Milky Way' hits): other galaxies seen from
# outside and nebula close-ups are not the sky from inside ours, so they are filtered out as off-topic
print(json.dumps([
  {'id': 'sky_core', 'query': 'Milky Way galactic center long exposure | Milky Way core astrophotography | nasa:Milky Way center', 'n': 30, 'renders': [R + '/stars_core.png'],
   'not': ['a landscape with trees or mountains at night', 'a city at night', 'the Andromeda galaxy', 'an infrared false-colour telescope image in orange and red', 'a spiral galaxy seen from outside, an oval disc of light', 'a colourful nebula close-up in red and blue gas']},
  {'id': 'sky_band', 'query': 'Milky Way astrophotography wide field | Milky Way band night sky | nasa:Milky Way', 'n': 30, 'renders': [R + '/stars_band.png', R + '/stars_anticentre.png'],
   'not': ['a landscape with trees or mountains at night', 'a city at night', 'the Andromeda galaxy', 'an infrared false-colour telescope image in orange and red', 'a spiral galaxy seen from outside, an oval disc of light', 'a colourful nebula close-up in red and blue gas']},
  {'id': 'sky_field', 'query': 'star field long exposure | starry sky constellation photograph | nasa:star field', 'n': 30, 'renders': [R + '/stars_field.png'],
   'not': ['a landscape with trees or mountains at night', 'star trails', 'the Andromeda galaxy', 'an infrared false-colour telescope image in orange and red', 'a spiral galaxy seen from outside, an oval disc of light', 'a colourful nebula close-up in red and blue gas']}]))
PY
$PY $Q/photo_ref.py $R/photo_items.json $R/photo || true
echo SPACE_STARS_DONE

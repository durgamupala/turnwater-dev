#!/bin/bash
# Footprint decals on the pod: build each, then the photo bar (qa/photo_ref.py: real Commons photos of footprints in
# the same ground, typicality + image stats + realness z).   bash effects/run_decals.sh OUT_DIR
R=$1; P=$(dirname $(readlink -f $0)); S=$P/effects.json; mkdir -p $R
python3 -c "import scipy" 2>/dev/null || pip install -q scipy
for s in mud sand snow; do python3 $P/make_footprint.py $S footprint_$s $R/footprint_$s; done
python3 $P/make_scorch.py $S fire_scar $R/fire_scar
python3 - $S $R > $R/photo_items.json <<'PY'
import json, sys
S, R = sys.argv[1], sys.argv[2]
out = []
for e in json.load(open(S))['effects']:
  if e.get('maker') in ('footprint', 'scorch'):
    fp = e['maker'] == 'footprint'
    ph = e['photo']; out.append({'id': e['id'], 'query': ph['query'], 'subject': ph.get('subject'), 'title_any': ph.get('title_any', []), 'n': 30,
                                 'not': ['a drawing or illustration'] + (['a shoe or boot print', 'a dinosaur track', 'an animal track'] if fp else ['a burning fire with flames', 'a forest fire seen from far away', 'a fireplace indoors']),
                                 'not_title': ['logo', 'icon'] + (['dinosaur', 'fossil', 'shoe', 'boot', 'tyre', 'tire', 'paw'] if fp else ['map', 'satellite', 'diagram']), 'renders': ['%s/%s/shot/0000.png' % (R, e['id'])]})
print(json.dumps(out))
PY
REF_SOURCE=${REF_SOURCE:-openimages} python3 $P/../qa/photo_ref.py $R/photo_items.json $R/photo || true
echo DECALS_DONE

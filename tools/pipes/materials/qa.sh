#!/bin/bash
# Materials + sky check on the GPU machine: render every set under every key light, fetch Poly Haven's own preview
# photo as the reference, then CLIP-score render vs reference and write side-by-side sheets.  bash qa.sh RESULTS
set -e; W=/workspace; P=$(cd "$(dirname "$0")" && pwd); S=$W/src; R=$1; mkdir -p $R/ref $R/renders
for t in morning afternoon sunset; do $W/blender/blender -b -P $P/qa_render.py -- $S/public/tex/pbr $S/public/sky $R/renders/$t $t > $R/blender_$t.log 2>&1; done
python3 - $P/era1.json $R <<'PY'
import json, sys, urllib.request, os
R = sys.argv[2]; items = []
for m in json.load(open(sys.argv[1]))['materials']:
  i = m['id']; ref = '%s/ref/%s.png' % (R, i)
  try: open(ref, 'wb').write(urllib.request.urlopen(urllib.request.Request('https://cdn.polyhaven.com/asset_img/thumbs/%s.png?width=512&height=512' % i, headers={'User-Agent': 'tidewright-pipeline'}), timeout=60).read())
  except Exception as e: print('noref', i, e); continue
  items.append({'id': i, 'name': i.replace('_', ' ').rstrip('0123456789 ') + ' ground texture', 'ref': ref, 'tris': 1e9,
                'renders': ['%s/renders/%s/mat_%s.png' % (R, t, i) for t in ('morning', 'afternoon', 'sunset')]})
json.dump(items, open(R + '/items.json', 'w'))
PY
python3 $S/tools/pipes/qa/score.py $R/items.json $R/qa
echo MAT_QA_OK

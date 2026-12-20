#!/bin/bash
# Reference contact sheets for Highward items (owner 15 Dec: bad ref photos steer builds). Fetches each spec's photo.query
# through qa/photo_ref.gather (same search + filters as the photo bar) and writes OUT/<id>_refs.jpg for the eye-check.
# Pods can reach Commons; containers get 429, so new queries run here on a pod and the fetched searches land in refcache.
#   bash highward/ref_sheets.sh OUT ID [ID ...]      then: python3 qa/ref_audit.py --record OUT ID --drop 3,7 --note why --by highward
set -u
OUT=$1; shift; H=$(cd "$(dirname "$0")" && pwd); Q=$H/../qa; PY=${CLIP_PY:-python3}
mkdir -p $OUT
python3 - $H/specs "$@" > $OUT/subjects.json <<'PY'
import json, sys, os
d, ids = sys.argv[1], sys.argv[2:]; L = []
for i in ids:
  if not os.path.exists(os.path.join(d, i + '.json')):   # 20 Dec: Highward towers live in towers/towers.json (buildings format, photo.out)
    b = next(b for b in json.load(open(os.path.join(d, '..', 'towers', 'towers.json')))['buildings'] if b['id'] == i); ph = b.get('photo', {})
    L.append(dict({'id': i, 'query': ph['out'], 'n': 24, 'renders': []}, **{k: ph[k] for k in ('subject', 'not') if k in ph})); continue
  ph = json.load(open(os.path.join(d, i + '.json'))).get('photo', {})
  if not ph.get('invention'): L.append(dict({'id': i, 'query': ph['query'], 'n': 24, 'renders': []}, **{k: ph[k] for k in ('subject', 'not') if k in ph}))
  if ph.get('material_query') and json.load(open(os.path.join(d, i + '.json')))['fit'].get('shape_bar') == 'novel':   # judged by its materials: the crops' refs (invent/run.sh id crops_<id>)
    L.append({'id': 'crops_' + i, 'query': ph['material_query'], 'n': 24, 'renders': []})
  for k, e in (ph.get('materials') or {}).items():   # per-material crop refs (same ids as invent/run.sh: crops_<id>__<mat>__<n>)
    for qi, q_ in enumerate(e.get('queries') or [e['query']]): L.append({'id': 'crops_%s__%s__%d' % (i, k, qi), 'query': q_, 'n': 24, 'renders': []})
print(json.dumps(L))
PY
$PY $Q/ref_audit.py $OUT/subjects.json $OUT 2>&1 | grep -v '^COMMONS_' | tail -n 40

# Every photo-bar subject of the effects pipeline in photo_ref's SUBJECTS format, for qa/ref_audit.py (15 Dec owner:
# "real photo taken itself is bad ... might have made pipeline build bad": look at every ref before tuning to it).
#   python3 effects_subjects.py [effects.json] > /tmp/fx_subjects.json
#   CLIP_ENV python ../qa/ref_audit.py /tmp/fx_subjects.json OUT [ID ...]
# Gas/particle/lightning effects: judge.photo_subject_spec (what judge.py gathers). Decals: the items run_decals.sh builds.
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'effects.json')))
out = []
for e in S['effects']:
  J = e.get('judge') or {}
  if J.get('photo_query'):
    out.append({'id': e['id'], 'query': J['photo_query'], 'n': int(J.get('photo_n', 30)), 'subject': J.get('photo_subject', J.get('subject', e.get('catalog', e['id']))),
                'not': J.get('photo_not', []), 'not_title': J.get('photo_not_title', [])})
  elif e.get('maker') in ('footprint', 'scorch'):
    fp = e['maker'] == 'footprint'; ph = e['photo']
    out.append({'id': e['id'], 'query': ph['query'], 'subject': ph.get('subject'), 'title_any': ph.get('title_any', []), 'n': int(ph.get('n', 30)),
                'not': ['a drawing or illustration'] + (['a shoe or boot print', 'a dinosaur track', 'an animal track'] if fp else ['a burning fire with flames', 'a forest fire seen from far away', 'a fireplace indoors']),
                'not_title': ['logo', 'icon'] + (['dinosaur', 'fossil', 'shoe', 'boot', 'tyre', 'tire', 'paw'] if fp else ['map', 'satellite', 'diagram']) + ph.get('not_title', [])})
print(json.dumps(out, indent=1))

# Pick the HSRD-100 body of a person that suits a base-layer bake (approach D), from the dataset's own pose metadata.
#   python3 pick.py HSR0023 [HSR0042 ...]     -> ranked bodies + reasons, best first (JSON on the last line)
# humans2: the elder's scan (Body-053, accessories.hand = "Coffee") held a cup over one eye, so the baked face came
# out with an eye on the forehead and a smeared mouth. Rules: no object in the hands (cup, phone, umbrella...) and
# nothing on the head (cap, beanie, swim cap) = hard fail; then prefer neutral/relaxed standing, then more bare skin
# (shorts, t-shirt, no shoes). Metadata files are small (not LFS), so this runs in dev containers too.
import json, sys, time, urllib.request
B = 'https://huggingface.co/datasets/digitalrealitylab/HSRD-100'
UA = {'User-Agent': 'TidewrightPipelines/1.0'}
def get(u):
  for k in range(4):
    try:
      with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r: return json.load(r)
    except Exception as e:
      if k == 3: raise
      time.sleep(25)   # HF rate limit asks ~20 s
BARE = {'Shorts': 2, 'Denim shorts': 2, 'Swim Trunks': 3, 'T-shirt': 1, 'Tank top': 2, 'None': 2}
def score(m):
  acc = {k: v for k, v in m.get('accessories', {}).items() if v not in ('None', '', None)}
  why = []; s = 0
  if 'hand' in acc: why.append('holds ' + acc['hand']); s -= 100
  if acc.get('head') not in (None, 'Hairband'): why.append('head ' + acc['head']); s -= 100
  act = (m.get('activity') or 'None'); pt = (m.get('pose_type') or 'None')
  if act in ('None', 'Relaxed standing') and pt in ('None', 'Standing', 'Finger Spread', 'Hand in pocket', 'Hands behind back'): s += 10
  elif pt == 'Walking': s += 4
  else: why.append('activity ' + act); s -= 5
  if pt in ('Hands behind back', 'Hand in pocket'): s -= 3; why.append('hands hidden')
  for k in ('upper_clothing', 'lower_clothing', 'footwear'): s += BARE.get(m.get(k) or 'None', 0)
  return s, why
out = []
for p in sys.argv[1:]:
  tree = get('https://huggingface.co/api/datasets/digitalrealitylab/HSRD-100/tree/main/data/%s' % p)
  rows = []
  for t in tree:
    i = t['path'].split('/')[-1]; time.sleep(2)
    m = get('%s/resolve/main/data/%s/%s/metadata/pose_meta.json' % (B, p, i)); s, why = score(m)
    rows.append({'id': i, 'score': s, 'ok': s > -50, 'why': why, 'pose': m.get('pose_type'), 'activity': m.get('activity'),
                 'wear': [m.get('upper_clothing'), m.get('lower_clothing'), m.get('footwear')]})
  rows.sort(key=lambda r: -r['score']); out.append({'person': p, 'best': rows[0]['id'] if rows[0]['ok'] else None, 'bodies': rows})
  for r in rows: print('PICK', p, r['id'], r['score'], r['pose'], '|', r['activity'], '|', r['wear'], r['why'])
print(json.dumps(out))

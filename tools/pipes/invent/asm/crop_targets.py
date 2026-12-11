# crop targets for crops.py: per material class of an invention build (spec photo.materials), its biggest part's box
#   python3 crop_targets.py item.json assembly.json out.json   -> writes out.json, prints the classes (nothing if none)
import json, sys
it, asm, out = sys.argv[1:4]
try: M = json.load(open(it)).get('photo', {}).get('materials') or {}; P = {b['id']: b for b in json.load(open(asm)).get('parts', []) if b.get('bbox_rel')}
except Exception: M, P = {}, {}
T = []
for k, e in M.items():
  ps = [P[i] for i in e.get('parts', []) if i in P]
  ps = [p for p in ps if sorted(h - l for l, h in zip(*p['bbox_rel']))[1] >= 0.02]   # a cord or film too thin to frame its texture
  if not ps: continue
  b = max(ps, key=lambda p: p.get('volume_l', 0)); T.append({'tag': k, 'lo': b['bbox_rel'][0], 'hi': b['bbox_rel'][1], 'part': b['id']})
if T: json.dump(T, open(out, 'w'), indent=1); print(' '.join(t['tag'] for t in T))

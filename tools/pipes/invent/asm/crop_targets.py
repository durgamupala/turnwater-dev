# crop targets for crops.py: per material class of an invention build (spec photo.materials), its biggest part's box,
# the material-ID colours of that class (craft's raw_N.matid.json) so a crop only counts texels of that material, and
# a frame for thin parts (a rope is framed a few cord widths across, not by its 0.6 m run)
#   python3 crop_targets.py item.json assembly.json out.json [matid.json]   -> writes out.json, prints the classes
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from matkind import kind
it, asm, out = sys.argv[1:4]; mj = sys.argv[4] if len(sys.argv) > 4 else ''
try:
  S = json.load(open(it)); M = S.get('photo', {}).get('materials') or {}; SP = {p['id']: p for p in S.get('fit', {}).get('assembly', {}).get('parts', [])}
except Exception: S, M, SP = {}, {}, {}
try: P = {b['id']: b for b in json.load(open(asm)).get('parts', []) if b.get('bbox_rel')}
except Exception: P = {}   # crafted builds with no assembly: materials may name their own boxes (below)
ID = {}
if mj and os.path.exists(mj):
  for name, col in json.load(open(mj)).items():
    n_ = name[4:] if name.startswith('asm_') else name; ID.setdefault(kind(n_), []).append(col)
T = []
MJ = json.load(open(mj)) if mj and os.path.exists(mj) else {}
for k, e in M.items():
  if e.get('boxes'):
    # crafted builds (highward 19 Dec, glass bridge): the spec names the part's box in m from the build's min corner
    # ({lo, hi, frame}) and the craft material names ('mats') whose matid colours the crop must show
    t_ = {'tag': k, 'boxes': [dict(b_) for b_ in e['boxes']]}; t_.update({'lo': t_['boxes'][0]['lo'], 'hi': t_['boxes'][0]['hi']})
    ids_ = [MJ[m_] for m_ in e.get('mats', []) if m_ in MJ]
    if ids_: t_['ids'] = ids_
    T.append(t_); continue
  ps = [P[i] for i in e.get('parts', []) if i in P]
  def thick(p):   # the part's own thickness: a cord's diameter, a rod's diameter, a box's smallest side
    q = SP.get(p['id'], {})
    if q.get('shape') in ('cord', 'rod', 'tube'): return 2 * q.get('r', 0.01)
    return sorted(h - l for l, h in zip(*p['bbox_rel']))[0] if q.get('shape') not in ('ring',) else 2 * q.get('r', 0.01)
  ps = [p for p in ps if thick(p) >= 0.008]   # a thread or a film is too thin to frame its texture
  if not ps: continue
  ps.sort(key=lambda p: -p.get('volume_l', 0)); b = ps[0]
  # every part of the class, biggest first: crops.py tries them in turn (an iron shaft hidden in its drum and bearings
  # leaves the crank to show the iron)
  t_ = {'tag': k, 'boxes': [{'lo': p['bbox_rel'][0], 'hi': p['bbox_rel'][1], 'part': p['id'], 'samples': p.get('samples_rel'), 'frame': round(max(0.03, 6 * thick(p)), 3) if SP.get(p['id'], {}).get('shape') in ('cord', 'rod', 'tube', 'ring') else None} for p in ps[:6]],
        'lo': b['bbox_rel'][0], 'hi': b['bbox_rel'][1], 'part': b['id']}
  if ID.get(k): t_['ids'] = ID[k]
  T.append(t_)
if T: json.dump(T, open(out, 'w'), indent=1); print(' '.join(t['tag'] for t in T))

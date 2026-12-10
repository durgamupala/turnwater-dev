# Invention pipeline, step 1: engine spec -> craft brief. The engine decided WHAT works (its body, size, mass, where each
# material sits, how it rolls/holds/stands); this turns those numbers into the object a person of that era would make
# to that spec, written as a concept-photo prompt, plus everything the later gates check against:
#   - fit targets (size, axis, waist, solid share, mass) for fit.py
#   - the closest real-world thing (from the engine's own novelty match) for the photo bar, with a control subject
#     (a real scanned object of the same craft, rendered through the same renderer)
#   python3 brief.py SPECS_DIR OUT_ITEMS.json [id ...]
import json, os, sys, glob, math

ERA = {   # era palette: how things are made in each era (tools, finish, wear)
  'II': 'made in the early farming age with stone adzes, flint knives and fire: rough hand-split and adze-cut timber with visible tool marks, '
        'bark left in places, uneven bars of different thickness, rawhide lashings binding every joint, wooden pegs, no metal anywhere, '
        'old and heavily used: grey sun-bleached weathered wood, dark dirt and mud ground into the rims, cracks and splits along the grain',
}
WOOD = {'pine': 'pale yellow-brown pine', 'oak': 'dark brown oak', 'granite': 'grey granite', 'wax': 'dark amber beeswax',
        'rock_salt': 'white rock salt', 'iron': 'dark forged iron', 'bronze': 'golden-brown bronze', 'ice': 'clear ice', 'concrete': 'grey lime concrete'}
STYLE = ('single object, whole object fully in frame and centred, three-quarter view from slightly above, isolated on a plain light grey '
         'studio background, soft even overcast light, no people, no text, sharp focus, photorealistic product photograph')


def cm(m): return '%d cm' % round(m * 100)


def roller(s):
  R = s['rolling']; D, L = R['diameter_m'], R['length_m']; prof = R['radius_profile_m']; mats = s['materials']
  rmax = max(prof); live = [r for r in prof if r > 0]; waist = min(live) / rmax
  solid = sum(m['volume_m3'] for m in mats.values()) / (math.pi * (D / 2) ** 2 * L)
  names = sorted(mats, key=lambda k: -mats[k]['cells']); woods = ' and '.join(WOOD.get(n, n) for n in names)
  # where the waist is: slices narrower than half the rim are the hub/axle; the rest are wheels
  narrow = [i for i, r in enumerate(prof) if 0 < r < 0.5 * rmax]
  cell = s['cell_m']; hub_len = max(1, len(narrow)) * cell; hub_d = 2 * min(live)
  if waist < 0.5:   # two wheels on a short axle (the engine's match: "wheels on an axle")
    wheel_t = (L - hub_len) / 2
    open_ = ('open cage wheels, each made of two thin wooden hoops, one on each face, joined by short wooden bars round the rim, '
             'with crossed wooden slats across each face and wide gaps everywhere') if solid < 0.35 else 'solid plank wheels'
    form = 'wheelset'
    text = ('an ancient hand-made wooden wheel pair: two thick round %s, each %s across and about %s thick, joined at the centre by one short '
            'stout round wooden hub-axle %s thick and %s long, so the whole piece is %s long and rolls on both wheel rims; built from %s, '
            '%s') % (open_, cm(D), cm(wheel_t), cm(hub_d), cm(hub_len), cm(L), woods, ERA['II'])
    avoid = ['a modern bicycle or car wheel', 'a wheel with a metal rim or spokes', 'a single spoked wagon wheel', 'a cart or wagon', 'a wheel with a metal hub']
    photo = {'query': 'ancient wooden wheel', 'control_query': 'spinning wheel', 'control_scan': 'spinning_wheel_01'}
  else:
    form = 'roller'
    text = ('an ancient hand-made wooden load roller: one round drum %s across and %s long, %s, built from %s, %s') % (
      cm(D), cm(L), 'open lattice of crossed bars' if solid < 0.35 else 'a solid log', woods, ERA['II'])
    avoid = ['a modern metal pipe or roller', 'a painted cylinder']
    photo = {'query': 'log roller moving stone', 'control_query': 'tree trunk log', 'control_scan': 'dead_tree_trunk_02'}
  fit = {'form': form, 'axis': 'x', 'diameter_m': D, 'length_m': L, 'waist': round(waist, 3), 'solid_share': round(solid, 3),
         'mass_kg': s['mass_kg'], 'tol': {'size': 0.10, 'waist': 0.15, 'mass': 0.30}}
  return form, text, avoid, photo, fit


def item(s):
  if s['need'] != 'roller' or not s.get('rolling'): return None
  form, text, avoid, photo, fit = roller(s)
  size = max(fit['diameter_m'], fit['length_m'])
  return {'id': s['id'], 'name': 'ancient wooden ' + ('wheel pair on a short axle' if form == 'wheelset' else 'load roller'), 'size': round(size, 3),
          'tris': 12000, 'prompt': text, 'avoid': avoid, 'photo': photo, 'fit': fit,
          'engine': {k: s[k] for k in ('need', 'name', 'their_word', 'said', 'credit', 'place', 'world_day', 'mass_kg', 'com_m', 'materials', 'judged', 'novelty', 'rolling') if k in s}}


if __name__ == '__main__':
  SP, OUT = sys.argv[1], sys.argv[2]; only = sys.argv[3:]
  items = []
  for p in sorted(glob.glob(os.path.join(SP, '*.json'))):
    s = json.load(open(p))
    if only and s['id'] not in only: continue
    it = item(s)
    if it: items.append(it); print('BRIEF', it['id'], it['fit']['form'], it['size'], '|', it['prompt'][:160])
  json.dump({'style': STYLE, 'props': items}, open(OUT, 'w'), indent=1)

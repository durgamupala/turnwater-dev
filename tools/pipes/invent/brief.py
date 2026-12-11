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
MATQ = {'oak': 'weathered wood texture', 'pine': 'weathered wood texture', 'granite': 'stone wall', 'rock_salt': 'salt mine wall',   # 'texture' finds close-ups (invent31: crops vs wide wall/field photos ranked 0.0-0.2)
        'wax': 'raw beeswax', 'hide': 'rawhide'}   # short queries: Commons has few on-topic "close up" photos (NO_REFS)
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
  segs = 0; prev = False
  for r in prof:
    full = r >= 0.5 * rmax
    if full and not prev: segs += 1
    prev = full
  if waist < 0.5 and segs == 1:   # one wheel on a stub axle
    form = 'wheelset'
    text = ('an ancient hand-made wheel on a short stub axle: one thick round open cage wheel %s across, built from %s, its stout '
            'round axle %s thick sticking out on one side, %s') % (cm(D), woods, cm(2 * min(live)), ERA['II'])
    avoid = ['a modern wheel', 'metal rim or spokes', 'a cart']
    photo = {'query': 'ancient wooden wheel', 'control_query': 'spinning wheel', 'control_scan': 'spinning_wheel_01'}
  elif waist < 0.5:   # two wheels on a short axle (the engine's match: "wheels on an axle")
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


def carved(s):
  """any other engine body (vessels first): the engine's cells carved out of solid material as one piece, the way a dugout
  tub or trough is made; its fit is checked on silhouettes, wood share and mass, not on a rolling profile"""
  mats = s['materials']; bb = s['bbox_m']; names = sorted(mats, key=lambda k: -mats[k]['cells'])
  woods = ' and '.join(WOOD.get(n, n) for n in names)
  solid = sum(m['volume_m3'] for m in mats.values()) / (bb[0] * bb[1] * bb[2])
  if s['need'] == 'tower':
    h = s['judged']['measures'].get('height_m', bb[2])
    ns = sum(mats[k]['cells'] for k in mats if k in ('granite', 'rock_salt', 'limestone', 'basalt')); nw = sum(mats[k]['cells'] for k in mats if k in ('oak', 'pine'))
    stone = ns >= 0.35 * sum(m['cells'] for m in mats.values()) and ns >= nw * 0.8
  if s['need'] == 'tower' and stone:
    text = ('an ancient dry-stone tower %s tall: a round tower of rough blocks stacked in courses without mortar (%s), with rings of timber lacing where wood is used, joints staggered, slightly tapering, '
            'a pillar of single great stones rising from its top, weathered, lichen in the joints, %s') % ('%d m' % round(h), woods, ERA['II'].split(':')[0])
    avoid = ['a castle', 'mortar or cement', 'a modern building', 'bricks']
    photo = {'query': 'round stone tower', 'control_query': 'boulder rock', 'control_scan': 'boulder_01'}
    name = 'ancient dry-stone tower'
  elif s['need'] == 'tower':
    text = ('an ancient hand-built log watchtower %s tall: a tapering crib of whole %s logs laid crosswise in courses, notched at the corners, '
            'with a floor of split logs on top and a single trunk mast rising above it, %s') % ('%d m' % round(h), woods, ERA['II'])
    avoid = ['a modern building', 'sawn planks', 'nails or metal', 'a castle', 'stone masonry']
    photo = {'query': 'log tower', 'control_query': 'tree trunk log', 'control_scan': 'dead_tree_trunk_02'}
    name = 'ancient log watchtower'
  elif s['need'] == 'vessel':
    held = s.get('judged', {}).get('measures', {}).get('held_l', 0)
    if names[0] == 'wax':
      text = ('an ancient hand-shaped beeswax water basin, a low thick-walled block %s by %s and %s high, moulded from dark amber beeswax, '
              'fingermarks and tool smoothing on its waxy surface, dust in the hollows, holding about %d litres') % (cm(bb[0]), cm(bb[1]), cm(bb[2]), round(held))
    else:
      text = ('an ancient hand-carved wooden water tub, a low irregular dugout basin %s by %s and %s high, carved from one block of %s, '
              'thick uneven walls with the inside hollowed out by adze, holding about %d litres, %s') % (cm(bb[0]), cm(bb[1]), cm(bb[2]), woods, round(held), ERA['II'])
    avoid = ['a modern bucket or barrel', 'metal hoops', 'a glazed ceramic pot', 'a smooth lathe-turned bowl']
    photo = {'query': 'wooden mortar', 'control_query': 'wooden bowl', 'control_scan': 'wooden_bowl_01'}
    name = 'ancient beeswax basin' if names[0] == 'wax' else 'ancient carved wooden tub'
    if names[0] == 'wax': photo = {'query': 'raw beeswax', 'control_query': 'wooden bowl', 'control_scan': 'wooden_bowl_01'}
  else:
    text = ('an ancient hand-built %s, %s by %s and %s high, built from %s, %s') % (s['need'], cm(bb[0]), cm(bb[1]), cm(bb[2]), woods, ERA['II'])
    avoid = ['anything modern', 'metal']
    photo = {'query': 'ancient wooden ' + s['need'], 'control_query': 'tree trunk log', 'control_scan': 'dead_tree_trunk_02'}
    name = 'ancient ' + s['need']
  fit = {'form': 'tower' if s['need'] == 'tower' else 'carved', 'bbox_m': bb, 'cell_m': s['cell_m'], 'grid': s['grid'], 'solid_share': round(solid, 3), 'mass_kg': s['mass_kg'],
         'tol': {'size': 0.10, 'iou': 0.70, 'mass': 0.30}}
  return name, text, avoid, photo, fit


def item(s):
  if s['need'] == 'roller' and s.get('rolling'):
    form, text, avoid, photo, fit = roller(s); size = max(fit['diameter_m'], fit['length_m'])
    name = 'ancient ' + ('wheel on a stub axle' if 'stub axle' in text else 'wheel pair on a short axle' if form == 'wheelset' else 'load roller')
  elif s['need'] in ('vessel', 'tower') and len(s.get('body', [])) > 8:
    name, text, avoid, photo, fit = carved(s); size = max(fit['bbox_m'])
  else: return None
  like = [h.get('name') for h in s.get('novelty', {}).get('like', [])]
  # the whole-object typicality bar only where the crafted form IS the engine's human equivalent and the photo query is it
  # (the engine's matches are coarse: its open double-cage drum is "like wheels on an axle", but photos of wheels are spoked
  # single wheels; so every crafted form is judged as novel: real materials up close, real image stats whole)
  fit['shape_bar'] = 'novel'
  main = max(s['materials'], key=lambda k: s['materials'][k]['cells'])
  bark = fit.get('form') == 'tower' and main in ('pine', 'oak')
  if fit.get('form') == 'tower' and main == 'granite': fit['shape_bar'] = 'real'   # a round dry-stone tower IS a broch: judge the whole shot against brochs too
  photo['material_query'] = 'log wall texture' if bark else MATQ.get(main, 'weathered wood grain close up')
  return {'id': s['id'], 'name': name, 'size': round(size, 3),
          'tris': 12000, 'prompt': text, 'avoid': avoid, 'photo': photo, 'fit': fit,
          'engine': {k: s[k] for k in ('need', 'name', 'their_word', 'said', 'credit', 'place', 'world_day', 'mass_kg', 'com_m', 'materials', 'judged', 'novelty', 'rolling', 'body', 'cell_m', 'grid', 'bbox_m') if k in s}}


if __name__ == '__main__':
  SP, OUT = sys.argv[1], sys.argv[2]; only = sys.argv[3:]
  items = []
  for p in sorted(glob.glob(os.path.join(SP, '*.json'))):
    s = json.load(open(p))
    if only and s['id'] not in only: continue
    it = s if ('fit' in s and 'photo' in s and 'prompt' in s) else item(s)   # a hand-written item (vehicles/specs) passes as is
    if it: items.append(it); print('BRIEF', it['id'], it['fit']['form'], it['size'], '|', it['prompt'][:160])
  json.dump({'style': STYLE, 'props': items}, open(OUT, 'w'), indent=1)

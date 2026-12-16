# Decor rest gate for furnished buildings (15 Dec, sparse rooms job): every item furnish.py placed must rest on what
# carries it, the way world_rules 'rest' judges a thing on the ground, and no two items may share space.
#   stands  - floor items and items set ON a host (slot tw 'on'): rays straight down from the item's foot vertices (within
#             3 cm of its lowest point, so thin legs count) find the floor, a rug or the host's top; the closest support
#             must be within WR_FLOAT (1 cm) and nothing under it may reach more than WR_SINK (2 cm) up into the item
#   hangs   - wall-mounted items (slot tw mount 'wall'): the wall face is within 3 cm behind the item's back
#   apart   - LOD0 of two different items never overlaps (BVH overlap), except an item and the host it stands on, which
#             may touch only at the contact (the overlap is then limited to faces within 2 cm of the host's top), and rugs, which
#             furniture stands on
# Also counts the furnished items per room (decor density, small things per m2) for the report.
#   blender -b -P decor_rest.py -- FURNISHED.glb OUT.json [ROOM_TYPES]
import bpy, sys, os, json, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; ONLY = set(A[2].split(',')) if len(A) > 2 and A[2] else None
FLOAT = float(os.environ.get('WR_FLOAT', 0.01)); SINK = float(os.environ.get('WR_SINK', 0.02))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else (dict(v) if v else None)
def lod0(o): return o.type == 'MESH' and '_LOD1' not in o.name and '_LOD2' not in o.name
def kids(o):
  out = []; st = [o]
  while st:
    x = st.pop(); out.append(x); st += sorted(x.children, key=lambda c: c.name)
  return out
slots = {o.name: tw(o) for o in sc.objects if (tw(o) or {}).get('use') == 'slot'}
rooms = {t['room']: t for t in (tw(o) for o in sc.objects) if t and t.get('use') == 'room'}
groups = sorted([o for o in sc.objects if o.name.startswith('item_') and o.type == 'EMPTY'], key=lambda o: o.name)
items = []
for g in groups:
  sl = next((n for n in slots if g.name.endswith('_' + n)), None)
  if not sl: continue
  t = slots[sl]
  if ONLY and rooms.get(t['room'], {}).get('type') not in ONLY: continue
  ms = [m for m in kids(g) if lod0(m)]
  if ms: items.append({'g': g, 'slot': sl, 't': t, 'ms': ms})
def tris(ms):
  vs, fs = [], []
  for o in ms:
    e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world; b0 = len(vs)
    vs += [M_ @ v.co for v in me.vertices]; fs += [[b0 + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
  return vs, fs
item_mesh = {id(m) for it in items for m in it['ms']}
for it in items:
  it['vs'], it['fs'] = tris(it['ms']); it['bvh'] = BVHTree.FromPolygons(it['vs'], it['fs'], epsilon=0.0)
  xs = [v.x for v in it['vs']]; ys = [v.y for v in it['vs']]; zs = [v.z for v in it['vs']]
  it['lo'] = Vector((min(xs), min(ys), min(zs))); it['hi'] = Vector((max(xs), max(ys), max(zs)))
# the building without any furnished item (walls, floors) + every item: supports are found in both
bv, bf = tris([o for o in sc.objects if lod0(o) and id(o) not in item_mesh and not o.name.startswith(('ground',))])
B_bld = BVHTree.FromPolygons(bv, bf, epsilon=0.0)
rep = {'file': os.path.basename(IN), 'items': [], 'rooms': {}}
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'buildings')); import plan as PL
FLAT = PL.FLAT   # rugs lie on the floor and furniture stands on them
def support_below(it, others):
  """rays straight down from the item's foot vertices (within 3 cm of its lowest point; legs and rims, not a grid that
  misses thin legs): signed gap to the nearest surface under each (>0 gap, <0 the support reaches up into the base);
  returns the smallest |gap| and the deepest reach-in"""
  feet = [v for v in it['vs'] if v.z <= it['lo'].z + 0.03]
  step = max(1, len(feet) // 400); feet = feet[::step]; best = None; poke = 0.0
  for v in feet:
    d_ = []
    for B in [B_bld] + [o['bvh'] for o in others]:
      h2 = B.ray_cast(Vector((v.x, v.y, v.z + SINK + 0.03)), Vector((0, 0, -1)), 1.0)
      if h2[0] is not None: d_.append(v.z - h2[0].z)
    if not d_: continue
    d = min(d_, key=lambda x: abs(x)); best = d if best is None or abs(d) < abs(best) else best; poke = min(poke, d)
  return best, poke
for it in items:
  t = it['t']; kind = t['holds']; iss = []
  if t.get('mount') == 'wall':
    nf = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}[t['face']]
    c = (it['lo'] + it['hi']) / 2; back = None
    for dz in (0.25, 0.5, 0.75):
      p = Vector((c.x, c.y, it['lo'].z + (it['hi'].z - it['lo'].z) * dz))
      h_ = B_bld.ray_cast(p, Vector((-nf[0], -nf[1], 0)), 1.0)
      if h_[0] is not None:
        ext = abs((it['hi'].x - it['lo'].x) if nf[0] else (it['hi'].y - it['lo'].y)) / 2
        g_ = (p - h_[0]).length - ext; back = g_ if back is None else min(back, g_)
    if back is None or back > 0.03 or back < -0.02: iss.append('hung %s m off the wall' % (None if back is None else round(back, 3)))
    res = {'how': 'hangs', 'wall_gap_m': None if back is None else round(back, 4)}
  else:
    host = t.get('on'); others = [o for o in items if o is not it and (o['t']['holds'] == host if host else o['t']['holds'] in FLAT)]
    d, poke = support_below(it, others)
    if d is None: iss.append('nothing under it')
    elif d > FLOAT: iss.append('floats %.1f cm' % (d * 100))
    if poke < -SINK: iss.append('sunk %.1f cm into its support' % (-poke * 100))
    res = {'how': 'on ' + host if host else 'floor', 'gap_m': None if d is None else round(d, 4), 'deepest_m': round(poke, 4)}
  it['iss'] = iss; rep['items'].append(dict(slot=it['slot'], kind=kind, room=t['room'], **res, issues=iss, verdict='FAIL' if iss else 'PASS'))
# apart: no two items overlap (a host and what stands on it may touch at the top only)
clash = []
for a in range(len(items)):
  for b in range(a + 1, len(items)):
    A_, B_ = items[a], items[b]
    if any(A_['hi'][k] < B_['lo'][k] - 1e-4 or B_['hi'][k] < A_['lo'][k] - 1e-4 for k in range(3)): continue
    ov = A_['bvh'].overlap(B_['bvh'])
    if not ov: continue
    if A_['t']['holds'] in FLAT or B_['t']['holds'] in FLAT: continue   # furniture stands on rugs
    host_pair = (A_['t'].get('on') == B_['t']['holds']) or (B_['t'].get('on') == A_['t']['holds'])
    if host_pair:
      top_ = B_ if A_['t'].get('on') == B_['t']['holds'] else A_; sit_ = A_ if top_ is B_ else B_
      zc = sit_['lo'].z
      deep = [i for i, j in ov if min(sit_['vs'][k].z for k in (sit_['fs'][i] if sit_ is A_ else sit_['fs'][j])) > zc + SINK]
      if not deep: continue
    clash.append({'a': A_['slot'], 'b': B_['slot'], 'faces': len(ov)})
rep['apart'] = {'clashes': clash[:20], 'n': len(clash), 'verdict': 'FAIL' if clash else 'PASS'}
for it in items:
  r = rooms.get(it['t']['room'], {}); e = rep['rooms'].setdefault(it['t']['room'], {'type': r.get('type'), 'area_m2': r.get('area_m2'), 'items': 0, 'small': 0})
  e['items'] += 1; e['small'] += int(max(it['hi'].x - it['lo'].x, it['hi'].y - it['lo'].y) < 0.6 and (it['hi'].z - it['lo'].z) < 0.6)
for e in rep['rooms'].values():
  if e.get('area_m2'): e['items_per_m2'] = round(e['items'] / e['area_m2'], 2)
fails = [x for x in rep['items'] if x['issues']]
rep['rest'] = {'checked': len(rep['items']), 'failing': fails[:20], 'verdict': 'FAIL' if fails else 'PASS'}
rep['verdict'] = 'FAIL' if fails or clash else 'PASS'
json.dump(rep, open(OUT, 'w'), indent=1)
print('DECOR_REST', rep['verdict'], 'items', len(rep['items']), 'rest_fail', len(fails), 'clashes', len(clash),
      ' | '.join('%s %s %d items (%d small) %.2f/m2' % (k, v['type'], v['items'], v['small'], v.get('items_per_m2', 0)) for k, v in sorted(rep['rooms'].items())))

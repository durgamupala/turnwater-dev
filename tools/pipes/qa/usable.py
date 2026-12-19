# Usability gate for buildings and items (Blender, CPU). A building passes only if a person can actually use it:
#   enclosure  - with the door closed, a walker from outside can't get in (no gaps in walls/roof line at body height)
#   door       - every door node opens (hinged: open_deg; sliding: slide_axis + travel_m) without touching any other solid, every 15 mm
#   entry      - with the door open, the walker reaches the interior; >= 60% of the free floor inside is reachable
#   headroom   - >= 50% of reachable interior floor has >= 1.8 m clear above it
#   use points - every hearth/bed/store/sit point is within reach (0.7 m + its own radius) of reachable floor
# Root tw 'solid_rock' (cave): cells inside that rock shell's solid mass are not interior (see below).
# Walker = capsule radius 0.25 m (entry) / 0.12 m (enclosure: squeezing sideways), sampled at 0.3 / 0.9 / 1.5 m (a 1.75 m adult). Grid 0.1 m.
#   python usable.py -- IN.glb OUT.json [OUT_MAP.png]
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; MAP = A[2] if len(A) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else (dict(v) if v else None)
objs = list(sc.objects)
root = next((o for o in objs if tw(o) and tw(o).get('kind')), None)
doors = [o for o in objs if tw(o) and tw(o).get('use') == 'door']; door = doors[0] if doors else None   # every door node (a tram has two sliding leaves)
uses = [o for o in objs if tw(o) and tw(o).get('use') not in (None, 'door')]
rep = {'file': IN, 'kind': tw(root).get('kind') if root else None, 'door': bool(door), 'use_points': len(uses)}
def under(o, anc):
  while o:
    if o == anc: return True
    o = o.parent
  return False
def bvh(meshes):
  vs, fs = [], []
  for o in meshes:
    e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; base = len(vs)
    vs += [M @ v.co for v in me.vertices]; fs += [[base + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
  return BVHTree.FromPolygons(vs, fs) if fs else None
meshes = [o for o in objs if o.type == 'MESH']
door_meshes = [o for o in meshes if any(under(o, d_) for d_ in doors)]
solid = [o for o in meshes if o not in door_meshes]
walls_roof = [o for o in solid if any(k in o.name.lower() for k in ('wall', 'roof'))]
B_solid = bvh(solid); B_wr = bvh(walls_roof)
allv = np.array([list(o.matrix_world @ Vector(c)) for o in meshes for c in o.bound_box])
lo, hi = allv.min(0), allv.max(0)
STEP = 0.1; RAD = 0.25; HS = (0.3, 0.9, 1.5)      # 0.3: the floor itself is not an obstacle, a hearth ring is
xs = np.arange(lo[0] - 2.5, hi[0] + 2.5, STEP); ys = np.arange(lo[1] - 2.5, hi[1] + 2.5, STEP)
def free_grid(B_extra, rad=None):
  rad = RAD if rad is None else rad
  F = np.ones((len(ys), len(xs)), bool)
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      for h in HS:
        p = Vector((x, y, h)); hit = B_solid.find_nearest(p, rad)
        if hit[0] is not None: F[j, i] = False; break
        if B_extra is not None and B_extra.find_nearest(p, rad)[0] is not None: F[j, i] = False; break
  return F
def flood(F, start):
  R = np.zeros_like(F); j, i = start
  if not F[j, i]: return R
  R[j, i] = True
  while True:
    N = R.copy(); N[1:] |= R[:-1]; N[:-1] |= R[1:]; N[:, 1:] |= R[:, :-1]; N[:, :-1] |= R[:, 1:]; N &= F
    if (N == R).all(): return R
    R = N
# interior = cells with roof/ceiling straight above and walls all round (door closed)
B_int = bvh(solid + door_meshes)
INT = np.zeros((len(ys), len(xs)), bool); HEAD = np.zeros_like(INT)
for j, y in enumerate(ys):
  for i, x in enumerate(xs):
    hit = B_int.ray_cast(Vector((x, y, 0.1)), Vector((0, 0, 1)), 8.0)
    if hit[0] is not None: INT[j, i] = True; HEAD[j, i] = hit[3] >= 1.8
# exclude the eaves ring: interior must also be enclosed sideways (rays in 8 directions hit within the building's own
# span: 10 m missed the far gable of a 16 m longhouse)
RAYMAX = float(max(hi[0] - lo[0], hi[1] - lo[1]) + 1.0)
for j, y in enumerate(ys):
  for i, x in enumerate(xs):
    if not INT[j, i]: continue
    for k in range(8):
      a = 2 * math.pi * k / 8
      if B_int.ray_cast(Vector((x, y, 1.0)), Vector((math.cos(a), math.sin(a), 0)), RAYMAX)[0] is None: INT[j, i] = False; break
# a building made from a thick rock shell (cave: tw solid_rock = mesh name prefixes, outward normals) holds solid rock
# between its surfaces: walker cells there are 'roofed' and 'walled' too, but they are inside the rock (the first surface
# straight up is seen from behind), so they are not interior. Only buildings that declare solid_rock are affected.
ROCK = (tw(root) or {}).get('solid_rock') if root else None
if ROCK:
  B_rock = bvh([o for o in solid if any(o.name.startswith(p_) for p_ in ROCK)]); n_in = 0
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      if not INT[j, i]: continue
      h_ = B_rock.ray_cast(Vector((x, y, 0.1)), Vector((0, 0, 1)), 60.0)
      if h_[0] is not None and h_[1].z > 0: INT[j, i] = False; n_in += 1
  rep['inside_rock_cells'] = n_in
start = (1, 1)                                     # a grid corner, outside everything
B_door_closed = bvh(door_meshes) if door_meshes else None
RAD_ENC = float(os.environ.get('ENC_RAD', '0.1'))   # enclosure: a person squeezing sideways (0.2 m) - the 0.5 m walker missed gaps under ~0.6 m (duet walk tests, 12 Dec)
F_closed = free_grid(B_door_closed, RAD_ENC); R_closed = flood(F_closed, start)
leak = int((R_closed & INT).sum())
rep['enclosure'] = {'interior_cells': int(INT.sum()), 'reached_with_door_closed': leak, 'ok': leak == 0}
gates = {'enclosure': leak == 0}
if door:
  # Each door node opens one of two ways, every in-between frame checked (steps so no point moves > SWING_MM, default 15 mm):
  #  hinged  tw {open_deg}: swings about the node's own vertical axis (glTF Y-up hinge becomes Blender Z on import)
  #  sliding tw {slide_axis: [x, y, z], travel_m}: the leaf runs along slide_axis, given in the door node's own axes
  #          (Blender Z up; a glTF-side author writing Y-up may give slide_axis_gltf instead). A leaf runs touching its
  #          track, so contacts already there with the door shut are ignored; only new contact during the run counts.
  from mathutils.bvhtree import BVHTree as _BT
  STEP_M = float(os.environ.get('SWING_MM', '15')) / 1000; per = []; clash_all = 0
  for dn in doors:
    d = tw(dn); mine = [o for o in door_meshes if under(o, dn)]
    M0 = dn.matrix_world.copy(); Li = M0.inverted(); lv, lf = [], []
    for o in mine:
      e = o.evaluated_get(dg); me = e.to_mesh(); Mo = Li @ o.matrix_world; b0 = len(lv)
      lv += [Mo @ v.co for v in me.vertices]; lf += [[b0 + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
    others = bvh(solid + [o for o in door_meshes if o not in mine])   # walls, posts, lintel, stones, furniture, other leaves
    slide = d.get('slide_axis') or d.get('slide_axis_gltf')
    if slide and d.get('travel_m'):
      ax = Vector(d['slide_axis']) if d.get('slide_axis') else Vector((slide[0], -slide[2], slide[1]))
      ax = ax.normalized(); tr = float(d['travel_m'])
      if lv:   # 1.5 mm inset about the leaf centre, as in building_gate's sash sweep
        lo_ = Vector([min(v[i] for v in lv) for i in range(3)]); hi_ = Vector([max(v[i] for v in lv) for i in range(3)]); cc = (lo_ + hi_) / 2
        lv = [Vector([cc[i] + (v[i] - cc[i]) * (1 - 0.003 / max(hi_[i] - lo_[i], 0.01)) for i in range(3)]) for v in lv]
      nst = max(10, int(math.ceil(tr / STEP_M))); pose = lambda f: M0 @ Matrix.Translation(ax * tr * f)
      mode = {'mode': 'slide', 'axis_local': [round(c, 3) for c in ax], 'travel_m': tr}
    else:
      ang = math.radians(d.get('open_deg', 90)); rad = max((math.hypot(v.x, v.y) for v in lv), default=0.0)
      nst = max(10, int(math.ceil(abs(ang) * rad / STEP_M))); pose = lambda f, a=ang: M0 @ Matrix.Rotation(a * f, 4, 'Z')
      mode = {'mode': 'hinge', 'open_deg': d.get('open_deg')}
    base = None; clash = 0; clash_at = None
    for k in range(nst + 1):
      Mk = pose(k / nst)
      pairs = set(_BT.FromPolygons([Mk @ v for v in lv], lf, epsilon=0.0).overlap(others)) if (others and lf) else set()
      if mode['mode'] == 'slide':
        if base is None: base = pairs
        pairs = pairs - base
      if len(pairs) > clash: clash, clash_at = len(pairs), round(k / nst, 3)
    dn.matrix_world = pose(1.0); bpy.context.view_layer.update(); dg.update()
    per.append(dict(mode, node=dn.name, clash_faces_with_solids=clash, clash_at_fraction=clash_at, frames_checked=nst + 1)); clash_all += clash
  rep['door'] = per[0] if len(per) == 1 else {'doors': per}
  gates['door_swings_clear'] = clash_all == 0
  B_door_open = bvh(door_meshes)
  F_open = free_grid(B_door_open); R_open = flood(F_open, start)
  reach_in = R_open & INT; free_in = F_open & INT
  share = float(reach_in.sum() / max(1, free_in.sum()))
  head = float((reach_in & HEAD).sum() / max(1, reach_in.sum()))
  rep['entry'] = {'reachable_interior_m2': round(float(reach_in.sum()) * STEP * STEP, 2), 'free_interior_m2': round(float(free_in.sum()) * STEP * STEP, 2),
                  'reachable_share': round(share, 3), 'headroom_1p8_share': round(head, 3)}
  gates['entry'] = share >= 0.6; gates['headroom'] = head >= 0.5
  pts = []
  ry, rx = np.nonzero(reach_in | (R_open & ~INT)); cells = np.stack([xs[rx], ys[ry]], 1)
  for u in uses:
    p = np.array(u.matrix_world.translation[:2]); t = tw(u); need = 0.7 + float(t.get('radius', 0)) + (0.45 if t['use'] == 'bed' else 0)
    dmin = float(np.sqrt(((cells - p) ** 2).sum(1)).min()) if len(cells) else 99
    pts.append({'name': u.name, 'use': t['use'], 'dist_to_walkable': round(dmin, 2), 'ok': dmin <= need})
  rep['use_points'] = pts; gates['use_points'] = all(p['ok'] for p in pts) and len(pts) > 0
else:
  gates['door_swings_clear'] = False; gates['entry'] = False
if MAP:
  try:
    from PIL import Image
    im = np.zeros((len(ys), len(xs), 3), np.uint8); im[~F_closed] = (90, 60, 40); im[INT] = (40, 40, 90)
    if door: im[R_open & INT] = (60, 190, 80); im[R_open & ~INT] = (160, 200, 160); im[~F_open & F_closed] = (220, 160, 40)
    Image.fromarray(im[::-1]).resize((len(xs) * 4, len(ys) * 4), Image.NEAREST).save(MAP)
  except Exception as e: rep['map_error'] = repr(e)[:120]
rep['gates'] = gates; rep['verdict'] = 'PASS' if all(gates.values()) else 'FIX'
json.dump(rep, open(OUT, 'w'), indent=1)
print('USABLE', rep['verdict'], json.dumps(gates), json.dumps(rep.get('entry')))

# Independent walk-through check for one-room buildings (era I), a second opinion beside qa/usable.py.
# It answers two questions with the geometry in the glb:
#   walls  - door shut: can a slim walker get from outside to the inside anywhere? (must be no)
#            door taken away: can it get in? (must be yes: the doorway is the way in and the door is what shuts it)
#   door   - door open: does the walker reach the inside? does the leaf swing from shut to open, every in-between
#            frame, without touching ANY other solid (walls, roof, posts, lintel, furniture, floor)?
# Walker: radius WALK_R (default 0.15 m: "no gap a 0.3 m body fits through", qa/world_rules.py) sampled at 0.35, 0.9,
# 1.5 m and head height (top of the sphere at 1.75 m) above the floor on a WALK_GRID (default 0.03 m) grid, flooded
# 8-way from a corner outside the building. It finds any gap 0.35 m wide or more, at any angle.
#   python walk_check.py -- IN.glb OUT.json        (pip bpy)   or   blender -b -P walk_check.py -- IN.glb OUT.json
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]
RAD = float(os.environ.get('WALK_R', 0.15)); STEP = float(os.environ.get('WALK_GRID', 0.03)); HS = (0.35, 0.9, 1.5, 1.75 - float(os.environ.get('WALK_R', 0.15)))   # top sphere ends at head height 1.75 m
SWING_MM = float(os.environ.get('SWING_MM', 15)); GAP = float(os.environ.get('SWING_GAP', 0.0))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else (dict(v) if v else None)
objs = list(sc.objects)
root = next((o for o in objs if tw(o) and tw(o).get('kind') == 'building'), None)
doors = [o for o in objs if tw(o) and tw(o).get('use') == 'door']
rep = {'file': os.path.basename(IN), 'type': tw(root).get('type') if root else None, 'era': tw(root).get('era') if root else None,
       'doors': len(doors), 'walker_radius_m': RAD, 'grid_m': STEP}
def under(o, anc):
  while o:
    if o == anc: return True
    o = o.parent
  return False
def tris(meshes, M_of=lambda o: o.matrix_world):
  vs, fs = [], []
  for o in meshes:
    e = o.evaluated_get(dg); me = e.to_mesh(); M = M_of(o); b = len(vs)
    vs += [M @ v.co for v in me.vertices]; fs += [[b + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
  return vs, fs
def bvh(meshes):
  vs, fs = tris(meshes); return BVHTree.FromPolygons(vs, fs, epsilon=0.0) if fs else None
meshes = [o for o in objs if o.type == 'MESH']
door = doors[0] if doors else None
leaf = [o for o in meshes if door and under(o, door)]
rest = [o for o in meshes if o not in leaf]
floor_z = float(tw(root).get('interior_floor_z', 0.0)) if root else 0.0
allv = np.array([list(o.matrix_world @ Vector(c)) for o in meshes for c in o.bound_box]); lo, hi = allv.min(0), allv.max(0)
xs = np.arange(lo[0] - 1.0, hi[0] + 1.0, STEP); ys = np.arange(lo[1] - 1.0, hi[1] + 1.0, STEP)
def free(Bs):
  F = np.ones((len(ys), len(xs)), bool)
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      for h in HS:
        p = Vector((x, y, floor_z + h))
        if any(B is not None and B.find_nearest(p, RAD)[0] is not None for B in Bs): F[j, i] = False; break
  return F
def flood(F):
  R = np.zeros_like(F); R[0, 0] = F[0, 0]
  while True:
    N = R.copy(); N[1:] |= R[:-1]; N[:-1] |= R[1:]; N[:, 1:] |= R[:, :-1]; N[:, :-1] |= R[:, 1:]
    N[1:, 1:] |= R[:-1, :-1]; N[:-1, :-1] |= R[1:, 1:]; N[1:, :-1] |= R[:-1, 1:]; N[:-1, 1:] |= R[1:, :-1]; N &= F   # 8-way: a slanted gap is walked along, not on a staircase
    if (N == R).all(): return R
    R = N
# inside = roof or ceiling straight overhead AND solid in all 16 horizontal directions at 1 m (door shut)
B_shut = bvh(meshes); span = float(max(hi[0] - lo[0], hi[1] - lo[1]) + 1.0)
INS = np.zeros((len(ys), len(xs)), bool)
for j, y in enumerate(ys):
  for i, x in enumerate(xs):
    if B_shut.ray_cast(Vector((x, y, floor_z + 0.1)), Vector((0, 0, 1)), 10.0)[0] is None: continue
    INS[j, i] = all(B_shut.ray_cast(Vector((x, y, floor_z + 1.0)), Vector((math.cos(a), math.sin(a), 0)), span)[0] is not None
                    for a in (2 * math.pi * k / 16 for k in range(16)))
B_rest = bvh(rest); B_leaf = bvh(leaf) if leaf else None
F_shut = free([B_rest, B_leaf]); F_none = free([B_rest])
R_shut = flood(F_shut); R_none = flood(F_none)
inside = int(INS.sum()); free_in = int((F_none & INS).sum())
rep['walls'] = {'inside_m2': round(inside * STEP * STEP, 2),
                'reached_door_shut_m2': round(float((R_shut & INS).sum()) * STEP * STEP, 2),
                'reached_no_door_m2': round(float((R_none & INS).sum()) * STEP * STEP, 2)}
# where the walker got in with the door shut: the reached inside cell nearest the outside, for the report
leak = np.argwhere(R_shut & INS)
if len(leak): j, i = leak[0]; rep['walls']['first_leak_xy'] = [round(float(xs[i]), 2), round(float(ys[j]), 2)]
if door:
  d = tw(door); ang = math.radians(float(d.get('open_deg', 90)))
  M0 = door.matrix_world.copy(); Li = M0.inverted()
  lv, lf = tris(leaf, lambda o: Li @ o.matrix_world)
  rad = max((math.hypot(v.x, v.y) for v in lv), default=0.0)
  n = max(10, int(math.ceil(abs(ang) * rad / (SWING_MM / 1000))))
  per = {o.name: bvh([o]) for o in rest}; hits = {}
  for k in range(n + 1):
    Mk = M0 @ Matrix.Rotation(ang * k / n, 4, 'Z'); BL = BVHTree.FromPolygons([Mk @ v for v in lv], lf, epsilon=GAP)
    for name, B in per.items():
      if B is None: continue
      c = len(BL.overlap(B))
      if c and (name not in hits or c > hits[name][0]): hits[name] = (c, round(math.degrees(ang * k / n), 1))
  door.matrix_world = M0 @ Matrix.Rotation(ang, 4, 'Z'); bpy.context.view_layer.update(); dg.update()
  F_open = free([B_rest, bvh(leaf)]); R_open = flood(F_open)
  share = float((R_open & INS).sum()) / max(1, free_in)
  rep['door'] = {'open_deg': d.get('open_deg'), 'opens': d.get('opens'), 'frames_checked': n + 1,
                 'touches': {k: {'faces': v[0], 'at_deg': v[1]} for k, v in sorted(hits.items())},
                 'reached_door_open_share': round(share, 3)}
checks = {
  'one_door': len(doors) == 1 and len(leaf) > 0,
  'walls_stop_walker': rep['walls']['reached_door_shut_m2'] == 0 and inside > 0,
  'doorway_is_the_way_in': rep['walls']['reached_no_door_m2'] > 0,
  'door_opens_clear': bool(door) and not rep['door']['touches'],
  'in_once_door_open': bool(door) and rep['door']['reached_door_open_share'] >= 0.6,
}
rep['checks'] = checks; rep['verdict'] = 'PASS' if all(checks.values()) else 'FAIL'
json.dump(rep, open(OUT, 'w'), indent=1)
print('WALK', rep['verdict'], rep['file'], json.dumps(checks))

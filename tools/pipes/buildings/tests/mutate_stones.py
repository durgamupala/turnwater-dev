# Planted faults for standing stones (stones.py): break a built stone or circle on purpose, keep every claim in its
# extras as it was (a stale claim is part of the fault), and write a new glb. test_stones.py proves qa/planted.py
# (world rule 'planted') catches each one.
#   blender -b -P mutate_stones.py -- IN.glb OUT.glb MODE
# MODE:
#   shallow  : the stone lifted so only a fifth of its height is in the ground (packing left where it was)
#   lifted   : the stone stood on the turf, 0 cm in the ground, still saying planted_m (old rules let this through)
#   nopack   : the packing stones taken away
#   lean     : the stone tipped 18 deg about its ground point
#   heavy    : the stone scaled x2 (8x the mass: past what era I people could raise)
#   thin     : the stone shaved to a 0.1 m slab (snaps when tipped into its pit)
#   packin   : one packing stone pushed into the stone
#   gap      : (circle) the second stone moved up to about 20 cm from the first: no way between them
import bpy, sys, json, math
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, MODE = A[0], A[1], A[2]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
def tw(o):
  v = o.get('tw')
  try: return json.loads(v) if isinstance(v, str) else (dict(v) if v else {})
  except Exception: return {}
stones = sorted([o for o in sc.objects if tw(o).get('part') == 'standing_stone'], key=lambda o: o.name)
s0 = stones[-1]   # the tallest in a circle (they climb sunwise); the only one for a single stone
def world_xform(o, fn):
  """apply fn to every vertex in world space, keep the object's transform"""
  M = o.matrix_world.copy(); Mi = M.inverted()
  for v in o.data.vertices: v.co = Mi @ fn(M @ v.co)
  o.data.update()
def zr(o):
  zs = [(o.matrix_world @ v.co).z for v in o.data.vertices]; return min(zs), max(zs)
def ground_pt(o):
  P = [o.matrix_world @ v.co for v in o.data.vertices]; P = [p for p in P if abs(p.z) < 0.06] or P
  return sum(P, Vector()) / len(P)
if MODE == 'shallow':
  lo, hi = zr(s0); H = hi - lo; want = 0.2 * H; dz = -lo - want; world_xform(s0, lambda p: p + Vector((0, 0, dz)))
elif MODE == 'lifted':
  lo, _ = zr(s0); world_xform(s0, lambda p: p + Vector((0, 0, -lo + 0.002)))
  for o in list(sc.objects):
    if tw(o).get('part') == 'packing' and tw(o).get('for') == s0.name:   # packing under a stone that is not in a pit
      lo_p, hi_p = zr(o); world_xform(o, lambda p, d=-(hi_p + 0.02): p + Vector((0, 0, d)))
elif MODE == 'nopack':
  for o in list(sc.objects):
    if tw(o).get('part') == 'packing': bpy.data.objects.remove(o, do_unlink=True)
elif MODE == 'lean':
  g = ground_pt(s0); c = s0.matrix_world.translation; out = Vector((c.x, c.y, 0)).normalized() if Vector((c.x, c.y)).length > 0.5 else Vector((0, 1, 0))
  R = Matrix.Rotation(math.radians(18), 3, out.cross(Vector((0, 0, 1))).normalized())
  world_xform(s0, lambda p: g + R @ (p - g))
elif MODE == 'heavy':
  g = ground_pt(s0); world_xform(s0, lambda p: Vector((g.x + 2 * (p.x - g.x), g.y + 2 * (p.y - g.y), 2 * p.z)))
elif MODE == 'thin':
  M = s0.matrix_world; ax = (M.to_3x3() @ Vector((0, 1, 0))).normalized(); g = ground_pt(s0)
  ys = [(M @ v.co - g).dot(ax) for v in s0.data.vertices]; mid = (max(ys) + min(ys)) / 2; k = 0.1 / (max(ys) - min(ys))
  world_xform(s0, lambda p: p - ax * (((p - g).dot(ax) - mid) * (1 - k)))
elif MODE == 'packin':
  po = [o for o in sc.objects if tw(o).get('part') == 'packing' and tw(o).get('for') == s0.name][0]
  M = po.matrix_world; P = [M @ v.co for v in po.data.vertices]
  # the packing stone whose vertex is nearest the turf: move its island half its width into the stone
  g = ground_pt(s0); top = max(range(len(P)), key=lambda i: P[i].z)
  near = {top}; edges = [e.vertices[:] for e in po.data.edges]; grow = True
  while grow:
    grow = False
    for a, b in edges:
      if (a in near) != (b in near): near |= {a, b}; grow = True
  cen = sum((P[i] for i in near), Vector()) / len(near); d = Vector((g.x - cen.x, g.y - cen.y, 0)); move = d.normalized() * min(d.length, 0.3)
  Mi = M.inverted()
  for i in near: po.data.vertices[i].co = Mi @ (P[i] + move)
  po.data.update()
elif MODE == 'gap':
  a, b = stones[0], stones[1]; pa, pb = a.matrix_world.translation.copy(), b.matrix_world.translation.copy()
  d = pb - pa; d.z = 0; want = (tw(a).get('width_m', 1.0) + tw(b).get('width_m', 1.0)) / 2 + 0.2   # broad faces along the ring: ~20 cm apart
  move = -d.normalized() * (d.length - want)
  world_xform(b, lambda p: p + move)
  for o in list(sc.objects):
    if tw(o).get('part') == 'packing' and tw(o).get('for') == b.name: world_xform(o, lambda p: p + move)
else: raise SystemExit('unknown MODE ' + MODE)
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
print('MUTATED', MODE, s0.name, OUT)

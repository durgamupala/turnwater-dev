# Break a built building (era I builders, or plan-built houses from house.py) on purpose, so the tests can prove the walk checks catch real faults.
#   python mutate.py -- IN.glb OUT.glb MODE [WIDTH_M]
#   MODE = hole     cut a WIDTH (default 0.6 m) wide, 2.4 m tall gap through the wall (and the eave over it) where nothing
#                   inside stands right behind it, as far from the door as that allows
#          nodoor   take the door leaf away (the doorway stands open)
#          overswing  the door's open angle is pushed to 200 deg the same way, so the leaf must swing into the wall
#          unfit    rock shelter: the windbreak stops short of the rock on one side, leaving a WIDTH (default 0.45 m) gap
#                   where there is standing headroom (a hurdle cut too short for the mouth it closes)
#          lowroof  rock shelter: the overhang sags, everything of the rock above 0.6 m squashed to 45% of its height
#                   (brow ~1.8 m, back of the roof ~1.25 m: nobody stands up inside)
import bpy, bmesh, sys, json, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, MODE = A[0], A[1], A[2]; W = float(A[3]) if len(A) > 3 else 0.6
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else None
doors_ = [o for o in sc.objects if tw(o) and tw(o).get('use') == 'door']
# plan-built houses (house.py) have inside doors too: break the door to the outside (its tw rooms list holds null = outside).
# Flats and towers also have balcony doors to the outside on upper floors; the enclosure walk only goes round the ground
# floor, so taking an upper balcony leaf away planted no fault the gate could see (apartment block, apartment tower and
# Highward flat 'nodoor' passed, 15 Dec). Break the front door: by name, else the lowest outside door.
outs = [o for o in doors_ if None in (tw(o).get('rooms') or [0])]
door = next((o for o in outs if 'front_door' in o.name),
            min(outs, key=lambda o: o.matrix_world.translation.z) if outs else doors_[0])
if MODE == 'nodoor':
  for o in list(door.children_recursive): bpy.data.objects.remove(o)
elif MODE == 'overswing':
  d = tw(door); d['open_deg'] = math.copysign(200, d['open_deg']); door['tw'] = json.dumps(d)
elif MODE == 'unfit':
  # cut the windbreak back from the rock on the +x side until the gap left is WIDTH wide where a grown person can stand
  # (the last stretch of hurdle sits under the low edge of the overhang, where only a crawl gets through: the walkers
  # model a standing adult, so the fault is planted where one could walk in)
  from mathutils.bvhtree import BVHTree
  rock = next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith('rock_wall'))
  wb = next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith('windbreak'))
  B = BVHTree.FromPolygons([rock.matrix_world @ v.co for v in rock.data.vertices], [list(p.vertices) for p in rock.data.polygons])
  W = float(A[3]) if len(A) > 3 else 0.45
  st = next((o for o in sc.objects if tw(o) and tw(o).get('use') == 'store'), None)   # the side away from the store corner,
  sg = -1.0 if st is not None and st.matrix_world.translation.x > 0 else 1.0               # where the floor behind the gap is open
  wv = [wb.matrix_world @ v.co for v in wb.data.vertices]; wv = [Vector((v.x * sg, v.y, v.z)) for v in wv]; x = max(v.x for v in wv); x_cut = None
  while x > 0.6:
    ys_ = [v.y for v in wv if abs(v.x - x) < 0.04]
    if ys_:
      y = sum(ys_) / len(ys_); up = B.ray_cast(Vector((x * sg, y, 0.1)), Vector((0, 0, 1)), 20.0)
      if up[0] is not None and up[3] >= 1.85: x_cut = x - W; break
    x -= 0.04
  assert x_cut, 'no standing headroom along the windbreak'
  bm = bmesh.new(); bm.from_mesh(wb.data)
  kill = [f for f in bm.faces if (wb.matrix_world @ f.calc_center_median()).x * sg > x_cut]
  bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(wb.data); bm.free()
  print('UNFIT windbreak stops at x=%.2f, %.2f m short of standing headroom by the rock' % (x_cut * sg, W))
elif MODE == 'lowroof':
  rock = next(o for o in sc.objects if o.type == 'MESH' and o.name.startswith('rock_wall')); M = rock.matrix_world; Mi = M.inverted()
  for v in rock.data.vertices:
    w = M @ v.co
    if w.z > 0.6: w.z = 0.6 + (w.z - 0.6) * 0.45; v.co = Mi @ w
elif MODE == 'hole':
  def under(o, a):
    while o:
      if o == a: return True
      o = o.parent
    return False
  meshes = [o for o in sc.objects if o.type == 'MESH' and o.name != 'floor' and not under(o, door)]
  from mathutils.bvhtree import BVHTree
  def bvh(objs):
    vs, fs = [], []
    for o in objs:
      b = len(vs); vs += [o.matrix_world @ v.co for v in o.data.vertices]; fs += [[b + i for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(vs, fs)
  WALLS = ('wall', 'wattle', 'gable', 'roof_cover')
  B_wall = bvh([o for o in meshes if any(k in o.name for k in WALLS)]); B_all = bvh(meshes)
  dp = door.matrix_world.translation; daz = math.atan2(dp.y, dp.x)
  # the hole goes where the wall stands in the open: from 1 m out of the centre to the wall, nothing else in the way at
  # walking heights (a bed or post right behind the gap would block the walker and hide the fault); nearest the far side
  best = None
  for k in range(36):
    a = daz + math.pi + math.radians(10 * ((k + 1) // 2)) * (1 if k % 2 else -1)
    if abs((a - daz + math.pi) % (2 * math.pi) - math.pi) < math.radians(60): continue
    d = Vector((math.cos(a), math.sin(a), 0)); hw = B_wall.ray_cast(Vector((0, 0, 1.0)), d, 50.0)
    if hw[0] is None: continue
    ok = True
    for h in (0.35, 0.9, 1.5):
      for off in (-W / 2, 0, W / 2):
        sd = Vector((-d.y, d.x, 0)) * off; ha = B_all.ray_cast(Vector((0, 0, h)) + d * 1.0 + sd, d, 50.0); hw_ = B_wall.ray_cast(Vector((0, 0, h)) + d * 1.0 + sd, d, 50.0)
        if ha[0] is None or hw_[0] is None or ha[3] < hw_[3] - 0.05: ok = False
    if ok: best = (a, d, hw[3]); break
  assert best, 'no clear stretch of wall to cut'
  a, back, far = best; far += 0.3   # cut through the whole wall thickness and the eave above it
  side = Vector((-back.y, back.x, 0)); c = back * far
  for o in meshes:
    me = o.data; bm = bmesh.new(); bm.from_mesh(me); Mi = o.matrix_world.inverted(); M3 = Mi.to_3x3()
    for s in (-1, 1):   # two vertical cuts at +-W/2 across the wall, one horizontal cut at 2.4 m
      co = Mi @ (c + side * (s * W / 2)); no = (M3 @ side).normalized()
      bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Mi @ Vector((0, 0, 2.4)), plane_no=(M3 @ Vector((0, 0, 1))).normalized())
    kill = []
    for f in bm.faces:
      w = o.matrix_world @ f.calc_center_median(); r = w - c
      if abs(r.dot(side)) < W / 2 and w.z < 2.4 and w.dot(back) > far - 1.5: kill.append(f)
    if kill: bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(me); bm.free()
  print('HOLE', round(W, 2), 'm at', [round(x, 2) for x in c])
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)
print('MUTATED', MODE, OUT)

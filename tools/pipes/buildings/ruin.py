# Ruins and abandoned buildings (catalog 'ruins_wonders': ruins of era I-II villages in era III, abandoned factories
# in era VI). Takes a plan-built house glb (house.py) and lets time happen to it, the way real ruins go:
#   ruin      - roof timbers rot first and the roof falls in (thatch/slate gone), upper floors and ceilings follow,
#               door leaves, shutters and glass are gone; walls lose their tops unevenly (highest at corners, where two
#               walls brace each other; lowest at openings, where lintels fail first), the fallen stone lies as rubble
#               along both faces of each wall and in heaps inside; nothing is left of the furniture
#   abandoned - decades empty: roof holed in patches (rafters rot where water gets in), glass broken out pane by pane,
#               doors gone or hanging, walls standing, some debris inside
# Walls are cut by a boolean with a noisy height field (cut faces take the wall's own material and box UVs, so the
# broken top shows real masonry, not a stretched texture). Rubble = irregular stones in the wall's material, bedded
# 2-4 cm in the ground or resting on the floor slab.
#   blender -b -P ruin.py -- IN.glb OUT.glb [SEED] [MODE=ruin|abandoned]
import bpy, bmesh, sys, os, json, math, random
from mathutils import Vector, noise
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; MODE = A[3] if len(A) > 3 else 'ruin'
rng = random.Random(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN); sc = bpy.context.scene
def tw(o):
  try: return json.loads(o['tw']) if isinstance(o.get('tw'), str) else dict(o.get('tw') or {})
  except Exception: return {}
root = next(o for o in sc.objects if tw(o).get('kind') == 'building')
RT = tw(root)
def kill(o):
  for c in list(o.children_recursive) + [o]:
    if c.name in bpy.data.objects: bpy.data.objects.remove(c, do_unlink=True)
def glassy(o): return o.type == 'MESH' and o.data.materials and all(m and ('glass' in m.name.lower() or 'glazing' in m.name.lower()) for m in o.data.materials)
# 1. what goes first
for on_ in [o.name for o in sc.objects]:
  o = bpy.data.objects.get(on_)
  if o is None: continue
  n = o.name.lower(); t = tw(o)
  if t.get('use') in ('slot',) or n.startswith('slot_') or n.startswith('item_'): kill(o); continue   # furniture is long gone
  if t.get('use') == 'room': kill(o); continue   # not rooms any more
  if n.endswith('_soft') or n.endswith('_leaf') or 'curtain' in n or 'blind' in n or n.startswith('lamp') or 'pendant' in n:
    if MODE == 'ruin' or rng.random() < 0.7: kill(o); continue
  if glassy(o) and (MODE == 'ruin' or True): kill(o); continue   # abandoned: glass is broken out (shards swept by weather)
  if MODE == 'ruin' and (n.startswith('roof') and 'gable' not in n and 'chimney' not in n): kill(o); continue
  if MODE == 'ruin' and any(k in n for k in ('ceiling', 'stair', 'balcon', 'railing', 'gutter', 'downpipe')): kill(o); continue
  if MODE == 'ruin' and any(k in n for k in ('joinery', 'walls_int', 'door', 'shutter', 'window', 'sash', 'frame')): kill(o); continue   # timber rots: frames, partitions, doors
  if MODE == 'ruin' and o.type == 'MESH' and (n.startswith('f') and '_slab' in n or n.endswith('_floor')) and not n.startswith('f0_'): kill(o); continue
meshes = [o for o in sc.objects if o.type == 'MESH']
for o in meshes: o.select_set(False)
if MODE == 'ruin':   # plaster falls off and timber floors rot: the wall's stone shows inside, the floor is trodden earth/flag
  stone_m = next((m for o in meshes if 'walls_ext' in o.name for m in o.data.materials if m and 'plaster' not in m.name.lower() and 'paint' not in m.name.lower()), None)
  ground_m = next((m for o in meshes if o.name.lower().startswith(('site_path', 'path')) for m in o.data.materials if m), None)
  for o in meshes:
    for i, m in enumerate(o.data.materials):
      if not m: continue
      ln = m.name.lower()
      if stone_m and ('plaster' in ln or 'stucco' in ln or 'paint' in ln) : o.data.materials[i] = stone_m
      if ground_m and o.name.startswith('f0_') and o.name.endswith('_floor'): o.data.materials[i] = ground_m
def bb(o):
  P = [o.matrix_world @ Vector(c) for c in o.bound_box]; return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
allP = [bb(o) for o in meshes]; LO = Vector([min(a[i] for a, b in allP) for i in range(3)]); HI = Vector([max(b[i] for a, b in allP) for i in range(3)])
# 2. walls lose their tops: height field h(x, y)
H0 = float(RT.get('storey_h') or 2.8)
def h_of(x, y):
  if MODE != 'ruin': return 1e3
  base = H0 * (0.55 + 0.35 * noise.noise(Vector((x * 0.25 + SEED, y * 0.25, 0.3))))
  base += 0.45 * noise.noise(Vector((x * 1.3, y * 1.3 + SEED, 1.7))) + 0.12 * noise.noise(Vector((x * 4.5, y * 4.5, SEED * 0.37)))
  cx_ = min(abs(x - LO.x), abs(HI.x - x)); cy_ = min(abs(y - LO.y), abs(HI.y - y))
  base += 0.9 * max(0.0, 1.0 - min(cx_, 99) / 1.2) * max(0.0, 1.0 - min(cy_, 99) / 1.2)   # corners stand tallest
  return max(0.35, base)
def cutter(lo, hi):
  # a box whose underside is the height field, from h to far above, gridded 0.2 m (boolean-safe: closed, outward normals)
  bm = bmesh.new(); s = 0.2; nx = max(2, int((hi.x - lo.x + 1.0) / s) + 1); ny = max(2, int((hi.y - lo.y + 1.0) / s) + 1)
  x0, y0 = lo.x - 0.5, lo.y - 0.5; top = hi.z + 20
  B = [[bm.verts.new((x0 + i * s, y0 + j * s, lo.z + h_of(x0 + i * s, y0 + j * s))) for j in range(ny)] for i in range(nx)]
  T = [[bm.verts.new((x0 + i * s, y0 + j * s, top)) for j in range(ny)] for i in range(nx)]
  for i in range(nx - 1):
    for j in range(ny - 1):
      bm.faces.new((B[i][j], B[i][j + 1], B[i + 1][j + 1], B[i + 1][j]))   # faces down
      bm.faces.new((T[i][j], T[i + 1][j], T[i + 1][j + 1], T[i][j + 1]))
  for i in range(nx - 1):
    bm.faces.new((B[i][0], B[i + 1][0], T[i + 1][0], T[i][0])); bm.faces.new((B[i + 1][ny - 1], B[i][ny - 1], T[i][ny - 1], T[i + 1][ny - 1]))
  for j in range(ny - 1):
    bm.faces.new((B[0][j + 1], B[0][j], T[0][j], T[0][j + 1])); bm.faces.new((B[nx - 1][j], B[nx - 1][j + 1], T[nx - 1][j + 1], T[nx - 1][j]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('ruin_cut'); bm.to_mesh(me); bm.free(); ob = bpy.data.objects.new('ruin_cut', me); sc.collection.objects.link(ob); return ob
WALLN = [o.name for o in sc.objects if o.type == 'MESH' and not any(o.name.lower().startswith(k) for k in ('site', 'path', 'rubble', 'ground', 'garden')) and not (o.name.startswith('f0_') and any(k in o.name for k in ('_slab', '_floor')))]   # everything standing is cut to the height field (window frames, shutters, sills, walls...)
def walls(): return [bpy.data.objects[n] for n in WALLN if n in bpy.data.objects]
WALLS = walls()
removed = []   # (centre, volume, material) of what fell
if MODE == 'ruin':
  # house parts are many separate boxes (not one manifold), so no booleans: slice every wall part into 0.25 m cells
  # (vertical and horizontal cuts), then pull every vertex down to the height field. Box tops follow the broken
  # profile and stay closed; parts wholly above it collapse and are removed; only the top cell's texture is squeezed.
  g0 = min(bb(o)[0].z for o in WALLS) if WALLS else 0.0; S_ = 0.25; KUV = {}
  for o in walls():
    lo, hi = bb(o); M = o.matrix_world; Mi = M.inverted()
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(M)
    if g0 + max(h_of(x * 0.5 + lo.x, lo.y) for x in range(1)) < hi.z or True:
      for ax, a0, a1 in ((0, lo.x, hi.x), (1, lo.y, hi.y), (2, lo.z, hi.z)):
        k = math.floor(a0 / S_) + 1
        while k * S_ < a1:
          co = [0, 0, 0]; co[ax] = k * S_; no = [0, 0, 0]; no[ax] = 1
          bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no); k += 1
      # faces wholly above the profile go; the rest are pulled down to it; the open top is capped (holes_fill) so the
      # broken wall is closed. Clamping whole faces instead stacked the upper storey's walls onto the lower's tops (1800
      # coplanar pairs that render black).
      H_ = {v: g0 + h_of(v.co.x, v.co.y) for v in bm.verts}
      bmesh.ops.delete(bm, geom=[f for f in bm.faces if all(v.co.z >= H_[v] - 1e-4 for v in f.verts)], context='FACES')
      bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
      uvl = bm.loops.layers.uv.active
      def k_uv():   # texture scale of this part (UV units per metre), from faces the cut does not touch
        R = []
        for f in bm.faces:
          a = f.calc_area()
          if a < 1e-4 or not uvl: continue
          us = [l[uvl].uv for l in f.loops]; ua = 0.5 * abs(sum(us[i].x * us[i - 1].y - us[i - 1].x * us[i].y for i in range(len(us))))
          if ua > 0: R.append(math.sqrt(ua / a))
        R.sort(); return R[len(R) // 2] if R else 1.0
      K_ = k_uv(); KUV[o.name] = K_
      moved = set(v for v in bm.verts if v.co.z > H_[v])
      for v in bm.verts: v.co.z = min(v.co.z, H_[v])
      if uvl:   # faces the cut squeezed get box-projected UVs at the part's own texture scale (no smeared strips)
        for f in {f for v in moved for f in v.link_faces}:
          n = f.normal; ax = max(range(3), key=lambda k: abs(n[k]))
          for l in f.loops:
            w = l.vert.co; l[uvl].uv = ((w.y, w.z) if ax == 0 else (w.x, w.z) if ax == 1 else (w.x, w.y)); l[uvl].uv *= K_
      bmesh.ops.dissolve_degenerate(bm, dist=1e-4, edges=list(bm.edges))
      bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.calc_area() < 1e-7], context='FACES')
      bmesh.ops.remove_doubles(bm, verts=list(bm.verts), dist=1e-5)
      top = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - g0 - h_of(v.co.x, v.co.y)) < 2e-3 for v in e.verts)]
      if top:
        r_ = bmesh.ops.holes_fill(bm, edges=top, sides=0)
        nf = r_.get('faces', [])
        if nf:
          nf = bmesh.ops.triangulate(bm, faces=nf)['faces']
          if uvl:
            for f in nf:
              for l in f.loops: l[uvl].uv = (l.vert.co.x * K_, l.vert.co.y * K_)
      # clamped neighbour boxes can end up with coplanar same-facing patches (render black): drop the smaller one
      bk = {}
      for f in bm.faces:
        n = f.normal; ax = max(range(3), key=lambda k: abs(n[k]))
        if abs(n[ax]) < 0.999: continue
        c = f.calc_center_median(); bk.setdefault((ax, n[ax] > 0, round(c[ax], 3)), []).append(f)
      dead = set()
      for (ax, sg, _), fs in bk.items():
        if len(fs) < 2: continue
        o2 = [k for k in range(3) if k != ax]
        R_ = [(f, [min(v.co[k] for v in f.verts) for k in o2], [max(v.co[k] for v in f.verts) for k in o2]) for f in fs]
        for i in range(len(R_)):
          for j in range(i + 1, len(R_)):
            fa, la, ha = R_[i]; fb, lb, hb = R_[j]
            if fa in dead or fb in dead: continue
            ov = all(min(ha[k], hb[k]) - max(la[k], lb[k]) > 1e-3 for k in range(2))
            if ov and abs(fa.calc_center_median()[ax] - fb.calc_center_median()[ax]) < 1e-3: dead.add(fa if fa.calc_area() < fb.calc_area() else fb)
      if dead: bmesh.ops.delete(bm, geom=list(dead), context='FACES')
    bm.transform(Mi); np0 = len(o.data.polygons); bm.to_mesh(o.data); bm.free(); o.data.update()
    print('RUIN_CUT', o.name, np0, '->', len(o.data.polygons))
    if not o.data.polygons: bpy.data.objects.remove(o, do_unlink=True)
# 3. rubble: irregular stones along wall feet and in heaps inside, in the wall's own material
def stone_mesh(r, mat, loc, k=1.0):
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
  sx, sy, sz = 1 + rng.random() * 0.6, 0.7 + rng.random() * 0.5, 0.45 + rng.random() * 0.3
  k = rng.random() * 10
  for v in bm.verts:
    d = 1 + 0.18 * noise.noise(v.co * (3.0 / r) + Vector((k, 0, 0)))
    v.co = Vector((v.co.x * sx * d, v.co.y * sy * d, v.co.z * sz * d))
  zmin = min(v.co.z for v in bm.verts)
  for v in bm.verts: v.co.z -= zmin
  uvl = bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = ((l.vert.co.x + loc.x) * k, (l.vert.co.y + l.vert.co.z + loc.y) * k)   # the wall texture at the wall's own scale
  me = bpy.data.meshes.new('rubble'); bm.to_mesh(me); bm.free()
  if mat: me.materials.append(mat)
  ob = bpy.data.objects.new('rubble', me); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler = (0, 0, rng.random() * 6.28); return ob
rub = []
if MODE == 'ruin':
  ext = [o for o in walls() if 'ext' in o.name.lower()] or walls()
  mat = next((m for o in ext for m in o.data.materials if m and 'paint' not in m.name.lower()), None)
  KR = next((KUV[o.name] for o in ext if o.name in KUV), 1.0)
  N = int(min(320, max(60, (HI.x - LO.x + HI.y - LO.y) * 9)))
  g0 = LO.z
  for i in range(N):
    # along the outline (both faces) or heaped inside
    if rng.random() < 0.7:
      side = rng.randrange(4); t = rng.random(); off = rng.choice((-1, 1)) * (0.35 + rng.random() ** 2 * 1.4)
      x, y = ((LO.x + t * (HI.x - LO.x), LO.y + off) if side == 0 else (LO.x + t * (HI.x - LO.x), HI.y + off) if side == 1 else (LO.x + off, LO.y + t * (HI.y - LO.y)) if side == 2 else (HI.x + off, LO.y + t * (HI.y - LO.y)))
    else:
      x = LO.x + (0.2 + 0.6 * rng.random()) * (HI.x - LO.x); y = LO.y + (0.2 + 0.6 * rng.random()) * (HI.y - LO.y)
    r = 0.1 + rng.random() ** 1.5 * 0.2
    rub.append(stone_mesh(r, mat, Vector((x, y, 0.0)), KR))
  # sit each stone on whatever is under it (floor slab or ground), bedded 2-4 cm; skip stones that land inside a wall
  dg = bpy.context.evaluated_depsgraph_get()
  for s in list(rub):
    o_ = Vector((s.location.x, s.location.y, HI.z + 5)); hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, o_, Vector((0, 0, -1)))
    while hit and ob and ob.name.startswith('rubble'): hit, loc, nrm, idx, ob, M = sc.ray_cast(dg, loc + Vector((0, 0, -0.001)), Vector((0, 0, -1)))
    if hit and ob and any(k in ob.name.lower() for k in ('wall', 'gable', 'chimney', 'joinery')): bpy.data.objects.remove(s, do_unlink=True); rub.remove(s); continue
    z = loc.z if hit else 0.0; s.location.z = z - 0.02 - rng.random() * 0.02
  print('RUBBLE', len(rub))
else:   # abandoned: roof holes where rafters rotted (patches of the roof skin gone), glass already out
  for o in [o for o in sc.objects if o.type == 'MESH' and o.name.lower().startswith('roof') and 'chimney' not in o.name.lower() and 'gable' not in o.name.lower()]:
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world
    kill_ = [f for f in bm.faces if noise.noise((M @ f.calc_center_median()) * 0.45 + Vector((SEED, 0, 0))) > 0.32]
    bmesh.ops.delete(bm, geom=kill_, context='FACES'); bm.to_mesh(o.data); bm.free()
RT.update(kind='ruin' if MODE == 'ruin' else 'building', ruin=MODE, enterable=True, bedded_m=max(0.26, float(RT.get('bedded_m', 0) or 0)), storeys_was=RT.get('storeys'))
RT.pop('storeys', None)   # not a plan-built house any more: world_rules must not walk it as one
root['tw'] = json.dumps(RT)
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
print('RUIN_DONE', MODE, os.path.basename(OUT))

# Buildings pipeline, era I: an enterable longhouse (Neolithic/early farming type: post-built, wattle-and-daub walls,
# gabled reed thatch, two rows of roof posts inside, door in the middle of the long side), built from parts so it is
# USABLE: hinged door node, real floor with headroom, hearths/beds/stores as use points. Image-to-3D gave a sealed
# shell (10 Dec), so buildings are made here. Proportions from excavated/reconstructed longhouses (6-7 m wide,
# 14-30 m long, ~45 deg thatch).
#   python longhouse.py -- OUT.glb TEX_DIR [SEED] [LENGTH_M] [WIDTH_M]
import bpy, bmesh, sys, os, math, json
from mathutils import Vector, Matrix, noise
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kit, thatch, daub
A = sys.argv[sys.argv.index('--') + 1:]
OUT, TEX = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 1; LEN = float(A[3]) if len(A) > 3 else 16.0; WID = float(A[4]) if len(A) > 4 else 6.4
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
K = kit.Kit(TEX, SEED); rnd = K.rnd
T = 0.22; HW = 2.0 + rnd.uniform(-0.05, 0.1); PITCH = math.radians(rnd.uniform(44, 49)); OVER = 0.55; TH = 0.42; VERGE = 0.5
DW, DH = float(os.environ.get('DOOR_W', 1.0)), 1.8
DOOR_AZ = 0.0                                           # door in the east gable (as excavated longhouses: entrance at the
                                                        # gable end; the long-side eaves come down to ~1.2 m)
# daub = rough_plaster_03 (lumpy, stony mud plaster; clay_plaster read as smooth modern render), thatch =
# thatch_roof_angled (combed reed running down the slope), gables boarded with weathered_planks
M = {'daub': K.tint(K.mat('daub', 'rough_plaster_03', breakup=True), (0.9, 0.78, 0.62)), 'thatch': K.tint(K.mat('thatch', 'thatch_roof_angled', breakup=True), (1.75, 1.55, 1.25)),
     'boards': K.mat('boards', 'weathered_planks'),
     'wood': K.mat('wood', 'rough_wood'), 'floor': K.mat('floor', 'brown_mud_dry'), 'bark': K.mat('bark', 'bark_brown_01'), 'stone': K.mat('stone', 'rock_05')}
root = bpy.data.objects.new('longhouse', None); sc.collection.objects.link(root); K.root = root
hx, hy = LEN / 2, WID / 2                                # inner half sizes (wall inner faces)
zE = HW - 0.15                                          # eave sits just under the wall top, outside
YE = hy + T + OVER; zR = zE + YE * math.tan(PITCH)       # ridge height
def roof_z(y): return zE + (YE - abs(y)) * math.tan(PITCH)   # outer thatch surface
def roof_under(y): return roof_z(y) - TH / math.cos(PITCH)    # underside (what you see from inside)
# b3 job 9: THATCH=0 / DAUB=0 give the old slab roof and plain box walls. Daub: the wattle panels carry a hand-laid
# coat DC deep (daub.py: lumps, shrinkage cracks, fallen patches showing the woven hazel); era I walls go straight into
# the ground on their posts (no sill beam: that is a later, era II+ refinement).
THATCH = os.environ.get('THATCH', '1') == '1'; DAUB = os.environ.get('DAUB', '1') == '1'
DC = 0.05 if DAUB else 0.0; TC = T - DC
STAIN = DAUB and os.environ.get('DAUB_STAIN', '1') == '1'   # crack halos, rain streaks, clay colour: baked to COLOR_0 on the coat                   # wall core thickness behind the coat
DAUBW = []                                               # (Pw, pieces, corners, seed)

# ---- walls: a box run per wall, long -Y wall split by the doorway; uv in metres / 2
def wall_run(name, p0, p1, z0, z1, thick, outward, jit_xy=True):
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); d = (p1 - p0); L = d.length; t_ = d.normalized(); n = 24 if L > 4 else 8
  cols = []
  for i in range(n + 1):
    p = p0 + t_ * (L * i / n); col = []
    for (o, z) in ((0, z0), (0, z1), (thick, z1), (thick, z0)):
      q = p + outward * o + Vector((0, 0, z))
      if z > z0:
        if jit_xy: q = K.jitter(q, 0.02)
        q.z += noise.noise(Vector((q.x * 0.7, q.y * 0.7, SEED))) * 0.04   # (a coated wall keeps its outer face plane: the coat is laid against it)
      col.append(bm.verts.new(q))
    cols.append(col)
  for i in range(n):
    for k in range(4):
      f = bm.faces.new((cols[i][k], cols[i + 1][k], cols[i + 1][(k + 1) % 4], cols[i][(k + 1) % 4]))
      for l in f.loops: co = l.vert.co; l[uv].uv = (((co - p0).dot(t_)) / 2, co.z / 2 + (0.5 if k == 1 else 0))
  for c, flip in ((cols[0], True), (cols[-1], False)):
    f = bm.faces.new(c[::-1] if flip else c)
    for l in f.loops: l[uv].uv = ((l.vert.co.x + l.vert.co.y) / 2, l.vert.co.z / 2)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return K.obj(name, bm, M['daub'], root)
gap = DW / 2 + 0.16
wall_run('wall_back', Vector((-hx - T + DC, hy, 0)), Vector((hx + T - DC, hy, 0)), 0, HW, TC, Vector((0, 1, 0)), not DAUB)
wall_run('wall_front', Vector((-hx - T + DC, -hy, 0)), Vector((hx + T - DC, -hy, 0)), 0, HW, TC, Vector((0, -1, 0)), not DAUB)
if DAUB:   # long walls: the coat wraps the corners; its top stays under the thatch's underside at the wall face
  zl_ = min(HW - 0.004, roof_under(hy + T) - 0.015); gy_ = hy + T - DC - 0.003
  for sy in (1, -1):
    DAUBW.append((lambda u, d, z, sy=sy: (u, sy * (hy + T - DC + d), z), [(-hx - T, hx + T, 0.02, zl_)], [], SEED * 5 + (1 if sy > 0 else 2)))
# gable ends: wall up to HW, then a daub triangle closing to the roof underside
for sx, nm in ((-1, 'w'), (1, 'e')):
  if sx > 0:                                       # the door gable: two wall runs either side of the doorway
    wall_run('wall_gable_e_s', Vector((hx, -hy, 0)), Vector((hx, -gap, 0)), 0, HW, TC, Vector((1, 0, 0)), not DAUB)
    wall_run('wall_gable_e_n', Vector((hx, gap, 0)), Vector((hx, hy, 0)), 0, HW, TC, Vector((1, 0, 0)), not DAUB)
    pcs_ = [(-gy_, -gap, 0.02, HW - 0.004), (gap, gy_, 0.02, HW - 0.004), (-gap, gap, DH + 0.17, HW - 0.004)] if DAUB else []
    crn_ = [(-gap, DH + 0.17, -1, 1), (gap, DH + 0.17, 1, 1)]
  else:
    wall_run('wall_gable_' + nm, Vector((sx * hx, -hy, 0)), Vector((sx * hx, hy, 0)), 0, HW, TC, Vector((sx, 0, 0)), not DAUB)
    pcs_ = [(-gy_, gy_, 0.02, HW - 0.004)] if DAUB else []; crn_ = []
  if DAUB: DAUBW.append((lambda u, d, z, sx=sx: (sx * (hx + T - DC + d), u, z), pcs_, crn_, SEED * 5 + (3 if sx > 0 else 4)))
  bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
  tri = [Vector((0, -hy - T, HW)), Vector((0, hy + T, HW)), Vector((0, 0, roof_under(0) + 0.05))]
  vs = [[bm.verts.new(Vector((sx * (hx + o), p.y, p.z))) for p in tri] for o in (0.004, T - 0.004)]   # faces a hair inside the wall's faces (jittered wall tops poke up into it: coplanar faces render black)
  for f_ in (bm.faces.new(vs[0]), bm.faces.new(vs[1][::-1])): pass
  for i in range(3):
    bm.faces.new((vs[0][i], vs[0][(i + 1) % 3], vs[1][(i + 1) % 3], vs[1][i]))
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.y / 2, l.vert.co.z / 2)
  for f in bm.faces:                               # gable boarding: vertical split planks (uv u across, v up)
    for l in f.loops: l[uv].uv = (l.vert.co.y / 1.5, l.vert.co.z / 1.5)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces); K.obj('gable_' + nm, bm, M['boards'], root)

# ---- roof: two thick thatch slabs, eaves over the long walls, verges past the gables; jittered courses
X0, X1 = -hx - T - VERGE, hx + T + VERGE; NX, NY = 40, 10
slope = YE / math.cos(PITCH)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
if THATCH:   # one thick thatch mass (thatch.py): swelling eaves with a dressed, ragged butt, rolled verges, a sag between
  # the gables; underside on the old slab's underside, so walls, gables and posts meet it as before
  P3L = lambda u, v, z: Vector((u, v - YE, z)); nz_ = TH / math.cos(PITCH)
  BODY = thatch.Body(X0, X1, 0.0, YE, zE - nz_, zR - nz_, nz_, SEED, lip=max(0.08, min(0.32, OVER - 0.08)))
  BODY.build(bm, uv, P3L, 0, tile=1.6)
else:
 for s in (-1, 1):
  grid = {}
  for lay, off in (('o', 0.0), ('i', TH / math.cos(PITCH))):
    for i in range(NX + 1):
      for j in range(NY + 1):
        x = X0 + (X1 - X0) * i / NX; y = s * YE * (1 - j / NY); z = roof_z(y) - off
        if j == 0 and lay == 'o': z += noise.noise(Vector((x * 1.7, SEED, s))) * 0.08          # ragged eave
        if lay == 'o': z += noise.noise(Vector((x * 0.6, y * 0.6, SEED + 3))) * 0.05 * (1 - j / NY)
        grid[lay, i, j] = bm.verts.new(Vector((x, y, z)))
  for lay in ('o', 'i'):
    for i in range(NX):
      for j in range(NY):
        q = (grid[lay, i, j], grid[lay, i + 1, j], grid[lay, i + 1, j + 1], grid[lay, i, j + 1])
        f = bm.faces.new(q if (lay == 'o') == (s > 0) else q[::-1])
        for l, (di, dj) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1)) if (lay == 'o') == (s > 0) else ((0, 1), (1, 1), (1, 0), (0, 0))):
          l[uv].uv = ((X0 + (X1 - X0) * (i + di) / NX) / 1.6, (j + dj) / NY * slope / 1.6)
  for i in range(NX):                                   # eave edge
    f = bm.faces.new((grid['o', i, 0], grid['o', i + 1, 0], grid['i', i + 1, 0], grid['i', i, 0]))
    for l, (a_, b_) in zip(f.loops, ((0, 0), (1, 0), (1, 0.15), (0, 0.15))): l[uv].uv = ((X0 + (X1 - X0) * (i + a_) / NX) / 2, b_)
  for i_ in (0, NX):                                    # verge edges
    for j in range(NY):
      f = bm.faces.new((grid['o', i_, j], grid['o', i_, j + 1], grid['i', i_, j + 1], grid['i', i_, j]))
      for l, (a_, b_) in zip(f.loops, ((0, 0), (1, 0), (1, 0.15), (0, 0.15))): l[uv].uv = ((j + a_) / NY * slope / 2, b_)
 bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)      # the two slabs share the ridge line
 bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
roof_o = K.obj('roof', bm, M['thatch'], root)
if os.environ.get('STRAW', '1') == '1':
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import straw; bpy.context.view_layer.update(); straw.add(roof_o, M['thatch'], SEED)
# ridge capping: a thick roll of thatch along the ridge
if THATCH:   # block-cut ridge with a pointed apron, pinned with split-hazel liggers and spars
  bmr = bmesh.new(); uvr = bmr.loops.layers.uv.new('UVMap'); bmh = bmesh.new(); uvh = bmh.loops.layers.uv.new('UVMap')
  thatch.ridge(bmr, uvr, P3L, BODY, 0, (bmh, uvh, 0), tile=1.6, seed=SEED)
  K.obj('ridge_roll', bmr, M['thatch'], root); K.obj('roof_hazel', bmh, M['bark'], root)
else: K.pole(Vector((X0 - 0.03, 0, zR - 0.05)), Vector((X1 + 0.03, 0, zR - 0.05)), 0.16, 'ridge_roll', M['thatch'])   # ends proud of the verge (no shared end plane)

# ---- structure inside: two rows of roof posts (aisled house) + door frame
PY = hy * 0.45; nposts = max(3, int(LEN / 3.2))
for sy in (-1, 1):
  for i in range(nposts):
    x = -hx + LEN * (i + 0.5) / nposts
    K.pole(Vector((x, sy * PY, 0)), Vector((x, sy * PY, roof_under(sy * PY) + 0.1)), 0.11, 'post_%s%d' % ('ns'[sy > 0], i), M['bark'])
side = Vector((0, 1, 0)); dirv = Vector((1, 0, 0)); mid = Vector((hx + T / 2, 0, 0))
pL = mid + side * (DW / 2 + 0.08); pR = mid - side * (DW / 2 + 0.08)
K.pole(pL, pL + Vector((0, 0, DH + 0.15)), 0.08, 'door_post_l', M['bark'])
K.pole(pR, pR + Vector((0, 0, DH + 0.15)), 0.08, 'door_post_r', M['bark'])
K.pole(pL + Vector((0, 0, DH + 0.1)) + side * 0.12, pR + Vector((0, 0, DH + 0.1)) - side * 0.12, 0.07, 'lintel', M['bark'])
# daub over the lintel up to the wall top
if HW - DH - 0.17 > 0.03: K.box('wall_over_door', Vector((hx + TC / 2, 0, (DH + 0.17 + HW) / 2)), (TC, 2 * gap, HW - DH - 0.17), 0, M['daub'], 2.0)
if DAUB:   # the coat on every wall face, and the woven hazel where it has fallen away
  bmc = bmesh.new(); uvc = bmc.loops.layers.uv.new('UVMap'); bmw = bmesh.new(); uvw = bmw.loops.layers.uv.new('UVMap')
  for Pw, pcs_, crn_, sd_ in DAUBW:
    print('DAUB', json.dumps(daub.coat(bmc, uvc, Pw, 0, pcs_, seed=sd_, wattle=(bmw, uvw, 0), corners=crn_, DC=DC, tile=2.0, patch_density=0.2, crack_density=0.3, stain=STAIN)))
  ao_ = bmc.verts.layers.float.get('ao'); tn_ = bmc.verts.layers.float_color.get('tint')
  if STAIN:   # the game multiplies COLOR_0 into the base colour: cracks, halos and streaks read from across the yard
    cl_ = bmc.loops.layers.color.new('Col')
    for f in bmc.faces:
      for l in f.loops:
        a_ = l.vert[ao_] if ao_ is not None else 1.0; t_ = l.vert[tn_] if tn_ is not None and l.vert[tn_][3] > 0.5 else (1.0, 1.0, 1.0, 1.0)
        l[cl_] = (a_ * t_[0], a_ * t_[1], a_ * t_[2], 1.0)
  if tn_ is not None: bmc.verts.layers.float_color.remove(tn_)
  if ao_ is not None: bmc.verts.layers.float.remove(ao_)
  K.obj('wall_daub', bmc, M['daub'], root)
  if bmw.faces: K.obj('wattle', bmw, M['bark'], root)
  else: bmw.free()
K.door(pL - side * 0.115 - dirv * 0.02, -side, DW, DH, M['wood'])   # hinge clear of door_post_l (0.09 swung the leaf 11 mm into it; walk_check 12 Dec)

# ---- floor and the things inside
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
for v in bmesh.ops.create_grid(bm, x_segments=4, y_segments=2, size=1.0)['verts']: v.co = Vector((v.co.x * hx, v.co.y * hy, 0.005))
for f in bm.faces:
  for l in f.loops: l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2)
K.obj('floor', bm, M['floor'], root)
uses = []
for hi, hxp in enumerate((-LEN * 0.22, LEN * 0.22)):  # two hearths on the centre line
  st = bmesh.new()
  for k in range(11):
    a = 2 * math.pi * k / 11; c = Vector((hxp + math.cos(a) * 0.45, math.sin(a) * 0.45, 0.06))
    r_ = bmesh.ops.create_icosphere(st, subdivisions=2, radius=0.1 * rnd.uniform(0.8, 1.2))
    for v in r_['verts']: v.co = c + Vector((v.co.x * 1.2, v.co.y, v.co.z * 0.7)) + Vector((noise.noise(v.co * 9) * 0.02, 0, 0))
  uvs = st.loops.layers.uv.new('UVMap')
  for f in st.faces:
    for l in f.loops: l[uvs].uv = (l.vert.co.x * 3, l.vert.co.y * 3 + l.vert.co.z * 3)
  K.obj('hearth_stones_%d' % hi, st, M['stone'], root); K.marker('use_hearth_%d' % hi, Vector((hxp, 0, 0.05)), 'hearth', {'radius': 0.45})
  K.marker('use_sit_%d' % hi, Vector((hxp, -1.1, 0)), 'sit', {'height': 0.0})
nb = max(2, int(LEN / 5))
for i in range(nb):                                  # sleeping platforms along the back wall, between the posts and wall
  x = -hx + LEN * (i + 0.5) / nb; c = Vector((x, hy - 0.55, 0))
  K.box('bed_%d' % i, c + Vector((0, 0, 0.175)), (1.9, 0.9, 0.35), 0, M['wood'])
  K.marker('use_bed_%d' % i, c + Vector((0, 0, 0.36)), 'bed', {'length': 1.9, 'width': 0.9})
for sx in (-1, 1): K.marker('use_store_%s' % ('we'[sx > 0]), Vector((sx * (hx - 0.6), -hy * 0.5, 0)), 'store', {'capacity_l': 120})

# ---- construction form (b3 building-form, 15 Dec; form.py, each part its own FORM_* flag, FORM=0 = the old build):
# soil banked at the wall foot with the eave's drip line and grass at the rim, a hewn doorway with a projecting lintel,
# a woven hurdle door and a threshold stone worn hollow, wall plates and rafter tails under the long eaves, and a
# bench, woodpile, jar and chopping block about the door gable
import form as FM
if any(FM.on(k) for k in ('FORM_GROUND', 'FORM_DOOR', 'FORM_EAVES', 'FORM_CLUTTER')):
  FMM = {'soil': FM.vc_mat(K.tint(K.mat('soil', 'brown_mud_02'), (0.95, 0.88, 0.78))), 'grass': FM.vc_mat(FM.flat_mat('grass_blades', (0.31, 0.36, 0.15), 0.75)),
         'stone': K.mat('step_stone', 'rock_face_03'), 'wood': M['wood'], 'bark': M['bark'], 'clay': K.tint(K.mat('clay_jar', 'brown_mud_02'), (1.3, 0.92, 0.66))}
  F = FM.Form(K.obj, FMM, root, SEED); XO, YO = hx + T, hy + T; KEEP = []
  if FM.on('FORM_CLUTTER'):
    c_ = Vector((XO + 0.33, gap + 0.25 + 0.75, 0)); F.bench(c_, Vector((0, 1, 0))); KEEP.append((c_, 0.9))
    c_ = Vector((hx - 1.6, -(YO + 0.3), 0)); F.woodpile(c_, Vector((1, 0, 0)), length=1.5, rows=5); KEEP.append((c_, 0.95))
    c_ = Vector((XO + 0.3, -(gap + 0.45), 0)); F.jar(c_); KEEP.append((c_, 0.35))
    c_ = Vector((XO + 1.7, -(gap + 1.2), 0)); F.block(c_); KEEP.append((c_, 0.4))
  if FM.on('FORM_DOOR'):   # the round-pole posts and lintel above were built (the seed's random stream stays the same) and go now
    for nm in ('door_post_l', 'door_post_r', 'lintel'):
      o_ = bpy.data.objects.get(nm); me_ = o_.data; bpy.data.objects.remove(o_); bpy.data.meshes.remove(me_)
    F.doorway(mid, dirv, side, DW, DH, T); F.hurdle(bpy.data.objects['door_panel'], DW - 0.05, DH - 0.05, 0.05, mat=M['bark'])
  if FM.on('FORM_EAVES'):
    NR = int((2 * XO) / 0.6); runs = []
    for sy in (-1, 1):
      for i in range(NR): runs.append((Vector((-XO + 2 * XO * (i + 0.5) / NR, sy * (hy + T / 2), 0)), Vector((0, sy, 0))))
    plates = [(FM.line(Vector((-XO - 0.25, sy * (hy + T / 2), HW + 0.03)), Vector((XO + 0.25, sy * (hy + T / 2), HW + 0.03)), 24), 0.08) for sy in (-1, 1)]
    print('FORM rafters', F.rafters(roof_o, runs, plate=plates))
  if FM.on('FORM_GROUND'):
    smp = FM.rect_samples(XO, YO, 0.12, 0.25)
    W_ = F.skirt(smp, width=(0.7, 1.0), bank=0.06, drip=OVER + 0.02, flatten=lambda p: math.exp(-(p.y / 0.6) ** 2) if p.x > hx else 0.0)
    def avoid(q):
      if XO - 0.3 < q.x < XO + 3.5 and abs(q.y) < 1.0: return True
      return any((q - c_).length < r_ for c_, r_ in KEEP)
    F.tufts(F.rim_spots(smp, W_, avoid))
root['tw'] = json.dumps({'kind': 'building', 'bedded_m': 0.03, 'era': 'I', 'type': 'longhouse', 'enterable': True, 'length_m': LEN, 'width_m': WID, 'front_az': DOOR_AZ,
                         'wall_h': round(HW, 2), 'ridge_h': round(zR, 2), 'door_width': DW, 'door_height': DH, 'interior_floor_z': 0.0,
                         'materials': ['rough_plaster_03', 'thatch_roof_angled', 'weathered_planks', 'rough_wood', 'brown_mud_dry', 'bark_brown_01', 'rock_05'],
                         'sources': 'Poly Haven CC0 scans; proportions from excavated/reconstructed Neolithic longhouses'})
for o in sc.objects: o.select_set(True)
for _o in bpy.context.selected_objects:   # (only the daub coat carries a colour layer; make it the one exported)
  if _o.type == 'MESH' and len(_o.data.color_attributes):
    _ca = _o.data.color_attributes; _ca.active_color = _ca.get('Col') or _ca[0]; _ca.render_color_index = _ca.active_color_index
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True, export_vertex_color='ACTIVE')
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import low_spec; print('LOW_SPEC', low_spec.fix(OUT))   # dry natural materials carry low sheen in the glb itself (owner 11 Dec)
print('LONGHOUSE_DONE', OUT, json.dumps({'len': LEN, 'wid': WID, 'wall_h': HW, 'ridge': zR}))

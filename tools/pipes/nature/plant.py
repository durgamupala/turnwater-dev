# Nature pipeline, plant step (Blender, CPU): a real scanned plant (Poly Haven CC0), already brought to game budget by
# scatter/cards.py (trees: bark + billboard cloud) or scatter/prep.py (herbs, flowers), becomes a USABLE living plant:
#   * fruit (fruiting plants): a real scanned fruit, decimated, hung on the crown's outer leaves where fruit really hangs
#     (outer shell, lower 2/3 of the crown, never inside the wood), each one its own pickable node (tw content)
#   * uses as use points (pick at each reachable fruit, fell / climb at the trunk, gather on the ground under the crown)
#   * yields: what using it gives (logs with mass from the trunk's measured section and wood density, twigs, leaves,
#     fibre), each usable in its own way (qa/use_gate.py checks)
#   * growth stages (age days -> scale of the same mesh) and seasons, read by the game's World Clock
#   * wind: per-vertex custom attribute _SWAY (x = height share, y = flex: distance from the trunk axis, z = phase per
#     card/leaf cluster) so the game's vertex shader bends crowns and herbs without bones
#   * physics: trunk capsule collider + mass; herbs are walk-through (soft)
#   * use check (geometry): stands upright on its base, fruit attached (within 6 cm of foliage), some fruit reachable
#     from the ground (<= 2.1 m) or by climbing, wind attribute on every LOD, budget
#     The checks themselves are numpy-only in nature/plant_checks.py (planted-fault tests: plant_checks_test.py and
#     plant_faults_test.sh, 12 Dec); this script gathers the arrays from the built LODs and calls them.
#   blender -b -P plant.py -- SPECIES.json ID BASE.glb PHDIR OUT_DIR
#   -> OUT_DIR/ID_bl.glb (LOD0/LOD1 + fruit), OUT_DIR/fit.json {"fit": {"verdict", "issues", ...}}
import bpy, bmesh, sys, os, json, math, random
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import plant_checks as pc
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, BASE, PH, OUT = A[:5]
cfg = json.load(open(SPEC)); S = next(p for p in cfg['plants'] if p['id'] == ID)
os.makedirs(OUT, exist_ok=True); rng = random.Random(1207)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=BASE)
for o in list(sc.objects):   # keep variant 0 only (Poly Haven sets ship several clumps side by side)
  if o.type != 'MESH' or '_v0_' not in o.name: bpy.data.objects.remove(o, do_unlink=True)
L = {}
for o in sc.objects:
  o.matrix_world = o.matrix_world.copy(); L[o.name.rsplit('_', 1)[1]] = o
for o in sc.objects:
  o.parent = None
  bpy.context.view_layer.objects.active = o; o.select_set(True)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
L0 = L['LOD0']; L1 = L.get('LOD1')
def verts(o):
  v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
V0 = verts(L0); mn, mx = V0.min(0), V0.max(0)
# real height: scans are real size already; a spec height only rescales when it is far off (another plant of the species)
H = float(mx[2] - mn[2]); k = S['scale_to_m'] / H if S.get('scale_to_m') else 1.0   # scans are real size: rescale only on purpose
shift = Vector((-(mn[0] + mx[0]) / 2, -(mn[1] + mx[1]) / 2, -mn[2]))
for o in (L0, L1):
  if o: o.data.transform(Matrix.Translation(shift)); o.data.transform(Matrix.Scale(k, 4)); o.data.update()
V0 = verts(L0); mn, mx = V0.min(0), V0.max(0); H = float(mx[2])
issues = []; notes = {}
DEAD = S['kind'] == 'deadwood'   # fallen log, dry branches: no leaves, no wind; a loose solid that rots over the stages
WOOD_VOX = None
if DEAD:
  # solid occupancy on a 1 cm grid (scan shells are open: fill the inside slice by slice), for mass and centre of mass
  try: import scipy.ndimage as ndi
  except ImportError:   # 13 Dec p64 nature7: the pod's Blender python has no scipy (fallen_log/dry_branches built nothing)
    class ndi:
      @staticmethod
      def _shift_or(g, inv=False):
        o = g.copy() if not inv else g.copy()
        for ax in range(g.ndim):
          for d in (1, -1):
            r = np.roll(g, d, axis=ax); sl = [slice(None)] * g.ndim; sl[ax] = 0 if d == 1 else -1; r[tuple(sl)] = inv
            o = (o & r) if inv else (o | r)
        return o
      @staticmethod
      def binary_closing(g, iterations=1):
        p = np.pad(g, 1); d = ndi._shift_or(p); e = ndi._shift_or(d, inv=True); return e[tuple([slice(1, -1)] * g.ndim)]
      @staticmethod
      def binary_fill_holes(g):
        p = np.pad(g, 1); out = np.zeros_like(p); out[tuple([0] * p.ndim)] = True; free = ~p
        while True:   # flood the background from the border; whatever it can't reach is inside
          n = ndi._shift_or(out) & free
          if (n == out).all(): break
          out = n
        return (~out)[tuple([slice(1, -1)] * g.ndim)]
  def vox(V, step=0.01):
    lo = V.min(0) - 2 * step; idx = np.floor((V - lo) / step).astype(int); g = np.zeros(idx.max(0) + 3, bool)
    bm_ = bmesh.new(); bm_.from_mesh(L0.data); bmesh.ops.triangulate(bm_, faces=bm_.faces[:])
    for f in bm_.faces:   # sample each triangle densely enough to leave no gaps in the shell
      a, b, c = [np.array(v.co[:]) for v in f.verts]; n = int(max(np.linalg.norm(b - a), np.linalg.norm(c - a), np.linalg.norm(c - b)) / (0.5 * step)) + 1
      u, w = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, n + 1)); m = (u + w) <= 1
      P = a + np.outer(u[m], b - a) + np.outer(w[m], c - a); k = np.floor((P - lo) / step).astype(int); g[k[:, 0], k[:, 1], k[:, 2]] = True
    bm_.free(); g = ndi.binary_closing(g, iterations=1)
    f3 = ndi.binary_fill_holes(g); ax = int(np.argmax(g.shape))   # 3D fill, then slices across the long axis (open log ends)
    f2 = np.stack([ndi.binary_fill_holes(np.take(g, i, axis=ax)) for i in range(g.shape[ax])], axis=ax)
    g = f3 | f2
    return g, lo, step
  def _in_hull(F, q):   # monotone-chain hull + same-side test (no scipy on the pod)
    P = sorted(set(map(tuple, np.round(F, 4))))
    if len(P) < 3: return False
    cr = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in P:
      while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
      lo.append(p)
    for p in reversed(P):
      while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
      up.append(p)
    Hh = lo[:-1] + up[:-1]; return len(Hh) >= 3 and all(cr(Hh[i], Hh[(i + 1) % len(Hh)], q) >= 0 for i in range(len(Hh)))
  g_, lo_, st_ = vox(V0); WOOD_VOX = float(g_.sum()) * st_ ** 3
  C_ = (np.argwhere(g_) + 0.5) * st_ + lo_
  # lay it the way it rests: turn about its long axis (and tilt a little) to the pose with the lowest centre of mass
  # whose ground footprint holds that centre (a scan is often captured on a stand or propped, 12 Dec dry branches)
  ext_ = V0.max(0) - V0.min(0); la = 'X' if ext_[0] >= ext_[1] else 'Y'; oa = 'Y' if la == 'X' else 'X'
  best = None
  for a1 in range(0, 360, 10):
    for a2 in (-12, -6, 0, 6, 12):
      R = (Matrix.Rotation(math.radians(a1), 3, la) @ Matrix.Rotation(math.radians(a2), 3, oa)); Rn = np.array(R)
      Vr = V0 @ Rn.T; Cr = C_ @ Rn.T; z0 = Vr[:, 2].min(); com = Cr.mean(0)
      F = Vr[Vr[:, 2] < z0 + 0.012][:, :2]
      if len(F) < 3: continue
      inside = _in_hull(F, com[:2])
      sc_ = (0 if inside else 1, com[2] - z0)
      if best is None or sc_ < best[0]: best = (sc_, a1, a2, R)
  notes['rest_pose'] = {'turn_deg': best[1], 'tilt_deg': best[2], 'com_inside': best[0][0] == 0, 'com_h_m': round(best[0][1], 3)}
  for o in (L0, L1):
    if o: o.data.transform(best[3].to_4x4()); o.data.update()
  V0 = verts(L0); sh = Vector((-(V0[:, 0].min() + V0[:, 0].max()) / 2, -(V0[:, 1].min() + V0[:, 1].max()) / 2, -V0[:, 2].min()))
  for o in (L0, L1):
    if o: o.data.transform(Matrix.Translation(sh)); o.data.update()
  V0 = verts(L0); mn, mx = V0.min(0), V0.max(0); H = float(mx[2])
  notes['wood_volume_m3'] = round(WOOD_VOX, 4)
def is_leaf(m):
  # cut-out cards (alpha wired), or modelled solid leaves named so (quiver tree rosettes, 12 Dec): foliage either way
  b = m and m.use_nodes and m.node_tree.nodes.get('Principled BSDF')
  if m and m.get('tw_solid'): return False   # bark sharing the leaf atlas (phfetch PH_SHARED_ATLAS)
  return bool(b and b.inputs['Alpha'].is_linked) or bool(m and any(w in m.name.lower() for w in ('leaf', 'leaves', 'needle')))
def leaf_faces(o):
  li = {i for i, m in enumerate(o.data.materials) if is_leaf(m)}
  # a modelled herb/flower (gazania: solid leaves and petals, one material, no cut-out) is all foliage
  if not li and S.get('kind') in ('herb', 'flower', 'fern', 'shrub'): li = set(range(len(o.data.materials)))
  return [p for p in o.data.polygons if p.material_index in li], li
lf0, li0 = leaf_faces(L0)
# leaf colour to the living species (species leaf_srgb): a scan photographed pale / yellow-green (celandine_01: real
# leaves are dark glossy green) moves its green texels to the real hue and lightness; flowers and bark keep theirs
if S.get('leaf_srgb'):
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coat as _coat; _seen = set()
  for i in li0:
    m = L0.data.materials[i]; im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.outputs['Color'].links), None)
    if im is None or im.name in _seen: continue
    _seen.add(im.name); W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4); rgb = px[..., :3]
    green = ((px[..., 3] > 0.5) & (rgb[..., 1] > 1.05 * rgb[..., 2]) & (rgb[..., 1] > 0.85 * rgb[..., 0]) & (rgb[..., 0] < 1.05 * rgb[..., 1] - 0.02)).astype(np.float32)
    if S.get('leaf_mask') == 'all': green = ((px[..., 3] > 0.5) & (rgb[..., 1] > 1.02 * rgb[..., 2])).astype(np.float32)   # whole scan sun-yellowed (crystalline_iceplant, 14 Dec): green AND yellow texels, else blotches
    new, _h, st = _coat.recolour_mask(rgb, green, S['leaf_srgb'], grain_c=0.0, l_keep=float(S.get('leaf_l_keep', 0.8)))
    px[..., :3] = new; im.pixels[:] = px.ravel(); im.pack()
    notes.setdefault('leaf_tint', {})[im.name] = st
# petal colour (species petal_srgb): ursinia's orange scan petals render washed-out peach under a high desert sun (filmic
# highlight roll-off, 14 Dec); a darker, more saturated petal albedo keeps them orange; only saturated warm texels are touched
if S.get('petal_srgb'):
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coat as _coat; _seen = set()
  for i in li0:
    m = L0.data.materials[i]; im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.outputs['Color'].links), None)
    if im is None or im.name in _seen: continue
    _seen.add(im.name); W_, H_ = im.size; px = np.array(im.pixels[:], np.float32).reshape(H_, W_, 4); rgb = px[..., :3]
    warm = ((px[..., 3] > 0.5) & (rgb[..., 0] > 1.3 * rgb[..., 1]) & (rgb[..., 0] - rgb[..., 2] > 0.3)).astype(np.float32)
    if warm.mean() < 0.002: continue
    new, _h, st = _coat.recolour_mask(rgb, warm, S['petal_srgb'], grain_c=0.0, l_keep=float(S.get('petal_l_keep', 0.7)))
    px[..., :3] = new; im.pixels[:] = px.ravel(); im.pack()
    notes.setdefault('petal_tint', {})[im.name] = st
# cut-out gate: a leaf material whose image alpha is (nearly) all opaque renders every card as a full rectangle
# (Poly Haven glTF downloads drop the alpha map, 11 Dec; phfetch.py merges it back)
for i in li0:
  m = L0.data.materials[i]; im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.outputs['Alpha'].links), None)
  if im is None: continue
  px = np.array(im.pixels[:], np.float32)[3::4]
  issues += pc.cutout(px, m.name)
  notes.setdefault('leaf_opaque_share', {})[m.name] = round(float((px > 0.95).mean()), 3) if len(px) else None
# texel aspect of the foliage (unsquashed card pictures)
_me = L0.data; _me.calc_loop_triangles(); _uv = _me.uv_layers.active
if _uv is not None:
  for i in li0:
    m = _me.materials[i]; im = next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.outputs['Color'].links), None) if m and m.use_nodes else None
    if im is None: continue
    tr = [t for t in _me.loop_triangles if t.material_index == i]
    if not tr: continue
    wt = [[_me.vertices[v].co[:] for v in t.vertices] for t in tr]; ut = [[_uv.data[l].uv[:] for l in t.loops] for t in tr]
    issues += pc.texel_aspect(wt, ut, im.size, m.name, limit=float(S.get('src', {}).get('texel_aspect_scan', 1.6)))  # scan-authored UVs (measured on the raw Poly Haven model) may set a higher limit
issues += pc.foliage(len(lf0), S.get('kind'))
if os.path.exists(BASE + '.gate.json'):   # scatter/cards.py gates: trunk girth kept through reduction, leaf card albedo
  _cg = json.load(open(BASE + '.gate.json')); notes['cards_gate'] = _cg
  if _cg['trunk'].get('verdict') == 'FAIL': issues.append('trunk lost in reduction: girth %s m (scan %s m)' % (_cg['trunk'].get('LOD0'), _cg['trunk'].get('r_src_m')))
  if _cg.get('normals_against_face'): issues.append('%d leaf-card normals face against their card (render black)' % _cg['normals_against_face'])
  if _cg.get('crown', {}).get('verdict') == 'FAIL': issues.append('card crown cover %.2fx the scanned leaves from the side (want 0.7-1.6)' % _cg['crown'].get('ratio', -1))
  if _cg['albedo'].get('verdict') == 'FAIL': issues.append('leaf card albedo %.3f outside real leaves (0.02-0.11)' % _cg['albedo'].get('luma', -1))
notes['leaf_faces_lod0'] = len(lf0); notes['height_m'] = round(H, 3); notes['scale_applied'] = round(k, 3)

# ---- trunk: section near the ground from bark (non-leaf) verts
def bark_verts(o, li):
  vs = verts(o); bark_v = set()
  for p in o.data.polygons:
    if p.material_index not in li: bark_v.update(p.vertices)
  return vs[sorted(bark_v)] if bark_v else np.zeros((0, 3), np.float32)
B0 = bark_verts(L0, li0); LC0 = np.array([p.center[:] for p in lf0], np.float64).reshape(-1, 3)
T = pc.trunk_of(B0, H) if S['kind'] == 'tree' else None

# ---- wind attribute _SWAY on every LOD: x height share, y flex (distance from trunk axis vs crown radius), z phase
cx, cy = (T['x'], T['y']) if T else (0.0, 0.0)
crownR = float(np.percentile(np.linalg.norm(V0[:, :2] - np.array([cx, cy]), axis=1), 95)) or 0.1
PARTS = {}
def sway(o):
  vs = verts(o); a = o.data.attributes.new('_SWAY', 'FLOAT_VECTOR', 'POINT')
  seen = pc.parts(vs, [tuple(p.vertices) for p in o.data.polygons]); part = int(seen.max()) + 1 if len(seen) else 0
  PARTS[o.as_pointer()] = seen
  li = {i for i, m in enumerate(o.data.materials) if is_leaf(m)}; wood = np.zeros(len(vs), bool)
  for p in o.data.polygons:
    if p.material_index not in li: wood[list(p.vertices)] = True
  a.data.foreach_set('vector', pc.sway_values(vs, H, cx, cy, crownR, S['kind'], seen, wood).ravel()); return part
notes['sway_parts'] = [] if DEAD else [sway(o) for o in (L0, L1) if o]

root = bpy.data.objects.new(ID, None); sc.collection.objects.link(root)
for nm, o in (('LOD0', L0), ('LOD1', L1)):
  if o: o.name = '%s_%s' % (ID, nm); o.parent = root
uses = []
def use(u, at, **kw): d = {'use': u, 'at': [round(float(x), 3) for x in at]}; d.update(kw); uses.append(d)
contents = [dict(c) for c in S.get('contents', [])]

# ---- fruit
F = S.get('fruit')
if F:
  fd = os.path.join(PH, F['scan']); bpy.ops.import_scene.gltf(filepath=os.path.join(fd, F['scan'] + '.gltf'))
  fm = [o for o in sc.objects if o.type == 'MESH' and o.parent is None and o not in (L0, L1)]
  for o in sc.objects: o.select_set(o in fm)
  bpy.context.view_layer.objects.active = fm[0]
  if len(fm) > 1: bpy.ops.object.join()
  fr = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  for o in list(sc.objects):
    if o.type == 'EMPTY' and o != root: bpy.data.objects.remove(o, do_unlink=True)
  fv = verts(fr); fc = (fv.min(0) + fv.max(0)) / 2; fr.data.transform(Matrix.Translation(Vector(-fc)))
  fr.data.transform(Matrix.Scale(F['diam_m'] / float((fv.max(0) - fv.min(0))[:2].max()), 4))
  dec = fr.modifiers.new('d', 'DECIMATE'); dec.ratio = min(1.0, F['tris'] / max(1, len(fr.data.polygons)))
  bpy.ops.object.modifier_apply(modifier='d')
  # where fruit hangs: outer shell of the crown, lower two thirds of the crown, under a leaf (fruit hang below foliage)
  C = np.array([p.center[:] for p in lf0]) if lf0 else V0
  ctr = C.mean(0); cz0, cz1 = np.percentile(C[:, 2], 5), np.percentile(C[:, 2], 98)
  rad = np.linalg.norm((C - ctr) * np.array([1, 1, 0.8]), axis=1)
  ok = (rad > np.percentile(rad, 55)) & (C[:, 2] < cz0 + 0.7 * (cz1 - cz0)) & (C[:, 2] > 0.9)
  cand = C[ok]; rng.shuffle(cand_l := list(range(len(cand)))); picked = []
  bvh = BVHTree.FromObject(L0, bpy.context.evaluated_depsgraph_get())
  for i in cand_l:
    p = cand[i] - np.array([0, 0, F['diam_m'] * 0.7])
    if any(np.linalg.norm(p - q) < 0.22 for q in picked): continue
    # not inside wood: nearest surface must be foliage, not bark
    loc, nrm, fi, dist = bvh.find_nearest(Vector(p))
    if fi is not None and L0.data.polygons[fi].material_index not in li0: continue
    picked.append(p)
    if len(picked) >= F['count']: break
  stalk_mat = bpy.data.materials.new('fruit_stalk'); stalk_mat.diffuse_color = (0.09, 0.06, 0.03, 1)
  for n, p in enumerate(picked):
    o = fr.copy(); o.data = fr.data if n else fr.data; sc.collection.objects.link(o)
    o.name = '%s_fruit_%02d_LOD0' % (ID, n)   # *_LOD0: shot and game keep it with the near LOD
    o.location = Vector(p); o.rotation_euler = (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(0, 6.28))
    s = rng.uniform(0.85, 1.1); o.scale = (s, s, s); o.parent = root
    o['tw'] = json.dumps({'use': 'pick', 'content': F['id'], 'kind': 'food', 'kg': F['kg'], 'reach': 'ground' if p[2] < 2.1 else 'climb'})
  bpy.data.objects.remove(fr, do_unlink=True)
  reach = [p for p in picked if p[2] < 2.1]
  notes['fruit'] = len(picked); notes['fruit_reachable_ground'] = len(reach)
  # judged on the fruit OBJECTS as built (11 Dec: a trailing comment swallowed the placement line and every fruit sat
  # at the origin while the planned positions passed), against FOLIAGE faces only (12 Dec: the old check measured to
  # any surface, so fruit stuck on the bark passed as attached) and against bark for fruit sunk in the wood
  mw = L0.matrix_world; LV = [mw @ v.co for v in L0.data.vertices]
  def sub_bvh(keep):
    ps = [tuple(p.vertices) for p in L0.data.polygons if keep(p.material_index)]
    return BVHTree.FromPolygons(LV, ps) if ps else None
  bv_leaf = sub_bvh(lambda mi: mi in li0); bv_bark = sub_bvh(lambda mi: mi not in li0)
  def dist(bv, p):
    if bv is None: return float('inf')
    r_ = bv.find_nearest(p); return float('inf') if r_[3] is None else float(r_[3])
  fobs = [o for o in sc.objects if '_fruit_' in o.name]
  FP = np.array([o.location[:] for o in fobs], np.float64).reshape(-1, 3)
  issues += pc.fruit(F, FP, [dist(bv_leaf, o.location) for o in fobs], [dist(bv_bark, o.location) for o in fobs])
  for p in (reach[:4] or picked[:2]): use('pick', p, content=F['id'])
  contents.append({'id': F['id'], 'kind': 'food', 'name': F['name'], 'uses': F['uses'], 'count': len(picked), 'kg_each': F['kg'], 'ripe_days': F.get('ripe_days')})

# ---- trunk uses, mass and collider
phys = {}
if T:
  r = T['r']; h = T['bark_top']; vol = math.pi * r * r * h * S.get('trunk_taper', 0.45)
  kg = vol * S.get('wood_density', 650); phys = {'collider': {'shape': 'capsule', 'at': [T['x'], T['y'], 0], 'r': round(r, 3), 'h': round(min(h, 0.5 * H), 3)},
          'trunk_r_m': round(r, 3), 'wood_kg': round(kg, 1), 'how': 'static rooted; falls along the cut when felled'}
  use('fell', (T['x'] + r + 0.45, T['y'], 0.0), tool='axe', strokes=int(max(6, r * 220)))
  use('climb', (T['x'] - r - 0.3, T['y'], 0.0), max_load_kg=round(min(160, kg * 0.6), 0))
  use('shake', (T['x'], T['y'] + r + 0.4, 0.0), drops=S.get('fruit', {}).get('id'))
  use('gather', (cx + crownR * 0.7, cy, 0.0), radius=round(crownR, 2))
  use('rest_under', (cx - crownR * 0.6, cy + crownR * 0.3, 0.0), shade_r=round(crownR, 2))
elif DEAD:
  # solid wood: mass from the closed scan volume (voxel fill of the bounds, hollow scans fall back to 55% of the box)
  ext = (mx - mn); vol = WOOD_VOX
  kg = vol * S.get('wood_density', 450); long_ax = int(np.argmax(ext[:2]))
  r_ = float(np.sort(ext)[:2].mean()) / 2
  phys = {'collider': {'shape': 'capsule' if ext[:2].max() > 3 * H else 'box', 'axis': 'xy'[long_ax], 'size': [round(float(e), 3) for e in ext], 'r': round(r_, 3)},
          'wood_kg': round(kg, 1), 'how': 'loose solid: rolls, can be lifted when wood_kg < 40, rots through the stages'}
  top = V0[V0[:, 2] > 0.85 * H]; tc = top.mean(0) if len(top) else np.array([0, 0, H])
  for u in S['uses']:
    if u == 'sit': use('sit', (tc[0], tc[1], H), seat_h=round(H, 2), seats=max(1, int(ext[long_ax] / 0.6)) if H > 0.2 else 0)
    elif u == 'split': use('split', (tc[0] + 0.5, tc[1], 0.0), tool='axe', strokes=int(max(2, r_ * 160)))
    elif u == 'roll' and H > 0.15: use('roll', (tc[0], tc[1] - r_ - 0.4, 0.0), push_n=round(kg * 9.81 * 0.15, 0))
    elif u in ('lift', 'carry', 'drag'): use(u, (tc[0], tc[1] + r_ + 0.35, 0.0), kg=round(kg, 1), hands=1 if kg < 6 else 2)
else:
  phys = {'collider': {'shape': 'none', 'note': 'soft, walk-through, bends under feet'}, 'kg': round(0.25 * H, 3)}
  if S['kind'] == 'shrub' and H > 1.2:   # tall woody shrubs (willow, karee): the stem clump blocks, the outer foliage gives
    phys = {'collider': {'shape': 'cylinder', 'at': [0.0, 0.0, 0.0], 'r': round(max(0.12, 0.25 * crownR), 3), 'h': round(0.5 * H, 3), 'note': 'stem clump blocks; foliage soft'}, 'kg': round(30 * H ** 2, 1)}
  for u in S['uses']:
    if u not in [x['use'] for x in uses]: use(u, (0.18, 0.0, 0.0))
for u in S['uses']:
  if u not in [x['use'] for x in uses]: use(u, (0.3, 0.0, 0.0))
yields = []
for y in S.get('yields', []):
  y = dict(y)
  if y['id'].endswith('_log') and phys.get('wood_kg'): y['kg'] = phys['wood_kg']
  yields.append(y)
# use check (nature/plant_checks.py): trunk (girth, proportions, on the ground), upright, height, crown, leaves on the
# wood, growth stages, crop stand (on the ground, height, density, rows), wind values per LOD, budget and LODs
issues += pc.trunk(T, S['kind'], H, S.get('grow'))
issues += pc.lean(V0, H, crownR, T)
issues += pc.height(H, S)
if S.get('grow') and S['kind'] == 'tree':
  issues += pc.crown(LC0, H, S['grow'])
  issues += pc.leaves_on_wood(LC0, B0, S['grow'].get('sprig_m', 0.3) + 0.1)
issues += pc.stages(S.get('stages'), S['kind'])
if S['kind'] == 'crop' and S.get('crop'):
  issues += pc.crop_stand(V0, PARTS.get(L0.as_pointer(), np.zeros(len(V0), np.int64)), S['crop'], 'LOD0', 2)
  if L1: issues += pc.crop_stand(verts(L1), PARTS.get(L1.as_pointer(), np.zeros(len(L1.data.vertices), np.int64)), S['crop'], 'LOD1', 0)
tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in sc.objects if o.type == 'MESH' and o.name.endswith(('LOD0', 'LOD1'))}
ftris = F['tris'] * notes.get('fruit', 0) if F else 0
notes['tris'] = tris; notes['fruit_tris'] = ftris
issues += pc.budget(tris, S['src']['tris'], ID + '_LOD0', ID + '_LOD1' if L1 else None)
for o in (L0, L1):
  if not o or DEAD: continue
  at = o.data.attributes.get('_SWAY'); sv = None
  if at is not None: sv = np.zeros(len(o.data.vertices) * 3, np.float32); at.data.foreach_get('vector', sv)
  issues += pc.sway(verts(o), H, sv, S['kind'], PARTS.get(o.as_pointer(), []), o.name)
tw = {'kind': S['kind'], 'type': S['type'], 'name': S['name'], 'species': ID, 'uses': uses, 'contents': contents + yields,
      'yields': [y['id'] for y in yields], 'stages': [{'stage': s, 'day': d, 'scale': sc_} for s, d, sc_ in S.get('stages', [])],
      'seasons': S.get('seasons'), 'hazard': S.get('hazard'), 'physics': phys, 'wind': None if DEAD else {'attr': '_SWAY', 'x': 'height share', 'y': 'flex', 'z': 'phase'},
      'features': ([] if DEAD else ['wind_sway']) + ['growth_stages'] + (['fruit'] if F else []), 'height_m': round(H, 3), 'source': ('Poly Haven CC0 scans: ' + S['src']['scan'] if S['src'].get('scan') else ('grown (space colonisation) with scanned bark ' + S['grow']['bark'] + ' and photographed leaf sprigs' if S.get('grow') else 'field patch of photographed stalks sown at real density')) + ((', fruit scan ' + F['scan']) if F else '')}
tw['rooted'] = not DEAD
if DEAD and S.get('bedded_m'):   # a heavy trunk lies IN the litter: lower the mesh so the ground line runs through it (12 Dec dead_stump sat on two knots)
  for o in (L0, L1):
    if o: o.data.transform(Matrix.Translation((0, 0, -float(S['bedded_m'])))); o.data.update()
if DEAD: tw['bedded_m'] = S.get('bedded_m', 0.0)   # sinks into leaf litter by this much   # anchored by roots: world_rules judges lean, not footprint balance
root['tw'] = json.dumps(tw)
for o in sc.objects: o.select_set(True)
# colour layers (13 Dec, hukg42 glb_audit 'vcol'): scans carry baked COLOR masks no material reads; a mesh with two layers
# exported a white COLOR_0 + the real one as COLOR_1 (gazania, periwinkle). Layers no material uses are dropped, the rest
# get the intended one active (qa/vcol_active.py).
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa', 'vcol_active.py')).read())
for o_ in [o for o in sc.objects if o.type == 'MESH']:
  refs = set()
  for m in o_.data.materials:
    if m and m.use_nodes:
      for n in m.node_tree.nodes:
        if n.type == 'VERTEX_COLOR': refs.add(n.layer_name or '*')
        if n.type == 'ATTRIBUTE': refs.add(n.attribute_name or '*')
  ca = o_.data.color_attributes; keep = None
  if refs: keep = next((c.name for c in ca if c.name in refs), ca[0].name if len(ca) and '*' in refs else None)
  for c_ in [c for c in ca if c.name != keep]: ca.remove(c_)   # only the layer a material reads ships (one COLOR_0)
  if keep and ca.get(keep): ca.active_color = ca[keep]; ca.render_color_index = ca.active_color_index
vcol_active([o for o in sc.objects if o.type == 'MESH'])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_bl.glb'), use_selection=True, export_format='GLB', export_extras=True, export_attributes=True, export_apply=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; print('LOW_SPEC', low_spec.fix(os.path.join(OUT, ID + '_bl.glb')))
except Exception as e: issues.append('low_spec failed: %s' % e)
fit = {'verdict': 'PASS' if not issues else 'FIX', 'issues': issues, 'notes': notes}
json.dump({'fit': fit, 'function': {'how': 'plant'}, 'tw': tw}, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
print('PLANT', ID, fit['verdict'], json.dumps(notes)[:400], issues)

# Nature pipeline, crops and tall grasses (Blender, CPU): a planted patch of a grain or fibre crop from photographed
# stalk sprites (leafgen.py atlas, one whole stalk per cell, stem end at the cell bottom), the way field crops are made
# for games: each tiller is a pair of crossed cut-out cards, bent a little along its height and leaning with the wind,
# tillers grouped into plants, plants sown in rows at the crop's real density.
#   blender -b -P crop.py -- SPECIES.json ID ATLAS.png OUT.glb [seed]
#   -> OUT.glb with ID_v0_LOD0 (full patch) and ID_v0_LOD1 (every third tiller, single cards); leaf material alpha-linked
# Real numbers per crop in species.json 'crop': height, tillers per plant, plants per m2, row spacing, patch size.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, ATLAS, OUT = A[:4]; SEED = int(A[4]) if len(A) > 4 else 3
S = next(p for p in json.load(open(SPEC))['plants'] if p['id'] == ID); C = S['crop']; rng = np.random.default_rng(SEED)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# PATCH=m: a larger patch for photographs only (a field reads as a field, a 1.6 m tile reads as a block); its edge is
# thinned out over FEATHER m the way a field margin is
W_, L_ = [float(os.environ['PATCH'])] * 2 if os.environ.get('PATCH') else C.get('patch_m', [1.6, 1.6]); FEATHER = float(os.environ.get('FEATHER', '0')); rows = np.arange(-L_ / 2 + C['row_m'] / 2, L_ / 2, C['row_m'])
per_row = max(1, int(round(C['plants_m2'] * C['row_m'] * W_))); cells = C.get('atlas_cells', 2)
# 13 Dec (p62 emmer/flax smeared): the whole square cell used to map onto a card card_aspect (0.22) as wide as it is
# high, so every stalk picture was squeezed ~4.5x sideways into vertical streaks. Each card now takes only its cell's
# sprig columns (alpha extent) and is as wide as that picture really is.
_im = bpy.data.images.load(ATLAS); _iw, _ih = _im.size; _px = np.array(_im.pixels[:], np.float32).reshape(_ih, _iw, 4)[..., 3]; UR = {}
for _c in range(cells * cells):
  _cu, _cv = _c % cells, _c // cells; _a = _px[_cv * _ih // cells:(_cv + 1) * _ih // cells, _cu * _iw // cells:(_cu + 1) * _iw // cells]
  _cols = np.where((_a > 0.1).sum(0) > 2)[0]; _n = _a.shape[1]
  UR[_c] = ((_cols.min() - 2) / _n, (_cols.max() + 3) / _n) if len(_cols) else (0.0, 1.0)
UR = {k: (max(0.0, u0), min(1.0, u1)) for k, (u0, u1) in UR.items()}
# stem texels: the sprig's own stem at the cell bottom (a thin straw under a cropped sprig picture)
SR = {}
for _c in range(cells * cells):
  _cu, _cv = _c % cells, _c // cells; _a = _px[_cv * _ih // cells:(_cv + 1) * _ih // cells, _cu * _iw // cells:(_cu + 1) * _iw // cells]
  _rows = np.where((_a > 0.5).sum(1) > 0)[0]; _n = _a.shape[1]
  if len(_rows):
    _r0 = _rows.min(); _band = _a[_r0 + 2:_r0 + 30]; _cols = np.where((_band > 0.5).sum(0) > 10)[0]
    _uc = (np.median(_cols) if len(_cols) else _n / 2) / _n; SR[_c] = (_uc - 0.6 / _n, _uc + 0.6 / _n, (_r0 + 4) / _n, (_r0 + 26) / _n)
  else: SR[_c] = (0.49, 0.51, 0.01, 0.03)
def card(bm, uvl, base, h, w, yaw, lean, bend, cell, uvr=None):
  # one cut-out card, 3 segments high, bending more toward the tip (stalks are stiff at the foot)
  cu, cv = (cell % cells) / cells, (cell // cells) / cells; side = Vector((math.cos(yaw), math.sin(yaw), 0)); lv = Vector((-math.sin(yaw), math.cos(yaw), 0))
  prev = None; first = None
  for k in range(4):
    t = k / 3; off = lv * (lean * t + bend * t * t) * h
    c = base + Vector((0, 0, h * t)) + off; vs = (bm.verts.new(c - side * w / 2), bm.verts.new(c + side * w / 2))
    if prev:
      f = bm.faces.new((prev[0], prev[1], vs[1], vs[0]))
      for lo, (uu, vv) in zip(f.loops, ((0, (k - 1) / 3), (1, (k - 1) / 3), (1, t), (0, t))): lo[uvl].uv = (cu + (UR[cell][0] + uu * (UR[cell][1] - UR[cell][0])) / cells, cv + vv / cells) if uvr is None else (cu + (uvr[0] + uu * (uvr[1] - uvr[0])) / cells, cv + (uvr[2] + vv * (uvr[3] - uvr[2])) / cells)
    if first is None: first = vs
    prev = vs
  return first, prev
def join(bm, uvl, a, b, cell):   # 2 cm neck: straw and sprig become ONE connected stalk (plant_checks counts parts); a real
  # face from the straw's stem texels to the sprig's bottom row (a zero-height band was a degenerate UV strip: glb_audit uvstretch)
  f = bm.faces.new((a[0], a[1], b[1], b[0])); cu, cv = cell % cells, cell // cells
  for lo, (u_, v_) in zip(f.loops, ((SR[cell][0], SR[cell][3]), (SR[cell][1], SR[cell][3]), (UR[cell][1], 0.0), (UR[cell][0], 0.0))): lo[uvl].uv = ((cu + u_) / cells, (cv + v_) / cells)
def patch(thin):
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); n = 0; wind = rng.normal(0, 0.03)
  for y in rows:
    for x in np.linspace(-W_ / 2, W_ / 2, per_row) + rng.normal(0, C['row_m'] * 0.12, per_row):
      p = Vector((float(x), float(y + rng.normal(0, C['row_m'] * 0.1)), 0))
      if FEATHER and rng.random() > min(1.0, min(W_ / 2 - abs(p.x), L_ / 2 - abs(p.y)) / FEATHER): continue
      for t_ in range(int(rng.integers(C['tillers'][0], C['tillers'][1] + 1))):
        n += 1
        if thin and n % 3: continue
        h = float(C['height_m'] * rng.uniform(0.85, 1.08)); yaw = float(rng.uniform(0, math.pi)); cell = int(rng.integers(cells * cells)); w = float(h * (UR[cell][1] - UR[cell][0]))
        lean = float(wind + rng.normal(0, 0.05)); bend = float(rng.normal(0.04, 0.03)); b0 = p + Vector((float(rng.normal(0, 0.015)), float(rng.normal(0, 0.015)), 0))
        SP = C.get('sprig_m')   # 13 Dec: the grain sprig photos show only the top ~40 cm (ear + flag leaves); stretched to the whole
        if SP:                  # 1.1 m stalk they made giant ears and 40 cm leaves (field read as bristles). Straw below, sprig on top.
          hs = min(h * 0.8, float(SP) * rng.uniform(0.9, 1.1)); hb = h - hs; w = float(hs * (UR[cell][1] - UR[cell][0])); lv_ = Vector((-math.sin(yaw), math.cos(yaw), 0))
          top = b0 + Vector((0, 0, hb)) + lv_ * lean * 0.6 * hb
          for yy in ((yaw,) if thin else (yaw, yaw + math.pi / 2)):
            _, st_top = card(bm, uvl, b0, hb - 0.02, float(C.get('straw_m', 0.006)), yy, lean * 0.6, 0.0, cell, SR[cell])
            sp_bot, _ = card(bm, uvl, top, hs, w, yy, lean, bend, cell); join(bm, uvl, st_top, sp_bot, cell)
          continue
        card(bm, uvl, b0, h, w, yaw, lean, bend, cell)
        if not thin: card(bm, uvl, b0, h, w, yaw + math.pi / 2, lean, bend, cell)
  o = bpy.data.objects.new(ID + ('_v0_LOD1' if thin else '_v0_LOD0'), bpy.data.meshes.new('crop')); bm.to_mesh(o.data); bm.free(); sc.collection.objects.link(o); return o, n
m = bpy.data.materials.new(ID + '_stalks'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
t = nt.nodes.new('ShaderNodeTexImage'); t.image = _im; nt.links.new(t.outputs['Color'], b.inputs['Base Color']); nt.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
b.inputs['Roughness'].default_value = 0.7
l0, n0 = patch(False); l1, _ = patch(True)
for o in (l0, l1): o.data.materials.append(m)
for o in sc.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB')
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
print('CROP', json.dumps({'id': ID, 'tillers': n0, 'plants': len(rows) * per_row, 'rows': len(rows), 'lod_tris': [tris(l0), tris(l1)], 'patch_m': [W_, L_]}))

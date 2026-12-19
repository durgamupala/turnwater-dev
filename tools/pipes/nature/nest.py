# Bird's nest from stiff twigs and dry grass, laid the way birds build: an outer shell of twigs bent round the cup,
# stray ends poking out, a dense inner lining of fine dry grass, a soft cup hollow. Real scan textures only
# (bark_brown_01 on twigs, thatch_roof_angled straw on grass). Game use: tinder (ch2 fire), carry, look inside.
#   blender -b -P nest.py -- OUT.glb [seed]
import bpy, bmesh, math, os, sys, json, random
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/nest.glb'; SEED = int(A[1]) if len(A) > 1 else 7
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '..', '..', '..', 'public', 'tex', 'pbr')
rng = np.random.default_rng(SEED); random.seed(SEED)
LOD = int(os.environ.get('NLOD', '-1'))   # -1 hero (shots); 0/1/2 runtime LODs (~30k / 10k / 3k faces): fewer, plainer strands, thicker to keep the volume
LODC = {-1: (420, 1100, 1.0), 0: (360, 700, 1.1), 1: (200, 300, 1.35), 2: (90, 100, 1.8)}[LOD]
RO, H, RI, D = 0.085, 0.07, 0.048, 0.042   # outer radius, height, cup radius, cup depth (songbird nest, ~17 cm across)


def ro(h): return RO * (0.55 + 0.45 * math.sqrt(max(0.0, min(1.0, h / H))))   # rounded underside
def cup_floor(r): return H - D * math.sqrt(max(0.0, 1 - (r / RI) ** 2)) if r < RI else H   # inner bowl surface height


def strand(kind):
  """one twig/grass blade: a bent chord laid tangentially in the wall, centreline points"""
  for _ in range(50):
    th = rng.uniform(0, 2 * math.pi)
    if kind == 'grass' and rng.random() < 0.35: kind_ = 'wallgrass'
    else: kind_ = kind
    if kind_ == 'grass':   # lining: hugs the cup surface
      r = rng.uniform(0.55, 1.02) * RI; h = cup_floor(min(r, RI * 0.999)) - rng.uniform(0.001, 0.006)
      if r >= RI: h = H - rng.uniform(0, 0.01)
    else:
      h = rng.uniform(0.004, H); lo_ = RI * 0.98 if h > H - D * 0.9 else 0.0; r = rng.uniform(max(lo_, 0.02), ro(h))
      if r < RI and h > cup_floor(r) - 0.004: continue
    break
  L = rng.uniform(0.07, 0.15) if kind == 'twig' else rng.uniform(0.06, 0.14)
  n = 9 if LOD < 0 else 5; bend = rng.uniform(0.5, 1.0) / max(r, 0.02)   # follows the ring, but stiffer than it
  if kind == 'twig' and rng.random() < 0.06: bend *= 0.3; L *= 0.8   # stray straight twigs poke out
  kinks = set(rng.choice(range(1, 8), 3, replace=False).tolist()) if LOD < 0 else {1, 2, 3}
  P = []; dirn = 1 if rng.random() < 0.5 else -1; tilt = rng.normal(0, 0.12)
  x, y = r * math.cos(th), r * math.sin(th); a = th + dirn * math.pi / 2; z = h
  for i in range(n):
    P.append((x, y, z)); s = L / (n - 1)
    if kind == 'twig':   # stiff: straight runs with kinks at a few nodes (sum of bend kept)
      a += (dirn * bend * s * (n - 1) / 3 + rng.normal(0, 0.25)) if i in kinks else rng.normal(0, 0.02)
    else: a += dirn * bend * s + rng.normal(0, 0.12)
    x += s * math.cos(a); y += s * math.sin(a); z += s * tilt + rng.normal(0, 0.002)
    z = max(0.002, min(H + 0.008, z))
    if kind_ == 'grass':   # keep lining on the bowl
      rr_ = math.hypot(x, y)
      if rr_ < RI: z = min(z, cup_floor(rr_) - 0.001)
  return P


def build(kind, count, r0, r1, mat):
  cu = bpy.data.curves.new(kind, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = (1 if kind == 'twig' else 0) if LOD < 0 else 0
  cu.use_fill_caps = LOD < 0; cu.resolution_u = 3 if LOD < 0 else 1
  for k in range(count):
    P = strand(kind); sp = cu.splines.new('NURBS'); sp.points.add(len(P) - 1); sp.use_endpoint_u = True; sp.order_u = 3
    rad = float(np.clip(rng.lognormal(math.log(math.sqrt(r0 * r1)), 0.35), r0 * 0.6, r1 * 1.6))
    for i, p in enumerate(P): sp.points[i].co = (*p, 1); sp.points[i].radius = rad * (1 - 0.55 * i / (len(P) - 1))
  ob = bpy.data.objects.new(kind, cu); bpy.context.scene.collection.objects.link(ob)
  bpy.context.view_layer.objects.active = ob; ob.select_set(True)
  with bpy.context.temp_override(active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]): bpy.ops.object.convert(target='MESH')
  ob = bpy.context.view_layer.objects.active; ob.data.materials.append(mat)
  # UV: u around (from local angle), v along length, per-island random offset so no two strands share a texture patch
  bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.new('UVMap'); bm.faces.ensure_lookup_table()
  isl = {}
  for f in bm.faces:
    for lp in f.loops:
      v = lp.vert.co; key = None
      lp[uvl].uv = (0, 0)
  linked = []; seen = set()
  for f in bm.faces:
    if f.index in seen: continue
    st = [f]; comp = []
    while st:
      g = st.pop()
      if g.index in seen: continue
      seen.add(g.index); comp.append(g)
      for e in g.edges:
        for h_ in e.link_faces:
          if h_.index not in seen: st.append(h_)
    linked.append(comp)
  for comp in linked:
    vs = {v for f in comp for v in f.verts}; C = np.array([tuple(v.co) for v in vs]); c0 = C.mean(0)
    ax = np.linalg.svd(C - c0)[2][0]; off = rng.uniform(0, 1, 2); scale = 1.0 / 0.25   # texture tile = 25 cm of bark
    for f in comp:
      for lp in f.loops:
        p = np.array(tuple(lp.vert.co)) - c0; t = p @ ax; rad_ = p - t * ax
        ang = math.atan2(rad_ @ np.cross(ax, [0, 0, 1.0]), rad_[2]) / (2 * math.pi)
        lp[uvl].uv = (off[0] + ang * 0.03 * scale, off[1] + t * scale)
  bm.to_mesh(ob.data); bm.free()
  for p in ob.data.polygons: p.use_smooth = True
  return ob


def mat(name, tex, tint, rough=0.85, desat=0.0):   # scan texture with the tint baked into its texels (glTF has no multiply node)
  m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
  src = bpy.data.images.load(os.path.join(TEX, tex + '_d.webp')); W, Hh = src.size
  px = np.zeros(W * Hh * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(-1, 4); g_ = px[:, :3].mean(1, keepdims=True); px[:, :3] = px[:, :3] * (1 - desat) + g_ * desat; px[:, :3] = np.clip(px[:, :3] * np.array(tint, np.float32), 0, 1)
  im = bpy.data.images.new(name + '_d', W, Hh); im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
  t = n.new('ShaderNodeTexImage'); t.image = im; L.new(t.outputs[0], b.inputs['Base Color'])
  b.inputs['Roughness'].default_value = rough
  return m


bpy.ops.wm.read_factory_settings(use_empty=True)
twig = mat('nest_twig', 'bark_brown_01', (0.55, 0.5, 0.45), 0.95, desat=0.5); grass = mat('nest_grass', 'thatch_roof_angled', (0.95, 0.85, 0.7), 0.9)
k_ = LODC[2]; obs = [build('twig', LODC[0], 0.0008 * k_, 0.0022 * k_, twig), build('grass', LODC[1], 0.00035 * k_, 0.0006 * k_, grass)]
with bpy.context.temp_override(active_object=obs[0], selected_objects=obs, selected_editable_objects=obs): bpy.ops.object.join()
o = bpy.context.view_layer.objects.active if bpy.context.view_layer.objects.active in obs else obs[0]; o.name = 'bird_nest'
tw = {'kind': 'nest', 'species': 'songbird_nest', 'size_m': [2 * RO, 2 * RO, H], 'mass_kg': 0.035, 'dryness': 'dry', 'moisture_pct': 9,
      'uses': ['tinder', 'carry', 'look_inside'], 'burns': {'ignites_from': 'spark', 'burn_s': 25}, 'made_of': ['twig', 'dry_grass']}
o['tw'] = json.dumps(tw)
nf = len(o.data.polygons); print('NEST faces', nf, 'dims', tuple(round(x, 3) for x in o.dimensions))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, use_selection=False)
print('NEST_DONE', OUT)

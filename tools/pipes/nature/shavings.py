# Wood shavings: thin plane/knife curls (0.3-0.6 mm ribbon, 1-3 cm wide, 6-16 cm long) curled into loose spirals,
# heaped as a small pile. Real scan grain (rough_wood) lightened to fresh dry wood; edges thinner than the middle.
# Game use: tinder (ch2 fire), catches a spark, burns fast.   blender -b -P shavings.py -- OUT.glb [seed] [count]
import bpy, bmesh, math, os, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/shavings.glb'; SEED = int(A[1]) if len(A) > 1 else 3; N = int(A[2]) if len(A) > 2 else 110
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '..', '..', '..', 'public', 'tex', 'pbr')
rng = np.random.default_rng(SEED)
LOD = int(os.environ.get('NLOD', '-1'))   # -1 hero (solid 0.4 mm); 0/1/2 runtime: one double-sided sheet, fewer rows
NS, NW = {-1: (90, 5), 0: (40, 4), 1: (18, 3), 2: (8, 2)}[LOD]
TILE_M = 0.3   # grain scale: rough_wood tile shown at 30 cm so growth rings/grain read on a 2 cm ribbon


def curl(bm, uvl, M, kind=None):
  kind = kind or rng.choice(['tight', 'loose', 'flat'], p=[0.5, 0.42, 0.08])   # a real pile mixes tight curls, loose rolls and flat ribbons
  if kind == 'tight': L = rng.uniform(0.06, 0.2); W = rng.uniform(0.004, 0.013); r0 = rng.uniform(0.0025, 0.006); grow = rng.uniform(0.01, 0.1)
  elif kind == 'loose': L = rng.uniform(0.1, 0.24); W = rng.uniform(0.008, 0.022); r0 = rng.uniform(0.006, 0.013); grow = rng.uniform(0.03, 0.12)
  else: L = rng.uniform(0.05, 0.12); W = rng.uniform(0.006, 0.018); r0 = rng.uniform(0.03, 0.07); grow = rng.uniform(0.0, 0.1)
  edge_a = rng.normal(0, 1, 8); edge_b = rng.normal(0, 1, 8)   # torn edges: each side wanders on its own
  twist = rng.normal(0, 0.25); pitch = rng.normal(0, 0.15) * W   # a curl drifts sideways as it winds
  ns, nw = NS, NW; off = rng.uniform(0, 1, 2); ang = 0.0; s_prev = 0.0
  rows = []
  for i in range(ns + 1):
    s = L * i / ns; r = r0 * (1 + grow * s / 0.01); ang += (s - s_prev) / r; s_prev = s
    c = np.array([r * math.cos(ang), pitch * ang / (2 * math.pi), r * math.sin(ang)])   # spiral in x-z, drift along y
    t_ = np.array([-math.sin(ang), 0, math.cos(ang)]); side = np.array([0, 1.0, 0])
    tw_ = twist * s / L; side = side * math.cos(tw_) + np.cross(t_, side) * math.sin(tw_)
    taper = min(1.0, 4 * min(s, L - s) / L + 0.35)   # torn, narrower ends
    ea = 1 + 0.035 * sum(edge_a[k] * math.sin((k + 1) * math.pi * s / L) for k in range(8)) / 2.8
    eb = 1 + 0.035 * sum(edge_b[k] * math.sin((k + 1) * math.pi * s / L + 1) for k in range(8)) / 2.8
    rows.append([M @ np.append(c + side * ((j / (nw - 1) - 0.5) * (ea if j / (nw - 1) < 0.5 else eb)) * W * taper, 1.0) for j in range(nw)])
  V = [[bm.verts.new(tuple(p[:3])) for p in row] for row in rows]
  for i in range(ns):
    for j in range(nw - 1):
      f = bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j]))
      for lp, (a, b) in zip(f.loops, ((i, j), (i, j + 1), (i + 1, j + 1), (i + 1, j))):
        lp[uvl].uv = (off[0] + (b / (nw - 1)) * W / TILE_M, off[1] + (a / ns) * L / TILE_M)   # grain runs along the shaving


def rot(ax, a):
  ax = ax / np.linalg.norm(ax); K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
  return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K


bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
for k in range(N):   # heap: more near the centre, stacked higher there
  rr = 0.075 * math.sqrt(rng.uniform()); th = rng.uniform(0, 2 * math.pi); z = 0.03 * (1 - rr / 0.09) * rng.uniform(0.2, 1.0)
  kind = rng.choice(['tight', 'loose', 'flat'], p=[0.5, 0.42, 0.08])
  if kind == 'flat': rr *= 0.55   # long flat ribbons stay on the heap (one stuck out 15 cm at the edge)
  if kind == 'flat': R = rot(np.array([0, 0, 1.0]), rng.uniform(0, 2 * math.pi)) @ rot(np.array([1.0, 0, 0]), math.pi / 2 + rng.normal(0, 0.25))   # flat ribbons lie down on the heap
  else: R = rot(rng.normal(0, 1, 3), rng.uniform(0, math.pi))
  M = np.eye(4); M[:3, :3] = R; M[:3, 3] = (rr * math.cos(th), rr * math.sin(th), z)
  n0 = len(bm.verts); curl(bm, uvl, M, kind); bm.verts.ensure_lookup_table()
  vs = bm.verts[n0:]; c = np.array([v.co[:] for v in vs])
  if np.hypot(c[:, 0], c[:, 1]).max() > 0.12: bmesh.ops.delete(bm, geom=list(vs), context='VERTS')   # a curl reaching far off the heap reads as a stray floating ribbon
me = bpy.data.meshes.new('wood_shavings'); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new('wood_shavings', me); bpy.context.scene.collection.objects.link(o)
bpy.context.view_layer.objects.active = o
if LOD < 0:
  md = o.modifiers.new('thick', 'SOLIDIFY'); md.thickness = 0.00022; md.offset = 0
  with bpy.context.temp_override(object=o): bpy.ops.object.modifier_apply(modifier='thick')
# sit the heap on the ground: drop to lowest point
co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); co[:, 2] -= co[:, 2].min(); me.vertices.foreach_set('co', co.ravel())
for p in me.polygons: p.use_smooth = True
m = bpy.data.materials.new('shaving_wood'); m.use_nodes = True; n = m.node_tree.nodes; L = m.node_tree.links; b = n['Principled BSDF']
src = bpy.data.images.load(os.path.join(TEX, 'rough_wood_d.webp')); W_, H_ = src.size
px = np.zeros(W_ * H_ * 4, np.float32); src.pixels.foreach_get(px); px = px.reshape(-1, 4)
lum = px[:, :3].mean(1, keepdims=True); px[:, :3] = np.clip(0.72 + (lum - lum.mean()) * 1.4, 0, 1) * np.array([1.0, 0.85, 0.6], np.float32)   # fresh-cut pale dry wood, keeps the grain
im = bpy.data.images.new('shaving_wood_d', W_, H_); im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
t = n.new('ShaderNodeTexImage'); t.image = im; L.new(t.outputs[0], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.8; b.inputs['Subsurface Weight'].default_value = 0.35 if LOD < 0 else 0.0; b.inputs['Subsurface Radius'].default_value = (0.004, 0.0025, 0.0012)
b.inputs['Transmission Weight'].default_value = 0.0
m.use_backface_culling = False   # runtime LODs are one sheet: both faces shown (glTF doubleSided)
me.materials.append(m)
o['tw'] = json.dumps({'kind': 'tinder', 'species': 'wood_shavings', 'mass_kg': round(N * 0.0007, 3), 'dryness': 'dry', 'moisture_pct': 8,
                      'uses': ['tinder', 'carry', 'pick_up'], 'burns': {'ignites_from': 'spark', 'burn_s': 40}, 'made_of': ['wood']})
print('SHAVINGS faces', len(me.polygons), 'dims', tuple(round(x, 3) for x in o.dimensions))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
print('SHAVINGS_DONE', OUT)

# Dry moss clump (feather moss, gathered as tinder): a loose mat of branched fronds, each a wiry stem with
# alternate side branchlets, tangled and matted; dried colour = straw/olive/tan with paler tips (vertex colour).
#   blender -b -P moss.py -- OUT.glb [seed] [fronds]
import bpy, bmesh, math, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = A[0] if A else '/tmp/moss.glb'; SEED = int(A[1]) if len(A) > 1 else 5; NF = int(A[2]) if len(A) > 2 else 1800
rng = np.random.default_rng(SEED)
LOD = int(__import__('os').environ.get('NLOD', '-1'))   # -1 hero; 0/1/2 runtime LODs: fewer fronds, fewer branchlets, thicker
if LOD >= 0: NF = (780, 380, 160)[LOD]
THK = (1.0, 1.5, 1.9, 2.4)[LOD + 1]; NBR = 8 if LOD < 0 else (5 if LOD < 2 else 3); NPT = 8 if LOD < 0 else (5 if LOD < 2 else 4)
RX, RY, HZ = 0.07, 0.055, 0.035   # clump half-size and mat thickness
PAL = np.array([[128, 124, 92], [112, 110, 80], [140, 130, 100], [98, 94, 68], [120, 108, 82]], float) / 255.0 * 1.25   # dried feather moss: grey-olive to tan, low saturation


def lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def tube(bm, col, P, r0, r1, colour, sides=3):
  P = np.asarray(P); n = len(P); rings = []
  for i in range(n):
    t = P[min(i + 1, n - 1)] - P[max(i - 1, 0)]; t /= max(np.linalg.norm(t), 1e-9)
    a = np.cross(t, [0.31, 0.53, 0.79]); a /= max(np.linalg.norm(a), 1e-9); b = np.cross(t, a)
    r = r0 + (r1 - r0) * i / (n - 1)
    rings.append([bm.verts.new(tuple(P[i] + r * (math.cos(2 * math.pi * k / sides) * a + math.sin(2 * math.pi * k / sides) * b))) for k in range(sides)])
  for i in range(n - 1):
    tipf = (i + 1) / (n - 1)
    for k in range(sides):
      f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
      c = colour * (1 + 0.15 * tipf); c = c * 0.7 + c.mean() * 0.3   # dried tips bleach paler and greyer
      for lp in f.loops: lp[col] = (*np.clip(lin(c), 0, 1), 1.0)


def path(p0, d, L, n, wob):
  P = [np.array(p0, float)]; d = np.array(d, float); d /= np.linalg.norm(d)
  for i in range(n - 1):
    d = d + rng.normal(0, wob, 3); d[2] -= 0.04; d /= np.linalg.norm(d)   # fronds sag and tangle
    P.append(P[-1] + d * L / (n - 1))
  return P


bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); col = bm.loops.layers.color.new('Col')
for k in range(NF):
  u = rng.uniform(0, 2 * math.pi); s = math.sqrt(rng.uniform()); x, y = RX * s * math.cos(u), RY * s * math.sin(u)
  zmax = HZ * math.sqrt(max(0, 1 - s * s)) * (0.75 + 0.35 * math.sin(3 * u + 1.3) * math.cos(2 * u * s + 0.4));   # lumpy, not a dome
  z = rng.uniform(0.002, zmax + 0.004)
  if LOD >= 0:   # root on the core's skin (most fronds on top) so the core is covered
    e_ = (x / (RX * 0.7)) ** 2 + (y / (RY * 0.7)) ** 2
    if e_ < 1: z = HZ * 0.62 * math.sqrt(1 - e_) + HZ * 0.1 - rng.uniform(0.0, 0.004)
  d = np.array([math.cos(u) * s * 0.9 + rng.normal(0, 0.5), math.sin(u) * s * 0.9 + rng.normal(0, 0.5), rng.uniform(-0.2, 0.35)])
  L = rng.uniform(0.018, 0.04); colour = PAL[rng.integers(len(PAL))] * rng.uniform(0.85, 1.1)
  P = path((x, y, z), d, L, NPT, 0.3); tube(bm, col, P, 0.00035 * THK, 0.0002 * THK, colour)
  for i in range(1, NBR):   # alternate branchlets, shorter toward the tip (feathery frond)
    t = np.asarray(P[min(i + 1, len(P) - 1)]) - np.asarray(P[min(i - 1, len(P) - 1)]); t /= np.linalg.norm(t)
    side = np.cross(t, [0, 0, 1.0]); side = side / max(np.linalg.norm(side), 1e-6) * (1 if i % 2 else -1)
    bl = L * 0.22 * (1 - i / 9) + 0.002
    if i >= len(P): break
    for j in (range(2 if i < 6 else 1) if LOD < 0 else range(1)):
      bd = side * 0.8 + t * 0.6 + rng.normal(0, 0.15, 3)
      Q = path(P[i] + t * j * L / 16, bd, bl, 4 if LOD < 0 else 3, 0.25); tube(bm, col, Q, 0.0002 * THK, 0.00012 * THK, colour * 1.05, sides=3)
if LOD >= 0:   # runtime LODs: a matted core under the fronds so a few hundred of them read as a dense clump, not a twiggy bush
  g_ = bmesh.ops.create_icosphere(bm, subdivisions=3 if LOD < 2 else 2, radius=1.0); cc_ = PAL.mean(0) * 1.25 * 0.55
  for v in g_['verts']:
    x_, y_, z_ = v.co; u_ = math.atan2(y_, x_); bump = 1 + 0.12 * math.sin(3 * u_ + 1.3) + 0.08 * math.sin(5 * u_ + 2 * z_)
    v.co.x, v.co.y, v.co.z = x_ * RX * 0.7 * bump, y_ * RY * 0.7 * bump, max(z_, -0.2) * HZ * 0.62 * bump + HZ * 0.1
  for f in {f for v in g_['verts'] for f in v.link_faces}:
    for lp in f.loops: lp[col] = (*np.clip(lin(cc_ * rng.uniform(0.85, 1.1)), 0, 1), 1.0)
co_ = np.array([tuple(v.co) for v in bm.verts]); dz = co_[:, 2].min()
for v in bm.verts: v.co.z -= dz
me = bpy.data.meshes.new('dry_moss'); bm.to_mesh(me); bm.free()
o = bpy.data.objects.new('dry_moss', me); bpy.context.scene.collection.objects.link(o)
for p in me.polygons: p.use_smooth = True
m = bpy.data.materials.new('dry_moss'); m.use_nodes = True; n = m.node_tree.nodes; b = n['Principled BSDF']
a = n.new('ShaderNodeVertexColor'); a.layer_name = 'Col'; m.node_tree.links.new(a.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.9; me.materials.append(m)
o['tw'] = json.dumps({'kind': 'tinder', 'species': 'feather_moss_dry', 'mass_kg': 0.02, 'dryness': 'dry', 'moisture_pct': 12,
                      'uses': ['tinder', 'carry', 'pick_up', 'bedding'], 'burns': {'ignites_from': 'spark', 'burn_s': 20}, 'made_of': ['moss']})
print('MOSS faces', len(me.polygons), 'dims', tuple(round(x, 3) for x in o.dimensions))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
print('MOSS_DONE', OUT)

# Frozen fish under river ice: a fish glb (our salmon/trout) locked in a clear river-ice sheet, with trapped air-bubble
# chains, a few internal fracture planes, patchy frost/snow on top, and the dark gravel riverbed below.
# Ice: IOR 1.31, transmission 1, faint blue; glTF KHR transmission/ior/volume. Game: ch1 discovery (break ice, take fish).
#   blender -b -P ice_fish.py -- FISH.glb OUT.glb [seed]
import bpy, bmesh, math, os, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
FISH, OUT = A[0], A[1]; SEED = int(A[2]) if len(A) > 2 else 4
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '..', '..', '..', 'public', 'tex', 'pbr')
rng = np.random.default_rng(SEED)
SX, SY, T, BED = 3.0, 2.2, 0.22, 0.32   # ice sheet size, thickness, riverbed depth below the ice underside
bpy.ops.wm.read_factory_settings(use_empty=True)


def noise2(n, scale, oct_=4):
  img = np.zeros((n, n))
  for o in range(oct_):
    k = int(scale * 2 ** o) + 2; g = rng.normal(0, 1, (k, k))
    xs = np.linspace(0, k - 1.001, n); i0 = xs.astype(int); f = xs - i0
    a = g[i0][:, i0] * (1 - f)[None, :] + g[i0][:, i0 + 1] * f[None, :]; b = g[i0 + 1][:, i0] * (1 - f)[None, :] + g[i0 + 1][:, i0 + 1] * f[None, :]
    img += (a * (1 - f)[:, None] + b * f[:, None]) / 2 ** o
  return (img - img.min()) / np.ptp(img)


def grid(name, sx, sy, n, z_fn, uv_scale=1.0):
  bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); V = []
  for j in range(n + 1):
    row = []
    for i in range(n + 1):
      x = (i / n - 0.5) * sx; y = (j / n - 0.5) * sy; row.append(bm.verts.new((x, y, z_fn(i / n, j / n))))
    V.append(row)
  for j in range(n):
    for i in range(n):
      f = bm.faces.new((V[j][i], V[j][i + 1], V[j + 1][i + 1], V[j + 1][i]))
      for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): lp[uvl].uv = (a / n * uv_scale, b / n * uv_scale)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
  return o


# ice slab: wavy top (wind-rippled freeze), flatter underside, irregular broken edge (it's a piece the player cracks out)
hn = noise2(65, 5)
top = lambda u, v: T + 0.006 * hn[int(v * 64), int(u * 64)]
ice = grid('river_ice', SX, SY, 64, top)
if ice.data.polygons[0].normal.z < 0: ice.data.flip_normals()   # grid winding faces down; solidify must grow into the ice, not above it
md = ice.modifiers.new('slab', 'SOLIDIFY'); md.thickness = T; md.offset = -1; md.use_even_offset = False
bpy.context.view_layer.objects.active = ice
with bpy.context.temp_override(object=ice): bpy.ops.object.modifier_apply(modifier='slab')
for p in ice.data.polygons: p.use_smooth = True
mi = bpy.data.materials.new('river_ice'); mi.use_nodes = True; b = mi.node_tree.nodes['Principled BSDF']
b.inputs['Base Color'].default_value = (0.82, 0.92, 1.0, 1); b.inputs['Transmission Weight'].default_value = 1.0
b.inputs['IOR'].default_value = 1.31; b.inputs['Roughness'].default_value = 0.06
ice.data.materials.append(mi)
# the fish, slightly tilted, mid-ice, belly a little up as fish freeze
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=FISH); fo = [o for o in set(bpy.data.objects) - before if o.type == 'MESH']
for o in fo: o.data.transform(o.matrix_world); o.matrix_world.identity(); o.parent = None
for o in set(bpy.data.objects) - before:
  if o.type != 'MESH': bpy.data.objects.remove(o)
P = np.array([tuple(v.co) for o in fo for v in o.data.vertices]); c = P.mean(0); ln = np.ptp(P, 0).max()
from mathutils import Matrix
ax_ = int(np.argmax(np.ptp(P, 0)))   # the fish's long axis
R = Matrix.Rotation(0.5, 4, 'Z') @ Matrix.Rotation(1.35, 4, 'XYZ'[ax_])   # dead fish lie on their side: flank up, a little rolled
Ht = 0.42 * T   # centre in the ice; fish taller than the ice sticks out below = frozen in the underside
for o in fo: o.data.transform(Matrix.Translation((0.08, -0.05, Ht)) @ R @ Matrix.Translation(-c)); o.name = 'frozen_fish'
# bubble chains (rising air frozen in place): vertical strings of small flattened spheres
mb = bpy.data.materials.new('ice_bubble'); mb.use_nodes = True; bb = mb.node_tree.nodes['Principled BSDF']
bb.inputs['Base Color'].default_value = (1, 1, 1, 1); bb.inputs['Transmission Weight'].default_value = 1.0; bb.inputs['IOR'].default_value = 1.0; bb.inputs['Roughness'].default_value = 0.0
bm = bmesh.new()
for k in range(160):
  x, y = rng.uniform(-SX * 0.42, SX * 0.42), rng.uniform(-SY * 0.42, SY * 0.42); z = rng.uniform(0.01, 0.03)
  for j in range(rng.integers(3, 12)):
    r = rng.uniform(0.0015, 0.006); g = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=r)
    for v in g['verts']: v.co.z *= 0.55; v.co += type(v.co)((x + rng.normal(0, 0.002), y + rng.normal(0, 0.002), z))
    z += rng.uniform(0.006, 0.014)
    if z > T - 0.012: break
for k in range(420):   # scattered single bubbles
  g = bmesh.ops.create_uvsphere(bm, u_segments=6, v_segments=4, radius=rng.uniform(0.001, 0.003))
  p = (rng.uniform(-SX * 0.45, SX * 0.45), rng.uniform(-SY * 0.45, SY * 0.45), rng.uniform(0.01, T - 0.01))
  for v in g['verts']: v.co += type(v.co)(p)
meb = bpy.data.meshes.new('ice_bubbles'); bm.to_mesh(meb); bm.free(); ob = bpy.data.objects.new('ice_bubbles', meb); bpy.context.scene.collection.objects.link(ob); meb.materials.append(mb)
# frost: patchy white rime on top (alpha from noise), slightly above the ice
fn = noise2(512, 6) * 0.6 + rng.uniform(0, 1, (512, 512)) * 0.4; fn = np.clip((fn - 0.6) * 4.0, 0, 0.9)   # granular rime   # light rime in patches; most of the ice stays clear so the fish shows
yy_, xx_ = np.mgrid[0:512, 0:512] / 511.0; fx_, fy_ = 0.08 / (SX * 0.9) + 0.5, -0.05 / (SY * 0.9) + 0.5
dw_ = np.hypot((xx_ - fx_) * SX * 0.9, (yy_ - fy_) * SY * 0.9); fn = fn * np.clip((dw_ - 0.35) / 0.4, 0.08, 1)   # wind-swept clear window over the fish (black ice)
im = bpy.data.images.new('frost_d', 512, 512, alpha=True); px = np.ones((512, 512, 4), np.float32); px[..., :3] = np.array([0.92, 0.95, 1.0]); px[..., 3] = fn
im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
fr = grid('ice_frost', SX * 0.9, SY * 0.9, 32, lambda u, v: T + 0.0075 + 0.006 * hn[int(v * 64), int(u * 64)])
mf = bpy.data.materials.new('ice_frost'); mf.use_nodes = True; n = mf.node_tree.nodes; bf = n['Principled BSDF']; t_ = n.new('ShaderNodeTexImage'); t_.image = im
mf.node_tree.links.new(t_.outputs['Color'], bf.inputs['Base Color']); mf.node_tree.links.new(t_.outputs['Alpha'], bf.inputs['Alpha']); bf.inputs['Roughness'].default_value = 0.85
mf.blend_method = 'BLEND' if hasattr(mf, 'blend_method') else None; fr.data.materials.append(mf)
for o in bpy.data.objects:
  o['tw'] = json.dumps({'kind': 'frozen_fish_ice', 'part': o.name, 'ice_m': T, 'ice_ior': 1.31, 'uses': ['break_ice', 'take_fish'] if o.name == 'frozen_fish' else []})
print('ICEFISH', len(fo), 'fish meshes; fish len', round(ln, 2))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
print('ICEFISH_DONE', OUT)

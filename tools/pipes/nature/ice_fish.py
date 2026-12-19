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
b.inputs['IOR'].default_value = 1.31; b.inputs['Roughness'].default_value = 0.09
# murk: river ice holds silt and is cold green-grey in depth (review 19 Dec: 'looks like glass') -> absorbing volume
# (glTF KHR_materials_volume attenuation), so the fish dims and greens with depth instead of sitting under clear glass
va = mi.node_tree.nodes.new('ShaderNodeVolumeAbsorption'); va.inputs['Color'].default_value = (0.52, 0.6, 0.52, 1); va.inputs['Density'].default_value = 9.0
mi.node_tree.links.new(va.outputs[0], mi.node_tree.nodes['Material Output'].inputs['Volume'])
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
# frost (review 19 Dec: uniform speckle read fake): real river ice has BLOTCHES of snow/hoar with soft feathered
# edges, wind streaks, bare black-ice lanes, plus white crack lines where the sheet split and refroze.
NF = 1024; yy_, xx_ = np.mgrid[0:NF, 0:NF] / (NF - 1.0)
big = noise2(NF, 1.6, 5); streak = noise2(NF, 2.5, 4)[:, ::1]; streak = np.repeat(streak[::4], 4, 0)[:NF]   # wind-stretched along x
cov = np.clip((0.6 * big + 0.4 * streak - 0.5) * 5.0, 0, 1) ** 1.5   # thick drifts in patches, bare ice between
grain = rng.uniform(0, 1, (NF, NF)); edge = cov * (1 - cov) * 4
fn = cov * 0.95 + edge * (grain - 0.5) * 0.5   # crusty, granular only where drift thins out
fx_, fy_ = 0.08 / (SX * 0.9) + 0.5, -0.05 / (SY * 0.9) + 0.5
dw_ = np.hypot((xx_ - fx_) * SX * 0.9, (yy_ - fy_) * SY * 0.9) + (noise2(NF, 3) - 0.5) * 0.25
fn = fn * np.clip((dw_ - 0.32) / 0.3, 0.0, 1)   # wind-swept clear window over the fish, ragged edge
cracks = []   # (polyline in metres) shared by the frost texture and the internal fracture planes
for k in range(7):
  p = np.array([rng.uniform(-SX * 0.4, SX * 0.4), rng.uniform(-SY * 0.4, SY * 0.4)]); h = rng.uniform(0, 2 * math.pi); pts = [p.copy()]
  for j in range(int(rng.integers(8, 20))):
    h += rng.normal(0, 0.45); p = p + 0.06 * np.array([math.cos(h), math.sin(h)]); pts.append(p.copy())
    if abs(p[0]) > SX * 0.44 or abs(p[1]) > SY * 0.44: break
  cracks.append(np.array(pts))
cimg = np.zeros((NF, NF))
for pts in cracks:   # crack lines show white on the surface (refrozen, frost catches in them)
  for a_, b_ in zip(pts[:-1], pts[1:]):
    for t in np.linspace(0, 1, 30):
      q = a_ + (b_ - a_) * t; i = int((q[0] / (SX * 0.9) + 0.5) * (NF - 1)); j = int((q[1] / (SY * 0.9) + 0.5) * (NF - 1))
      if 1 <= i < NF - 1 and 1 <= j < NF - 1: cimg[j, i - 1:i + 1] = np.maximum(cimg[j, i - 1:i + 1], rng.uniform(0.25, 0.5))
fn = np.clip(np.maximum(fn, cimg), 0, 0.97)
im = bpy.data.images.new('frost_d', NF, NF, alpha=True); px = np.ones((NF, NF, 4), np.float32); px[..., :3] = np.array([0.9, 0.93, 0.97]); px[..., 3] = fn
im.pixels.foreach_set(px.ravel()); im.file_format = 'PNG'; im.pack()
fr = grid('ice_frost', SX * 0.9, SY * 0.9, 32, lambda u, v: T + 0.0075 + 0.006 * hn[int(v * 64), int(u * 64)])
mf = bpy.data.materials.new('ice_frost'); mf.use_nodes = True; n = mf.node_tree.nodes; bf = n['Principled BSDF']; t_ = n.new('ShaderNodeTexImage'); t_.image = im
mf.node_tree.links.new(t_.outputs['Color'], bf.inputs['Base Color']); mf.node_tree.links.new(t_.outputs['Alpha'], bf.inputs['Alpha']); bf.inputs['Roughness'].default_value = 0.85
mf.blend_method = 'BLEND' if hasattr(mf, 'blend_method') else None; fr.data.materials.append(mf)
# fracture planes inside the ice under each crack line: thin, white-silvery (total internal reflection), part depth
bm = bmesh.new()
for pts in cracks:
  d0 = rng.uniform(0.02, 0.09); top_ = T - 0.004
  for a_, b_ in zip(pts[:-1], pts[1:]):
    lo_a, lo_b = d0 + rng.uniform(-0.015, 0.015), d0 + rng.uniform(-0.015, 0.015)
    vs = [bm.verts.new((a_[0], a_[1], lo_a)), bm.verts.new((b_[0], b_[1], lo_b)), bm.verts.new((b_[0], b_[1], top_)), bm.verts.new((a_[0], a_[1], top_))]
    bm.faces.new(vs)
  for k in range(int(rng.integers(2, 5))):   # side feathers: short branch cracks
    i = int(rng.integers(0, len(pts))); q = pts[i]; h = rng.uniform(0, 2 * math.pi); e_ = q + rng.uniform(0.04, 0.12) * np.array([math.cos(h), math.sin(h)])
    lo = rng.uniform(0.08, 0.16); vs = [bm.verts.new((q[0], q[1], lo)), bm.verts.new((e_[0], e_[1], lo + 0.03)), bm.verts.new((e_[0], e_[1], top_)), bm.verts.new((q[0], q[1], top_))]
    bm.faces.new(vs)
mec = bpy.data.meshes.new('ice_cracks'); bm.to_mesh(mec); bm.free(); oc = bpy.data.objects.new('ice_cracks', mec); bpy.context.scene.collection.objects.link(oc)
mc = bpy.data.materials.new('ice_crack'); mc.use_nodes = True; bc = mc.node_tree.nodes['Principled BSDF']
bc.inputs['Base Color'].default_value = (1, 1, 1, 1); bc.inputs['Roughness'].default_value = 0.18; bc.inputs['Transmission Weight'].default_value = 1.0
bc.inputs['IOR'].default_value = 1.0   # an air gap in ice: it glints silver at grazing angles and is clear face-on, never a grey panel
mc.use_backface_culling = False; mec.materials.append(mc)
# cloudy white-ice band near the top (snow-ice layer) and suspended silt specks in depth
bm = bmesh.new()
for k in range(900):
  g = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.0008, 0.002))
  pp = (rng.uniform(-SX * 0.45, SX * 0.45), rng.uniform(-SY * 0.45, SY * 0.45), rng.uniform(0.005, T * 0.6))
  for v in g['verts']: v.co += type(v.co)(pp)
mes = bpy.data.meshes.new('ice_silt'); bm.to_mesh(mes); bm.free(); os_ = bpy.data.objects.new('ice_silt', mes); bpy.context.scene.collection.objects.link(os_)
ms = bpy.data.materials.new('ice_silt'); ms.use_nodes = True; bs = ms.node_tree.nodes['Principled BSDF']; bs.inputs['Base Color'].default_value = (0.25, 0.22, 0.17, 1); bs.inputs['Roughness'].default_value = 0.9; mes.materials.append(ms)
cl = noise2(256, 3, 4); cl = np.clip((cl - 0.55) * 2.2, 0, 1) * 0.28
im2 = bpy.data.images.new('ice_cloud_d', 256, 256, alpha=True); px2 = np.ones((256, 256, 4), np.float32); px2[..., :3] = 0.86; px2[..., 3] = cl
im2.pixels.foreach_set(px2.ravel()); im2.file_format = 'PNG'; im2.pack()
cly = grid('ice_cloud', SX * 0.95, SY * 0.95, 8, lambda u, v: T - 0.03)
mcl = bpy.data.materials.new('ice_cloud'); mcl.use_nodes = True; n = mcl.node_tree.nodes; bcl = n['Principled BSDF']; t2 = n.new('ShaderNodeTexImage'); t2.image = im2
mcl.node_tree.links.new(t2.outputs['Color'], bcl.inputs['Base Color']); mcl.node_tree.links.new(t2.outputs['Alpha'], bcl.inputs['Alpha']); bcl.inputs['Roughness'].default_value = 0.6
mcl.use_backface_culling = False; mcl.blend_method = 'BLEND' if hasattr(mcl, 'blend_method') else None; cly.data.materials.append(mcl)
for o in bpy.data.objects:
  o['tw'] = json.dumps({'kind': 'frozen_fish_ice', 'part': o.name, 'ice_m': T, 'ice_ior': 1.31, 'uses': ['break_ice', 'take_fish'] if o.name == 'frozen_fish' else []})
print('ICEFISH', len(fo), 'fish meshes; fish len', round(ln, 2))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True)
import struct   # the glTF exporter drops the absorbing volume: write KHR_materials_volume onto the ice so runtime ice is murky too
d = open(OUT, 'rb').read(); nj = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + nj]); rest = d[20 + nj:]
for m_ in J['materials']:
  if m_['name'] == 'river_ice': m_.setdefault('extensions', {})['KHR_materials_volume'] = {'thicknessFactor': T, 'attenuationDistance': 0.12, 'attenuationColor': [0.52, 0.6, 0.52]}
J['extensionsUsed'] = sorted(set(J.get('extensionsUsed', [])) | {'KHR_materials_volume'})
js = json.dumps(J, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
open(OUT, 'wb').write(d[:12 - 4] + struct.pack('<I', 12 + 8 + len(js) + len(rest)) + struct.pack('<I', len(js)) + b'JSON' + js + rest)
print('ICEFISH_DONE', OUT)

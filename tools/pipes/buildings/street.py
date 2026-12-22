# Photo context for row-built house types (16 Dec): real photos of a terraced/town house always show it IN its row on a street
# (eye-checked ext_era4_terrace: 47 of 47 kept refs are rows from the pavement); our field shot showed one house alone on grass.
# This builds a PHOTO-ONLY scene glb: the house + ROW-1 copies along its party-wall axis + pavement, kerb, road, far pavement.
# Copies and street carry tw_ground=1 (prop_shot frames the subject house only and never judges them); the copies lose their
# tw extras so no gate counts them. The shipped house glb is never changed.
#   blender -b -P street.py -- IN.glb OUT.glb TEXDIR [ROW]
# env: STREET_GAP (m of front yard between facade and pavement, default 0), MIRROR=1 mirrors every other copy (paired plans)
import bpy, sys, os, json, math, urllib.request
import numpy as np
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
IN, OUT, TEX = a[0], a[1], a[2]; ROW = int(a[3]) if len(a) > 3 else 7
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
obs = list(bpy.context.scene.objects)
root = next(o for o in obs if o.parent is None and '"building"' in str(o.get('tw', '')))
tw = json.loads(root['tw']); az = float(tw.get('front_az', -math.pi / 2))
F = Vector((math.cos(az), math.sin(az), 0)); A = Vector((-F.y, F.x, 0))   # front direction, row axis
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' and not o.get('tw_ground') for c in o.bound_box]
along = [p.dot(A) for p in pts]; front = max(p.dot(F) for p in pts); zmin = 0.0
W = max(along) - min(along); c0 = (max(along) + min(along)) / 2
# the shell's party walls set the pitch: house width from the wall shell only (eaves/gutters overhang and would leave gaps)
sh = [o.matrix_world @ Vector(c) for o in obs if o.type == 'MESH' and 'walls_ext' in o.name for c in o.bound_box]
if sh: W = max(p.dot(A) for p in sh) - min(p.dot(A) for p in sh); c0 = (max(p.dot(A) for p in sh) + min(p.dot(A) for p in sh)) / 2
print('STREET row axis', tuple(round(x, 2) for x in A), 'pitch', round(W, 2), 'front', round(front, 2))
offs = [k for i in range(1, ROW) for k in ([(i + 1) // 2] if i % 2 else [-(i // 2)])]
for k in offs:
  m = {}
  for o in obs:
    c = o.copy()
    if o.data is not None: c.data = o.data   # linked: same mesh, small file
    bpy.context.scene.collection.objects.link(c); m[o] = c
    for key in list(c.keys()):
      if key != 'tw_ground': del c[key]
    c['tw_ground'] = 1
  for o, c in m.items():
    if o.parent in m: c.parent = m[o.parent]; c.matrix_parent_inverse = o.matrix_parent_inverse.copy()
  r = m[root]
  if os.environ.get('MIRROR') == '1' and k % 2:
    r.matrix_world = r.matrix_world.copy()
    r.scale = (r.scale[0] * (-1 if abs(A.x) > 0.5 else 1), r.scale[1] * (-1 if abs(A.y) > 0.5 else 1), r.scale[2])
  r.location = r.location + A * (k * W)

UA = {'User-Agent': 'turnwater-asset-pipeline/1.0'}
def api(p): return json.loads(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/' + p, headers=UA), timeout=60).read())
def scan(asset, rough_min=0.5):
  m = bpy.data.materials.new('street_' + asset); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; tile = 2.0
  try:
    f = api('files/' + asset); tile = max(0.5, float((api('info/' + asset).get('dimensions') or [2000])[0]) / 1000.0)
    for k, sock in (('Diffuse', 'Base Color'), ('Rough', 'Roughness'), ('nor_gl', 'Normal')):
      if k not in f: continue
      r_ = '1k' if '1k' in f[k] else sorted(f[k])[0]; p = os.path.join(TEX, '%s_%s_%s.jpg' % (asset, k, r_))
      if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[k][r_]['jpg']['url'], headers=UA), timeout=300).read())
      t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(p)
      if k != 'Diffuse': t.image.colorspace_settings.name = 'Non-Color'
      if k == 'nor_gl':
        nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
      elif k == 'Rough':
        mx = nt.nodes.new('ShaderNodeMath'); mx.operation = 'MAXIMUM'; mx.inputs[1].default_value = rough_min
        nt.links.new(t.outputs['Color'], mx.inputs[0]); nt.links.new(mx.outputs[0], bs.inputs['Roughness'])
      else: nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
  except Exception as e:
    print('SCAN_FAIL', asset, repr(e)[:120]); bs.inputs['Base Color'].default_value = (0.3, 0.3, 0.3, 1)
  m['tile'] = tile; return m
def slab(name, mat, f0, f1, z0, z1, L):
  # box from f0..f1 (along F, measured from house centre line), z0..z1, length L along the row; UVs in metres / tile
  me = bpy.data.meshes.new(name); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
  cs = [(f, s, z) for f in (f0, f1) for s in (-L / 2, L / 2) for z in (z0, z1)]
  V = [F * f + A * (s + c0) + Vector((0, 0, z)) for f, s, z in cs]
  Fc = [(0, 2, 6, 4), (1, 5, 7, 3), (0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6)]
  me.from_pydata([tuple(v) for v in V], [], Fc); me.materials.append(mat)
  uv = me.uv_layers.new(); t = mat['tile']
  for p in me.polygons:
    n = p.normal
    for li in p.loop_indices:
      v = me.vertices[me.loops[li].vertex_index].co
      u_, w_ = (v.dot(A), v.dot(F)) if abs(n.z) > 0.5 else ((v.dot(A), v.z) if abs(n.dot(F)) > 0.5 else (v.dot(F), v.z))
      uv.data[li].uv = (u_ / t, w_ / t)
  me.validate(); me.update(); o['tw_ground'] = 1; return o
L = ROW * W + 30; g = float(os.environ.get('STREET_GAP', '0')); f = front + g
pave = scan('concrete_pavement'); road = scan('asphalt_02'); kerb = scan('concrete_wall_007')
# heights stay >= 0: prop_shot lays its field ground at the house's ground line (SINK), anything lower is buried under it
slab('street_pavement', pave, f, f + 2.0, zmin, zmin + 0.06, L)
slab('street_kerb', kerb, f + 2.0, f + 2.15, zmin, zmin + 0.07, L)
slab('street_road', road, f + 2.15, f + 9.5, zmin, zmin + 0.012, L)
slab('street_kerb_far', kerb, f + 9.5, f + 9.65, zmin, zmin + 0.07, L)
slab('street_pavement_far', pave, f + 9.65, f + 12.0, zmin, zmin + 0.06, L)
# everything hangs off the subject's root: prop_shot turns the building root toward the camera (FRONT_TURN), and the row
# and street must turn with it (first try left the subject skewed out of its own row)
bpy.context.view_layer.update()
for o in list(bpy.context.scene.objects):
  if o.parent is None and o is not root:
    mw = o.matrix_world.copy(); o.parent = root; o.matrix_world = mw
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_extras=True, export_apply=False)
print('STREET_DONE', OUT, 'copies', len(offs), 'pitch', round(W, 2))

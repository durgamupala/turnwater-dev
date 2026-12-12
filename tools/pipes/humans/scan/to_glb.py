# Real scan OBJ (+ textures) -> glb standing on the ground at its real height, facing -Y like our people (+ yaw).
#   blender -b -P to_glb.py -- SCAN_DIR HEIGHT_M OUT.glb [YAW_DEG]
# Facing: front = the side the toes point to (same rule as people/rig.py). Low specular, roughness floor (skin, cloth).
import bpy, sys, os, glob, math
import numpy as np
from mathutils import Matrix
A = sys.argv[sys.argv.index('--') + 1:]; D, H, OUT = A[0], float(A[1]), A[2]; YAW = float(A[3]) if len(A) > 3 else 0
bpy.ops.wm.read_factory_settings(use_empty=True)
objs = sorted(glob.glob(D + '/**/*.obj', recursive=True), key=os.path.getsize)
assert objs, 'no obj in ' + D
bpy.ops.wm.obj_import(filepath=objs[-1])
ms = [o for o in bpy.data.objects if o.type == 'MESH']
for o in bpy.data.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
if len(ms) > 1: bpy.ops.object.join()
o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
V = lambda: np.array([v.co[:] for v in o.data.vertices])
v = V(); ex = v.max(0) - v.min(0); up = int(np.argmax(ex))
if up != 2: o.data.transform(Matrix.Rotation(-math.pi / 2, 4, 'X') if up == 1 else Matrix.Rotation(math.pi / 2, 4, 'Y')); v = V()
lo, hi = v.min(0), v.max(0); s = H / (hi[2] - lo[2]); c = (lo + hi) / 2
o.data.transform(Matrix.Diagonal((s, s, s, 1)) @ Matrix.Translation((-c[0], -c[1], -lo[2]))); v = V()
foot = v[v[:, 2] < 0.03 * H]; shin = v[(v[:, 2] > 0.08 * H) & (v[:, 2] < 0.2 * H)]
dx = foot[:, 0].mean() - shin[:, 0].mean(); dy = foot[:, 1].mean() - shin[:, 1].mean()
ang = math.atan2(dy, dx)   # toes direction; turn it to -Y
o.data.transform(Matrix.Rotation(-math.pi / 2 - ang + math.radians(YAW), 4, 'Z'))
# materials: OBJ importer wires the diffuse map; if not, take the biggest image in the folder
imgs = sorted([f for f in glob.glob(D + '/**/*', recursive=True) if f.lower().endswith(('.png', '.jpg', '.jpeg'))], key=os.path.getsize)
for sl in o.material_slots:
  m = sl.material
  if not m: continue
  m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
  if not b: continue
  if not b.inputs['Base Color'].is_linked and imgs:
    t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(imgs[-1]); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
  for n in list(m.node_tree.nodes):
    if n.type == 'NORMAL_MAP': m.node_tree.nodes.remove(n)
  b.inputs['Metallic'].default_value = 0; b.inputs['Roughness'].default_value = 0.6; b.inputs['Specular IOR Level'].default_value = 0.2
  for k in ('Metallic', 'Roughness'):
    for l in list(b.inputs[k].links): m.node_tree.links.remove(l)
for p in o.data.polygons: p.use_smooth = True
o.name = os.path.basename(D.rstrip('/'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92)
print('SCAN_GLB', OUT, len(o.data.vertices), 'verts', 'H=%.2f' % H, 'toe_angle=%.0f' % math.degrees(ang), 'imgs', [os.path.basename(i) for i in imgs[-2:]])

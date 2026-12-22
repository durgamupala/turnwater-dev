# The raised collar's inner face is lit only by sky and read as a cold blue-grey patch on the neck sides:
# give coat faces above CI_Z that face the neck a plain dark warm hide material
import bpy, sys, os, numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
Z = float(os.environ.get('CI_Z', '1.47')); rgb = [float(v) / 255 for v in os.environ.get('CI_RGB', '58,42,32').split(',')]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); nk = np.array(arm.matrix_world @ arm.data.bones['neck_01'].head_local)
co = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name == 'hide_coat_ama_long')
m = bpy.data.materials.new('collar_inner'); m.use_nodes = True; b = m.node_tree.nodes.get('Principled BSDF')
b.inputs['Base Color'].default_value = (rgb[0] ** 2.2, rgb[1] ** 2.2, rgb[2] ** 2.2, 1); b.inputs['Roughness'].default_value = 0.9
co.data.materials.append(m); mi = len(co.data.materials) - 1; M = co.matrix_world; R = M.to_3x3(); n = 0
for p in co.data.polygons:
  c = np.array(M @ p.center)
  if c[2] < Z: continue
  nn = np.array(R @ p.normal); d = nk[:2] - c[:2]
  if np.dot(nn[:2], d) > 0 and np.linalg.norm(d) < 0.12 and c[1] > nk[1] - float(os.environ.get('CI_FRONT', '0.0')): p.material_index = mi; n += 1
print('COLLAR_INNER faces', n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

# Put a new albedo on a glb's skin material (after skin_fill.py).  blender -b -P set_tex.py -- IN.glb ALBEDO.png OUT.glb
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
img = bpy.data.images.load(A[1])
for m in bpy.data.materials:
  if not m.node_tree: continue
  for n in m.node_tree.nodes:
    if n.type == 'TEX_IMAGE' and n.outputs['Color'].is_linked: n.image = img
bpy.ops.export_scene.gltf(filepath=A[2], export_format='GLB', export_image_format='JPEG', export_jpeg_quality=92)
print('SET_TEX', A[2])

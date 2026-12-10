# Control subject for the photo bar: a real scanned object (Poly Haven, CC0) of the same craft as the invention, made
# into the same form the shot script reads (meshes named *_LOD0, one glb), so it goes through the exact same renderer.
#   blender -b -P ctl.py -- MODEL.gltf OUT_bl.glb
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for i, o in enumerate([o for o in bpy.context.scene.objects if o.type == 'MESH']): o.name = 'ctl%d_LOD0' % i
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB'); print('CTL_DONE')

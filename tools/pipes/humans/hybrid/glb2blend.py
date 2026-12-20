import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
ms = [o for o in bpy.data.objects if o.type == 'MESH']
print('MESHES', [o.name for o in ms])
if 'ama_scan' not in bpy.data.objects:
  sc_ = max((o for o in ms if 'scan' in o.name), key=lambda o: len(o.data.vertices), default=None)
  if sc_: sc_.name = 'ama_scan'
bpy.ops.wm.save_as_mainfile(filepath=A[1]); print('SAVED')

# Keep only the named object(s) of a multi-object scan set (Poly Haven ships several plants side by side in one file,
# 1 m apart: joined, a dandelion "plant" became a 4.2 m row; split by loose parts, a single leaf + stalk).
#   blender -b -P pick.py -- IN.gltf OUT.glb SUBSTRING[,SUBSTRING]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, KEEP = a[0], a[1], a[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
keep = [o for o in bpy.context.scene.objects if o.type == 'MESH' and any(k in o.name for k in KEEP)]
for o in list(bpy.context.scene.objects):
  if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
for o in keep: o.matrix_world = o.matrix_world.copy(); o.location.x = o.location.y = 0; o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_extras=True)   # keeps material tw_solid (bark on a leaf atlas)
print('PICK', [o.name for o in keep])

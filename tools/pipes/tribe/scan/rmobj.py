import bpy,sys,re
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere') or re.search(a[2],o.name)]: bpy.data.objects.remove(o)
print('RM', [o.name for o in bpy.data.objects])
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_animations=False, export_skins=True)

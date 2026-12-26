"""Three light versions of each loaf of overhead.py: (Blender python) thin.py <folder>   given_hi.glb -> given.glb (name_near, name_mid, name_far)"""
import bpy, sys
D = sys.argv[1]; MANY = {'given': (3600, 900, 200), 'towel': (2400, 600, 160)}; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=D + '/given_hi.glb'); keep = []
for o in [q for q in bpy.context.scene.objects if q.type == 'MESH']:
    name = o.name; n0 = len(o.data.polygons)
    for lod, n in zip(('near', 'mid', 'far'), MANY.get(name, (640, 220, 60))):
        f = o.copy(); f.data = o.data.copy(); f.name = f.data.name = f'{name}_{lod}'; bpy.context.scene.collection.objects.link(f); m = f.modifiers.new('d', 'DECIMATE'); m.ratio = n / n0; bpy.ops.object.select_all(action='DESELECT'); f.select_set(True); bpy.context.view_layer.objects.active = f; bpy.ops.object.modifier_apply(modifier='d'); f.data.materials.clear()
        if f.data.has_custom_normals and '--own' not in sys.argv: bpy.ops.mesh.customdata_custom_splitnormals_clear()
        bpy.ops.object.shade_smooth(); keep.append(f); print(f.name, len(f.data.polygons))
    bpy.data.objects.remove(o)
bpy.ops.object.select_all(action='DESELECT'); [f.select_set(True) for f in keep]; bpy.ops.export_scene.gltf(filepath=D + '/given.glb', use_selection=True, export_materials='NONE', export_yup=True)

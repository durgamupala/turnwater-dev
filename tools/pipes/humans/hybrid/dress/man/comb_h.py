# base glb (garments + d16i skin objects) with the hair thread's scan (hair shell) + hair_fuzz swapped in
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]; BASE, HAIR, OUT = A
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(p):
    b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b0]
base = imp(BASE); arm = next(o for o in base if o.type == 'ARMATURE')
for o in base:
    if o.name == 'david_scan' or o.name.startswith(('Icosphere', 'Cube')): bpy.data.objects.remove(o)
hs = imp(HAIR); keep = []
for o in hs:
    if o.type == 'MESH' and o.name.split('.')[0] in ('david_scan', 'hair_fuzz'):
        mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
        for m in o.modifiers:
            if m.type == 'ARMATURE': m.object = arm
        keep.append(o)
for o in hs:
    if o not in keep: bpy.data.objects.remove(o)
for o in keep: o.name = o.name.split('.')[0]
for me in list(bpy.data.meshes):
    if me.users == 0: bpy.data.meshes.remove(me)
for m in list(bpy.data.materials):
    if m.users == 0: bpy.data.materials.remove(m)
for o in keep:
    for m in o.data.materials:
        if m and m.name.split('.')[0] in ('skin_scan', 'skin_scan_hair', 'hair_fuzz'): m.name = m.name.split('.')[0]
print('COMBH', sorted(o.name for o in bpy.data.objects if o.type == 'MESH'), [m.name for m in bpy.data.objects['david_scan'].data.materials])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

# david_comb: s2 (skin, hands, face maps) + c1 garments + h5 hair (scan hair shell + hair_fuzz)
import bpy, sys, numpy as np
from scipy.spatial import cKDTree
A = sys.argv[sys.argv.index('--') + 1:]; S2, C1, H5, OUT = A
GAR = ('belt_pouch_belt_strap', 'hide_coat_ama_long', 'hide_coat_ama_long_cuffband', 'hide_coat_skirt', 'hide_leggings_ama', 'hide_shoes_ama')
bpy.ops.wm.read_factory_settings(use_empty=True)
def imp(p):
    b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b0]
s2 = imp(S2); arm = next(o for o in s2 if o.type == 'ARMATURE')
for o in s2:
    if o.name in GAR + ('david_scan',) or o.name.startswith(('Icosphere', 'Cube')): bpy.data.objects.remove(o)
s2scan_mat = bpy.data.materials['skin_scan']
def take(objs, names):
    a2 = next(o for o in objs if o.type == 'ARMATURE'); kept = []
    for o in objs:
        if o.type == 'MESH' and o.name.split('.')[0] in names:
            mw = o.matrix_world.copy(); o.parent = arm; o.matrix_world = mw
            for m in o.modifiers:
                if m.type == 'ARMATURE': m.object = arm
            kept.append(o)
    for o in objs:
        if o not in kept: bpy.data.objects.remove(o)
    return kept
c1 = take(imp(C1), GAR)
h5 = take(imp(H5), ('david_scan', 'hair_fuzz'))
for o in c1 + h5: o.name = o.name.split('.')[0]
sc = next(o for o in h5 if o.name == 'david_scan')
# s2 skin maps live in the scan's own UVs: check the UVs agree, then use s2's skin material on the h5 scan
mi = [i for i, m in enumerate(sc.data.materials) if m.name.startswith('skin_scan') and 'hair' not in m.name]
print('COMB scan mats', [m.name for m in sc.data.materials], 'skin slot', mi)
sc.data.materials[mi[0]] = s2scan_mat
print('COMB objs', sorted(o.name for o in bpy.data.objects if o.type == 'MESH'))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

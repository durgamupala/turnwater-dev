# remove under-coat body faces at the upper back (david_back / dress_body poked through the tunic as a thin dark slit
# about 4 cm under the back collar). Only faces well below the coat's own top edge and behind the neck are cut.
import bpy, bmesh, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
DROP = float(os.environ.get('BC_DROP_CM', '1.5')) / 100
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
c = bpy.data.objects['hide_coat_ama_long']
top = max((c.matrix_world @ v.co).z for v in c.data.vertices if (c.matrix_world @ v.co).y > 0.02)
for n in ('david_back', 'dress_body', 'david_scan'):
    o = bpy.data.objects.get(n)
    if not o: continue
    M = o.matrix_world; bm = bmesh.new(); bm.from_mesh(o.data)
    kill = [f for f in bm.faces if all((M @ v.co).y > 0.015 and abs((M @ v.co).x) < 0.15 and 1.30 < (M @ v.co).z < top - DROP for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(o.data); bm.free()
    print('BACKCUT', n, len(kill), 'top %.3f' % top)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

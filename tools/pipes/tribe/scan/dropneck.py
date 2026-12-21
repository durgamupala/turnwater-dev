# drop elder_scan verts whose Head weight < THR (ragged scan neck pieces at the jaw); D body neck shows under
import bpy,sys
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[:2]; THR=float(a[2]) if len(a)>2 else 0.6
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
o=bpy.data.objects['elder_scan']; gi=[g.index for g in o.vertex_groups if g.name in ('Head',)]
import bmesh
bm=bmesh.new(); bm.from_mesh(o.data); dl=bm.verts.layers.deform.active
kill=[v for v in bm.verts if sum(w for g,w in v[dl].items() if g in gi)<THR]
n=len(kill); bmesh.ops.delete(bm,geom=kill,context='VERTS'); bm.to_mesh(o.data); bm.free()
print('DROPNECK',n,'left',len(o.data.vertices))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

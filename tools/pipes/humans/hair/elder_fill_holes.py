# scan elder (21 Dec): weld elder_scan, fill scan holes above z with hair_shell faces, elder_back -> hair_shell.  blender -b -P elder_fill_holes.py -- IN.glb OUT.glb MAX_SIDES MIN_Z
import bpy,bmesh,sys
a=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
sh=bpy.data.materials['hair_shell']; bpy.data.objects['elder_back'].data.materials.clear(); bpy.data.objects['elder_back'].data.materials.append(sh)
o=bpy.data.objects['elder_scan']; me=o.data; si=[m.name for m in me.materials].index('hair_shell')
bm=bmesh.new(); bm.from_mesh(me); n0=len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
bnd=[e for e in bm.edges if e.is_boundary]
r=bmesh.ops.holes_fill(bm, edges=bnd, sides=int(a[2]))
nf=r['faces']; keep=0
for f in nf:
  c=o.matrix_world@f.calc_center_median()
  if c.z>float(a[3]): f.material_index=si; keep+=1
  else: bm.faces.remove(f)
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts)>4])
bm.to_mesh(me); bm.free(); me.update()
print('FILL', n0, len(me.vertices), 'filled', keep)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True)

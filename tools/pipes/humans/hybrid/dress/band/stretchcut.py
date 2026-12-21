# stretchcut.py RIG.glb POSED.glb OUT.glb : drop scan faces that stretch when posed (under-chin flap)
import bpy,sys,bmesh,numpy as np,os
a=sys.argv[sys.argv.index('--')+1:]; TH=float(os.environ.get('SC_TH','2.0')); ZMIN=float(os.environ.get('SC_ZMIN','1.3'))
def areas(path,name):
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=path)
  o=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(name))
  dg=bpy.context.evaluated_depsgraph_get(); e=o.evaluated_get(dg); me=e.to_mesh()
  M=o.matrix_world; A=np.array([p.area for p in me.polygons]); C=np.array([(M@p.center)[:] for p in me.polygons])
  # edge stretch: max edge length per face
  V=np.array([(M@v.co)[:] for v in me.vertices]); L=np.zeros(len(me.polygons))
  for p in me.polygons:
    vs=list(p.vertices); L[p.index]=max(np.linalg.norm(V[vs[i]]-V[vs[i-1]]) for i in range(len(vs)))
  return A,C,L
Ap,Cp,Lp=areas(a[1],'walker_scan')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=next(o for o in bpy.data.objects if o.type=='MESH' and o.name=='walker_scan')
M=o.matrix_world; me=o.data
A=np.array([p.area for p in me.polygons]); C=np.array([(M@p.center)[:] for p in me.polygons])
V=np.array([(M@v.co)[:] for v in me.vertices]); L=np.array([max(np.linalg.norm(V[list(p.vertices)[i]]-V[list(p.vertices)[i-1]]) for i in range(len(p.vertices))) for p in me.polygons])
r=Lp/np.maximum(L,1e-6); dead=np.nonzero((r>TH)&(C[:,2]>ZMIN))[0]
print('SC faces',len(dead),'of',len(A),'z range',C[dead,2].min() if len(dead) else None, C[dead,2].max() if len(dead) else None)
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
ds=set(int(i) for i in dead)
# grow 1 ring so no thin slivers stay
for _ in range(int(os.environ.get('SC_GROW','1'))):
  ds|={f2.index for i in list(ds) for v in bm.faces[i].verts for f2 in v.link_faces if (M@f2.calc_center_median()).z>ZMIN}
bmesh.ops.delete(bm,geom=[bm.faces[i] for i in ds],context='FACES'); bm.to_mesh(me); bm.free()
print('SC deleted',len(ds))
bpy.ops.export_scene.gltf(filepath=a[2], export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
os._exit(0)

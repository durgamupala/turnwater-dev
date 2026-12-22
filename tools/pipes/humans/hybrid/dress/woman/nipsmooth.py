# soften breast apex on the D body used for garment building (a nipple bump showed through the v10c tunic)
import bpy,bmesh,sys,os,numpy as np
A=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=A[0])
for o in bpy.data.objects:
  if o.type!='MESH' or len(o.data.vertices)<5000: continue
  M=o.matrix_world; V=np.array([M@v.co for v in o.data.vertices]); h=V[:,2].max()
  zs=(V[:,2]>h*0.62)&(V[:,2]<h*0.80)
  bm=bmesh.new(); bm.from_mesh(o.data); bm.verts.ensure_lookup_table()
  for side in (1,-1):
    m=zs&(V[:,0]*side>0.04)&(np.abs(V[:,0])<0.16)
    if not m.any(): continue
    i=np.where(m)[0][np.argmin(V[m,1])]; c=V[i]
    sel=[bm.verts[j] for j in np.where(m&(V[:,1]<c[1]+float(os.environ.get('NS_DY','0.03'))))[0]]
    for _ in range(int(os.environ.get('NS_IT','12'))): bmesh.ops.smooth_vert(bm,verts=sel,factor=0.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    print('NIPSMOOTH',o.name,side,[round(x,3) for x in c],len(sel))
  bm.to_mesh(o.data); o.data.update()
bpy.ops.export_scene.gltf(filepath=A[1],export_format='GLB',export_skins=True)

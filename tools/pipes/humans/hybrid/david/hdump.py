import bpy,sys,numpy as np
a=sys.argv[sys.argv.index('--')+1:]; G,OUT=a
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
bn={};
for b in arm.data.bones:
  if any(k in b.name for k in ['hand','thumb','index','middle','ring','pinky','lowerarm']):
    bn[b.name]=np.array([arm.matrix_world@b.head_local, arm.matrix_world@b.tail_local])
o=bpy.data.objects['dress_body']; me=o.data; me.calc_loop_triangles(); uv=me.uv_layers.active.data
names=[g.name for g in o.vertex_groups]
hb=set(i for i,n in enumerate(names) if any(k in n for k in ['hand','thumb','index','middle','ring','pinky']))
co=np.array([o.matrix_world@v.co for v in me.vertices]); nm=np.array([(o.matrix_world.to_3x3()@v.normal).normalized() for v in me.vertices])
T=[];P=[];N=[]
for t in me.loop_triangles:
  if t.material_index!=0: continue
  vs=list(t.vertices)
  ok=any(any(g.group in hb and g.weight>.3 for g in me.vertices[v].groups) for v in vs) or abs(co[vs].mean(0)[0])>.6
  if not ok: continue
  T.append([uv[l].uv[:] for l in t.loops]); P.append(co[vs]); N.append(nm[vs])
np.savez(OUT,uv=np.array(T,np.float32),p=np.array(P,np.float32),n=np.array(N,np.float32),**{'B_'+k:v for k,v in bn.items()})
print('HD',len(T))

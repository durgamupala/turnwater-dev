# dump per-triangle UVs, centroid, material, dominant bone for david_scan + dress_body; also save their base images
import bpy,sys,numpy as np,os
a=sys.argv[sys.argv.index('--')+1:]; G,OUT=a[0],a[1]; os.makedirs(OUT,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
bones={b.name:np.array(arm.matrix_world@b.head_local) for b in arm.data.bones}
np.savez(OUT+'/bones.npz',**bones)
for on in ['david_scan','dress_body']:
  o=bpy.data.objects[on]; me=o.data; me.calc_loop_triangles()
  uv=me.uv_layers.active.data; names=[g.name for g in o.vertex_groups]
  co=np.array([o.matrix_world@v.co for v in me.vertices])
  dom=np.zeros(len(me.vertices),np.int32)
  for v in me.vertices:
    if v.groups: dom[v.index]=max(v.groups,key=lambda g:g.weight).group
  T=[];C=[];M=[];D=[]
  for t in me.loop_triangles:
    T.append([uv[l].uv[:] for l in t.loops]); C.append(co[list(t.vertices)].mean(0)); M.append(t.material_index); D.append(dom[t.vertices[0]])
  np.savez(OUT+f'/{on}.npz',uv=np.array(T,np.float32),c=np.array(C,np.float32),m=np.array(M),d=np.array(D),names=np.array(names))
  for i,mat in enumerate(me.materials):
    for n in mat.node_tree.nodes:
      if n.type=='TEX_IMAGE' and n.image:
        im=n.image; fn=OUT+f'/{on}_{i}.png'
        if not os.path.exists(fn): im.filepath_raw=fn; im.file_format='PNG'; im.save(); print('SAVED',fn,im.size[:])

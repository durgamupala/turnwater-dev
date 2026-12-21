# smooth coat shoulder/collar lumps (make.py settle crumple near the neck), weighted fade by distance from the neck axis; welded first
import bpy,sys,math,bmesh
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[:2]; R0=float(a[2]) if len(a)>2 else 0.16; R1=float(a[3]) if len(a)>3 else 0.24; REP=int(a[4]) if len(a)>4 else 20
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere')]: bpy.data.objects.remove(o)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
nh=arm.matrix_world@arm.data.bones['neck_01'].head_local
zc=min((arm.matrix_world@arm.data.bones[b].head_local).z for b in ('clavicle_l','clavicle_r'))
for o in bpy.data.objects:
  if o.type!='MESH' or o.name!='hide_coat_ama_long': continue
  bm=bmesh.new(); bm.from_mesh(o.data); n0=len(bm.verts); bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-5); bm.to_mesh(o.data); bm.free()
  g=o.vertex_groups.new(name='_sm')
  for v in o.data.vertices:
    p=o.matrix_world@v.co; d=math.hypot(p.x-nh.x,p.y-nh.y)
    fz=min(1,max(0,(p.z-(zc-0.10))/0.06)); fr=min(1,max(0,(R1-d)/(R1-R0)))
    w=fz*fr
    if w>0: g.add([v.index],w,'REPLACE')
  m=o.modifiers.new('sm','SMOOTH'); m.factor=0.6; m.iterations=REP; m.vertex_group='_sm'
  bpy.context.view_layer.objects.active=o
  while o.modifiers[0].name!='sm': bpy.ops.object.modifier_move_up(modifier='sm')
  bpy.ops.object.modifier_apply(modifier='sm'); o.vertex_groups.remove(o.vertex_groups['_sm'])
  import os
  GI=int(os.environ.get('COAT_GLOBAL_SMOOTH','0'))
  if GI:
    m2=o.modifiers.new('sm2','SMOOTH'); m2.factor=0.5; m2.iterations=GI
    while o.modifiers[0].name!='sm2': bpy.ops.object.modifier_move_up(modifier='sm2')
    bpy.ops.object.modifier_apply(modifier='sm2')
  WB=float(os.environ.get('COAT_WBLUR_CM','0'))/100
  if WB>0:
    import numpy as np
    from scipy.spatial import cKDTree
    P=np.array([v.co[:] for v in o.data.vertices]); names=[g.name for g in o.vertex_groups]; G=len(names)
    Wm=np.zeros((len(P),G),np.float32)
    for v in o.data.vertices:
      for g in v.groups: Wm[v.index,g.group]=g.weight
    kd=cKDTree(P); out=np.zeros_like(Wm)
    for i,nb in enumerate(kd.query_ball_point(P,WB)):
      d=np.linalg.norm(P[nb]-P[i],axis=1); w=np.exp(-(d/(WB/2))**2); out[i]=(Wm[nb]*w[:,None]).sum(0)/w.sum()
    out[out<0.01]=0; out/=np.maximum(out.sum(1,keepdims=True),1e-6)
    for gi in range(G):
      vg=o.vertex_groups[gi]; vg.remove(list(range(len(P))))
      nz=np.nonzero(out[:,gi])[0]
      for i in nz: vg.add([int(i)],float(out[i,gi]),'REPLACE')
  print('SMOOTH',o.name,n0,'->',len(o.data.vertices),'global',GI)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

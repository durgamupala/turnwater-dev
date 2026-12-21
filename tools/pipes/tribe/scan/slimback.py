# slimback.py IN OUT K ZMAX: pull coat/body verts BEHIND the spine (spine_02/03 weighted) toward the spine axis (rest pose), fading out above ZMAX-0.06..ZMAX
import bpy,sys,re,numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT,K,ZM=a[0],a[1],float(a[2]),float(a[3])
RX=re.compile(r'^(dress_body|hide_coat_ama_long)$')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; AM=arm.matrix_world
for o in bpy.data.objects:
  if o.type!='MESH' or not RX.match(o.name): continue
  M=o.matrix_world; Mi=M.inverted(); n=0
  gi={o.vertex_groups[b].index:s for b,s in (('spine_03',1.0),('spine_02',0.7),('spine_01',0.3),('clavicle_l',0.6),('clavicle_r',0.6)) if b in o.vertex_groups}
  b=arm.data.bones['spine_03']; h=AM@b.head_local
  for v in o.data.vertices:
    w=sum(x.weight*gi[x.group] for x in v.groups if x.group in gi)
    if w<=0.02: continue
    p=M@v.co
    back=p.y-h.y   # people face -Y: back is +Y
    if back<=0: continue
    fz=min(1,max(0,(ZM-p.z)/0.06))
    p2=Vector((p.x,h.y+back*(1-min(1,w)*fz*(1-K)),p.z)); v.co=Mi@p2; n+=1
  print('SLIMBACK',o.name,n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
print('SLIMBACK_DONE')

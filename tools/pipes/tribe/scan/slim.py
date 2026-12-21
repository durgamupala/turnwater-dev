# slim.py IN OUT K [OBJREGEX] [BONES]: pull verts weighted to upperarm (and lowerarm) radially toward the bone axis (rest pose)
import bpy,sys,re,numpy as np
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT,K=a[0],a[1],float(a[2])
RX=re.compile(a[3] if len(a)>3 else r'^(dress_body|hide_coat_ama_long|hide_coat_ama_long_cuffband)$')
BONES=(a[4] if len(a)>4 else 'upperarm_l:1,upperarm_r:1,lowerarm_l:0.5,lowerarm_r:0.5').split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; AM=arm.matrix_world
for o in bpy.data.objects:
  if o.type!='MESH' or not RX.match(o.name): continue
  M=o.matrix_world; Mi=M.inverted(); n=0
  for spec in BONES:
    bn,s=spec.split(':'); s=float(s); b=arm.data.bones.get(bn); g=o.vertex_groups.get(bn)
    if not b or not g: continue
    h=AM@b.head_local; t=AM@b.tail_local; ax=(t-h).normalized()
    for v in o.data.vertices:
      w=0
      for x in v.groups:
        if x.group==g.index: w=x.weight
      if w<=0.01: continue
      p=M@v.co; q=p-h; along=q.dot(ax); r=q-ax*along
      v.co=Mi@(p - r*(w*s*(1-K))); n+=1
  print('SLIM',o.name,n)
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB', export_animations=False, export_skins=True)
print('SLIM_DONE')

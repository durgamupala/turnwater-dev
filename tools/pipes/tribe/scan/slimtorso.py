# slimtorso.py IN OUT KX KY Z0 Z1 ZTOP: scale coat+body torso verts (spine weighted) toward the spine axis in x (KX) and y-front (KY);
# full effect between Z1 and ZTOP-0.06, fading to 0 at Z0 (above the belt) and at ZTOP (collar)
import bpy,sys,re
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]; KX,KY,Z0,Z1,ZT=map(float,a[2:7])
RX=re.compile(r'^(dress_body|hide_coat_ama_long|hide_coat_ama_long_cuffband)$')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; AM=arm.matrix_world
c=AM@arm.data.bones['spine_03'].head_local
for o in bpy.data.objects:
  if o.type!='MESH' or not RX.match(o.name): continue
  M=o.matrix_world; Mi=M.inverted(); n=0
  gi={o.vertex_groups[b].index:1.0 for b in ('spine_01','spine_02','spine_03') if b in o.vertex_groups}
  for v in o.data.vertices:
    w=min(1,sum(x.weight for x in v.groups if x.group in gi))
    if w<=0.02: continue
    p=M@v.co
    f=min(1,max(0,(p.z-Z0)/max(1e-3,Z1-Z0)))*min(1,max(0,(ZT-p.z)/0.06))*w
    if f<=0: continue
    dx=(p.x-c.x)*(1-f*(1-KX)); dy=p.y-c.y
    if dy<0: dy*=(1-f*(1-KY))
    v.co=Mi@Vector((c.x+dx,c.y+dy,p.z)); n+=1
  print('SLIMTORSO',o.name,n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)
print('SLIMTORSO_DONE')

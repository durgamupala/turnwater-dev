# drop elder_scan faces under the jaw whose texel is not skin (scan polo-collar shards: grey/white/black), Head weight < HW
import bpy,sys,os,io,json,struct,colorsys,numpy as np,bmesh
from PIL import Image
a=sys.argv[sys.argv.index('--')+1:]; SRC,OUT=a[:2]; HW=float(a[2]) if len(a)>2 else 0.99; HIDE=a[3] if len(a)>3 else ''
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
for o in [o for o in bpy.data.objects if o.name.startswith('Icosphere') or (HIDE and HIDE in o.name)]: bpy.data.objects.remove(o)
o=[o for o in bpy.data.objects if o.name.split('.')[0]=='elder_scan'][0]
mat=o.data.materials[0]; img=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE'][0].image
img.filepath_raw='/tmp/_scan_tex.png'; img.file_format='PNG'; img.save()
im=np.asarray(Image.open('/tmp/_scan_tex.png').convert('RGB').resize((2048,2048)))
gi=[g.index for g in o.vertex_groups if g.name=='Head']
bm=bmesh.new(); bm.from_mesh(o.data); dl=bm.verts.layers.deform.active; uv=bm.loops.layers.uv.active
arm=[x for x in bpy.data.objects if x.type=='ARMATURE'][0]; HZ=(arm.matrix_world@arm.data.bones['Head'].head_local).z+float(os.environ.get('DG_DZ','0.01'))
kill=[]
for f in bm.faces:
  hw=np.mean([sum(w for g,w in v[dl].items() if g in gi) for v in f.verts])
  if hw>=HW or (o.matrix_world@f.calc_center_median()).z>HZ: continue
  u=np.mean([l[uv].uv.x for l in f.loops]); v=np.mean([l[uv].uv.y for l in f.loops])
  px=im[int((1-v)%1*2047), int(u%1*2047)]/255.0
  h,s,val=colorsys.rgb_to_hsv(*px)
  skin=(h<0.12 or h>0.95) and s>0.18 and val>0.2
  if not skin: kill.append(f)
print('DROPGREY',len(kill),'of',len(bm.faces))
bmesh.ops.delete(bm,geom=kill,context='FACES'); bm.to_mesh(o.data); bm.free()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

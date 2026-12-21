# neckw2.py RIG OUT : scan chin/throat band z0..z1 -> Head share smoothstep (max with own), rest neck_01; no torso bones
import bpy,sys,os
a=sys.argv[sys.argv.index('--')+1:]; z0=float(os.environ.get('NW_Z0','1.47')); z1=float(os.environ.get('NW_Z1','1.555'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=next(o for o in bpy.data.objects if o.type=='MESH' and o.name=='walker_scan'); M=o.matrix_world
gN=o.vertex_groups['neck_01']; gH=o.vertex_groups['Head']; n=0
for v in o.data.vertices:
  p=M@v.co
  if p.z<z0 or p.z>z1+0.03 or abs(p.x)>0.12: continue
  t=(p.z-z0)/(z1-z0); t=min(1,max(0,t)); t=t*t*(3-2*t)
  hw=sum(g.weight for g in v.groups if g.group==gH.index)
  h=max(hw,t) if p.z>z0+0.03 else hw+(max(hw,t)-hw)*(p.z-z0)/0.03
  if h>=0.999 and hw>=0.999: continue
  # keep torso share only near the bottom of the band
  keep=max(0.0,1-(p.z-z0)/0.03)
  old={g.group:g.weight for g in v.groups}
  for gi in list(old): o.vertex_groups[gi].remove([v.index])
  tor={gi:w for gi,w in old.items() if gi not in (gN.index,gH.index)}; ts=sum(tor.values())*keep
  rest=max(0.0,1-h-ts)
  for gi,w in tor.items():
    if w*keep>1e-4: o.vertex_groups[gi].add([v.index],w*keep,'REPLACE')
  if h>1e-4: gH.add([v.index],h,'REPLACE')
  if rest>1e-4: gN.add([v.index],rest,'REPLACE')
  n+=1
print('NW2 verts',n)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
os._exit(0)

# Ama r30: no headwrap. Scan band -> hair_shell (coils from crownrings.py cover it) + shell clean-up (floor, jaw box, islands)
import bpy,bmesh,sys,os,numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]
E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects['ama_scan']; me=o.data; M=np.array(o.matrix_world); Mi=np.linalg.inv(M)
mi={m.name:i for i,m in enumerate(me.materials)}
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
fm=np.array([p.material_index for p in me.polygons]); FV=[p.vertices[:] for p in me.polygons]
fc=np.array([Xw[list(v)].mean(0) for v in FV])
top=Xw[:,2].max()
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
for f in bm.faces:
  if f.material_index==mi['era_band']: f.material_index=mi['hair_shell']
ZF=E('ZFLOOR','1.43'); kill=set()
for f in bm.faces:
  if f.material_index in (mi['hair_shell'],mi['hair_lock']):
    c=M[:3,:3]@np.array(f.calc_center_median())+M[:3,3]
    if c[2]<ZF: kill.add(f)
    if os.environ.get('JAWBOX') and -0.115<c[0]<-0.085 and -0.115<c[1]<-0.085 and c[2]<1.435: kill.add(f)
bmesh.ops.delete(bm,geom=list(kill),context='FACES')
# islands of shell/lock < 60 faces (welded by position)
hs=[f for f in bm.faces if f.material_index in (mi['hair_shell'],mi['hair_lock'])]
key={v:tuple(np.round(np.array(v.co)/0.0004).astype(int)) for f in hs for v in f.verts}
from collections import defaultdict
byk=defaultdict(list)
for f in hs:
  for v in f.verts: byk[key[v]].append(f)
seen=set(); small=[]
for f in hs:
  if f in seen: continue
  comp=[f]; seen.add(f); st=[f]
  while st:
    g=st.pop()
    for v in g.verts:
      for h in byk[key[v]]:
        if h not in seen: seen.add(h); comp.append(h); st.append(h)
  if len(comp)<int(E('ISL','60')): small+=comp
bmesh.ops.delete(bm,geom=small,context='FACES')
bm.to_mesh(me); bm.free(); me.update(); print('SHELL cut floor/jaw',len(kill),'islands',len(small))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True)

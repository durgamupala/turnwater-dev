# drop coil cards whose root sits under the wrap (they poked through it)
import bpy,sys,os,numpy as np,bmesh
a=sys.argv[sys.argv.index('--')+1:]; W=np.load(a[1]); C=W['C']; TH=W['TH']; lowf=W['lowf']; M_=float(os.environ.get('M','0.02'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
o=next(o for o in bpy.data.objects if o.type=='MESH' and 'coil' in o.name); me=o.data; M=np.array(o.matrix_world)
bm=bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
# a card strip = connected faces; root = its highest-alpha-0 end -> use the vertex nearest the head centre
import collections
seen=set(); kill=[]; n=0
for f in bm.faces:
  if f in seen: continue
  comp=[f]; seen.add(f); st=[f]
  while st:
    g=st.pop()
    for e in g.edges:
      for h in e.link_faces:
        if h not in seen: seen.add(h); comp.append(h); st.append(h)
  P=np.array([M[:3,:3]@np.array(v.co)+M[:3,3] for g in comp for v in g.verts]); d=P-C; r=np.linalg.norm(d,axis=1)
  t=np.arctan2(d[:,0],-d[:,1]); e=np.arcsin(d[:,2]/r); lo=np.interp(t,np.r_[TH-2*np.pi,TH,TH+2*np.pi],np.r_[lowf,lowf,lowf])
  n+=1
  if (e>lo+M_).any(): kill+=comp   # any vertex above the wrap line = under or through the wrap
bmesh.ops.delete(bm,geom=kill,context='FACES')
# orphans: what is left of a card after the cut, grouped by welded position; drop pieces of <= MINQ quads (loose X specks)
from collections import defaultdict
key=lambda v: tuple(np.round(np.array(v.co)/0.0005).astype(int))
byk=defaultdict(list)
for f in bm.faces:
  for v in f.verts: byk[key(v)].append(f)
seen=set(); orph=[]
for f in bm.faces:
  if f in seen: continue
  comp=[f]; seen.add(f); st=[f]
  while st:
    g=st.pop()
    for v in g.verts:
      for h in byk[key(v)]:
        if h not in seen: seen.add(h); comp.append(h); st.append(h)
  if len(comp)<=int(os.environ.get('MINQ','2')): orph+=comp
bmesh.ops.delete(bm,geom=orph,context='FACES'); print('orphans',len(orph))
bm.to_mesh(me); bm.free(); print('CARDS',n,'killed faces',len(kill))
bpy.ops.export_scene.gltf(filepath=a[2], export_format='GLB', export_yup=True)

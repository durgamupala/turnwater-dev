# Round a boxy / flat scan hair shape toward a smooth head-hair envelope (player man d16i: "top boxy and flat").
# Works on a figure that already had jade_scanhair.py (hair faces use the *_hair material). Only hair verts move;
# the move fades to zero over FEATHER rings at the hair border so the hairline and skin stay welded.
#   blender -b -P hair_round.py -- IN.glb OUT.glb [MESH]
# env: ANG cone half-angle (rad) for the envelope, PCT radius percentile in the cone, K blend (0..1), MAXIN/MAXOUT (m),
#      ZMIN only verts above this z move, FEATHER rings, LIFT extra outward m on the crown (top volume), LIFTZ cos above which LIFT applies
import bpy,sys,os,numpy as np,bmesh
from scipy.spatial import cKDTree
a=sys.argv[sys.argv.index('--')+1:]; IN,OUT=a[0],a[1]; MESH=a[2] if len(a)>2 else 'david_scan'
E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
o=bpy.data.objects[MESH]; me=o.data; M=np.array(o.matrix_world); Mi=np.linalg.inv(M)
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
hmi={i for i,m in enumerate(me.materials) if m and m.name.endswith('_hair')}
hv=np.zeros(len(X),bool)
for p in me.polygons:
  if p.material_index in hmi: hv[list(p.vertices)]=True
hv&=Xw[:,2]>E('ZMIN','1.58')
# welded keys (glTF splits verts on UV seams: move copies together)
key=np.unique(np.round(Xw/0.0004).astype(np.int64),axis=0,return_inverse=True)[1].ravel()
def weld(v):
  s=np.zeros(key.max()+1); n=np.zeros(key.max()+1); np.add.at(s,key,v); np.add.at(n,key,1); return (s/np.maximum(n,1))[key]
ed=np.array([e.vertices[:] for e in me.edges])
w=weld(hv.astype(float))
w=(w>0.5).astype(float)
for _ in range(int(E('FEATHER','8'))):   # erode: weight drops toward the border
  mn=w.copy(); np.minimum.at(mn,ed[:,0],w[ed[:,1]]); np.minimum.at(mn,ed[:,1],w[ed[:,0]]); w=weld(0.5*w+0.5*mn)
H=Xw[hv]; hc=np.array([H[:,0].mean(),H[:,1].mean(),np.percentile(H[:,2],5)])   # centre at the base of the hair cap
hc[2]=E('HCZ',str(hc[2]))
d=Xw-hc; r=np.linalg.norm(d,axis=1); u=d/np.maximum(r,1e-6)[:,None]
kd=cKDTree(u[hv]); rh=r[hv]; idx=np.nonzero(w>0.01)[0]
env=r.copy()
for i,nb in zip(idx,kd.query_ball_point(u[idx],E('ANG','0.35'))): env[i]=np.percentile(rh[nb],E('PCT','75'))
# second pass: smooth the envelope itself (percentile is noisy at cone edges)
kv=cKDTree(u[idx]); e2=env.copy()
for j,nb in zip(idx,kv.query_ball_point(u[idx],E('ANG2','0.15'))): e2[j]=env[idx[nb]].mean()
lift=E('LIFT','0.0')*np.clip((u[:,2]-E('LIFTZ','0.6'))/(1-E('LIFTZ','0.6')),0,1)
mo=E('MAXOUT','0.012')*np.clip(u[:,2]/E('SIDEZ','0.5'),E('SIDEF','1.0'),1.0)   # sides taper: less outward push low on the head (helmet look)
dr=np.clip(e2+lift-r,-E('MAXIN','0.008'),mo)*E('K','0.85')*w
dr=dr-E('SHRINK','0')*w   # h7: pull the opaque scan surface in so the outer mm are fibres only (see-through fringe)
dr=weld(dr)
Xn=Xw+u*dr[:,None]
me.vertices.foreach_set('co',((np.c_[Xn,np.ones(len(Xn))]@Mi.T)[:,:3]).ravel()); me.update()
print('ROUND moved',int((np.abs(dr)>0.001).sum()),'out mm p99',round(float(np.percentile(dr[w>0.5],99)*1000),1),'in mm p1',round(float(np.percentile(dr[w>0.5],1)*1000),1),'hc',hc.round(3))
if E('DETAIL','0')>0:
  # smeared low-detail scan texels (the crown, where the scanner saw only sheen) take UVs of nearby detailed hair faces
  from scipy import ndimage
  img=next(n for n in me.materials[0].node_tree.nodes if n.type=='TEX_IMAGE').image; W_,H_=img.size
  L=(np.array(img.pixels[:],np.float32).reshape(H_,W_,4)[...,:3]@np.array([.2126,.7152,.0722],np.float32))
  Dm=ndimage.uniform_filter(np.abs(ndimage.laplace(L)),7); Lm=ndimage.uniform_filter(L,7)
  uvd=me.uv_layers.active.data; Xw2=(np.c_[np.array([v.co for v in me.vertices]),np.ones(len(X))]@M.T)[:,:3]
  hf=np.array([p.material_index in hmi and Xw2[list(p.vertices)][:,2].mean()>E('ZMIN','1.58') for p in me.polygons])
  fi=np.nonzero(hf)[0]
  uvc=np.array([np.mean([uvd[li].uv[:] for li in me.polygons[i].loop_indices],0) for i in fi])
  xi=np.clip((uvc[:,0]*W_).astype(int),0,W_-1); yi=np.clip((uvc[:,1]*H_).astype(int),0,H_-1)
  det=Dm[yi,xi]; lum=Lm[yi,xi]; pc=np.array([Xw2[list(me.polygons[i].vertices)].mean(0) for i in fi])
  lo=np.percentile(det,E('DETLO','25')); hi=np.percentile(det,E('DETHI','60'))
  bad=det<lo; good=det>hi; kd2=cKDTree(pc[good]); gi=fi[good]; rng=np.random.default_rng(7)
  for j in np.nonzero(bad)[0]:
    nn=kd2.query(pc[j],k=int(E('DETK','8')))[1]; s_=gi[rng.choice(nn)]
    src=[uvd[li].uv[:] for li in me.polygons[s_].loop_indices]
    for k_,li in enumerate(me.polygons[fi[j]].loop_indices): uvd[li].uv=src[k_%len(src)]
  print('DETAIL faces re-UVed',int(bad.sum()),'of',len(fi),'det lo/hi',round(float(lo),4),round(float(hi),4))
bpy.ops.export_scene.gltf(filepath=OUT,export_format='GLB',export_yup=True)

# grow coil spines on the old band area (crown + front hairline) so Ama can go without a wrap
import bpy,sys,os,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
a=sys.argv[sys.argv.index('--')+1:]; FIG,RIN,OUT=a[0],a[1],a[2]; E=lambda k,d: float(os.environ.get(k,d))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=FIG)
o=bpy.data.objects['ama_scan']; me=o.data; M=np.array(o.matrix_world)
mi={m.name:i for i,m in enumerate(me.materials)}
X=np.array([v.co for v in me.vertices]); Xw=(np.c_[X,np.ones(len(X))]@M.T)[:,:3]
dg=bpy.context.evaluated_depsgraph_get(); bvh=BVHTree.FromObject(o,dg)
top=Xw[:,2].max()
sv=np.unique(np.concatenate([p.vertices[:] for p in me.polygons if p.material_index in (mi['era_band'],mi['hair_shell'])]))
S=Xw[sv]; S=S[S[:,2]>top-0.10]; A_=np.c_[2*S,np.ones(len(S))]; sol=np.linalg.lstsq(A_,(S**2).sum(1),rcond=None)[0]; C=sol[:3]; RS=np.sqrt(sol[3]+C@C)
skf=np.array([Xw[list(p.vertices)].mean(0) for p in me.polygons if p.material_index==mi['skin_scan']])
skf=skf[(skf[:,2]>C[2]+0.03)&(skf[:,2]<C[2]+0.07)]; fd=skf-C; fd[:,2]=0; F=fd.mean(0); F/=np.linalg.norm(F); print('C',C.round(3),'RS',round(RS,3),'face',F.round(2))
# roots: area-weighted samples on band faces
rng=np.random.default_rng(7); tri=[]; ar=[]
for p in me.polygons:
  if p.material_index!=mi['era_band']: continue
  vs=Xw[list(p.vertices)]
  for k in range(1,len(vs)-1): t=(vs[0],vs[k],vs[k+1]); tri.append(t); ar.append(0.5*np.linalg.norm(np.cross(t[1]-t[0],t[2]-t[0])))
tri=np.array(tri); ar=np.array(ar); R0=np.load(RIN)
dens=E('DENS','1.0'); 
# density of existing rings per m^2 of hair shell (approx): use count / shell area
sh_area=sum(p.area for p in me.polygons if p.material_index==mi['hair_shell'])
N=int(len(R0)/max(sh_area,1e-6)*ar.sum()*dens); print('band area cm2',round(ar.sum()*1e4,1),'new roots',N)
idx=rng.choice(len(tri),N,p=ar/ar.sum()); u=rng.random((N,2)); m_=u.sum(1)>1; u[m_]=1-u[m_]
P0=tri[idx,0]+u[:,:1]*(tri[idx,1]-tri[idx,0])+u[:,1:]*(tri[idx,2]-tri[idx,0])
NP=R0.shape[1]; step=E('STEP','0.0022'); out=[]
Lr=np.linalg.norm(np.diff(R0,axis=1),axis=2).sum(1); Lmed=np.median(Lr)
for p in P0:
  n=p-C; n/=np.linalg.norm(n); fwd=max(0.0,float((p-C)@F)/RS)
  away=-F*(0.6+0.6*fwd); g=np.array([0,0,-1.0])*0.8+away; g/=np.linalg.norm(g)
  L=Lmed*rng.uniform(0.6,1.0)*E('LMUL','0.8')
  fr=fwd>E('FRINGE','0.55')   # front hairline: short curls falling down over the forehead edge (covers the scan band's saw-tooth lower edge)
  if fr: g=np.array([0,0,-1.0])+F*0.2; g/=np.linalg.norm(g); L=rng.uniform(0.018,0.03)
  st=L/(NP-1)
  pts=[p.copy()]; d=n.copy(); q=p.copy()
  for k in range(1,NP):
    w_=min(1.0,k/(2 if fr else 6)); d=d*(1-0.18*w_)+g*0.18*w_; d/=np.linalg.norm(d)
    q=q+d*st; rr=np.linalg.norm(q-C); mn=RS+0.006+0.0025*min(k,8)
    if rr<mn: q=C+(q-C)/rr*mn
    # keep off the face: nothing in front of the brow line below its root height
    if not fr and (q-C)@F>RS*0.55 and q[2]<p[2]: q=q-F*((q-C)@F-RS*0.55)
    pts.append(q.copy())
  out.append(pts)
NR_=np.array(out,np.float32); ALL=np.concatenate([R0,NR_]); np.save(OUT,ALL); print('rings',len(R0),'+',len(NR_),'=',len(ALL))

# rigscarf.py : the photo-sculpted scarf round his own neck: ring laid nearly level, ends tucked into the coat, kept outside the skin and inside the collar
import numpy as np,sys; from glb import read; from scipy.spatial import cKDTree; from scipy.ndimage import gaussian_filter as G
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
V,N,uv,F,g=read('../agole/engines/out/scarf_px.glb'); K=np.array([.0,-.10,.13]); X=V-K; a=np.radians(-33)*ss(X[:,1],-.03,.22); c,s=np.cos(a),np.sin(a)
Y=np.c_[X[:,0],c*X[:,1]-s*(-X[:,2])*-1*0+0,X[:,2]] if 0 else None
# turn about the x axis so that the back of the ring comes down
def turn(P): return np.c_[P[:,0],c*P[:,1]+s*-P[:,2]*1.0,s*P[:,1]+c*P[:,2]]
A=turn(X); 
print('ring after turn', A[X[:,1]>.3].min(0).round(2),A[X[:,1]>.3].max(0).round(2))
M=turn(N); SC=np.array([.35,.32,.31]); t=ss(-A[:,1],.02,.14); P=A*SC; P[:,0]*=1-.60*t; P[:,2]=P[:,2]*(1-.75*t)-.012*t; P+=np.array([0,1.50,.118])
# skin and coat as radius by angle and height round the neck line
h=np.load('head_q.npz'); co=np.load('coat_lo.npz'); ax=lambda y:np.interp(y,[1.42,1.5,1.55,1.6,1.65],[-.0,.0,.012,.035,.045])
def grid(V,F,how):
    C=V[F]; rng=np.random.default_rng(1); w=rng.dirichlet((1,1,1),(len(F),24)); q=np.einsum('fkc,fcd->fkd',w,C).reshape(-1,3); q=q[(q[:,1]>1.40)&(q[:,1]<1.68)]; r=np.hypot(q[:,0],q[:,2]-ax(q[:,1])); th=np.arctan2(q[:,0],q[:,2]-ax(q[:,1])); i=((th+np.pi)/2/np.pi*72).astype(int)%72; j=((q[:,1]-1.40)/.28*56).astype(int).clip(0,55); g=np.full((56,72),-1. if how=='max' else 9.); (np.maximum if how=='max' else np.minimum).at(g,(j,i),r); return g
sk=grid(h['V'],h['F'],'max'); ct=grid(co['V'],co['F'],'min'); sk=np.where(sk<0,0,sk)
th=np.arctan2(P[:,0],P[:,2]-ax(P[:,1])); i=((th+np.pi)/2/np.pi*72).astype(int)%72; j=((P[:,1]-1.40)/.28*56).astype(int).clip(0,55); r=np.hypot(P[:,0],P[:,2]-ax(P[:,1]))
from scipy.ndimage import maximum_filter as mx,minimum_filter as mn
sk=mx(sk,(5,3),mode=('nearest','wrap')); ct=mn(ct,(3,3),mode=('nearest','wrap')); lo=sk[j,i]+.003; hi=ct[j,i]-.003; back=ss(-np.cos(th),-.35,.2); hi=np.where(ct[j,i]<8,hi,9.)
r1=np.maximum(r,lo+.25*np.maximum(r-r.min(),0)*0); r1=np.minimum(r1,np.maximum(hi,lo+.001))
f=np.where(A[:,1]>-.15,r1/r,1); _,k,u=np.unique((V*20000).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); fk=f[k]; tr=cKDTree(P[k]); nn=tr.query(P[k],k=24)[1]
for _ in range(6): fk=.5*fk+.5*fk[nn].mean(1)
f=fk[u]; print('moved out/in',f.min().round(2),f.max().round(2)); P[:,0]*=f; P[:,2]=ax(P[:,1])+(P[:,2]-ax(P[:,1]))*f
# cloth that lies outside the coat, or that the coat hides altogether, is taken away
import bpy; from mathutils.bvhtree import BVHTree; b=BVHTree.FromPolygons(co['V'].tolist(),co['F'].tolist()); C=P[F].mean(1); az=np.c_[np.zeros(len(C)),C[:,1],ax(C[:,1])]; D=C-az; D/=np.linalg.norm(D,axis=1,keepdims=True)
S_=np.random.default_rng(0).permutation(len(C))[:15000]; out=np.array([b.ray_cast(C[i].tolist(),(-D[i]).tolist(),.05)[0] is not None and D[i,2]<.75 for i in S_]); hid=np.array([b.ray_cast(C[i].tolist(),D[i].tolist(),.06)[0] is not None for i in S_]); t_=cKDTree(C[S_]); m=t_.query(C,k=9)[1]; kill=(out[m].mean(1)>.3)|(hid[m].mean(1)>.99); print('scarf taken away',kill.mean().round(2),'outside',out.mean().round(3)); F=F[~kill]
# bones: like the neck skin under it, ends like the chest
d,n=cKDTree(h['V']).query(P,k=12); w=1/(d+.004); nb=int(h['J'].max())+1; HW=np.zeros((len(h['V']),nb)); np.add.at(HW,(np.arange(len(HW))[:,None],h['J']),h['W']); W=(HW[n]*w[...,None]).sum(1)/w.sum(1,keepdims=True); d,n=cKDTree(co['V']).query(P,k=12); w=1/(d+.004); nb=max(nb,int(co['J'].max())+1); W=np.pad(W,((0,0),(0,nb-W.shape[1]))); CW=np.zeros((len(co['V']),nb)); np.add.at(CW,(np.arange(len(CW))[:,None],co['J']),co['W']); lo_=(1-ss(P[:,1],1.49,1.60))[:,None]; W=W*(1-lo_)+lo_*(CW[n]*w[...,None]).sum(1)/w.sum(1,keepdims=True); J=np.argsort(-W,1)[:,:4]; W4=np.take_along_axis(W,J,1); W4/=W4.sum(1,keepdims=True); nm=list(np.load('skel.npz')['names']); print('bones',[(nm[b],W[:,b].mean().round(2)) for b in np.argsort(-W.mean(0))[:4]])
np.savez('scarf.npz',V=P,N=M/np.linalg.norm(M,axis=1,keepdims=True),uv=uv,F=F,J=J,W=W4,Bind=np.load('hands.npz')['Bind'],**{k:np.frombuffer(v,'u1') for k,v in g.items()}); print(P.min(0).round(3),P.max(0).round(3))

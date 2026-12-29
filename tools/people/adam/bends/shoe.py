# shoe.py : a plain closed running shoe round her own foot: the foot's form with the toes under one cap, a sole with an edge, low collar. -> shoe.npz (left foot)
import numpy as np, fast_simplification as fs; from skimage.measure import marching_cubes; from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf; from scipy.spatial import cKDTree
s=np.load('/home/user/adam/suit.npz'); V=s['V']; Q=s['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; N=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(N,T[:,c],f) for c in range(3)]; N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-12
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
k=(V[:,1]<.20)&(V[:,0]>0); h=.0016; lo=np.array([V[k][:,0].min()-.025,-.012,V[k][:,2].min()-.025]); hi=np.array([V[k][:,0].max()+.025,.16,V[k][:,2].max()+.03]); ax=[np.arange(a,b,h) for a,b in zip(lo,hi)]; G=np.stack(np.meshgrid(*ax,indexing='ij'),-1); P=G.reshape(-1,3)
D,i=cKDTree(V[k]).query(P,k=3,workers=4); sg=np.sign(((P[:,None]-V[k][i])*N[k][i]).sum(2).sum(1)); F=(D[:,0]*sg).reshape(G.shape[:3])
c=.022-edt(F<=.022)*h; c=edt(c>-.012)*h-.012; c=gf(c,2.)
x,y,z=G[...,0],G[...,1],G[...,2]; toe=ss(z,.10,.20); up=c-(.0045+.004*toe)                       # upper: cloth and padding, room at the toes
sole=np.maximum(gf(c.min(1),2.5)[:,None]-(.0085+.003*toe),np.abs(y-(.0105+.006*ss(z,.15,.24)))-(.0125+.004*(1-ss(z,-.06,.06))))   # sole: the outline of the foot from above, rising a little at the toe
kk=.0035; up=np.maximum(up,y-(.098-.022*np.exp(-((z-.045)/.045)**2)*0-.10*np.clip(z-.05,0,.1)*0)); g=np.minimum(up,sole)-kk*np.clip(1-np.abs(up-sole)/kk,0,1)**2/4*.3; g=np.maximum(g,-y+0*g)
g=gf(g,.8); v,t,_,_=marching_cubes(g,0); v=v*h+[a[0] for a in ax]; v2,t2=fs.simplify(v.astype('f4'),t.astype('i4'),target_count=7000); v2=v2.astype(float)
n=np.zeros_like(v2); f=np.cross(v2[t2[:,1]]-v2[t2[:,0]],v2[t2[:,2]]-v2[t2[:,0]]); vol=(v2[t2[:,0]]*f).sum(); 
if vol<0: t2=t2[:,::-1]; f=-f
[np.add.at(n,t2[:,c_],f) for c_ in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
issole=(v2[:,1]<.024+.006*ss(v2[:,2],.15,.24)); print(v2.min(0),v2.max(0),len(v2),len(t2)); np.savez('/tmp/mhr_adam/shoe.npz',V=v2,F=t2,N=n,sole=issole)
from mhr import save,sheet
import mhr
a=save(v2,'/tmp/vwa/shoe.bin',t2,np.where(issole[:,None],[.55,.55,.54],[.20,.21,.24])); sheet([dict(a,az=z,d=.9,at=[.17,.05,.07],el=12) for z in(0,45,90,180)],'/tmp/vwa/shoe.jpg',4,400,360)

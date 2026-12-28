# patch.py PART.npz x y z r dx dy dz : a dark nick takes the cloth from a little beside it
import sys,io,numpy as np; from PIL import Image; from scipy.spatial import cKDTree
f=sys.argv[1]; h=np.array([float(a) for a in sys.argv[2:5]]); R=float(sys.argv[5]); dl=np.array([float(a) for a in sys.argv[6:9]]); d=dict(np.load(f)); C=np.asarray(Image.open(io.BytesIO(d['col'].tobytes())).convert('RGB')).copy(); B=np.asarray(Image.open(io.BytesIO(d['nrm'].tobytes())).convert('RGB').resize(C.shape[1::-1])).copy(); S=C.shape[0]; P=[];T=[]
for a in d['F'][np.linalg.norm(d['V'][d['F']].mean(1)-h,axis=1)<R+np.linalg.norm(dl)+.04]:
    p=d['uv'][a]*S; n=int(np.ptp(p,0).max()*1.6)+3; i,j=np.meshgrid(np.arange(-1,n+2),np.arange(-1,n+2)); b,c=i.ravel()/n,j.ravel()/n; k=b+c<1.06; w=np.c_[1-b-c,b,c][k]; P.append(w@d['V'][a]); T.append((w@p).astype(int).clip(0,S-1))
P=np.vstack(P);T=np.vstack(T); r=np.linalg.norm(P-h,axis=1); m=r<R; q=cKDTree(P).query(P[m]+dl)[1]; c0,b0=C.copy(),B.copy(); C[T[m,1],T[m,0]]=c0[T[q,1],T[q,0]]; B[T[m,1],T[m,0]]=b0[T[q,1],T[q,0]]
if len(sys.argv)>9:   # and lies on the smooth surface through the cloth round it
    V,N=d['V'].copy(),d['N'].copy(); g=np.array([float(a) for a in sys.argv[9:12]]); g/=np.linalg.norm(g); a=np.cross(g,[1,.1,0]); a/=np.linalg.norm(a); e=np.cross(g,a); L=(V-h)@np.stack([a,e,g],1); r2=np.hypot(L[:,0],L[:,1]); up=abs(L[:,2])<.03; ring=up&(r2>R)&(r2<R*2.6)&(N@g>.3); q_=lambda l:np.c_[np.ones(len(l)),l[:,0],l[:,1],l[:,0]**2,l[:,0]*l[:,1],l[:,1]**2]; c=np.linalg.lstsq(q_(L[ring]),L[ring][:,2],rcond=None)[0]; k_=up&(r2<=R); print('ring',ring.sum(),'laid flat',k_.sum())
    V[k_]=h+L[k_][:,:1]*a+L[k_][:,1:2]*e+(q_(L[k_])@c)[:,None]*g; x,y=L[k_][:,0],L[k_][:,1]; n_=g-a*(c[1]+2*c[3]*x+c[4]*y)[:,None]-e*(c[2]+c[4]*x+2*c[5]*y)[:,None]; N[k_]=n_/np.linalg.norm(n_,axis=1,keepdims=True); d['V'],d['N']=V,N
for k,I in(('col',C),('nrm',B)): o=io.BytesIO(); Image.fromarray(I).save(o,'PNG'); d[k]=np.frombuffer(o.getvalue(),'u1')
np.savez(f,**d); print('patched',m.sum())

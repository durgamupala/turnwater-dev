import numpy as np,json,sys,os,re
from PIL import Image
src=open('/tmp/w12/shapes.py').read().split('\n'); i=[k for k,l in enumerate(src) if l.startswith('def dn')][0]; j=i+1
while src[j].startswith('    '): j+=1
import ctypes as C,glob; from scipy.ndimage import distance_transform_edt as edt, zoom
exec('\n'.join(src[i:j])); exec("import ctypes as C,glob")
O='/tmp/w14/now/cove/'; os.makedirs(O,exist_ok=True); K=float(sys.argv[1]) if len(sys.argv)>1 else 1.0
B=b''; J=dict(parts=[],k=K,tint='2.10,1.96,1.76')
def add(a):
    global B; o=len(B); B+=a.tobytes(); return o
for n in ('sand','shore','rocksL','rocksR','boulder','cliff','pier'):
    f=f'/tmp/w14/b_{n}.npz'
    if not os.path.exists(f): continue
    d=np.load(f); c=f'/tmp/w14/c_{n}.npy'
    if not os.path.exists(c):
        L=d['light'].astype('f4'); k=L.sum(-1)>1e-4; L=dn(L,k); q=d['col'].astype('f4'); y,x=edt(~(q.sum(-1)>1e-4),return_distances=False,return_indices=True); q=q[y,x]; L=zoom(L,(2,2,1),order=1) if n!='sand' and len(L)<len(q) else L; np.save(c,(L if n=='sand' else L*q).astype('f2'))
    t=np.load(c).astype('f4'); 
    if n=='pier': t*=1.3
    if n=='sand': t*=.5
    Image.fromarray((np.sqrt(np.clip(t/2,0,1))[::-1]*255+.5).astype('u1')).save(O+n+'.webp',quality=92); print(n,np.percentile(t,(5,50,95)).round(3),(t>2).mean().round(4))
    p=d['p'].astype('f4'); P=np.stack([p[:,0],p[:,2],-p[:,1]],-1).astype('f4'); J['parts'].append(dict(name=n,n=len(P),p=add(P),uv=add(d['uv'].astype('f4'))))
# water: a sheet with the depth under every point
from scipy.interpolate import griddata
s=np.load('/tmp/w14/b_sand.npz')['p']; h=np.load('/tmp/w14/b_shore.npz')['p']; WL=.12
gx=np.r_[np.linspace(-300,-22,8),np.linspace(-20,22,169),np.linspace(24,300,8)]; gy=np.r_[np.linspace(-9,27,145),np.linspace(30,400,14)]
from collections import defaultdict
H=np.full((len(gy),len(gx)),-9.)
q=np.concatenate([s,h]); ix=np.searchsorted(gx,q[:,0]); iy=np.searchsorted(gy,q[:,1]); ok=(ix<len(gx))&(iy<len(gy)); np.maximum.at(H,(iy[ok],ix[ok]),q[ok,2])
from scipy.ndimage import gaussian_filter
A=griddata(s[::3,:2],s[::3,2],tuple(np.meshgrid(gx,gy)),method='linear'); A=np.where(np.isnan(A),-1.5,A); S2=griddata(h[::5,:2],h[::5,2],tuple(np.meshgrid(gx,gy)),method='linear'); A=np.where(np.isnan(S2),A,np.maximum(S2,A))
X,Y=np.meshgrid(gx,gy); P=np.stack([X,np.full_like(X,WL),-Y],-1).reshape(-1,3).astype('f4'); D=np.clip(WL-A,-1,4).reshape(-1).astype('f4'); nx=len(gx); idx=np.array([[a,a+1,a+nx+1,a,a+nx+1,a+nx] for j in range(len(gy)-1) for a in range(j*nx,j*nx+nx-1)],'u4')
J['water']=dict(p=add(P),n=len(P),d=add(D),i=add(idx),ni=idx.size)
near=s[(abs(s[:,0])<.35)&(abs(s[:,1])<.35)]; ns=h[(abs(h[:,0])<.4)&(abs(h[:,1])<.4)]; J['ground']=float(np.median(ns[:,2])); print('ground',J['ground'])
t=Image.open('/tmp/ph3/coast_sand_01/Diffuse.jpg').convert('RGB').resize((1024,1024)); t.save(O+'sandtile.jpg',quality=92); J['mean']=round(float(np.asarray(t).mean()/255),3)
import subprocess; J['mist']=[float(x) for x in (sys.argv[2] if len(sys.argv)>2 else '.62,.655,.69').split(',')]
open(O+'cove.bin','wb').write(B); json.dump(J,open(O+'cove.json','w')); print('bytes',len(B),'tris',sum(p['n'] for p in J['parts'])//3)

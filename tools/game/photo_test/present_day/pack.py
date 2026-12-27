import numpy as np,json,os,sys
from PIL import Image
import ctypes as C,glob; from scipy.ndimage import distance_transform_edt as edt, zoom
src=open('/tmp/w12/shapes.py').read().split('\n'); i=[k for k,l in enumerate(src) if l.startswith('def dn')][0]; j=i+1
while src[j].startswith('    '): j+=1
exec('\n'.join(src[i:j]))
GAIN=dict(cars=2.6)
O='/tmp/w16/city/'; B=[]; off=0; J=dict(parts=[],range=4.0); px=0
def add(a):
    global off; b=a.tobytes(); o=off; B.append(b); off+=len(b); return o
for f in sorted(glob.glob('/tmp/w16/b_*.npz')):
    n=os.path.basename(f)[2:-4]; d=np.load(f); c=f'/tmp/w16/c_{n}.npy'
    if not os.path.exists(c) or os.path.getmtime(c)<os.path.getmtime(f):
        L=d['light'].astype('f4'); L=dn(L,L.sum(-1)>1e-5); q=d['col'].astype('f4'); g=d['glow'].astype('f4'); y,x=edt(~((q.sum(-1)+g.sum(-1))>1e-4),return_distances=False,return_indices=True); q=q[y,x]; g=g[y,x]
        if L.shape!=q.shape: L=zoom(L,(q.shape[0]/L.shape[0],q.shape[1]/L.shape[1],1),order=1)
        np.save(c,(L*q+g).astype('f2'))
    t=np.load(c).astype('f4')*GAIN.get(n,1)
    if n=='cars': t=t.mean(-1,keepdims=True)*np.array([1.02,1,.97],'f4')*1.0+0*t
    Image.fromarray((np.sqrt(np.clip(t/4,0,1))[::-1]*255+np.random.rand(*t.shape[:2],1)).clip(0,255).astype('u1')).save(O+n+'.webp',quality=97,method=2); px+=t.shape[0]*t.shape[1]
    p=d['p'].astype('f4'); P=np.stack([p[:,0],p[:,2],-p[:,1]],-1).astype('f4'); J['parts'].append(dict(name=n,n=len(P),p=add(P),uv=add(d['uv'].astype('f4')))); print(n,len(P)//3,t.shape,np.percentile(t,(5,50,95,99.5)).round(3))
a='/tmp/w16/a/'
for k,(src,z) in dict(asp=('asphalt_04/Diffuse.jpg',1024),aspn=('asphalt_04/nor_gl.jpg',1024),pav=('concrete_pavers_02/Diffuse.jpg',1024)).items():
    im=Image.open(a+src).convert('RGB').resize((z,z)); 
    if k!='aspn': J['m_'+k]=float((np.asarray(im)/255.).mean())
    im.save(O+k+'.jpg',quality=92)
if not os.path.exists(O+'sky.webp'):
    import subprocess; subprocess.run(['/tmp/env/bpy45/bin/python','-c',"import bpy,numpy as np;i=bpy.data.images.load('/tmp/w16/a/festival_island_dusk.hdr');w,h=i.size;a=np.empty(w*h*4,np.float32);i.pixels.foreach_get(a);np.save('/tmp/w16/sky.npy',a.reshape(h,w,4)[...,:3].astype('f2'))"]); s=np.load('/tmp/w16/sky.npy').astype('f4'); s=s[:, :]; k=s.shape[1]//2048 or 1; s=s[:s.shape[0]//k*k,:s.shape[1]//k*k].reshape(s.shape[0]//k,k,s.shape[1]//k,k,3).mean((1,3)); Image.fromarray((np.sqrt(np.clip(s*.17/4,0,1))[::-1]*255+np.random.rand(s.shape[0],s.shape[1],1)).clip(0,255).astype('u1')).save(O+'sky.webp',quality=99)
open(O+'city.bin','wb').write(b''.join(B)); json.dump(J,open(O+'city.json','w')); print('tris',sum(p['n'] for p in J['parts'])//3,'pixels M',px/1e6)

# cloth_tex.py IN.npz OUT.npz gain sat blur nap : calms the sculptor's fingerprint ripples in the bump picture, adds a fine wool nap, sets the dye
import sys,io,numpy as np; from PIL import Image; from scipy.ndimage import gaussian_filter as G
d=dict(np.load(sys.argv[1])); g,s,bl,nap=map(float,sys.argv[3:7]); im=lambda k:Image.open(io.BytesIO(d[k].tobytes())).convert('RGB')
c=np.asarray(im('col').resize((2048,2048),Image.LANCZOS),'f4')/255; l=c.mean(2,keepdims=True); c=(l+(c-l)*s)*g
rng=np.random.default_rng(3); h=G(rng.standard_normal((2048,2048)).astype('f4'),1.1,mode='wrap'); h2=G(rng.standard_normal((2048,2048)).astype('f4'),(.7,2.2),mode='wrap'); h=h/h.std()+h2/h2.std()*.7
c*=1+.10*nap*h[...,None]
n=np.asarray(im('nrm').resize((2048,2048),Image.LANCZOS),'f4')/127.5-1; m=(abs(n).sum(2)>.05).astype('f4'); w=G(m,bl)+1e-4; n=np.stack([G(n[...,i]*m,bl)/w for i in range(3)],2)
n[...,0]-=np.gradient(h,axis=1)*.10*nap; n[...,1]+=np.gradient(h,axis=0)*.10*nap; n/=np.linalg.norm(n,axis=2,keepdims=True)+1e-6
def e(a): o=io.BytesIO(); Image.fromarray((a.clip(0,1)*255).astype('u1')).save(o,'PNG',compress_level=1); return np.frombuffer(o.getvalue(),'u1')
d['col']=e(c); d['nrm']=e(n*.5+.5); np.savez(sys.argv[2],**d); print('mean colour',c[m>0].mean(0)*255)

# rock somebody has cut with a pick: facets, chips, cracks. Made from numbers, tiles in both directions, no direction of its own. python3 lab/first/m50/hewn.py
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
N=1024; rng=np.random.default_rng(54); yy,xx=np.mgrid[0:N,0:N]/N
def fbm(beta,lo,hi):
    f=np.fft.fftfreq(N)*N; r=np.hypot(f[:,None],f[None,:]); a=np.where((r>=lo)&(r<=hi),1/np.maximum(r,1)**beta,0); z=np.fft.ifft2(np.fft.fft2(rng.normal(size=(N,N)))*a).real; return (z-z.mean())/z.std()
def warp(k): return (xx+0.02*k*fbm(1.8,1,40))%1,(yy+0.02*k*fbm(1.8,1,40))%1
def facets(n,tilt,k):
    p=rng.random((n,2)); P=np.concatenate([p+[i,j] for i in(-1,0,1) for j in(-1,0,1)]); t=cKDTree(P); x,y=warp(k); q=np.stack([x.ravel(),y.ravel()],1); d,i=t.query(q,k=2); g=rng.normal(size=(n,2))*tilt; h0=rng.normal(size=n)*0.4; c=i[:,0]%n; v=q-P[i[:,0]]; h=h0[c]*tilt*0.12+(v*g[c]).sum(1); return h.reshape(N,N),(d[:,1]-d[:,0]).reshape(N,N),rng.random(n)[c].reshape(N,N)
h1,e1,c1=facets(46,1.0,1.0); h2,e2,c2=facets(330,1.5,0.6); h3,e3,c3=facets(2600,1.6,0.3)
H=h1*1.0+h2*0.75+h3*0.45+0.006*fbm(1.3,4,300)+0.0016*fbm(0.5,60,500); H-=0.016*np.exp(-e1/0.004)
S=N*0.30; w=lambda a,ax:(np.roll(a,-1,ax)-np.roll(a,1,ax))/2; Hs=gaussian_filter(H,0.8,mode='wrap'); nx,ny=-w(Hs,1)*S,w(Hs,0)*S; L=np.sqrt(nx**2+ny**2+1); nm=np.stack([nx/L,ny/L,1/L],2); Image.fromarray(((nm*0.5+0.5)*255).astype('uint8')).resize((768,768),3).save('public/first/m50/hewn_n.webp',quality=72)
cav=gaussian_filter(H,9,mode='wrap')-H; cav=np.tanh(cav/0.07); tone=0.47+0.05*(c1-0.5)+0.035*(c2-0.5)+0.012*(c3-0.5)+0.05*fbm(1.3,2,160)+0.030*fbm(0.3,80,500)-0.10*cav-0.14*np.exp(-e1/0.0035); warm=0.5+0.5*np.tanh(fbm(1.9,1,20)); A=np.array([0.98,0.99,1.02]);B=np.array([1.08,0.99,0.87]); col=tone[...,None]*(A*(1-warm[...,None])+B*warm[...,None])
Image.fromarray((np.clip(col,0.05,0.95)*255).astype('uint8')).resize((768,768),3).save('public/first/m50/hewn_d.webp',quality=82)

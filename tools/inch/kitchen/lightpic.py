# lightpic.py OUTDIR hour OUT.png [weight of the sky, of sun or lamp] : cleans the grain with neighbours of the same piece, fills the edges, stores cube root / K
import numpy as np,sys,json;from PIL import Image;from scipy.ndimage import distance_transform_edt as D,uniform_filter as U
d=np.load(f'{sys.argv[1]}/{sys.argv[2]}.npz');ws,wl=[float(v) for v in(sys.argv[4:6] or(1,1))];a=d['sky'].astype('f4')*ws+d['lamp'].astype('f4')*wl;m=d['alpha'];n=a.shape[0]
def fill(a,m): i=D(~m,return_distances=False,return_indices=True);return a[tuple(i)]
l=np.log1p(np.maximum(a,0)*8);l[~m]=0
def J(l,m,r,eps):   # guided filter on itself, only inside the piece
    w=U(m.astype('f4'),r)+1e-6;out=np.empty_like(l);g=l.mean(-1);mu=U(g*m,r)/w;va=np.maximum(U(g*g*m,r)/w-mu*mu,0);A=va/(va+eps);
    A=U(A*m,r)/w
    for c in range(3): x=U(l[...,c]*m,r)/w;out[...,c]=np.where(m,A*l[...,c]+(1-A)*x,0)
    return out
l=J(l,m,5,.012);l=J(l,m,3,.004)
a=np.expm1(l)/8;a=fill(a,m);K=float(np.percentile(a[m],99.8));v=np.clip(a/K,0,1)**(1/3);v+=np.random.default_rng(1).uniform(-.5,.5,v.shape)/255
Image.fromarray((np.clip(v,0,1)*255+.5).astype('u1')[::-1]).save(sys.argv[3]);print(sys.argv[2],'K',round(K,3),'middle',np.median(a[m],0).round(3));json.dump(dict(k=K),open(sys.argv[3][:-4]+'.json','w'))

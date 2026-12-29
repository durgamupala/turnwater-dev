# lightpic.py OUTDIR hour OUT.png [weight of the sky, of sun or lamp] : cleans the grain with neighbours of the same piece, fills the edges, stores cube root / K
import numpy as np,sys,json;from PIL import Image;from scipy.ndimage import distance_transform_edt as D,uniform_filter as U
d=np.load(f'{sys.argv[1]}/{sys.argv[2]}.npz');ws,wl=[float(v) for v in(sys.argv[4:6] or(1,1))];a=d['sky'].astype('f4')*ws+d['lamp'].astype('f4')*wl;m=d['alpha'];n=a.shape[0]
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from denoise import clean,fill
from scipy.ndimage import binary_erosion
a=np.nan_to_num(a)
a=np.minimum(a,np.percentile(a[m].mean(1),99.95)*1.5);a=np.maximum(clean(fill(a,m)),0)
# a point on the rim of a piece half lies inside the neighbouring piece and came out dark: a fine line where two flat pieces meet. After the cleaning (never before: doubled points look like a pattern to it) the two outer points take the light of the third
inn=binary_erosion(m,iterations=2);dd,(iy,ix)=D(~inn,return_indices=True);rim=m&~inn&(dd<=2.9);a[rim]=a[iy,ix][rim]
a=fill(a,m);K=float(np.percentile(a[m],99.8));v=np.clip(a/K,0,1)**(1/3);v+=np.random.default_rng(1).uniform(-.5,.5,v.shape)/255
wf=f'{sys.argv[1]}/wear.npy';w=np.load(wf).astype('f4')[...,None] if os.path.exists(wf) else np.full((n,n,1),.5,'f4')
Image.fromarray((np.clip(np.concatenate([v,w],-1),0,1)*255+.5).astype('u1')[::-1],'RGBA').save(sys.argv[3]);print(sys.argv[2],'K',round(K,3),'middle',np.median(a[m],0).round(3));json.dump(dict(k=K),open(sys.argv[3][:-4]+'.json','w'))

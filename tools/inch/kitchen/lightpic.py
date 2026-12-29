# lightpic.py OUTDIR hour OUT.png [weight of the sky, of sun or lamp] : cleans the grain with neighbours of the same piece, fills the edges, stores cube root / K
import numpy as np,sys,json;from PIL import Image;from scipy.ndimage import distance_transform_edt as D,uniform_filter as U
d=np.load(f'{sys.argv[1]}/{sys.argv[2]}.npz');ws,wl=[float(v) for v in(sys.argv[4:6] or(1,1))];a=d['sky'].astype('f4')*ws+d['lamp'].astype('f4')*wl;m=d['alpha'];n=a.shape[0]
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));from denoise import clean,fill
from scipy.ndimage import binary_erosion
a=np.nan_to_num(a)
a=np.minimum(a,np.percentile(a[m].mean(1),99.95)*1.5);a=np.maximum(clean(fill(a,m)),0)
# where light comes only now and then the grain is stronger than the light (its spread is several times its mean), and each board was cleaned alone: there all points that look the same way share what falls within a few centimetres
pf=f'{sys.argv[1]}/wear_pos.npz'
if os.path.exists(pf):
    from scipy.ndimage import gaussian_filter as GF
    z=np.load(pf);P,Q=z['P'],z['Q'];raw=np.nan_to_num(d['sky'].astype('f4')*ws+d['lamp'].astype('f4')*wl);raw=np.minimum(raw,np.percentile(raw[m].mean(1),99.5));E=np.abs(Q).max(-1)>120
    for ax in range(3):
        for sg in(1,-1):
            k=m&E&(np.sign(Q[...,ax])==sg)&(np.abs(Q[...,ax])>120)
            if not k.any(): continue
            o=[i for i in range(3) if i!=ax];p=P[k];lay=np.round(p[:,ax]/.012).astype(int);u=np.round(p[:,o]/.025).astype(int);u-=u.min(0);lay-=lay.min();sh=(lay.max()+1,u[:,0].max()+1,u[:,1].max()+1);at=np.ravel_multi_index((lay,u[:,0],u[:,1]),sh);n_=int(np.prod(sh))
            c=np.stack([np.bincount(at,raw[k][:,i],n_) for i in range(3)],-1).reshape(*sh,3);w_=np.bincount(at,minlength=n_).reshape(sh).astype('f8');c=GF(c,(0,1.6,1.6,0));w_=GF(w_,(0,1.6,1.6));q=(c/np.maximum(w_,1e-6)[...,None]).reshape(-1,3)[at];v2=GF(np.bincount(at,raw[k].mean(1)**2,n_).reshape(sh),(0,1.6,1.6))/np.maximum(w_,1e-6);cv=np.sqrt(np.maximum(v2.reshape(-1)[at]/np.maximum(q.mean(1),1e-9)**2-1,0));lk=a[k].mean(1);ref=None
            for _ in range(3):  # what lies hidden behind or under something does not vote
                g_=np.ones(len(lk)) if ref is None else (lk>.45*ref).astype('f8');den=np.maximum(GF(np.bincount(at,g_,n_).reshape(sh),(0,1.4,1.4)),1e-6);qa=(np.stack([GF(np.bincount(at,a[k][:,i]*g_,n_).reshape(sh),(0,1.4,1.4)) for i in range(3)],-1)/den[...,None]).reshape(-1,3)[at];ref=qa.mean(1)
            st=lambda x,lo,hi:(lambda y:y*y*(3-2*y))(np.clip((x-lo)/(hi-lo),0,1));r_=np.abs(a[k].mean(1)-qa.mean(1))/np.maximum(qa.mean(1),1e-9)
            t=(st(cv,.6,1.0)*(1-st(r_,.6,1.1)))[:,None]*(w_.reshape(-1)[at]>6)[:,None];a[k]=a[k]*(1-t)+qa*t;print('pooled',ax,sg,float(t.mean()),'spread',np.percentile(cv,[10,50,90]).round(2))
from scipy.ndimage import median_filter as MF
md=np.stack([MF(a[...,i],5) for i in range(3)],-1);sp=m&(a.mean(-1)>1.9*np.maximum(md.mean(-1),1e-6))&(md.mean(-1)>0);a[sp]=md[sp]  # single bright grains
# a point on the rim of a piece half lies inside the neighbouring piece and came out dark: a fine line where two flat pieces meet. After the cleaning (never before: doubled points look like a pattern to it) the two outer points take the light of the third
inn=binary_erosion(m,iterations=2);dd,(iy,ix)=D(~inn,return_indices=True);rim=m&~inn&(dd<=2.9);a[rim]=a[iy,ix][rim]
a=fill(a,m);K=float(np.percentile(a[m],99.8));v=np.clip(a/K,0,1)**(1/3);v+=np.random.default_rng(1).uniform(-.5,.5,v.shape)/255
wf=f'{sys.argv[1]}/wear.npy';w=np.load(wf).astype('f4')[...,None] if os.path.exists(wf) else np.full((n,n,1),.5,'f4')
Image.fromarray((np.clip(np.concatenate([v,w],-1),0,1)*255+.5).astype('u1')[::-1],'RGBA').save(sys.argv[3]);print(sys.argv[2],'K',round(K,3),'middle',np.median(a[m],0).round(3));json.dump(dict(k=K),open(sys.argv[3][:-4]+'.json','w'))

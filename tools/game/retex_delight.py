# retex_delight.py gen.png shade.png base.png out.png : redrawn 2x2 grid / the known light on a white copy of the model = albedo grid
import sys, numpy as np
from PIL import Image, ImageFilter
g,s,b=(Image.open(p).convert('RGB') for p in sys.argv[1:4]); W=s.size
G=np.asarray(g.resize(W,Image.LANCZOS),float)/255; S=np.asarray(s,float)/255; B=np.asarray(b,float)/255
bg=np.abs(S-S[2,2]).max(-1)<.004; L=lambda x:np.power(x,2.2); sh=L(S)@[.2126,.7152,.0722]; m=~bg
k=np.clip(sh/np.percentile(sh[m],80),.3,1.3)[...,None]; A=L(np.clip(G,0,1))/k**.7
# scene units: the picture we sent (beauty) against the true albedo of the same pixels (base) gives the exposure of that picture
Y=np.asarray(Image.open(sys.argv[2].replace('_shade','_beauty')).convert('RGB'),float)/255; w=[.2126,.7152,.0722]
q=(L(B)[m]@w).mean()/((L(Y)/k**.7)[m]@w).mean(); print('exposure x%.2f'%q)
# the image model shifts things by a few pixels: fit shift + scale per view so its outline sits on the model's, then keep the overlap only
h=W[0]//2; J=np.clip(A,0,1); keepm=np.zeros(W[::-1],bool)
def mask(v):
    e=np.concatenate([v[:6].reshape(-1,3),v[:,:6].reshape(-1,3),v[:,-6:].reshape(-1,3)]); x=np.linspace(-1,1,h); c0=np.median(e,0)
    return np.abs(v-c0).max(-1)>.085
for vy in (0,1):
    for vx in (0,1):
        sl=(slice(vy*h,vy*h+h),slice(vx*h,vx*h+h)); t=m[sl]; v=G[sl]; gm=mask(v); best=(-1,)
        small=lambda a:a[::4,::4]
        for sc in (.97,.985,1,1.015,1.03):
            for dy in range(-12,13,3):
                for dx in range(-12,13,3):
                    yy=np.clip(((np.arange(0,h,4)-h/2)/sc+h/2-dy).astype(int),0,h-1); xx=np.clip(((np.arange(0,h,4)-h/2)/sc+h/2-dx).astype(int),0,h-1); w0=gm[np.ix_(yy,xx)]; t0=t[::4,::4]; iou=(w0&t0).sum()/(w0|t0).sum()
                    if iou>best[0]: best=(iou,sc,dy,dx)
        iou,sc,dy,dx=best; yy=np.clip(((np.arange(h)-h/2)/sc+h/2-dy).round().astype(int),0,h-1); xx=np.clip(((np.arange(h)-h/2)/sc+h/2-dx).round().astype(int),0,h-1); print('view',vy*2+vx,'outline IoU %.3f scale %.3f shift %d %d'%best)
        ix=np.ix_(yy,xx); J[sl]=np.clip((L(v[ix])/k[sl]**.7)*q,0,1); keepm[sl]=gm[ix]&t
bg=~keepm; A=J
# the view transform crushes dark albedo: hold the mean brightness within 15 % of the old texture's
z=(A[keepm]@w).mean()/(L(B)[keepm]@w).mean(); A=A*np.clip(1,.85/z,1.15/z); print('brightness vs old x%.2f -> x%.2f'%(z,np.clip(z,.85,1.15)))
I=np.uint8(np.clip(A,0,1)**(1/2.2)*255); w=(~np.asarray(Image.fromarray(np.uint8(bg)*255).filter(ImageFilter.MaxFilter(5)),bool)).astype(float)[...,None]; X=I*w; Wt=w.copy()
def box(a,r):
    for ax in (0,1):
        n=a.shape[ax]; c=np.concatenate([np.zeros_like(a.take([0],ax)),a.cumsum(ax)],ax); i=np.arange(n); a=c.take(np.minimum(i+r+1,n),ax)-c.take(np.maximum(i-r,0),ax)
    return a/(2*r+1)**2
for r in (2,4,8,16):
    x,y=box(X,r),box(Wt,r); fill=(Wt<.5)&(y>.01); X=np.where(fill,x/np.maximum(y,1e-3),X); Wt=np.where(fill,1,Wt)
Image.fromarray(np.uint8(np.where(Wt>.5,X,I))).save(sys.argv[4])

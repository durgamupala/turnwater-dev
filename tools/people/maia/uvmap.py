import numpy as np, cv2
def posmap(uv,F,S,*attrs):
    """uv (n,2) v down 0..1, F (m,3); each attr (n,k) -> (S,S,k) and the mask of filled texels, one texel of margin"""
    P=uv*S-.5; out=[np.zeros((S,S,a.shape[1]),'f4') for a in attrs]; hit=np.zeros((S,S),bool)
    for f in F:
        p=P[f]; lo=np.maximum(np.floor(p.min(0)).astype(int)-1,0); hi=np.minimum(np.ceil(p.max(0)).astype(int)+2,S); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-9 or (hi<=lo).any(): continue
        gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; c=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D
        inn=(b>=-1e-3)&(c>=-1e-3)&(b+c<=1.001); near=(b>-.35)&(c>-.35)&(b+c<1.35)&~hit[gy,gx]; m=inn|near; o=np.stack([1-b-c,b,c],-1)[m]; y,x=gy[m],gx[m]
        for a,r in zip(attrs,out): r[y,x]=o@a[f]
        hit[gy[inn],gx[inn]]=True; 
    fill=out[0].any(-1); return out,hit|fill
def bleed(im,m,n=24):
    im=im.astype('f4').copy(); m=m.copy(); k=np.ones((3,3),'f4')
    for _ in range(n):
        w=cv2.filter2D(m.astype('f4'),-1,k,borderType=0); s=cv2.filter2D(im*m[...,None],-1,k,borderType=0); e=(~m)&(w>0); im[e]=(s[e].T/w[e]).T; m|=e
    return im,m
def islands(n,Q):
    p=np.arange(n)
    def f(i):
        while p[i]!=i: p[i]=p[p[i]]; i=p[i]
        return i
    for q in Q:
        a=f(q[0])
        for b in q[1:]: p[f(b)]=a
    return np.array([f(i) for i in range(n)])

"""wide floorboards for the house: single boards cut out of our own generated photographs (wf0..2), laid into one tile that joins on all sides (11 boards = 2.1 m)"""
from PIL import Image, ImageFilter; import numpy as np, random, sys
R=random.Random(5); N=1024; K=N/500
L={'wf0':[(45,-22),(100,62),(163,133),(218,210),(276,282),(330,353),(385,425),(440,495)],'wf1':[(57,0),(110,53),(157,122),(203,187),(250,250),(297,316),(345,385),(390,450)],'wf2':[(51,30),(110,92),(167,156),(223,220),(278,282),(335,342),(390,407),(447,464)]}
B=[]; h=93
for f,l in L.items():
    i=Image.open(f+'.png').convert('RGB')
    for (a,b),(c,d) in zip(l,l[1:]):
        if min(a,b)<0: continue
        q=(a*K+7,0,b*K+7,N,d*K-7,N,c*K-7,0); s=i.transform((h,N),Image.QUAD,q,Image.BICUBIC); s=np.asarray(s).astype(np.float32).transpose(1,0,2)  # h x N x 3
        g=np.asarray(Image.fromarray(s.astype('uint8')).resize((20,3),Image.BOX).filter(ImageFilter.GaussianBlur(1.5)).resize((N,h),Image.BICUBIC)).astype(np.float32); B.append(s/np.maximum(g,1))
print(len(B),'boards'); col=np.zeros((N,N,3),np.float32); hei=np.zeros((N,N),np.float32); T=np.array([112,94,75],np.float32)
yy=[round(k*N/11) for k in range(12)]
rs=np.random.RandomState(3); fib=rs.rand(N,N).astype(np.float32); fib=np.asarray(Image.fromarray((fib*255).astype('uint8')).resize((40,N)).resize((N,N),Image.BICUBIC)).astype(np.float32)/255-.5   # long fibres, dirt rubbed into them
for r in range(11):
    y0,y1=yy[r],yy[r+1]; o=R.randrange(N); whole=r in (0,3,4,7,9); 
    for x0,n in ((o,N),):   # long boards: at most one joint in 2.1 m, none in half of the rows
        b=R.choice(B)[:, :n]; 
        if R.random()<.5: b=b[::-1]
        if R.random()<.5: b=b[:,::-1]
        b=b[np.linspace(0,h-1,y1-y0).astype(int)]; g=b.mean(2,keepdims=True); g=1+(g-1)*2.6; tone=R.uniform(.88,1.10); warm=R.uniform(-.03,.03); c=T*tone*np.array([1+warm,1,1-warm])*np.clip(g,.35,1.6); H=np.clip(g[...,0],.6,1.2)*.5
        if whole: k=160; t=np.linspace(0,1,k)[None,:,None]; c=c.copy(); c[:,-k:]=c[:,-k:]*(1-t)+c[:,:k][:,::-1]*t; H=H.copy(); H[:,-k:]=H[:,-k:]*(1-t[...,0])+H[:,:k][:,::-1]*t[...,0]
        e=np.minimum(np.arange(y1-y0),np.arange(y1-y0)[::-1])[:,None].astype(np.float32); ex=np.minimum(np.arange(n),np.arange(n)[::-1])[None].astype(np.float32)+(99 if whole else 0); gap=1.0+1.1*np.interp(np.arange(n),np.linspace(0,n,9),np.random.RandomState(r).rand(9))[None]; w=np.minimum(e/gap,1)*np.minimum((ex+.6)/1.6,1); soft=np.minimum(e/7,1)*.16+.84
        c=c*(0.16+.84*w)[...,None]*soft[...,None]; H=H*w+np.minimum(e/5,1)*.3
        for nx in ((R.randrange(200,800),) if whole else (14+R.randrange(6),n-15-R.randrange(6))):
            for ny in (20,y1-y0-21): Y,X=np.ogrid[:y1-y0,:n]; d=np.hypot(Y-ny,X-nx); c*=(1-.55*np.clip(2.4-d,0,1))[...,None]; c*=(1-.18*np.clip(1-d/11,0,1))[...,None]; H=H-.2*np.clip(2.4-d,0,1)
        xs=(x0+np.arange(n))%N; col[y0:y1,xs]=c; hei[y0:y1,xs]=H
col*=(1+fib*.34)[...,None]
Z=np.pad(hei,2,mode='wrap'); dx=(Z[2:-2,3:-1]-Z[2:-2,1:-3])*2.2; dy=(Z[3:-1,2:-2]-Z[1:-3,2:-2])*2.2; nz=1/np.sqrt(1+dx*dx+dy*dy); nor=np.stack([-dx*nz,dy*nz,nz],2)*.5+.5
O=sys.argv[1]; Image.fromarray(np.clip(col,0,255).astype('uint8')).save(O+'/floor_d.webp',quality=88); Image.fromarray((np.clip(nor,0,1)*255).astype('uint8')).save(O+'/floor_n.webp',quality=90)

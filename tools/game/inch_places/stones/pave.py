# pave.py: cuts single stones out of five scanned pavings (Poly Haven, CC0) and lays them anew, row by row, on a bed of earth.
# Out: pave_d (colour, height in alpha) and pave_n (slopes), one tile = 5.4 m, wraps both ways. No stone lies beside its own copy.
import numpy as np, sys
from PIL import Image
from scipy import ndimage as nd
from scipy.spatial import ConvexHull
from PIL import ImageDraw
rng=np.random.default_rng(27); N=2048; SIZE=5.4; PX=N/SIZE; ROW=SIZE/29      # 29 rows, 18.6 cm
def lin(a): return (a/255.)**2.2
def load(n,m,g=False): return np.asarray(Image.open(f'/tmp/ph3/{n}/{m}.jpg').convert('L' if g else 'RGB').resize((1024,1024),Image.LANCZOS),np.float32)
stones=[]
for n,most in (('cobblestone_floor_03',60),('cobblestone_05',50),('cobblestone_floor_07',50),('cobblestone_floor_08',26),('cobblestone_square',50)):
    c=lin(load(n,'Diffuse')); h=load(n,'Displacement',True)/255.; k={'cobblestone_floor_03':7,'cobblestone_05':7,'cobblestone_floor_07':6,'cobblestone_floor_08':9,'cobblestone_square':12}[n]; s=1024/k
    H=np.tile(h,(2,2)); loc=nd.gaussian_filter(H,s*.42); d=nd.gaussian_filter(H,1.5)-loc; m=d>.012; m=nd.binary_opening(m,iterations=int(s*.07)); m=nd.binary_dilation(m,iterations=max(1,int(s*.015))); m=nd.binary_fill_holes(m); L,q=nd.label(m); C=np.tile(c,(2,2,1)); got=0
    for i,b in enumerate(nd.find_objects(L)):
        hh,ww=b[0].stop-b[0].start,b[1].stop-b[1].start
        if b[0].start<8 or b[1].start<8 or b[0].stop>2040 or b[1].stop>2040 or b[0].start>=1024+8 or b[1].start>=1024+8: continue
        if not(.55*s<hh<1.35*s and .5*s<ww<1.9*s): continue
        M=L[b]==i+1
        p=np.argwhere(M); v=p[ConvexHull(p).vertices]; I=Image.new('L',(M.shape[1],M.shape[0])); ImageDraw.Draw(I).polygon([(int(x),int(y)) for y,x in v],fill=1); U=np.asarray(I)>0
        if M.sum()<.925*U.sum() or U.mean()<.76: continue   # a bite out of it: two stones, or one with moss on it
        M=U
        r=int(s*.07); S=(slice(b[0].start-r,b[0].stop+r),slice(b[1].start-r,b[1].stop+r)); M=np.pad(M,r); 
        if M.shape!=H[S].shape: continue
        col=C[S].copy(); mean=col[M].mean(0); stones.append(dict(c=col,m=M,h=H[S]-np.percentile(H[S][~M],30) if (~M).any() else H[S],mean=mean,src=n,w=ww/hh,hh=hh)); got+=1
        if got>=most: break
    print(n,got)
def fit(st,hp,wp,fl):
    c,m,h=st['c'],st['m'].astype('f4'),st['h']
    if fl&1: c,m,h=c[:,::-1],m[:,::-1],h[:,::-1]
    if fl&2: c,m,h=c[::-1],m[::-1],h[::-1]
    f=lambda a:np.asarray(Image.fromarray(a.astype('f4')).resize((wp,hp),Image.BOX if a.shape[0]>hp*1.5 else Image.BICUBIC))
    return np.stack([f(c[...,i]) for i in range(3)],-1),np.clip(f(m),0,1),f(h)
# the bed: earth and sand between the stones
e=lin(np.asarray(Image.open('/tmp/ph3/coast_sand_01/Diffuse.jpg').convert('RGB').resize((1024,1024)),'f4')); e=np.tile(e,(2,2,1)); el=e.mean(-1,keepdims=True); e=.055*np.array([1.12,1.,.80])*(el/el.mean())**1.5; 
slow=nd.gaussian_filter(rng.random((N,N)),(60,60),mode='wrap'); slow=(slow-slow.mean())/slow.std(); mid=nd.gaussian_filter(rng.random((N,N)),14,mode='wrap'); mid=(mid-mid.mean())/mid.std(); fin=nd.gaussian_filter(rng.random((N,N)),1.1,mode='wrap'); fin=(fin-fin.mean())/fin.std()
moss=np.clip((slow+.7*mid-1.25)*.9,0,1)[...,None]; e=e*(1-moss)+moss*np.array([.050,.054,.026])*(1+.35*fin[...,None])
col=e.copy(); hgt=.10+.02*mid+.012*fin; ids=-np.ones((N,N),int); near={}
wob=[nd.gaussian_filter1d(rng.normal(size=N),150,mode='wrap')*48 for _ in range(29)]
last=[]; cnt=0
for r in range(29):
    y0=r*N/29; x=rng.uniform(0,60); x0=x; row=[]
    while x<x0+N-6:
        for _ in range(60):
            k=int(rng.integers(len(stones)))
            if k not in row[-9:] and k not in last: break
        st=stones[k]; hm=ROW*PX*rng.uniform(.93,1.03); w=np.clip(st['w'],.75,1.75)*hm*rng.uniform(.94,1.08); rem=x0+N-x
        if rem<w*1.5: w=rem if rem>.62*hm and rem<1.9*hm else min(w,rem)
        gap=rng.uniform(.0,2.5); f=st['m'].shape[0]/st['hh']; hp=max(8,int(round((hm-1.5)*f))); wp=max(8,int(round((w-gap)*st['m'].shape[1]/(st['w']*st['hh'])))) 
        c,m,h=fit(st,hp,wp,int(rng.integers(4))); cx=x+w/2; yy=int(round(y0+ROW*PX/2+wob[r][int(cx)%N]+rng.normal()*1.2-hp/2)); xx=int(round(cx-wp/2)); Y=(np.arange(yy,yy+hp)%N)[:,None]; X=(np.arange(xx,xx+wp)%N)[None]
        a=np.clip(nd.gaussian_filter(m,1.0)*1.7-.35,0,1); mean=(c*m[...,None]).sum((0,1))/m.sum(); l=mean@[.3,.6,.1]; tgt=np.array([1.04,1.,.90])*(.115*np.exp(rng.normal()*.17)); tint=mean/l; tgt=tgt*(tint**.5); c=c/mean*tgt; 
        up=rng.normal()*.05; hh=np.clip(.52+up+(h-(h*m).sum()/m.sum())*1.1,.2,1); A=a[...,None]; old=col[Y,X]; col[Y,X]=old*(1-A)+c*A; hgt[Y,X]=hgt[Y,X]*(1-a)+hh*a; x+=w; row.append(k); cnt+=1
    last=row
print('stones laid',cnt,'of',len(stones))
# touching shade in the joints, from the laid height itself
occ=np.clip((nd.gaussian_filter(hgt,5,mode='wrap')-hgt)*2.4,0,1); occ2=np.clip((nd.gaussian_filter(hgt,14,mode='wrap')-hgt)*1.6,0,1); col*=(1-.62*np.maximum(occ,occ2))[...,None]
l=col@np.array([.3,.6,.1]); print('mean',col.mean((0,1)),'lum',l.mean())
np.savez('/tmp/w15/pave.npz',mean=col.mean((0,1)))
out=np.clip(col/.36,0,1)**(1/2.2); Image.fromarray((np.dstack([out,np.clip(hgt,0,1)])*255+.5).astype('u1'),'RGBA').save('/tmp/w15/pave_d.png')
g=nd.gaussian_filter(hgt,.7,mode='wrap')*.028*PX; gx=(np.roll(g,-1,1)-np.roll(g,1,1))/2; gy=(np.roll(g,-1,0)-np.roll(g,1,0))/2; grain=(l/np.maximum(nd.gaussian_filter(l,3,mode='wrap'),1e-3)-1); g2=grain*.25; gx+=(np.roll(g2,-1,1)-np.roll(g2,1,1))/2; gy+=(np.roll(g2,-1,0)-np.roll(g2,1,0))/2; q=1/np.sqrt(1+gx*gx+gy*gy)
Image.fromarray(((np.dstack([-gx*q,gy*q,q])*.5+.5)*255+.5).astype('u1')).resize((1024,1024),Image.BOX).save('/tmp/w15/pave_n.png')
v=np.clip(col/.36,0,1)**(1/2.2); Image.fromarray((v*255).astype('u1')).resize((1000,1000),Image.LANCZOS).save('/tmp/w15/pv_a.jpg'); Image.fromarray((v[:760,:760]*255).astype('u1')).save('/tmp/w15/pv_b.jpg')
c=Image.new('RGB',(1770,1000)); c.paste(Image.open('/tmp/w15/pv_a.jpg'),(0,0)); c.paste(Image.open('/tmp/w15/pv_b.jpg'),(1005,0)); c.save('/tmp/w15/pv.jpg',quality=92)
# the slopes keep two channels; the third holds slow noise (damp, washed earth, puddles), read at a much larger scale
f=np.fft.fftfreq(1024)*1024; k=np.hypot(f[:,None],f[None]); k[0,0]=1; s=np.fft.ifft2(np.fft.fft2(rng.normal(size=(1024,1024)))*k**-1.75*(k>1.5)*(k<200)).real; s=(s-s.mean())/s.std()
im=np.asarray(Image.open('/tmp/w15/pave_n.png')).copy(); im[...,2]=np.clip(s*42+128,0,255); Image.fromarray(im).save('/tmp/w15/pave_n.png')

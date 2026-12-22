# Photo-fitted grade for ?real: python3 tools/game/fit_real_lut.py FRAMES_DIR 0.8 -> game/public/look/real_day.bin
# Matches our ?real&realx=g frames (valley, valley2, late, highward .png) to 35 CC0 photos (fit_real_lut_photos.txt, PD12M):
# lightness by quantiles, then chroma and hue per 12 hue sectors in OKLab, 80% strength, baked over the AgX table.
# Paths T and the repo below are the lab's; point them at your own copies.
import numpy as np,sys,glob,json
from PIL import Image
T='/tmp/lab/out/a_frame/tmp/'
R=dict(day='day/3859a73362 day/42cb2dfb52 day/28423b4a18 day/e433c64ab5 day/c24f8f8b6f day/4f46f78e33 day/0ab305f26e day/7e8cfda892 day/e6bb2ed725 day/44d90f166e day/1034ca134c day2/0e6f0aba01 day2/10f5a64830 day2/1542efaac0 day2/3105198695 day2/3f92b9ddaf day2/5370ca4c21 day2/64a12bb917 day2/691f96a229 day2/7d76140ec3 day2/9e305cdc91 day2/a9edd3bd37 day2/ef37f3c5bb day2/fafa7b8c07 day2/a7ad476251'.split(),
 city='city/6caf4a49bf city/85b88d3106 city/90b1a4350b city/6cbed8e08b city/2444ccfedb city/53bc2f7145 city2/160cff0604 city2/cf50da73d6 city2/9b63a95d9a city2/f9bc63f48e'.split())
S=dict(day=['valley','valley2','late'],city=['highward'])
lin=lambda v:np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4); enc=lambda c:np.where(c<=.0031308,12.92*c,1.055*np.maximum(c,1e-9)**(1/2.4)-.055)
M1=np.array([[.4122214708,.5363325363,.0514459929],[.2119034982,.6806995451,.1073969566],[.0883024619,.2817188376,.6299787005]])
M2=np.array([[.2104542553,.793617785,-.0040720468],[1.9779984951,-2.428592205,.4505937099],[.0259040371,.7827717662,-.808675766]])
def lab(s): return np.cbrt(lin(s)@M1.T)@M2.T
def unlab(l): return enc(np.clip((l@np.linalg.inv(M2).T)**3@np.linalg.inv(M1).T,0,1))
def load(p): im=Image.open(p).convert('RGB'); im.thumbnail((320,320)); return lab(np.asarray(im,float).reshape(-1,3)/255)
P={k:[load(T+'refs/'+f+'.jpg') for f in v] for k,v in R.items()}; O={k:[load(T+sys.argv[1]+'/'+f+'.png') for f in v] for k,v in S.items()}
qs=np.linspace(0,1,65); knots=np.linspace(0,1,33)
def Q(a): return np.mean([np.quantile(x[:,0],qs) for x in a],0)
cur=[]
for k in R:
    so,sp=Q(O[k]),Q(P[k]); so[0]=0;sp[0]=0; so=np.append(so,1.);sp=np.append(sp,1.); cur.append(np.interp(knots,np.maximum.accumulate(so+np.arange(len(so))*1e-6),sp))
    print(k,'L quantiles ours',so[[3,16,32,48,61]].round(2),'photo',sp[[3,16,32,48,61]].round(2))
tone=.6*cur[0]+.4*cur[1]; ker=np.exp(-.5*(np.arange(-5,6)/2.2)**2); ker/=ker.sum(); d=tone-knots; tone=knots+np.convolve(np.pad(d,5,mode='edge'),ker,'valid')
s=float(sys.argv[2]) if len(sys.argv)>2 else .8
tone=knots+s*(tone-knots); tone[0]=0; tone[-1]=1; tone=np.maximum.accumulate(tone)
A=np.concatenate(sum(O.values(),[])); B=np.concatenate(sum(P.values(),[])); A2=A.copy(); A2[:,0]=np.interp(A[:,0],knots,tone)
nh=12; H=lambda x:np.arctan2(x[:,2],x[:,1]); C=lambda x:np.hypot(x[:,1],x[:,2])
cs=np.ones(nh); hs=np.zeros(nh); g=np.clip(C(B).mean()/C(A2).mean(),.8,1.6)
for i in range(nh):
    c0=-np.pi+(i+.5)*2*np.pi/nh; w=lambda x:np.exp(-.5*((np.angle(np.exp(1j*(H(x)-c0))))/.35)**2)*(C(x)>.02)
    wa,wb=w(A2),w(B); na=wa.sum()/len(A2); nb=wb.sum()/len(B); conf=min(na,nb)/(min(na,nb)+.03)
    r=((wb*C(B)).sum()/wb.sum())/((wa*C(A2)).sum()/wa.sum()); cs[i]=np.exp(conf*np.log(r)+(1-conf)*np.log(g)*.5)
    dh=np.angle((wb*np.exp(1j*(H(B)-c0))).sum()/wb.sum())-np.angle((wa*np.exp(1j*(H(A2)-c0))).sum()/wa.sum()); hs[i]=conf*dh
cs=1+s*(np.clip(cs,.8,1.7)-1); hs=s*np.clip(hs,-.2,.2)
print('tone',dict(zip(knots[::4].round(2),tone[::4].round(3)))); print('global chroma',g); print('chroma',cs.round(2)); print('hue deg',np.degrees(hs).round(1))
def grade(srgb):
    l=lab(srgb); L=np.interp(l[...,0],knots,tone); h=np.arctan2(l[...,2],l[...,1]); c=np.hypot(l[...,1],l[...,2])
    x=(h+np.pi)/(2*np.pi)*nh-.5; i=np.floor(x).astype(int); f=x-i; f=f*f*(3-2*f); k=lambda a:a[i%nh]*(1-f)+a[(i+1)%nh]*f
    m=np.minimum(1,c/.02); hh=h+k(hs)*m; cc=c*(1+(k(cs)-1)*m)
    roll=np.clip((L-.85)/.15,0,1); cc=cc*(1-.4*roll)
    return unlab(np.stack([L,cc*np.cos(hh),cc*np.sin(hh)],-1))
if __name__=='__main__':
    N=33; h=np.fromfile('/tmp/lab/a_frame/game/public/look/agx_mhc.bin','<f2').astype(float).reshape(-1,3)
    out=lin(grade(enc(np.clip(h,0,1)))); out.astype('<f2').tofile('/tmp/lab/a_frame/game/public/look/real_day.bin')
    for k,v in S.items():
        for f in v: Image.fromarray((grade(np.asarray(Image.open(T+sys.argv[1]+'/'+f+'.png').convert('RGB'),float)/255)*255).round().astype('uint8')).save(T+sys.argv[1]+'/g_'+f+'.png')

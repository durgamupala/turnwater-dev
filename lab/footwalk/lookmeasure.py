import sys,glob,numpy as np
from PIL import Image,ImageFilter
def lab(a):
    a=a/255.;l=np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4);M=np.array([[.4124,.3576,.1805],[.2126,.7152,.0722],[.0193,.1192,.9505]]);x=l@M.T/np.array([.9505,1,1.089]);f=np.where(x>.008856,np.cbrt(x),7.787*x+16/116);return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def m(p):
    im=Image.open(p).convert('RGB').resize((480,812),Image.LANCZOS);L=lab(np.asarray(im,'f8'));l,a,b=[L[...,i] for i in range(3)];C=np.hypot(a,b)
    g=np.asarray(im.convert('L'),'f8');bl=lambda r:np.asarray(im.convert('L').filter(ImageFilter.GaussianBlur(r)),'f8');fine=(g-bl(1.2)).std();mid=(bl(1.2)-bl(6)).std()
    lo=l<np.percentile(l,35);hi=l>np.percentile(l,65)
    return [a.mean(),b.mean(),b.std(),(b<0).mean()*100,((C>8)&(b>abs(a)*.6)&(b>0)).mean()*100,C.mean(),b[lo].mean(),b[hi].mean(),np.percentile(l,2),np.percentile(l,50),np.percentile(l,98),fine,mid]
H='a b bStd blue% yellow% chroma bDark bLight L2 L50 L98 fine mid'.split()
print(' '*26+' '.join(f'{h:>7}' for h in H))
for name,g in [x.split('=') for x in sys.argv[1:]]:
    F=sorted(glob.glob(g)); R=np.array([m(p) for p in F]);print(f'{name:26}'+' '.join(f'{v:7.1f}' for v in np.median(R,0)))

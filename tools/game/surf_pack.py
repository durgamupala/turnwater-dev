# packs 8 Poly Haven CC0 scans into one 512 x 4096 RGBA strip: R albedo ratio (high-passed), G roughness offset, BA normal xy
# first: cd <folder>; python3 surf_fetch.py rough_wood brown_leather rock_surface rusty_metal_02 rough_linen white_plaster_rough_01 blue_metal_plate dirty_concrete ; run from that folder with game/ linked
import numpy as np
from PIL import Image,ImageFilter
L='rough_wood brown_leather rock_surface rusty_metal_02 rough_linen white_plaster_rough_01 blue_metal_plate dirty_concrete'.split()
N=512;out=[]
def wrapblur(a,s):
    f=np.fft.fft2(a);y=np.fft.fftfreq(N)[:,None];x=np.fft.fftfreq(N)[None];return np.fft.ifft2(f*np.exp(-2*(np.pi*s)**2*(x*x+y*y))).real
for i,n in enumerate(L):
    o=lambda s:np.asarray(Image.open(f'{n}_{s}.jpg').convert('RGB').resize((N,N),Image.LANCZOS),float)/255
    d=o('d')**2.2@[.2126,.7152,.0722]; r=o('r')[...,0]; nn=o('n')
    lr=np.log(d+.01); lr-=wrapblur(lr,N/3 if i==7 else N/5); 
    s=lr.std(); lr/= s*3.2; rr=r-r.mean(); rr/=rr.std()*3.2+1e-6
    nx=nn[...,0]*2-1; ny=nn[...,1]*2-1; nx-=nx.mean(); ny-=ny.mean(); k=max(nx.std(),ny.std()); nx/=k*4; ny/=k*4
    print(n,'logstd',round(s,3),'rstd',round(r.std(),3),'nstd',round(k,3))
    out.append(np.stack([lr,rr,nx,ny],-1))
a=(np.clip(np.concatenate(out)*.5+.5,0,1)*255).round().astype('uint8')
a.tofile('game/public/tex/surf/surf.bin')


# Era I re-dye: turns the Peasant outfit atlas (woven cloth) into tanned hide and buckskin, keeping folds and seams.
#   python3 tools/art/hide_tex.py T_Peasant_BaseColor.png OUT.png public/tex/brown_leather_d.webp
import numpy as np, sys
from PIL import Image, ImageFilter
src=sys.argv[1]; out=sys.argv[2]; leather=sys.argv[3]
im=np.asarray(Image.open(src).convert('RGB').resize((2048,2048),Image.LANCZOS)).astype(np.float32)/255
H,W,_=im.shape
mx=im.max(2); mn=im.min(2); sat=(mx-mn)/(mx+1e-4); lum=im@np.array([0.2126,0.7152,0.0722])
L=np.asarray(Image.open(leather).convert('L').resize((512,512)),np.float32)/255
det=np.tile(L,(H//512,W//512)); det=(det-det.mean())/det.std()
rng=np.random.default_rng(3); mott=np.asarray(Image.fromarray((rng.random((64,64))*255).astype(np.uint8)).resize((W,H),Image.BICUBIC),np.float32)/255
blue=(im[...,2]>=im[...,1]*0.98)  # cool-toned fabrics (trousers, sashes)
pale=(lum>0.42)&(sat<0.35)
buck=np.array([0.60,0.45,0.30]); dark=np.array([0.17,0.11,0.07])
o=im.copy()
# pale woven cloth -> buckskin: keep the folds (relative luminance), mottled like tanned hide
k=(lum/np.maximum(lum[pale].mean(),1e-3))[...,None]
o[pale]=(buck*k[pale]*(0.82+0.3*mott[pale][...,None]))
# cool dark fabric -> dark hide
cd=blue&~pale
o[cd]=dark*(0.6+0.9*lum[cd][...,None]/max(lum[cd].mean(),1e-3))*(0.85+0.3*mott[cd][...,None])
green=(im[...,1]>im[...,0]*1.0)&~pale&~cd
o[green]=np.array([0.42,0.3,0.18])*(lum[green][...,None]/max(lum[green].mean(),1e-3))*(0.85+0.3*mott[green][...,None])
# everything gets the grain of leather, a little warmer and less saturated metal
o*= (1+0.07*det)[...,None]
o=np.clip(o,0,1)
Image.fromarray((o*255).astype(np.uint8)).save(out)
print('ok', pale.mean(), cd.mean())

# fur for the mantle, written next to the hide texture
r=np.random.default_rng(5); n=r.random((512,512))
a=np.asarray(Image.fromarray((n*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6)),np.float32)/255
streak=np.asarray(Image.fromarray((a*255).astype(np.uint8)).resize((512,64)).resize((512,512),Image.BICUBIC),np.float32)/255
big=np.asarray(Image.fromarray((r.random((16,16))*255).astype(np.uint8)).resize((512,512),Image.BICUBIC),np.float32)/255
v=0.55*streak+0.25*a+0.2*big
c=np.array([0.30,0.22,0.15])*(1-v[...,None])+np.array([0.62,0.52,0.40])*v[...,None]
c*=(0.55+0.6*v)[...,None]*np.array([0.72,0.66,0.6])
import os
Image.fromarray((np.clip(c,0,1)*255).astype(np.uint8)).save(os.path.join(os.path.dirname(out),'fur.png'))

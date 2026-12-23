
from PIL import Image,ImageFilter
import numpy as np
a=np.asarray(Image.open('/tmp/lab/kitchen/girl.png'),'f4')/255;c,al=a[...,:3],a[...,3:]
l=c@np.array([.3,.59,.11],'f4');m=np.clip((c[...,2]-c[...,0])*14,0,1)[...,None]       # the blue coat becomes a pale summer dress
d=np.clip(l[...,None]*2.05*np.array([1.06,.98,.84]),0,1);c=c*(1-m)+d*m
from scipy import ndimage as ndi
w=(m*al)[...,0];lo=np.stack([ndi.gaussian_filter(c[...,k]*w,(26,9))/np.maximum(ndi.gaussian_filter(w,(26,9)),1e-3) for k in range(3)],-1);yy,xx=np.mgrid[0:c.shape[0],0:c.shape[1]];sh=1.05-.22*np.clip((xx-ndi.center_of_mass(al[...,0])[1])/60,-1,1)[...,None]
in_=ndi.gaussian_filter((ndi.binary_closing(w>.3,iterations=9)&(al[...,0]>.5)).astype('f4'),1.2)[...,None];c=c*(1-.85*in_)+(lo*sh*(.94+.06*np.sin(xx/4.5+yy/60))[...,None])*.85*in_   # one plain loose dress
s=np.clip(1-np.abs(c-np.array([.55,.33,.27])).sum(-1)*2.2,0,1)[...,None]*0
c=np.clip(c*1.12,0,1);o=np.concatenate([c,al],-1);I=Image.fromarray((o*255).astype('u1'));bb=I.getbbox();I=I.crop(bb);w_,h_=I.size;k_=int(h_*.44);J=Image.new('RGBA',(w_,k_+int((h_-k_)*.76)));J.paste(I.crop((0,0,w_,k_)),(0,0));J.paste(I.crop((0,k_,w_,h_)).resize((w_,int((h_-k_)*.76)),3),(0,k_));I=J;print(I.size);I.save('/tmp/lab/kitchen/girl2.png')
s=Image.new('RGB',(900,560),(170,200,225));s.paste(I,(0,0),I);h=105;b=I.resize((round(I.width*h/I.height),h),3);s.paste(b,(420,300),b);s.save('/tmp/lab/kitchen/y.png')

import sys,numpy as np
from PIL import Image,ImageFilter
o=[]
for n in ('medieval_blocks_02','stone_brick_wall_001'):
    P=[np.asarray(Image.open(f'/home/user/dl_wall/{n}_{k}_1k.jpg').convert('RGB'),'f4')/255 for k in('diff','nor_gl','ao')]
    d=P[0]**2.2;N=P[1]*2-1;S=np.array([-.45,.55,.70]);s=np.clip((N*S).sum(-1),0,None)/S[2]
    b=np.stack([np.asarray(Image.fromarray((np.tile(np.sqrt(d),(3,3,1))[...,i]*255).astype('u1')).filter(ImageFilter.GaussianBlur(120)),'f4')[1024:2048,1024:2048]/255 for i in range(3)],-1)**2
    c=(d/b)*(.3+.7*s)[...,None]*P[2]**1.3;c/=c.mean((0,1));L=c@np.array([.3,.6,.1]);c=.35*c+.65*L[...,None];o.append(np.sqrt(np.clip(c/4,0,1)))
im=[Image.fromarray((x*255).astype('u1')) for x in o]
w=Image.new('RGB',(2048,1024));w.paste(im[0],(0,0));w.paste(im[1],(1024,0));w.save('/tmp/wallrel.jpg')
im[0].save('/tmp/masonry0.webp',quality=76,method=6);im[1].save('/tmp/masonry1.webp',quality=76,method=6)

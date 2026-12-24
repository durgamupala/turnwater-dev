import numpy as np,sys
from PIL import Image,ImageFilter
def L(n,k): return Image.open(f'/home/user/bk/tx/{n}_{k}_2k.jpg')
sun=np.array([float(x) for x in sys.argv[2:5]]) # x, up, z
o=[]
for n in ('stony_dirt_path','brown_mud_leaves_01'):
    d=L(n,'Diffuse').convert('RGB').resize((1024,1024),1);h=L(n,'Displacement').convert('L').resize((1024,1024),1)
    a=np.asarray(d,'f4')/255;H=np.asarray(h,'f4')/255
    t=np.tile(a,(3,3,1));b=np.stack([np.asarray(Image.fromarray((t[...,i]*255).astype('u1')).filter(ImageFilter.GaussianBlur(90)),'f4')[1024:2048,1024:2048]/255 for i in range(3)],-1)
    gx=(np.roll(H,-2,1)-np.roll(H,2,1));gz=(np.roll(H,-2,0)-np.roll(H,2,0));k=5.
    N=np.stack([-gx*k,np.ones_like(gx),-gz*k],-1);N/=np.linalg.norm(N,axis=-1,keepdims=True);s=np.clip((N*sun).sum(-1),0,None)/sun[1]
    ao=np.clip(.55+1.1*(H-np.asarray(Image.fromarray((np.tile(H,(3,3))*255).astype('u1')).filter(ImageFilter.GaussianBlur(12)),'f4')[1024:2048,1024:2048]/255)*2.2,.25,1.5)
    c=(a/b)**1.25*(.45+.55*s)[...,None]*(ao/.55)[...,None]**.6;c/=c.mean((0,1));o.append(np.sqrt(np.clip(c/4,0,1)))
im=[Image.fromarray((x*255).astype('u1')) for x in o]
im[0].save(sys.argv[1],quality=78);w=Image.new('RGB',(2048,1024));w.paste(im[0],(0,0));w.paste(im[1],(1024,0));w.save('/tmp/soil.jpg');im[1].save('/tmp/soil_b.webp',quality=78)

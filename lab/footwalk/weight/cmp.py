import sys,glob
from PIL import Image,ImageChops
import numpy as np
A,B,o=sys.argv[1:4]
for i,(a,b) in enumerate(zip(sorted(glob.glob(A+'_*.png')),sorted(glob.glob(B+'_*.png')))):
    x,y=Image.open(a).convert('RGB'),Image.open(b).convert('RGB'); d=np.asarray(ImageChops.difference(x,y)).max(2)
    m=d>16; h=np.add.reduceat(np.add.reduceat(m.astype(int),range(0,m.shape[0],32),0),range(0,m.shape[1],32),1); r,c=np.unravel_index(h.argmax(),h.shape)
    print(i,x.size,'%.2f%%'%(100*m.mean()),'mean %.2f'%d.mean(),'worst at',c*32,r*32,h.max())
    s=Image.new('RGB',(x.width*3,x.height)); s.paste(x,(0,0)); s.paste(y,(x.width,0)); s.paste(Image.fromarray(np.minimum(255,d.astype(int)*4).astype('uint8')).convert('RGB'),(x.width*2,0)); s.save(f'{o}_{i:02d}.jpg',quality=88)

import sys,glob,numpy as np
from PIL import Image,ImageFilter
fs=sorted(glob.glob(sys.argv[1]+'/*.jpg'))[::4]; c=[]; best=[]
for f in fs:
    im=Image.open(f).convert('L').crop((0,0,393,330)); a=np.asarray(im,dtype=np.int16); m=np.asarray(im.filter(ImageFilter.MedianFilter(5)),dtype=np.int16); d=a-m; k=(d>55); c.append(int(k.sum())); ys,xs=np.where(d>80); best+= [(int(d[y,x]),f[-8:-4],int(x),int(y)) for y,x in zip(ys,xs)]
best.sort(reverse=True); print(sys.argv[1],'mean bright specks a picture',np.mean(c),'max',max(c),best[:12])

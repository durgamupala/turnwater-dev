# runners.py's pictures -> one sheet: python3 runners_pack.py <folder> <out .webp>. Rows: three strides of 12, then the fall of the first man. Colour as in the trench: sqrt(c / 6), not multiplied with alpha
import sys,numpy as np,OpenEXR
from PIL import Image
def rd(p):
    P={k:c.pixels for q in OpenEXR.File(p).parts for k,c in q.channels.items()};return np.asarray(P['RGBA'] if 'RGBA' in P else np.dstack([P[k] for k in 'RGBA']),'f4')
def cell(n,f):
    c=rd(f'{sys.argv[1]}/{n}{f:02d}.exr');a=c[...,3:];rgb=np.where(a>.004,c[...,:3]/np.maximum(a,.004),0)
    for _ in range(3): # the colour runs on a little past the edge, so that no dark rim shows
        m=(a>.004)|(rgb.sum(-1,keepdims=True)>0);s=sum(np.roll(np.where(m,rgb,0),d,x) for x in (0,1) for d in (-1,1));k=sum(np.roll(m*1.,d,x) for x in (0,1) for d in (-1,1));rgb=np.where(m,rgb,s/np.maximum(k,1))
    return np.dstack([np.sqrt(np.clip(rgb/6,0,1)),a])
R=[np.hstack([cell(n,f) for f in range(12)]) for n in 'abc']+[np.hstack([cell('a',f) for f in range(12,24)])]
Image.fromarray((np.clip(np.vstack(R),0,1)*255+.5).astype('u1'),'RGBA').save(sys.argv[2],quality=88,method=4,exact=True)

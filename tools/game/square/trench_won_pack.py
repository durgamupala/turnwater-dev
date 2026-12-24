# trench_won.py's picture -> game/public/battle/trench1.webp / trench2.webp: python3 trench_won_pack.py <won .exr> <the first plate.exr> <trench.webp> <out .webp>. The men's far shadows are taken over from the first trench
import sys,numpy as np,OpenEXR
from PIL import Image
def rd(p):
    P={k:c.pixels for q in OpenEXR.File(p).parts for k,c in q.channels.items()};C=[v for k,v in P.items() if 'Combined' in k][0][...,:3].astype('f4');Z=[v for k,v in P.items() if 'Depth' in k][0];return C,Z[...,0] if Z.ndim==3 else Z
C,Z=rd(sys.argv[1]);H,W=C.shape[:2];O=np.asarray(Image.open(sys.argv[3]).convert('RGBA')).astype('f4')/255;P,_=rd(sys.argv[2]);t0=int(P.shape[0]*.4);k=(6*O[...,:3]**2).mean(-1)/np.maximum(P[t0:t0+O.shape[0]].mean(-1),1e-3);k=np.clip(k,.05,1)
t=int(H*.4);k=np.asarray(Image.fromarray(k).resize((W,H-t),Image.BILINEAR));a=np.clip((22-Z)/5,0,1);a=(a*a*(3-2*a))[t:];o=np.dstack([np.sqrt(np.clip(C[t:]*k[...,None]/6,0,1)),a]);Image.fromarray((np.clip(o,0,1)*255+.5).astype('u1'),'RGBA').save(sys.argv[4],quality=90,method=4,exact=True);print(W,H,k.mean())

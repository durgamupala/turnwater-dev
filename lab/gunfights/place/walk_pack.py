# the way out of the door -> one file: python3 walk_pack.py <folder of walk_*.exr + path.json> <out .bin> <asp> <fov> [quality]
import sys,json,glob,struct,io,math,numpy as np
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
from view import load
def nearest(z): # half size; whatever stands in front keeps its whole outline and a point more, so that a flag or a roof edge moves as one piece
    h,w=z.shape;z=z[:h//2*2,:w//2*2].reshape(h//2,2,w//2,2).min((1,3));q=np.pad(z,1,mode='edge');return np.min([q[1+j:1+j+z.shape[0],1+i:1+i+z.shape[1]] for j in(-1,0,1) for i in(-1,0,1)],0)
def one(a):
    f,q=a;c,z=load(f);o=[]
    b=io.BytesIO();Image.fromarray((np.sqrt(np.clip(c/4,0,1))*255+.5).astype('u1')[::-1].copy()).save(b,'webp',quality=q,method=6);o.append(b.getvalue())
    z=nearest(z);d=np.clip(np.log(np.clip(z,10,999)/10)/math.log(100),0,1);v=np.minimum(np.round(d*255),254).astype('u1');v[z>900]=255;b=io.BytesIO();Image.fromarray(np.stack([v,v*0,v*0],-1)[::-1].copy()).save(b,'webp',lossless=True,quality=60,method=5);o.append(b.getvalue());return o
if __name__=='__main__':
    d,out,asp,fov=sys.argv[1:5];q=int(sys.argv[5]) if len(sys.argv)>5 else 62;fs=sorted(glob.glob(d+'/*.exr'));P=json.load(open(d+'/path.json'));ids=[int(f[-7:-4]) for f in fs]
    with ProcessPoolExecutor(2) as ex: B=[b for r in ex.map(one,[(f,84 if i<14 else q) for i,f in enumerate(fs)]) for b in r]
    r4=lambda v:[round(x,4) for x in v] if isinstance(v,list) else round(v,4)
    h=json.dumps(dict(fps=24,asp=float(asp),fov=float(fov),path=[{k:r4(P[i][k]) for k in 'epf'} for i in ids],len=[len(b) for b in B])).encode();open(out,'wb').write(struct.pack('<I',len(h))+h+b''.join(B));print(len(fs),'pictures',sum(map(len,B[::2]))//1024,'KB colour',sum(map(len,B[1::2]))//1024,'KB depth')

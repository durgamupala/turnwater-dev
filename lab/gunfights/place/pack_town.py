# the prizes of the town: only the pixels each one changes, with their depth; the game lays them over the empty town
import sys,json,math,os,numpy as np
from PIL import Image
from view import load
n,dst=sys.argv[1:3];N=sys.argv[3] if len(sys.argv)>3 else 'town';T='t_' if N=='town' else 'tw_';b,z=load(f'out_{n}.exr');h,w=z.shape;enc=lambda z:np.where(z>900,65535,np.clip(np.log(np.clip(z,10,999)/10)/math.log(100),0,1)*65535).astype('u4')
J=json.load(open(f'{dst}/{N}.json'));J['sets']={};B=np.sqrt(np.clip(b/4,0,1))
import glob
for f in sorted(glob.glob(f'out_{n}_*[123].exr')):
    k=f[len(f'out_{n}_'):-4];c,q=load(f);ok=c.sum(-1)>0;C=np.sqrt(np.clip(c/4,0,1));near=ok&(q<z*.9985);dif=np.abs(C-B).max(-1);d8=np.asarray(Image.fromarray(dif.astype('f4')).resize((w//4,h//4),Image.BOX).resize((w,h),Image.BILINEAR));sh=ok&~near&(d8>.018);m=near|sh;ys,xs=np.where(m);y0,y1,x0,x1=ys.min(),ys.max()+1,xs.min(),xs.max()+1;s=np.s_[y0:y1,x0:x1]
    v=enc(q);a=(np.where(m[...,None],C,B)*255+.5).astype('u1')[s];Image.fromarray(a).save(f'{dst}/{T}{k}.webp',quality=88,method=6)
    kind=np.where(near,255,np.where(sh,128,0));v=np.where(near,(v>>3)<<3,0);Image.fromarray(np.stack([v>>8,v&255,kind],-1).astype('u1')[s]).save(f'{dst}/{T}{k}_z.webp',lossless=True,quality=100,method=6);J['sets'][k]=[int(x0),int(y0),int(x1-x0),int(y1-y0)];print(k,J['sets'][k],os.path.getsize(f'{dst}/{T}{k}.webp')//1024,os.path.getsize(f'{dst}/{T}{k}_z.webp')//1024)
json.dump(J,open(f'{dst}/{N}.json','w'))

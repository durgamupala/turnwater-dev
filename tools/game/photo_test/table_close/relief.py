import sys; sys.path.insert(0,'/tmp/w10')
import numpy as np; from PIL import Image; from scipy.ndimage import median_filter,gaussian_filter
D='/tmp/ptb/game/public/tt/'
def rel(npz,img,name,box,rot,step,jump,scale):
    z=np.load(npz); d=z['d'].astype('f4'); pv=z['pv']; at=z['at']; H=z['H']; inv=np.linalg.inv(pv); d=np.where(d<.02,16.3,d); d=median_filter(d,3) if step<8 else np.exp(gaussian_filter(np.log(median_filter(d,41)),14)); h,w=d.shape   # upright picture rows from top
    x0,y0,x1,y1=box   # in the frame's own (unturned) points
    ys=np.arange(y0,y1+1,step).clip(0,h-1); xs=np.arange(x0,x1+1,step).clip(0,w-1); X,Y=np.meshgrid(xs,ys); nd=np.stack([(X+.5)/w*2-1,1-(Y+.5)/h*2,np.full(X.shape,.5),np.ones(X.shape)],-1)@inv.T; p=nd[...,:3]/nd[...,3:]; r=p-at; r/=np.linalg.norm(r,axis=-1,keepdims=True); dd=d[Y,X]; P=at+r*(dd*scale)[...,None]-H
    u=(X-x0)/(x1-x0); v=(Y-y0)/(y1-y0)
    if rot: U,Vv=v,1-u    # the frame was turned a quarter
    else: U,Vv=u,v
    if rot: U=1-U if rot<0 else U; Vv=1-Vv if rot<0 else Vv
    n=X.size; I=np.arange(n).reshape(X.shape); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); dq=dd.ravel()[q]; ok=(dq.max(1)-dq.min(1))<jump*dq.min(1); q=q[ok]; ix=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]).ravel()
    A=np.c_[P.reshape(-1,3),U.ravel(),1-Vv.ravel()].astype('<f4'); open(D+name+'.bin','wb').write(np.array([n,len(ix)],'<u4').tobytes()+A.tobytes()+ix.astype('<u4').tobytes()); a_=np.asarray(Image.open(img).convert('RGB'),'f4'); g_=(a_@np.array([.3,.59,.11],'f4'))[...,None]; Image.fromarray(np.clip(g_+(a_-g_)*(.72 if rot else .8),0,255).astype('u1')).save(D+name+'.png'); print(name,n,len(ix)//3,P.reshape(-1,3).min(0),P.reshape(-1,3).max(0))
rel('gard.npz','ed/w22.png','gard',(0,0,779,1439),1,8,9.,.78)
rel('fp.npz','ed/h21.png','fp',(0,480,779,1259),0,5,.05,.992)

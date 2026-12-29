# headfix.py : colour of the head picture made to run evenly over its seams (under the jaw, behind the ears), and pale scraps under the hair painted out
import numpy as np,cv2
from scipy.spatial import cKDTree
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def headfix(im,V,F,uv,sig=.011):
    s=im.shape[0]; a=im.astype('f4'); lum=a.mean(2); pale=(a[...,0]>138)&(a[...,2]<a[...,0]*1.35); yy,xx=np.mgrid[0:s,0:s]/s; side=(xx<.16)|(xx>.84); m=(pale&side&(yy<.62)&(yy>.02)).astype('u1'); m=cv2.dilate(m,np.ones((5,5))); a[m>0]=[17,19,22]; print('pale scraps',m.sum())
    P=V[F]; U=uv[F]*s; dark=a.mean(2)<62; ok=(~cv2.dilate(dark.astype('u1'),np.ones((9,9))).astype(bool)).astype('f4'); lw=cv2.GaussianBlur(ok,(0,0),7); low=cv2.GaussianBlur(a*ok[...,None],(0,0),7)/np.maximum(lw,1e-3)[...,None]; c=U.mean(1,keepdims=True); Us=U+(c-U)*.25; ix=np.clip(Us.round().astype(int),0,s-1); col=low[ix[...,1],ix[...,0]]; good=(ok[ix[...,1],ix[...,0]]>.5)
    lip=(np.abs(P[...,0])<.040)&(P[...,2]>.055)&(P[...,1]>1.478); zone=(1-ss(P[...,1],1.500,1.545))*~lip; ear=(np.abs(P[...,0])>.058)&(P[...,1]>1.50)&(P[...,1]<1.63)&(P[...,2]<.012)&(P[...,2]>-.05); zone=np.maximum(zone,ear*.9)
    p=P.reshape(-1,3); cc=col.reshape(-1,3); g=good.ravel(); q=np.where(g&(P[...,1].ravel()<1.66))[0]; t=cKDTree(p[q]); z=zone.ravel(); tgt=cc.copy(); k=np.where(z>0)[0]; d,i=t.query(p[k],k=160); w=np.exp(-(d/sig)**2)+1e-9; ar=np.linalg.norm(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]),axis=1); w*=np.repeat(ar,3)[q][i]; w/=w.sum(1,keepdims=True); tgt[k]=(cc[q][i]*w[...,None]).sum(1)
    D=((tgt-cc)*z[:,None]).reshape(-1,3,3); add=np.zeros((s,s,3),'f4'); cnt=np.zeros((s,s),'f4')
    for f in np.where(np.abs(D).max((1,2))>.6)[0]:
        T=U[f]; x0,y0=np.maximum(np.floor(T.min(0)).astype(int)-1,0); x1,y1=np.minimum(np.ceil(T.max(0)).astype(int)+2,s); 
        if x1-x0>200 or y1-y0>200 or x1<=x0 or y1<=y0: continue
        Y,X=np.mgrid[y0:y1,x0:x1]; M=np.array([T[1]-T[0],T[2]-T[0]]).T; dt=np.linalg.det(M)
        if abs(dt)<1e-6: continue
        b=np.linalg.inv(M)@np.stack([X.ravel()-T[0,0],Y.ravel()-T[0,1]]); b=np.stack([1-b[0]-b[1],b[0],b[1]],1); e=.9/np.sqrt(abs(dt)); n=(b>-e).all(1); add[Y.ravel()[n],X.ravel()[n]]=b[n].clip(0,1)@D[f]; cnt[Y.ravel()[n],X.ravel()[n]]=1
    hole=cv2.dilate(cnt,np.ones((7,7)))*(1-cnt); bl=cv2.GaussianBlur(add,(0,0),3)/np.maximum(cv2.GaussianBlur(cnt,(0,0),3),1e-3)[...,None]; add=np.where(cnt[...,None]>0,add,bl*(hole>0)[...,None]); keep=1-dark.astype('f4'); print('seams evened, most',np.abs(add).max().round(1)); return (a+add*keep[...,None]).clip(0,255).astype('u1')
if __name__=='__main__':
    print('')

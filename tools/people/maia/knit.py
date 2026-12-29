# knit.py : her jumper. The rib and its stitches from the CC0 pattern, dyed; the folds come from the photograph of the jumper on the invisible woman, trunk and each sleeve
import numpy as np,cv2; from uvmap import *
d=np.load('ex.npz'); k='toigo_fisherman_sweater'; V=d[k+'|V']; Q=d[k+'|Q']; UV=d[k+'|uv'].copy(); UV[...,1]=1-UV[...,1]; bn=list(d['bn']); W=d[k+'|W']; bh=d['bh']; g=cv2.GaussianBlur
T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); U=np.concatenate([UV[:,[0,1,2]],UV[:,[0,2,3]]]); n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,j],f) for j in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
arm=sum(W[:,bn.index(b)] for b in bn if b[:8] in('upperarm','lowerarm','hand_l','hand_r'))
# along the arm 0..1 and across it, seen from the front
J=lambda a:bh[bn.index(a)]; al=np.zeros(len(V)); ac=np.zeros(len(V))
for s,sg in(('l',1),('r',-1)):
    m=V[:,0]*sg>0; a,b,c=J('upperarm_'+s),J('lowerarm_'+s),J('hand_'+s); L1,L2=np.linalg.norm(b-a),np.linalg.norm(c-b); u1,u2=(b-a)/L1,(c-b)/L2; p1=(V-a)@u1; p2=(V-b)@u2; far=p1>L1; t=np.where(far,L1+np.maximum(p2,0),p1)/(L1+L2); q=np.where(far[:,None],V-b-p2[:,None]*u2,V-a-p1[:,None]*u1); up=np.array([sg*.6,.8,0]); x=np.where(far,(q@(up-(up@u2)*u2)),(q@(up-(up@u1)*u1))); al[m]=t[m]; ac[m]=x[m]
S=2048; idx=np.arange(len(T)*3).reshape(-1,3); (P,N,A),hit=posmap(U.reshape(-1,2),idx,S,V[T].reshape(-1,3),n[T].reshape(-1,3),np.c_[arm,al,ac][T].reshape(-1,3))
im=cv2.imread('/home/user/mpfb_home/data/clothes/toigo_fisherman_sweater/shirt-knit.png'); im=cv2.resize(im,(S,S)); l=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY).astype('f4'); l/=np.median(l[hit]); l=np.power(np.clip(l,.2,2),.8)
fold=np.zeros((S,S),'f4'); ww=np.zeros((S,S),'f4'); tone=[]
tr=V[(arm<.2)]; top,bot=tr[:,1].max(),tr[:,1].min(); ys=np.linspace(bot,top,200); hw=np.array([np.abs(tr[np.abs(tr[:,1]-y)<.012][:,0]).max() for y in ys]); acmax=[np.abs(ac[(arm>.8)&(np.abs(al-t)<.04)]).max() for t in np.linspace(.15,1,30)]
for side,sg in(('front',1),('back',-1)):
    ph=cv2.imread(f'ph/pics/jumper_{side}.png').astype('f4'); bg=np.median(ph[:40],axis=(0,1)); m=(np.abs(ph-bg).sum(2)>70).astype('u1'); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5))); tone.append(np.median(ph[m>0],0)); lum=ph.mean(2); lum[m==0]=np.median(lum[m>0]); lum/=np.median(lum[m>0]); F=g(lum,(0,0),5)-g(lum,(0,0),40)   # only folds: no ribs, no broad light
    yy=np.where(m.any(1))[0]; y0,y1=yy[0]+6,yy[-1]-6; cx=int(np.mean(np.where(m[y1-60])[0]))
    def tw(y):
        r=m[y]; a=cx; b=cx
        while a>0 and r[a-1]: a-=1
        while b<1023 and r[b+1]: b+=1
        return (b-a)/2
    PW=np.array([min(tw(y),190) for y in range(y0,y1+1)],'f4'); PW=g(PW.reshape(-1,1),(1,41),10).ravel()
    ty=(top-P[...,1])/(top-bot); py=(y0+ty*(y1-y0)).astype('f4'); hx=np.interp(P[...,1],ys,hw); px=(cx+sg*P[...,0]/np.maximum(hx,.05)*np.interp(py,np.arange(y0,y1+1),PW)*.93).astype('f4')
    a=cv2.remap(F,px,py,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    # sleeves: from the shoulder point to the cuff in the picture
    for s in(1,-1):
        e=np.where(m[y0+120])[0]; shx=cx+s*sg*150; cuff=np.argwhere(m[:, :]); cu=cuff[(cuff[:,1]-cx)*s*sg>260]; c1=cu[cu[:,0]>np.percentile(cu[:,0],96)].mean(0); a0=np.array([y0+110,shx],float); v=c1-a0; L=np.linalg.norm(v); v/=L; o=np.array([v[1]*0-abs(v[1]),v[0]*np.sign(v[1])]) if 0 else np.array([-abs(v[1]),v[0]*np.sign(v[1])])
        am=np.interp(A[...,1],np.linspace(.15,1,30),acmax); q=A[...,2]/np.maximum(am,.03)*30; tt=A[...,1]*L
        b_=cv2.remap(F,(a0[1]+v[1]*tt+o[1]*q).astype('f4'),(a0[0]+v[0]*tt+o[0]*q).astype('f4'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); w=np.clip((A[...,0]-.35)/.4,0,1)*(P[...,0]*s>0); a=a*(1-w)+b_*w
    w=np.clip(sg*N[...,2]/.5*.5+.5,0,1); w=w*w*(3-2*w); fold+=a*w; ww+=w
fold/=np.maximum(ww,1e-3); fold=fold*0; tone=np.array([64.,86,80]); print('dye',tone[::-1].round())
col=np.clip(l*(1+fold*1.1),0,2)[...,None]*tone*1.08; col,mm=bleed(col*hit[...,None],hit); cv2.imwrite('k_col.png',np.clip(col,0,255).astype('u1'))
nr=cv2.imread('/home/user/mpfb_home/data/clothes/toigo_fisherman_sweater/shirt-knit-NORM.png')[...,:3]; nr=cv2.resize(nr,(S,S)).astype('f4')[...,::-1]/255*2-1; H=g(fold,(0,0),3)*60; nr=np.dstack([nr[...,0]*1.0-cv2.Sobel(H,-1,1,0,ksize=3)/4,nr[...,1]*1.0+cv2.Sobel(H,-1,0,1,ksize=3)/4,np.maximum(nr[...,2],.3)]); nr/=np.linalg.norm(nr,axis=2,keepdims=True); nr,_=bleed(nr*hit[...,None],hit); nr/=np.maximum(np.linalg.norm(nr,axis=2,keepdims=True),1e-3); nr[~mm]=(0,0,1); cv2.imwrite('k_nrm.png',((nr[...,::-1]*.5+.5)*255).astype('u1'))
cv2.imwrite('/tmp/k.jpg',np.hstack([cv2.resize(cv2.imread('k_col.png'),(900,900)),cv2.resize(cv2.imread('k_nrm.png'),(900,900))]))

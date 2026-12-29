# trousers.py : front and back photograph laid on her trouser legs, row by row between the outlines; fine normal map out of the same pictures
import numpy as np,cv2; from uvmap import *
d=np.load('ex.npz'); k='punkduck_female_tight_jeans'; V=d[k+'|V'].copy(); Q=d[k+'|Q']; UV=d[k+'|uv'].copy(); UV[...,1]=1-UV[...,1]
r=islands(len(V),Q); c={i:(r==i).sum() for i in np.unique(r)}; print(sorted(c.values())[-12:]); main=[i for i in c if c[i]>1200]; keep=np.isin(r[Q[:,0]],main); print('faces',keep.sum(),'of',len(Q)); np.save('trouser_keep.npy',keep); Q,UV=Q[keep],UV[keep]
T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); U=np.concatenate([UV[:,[0,1,2]],UV[:,[0,2,3]]]); n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,j],f) for j in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
S=2048; idx=np.arange(len(T)*3).reshape(-1,3); (P,N),hit=posmap(U.reshape(-1,2),idx,S,V[T].reshape(-1,3),n[T].reshape(-1,3))
used=V[np.unique(T)]; top,bot=used[:,1].max(),used[:,1].min(); mid=used[np.abs(used[:,0])<.006]; cro=mid[:,1].min(); print('waist',top,'crotch',cro,'hem',bot)
ys=np.linspace(bot,top,400); tri=np.unique(T)
def edges(sel,y): # outline of the mesh at this height
    q=used[sel&(np.abs(used[:,1]-y)<.012)][:,0]; return (q.min(),q.max()) if len(q) else (np.nan,np.nan)
Lm=np.array([edges(used[:,0]>0,y) for y in ys]); Rm=np.array([edges(used[:,0]<0,y) for y in ys]); g=cv2.GaussianBlur
sm=lambda a:np.stack([g(np.where(np.isnan(a[:,j]),np.nanmean(a[:,j]),a[:,j]).reshape(-1,1).astype('f4'),(1,31),6).ravel() for j in range(2)],1); Lm,Rm=sm(Lm),sm(Rm)
out=[]
for side in('front','back'):
    im=cv2.imread(f'ph/pics/trousers_{side}.png').astype('f4'); bg=np.median(im[:40],axis=(0,1)); m=(np.abs(im-bg).sum(2)>70).astype('u1'); m=cv2.morphologyEx(m,cv2.MORPH_OPEN,np.ones((5,5))); nl,lb,st,_=cv2.connectedComponentsWithStats(m); m=lb==1+st[1:,4].argmax(); m=cv2.morphologyEx(m.astype('u1'),cv2.MORPH_CLOSE,np.ones((9,9))); yy=np.where(m.any(1))[0]; y0,y1=yy[0]+4,yy[-1]-4
    cx=int(np.where(m[y0+60])[0].mean()); gap=[y for y in range(y0+80,y1) if not m[y,cx-60:cx+60].all()]; yc=gap[0]; print(side,'photo rows',y0,yc,y1)
    rows=np.zeros((im.shape[0],4))
    for y in range(y0,y1+1):
        x=np.where(m[y])[0]; a,b=x[0],x[-1]
        if y<yc: rows[y]=(a,cx,cx,b)
        else:
            e=np.diff(np.r_[1,m[y,a:b+1],1].astype(int)); s_,t_=np.where(e==-1)[0],np.where(e==1)[0]; q=(t_-s_).argmax() if len(s_) else -1; g0,g1=(a+s_[q],a+t_[q]) if q>=0 and t_[q]-s_[q]>3 else (cx,cx); rows[y]=(a,g0,g1,b)
    for j in range(4): rows[yc:y1+1,j]=cv2.GaussianBlur(cv2.medianBlur(rows[yc:y1+1,j].astype('f4').reshape(-1,1),5),(1,9),2).ravel()
    # light evened out: only cloth, folds and seams stay
    fl=im.copy(); fl[m==0]=np.median(im[m>0],0); out.append((fl,rows,y0,yc,y1,cx))
X,Y,Z=P[...,0],P[...,1],P[...,2]; col=np.zeros((S,S,3),'f4'); ww=np.zeros((S,S),'f4')
at=lambda A,j:np.interp(Y,ys,A[:,j])
for (im,rows,y0,yc,y1,cx),sg in zip(out,(1,-1)):
    py=np.where(Y>cro,y0+(top-Y)/(top-cro)*(yc-y0),yc+(cro-Y)/(cro-bot)*(y1-yc)).astype('f4'); left=X>0
    lo=np.where(left,np.where(Y>cro,0,at(Lm,0)),at(Rm,0)); hi=np.where(left,at(Lm,1),np.where(Y>cro,0,at(Rm,1))); t=np.clip((X-lo)/np.maximum(hi-lo,1e-4),.0,1)
    inner=np.where(Y>cro,0.,1.); t=np.where(left,t*(1-.045)+.045*inner*(1-t),t+.045*(1-t)-.045*inner*t)
    yi=np.clip(py,0,len(rows)-1); rr=[np.interp(yi,np.arange(len(rows)),rows[:,j]) for j in range(4)]
    # seen from the front her left leg is on the picture's right; from behind on its left
    a,b=np.where(left==(sg>0),rr[2],rr[0]),np.where(left==(sg>0),rr[3],rr[1]); px=(a+t*(b-a) if sg>0 else b-t*(b-a)).astype('f4'); s=cv2.remap(im,px,py,cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
    w=np.clip(sg*N[...,2]/.35*.5+.5,0,1); w=w*w*(3-2*w); col+=s*w[...,None]; ww+=w
col/=np.maximum(ww,1e-3)[...,None]; col[~hit]=0
# the same darkness all round, folds kept
med=np.median(col[hit],0); lowf=lambda a,sg:cv2.resize(g(cv2.resize(a,(512,512),interpolation=cv2.INTER_AREA),(0,0),sg),(S,S)); h=hit.astype('f4'); L=lowf(col*h[...,None],22)/np.maximum(lowf(h,22),.02)[...,None]; col=np.where(hit[...,None],col*(med/np.maximum(L,.6*med))**.7,0)
col,mm=bleed(col,hit); cv2.imwrite('t_col.png',np.clip(col*1.12,0,255).astype('u1'))
# bumps: darker = deeper, in the folds' own size and in the weave
l=col.mean(2); l=l/med.mean(); H=(g(l,(0,0),1.2)-g(l,(0,0),18))*5.+(l-g(l,(0,0),1.2))*.9; gx=cv2.Sobel(H,-1,1,0,ksize=3)/4; gy=cv2.Sobel(H,-1,0,1,ksize=3)/4; nn=np.dstack([-gx*2.4,gy*2.4,np.ones_like(gx)]); nn/=np.linalg.norm(nn,axis=2,keepdims=True); nn[~mm]=(0,0,1); cv2.imwrite('t_nrm.png',((nn[...,::-1]*.5+.5)*255).astype('u1'))
cv2.imwrite('/tmp/t.jpg',np.hstack([cv2.resize(cv2.imread('t_col.png'),(900,900)),cv2.resize(cv2.imread('t_nrm.png'),(900,900))]))

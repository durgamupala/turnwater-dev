# mixa.py OUT.png ROUGH.png : a man's photographs joined on his clean head (after headtexa.py). Short hair stays in the picture; hair_map.npy says where hair grows and how thick
import sys,numpy as np,cv2; from scipy.ndimage import distance_transform_edt as ed
b=np.load('/tmp/ht_base.npz'); h=np.load('/tmp/ht.npz'); P,Nn,H,part=b['P'],b['Nn'],b['H'],b['part']; T=part.shape[0]; H=tuple(H); K=T/2048
ss=lambda x,a,c:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(c-a),0,1)); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s)
def img(v,fill=0): o=np.full((T,T)+v.shape[1:],fill,'f4'); o[H]=v; return o
def bl(x,s): s*=K; f=max(1,int(s/4)); y=cv2.resize(x,(T//f,T//f),interpolation=cv2.INTER_AREA); return cv2.resize(G(y,s/f),(T,T),interpolation=cv2.INTER_LINEAR)
hd=part[H]<=2; src={}; lum=lambda c:c@np.array([.114,.587,.299],'f4'); hair=lambda c:1-ss(lum(c),52,85)
hit=img(np.ones(len(P),'f4')); ni=ed(hit<.5,return_distances=False,return_indices=True); ext=lambda x:x[ni[0],ni[1]]
for k in('fr','sL','sR','bk','tp'):
    c,s,f=h[k+'_c'],h[k+'_s'],h[k+'_f']; green=c[:,1]-np.maximum(c[:,2],c[:,0]); bg=(c.min(1)>150)&(np.ptp(c,axis=1)<26); ok=(s>0)&(green<4)&~bg; w=ss(f,.25,.62)*ok*hd; x,y,z=P.T
    if k=='fr': w*=ss(-np.abs(x),-.080,-.062)*ss(y,1.44,1.47)*(1-ss(y,1.675,1.70))
    if k[0]=='s': w*=ss(np.abs(x),.012,.03)*ss(z,-.075,-.045)*(1-ss(y,1.68,1.71))
    if k=='bk': w*=ss(-z,-.01,.025)*(1-ss(np.abs(x),.066,.074)*(y<1.61))
    if k=='tp': w*=ss(y,1.675,1.705)*ss(f,.35,.6)
    w=w*~(b['ear']&(hair(c)>.12)); m=ext(img(np.maximum(w,0))); q=int(9*K)|1; m=np.minimum(m,cv2.erode(m,np.ones((q,q)))); m=np.minimum(m,G(m,6*K)); src[k]=[c.astype('f4'),m[H]]; print(k,'seen',(src[k][1]>.1).mean().round(3))
def tone(a,wa,b_,wb):
    m=(wa>.1)&(wb>.1)&(hair(a)<.1)&(hair(b_)<.1)&(P[:,1]>1.47); return (np.median(a[m],0)/np.median(b_[m],0) if m.sum()>800 else np.ones(3)),int(m.sum())
F,wF=src['fr']
for k in('sL','sR'): r,n=tone(F,wF,*src[k]); print(k,r.round(2),n); src[k][0]=src[k][0]*r
sm=(src['sL'][0]*src['sL'][1][:,None]+src['sR'][0]*src['sR'][1][:,None])/(src['sL'][1]+src['sR'][1]+1e-6)[:,None]; ws=np.maximum(src['sL'][1],src['sR'][1])
r,n=tone(sm,ws,*src['bk']); print('bk',r.round(2),n); src['bk'][0]=src['bk'][0]*r; src['tp'][0]=src['tp'][0]*.98
sk=(wF>.5)&(hair(F)<.05)&(P[:,1]<1.61)&(np.abs(P[:,0])>.02); skin=np.median(F[sk],0); print('skin',skin.round())
rg=np.random.default_rng(2); nz=rg.normal(size=(T,T)).astype('f4'); nz=(G(nz,1.1*K)*2.2*K+G(nz,6*K)*5*K)[H]
up=ss(P[:,1],np.interp(P[:,2],[-.05,.0,.03,.05,.06],[1.535,1.55,1.60,1.64,1.68])-.006,np.interp(P[:,2],[-.05,.0,.03,.05,.06],[1.535,1.55,1.60,1.64,1.68])+.01)*~b['ear']; base=(skin*(1+.02*nz[:,None])*(1-up[:,None])+np.array([22,24,28.])*(1+.2*nz[:,None])*up[:,None]).astype('f4'); src['ba']=[base,np.full(len(P),.02,'f4')]
W={k:v[1]**2 for k,v in src.items()}; W['fr']=W['fr']*5; W['ba']=np.full(len(P),3e-4,'f4'); tot=sum(W.values()); num=[0]*4; den=[0]*4; fb=ext(img(base))
for k,(c,w_) in src.items():
    w0=ext(img(W[k]/tot)); own=ext(img((w_>.01).astype('f4') if k!='ba' else np.ones(len(P),'f4'))); v=ext(img(np.clip(c,0,255))); fill=bl(v*own[...,None],20)/(bl(own,20)[...,None]+1e-3); have=ss(bl(own,20),.01,.05)[...,None]; v=np.where(own[...,None]>.5,v,fill*have+fb*(1-have)).astype('f4'); last=v
    for i,s in enumerate((3,9,26)): B=bl(v,s); ww=(w0 if i==0 else bl(w0,s/2))[...,None]; num[i]=num[i]+(last-B)*ww; den[i]=den[i]+ww; last=B
    ww=bl(w0,22)[...,None]; num[3]=num[3]+last*ww; den[3]=den[3]+ww
o=sum(a/(c+1e-6) for a,c in zip(num,den)).clip(0,255)
him=img(hair(o[H])*hd); hs=bl(him,3); skm=((him<.25)*img(hd.astype('f4'))).astype('f4')
# the lamps' broad light out of the skin, the shine too; the game lights him itself
L=lum(o); m1=bl(skm,60)+1e-3; low=bl((L*skm).astype('f4'),60)/m1; mean=float(np.median(L[(skm>.5)&(img(P[:,2])>.05)])); gain=np.clip((mean/np.maximum(low,20))**.6,.78,1.35); sp=ss(L-low,12,55)*skm; d=o*gain[...,None]-(np.maximum(L-low,0)*.5*sp)[...,None]*np.array([1.15,1,.85]); o=np.where(skm[...,None]>.5,d,o)
# where the hair grows, soft; for the strands
hm=np.maximum(bl(him,5),img(up*(P[:,2]<.03))); hm=img(((P[:,1]>1.50)&hd).astype('f4'))*hm*(1-img(((P[:,2]>.055)&(P[:,1]<1.638)).astype('f4'))); np.save('hair_map.npy',cv2.resize(hm,(1024,1024),interpolation=cv2.INTER_AREA))
col=o.clip(0,255).astype('f4'); col[part==3]=[23,24,43]; col[part==4]=[52,56,104]; il=bl(img((b['inn']&hd).astype('f4')),2.5)[...,None]; col=(col*(1-il)+np.array([44,46,88])*il).astype('f4'); np.save('/tmp/skin.npy',skin)
cv2.imwrite(sys.argv[1],ext(col).astype('u1'))
Lg=np.log(np.maximum(lum(col),8)).astype('f4'); hp=Lg-G(Lg,3.*K/1.0); hp=np.clip(G(hp,.7),-.4,.4)*1.2*(1-ss(np.abs(hp),.15,.4))*skm+.25*hp*(1-skm); hp=(hp*hit).astype('f4'); gx=cv2.Sobel(hp,cv2.CV_32F,1,0,ksize=3)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1,ksize=3)/4; q=np.dstack([-gx*1.6,gy*1.6,np.ones_like(gx)]); q[part>=3]=[0,0,1]; q/=np.linalg.norm(q,axis=2,keepdims=True); cv2.imwrite('h_nrm.png',((ext(q)[...,::-1]*.5+.5)*255).clip(0,255).astype('u1'))
ro=np.where(hit>.5,(156-20*img(ss(P[:,2],.09,.13)*ss(-np.abs(P[:,0]),-.03,-.01)))*(1-hs)+165*hs,150); cv2.imwrite(sys.argv[2],np.dstack([ro*0,ro,ro*0]).astype('u1'))

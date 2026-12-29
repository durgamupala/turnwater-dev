# mhead_tex.py FIT.npz OUT.png UV.npz [SIZE] : her photographs laid on her head: front (close_2), side (close_side, mirrored for the other side), and even skin where nobody saw it
import sys,numpy as np,cv2; A_=sys.argv; from scipy.interpolate import RBFInterpolator as RBF,PchipInterpolator as PC; from scipy.spatial import cKDTree
w=np.load(A_[1]); d=np.load('ex_maia.npz'); T=int(A_[4]) if len(A_)>4 else 2048; vi=w['vi']; V=w['V'][vi]; a=w['a']; re=np.full(len(w['V']),-1); re[vi]=np.arange(len(vi)); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s)
Qa=d['body|Q']; fm=(re[Qa]>=0).all(1); Q=re[Qa[fm]]; U=d['body|uv'][fm]*1400; U=np.stack([U[...,0],1400-U[...,1]],-1); c=U.mean(1); O=np.zeros_like(U)
head=(c[:,0]>880)&(c[:,1]<1200)&(c[:,1]>250); fx=PC([250,520,640,722.5,805,925,1195],[.004,.17,.29,.5,.71,.83,.996]); fy=PC([890,1010,1130,1200,1300,1395],[.004,.11,.24,.45,.66,.735]); O[head]=np.stack([fx(U[head][...,1]),fy(U[head][...,0])],-1)
def put(m,x0,y0,x1,y1):
    if not m.any(): return
    u=U[m]; lo=u.reshape(-1,2).min(0); hi=u.reshape(-1,2).max(0); O[m]=np.array([x0,y0])+(u-lo)/(hi-lo)*[x1-x0,y1-y0]
mouth=(c[:,1]>1200)&(c[:,0]>1000); eL=(c[:,0]<112); eR=(c[:,0]>=112)&(c[:,0]<230); chest=~(head|mouth|eL|eR); put(chest,.004,.745,.62,.996); put(mouth,.64,.745,.84,.996); put(eL,.85,.745,.92,.86); put(eR,.93,.745,.996,.86)
N=np.zeros_like(V); f=nr(np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]])); [np.add.at(N,Q[:,j],f) for j in range(4)]; N=nr(N)
pos=np.zeros((T,T,3),'f4'); nrm=np.zeros((T,T,3),'f4'); hit=np.zeros((T,T),bool); part=np.zeros((T,T),'u1'); pid=np.where(head,1,np.where(chest,2,np.where(mouth,3,4)))
for i,q in enumerate(Q):
    for t in((0,1,2),(0,2,3)):
        p=O[i,list(t)]*T-.5; q3=q[list(t)]; x0,y0=np.maximum(np.floor(p.min(0)).astype(int)-2,0); x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+3,T); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-9: continue
        gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; e=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D
        for tol,ow in((.25,False),(.002,True)):
            m=(b>-tol)&(e>-tol)&(b+e<1+tol)
            if not ow: m&=~hit[y0:y1,x0:x1]
            o=np.stack([1-b-e,b,e],-1)[m]; pos[gy[m],gx[m]]=o@V[q3]; nrm[gy[m],gx[m]]=o@N[q3]; hit[gy[m],gx[m]]=True; part[gy[m],gx[m]]=pid[i]
np.savez(A_[3],O=O,fm=fm); H=np.where(hit); P=pos[H].astype(float); Nn=nr(nrm[H].astype(float)); pt=part[H]; tris=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
def take(im,q): n=len(q); m=-(-n//4096)*4096; z=np.zeros((m,2),'f4'); z[:n]=q; return cv2.remap(im,z[:,0].reshape(-1,4096),z[:,1].reshape(-1,4096),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE).reshape(-1,im.shape[2])[:n]
EYE_Y=a[[133,362],1].mean()
def photo(name,p3,q2,mirror=False,smooth=3,view=None):
    im=cv2.imread(f'ph/pics/{name}.png'); Hh,Ww=im.shape[:2]; p3=np.array(p3,float); q2=np.array(q2,float)
    if mirror: im=im[:,::-1].copy(); q2=np.c_[Ww-1-q2[:,0],q2[:,1]]; p3=p3*[-1,1,1]
    X3=np.ascontiguousarray(p3*[1,-1,-1]); best=None
    if view=='side':   # a true profile, from far: the places on it lie nearly in one plane, a lens can't be found from them
        sg=-1. if mirror else 1.; cam=np.array([sg*1.3,EYE_Y,p3[:,2].mean()]); po=lambda X:np.c_[X[:,2]-cam[2],X[:,1]-cam[1]]/(1.3-sg*X[:,0])[:,None]*1.3; q0=po(p3); M_=np.linalg.lstsq(np.c_[q0,np.ones(len(q0))],q2,rcond=None)[0]; pr=lambda X:np.c_[po(X),np.ones(len(X))]@M_   # length and height of the skull each to their own measure
        print(name,mirror,'side, dots a metre',np.linalg.norm(M_[:2],axis=1).round(),'miss px',np.linalg.norm(pr(p3)-q2,axis=1).round().tolist())
    if view!='side':
        for F in np.arange(1.6,5,.3)*Ww:
            K=np.array([[F,0,Ww/2],[0,F,Hh/2],[0,0,1.]]); _,r,t=cv2.solvePnP(X3,q2,K,None,flags=cv2.SOLVEPNP_SQPNP); r,t=cv2.solvePnPRefineLM(X3,q2,K,None,r,t); e=np.sqrt((np.linalg.norm(cv2.projectPoints(X3,r,t,K,None)[0][:,0]-q2,axis=1)**2).mean())
            if best is None or e<best[0]: best=(e,F,K,r,t)
        e,F,K,r,t=best; R=cv2.Rodrigues(r)[0]; cam=(-R.T@t).ravel()*[1,-1,-1]; print(name,mirror,'miss px',round(float(e),1),'lens',round(F/Ww,1),'camera',cam.round(2)); pr=lambda X:cv2.projectPoints(X*[1,-1,-1],r,t,K,None)[0][:,0]
    vd=nr(cam-P); fc=(Nn*vd).sum(1); j=np.where(fc>.05)[0]; g=RBF(p3,q2-pr(p3),kernel='thin_plate_spline',smoothing=smooth); near=lambda X:np.exp(-np.maximum(cKDTree(p3).query(X)[0]-.02,0)/.025)[:,None]; vw=g(V)*near(V); dd,nn=cKDTree(V).query(P[j],k=3); ww=1/(dd+1e-6); xy=np.zeros((len(P),2)); xy[j]=pr(P[j])+(vw[nn]*ww[...,None]).sum(1)/ww.sum(1)[:,None]
    pv=pr(V)+vw; dv=np.linalg.norm(cam-V,axis=1); Z=np.full((Hh,Ww),9e9)
    for tq in tris:
        p=pv[tq]; x0,y0=np.maximum(np.floor(p.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+1,[Ww,Hh]); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-6 or x1<=x0 or y1<=y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; e_=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; m=(b>=-.01)&(e_>=-.01)&(b+e_<=1.01); z=dv[tq[0]]*(1-b-e_)+dv[tq[1]]*b+dv[tq[2]]*e_; S_=Z[y0:y1,x0:x1]; S_[m]=np.minimum(S_[m],z[m])
    ix=np.round(xy[j]).astype(int); ins=(ix>3).all(1)&(ix[:,0]<Ww-4)&(ix[:,1]<Hh-4); ix=np.clip(ix,0,[Ww-1,Hh-1]); see=np.zeros(len(P)); see[j]=ins*(np.linalg.norm(cam-P[j],axis=1)<Z[ix[:,1],ix[:,0]]+.003); smp=np.zeros((len(P),3),'f4'); smp[j]=take(im.astype('f4'),xy[j])
    dbg=im.copy(); [cv2.circle(dbg,(int(x),int(y)),1,(0,255,0),-1) for x,y in pv[(N*nr(cam-V)).sum(1)>.05][::3]]; [cv2.circle(dbg,(int(x),int(y)),3,(0,0,255),-1) for x,y in q2]; cv2.imwrite(f'/tmp/ht_{name}{int(mirror)}.jpg',dbg); return smp.clip(0,255),(see*np.clip(fc,0,1)).astype('f4'),fc
rim=set([10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]); m1=np.load('lmk/close_2.npy'); good=[i for i in range(468) if not np.isnan(a[i,0]) and i not in rim]
fr=photo('close_2',a[good],m1[good,:2])
# the profile: marks a side view shows surely, and the ear, read off the picture by eye (EARPX in people/maia.py)
import sys as _s; _s.path.insert(0,'people'); import maia as W1
ear=w['ear'].astype(bool); eL_=V[ear&(V[:,0]>0)]; pts=dict(eartop=eL_[np.argmax(eL_[:,1])],earlow=eL_[np.argmin(eL_[:,1])],earback=eL_[np.argmin(eL_[:,2])]); S_3=[];S_2=[]
def front(p,dy=0): m=np.where((np.abs(V[:,0]-p[0])<.004)&(np.abs(V[:,1]-p[1]-dy)<.004))[0]; return V[m[np.argmax(V[m,2])]]   # a mark beside the chin's edge or in the slit of the eye lies too deep
pts['152']=front(a[152],.004); pts['386']=front(a[386],.002)

for k_,xy in W1.SIDEPX.items(): S_3.append(pts[k_] if k_ in pts else a[int(k_)]); S_2.append(xy)
sL=photo('close_side',S_3,S_2,False,1,'side'); sR=photo('close_side',S_3,S_2,True,1,'side')
hairy=lambda c:(1-ss(c.mean(1),48,78))*(1-ss(c[:,2]-c[:,0],16,32)); clothy=lambda c:(c[:,1]-c[:,2]>3)|(c[:,0]-c[:,2]>12); wall=lambda c:(c.min(1)>165)&(np.ptp(c,axis=1)<26)
src={}
for k_,(c_,s_,f_) in dict(fr=fr,sL=sL,sR=sR).items():
    w_=ss(f_,.30,.62)*(s_>0)*~(clothy(c_)&(hairy(c_)<.4))*~wall(c_)*(pt<=2)
    if k_!='fr': w_*=ss(np.abs(P[:,0]),.012,.034)*np.where(hairy(c_)>.6,(P[:,1]>a[10,1]-.03)|(P[:,2]<a[454,2]+.012),1)
    if k_!='fr': w_*=np.where((P[:,1]<a[152,1]+.030)&(hairy(c_)>.12),0,1)
    else: w_*=np.where((P[:,1]<a[152,1]+.012)&(hairy(c_)>.3),0,1)
    im=np.zeros((T,T),'f4'); im[H]=w_; im=np.minimum(im,cv2.erode(im,np.ones((T//110,)*2))); im=np.minimum(im,G(im,T/170)); src[k_]=[c_,im[H]]
F,wF=src['fr']; core=(np.linalg.norm((P-a[[4,10,152,234,454]].mean(0))*[1,1,.6],axis=1)<.06)&(wF>.6)&(hairy(F)<.05); SKIN=np.median(F[core],0); print('skin blue green red',SKIN.round())
for k_ in('sL','sR'):
    c_,w_=src[k_]; m=(w_>.15)&(wF>.15)&(hairy(c_)<.05)&(hairy(F)<.05); r=(np.median(F[m],0)/np.median(c_[m],0)).clip(.82,1.22); print(k_,'tone',r.round(3),m.sum()); hh=hairy(c_)[:,None]; src[k_][0]=c_*(r*(1-hh)+hh)
rg=np.random.default_rng(2); nz=rg.normal(size=(T,T)).astype('f4'); fine=G(nz,1.3); fine/=fine.std(); mid=G(nz,9); mid/=mid.std(); fine,mid=fine[H],mid[H]
base=SKIN*np.array([.93,.95,.965])*(1+.022*fine+.018*mid)[:,None]; inner=np.array([62,58,128.])*(1+.04*mid)[:,None]; base=np.where((pt>=3)[:,None],np.where((pt==3)[:,None],inner,SKIN*[.8,.8,.95]),base)
# above the line where her hair begins: dark, for the scalp under the locks
hl=np.interp(np.arctan2(P[:,2]-w['a'][[234,454],2].mean()+.03,np.abs(P[:,0])),[-1.4,-.5,.1,.5,1.0,1.5],[a[152,1]+.045,a[152,1]+.05,a[33,1]+.022,a[33,1]+.040,a[10,1]+.004,a[10,1]+.012]); hs=ss(P[:,1]+.0012*mid,hl-.002,hl+.006)*(pt==1)*~((np.abs(P[:,0])>.066)&(P[:,1]<pts['eartop'][1]+.003)&(P[:,2]>pts['earback'][2]-.004)&(cKDTree(V[ear]).query(P)[0]<.005)); base=base*(1-hs[:,None])+np.array([20,19,23.])*(1+.25*fine)[:,None]*hs[:,None]
# where nobody saw the skin it goes on in the tone of the skin next to it (in the room, not in the picture), so no edge shows under the jaw or behind the ear
wS=sum(src[k_][1]*(hairy(src[k_][0])<.03) for k_ in src); cS=sum(src[k_][0]*(src[k_][1]*(hairy(src[k_][0])<.03))[:,None] for k_ in src)/(wS[:,None]+1e-6); sk=np.where((wS>.12)&(cS.mean(1)>70)&(pt<=2))[0]; sk=sk[rg.permutation(len(sk))[:24000]]; far_=np.where(pt<=2)[0]; dd_,nn_=cKDTree(P[sk]).query(V,k=48); g_w=np.exp(-(dd_/(dd_[:,:1]+.006))**2); tone=(cS[sk][nn_]*g_w[...,None]).sum(1)/g_w.sum(1)[:,None]; tone=SKIN*.95+(tone-SKIN*.95)*np.exp(-np.maximum(dd_[:,:1]-.004,0)/.03); dv_,nv_=cKDTree(V).query(P[far_],k=6); q_=1/(dv_+1e-4); lo_=(tone[nv_]*q_[...,None]).sum(1)/q_.sum(1)[:,None]; r_=np.ones((len(P),3)); r_[far_]=lo_/(SKIN*[.93,.95,.965]); base=base*(r_*(1-hs[:,None])+hs[:,None])
src['ba']=[base.astype('f4'),np.full(len(P),.02,'f4')]
from scipy.ndimage import distance_transform_edt as ed
def img(v): o=np.zeros((T,T)+v.shape[1:],'f4'); o[H]=v; return o
ni=ed(~hit,return_distances=False,return_indices=True); ext=lambda x:x[ni[0],ni[1]]
def bl(x,s): f_=max(1,int(s/4)); y=cv2.resize(x,(T//f_,T//f_),interpolation=cv2.INTER_AREA); return cv2.resize(G(y,s/f_),(T,T),interpolation=cv2.INTER_LINEAR)
W={k_:v[1]**2 for k_,v in src.items()}; W['fr']=W['fr']*6; W['ba']=np.full(len(P),4e-4,'f4'); tot=sum(W.values()); fb=ext(img(base)); num=[0]*4; den=[0]*4
for k_,(c_,w_) in src.items():
    w0=ext(img(W[k_]/tot)); own=ext(img((w_>.01).astype('f4') if k_!='ba' else np.ones(len(P),'f4'))); v=ext(img(c_)); fill=bl(v*own[...,None],24)/(bl(own,24)[...,None]+1e-3); have=ss(bl(own,24),.01,.05)[...,None]; last=np.where(own[...,None]>.5,v,fill*have+fb*(1-have)).astype('f4')
    for n_,s_ in enumerate((4,12,36)): B=bl(last,s_); ww=(w0 if n_==0 else bl(w0,s_/2.))[...,None]; num[n_]=num[n_]+(last-B)*ww; den[n_]=den[n_]+ww; last=B
    ww=bl(w0,30)[...,None]; num[3]=num[3]+last*ww; den[3]=den[3]+ww
out=sum(x/(y+1e-6) for x,y in zip(num,den)).clip(0,255); cl_=np.linalg.norm(d['body|key|eye-left-closure']+d['body|key|eye-right-closure'],axis=1)[vi]; cl_/=cl_.max(); dl,nl=cKDTree(V).query(P,k=4); ql=1/(dl+1e-5); cl_=(cl_[nl]*ql).sum(1)/ql.sum(1); cl_=G(img(ss(cl_,.30,.80)*(P[:,1]>a[[33,133,263,362],1].mean())),T/500); lidc=SKIN*np.array([.80,.80,.86]); g0=out.mean(2,keepdims=True); out=out*(1-.72*cl_[...,None])+(lidc*(.85+.15*g0/(G(g0[...,0].astype('f4'),12)[...,None]+1)))*(.72*cl_[...,None])   # the upper lid: in the photograph half in the shade of the lashes, yet seen when she blinks
# behind, in the middle of the neck, the left and the right photograph meet: both sides go over into their mean
ob=out[H]; bk_=(P[:,2]<P[:,2].min()*.5+w['a'][[234,454],2].mean()*.5)&(np.abs(P[:,0])<.03); yb=np.arange(P[bk_,1].min(),P[bk_,1].max(),.002)
def lane(sg):
    q=bk_&(P[:,0]*sg>.0005)&(P[:,0]*sg<.006); ix_=((P[q,1]-yb[0])/.002).astype(int).clip(0,len(yb)-1); n_=np.bincount(ix_,minlength=len(yb))[:,None]; c_=np.stack([np.bincount(ix_,ob[q][:,j],minlength=len(yb)) for j in range(3)],1); k_=np.exp(-(np.arange(-8,9)/3.5)**2); f=lambda x:np.stack([np.convolve(x[:,j],k_,'same') for j in range(x.shape[1])],1); return f(c_)/(f(n_.astype(float))+1e-6)
dm=(lane(-1)-lane(1))/2; dy=np.stack([np.interp(P[bk_,1],yb+.001,dm[:,j]) for j in range(3)],1); x_=P[bk_,0]; ob[bk_]+=dy*(np.where(x_>0,1,-1)*(1-ss(np.abs(x_),0,.03)))[:,None]; out[H]=ob.clip(0,255); print('neck, step between left and right taken out, at most',np.abs(dm).max().round(1))
cv2.imwrite(A_[2],out.astype('u1')); np.save('lmk/skin_bgr.npy',SKIN); print('done')
# relief from the light and dark of the skin, weak
g_=G(out.mean(2).astype('f4'),.8); hp=g_-G(g_,5); hp=np.clip(hp,-14,14)*ss(g_,55,85); nx=cv2.Sobel(hp,cv2.CV_32F,1,0,ksize=3)*.005; ny=cv2.Sobel(hp,cv2.CV_32F,0,1,ksize=3)*.005; n_=np.dstack([np.ones_like(nx),ny,-nx]); n_/=np.linalg.norm(n_,axis=2,keepdims=True); cv2.imwrite(A_[2].replace('.png','_n.png'),((n_*.5+.5)*255).astype('u1'))

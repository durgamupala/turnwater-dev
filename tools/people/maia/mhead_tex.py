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
RAWF=src['fr'][1].copy(); F,wF=src['fr']; core=(np.linalg.norm((P-a[[4,10,152,234,454]].mean(0))*[1,1,.6],axis=1)<.06)&(wF>.6)&(hairy(F)<.05); SKIN=np.median(F[core],0); print('skin blue green red',SKIN.round())
for k_ in('sL','sR'):
    c_,w_=src[k_]; m=(w_>.15)&(wF>.15)&(hairy(c_)<.05)&(hairy(F)<.05); r=(np.median(F[m],0)/np.median(c_[m],0)).clip(.82,1.22); print(k_,'tone',r.round(3),m.sum()); hh=hairy(c_)[:,None]; src[k_][0]=c_*(r*(1-hh)+hh)
rg=np.random.default_rng(2); nz=rg.normal(size=(T,T)).astype('f4'); fine=G(nz,1.3); fine/=fine.std(); mid=G(nz,9); mid/=mid.std(); fine,mid=fine[H],mid[H]
base=SKIN*np.array([.93,.95,.965])*(1+.022*fine+.018*mid)[:,None]; inner=np.array([46,44,112.])*(1+.04*mid)[:,None]; base=np.where((pt>=3)[:,None],np.where((pt==3)[:,None],inner,SKIN*[.8,.8,.95]),base)
# above the line where her hair begins: dark, for the scalp under the locks
hl=np.interp(np.arctan2(P[:,2]-w['a'][[234,454],2].mean()+.03,np.abs(P[:,0])),[-1.4,-.5,.1,.5,1.0,1.5],[a[152,1]+.045,a[152,1]+.05,a[33,1]+.022,a[33,1]+.040,a[10,1]+.004,a[10,1]+.012]); hs=ss(P[:,1]+.0012*mid,hl-.002,hl+.006)*(pt==1)*~((np.abs(P[:,0])>.066)&(P[:,1]<pts['eartop'][1]+.003)&(P[:,2]>pts['earback'][2]-.004)&(cKDTree(V[ear]).query(P)[0]<=cKDTree(V[~ear]).query(P)[0]+.0004)); # round the back of the ear the hair goes up to its root
rb_=(pt==1)&(np.abs(P[:,0])>.045)&(P[:,2]<pts['eartop'][2]-.001)&(P[:,2]>pts['earback'][2]-.03); ne_=~(cKDTree(V[ear]).query(P)[0]<=cKDTree(V[~ear]).query(P)[0]+.0004); hs=np.maximum(hs,(rb_&ne_)*ss(P[:,1]+.0015*mid,pts['earlow'][1]+.004,pts['earlow'][1]+.016))
cz_=(V[:,2].min()+V[:,2].max())/2-.01; cy_=a[33,1]+.02; an_=np.arctan2(P[:,1]-cy_,P[:,2]-cz_); xw=P[:,0]-.0009*np.sin(an_*7)*np.sin(np.clip((an_-.9)/1.6,0,1)*np.pi)
# over the crown no photograph sees her: hairs side by side from the parting outwards, and the parting itself
rh=np.random.default_rng(5); n1=lambda f,sd_:(lambda t,z:z[t.astype(int)%4096]*(1-(t%1))+z[(t.astype(int)+1)%4096]*(t%1))((an_+4)*f+(np.abs(P[:,0])*f*.25)*(.6*np.sin(an_*9+sd_)),np.random.default_rng(sd_).normal(size=4096)); st_=np.exp(.12*n1(330,1)+.09*n1(110,2)+.09*n1(30,3)); locks=np.array([27,22,22.])*(st_*(.72+.75*np.exp(-((np.abs(P[:,0])-.030)/.016)**2)))[:,None]; sc_=(1-ss(np.abs(xw)+.0004*n1(700,4),.0006,.0019))*ss(an_,.2,.6); scalp=SKIN*[.52,.52,.55]; locks=locks*(1-.72*sc_[:,None])+scalp*.72*sc_[:,None]
base=base*(1-hs[:,None])+locks*hs[:,None]
# where nobody saw the skin it goes on in the tone of the skin next to it (in the room, not in the picture), so no edge shows under the jaw or behind the ear
wS=sum(src[k_][1]*(hairy(src[k_][0])<.03) for k_ in src); cS=sum(src[k_][0]*(src[k_][1]*(hairy(src[k_][0])<.03))[:,None] for k_ in src)/(wS[:,None]+1e-6); sk=np.where((wS>.12)&(cS.mean(1)>70)&(pt<=2))[0]; sk=sk[rg.permutation(len(sk))[:24000]]; far_=np.where(pt<=2)[0]; dd_,nn_=cKDTree(P[sk]).query(V,k=48); g_w=np.exp(-(dd_/(dd_[:,:1]+.006))**2); tone=(cS[sk][nn_]*g_w[...,None]).sum(1)/g_w.sum(1)[:,None]; tone=SKIN*.95+(tone-SKIN*.95)*np.exp(-np.maximum(dd_[:,:1]-.004,0)/.03); dv_,nv_=cKDTree(V).query(P[far_],k=6); q_=1/(dv_+1e-4); lo_=(tone[nv_]*q_[...,None]).sum(1)/q_.sum(1)[:,None]; r_=np.ones((len(P),3)); r_[far_]=lo_/(SKIN*[.93,.95,.965]); base=base*(r_*(1-hs[:,None])+hs[:,None])
# her hair from behind (head_back): combed hair lies so flat that the photographs on the skull are truer than any net over it. Outline laid on outline, height by height
imb=cv2.imread('ph/pics/head_back.png').astype('f4'); g_b=imb.mean(2); top_b=88.; ear_b=340.; hv=V[(np.arange(len(V))>=0)&(V[:,1]>a[152,1]+.02)]; y1_=hv[:,1].max(); eT=pts['eartop'][1]; k_y=(ear_b-14-top_b)/(y1_-eT); ys=np.linspace(eT-.045,y1_-.004,34); LX=[];RX=[];LM_=[];RM_=[]
hs_=V[~ear&(V[:,2]<a[[234,454],2].mean()+.03)]
for y in ys:
    q=hs_[np.abs(hs_[:,1]-y)<.006]; LM_.append(q[:,0].max()); RM_.append(q[:,0].min()); py=top_b+(y1_-y)*k_y; row=g_b[int(np.clip(py,90,1000))]; dk=np.where(row<95)[0]; dk=dk[(dk>300)&(dk<730)]; LX.append(dk.min()); RX.append(dk.max())
LX,RX,LM_,RM_=[np.array(x,float) for x in(LX,RX,LM_,RM_)]; lo_y=ys<eT+.004; j0=np.argmax(~lo_y); LX[lo_y]=LX[j0]; RX[lo_y]=RX[j0]; LM_[lo_y]=LM_[j0]; RM_[lo_y]=RM_[j0]; kk=np.exp(-(np.arange(-3,4)/1.5)**2); kk/=kk.sum(); sm=lambda x:np.convolve(np.pad(x,3,'edge'),kk,'valid'); LX,RX,LM_,RM_=map(sm,(LX,RX,LM_,RM_))
xL,xR,mL,mR=[np.interp(P[:,1],ys,x) for x in(LX,RX,LM_,RM_)]; u_=(P[:,0]-mR)/(mL-mR); bx=xL+(1-u_)*(xR-xL) if False else xR+(u_)*(xL-xR); bx=512+(bx-512); by=top_b+(y1_-P[:,1])*k_y
seen=ss(-Nn[:,2],.18,.55)*(pt==1)*(by<560); cb=take(imb,np.c_[bx,by]); plm=(by>385)&((bx<440)|(bx>612)); seen=seen*np.where(plm|clothy(cb)&(hairy(cb)<.3)&(cb.mean(1)<120)&(cb[:,1]>cb[:,2]),0,1)*np.where(np.ptp(cb,axis=1)<14,cb.mean(1)<110,1); src['hb']=[cb,seen.astype('f4')]; print('from behind: dots a metre',round(k_y),'seen',(seen>.1).mean().round(3))
# loose hair, plait and shade in the photographs left dark specks on the jaw and under it: skin there is skin
jw=~((np.abs(P[:,0])<.022)&(P[:,1]>a[2,1]-.006))&(pt<=2)&(P[:,1]<a[[234,454],1].mean()-.030)&(np.abs(P[:,0])>.012)&(P[:,2]>w['a'][[234,454],2].mean()-.02)
for k_ in('fr','sL','sR'): c_=src[k_][0]; src[k_][1]=src[k_][1]*np.where(jw&(c_.mean(1)<62),0,1)
dn_=cKDTree(P[pt==2][::5]).query(P)[0]
for k_ in src: src[k_][1]=src[k_][1]*(pt!=2)*ss(dn_,.001,.020)   # the neck: the photographs' own shade under the jaw stood on it as a scar
# the ear: from the front the photograph lies smeared and patched on it; only the photograph from its own side counts, and only where it looks at it
eq_=(pt==1)&(cKDTree(V[ear]).query(P)[0]<=cKDTree(V[~ear]).query(P)[0]+.0002); src['fr'][1]=src['fr'][1]*np.where(eq_,0,1)
for k_ in('sL','sR'): src[k_][1]=src[k_][1]*np.where(eq_,ss(np.abs(Nn[:,0]),.42,.74)*~(src[k_][0].mean(1)<58)*~((np.ptp(src[k_][0],axis=1)<52)&(src[k_][0].mean(1)>135)),1)   # nor the pale wall behind its rim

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
out=sum(x/(y+1e-6) for x,y in zip(num,den)).clip(0,255); cl_=np.linalg.norm(d['body|key|eye-left-closure']+d['body|key|eye-right-closure'],axis=1)[vi]; cl_/=cl_.max(); dl,nl=cKDTree(V).query(P,k=4); ql=1/(dl+1e-5); cl_=(cl_[nl]*ql).sum(1)/ql.sum(1); cl_=G(img(ss(cl_,.30,.80)*(P[:,1]>a[[33,133,263,362],1].mean())),T/500); lidc=SKIN*np.array([.93,.93,.96]); g0=out.mean(2,keepdims=True); out=out*(1-.50*cl_[...,None])+(lidc*(.85+.15*g0/(G(g0[...,0].astype('f4'),12)[...,None]+1)))*(.50*cl_[...,None])   # the upper lid: in the photograph half in the shade of the lashes, yet seen when she blinks
cw=np.linalg.norm(d['body|key|eye-left-closure']+d['body|key|eye-right-closure'],axis=1)[vi]; cw/=cw.max(); cw=(cw[nl]*ql).sum(1)/ql.sum(1); cw=G(img((ss(cw,.02,.12)*(P[:,1]>a[[33,133,263,362],1].mean()+.001)*(P[:,1]<a[[159,386],1].mean()+.012)).astype('f4')),T/400)[...,None]; lu=out.mean(2,keepdims=True); out=out*(1-cw)+cw*np.where(lu<115,lidc*(.80+.10*lu/115),out)   # the line of the lashes and the fold in the photograph would show on the closing lid as a black crack
# behind, in the middle of the neck, the left and the right photograph meet: both sides go over into their mean
ob=out[H]; bk_=(P[:,2]<P[:,2].min()*.5+w['a'][[234,454],2].mean()*.5)&(np.abs(P[:,0])<.03); yb=np.arange(P[bk_,1].min(),P[bk_,1].max(),.002)
def lane(sg):
    q=bk_&(P[:,0]*sg>.0005)&(P[:,0]*sg<.006); ix_=((P[q,1]-yb[0])/.002).astype(int).clip(0,len(yb)-1); n_=np.bincount(ix_,minlength=len(yb))[:,None]; c_=np.stack([np.bincount(ix_,ob[q][:,j],minlength=len(yb)) for j in range(3)],1); k_=np.exp(-(np.arange(-8,9)/3.5)**2); f=lambda x:np.stack([np.convolve(x[:,j],k_,'same') for j in range(x.shape[1])],1); return f(c_)/(f(n_.astype(float))+1e-6)
dm=(lane(-1)-lane(1))/2; dy=np.stack([np.interp(P[bk_,1],yb+.001,dm[:,j]) for j in range(3)],1); x_=P[bk_,0]; ob[bk_]+=dy*(np.where(x_>0,1,-1)*(1-ss(np.abs(x_),0,.03)))[:,None]; out[H]=ob.clip(0,255); print('neck, step between left and right taken out, at most',np.abs(dm).max().round(1))
# the photograph's own lamp is taken out: soft light and dark go to the mean of both sides of the face (her right eye had a shade under it like a bruise)
sk_=img(((pt==1)&(hs<.05)).astype('f4'))*(1-hairy(out.reshape(-1,3)).reshape(T,T)); top_=int(.735*T); a_=out[:top_].astype('f4'); m_=sk_[:top_]; m_=np.minimum(m_,m_[:,::-1])[...,None]; g1_=a_.mean(2,keepdims=True); lw=G(g1_*m_,T/70)[...,None]/(G(m_[...,0],T/70)[...,None]+1e-3); q_=((.5*(lw+lw[:,::-1])+4)/(lw+4)).clip(.75,1.35); ss_=G(m_[...,0],T/110)[...,None]; ss_=np.clip(ss_*1.3-.3,0,1); out[:top_]=a_*(1+(q_-1)*ss_); g2_=out[:top_].astype('f4').mean(2,keepdims=True); lw2=G(g2_*m_,T/60)[...,None]/(G(m_[...,0],T/60)[...,None]+1e-3); wd2=G(g2_*m_,T/14)[...,None]/(G(m_[...,0],T/14)[...,None]+1e-3); out[:top_]*=1+((wd2/(lw2+1)).clip(.85,1.3)-1)*.45*ss_
# the shine and the shade of the photograph's lamp, that both sides have alike: the game's own light makes them again
a3_=out[:top_].astype('f4'); g3_=a3_.mean(2,keepdims=True); l3=G(g3_*m_,T/45)[...,None]/(G(m_[...,0],T/45)[...,None]+1e-3); md_=np.median(l3[m_[...,0]>.9]); out[:top_]=a3_*(1+(((md_+1)/(l3+1)).clip(.75,1.4)**.45-1)*ss_)
# the back of the ear and its root lie in the shade of ear and hair
oe=out[H]; en=(cKDTree(V[ear]).query(P)[0]<=cKDTree(V[~ear]).query(P)[0]+.001)&(pt==1); hn=cKDTree(P[(hs>.9)&(pt==1)][::7]).query(P)[0]; ek=en*np.maximum.reduce([.8*(cKDTree(V[~ear]).query(P)[0]<.004)*(P[:,2]<pts['eartop'][2]-.003)*(P[:,1]>pts['earlow'][1]+.002),.80*(1-ss(hn,.001,.005))*(P[:,2]<pts['eartop'][2]+.004),.55*ss(-Nn[:,2],.15,.6)]); ek=np.maximum(ek,.88*(~en)*(pt==1)*(np.abs(P[:,0])>.045)*(P[:,2]<pts['eartop'][2]-.001)*ss(P[:,2],pts['earback'][2]-.014,pts['earback'][2]-.004)*ss(P[:,1]+.002*mid,pts['earlow'][1]-.003,pts['earlow'][1]+.018)*(P[:,1]<pts['eartop'][1]+.004)); ek=G(img(ek.astype('f4')),6)[H]; oe=oe*(1-ek[:,None])+oe.clip(0,120)*np.array([.18,.18,.22])*ek[:,None]; out[H]=oe
# where the lips meet there is a soft dark line, no light one
u1_=np.array([78,191,80,81,82,13,312,311,310,415,308]); q_=np.concatenate([a[u1_[i]]*(1-t_)+a[u1_[i+1]]*t_ for i in range(10) for t_ in np.linspace(0,1,30)[:,None,None]]); ds_=cKDTree(q_).query(P)[0]; se_=G(img((.40*np.exp(-(ds_/.0009)**2)*(pt==1)).astype('f4')),1.2)[H][:,None]; oe=out[H]; out[H]=oe*(1-se_)+np.array([58,52,112.])*se_
# inside the nostrils it is dark: skin there looks at skin a few millimetres away
import bpy; from mathutils.bvhtree import BVHTree as BT_; bt_n=BT_.FromPolygons(V.tolist(),tris.tolist()); nb_=np.where((np.abs(V[:,0])<.022)&(np.abs(V[:,1]-a[2,1]-.003)<.013)&(V[:,2]>a[2,2]-.022))[0]; in_=np.zeros(len(V))
for i in nb_:
    h_=[bt_n.ray_cast((V[i]+N[i]*.0006).tolist(),nr(N[i]+np.array(q_)).tolist(),.03)[3] for q_ in((0,0,0),(.6,0,0),(-.6,0,0),(0,0,.6),(0,0,-.6))]; in_[i]=np.mean([x is not None for x in h_])
print('nostril points',(in_>.5).sum(),'x mm',np.round(V[in_>.5][:,0]*1000).tolist()[:12]); nd_=(in_[nl]*ql).sum(1)/ql.sum(1); nd_=G(img((ss(nd_,.08,.32)*(pt==1)).astype('f4')),2.5)[...,None]; out=out*(1-.93*nd_)+np.array([20,24,44.])*.93*nd_
# her hair is black: the lamp of the photograph is in it already, the game's own light comes on top
hb_=G(img((hairy(out[H])*(pt==1)*(hs>.02)).astype('f4')),2)[...,None]; out=out*(1-.24*hb_)
# single dark crumbs on the skin below the ears and at the nape, left where a photograph's shade was cut away
zo_=G(img(((P[:,1]<pts['earlow'][1]+.006)&(P[:,2]<a[152,2]-.012)).astype('f4')),4)[...,None]; o8_=out.clip(0,255).astype('u1'); cl8=cv2.morphologyEx(o8_,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(27,27))).astype('f4'); sk8=ss(G(out.mean(2).astype('f4'),16),62,88)[...,None]; out=out*(1-zo_*sk8)+G(cl8,1.2)*zo_*sk8*.97
# under the jaw and on the neck pieces of several photographs meet: their differences of tone go, the skin's own grain stays
zn_=G(img(((P[:,1]<a[152,1]+.030)&(P[:,2]<a[152,2]-.020)&(pt==1)).astype('f4')),T/160); sk9=(G(out.mean(2).astype('f4'),6)>70).astype('f4'); wd9=lambda s:np.dstack([G(out[...,j].astype('f4')*sk9,s) for j in range(3)])/(G(sk9,s)[...,None]+1e-3); out=out*(1+((wd9(T/28)/(wd9(T/150)+1)).clip(.75,1.35)-1)*.75*(zn_*sk9)[...,None])
# over the crown, where no photograph sees her, the drawn hairs go over into the photographed ones without a line
# beside her photograph the drawn skin came out paler and greyer: the light of the room lies on it once more
WARM=np.array([.93,.97,1.01]); wm_=G(img((ss(out[H][:,2]-out[H][:,0],18,45)).astype('f4')),1.5)[...,None]; out=(out*(1+(WARM-1)*wm_)).clip(0,255)
# round the opening of the lips the photograph sees nothing (the lips are shut and turn in there): the skin goes on evenly from the last places it does see, and turns into the wet red of the inside at the rim
lx_=np.where((pt==1)&(np.abs(P[:,0]-a[13,0])<.036)&(P[:,1]-a[13,1]<min(.024,a[2,1]-a[13,1]-.005))&(P[:,1]-a[13,1]>-.024)&(P[:,2]>a[[61,291],2].min()-.012))[0]; ly_,lxx_=np.where(hit); ly_,lxx_=ly_[lx_],lxx_[lx_]; b0,b1,c0,c1=ly_.min()-3,ly_.max()+4,lxx_.min()-3,lxx_.max()+4
def cut(v): o=img(np.asarray(v,'f4')); return o[b0:b1,c0:c1].copy()
gd=cut((pt==1)*(RAWF>.22)); lm8=out[b0:b1,c0:c1].mean(2).astype('f4'); md8=(G(lm8*gd,9)/(G(gd,9)+1e-3)); nr_=cut(np.exp(-(cKDTree(V[np.intersect1d(np.unique(Q[mouth]),np.unique(Q[head]))]).query(P)[0]/.0045)**2)*(pt==1)); gd=gd*(1-(lm8<.80*md8)*(nr_>.25)); gd=cv2.erode(gd,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(13,13))); in1=cut(pt==1)>.5; ri=cut((pt==1)*(cKDTree(V[np.intersect1d(np.unique(Q[mouth]),np.unique(Q[head]))]).query(P)[0]<.0009))>.5
RIMC=np.array([86,90,150.],'f4'); X8=out[b0:b1,c0:c1].astype('f4'); fx8=(gd>.5)|ri; Y8=np.where(ri[...,None],RIMC,X8); no8=Y8*fx8[...,None]; W8=fx8.astype('f4'); cur=None
for s8 in (48,24,12,6,3,1.5):
    n8=np.dstack([G(no8[...,j],s8) for j in range(3)]); w8=G(W8,s8)[...,None]; est=n8/(w8+1e-4); cur=est if cur is None else cur*(1-ss(w8,.02,.25))+est*ss(w8,.02,.25)
for _ in range(250): cur=np.where(fx8[...,None],Y8,cur); cur=cv2.blur(cur,(3,3))
cur*=(1+.014*cut(fine)[...,None]+.02*cut(mid)[...,None]); al8=G((1-gd).astype('f4'),2.2); al8=np.maximum(al8,(1-gd))[...,None]; ed8=np.ones(al8.shape[:2],'f4'); ed8[:12]=0; ed8[-12:]=0; ed8[:,:12]=0; ed8[:,-12:]=0; al8=al8*G(ed8,5)[...,None]; out=np.asarray(out); out[b0:b1,c0:c1]=X8*(1-al8)+cur*al8; em8=~in1; lo8=G((em8&(cut(np.ones(len(P)))<.5)).astype('f4'),1.)>0; print('round the lips: seen',round(float(gd[in1].mean()),2))
# the inside of the lips and the mouth: it begins in the colour of the lip beside it, is wet and red behind it and dark only far inside. One flat dark colour from the edge on made every open mouth look torn off at the lips
from scipy.sparse import coo_matrix as CO_; from scipy.sparse.csgraph import dijkstra as DJ_
mq_=Q[mouth]; e_=np.r_[mq_[:,[0,1]],mq_[:,[1,2]],mq_[:,[2,3]],mq_[:,[3,0]]]; e_=e_[e_[:,0]!=e_[:,1]]; e_=np.unique(np.sort(e_,1),axis=0); L_=np.linalg.norm(V[e_[:,0]]-V[e_[:,1]],axis=1)+1e-7; rim_=np.intersect1d(np.unique(mq_),np.unique(Q[head])); mdep=DJ_(CO_((L_,(e_[:,0],e_[:,1])),(len(V),)*2),directed=False,indices=rim_,min_only=True); print('inside of the mouth: rim',len(rim_),'deep mm',np.round(np.percentile(mdep[np.unique(mq_)],[10,50,90,100])*1000,1)); full_=np.full(len(w['V']),np.nan); mi_=np.unique(mq_); full_[vi[mi_]]=mdep[mi_]; np.save('lmk/mouth_deep.npy',full_)
ip_=pt==3; dm_=np.zeros(len(P)); lipc=np.array([86,90,150.]); rimP=V[rim_]
oc_=O[mouth].reshape(-1,2)*T-.5; ov_=Q[mouth].ravel(); oy_,ox_=np.where(hit); dd_,ni_=cKDTree(oc_).query(np.c_[ox_,oy_][ip_],k=12); qq_=1/(dd_+.3)**2; dm_[ip_]=(mdep[ov_][ni_]*qq_).sum(1)/qq_.sum(1)*1000   # in the picture, not in the room: folds of the mouth lie against each other there
hp_=(pt==1)&(cKDTree(rimP).query(P)[0]<.0030)&(cKDTree(rimP).query(P)[0]>.0012); hc_=out[H][hp_]; rb_=lambda q:(lambda D,I:(hc_[I]/(D[...,None]+1e-3)).sum(1)/(1/(D+1e-3)).sum(1)[:,None])(*cKDTree(P[hp_]).query(q,k=40)); edge_=rb_(P[ip_]); print('lip beside the rim',np.median(hc_,0).round())
x_=dm_[ip_]; ty=lambda v:np.stack([np.interp(x_,[0,2.5,6,14,30,60],[r[j] for r in v]) for j in range(3)],1); inn=ty([lipc,(86,86,154),(84,82,152),(72,68,134),(52,46,100),(34,30,66)]); k_=(1-ss(x_,.0,2.2))[:,None]; oe=out[H].copy(); oe[ip_]=(edge_*k_+inn*(1-k_))*(1+.03*mid[ip_])[:,None]; rk_=G(img((ip_).astype('f4')),.1); out[H]=oe
# the picture goes on a few points past the edge of the piece, or its rim takes the colour of the empty paper
fill_=(pid_img:=img(ip_.astype('f4')))>.5; ys_,xs_=np.where(fill_); y0_,y1_m,x0_,x1_m=ys_.min()-12,ys_.max()+12,xs_.min()-12,xs_.max()+12; sub_=out[y0_:y1_m,x0_:x1_m]; fs_=fill_[y0_:y1_m,x0_:x1_m]; from scipy.ndimage import distance_transform_edt as EDT_; id_=EDT_(~fs_,return_distances=False,return_indices=True); sub_[:]=sub_[id_[0],id_[1]]
np.save('lmk/skin_bgr.npy',SKIN*WARM); np.savez('/tmp/tex_state.npz',out=out.astype('f4'),hit=hit,P=P,pt=pt,Nn=Nn,hs=hs,a=a,V=V,ear=ear,skin=SKIN*WARM,eartop=pts['eartop'],earlow=pts['earlow'],earback=pts['earback'],name=A_[2]); print('done')

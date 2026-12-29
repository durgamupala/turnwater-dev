# build_maia.py OUT.glb NODES.json : Maia, dressed, on the game's bones. The bare body is only a ground for the cloth and is never written out: skin is kept where it shows (face, neck, forearms, hands, knees)
import os,sys; OUT,NODES=os.path.abspath(sys.argv[1]),os.path.abspath(sys.argv[2])
import bpy
from rig import *
import trimesh,headparts as HP,plait; from mathutils.bvhtree import BVHTree; from scipy.sparse import coo_matrix,diags
K=W1.HEIGHT/W1.ADULT; ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); D=np.load('dress.npz')
su=np.load('/tmp/mhrm/suit2.npz'); sV=su['V']*K; sQ=su['Q']; sT=np.r_[sQ[:,[0,1,2]],sQ[:,[0,2,3]]]; he=np.load('/tmp/mhrm/help.npz',allow_pickle=True); HN=[str(x) for x in he['names']]; sh=np.load('/tmp/mhrm/shapes.npz'); KN=[k for k in sh.files if np.abs(sh[k]).max()>1e-5]; SH=np.stack([sh[k]*K for k in KN],1).astype('f4')
names=nm+['eye_l','eye_r']+[f'plait_{a}_{k}' for a in 'lr' for k in(1,2,3)]+HN; parent=par+[ix['Head']]*2; [parent.append(ix['Head'] if k==1 else len(parent)-1) for a in 'lr' for k in(1,2,3)]; o0=len(parent); BB=np.concatenate([B,np.tile(np.eye(4),(8,1,1))])
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]*K; BB=np.concatenate([BB,M[None]]); parent.append(names.index(str(he['par'][k])))
nx={a:i for i,a in enumerate(names)}; NW=len(names); sW=np.zeros((len(sV),NW),'f4'); sW[:,:74]=he['W'][:,:74]; sW[:,o0:]=he['W'][:,74:]
def nrm(V,T): n=np.zeros_like(V); q=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],q) for c in range(3)]; return nr(n+1e-15)
qe=lambda q:np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]
def adj(n,e): A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=(A>0).astype(float); return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
im=lambda f,q=92,s=None:cv2.imencode('.jpg',cv2.imread(f) if s is None else cv2.resize(cv2.imread(f),(s,s),interpolation=cv2.INTER_AREA),[1,q])[1].tobytes(); sN=nrm(sV,sT); tr=cKDTree(sV); parts=[]
def ride(P,k=10,soft=.010,rounds=0,A=None):   # what of the body lies under a point of cloth: bones and bend shapes
    d,i=tr.query(P,k=k); w=np.exp(-((d-d[:,:1])/soft)**2)*np.where((P[:,None,0]*sV[i][...,0]<0)&(np.abs(P[:,None,0])>.004)&(P[:,None,1]<.63),0,1)+1e-9; w/=w.sum(1,keepdims=True); W=(sW[i]*w[...,None]).sum(1); M=(SH[i]*w[...,None,None]).sum(1)
    for _ in range(rounds): W=.5*W+.5*(A@W); M=.5*M+.5*(A@M.reshape(len(P),-1)).reshape(M.shape)
    return W,M
def pack(P,F,N,uvc,W,M,name,**k):   # uvc: a place in the picture for each corner; -> a part with bones, shapes and their light
    key=np.c_[F.ravel(),(uvc.reshape(-1,2)*8192).round().astype(int)]; _,a,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=F.ravel()[a]; u=uvc.reshape(-1,2)[a]; Wv=W; j=np.argsort(-Wv,1)[:,:4]; w=np.take_along_axis(Wv,j,1); q5=np.sort(Wv,1)[:,-5][:,None]; w=np.maximum(w-q5,1e-6); w/=w.sum(1,keepdims=True); p=dict(V=P[vi],vi=vi,N=N[vi],uv=u,F=inv.reshape(-1,3),J=j[vi],W=w[vi].astype('f4'),name=name,**k)
    if M is not None:
        ok=[i for i in range(M.shape[1]) if np.abs(M[:,i]).max()>.0006]; p['morph']=[];p['mnorm']=[];p['mnames']=[]
        N0=nrm(P,F)
        for i in ok: m=M[:,i]*(np.linalg.norm(M[:,i],axis=1)>1.5e-4)[:,None]; p['morph'].append(m[vi].astype('f4')); p['mnorm'].append((nrm(P+m,F)-N0)[vi].astype('f4')); p['mnames'].append(KN[i])
        if not ok: [p.pop(a) for a in('morph','mnorm','mnames')]
    parts.append(p); return p
def lip(P,F,W,M,t):   # an open edge turns in to the skin: cloth has a thickness
    e=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; _,i,n=np.unique(np.sort(e,1),axis=0,return_index=True,return_counts=True); E=e[i[n==1]]; u,iv=np.unique(E,return_inverse=True); iv=iv.reshape(-1,2); N=nrm(P,F); tan=np.zeros((len(P),3)); [np.add.at(tan,E[:,c],P[E[:,1]]-P[E[:,0]]) for c in(0,1)]; into=nr(np.cross(N,nr(tan)))[u]; o=len(P); m=len(u)
    P2=np.r_[P,P[u]-N[u]*t,P[u]-N[u]*t*1.2+into*.008]; a,b=E[:,0],E[:,1]; c,d=iv[:,0]+o,iv[:,1]+o; F2=np.r_[F,np.c_[b,a,c],np.c_[b,c,d],np.c_[d,c,c+m],np.c_[d,c+m,d+m]]; return P2,F2,np.r_[W,W[u],W[u]],(None if M is None else np.concatenate([M,M[u],M[u]])),np.r_[np.arange(o),u,u]
E_,H_,S_=[np.array(B[ix[a],:3,3]) for a in('lowerarm_l','hand_l','upperarm_l')]; ax_=[S_,E_,H_]
def cyl(P,F,mid,up,per,scale=1.):   # threads round and along something round; corners of one face never lie on two sides of the seam
    r=P-mid; g=nr(np.cross(up,[0,0,1.] if abs(up[2])<.8 else [0,1.,0])); h=np.cross(up,g); a=np.arctan2(r@g,r@h)/(2*np.pi); c=a[F]; c=np.where(c-c[:,:1]>.5,c-1,np.where(c-c[:,:1]<-.5,c+1,c)); return c*per
def knit_uv(P,F,s=.105):
    cen=P[F].mean(1); arm=np.abs(cen[:,0])>np.interp(cen[:,1],[.80,.95,1.0,1.06],[.170,.150,.128,.108]); o=np.zeros((len(F),3,2)); o[...,0]=cyl(P,F,np.array([0,0,.02]),np.array([0,1.,0]),round(.74/s)); o[...,1]=P[F][...,1]/s
    for sg in(1,-1):
        q=P*[sg,1,1]; k=arm&(cen[:,0]*sg>0); dU=nr(E_-S_); dL=nr(H_-E_); low=(q-E_)@nr(dU+dL)>0; fl=low[F].any(1)
        for part,mid,up,o_ in((k&~fl,S_,dU,0),(k&fl,E_,dL,np.linalg.norm(E_-S_))): o[part,:,0]=cyl(q,F[part],mid,up,round(.30/s)); o[part,:,1]=-((q-mid)@up+o_)[F[part]]/s
    return o
tri=lambda q:np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
# ---- jumper
P,q=D['jumper_V'],D['jumper_Q']; q=q[(P[q][...,1].min(1)>.752)|(np.abs(P[q][...,0]).max(1)>.17)]; u_=np.unique(q); r_=np.zeros(len(P),int); r_[u_]=np.arange(len(u_)); P,q=P[u_],r_[q];   # tucked in: what is under the skirt is not there
A=adj(len(P),qe(q)); F=tri(q); W,M=ride(P,rounds=6,A=A); JV,JF,JW,JM=P,F,W,M; Jt=cKDTree(P); JN=nrm(P,F); JB=BVHTree.FromPolygons(P.tolist(),F.tolist()); P2,F2,W2,M2,src=lip(P,F,W,M,.0022); pack(P2,F2,nrm(P2,F2),knit_uv(P2,F2),W2,M2,'maia_knit',rough=.95,col=im('cloth/knit_col.png'),nrm=im('cloth/knit_nrm.png'))
def onj(P,k=8):   # what lies on the jumper goes with it
    d,i=Jt.query(P,k=k); w=1/(d+.002)**2; w/=w.sum(1,keepdims=True); return (JW[i]*w[...,None]).sum(1),(JM[i]*w[...,None,None]).sum(1)
def over(P,g,b=None):   # g off the jumper, never less
    P=P.copy()
    for i,p in enumerate(P):
        c,n,_,d=(b or JB).find_nearest(p.tolist()); c,n=np.array(c),np.array(n); P[i]=p+n*max(0,g-(p-c)@n)
    return P
# the rolled-up cuffs: two turns of ribbed wool, thick, and the bound neck
def tube(C,R_,prof,name,tex,uvs,edge=1):   # C: ring of points; R_: outward; prof: (out, along) pairs; the ring's own bones
    pass
def roll(rim,axis,prof,name,rep,tex='knitrib'):
    n=len(rim); mid=rim.mean(0); out=nr(rim-mid-axis*((rim-mid)@axis)[:,None]); P=np.stack([rim+out*a+axis*b for a,b in prof],1); I=np.arange(n*len(prof)).reshape(n,-1); q=np.stack([I[:,:-1],np.roll(I,-1,0)[:,:-1],np.roll(I,-1,0)[:,1:],I[:,1:]],-1).reshape(-1,4); F=tri(q); V=P.reshape(-1,3); 
    if (np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])*(V[F].mean(1)-mid)).sum()<0: F=F[:,::-1]
    l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(np.array(prof),axis=0),axis=1))]; u=np.stack(np.meshgrid(np.arange(n)/n*rep,l/.05,indexing='ij'),-1).reshape(-1,2); U=u[F]; c=U[...,0]; U[...,0]=np.where(c.max(1,keepdims=True)-c>rep/2,c+rep,c); Wr,Mr=onj(rim,6); r_=len(prof); W=np.repeat(Wr,r_,0); M=np.repeat(Mr,r_,0); pack(V,F,nrm(V,F),U,W,M,name,rough=.95,col=im(f'cloth/{tex}_col.png'),nrm=im(f'cloth/{tex}_nrm.png')); return V,F
def ring_of(pts,mid,axis,n):   # an even ring through scattered edge points
    r=pts-mid; g=nr(np.cross(axis,[0,0,1.] if abs(axis[2])<.8 else [0,1.,0])); h=np.cross(axis,g); a=np.arctan2(r@g,r@h); t=np.arange(n)/n*2*np.pi-np.pi; B_=lambda t:np.stack([f(j*t) for j in range(6) for f in((np.cos,np.sin) if j else(np.cos,))],1); c=np.linalg.lstsq(B_(a),np.c_[np.hypot(r@g,r@h),r@axis],rcond=None)[0]; o=B_(t)@c; return mid+(g*np.sin(t)[:,None]+h*np.cos(t)[:,None])*o[:,:1]+axis*o[:,1:]
e=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; _,i_,n_=np.unique(np.sort(e,1),axis=0,return_index=True,return_counts=True); rim=np.unique(e[i_[n_==1]])
for sg,a in((1,'l'),(-1,'r')):
    R_=rim[(JV[rim][:,0]*sg>.18)]; axl=nr((H_-E_)*[sg,1,1]); rg_=ring_of(JV[R_],JV[R_].mean(0),axl,72); roll(rg_,axl,[(-.0016,.002),(.0010,.006),(.0052,.0065),(.0078,.0030),(.0084,-.006),(.0080,-.016),(.0062,-.0225),(.0030,-.0235),(.0012,-.022)],'maia_knit_cuff_'+a,12)
R_=rim[(JV[rim][:,1]>1.05)]; nk=ring_of(JV[R_],JV[R_].mean(0),np.array([0,1.,0]),96); roll(nk,np.array([0,1.,0]),[(.0004,-.013),(.0030,-.012),(.0040,-.006),(.0036,.001),(.0018,.0042),(-.0008,.0035),(-.0022,-.001),(-.0024,-.010)],'maia_knit_neck',16)
# ---- breeches
P,q=D['breeches_V'].copy(),D['breeches_Q']; A=adj(len(P),qe(q)); F=tri(q); sB=BVHTree.FromPolygons(sV.tolist(),sT.tolist())
for i_ in range(len(P)):   # the skirt lies on them: it presses the wide wool flat, only the legs' ends stay wide
    c_,n_,_,_=sB.find_nearest(P[i_].tolist()); c_,n_=np.array(c_),np.array(n_); h_=(P[i_]-c_)@n_; k_=ss(P[i_][1],.375,.41)*.8; P[i_]-=n_*max(0,h_-.0045)*.62*k_
P=.5*P+.5*(A@P); w_=np.array([np.linalg.norm(np.array(sB.find_nearest(p_.tolist())[0])-p_) for p_ in P]); print('breeches off the skin mm',np.percentile(w_*1000,[1,50,99]).round(1)); W,M=ride(P,rounds=5,A=A); cen=P[F].mean(1); u=np.zeros((len(F),3,2))
for s_ in(1,-1): k=cen[:,0]*s_>0; u[k,:,0]=cyl(P,F[k],np.array([s_*.09,0,.02]),np.array([0,1.,0]),4)
u[...,1]=P[F][...,1]/.10; P2,F2,W2,M2,src=lip(P,F,W,M,.002); u2=np.zeros((len(F2),3,2)); u2[:len(u)]=u; u2[len(u):,:,1]=.3; pack(P2,F2,nrm(P2,F2),u2,W2,M2,'maia_breeches',rough=.95,col=im('cloth/wool_col.png'),nrm=im('cloth/wool_nrm.png'))
# what her hands meet where the skirt lies over the legs: never drawn
LP=P+nrm(P,F)*(.0145*ss(P[:,1],.385,.41))[:,None]; pack(LP,F,nrm(LP,F),np.zeros((len(F),3,2)),W,M,'maia_lap')
# ---- pinafore: skirt (laid by game/src/foot/hem.ts), band, bib, straps that cross behind, buttons, two pockets
linen=dict(rough=.93,col=im('cloth/linen_col.png'),nrm=im('cloth/linen_nrm.png')); nw,nc=56,264; y0,zc=float(D['waist'][1]),float(D['waist'][2])
def skirt(seed=5):
    rg=np.random.default_rng(seed); r0=ring_of(D['skirt_V'][:D['skirt_grid'][1]],np.array([0,y0,zc]),np.array([0,1.,0]),nc); a=np.arctan2(r0[:,0],r0[:,2]-zc); o=np.argsort(a); a=a[o]; rad=np.hypot(r0[o,0],r0[o,2]-zc); a=np.linspace(-np.pi,np.pi,nc,endpoint=False); rad=np.interp(a,np.arctan2(r0[o,0],r0[o,2]-zc),rad,period=2*np.pi); f=np.linspace(0,1,nw)**.9
    def folds(n,am,sd):   # folds of uneven breadth, round on the outside and narrow in the valley
        r=np.random.default_rng(sd); w=r.uniform(.55,1.45,n); e=np.r_[0,np.cumsum(w)]/w.sum()*2*np.pi-np.pi; i=np.clip(np.searchsorted(e,a,side='right')-1,0,n-1); u=(a-e[i])/(e[i+1]-e[i]); s_=r.uniform(.55,1.2,n)[i]; return am*s_*(np.sin(np.pi*u)**.75-.62)
    A1,A2,A3=folds(44,.0042,1),folds(21,.0125,2),folds(9,.010,3); G=np.zeros((nw,nc,3)); L=.42
    for i,x in enumerate(f):
        s=(np.roll(A2,int(3*x*np.sin(3*x)))*ss(x,.04,.65)+A3*ss(x,.25,1)+A1*(1-ss(x,.12,.6)))*ss(x,-.02,.05); r=rad+.004+.058*x+.012*ss(x,0,.2)+s; G[i]=np.stack([np.sin(a)*r,y0-L*x+0*a,zc+np.cos(a)*r],1)
    return G,np.stack([np.stack([np.sin(q_)*np.interp(q_,a,rad,period=2*np.pi)+np.sin(q_)*(.004+.058*x+.012*ss(x,0,.2)),y0-L*x+0*q_,zc+np.cos(q_)*(np.interp(q_,a,rad,period=2*np.pi)+.004+.058*x+.012*ss(x,0,.2))],1) for q_ in [np.arange(32)/32*2*np.pi-np.pi] for x in np.linspace(0,1,11)])
G,NET=skirt(); P=G.reshape(-1,3); Lr=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=2).mean(1))]; cr=np.linalg.norm(np.roll(G,-1,1)-G,axis=2).mean(0); cr=np.r_[0,np.cumsum(cr)]; rep=round(cr[-1]/.10); 
def skw(V): t=ss(y0-V[:,1],.03,.16)[:,None]; W=np.zeros((len(V),NW),'f4'); a,_=onj(V); W[:]=a*(1-t); W[:,nx['pelvis']]+=t[:,0]; return W
def grid_uv(r0,r1,c0,c1,G,closed):
    I=np.arange(G.shape[0]*G.shape[1]).reshape(G.shape[:2]); C2=np.roll(I,-1,1) if closed else I[:,1:]; C1=I if closed else I[:,:-1]; q=np.stack([C1[:-1],C1[1:],C2[1:],C2[:-1]],-1); n=q.shape[1]; a=cr[:-1][c0:c0+n]/cr[-1]*rep; b=cr[1:][c0:c0+n]/cr[-1]*rep; l0=-Lr[r0:r1-1]/.10; l1=-Lr[r0+1:r1]/.10; A_,L0=np.meshgrid(a,l0); B2,L1=np.meshgrid(b,l1); U=np.stack([np.stack([A_,L0],-1),np.stack([A_,L1],-1),np.stack([B2,L1],-1),np.stack([B2,L0],-1)],2); q=q.reshape(-1,4); U=U.reshape(-1,4,2); return np.r_[q[:,[0,1,2]],q[:,[0,2,3]]],np.r_[U[:,[0,1,2]],U[:,[0,2,3]]]
F,U=grid_uv(0,nw,0,nc,G,True); 
if (nrm(P,F)*(P-[0,0,zc])*[1,0,1]).sum()<0: F=F[:,::-1]; U=U[:,::-1]
PN=nrm(P,F).reshape(nw,nc,3); rr=np.hypot(G[...,0],G[...,2]-zc); from scipy.ndimage import gaussian_filter1d as g1; fo=rr-g1(rr,9,axis=1,mode='wrap'); fold=.56+.44*np.clip(.66+fo/.024,0,1); SV=[P];SF=[F];SU=[U];SK=[fold.ravel()]; so=len(P)
def sew(V,F_,U_,k):
    global so
    SV.append(V); SF.append(F_+so); SU.append(U_); SK.append(k); so+=len(V)
def patch(rs,cs,lift):   # a piece of cloth sewn on: it goes with the folds under it, a little calmer than they are
    g_=G[np.ix_(rs,cs)]; n_=PN[np.ix_(rs,cs)]; s_=g_.copy()
    for _ in range(6): s_[1:-1,1:-1]=.25*(s_[:-2,1:-1]+s_[2:,1:-1]+s_[1:-1,:-2]+s_[1:-1,2:])
    d_=((s_-g_)*n_).sum(2,keepdims=True); Q_=g_+n_*(np.maximum(d_,0)+lift); e_=np.ones(Q_.shape[:2]); e_[:,[0,-1]]=0; e_[-1]=0; Q_=np.where(e_[...,None]>0,Q_,g_+n_*.0004); I=np.arange(Q_.shape[0]*Q_.shape[1]).reshape(Q_.shape[:2]); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); Fp=tri(q); V=Q_.reshape(-1,3); uu=np.stack([np.tile(np.r_[0,np.cumsum(np.linalg.norm(np.diff(Q_[0],axis=0),axis=1))],(len(rs),1))/.10+.3,np.repeat((-Lr[rs]/.10)[:,None],len(cs),1)],-1).reshape(-1,2)
    if (nrm(V,Fp)*n_.reshape(-1,3)).sum()<0: Fp=Fp[:,::-1]
    sew(V,Fp,uu[Fp],1+fold[np.ix_(rs,cs)].ravel())
    top_=np.concatenate([Q_[:1],Q_[:1]-n_[:1]*.0018,g_[2:3]+n_[2:3]*.0003]); I=np.arange(3*len(cs)).reshape(3,-1); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); sew(top_.reshape(-1,3),tri(q),np.zeros((len(q)*2,3,2)),np.full(3*len(cs),1.75))
for s_ in(1,-1): mid=int((s_*.66+np.pi)/(2*np.pi)*nc); patch(np.arange(15,34),np.arange(mid-17,mid+18)%nc,.0026)
SV,SF,SU,SK=np.concatenate(SV),np.concatenate(SF),np.concatenate(SU),np.concatenate(SK); pk=pack(SV,SF,nrm(SV,SF),SU,skw(SV),None,'maia_skirt',two=True,**linen); 
# place of every point on the net of skirt.ts: round, down, how far off; and its normal seen from there
def cr(t): return .5*np.stack([-t+2*t*t-t**3,2-5*t*t+3*t**3,t+4*t*t-3*t**3,-t*t+t**3],-1)
def crd(t): return .5*np.stack([-1+4*t-3*t*t,-10*t+9*t*t,1+8*t-9*t*t,-2*t+3*t*t],-1)
def lay_net(u,v):
    R_,C_=11,32; X=np.concatenate([2*NET[:1]-NET[1:2],NET,2*NET[-1:]-NET[-2:-1]]); i=np.floor(u).astype(int); j=np.minimum(np.floor(v).astype(int),R_-2); f=u-i; g_=v-j; q=X[(j[:,None,None]+np.arange(4)[None,:,None]).clip(0,12),(i[:,None,None]+np.arange(-1,3)[None,None])%C_]; a,ad,b_,bd=cr(f),crd(f),cr(g_),crd(g_); e_=lambda y,x:np.einsum('ny,nx,nyxc->nc',y,x,q); return e_(b_,a),e_(b_,ad),e_(bd,a)
V_=pk['V']; at_u=(np.arctan2(V_[:,0],V_[:,2]-zc)+np.pi)/(2*np.pi)*32%32; at_v=np.clip((y0-V_[:,1])/.42*10,0,10)
for _ in range(6):   # nearest place on the net
    p_,du,dv=lay_net(at_u,at_v); d_=V_-p_; at_u=(at_u+(d_*du).sum(1)/(du*du).sum(1))%32; at_v=np.clip(at_v+(d_*dv).sum(1)/(dv*dv).sum(1),0,10)
p_,du,dv=lay_net(at_u,at_v); n_=nr(np.cross(dv,du)); d_=V_-p_; of=(d_*n_).sum(1); print('fold heights mm',(of.min()*1000).round(1),(of.max()*1000).round(1),'left over mm',(np.linalg.norm(d_-n_*of[:,None],axis=1).max()*1000).round(2),'net faces out',((n_*(V_-[0,0,zc])*[1,0,1]).sum(1)>0).mean()); of=np.where(of<0,of*.65,of); t_=nr(du); b2=np.cross(n_,t_); w_=SK[pk['vi']]; w_=np.where(w_>1,w_+1-.0,w_); pk['skirt']=np.stack([at_u,at_v,of,(w_%1-.56)/.44+2*(w_>1)],1); pk['skirtn']=np.stack([(pk['N']*t_).sum(1),(pk['N']*n_).sum(1),(pk['N']*b2).sum(1)],1)
# band
top=G[0]; bd=ring_of(top,np.array([0,y0,zc]),np.array([0,1.,0]),160); prof=[(.0005,-.020),(.0035,-.0195),(.0042,-.010),(.0042,.006),(.0035,.0155),(.0005,.016)]
def lay(V,F,U,name,g=.003,**k):
    V=over(V,g); N=nrm(V,F); W,M=onj(V); return pack(V,F,N,U,W,M,name,**(linen|k))
mid=bd.mean(0); o_=nr((bd-mid)*[1,0,1]); V=np.stack([bd+o_*a+np.array([0,b,0]) for a,b in prof],1).reshape(-1,3); I=np.arange(len(V)).reshape(160,-1); q=np.stack([I[:,:-1],np.roll(I,-1,0)[:,:-1],np.roll(I,-1,0)[:,1:],I[:,1:]],-1).reshape(-1,4); F=tri(q); F=F if (nrm(V,F)*np.repeat(o_,6,0)).sum()>0 else F[:,::-1]; u=np.stack(np.meshgrid(np.arange(160)/160*6,np.array([p[1] for p in prof])/.1,indexing='ij'),-1).reshape(-1,2)[F]; c=u[...,0]; u[...,0]=np.where(c.max(1,keepdims=True)-c>3,c+6,c); lay(V,F,u,'maia_band',.0035)
# bib
nxg,nyg=46,60; gx=np.linspace(-1,1,nxg); gy=np.linspace(0,1,nyg); yb0,yb1=y0+.004,1.000; X_,Y_=np.meshgrid(gx,gy); wd=.074+.012*(1-Y_); Pb=np.stack([X_*wd,yb0+(yb1-yb0-.004*X_**2)*Y_,0*X_],-1)
for i in range(nyg):
    for j in range(nxg):
        p=Pb[i,j]; h=JB.ray_cast((float(p[0]),float(p[1]),.4),(0,0,-1)); Pb[i,j,2]=h[0][2]+.004
for _ in range(25): Pz=Pb[...,2].copy(); Pz[1:-1,1:-1]=.25*(Pz[:-2,1:-1]+Pz[2:,1:-1]+Pz[1:-1,:-2]+Pz[1:-1,2:]); Pb[...,2]=np.maximum(Pb[...,2],Pz)
V=Pb.reshape(-1,3); I=np.arange(nyg*nxg).reshape(nyg,nxg); q=np.stack([I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]],-1).reshape(-1,4); F=tri(q); V=over(V,.0035); W,M=onj(V); P2,F2,W2,M2,src=lip(V,F,W,M,.0022); u=(V[:,:2]/.10)[src]; pack(P2,F2,nrm(P2,F2),u[F2],W2,M2,'maia_bib',**linen); bibB=BVHTree.FromPolygons(np.r_[JV,V].tolist(),np.r_[JF,F+len(JV)].tolist())
def ribbon(C,w,name,g,b,t=.0018,uv0=0,**k):
    C=C.copy()
    for r in range(70):
        C[1:-1]=.4*C[1:-1]+.3*(C[:-2]+C[2:]); C=over(C,g,b)
        for i_ in range(2,len(C)-2):   # a strap spans the hollow of the back, but the jumper is loose and fills most of it
            q_=np.array(b.find_nearest(C[i_].tolist())[0][:]); w_=C[i_]-q_; l_=np.linalg.norm(w_); C[i_]-=w_/max(l_,1e-9)*max(0,l_-g-.0015)*.5
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(C,axis=0),axis=1))]; C=np.stack([np.interp(np.linspace(0,s[-1],len(C)),s,C[:,j]) for j in range(3)],1); T=nr(np.gradient(C,axis=0)); N=np.array([b.find_nearest(p.tolist())[1][:] for p in C])
    for _ in range(14): C[1:-1]=.4*C[1:-1]+.3*(C[:-2]+C[2:])   # a sewn strap runs in a calm line; what goes under is lifted out again below
    T=nr(np.gradient(C,axis=0))
    for _ in range(40): N[1:-1]=nr(.4*N[1:-1]+.3*(N[:-2]+N[2:]))
    Sd=nr(np.cross(T,N)); m=7; Q_=np.stack([C+Sd*w*x/2 for x in np.linspace(-1,1,m)],1); V=over(Q_.reshape(-1,3),g,b); I=np.arange(len(V)).reshape(-1,m); q=np.stack([I[:-1,:-1],I[1:,:-1],I[1:,1:],I[:-1,1:]],-1).reshape(-1,4); F=tri(q); F=F if (nrm(V,F)*np.repeat(N,m,0)).sum()>0 else F[:,::-1]; W,M=onj(V); P2,F2,W2,M2,src=lip(V,F,W,M,t); u=np.stack([np.tile(np.linspace(-w/2,w/2,m),len(C)),np.repeat(np.linspace(0,s[-1],len(C)),m)],1)/.10; pack(P2,F2,nrm(P2,F2),(u+uv0)[src][F2],W2,M2,name,**(linen|k)); return C,N
from scipy.interpolate import CubicSpline as CS
bk=lambda x,y:np.array(JB.ray_cast((x,y,-.4),(0,0,1))[0][:]); fr=lambda x,y:np.array(JB.ray_cast((x,y,.4),(0,0,-1))[0][:])
for s_ in(1,-1):
    yt=np.array(JB.ray_cast((s_*.066,1.4,.012),(0,-1,0))[0][:]); kn_=np.array([fr(s_*.058,.968),fr(s_*.060,1.02),yt,bk(s_*.046,1.00),bk(0,.905),bk(-s_*.050,y0+.004)]); t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(kn_,axis=0),axis=1))]; C=CS(t,kn_)(np.linspace(0,t[-1],110)); C,N=ribbon(C,.032,f'maia_strap{s_}',.0068 if s_>0 else .0088,bibB,uv0=.37*s_)
    # bone button on the bib, and one behind
    for at in(4,104):
        c=C[at]+N[at]*.0022; n=N[at]; a=nr(np.cross(n,[0,1.,0])); b_=np.cross(n,a); th=np.arange(24)/24*2*np.pi; V=[c+n*.0012]; [V.append(c+(a*np.cos(x)+b_*np.sin(x))*r+n*h) for r,h in((.0035,.0010),(.0055,.0016),(.0066,.0012),(.0068,.0),(.0066,-.0025)) for x in th]; F=[[0,1+k,1+(k+1)%24] for k in range(24)]+[f for i in range(4) for k in range(24) for f in([1+i*24+k,25+i*24+k,1+i*24+(k+1)%24],[1+i*24+(k+1)%24,25+i*24+k,25+i*24+(k+1)%24])]; V,F=np.array(V),np.array(F); F=F if (nrm(V,F)@n).sum()>0 else F[:,::-1]; w,m=onj(c[None]); pack(V,F,nrm(V,F),np.zeros((len(F),3,2)),np.repeat(w,len(V),0),np.repeat(m,len(V),0),f'maia_button{s_}_{at}',rough=.45,col=cv2.imencode('.jpg',np.full((8,8,3),(150,172,186),'u1'))[1].tobytes())
# ---- skin where it shows
dV=sc(d['body|V']); g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); dQ=d['body|Q']; dU=d['body|uv']; near,ni=tr.query(dV); W_=sW[ni]; M_=SH[ni]; fr_=lambda P:(np.c_[np.abs(P[:,0]),P[:,1:]]-E_)@(H_-E_)/((H_-E_)@(H_-E_)); tf=fr_(dV); isa=(np.abs(dV[:,0])>.24)&(dV[:,1]>.6); kny=float(D['kn'])
sA=cv2.imread('/home/user/mpfb_home/data/skins/young_african_female/young_darkskinned_female_diffuse.png').astype(float); sC=cv2.imread('/home/user/mpfb_home/data/skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png').astype(float); skin=np.exp(np.log(sA+1)*W1.SKIN[0]+np.log(sC+1)*W1.SKIN[1])-1
if os.path.exists('lmk/skin_bgr.npy'):   # in the tone of her own face: every place keeps its own shade, but weaker (a child's hands and knees are smooth)
    hU=d['body|uv'][((dV:=sc(d['body|V']))[d['body|Q']][...,1].mean(1)<.95)&(np.abs(dV[d['body|Q']][...,0]).mean(1)>.24)&(d['body|grp|body'][d['body|Q']]>.99).all(1)].reshape(-1,2); mS=np.median(skin[((1-hU[:,1])*skin.shape[0]).astype(int).clip(0,skin.shape[0]-1),(hU[:,0]*skin.shape[1]).astype(int).clip(0,skin.shape[1]-1)],0); lo_=cv2.GaussianBlur(skin.astype('f4'),(0,0),6); skin=np.load('lmk/skin_bgr.npy')*np.array([.93,.95,.97])*(np.maximum(lo_,3)/mS)**.62*(np.maximum(skin,3)/np.maximum(lo_,3))**.75
cv2.imwrite('/tmp/maia_skin.png',skin.clip(0,255).astype('u1')); paint=skin.copy(); kf=dQ; from collections import defaultdict
uvv=np.zeros((len(dV),2)); uvv[dQ.ravel()]=dU.reshape(-1,2); HH,WW=skin.shape[:2]; rg=np.random.default_rng(4)
def dab(at,rad,rgb,much,seed,facing):   # a spot on the skin, in metres
    d_=np.linalg.norm(dV-at,axis=1); q=np.where(g&(d_<rad*2.2)&(nrm(dV,tri(dQ[g[dQ].all(1)]))@facing>.2))[0]; from scipy.interpolate import LinearNDInterpolator as LI; px=uvv[q]*[WW,HH]; px[:,1]=HH-px[:,1]; x0,y0_=np.floor(px.min(0)).astype(int); x1,y1=np.ceil(px.max(0)).astype(int); X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0_,y1)); D_=LI(px,dV[q]-at)(X,Y); r_=np.linalg.norm(D_,axis=2); nz=cv2.GaussianBlur(np.random.default_rng(seed).normal(size=X.shape).astype('f4'),(0,0),max(2,X.shape[1]/14)); nz/=nz.std(); fine=cv2.GaussianBlur(np.random.default_rng(seed+1).normal(size=X.shape).astype('f4'),(0,0),1.); fine/=fine.std(); a=(1-ss(r_/rad+.22*nz,.62,.80))*much; a=np.nan_to_num(a)[...,None]; t=skin[y0_:y1,x0:x1]; halo=np.nan_to_num((1-ss(r_/rad+.12*nz,.7,1.5)))[...,None]*.25*much; t[:]=t*(1-halo)+t*np.array([.72,.70,1.06])*halo; t[:]=t*(1-a)+np.array(rgb[::-1],float)*np.exp(.16*fine)[...,None]*a; return X.shape
fk=lambda x,y:dV[g&(np.abs(dV[:,0]-x)<.012)&(np.abs(dV[:,1]-y)<.012)][np.argmax(dV[g&(np.abs(dV[:,0]-x)<.012)&(np.abs(dV[:,1]-y)<.012)][:,2])]
kx=J[ix['calf_l']][0]; print('scabs',[dab(fk(kx+a,kny+b),r_,(98,50,38),m,s,np.array([0,0,1.])) for a,b,r_,m,s in((.004,-.004,.013,.9,3),(-.012,-.020,.007,.8,5),(.014,-.024,.005,.75,7),(-.004,.014,.004,.6,9))])
dn_=nr(np.array(B[ix['hand_r'],:3,3])-J[ix['middle_01_r']]); [dab(J[ix[k]]*.35+J[ix[k2]]*.65+0,r_,(28,36,66),m,s,f_) for k,k2,r_,m,s in(('index_02_r','index_03_r',.0085,.55,11),('index_03_r','index_03_r',.011,.6,12),('middle_02_r','middle_03_r',.008,.5,13),('thumb_02_r','thumb_03_r',.009,.4,14)) for f_ in(np.array([0,1.,0]),)]
sk=cv2.imencode('.jpg',skin.clip(0,255).astype('u1'),[1,93])[1].tobytes()
# ---- her own face: form out of the sculpt, colour out of the photographs (mhead_fit.py, mhead_tex.py)
fh=np.load('fit_head.npz'); fu=np.load('fit_uv.npz'); vO=sc(d['body|V']); moved=fh['V']-vO; dV=dV+moved; dU=dU.astype(float).copy(); dU[fu['fm']]=np.stack([fu['O'][...,0],1-fu['O'][...,1]],-1); hsk=cv2.imencode('.jpg',cv2.imread('fit_col.png'),[1,93])[1].tobytes(); hnr=cv2.imencode('.jpg',cv2.imread('fit_nrm.png'),[1,92])[1].tobytes()
fh_t=cKDTree(vO[g]); fh_i=np.where(g)[0]
def follow(V): dd,nn_=fh_t.query(V,k=6); q=1/(dd+1e-3); return V+(moved[fh_i[nn_]]*q[...,None]).sum(1)/q.sum(1)[:,None]   # lashes, teeth: with the skin beside them
# the balls first: they lie as deep behind the lids as on the clean head, and no lid may be nearer to the ball than there
ey=sc(d['high-poly|V']); E0=np.array([(lambda p:(p.min(0)+p.max(0))/2)(ey[ey[:,0]*s_>0]) for s_ in(1,-1)]); RB=np.ptp(ey[ey[:,0]>0][:,1])/2; EYES=E0+np.array([(fh['a'][[362,263]]-fh['b'][[362,263]]).mean(0),(fh['a'][[33,133]]-fh['b'][[33,133]]).mean(0)])
zE=[]; RB=.0117   # a ten-year-old's eye is 23 mm wide. (MakeHuman's own ball is 31, larger than its socket, and came out through the lids)
for i_,sd_ in enumerate(('left','right')):
    q_=np.where(g&(np.linalg.norm(dV-EYES[i_],axis=1)<.022))[0]; zz=np.linspace(-.014,.006,201); ok_=[]
    for z in zz:   # as far forward as the inside of both lids lets it
        v_=dV[q_]-(EYES[i_]+[0,0,z]); r1=np.linalg.norm(v_,axis=1); k_=v_[:,2]>r1*.55; ok_.append((r1[k_]-RB).min()>.0002)
    z=zz[np.where(ok_)[0].max()] if any(ok_) else (zE[-1] if zE else -.0024); zE=zE+[z]; EYES[i_][2]+=z; print(sd_,'eye moved mm',round(z*1000,1),any(ok_))
HP.R=RB
LID=(d['body|key|eye-left-closure']+d['body|key|eye-right-closure'])*S*0;   # the photograph's own eyes: open as they are
az=np.arctan2(dV[:,0],dV[:,2]-J[ix['neck_01']][2]); col=1.128-.022*np.cos(az)*(np.cos(az)>0)+.006*(np.cos(az)<0); nn=nrm(dV,tri(dQ[g[dQ].all(1)]))
P=dV+LID; dn=np.clip((col-.004-P[:,1])/.03,0,1)*(np.hypot(P[:,0],P[:,2])<.13)*(P[:,1]>1.0); P-=nn*(dn*.006)[:,None]; P-=nn*(isa*.004*ss(-tf,-.40,-.32))[:,None]
def sub(k):
    q=dQ[k]; u=dU[k]; F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; U=np.r_[u[:,[0,1,2]],u[:,[0,2,3]]].astype(float).copy(); U[...,1]=1-U[...,1]; ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); return F[ok],U[ok]
gq=g[dQ].all(1); yq=dV[dQ][...,1]; cen=dV[dQ].mean(1); kh=gq&(yq.min(1)>1.0)&((yq-col[dQ]).min(1)>-.034)&(np.abs(cen[:,0])<.105)&fu['fm']; F,U=sub(kh); full_n=nrm(P,tri(dQ[gq]))
Kq=lambda a:d['body|key|'+a]*S; mk={'blink_L':Kq('eye-left-closure')*fh['open_'][1],'blink_R':Kq('eye-right-closure')*fh['open_'][0],'brow_up_L':Kq('eyebrows-left-up'),'brow_up_R':Kq('eyebrows-right-up'),'mouth_open':Kq('mouth-open'),'smile':Kq('mouth-corner-puller'),'pucker':Kq('mouth-pursing'),'worry':Kq('eyebrows-left-inner-up')+Kq('eyebrows-right-inner-up'),'frown':Kq('eyebrows-left-down')+Kq('eyebrows-right-down'),'squint_L':Kq('eye-left-slit')*.5,'squint_R':Kq('eye-right-slit')*.5,'sneer':Kq('nose-compression'),'press':Kq('mouth-compression')}
def small(P,F,N,U,W,name,mk=None,**k):   # a part made of the body's own points
    u=np.unique(F); r=np.zeros(len(P),int); r[u]=np.arange(len(u)); p=pack(P[u],r[F],N[u],U,W[u],None,name,**k)
    if mk:
        t=cKDTree(P[u]); i=u[t.query(p['V'])[1]]; T_=tri(dQ[gq]); p['morph']=[m[i].astype('f4') for m in mk.values()]; p['mnorm']=[(nrm(P+m,T_)-full_n)[i].astype('f4') for m in mk.values()]; p['mnames']=list(mk)
    return p
small(P,F,full_n,U,W_,'maia_head',mk,rough=.55,col=hsk,nrm=hnr)
gone=lambda k,sel:(k&sel)
ka=gq&(isa[dQ].all(1))&(tf[dQ].min(1)>.22); F,U=sub(ka); u=np.unique(F); r=np.zeros(len(P),int); r[u]=np.arange(len(u)); pack(P[u],r[F],full_n[u],U,W_[u],M_[u],'maia_hands',rough=.55,col=sk)
sockR,sockL=kny-.045,kny-.150; P3=P.copy()
kk=gq&(~isa[dQ].any(1))&(yq.min(1)>.10)&(yq.max(1)<kny+.075)&(np.where(cen[:,0]>0,sockL,sockR)-.02<yq.min(1)); F,U=sub(kk); u=np.unique(F); r[u]=np.arange(len(u)); pack(P[u],r[F],full_n[u],U,W_[u],M_[u],'maia_knees',rough=.55,col=sk)
# ---- socks: the right one up, the left one slid down in folds
lk=gq&(~isa[dQ].any(1))&(yq.max(1)<.55)&(yq.min(1)>.03); lF=tri(dQ[lk])
def sock(s_,top_,slid):
    lb=BVHTree.FromPolygons(dV.tolist(),lF[dV[lF][:,:,0].mean(1)*s_>0].tolist()); n=72; th=np.arange(n)/n*2*np.pi; ys=np.r_[np.linspace(.108,top_-.024,int((top_-.13)/(.0022 if slid else .005))),top_-.0225,top_-.018,top_-.012,top_-.006,top_-.0015,top_,top_-.0008,top_-.008]; R_=[]
    for m,y in enumerate(ys):
        q=dV[(np.abs(dV[:,1]-y)<.012)&(dV[:,0]*s_>.01)&g]; c=np.array([(q[:,0].min()+q[:,0].max())/2,y,(q[:,2].min()+q[:,2].max())/2]); t=top_-y; r=[]
        for a in th:
            u=np.array([np.sin(a),0,np.cos(a)]); h=lb.ray_cast((c+u*.12).tolist(),(-u).tolist(),.12); o=.0024
            if slid: o+=(ss(y,.142,.158)*(1-ss(t,.018,.026)*.0))*(.0012+.0042*(.5+.5*np.sin(t*2*np.pi/.0155+1.1*np.sin(a+1)+.6*np.sin(2*a+.5)))**1.5*ss(t,.012,.028))
            if m<len(ys)-8+6 and t<.0235: o+=.0011
            if m>=len(ys)-2: o-=.0026
            r.append((.12-h[3])+o if h[0] else np.nan)
        r=np.array(r); k=np.isnan(r); r[k]=np.interp(th[k],th[~k],r[~k],period=2*np.pi) if k.any() else 0; yy=y+(.0022*np.sin(th+2*s_)+.0012*np.sin(2*th))*(1-ss(t,0,.05)); R_.append(np.stack([c[0]+np.sin(th)*r,yy,c[2]+np.cos(th)*r],1))
    P=np.stack(R_); 
    for _ in range(2): P[:-8]=.5*P[:-8]+.25*(np.roll(P,1,1)+np.roll(P,-1,1))[:-8]
    I=np.arange(P.shape[0]*n).reshape(-1,n); q=np.stack([I[:-1],np.roll(I,-1,1)[:-1],np.roll(I,-1,1)[1:],I[1:]],-1).reshape(-1,4); F=tri(q); V=P.reshape(-1,3); l=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=2).mean(1))]; u=np.stack(np.meshgrid(l/.06,np.arange(n)/n*4,indexing='ij'),-1)[...,::-1].reshape(-1,2)[F]; c=u[...,0]; u[...,0]=np.where(c.max(1,keepdims=True)-c>2,c+4,c); W,M=ride(V,k=8); pack(V,F,nrm(V,F),u,W,M,'maia_sock_'+('l' if s_>0 else 'r'),rough=.95,col=im('cloth/rib_col.png'),nrm=im('cloth/rib_nrm.png'))
sock(-1,sockR,False); sock(1,sockL,True)
# ---- boots (stand-in until the sculpted one is there): MakeHuman's laced shoe, a size too big
def asset(k,V=None): V=sc(d[k+'|V']) if V is None else V; q,uv=d[k+'|Q'],d[k+'|uv']; F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; U=np.r_[uv[:,[0,1,2]],uv[:,[0,2,3]]].astype(float).copy(); U[...,1]=1-U[...,1]; ok=(F[:,0]!=F[:,1])&(F[:,1]!=F[:,2])&(F[:,0]!=F[:,2]); W=np.zeros((len(V),NW),'f4'); W[:,:74]=full(d[k+'|W']); return V,F[ok],U[ok],W
import glob; tex=lambda p:(sorted(glob.glob('/home/user/mpfb_home/data/'+p)) or [None])[0]
V,F,U,W=asset('shoes04'); f_=tex('clothes/shoes04/*diffuse*.png') or tex('clothes/shoes04/*.png'); print('boot picture',f_)
ok=~((U[...,0].min(1)>.80)&(U[...,1].max(1)<.29)); F,U=F[ok],U[ok]
for s_ in(1,-1): k=V[:,0]*s_>0; m=V[k].mean(0); V[k]=np.c_[(V[k][:,0]-m[0])*1.05+m[0],V[k][:,1],(V[k][:,2]-V[k][:,2].min())*1.05+V[k][:,2].min()]
bi=cv2.imread(f_).astype(float); gl=bi.mean(2,keepdims=True); gl=gl/45; bt=np.array([34,52,82.])*gl.clip(.25,2.2)**.8; leather=dict(rough=.6,col=cv2.imencode('.jpg',cv2.resize(bt.clip(0,255).astype('u1'),(1024,1024)),[1,92])[1].tobytes()); u_=np.unique(F); r=np.zeros(len(V),int); r[u_]=np.arange(len(u_)); V,W,F=V[u_],W[u_],r[F]; pack(V,F,nrm(V,F),U,W,None,'maia_shoe_boots',two=True,**leather)
rg=np.random.default_rng(8); from cv2 import GaussianBlur as gb; q_=gb(rg.normal(size=(512,512)).astype('f4'),(0,0),1.1)+3*gb(rg.normal(size=(512,512)).astype('f4'),(0,0),9)*3; q_=q_/q_.std(); lc=np.array([40,60,93.])*np.exp(.09*q_)[...,None]; lea=dict(rough=.62,col=cv2.imencode('.jpg',lc.clip(0,255).astype('u1'))[1].tobytes())
for s_ in(1,-1):
    top_=.142; k=gq&(cen[:,0]*s_>0)&(~isa[dQ].any(1))&(yq.min(1)>.040)&(yq.max(1)<top_+.014); f3,u3=sub(k); u_=np.unique(f3); X=dV[u_].copy(); n=nr(nn[u_]*[1,.15,1]); X[:,1]=np.minimum(X[:,1],top_+.004*np.cos(np.arctan2(n[:,0],n[:,2]))**2); X+=n*(.0070+.0015*ss(X[:,1],.10,.142))[:,None]; r=np.zeros(len(dV),int); r[u_]=np.arange(len(u_)); f3=r[f3]
    A_=adj(len(X),np.r_[f3[:,[0,1]],f3[:,[1,2]],f3[:,[2,0]]]); in_=np.ones(len(X),bool); e_=np.sort(np.r_[f3[:,[0,1]],f3[:,[1,2]],f3[:,[2,0]]],1); e_,c_=np.unique(e_,axis=0,return_counts=True); in_[e_[c_==1]]=False
    for _ in range(6): X[in_]=.5*X[in_]+.5*(A_@X)[in_]
    mid=np.array([X[:,0].mean(),0,np.median(X[X[:,1]>.10][:,2])]); P2,F2,W2,M2,src=lip(X,f3,W_[u_],None,.0028); uu=np.zeros((len(F2),3,2)); uu[...,0]=cyl(P2,F2,mid,np.array([0,1.,0]),2); uu[...,1]=P2[F2][...,1]/.12; pack(P2,F2,nrm(P2,F2),uu,W2,None,f'maia_shoe_shaft{s_}',two=True,**lea)
    sb=BVHTree.FromPolygons(X.tolist(),f3.tolist()); LV=[];LF=[]; ys=[.082,.097,.112,.127]; ho=[[np.array(sb.ray_cast((mid[0]+x,y,mid[2]+.12),(0,0,-1))[0][:])+[0,0,.0014] for x in(-.011,.011)] for y in ys]; path=[ho[0][0],ho[0][1],ho[1][0],ho[1][1],ho[2][0],ho[2][1],ho[3][0],ho[3][1]]; run=[(ho[0][0],ho[0][1])]+[(ho[i][0],ho[i+1][1]) for i in range(3)]+[(ho[i][1],ho[i+1][0]) for i in range(3)]+[(ho[3][0],ho[3][1])]; c0=ho[3][0]*.5+ho[3][1]*.5+[0,0,.004]; bow=[[c0+np.array([sx*(.020*np.sin(t_*np.pi)*(1.0)+.002),-.016*np.sin(t_*np.pi)*.9+.007*np.sin(2*t_*np.pi),.003*np.sin(t_*np.pi)]) for t_ in np.linspace(0,1,14)] for sx in(1,-1)]+[[c0+np.array([sx*.013*t_,-.026*t_,.002-.003*t_]) for t_ in np.linspace(0,1,8)] for sx in(1,-1)]
    def cord(C,rd=.0011):
        C=np.array(C); T_=nr(np.gradient(C,axis=0)); a_=nr(np.cross(T_,[0,0,1.])+1e-9); b_=np.cross(T_,a_); o=len(LV); m=6
        for c,p_,q_ in zip(C,a_,b_): [LV.append(c+(p_*np.cos(t)+q_*np.sin(t))*rd) for t in np.arange(m)/m*2*np.pi]
        for i in range(len(C)-1):
            for j in range(m): x0,x1=o+i*m+j,o+i*m+(j+1)%m; LF.extend([[x0,x1,x0+m],[x1,x1+m,x0+m]])
    for p_,q_ in run: C=np.array([p_+(q_-p_)*t for t in np.linspace(0,1,7)]); C=np.array([[*c[:2],max(c[2],(sb.ray_cast((c[0],c[1],mid[2]+.12),(0,0,-1))[0] or c)[2]+.0014)] for c in C]); cord(C)
    [cord(C) for C in bow]; LV,LF=np.array(LV),np.array(LF); w_=ride(LV,k=6)[0]; pack(LV,LF,nrm(LV,LF),np.zeros((len(LF),3,2)),w_,None,f'maia_shoe_lace{s_}',two=True,rough=.85,col=cv2.imencode('.jpg',np.full((8,8,3),(30,38,48),'u1'))[1].tobytes())
# ---- eyes, teeth, brows, lashes
ey=sc(d['high-poly|V']); eyes=[]; 
for s_ in(1,-1): p_=ey[ey[:,0]*s_>0]; eyes.append((p_.min(0)+p_.max(0))/2)
eyes=np.array(eyes); eyes0=eyes.copy(); a_,b_=fh['a'],fh['b']; eyes=eyes+np.array([(a_[[362,263]]-b_[[362,263]]).mean(0),(a_[[33,133]]-b_[[33,133]]).mean(0)]); print('eyes set'); eyes=EYES
print('eye balls',eyes.round(4),'half size mm',round(HP.R*1000,2)); tmp=[]; HP.eye(eyes,BB,tmp); tmp[0]['name']='maia_eyes'; parts.append(tmp[0]); BB[nx['eye_l'],:3,3],BB[nx['eye_r'],:3,3]=eyes
bt_=cKDTree(dV[g]); gi=np.where(g)[0]
for k_,nme,f_,al in(('teeth_base','maia_teeth','teeth/teeth_base/teeth.png',None),('eyelashes01','maia_lash','eyelashes/eyelashes01/eyelashes01.png',.45)):
    V,F,U,W=asset(k_); 
    if k_=='eyelashes01':   # a child's lower lashes are down one hardly sees; the upper ones are fine
        c_=V[F].mean(1); lo_=np.array([c_[i,1]<E0[0 if c_[i,0]>0 else 1][1]-.0005 for i in range(len(F))]); F,U=F[~lo_],U[~lo_]
    V=follow(V) if k_[:5]!='teeth' else V+(fh['a'][[13,14,61,291]]-fh['b'][[13,14,61,291]]).mean(0); V=V+(LID[gi[bt_.query(V)[1]]] if k_[:3]=='eye' else 0)+(nn[gi[bt_.query(V)[1]]]*.0006 if k_[:4]=='eyeb' else 0); p=pack(V,F,nrm(V,F),U,W,None,nme,rough=.35 if al is None else .8,two=al is not None,col=open(tex(f_),'rb').read() if al is None else (lambda a:cv2.imencode('.png',np.dstack([np.full(a.shape[:2]+(3,),(30,40,58) if 'brow' in f_ else (12,14,18),'u1'),np.clip(cv2.GaussianBlur(a[...,3].astype('f4'),(0,0),.7)*1.0,0,255).astype('u1')]))[1].tobytes())(cv2.imread(tex(f_),-1)),**({'alpha':al} if al else {}))
    i=gi[bt_.query(p['V'])[1]]; m=[x[i].astype('f4') for x in mk.values()]
    if al is None: low=(p['V'][:,1]<np.median(p['V'][:,1]))[:,None]; m=[x[i]*0 for x in mk.values()]; mo=Kq('mouth-open')[g]; ch=mo[np.argsort(mo[:,1])[:60]].mean(0); m[4]=(np.repeat(ch[None]*.8,len(i),0)*low).astype('f4')
    p['morph']=[np.asarray(x,'f4') for x in m]; p['mnorm']=[np.zeros_like(p['V'],'f4') for _ in m]; p['mnames']=list(mk)
# ---- hair
hq=dQ[kh]; hF=tri(hq); sol=[(p['V'],p['F']) for p in parts if p['name'] in('maia_knit','maia_knit_neck','maia_bib','maia_strap1','maia_strap-1')]+[(dV,hF)]; o=0; VV=[];FF=[]
for v,f in sol: VV.append(v); FF.append(f+o); o+=len(v)
E_v=fh['V'][fh['vi']][fh['ear'].astype(bool)]; W1.EARS=[(E_v[E_v[:,0]*s_>0].min(0)+E_v[E_v[:,0]*s_>0].max(0))/2 for s_ in(1,-1)]; W1.LINE=fh['a'][10,1]-eyes[:,1].mean()+W1.LINEUP
first={}; plait.hair(parts,dV,hF,eyes.mean(0),W1,nx,None,BVHTree.FromPolygons(np.concatenate(VV).tolist(),np.concatenate(FF).tolist()),first)
for a in 'lr':
    for k in(1,2,3): BB[nx[f'plait_{a}_{k}'],:3,3]=first[a][k-1]
for p in parts:
    if 'bone' in p: p['J']=np.zeros((len(p['V']),4),int); p['J'][:,0]=nx[p.pop('bone')]; p['W']=np.zeros((len(p['V']),4),'f4'); p['W'][:,0]=1
print('waist radius',np.hypot(G[0,:,0],G[0,:,2]-zc).mean().round(3),'hem y',G[-1,:,1].min().round(3),G[-1,:,1].max().round(3)); write(OUT,parts,names,BB,parent)
# which parts hang as a skirt: hem.ts asks for a number per point
json.dump({'t':{a:(np.linalg.inv(BB[par[i]])@BB[i] if par[i]>=0 else BB[i])[:3,3].tolist() for i,a in enumerate(nm)},'skirt':[p['name'] for p in parts if 'skirt' in p],'net':NET.reshape(-1,3).round(5).tolist()},open(NODES,'w'))
print([(p['name'],len(p['V']),len(p['F']),len(p.get('morph',[]))) for p in parts]); print('faces',sum(len(p['F']) for p in parts)); assert all(p['F'].max()<len(p['V']) for p in parts)

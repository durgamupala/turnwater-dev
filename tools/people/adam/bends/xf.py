# xf.py : how her surface must look at a given bend (MHR's real-scan shape change carried over), and the skin with helper bones that the shapes sit on
from mhr import *; from scipy.spatial import cKDTree; from scipy.spatial.transform import Rotation as R; from scipy.sparse import coo_matrix,diags,vstack; from scipy.sparse.linalg import splu; from scipy.optimize import least_squares
s=np.load('/tmp/mhr_adam/suit2.npz'); V=s['V']; Q=s['Q']; C=s['C']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; nm=[str(a) for a in s['names']]; par=s['parent']; B=s['B']; Jn=B[:,:3,3]; W0=s['W'].astype(float); ix={a:i for i,a in enumerate(nm)}; n0=len(V)
f=np.load('/tmp/mhr_adam/fit.npz'); P0=f['p'].astype(float); idn=f['I']; sc=f['S']; mw=f['mw']; Fm=F.astype(int)
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def nrm(V,T): n=np.zeros_like(V); q=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],q) for c in range(3)]; return nr(n)
HELP=[(k+'_'+a,like+'_'+a) for a in 'lr' for k,like in(('knee','calf'),('elbow','lowerarm'),('hip','thigh'),('shoulder','upperarm'),('wrist','hand'),('ankle','foot'),('armroll','upperarm'),('armmid','upperarm'),('thighroll','thigh'),('foreroll','lowerarm'))]
HP={'knee':'thigh','elbow':'upperarm','hip':'pelvis','shoulder':'clavicle','wrist':'lowerarm','ankle':'calf','armroll':'upperarm','armmid':'upperarm','thighroll':'thigh','foreroll':'lowerarm'}
hn=[h for h,_ in HELP]; hx={h:74+i for i,h in enumerate(hn)}; Jh=np.array([Jn[ix[l]] for _,l in HELP]); 
for a in 'lr': Jh[hn.index('foreroll_'+a)]=Jn[ix['lowerarm_'+a]]*(1/3)+Jn[ix['hand_'+a]]*(2/3)
def share(W):
    W=np.c_[W,np.zeros((len(W),len(hn)))].copy()
    def mid(h,A,b,k=1.):   # what two bones share goes to the helper that turns halfway
        a=W[:,A].sum(1); m=np.minimum(a,W[:,b])*k; W[:,A]*=(1-m/np.maximum(a,1e-9))[:,None]; W[:,b]-=m; W[:,hx[h]]+=2*m
    for a in 'lr':
        fing=[i for i,x in enumerate(nm) if x.endswith('_'+a) and x[:4] in('hand','inde','midd','ring','pink','thum')]
        mid('knee_'+a,[ix['thigh_'+a]],ix['calf_'+a]); mid('ankle_'+a,[ix['calf_'+a]],ix['foot_'+a]); mid('elbow_'+a,[ix['upperarm_'+a]],ix['lowerarm_'+a]); mid('wrist_'+a,[ix['lowerarm_'+a]],ix['hand_'+a]); mid('hip_'+a,[ix[x] for x in('pelvis','spine_01','spine_02')],ix['thigh_'+a]); mid('shoulder_'+a,[ix[x] for x in('clavicle_'+a,'spine_03','spine_02','neck_01')],ix['upperarm_'+a])
        for h,p,c,t0,t1 in(('thighroll_','thigh_','calf_',.10,.50),('armroll_','upperarm_','lowerarm_',.32,.92)):
            A,Bc=Jn[ix[p+a]],Jn[ix[c+a]]; t=((V-A)@(Bc-A))/((Bc-A)@(Bc-A)); k=1-ss(t,t0,t1); q=W[:,ix[p+a]]*k; W[:,ix[p+a]]-=q; W[:,hx[h+a]]+=q
        A,Bc=Jn[ix['upperarm_'+a]],Jn[ix['lowerarm_'+a]]; t=((V-A)@(Bc-A))/((Bc-A)@(Bc-A)); tot=W[:,ix['upperarm_'+a]]+W[:,hx['armroll_'+a]]; u=np.clip((t-.15)/.85,0,1)*2; W[:,hx['armroll_'+a]]=tot*np.clip(1-u,0,1); W[:,hx['armmid_'+a]]+=tot*(1-np.abs(1-u)); W[:,ix['upperarm_'+a]]=tot*np.clip(u-1,0,1)
        A,Bc=Jn[ix['lowerarm_'+a]],Jn[ix['hand_'+a]]; t=((V-A)@(Bc-A))/((Bc-A)@(Bc-A)); q=W[:,ix['lowerarm_'+a]]*ss(t,.25,.8); W[:,ix['lowerarm_'+a]]-=q; W[:,hx['foreroll_'+a]]+=q
    W=np.maximum(W-np.sort(W,1)[:,[-5]],0); i=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,i,1); w/=w.sum(1,keepdims=True); O=np.zeros_like(W); np.put_along_axis(O,i,w,1); return O
# trunk: the bones' shares change evenly from hip to neck (blurred by true distance), or every bow draws a line under the chest and blotches on the back
def even(V,W,T,s_=.045):
    arm=W[:,[i for i,x in enumerate(nm) if x[:-2] in('upperarm','lowerarm','hand') or x[:4] in('inde','midd','ring','pink','thum')]].sum(1); m=ss(V[:,1],.96,1.03)*(1-ss(V[:,1],1.36,1.42))*(1-ss(arm,.02,.3)); i=np.where(m>0)[0]; ar=np.zeros(len(V)); a=np.linalg.norm(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]),axis=1); [np.add.at(ar,T[:,c],a) for c in range(3)]
    j=np.where((V[:,1]>.86)&(V[:,1]<1.52)&(arm<.3))[0]; mm=cKDTree(V[i]).sparse_distance_matrix(cKDTree(V[j]),.11,output_type='coo_matrix'); K=coo_matrix((np.exp(-(mm.data/s_)**2)*ar[j][mm.col],(mm.row,mm.col)),shape=(len(i),len(j))).tocsr(); K=diags(1/np.asarray(K.sum(1)).ravel())@K; o=W.copy(); o[i]+=(K@W[j]-W[i])*m[i,None]; return o
W0=even(V,W0,T); W=share(W0); JJ=np.r_[Jn,Jh]
def short(a,b): a,b=nr(a),nr(b); c=np.cross(a,b); n=np.linalg.norm(c); return R.identity() if n<1e-9 else R.from_rotvec(c/n*np.arctan2(n,a@b))
half=lambda a,b,k=.5:a*R.from_rotvec((a.inv()*b).as_rotvec()*k)
ALL=[i for i,x in enumerate(nm)]
def rig(D):   # D: turns from the made pose for the bones that are named; the rest follow the parent. -> D and place for all, helpers by bend.ts
    G=[None]*74; X=np.zeros((74,3))
    for i,x in enumerate(nm):
        p=par[i]; G[i]=D[x] if x in D else (G[p] if p>=0 else R.identity()); X[i]=Jn[i] if p<0 else X[p]+G[p].apply(Jn[i]-Jn[p])
    H={}
    for a in 'lr':
        for up,b1,b2,b3,h1,h2,h3,r1 in(('clavicle_','upperarm_','lowerarm_','hand_','shoulder_','elbow_','wrist_','armroll_'),('pelvis','thigh_','calf_','foot_','hip_','knee_','ankle_','thighroll_')):
            U=G[ix[up if up=='pelvis' else up+a]]; A,Fo,Cc=G[ix[b1+a]],G[ix[b2+a]],G[ix[b3+a]]; d1=nr(Jn[ix[b2+a]]-Jn[ix[b1+a]]); no=U*short(d1,U.inv().apply(A.apply(d1))); H[h1+a]=half(U,no); H[r1+a]=no; H[h2+a]=half(A,Fo); H[h3+a]=half(Fo,Cc)
        H['armmid_'+a]=half(H['armroll_'+a],G[ix['upperarm_'+a]]); H['foreroll_'+a]=G[ix['lowerarm_'+a]]
    for k,(h,like) in enumerate(HELP):
        p=ix[HP[h[:-2]]+('' if h.startswith('hip') else h[-2:])]; X=np.r_[X,[X[p]+G[p].apply(Jh[k]-Jn[p])]]; G.append(H[h])
    return np.array([g.as_matrix() for g in G]),X
def skin(D,V=V,W=W,d=None):
    G,X=rig(D); P=V if d is None else V+d; o=np.zeros_like(P); M=np.zeros((len(P),3,3))
    for b in range(len(G)):
        k=W[:,b]>0
        if k.any(): o[k]+=W[k,b,None]*((P[k]-JJ[b])@G[b].T+X[b]); M[k]+=W[k,b,None,None]*G[b]
    return o,M
# ---- MHR side
MJ={'pelvis':1,'spine_01':34,'spine_02':35,'spine_03':37,'neck_01':110,'Head':113,'thigh_l':2,'calf_l':3,'foot_l':5,'thigh_r':18,'calf_r':19,'foot_r':21,'clavicle_l':74,'upperarm_l':75,'lowerarm_l':76,'hand_l':78,'clavicle_r':38,'upperarm_r':39,'lowerarm_r':40,'hand_r':42}
def mrun(dp,cor=True): v,sk=run(P0+dp,idn,sc,cor); return v[0],sk[0]
Vm0,Sk0=mrun(np.zeros(136)); q0=R.from_quat(Sk0[:,3:7])
def turns(sk): q=R.from_quat(sk[:,3:7])*q0.inv(); return {a:q[i] for a,i in MJ.items()}
em=np.r_[Fm[:,[0,1]],Fm[:,[1,2]],Fm[:,[2,0]]]; Am=coo_matrix((np.ones(len(em)),(em[:,0],em[:,1])),shape=(len(Vm0),)*2).tocsr(); Am=((Am+Am.T)>0).astype(float); Am=diags(1/np.maximum(np.asarray(Am.sum(1)).ravel(),1))@Am
def frames(V,T): a=V[T[:,1]]-V[T[:,0]]; b=V[T[:,2]]-V[T[:,0]]; return np.stack([a,b,nr(np.cross(a,b))],2)
E0=np.linalg.inv(frames(Vm0,Fm)); ar=np.linalg.norm(np.cross(Vm0[Fm[:,1]]-Vm0[Fm[:,0]],Vm0[Fm[:,2]]-Vm0[Fm[:,0]]),axis=1); tot=np.zeros(len(Vm0)); [np.add.at(tot,Fm[:,c],ar) for c in range(3)]
def grads(Vp,n=1):
    G=frames(Vp,Fm)@E0; g=np.zeros((len(Vm0),9)); [np.add.at(g,Fm[:,c],G.reshape(-1,9)*ar[:,None]) for c in range(3)]; g/=tot[:,None]
    for _ in range(n): g=.5*g+.5*(Am@g)
    return g
Nm=nrm(Vm0,Fm); cen=V[T].mean(1); cn=nr(np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]])); Dk,Ik=cKDTree(Vm0).query(cen,k=10,workers=4)
c_=(cn[:,None]*Nm[Ik]).sum(2); wk=np.exp(-(Dk/np.maximum(Dk[:,:1]+.002,.006))**2)*np.clip(c_-.1,0,1)**2+1e-12; wk/=wk.sum(1,keepdims=True)
# edges of her triangles, weighed; anchors
E=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; et=np.tile(np.arange(len(T)),3); cot=[]
for a,b,c in((0,1,2),(1,2,0),(2,0,1)): u=V[T[:,a]]-V[T[:,c]]; w=V[T[:,b]]-V[T[:,c]]; cot.append((u*w).sum(1)/(np.linalg.norm(np.cross(u,w),axis=1)+1e-12))
cot=np.clip(np.concatenate(cot),.05,8); De=coo_matrix((np.r_[-np.ones(len(E)),np.ones(len(E))],(np.tile(np.arange(len(E)),2),np.r_[E[:,0],E[:,1]])),shape=(len(E),n0)).tocsr(); Lw=De.T@diags(cot)
solid=W.max(1); tip=W0[:,[i for i,x in enumerate(nm) if x[:4] in('hand','inde','midd','ring','pink','thum','ball','foot','Head')]].sum(1); anc=1e-4+.03*ss(solid,.985,.9999)+3*ss(tip,.8,.98); LU=splu((Lw@De+diags(anc)).tocsc()); e0=V[E[:,1]]-V[E[:,0]]
Dv,Iv=cKDTree(Vm0).query(V,k=8,workers=4); nv=nrm(V,T); cv=(nv[:,None]*Nm[Iv]).sum(2); wv=np.exp(-(Dv/np.maximum(Dv[:,:1]+.003,.008))**2)*np.clip(cv-.1,0,1)**2+1e-12; wv/=wv.sum(1,keepdims=True)
def bound(Vp,g): return ((Vp[Iv]+np.einsum('nkij,nkj->nki',g[Iv].reshape(n0,8,3,3),V[:,None]-Vm0[Iv]))*wv[...,None]).sum(1)   # her surface carried by the scan model's surface itself
SH=[Jn[ix['upperarm_l']]+[-.02,-.03,0]]; bm=(1-ss(np.linalg.norm(V-SH[0],axis=1),.11,.17)); ancB=anc+.25*bm; LUB=splu((Lw@De+diags(ancB)).tocsc())
def target(dp,cor=True,shoulder=False):
    Vp,sk=mrun(dp,cor); D=turns(sk); lb,M=skin(D); g=grads(Vp); G=(g[Ik]*wk[...,None]).sum(1).reshape(-1,3,3); tv=tip[T].mean(1); k=ss(tv,.3,.8)[:,None,None]; Mt=M[T].mean(1); G=G*(1-k)+Mt*k
    e=np.einsum('nij,nj->ni',G[et],e0)
    if shoulder: y=bound(Vp,g); x=LUB.solve(Lw@e+anc[:,None]*lb+(.25*bm)[:,None]*y); return x,lb,M,D,Vp,sk
    x=LU.solve(Lw@e+anc[:,None]*lb); return x,lb,M,D,Vp,sk
def unskin(x,lb,M):   # the shape, in the made pose
    U,S,Vt=np.linalg.svd(M); S=np.maximum(S,.35); inv=np.einsum('nji,nj,nkj->nik',Vt,1/S,U); return np.einsum('nij,nj->ni',inv,x-lb)
def solve(joint,goal,idx,dp0=None):   # MHR's own angles for a wanted turn of a bone
    base=np.zeros(136) if dp0 is None else dp0.copy(); j=MJ[joint]
    def e(a): d=base.copy(); d[idx]=a; return (goal.inv()*turns(mrun(d,False)[1])[joint]).as_rotvec()
    a=np.full(len(idx),.02); lam=1e-3; f=e(a)
    for _ in range(40):
        J_=np.stack([(e(a+h)-e(a-h))/.04 for h in np.eye(len(idx))*.02],1); st=-np.linalg.solve(J_.T@J_+lam*np.eye(len(idx)),J_.T@f); st*=min(1,.5/np.linalg.norm(st)); g=e(a+st)
        if np.linalg.norm(g)<np.linalg.norm(f): a=a+st; f=g; lam=max(lam*.4,1e-6)
        else: lam=lam*8
        if np.linalg.norm(f)<2e-3 or lam>1e3: break
    base[idx]=a; return base,np.degrees(np.linalg.norm(f))
if __name__=='__main__': np.savez('/tmp/mhr_adam/help.npz',names=hn,like=[l for _,l in HELP],par=[HP[h[:-2]]+('' if h.startswith('hip') else h[-2:]) for h in hn],J=Jh,W=W.astype('f4'))

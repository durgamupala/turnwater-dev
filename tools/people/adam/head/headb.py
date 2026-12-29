# headb.py EX.npz OUT.npz : head, eyes, teeth, tongue and lashes with all face movements, nothing else (cut out of barebind.py by headb_make)
import os,person as W1
# bind.py EX.npz OUT.glb NODES.json : her pieces on the hero's 74 bones (same names, order, parents, directions), with her own joint places
import sys,json,io,cv2,numpy as np; sys.path.insert(0,'rc'); from glb import write; from scipy.spatial.transform import Rotation as R; from scipy.spatial import cKDTree
d=dict(np.load(sys.argv[1])); sk=np.load('rc/skel.npz'); nm=[str(x) for x in sk['names']]; par=[int(x) for x in sk['parent']]; ix={a:i for i,a in enumerate(nm)}; H0=sk['M']; nr=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
bn=[str(x) for x in d['bn']]; S=W1.HEIGHT/(d['body|V'][d['body|grp|HelperGeometry']<.01][:,1].max()-d['shoes04|V'][:,1].min()); y0=d['shoes04|V'][:,1].min(); sc=lambda V:(V-[0,y0,0])*S; print('scale',S)
ren={'root':'Root','Head':'head'}; bh=sc(d['bh']); bt=sc(d['bt']); J=np.zeros((74,3)); got=np.zeros(74,bool)
for i,a in enumerate(nm):
    b=ren.get(a,a)
    if b in bn: J[i]=bh[bn.index(b)]; got[i]=True
    elif '_04_leaf' in a: J[i]=bt[bn.index(a.replace('_04_leaf','_03'))]; got[i]=True
    elif 'ball_leaf' in a: J[i]=bt[bn.index(a.replace('ball_leaf','ball'))]; got[i]=True
J[0]=0
# frames: a bone keeps the hero's direction, turned by as much as her limb hangs away from his T pose
B=np.tile(np.eye(4),(74,1,1)); B[:,:3,:3]=H0[:,:3,:3]
def turn(a,b): a,b=nr(a),nr(b); return R.from_rotvec(np.cross(a,b)/max(1e-9,np.linalg.norm(np.cross(a,b)))*np.arccos(np.clip(a@b,-1,1))).as_matrix()
P=json.load(open('rc/pose.json')); Wr={n:(lambda A:A/np.linalg.norm(A,axis=0))(np.array(m).reshape(4,4).T[:3,:3]) for n,m in P.items() if n in ix}
FL={'thumb':(6,8,8),'index':(6,14,8),'middle':(10,18,10),'ring':(14,20,11),'pinky':(16,22,12)}
for s in 'lr':
    X=np.array([1. if s=='l' else -1.,0,0]); j=lambda a:J[ix[a+'_'+s]]
    Tu=turn(X,j('lowerarm')-j('upperarm')); Tl=turn(Tu@X,j('hand')-j('lowerarm'))@Tu
    y=nr(j('middle_01')-j('hand')); t=j('index_01')-j('pinky_01'); t=nr(t-y*(t@y)); palm=np.cross(t,y) if s=='r' else np.cross(y,t)
    # hand: in the T pose fingers go along X, the palm looks down, the first finger's side ahead
    T0=np.stack([X,np.array([0,0,1.]),np.array([0,-1.,0])],1); Th=np.stack([y,t,palm],1)@T0.T; assert np.linalg.det(Th)>0
    f=nr(j('hand')-j('lowerarm')); q=R.from_matrix(Th@Tl.T).as_rotvec()@f; Tl=R.from_rotvec(f*q*.5).as_matrix()@Tl; print(s,'roll of the hand beside the arm',np.degrees(q).round(0))
    for a,T in(('upperarm',Tu),('lowerarm',Tl),('hand',Th)): B[ix[a+'_'+s],:3,:3]=T@H0[ix[a+'_'+s],:3,:3]
    J[ix['hand_%s_attach'%s]]=j('hand')+y*.07+palm*.02; B[ix['hand_%s_attach'%s],:3,:3]=Th@H0[ix['hand_%s_attach'%s],:3,:3]; got[ix['hand_%s_attach'%s]]=True
    S0=Wr['hand_'+s]@B[ix['hand_'+s],:3,:3].T
    for f_,A in FL.items():
        Sx=S0.copy()
        for k in(1,2,3):
            i=ix[f'{f_}_0{k}_{s}']; a=J[i]; b=j(f'{f_}_0{k+1}' if k<3 else f'{f_}_04_leaf'); u=nr(b-a); ax=nr(np.cross(u,nr(palm*.75-t*.65) if f_=='thumb' else palm)); Sx=Sx@R.from_rotvec(np.radians(A[k-1])*ax).as_matrix(); B[i,:3,:3]=np.linalg.inv(Sx)@Wr[f'{f_}_0{k}_{s}']
        B[ix[f'{f_}_04_leaf_{s}'],:3,:3]=B[ix[f'{f_}_03_{s}'],:3,:3]
B[:,:3,3]=J
for i in range(74):
    if not got[i]: p=par[i]; B[i,:3,3]=B[p,:3,3]+(H0[i,:3,3]-H0[p,:3,3])*.93; print('bone she has no use for',nm[i])
# ---- pieces
def weights(W,V):
    o=np.zeros((len(W),74),'f4')
    for k,b in enumerate(bn): o[:,ix[{'Root':'root','head':'Head'}.get(b,b)]]+=W[:,k]
    i4=np.argsort(-o,1)[:,:4]; w=np.take_along_axis(o,i4,1); return i4,w/w.sum(1,keepdims=True)
def piece(k,V,keep=None,off=None):
    Q=d[k+'|Q']; uv=d[k+'|uv']
    if keep is not None: Q,uv=Q[keep],uv[keep]
    T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); U=np.concatenate([uv[:,[0,1,2]],uv[:,[0,2,3]]]); ok=(T[:,0]!=T[:,1])&(T[:,1]!=T[:,2])&(T[:,0]!=T[:,2]); T,U=T[ok],U[ok]
    n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],f) for c in range(3)]; n=nr(n+1e-12)
    key=np.c_[T.ravel(),(U.reshape(-1,2)*16384).round().astype(int)]; _,a,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=T.ravel()[a]; u=U.reshape(-1,2)[a].copy(); u[:,1]=1-u[:,1]
    i4,w=weights(d[k+'|W'][vi],V[vi]); return dict(V=V[vi],N=n[vi],uv=u,F=inv.reshape(-1,3),J=i4,W=w,vi=vi)
def normals(V,Q):
    T=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); n=np.zeros_like(V); f=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],f) for c in range(3)]; return nr(n+1e-12)
def jpg(im,s=1024,q=93): im=cv2.resize(im[...,:3],(s,s),interpolation=cv2.INTER_AREA); return cv2.imencode('.jpg',im,[1,q])[1].tobytes()
def png(im,s=512): return cv2.imencode('.png',cv2.resize(im,(s,s),interpolation=cv2.INTER_AREA))[1].tobytes()
A='/home/user/mpfb_home/data/'; rd=lambda p:cv2.imread(A+p,-1); parts=[]
wr_=np.load('wr.npz'); body0=sc(d['body|V']); body=wr_['V']; hu=np.load('h_uv.npz'); d['body|uv']=d['body|uv'].copy(); d['body|uv'][hu['fm']]=np.stack([hu['O'][...,0],1-hu['O'][...,1]],-1); g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); W=d['body|W']; hand=sum(W[:,bn.index(b)] for b in bn if b[:4] in('hand','inde','midd','ring','pink','thum')); Q=d['body|Q']; gb=g.copy(); q=gb[Q].all(1)&((body[Q][...,1].min(1)>1.36)&(np.abs(body[Q][...,0]).max(1)<.16))
hd=piece('body',body,q); base=d['body|key|mouth-open']*0; K=lambda a:d['body|key|'+a]*S; mk={'blink_L':K('eye-left-closure'),'blink_R':K('eye-right-closure'),'brow_up_L':K('eyebrows-left-up'),'brow_up_R':K('eyebrows-right-up'),'mouth_open':K('mouth-open'),'smile':K('mouth-corner-puller'),'pucker':K('mouth-pursing'),'worry':K('eyebrows-left-inner-up')+K('eyebrows-right-inner-up'),'frown':K('eyebrows-left-down')+K('eyebrows-right-down'),'squint_L':K('eye-left-slit')*.5,'squint_R':K('eye-right-slit')*.5,'sneer':K('nose-compression'),'press':K('mouth-compression')}
left=body[np.argmax(np.abs(K('eye-left-closure')).sum(1))][0]; print('left lid at x',left.round(3))
hd.update(name='woman_head',rough=.62,col=jpg(rd('skins/young_caucasian_female2/young_lightskinned_female_diffuse2.png'),2048),mnames=list(mk),morph=[m[hd['vi']] for m in mk.values()]); parts.append(hd); bt_=cKDTree(body[g]); gi=np.where(g)[0]
def ride(p): _,i=bt_.query(p['V']); p['morph']=[m[gi[i]] for m in mk.values()]; p['mnames']=list(mk)
import headparts as HP; from scipy.interpolate import LinearNDInterpolator
vh=wr_['vi']; ey=sc(d['high-poly|V']); E0=[]
from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
q_=d['high-poly|Q']; _,lb=cc(coo_matrix((np.ones(len(q_)*3),(np.r_[q_[:,0],q_[:,1],q_[:,2]],np.r_[q_[:,1],q_[:,2],q_[:,3]])),(len(ey),)*2)); 
for s_ in(1,-1):
    L_=[np.where(lb==l)[0] for l in np.unique(lb)]; L_=[l for l in L_ if ey[l][:,0].mean()*s_>0]; print([(len(l),(np.ptp(ey[l],0)*1000).round(1).tolist(),ey[l].mean(0).round(4).tolist()) for l in L_]); l=max((l for l in L_ if len(l)==276 or len(L_)<3),key=len); p_=ey[l]; lo_,hi_=p_.min(0),p_.max(0); E0.append(((lo_+hi_)/2,(hi_-lo_)[1]/2))
eyes=HP.centres(body0[vh],body[vh],E0); bN=normals(body,d['body|Q'][g[d['body|Q']].all(1)])
eyes=eyes+[0,-.0012,0]; np.save('eyes_wr.npy',eyes)
mo_=(hu['O'][...,0].min(1)>.638)&(hu['O'][...,0].max(1)<.845)&(hu['O'][...,1].min(1)>.74); iv=np.setdiff1d(np.unique(d['body|Q'][hu['fm']][mo_]),np.unique(d['body|Q'][hu['fm']][~mo_])); lp=np.nanmedian(wr_['a'][[13,14,61,291]]-np.load('l3_mh.npy')[[13,14,61,291]],0); body[iv]=body0[iv]*[.93,1,1]+lp+[0,0,-.0015]
# lids lie on the ball, never inside it
for c,(c0,r0) in zip(eyes,E0):
    P0=body0[vh]; q0=np.linalg.norm(P0-c0,axis=1)-r0; fr=(P0[:,2]>c0[2]+r0*.35)&(np.linalg.norm(P0-c0,axis=1)<r0+.012); r=np.linalg.norm(body[vh]-c,axis=1); want=HP.R+np.clip(q0,.0004,.02); k=np.clip(1-(q0-.0008)/.0045,0,1)*fr; tgt=np.where(q0<.0045,want,np.maximum(r,HP.R+.0006)); r2=r+(tgt-r)*k; r2=np.where(fr,np.maximum(r2,HP.R+.0004),r2); body[vh]=c+(body[vh]-c)*(r2/r)[:,None]; print('lids moved to the ball, most mm',(np.abs(r2-r).max()*1000).round(1))
SHUT=W1.SHUT; BLINK=W1.BLINK; cl=K('eye-left-closure')+K('eye-right-closure'); body=body+cl*SHUT-K('mouth-open')*float(os.environ.get('LIPS',.05)); mk['blink_L']=mk['blink_L']*(1-SHUT); mk['blink_R']=mk['blink_R']*(1-SHUT); hd['morph']=[m[hd['vi']] for m in mk.values()]
for c in eyes: r=np.linalg.norm(body[vh]-c,axis=1); fr=(body[vh][:,2]>c[2]+.003)&(r<HP.R+.0007); body[vh[fr]]=c+(body[vh[fr]]-c)*((HP.R+.0007)/r[fr])[:,None]
# the outer corner of the eye: the head laid over the sculpt left a small crumpled knot there, which stood out as a pale lump beside a closed lid
_qn=d['body|Q'][g[d['body|Q']].all(1)]; _ed=np.unique(np.sort(np.concatenate([_qn[:,[i,(i+1)%4]] for i in range(4)]),1),axis=0); _ed=_ed[_ed[:,0]!=_ed[:,1]]
def ease(X,k,n):   # X made even where k>0, n soft steps
    for _ in range(n):
        A_=np.zeros_like(X); n_=np.zeros(len(X)); np.add.at(A_,_ed[:,0],X[_ed[:,1]]); np.add.at(A_,_ed[:,1],X[_ed[:,0]]); np.add.at(n_,_ed[:,0],1); np.add.at(n_,_ed[:,1],1); X=X+(A_/np.maximum(n_,1)[:,None]-X)*(k*(n_>0))[:,None]
    return X
CORN={}
for c in eyes:
    m0=wr_['a'][263 if wr_['a'][263][0]*c[0]>0 else 33]; r=np.linalg.norm(body-c,axis=1); nn=(np.nan_to_num(normals(body,_qn))*(body-c)).sum(1)/np.maximum(r,1e-6); k=np.exp(-(np.linalg.norm(body-m0-[.0035*np.sign(c[0]),0,0],axis=1)/.0065)**4)*(nn>.05); CORN[c[0]>0]=(k*.6,m0); old=body.copy(); body=ease(body,k*.6*np.clip((r-HP.R-.0012)/.0015,0,1),W1.CORNER); print('corner of the eye evened mm',(np.linalg.norm(body-old,axis=1).max()*1000).round(2),'points',(k>.1).sum())
LIDTH=float(os.environ.get('LIDTH',.35)); LIDW=float(os.environ.get('LIDW',.015)); LIDEVEN=float(os.environ.get('LIDEVEN',.9)); hgt0=lambda T,top,c,dq:np.clip((T[:,1]-(np.median(T[top,1])+.0008))/.002,0,1)*(np.abs(T[:,0]-c[0])<.020)
# a blink closes the eye for good: the lids meet, and lie on the ball at the end of it. A squint is a part of it, with the lower lid
for nm_,c in zip(('blink_L','blink_R') if eyes[0][0]>0 else ('blink_R','blink_L'),eyes):
    m_=mk[nm_]; full=K('eye-left-closure' if nm_[-1]=='L' else 'eye-right-closure'); a_=np.linalg.norm(full,axis=1); nz_=np.where(a_>2e-4)[0]; up=nz_[full[nz_,1]<0]; lo=nz_[full[nz_,1]>0]; top=up[a_[up]>np.percentile(a_[up],80)]; print(nm_,'falls mm',(a_[up].max()*1000).round(1),'rises',(a_[lo].max()*1000).round(1) if len(lo) else 0)
    F_=np.zeros(len(body)); F_[nz_]=BLINK; T_=body+m_*F_[:,None]; r=np.linalg.norm(T_-c,axis=1); fr=(a_>2e-4)&(T_[:,2]>c[2])&(r<HP.R+.0007); T_[fr]=c+(T_[fr]-c)*((HP.R+.0007)/r[fr])[:,None]
    # the fold above the lid unrolls into one soft slope: left as it was it stood as a sharp ridge and drew a bright ring; the upper lid lies over the lower one
    qn=d['body|Q']; ed=np.unique(np.sort(np.concatenate([qn[:,[i,(i+1)%4]] for i in range(4)]),1),axis=0); ed=ed[ed[:,0]!=ed[:,1]]; dq=np.linalg.norm(T_-c,axis=1); zn=np.where((dq<HP.R+.012)&(T_[:,2]>c[2]+.002)&(T_[:,1]>c[1]-.0035))[0]; inz=np.zeros(len(T_)); inz[zn]=1
    edge_=np.zeros(len(T_),bool); edge_[top]=True; hgt=np.clip((T_[:,1]-(np.median(T_[top,1])+.0012))/.0025,0,1)*inz*np.clip((HP.R+.012-dq)/.004,0,1)
    # how far the skin stands off the ball runs evenly from the lashes to the bone round the eye; its place in the round stays. A few soft steps then take out what is left
    import scipy.sparse as sL,scipy.sparse.linalg as sG
    out0=(np.nan_to_num(normals(body,qn[g[qn].all(1)]))*(body-c)).sum(1)/np.maximum(np.linalg.norm(body-c,axis=1),1e-6)>.15   # skin, not the lining behind it
    rn=np.linalg.norm(T_-c,axis=1); lk=np.where((full[:,1]<-1e-4)&(a_>2e-4)&(T_[:,2]>c[2])&(rn>HP.R+.0009))[0]; far=np.clip((T_[lk,1]-c[1]-.004)/.008,0,1); T_[lk]=c+(T_[lk]-c)*((HP.R+.0009+(rn[lk]-HP.R-.0009)*(LIDTH+(1-LIDTH)*far))/rn[lk])[:,None]; print('lid stood off the ball by mm',((rn[lk]-HP.R).max()*1000).round(1))   # a lid is a millimetre or two thick: drawn out straight by the blink it stood 3 mm off and looked like an egg
    fz=np.where((dq<HP.R+LIDW)&(T_[:,2]>c[2]-.001)&(hgt0(T_,top,c,dq)>0)&out0&((full[:,1]<-1e-4)|(body[:,1]>c[1]+.005)))[0]; fz=np.intersect1d(fz,np.unique(ed)); rr_=np.linalg.norm(T_-c,axis=1); at=-np.ones(len(T_),int); at[fz]=np.arange(len(fz)); e2=np.r_[ed,ed[:,::-1]]; e2=e2[at[e2[:,0]]>=0]; ln=1/np.maximum(np.linalg.norm(T_[e2[:,0]]-T_[e2[:,1]],axis=1),2e-4); inn=at[e2[:,1]]>=0
    rows=np.unique(np.r_[fz,e2[~inn,1][out0[e2[~inn,1]]&(T_[e2[~inn,1],1]>np.median(T_[top,1])+.004)]]); e3=np.r_[ed,ed[:,::-1]]; ro=-np.ones(len(T_),int); ro[rows]=np.arange(len(rows)); e3=e3[(ro[e3[:,0]]>=0)&(out0[e3[:,1]]|(at[e3[:,0]]>=0))]; dg=np.bincount(ro[e3[:,0]],minlength=len(rows)).astype(float)   # bends evenly, too: no edge where it meets the bone
    L3=sL.csr_matrix((np.r_[np.full(len(rows),1.),-1/dg[ro[e3[:,0]]]],(np.r_[np.arange(len(rows)),ro[e3[:,0]]],np.r_[rows,e3[:,1]])),shape=(len(rows),len(T_))); kn_=rr_.copy(); kn_[fz]=0; Lf=L3[:,fz]; new=sG.spsolve((Lf.T@Lf+1e-9*sL.eye(len(fz))).tocsc(),-Lf.T@(L3@kn_)); T_[fz]=c+(T_[fz]-c)*((rr_[fz]+(new-rr_[fz])*LIDEVEN)/rr_[fz])[:,None]; print('lid evened, points',len(fz),'most mm',(np.abs(new-rr_[fz]).max()*1000).round(1))
    for _ in range(int(os.environ.get('LIDSM',4))):
        A_=np.zeros_like(T_); n_=np.zeros(len(T_)); np.add.at(A_,ed[:,0],T_[ed[:,1]]); np.add.at(A_,ed[:,1],T_[ed[:,0]]); np.add.at(n_,ed[:,0],1); np.add.at(n_,ed[:,1],1); T_=T_+(A_/np.maximum(n_,1)[:,None]-T_)*(hgt*.6)[:,None]
    T_=ease(T_,CORN[c[0]>0][0]*(full[:,1]<2e-4),W1.CORNER//2)
    lift=np.where((full[:,1]<0)&(a_>2e-4),.0011,.0007); r=np.linalg.norm(T_-c,axis=1); fr=(a_>2e-4)&(T_[:,2]>c[2])&(r<HP.R+lift); T_[fr]=c+(T_[fr]-c)*((HP.R+lift[fr])/r[fr])[:,None]; print('lid slope moved mm',(np.linalg.norm(T_-body-m_*F_[:,None],axis=1).max()*1000).round(2)); mk[nm_]=T_-body
    sq=mk[nm_]*np.where(full[:,1]>0,1.,.12)[:,None]; mk['squint_'+nm_[-1]]=sq+K('mouth-corner-puller')*0
# frown, worry, raised brows, squint, wrinkled nose and pressed lips as scanned people do them
import facemoves as FM; fm_=FM.moves(body[vh],wr_['a'])
AMP=dict(frown=.62,worry=.8,brow_up_L=.54,brow_up_R=.54,cheek_L=.62,cheek_R=.62,sneer=.8,squint_L=.85,squint_R=.85); fm_={k:v*AMP.get(k,1.) for k,v in fm_.items()}   # his brow stands low over the glasses: moved as far as a scanned face's, it went over their bridge
OFFBALL=float(os.environ.get('OFFBALL','0'))
def offball(m):   # near the eye nothing goes in towards the ball: several of these come together, and the lid must stay before it
    m=m.copy()
    if not OFFBALL: return m   # the mixtures below keep the lids off the ball; this pushed the skin under the eye out to a ring
    for c in eyes: q=body-c; r=np.linalg.norm(q,axis=1); u=q/np.maximum(r,1e-6)[:,None]; k=(lambda t:t*t*(3-2*t))(np.clip((HP.R+.016-r)/.014,0,1))*(q[:,2]>-.002); m+=u*(np.maximum(-(m*u).sum(1),0)*k)[:,None]
    return m
mk['cheek_L']=mk['smile']*0; mk['cheek_R']=mk['smile']*0   # the apple of the cheek is a shape of its own: with it a smile is felt, without it only the mouth moves
for nm_ in ('frown','worry','brow_up_L','brow_up_R','sneer','press','squint_L','squint_R','cheek_L','cheek_R'):
    m_=np.zeros_like(body); m_[vh]=fm_[nm_]
    if nm_.startswith('squint'): m_=m_+mk['blink_'+nm_[-1]]*.10
    m_=offball(m_)
    for c in eyes: T_=body+m_; r=np.linalg.norm(T_-c,axis=1); fr=(T_[:,2]>c[2])&(np.linalg.norm(m_,axis=1)>1e-5)&(r<HP.R+.0007); T_[fr]=c+(T_[fr]-c)*((HP.R+.0007)/r[fr])[:,None]; m_=T_-body
    mk[nm_]=m_
SK=float(os.environ.get('SMK','.25')); m_=np.zeros_like(body); m_[vh]=fm_['smile']; mk['smile']=mk['smile']*SK+m_   # the scanned pull of the corners, which takes the cheek with it
# under the lower lid the skin gathers softly: scanned movement on this net folds over itself there and drew a ring
st_=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
for c in eyes:   # skin and the lining behind it take one and the same soft movement, by direction from the eye, so neither comes through the other
    q0=body[vh]-c; r=np.linalg.norm(q0,axis=1); w_=st_(-q0[:,1],.0035,.0060)*(1-st_(-q0[:,1],.020,.030))*(1-st_(np.abs(q0[:,0]),.018,.026))*st_(q0[:,2],-.008,-.002); nb_=np.where((r<.040)&(q0[:,2]>-.010))[0]; u=q0[nb_]/r[nb_][:,None]; t_i=np.where(w_[nb_]>0)[0]; G_=np.exp(-((u[t_i][:,None]-u[None])**2).sum(2)/(2*.13**2))*np.exp(-((r[nb_][t_i][:,None]-r[nb_][None])/.008)**2); G_/=G_.sum(1,keepdims=True); w1=w_[nb_][t_i][:,None]
    for kk in mk:
        if kk.startswith('blink'): continue
        m_=mk[kk][vh[nb_]]; mk[kk][vh[nb_[t_i]]]=m_[t_i]*(1-w1)+(G_@m_)*w1
HID=np.zeros(len(body),bool)
# lids stay before the ball in every mixture and half way too, not just in each shape alone
MIX=[dict(cheek=1,smile=1,squint=.44),dict(cheek=1,smile=1),dict(cheek=1),dict(cheek=.5,smile=.5,squint=.3),dict(cheek=1,smile=1,squint=.44,blink=.5),dict(cheek=1,smile=1,blink=1),dict(cheek=.6,squint=.44,frown=1),dict(squint=.6,smile=1),dict(squint=1,smile=1),dict(squint=.3,smile=.5),dict(squint=1),dict(squint=.5),dict(smile=1),dict(blink=.5),dict(blink=.3,smile=1),dict(blink=.5,squint=.6,smile=1),dict(blink=1,smile=1),dict(blink=1,squint=.6,smile=1),dict(blink=.75),dict(blink=.4,squint=1,smile=1),dict(blink=1,brow_up=1),dict(blink=.5,brow_up=1),dict(worry=1,squint=.6),dict(frown=1,squint=.8),dict(frown=1,squint=1,blink=.4,press=1),dict(sneer=1,squint=1)]
for it_ in range(12):
    worst=0
    for i_,c in enumerate(eyes):
        s_='LR'[int(np.argmin([np.linalg.norm(e_-c) for e_ in(eyes[0],eyes[1])]))]; q0=body-c; near=np.where((np.linalg.norm(q0,axis=1)<HP.R+.014)&(q0[:,2]>.001))[0]; fx_=np.clip((.0125-np.abs(q0[near,0]))/.006,0,1)*(np.linalg.norm(q0[near],axis=1)>HP.R+.0005)*~HID[near]; G_=np.exp(-((q0[near][:,None]-q0[near][None])**2).sum(2)/(2*.0013**2)); G_/=G_.sum(1,keepdims=True)
        for mx in MIX:
            L_=[(kk if kk in mk else kk+'_'+s_,w) for kk,w in mx.items()]; T_=q0[near]+sum(mk[kk][near]*w for kk,w in L_); r=np.linalg.norm(T_,axis=1); r0=np.linalg.norm(q0[near],axis=1); need=np.minimum(HP.R+.00115,np.maximum(r0,HP.R+.0009)); mv_=sum(np.linalg.norm(mk[kk][near],axis=1)*w for kk,w in L_); zz_=np.clip((T_[:,2]-.001)/.005,0,1); ad=np.where(mv_>2e-4,np.maximum(need-r,0),0)*zz_*zz_*(3-2*zz_)*fx_; worst=max(worst,ad.max()); tot=sum(w*w for _,w in L_); ad=(G_@ad)*1.3*fx_   # the lid is lifted softly, not point by point
            for kk,w in L_: mk[kk][near]+=T_/np.maximum(r,1e-6)[:,None]*(ad*w/tot)[:,None]
print('lids: still inside mm',worst*1000)
hd['morph']=[m[hd['vi']] for m in mk.values()]
hd['V']=body[hd['vi']]
# the edge of the upper lip goes with the lip above it: held back at its line it ran out into a beak when the lip drew in, in a smile or an open mouth
il_=wr_['a'][[78,191,80,81,82,13,312,311,310,415,308]]; il_=il_[np.argsort(il_[:,0])]; xe_=il_[:,0]; dy_=body[:,1]-np.interp(body[:,0],xe_,il_[:,1]); dz_=body[:,2]-np.interp(body[:,0],xe_,il_[:,2]); hw_=(xe_[-1]-xe_[0])/2; xm_=(xe_[-1]+xe_[0])/2; used_=np.zeros(len(body),bool); used_[np.unique(hd['vi'][hd['F']])]=True
up_=used_&(mk['mouth_open'][:,1]>-.006)&(np.abs(body[:,0]-xm_)<hw_)&(dy_>-.003)&(dy_<.013)&(dz_>-.012); ed_=np.where(up_&(dy_<.0075))[0]; sr_=np.where(up_&(dy_>.0055)&(dy_<.0095)&(dz_>-.002))[0]; ti2=cKDTree(body[sr_][:,:1]); dq_,iq_=ti2.query(body[ed_][:,:1],k=12); wq_=np.exp(-(dq_/.0015)**2)+1e-9; wq_/=wq_.sum(1,keepdims=True)
fx2=np.clip((1-np.abs(body[ed_,0]-xm_)/hw_)/.30,0,1); fx2=fx2*fx2*(3-2*fx2); fy2=np.clip((.0075-dy_[ed_])/.004,0,1); fy2=fy2*fy2*(3-2*fy2); fz2=np.clip((dz_[ed_]+.012)/.007,0,1); t2=fx2*fy2*fz2; print('upper lip edge',len(ed_),'from',len(sr_))
for kk,m in mk.items():
    if kk.startswith('blink') or np.abs(m[sr_]).max()<2e-4: continue
    s2=(m[sr_][iq_]*wq_[...,None]).sum(1); m[ed_,2]+=(np.minimum(s2[:,2],m[ed_,2])-m[ed_,2])*t2
eg_=np.clip(1-dy_[ed_]/.0065,0,1); mk['mouth_open'][ed_]+=np.c_[eg_*0,eg_*.0035,-eg_*.0030]*(fx2*fz2)[:,None]; mk['smile'][ed_]+=np.c_[eg_*0,eg_*0,-eg_*.0012]*(fx2*fz2)[:,None]
# under the jaw the skin folds sharply when the mouth is wide open, and the turned-over edge caught the light as a thin line: there the movement is drawn out
import scipy.sparse as sj_; fq_=d['body|Q'][g[d['body|Q']].all(1)]; ej_=np.r_[fq_[:,[0,1]],fq_[:,[1,2]],fq_[:,[2,3]],fq_[:,[3,0]]]; Aj_=sj_.coo_matrix((np.ones(len(ej_)*2),(np.r_[ej_[:,0],ej_[:,1]],np.r_[ej_[:,1],ej_[:,0]])),shape=(len(body),)*2).tocsr(); Aj_=(Aj_>0).astype(float); Aj_=sj_.diags(1/np.maximum(np.asarray(Aj_.sum(1)).ravel(),1))@Aj_
mo_=mk['mouth_open']; sz_o=np.linalg.norm(mo_,axis=1); ch_=np.where((sz_o>.80*sz_o.max())&(body[:,2]>.10))[0]; cf_o=np.linalg.lstsq(np.c_[body[ch_],np.ones(len(ch_))],mo_[ch_],rcond=None)[0]; rg_=np.c_[body,np.ones(len(body))]@cf_o   # the jaw as one stiff thing
rt_=sz_o/np.maximum(np.linalg.norm(rg_,axis=1),1e-4); used_=np.zeros(len(body),bool); used_[np.unique(fq_)]=True; free=used_&(body[:,1]<1.503)&(body[:,1]>1.385)&(rt_<.90)&(body[:,2]>-.02); bb_=used_*np.clip((body[:,2]-.090)/.022,0,1)*np.clip((1.500-body[:,1])/.012,0,1)*np.clip((body[:,1]-1.452)/.008,0,1)*np.clip((.050-np.abs(body[:,0]))/.020,0,1)*(mo_[:,1]<-.002); bb_=bb_*bb_*(3-2*bb_); mo_+=(rg_-mo_)*bb_[:,None]   # the bone goes on under the chin
wj_=(free*np.clip((body[:,2]+.02)/.03,0,1)*(1-bb_))[:,None]
# the throat under it gives way evenly down into the collar, instead of folding in one line
for _ in range(1500): mo_+=.9*wj_*(Aj_@mo_-mo_)
nj0=np.nan_to_num(normals(body,fq_)); nj1=np.nan_to_num(normals(body+.8*mo_,fq_)); print('throat points',free.sum(),'jaw',len(ch_),'still folded over',(((nj0*nj1).sum(1)<.0)&free).sum())
hd['morph']=[m[hd['vi']] for m in mk.values()]
# light falls anew on a face that moves: without this no fold ever shows
FQ_=d['body|Q'][g[d['body|Q']].all(1)]; N0_=normals(body,FQ_); hd['mnorm']=[np.nan_to_num(normals(body+m,FQ_)-N0_)[hd['vi']].astype('f4') for m in mk.values()]
dim=lambda im:(im.astype('f4')*[.88,.89,.90]).clip(0,255).astype('u1')   # so that full sun does not burn her skin out
names=nm+['eye_l','eye_r','pony_1','pony_2','pony_3']; parent=par+[ix['Head']]*2+[ix['Head'],76,77]; BB=np.concatenate([B,np.tile(np.eye(4),(5,1,1))]); BB[74,:3,3],BB[75,:3,3]=eyes
def brow_dull(ro,col):   # hair of the brows does not shine like skin, or one brow turns grey in the sun
    k=ro.shape[0]/2048; g_=cv2.resize(cv2.cvtColor(col,cv2.COLOR_BGR2GRAY),ro.shape[1::-1]).astype('f4'); m=np.zeros(ro.shape[:2],'f4'); y0,y1,x0,x1=[int(v*k) for v in W1.BROWS]; b=g_[y0:y1,x0:x1]; m[y0:y1,x0:x1]=np.clip((cv2.GaussianBlur(b,(0,0),40*k)-b+6)/18,0,1);
    for r_,a_,b_ in W1.BROWS_NOT: m[int(r_*k):y1,int(a_*k):int(b_*k)]=0
    m=cv2.GaussianBlur(m,(0,0),2.5*k)[...,None]; o=ro.astype('f4'); o[...,1:2]=o[...,1:2]*(1-m)+250*m; return o.clip(0,255).astype('u1')
def parting(im):   # the scalp in the parting lies in the shade of the hair beside it: bare skin there flashes in the sun
    s=im.shape[0]; V_=hd['V']
    for lp in np.load('wr_corner.npy') if os.path.exists('wr_corner.npy') else wr_['a'][[61,291]]:   # pale flecks right in the corners of the mouth
        w=np.clip(1.6-np.linalg.norm(V_-lp,axis=1)/.0055,0,1); m=np.zeros((s,s),'f4')
        for t in F_all(w): cv2.fillConvexPoly(m,np.round(hd['uv'][t]%1*s).astype(int),float(w[t].mean()))
        m=cv2.GaussianBlur(m,(0,0),s/500)[...,None]; y,x=np.where(m[...,0]>.02); y0,y1,x0,x1=max(0,y.min()-40),y.max()+40,max(0,x.min()-40),x.max()+40; b=im[y0:y1,x0:x1]; q=m[y0:y1,x0:x1]; lo=np.minimum(b,cv2.erode(cv2.medianBlur(b,31),np.ones((9,9)))); im[y0:y1,x0:x1]=(b*(1-q)+lo*q).astype('u1')
    return im
F_all=lambda w:hd['F'][w[hd['F']].min(1)>0]
def cheek(a):   # the inside of the mouth is wet red flesh, not a black hole
    m=(np.abs(cv2.imread('h_col.png').astype(int)-np.array([23,24,43])).max(2)<14).astype('f4'); yy_,xx_=np.mgrid[0:m.shape[0],0:m.shape[1]]/m.shape[0]; m=m*(((xx_>.60)&(yy_>.70))|((np.abs(xx_-.51)<.10)&(np.abs(yy_-.617)<.03))); m=cv2.GaussianBlur(m,(0,0),1.5)[...,None]; return (a*(1-m)+np.array([40,38,92.])*m).astype('u1')
import lidskin as LK
import earback as EB
hd['F']=hd['F'][:]; parts[0].update(col=jpg(cheek(parting(dim(cv2.imread('h_col.png')))),2048,92),nrm=jpg(LK.hairedge(LK.lidflat(cv2.imread('h_nrm.png'),(255,128,128)),cv2.imread('h_col.png'),(255,128,128)),2048,92),mr=jpg(LK.hairedge(LK.lidflat(brow_dull(cv2.imread('h_ro.png'),cv2.imread('h_col.png')),(0,165,0)),cv2.imread('h_col.png'),(0,232,0)),1024,90),rough=1.)
HP.eye(eyes,BB,parts)
mv=wr_['V'][vh]-body0[vh]; mt=cKDTree(body0[vh]); lipm=np.nanmedian(wr_['a'][[13,14,61,291]]-np.load('l3_mh.npy')[[13,14,61,291]],0); print('mouth moved',lipm.round(3))
tv_=sc(d['teeth_base|V'])+lipm+[0,0,-.0075]; tv_[:,0]*=.94; te=piece('teeth_base',tv_)
tr_=d['teeth_base|V']; bite=1.4805+(.131-tr_[:,2])*.147; low=(lambda t:1-t*t*(3-2*t))(np.clip((tr_[:,1]-bite+.003)/.006,0,1))
import scipy.sparse as sp_; from scipy.sparse.csgraph import connected_components as cc_; tq_=d['teeth_base|Q']; e_=np.r_[tq_[:,[0,1]],tq_[:,[1,2]],tq_[:,[2,3]]]; _,lb_=cc_(sp_.coo_matrix((np.ones(len(e_)),(e_[:,0],e_[:,1])),shape=(len(tv_),)*2),directed=False); sz_=np.bincount(lb_)
for g_ in np.where(sz_<200)[0]: k=lb_==g_; low[k]=float((tr_[k,1]-bite[k]).mean()<0)   # one tooth is one stiff thing
print('teeth below',sum(low[lb_==g_][0] for g_ in np.where(sz_<200)[0]))
inc_=[g_ for g_ in np.where(sz_<200)[0] if not low[lb_==g_][0] and np.abs(tv_[lb_==g_][:,0]).min()<.002]; I_=tv_[np.isin(lb_,inc_)]; lp0=wr_['a'][[13,14]].mean(0); up=np.array([0,lp0[1]-.0030-I_[:,1].min(),lp0[2]-.0125-I_[:,2].max()]); print('teeth moved mm',(up*1000).round(1)); tv_+=up; te['V']=te['V']+up; tv_[:,1]-=.0024*low; te['V'][:,1]-=.0024*low[te['vi']]
# the inside of the cheeks stays outside the teeth, in rest and in every face
PANX=.019; im_=cv2.imread('h_col.png').astype(int); u_=hd['uv']; c_=im_[(np.clip(u_[:,1],0,1)*2047).astype(int),(np.clip(u_[:,0],0,1)*2047).astype(int)]; P_=body[hd['vi']]; bg=np.unique(hd['vi'][(np.abs(c_-np.array([23,24,43])).max(1)<30)&(P_[:,1]<1.55)&(np.abs(P_[:,0])<.05)&(P_[:,2]>.02)]); cu_=body[hd['vi']][hd['F']].mean(1); isb=np.isin(hd['vi'],bg)[hd['F']].all(1); pan=isb&(cu_[:,2]>.122)&(cu_[:,2]<.1405)&(cu_[:,1]>lp0[1]+.0045)&(np.abs(cu_[:,0])<PANX); hd['F']=hd['F'][~pan]; print('wall before the front teeth taken away',pan.sum()); ub_=bg[body[bg,1]>lp0[1]+.0045]; mk['mouth_open'][ub_]*=(body[ub_,2]>.141)[:,None]; ax_=np.array([0,0,tv_[:,2].max()-.045]); pol=lambda Q:(np.arctan2(Q[:,0],Q[:,2]-ax_[2]),np.hypot(Q[:,0],Q[:,2]-ax_[2]))
def keepout(Q,T):   # how far each point of the cheek must go out
    a,r=pol(Q); ta,tr=pol(T); o=np.zeros(len(Q))
    for i in range(len(Q)):
        k=(np.abs(ta-a[i])<.12)&(np.abs(T[:,1]-Q[i,1])<.0035)
        if k.any() and abs(a[i])<2.2: o[i]=np.clip(tr[k].max()+.0016-r[i],0,.0035)*np.clip((abs(a[i])-.6)/.5,0,1)
    return np.c_[np.sin(a)*o,0*o,np.cos(a)*o]
sk_=np.setdiff1d(vh,bg); wb_=np.clip((cKDTree(body[sk_]).query(body[bg])[0]-.005)/.008,0,1)[:,None]; keep0_=keepout; keepout=lambda Q,T:keep0_(Q,T)*wb_   # near the lips it stays as it is
g0_=keepout(body[bg],tv_); print('cheek goes out mm',(np.linalg.norm(g0_,axis=1).max()*1000).round(1)); body[bg]+=g0_; hd['V']=body[hd['vi']]
# the lower row goes with the jaw: one stiff turn round the hinge before the ear, as far as the chin goes
mo_=np.linalg.norm(mk['mouth_open'][vh],axis=1); ch_=vh[(mo_>.85*mo_.max())&(np.abs(body[vh,0])<.02)]
hinge=np.array([0,eyes.mean(0)[1]-.030,eyes.mean(0)[2]-.075]); tm_=[]; print('chin',len(ch_),body[ch_].mean(0).round(3),'hinge',hinge.round(3),{k:(np.abs(mk[k][vh]).max()*1000).round(1) for k in mk})
for kk,m_ in mk.items():
    a0,a1=body[ch_]-hinge,body[ch_]+m_[ch_]-hinge; an=np.median(np.arctan2(a1[:,1],a1[:,2])-np.arctan2(a0[:,1],a0[:,2])); an=an if kk in('mouth_open',) or abs(an)>.03 else 0.; q_=tv_-hinge; c_,s_=np.cos(an),np.sin(an); t_=np.c_[q_[:,0],q_[:,1]*c_+q_[:,2]*s_,q_[:,2]*c_-q_[:,1]*s_]+hinge-tv_; t_*=low[:,None]; tm_.append(t_[te['vi']].astype('f4'))
    if an: print('jaw',kk,np.degrees(an).round(1))
    g_=keepout(body[bg]+m_[bg],tv_+t_)
    if np.abs(g_).max()>1e-4: m_[bg]+=g_; print('cheek',kk,(np.linalg.norm(g_,axis=1).max()*1000).round(1))
# a corner of the cheek's lining that comes out through the skin when the mouth is wide open is taken away: it was a dark tick on the jaw
import trimesh as tr_; isk=np.ones(len(body),bool); isk[bg]=False; fh_=hd['vi'][hd['F']]; P_=body+mk['mouth_open']; fs_=fh_[isk[fh_].all(1)&(body[fh_][...,1].max(1)<1.60)]; tmk=tr_.Trimesh(P_,fs_,process=False); wbb=np.zeros(len(body)); wbb[bg]=wb_[:,0]; cand=np.where((~isk[fh_]).all(1)&(wbb[fh_].min(1)>.5))[0]; ptsk=np.concatenate([P_[fh_[cand]].mean(1),P_[fh_[cand]][:,0],P_[fh_[cand]][:,1],P_[fh_[cand]][:,2]]); qk,dk,tk_=tr_.proximity.closest_point(tmk,ptsk); sgk=((ptsk-qk)*tmk.face_normals[tk_]).sum(1).reshape(4,-1).max(0); dk=dk.reshape(4,-1).max(0); ybk=P_[fh_[cand]].mean(1); badk=cand[(sgk>-.0015)&(dk<.012)&(np.abs(ybk[:,0])>.022)]; print('lining through the cheek: faces',len(badk),'of',len(cand)); hd['F']=np.delete(hd['F'],badk,0)
cS_=cv2.imread('h_col.png').astype(int)[(np.clip(hd['uv'][:,1],0,1)*2047).astype(int),(np.clip(hd['uv'][:,0],0,1)*2047).astype(int)]; stray_=(np.abs(cS_-np.array([23,24,43])).max(1)<30)[hd['F']].all(1)&(np.abs(body[hd['vi']][hd['F']][...,0]).min(1)>.040)&(body[hd['vi']][hd['F']][...,1].max(1)<1.545)&(body[hd['vi']][hd['F']][...,2].min(1)>.02); print('stray lining',stray_.sum(),body[hd['vi']][hd['F'][stray_]].mean(1).round(3)[:6].tolist()); hd['F']=hd['F'][~stray_]
hd['morph']=[m[hd['vi']] for m in mk.values()]; N0_=normals(body,FQ_); hd['N']=N0_[hd['vi']] if False else hd['N']; hd['mnorm']=[np.nan_to_num(normals(body+m,FQ_)-N0_)[hd['vi']].astype('f4') for m in mk.values()]
for q_,kk in enumerate(mk):   # the light on a closed lid is that of its true form: the light at rest is an older, softer one, and the difference stayed as a hard dark arc above the lid
    if kk.startswith('blink'): w_=np.clip(np.linalg.norm(mk[kk],axis=1)/.0005,0,1)[hd['vi']][:,None]; hd['mnorm'][q_]=(hd['mnorm'][q_]+(np.nan_to_num(N0_)[hd['vi']]-hd['N'])*w_).astype('f4')
ti_=rd('teeth/teeth_base/teeth.png')[...,:3].astype('f4'); import scipy.ndimage as N_i; hv_=N_i.binary_erosion(N_i.binary_opening(ti_.max(2)>14,iterations=1),iterations=2); i_=N_i.distance_transform_edt(~hv_,return_distances=False,return_indices=True); ti_=ti_[i_[0],i_[1]]   # each tooth stands on black in the picture: from afar the black ran into the enamel (found by the movement thread, lab/woman/checks/teethfix.py)
rd_=np.clip((ti_[...,2]-ti_[...,1]-14)/22,0,1)[...,None]; ti_=ti_*np.array([1.,1.,1.15])*rd_*.75+np.clip(60+ti_.mean(2,keepdims=True)*1.05,0,232)*np.array([.90,.985,1.03])*.92*(1-rd_)
te.update(name='woman_teeth',rough=.28,col=jpg(ti_.clip(0,255).astype('u1'),1024),mnames=list(mk),morph=tm_); parts.append(te)
# the mouth is a cave: the further back a tooth stands, the less light it gets; one shade for each whole tooth
fc_=te['V'][te['F']].mean(1); lbv=lb_[te['vi']][te['F'][:,0]]; zt_=np.array([fc_[lbv==g_][:,2].mean() if (lbv==g_).any() else 0 for g_ in range(lb_.max()+1)]); zf_=np.where(sz_[lbv]<200,zt_[lbv],fc_[:,2]); deep_=np.clip((te['V'][:,2].max()-.0055-zf_)/.0045,0,5).round().astype(int); im6=cv2.imdecode(np.frombuffer(te['col'],'u1'),1); te['col']=cv2.imencode('.jpg',np.vstack([(im6*k_).astype('u1') for k_ in(1.,.80,.60,.44,.32,.24)]),[1,92])[1].tobytes()
for k_ in('mr','nrm'): te.pop(k_,None)
u6,iv6=np.unique(te['F'].ravel()*6+np.repeat(deep_,3),return_inverse=True); s6=u6//6; te['F']=iv6.reshape(-1,3); te['uv']=np.c_[te['uv'][s6][:,0],(np.clip(te['uv'][s6][:,1],.002,.998)+u6%6)/6]; te['morph']=[m[s6] for m in te['morph']]; tm_=te['morph']
for k_ in('V','N','J','W','vi'): te[k_]=te[k_][s6]
if 'mnorm' in te: te['mnorm']=[m[s6] for m in te['mnorm']]
import tongue; tongue.add(parts,te,low[te['vi']])
# what joined the two rows would be drawn out into a white thread when the mouth opens
q_=te['V'][te['F']]; o_=q_+tm_[list(mk).index('mouth_open')][te['F']]; el_=lambda z:np.linalg.norm(z-np.roll(z,1,1),axis=2); bad_=((el_(o_)-el_(q_)).max(1)>.0025); te['F']=te['F'][~bad_]; print('threads between the rows taken away',bad_.sum())
k='eyelashes01'; lv=sc(d[k+'|V']); D_,I_=mt.query(lv,k=6); w_=1/(D_+1e-4); w_/=w_.sum(1,keepdims=True); lq=d[k+'|Q']; up_=lv[lq][...,1].mean(1)>1.589-.0005; p=piece(k,lv+((body[vh]-body0[vh])[I_]*w_[...,None]).sum(1),up_); im=rd('eyelashes/eyelashes01/eyelashes01.png'); ls_=[HP.lashes(body,vh,K('eye-left-closure')+K('eye-right-closure'),mk,c,parts,ix['Head'],7+i) for i,c in enumerate(eyes)]; o_=len(ls_[0]['V']); lp_={k:np.r_[ls_[0][k],ls_[1][k]] for k in 'VNJW'}; lp_['F']=np.r_[ls_[0]['F'],ls_[1]['F']+o_]; lp_['uv']=np.full((len(lp_['V']),2),.5); lp_.update(name='woman_lash',rough=.8,col=jpg(np.full((8,8,3),(12,12,16),'u1'),8),two=True,mnames=list(mk),morph=[np.r_[ls_[0]['M'][k],ls_[1]['M'][k]] for k in mk]); parts.append(lp_)
hd['mnames']=list(mk); import creases as CR; CR.draw(hd['V'],hd['F'],hd['uv'],wr_['a'])
import pickle; pickle.dump(dict(parts=[p for p in parts if p['name']!='woman_x'],eyes=eyes,a=wr_['a']),open(sys.argv[2],'wb')); print([(p['name'],len(p['V']),len(p['F'])) for p in parts])

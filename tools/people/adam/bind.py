# bind.py OUT.glb NODES.json : Adam put together: arms, head, and the clothes that settled on him (cloth.npz), as parts on the game's 74 bones and 20 helpers
import sys,os; HERE='/home/user/adam/man/'; sys.path[:0]=['/home/user/adam','/home/user/adam/people']
from adam import *; exec(open(HERE+'frame.inc.py').read()); import trimesh,scipy.sparse as sp; from scipy.sparse.csgraph import connected_components as comps
nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); C=np.load(HERE+(sys.argv[3] if len(sys.argv)>3 else 'cloth.npz')); r=np.load(HERE+'raw.npz'); WAIST,HEM=float(r['WAIST']),float(r['HEM'])
z=np.load('/tmp/mhr_adam/suit2.npz'); he=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True); sh=np.load('/tmp/mhr_adam/shapes.npz'); sn=np.load('/tmp/mhr_adam/shapes_n.npz'); print('joints agree mm',(np.abs(z['B'][:,:3,3]-B[:,:3,3]).max()*1000).round(2))
names=nm+['eye_l','eye_r']; parent=par+[ix['Head']]*2; BB=np.concatenate([B,np.tile(np.eye(4),(2,1,1))]); eyp=d['high-poly|V'] if 'high-poly|V' in d else None
if eyp is not None: e_=sc(eyp); BB[74,:3,3]=[np.median(e_[e_[:,0]>0][:,0]),e_[:,1].mean(),e_[:,2].mean()]; BB[75,:3,3]=BB[74,:3,3]*[-1,1,1]
o0=len(names); HN=[str(x) for x in he['names']]
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]; BB=np.concatenate([BB,M[None]]); names.append(h); parent.append(names.index(str(he['par'][k])))
def bones(W): o=np.zeros((len(W),len(names))); o[:,:74]=W[:,:74]; o[:,o0:]=W[:,74:]; return o
NKY=lambda z:NK[1]-.005-.27*(z-NK[2])-.034*ss(z-NK[2],.008,.062); J_=lambda n:BB[names.index(n)][:3,3]; HI,KN,AN=[J_(a)[1] for a in('thigh_l','calf_l','foot_l')]; NK=J_('neck_01')
def nrm(V,F): n=np.zeros_like(V); q=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(n,F[:,c],q) for c in range(3)]; return nr(n+1e-15)
class M: pass   # a surface with its bones and its bends
def surf(V,F,W,names_=(),D=None,DN=None,N=None): m=M(); m.V=V.astype(float); m.F=F; m.N=nrm(m.V,F) if N is None else N.astype(float); m.W=W; m.n=[str(a) for a in names_]; m.D=np.zeros((0,len(V),3)) if D is None else D.astype(float); m.DN=np.zeros_like(m.D) if DN is None else DN.astype(float); return m
T2=lambda q:np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; K=list(sh.keys()); body=surf(z['V'],T2(z['Q']),bones(he['W']),K,np.array([sh[k] for k in K]),np.array([sn[k] for k in K]))
G={g:surf(C[g+'_V'],T2(C[g+'_q']),bones(C[g+'_W']),C[g+'_names'],C[g+'_D'] if g+'_D' in C else None,C[g+'_DN'] if g+'_DN' in C else None,C[g+'_N']) for g in('pants','shirt','apron')}
def calm(m,g):   # each joint moves only the cloth round it: what else a net did while it settled anew is chance, and chances add up
    x,y=m.V[:,0],m.V[:,1]; e=np.unique(np.sort(np.r_[m.F[:,[0,1]],m.F[:,[1,2]],m.F[:,[2,0]]],1),axis=0); n=len(x); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; S0,E0=J_('upperarm_l'),J_('lowerarm_l'); dA=nr((E0-S0)[None])[0]; sm=dict(shirt=7,pants=4,apron=5)[g]
    for k,a in enumerate(m.n):
        j=a.split('_')[0]; s_=dict(l=1,r=-1).get(a.split('_')[1],0) if j!='waist' else 0; X=x*s_ if s_ else 0*x; al=(m.V*[s_ or 1,1,1]-S0)@dA
        w=dict(shoulder=lambda:ss(X,-.045,.045)*ss(y,1.115,1.215) if g=='shirt' else ss(X,-.05,.05)*ss(y,1.14,1.24),elbow=lambda:ss(al,.02,.14)*(X>S0[0]-.02),knee=lambda:ss(X,.0,.03)*(1-ss(y,HI-.16,HI-.05))*ss(y,.13,.27),hip=lambda:ss(X,-.035,.035)*ss(y,.12,.30),ankle=lambda:(X>0)*(1-ss(y,.22,.36)),waist=lambda:1+0*x)[j]()
        D=m.D[k]*w[:,None]
        for _ in range(sm): D=.5*D+.5*(A@D)
        m.D[k]=D; m.DN[k]=nrm(m.V+D,m.F)-m.N
    return m

def ride(P,host,k=8,s=.0025):   # points that lie on a surface take its bones and bends
    dd,i=cKDTree(host.V).query(P,k=max(k,2)); w=1/(dd+s)**2; w/=w.sum(1,keepdims=True); return (host.W[i]*w[...,None]).sum(1),(host.D[:,i]*w[None,...,None]).sum(2),(host.DN[:,i]*w[None,...,None]).sum(2)
def on(P,F,host,**k): W,D,DN=ride(P,host,**k); return surf(P,F,W,host.n,D,DN)
def join(ms):
    ns=sorted(set(sum([m.n for m in ms],[]))); o=M(); o.V=np.concatenate([m.V for m in ms]); o.N=np.concatenate([m.N for m in ms]); o.W=np.concatenate([m.W for m in ms]); k=np.cumsum([0]+[len(m.V) for m in ms]); o.F=np.concatenate([m.F+a for m,a in zip(ms,k)]); o.n=ns; f=lambda a:np.array([np.concatenate([getattr(m,a)[m.n.index(n)] if n in m.n else np.zeros((len(m.V),3)) for m in ms]) for n in ns]) if ns else np.zeros((0,len(o.V),3)); o.D,o.DN=f('D'),f('DN'); return o
def sub(m,keep):   # only some faces
    F=m.F[keep]; u,iv=np.unique(F,return_inverse=True); o=M(); o.V,o.N,o.W,o.n=m.V[u],m.N[u],m.W[u],m.n; o.D,o.DN=m.D[:,u],m.DN[:,u]; o.F=iv.reshape(-1,3); return o
def back(m,t):   # the inner side
    o=M(); o.V=m.V-m.N*t; o.N=-m.N; o.W=m.W; o.n=m.n; o.D=m.D; o.DN=-m.DN; o.F=m.F[:,::-1]; return o
def rimloop(F): e=np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]]; _,i,c=np.unique(np.sort(e,1),axis=0,return_index=True,return_counts=True); return e[i[c==1]]
def edge(m,t,which=None):   # a cut edge t thick, closed with a strip
    e=rimloop(m.F); e=e if which is None else e[which(m.V[e]).all(1)]; u,iv=np.unique(e,return_inverse=True); iv=iv.reshape(-1,2); n=len(u); tan=np.zeros((n,3)); d_=m.V[e[:,1]]-m.V[e[:,0]]; [np.add.at(tan,iv[:,c],d_) for c in(0,1)]; out=nr(np.cross(nr(tan),m.N[u])); o=M(); o.V=np.r_[m.V[u],m.V[u]-m.N[u]*t]; o.N=np.r_[nr(out+m.N[u]*.5),nr(out-m.N[u]*.5)]; o.W=np.r_[m.W[u],m.W[u]]; o.n=m.n; o.D=np.concatenate([m.D[:,u]]*2,1); o.DN=np.zeros_like(o.D); a,b=iv[:,0],iv[:,1]; o.F=np.r_[np.c_[b,a,a+n],np.c_[b,a+n,b+n]]; return o
def pic(f,q=92,s=None): im=cv2.imread(HERE+f); im=im if s is None else cv2.resize(im,s,interpolation=cv2.INTER_AREA); return cv2.imencode('.jpg',im,[1,q])[1].tobytes()
flat=lambda rgb:cv2.imencode('.jpg',np.full((16,16,3),rgb[::-1],'u1'))[1].tobytes()
parts=[]
def part(m,name,uv,col,nrm_=None,rough=.9,**k):   # uv: per corner of every face (F,3,2) or per point
    F=m.F; uv=uv[F] if uv.ndim==2 else uv; u,iv=np.unique(np.c_[F.ravel(),np.round(uv.reshape(-1,2)*8192).astype(int)],axis=0,return_inverse=True); i=u[:,0]; W=np.maximum(m.W[i]-np.sort(m.W[i],1)[:,[-5]],0); j=np.argsort(-W,1)[:,:4]; w=np.take_along_axis(W,j,1); w/=w.sum(1,keepdims=True); D,DN,N=m.D[:,i],m.DN[:,i].copy(),m.N[i].copy()
    jo=np.array(['_'.join(a.split('_')[:2]) for a in m.n]); use=[]
    for q in np.unique(jo):   # a joint's shapes go together: all or none
        s=np.where(jo==q)[0]
        if len(s) and np.abs(D[s]).max()>.0008: use+=s.tolist()
    # a light that turns by more than the file can say (each number within 1): the same direction, only shorter. Never shift the base for it: at rest nobody gives that back, and it shows as pale bands behind knee and armpit
    big=np.abs(DN).max(2)>1
    if big.any():
        T_=N[None]+DN; S_=T_.copy(); left=big.copy()
        for f_ in(.85,.7,.55,.4,.28): Q_=T_*f_; ok=left&(np.abs(Q_-N[None]).max(2)<=1); S_[ok]=Q_[ok]; left&=~ok
        S_[left]=(T_*.28)[left]; DN=np.where(big[...,None],S_-N[None],DN)
    DN[np.abs(DN)<.004]=0; DN=np.clip(DN,-1,1); p=dict(name=name,V=m.V[i],N=nr(N),uv=u[:,1:]/8192.,F=iv.reshape(-1,3),J=j,W=w,rough=rough,col=col,**({'nrm':nrm_} if nrm_ else {}),**k)
    if use: use=sorted(use); p.update(morph=[D[a] for a in use],mnorm=[DN[a] for a in use],mnames=[m.n[a] for a in use])
    parts.append(p); print(name,len(p['V']),'points',len(p['F']),'faces',len(use),'shapes'); return p
TL=.08
def round_uv(m,ax,ref,turns,vert):   # threads round a limb or trunk: angle by whole tiles, true length along; ax(P): middle, ref: direction opposite the seam
    q=m.V-ax(m.V); a=np.arctan2(*[(q*np.array(d_)).sum(1) for d_ in ref])/(2*np.pi)*turns; A=a[m.F]; w=np.ptp(A,axis=1)>turns/2; A=np.where((A<0)&w[:,None],A+turns,A); return np.stack([A,vert(m.V)[m.F]/TL],-1)
# --- skin: arms and hands, and until the sculpt is there the plain head
S0,E0,H0_=J_('upperarm_l'),J_('lowerarm_l'),J_('hand_l'); ta=lambda P:((np.abs(P)*[1,0,0]+P*[0,1,1]-E0)@(H0_-E0))/((H0_-E0)@(H0_-E0)); LA=np.linalg.norm(H0_-E0)
limb=body.W[:,[i for i,a in enumerate(names) if a[:-2] in('upperarm','lowerarm','hand','elbow','wrist','foreroll','armmid','armroll') or a[:4] in('inde','midd','ring','pink','thum')]].sum(1); t_=ta(body.V); skin=flat(SKIN)
e_=np.unique(np.sort(np.r_[body.F[:,[0,1]],body.F[:,[1,2]],body.F[:,[2,0]]],1),axis=0); A_=sp.coo_matrix((np.ones(len(e_)*2),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(len(body.V),)*2).tocsr(); A_=sp.diags(1/np.maximum(np.asarray(A_.sum(1)).ravel(),1))@A_   # the wrist gives over from forearm to hand little by little: at once, a hand bent far back pushed up a sharp ledge
mw=((limb>.6)*ss(t_,.72,.84)*(1-ss(t_,1.10,1.22)))[:,None]
for _ in range(WRISTSOFT if 'WRISTSOFT' in globals() else 70): body.W=body.W+(A_@body.W-body.W)*mw*.9
V0_=body.V.copy(); X_=body.V.copy()   # form: the forearm ended in a step above the heel of the hand; one even line instead
ms=((limb>.6)*ss(t_,.84,.95)*(1-ss(t_,1.10,1.24)))[:,None]
for q_ in range(60): X_=X_+(A_@X_-X_)*ms*.7
gr_=lambda V:np.sqrt((lambda q:(q*q).sum(1).mean())((V-V[ (ms[:,0]>.5)&(V[:,0]>0)].mean(0))[(ms[:,0]>.5)&(V[:,0]>0)])); ax1=nr((H0_-E0)[None])[0]
def keepgirth(X):   # smoothing thins a limb: each ring gets its old girth back
    for s_ in(1,-1):
        M1=np.array([s_,1,1]); k_=np.where((ms[:,0]>0)&(X[:,0]*s_>0))[0]; al0=((V0_[k_]*M1-E0)@ax1); bins=np.linspace(al0.min(),al0.max(),14); r_=[]; f_=lambda P:(lambda c:np.sqrt((((P-c)-((P-c)@ax1)[:,None]*ax1)**2).sum(1).mean()))(P.mean(0))
        R0=[];R1=[];C1=[]; 
        for b in bins: j_=np.abs(al0-b)<.008; R0.append(f_(V0_[k_][j_]*M1)); R1.append(f_(X[k_][j_]*M1)); C1.append((X[k_][j_]*M1).mean(0))
        R0=np.convolve(np.r_[R0[0],R0[0],R0,R0[-1],R0[-1]],np.ones(5)/5,'valid'); f2=np.interp(al0,bins,R0/np.array(R1)); c2=np.stack([np.interp(al0,bins,np.array(C1)[:,q]) for q in range(3)],1); P=X[k_]*M1; d_=P-c2; d_-=(d_@ax1)[:,None]*ax1; X[k_]=(P+d_*(f2-1)[:,None]*ms[k_])*M1
    return X
X_=keepgirth(X_); of_=((X_-V0_)*body.N).sum(1); X_=V0_+body.N*(of_.clip(-.006,.006)*ms[:,0]**.5*.85)[:,None]; body.V=X_;   # only out and in: along the skin nothing slides, or the veins would zigzag
if 1: N1_=nrm(body.V,body.F); body.N=nr(body.N*(1-ms)+N1_*ms); print('wrist evened, most mm',round(np.linalg.norm(X_-V0_,axis=1).max()*1000,1))
au=np.load(HERE+'arm_uv.npz'); mir=cKDTree(body.V).query(body.V*[-1,1,1])[1]; qa=au['q']; ka=(t_[qa]>.13).all(1); qa,ua_=qa[ka],au['uv'][ka]; fa_=np.r_[T2(qa),mir[T2(qa)][:,::-1]]; ut_=np.r_[ua_[:,[0,1,2]],ua_[:,[0,2,3]]]; a_=surf(body.V,fa_,body.W,body.n,body.D,body.DN,body.N); part(a_,'adam_arms',np.r_[ut_,ut_[:,::-1]],pic('arm_col.png',93),pic('arm_nrm.png',92),rough=.60)
hv=[];hf=[];hw_=[];hn=[]; rh=np.random.default_rng(5); sel_=rh.permutation(len(au['P']))[:900]   # real single hairs over the painted ones: seen from the side they stand off the skin
hb,hw0,hd0=None,None,None; thr=cKDTree(body.V); tv0=cKDTree(V0_)
for i in sel_:
    for s_ in(1,-1):
        M1=np.array([s_,1,1]); r_=au['P'][i]*M1; jn_=tv0.query(r_)[1]; r_=r_+body.V[jn_]-V0_[jn_]; n_=nr(au['N'][i]*M1); w_=nr(au['way'][i]*M1); w_=nr(w_-n_*(w_@n_)); L=au['L'][i]*rh.uniform(.8,1.3); sd=np.cross(n_,w_)*.5+n_*.5*rh.choice([-1,1]); wd=rh.uniform(.00007,.00012); o=len(hv); cv=rh.normal()*.25
        if ta(r_[None])[0]<.15: continue
        for k,(f_,h_) in enumerate(((0,-.0001),(.35,.0009),(.7,.0013),(1.,.0011))):
            c_=r_+w_*L*f_+n_*h_*L/.009+np.cross(n_,w_)*cv*L*f_*f_
            for g_ in((-1,1) if k<3 else (0,)): hv.append(c_+sd*g_*wd*(1-.25*k)); hn.append(n_)
        hf+=[[o,o+1,o+2],[o+1,o+3,o+2],[o+2,o+3,o+4],[o+3,o+5,o+4],[o+4,o+5,o+6]]
hv=np.array(hv); hm_=on(hv,np.array(hf),body,k=6); hm_.N=np.array(hn); part(hm_,'adam_arm_hair',hv[:,:2]*0+.5,flat((44,33,28)),rough=.7,two=True)
exec(open(HERE+'headjoin.inc.py').read())
# --- shirt: linen, sleeves rolled to the same height on both arms, a narrow band at the neck, buttons
LIN=pic('tx_linen_col.png'),pic('tx_linen_nrm.png'); st=G['shirt']; f=st.V[st.F].mean(1); isa=np.abs(f[:,0])>S0[0]+.012*0-(f[:,1]-S0[1])*.0; sg=np.sign
def shirt_uv(m):
    c=m.V[m.F].mean(1); u=round_uv(m,lambda P:np.array([0,0,NK[2]+.02])*[0,0,1]+P*[0,1,0],([1,0,0],[0,0,1]),12,lambda P:P[:,1]); dA=nr((E0-S0)[None])[0]
    for s_ in(1,-1):   # each sleeve, sewn in at the shoulder
        M1=np.array([s_,1,1]); k=(c[:,0]*s_>S0[0]-.005+.22*np.maximum(S0[1]-c[:,1],0)*0); k&=((c*M1-S0)@dA)>.018
        def ax(P): Q=P*M1; a=(Q-S0)@dA; b=np.clip((Q-E0)@nr(H0_-E0),0,None); return (np.where((a<np.linalg.norm(E0-S0))[:,None],S0+dA*a[:,None],E0+nr(H0_-E0)*b[:,None]))*M1
        L=lambda P:(lambda Q:np.where((Q-S0)@dA<np.linalg.norm(E0-S0),(Q-S0)@dA,np.linalg.norm(E0-S0)+np.maximum((Q-E0)@nr(H0_-E0),0)))(P*M1); e2=np.array([0,0,1.]); e1=nr(np.cross(dA,e2)); v=round_uv(m,ax,(e1*M1,e2),4,L); u[k]=v[k][...,::1]
    return u
exec(open(HERE+'folds.inc.py').read())
_rl=G['apron'].V[np.unique(rimloop(G['apron'].F))]; _n=cKDTree(G['apron'].V).query(st.V)[0]; _r=cKDTree(_rl).query(st.V)[0]; st.V=st.V-st.N*(.009*(_n<.024)*(st.V[:,2]>0)*np.maximum(ss(_r,.006,.030),(1-ss(st.V[:,1],WAIST+.09,WAIST+.15))*ss(_r,.002,.011)))[:,None]   # under the hide the linen is pressed in a little: else a twist of the waist pushes a sliver of it through
f_=st.V[st.F].mean(1); ap_=G['apron']; near_=cKDTree(ap_.V).query(f_)[0]; rim_=cKDTree(ap_.V[np.unique(rimloop(ap_.F))]).query(f_)[0]
hid=(near_<.022)&(f_[:,2]>0)&(rim_>np.interp(f_[:,1],[WAIST+.06,WAIST+.10],[.070,.045])); print('shirt under the hide, left away:',int(hid.sum())); st_=sub(st,(f_[:,1]>WAIST-.020)&~hid&(nkl(f_)<.006)); pass
def ring(host,prof,n,place):   # a closed roll round a limb: prof (along, out) by angle
    a=np.linspace(0,2*np.pi,n,endpoint=False); P=np.array([place(al,s,prof(al)) for s,al in enumerate(a)]); k=P.shape[1]; i=np.arange(n*k).reshape(n,k); j=np.roll(i,-1,0); F=np.concatenate([np.stack([i[:,q],j[:,q],j[:,(q+1)%k],i[:,(q+1)%k]],-1) for q in range(k)]); V=P.reshape(-1,3); F=T2(F); m=on(V,F,host,k=6,s=.004); c=V.reshape(n,k,3).mean(1); 
    if ((V-np.repeat(c,k,0))*m.N).sum()<0: m.F=m.F[:,::-1]; m.N=-m.N
    uv=np.stack(np.meshgrid(np.arange(n+1)/n,np.arange(k+1)/k,indexing='ij'),-1); q=np.concatenate([np.stack([np.stack([np.arange(n),np.full(n,q)],-1),np.stack([np.arange(n)+1,np.full(n,q)],-1),np.stack([np.arange(n)+1,np.full(n,q+1)],-1),np.stack([np.arange(n),np.full(n,q+1)],-1)],1) for q in range(k)]); q=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    if True: q=q if ((V[T2(F[:0])] if 0 else 1)) else q
    m.uvq=np.stack([q[...,0]/n,q[...,1]/k],-1); m.flip=(m.F[0]!=F[0]).any(); m.uvq=m.uvq[:,::-1] if m.flip else m.uvq; return m
ua=nr(H0_-E0); e2=nr(np.array([0,0,1.])-ua*ua[2]); e1=np.cross(ua,e2); arm_=np.where((body.V[:,0]>S0[0]+.05)&(t_>.05)&(t_<.45)&(limb>.6))[0]; q_=body.V[arm_]-E0; at_=np.c_[(q_@ua),np.arctan2(q_@e1,q_@e2)*.045]; at3=np.r_[at_,at_+[0,2*np.pi*.045],at_-[0,2*np.pi*.045]]; rad=np.hypot(q_@e1,q_@e2); TR=cKDTree(at3); 
def girth(al,l): dd,i=TR.query([l,(np.angle(np.exp(1j*al)))*.045],k=6); w=1/(dd+.002)**2; return (rad[i%len(arm_)]*w).sum()/w.sum()
rg=np.random.default_rng(8); ph=rg.uniform(0,6.28,(2,6))
for si,s_ in enumerate((1,-1)):
    wob=lambda al,k:sum(np.sin((j+1)*al+ph[si,(j+k)%6])/(j+1) for j in range(4)); L0,L1=ROLL[0]*LA,ROLL[1]*LA
    def prof(al):   # folded over three times: soft bulges at both edges, the edge of the last fold across it
        a0=L0+.0012*wob(al,0); a1=L1+.0016*wob(al,1); w=a1-a0; h=.0092+.0012*wob(al,2); cr=.0013*(1+wob(al,3)*.5); return np.array([(a0+w*x,y) for x,y in((.03,.0015),(.0,.0035),(.0,h*.75),(.06,h),(.16,h+.0010),(.30,h+.0004),(.42,h+.0012),(.56,h+.0010),(.60,h+.0016),(.625,h-cr),(.70,h-cr-.0002),(.82,h-.0008),(.93,h-.0010),(.985,h-.0025),(1.,h*.5),(.975,.0012),(.6,.0012),(.3,.0012))])
    place=lambda al,s,pr:np.array([(E0+ua*l+(e1*np.sin(al)+e2*np.cos(al))*(girth(al,l)+h_))*[s_,1,1] for l,h_ in pr]); m=ring(body,prof,64,place); part(m,'adam_cuff_'+'lr'[si],m.uvq*[4,1.6],*LIN)
for s_ in (1,-1):   # inside the roll the sleeve lies close to the arm, else its cloth shows through the roll as white dashes
    L0=ROLL[0]*LA; q_=st_.V*[s_,1,1]-E0; l_=q_@ua; x_,y_=q_@e1,q_@e2; r_=np.hypot(x_,y_); k_=np.where((st_.V[:,0]*s_>S0[0]+.03)&(l_>L0+.003)&(l_<L0+.12)&(r_<.09))[0]; al_=np.arctan2(x_[k_],y_[k_]); lim=np.array([girth(a,l) for a,l in zip(al_,l_[k_])])+.0025; cut_=np.maximum(r_[k_]-lim,0)*ss(l_[k_],L0+.003,L0+.010); d_=(e1*(x_[k_]/r_[k_])[:,None]+e2*(y_[k_]/r_[k_])[:,None])*cut_[:,None]; st_.V[k_]-=d_*[s_,1,1]; print('sleeve drawn in under the roll, points',len(k_),'most mm',(cut_.max()*1000).round(1) if len(k_) else 0)
    fc_=st_.V[st_.F].mean(1); lf=(fc_*[s_,1,1]-E0)@ua; st_=sub(st_,~((fc_[:,0]*s_>S0[0]+.03)&(lf>L0+.020)&(lf<L0+.14)))   # and it ends there: the roll is closed by itself
nb=np.where((np.hypot(body.V[:,0],body.V[:,2]-NK[2])<.115)&(np.abs(nkl(body.V))<.05)&(limb<.1))[0]; az=np.arctan2(body.V[nb,0],body.V[nb,2]-NK[2]+.012); kn=np.c_[np.cos(az),np.sin(az)]*.06; TK=cKDTree(np.c_[kn,nkl(body.V[nb])]); rn=np.hypot(body.V[nb,0],body.V[nb,2]-NK[2]+.012)
def neckr(al,l): dd,i=TK.query([np.cos(al)*.06,np.sin(al)*.06,l],k=12); w=1/(dd+.004)**2; return (rn[i]*w).sum()/w.sum()
bandr={}
def pband(al): return np.array([(-.013,.0030),(-.011,.0072),(.004,.0062),(.0195,.0050),(.0212,.0040),(.0205,.0026),(.004,.0026)])
def plband(al,s,pr):
    base=max(neckr(al,.0),neckr(al,.012)); o=[]
    for l,h in pr: rr=base+h+(.004*max(-l,0)/.012); x,z_=np.sin(al)*rr,np.cos(al)*rr+NK[2]-.012; o.append([x,NKY(z_)+l,z_])
    return np.array(o)
lv_=nkl(st_.V); q_=st_.V-[0,0,NK[2]-.012]; rr_=np.hypot(q_[:,0],q_[:,2]); al_=np.arctan2(q_[:,0],q_[:,2]); kk_=np.where((lv_>-.030)&(lv_<.05)&(rr_<.15))[0]; tb_=np.linspace(-np.pi,np.pi,73); bs_=np.array([max(neckr(a,.0),neckr(a,.012)) for a in tb_]); lim=np.interp(al_[kk_],tb_,bs_)+np.interp(lv_[kk_],[-.012,-.010,.004,.05],[.0040,.0035,.0030,.0020]); lim=np.maximum(lim,np.array([neckr(a_,l_) for a_,l_ in zip(al_[kk_],lv_[kk_])])+.0030);  w_=ss(lv_[kk_],-.019,-.011); cut_=np.maximum(rr_[kk_]-lim,0)*w_; st_.V[kk_]-=np.c_[q_[kk_,0],0*lim,q_[kk_,2]]/rr_[kk_][:,None]*cut_[:,None]; print('shirt drawn under the collar, most mm',round(cut_.max()*1000,1)); exec(open(HERE+'open.inc.py').read()); part(st_,'adam_shirt',shirt_uv(st_),*LIN)   # the tail ends just under the waistband: longer, it came out through the seat in a deep bend
m=openband(); part(m,'adam_collar',m.uvq*[5,.9],*LIN); collar=m
def strip(host,path,w,t,n=60,across=5,under=.0008,smooth=6):   # a flat band laid on a surface along a path; host may be a list, the first is the outermost
    hs=host if isinstance(host,list) else [host]; path=np.array(path,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]; u=np.linspace(0,s[-1],n); P=np.stack([np.interp(u,s,path[:,c]) for c in range(3)],1); tm=[trimesh.Trimesh(h.V,h.F,process=False) for h in hs]
    def lay(Q):
        best=None
        for h,tmh in zip(hs,tm):   # the nearest surface; where two lie on one another, the outer one
            c,dd,f_=trimesh.proximity.closest_point(tmh,Q); n_=nr((h.N[h.F[f_]]*np.nan_to_num(trimesh.triangles.points_to_barycentric(h.V[h.F[f_]],c)).clip(0,1)[...,None]).sum(1))
            if best is None: best=(c,n_,dd); continue
            both=(np.linalg.norm(c-best[0],axis=1)<.022); pickn=np.where(both,((c-best[0])*best[1]).sum(1)>0,dd<best[2]); best=(np.where(pickn[:,None],c,best[0]),np.where(pickn[:,None],n_,best[1]),np.where(pickn,dd,best[2]))
        best=best[:2]
        return best
    for _ in range(smooth): c,n_=lay(P); P=c; P[1:-1]=P[1:-1]*.5+.25*(P[:-2]+P[2:]); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))]; u=np.linspace(0,s[-1],n); P=np.stack([np.interp(u,s,P[:,c_]) for c_ in range(3)],1)
    c,n_=lay(P); tg=nr(np.gradient(c,axis=0)); sd=nr(np.cross(n_,tg)); x=np.linspace(-.5,.5,across)*w; Q=(c[:,None]+sd[:,None]*x[None,:,None]).reshape(-1,3); q,nq=lay(Q); q=q.reshape(n,across,3); nq=nq.reshape(n,across,3); h=((q-c[:,None])*n_[:,None]).sum(2)
    for _ in range(4): h[1:-1]=np.maximum(h[1:-1],.5*h[1:-1]+.25*(h[:-2]+h[2:]))
    top=c[:,None]+sd[:,None]*x[None,:,None]+n_[:,None]*(h+t+under)[...,None]; bot=top-n_[:,None]*t; ringP=np.concatenate([top,bot[:,::-1]],1); k=2*across; i=np.arange(n*k).reshape(n,k); F=np.concatenate([np.stack([i[:-1,a],i[1:,a],i[1:,(a+1)%k],i[:-1,(a+1)%k]],-1) for a in range(k)]+[np.array([[i[e,a],i[e,a+1],i[e,k-2-a],i[e,k-1-a]] if e==0 else [i[e,a+1],i[e,a],i[e,k-1-a],i[e,k-2-a]] for a in range(across-1)]) for e in(0,-1)]); F=T2(F); V=ringP.reshape(-1,3); m=on(V,F,join(hs),k=8,s=.003); g=nrm(V,F); ref=np.concatenate([np.repeat(n_[:,None],across,1),-np.repeat(n_[:,None],across,1)],1).reshape(-1,3)
    if (g*ref).sum()<0: m.F=m.F[:,::-1]; m.N=-m.N
    uu=np.repeat(u[:,None],k,1); vv=np.repeat(np.r_[x,x[::-1]][None],n,0); m.uvp=np.c_[uu.ravel(),vv.ravel()]; m.mid,m.up,m.along=c+n_*(t+under),n_,tg; return m
front=lambda host,x,y:host.V[np.argmin((host.V[:,0]-x)**2+(host.V[:,1]-y)**2+np.where(host.N[:,2]>.2,0,9))]
bk=lambda host,x,y:host.V[np.argmin((host.V[:,0]-x)**2+(host.V[:,1]-y)**2+np.where(host.N[:,2]<-.2,0,9))]
pl=strip(st,[front(st,.0,y) for y in np.linspace(VB+.004,1.14,12)],.034,.0012,40,under=.0026); sides=[strip(st_o,[lip(s_,y) for y in np.linspace(VT+.011,VB-.002,16)],.015,.0011,30,under=.0010,smooth=1) for s_ in(1,-1)]; pl_uv=[q.uvp[:,::-1]/TL for q in[pl]+sides]; pl_all=join([pl]+sides); pl_all.up=pl.up; pl_all.mid=pl.mid
part(pl_all,'adam_placket',np.concatenate(pl_uv),*LIN)
def button(c,n_,up,host,R_=.0056,h=.0024):
    s_=nr(np.cross(up,n_)); up=np.cross(n_,s_); a=np.linspace(0,2*np.pi,18,endpoint=False); pr=((R_,0),(R_,h*.7),(R_*.88,h),(R_*.66,h*.72),(0.0005,h*.66)); V=np.concatenate([c+(np.cos(a)[:,None]*s_+np.sin(a)[:,None]*up)*x+n_*y for x,y in pr]); i=np.arange(90).reshape(5,18); F=T2(np.concatenate([np.stack([i[k],np.roll(i[k],-1),np.roll(i[k+1],-1),i[k+1]],-1) for k in range(4)])); m=on(V,F,host,k=1); m.W[:]=m.W.mean(0); m.D[:]=m.D.mean(1,keepdims=True); m.DN[:]=0
    if (m.N[72:]@n_).mean()<0: m.F=m.F[:,::-1]; m.N=-m.N
    return m
yb=[VB-.016,VB-.085]; bs=[button(pl.mid[i],pl.up[i],np.array([0,1.,0]),pl) for i in[np.argmin(np.abs(pl.mid[:,1]-y)) for y in yb]]; bs=join(bs); part(bs,'adam_buttons',bs.V[:,:2]*0+.5,flat((172,150,118)),rough=.45)
# --- trousers
WO=pic('tx_wool_col.png'),pic('tx_wool_nrm.png'); pt=G['pants']
def pants_uv(m):
    c=m.V[m.F].mean(1); u=round_uv(m,lambda P:P*[0,1,0]+[0,0,-.005],([1,0,0],[0,0,1]),13,lambda P:P[:,1]); leg=c[:,1]<HI-.075
    for s_ in(1,-1):
        M1=np.array([s_,1,1]); A,B_,D_=J_('thigh_l'),J_('calf_l'),J_('foot_l'); ax=lambda P:np.stack([np.interp(P[:,1],[D_[1],B_[1],A[1]],[D_[0],B_[0],A[0]])*s_,P[:,1],np.interp(P[:,1],[D_[1],B_[1],A[1]],[D_[2],B_[2],A[2]])],1); v=round_uv(m,ax,([s_,0,0],[0,0,1]),6,lambda P:P[:,1]); k=leg&(c[:,0]*s_>0); u[k]=v[k]
    return u
hy=lambda P:HEM+.36*np.clip(P[...,2]-(J_('foot_l')[2]-.057),0,.14); hemf=((pt.V[pt.F][...,1]-hy(pt.V[pt.F])).max(1)<.045); hl=back(sub(pt,hemf),.0045 if os.environ.get('PHONE') else .0016); he_=edge(pt,.0016,lambda P:P[...,1]<HEM+.12); full=join([pt,hl,he_]); U=pants_uv(full); part(full,'adam_trousers',U,*WO)
loop=lambda host,y,n=40,**k:[host.V[np.argmin((host.V[:,1]-y)**2*4+((np.arctan2(host.V[:,0],host.V[:,2])-a+np.pi)%(2*np.pi)-np.pi)**2*.02+np.where(np.abs(host.V[:,0])<S0[0]-.01,0,9))] for a in np.linspace(-np.pi,np.pi,n)]
wb=strip(pt,loop(pt,WAIST-.019),.034,.0014,110,under=.0006); part(wb,'adam_waistband',wb.uvp/TL,*WO)
# --- boots
bo=np.load(HERE+'boot.npz'); bv,bw,bf=C['boot_V'],bones(C['boot_W']),C['boot_F']
half=len(bv)//2; Lb=surf(bv[:half],bf[(bf<half).all(1)],bw[:half]); P0=bo['V']; dq,iq=cKDTree(np.zeros((1,3))).query([[0,0,0]]); X=P0.copy(); fo=J_('foot_l'); X+=[fo[0],0,fo[2]-.064]; X[:,2]-=np.clip((X[:,1]-.085)*.22,0,.03); X[:,0]+=(J_('calf_l')[0]-fo[0])/(KN-AN)*np.maximum(X[:,1]-AN,0); dq,iq=cKDTree(Lb.V).query(X); ax_=np.stack([np.interp(X[:,1],np.linspace(.08,.24,17),[(X[np.abs(X[:,1]-y)<.008][:,c].min()+X[np.abs(X[:,1]-y)<.008][:,c].max())/2 for y in np.linspace(.08,.24,17)]) for c in(0,2)],1); X[:,[0,2]]+=(ax_-X[:,[0,2]])*(.13*ss(X[:,1],.095,.150))[:,None]   # the shaft stays clear of the cloth over it
print('boot fits mm',(dq.max()*1000).round(3))
if os.environ.get('PHONE'):   # phones: one boot thinned in Blender (it keeps the picture's islands together), the shaft only as high as a lifted hem shows it
    import bpy; bo={k:bo[k] for k in bo}; F=bo['F'].astype(int); F=F[X[F][...,1].max(1)<.165]; _,k_,u_=np.unique((X*1e5).round().astype(int),axis=0,return_index=True,return_inverse=True); u_=u_.ravel(); Q=u_[F]; ok=(Q[:,0]!=Q[:,1])&(Q[:,1]!=Q[:,2])&(Q[:,0]!=Q[:,2]); Q=Q[ok]; F=F[ok]
    me=bpy.data.meshes.new('b'); me.from_pydata(X[k_].tolist(),[],Q.tolist()); l_=me.uv_layers.new(); l_.data.foreach_set('uv',bo['uv'][F.ravel()].astype('f4').ravel()); me.polygons.foreach_set('use_smooth',[True]*len(Q)); o_=bpy.data.objects.new('b',me); bpy.context.collection.objects.link(o_); md=o_.modifiers.new('d','DECIMATE'); md.ratio=1150/len(Q); e_=o_.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e_.calc_loop_triangles()
    T_=np.array([t.vertices[:] for t in e_.loop_triangles]); L_=np.array([t.loops[:] for t in e_.loop_triangles]); VV=np.array([v.co[:] for v in e_.vertices]); UU=np.array([x.uv[:] for x in e_.uv_layers[0].data]); NN=np.array([v.normal[:] for v in e_.vertices]); key=np.c_[T_.ravel(),(UU[L_.ravel()]*4096).round().astype(int)]; _,a_,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi_=T_.ravel()[a_]; iq=iq[cKDTree(X).query(VV[vi_])[1]]; X=VV[vi_]; bo['N']=NN[vi_]; bo['uv']=UU[L_.ravel()][a_]; bo['F']=inv.reshape(-1,3); print('boot for phones',len(T_),'faces',len(X),'points')
for si,s_ in enumerate((1,-1)):
    W_=bw[(0 if s_>0 else half)+iq]; F=bo['F'].astype(int); keep=X[F][...,1].max(1)<.205; F=F[keep]; m=surf(X*[s_,1,1],F if s_>0 else F[:,::-1],W_,N=bo['N']*[s_,1,1]); p=part(m,'adam_boot_'+'lr'[si],bo['uv'],bo['col'].tobytes(),bo['nrm'].tobytes(),rough=.58,two=True)
# --- the apron: bib on the chest, below the waist a hide that the game moves (apron.ts)
ap=G['apron']; uvA=C['apron_uv']; nc=79; nrw=len(ap.V)//nc; v_=(uvA[:,1].max()-uvA[:,1]); U=np.c_[uvA[:,0]/.70+.5,v_/.87+.004]; rowy=uvA[::nc,1]; cutr=int(np.argmin(np.abs(rowy-(WAIST+.008)))); print('apron rows',nrw,'live from',cutr)
HD=pic('tx_hide_col.png',90,(1024,1280)),pic('tx_hide_nrm.png',90,(1024,1280)); TH=.0024
fr=(np.arange(len(ap.V))//nc)[ap.F]; bib=sub(ap,fr.max(1)<=cutr+1); bu=U[np.unique(ap.F[fr.max(1)<=cutr+1])]
b2=back(bib,TH); b3=edge(bib,TH); bb=join([bib,b2,b3]); dd,i=cKDTree(bib.V).query(b3.V[:len(b3.V)//2]); ub=np.r_[bu,bu,bu[i],bu[i]]; part(bb,'adam_apron_bib',ub,*HD,rough=.52)
rows=np.r_[np.arange(cutr,nrw-1,2),nrw-1]; cols=np.arange(0,nc,2); gi=(rows[:,None]*nc+cols).ravel(); R_,C_=len(rows),len(cols); id_=np.arange(R_*C_).reshape(R_,C_); q=np.stack([id_[:-1,:-1],id_[1:,:-1],id_[1:,1:],id_[:-1,1:]],-1).reshape(-1,4); F=T2(q); F=F if (nrm(ap.V[gi],F)*ap.N[gi]).sum()>0 else F[:,::-1]; sk=surf(ap.V[gi],F,ap.W[gi]); s2=back(sk,TH); s3=edge(sk,TH); us=U[gi]; dd,i=cKDTree(sk.V).query(s3.V[:len(s3.V)//2]); n3=len(i)
part(join([sk,s2,s3]),'adam_apron_skirt',np.r_[us,us,us[i],us[i]],*HD,rough=.52)
# below the waist the hide is cut in at both sides: an apron as wide as the seams of the trousers lies in the way of arms that swing
SLIM=.78; rg=ap.V[gi].reshape(R_,C_,3); ug=us[:R_*C_].reshape(R_,C_,2); rn=rg.copy(); un=ug.copy(); c0_=np.linspace(-1,1,C_)
for r in range(R_):
    f=1-(1-SLIM)*ss(np.array(float(r)),0.,7.); x_=c0_*f
    for k in range(3): rn[r,:,k]=np.interp(x_,c0_,rg[r,:,k])
    for k in range(2): un[r,:,k]=np.interp(x_,c0_,ug[r,:,k])
rn=rn.reshape(-1,3); un=un.reshape(-1,2); print('hide wide at the hem cm',round(np.linalg.norm(np.diff(rn[-C_:],axis=0),axis=1).sum()*100,1))
json.dump(dict(waist=round(float(wb.V[:,1].mean()),4),bind={a:np.round(BB[i].T.ravel(),6).tolist() for i,a in enumerate(names) if a in('pelvis','spine_01','spine_02','thigh_l','thigh_r','calf_l','calf_r','foot_l','foot_r')},rows=R_,cols=C_,thick=TH,rest=np.round(rn,5).ravel().tolist(),uv=np.round(un,5).ravel().tolist(),rim=i[:].tolist(),faces=F.ravel().tolist(),rimfaces=(s3.F).ravel().tolist()),open(HERE+'apron.json','w'))
TAPE=pic('tx_drill_col.png'),pic('tx_drill_nrm.png'); yw=float(rowy[cutr]); hb=[ap,st]
band=strip(hb,[(lambda a:(lambda p:p)(ap.V[cutr*nc+int(a)]))(a) for a in np.arange(0,nc,3)],.026,.0024,90,under=.0030); part(band,'adam_apron_band',np.c_[band.uvp[:,0]/.70,band.uvp[:,1]/.87+.5],*HD,rough=.5)
ends=[ap.V[cutr*nc],ap.V[cutr*nc+nc-1]]; ends=ends if ends[0][0]>0 else ends[::-1]; aL=np.arctan2(ends[0][0],ends[0][2]); tie=[]
arc=[st.V[np.argmin((st.V[:,1]-(yw+.004))**2*4+((np.arctan2(st.V[:,0],st.V[:,2])-a+np.pi)%(2*np.pi)-np.pi)**2*.02+np.where(np.abs(st.V[:,0])<S0[0]-.01,0,9))] for a in np.linspace(aL-.10,2*np.pi-aL+.10,30)]; tie.append(strip(st,arc,.020,.0014,80,under=.0012))
mb=tie[0].mid[len(tie[0].mid)//2]; un=tie[0].up[len(tie[0].mid)//2]
for x,L_,sw in((.012,.17,.018),(-.010,.13,-.022)): tie.append(strip([wb,pt],[mb+[x*.2,-.002,-.002]]+[bk(pt,x+sw*k/6,yw-.012-L_*k/6) for k in range(1,7)],.018,.0012,26,under=.0010))
k_=np.linspace(0,1,9); blob=[]   # the knot: two flat loops and a wrap
for s_ in(1,-1):
    a=np.linspace(0,2*np.pi,22,endpoint=False); cen=mb+un*.006; ly=np.array([0,1.,0]); lx=nr(np.cross(ly,un)); P=np.concatenate([cen+lx*(s_*(.024-.024*np.cos(a)))[:,None]+ly*(np.sin(a)*.011-.010*(1-np.cos(a))/2)[:,None]+un*(.0035*np.sin(a)+o_)[:,None]*1. for o_ in(0*a,0*a)]); w_=np.r_[-np.ones(22),np.ones(22)]*.0085; tn=nr(np.gradient(P[:22],axis=0)); sd=nr(np.cross(tn,un)*.35+un*.95); V=np.r_[P[:22]-sd*.007,P[:22]+sd*.007]; i=np.arange(22); j=np.roll(i,-1); F=np.r_[np.c_[i,j,j+22],np.c_[i,j+22,i+22]]; m=on(V,F,tie[0],k=1); m2=back(m,.0010); m.D*=0; m2.D=m.D; m.W[:]=m.W.mean(0); m2.W=m.W; e=join([m,m2]); e.uvp=np.r_[P[:22,:2],P[:22,:2]+.01]; e.uvp=np.r_[e.uvp,e.uvp]; blob.append(e)
tie+=blob; tm_=join(tie); part(tm_,'adam_apron_tie',np.concatenate([a.uvp for a in tie])*[1/.70,1/.87]+[.3,.45],*HD,rough=.6)   # leather ties, as in his photograph
c0,c1=[ap.V[int(nc*1+k)] for k in(5,nc-6)]; c0,c1=(c0,c1) if c0[0]>0 else (c1,c0); nape=bk(st,0,nkl(np.array([[0,0,-.075]]))[0]*0+NK[1]-.040); shd=lambda s_:st.V[np.argmin((st.V[:,0]-s_*.098)**2+(st.V[:,2]+.012)**2+np.where(st.N[:,1]>.5,0,9))]; mid_=lambda s_:st.V[np.argmin((st.V[:,0]-s_*.078)**2+(st.V[:,2]+.062)**2+np.where((st.N[:,1]>.0)&(st.V[:,1]>1.40),0,9))]
apb=sub(ap,fr.max(1)<12); print('strap',[np.round(a,3).tolist() for a in(c0,shd(1),mid_(1),nape)]); neck=strip([apb,collar,st],[c0+[0,-.030,0],c0,front(st,.100,1.36),shd(1),mid_(1),nape,mid_(-1),shd(-1),front(st,-.100,1.36),c1,c1+[0,-.030,0]],.024,.0022,150,under=.0034,smooth=30); part(neck,'adam_apron_strap',np.c_[neck.uvp[:,0]/.70,neck.uvp[:,1]/.87+.12],*HD,rough=.6)
rv=[button(neck.mid[i],neck.up[i],np.array([0,1.,0]),neck,.0046,.0018) for i in(4,8,-9,-5)]; rv=join(rv); part(rv,'adam_rivets',rv.V[:,:2]*0+.5,flat((150,118,66)),rough=.38)
# --- a pocket on the bib, the folding ruler in it
px,py0,py1,pw=-.052,1.115,1.235,.092; k=(np.abs(uvA[:,0]-px*np.sign(1))<pw/2+.005)&(uvA[:,1]>py0)&(uvA[:,1]<py1); k=(np.abs(ap.V[:,0]-px)<pw/2)&(uvA[:,1]>py0)&(uvA[:,1]<py1); pf=sub(ap,k[ap.F].all(1)); idx=np.unique(ap.F[k[ap.F].all(1)]); w=uvA[idx]; b_=np.minimum(1-ss(np.abs(pf.V[:,0]-px),pw/2-.016,pw/2-.004),ss(w[:,1],py0,py0+.018)); pf.V=pf.V+pf.N*(.0016+.0150*b_)[:,None]; pf.N=nrm(pf.V,pf.F); pe=edge(pf,.0020); dd,i=cKDTree(pf.V).query(pe.V[:len(pe.V)//2]); up=U[idx]+[.31,.20]; part(join([pf,back(pf,.0020),pe]),'adam_apron_pocket',np.r_[up,up,up[i],up[i]],*HD,rough=.64)
cen=ap.V[np.argmin((ap.V[:,0]-(px+.006))**2+(uvA[:,1]-1.205)**2)]; j_=np.argmin(np.linalg.norm(ap.V-cen,axis=1)); n_=ap.N[j_]; upv=nr(ap.V[j_-6*nc]-ap.V[j_+6*nc]); sd=np.cross(upv,n_); tl=.05; upv=nr(upv+sd*tl); sd=np.cross(upv,n_); Rl=[]; Ru=[]
for a in range(4):   # four leaves, folded
    x0,x1=-.0165,.0165; y0,y1=-.060,.092-.0012*(a%2); z0=.0024+a*.0026; z1=z0+.0023; c_=np.array([[x,y,q] for q in(z0,z1) for y in(y0,y1) for x in(x0,x1)]); V=[];F=[];uvv=[]
    for fc,uvx in(((4,5,7,6),1),((1,0,2,3),1),((0,1,5,4),0),((2,6,7,3),0),((0,4,6,2),0),((1,3,7,5),0)): s0=len(V); V+=[c_[q] for q in fc]; F+=[[s0,s0+1,s0+2],[s0,s0+2,s0+3]]; uvv+=[[(c_[q][1]+.075)/.20+.02*a,.5+c_[q][0]/.033*(.98 if uvx else .3)] for q in fc]
    V=np.array(V); V=cen+sd*V[:,[0]]+upv*V[:,[1]]+n_*V[:,[2]]; F=np.array(F); m=on(V,F,ap,k=1); fn=nr(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])); m.N=np.repeat(fn[::2],4,0); ctr=V.mean(0)
    if ((V-ctr)*m.N).sum()<0: m.F=m.F[:,::-1]; m.N=-m.N
    m.W[:]=ap.W[j_]; m.D=np.repeat(ap.D[:,[j_]],len(V),1); m.DN[:]=0; Rl.append(m); Ru+=uvv
rl=join(Rl); part(rl,'adam_ruler',np.array(Ru),pic('tx_rule_col.png'),pic('tx_rule_nrm.png'),rough=.5)
# --- glasses and pencil on his own nose and ears
import specs as GE; hdp=[p for p in parts if p['name']=='adam_head'][0]; hV,hF=hdp['V'],hdp['F']; ears=EARS
ig=names.index('Head'); wo=lambda n:np.eye(len(names))[np.full(n,ig)]
GL=GE.glasses(BB[74:76,:3,3],hV,hF,ears); 
for (v_g,n_g,f_g),nm_g,kw in zip(GL[:3],('adam_glasses','adam_glass','adam_glasses_wire'),(dict(col=flat((168,164,158)),rough=.30,metal=.45),dict(col=flat((235,240,240)),rough=.04,blend=[1,1,1,.10]),dict(col=flat((168,104,62)),rough=.36,metal=.85))): m=surf(v_g,f_g,wo(len(v_g)),N=n_g); part(m,nm_g,v_g[:,:2]*0+.5,kw.pop('col'),**kw)
po,pd=GE.pencil(GE.groove(GE.Skin(hV,hF),ears[1],-1)[1],GL[3][1],hV,hF,-1); v_g,n_g,f_g,u_g=GE.pencil_mesh(po,pd,-1); pc=np.full((8,60,3),0,'u1'); pc[:,:12]=(70,120,150)[::1]; pc[:,12:36]=(120,168,205); pc[:,36:]=(58,56,54); part(surf(v_g,f_g,wo(len(v_g)),N=n_g),'adam_pencil',u_g,cv2.imencode('.png',pc)[1].tobytes(),rough=.55)
exec(open(HERE+'facegl.inc.py').read())
if os.environ.get('PHONE'): TUFTS,SINGLES,SEG,HAIRW=0,1540,3,2.9   # phones: fewer and thicker hairs over the photographed ones
exec(open(HERE+'hair.inc.py').read())
write(sys.argv[1],parts,names,BB,parent); T={}; loc={}
for i,a in enumerate(nm): L=np.linalg.inv(BB[par[i]])@BB[i] if par[i]>=0 else BB[i]; loc[a]=L[:3,3].tolist()
W0=H0.copy()
for i in range(74):
    if par[i]>=0: rl_=np.linalg.inv(H0[par[i]])@H0[i]; rl_=rl_.copy(); rl_[:3,3]=loc[nm[i]]; W0[i]=W0[par[i]]@rl_
json.dump({'t':loc,'T_pose':{a:W0[i,:3,3].round(4).tolist() for a,i in ix.items()},'bind':{a:B[i,:3,3].round(4).tolist() for a,i in ix.items()}},open(sys.argv[2],'w')); print('all',sum(len(p['F']) for p in parts),'faces'); np.savez('/tmp/adam_parts.npz',**{p['name']+'|'+k:p[k] for p in parts for k in('V','F')})

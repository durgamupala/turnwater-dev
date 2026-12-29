# clothes.inc.py : (inside bind) jumper, trousers and boots take helper bones and bend shapes from the body under them
sys.path.insert(0,'/tmp/mhr'); z=np.load('/tmp/mhr_adam/suit2.npz'); sh=np.load('/tmp/mhr_adam/shapes.npz'); sn=np.load('/tmp/mhr_adam/shapes_n.npz'); K=list(sh.keys()); sV=z['V'].astype(float); small=lambda V:(lambda k,o:(o+(V-o)*k,k))(1-.073*(lambda t:t*t*(3-2*t))(np.clip((V[:,1]-1.43)/.10,0,1))[:,None],np.array([0,1.435,.035])); sV=small(sV)[0]; sQ=z['Q']; sT=np.r_[sQ[:,[0,1,2]],sQ[:,[0,2,3]]]
print('joints agree mm',(np.abs(z['B'][:,:3,3]-B[:,:3,3]).max()*1000).round(2)); he=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True); HN=[str(x) for x in he['names']]; o0=len(names)
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]; BB=np.concatenate([BB,M[None]]); names=names+[h]; parent=parent+[names.index(str(he['par'][k]))]
def to79(W): o=np.zeros((len(W),len(names))); o[:,:74]=W[:,:74]; o[:,o0:]=W[:,74:]; return o
sW=to79(he['W']); sN=np.zeros_like(sV); f=np.cross(sV[sT[:,1]]-sV[sT[:,0]],sV[sT[:,2]]-sV[sT[:,0]]); [np.add.at(sN,sT[:,c],f) for c in range(3)]; sN=nr(sN+1e-12)
MP=np.stack([sh[k] for k in K],1).reshape(len(sV),-1); MN=np.stack([sn[k] for k in K],1).reshape(len(sV),-1); X=np.c_[sV,sN,sW,MP,MN].astype('f4'); nw=len(names)
from scipy.sparse import coo_matrix as _co
import os; SQ=float(os.environ.get('SQ',.15))
KEEP={}; TENT=float(os.environ.get('TENT',.007))   # wool over the point of the elbow stands up like a tent
mirV=cKDTree(sV).query(sV*[-1,1,1])[1]
def crest(V_,N1,w,i,mp,W_):   # a lifted arm presses the cloth on top of the shoulder together: there it lies on the body as one even sheet, its own small folds would run through each other
    mp=mp.reshape(len(V_),-1,3).astype(float); sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); vb=lambda A:np.einsum('nk,nk...->n...',w,A[i])
    c0=vb(sV); h=np.clip(np.einsum('ni,ni->n',V_-c0,N1),-.002,.020)
    for k,n in enumerate(K):
        f=f"/tmp/mhr_adam/posed/{n.replace('_r_','_l_')}.npz"
        if not n.startswith('shoulder') or not os.path.exists(f): continue
        g=int(n.split('_')[-1]); q=np.load(f); y,M=q['y'].astype(float),q['M'].astype(float); sg=1.
        if '_r_' in n: S=np.array([-1,1,1.]); y=y[mirV]*S; M=M[mirV]*S[:,None]*S[None]; sg=-1.
        d_=MP[:,k*3:k*3+3]; f_=np.cross(y[sT[:,1]]-y[sT[:,0]],y[sT[:,2]]-y[sT[:,0]]); yn=np.zeros_like(y); [np.add.at(yn,sT[:,c],f_) for c in range(3)]; yn=nr(yn+1e-12)
        Mc=vb(M); Yc=vb(y)+np.einsum('nij,nj->ni',Mc,V_+mp[:,k])-vb(np.einsum('nij,nj->ni',M,sV+d_)); a_=B[ix['upperarm_'+('l' if sg>0 else 'r')],:3,3]; r=np.linalg.norm((V_-(a_+[-sg*.042,.055,0]))*[1,1,.8],axis=1); m=(1-sm(r,.075,.125))*sm(g,85,125)*sm(np.interp(az_(V_)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]])-V_[:,1]+np.clip(np.hypot(V_[:,0],V_[:,2]-rc[1])-.085,0,1)*2,.022,.045)
        if m.max()<=0: continue
        KEEP['m']=np.maximum(KEEP['m'],m); Yt=vb(y)+nr(vb(yn))*(h*.8+.002)[:,None]; mp[:,k]+=np.einsum('nij,nj->ni',np.linalg.inv(Mc),(Yt-Yc)*m[:,None])
    return mp.reshape(len(V_),-1)
def sleeve(V_,N1,w,i,mp):   # over the bent elbow the sleeve is drawn tight: it lies on the point of the elbow, and only in the crook it keeps its folds
    mp=mp.reshape(len(V_),-1,3).astype(float); sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); vb=lambda A:np.einsum('nk,nk...->n...',w,A[i]); h=np.clip(np.einsum('ni,ni->n',V_-vb(sV),N1),-.002,.02); own=0; Dn,ni=cKDTree(sV).query(V_-N1*np.maximum(h,0)[:,None],k=6); wn=np.exp(-(Dn/.006)**2)+1e-9; wn/=wn.sum(1,keepdims=True); vc=lambda A:np.einsum('nk,nk...->n...',wn,A[ni])
    import glob
    for f in glob.glob('/tmp/mhr_adam/posed/elbow_l_*.npz'):
        g=int(f.split('_')[-1][:-4]); 
        if g<=0: continue
        q=np.load(f)
        for a_ in 'lr':
            c=[k for k,n in enumerate(K) if n.startswith('elbow_'+a_) and abs(int(n.split('_')[-1])-39-g)<=1]; assert len(c)==1,(g,c); k=c[0]; y,M=q['y'].astype(float),q['M'].astype(float)
            if a_=='r': S=np.array([-1,1,1.]); y=y[mirV]*S; M=M[mirV]*S[:,None]*S[None]
            d_=MP[:,k*3:k*3+3]; f_=np.cross(y[sT[:,1]]-y[sT[:,0]],y[sT[:,2]]-y[sT[:,0]]); yn=np.zeros_like(y); [np.add.at(yn,sT[:,c_],f_) for c_ in range(3)]; yn=nr(yn+1e-12)
            Mc=vb(M); Yc=vb(y)+np.einsum('nij,nj->ni',Mc,V_+mp[:,k])-vb(np.einsum('nij,nj->ni',M,sV+d_)); E_,S_,H_=B[ix['lowerarm_'+a_],:3,3],B[ix['upperarm_'+a_],:3,3],B[ix['hand_'+a_],:3,3]; out=-nr((nr(S_-E_)+nr(H_-E_))[None])[0]; r=V_-E_
            m=np.exp(-(np.linalg.norm(r,axis=1)/.125)**4)*sm(r@out,-.024,.016)*sm(g,0,20); Yt=vc(y)+nr(vc(yn))*np.minimum(h,.0025)[:,None]; mid=lambda j:y[np.argsort(np.linalg.norm(sV-j,axis=1))[:40]].mean(0); s0,h0=mid(S_),mid(H_); nb_=np.linalg.norm(sV-E_,axis=1)<.065; ce=y[nb_].mean(0); oo=nr((2*ce-s0-h0)[None])[0]; tp=y[nb_][np.argmax(y[nb_]@oo)]; Yt=Yt+oo*(TENT*sm(g,0,24)*np.exp(-(np.linalg.norm(Yt-tp,axis=1)/.020)**2))[:,None]; KEEP['m']=np.maximum(KEEP['m'],m); mp[:,k]+=np.einsum('nij,nj->ni',np.linalg.inv(Mc),KEEP['sm']((Yt-Yc)*m[:,None])); own=max(own,np.abs((Yt-Yc)*m[:,None]).max())
    print('sleeve drawn onto the elbow, most mm',own*1000); return mp.reshape(len(V_),-1)
def ontobody(p,wide=.009,foot=None):
    V_=p['V'].astype(float); N1=nr(p['N'].astype(float)+1e-12); inner=np.zeros(len(V_),bool); kd=cKDTree(sV); D_,i=kd.query(V_,k=60)
    al=np.einsum('ni,nki->nk',N1,sN[i]); al=np.where((al.max(1)<.1)[:,None],-al,al)   # an inside face looks the other way
    d0=D_[:,:1]; w=np.exp(-((D_-d0)/(wide+.6*d0))**2)*np.clip(al+.25,.0005,1)**2; w/=w.sum(1,keepdims=True)
    W_=(sW[i]*w[...,None]).sum(1); mp=np.einsum('nk,nkm->nm',w,MP[i]); mn=np.einsum('nk,nkm->nm',w,MN[i])
    u,wl=np.unique(V_.round(4),axis=0,return_inverse=True); wl=wl.ravel(); F_=p['F']; e_=np.r_[wl[F_[:,[0,1]]],wl[F_[:,[1,2]]],wl[F_[:,[2,0]]]]; n_=len(u); cn=np.bincount(wl,minlength=n_)[:,None]
    A_=_co((np.ones(len(e_)*2),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(n_,n_)).tocsr(); A_=(A_>0).astype('f4'); import scipy.sparse as sp_; A_=sp_.diags(1/np.maximum(np.asarray(A_.sum(1)).ravel(),1))@A_
    S_=_co((np.ones(len(wl)),(wl,np.arange(len(wl)))),shape=(n_,len(wl))).tocsr()
    if 'knit' in p['name']:   # small sharp folds inside the forearm drew a saw along the outline
        q_=S_@V_/cn; q0_=q_.copy(); m_=np.clip((np.abs(q_[:,0])-.22)/.06,0,1)[:,None]*.6
        for _ in range(5): q_=q_+(A_@q_-q_)*m_
        V_=V_+(q_-q0_)[wl]; p['V']=V_
    def even(D,n=10):   # what draws the wool is even over a finger's breadth: the small folds ride along and do not turn over
        D=S_@D/cn
        for _ in range(n): D=D*.4+(A_@D)*.6
        return D[wl]
    KEEP['sm']=even; KEEP['m']=np.zeros(len(V_))
    if 'knit' in p['name']: mp=sleeve(V_,N1,w,i,crest(V_,N1,w,i,mp,W_))
    # cloth is one sheet: what it takes from the body is evened along itself
    G=np.zeros((n_,W_.shape[1]+mp.shape[1]+mn.shape[1]),'f4'); H=np.c_[W_,mp,mn].astype('f4'); np.add.at(G,wl,H) if n_<0 else None; G=(S_@H)/cn
    G0=G.copy(); km=((S_@KEEP['m'])/cn[:,0])[:,None]
    for _ in range(EV): G=G*.4+(A_@G)*.6
    for _ in range(3): km=km*.5+(A_@km)*.5
    G=G*(1-km)+G0*km; H=G[wl]; a=W_.shape[1]; W_=H[:,:a].copy(); mp=H[:,a:a+mp.shape[1]]; mn=H[:,a+mp.shape[1]:]
    if 'knit' in p['name']:   # the collar goes a part of the way with the neck
        rl=np.interp(az_(V_)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]]); s_=np.clip((V_[:,1]-rl+.065)/.065,0,1)*np.clip((.15-np.hypot(V_[:,0],V_[:,2]-rc[1]))/.05,0,1)
        s_=(s_*s_*(3-2*s_)*.55)[:,None]; W_=W_*(1-s_); s2=np.clip((V_[:,1]-rl+.065)/.055,0,1)*np.clip((.165-np.hypot(V_[:,0],V_[:,2]-rc[1]))/.085,0,1); s2=s2*s2*(3-2*s2)*SQ   # the neckband lies on the root of the neck: a raised arm does not push it into the neck
        for k_,n__ in enumerate(names):
            if n__.startswith(('clavicle','upperarm','lowerarm','arm')) or 'shoulder' in n__: q_=W_[:,k_]*s2; W_[:,k_]-=q_; W_[:,names.index('spine_03')]+=q_
        for k_,n__ in enumerate(K):
            if n__.startswith('shoulder'): mp[:,k_*3:k_*3+3]*=(1-s2)[:,None]; mn[:,k_*3:k_*3+3]*=(1-s2)[:,None]
        W_[:,names.index('neck_01')]+=s_[:,0]
    if not foot:   # the lining goes exactly where the cloth before it goes, or it comes through
        n0_=nr(p['N'].astype(float)+1e-12); in_=np.einsum('ni,ni->n',n0_,np.einsum('nk,nki->ni',w,sN[i]))<-.2; ot=np.where(~in_)[0]; dl,jl=cKDTree(V_[ot]).query(V_); go=in_&(dl<.007); W_[go]=W_[ot[jl[go]]]; mp[go]=mp[ot[jl[go]]]; print('lining points that follow the cloth',go.sum(),'of',in_.sum())
    if foot:
        fo_,ba_=names.index('foot_'+foot),names.index('ball_'+foot); zb=B[ba_,2,3]; t_=np.clip((V_[:,2]-(zb-.035))/.070,0,1); t_=t_*t_*(3-2*t_); fb=W_[:,fo_]+W_[:,ba_]; W_[:,fo_]=fb*(1-t_); W_[:,ba_]=fb*t_
    W_=np.maximum(W_-np.sort(W_,1)[:,[-5]],0); i4=np.argsort(-W_,1)[:,:4]; w4=np.take_along_axis(W_,i4,1); w4/=w4.sum(1,keepdims=True); mp=mp.reshape(len(V_),-1,3); mn=mn.reshape(len(V_),-1,3)*np.where(al.mean(1)<0,-1,1)[:,None,None]*.85
    jo=np.array(['_'.join(k.split('_')[:2]) if not k.startswith('waist') else 'waist' for k in K]); N_=p['N'].astype(float).copy(); has=lambda k:np.abs(mp[:,k]).max()>.0008; use=[k for k in range(len(K)) if has(k) or (np.abs(MP[:,k*3:k*3+3]).max()==0 and any(has(q) for q in range(len(K)) if jo[q]==jo[k]))]
    for j_ in np.unique(jo):
        if j_.split('_')[0] in('shoulder','elbow','knee'): q=np.where(jo==j_)[0]; b_=np.abs(mn[:,q]).max((1,2))>.95; tg=N_[:,None]+mn[:,q]; s_=((tg.max(1)+tg.min(1))/2-N_)*b_[:,None]; N_+=s_; mn[:,q]-=s_[:,None]
    mn=np.clip(mn,-1,1); p.update(N=N_,J=i4,W=w4,morph=[mp[:,k] for k in use],mnorm=[mn[:,k] for k in use],mnames=[K[k] for k in use]); print(p['name'],len(V_),'shapes',len(use),'off the body mm',(np.percentile(d0,[50,95,100])*1000).round(1))
for p in parts:
    q=p['name']; EV=30
    if 'knit' in q or 'trousers' in q: ontobody(p)
    if 'boot' in q: ontobody(p,.02,q[-1])
# of the skin inside the collar only two fingers' breadth stays: lower down nobody looks in, and skin that is not there can not come through the wool
hd_=parts[0]; V_=hd_['V'].astype(float).copy(); lc_=np.interp(az_(V_)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]]); n_=len(hd_['F']); de=lc_-V_[:,1]
wi_=np.hypot(V_[:,0],V_[:,2]-rc[1]); hd_['F']=hd_['F'][(de[hd_['F']].min(1)<.100)&~((de[hd_['F']].min(1)>.030)&(np.abs(V_[hd_['F']][...,0]).min(1)>.056))]; print('neck skin faces left away',n_-len(hd_['F']))
# it sinks away under the wool, deeper further down, and hangs on the back and the neck only: a raised arm lifts the jumper, never this skin
_,j_=np.unique(V_.round(5),axis=0,return_inverse=True); j_=j_.ravel(); Ns=np.zeros((j_.max()+1,3)); np.add.at(Ns,j_,hd_['N'].astype(float)); Ns=nr(Ns+1e-12)[j_]   # one direction for all copies of a point, or the skin tears
t_=np.clip((de-.012)/.022,0,1); t_=t_*t_*(3-2*t_); t2=np.clip((de-.035)/.055,0,1); ra=V_-np.array([0,0,rc[1]]); ra[:,1]=0; Dr=nr(nr(ra+1e-9)*np.clip(np.linalg.norm(ra,axis=1)/.05,0,1)[:,None]+np.array([0,.6,0])); V_-=Dr*((t_+np.clip((np.abs(V_[:,0])-.040)/.02,0,1)*np.clip((de+.002)/.012,0,1)*1.8)*.009+t2*.022)[:,None]*(de<.2)[:,None]; hd_['V']=V_.astype('f4')
# its lower edge is one even line, not the teeth of the triangles it was cut along
ej=np.sort(np.concatenate([j_[hd_['F']][:,[0,1]],j_[hd_['F']][:,[1,2]],j_[hd_['F']][:,[2,0]]]),1); eu,ec=np.unique(ej,axis=0,return_counts=True); eb=eu[ec==1]; Pj=np.zeros((j_.max()+1,3)); Pj[j_]=V_; dj=np.zeros(len(Pj)); dj[j_]=de; eb=eb[(dj[eb]>.005).all(1)&(dj[eb]<.2).all(1)]; print('neck skin edge: points made even',len(np.unique(eb)))
for _k in range(40):
    Sm=np.zeros_like(Pj); Cn=np.zeros(len(Pj))
    for a_,b_ in ((0,1),(1,0)): np.add.at(Sm,eb[:,a_],Pj[eb[:,b_]]); np.add.at(Cn,eb[:,a_],1)
    on_=Cn==2; Pj[on_]=.5*Pj[on_]+.5*Sm[on_]/2
V_=Pj[j_]; hd_['V']=V_.astype('f4')
W_=np.zeros((len(V_),len(names))); np.put_along_axis(W_,hd_['J'].astype(int),hd_['W'].astype(float),1)
# under the wool it moves just as the wool over it
k_=[q for q in parts if 'knit' in q['name']][0]; Wk=np.zeros((len(k_['V']),len(names))); np.put_along_axis(Wk,k_['J'].astype(int),k_['W'].astype(float),1); jk=cKDTree(k_['V']).query(V_)[1]; tk=np.clip((de+.016)/.018,0,1); tk=(tk*tk*(3-2*tk)*(de<.2))[:,None]; W_=W_*(1-tk)+Wk[jk]*tk
for nm_,mo_,no_ in zip(k_['mnames'],k_['morph'],k_['mnorm']):
    if nm_.startswith('shoulder'): hd_['mnames'].append(nm_); dg=int(nm_.split('_')[-1]) if nm_.split('_')[-1].isdigit() else 0; sd_=1 if nm_.startswith('shoulder_l') else -1; hd_['morph'].append((mo_[jk]*tk-Dr*(.036*np.clip((dg-80)/40,0,1)*np.clip((de+.034)/.024,0,1)*(de<.2)*np.clip((V_[:,0]*sd_-.018)/.018,0,1))[:,None]).astype('f4')); hd_['mnorm'].append(np.zeros_like(hd_['V'])) if 'mnorm' in hd_ else None
i4=np.argsort(-W_,1)[:,:4]; w4=np.take_along_axis(W_,i4,1); hd_['J']=i4; hd_['W']=(w4/w4.sum(1,keepdims=True)).astype(hd_['W'].dtype)
# the arm inside the sleeve ends four fingers' breadth behind the wrist, and is a little thinner from the cuff on: nothing of it can come through the wool
h_=[q for q in parts if q['name']=='woman_hands'][0]; V_=h_['V'].astype(float).copy(); far=np.zeros(len(V_))
for a_,o_ in (('l',1),('r',-1)):
    H_,E_=B[ix['hand_'+a_],:3,3],B[ix['lowerarm_'+a_],:3,3]; d_=nr((E_-H_)[None])[0]; m_=V_[:,0]*o_>0; t_=(V_-H_)@d_; q=(V_-H_)-t_[:,None]*d_; c_=np.clip((t_-.007)/.010,0,1); V_=np.where(m_[:,None],V_-nr(q+1e-9)*(np.minimum(.008,np.linalg.norm(q,axis=1)*.4)*c_)[:,None],V_); far=np.where(m_,t_,far)
k_=[q for q in parts if 'knit' in q['name']][0]; Wk=np.zeros((len(k_['V']),len(names))); np.put_along_axis(Wk,k_['J'].astype(int),k_['W'].astype(float),1); Wh=np.zeros((len(V_),len(names))); np.put_along_axis(Wh,h_['J'].astype(int),h_['W'].astype(float),1)
c_=np.clip((far-.004)/.010,0,1)[:,None]; Wh=Wh*(1-c_)+Wk[cKDTree(k_['V']).query(V_)[1]]*c_; i4=np.argsort(-Wh,1)[:,:4]; w4=np.take_along_axis(Wh,i4,1); h_['J']=i4; h_['W']=(w4/w4.sum(1,keepdims=True)).astype(h_['W'].dtype)   # it turns with the sleeve round it
h_['V']=V_.astype('f4'); n_=len(h_['F']); h_['F']=h_['F'][far[h_['F']].max(1)<.050]; print('arm faces left away',n_-len(h_['F']))
# small holes left in the cloth by the sculpting are closed (the rims at neck, cuffs and hems are far longer and stay open)
for p in parts:
    if not('knit' in p['name'] or 'trousers' in p['name']): continue
    u,wl=np.unique(p['V'].astype(float).round(5),axis=0,return_inverse=True); wl=wl.ravel(); F_=p['F']; e=np.r_[F_[:,[0,1]],F_[:,[1,2]],F_[:,[2,0]]]; w_=wl[e]; n_=len(u); key=np.sort(w_,1)@np.array([n_,1]); uk,ct=np.unique(key,return_counts=True); bd=e[np.isin(key,uk[ct==1])&(w_[:,0]!=w_[:,1])]
    nx={}; [nx.setdefault(wl[a],[]).append((wl[b_],a,b_)) for a,b_ in bd]; seen=set(); add=[]; sizes=[]
    for st in list(nx):
        if st in seen: continue
        loop=[]; c=st
        while c in nx and c not in seen and len(loop)<400: seen.add(c); q=nx[c][0]; loop.append(q[1]); c=q[0]
        if c==st and 3<=len(loop): 
            per=np.linalg.norm(np.diff(p['V'][loop+[loop[0]]].astype(float),axis=0),axis=1).sum(); sizes.append(round(per*1000))
            if per<.075: add+=[[loop[0],loop[i+1],loop[i]] for i in range(1,len(loop)-1)]
    if add: p['F']=np.r_[F_,np.array(add)]
    print(p['name'],'rims mm',sorted(sizes),'closed with',len(add),'faces')

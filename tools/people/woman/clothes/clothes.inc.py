# clothes.inc.py : (inside bind) jumper, trousers and boots take helper bones and bend shapes from the body under them
sys.path.insert(0,'/tmp/mhr'); z=np.load('/tmp/mhr/suit2.npz'); sh=np.load('/tmp/mhr/shapes.npz'); sn=np.load('/tmp/mhr/shapes_n.npz'); K=list(sh.keys()); sV=z['V'].astype(float); small=lambda V:(lambda k,o:(o+(V-o)*k,k))(1-.073*(lambda t:t*t*(3-2*t))(np.clip((V[:,1]-1.43)/.10,0,1))[:,None],np.array([0,1.435,.035])); sV=small(sV)[0]; sQ=z['Q']; sT=np.r_[sQ[:,[0,1,2]],sQ[:,[0,2,3]]]
print('joints agree mm',(np.abs(z['B'][:,:3,3]-B[:,:3,3]).max()*1000).round(2)); he=np.load('/tmp/mhr/help.npz',allow_pickle=True); HN=[str(x) for x in he['names']]; o0=len(names)
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]; BB=np.concatenate([BB,M[None]]); names=names+[h]; parent=parent+[names.index(str(he['par'][k]))]
def to79(W): o=np.zeros((len(W),len(names))); o[:,:74]=W[:,:74]; o[:,o0:]=W[:,74:]; return o
sW=to79(he['W']); sN=np.zeros_like(sV); f=np.cross(sV[sT[:,1]]-sV[sT[:,0]],sV[sT[:,2]]-sV[sT[:,0]]); [np.add.at(sN,sT[:,c],f) for c in range(3)]; sN=nr(sN+1e-12)
MP=np.stack([sh[k] for k in K],1).reshape(len(sV),-1); MN=np.stack([sn[k] for k in K],1).reshape(len(sV),-1); X=np.c_[sV,sN,sW,MP,MN].astype('f4'); nw=len(names)
from scipy.sparse import coo_matrix as _co
import os
mirV=cKDTree(sV).query(sV*[-1,1,1])[1]
def crest(V_,N1,w,i,mp,W_):   # a lifted arm presses the cloth on top of the shoulder together: there it lies on the body as one even sheet, its own small folds would run through each other
    mp=mp.reshape(len(V_),-1,3).astype(float); sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); vb=lambda A:np.einsum('nk,nk...->n...',w,A[i])
    c0=vb(sV); h=np.clip(np.einsum('ni,ni->n',V_-c0,N1),-.002,.020)
    for k,n in enumerate(K):
        f=f"/tmp/mhr/posed/{n.replace('_r_','_l_')}.npz"
        if not n.startswith('shoulder') or not os.path.exists(f): continue
        g=int(n.split('_')[-1]); q=np.load(f); y,M=q['y'].astype(float),q['M'].astype(float); sg=1.
        if '_r_' in n: S=np.array([-1,1,1.]); y=y[mirV]*S; M=M[mirV]*S[:,None]*S[None]; sg=-1.
        d_=MP[:,k*3:k*3+3]; f_=np.cross(y[sT[:,1]]-y[sT[:,0]],y[sT[:,2]]-y[sT[:,0]]); yn=np.zeros_like(y); [np.add.at(yn,sT[:,c],f_) for c in range(3)]; yn=nr(yn+1e-12)
        Mc=vb(M); Yc=vb(y)+np.einsum('nij,nj->ni',Mc,V_+mp[:,k])-vb(np.einsum('nij,nj->ni',M,sV+d_)); a_=B[ix['upperarm_'+('l' if sg>0 else 'r')],:3,3]; r=np.linalg.norm((V_-(a_+[-sg*.042,.055,0]))*[1,1,.8],axis=1); m=(1-sm(r,.075,.125))*sm(g,85,125)*sm(np.interp(az_(V_)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]])-V_[:,1]+np.clip(np.hypot(V_[:,0],V_[:,2]-rc[1])-.085,0,1)*2,.022,.045)
        if m.max()<=0: continue
        Yt=vb(y)+nr(vb(yn))*(h*.8+.002)[:,None]; mp[:,k]+=np.einsum('nij,nj->ni',np.linalg.inv(Mc),(Yt-Yc)*m[:,None])
    return mp.reshape(len(V_),-1)
def ontobody(p,wide=.012,foot=None):
    V_=p['V'].astype(float); N1=nr(p['N'].astype(float)+1e-12); inner=np.zeros(len(V_),bool); kd=cKDTree(sV); D_,i=kd.query(V_,k=60)
    al=np.einsum('ni,nki->nk',N1,sN[i]); al=np.where((al.max(1)<.1)[:,None],-al,al)   # an inside face looks the other way
    d0=D_[:,:1]; w=np.exp(-((D_-d0)/(wide+.6*d0))**2)*np.clip(al+.25,.0005,1)**2; w/=w.sum(1,keepdims=True)
    W_=(sW[i]*w[...,None]).sum(1); mp=np.einsum('nk,nkm->nm',w,MP[i]); mn=np.einsum('nk,nkm->nm',w,MN[i])
    # cloth is one sheet: what it takes from the body is evened along itself
    u,wl=np.unique(V_.round(4),axis=0,return_inverse=True); wl=wl.ravel(); F_=p['F']; e_=np.r_[wl[F_[:,[0,1]]],wl[F_[:,[1,2]]],wl[F_[:,[2,0]]]]; n_=len(u); cn=np.bincount(wl,minlength=n_)[:,None]
    A_=_co((np.ones(len(e_)*2),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(n_,n_)).tocsr(); A_=(A_>0).astype('f4'); import scipy.sparse as sp_; A_=sp_.diags(1/np.maximum(np.asarray(A_.sum(1)).ravel(),1))@A_
    G=np.zeros((n_,W_.shape[1]+mp.shape[1]+mn.shape[1]),'f4'); H=np.c_[W_,mp,mn].astype('f4'); np.add.at(G,wl,H) if n_<0 else None; S_=_co((np.ones(len(wl)),(wl,np.arange(len(wl)))),shape=(n_,len(wl))).tocsr(); G=(S_@H)/cn
    for _ in range(EV): G=G*.4+(A_@G)*.6
    H=G[wl]; a=W_.shape[1]; W_=H[:,:a].copy(); mp=H[:,a:a+mp.shape[1]]; mn=H[:,a+mp.shape[1]:]
    if foot:
        fo_,ba_=names.index('foot_'+foot),names.index('ball_'+foot); zb=B[ba_,2,3]; t_=np.clip((V_[:,2]-(zb-.035))/.070,0,1); t_=t_*t_*(3-2*t_); fb=W_[:,fo_]+W_[:,ba_]; W_[:,fo_]=fb*(1-t_); W_[:,ba_]=fb*t_
    if 'knit' in p['name']: mp=crest(V_,N1,w,i,mp,W_)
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
hd_=parts[0]; V_=hd_['V']; lc_=np.interp(az_(V_)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]]); n_=len(hd_['F']); hd_['F']=hd_['F'][(V_[:,1]-lc_)[hd_['F']].max(1)>-.065]; print('neck skin faces left away',n_-len(hd_['F']))

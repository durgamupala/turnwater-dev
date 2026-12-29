# gym.inc.py : a gym top and sweatpants that have settled on her body in every bend (gym/g1.py, g2.py), with knit, seams, waistband and cuffs
sys.path.insert(0,'/tmp/mhr'); z=np.load('/tmp/mhr_adam/suit2.npz'); sh=np.load('/tmp/mhr_adam/shapes.npz'); sn=np.load('/tmp/mhr_adam/shapes_n.npz'); K=list(sh.keys()); sV=z['V'].astype(float); small=lambda V:(lambda k,o:(o+(V-o)*k,k))(1-.073*(lambda t:t*t*(3-2*t))(np.clip((V[:,1]-1.43)/.10,0,1))[:,None],np.array([0,1.435,.035])); sV=small(sV)[0]; sQ=z['Q']; sT=np.r_[sQ[:,[0,1,2]],sQ[:,[0,2,3]]]
print('joints agree mm',(np.abs(z['B'][:,:3,3]-B[:,:3,3]).max()*1000).round(2)); he=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True); HN=[str(x) for x in he['names']]; o0=len(names)
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]; BB=np.concatenate([BB,M[None]]); names=names+[h]; parent=parent+[names.index(str(he['par'][k]))]
def to79(W): o=np.zeros((len(W),len(names))); o[:,:74]=W[:,:74]; o[:,o0:]=W[:,74:]; return o
sW=to79(he['W']); sN=np.zeros_like(sV); f=np.cross(sV[sT[:,1]]-sV[sT[:,0]],sV[sT[:,2]]-sV[sT[:,0]]); [np.add.at(sN,sT[:,c],f) for c in range(3)]; sN=nr(sN+1e-12)
MP=np.stack([sh[k] for k in K],1).reshape(len(sV),-1); MN=np.stack([sn[k] for k in K],1).reshape(len(sV),-1); X=np.c_[sV,sN,sW,MP,MN].astype('f4'); nw=len(names)
bV,bQ,bT,bW,bN,bMP,bMN=sV,sQ,sT,sW,sN,MP,MN
import os; PLAIN=bool(os.environ.get('PLAIN'))   # her ordinary clothes: wool jumper, straight wool trousers, boots
def ss_(x,a,b): t=np.clip((x-a)/(b-a),0,1); return t*t*(3-2*t)
def net(gn):   # a settled garment; folds finer than cloth can hold are drawn out, and ribbed cuffs keep their round shape
    import scipy.sparse as sp; z=np.load(f'gym/{gn}.npz'); V=z['V'].astype(float); q=z['q']; nmz=[str(x) for x in z['names']]; T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; n=len(V)
    e=np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]; A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=(A>0).astype(float); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    if 'pants' in gn: c=np.maximum((1-ss_(V[:,1],.150,.185))*(.5 if PLAIN else 1),.9*ss_(V[:,1],.80,.86)); c=np.maximum(c,.8*(1-ss_(np.abs(V[:,1]-.485),.04,.11))); c=np.maximum(c,.9*(1-ss_(np.abs(V[:,0]),.030,.075))*ss_(V[:,1],.70,.74))
    else: el,wr=B[ix['lowerarm_l'],:3,3],B[ix['hand_l'],:3,3]; Q=np.c_[np.abs(V[:,0]),V[:,1:]]; c=ss_(((Q-el)@(wr-el))/((wr-el)@(wr-el)),.72,.84)*(np.abs(V[:,0])>.24); c=np.maximum(c,1-ss_(V[:,1],.935,.965)); pit=np.linalg.norm(Q-[.165,1.275,-.01],axis=1); c=np.maximum(c,.35*(1-ss_(pit,.04,.09))); tp=np.linalg.norm((Q-[.150,1.395,-.01])*[.7,1,.8],axis=1); c=np.maximum(c,.6*(1-ss_(tp,.03,.08)))
    NZ=z['N'].astype(float)
    if gn=='top':   # the sag a sleeve takes in the standing pose would stay on the same side of a bent arm and make its elbow square: most of it is taken in
        ds,js=cKDTree(bV).query(V); keep=np.minimum(ds,.005+(ds-.005)*.35); mv=(bV[js]-V)*((1-keep/np.maximum(ds,1e-6))*ss_(np.abs(V[:,0]),.23,.29)*(1-c))[:,None]
        for _ in range(12): mv=.5*mv+.5*(A@mv)
        V=V+mv; print('sag taken in mm',(np.percentile(np.linalg.norm(mv,axis=1),[95,100])*1000).round(1),'closest to the arm',(cKDTree(bV).query(V)[0].min()*1000).round(1))
    # what the body itself does under the cloth stays whole; only what the cloth adds to it is evened, or a raised arm makes a bat's wing
    Wn=to79(z['W']); d_,i_=cKDTree(bV).query(V,k=16); g_=np.exp(-((d_-d_[:,:1])/(.010-.006*(np.abs(V[:,0])>.2))[:,None])**2)*np.exp(-((bW[i_]-Wn[:,None])**2).sum(2)/.08); g_/=g_.sum(1,keepdims=True)+1e-30; Wb=(bW[i_]*g_[...,None]).sum(1); Ws=Wn; 
    if gn=='top': arm_=ss_(np.abs(V[:,0]),.18,.24)[:,None]; print('sleeve weights off the arm by',np.abs(Wb-Wn).sum(1)[arm_[:,0]>.9].max().round(2)); Ws=Wn*(1-arm_)+Wb*arm_
    if 'pants' in gn:   # between the legs one row of threads would have to do all the stretching and stand out as a strap: the change from leg to leg is shared by a hand's breadth of cloth
        M_=(ss_(V[:,1],.62,.71)*(1-ss_(V[:,1],.82,.88))*(1-ss_(np.abs(V[:,0]),.075,.115)))[:,None]; Ws=Ws.copy()
        for _ in range(260): Ws+=.6*M_*(A@Ws-Ws)
        m2=(ss_(V[:,1],.64,.70)*(1-ss_(V[:,1],.78,.84))*(1-ss_(np.abs(V[:,0]),.035,.075)))[:,None]; NZ=NZ.copy(); c=np.maximum(c,m2[:,0])
        for _ in range(220): V=V+.5*m2*(A@V-V); NZ+=.5*m2*(A@NZ-NZ)   # and the small pocket the net has there is drawn out
        NZ=nr(NZ)
    Db=np.stack([(sh[k][i_]*g_[...,None]).sum(1) for k in nmz],1).reshape(n,-1).astype(float)
    D=z['D'].transpose(1,0,2).reshape(n,-1).astype(float)-Db; E=D.copy(); print(gn,'cloth adds mm',(np.percentile(np.linalg.norm(D.reshape(n,-1,3),axis=2),[50,95,99.9])*1000).round(1),'body',(np.percentile(np.linalg.norm(Db.reshape(n,-1,3),axis=2),[50,95,99.9])*1000).round(1))
    for i in range(70):
        E=.5*E+.5*(A@E)
        if i==SMO-1: S1=E.copy()
    D=S1*(1-c[:,None])+E*c[:,None]
    # each leg and each arm draws its own half: in the middle they share, or with both apart the cloth is moved twice and turns inside out
    hf=ss_(V[:,0],-.035,.035); own=np.array([(hf if '_l_' in k else 1-hf) if k.split('_')[0] in('hip','shoulder') else np.ones(n) for k in nmz]).T; own=np.repeat(own,3,1); D*=own
    G=z['DN'].transpose(1,0,2).reshape(n,-1).astype(float); H=G.copy()
    for i in range(25):
        H=.5*H+.5*(A@H)
        if i==3: H1=H.copy()
    G=(H1*(1-c[:,None])+H*c[:,None])*own; N0=NZ; DN=[nr(N0+d)-N0 for d in G.reshape(n,-1,3).transpose(1,0,2)]
    if 'pants' in gn: D*=1-.45*ss_(V[:,1],.82,.90)[:,None]
    if gn=='top': D*=1-.5*(ss_(((Q-el)@(wr-el))/((wr-el)@(wr-el)),.15,.75)*(np.abs(V[:,0])>.24))[:,None]   # a fitted sleeve does not hang over its cuff
    if gn=='top':   # a fitted top lies on her: under a raised arm it does not hang as a web from the elbow to the waist
        lim=.022-.017*(1-ss_(np.linalg.norm((Q-[.165,1.265,.0])*[1,.8,.8],axis=1),.08,.19)); lim=np.minimum(lim,np.where(np.abs(V[:,0])>.20,.013-.005*np.exp(-(np.linalg.norm(Q-el,axis=1)/.07)**2),1)); R_=D.reshape(n,-1,3); D=(R_*(lim[:,None]/np.sqrt(lim[:,None]**2+(R_**2).sum(2)))[...,None]).reshape(n,-1)
    D=(D+Db).reshape(n,-1,3).transpose(1,0,2)
    D={k:D[i] for i,k in enumerate(nmz)}; DN={k:DN[i] for i,k in enumerate(nmz)}; o=np.zeros((n,3)); return small(V)[0],q,T,Ws,NZ,np.stack([D.get(k,o) for k in K],1).reshape(n,-1).astype('f4'),np.stack([DN.get(k,o) for k in K],1).reshape(n,-1).astype('f4')
SMO=9
sV,sQ,sT,sW,sN,MP,MN=net('top'); X=np.c_[sV,sN,sW,MP,MN].astype('f4')
def cut(X,F,s):   # -> two halves along s=0, with a clean edge; points on the edge are shared
    X=[X]; n=len(X[0]); s=np.where(np.abs(s)<1e-7,1e-7,s); pos=s>0; F=np.asarray(F); k=pos[F].sum(1); whole=F[(k==0)|(k==3)]; mix=F[(k==1)|(k==2)]; new={}; add=[]; out=[]
    def e(a,b):
        q=(min(a,b),max(a,b))
        if q not in new: t=s[q[0]]/(s[q[0]]-s[q[1]]); new[q]=n+len(add); add.append(X[0][q[0]]*(1-t)+X[0][q[1]]*t)
        return new[q]
    side=[]
    for t in mix:
        for r in range(3):
            a,b,c=t[r],t[(r+1)%3],t[(r+2)%3]
            if pos[b]==pos[c]: break
        p,q=e(a,b),e(a,c); out+=[[a,p,q],[p,b,c],[p,c,q]]; side+=[pos[a],pos[b],pos[b]]
    X2=np.r_[X[0],np.array(add,'f4').reshape(-1,X[0].shape[1])]; F2=np.r_[whole,np.array(out,int).reshape(-1,3)]; sd=np.r_[pos[whole[:,0]],np.array(side,bool)]; return X2,F2[sd],F2[~sd],np.r_[s,np.zeros(len(add))]
# the collar goes round the neck of her own head piece, 3 mm off it: the neck's girth by direction, from its clean upper part only
hp_=parts[0]; hu_=np.unique(hp_['F']); hv_=hp_['V'][hu_]; full=X[:,:3].astype(float); rad=lambda P:np.hypot(P[:,0],P[:,2]-rc[1]); lev=np.array([1.447,1.455,1.463,1.472]); NB=40; Gt=np.zeros((len(lev),NB))
for a,y_ in enumerate(lev):
    k=(np.abs(hv_[:,1]-y_)<.006)&(rad(hv_)<.10); b=((az_(hv_[k])/(2*np.pi)+.5)*NB).astype(int)%NB; g_=np.array([np.percentile(rad(hv_[k])[b==c],85) if (b==c).any() else np.nan for c in range(NB)]); ok_=~np.isnan(g_); g_=np.interp(np.arange(NB),np.arange(NB)[ok_],g_[ok_],period=NB); Gt[a]=np.convolve(np.r_[g_[-2:],g_,g_[:2]],[.1,.2,.4,.2,.1],'valid')
from scipy.ndimage import map_coordinates as mpc
kn=np.where((full[:,1]>1.40)&(full[:,1]<1.50)&(rad(full)<.12))[0]; P_=full[kn]; r_=rad(P_); want=mpc(Gt,[np.clip((P_[:,1]-1.447)/.0083,0,3),((az_(P_)/(2*np.pi)+.5)*NB-.5)%NB],order=1,mode='grid-wrap' if False else 'nearest')+.0035
fd_=np.clip((P_[:,1]-1.405)/.040,0,1); fd_=fd_*fd_*(3-2*fd_); up_r=np.where(P_[:,1]>1.442,want,np.maximum(r_,0)); add_=np.clip(want-r_,-.004*(P_[:,1]>1.447),.03)*fd_; d_=np.c_[P_[:,0],np.zeros(len(P_)),P_[:,2]-rc[1]]/r_[:,None]; full[kn]+=d_*add_[:,None]
# the cloth of the collar is even: small folds of the hidden neck piece are drawn out, and it still clears the neck
import scipy.sparse as sp_; e_=np.r_[sT[:,[0,1]],sT[:,[1,2]],sT[:,[2,0]]]; Ac=sp_.coo_matrix((np.ones(len(e_)*2),(np.r_[e_[:,0],e_[:,1]],np.r_[e_[:,1],e_[:,0]])),shape=(len(full),)*2).tocsr(); Ac=(Ac>0).astype(float); Ac=sp_.diags(1/np.maximum(np.asarray(Ac.sum(1)).ravel(),1))@Ac
mc=np.zeros(len(full)); y_=sV[kn][:,1]; mc[kn]=np.clip((y_-1.405)/.02,0,1)*np.clip((.125-rad(sV[kn]))/.02,0,1); ic=np.where(mc>0)[0]
for _ in range(40):
    full[ic]+=(Ac[ic]@full-full[ic])*(mc[ic]*.5)[:,None]; P_=full[ic]; r_=rad(P_); wa=mpc(Gt,[np.clip((P_[:,1]-1.447)/.0083,0,3),((az_(P_)/(2*np.pi)+.5)*NB-.5)%NB],order=1,mode='nearest')+.0035; up_=np.maximum(wa-r_,0)*np.clip((P_[:,1]-1.430)/.012,0,1)*mc[ic]; full[ic]+=np.c_[P_[:,0],np.zeros(len(P_)),P_[:,2]-rc[1]]/r_[:,None]*up_[:,None]
f=np.cross(full[sT[:,1]]-full[sT[:,0]],full[sT[:,2]]-full[sT[:,0]]); N2=np.zeros_like(full); [np.add.at(N2,sT[:,c],f) for c in range(3)]; X[:,:3]=full; X[:,3:6]=nr(N2+1e-12); print('collar moved mm',np.abs(add_).max()*1000)
# where the cloth ends: collar just over the rim the neck patch was tucked under, sleeves where the wool's ended, the waist line, the leggings inside the shoes
col_=np.interp(az_(sV)/(2*np.pi)+.5,(np.arange(-1,nb+1)+.5)/nb,np.r_[rim[-1],rim,rim[0]])
cf_=np.array([-.013,1.462]); print('collar',cf_); s1=np.polyval(cf_,np.cos(az_(full)))+.006-full[:,1]; s1=np.where(np.abs(sV[:,0])>.13,1,s1)
s2=np.ones(len(sV))
nk_=np.clip((full[:,1]-(np.polyval(cf_,np.cos(az_(full)))-.050))/.050,0,1)*(np.hypot(full[:,0],full[:,2]-rc[1])<.12); nk_=(nk_*nk_*(3-2*nk_)*.5)[:,None]; X[:,6:6+nw]*=1-nk_; X[:,6+names.index('neck_01')]+=nk_[:,0]   # the collar goes half way with the neck
for a_ in 'lr':
    el_,wr0=np.array(B[ix['lowerarm_'+a_],:3,3]),np.array(B[ix['hand_'+a_],:3,3]); ax_=nr((wr0-el_)[None])[0]; k=(sV[:,0]*np.sign(wr0[0])>.25)&(sV[:,1]>.8); s2[k]=-((sV[k]-wr0)@ax_)+.005
X,F,_,_=cut(X,sT,np.minimum(s1,s2)); X,F,_,_=cut(X,F,X[:,1]-.934)
Xt,Tt,Vt_=X,F,sV; tw_=(sV,sW,MP,MN); sV,sQ,sT,sW,sN,MP,MN=net('plain_pants' if PLAIN else 'pants')
# the waistband lies under the top and goes with it in every bend, so neither comes through the other
d_,i_=cKDTree(tw_[0]).query(sV,k=4); g_=1/(d_+1e-4); g_/=g_.sum(1,keepdims=True); f_=ss_(sV[:,1],.80,.918)[:,None]; tk=lambda a,b:a*(1-f_)+(b[i_]*g_[...,None]).sum(1)*f_
sW,MP,MN=tk(sW,tw_[1]),tk(MP,tw_[2]),tk(MN,tw_[3]); r_=((tw_[0][i_]*g_[...,None]).sum(1)-sV); r_=(r_*sN).sum(1); sV=sV+sN*((r_-.0055)*f_[:,0]*(r_<.0055))[:,None]
X=np.c_[sV,sN,sW,MP,MN].astype('f4'); X,F,_,_=cut(X,sT,np.minimum(X[:,1]-.092,.999-X[:,1])); Xp,Tp=X,F
hd_=parts[0]; lv_=np.polyval(cf_,np.cos(az_(hd_['V'])))-.012-hd_['V'][:,1]; hd_['F']=hd_['F'][lv_[hd_['F']].min(1)<-.002]   # the top lies on the skin itself: only a finger's breadth of neck goes on inside the collar
def tile(P): return np.zeros((len(P),2))
def part(Fp,name,rough,rgb,thick=0.,collar=0.):
    u,iv=np.unique(Fp,return_inverse=True); Y=X[u].astype(float); w=Y[:,6:6+nw]; w=np.maximum(w-np.sort(w,1)[:,[-5]],0); i4=np.argsort(-w,1)[:,:4]; w4=np.take_along_axis(w,i4,1); w4/=w4.sum(1,keepdims=True); mp=Y[:,6+nw:6+nw+MP.shape[1]].reshape(len(u),-1,3); mn=Y[:,6+nw+MP.shape[1]:].reshape(len(u),-1,3); use=[k for k in range(len(K)) if np.abs(mp[:,k]).max()>.0006 or np.abs(mn[:,k]).max()>.15 or np.abs(mp[:,k]).max()==0 and np.abs(np.stack([mp[:,q] for q in range(len(K)) if K[q].split('_')[:2]==K[k].split('_')[:2]])).max()>.0006]; N_=nr(Y[:,3:6])
    N0_=N_.copy(); jo=np.array([K[k].split('_')[0]+'_'+(K[k].split('_')[1] if K[k].split('_')[0]!='waist' else '') for k in range(len(K))]); big=0
    for j_ in [q_ for q_ in np.unique(jo) if q_.split('_')[0] in('shoulder','elbow','knee')]:   # a joint's shapes always add up to one: so what the base takes on, each of them gives back
        q=np.where(jo==j_)[0]; b_=np.abs(mn[:,q]).max((1,2))>.95; tg=N_[:,None]+mn[:,q]; N1=(tg.max(1)+tg.min(1))/2; shift=(N1-N_)*b_[:,None]; N_=N_+shift; mn[:,q]-=shift[:,None]; big+=b_.sum()
    print(name,'normals in a crease, base turned:',big,'still over 1:',(np.abs(mn).max((1,2))>1).sum()); mn=np.clip(mn,-1,1)   # the file holds a change of a normal only up to 1 on each axis
    return dict(name=name,V=Y[:,:3]+N0_*(thick*(1-np.clip((Y[:,1]-1.02)/.10,0,1)*.9)+collar*.2*np.clip((Y[:,1]-(np.polyval(cf_,np.cos(az_(Y)))-.022))/.022,0,1)*np.clip((.095-np.hypot(Y[:,0],Y[:,2]-rc[1]))/.02,0,1))[:,None],N=N_,uv=tile(Y),F=iv.reshape(-1,3),J=i4,W=w4,rough=rough,col=jpg(np.full((8,8,3),rgb[::-1],'u1'),16),morph=[mp[:,k] for k in use],mnorm=[mn[:,k] for k in use],mnames=[K[k] for k in use])
def img(f,q=92):   # dyed cloth is calmer in sunlight than in the drawing: a third of its colour is taken out
    a=cv2.imread(f'gym/{f}.png').astype('f4')
    if f in('top_col','toprib_col','jump_col','jumprib_col'): m=(a@np.array([.114,.587,.299],'f4'))[...,None]; a=m+(a-m)*.66
    return cv2.imencode('.jpg',a.clip(0,255).astype('u1'),[1,q])[1].tobytes()
TL=.115
def lay(p,uvc,name,tex,keep=None,rough=.9):   # threads by true length; where the cloth is sewn the pattern begins anew
    F=p['F']; uv=uvc(p['V'],F); k=np.ones(len(F),bool) if keep is None else keep; F=F[k]; uv=uv[k]; u,iv=np.unique(np.c_[F.ravel(),np.round(uv.reshape(-1,2)*4096).astype(int)],axis=0,return_inverse=True); i=u[:,0]
    return dict(p,name=name,V=p['V'][i],N=p['N'][i],uv=u[:,1:]/4096.,F=iv.reshape(-1,3),J=p['J'][i],W=p['W'][i],morph=[m[i] for m in p['morph']],mnorm=[m[i] for m in p['mnorm']],rough=rough,col=img(tex+'_col'),nrm=img(tex+'_nrm'))
def around(P,F,ax,cutdir):   # angle round an axis (ax: point per level), measured from opposite the seam; metres
    q=P-ax(P); a=np.arctan2(*[(q*np.array(d)).sum(1) for d in cutdir]); r=np.hypot(*[(q*np.array(d)).sum(1) for d in cutdir]); return a,r
def corner(a,r,v,F):
    A=a[F]; w=np.ptp(A,axis=1)>np.pi; A=np.where((A<0)&w[:,None],A+2*np.pi,A); return np.stack([A*r[F]/TL,v[F]/TL],-1)
def levels(P,k,n=60):   # middle and mean radius by height
    y=P[k][:,1]; e=np.linspace(y.min(),y.max(),n); c=np.array([(P[k][np.abs(y-t)<.012].min(0)+P[k][np.abs(y-t)<.012].max(0))/2 if (np.abs(y-t)<.012).any() else [np.nan]*3 for t in e]); ok=~np.isnan(c[:,0]); return e[ok],c[ok]
def spread(P,s,deg=58.):   # the cloth between the legs is folded together while she stands: its true threads show with the legs apart. So: legs apart, then seen from one leg
    W_=np.zeros((len(P),len(names))); [np.add.at(W_,(np.arange(len(P)),pp['J'][:,q].astype(int)),pp['W'][:,q].astype(float)) for q in range(4)]; Pm=P.copy()
    for q,nq in enumerate(pp['mnames']):
        if nq in('hip_l_side_35','hip_r_side_35'): Pm+=pp['morph'][q]
    def R(a): c,s_=np.cos(np.radians(a)),np.sin(np.radians(a)); return np.array([[c,-s_,0],[s_,c,0],[0,0,1.]])
    out=Pm.copy()
    for a_,t in(('l',1),('r',-1)):
        lb=[k for k,nq in enumerate(names) if nq.endswith('_'+a_) and nq.split('_')[0] in LEGB]; h=B[ix['thigh_'+a_],:3,3]; w=W_[:,lb].sum(1)[:,None]; out+=w*((Pm-h)@R(t*deg).T+h-Pm)
    h=B[ix['thigh_'+('l' if s>0 else 'r')],:3,3]; q=(out-h)@R(-s*deg).T+h; m=(1-ss_(P[:,1],.815,.90))*ss_(P[:,1],.45,.60); return P+(q-P)*m[:,None]
LEGB=('thigh','calf','foot','ball','knee','ankle','hip'); print('leg bones',[q for q in names if q.split('_')[0] in LEGB])
def pants_uv(P,F):
    o=np.zeros((len(F),3,2)); cx=P[F].mean(1)[:,0]
    for s in(1,-1):
        k=P[:,0]*s>-.003; e,c=levels(P,k); yy=P[:,1]; rr=np.hypot(P[:,0]-np.interp(yy,e,c[:,0]),P[:,2]-np.interp(yy,e,c[:,2])); rm=np.array([np.mean(rr[k&(np.abs(yy-t)<.012)]) for t in e]); S_=spread(P,s); y=S_[:,1]; ax=np.c_[np.interp(y,e,c[:,0])*(1-ss_(yy,.80,.95)),y,np.interp(y,e,c[:,2])]; q=S_-ax; a=np.arctan2(q[:,2],q[:,0]*s); f=cx*s>0; o[f]=corner(a,np.interp(y,e,rm),y,F[f])
    return o
def top_uv(P,F):
    o=np.zeros((len(F),3,2)); c=P[F].mean(1); y=P[:,1]; k=(np.abs(P[:,0])<.15); e,m=levels(P,k); q=P-np.c_[np.zeros(len(P)),y,np.interp(y,e,m[:,2])]; a=np.arctan2(q[:,2],q[:,0]); rr=np.hypot(q[:,0],q[:,2]); rm=np.array([rr[k&(np.abs(y-t)<.012)].mean() for t in e]); S_=B[ix['upperarm_l'],:3,3]; E1=B[ix['lowerarm_l'],:3,3]; H1=B[ix['hand_l'],:3,3]; d=nr((H1-S_)[None])[0]
    f=armhole(c)<=0; o[f]=corner(a,np.interp(y,e,rm),y,F[f])
    for s in(1,-1):
        Q_=P*[s,1,1]; t=(Q_-S_)@d; lx=np.array([0,np.linalg.norm(E1-S_),np.linalg.norm(H1-S_)]); pts=np.array([S_,E1,H1]); ax=np.stack([np.interp(t,(pts-S_)@d,pts[:,j]) for j in range(3)],1); q=Q_-ax; n1=nr(np.cross(d,[0,0,1.])[None])[0]; n2=np.cross(d,n1); up=n1 if n1[1]>0 else -n1; a2=np.arctan2(q@n2,q@up); g=(armhole(c)>0)&(c[:,0]*s>0); kk=(Q_[:,0]>.2); r2=np.interp(t,[0,.25,.5],[.056,.044,.032]); o[g]=corner(a2,r2,t,F[g])
    return o
def armhole(c): return np.abs(c[:,0])-(.158+.10*np.clip(1.36-c[:,1],0,.2))
def ribbon(p,path,name,tex_rgb,w=.0032,lift=.0007):   # a flat seam: a narrow band that rides on the cloth
    from scipy.spatial import cKDTree as KT
    P,N=p['V'],p['N']; t=KT(P); L=np.array(path); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; m=np.linspace(0,s[-1],int(s[-1]/.005)+2); L=np.stack([np.interp(m,s,L[:,j]) for j in range(3)],1); d,i=t.query(L,k=4); wt=1/(d+1e-4); wt/=wt.sum(1,keepdims=True); av=lambda a:(a[i]*wt.reshape(wt.shape+(1,)*(a.ndim-1))).sum(1)
    C=av(P); C=np.array([C[max(0,j-1):j+2].mean(0) for j in range(len(C))]); n_=nr(av(N)); tg=nr(np.gradient(C,axis=0)); sd=nr(np.cross(n_,tg)); V=np.stack([C-sd*w/2+n_*lift*.2,C-sd*w*.25+n_*lift,C+sd*w*.25+n_*lift,C+sd*w/2+n_*lift*.2],1).reshape(-1,3); W_=np.zeros((len(P),len(names))); np.put_along_axis(W_,p['J'].astype(int),p['W'].astype(float),1); Wq=av(W_); j4=np.argsort(-Wq,1)[:,:4]; w4=np.take_along_axis(Wq,j4,1); w4/=w4.sum(1,keepdims=True); r4=lambda a:np.repeat(a,4,0); F=[]
    for a in range(len(C)-1):
        for b in range(3): x=a*4+b; F+=[[x,x+1,x+4],[x+1,x+5,x+4]]
    F=np.array(F); fn=np.cross(V[F[0,1]]-V[F[0,0]],V[F[0,2]]-V[F[0,0]]); F=F if fn@n_[0]>0 else F[:,::-1]
    return dict(p,name=name,V=V,N=r4(n_),uv=np.c_[np.tile([0,.33,.66,1],len(C)),r4(m/.0125)],F=F,J=r4(j4),W=r4(w4),morph=[r4(av(q_)) for q_ in p['morph']],mnorm=[r4(av(q_)) for q_ in p['mnorm']],col=stitch(tex_rgb),nrm=img('sweat_nrm'),rough=.9,two=True)
def stitch(rgb):
    a=np.ones((64,32,3))*np.array(rgb[::-1],float); y,x=np.mgrid[0:64,0:32]
    for c0 in(9,22): a[(np.abs(x-c0-3*np.sin(y/64*4*np.pi*2))<1.6)]*=1.28
    a[:,:3]*=.55; a[:,-3:]*=.55; return cv2.imencode('.jpg',a.clip(0,255).astype('u1'),[1,92])[1].tobytes()
def hug(name): return cv2
ylim=lambda P:np.polyval(cf_,np.cos(az_(P)))-.018
def ribline(P):   # + on the ribbed cuffs and collar; the knit changes along one even line, not along the triangles
    el_=B[ix['lowerarm_l'],:3,3]; wr_l=B[ix['hand_l'],:3,3]; L_=np.linalg.norm(wr_l-el_); fa=((np.c_[np.abs(P[:,0]),P[:,1:]]-el_)@(wr_l-el_))/L_-.80*L_; return np.where(np.abs(P[:,0])>.24,fa,np.where(np.abs(P[:,0])<.12,P[:,1]-ylim(P),-.02))
X=Xt; X,Fr_,Fk_,_=cut(X,Tt,ribline(X[:,:3].astype(float))); pt=part(np.r_[Fr_,Fk_],'woman_knit_top',.88,(58,84,112)); ribt=np.arange(len(Fr_)+len(Fk_))<len(Fr_)
X=Xp; y_=X[:,1].astype(float); X,Fr_,Fk_,_=cut(X,Tp,np.maximum(-1. if PLAIN else .146-y_,y_-.958)); pp=part(np.r_[Fr_,Fk_],'woman_trousers_sweat',.92,(128,131,136)); ribp=np.arange(len(Fr_)+len(Fk_))<len(Fr_); print('faces kept',len(pt['F'])==len(ribt),len(pp['F'])==len(ribp))
SEAM,KSEAM=((40,41,44),(60,66,55)) if PLAIN else ((92,95,101),(60,75,92)); tx=dict(top='jump',toprib='jumprib',sweat='wool',sweatrib='wool') if PLAIN else dict(top='top',toprib='toprib',sweat='sweat',sweatrib='sweatrib')
SP=[lay(pt,top_uv,'woman_knit_top',tx['top'],~ribt),lay(pt,top_uv,'woman_knit_toprib',tx['toprib'],ribt),lay(pp,pants_uv,'woman_trousers_sweat',tx['sweat'],~ribp),lay(pp,pants_uv,'woman_trousers_rib',tx['sweatrib'],ribp)]
def snap(P,pts):
    from scipy.spatial import cKDTree as KT; return P[KT(P).query(np.array(pts))[1]]
def side(P,s,y,z0=0):   # outermost point at a height
    k=(np.abs(P[:,1]-y)<.006)&(P[:,0]*s>0); q=P[k]; return q[np.argmax(q[:,0]*s-np.abs(q[:,2]-z0)*.4)]
for s in(1,-1):
    e,c=levels(pp['V'],pp['V'][:,0]*s>-.003); SP.append(ribbon(pp,[side(pp['V'],s,y,np.interp(y,e,c[:,2])) for y in np.arange(.150,.957,.02)],f'woman_trousers_seam{s}',SEAM))
    # round the armhole
    P=pt['V']; q=P[(np.abs(armhole(P))<.004)&(P[:,0]*s>0)]; m=q.mean(0); an_=np.arctan2(q[:,1]-m[1],q[:,2]-m[2]); L=np.array([q[np.argmin(np.abs(np.angle(np.exp(1j*(an_-t)))))] for t in np.linspace(-np.pi,np.pi,41)]); SP.append(ribbon(pt,L,f'woman_knit_seam{s}',KSEAM))
for z_ in(1,-1):   # front and back seam down the middle
    P=pp['V']; k=(np.abs(P[:,0])<.006)&(P[:,2]*z_>(.0 if z_>0 else -.02)); q=P[k]; ys=np.arange(.86,.957,.012); SP.append(ribbon(pp,[q[np.argmin(np.abs(q[:,1]-y))] for y in ys],f'woman_trousers_mid{z_}',SEAM))
# hems have thickness: a narrow band turned in
P=pt['V']; q=P[P[:,1]<.9355]; an_=np.arctan2(q[:,0],q[:,2]); L=np.array([q[np.argmin(np.abs(np.angle(np.exp(1j*(an_-t)))))] for t in np.linspace(-np.pi,np.pi,73)])+[0,.013,0]; SP.append(ribbon(pt,L,'woman_knit_hem',KSEAM))
sV,sQ,sT,sW,sN,MP,MN=bV,bQ,bT,bW,bN,bMP,bMN
sx=np.load('/tmp/mhr_adam/shoe.npz'); kd=cKDTree(sV)
for a_,sg in(() if PLAIN else (('l',1),('r',-1))):
    v=sx['V']*[sg,1,1]; n=sx['N']*[sg,1,1]; F=sx['F'] if sg>0 else sx['F'][:,::-1]; k=np.where(sV[:,0]*sg>0)[0]; D_,i=cKDTree(sV[k]).query(v,k=12); i=k[i]; w=1/(D_+.004); w/=w.sum(1,keepdims=True); W_=(sW[i]*w[...,None]).sum(1); mp=(MP[i]*w[...,None]).sum(1)
    fo_,ba_=names.index('foot_'+a_),names.index('ball_'+a_); zb=B[ba_,2,3]; t_=np.clip((v[:,2]-(zb-.035))/.070,0,1); t_=t_*t_*(3-2*t_); fb=W_[:,fo_]+W_[:,ba_]; W_[:,fo_]=fb*(1-t_); W_[:,ba_]=fb*t_   # the shoe curves over the ball of the foot, sole and upper together
    Y=np.c_[v,n,W_,mp,mp*0].astype('f4'); ss__=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); X,Fu,Fs,_=cut(Y,F,v[:,1]-(.0245+.006*ss__(v[:,2],.15,.24))); shuv=lambda P,F:P[F][...,[2,1]]/TL; SP+=[lay(part(Fu,'woman_shoe_'+a_,.85,(90,96,106)),shuv,'woman_shoe_'+a_,'shoe',rough=.85),part(Fs,'woman_sole_'+a_,.7,(186,184,178))]
if PLAIN:
    HEM=(.175,.265)
    src=open('clothes.inc.py').read(); a=src.index('def ontobody'); b=src.index('\nfor p in parts:',a); from scipy.sparse import coo_matrix as _co; KEEP={}; exec(src[a:b]); EV=30
    for p in parts:
        if 'boot' in p['name']: 
            ontobody(p,.02,p['name'][-1]); s_=p['name'][-1]; print(p['name'],p['V'].min(0).round(3),p['V'].max(0).round(3),[names[j] for j in np.unique(p['J'][p['W']>.05]).astype(int)],p.get('mnames'))
            W_=np.zeros((len(p['V']),len(names))); [np.add.at(W_,(np.arange(len(W_)),p['J'][:,q].astype(int)),p['W'][:,q].astype(float)) for q in range(p['J'].shape[1])]   # the shaft stays on the shin, inside the trouser leg, when the foot bends up
            p['morph']=[m*0 if nq.startswith('knee') else m for m,nq in zip(p['morph'],p['mnames'])]; sh_=ss_(p['V'][:,1].astype(float),.075,.125); lo,ft=names.index('lowerleg_'+s_) if 'lowerleg_'+s_ in names else names.index('calf_'+s_),names.index('foot_'+s_); W_[:,lo]+=W_[:,ft]*sh_; W_[:,ft]*=1-sh_; j_=np.argsort(-W_,1)[:,:4]; w_=np.take_along_axis(W_,j_,1); p['J']=j_.astype(p['J'].dtype); p['W']=(w_/w_.sum(1,keepdims=True)).astype(p['W'].dtype)

    for s_,sg in(('l',1),('r',-1)):   # the end of a trouser leg rides on the boot: when the heel comes up or the toes do, it pushes the cloth, and never comes through it
        bt=next(p for p in parts if p['name'].endswith('boot_'+s_)); full_=lambda p:(lambda W_:([np.add.at(W_,(np.arange(len(W_)),p['J'][:,q].astype(int)),p['W'][:,q].astype(float)) for q in range(p['J'].shape[1])],W_)[1])(np.zeros((len(p['V']),len(names)))); bw=full_(bt); kb=cKDTree(bt['V'])
        # and standing, the leg is cut wide enough to fall over it: the boot's outline by height and direction, 5 mm clear
        bv=bt['V'].astype(float); top_=bv[bv[:,1]>.16]; axx=(top_.min(0)+top_.max(0))/2; HS=np.arange(.080,.300,.006); NA=48; RT=np.zeros((len(HS),NA)); qb=bv-axx; rb=np.hypot(qb[:,0],qb[:,2]); ab=((np.arctan2(qb[:,0],qb[:,2])/(2*np.pi)+.5)*NA).astype(int)%NA
        for hi,h_ in enumerate(HS):
            m_=np.abs(bv[:,1]-h_)<.008
            for a_ in range(NA):
                c_=m_&(np.minimum(np.abs(ab-a_),NA-np.abs(ab-a_))<=1)
                RT[hi,a_]=rb[c_].max() if c_.any() else 0
        for hi in range(1,len(HS)): RT[hi]=np.maximum(RT[hi],RT[hi-1]-.0022)   # eases off upwards, no step in the cloth
        from scipy.ndimage import gaussian_filter as gf_; RT=np.maximum(RT,0); from scipy.ndimage import maximum_filter as mf_; RT=gf_(mf_(RT,(3,3),mode=('nearest','wrap')),(1.,1.),mode=('nearest','wrap'))+.0065
        for p in SP:
            if 'trousers' not in p['name']: continue
            P=p['V'].astype(float); k=np.where((P[:,0]*sg>0)&(P[:,1]<HS[-1]))[0]
            if not len(k): continue
            q_=P[k]-axx; r_=np.hypot(q_[:,0],q_[:,2]); a_=(np.arctan2(q_[:,0],q_[:,2])/(2*np.pi)+.5)*NA-.5; want=mpc(np.c_[RT[:,-1],RT,RT[:,0]],[np.clip((P[k,1]-HS[0])/.006,0,len(HS)-1),a_+1],order=1,mode='nearest'); f_=1-ss_(P[k,1],.24,.294); dl=(want-r_)*f_; dl=.5*(dl+np.sqrt(dl*dl+.003**2))-.0008; dl=np.clip(dl,0,.045); print(p['name'],s_,'let out mm',(np.percentile(dl,[50,90,100])*1000).round(1)); P[k]+=np.c_[q_[:,0]/r_,np.zeros(len(k)),q_[:,2]/r_]*dl[:,None]; p['V']=P.astype(p['V'].dtype)
        for p in SP:
            if 'trousers' not in p['name']: continue
            k=np.where((p['V'][:,0]*sg>0)&(p['V'][:,1]<HEM[1]))[0]
            if not len(k): continue
            Pk=p['V'][k].astype(float); Pk[:,1]=np.clip(Pk[:,1],.105,.185); d,i=kb.query(Pk,k=160); w=np.exp(-((d-d[:,:1])/.016)**2)+1e-12; w/=w.sum(1,keepdims=True); t=(1-ss_(p['V'][k][:,1].astype(float),*HEM))[:,None]; W_=full_(p); W_[k]=W_[k]*(1-t)+(bw[i]*w[...,None]).sum(1)*t; j_=np.argsort(-W_,1)[:,:4]; w_=np.take_along_axis(W_,j_,1); w_/=w_.sum(1,keepdims=True); p['J']=p['J'].copy(); p['W']=p['W'].astype(float).copy(); p['J'][k]=j_[k]; p['W'][k]=w_[k]
            tm=np.where(p['V'][:,0]*sg>0,ss_(p['V'][:,1].astype(float),.16,.44),1)[:,None]   # over a long stretch, or the cloth slides together into a ledge
            for q,nq in enumerate(p['mnames']):   # a bent knee does not change a stiff shaft; and what the bare leg taught this end of the cloth gives way to what the boot does
                m=p['morph'][q].astype(float)*tm; has=nq in bt['mnames']; m[k]+=(bt['morph'][bt['mnames'].index(nq)][i]*w[...,None]).sum(1)*t if has else 0; p['morph'][q]=m; p['mnorm'][q]=p['mnorm'][q].astype(float)*tm
parts=[p for p in parts if not any(q in p['name'] for q in(('knit','trousers') if PLAIN else ('knit','trousers','boot')))]+SP; print([(p['name'],len(p['V']),len(p['F']),len(p.get('morph',[]))) for p in SP])

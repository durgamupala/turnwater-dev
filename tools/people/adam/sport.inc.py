# sport.inc.py : (inside bind) her own body in running clothes instead of the garments, with helper bones and bend shapes
sys.path.insert(0,'/tmp/mhr'); z=np.load('/tmp/mhr_adam/suit2.npz'); sh=np.load('/tmp/mhr_adam/shapes.npz'); sn=np.load('/tmp/mhr_adam/shapes_n.npz'); K=list(sh.keys()); sV=z['V'].astype(float); small=lambda V:(lambda k,o:(o+(V-o)*k,k))(1-.073*(lambda t:t*t*(3-2*t))(np.clip((V[:,1]-1.43)/.10,0,1))[:,None],np.array([0,1.435,.035])); sV=small(sV)[0]; sQ=z['Q']; sT=np.r_[sQ[:,[0,1,2]],sQ[:,[0,2,3]]]
print('joints agree mm',(np.abs(z['B'][:,:3,3]-B[:,:3,3]).max()*1000).round(2)); he=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True); HN=[str(x) for x in he['names']]; o0=len(names)
for k,h in enumerate(HN): M=np.array(BB[names.index(str(he['like'][k]))]); M[:3,3]=he['J'][k]; BB=np.concatenate([BB,M[None]]); names=names+[h]; parent=parent+[names.index(str(he['par'][k]))]
def to79(W): o=np.zeros((len(W),len(names))); o[:,:74]=W[:,:74]; o[:,o0:]=W[:,74:]; return o
sW=to79(he['W']); sN=np.zeros_like(sV); f=np.cross(sV[sT[:,1]]-sV[sT[:,0]],sV[sT[:,2]]-sV[sT[:,0]]); [np.add.at(sN,sT[:,c],f) for c in range(3)]; sN=nr(sN+1e-12)
MP=np.stack([sh[k] for k in K],1).reshape(len(sV),-1); MN=np.stack([sn[k] for k in K],1).reshape(len(sV),-1); X=np.c_[sV,sN,sW,MP,MN].astype('f4'); nw=len(names)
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
X,F,_,_=cut(X,sT,np.minimum(s1,s2)); hs_=np.clip((.125-X[:,1])/.03,0,1); X[:,:3]-=X[:,3:6]*(.0060*hs_*hs_*(3-2*hs_))[:,None]; X,F,_,_=cut(X,F,X[:,1]-.080)
wl_=lambda X:X[:,1]-(.985+.012*np.clip(-X[:,2]/.08,-1,1)); X,Fa_,Fl,_=cut(X,F,wl_(X)); X,Fb_,_,_=cut(X,Fl,wl_(X)+.012); Ft=np.r_[Fa_,Fb_]
hd_=parts[0]; lv_=np.polyval(cf_,np.cos(az_(hd_['V'])))-.012-hd_['V'][:,1]; hd_['F']=hd_['F'][lv_[hd_['F']].min(1)<-.002]   # the top lies on the skin itself: only a finger's breadth of neck goes on inside the collar
def tile(P):   # threads run round the body: metres round and along, no seams to see on a plain fine knit
    return np.c_[np.arctan2(P[:,0],P[:,2])*.0,P[:,1]*0]+.5
def part(Fp,name,rough,rgb,thick=0.,collar=0.):
    u,iv=np.unique(Fp,return_inverse=True); Y=X[u].astype(float); w=Y[:,6:6+nw]; w=np.maximum(w-np.sort(w,1)[:,[-5]],0); i4=np.argsort(-w,1)[:,:4]; w4=np.take_along_axis(w,i4,1); w4/=w4.sum(1,keepdims=True); mp=Y[:,6+nw:6+nw+MP.shape[1]].reshape(len(u),-1,3); mn=Y[:,6+nw+MP.shape[1]:].reshape(len(u),-1,3); use=[k for k in range(len(K)) if np.abs(mp[:,k]).max()>.0006 or np.abs(mn[:,k]).max()>.15 or np.abs(mp[:,k]).max()==0 and np.abs(np.stack([mp[:,q] for q in range(len(K)) if K[q].split('_')[:2]==K[k].split('_')[:2]])).max()>.0006]; N_=nr(Y[:,3:6])
    N0_=N_.copy(); jo=np.array([K[k].split('_')[0]+'_'+(K[k].split('_')[1] if K[k].split('_')[0]!='waist' else '') for k in range(len(K))]); big=0
    for j_ in [q_ for q_ in np.unique(jo) if q_.split('_')[0] in('shoulder','elbow','knee')]:   # a joint's shapes always add up to one: so what the base takes on, each of them gives back
        q=np.where(jo==j_)[0]; b_=np.abs(mn[:,q]).max((1,2))>.95; tg=N_[:,None]+mn[:,q]; N1=(tg.max(1)+tg.min(1))/2; shift=(N1-N_)*b_[:,None]; N_=N_+shift; mn[:,q]-=shift[:,None]; big+=b_.sum()
    print(name,'normals in a crease, base turned:',big,'still over 1:',(np.abs(mn).max((1,2))>1).sum()); mn=np.clip(mn,-1,1)   # the file holds a change of a normal only up to 1 on each axis
    return dict(name=name,V=Y[:,:3]+N0_*(thick*(1-np.clip((Y[:,1]-1.02)/.10,0,1)*.9)+collar*.2*np.clip((Y[:,1]-(np.polyval(cf_,np.cos(az_(Y)))-.022))/.022,0,1)*np.clip((.095-np.hypot(Y[:,0],Y[:,2]-rc[1]))/.02,0,1))[:,None],N=N_,uv=tile(Y),F=iv.reshape(-1,3),J=i4,W=w4,rough=rough,col=jpg(np.full((8,8,3),rgb[::-1],'u1'),16),morph=[mp[:,k] for k in use],mnorm=[mn[:,k] for k in use],mnames=[K[k] for k in use])
SP=[part(Ft,'woman_top',.82,(84,118,150),.0030,.001),part(Fl,'woman_leggings',.78,(112,116,126),-.0004)]
sx=np.load('/tmp/mhr_adam/shoe.npz'); kd=cKDTree(sV)
for a_,sg in(('l',1),('r',-1)):
    v=sx['V']*[sg,1,1]; n=sx['N']*[sg,1,1]; F=sx['F'] if sg>0 else sx['F'][:,::-1]; k=np.where(sV[:,0]*sg>0)[0]; D_,i=cKDTree(sV[k]).query(v,k=12); i=k[i]; w=1/(D_+.004); w/=w.sum(1,keepdims=True); W_=(sW[i]*w[...,None]).sum(1); mp=(MP[i]*w[...,None]).sum(1)
    fo_,ba_=names.index('foot_'+a_),names.index('ball_'+a_); zb=B[ba_,2,3]; t_=np.clip((v[:,2]-(zb-.035))/.070,0,1); t_=t_*t_*(3-2*t_); fb=W_[:,fo_]+W_[:,ba_]; W_[:,fo_]=fb*(1-t_); W_[:,ba_]=fb*t_   # the shoe curves over the ball of the foot, sole and upper together
    Y=np.c_[v,n,W_,mp,mp*0].astype('f4'); ss__=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); X,Fu,Fs,_=cut(Y,F,v[:,1]-(.0245+.006*ss__(v[:,2],.15,.24))); SP+=[part(Fu,'woman_shoe_'+a_,.8,(196,198,200)),part(Fs,'woman_sole_'+a_,.7,(226,224,218))]
parts=[p for p in parts if not any(q in p['name'] for q in('knit','trousers','boot'))]+SP; print([(p['name'],len(p['V']),len(p['F']),len(p.get('morph',[]))) for p in SP])

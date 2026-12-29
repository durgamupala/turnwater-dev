# fall.py : trousers, shirt and apron fall on Adam, standing and in every bend, one over the other: nets of threads that hardly stretch, fold where they are pushed together, and never go into what is under them -> man/cloth.npz
#   ONLY=hip_l_fwd_80,waist_fwd_80 : only these, quickly, to man/cloth_t.npz with the posed nets for looking
import sys,os; sys.path[:0]=['/tmp/mhr_adam','/home/user/adam/bends']
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from shapes import *
import torch,time,multiprocessing as mp; HERE='/home/user/adam/man/'
O_=dict(np.load('/tmp/mhr_adam/shapes.npz')); r=np.load(HERE+'raw.npz'); W94=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True)['W']; WAIST,HEM=float(r['WAIST']),float(r['HEM']); HI,KN,AN=[Jn[ix[a]][1] for a in('thigh_l','calf_l','foot_l')]; S_,E_,H_=[Jn[ix[a]] for a in('upperarm_l','lowerarm_l','hand_l')]; NK=Jn[ix['neck_01']]
def samples(V,T,m=.007):   # a surface as even enough points to rest on
    n=len(V); L=np.max([np.linalg.norm(V[T[:,a]]-V[T[:,b]],axis=1) for a,b in((0,1),(1,2),(2,0))],0); big=T[L>m]; I=[np.repeat(np.arange(n)[:,None],3,1)]; C=[np.tile([1.,0,0],(n,1))]
    for c in((1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5)): I.append(big); C.append(np.tile(c,(len(big),1)))
    return np.concatenate(I),np.concatenate(C)
# the boots: hard, on foot and shin
bo=np.load(HERE+'boot.npz'); fo=Jn[ix['foot_l']]
def boot():
    X=bo['V'].astype(float).copy(); X+=[fo[0],0,fo[2]-.064]; X[:,2]-=np.clip((X[:,1]-.085)*.22,0,.03); X[:,0]+=(Jn[ix['calf_l']][0]-fo[0])/(KN-AN)*np.maximum(X[:,1]-AN,0); zb=Jn[ix['ball_l']][2]; b=ss(X[:,2],zb-.028,zb+.028); c=ss(X[:,1],AN+.01,AN+.09); w=np.zeros((len(X),94)); lo=1-c; w[:,ix['ball_l']]=lo*b; w[:,ix['foot_l']]=lo*(1-b); m=np.minimum(w[:,ix['foot_l']],c); w[:,ix['foot_l']]-=m; w[:,ix['calf_l']]=c-m; w[:,hx['ankle_l']]=2*m; return X,w
BX,BW=boot(); BF=bo['F'].astype(int); u_,i_=np.unique((BX*1e5).round().astype(int),axis=0,return_index=True,return_inverse=True)[1:]; BX,BW,BF=BX[u_],BW[u_],i_.ravel()[BF]; SW=np.arange(94)
for i,a in enumerate(nm+hn): SW[i]=(nm+hn).index(a[:-2]+'_r') if a.endswith('_l') else (nm+hn).index(a[:-2]+'_l') if a.endswith('_r') else i
BX2=np.r_[BX,BX*[-1,1,1]]; BW2=np.r_[BW,BW[:,SW]]; BF2=np.r_[BF,BF[:,::-1]+len(BX)]; 
def last():   # what the cloth feels of a boot: a smooth outside, level by level; the sculpt has an inside too, and cloth caught in it
    from scipy.spatial import ConvexHull
    ys=np.r_[.004,np.linspace(.02,.24,30)]; a=np.linspace(0,2*np.pi,56,endpoint=False); G=[]
    for y in ys:
        k=np.abs(BX[:,1]-min(y,BX[:,1].max()-.008))<.007; h=BX[k][:,[0,2]]; h=h[ConvexHull(h).vertices]; c=(h.min(0)+h.max(0))/2; d=np.c_[np.cos(a),np.sin(a)]; e0=h; e1=np.roll(h,-1,0); n=np.c_[(e1-e0)[:,1],-(e1-e0)[:,0]]; n/=np.linalg.norm(n,axis=1,keepdims=True); of=((e0-c)*n).sum(1); n=n*np.sign(of)[:,None]; of=np.abs(of); dn=d@n.T; t=np.where(dn>1e-6,of/np.maximum(dn,1e-6),9).min(1); G.append(np.c_[c[0]+d[:,0]*t,np.full(56,y),c[1]+d[:,1]*t])
    G=np.array(G); m=len(ys); i=np.arange(m*56).reshape(m,56); q=np.stack([i[:-1],i[1:],np.roll(i[1:],-1,1),np.roll(i[:-1],-1,1)],-1).reshape(-1,4); X=G.reshape(-1,3); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; c=np.repeat(G.mean(1),56,0); F=F if (nrm(X,F)*(X-c)).sum()>0 else F[:,::-1]; dd,j=cKDTree(BX).query(X,k=6); w=1/(dd+.003)**2; w/=w.sum(1,keepdims=True); return X,F,(BW[j]*w[...,None]).sum(1)
LX,LF,LW=last(); LF2=np.r_[LF,LF[:,::-1]+len(LX)]; LW2=np.r_[LW,LW[:,SW]]; LX2=np.r_[LX,LX*[-1,1,1]]; bI,bC=samples(LX2,LF2,.007)
body_ok=(V[T][...,1].min(1)>.19); SI,SC=samples(V,T[body_ok]); k_=(SI[:,0]!=SI[:,1])|(V[SI[:,0],1]>.19); SI,SC=SI[k_],SC[k_]
class Net: pass
def net(name):
    g=Net(); g.name=name; X=r[name+'_V'].astype(float); q=r[name+'_Q']; n=len(X); g.X,g.q=X,q; g.T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    e=np.unique(np.sort(np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]],1),axis=0); dg=np.r_[q[:,[0,2]],q[:,[1,3]]]; Ad=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tolil().rows; quad={}
    for a,b,c_,d in q: quad.setdefault(a,set()).add(c_); quad.setdefault(c_,set()).add(a); quad.setdefault(b,set()).add(d); quad.setdefault(d,set()).add(b)
    be=np.array([(N4[i],N4[j]) for N4 in Ad for i in range(len(N4)) for j in range(i+1,len(N4)) if N4[j] not in quad.get(N4[i],())]); 
    if name=='apron':   # hide is stiff: every point also holds those further off
        nc=79; I=np.arange(n).reshape(-1,nc); g.far=np.concatenate([np.c_[I[:,:-m].ravel(),I[:,m:].ravel()] for m in(3,4,7)]+[np.c_[I[:-m].ravel(),I[m:].ravel()] for m in(3,4,7)])
    else: g.far=np.zeros((0,2),int)
    g.E=np.r_[e,dg,be,g.far]; L=np.linalg.norm(X[g.E[:,0]]-X[g.E[:,1]],axis=1); mid=X[g.E].mean(1); D_=nr(X[g.E[:,0]]-X[g.E[:,1]]); y=X[:,1]; g.fric=.6
    if name=='pants':
        ax=nr(Jn[ix['foot_l']]-Jn[ix['thigh_l']]); ax=np.where(mid[:,:1]>0,ax,ax*[-1,1,1]); al=np.abs((D_*ax).sum(1)); slack=np.interp(mid[:,1],[HEM,.17,.30,KN-.06,KN+.02,.70,HI,WAIST-.06],[.010,.012,.006,.004,.008,.007,.004,0]); L=L*(1+slack*al**2); g.hold=ss(y,WAIST-.045,WAIST-.012); g.h=np.where(y<.23,.0042,.0018)
    elif name=='shirt':
        aX=nr(H_-S_); ax=np.where(mid[:,:1]>0,aX,aX*[-1,1,1]); tt=lambda P:((np.abs(P)*[1,0,0]+P*[0,1,1]-E_)@(H_-E_))/((H_-E_)@(H_-E_)); t1=tt(mid); arm=ss(np.abs(mid[:,0]),S_[0]-.01,S_[0]+.06); al=np.abs((D_*ax).sum(1)); L=L*(1+arm*np.interp(t1,[-1.1,-.5,0,.14,.18],[0,.022,.030,.03,0])*al**2+(1-arm)*(.016+.010*np.sin(3*np.arctan2(mid[:,0],mid[:,2])+1)+.007*np.sin(7*np.arctan2(mid[:,0],mid[:,2])))*np.abs(D_[:,1])**2*(1-ss(mid[:,1],WAIST+.06,WAIST+.16))*ss(mid[:,1],WAIST+.02,WAIST+.04))
        t=tt(X); far=np.abs(X[:,0])>S_[0]+.05; nk=np.hypot(X[:,0],X[:,2]-NK[2]); g.hold=np.maximum.reduce([ss(t,.13,.19)*far,(1-ss(y,WAIST+.026,WAIST+.044))*(~far),(1-ss(nk,.070,.095))*(y>1.40)]); g.h=np.where(y<WAIST+.03,.0012,.0020)
    else:
        g.hold=np.maximum(np.exp(-((y-(WAIST+.014))/.012)**2)*.7*ss(np.abs(r['apron_uv'][:,0]),.10,.19),ss(y,1.272,1.298)*(.25+.75*ss(np.abs(r['apron_uv'][:,0]),.07,.115))); g.h=np.full(n,.0032); g.fric=.75
    g.L=L; ne,nd,nb_,nf=len(e),len(dg),len(be),len(g.far); st=1. if name!='apron' else 1.6
    g.k=np.r_[np.full(ne,1.),np.full(nd,.25 if name!='apron' else .8),np.full(nb_,.45*st),np.full(nf,.5)]; g.soft=np.r_[np.full(ne,.7),np.full(nd,.35 if name!='apron' else .8),np.full(nb_,1.),np.full(nf,1.)]
    if name=='shirt': g.soft[ne+nd:]=.75   # thin linen folds sharper than wool
    # what of the body lies under each point
    d,i=cKDTree(V).query(X,k=24,workers=4); same=(np.sign(V[i][...,0])==np.sign(X[:,None,0]))|(X[:,None,1]>HI-.045)|(np.abs(X[:,None,0])<.004); w=np.exp(-((d-d[:,:1])/.010)**2)*same; w/=w.sum(1,keepdims=True)+1e-12; g.B=coo_matrix((w.ravel(),(np.repeat(np.arange(n),24),i.ravel())),shape=(n,n0)).tocsr(); W_=g.B@W94
    if name=='pants':   # a leg of cloth hangs from the shin, the foot does not carry it
        for a in 'lr': k=ss(X[:,1],.10,.22); f=W_[:,ix['foot_'+a]]+W_[:,ix['ball_'+a]]+W_[:,hx['ankle_'+a]]; m=f*(1-k*0); W_[:,[ix['foot_'+a],ix['ball_'+a],hx['ankle_'+a]]]=0; W_[:,ix['calf_'+a]]+=m
        W_/=W_.sum(1,keepdims=True)
    if name=='apron':   # below the waist the hide goes with both thighs, a little with each: evenly from left to right
        u,yy=r['apron_uv'].T; f=ss(u,-.13,.13); dn=1-ss(yy,HI-.10,HI+.06); O=np.zeros_like(W_); 
        for a,fa in(('l',f),('r',1-f)): O[:,ix['thigh_'+a]]=fa*.75; O[:,hx['thighroll_'+a]]=0; O[:,ix['pelvis']]+=fa*.25
        W_=W_*(1-dn[:,None])+O*dn[:,None]; AA=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); AA=diags(1/np.asarray(AA.sum(1)).ravel())@AA
        for _ in range(80): W_=.5*W_+.5*(AA@W_)
    w4=np.maximum(W_-np.sort(W_,1)[:,[-5]],0); g.W=w4/w4.sum(1,keepdims=True); return g
def under(y,G_=None,x={}):   # points and outsides of all that lies under
    ny=nrm(y,T); P=[(y[SI]*SC[...,None]).sum(1)]; Np=[nr((ny[SI]*SC[...,None]).sum(1))]
    if G_ is not None: b,_=skin(G_,LX2,LW2); nb_=nrm(b,LF2); P.append((b[bI]*bC[...,None]).sum(1)); Np.append(nr((nb_[bI]*bC[...,None]).sum(1)))
    for name,X in x.items(): F=GA[name].T; n_=nrm(X,F); up=X[F].mean(1); P+=[X,up]; Np+=[n_,nr(np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]))]
    return np.concatenate(P),np.concatenate(Np)
ID=[a for a in 'x']; REST={}
def fall(g,x0,cl,n=420,grav=3e-5):
    P,Np=cl; tr=cKDTree(P); f=lambda a:torch.tensor(np.asarray(a),dtype=torch.float32); x=f(x0); c0=x.clone(); xp=x.clone(); Ei=torch.tensor(g.E[:,0]),torch.tensor(g.E[:,1]); L=f(g.L); k=f(g.k); so=f(g.soft); cnt=torch.zeros(len(x)); cnt.index_add_(0,Ei[0],k); cnt.index_add_(0,Ei[1],k); cnt=cnt[:,None]; hold=f(g.hold)[:,None]; h=f(g.h); Gv=torch.tensor([0,-grav*(1.8 if g.name=='apron' else 1),0.])
    for it in range(n):
        if it%8==0: d,i=tr.query(x.numpy(),workers=1); s,ns=f(P[i]),f(Np[i]); near=torch.tensor(d<.045)
        v=(x-xp)*(.92 if it<n*.6 else .75); xp=x.clone(); x=x+v+Gv
        for _ in range(4):
            q=x[Ei[0]]-x[Ei[1]]; l=q.norm(dim=1)+1e-9; c=(l-L)/l; c=torch.where(c>0,c*k,c*so*k.clamp(max=1))[:,None]*q*.5; dx=torch.zeros_like(x); dx.index_add_(0,Ei[0],-c); dx.index_add_(0,Ei[1],c); x=x+dx/cnt*1.7
            p=((x-s)*ns).sum(1)-h; o=(p<0)&near; x=x+ns*(-p*o)[:,None]
        x=torch.where(((p<.0006)&near)[:,None],xp+(x-xp)*g.fric,x); x=x+(c0-x)*(hold*.8+.0015)
    p=((x-s)*ns).sum(1); return x.numpy().astype(float),float((-(p[near])).max()) if near.any() else 0.
Sx=np.diag([-1.,1,1])
def bent(name,a):   # turns of the bones and the body so bent
    D=target(JOBS[name][0],shoulder=name.startswith('shoulder'))[3]; J=name.split('_')[0]; key=name
    if J in GS: key=f'{J}_l_{round(int(name.split("_")[2])+made[J])}'
    if a=='r': D={(k[:-2]+('_r' if k.endswith('_l') else '_l') if k[-2:] in('_l','_r') else k):R.from_matrix(Sx@v.as_matrix()@Sx) for k,v in D.items()}; key=key.replace('_l_','_r_',1)
    return D,skin(D,d=O_[key].astype(float))[0],key
WHO=dict(pants=('knee','hip','ankle','waist'),shirt=('elbow','shoulder','waist'),apron=('waist','shoulder'))   # below the waist the apron is live cloth in the game (apron.ts): bends of both legs and the back do not add up to one hanging hide
def job(a):
    name,side=a; torch.set_num_threads(1); t0=time.time(); D,y,key=bent(name,side); J=key.split('_')[0]; x={}; out=[]
    for gn in('pants','shirt','apron'):
        g=GA[gn]
        if J not in WHO[gn]:
            if J in WHO['apron']: x[gn]=skin(D,g.G,g.W)[0]
            continue
        dg=g.B@O_[key].astype(float) if gn!='apron' else 0*g.G; lb,M=skin(D,g.G,g.W); c,_=skin(D,g.G,g.W,dg); q,deep=fall(g,c,under(y,D if gn=='pants' else None,x if gn=='apron' else {}),420 if gn!='apron' else 520); x[gn]=q; d=unskin(q,lb,M); mag=np.linalg.norm(d,axis=1); d*=(ss(mag,.0004,.0014)*(ss(g.G[:,1],WAIST-.075,WAIST+.01) if gn=='apron' else 1))[:,None]; back,M2=skin(D,g.G,g.W,d); dn=nr(np.einsum('nji,nj->ni',M2,nrm(q,g.T)))-g.N; dn*=(np.linalg.norm(dn,axis=1)>.01)[:,None]; out.append((gn,d.astype('f4'),dn.astype('f4'),q.astype('f4'),deep,np.percentile(np.linalg.norm(back-q,axis=1),99)))
    return key,out,y.astype('f4'),round(time.time()-t0)
ONLY=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None
if __name__=='__main__':
    t=time.time(); GA={n:net(n) for n in('pants','shirt','apron')}; print('nets',round(time.time()-t),'s',flush=True); torch.set_num_threads(4); rest={}; x={}
    if os.environ.get('KEEP'): z=np.load(HERE+'rest.npz'); x={k:z[k] for k in os.environ['KEEP'].split(',')}   # these hang as they hung before
    for gn,g in GA.items():
        if gn not in x: g0,deep=fall(g,g.X,under(V,{} if gn=='pants' else None,x if gn=='apron' else {}),600); x[gn]=g0; print(gn,len(g0),'points',len(g.E),'threads; most inside mm',round(deep*1000,1),'moved mm',(np.percentile(np.linalg.norm(g0-g.X,axis=1),[50,95,100])*1000).round(1),round(time.time()-t),'s',flush=True)
        g.G=x[gn]; g.N=nrm(g.G,g.T)
    np.savez(HERE+'rest.npz',**x)
    if ONLY==['rest']: sys.exit()
    L=[]
    for n in JOBS:
        if ONLY and n not in ONLY: continue
        L.append((n,'l')); not ONLY and (not n.startswith('waist') or '_l_' in n) and L.append((n,'r'))
    res={g:{} for g in GA}; torch.set_num_threads(1); Y={}
    with mp.get_context('fork').Pool(4) as po:
        for i,(key,out,y,s_) in enumerate(po.imap_unordered(job,L)):
            Y[key]=y
            for gn,d,dn,q,deep,err in out: res[gn][key]=(d,dn,q)
            print(i+1,'of',len(L),key,[(o[0],'most mm',round(np.linalg.norm(o[1],axis=1).max()*1000),'in',round(o[4]*1000,1),'off',round(o[5]*1000,1)) for o in out],s_,'s, all',round(time.time()-t),flush=True)
    o={}
    for gn,g in GA.items():
        ks=list(res[gn]); o.update({gn+'_V':g.G.astype('f4'),gn+'_N':g.N.astype('f4'),gn+'_q':g.q,gn+'_W':g.W.astype('f4'),gn+'_names':ks})
        if ks: o[gn+'_D']=np.array([res[gn][k][0] for k in ks]); o[gn+'_DN']=np.array([res[gn][k][1] for k in ks])
        if ks and ONLY: o[gn+'_P']=np.array([res[gn][k][2] for k in ks])
    if ONLY:
        for k,y in Y.items(): o['body_'+k]=y
    np.savez(HERE+('cloth_t.npz' if ONLY else 'cloth.npz'),apron_uv=r['apron_uv'],boot_V=BX2,boot_W=BW2,boot_F=BF2,**o)

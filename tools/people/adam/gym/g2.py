# g2.py : the garments fall on her body, standing and in every bend: a net of threads that hardly stretches, folds where it is pushed together, and never goes into her
import sys,os; sys.path.insert(0,'/tmp/mhr')
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from shapes import *
import torch,time,multiprocessing as mp
O_=dict(np.load('/tmp/mhr_adam/shapes.npz')); PLAIN=os.environ.get('PLAIN'); r=np.load('raw_plain.npz' if PLAIN else 'raw.npz'); W94=np.load('/tmp/mhr_adam/help.npz',allow_pickle=True)['W']; an=Jn[ix['foot_l']][1]; E_,H_=Jn[ix['lowerarm_l']],Jn[ix['hand_l']]
# the body as even enough points to rest on
def samples():
    A=[np.arange(n0)]; tri=T; e=np.linalg.norm(V[tri[:,0]]-V[tri[:,1]],axis=1); L=np.max([np.linalg.norm(V[tri[:,a]]-V[tri[:,b]],axis=1) for a,b in((0,1),(1,2),(2,0))],0); big=tri[(L>.007)]; I=[np.c_[A[0],A[0],A[0]]]; C_=[np.tile([1,0,0],(n0,1)).astype(float)]
    for c in((1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5)): I.append(big); C_.append(np.tile(c,(len(big),1)))
    return np.concatenate(I),np.concatenate(C_)
SI,SC=samples()
class Net: pass
def net(name):
    g=Net(); g.name=name; X=r[name+'_V'].astype(float); q=r[name+'_Q']; c=X[q].mean(1)
    if name=='top': t1=((np.abs(c)*[1,0,0]+c*[0,1,1]-E_)@(H_-E_))/((H_-E_)@(H_-E_)); arm=(np.abs(c[:,0])>.24); q=q[(~arm|(t1<1.02))&(arm|((c[:,1]>.925)&(c[:,1]<1.505)))]
    else: q=q[(c[:,1]>.088)]
    u,iv=np.unique(q,return_inverse=True); X=X[u]; q=iv.reshape(-1,4)
    from scipy.sparse.csgraph import connected_components as cc
    _,lb=cc(coo_matrix((np.ones(len(q)*3),(np.r_[q[:,0],q[:,1],q[:,2]],np.r_[q[:,1],q[:,2],q[:,3]])),shape=(len(X),)*2)); k=lb==np.bincount(lb).argmax(); q=q[k[q[:,0]]]; u,iv=np.unique(q,return_inverse=True); X=X[u]; q=iv.reshape(-1,4)
    if name=='top':   # an even hem
        rim=X[:,1]<.932; X[rim,1]=np.maximum(X[rim,1],.925)
    g.X=X; g.q=q; g.T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    e=np.unique(np.sort(np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]],1),axis=0); dg=np.r_[q[:,[0,2]],q[:,[1,3]]]
    # over two threads: what keeps a fold from being a crease
    n=len(X); Ad=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tolil().rows; quad={}; 
    for a,b,c_,d in q: quad.setdefault(a,set()).add(c_); quad.setdefault(c_,set()).add(a); quad.setdefault(b,set()).add(d); quad.setdefault(d,set()).add(b)
    be=[]
    for v in range(n):
        N4=Ad[v]
        for i in range(len(N4)):
            for j in range(i+1,len(N4)):
                if N4[j] not in quad.get(N4[i],()): be.append((N4[i],N4[j]))
    be=np.array(be); g.E=np.r_[e,dg,be]; L=np.linalg.norm(X[g.E[:,0]]-X[g.E[:,1]],axis=1); mid=X[g.E].mean(1); D_=nr(X[g.E[:,0]]-X[g.E[:,1]])
    if name=='pants':
        ax=nr(Jn[ix['foot_l']]-Jn[ix['thigh_l']]); ax=np.where(mid[:,:1]>0,ax*[1,1,1],ax*[-1,1,1]); al=np.abs((D_*ax).sum(1)); y=mid[:,1]; slack=np.interp(y,[.14,.17,.30,.45,.52,.70,.85,.95],[0,.010,.008,.006,.014,.012,.006,0]); L*=1+slack*al**2*(.5 if PLAIN else 1)
        g.hold=np.maximum(ss(X[:,1],.962,.985),(1-ss(X[:,1],.128,.150))*(not PLAIN)); g.h=np.where(X[:,1]<.125,.004,.0015)
    else:
        aX=nr(H_-Jn[ix['upperarm_l']]); ax=np.where(mid[:,:1]>0,aX,aX*[-1,1,1]); t1=((np.abs(mid)*[1,0,0]+mid*[0,1,1]-E_)@(H_-E_))/((H_-E_)@(H_-E_)); arm=ss(np.abs(mid[:,0]),.17,.24); al=np.abs((D_*ax).sum(1)); L*=1+arm*np.interp(t1,[-1,-.4,0,.6,.85,.9],[.0,.02,.03,.03,.02,0])*al**2+(1-arm)*.022*np.abs(D_[:,1])**2*(1-ss(mid[:,1],1.10,1.20))
        t=((np.abs(X)*[1,0,0]+X*[0,1,1]-E_)@(H_-E_))/((H_-E_)@(H_-E_)); far=np.abs(X[:,0])>.24; g.hold=np.maximum(ss(t,.84,.90)*far,ss(X[:,1],1.415,1.44)); g.h=.0015+.0045*(1-ss(X[:,1],1.0,1.02))*(~far)
    g.L=L; g.k=np.r_[np.full(len(e),1.),np.full(len(dg),.25),np.full(len(be),.45)]; g.soft=np.r_[np.full(len(e),.7),np.full(len(dg),.35),np.full(len(be),1.)]
    # what of the body lies under each point
    d,i=cKDTree(V).query(X,k=24); same=(np.sign(V[i][...,0])==np.sign(X[:,None,0]))|(X[:,None,1]>.84)|(np.abs(X[:,None,0])<.004); w=np.exp(-((d-d[:,:1])/.010)**2)*same; w/=w.sum(1,keepdims=True); g.B=coo_matrix((w.ravel(),(np.repeat(np.arange(n),24),i.ravel())),shape=(n,n0)).tocsr(); g.B=g.B.multiply(g.B>1e-4).tocsr(); g.B=diags(1/np.asarray(g.B.sum(1)).ravel())@g.B; g.W=g.B@W; w4=np.maximum(g.W-np.sort(g.W,1)[:,[-5]],0); g.W=w4/w4.sum(1,keepdims=True); return g
def fall(g,x0,y,n=420,grav=3e-5,ride=None):
    ny=nrm(y,T); P=(y[SI]*SC[...,None]).sum(1); Np=nr((ny[SI]*SC[...,None]).sum(1)); tr=cKDTree(P); f=lambda a:torch.tensor(np.asarray(a),dtype=torch.float32); x=f(x0); c0=f(x0 if ride is None else ride); xp=x.clone(); Ei=torch.tensor(g.E[:,0]),torch.tensor(g.E[:,1]); L=f(g.L); k=f(g.k); so=f(g.soft); cnt=torch.zeros(len(x)); cnt.index_add_(0,Ei[0],k); cnt.index_add_(0,Ei[1],k); cnt=cnt[:,None]; hold=f(g.hold)[:,None]; h=f(g.h); Gv=torch.tensor([0,-grav,0.]); own=f(0*g.h)
    for it in range(n):
        if it%8==0: d,i=tr.query(x.numpy(),workers=1); s,ns=f(P[i]),f(Np[i]); near=torch.tensor(d<.035)
        damp=.92 if it<n*.6 else .75; v=(x-xp)*damp; xp=x.clone(); x=x+v+Gv
        for _ in range(4):
            q=x[Ei[0]]-x[Ei[1]]; l=q.norm(dim=1)+1e-9; c=(l-L)/l; c=torch.where(c>0,c*k,c*so*k.clamp(max=1))[:,None]*q*.5; dx=torch.zeros_like(x); dx.index_add_(0,Ei[0],-c); dx.index_add_(0,Ei[1],c); x=x+dx/cnt*1.7
            p=((x-s)*ns).sum(1)-h; o=(p<0)&near; push=ns*(-p*o)[:,None]; x=x+push
        # where it lies on her it does not slide freely
        x=torch.where(((p<.0006)&near)[:,None],xp+(x-xp)*.6+0*push,x); x=x+(c0-x)*(hold*.8+.0015)
    p=((x-s)*ns).sum(1); return x.numpy().astype(float),float((-(p[near])).max())
Sx=np.diag([-1.,1,1])
def bent(name,a):   # turns of the bones and the body so bent
    D=target(JOBS[name][0],shoulder=name.startswith('shoulder'))[3]; J=name.split('_')[0]; key=name
    if J in GS: key=f'{J}_l_{round(int(name.split("_")[2])+made[J])}'
    if a=='r': D={(k[:-2]+('_r' if k.endswith('_l') else '_l') if k[-2:] in('_l','_r') else k):R.from_matrix(Sx@v.as_matrix()@Sx) for k,v in D.items()}; key=key.replace('_l_','_r_',1)
    y,_=skin(D,d=O_[key].astype(float)); return D,y,key
def job1(a):
    gn,name,side=a; g=GA[gn]; torch.set_num_threads(1); D,y,key=bent(name,side); dg=g.B@O_[key].astype(float); c,_=skin(D,g.G,g.W,dg); x,deep=fall(g,c,y); lb,M=skin(D,g.G,g.W); d=unskin(x,lb,M); mag=np.linalg.norm(d,axis=1); d*=ss(mag,.0004,.0014)[:,None]; back,M2=skin(D,g.G,g.W,d); n1=nrm(x,g.T); dn=nr(np.einsum('nji,nj->ni',M2,n1))-g.N; dn*=(np.linalg.norm(dn,axis=1)>.01)[:,None]
    return gn,key,d.astype('f4'),dn.astype('f4'),x.astype('f4'),y.astype('f4') if TEST else None,deep,np.percentile(np.linalg.norm(back-x,axis=1),99)
TEST=os.environ.get('ONLY','').split(',') if os.environ.get('ONLY') else None
if __name__=='__main__':
    t=time.time(); GA={}; torch.set_num_threads(3)
    for gn in(('pants',) if PLAIN else ('pants','top')):
        g=GA[gn]=net(gn); g.G,deep=fall(g,g.X,V,700); g.N=nrm(g.G,g.T); print(gn,len(g.X),'points',len(g.E),'threads; settled, most in her mm',round(deep*1000,1),'moved mm',(np.percentile(np.linalg.norm(g.G-g.X,axis=1),[50,95,100])*1000).round(1),round(time.time()-t),'s',flush=True)
    legs=('knee','hip','ankle','waist'); arms=('elbow','shoulder','waist'); L=[]
    for n in JOBS:
        if TEST and n not in TEST: continue
        J=n.split('_')[0]
        for gn,s in((('pants',legs),) if PLAIN else (('pants',legs),('top',arms+('hip',)))):
            if J in s: L.append((gn,n,'l')); (J!='waist' or '_l_' in n) and not TEST and L.append((gn,n,'r'))
    res={}; torch.set_num_threads(1)
    with mp.get_context('fork').Pool(3 if PLAIN else 4) as po:
        for gn,key,d,dn,x,y,deep,err in po.imap_unordered(job1,L): res[gn,key]=(d,dn,x,y); print(gn,key,'most mm',round(np.linalg.norm(d,axis=1).max()*1000),'in her',round(deep*1000,1),'unskin off',round(err*1000,1),round(time.time()-t),'s',flush=True)
    for gn in GA:
        g=GA[gn]; ks=[k for q,k in res if q==gn]; np.savez(f'{"t_" if TEST else ""}{"plain_" if PLAIN else ""}{gn}.npz',V=g.G,N=g.N,q=g.q,X0=g.X,W=g.W,names=ks,D=np.array([res[gn,k][0] for k in ks]),DN=np.array([res[gn,k][1] for k in ks]),**({'P':np.array([res[gn,k][2] for k in ks])} if TEST else {}))

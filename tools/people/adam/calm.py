# calm.py : each joint moves only the cloth round it, smoothly, and no patch of cloth lies turned over: cloth.npz -> cloth_c.npz. What else a net did while it settled anew is chance, and chances add up.
#   All of it is judged as he stands bent, not in the T pose, and the light (DN) is taken there too.
# calm.py [shirt,pants]: only these, the others as they were
import sys; PICK=sys.argv[1].split(',') if len(sys.argv)>1 else None; sys.argv=sys.argv[:1]
from fall import *; import scipy.sparse as sp
C=dict(np.load(HERE+'cloth.npz')); OLD=dict(np.load(HERE+'cloth_c.npz')) if PICK else {}; C.update({k:v for k,v in OLD.items() if PICK and k.split('_')[0] not in PICK}); SM=dict(shirt=7,pants=4,apron=5); dA=nr((E_-S_)[None])[0]
def one(a):
    g,k=a; V,q,W,D0=C[g+'_V'].astype(float),C[g+'_q'],C[g+'_W'].astype(float),C[g+'_D'][k].astype(float); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; key=str(C[g+'_names'][k]); N=C[g+'_N'].astype(float)
    e=np.unique(np.sort(np.r_[F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]],1),axis=0); n=len(V); A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
    p=key.split('_'); j=p[0]; s=dict(l=1,r=-1).get(p[1],0) if j!='waist' else 0; X=V[:,0]*s if s else 0*V[:,0]; y=V[:,1]; al=(V*[s or 1,1,1]-S_)@dA
    w=dict(shoulder=lambda:ss(X,-.045,.045)*ss(y,1.115,1.215) if g=='shirt' else ss(X,-.05,.05)*ss(y,1.14,1.24),elbow=lambda:ss(al,.02,.14)*(X>S_[0]-.02),knee=lambda:ss(X,.0,.03)*(1-ss(y,HI-.16,HI-.05))*ss(y,.13,.27),hip=lambda:ss(X,-.035,.035)*ss(y,.12,.30),ankle=lambda:(X>0)*(1-ss(y,.22,.36)),waist=lambda:1+0*X)[j]()
    d=D0*w[:,None]
    for _ in range(SM[g]): d=.5*d+.5*(A@d)
    if j=='shoulder' and g=='shirt':   # the head of the sleeve is cut round: it lies smooth there, folds begin below
        cap=ss(al,-.06,-.02)*(1-ss(al,.07,.12))*ss(y,S_[1]-.03,S_[1]+.02)
        for _ in range(40): d=d+(cap*.6)[:,None]*(A@d-d)
    turn=TURN[key]; lb,M=skin(turn,V,W); P=skin(turn,V,W,d)[0]; up=nr(np.einsum('nij,nj->ni',M,N)); first=last_=None
    for r_ in range(60):
        fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); vn=np.zeros_like(P); [np.add.at(vn,F[:,c],fn) for c in range(3)]; m=nr(vn)
        for _ in range(6): m=nr(m+A@m)
        bad=(nr(fn)*nr(m[F].sum(1))).sum(1)<.05; last_=int(bad.sum()); first=last_ if first is None else first
        if not last_: break
        t=np.zeros(n); t[F[bad].ravel()]=1
        for _ in range(3): t=np.maximum(t,(A@t>0)*.6*1.0*(A@t>0))
        P=P+(t*.7)[:,None]*(A@P-P)
    d=unskin(P,lb,M); mag=np.linalg.norm(d,axis=1); d*=ss(mag,.0001,.0006)[:,None]; P,M2=skin(turn,V,W,d); dn=nr(np.einsum('nji,nj->ni',M2,nrm(P,F)))-N; dn*=(np.linalg.norm(dn,axis=1)>.01)[:,None]
    return g,k,key,d.astype('f4'),dn.astype('f4'),first,last_
if __name__=='__main__':
    TURN={}
    for n in JOBS:
        for a in 'lr':
            if a=='r' and n.startswith('waist') and '_l_' not in n: continue
            D,_,key=bent(n,a); TURN[key]=D
    L=[(g,k) for g in SM if g+'_D' in C and (not PICK or g in PICK) for k in range(len(C[g+'_names']))]; torch.set_num_threads(1)
    with mp.get_context('fork').Pool(4) as po:
        for g,k,key,d,dn,a,b in po.imap_unordered(one,L):
            C[g+'_D'][k]=d; C[g+'_DN'][k]=dn
            if a: print(g,key,'faces turned over',a,'->',b)
    np.savez(HERE+'cloth_c.npz',**C)

# unfold(V,F,free): smooths only the places where a surface is folded over on itself (such folds catch sun and show as bright flecks)
import numpy as np; from scipy.sparse import coo_matrix,diags
def unfold(V,F,free,rounds=60,cos=-.35,grow=2,name=''):
    _,inv=np.unique(np.round(V,5),axis=0,return_inverse=True); inv=inv.ravel(); M=inv.max()+1; P=np.zeros((M,3)); P[inv]=V; f=inv[F]; f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]; fr=np.ones(M,bool); np.logical_and.at(fr,inv,free)
    d=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); fi=np.tile(np.arange(len(f)),3); s=np.sort(d,1); o=np.lexsort((s[:,1],s[:,0])); s,fi=s[o],fi[o]; pr=np.where((s[1:]==s[:-1]).all(1))[0]; a,b,ed=fi[pr],fi[pr+1],s[pr]
    A=coo_matrix((np.ones(len(d)*2),(np.r_[d[:,0],d[:,1]],np.r_[d[:,1],d[:,0]])),shape=(M,M)).tocsr(); A=(A>0).astype('f8'); Aw=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A; n0=None; tot=np.zeros(M,bool)
    for r in range(rounds):
        n=np.cross(P[f[:,1]]-P[f[:,0]],P[f[:,2]]-P[f[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-15; bad=(n[a]*n[b]).sum(1)<cos; n0=n0 or bad.sum(); m=np.zeros(M); m[ed[bad].ravel()]=1
        if not bad.any(): break
        for _ in range(grow): m=np.maximum(m,(A@m>0)*1.)
        m*=fr; tot|=m>0; P=P+(Aw@P-P)*(m*.6)[:,None]
    print(name,'folds',n0,'->',bad.sum(),'points moved',tot.sum()); return P[inv]

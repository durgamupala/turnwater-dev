# mendg.py NAME: closes every small hole in a sculpted garment and evens its weights, so no gap opens in a move
import sys,numpy as np; from scipy.sparse import coo_matrix,diags; from scipy.sparse.csgraph import connected_components as cc
n=sys.argv[1]; fn=f'g_{n}.npz'; import os,shutil
if not os.path.exists(f'raw_{fn}'): shutil.copy(fn,f'raw_{fn}')
g=dict(np.load(f'raw_{fn}')); V,F,W,uv,N,wl=g['V'],g['F'],g['W'].astype('f8'),g['uv'],g['N'],g['weld']
_,inv=np.unique(np.round(V,5),axis=0,return_inverse=True); inv=inv.ravel(); M=inv.max()+1; rep=np.zeros(M,int); rep[inv]=np.arange(len(V)); P=V[rep]
nv,nf,nw,nu,nn=[],[],[],[],[]; base=len(V); tot=0
for it in range(1):
    f=inv[F]; ok=(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2]); f=f[ok]; d=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]); key=set(map(tuple,d)); b=np.array([e for e in key if (e[1],e[0]) not in key])
    _,l=cc(coo_matrix((np.ones(len(b)),(b[:,0],b[:,1])),shape=(M,M)),directed=False)
    for k in np.unique(l[b[:,0]]):
        e=b[l[b[:,0]]==k]; q=P[np.unique(e)]; ext=np.ptp(q,axis=0).max(); c=q.mean(0)
        if ext>.09 or (n=='jumper' and abs(c[0])>.42) or (n=='trousers' and c[1]<.12): print('left open',c.round(2),ext.round(3)); continue
        # inwards a little, so the patch never shows as a lump
        nc=N[rep[np.unique(e)]].mean(0); nc/=np.linalg.norm(nc)+1e-9; c=c-nc*min(.004,ext*.1); wc=W[rep[np.unique(e)]].mean(0)
        for a_,b_ in e:   # the face runs against the open edge
            i=len(nv); u=uv[rep[a_]]; nv+=[P[b_],P[a_],c]; nw+=[W[rep[b_]],W[rep[a_]],wc]; nu+=[u,u,u]; nn+=[N[rep[b_]],N[rep[a_]],nc]; nf.append([base+i,base+i+1,base+i+2]); tot+=1
V=np.concatenate([V,nv]); F=np.concatenate([F,nf]); W=np.concatenate([W,nw]); uv=np.concatenate([uv,nu]); N=np.concatenate([N,nn])
_,inv=np.unique(np.round(V,5),axis=0,return_inverse=True); inv=inv.ravel(); M=inv.max()+1; f=inv[F]; r=np.concatenate([f[:,0],f[:,1],f[:,2]]); c=np.concatenate([f[:,1],f[:,2],f[:,0]]); A=coo_matrix((np.ones(len(r)),(r,c)),shape=(M,M)).tocsr(); A=((A+A.T)>0).astype('f8'); A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
w=np.zeros((M,W.shape[1])); np.add.at(w,inv,W); w/=np.bincount(inv)[:,None]
for _ in range(24 if n=='trousers' else 10): w=.5*w+.5*(A@w)
if n=='jumper':   # the shoulder: a wide soft hand-over from trunk to arm, or the wool pinches into a lump when she reaches forward
    PM=np.zeros((M,3)); PM[inv]=V; dS=np.minimum(np.linalg.norm(PM-[.165,1.37,-.02],axis=1),np.linalg.norm(PM-[-.165,1.37,-.02],axis=1)); s_=np.clip((.15-dS)/.06,0,1)[:,None]; s_=s_*s_*(3-2*s_)
    g_=np.clip((.095-dS)/.05,0,1)[:,None]; P_=PM.copy()
    for _ in range(40): PM=PM+(A@PM-PM)*.5*g_; PM=PM-(A@PM-PM)*.42*g_   # the sculpted wrinkle there goes, the round of the shoulder stays
    nM=np.zeros((M,3)); np.add.at(nM,inv,np.nan_to_num(N)); nM/=np.linalg.norm(nM,axis=1,keepdims=True)+1e-9
    for _ in range(6): nM=.5*nM+.5*(A@nM)
    nM/=np.linalg.norm(nM,axis=1,keepdims=True)+1e-12; PM=P_+nM*((PM-P_)*nM).sum(1,keepdims=True)   # only outwards or inwards: a sideways slide would bend the knit
    print('shoulder moved mm',(np.linalg.norm(PM-P_,axis=1).max()*1000).round(1)); V=PM[inv]
    for _ in range(int(os.environ.get('SHO',60))): w=w*(1-s_*.5)+s_*.5*(A@w)
from unfold import unfold
V=unfold(V,F,(V[:,1]>.915)&(V[:,1]<1.40)&(np.abs(V[:,0])<.40) if n=='jumper' else (V[:,1]>.13)&(V[:,1]<.93),name=n)
W=w[inv]; W/=W.sum(1,keepdims=True); g.update(V=V,F=F,W=W,uv=uv,N=N,weld=inv); np.savez(fn,**g); print(n,'closed with',tot,'faces')

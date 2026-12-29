# armpit.py RADIUS : the dent in a raised arm's armpit filled in the pose itself; needs /tmp/pose.npz (points, turns and bends of woman_skin at three moments of the yawn, dumped from a body built with PITFIX=0)
import sys,numpy as np,scipy.sparse as sp,scipy.sparse.linalg
RAD=float(sys.argv[1])
from scipy.spatial import cKDTree
z=np.load('/tmp/pose.npz'); F=z['F']; R=z['R0']; u,w=np.unique((R*1e5).round().astype(int),axis=0,return_inverse=True); w=w.ravel(); n=len(u); G=w[F]; G=G[(G[:,0]!=G[:,1])&(G[:,1]!=G[:,2])&(G[:,0]!=G[:,2])]
first=np.zeros(n,int); first[w]=np.arange(len(w)); R=R[first]; e=np.r_[G[:,[0,1]],G[:,[1,2]],G[:,[2,0]]]; A=sp.coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),(n,n)).tocsr(); A=(A>0).astype(float); A=sp.diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
s=np.median(np.cbrt(np.abs(np.linalg.det(z['L1'])))); print('scale',s)
out=[]; PQ={}
for side in(1,-1):
    acc=np.zeros((n,3)); 
    for k in range(3):
        P=z[f'P{k}'][first]; L=z[f'L{k}'][first]; g=np.cross(P[G[:,1]]-P[G[:,0]],P[G[:,2]]-P[G[:,0]]); N=np.zeros((n,3)); [np.add.at(N,G[:,c],g) for c in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
        H=((A@P-P)*N).sum(1); reg=(R[:,0]*side*s>.135)&(R[:,0]*side*s<.21); Hs=A@(A@H); idx=np.where(reg&(P[:,1]>1.15))[0]; o=idx[np.argsort(-Hs[idx])[:12]]; RM=R*s*1.01002+[0,.6928,.0479]; o=np.argsort(np.linalg.norm(RM-[side*.165,1.267,.016],axis=1))[:4]; c=P[o].mean(0)
        d=np.linalg.norm(P-c,axis=1); same=(np.linalg.norm((R-R[o[0]])*s,axis=1)<.11); kk=np.where(same&(d<RAD))[0]; Q=P.copy()   # filled so that the skin around runs on through it
        I_=sp.identity(n).tocsr(); Lp=(I_-A); B2=(Lp.T@Lp).tocsr(); fr=np.setdiff1d(np.arange(n),kk); from_=B2[kk][:,fr]@P[fr]; Q[kk]=sp.linalg.spsolve(B2[kk][:,kk].tocsc(),-from_)
        for _ in range(3): Q[kk]=.5*Q[kk]+.5*(A@Q)[kk]
        PQ.setdefault(k,P.copy()); PQ[k][kk]=Q[kk]
        D=np.zeros((n,3)); D[kk]=np.einsum('nij,nj->ni',np.linalg.inv(L[kk]),(Q-P)[kk]); acc+=D*s/3; print('   moved most mm',(np.linalg.norm((Q-P),axis=1).max()*1000).round(1),'points',len(kk))
    out.append(acc)
np.savez('armpit.npz',R=(R*s*1.01002+[0,.6928,.0479]).astype('f4'),l=(out[0]*1.01/.93).astype('f4'),r=(out[1]*1.01/.93).astype('f4'))
# light: the true way the skin faces in the raised pose, brought back to the rest pose
nn=[]
for k in range(3):
    P=PQ[k]; L=z[f'L{k}'][first]; g=np.cross(P[G[:,1]]-P[G[:,0]],P[G[:,2]]-P[G[:,0]]); N=np.zeros((n,3)); [np.add.at(N,G[:,c],g) for c in range(3)]; N/=np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None]
    for _ in range(2): N=.5*N+.5*(A@N)
    q=np.einsum('nij,nj->ni',np.linalg.inv(L),N); nn.append(q/np.maximum(np.linalg.norm(q,axis=1),1e-12)[:,None])
T=sum(nn)/3; T/=np.linalg.norm(T,axis=1)[:,None]; np.savez('armpit_n.npz',R=(R*s*1.01002+[0,.6928,.0479]).astype('f4'),N=T.astype('f4'))

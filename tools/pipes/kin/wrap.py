"""Bind any surface (a real scan, clothes, hair) to a SOMA body and carry it through motion.
Each scan vertex keeps an offset in the local frame of its K nearest body vertices whose
normals agree, so it inherits skeleton motion AND the body model's pose corrections."""
import numpy as np
from scipy.spatial import cKDTree
def vnormals(V,F):
    n=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3): np.add.at(n,F[:,k],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def frames(V,F,N=None):
    N=vnormals(V,F) if N is None else N
    # tangent from first edge per vertex
    T=np.zeros_like(V); e=V[F[:,1]]-V[F[:,0]]
    np.add.at(T,F[:,0],e); np.add.at(T,F[:,1],e); np.add.at(T,F[:,2],e)
    T=T-(T*N).sum(1,keepdims=True)*N; T/=np.linalg.norm(T,axis=1,keepdims=True)+1e-12
    B=np.cross(N,T); return np.stack([T,B,N],2)  # (V,3,3) columns
def bind(Vb,Fb,Vs,Fs,K=6,cand=24):
    Nb=vnormals(Vb,Fb); Ns=vnormals(Vs,Fs)
    d,idx=cKDTree(Vb).query(Vs,cand)
    agree=(Nb[idx]*Ns[:,None,:]).sum(2)>0.2
    score=np.where(agree,d,d+1.0)            # prefer normal-agreeing verts
    o=np.argsort(score,1)[:,:K]; idx=np.take_along_axis(idx,o,1); dd=np.take_along_axis(score,o,1)
    w=1.0/(dd+1e-3); w/=w.sum(1,keepdims=True)
    R=frames(Vb,Fb,Nb)
    base=(Vb[idx]*w[...,None]).sum(1)
    Rm=(R[idx]*w[...,None,None]).sum(1)
    off=np.einsum('vji,vj->vi',Rm,Vs-base)    # world -> local
    return dict(idx=idx,w=w,off=off)
def deform(b,Vb,Fb):
    R=frames(Vb,Fb); idx,w=b['idx'],b['w']
    base=(Vb[idx]*w[...,None]).sum(1); Rm=(R[idx]*w[...,None,None]).sum(1)
    return base+np.einsum('vij,vj->vi',Rm,b['off'])

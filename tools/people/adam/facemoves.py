# the face movements of scanned people (Meta MHR, Apache 2.0) laid on her own face: 478 marks on both heads say which point is which
import numpy as np,os
SM=float(os.environ.get('SM','.75'))
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
import bpy
from mathutils.bvhtree import BVHTree
# 0 1 brows down, 22 23 inner brow up, 66 67 outer brow up, 4 5 cheek up, 32 33 corner of the mouth pulled, 10 11 dimple, 28 29 lids tight
MIX={'frown':{0:1.15,1:1.15},'worry':{22:1.1,23:1.1,0:.45,1:.45},'brow_up_L':{22:.95,66:1.},'brow_up_R':{23:.95,67:1.},
 'squint_L':{28:1.1,4:.30},'squint_R':{29:1.1,5:.30},'cheek_L':{4:1.15},'cheek_R':{5:1.15},'smile':{32:SM,33:SM},'sneer':{60:.8,61:.8},'press':{48:1.6,49:1.6,8:.3,10:.3,11:.3}}
def moves(P,marks,src='/tmp/mhr_adam/'):
    """P: points of her face, marks: the 478 marks on it. Gives for each name how far every point goes, m"""
    z=np.load(src+'expr.npz'); V=z['V']/100.; D=z['D']/100.; F=z['F']; l=np.load(src+'l3.npy'); ok=~np.isnan(marks[:,0])&~np.isnan(l[:,0]); a,b=marks[ok],l[ok]
    # marks that landed beside their place (edge of the cheek, the nostrils) pull nothing along
    f=RBFInterpolator(a,b,smoothing=3e-5,kernel='thin_plate_spline',degree=1); e=np.linalg.norm(f(a)-b,axis=1); k=e<np.percentile(e,95); f=RBFInterpolator(a[k],b[k],smoothing=2e-6,kernel='thin_plate_spline',degree=1)
    near=cKDTree(a).query(P)[0]; w=1-np.clip((near-.018)/.022,0,1); w=w*w*(3-2*w); use=np.where(w>0)[0]; X=f(P[use]); size=np.linalg.norm(a[k]-a[k].mean(0),axis=1).mean()/np.linalg.norm(b[k]-b[k].mean(0),axis=1).mean()
    B=BVHTree.FromPolygons(V.tolist(),F.tolist()); out={n:np.zeros((len(P),3)) for n in MIX}; T={n:sum(c*D[i] for i,c in m.items()) for n,m in MIX.items()}; far=[]
    for u,x in zip(use,X):
        c,_,i,d=B.find_nearest(x.tolist()); far.append(d); t=V[F[i]]; g=np.linalg.lstsq(np.c_[t[0]-t[2],t[1]-t[2]],np.array(c)-t[2],rcond=None)[0]; g=np.r_[g,1-g.sum()]; s=w[u]*(1-np.clip((d-.006)/.006,0,1))*size
        for n in MIX: out[n][u]=(g[:,None]*T[n][F[i]]).sum(0)*s
    print('face moves: size',round(size,3),'points',len(use),'marks off mm',(np.percentile(e,[50,95])*1000).round(1),'beside the scan mm',(np.percentile(far,[50,90])*1000).round(1),{n:round(np.linalg.norm(o,axis=1).max()*1000,1) for n,o in out.items()}); return out

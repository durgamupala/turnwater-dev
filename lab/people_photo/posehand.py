import json,numpy as np
P=json.load(open('shots/p/pose.json')); sk=np.load('skel.npz'); nm=list(sk['names']); par=sk['parent']; M=sk['M']; B=np.load('hands.npz')['Bind']
W={n:np.array(m).reshape(4,4).T for n,m in P.items()}
def r(A,B): return A[:3,:3].T@B[:3,:3]
np.set_printoptions(precision=2,suppress=True)
from scipy.spatial.transform import Rotation as R
n_=lambda A:A[:3,:3]/np.linalg.norm(A[:3,:3],axis=0)
for f in('thumb','index','middle','ring','pinky'):
  for k in(1,2,3):
    n=f'{f}_0{k}_l'; i=nm.index(n); p=nm[par[i]]; Lp=n_(W[p]).T@n_(W[n]); Lr=n_(M[par[i]]).T@n_(M[i]); Lb=n_(B[par[i]]).T@n_(B[i])
    print(n,p,'pose vs game rest',R.from_matrix(Lr.T@Lp).as_rotvec(degrees=True).round(0),'pose vs my bind',R.from_matrix(Lb.T@Lp).as_rotvec(degrees=True).round(0))

# relax.py IN.npz OUT.npz : chooses how the finger bones sit in the hand, so that the game's own standing hand gives natural bends about the real knuckles
import sys,json,numpy as np; from scipy.spatial.transform import Rotation as R
nr=lambda v:v/np.linalg.norm(v); P=json.load(open('shots/p/pose.json')); nm=list(np.load('skel.npz')['names']); ix={a:i for i,a in enumerate(nm)}; d=dict(np.load(sys.argv[1])); B=d['Bind'].copy(); G=B.copy()
Wr={n:(lambda A:A/np.linalg.norm(A,axis=0))(np.array(m).reshape(4,4).T[:3,:3]) for n,m in P.items()}
FL={'thumb':(8,12,10),'index':(14,22,12),'middle':(18,27,15),'ring':(22,30,16),'pinky':(25,32,17)}; pose=np.tile(np.eye(4),(len(nm),1,1)); LAT={'thumb':0,'index':1.5,'middle':0,'ring':-1.5,'pinky':-3}
for s in 'lr':
    J=lambda a:B[ix[a+'_'+s]][:3,3].copy(); H=J('hand'); y=nr(J('middle_01')-H); t=J('index_01')-J('pinky_01'); t=nr(t-y*(t@y)); palm=np.cross(t,y) if s=='r' else np.cross(y,t); S0=Wr['hand_'+s]@np.linalg.inv(B[ix['hand_'+s]][:3,:3]/np.linalg.norm(B[ix['hand_'+s]][:3,:3],axis=0))
    for f,A in FL.items():
        S=S0.copy(); 
        for k in(1,2,3):
            i=ix[f'{f}_0{k}_{s}']; a=J(f'{f}_0{k}'); b=J(f'{f}_0{k+1}' if k<3 else f'{f}_04_leaf'); u=nr(b-a)
            if f=='thumb': ax=nr(np.cross(u,nr(palm*.75-t*.65))) ;                     # the thumb closes across the palm, not straight down
            else: ax=nr(np.cross(u,palm))
            Rk=R.from_rotvec(np.radians(A[k-1])*ax).as_matrix()
            if k==1 and LAT[f]: Rk=Rk@R.from_rotvec(np.radians(LAT[f])*palm*(1 if s=='r' else -1)*0).as_matrix()
            S=S@Rk if k==1 else S@Rk; i_=np.linalg.inv(S)@Wr[f'{f}_0{k}_{s}']; B[i][:3,:3]=i_*np.linalg.norm(G[i][:3,:3],axis=0); x=i_[:,0]; print(s,f,k,'axis off',np.degrees(np.arccos(np.clip(x@ax,-1,1))).round(0),'moved',np.degrees(np.arccos(np.clip((np.trace(i_.T@(G[i][:3,:3]/np.linalg.norm(G[i][:3,:3],axis=0)))-1)/2,-1,1))).round(0)) if s=='l' else 0
        leaf=ix[f'{f}_04_leaf_{s}']; B[leaf][:3,:3]=B[ix[f'{f}_03_{s}']][:3,:3]
d['Bind']=B; np.savez(sys.argv[2],**d)

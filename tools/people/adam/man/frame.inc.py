# bind.py EX.npz OUT.glb NODES.json : her pieces on the hero's 74 bones (same names, order, parents, directions), with her own joint places
import sys,json,io,cv2,numpy as np; sys.path.insert(0,'/home/user/adam/rc'); from glb import write; from scipy.spatial.transform import Rotation as R; from scipy.spatial import cKDTree
d=dict(np.load('/home/user/adam/ex.npz')); sk=np.load('/home/user/adam/rc/skel.npz'); nm=[str(x) for x in sk['names']]; par=[int(x) for x in sk['parent']]; ix={a:i for i,a in enumerate(nm)}; H0=sk['M']; nr=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
bn=[str(x) for x in d['bn']]; S=HEIGHT/(d['body|V'][d['body|grp|HelperGeometry']<.01][:,1].max()-d['shoes04|V'][:,1].min()); y0=d['shoes04|V'][:,1].min(); sc=lambda V:(V-[0,y0,0])*S; print('scale',S)
ren={'root':'Root','Head':'head'}; bh=sc(d['bh']); bt=sc(d['bt']); J=np.zeros((74,3)); got=np.zeros(74,bool)
for i,a in enumerate(nm):
    b=ren.get(a,a)
    if b in bn: J[i]=bh[bn.index(b)]; got[i]=True
    elif '_04_leaf' in a: J[i]=bt[bn.index(a.replace('_04_leaf','_03'))]; got[i]=True
    elif 'ball_leaf' in a: J[i]=bt[bn.index(a.replace('ball_leaf','ball'))]; got[i]=True
J[0]=0
# frames: a bone keeps the hero's direction, turned by as much as her limb hangs away from his T pose
B=np.tile(np.eye(4),(74,1,1)); B[:,:3,:3]=H0[:,:3,:3]
def turn(a,b): a,b=nr(a),nr(b); return R.from_rotvec(np.cross(a,b)/max(1e-9,np.linalg.norm(np.cross(a,b)))*np.arccos(np.clip(a@b,-1,1))).as_matrix()
P=json.load(open('/home/user/adam/rc/pose.json')); Wr={n:(lambda A:A/np.linalg.norm(A,axis=0))(np.array(m).reshape(4,4).T[:3,:3]) for n,m in P.items() if n in ix}
FL={'thumb':(6,8,8),'index':(6,14,8),'middle':(10,18,10),'ring':(14,20,11),'pinky':(16,22,12)}
for s in 'lr':
    X=np.array([1. if s=='l' else -1.,0,0]); j=lambda a:J[ix[a+'_'+s]]
    Tu=turn(X,j('lowerarm')-j('upperarm')); Tl=turn(Tu@X,j('hand')-j('lowerarm'))@Tu
    y=nr(j('middle_01')-j('hand')); t=j('index_01')-j('pinky_01'); t=nr(t-y*(t@y)); palm=np.cross(t,y) if s=='r' else np.cross(y,t)
    # hand: in the T pose fingers go along X, the palm looks down, the first finger's side ahead
    T0=np.stack([X,np.array([0,0,1.]),np.array([0,-1.,0])],1); Th=np.stack([y,t,palm],1)@T0.T; assert np.linalg.det(Th)>0
    f=nr(j('hand')-j('lowerarm')); q=R.from_matrix(Th@Tl.T).as_rotvec()@f; Tl=R.from_rotvec(f*q*.5).as_matrix()@Tl; print(s,'roll of the hand beside the arm',np.degrees(q).round(0))
    for a,T in(('upperarm',Tu),('lowerarm',Tl),('hand',Th)): B[ix[a+'_'+s],:3,:3]=T@H0[ix[a+'_'+s],:3,:3]
    J[ix['hand_%s_attach'%s]]=j('hand')+y*.07+palm*.02; B[ix['hand_%s_attach'%s],:3,:3]=Th@H0[ix['hand_%s_attach'%s],:3,:3]; got[ix['hand_%s_attach'%s]]=True
    S0=Wr['hand_'+s]@B[ix['hand_'+s],:3,:3].T
    for f_,A in FL.items():
        Sx=S0.copy()
        for k in(1,2,3):
            i=ix[f'{f_}_0{k}_{s}']; a=J[i]; b=j(f'{f_}_0{k+1}' if k<3 else f'{f_}_04_leaf'); u=nr(b-a); ax=nr(np.cross(u,nr(palm*.75-t*.65) if f_=='thumb' else palm)); Sx=Sx@R.from_rotvec(np.radians(A[k-1])*ax).as_matrix(); B[i,:3,:3]=np.linalg.inv(Sx)@Wr[f'{f_}_0{k}_{s}']
        B[ix[f'{f_}_04_leaf_{s}'],:3,:3]=B[ix[f'{f_}_03_{s}'],:3,:3]
B[:,:3,3]=J
for i in range(74):
    if not got[i]: p=par[i]; B[i,:3,3]=B[p,:3,3]+(H0[i,:3,3]-H0[p,:3,3])*.93; print('bone she has no use for',nm[i])
# ---- pieces

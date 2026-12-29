import sys
from bones import *
exec(open('shapes.py').read().split("JOBS={}")[0].split("from bones import *")[1])
sh=np.load('shapes.npz'); it=[]
def row(cl,v,roll,name,cl2,az,k):
    global it
    base,e=solve('clavicle_l',R.from_euler('z',cl,degrees=True),[40,41,42]); p,e=solve('upperarm_l',R.from_rotvec(nr(v)*np.radians(roll))*arm_goal(nr(v)),ARM,base); x,lb,M_,Dd,Vp,sk=target(p)
    b2,e=solve('clavicle_l',R.from_euler('z',cl2,degrees=True),[40,41,42]); p2,e=solve('upperarm_l',arm_goal(nr(v)),ARM,b2); D2=target(p2)[3]; y,_=skin(D2,d=sh[name].astype(float)); y0,_=skin(D2)
    for q,(P,t,c) in enumerate(((Vp,None,None),(x,T,C),(y0,T,C),(y,T,C))): it.append(dict(save(P,f'/tmp/vw/r{k}{q}.bin',*([t,c] if t is not None else [])),az=az,el=5,d=1.4,at=[.1,1.38,0]))
row(-3,swing('side',4),0,'shoulder_l_down',-6,0,0); row(-3,swing('side',4),0,'shoulder_l_down',-6,180,1); row(21,swing('fwd',165),-20,'shoulder_l_fwd_165',20,200,2); row(21,swing('fwd',165),-20,'shoulder_l_fwd_165',20,90,3); row(15,swing('fwd',130),-20,'shoulder_l_fwd_130',15,200,4); row(10,swing('fwd',90),-15,'shoulder_l_fwd_90',10,30,5)
sheet(it,'/tmp/vw/t6.jpg',8,280,300)

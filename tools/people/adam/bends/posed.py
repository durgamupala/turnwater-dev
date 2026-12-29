# posed.py OUT.jpg : him in a dozen bends of the scan model's own angles, skin with helper bones plus shapes, painted as trousers and shirt
from bones import *
import sys; S_=np.load('/tmp/mhr_adam/shapes.npz'); Z=np.load('/tmp/mhr_adam/suit2.npz'); C=Z['C']; mir=cKDTree(V).query(V*[-1,1,1])[1]; D_=np.pi/180
def P_(**k): p=np.zeros(136); [p.__setitem__(int(a[1:]),v*D_) for a,v in k.items()]; return p
its=[]
def show(n,p,sh,at,d,azs,el=5):
    x,lb,M,Dd,Vp,sk=target(p); y,_=skin(Dd,d=sum((S_[s]*w for s,w in sh.items()),0*V)); m=save(y,f'/tmp/vwa/p_{n}.bin',T,C); G,X=rig(Dd); its.extend(dict(m,az=a,d=d,at=X[ix[at]].tolist() if at else [0,.95,0],el=el) for a in azs)
show('knee90',P_(p62=90),{'knee_l_96':1},'calf_l',1.5,(90,45,180)); show('knee133',P_(p62=133),{'knee_l_139':1},'calf_l',1.5,(90,20,150))
show('elb45',P_(p46=45),{'elbow_l_92':1},'lowerarm_l',1.1,(90,30,200)); show('elb90',P_(p46=90),{'elbow_l_137':1},'lowerarm_l',1.1,(90,30,200))
for n in('side_90','side_130','side_165','fwd_90'): 
    w,g=n.split('_'); import shapes as SH; q=SH.JOBS['shoulder_l_'+n][0]; show(n,q,{'shoulder_l_'+n:1},'upperarm_l',1.7,(0,45,180))
for n in('fwd_80','fwd_115'): show('h'+n,SH.JOBS['hip_l_'+n][0],{'hip_l_'+n:1},'thigh_l',1.9,(90,30,150))
show('bow',SH.JOBS['waist_fwd_80'][0],{'waist_fwd_80':1},'spine_02',2.2,(90,0,180)); show('stand',np.zeros(136),{},None,4,(0,90,180))
sheet(its,sys.argv[1],6,300,300)

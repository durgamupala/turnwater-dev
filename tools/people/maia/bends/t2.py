from xf import *
import time; it=[]
for n,dp,at,az,d in((62,45,'calf_l',90,1.3),(62,90,'calf_l',90,1.3),(62,140,'calf_l',90,1.3),(46,-60,'lowerarm_l',60,1.),(46,-110,'lowerarm_l',60,1.),(61,-90,'thigh_l',90,1.8)):
    t=time.time(); p=np.zeros(136); p[n]=dp*D; x,lb,M_,Dd,Vp,sk=target(p); old,_=skin(Dd,W=np.c_[W0,np.zeros((n0,18))]); d_=unskin(x,lb,M_); print(n,dp,round(time.time()-t,1),'shape most mm',(np.linalg.norm(d_,axis=1).max()*1000).round())
    G,X=rig(Dd); c=X[ix[at]].tolist()
    for r,(k,m) in enumerate((('old',old),('help',lb),('new',x))): it.append((r,dict(save(m,f'/tmp/vw/{k}{n}{dp}.bin',T,C),az=az,d=d,at=c)))
sheet([b for a,b in sorted(it,key=lambda q:q[0])],'/tmp/vw/t2.jpg',6,360,400)

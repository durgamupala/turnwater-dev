from xf import *
it=[]
for n,dp,at,az,d,el in((62,90,'calf_l',90,1.0,5),(62,90,'calf_l',45,1.0,5),(62,90,'calf_l',0,1.0,20),(62,130,'calf_l',90,1.0,5),(62,130,'calf_l',30,1.0,20),(46,-90,'lowerarm_l',90,.8,5),(46,-90,'lowerarm_l',160,.8,5)):
    p=np.zeros(136); p[n]=dp*D; x,lb,M_,Dd,Vp,sk=target(p); G,X=rig(Dd); c=X[ix[at]].tolist(); j=(sk[MJ[at],:3]/100).tolist()
    it.append((0,dict(save(Vp,f'/tmp/vw/M{n}{dp}.bin'),az=az,el=el,d=d,at=j))); it.append((1,dict(save(x,f'/tmp/vw/N{n}{dp}.bin',T,C),az=az,el=el,d=d,at=c)))
sheet([b for a,b in sorted(it,key=lambda q:q[0])],'/tmp/vw/t3.jpg',7,340,380)

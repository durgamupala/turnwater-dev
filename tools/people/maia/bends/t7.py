from bones import *
src=open('shapes.py').read(); exec(src.split("JOBS={}")[0].split("from bones import *")[1])
it=[]
for i,(w,g,cl,roll,az) in enumerate((('side',165,33,-60,0),('side',165,33,-60,180),('side',165,33,-100,0),('side',165,45,-60,0),('side',165,45,-60,180),('fwd',165,25,-60,90),('side',90,16,-20,0),('side',90,16,-60,0))):
    base,e=solve('clavicle_l',R.from_euler('z',cl,degrees=True),[40,41,42]); v=nr(swing(w,g)); p,e2=solve('upperarm_l',R.from_rotvec(v*np.radians(roll))*arm_goal(v),ARM,base); x,lb,M_,Dd,Vp,sk=target(p,shoulder=True); x2=relax(x,Jn[ix['upperarm_l']]+[-.01,-.045,0],.06,.11,30)
    for q,(P,t,c) in enumerate(((Vp,None,None),(x2,T,C))): it.append((q,i,dict(save(P,f'/tmp/vw/z{i}{q}.bin',*([t,c] if t is not None else [])),az=az,el=5,d=1.4,at=[.1,1.42,0])))
sheet([b for a,_,b in sorted(it,key=lambda q:q[:2])],'/tmp/vw/t7.jpg',8,280,340)

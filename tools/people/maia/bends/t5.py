import sys; sys.argv=['x']
from bones import *
exec(open('shapes.py').read().split("JOBS={}")[0].split("from bones import *")[1])
it=[]
def go(v,cl,roll):
    base,e=solve('clavicle_l',R.from_euler('z',cl,degrees=True),[40,41,42]); v=nr(np.array(v,float)); p,e=solve('upperarm_l',R.from_rotvec(v*np.radians(roll))*arm_goal(v),ARM,base); x,lb,M_,Dd,Vp,sk=target(p); print(v.round(2),roll,cl,'err',round(e,1)); return x,Vp,Dd,e
for i,(v,cl) in enumerate(((swing('side',165),34),(swing('fwd',165),32),(swing('fwd',90),8),(swing('side',90),14))):
    for r in(-90,-45,0,45,90):
        x,Vp,Dd,e=go(v,cl,r); it.append((2*i,dict(save(Vp,f'/tmp/vw/a{i}{r}.bin'),az=20,el=8,d=1.5,at=[.12,1.4,0]))); it.append((2*i+1,dict(save(x,f'/tmp/vw/b{i}{r}.bin',T,C),az=200,el=8,d=1.5,at=[.12,1.4,0])))
sheet([b for a,b in sorted(it,key=lambda q:q[0])],'/tmp/vw/t5.jpg',10,230,300)

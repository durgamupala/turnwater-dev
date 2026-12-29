import shapes as S
from shapes import *
z=np.load('shapes.npz'); it=[]
add=lambda y,n,c,az:it.append(dict(save(y,f'/tmp/vw/{n}.bin',T,C),az=az,el=3,d=.45,at=list(map(float,c))))
c=Jn[ix['upperarm_l']]+[-.02,-.06,.05]
add(V,'q0',c,60);add(V,'q0',c,20)
for n in('shoulder_l_side_90','shoulder_l_side_110'):
    p,ex=JOBS[n]; Dd=turns(mrun(p)[1]); y=skin(Dd,d=z[n].astype(float))[0]; add(y,n,c+[0,.03,0],60); add(y,n,c+[0,.03,0],20)
sheet(it,'/tmp/vw/e6.jpg',2,480,480)

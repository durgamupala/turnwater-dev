import shapes as S
from shapes import *
z=np.load('shapes.npz'); it=[]
def add(y,n,c,az): it.append(dict(save(y,f'/tmp/vw/{n}.bin',T,C),az=az,el=5,d=.6,at=list(map(float,c))))
for n in('shoulder_l_side_148','shoulder_l_side_165','shoulder_l_fwd_165'):
    p,ex=JOBS[n]; x,lb,M_,Dd,Vp,sk=target(p,shoulder=True); X=rig(Dd)[1]; c=X[ix['upperarm_l']]+[-.03,.05,0]; y=skin(Dd,d=z[n].astype(float))[0]; Vq=Vp-0
    add(x,n+'x',c,0); add(y,n+'y',c,0); add(y,n+'y',c,180)
sheet(it,'/tmp/vw/e8.jpg',3,420,420)

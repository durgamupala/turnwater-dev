from bones import *
s=np.load('shapes.npz'); K=JN['elbow','l']; it=[]
c=K.K
def add(y,n,cc): 
    for az in(20,60,200): it.append(dict(save(y,f'/tmp/vw/{n}.bin',T,C),az=az,el=5,d=.45,at=list(map(float,cc))))
add(V,'e_made',c)
p=np.zeros(136);p[46]=-36*D
x,lb,M_,Dd,Vp,sk=target(p); X=rig(Dd)[1]; add(lb,'e_skin',X[K.lo])
add(skin(Dd,d=s['elbow_l_0'].astype(float))[0],'e_shape',X[K.lo])
sheet(it,'/tmp/vw/e1.jpg',3,420,420)

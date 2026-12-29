from bones import *
for g in(-44,-36,0,45,90):
    p=np.zeros(136);p[46]=g*D; Dd=turns(mrun(p)[1]); G,X=rig(Dd); rv=R.from_matrix(G[ix['upperarm_l']].T@G[ix['lowerarm_l']]).as_rotvec(degrees=True); print('mhr',g,rv.round(1),'about limb',(rv@JN['elbow','l'].u2).round(1))

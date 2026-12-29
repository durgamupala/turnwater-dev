from shapes import *
for g in(90,145):
    p,ex=JOBS[f'knee_l_{g}']; x,lb,M_,Dd,Vp,sk=target(p); G,X=rig(Dd); r=lambda a,b:R.from_matrix(G[ix[a]].T@G[ix[b]]).as_rotvec(degrees=True).round(1)
    print(g,'calf in thigh',r('thigh_l','calf_l'),'G thigh',R.from_matrix(G[ix['thigh_l']]).as_rotvec(degrees=True).round(1),'calf',R.from_matrix(G[ix['calf_l']]).as_rotvec(degrees=True).round(1))

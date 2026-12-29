import shapes as S
from bones import *
a_=lambda X,a,b,c:np.degrees(np.arccos(np.clip(nr(X[ix[b]]-X[ix[a]])@nr(X[ix[c]]-X[ix[b]]),-1,1))).round(1)
for n,(p,e) in S.JOBS.items():
    Dd=turns(mrun(p)[1]); G,X=rig(Dd); print(n,'knee',a_(X,'thigh_l','calf_l','foot_l'),'elbow',a_(X,'upperarm_l','lowerarm_l','hand_l'),'thigh',nr(X[ix['calf_l']]-X[ix['thigh_l']]).round(2),'arm',nr(X[ix['lowerarm_l']]-X[ix['upperarm_l']]).round(2),'shin',nr(X[ix['foot_l']]-X[ix['calf_l']]).round(2),'foot',nr(X[ix['ball_l']]-X[ix['foot_l']]).round(2),'trunk',nr(X[ix['neck_01']]-X[ix['pelvis']]).round(2),'shoulders',nr(X[ix['upperarm_l']]-X[ix['upperarm_r']]).round(2))

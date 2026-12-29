from bones import *
for g in(-90,-45,-39,0,20,39):
    p=np.zeros(136);p[46]=g*D; Dd=turns(mrun(p)[1]); G,X=rig(Dd); a=X[ix['lowerarm_l']]-X[ix['upperarm_l']]; b=X[ix['hand_l']]-X[ix['lowerarm_l']]; print(g,'angle',np.degrees(np.arccos(nr(a)@nr(b))).round(1),'hand rel',b.round(3))

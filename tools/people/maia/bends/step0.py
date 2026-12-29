import os; os.environ['SIZE']='1.70'
from rig import *
g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); V=sc(d['body|V']); Q=d['body|Q']; Q=Q[g[Q].all(1)]; u=np.unique(Q); r=np.zeros(len(V),int); r[u]=np.arange(len(u)); W=full(d['body|W'][u])
s=dict(V=V[u],Vh=V[u],Q=r[Q],W=W,B=B,names=np.array(nm),parent=np.array(par),src=u,C=np.full((len(u),3),.3)); np.savez('/home/user/maia/suit.npz',**s); np.savez('/tmp/mhrm/suit2.npz',**s); print(len(u),len(Q),V[u].min(0),V[u].max(0)); print([(a,J[i].round(3).tolist()) for i,a in enumerate(nm) if a in('pelvis','thigh_l','calf_l','foot_l','spine_02','upperarm_l','lowerarm_l','hand_l','neck_01','Head')])
z=np.load('/home/user/bends_src/suit2.npz'); print('hers',z['V'].shape,[(a,z['B'][list(z['names']).index(a)][:3,3].round(3).tolist()) for a in('pelvis','thigh_l','calf_l','foot_l','spine_02','upperarm_l','lowerarm_l','hand_l','neck_01','Head')])

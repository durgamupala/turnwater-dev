import sys; sys.path[:0]=['/tmp/mhr_adam','/home/user/adam/bends']
from mhr import *
z=np.load('/home/user/adam/man/raw.npz'); s=np.load('/tmp/mhr_adam/suit2.npz'); V=s['V']; Q=s['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]
b=np.load('/home/user/adam/man/boot.npz')
Vs=[V];Ts=[T];Cs=[np.tile([.45,.28,.2],(len(V),1))]; n=len(V)
for g,c in(('pants',(.06,.06,.075)),('shirt',(.62,.58,.5)),('apron',(.18,.08,.04))): q=z[g+'_Q']; X=z[g+'_V']; Vs.append(X); Ts.append(np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]+n); n+=len(X); Cs.append(np.tile(c,(len(X),1)))
m=save(np.concatenate(Vs),'/tmp/vwa/raw.bin',np.concatenate(Ts),np.concatenate(Cs)); sheet([dict(m,az=a,el=5,d=3.9,at=[0,.88,0]) for a in(0,45,90,180)],'/tmp/vwa/raw.jpg',4,420,800)

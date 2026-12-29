import sys; sys.path[:0]=['/tmp/mhr_adam','/home/user/adam/bends']
from mhr import *
z=np.load('/home/user/adam/man/cloth_t.npz'); s=np.load('/tmp/mhr_adam/suit2.npz'); V=s['V']; Q=s['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; C=np.tile([.45,.28,.2],(len(V),1))
COL=dict(pants=(.06,.06,.075),shirt=(.62,.58,.5),apron=(.18,.08,.04)); W_=s['W']; n_=[str(a) for a in s['names']]; lim=W_[:,[i for i,a in enumerate(n_) if a[:-2] in('lowerarm','hand') or a[:4] in('inde','midd','ring','pink','thum')]].sum(1); C[(V[:,1]<1.46)&(lim<.5)]=[.30,.33,.36]
def pack(y,xs,n):
    Vs=[y];Ts=[T];Cs=[C];k=len(y)
    for g,X in xs.items(): q=z[g+'_q']; Vs.append(X); Ts.append(np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]+k); k+=len(X); Cs.append(np.tile(COL[g],(len(X),1)))
    return save(np.concatenate(Vs),f'/tmp/vwa/tc_{n}.bin',np.concatenate(Ts),np.concatenate(Cs))
it=[]; at=dict(hip=(0,.85,.1),knee=(0,.6,0),waist=(0,1.0,.15),elbow=(.3,1.2,.1),shoulder=(.1,1.25,0))
if 'rest' in sys.argv: m=pack(V,{g:z[g+'_V'] for g in COL},'rest'); it+=[dict(m,az=a,el=5,d=2.6,at=[0,.8,0]) for a in(0,45,90,180)]
for key in [k[5:] for k in z.files if k.startswith('body_')]:
    xs={g:(z[g+'_P'][list(z[g+'_names']).index(key)]) for g in COL if g+'_P' in z.files and key in list(z[g+'_names'])}; m=pack(z['body_'+key],xs,key); print(key,list(xs)); it+=[dict(m,az=a,el=8,d=2.1,at=list(at[key.split('_')[0]])) for a in(0,45,90,180)]
sheet(it,'/tmp/vwa/tc.jpg',4,440,440)

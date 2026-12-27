import numpy as np,json
J=json.load(open('meta.json')); A=json.load(open('uv.json')); Z=np.load('uv.npz'); I=np.fromfile('I.bin','<u4'); io=0; src={}
for m in J['meta']: src[m['i']]=I[io:io+m['ni']]; io+=m['ni']
v=i=t=0; b=b''; rows=[]
for r in A['m']:
    vm=Z['vm'][v:v+r['nv']].astype('u4'); uv=Z['uv'][v:v+r['nv']]; ix=Z['ix'][i:i+r['ni']].astype('u4'); nt=r['ni0']//3; use=Z['use'][t:t+nt]; v+=r['nv']; i+=r['ni']; t+=nt
    o=src[r['i']].reshape(-1,3)[~use]                     # faces nobody sees from this room keep the old light
    if len(o): u,inv=np.unique(o,return_inverse=True); ix=np.r_[ix,inv.ravel().astype('u4')+len(vm)]; vm=np.r_[vm,u.astype('u4')]; uv=np.r_[uv,np.zeros((len(u),2),'f4')]
    q=np.clip(np.round(uv*65535),0,65535).astype('<u2'); q[:len(uv)-(len(u) if len(o) else 0)]=np.maximum(q[:len(uv)-(len(u) if len(o) else 0)],1)
    b+=vm.astype('<u4').tobytes()+q.tobytes()+ix.astype('<u4').tobytes(); rows.append(dict(r,nv=len(vm),ni=len(ix)))
import os; D='/tmp/ptb/game/public/next/home/laid/'; os.makedirs(D,exist_ok=True); open(D+'places.bin','wb').write(b); json.dump(rows,open(D+'places.json','w')); print(len(b)/1e6,'MB')

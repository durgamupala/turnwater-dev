"""how high the kneeling knee, its toes and the front sole are over the stones, cm"""
import struct,json,sys,numpy as np
from fit import B
DIR='/home/user/turnwater-dev/game/public/next';NM={v:k for k,v in B.items()}
d=open(sys.argv[1],'rb').read();n=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+n]);a=np.frombuffer(d[4+n:],'<f2').reshape(-1,25,3,4).astype(float)
for m in 'abc':
    d=open(f'{DIR}/film_{m}.bin','rb').read();n=struct.unpack('<I',d[:4])[0];g=json.loads(d[4:4+n])[0];b=d[4+n:];v=g['verts'];P=np.c_[np.frombuffer(b,'<f4',v*3,g['P']).reshape(-1,3),np.ones(v)];Q=np.frombuffer(b,'u1',v*4,g['B']).reshape(-1,4);ok=Q[:,3]==0;P,Q=P[ok],Q[ok];w=Q[:,2]/255
    knee=(P[:,0]<0)&(P[:,0]>-.3)&(P[:,1]>.42)&(P[:,1]<.66)&np.isin(Q[:,0],[B['thigh_r'],B['calf_r']]);toe=Q[:,0]==B['ball_r'];fr=np.isin(Q[:,0],[B['foot_l'],B['ball_l']])
    for c in('LowA','LowB','LowLoad'):
        i=h['clips'][c];r=a[i['at']:i['at']+i['n']];y=np.einsum('fvk,vk->fv',r[:,Q[:,0],1],P)*w+np.einsum('fvk,vk->fv',r[:,Q[:,1],1],P)*(1-w);print(m,c,*[f'{q} {100*y[:,s].min(1).min():.1f}..{100*y[:,s].min(1).max():.1f}' for q,s in(('knee',knee),('toe',toe),('front',fr))],sep='  ')

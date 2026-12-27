import bpy,sys,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
J=json.load(open('/tmp/w10/meta.json')); P=np.fromfile('/tmp/w10/P.bin','<f4').reshape(-1,3); I=np.fromfile('/tmp/w10/I.bin','<u4'); vo=io=0
b=open('/tmp/ptb/game/public/next/home/table/table.bin','rb').read(); n=np.frombuffer(b[:4],'<u4')[0]; H=json.loads(b[4:4+n]); o=4+n
def part(k): e=next(p for p in H['parts'] if p['name']==k); p=np.frombuffer(b,'<f4',e['nv']*3,o+e['at'][0]).reshape(-1,3); return p,np.frombuffer(b,'<u2',e['ni'],o+e['at'][-1]).reshape(-1,3)
C={k:part(k) for k in ('cloth','things')}; bv=lambda p,t:BVHTree.FromPolygons([V(x) for x in p.tolist()],t.tolist())
for m in J['meta']:
    p=P[vo:vo+m['nv']]; t=I[io:io+m['ni']].reshape(-1,3); vo+=m['nv']; io+=m['ni']; q=p[t].reshape(-1,3)
    if not len(q): continue
    a,c=q.min(0),q.max(0)
    if a[0]>-3.3 and c[0]<-1.1 and a[2]>-.1 and c[2]<2.1 and .6<c[1]<1.1 and a[1]<.1:
        if m['i']==541: np.save('/tmp/w12/dtable.npy',q.reshape(-1,3,3))
        for k,(cp,ct) in C.items():
            ov=bv(cp,ct).overlap(bv(p,t.astype(int))); T=np.unique([x[0] for x in ov]) if ov else []
            print(m['i'],k,'crossing',len(T),cp[ct[T]].mean(1).round(3)[:14].tolist() if len(T) else '')
ov=bv(*C['cloth']).overlap(bv(*C['things'])); T=np.unique([x[1] for x in ov]) if ov else []; print('things in cloth',len(T),C['things'][0][C['things'][1][T]].mean(1).round(3)[:10].tolist() if len(T) else '')

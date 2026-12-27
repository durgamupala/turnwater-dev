import bpy,sys
import numpy as np,json
from mathutils.bvhtree import BVHTree
from mathutils import Vector as V
J=json.load(open('/tmp/w10/meta.json')); P=np.fromfile('/tmp/w10/P.bin','<f4').reshape(-1,3); I=np.fromfile('/tmp/w10/I.bin','<u4'); vo=io=0
G=np.load(sys.argv[1]); G=np.stack([G[:,0],G[:,2]+.0012,-G[:,1]],1); print('hem',G[:,1].min())
for m in J['meta']:
    p=P[vo:vo+m['nv']]; t=I[io:io+m['ni']].reshape(-1,3); vo+=m['nv']; io+=m['ni']; q=p[t].reshape(-1,3)
    if not len(q): continue
    a,b=q.min(0),q.max(0)
    if a[0]>-3.3 and b[0]<-1.1 and a[2]>-.1 and b[2]<2.1 and .6<b[1]<1.1 and a[1]<.1:
        B=BVHTree.FromPolygons([V(x) for x in q.tolist()],[(3*i,3*i+1,3*i+2) for i in range(len(t))]); W=[]
        for g in G:
            v=0
            for d in (V((1,.01,.02)),V((.03,1,.02)),V((-.02,.03,1))):
                d.normalize(); o=V(g.tolist()); c=0
                while c<60:
                    h=B.ray_cast(o,d)
                    if h[0] is None: break
                    c+=1; o=h[0]+d*1e-5
                v+=c%2
            if v==3: W.append((*g,B.find_nearest(V(g.tolist()))[3]))
        W=np.array(W); print(m['i'],a.round(3),b.round(3),'inside',len(W), W[W[:,3].argsort()[::-1][:4]].round(3).tolist() if len(W) else '')

"""how far each wrist bends, in degrees: a real one stops near 75"""
import struct,json,sys,numpy as np
from fit import B,J
d=open(sys.argv[1],'rb').read();n=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+n]);a=np.frombuffer(d[4+n:],'<f2').reshape(-1,25,3,4).astype(float)
for c in h['clips']:
    i=h['clips'][c];r=a[i['at']:i['at']+i['n']];o=[]
    for s in '_l','_r':
        u=r[:,B['lowerarm'+s],:,:3]@(J['hand'+s]-J['lowerarm'+s]);v=r[:,B['hand'+s],:,:3]@(J['hand'+s]-J['lowerarm'+s]);o.append(np.degrees(np.arccos(np.clip((u*v).sum(1)/np.linalg.norm(u,axis=1)/np.linalg.norm(v,axis=1),-1,1))))
    if max(x.max() for x in o)>75: print(c,'l %d r %d'%(np.median(o[0]),np.median(o[1])),'max %d %d'%(o[0].max(),o[1].max()))

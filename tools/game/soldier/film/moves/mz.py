"""how far before him the muzzle comes, and how high, m"""
import struct,json,sys,numpy as np
d=open(sys.argv[1],'rb').read();n=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+n]);a=np.frombuffer(d[4+n:],'<f2').reshape(-1,25,3,4).astype(float)
for c in sys.argv[2:]:
    i=h['clips'][c];r=a[i['at']:i['at']+i['n'],23];q=np.einsum('fij,j->fi',r,[0,.02,.87,1]);b=np.einsum('fij,j->fi',r,[0,-.03,-.35,1]);print(c,*['x %.2f y %.2f z %.2f'%tuple(q[k]) for k in range(0,len(q),max(1,len(q)//6))],'| butt y %.2f z %.2f'%(b[:,1].min(),b[:,2].min()),sep='  ')

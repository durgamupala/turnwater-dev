"""how deep each man's body goes under the ground, cm, worst over every picture of a movement, and where"""
import struct,json,sys,numpy as np
from fit import B
import os
DIR=os.environ.get('MEN',os.path.dirname(os.environ['ARMY']))
NM={v:k for k,v in B.items()}
d=open(sys.argv[1],'rb').read();n=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+n]);a=np.frombuffer(d[4+n:],'<f2').reshape(-1,25,3,4).astype(float)
for m in 'abc':
    d=open(f'{DIR}/film_{m}.bin','rb').read();n=struct.unpack('<I',d[:4])[0];g=json.loads(d[4:4+n])[0];b=d[4+n:];v=g['verts'];P=np.c_[np.frombuffer(b,'<f4',v*3,g['P']).reshape(-1,3),np.ones(v)];Q=np.frombuffer(b,'u1',v*4,g['B']).reshape(-1,4);ok=Q[:,3]==0;P,Q=P[ok],Q[ok];w=Q[:,2]/255;o=[]
    for c,i in h['clips'].items():
        r=a[i['at']:i['at']+i['n']];y=np.einsum('fvk,vk->fv',r[:,Q[:,0],1],P)*w+np.einsum('fvk,vk->fv',r[:,Q[:,1],1],P)*(1-w);f,k=np.unravel_index(y.argmin(),y.shape)
        e=y[-1];o.append((c,round(100*y.min(),1),NM[Q[k,0]],int(f),'end %.1f %s'%(100*e.min(),NM[Q[e.argmin(),0]]) if c.startswith('Down') else ''))
    print(m,'stand',o[0][1],*[f'{x[0]} {x[1]} {x[2]} f{x[3]} {x[4]}' for x in o if x[1]<-4.5 or x[4]],sep='  ')
    if len(sys.argv)>2:
        for c in('DownFront','DownTurn','DownSit','DownBack'):
            i=h['clips'][c];r=a[i['at']+i['n']-1];y=(r[Q[:,0],1]*P).sum(1)*w+(r[Q[:,1],1]*P).sum(1)*(1-w);print('   ',c,{NM[k]:round(100*y[Q[:,0]==k].min(),1) for k in range(25) if (Q[:,0]==k).any()})

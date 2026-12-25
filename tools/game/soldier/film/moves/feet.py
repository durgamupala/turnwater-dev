"""does a foot that carries him stand still on the ground: metres a second it slides while it is down, per run. python3 feet.py m.bin"""
import struct,json,sys,numpy as np
FILE=sys.argv[1];sys.argv=['x']
from fit import B
import io,contextlib,moves
with contextlib.redirect_stdout(io.StringIO()): moves.aims()
from rig import P0
d=open(FILE,'rb').read();n=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+n]);a=np.frombuffer(d[4+n:],'<f2').reshape(-1,25,3,4).astype(float)
for c,i in h['clips'].items():
    if i['stride']<=0: continue
    r=a[i['at']:i['at']+i['n']];dt=i['dur']/(i['n']-1);print(c,'ground speed %.2f, round %.2f s'%(i['stride'],i['dur']))
    for b in('foot_l','foot_r'):
        q=np.array([m[B[b],:,:3]@(P0[b]+np.array([0,-P0[b][1],.13]))+m[B[b],:,3] for m in r]);v=np.diff(q[:,2])/dt+i['stride'];y=(q[1:,1]+q[:-1,1])/2;w=y<y.min()+.03
        print('  ',b,'low',round(100*y.min(),1),'down for',w.sum(),'of',len(w),'slides',np.round(v[w],1),'all y',np.round(100*q[:,1]).astype(int))

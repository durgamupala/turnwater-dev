"""does a foot that carries him stand still on the ground: for each frame the part that is lower (h = heel, b = ball), its height in cm and how fast it slides in metres a second, per run. python3 feet.py m.bin"""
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
        f=lambda z:np.array([m[B[b],:,:3]@np.array([P0[b][0],0,z])+m[B[b],:,3] for m in r]);h,q=f(-.139),f(P0['ball'+b[4:]][2]);o=[]
        for k in range(len(r)-1):   # whichever of heel and ball is lower bears him
            g=h if h[k:k+2,1].mean()<q[k:k+2,1].mean() else q;y=g[k:k+2,1].mean();o.append(('h' if g is h else 'b')+'%d:%.1f'%(round(100*y),np.hypot(g[k+1,2]-g[k,2]+i['stride']*dt,g[k+1,0]-g[k,0])/dt))
        print('  ',b,' '.join(o))

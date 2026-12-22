# merge.py BASE FITTED OUT clips,.. : take these clips from FITTED, the rest from BASE
import sys;sys.path[:0]=['kit']
from rig import *
b,f,o,cl=sys.argv[1:5];g,B=read_glb(b);h,F=read_glb(f);raw=bytearray(open(b,'rb').read());base=len(raw)-len(B)
def sp(g,a,c):ac=g['accessors'][a['samplers'][c['sampler']]['output']];return g['bufferViews'][ac['bufferView']].get('byteOffset',0)+ac.get('byteOffset',0),ac['count']*(16 if ac['type']=='VEC4' else 12)
H={a['name']:a for a in h['animations']}
for a in g['animations']:
    if a['name'] in cl.split(','):
        for c,d in zip(a['channels'],H[a['name']]['channels']):
            x,l=sp(g,a,c);y,k=sp(h,H[a['name']],d);assert l==k and c['target']==d['target'];raw[base+x:base+x+l]=F[y:y+l]
open(o,'wb').write(raw)

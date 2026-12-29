# rig.py : her bones (the hero's 74, same names and directions) with her own joint places. from rig import *   HEIGHT and EX can be set from outside
import os,sys,json,numpy as np; os.chdir('/home/user/maia'); sys.path.insert(0,'/home/user/maia'); os.environ.setdefault('PERSON','maia')
import person as W1; W1.HEIGHT=float(os.environ.get('SIZE',W1.HEIGHT)); _a=sys.argv; sys.argv=['x',os.environ.get('EX','/home/user/maia/ex_maia.npz'),'x','x']
_s=open('barebind.py').read().split('\n'); _k=[i for i,l in enumerate(_s) if l.startswith('# ---- pieces')][0]; exec('\n'.join(_s[:_k])); sys.argv=_a
def full(W):
    o=np.zeros((len(W),74),'f4')
    for k,b in enumerate(bn): o[:,ix[{'Root':'root','head':'Head'}.get(b,b)]]+=W[:,k]
    return o/np.maximum(o.sum(1,keepdims=True),1e-9)

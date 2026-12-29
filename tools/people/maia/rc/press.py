# press.py IN OUT : the coat gives way under the butt of a rifle, both sides alike (points only)
import sys,numpy as np; d=dict(np.load(sys.argv[1])); V=d['V'].copy(); 
for s in(1,-1):
    w=np.exp(-(((V-np.array([s*.125,1.40,0]))[:,:2]/[.055,.075])**2).sum(1))*np.clip((V[:,2]-.02)/.05,0,1); V[:,2]-=.011*w
d['V']=V; np.savez(sys.argv[2],**d)

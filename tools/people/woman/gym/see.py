# quick look at settled cloth: light from the side, true to size
import sys; sys.path.insert(0,'/tmp/mhr'); from mhr import sheet,save
import numpy as np
it=[]
for gn in sys.argv[2:]:
    z=np.load(gn); q=z['q']; T=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; Ps=[z['V']]+(list(z['P']) if 'P' in z else []); nm=['rest']+[str(x) for x in z['names']]
    for n,P in zip(nm,Ps):
        c=(P.min(0)+P.max(0))/2; m=save(P,f'/tmp/vw/{gn}_{n}.bin',T); it.append((m,c,n))
np.save('/tmp/x.npy',0); print([ (i[2],i[1].round(2)) for i in it])
items=[]
for m,c,n in it:
    for az in(25,155): items.append(dict(**m,at=[float(a) for a in c],az=az,el=5,d=1.75))
sheet(items,sys.argv[1],8,300,420)

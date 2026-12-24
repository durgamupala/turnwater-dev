# man.py's soldier stands beside the origin: bring him home (between dump.mjs and fit.py). python3 ground.py <a | b>
import json,sys,numpy as np
for t in ('','_lod1','_far'):
    p=f'/tmp/sol/{sys.argv[1]}{t}.json';f=json.load(open(p))
    for S in f.values():
        R=np.array(S['jw'][S['names'].index('root')][12:15])
        if abs(R).max()<.01: continue
        S['P']=(np.array(S['P']).reshape(-1,3)-R).round(6).ravel().tolist()
        for m in S['jw']: m[12]-=R[0];m[13]-=R[1];m[14]-=R[2]
        S['ib']=[np.linalg.inv(np.array(m).reshape(4,4).T).T.ravel().tolist() for m in S['jw']]
    json.dump(f,open(p,'w'))

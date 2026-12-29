import json,re,numpy as np
s=open('/tmp/pose.txt').read(); i=s.find('{'); 
try: d=json.loads(s[i:s.rindex('}')+1])
except Exception: d=json.loads(json.loads(s[s.find('"'):s.rindex('"')+1]))
F=np.array(d['idx']).reshape(-1,3); print('bind',np.round(d['bind'],3))
o=dict(F=F)
for k,f in enumerate(d['frames']):
    print(f['T'],[(a,round(b,2)) for a,b in f['inf']]); o[f'R{k}']=np.array(f['rest']).reshape(-1,3); o[f'P{k}']=np.array(f['pos']).reshape(-1,3); o[f'L{k}']=np.array(f['L']).reshape(-1,3,3)
np.savez('/tmp/pose.npz',**o); print(o['R0'].min(0),o['R0'].max(0),o['P1'].min(0),o['P1'].max(0))

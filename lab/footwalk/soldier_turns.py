import json,struct,sys,numpy as np
d=open(sys.argv[1],'rb').read();k=struct.unpack('<I',d[:4])[0];h=json.loads(d[4:4+k]);m=np.frombuffer(d,np.float16,h['rows']*300,4+k).astype(float).reshape(-1,25,3,4)
def step(b,a,c):
    A=m[a,b,:,:3];C=m[c,b,:,:3];A=A/np.linalg.norm(A,axis=0);C=C/np.linalg.norm(C,axis=0); return np.degrees(np.arccos(np.clip((np.trace(A@C.T)-1)/2,-1,1)))
for n in ['LowA','AimD','LowB','DownBack','DownFront','DownTurn','HitBack','RiseC']:
    c=h['clips'][n];a=c['at']
    for b in range(25):
        s=[step(b,i,i+1) for i in range(a,a+c['n']-1)]
        if max(s)>(12 if n[:3] in('Aim','Low') else 45): print(n,'bone',b,' '.join(f'{x:.0f}' for x in s))

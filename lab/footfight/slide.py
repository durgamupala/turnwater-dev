import json,numpy as np
R=json.load(open('/tmp/slide.json'))
S={'straight':[],'turning':[]};ev=[]
for id,L in R.items():
    for r,s in zip(L,L[1:]):
        dt=s[0]-r[0]
        if dt<.02 or min(r[1],s[1])<.6: continue
        da=abs((s[4]-r[4]+np.pi)%(2*np.pi)-np.pi)/dt
        for f in(0,2):
            j=f if s[6+f][1]<s[7+f][1] else f+1
            if s[6+j][1]<.03 and r[6+j][1]<.03:
                v=np.hypot(s[6+j][0]-r[6+j][0],s[6+j][2]-r[6+j][2])/dt
                S['turning' if da>1 else 'straight'].append(v)
                if da>1: ev.append((round(v,1),id,s[0],s[1],round(da,1),s[5]))
for k,a in S.items(): print(k,len(a),np.percentile(a,[50,75,90,99]).round(2) if a else '')
ev.sort(reverse=True);print(*ev[:14],sep='\n')

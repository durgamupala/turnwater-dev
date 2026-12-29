"""edges.py NAME...: what of a room sticks out of every hard edge by more than 2.5 cm where a body or hand can be (up to 2.1 m over the floor), and which edges have nothing drawn in them"""
import json,sys,re,numpy as np
G='/home/user/turnwater-dev/game/'
for n in sys.argv[1:]:
    J=json.load(open(f'{G}public/inch/insides/{n}.json'));b=open(f'{G}public/inch/insides/{n}.bin','rb').read();E=[];ids=[]
    for l in open(f'{G}src/inch/things/insides/{n}.ts'):
        m=re.search(r"id:'([^']+)',x:([-\d.e]+),y:([-\d.e]+),z:([-\d.e]+),size:\[([^\]]+)\]",l)
        if m: x,y,z=map(float,m.groups()[1:4]);s=[float(q) for q in m[5].split(',')];ids.append(m[1]);E.append((x-s[0]/2,y,z-s[2]/2,x+s[0]/2,y+s[1],z+s[2]/2))
    E=np.array(E);floor=0 if n!='fort' else 1.2;bad=[];have=np.zeros(len(E),bool)
    for m in J['meshes']:
        P=np.frombuffer(b,'<f4',m['n']*3,m['at']).reshape(-1,3)+np.array(m['pivot']);I=np.frombuffer(b,'<u4',m['i'],m['at']+m['n']*28)
        for id,a,k in(m.get('parts') or[[m['id'],0,m['i']]]):
            T=P[I[a:a+k]].reshape(-1,3,3)
            if not len(T): continue
            q=np.concatenate([T.mean(1),T.reshape(-1,3)]);d=np.full(len(q),9.)
            for i,e in enumerate(E): c=np.maximum(np.maximum(e[:3]-q,q-e[3:]),0);r=np.sqrt((c*c).sum(1));d=np.minimum(d,r);have[i]|=(r<.03).any()
            k=(q[:,1]<floor+2.1)&(q[:,1]>floor+.03)&(d>.025)
            if k.any(): w=q[k][np.argmax(d[k])];bad.append((round(float(d[k].max()),3),id,w.round(2).tolist()))
    print(n,len(E),'edges; without one:',sorted(bad,reverse=True)[:25],'; empty:',[i for i,h in zip(ids,have) if not h])

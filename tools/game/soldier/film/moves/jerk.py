"""jerk.py: does any joint go out and come back within an eighth of a second? Each clip at 120 steps a second, as the crowd plays it."""
import sys,json,struct,numpy as np
G='/home/user/turnwater-dev/game/public/next/'
def load(f):
    b=open(G+f,'rb').read();n=struct.unpack('<I',b[:4])[0];h=json.loads(b[4:4+n]);return h['clips'],np.frombuffer(b,'<f2',h['rows']*300,4+n+h.get('pose',0)).reshape(-1,25,3,4).astype(float),h
C,R,h=load('army.bin');M,R2,_=load('film_moves.bin')
def play(c,rows,loop,T=None):
    d=c['dur'];t=np.arange(0,d*(2 if loop else 1),1/120);n=c['n']-1;s=(t/d*n)%n if loop else np.minimum(t/d,1)*n;i=s.astype(int);w=(s-i)[:,None,None,None];j=np.minimum(i+1,n);return rows[c['at']+i]*(1-w)+rows[c['at']+j]*w
def bump(P): # P: t,3 -> greatest out-and-back in 15 steps: distance of the middle from the straight line between two ends that lie close together
    best=0;at=0
    for w in range(3,16):
        a,b=P[:-w],P[w:]
        for k in range(1,w):
            q=P[k:k+len(a)];f=k/w;d=np.linalg.norm(q-(a*(1-f)+b*f),axis=1);chord=np.linalg.norm(b-a,axis=1);g=np.where(chord<.5*d*2,d,0);i=int(g.argmax())
            if g[i]>best: best=g[i];at=i+k
    return best*1000,at/120
if __name__=='__main__':
    f='/home/user/turnwater-dev/tools/game/soldier';keep=sys.argv[:];sys.argv=['fit',G+'army.bin'];sys.path.insert(0,f)
    from fit import B,J
    sys.argv=keep;bones={'pelvis':(1,np.array([0,.95,0])),'head':(B['Head'],np.array([0,1.72,.05])),'chest':(4,np.array([0,1.3,0])),'hand_l':(B['hand_l'],J['hand_l']),'hand_r':(B['hand_r'],J['hand_r']),'foot_l':(B['foot_l'],J['foot_l']),'foot_r':(B['foot_r'],J['foot_r']),'muzzle':(23,np.array([0,0,.86]))}
    for src,clips,rows in(('film',M,R2),('army',C,R)):
        for n,c in clips.items():
            if len(sys.argv)>1 and src=='army' and n not in sys.argv[1].split(','): continue
            X=play(c,rows,c.get('loop',False));o=[]
            for k,(b,p) in bones.items(): m,t=bump(X[:,b,:,:3]@p+X[:,b,:,3]);o.append((m,k,t))
            o.sort(reverse=True);print(src,n,'loop' if c.get('loop') else 'once',c['n'],round(c['dur'],2),' '.join(f'{k}:{m:.0f}mm@{t:.2f}' for m,k,t in o[:3]),'<<<' if o[0][0]>12 else '')
    print('--- single keys turned away from their neighbours')
    for src,clips,rows in(('film',M,R2),('army',C,R)):
        for n,c in clips.items():
            if len(sys.argv)>1 and src=='army' and n not in sys.argv[1].split(','): continue
            X=rows[c['at']:c['at']+c['n'],:,:,:3];
            if c.get('loop'): X=np.concatenate([X[-2:-1],X,X[1:2]])
            a=(X[:-2]+X[2:])/2;d=np.degrees(np.linalg.norm(X[1:-1]-a,axis=(2,3))/1.414);nb=np.maximum(np.degrees(np.linalg.norm(X[2:]-X[:-2],axis=(2,3))/1.414),1);L=[]
            NAME={v:k for k,v in B.items()}
            for k,b in zip(*np.where((d>9)&(d>nb*.8))): L.append(f'{NAME[b]}@{k+(0 if c.get("loop") else 1)}:{d[k,b]:.0f}')
            if L: print(src,n,' '.join(L[:14]),len(L))

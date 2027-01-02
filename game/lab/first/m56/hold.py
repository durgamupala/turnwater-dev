import struct,json,sys
import numpy as np
R='/home/user/turnwater-dev/game/public/'
def load(f):
    d=open(R+f,'rb').read(); n=struct.unpack('<I',d[:4])[0]; h=json.loads(d[4:4+n]); return d,n,h
d,n,h=load('next/film_moves.bin'); W=(len(d)-4-n)//(h['rows']*8); print('texels',W)
def mats(a): # rows x bones x 3 x 4
    r=a.reshape(a.shape[0],-1,3,4).astype(np.float64); m=np.zeros(r.shape[:2]+(4,4)); m[:,:,:3,:]=r; m[:,:,3,3]=1; return m
F=mats(np.frombuffer(d,np.float16,offset=4+n,count=h['rows']*W*4).reshape(h['rows'],-1)[:, :W*4])
c=h['clips']['Carry']; C=F[c['at']:c['at']+c['n']]; print('carry',c)
d2,n2,h2=load('next/army.bin'); print({k:v for k,v in h2.items() if k not in('clips',)}.__repr__()[:700]); print({k:v for k,v in h2['clips'].items() if k in('Stand','IdleA')}, h['clips']['IdleA'], h['clips']['IdleB'])
rel=np.linalg.inv(C[:,4:5])@C; v=np.abs(rel-rel.mean(0)).max((0,2,3)); print(np.round(v,2))
o2=(4+n2+3)//4*4 if 0 else 4+n2; G=mats(np.frombuffer(d2,np.float16,offset=o2+h2['pose'],count=h2['rows']*W*4).reshape(h2['rows'],-1)); I=h2['clips']['Stand']; A=G[I['at']:I['at']+I['n']][::4]; k=len(A);
for (nm,b,p) in (('chest',4,(0,1.3,0,1)),('head',14,(0,1.65,0,1)),('foot',17,(.1,.1,0,1)),('foot',21,(-.1,.1,0,1))): print(nm,(A[:,b]@np.array(p))[:,:3].mean(0).round(2))
LEG=set(range(15,23)); mean=rel.mean(0)
# tidy the mean: nearest rotation
for b in range(25):
    u,s,vt=np.linalg.svd(mean[b][:3,:3]); 
    if np.linalg.norm(s)>0.5: mean[b][:3,:3]=u@vt*np.cbrt(np.prod(s))
def clip(pitch):
    o=A.copy(); ch=A[:,4]
    sh=np.array([0,1.36,0.0]); a=np.radians(pitch); T=np.eye(4); T[:3,:3]=[[1,0,0],[0,np.cos(a),-np.sin(a)],[0,np.sin(a),np.cos(a)]]; T[:3,3]=sh-T[:3,:3]@sh
    for b in range(5,25):
        if b in LEG: continue
        m=mean[b] if b in (13,14,23,24) else (T@mean[b] if b in (6,7,8,10,11,12) else mean[b]); o[:,b]=ch@m
    return o
def hand(o,l): 
    p=np.array([0.72 if l else -0.72,1.33,0,1]); return (o[:, 8 if l else 12]@p)[:, :3].mean(0).round(3)
a=clip(-13); b=clip(-18); print('hands',hand(a,1),hand(a,0),hand(b,1),hand(b,0),'chest',np.round((A[0,4]@np.array([0,1.3,0,1])),3))
rows=np.concatenate([a,b]); out=rows[:,:,:3,:].reshape(len(rows),-1).astype(np.float16)
H={'rows':len(rows),'clips':{'HoldA':{'at':0,'n':k,'dur':6.0,'loop':True,'stride':0},'HoldB':{'at':k,'n':k,'dur':6.0,'loop':True,'stride':0}}}
j=json.dumps(H).encode(); j+=b' '*((-len(j))%4)
import os; os.makedirs(R+'first/m56',exist_ok=True); open(R+'first/m56/hold.bin','wb').write(struct.pack('<I',len(j))+j+out.tobytes()); print(len(out.tobytes()),k)

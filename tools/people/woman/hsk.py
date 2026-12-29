import numpy as np,json,cv2
d=np.load('ex.npz'); S=1.0290573; y0=d['shoes04|V'][:,1].min(); V=(d['body|V']-[0,y0,0])*S; bn=[str(b) for b in d['bn']]; W=d['body|W']; hw=sum(W[:,bn.index(b)] for b in bn if b.endswith('_l') and b[:4] in('hand','inde','midd','ring','pink','thum')); g=(d['body|grp|HelperGeometry']<.01)&(d['body|grp|body']>.99); Q=d['body|Q']; J={k:np.array(v) for k,v in json.load(open('nodes.json'))['bind'].items()}
nr=lambda v:v/np.linalg.norm(v); y=nr(J['middle_01_l']-J['hand_l']); t=J['index_01_l']-J['pinky_01_l']; t=nr(t-y*(t@y)); n=np.cross(y,t); q=Q[(hw[Q].min(1)>.3)&g[Q].all(1)]
P=lambda v:np.stack([(v-J['hand_l'])@t,(v-J['hand_l'])@y,(v-J['hand_l'])@n],-1)
A=P(V); r=[]
for sg in(1,-1):
    im=np.zeros((1000,700,3),'u1')+40; c=A[q]; fn=np.cross(c[:,2]-c[:,0],c[:,3]-c[:,1]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-9; o=np.argsort(c[...,2].mean(1)*sg)
    for i in o:
        if fn[i,2]*sg<0: continue
        l=np.clip(fn[i]@np.array([.5,.4,.77*sg]),.1,1); cv2.fillConvexPoly(im,(np.c_[350+c[i,:,0]*4500,960-c[i,:,1]*4500-0]).astype(int),(120*l,150*l,200*l))
    for k,v in J.items():
        if k.endswith('_l') and k[:4] in('hand','inde','midd','ring','pink','thum') and 'att' not in k: p=P(v); cv2.circle(im,(int(350+p[0]*4500),int(960-p[1]*4500)),5,(0,255,0),-1)
    r.append(im)
cv2.imwrite('/tmp/c.jpg',np.hstack(r))

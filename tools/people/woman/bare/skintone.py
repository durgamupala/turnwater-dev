# skintone.py : one tone for all her skin (head, hands, body), less orange, and the uneven red and shine that living skin has. Laid on by place on the body, not by place in the picture
import person as W1,numpy as np,cv2
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def lay(V,F,uv,w,S,soft):   # a value per point drawn into the picture, soft over the seams. S: height, width
    H_,W_=S; S=max(S); uv=uv*np.array([W_,H_])/S
    im=np.zeros((H_,W_),'f4'); on=np.zeros((H_,W_),'f4'); T=(uv[F]*S*16).round().astype('i4'); v=w[F].mean(1)
    for t,a in zip(T,v): cv2.fillConvexPoly(im,t,float(a),lineType=8,shift=4); cv2.fillConvexPoly(on,t,1.,lineType=8,shift=4)
    k=S*soft; return cv2.GaussianBlur(im,(0,0),k)/np.maximum(cv2.GaussianBlur(on,(0,0),k),.02)
def grade(a,red,var,sat=W1.SKIN_SAT):   # a: BGR float. red 0..1: blood near the surface; var: slow lighter and darker patches
    lum=a@np.array([.114,.587,.299],'f4'); skin=ss(lum,60,95)[...,None]; m=lum[...,None]; b=m+(a-m)*sat; b=b*np.array(W1.SKIN_TONE,'f4')
    r=red[...,None]*.6; b=b*(1-r*np.array([.11,.15,.015],'f4')); b=b*(1+.045*var[...,None]); return a+(b-a)*skin
def slow(P,seed,scale):
    r=np.random.default_rng(seed); o=np.zeros(len(P))
    for i in range(12): k=r.normal(size=3); k*=2*np.pi/scale*r.uniform(.6,1.5)/np.linalg.norm(k); o+=np.sin(P@k+r.uniform(0,6.28))
    return o/np.sqrt(6)
def run(parts,B,names,eyes=None):
    dec=lambda b:cv2.imdecode(np.frombuffer(b,'u1'),1); enc=lambda a,q=93:cv2.imencode('.jpg',a.clip(0,255).astype('u1'),[1,q])[1].tobytes()
    for p in parts:
        n=p['name']
        if n not in('woman_head','woman_hands','woman_skin'): continue
        V=p['V'].astype(float); a=dec(p['col']).astype('f4'); S=a.shape[:2]; uv=p['uv']; bl=lambda c,r:np.exp(-(np.linalg.norm((V-np.array(c))/np.array(r),axis=1))**2); mir=lambda c,r:bl(c,r)+bl([-c[0],c[1],c[2]],r); red=np.zeros(len(V)); shine=np.zeros(len(V))
        if n=='woman_head':
            E=np.abs(np.asarray(eyes)).mean(0) if eyes is not None else np.array([.032,1.59,.07]); ey,ez=E[1],E[2]; f=V[:,2]>ez-.03; tip=V[(np.abs(V[:,0])<.012)&(V[:,1]<ey-.01)&(V[:,1]>ey-.06)]; tip=tip[tip[:,2].argmax()]; print('nose tip',tip.round(3),'eye',E.round(3))
            red=.75*mir([.043,tip[1]+.002,tip[2]-.035],[.020,.017,.03])+.85*bl(tip,[.013,.012,.014])+.45*mir([.017,tip[1]-.004,tip[2]-.018],[.008,.009,.012])+.30*bl([0,tip[1]-.062,tip[2]-.018],[.018,.012,.02])+.30*mir([.026,ey-.013,ez+.012],[.014,.006,.02])+.8*ss(np.abs(V[:,0]),.070,.082)*(V[:,2]<ez-.045)*(np.abs(V[:,1]-ey+.012)<.045)
            shine=.9*bl([0,ey+.052,tip[2]-.03],[.030,.018,.03])+1.*bl([0,(tip[1]+ey)/2,tip[2]-.012],[.009,.022,.02])+.8*bl(tip,[.010,.009,.012])+.6*mir([.042,ey-.020,ez],[.014,.009,.02])+.4*bl([0,tip[1]-.066,tip[2]-.014],[.013,.009,.02])
        elif n=='woman_hands':
            for i,q in enumerate(names):
                if any(q.startswith(k) for k in('index_0','middle_0','ring_0','pinky_0','thumb_0')): c=B[i,:3,3]; red+=(.75 if '_01' in q else .6)*np.exp(-(np.linalg.norm(V-c,axis=1)/(.0125 if '_01' in q else .0085))**2)
            red=np.minimum(red,.9)
        else: red=.25*np.exp(-((V[:,1]-1.40)/.04)**2)*(V[:,2]>.03)
        s={'woman_head':.0045,'woman_hands':.003,'woman_skin':.004}[n]; R=lay(V,p['F'],uv,np.clip(red,0,1),S,s); W=lay(V,p['F'],uv,slow(V,5,.045)+.6*slow(V,9,.018),S,.003); p['col']=enc(grade(a,R,np.clip(W,-1.6,1.6)))
        if n=='woman_head' and p.get('mr') is not None:
            m=dec(p['mr']).astype('f4'); H=cv2.resize(lay(V,p['F'],uv,np.clip(shine,0,1),S,.005),(m.shape[1],m.shape[0])); m[...,1]*=1-.24*H; p['mr']=enc(m,92)
        if n=='woman_head': cv2.imwrite('/tmp/h_tone.jpg',grade(a,R,np.clip(W,-1.6,1.6)))

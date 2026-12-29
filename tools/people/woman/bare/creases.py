# creases.py : where the skin of a face folds when it moves, drawn once into the head's picture space, by the 478 face marks.
# red: brows go up (lines over the forehead); green: brows together (upright folds between them, one over the nose); blue: smile (beside the nose, at the outer eye).
# grey .5 is flat skin, darker is a fold, lighter the roll beside it. The game shows each only as far as that face shape is there (flesh.ts creases())
import numpy as np,cv2
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def places(V,F,uv,S,use):   # the point of the skin under every dot of the picture
    P=np.zeros((S,S,3),'f4'); on=np.zeros((S,S),bool)
    for f in F[use[F].all(1)]:
        T=uv[f]*S-.5; x0,y0=np.maximum(np.floor(T.min(0)).astype(int)-1,0); x1,y1=np.minimum(np.ceil(T.max(0)).astype(int)+2,S); M=np.array([T[0]-T[2],T[1]-T[2]]).T; q=M[0,0]*M[1,1]-M[0,1]*M[1,0]
        if abs(q)<1e-9 or x1<=x0 or y1<=y0: continue
        X,Y=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); dx,dy=X-T[2,0],Y-T[2,1]; a=(M[1,1]*dx-M[0,1]*dy)/q; b=(-M[1,0]*dx+M[0,0]*dy)/q; c=1-a-b; k=(a>-.02)&(b>-.02)&(c>-.02); P[y0:y1,x0:x1][k]=(a[...,None]*V[f[0]]+b[...,None]*V[f[1]]+c[...,None]*V[f[2]])[k]; on[y0:y1,x0:x1]|=k
    return P,on
fold=lambda d,w:-np.exp(-(d/w)**2)+.42*np.exp(-((np.abs(d)-2.3*w)/(1.3*w))**2)   # a narrow valley between two soft rolls. d, w in metres
def along(P,L,w,fade):   # a fold along a line of points L; w its width, fade how strong at every point
    best=np.full(P.shape[:-1],1e9); k=np.zeros(P.shape[:-1])
    for i in range(len(L)-1):
        a,b=L[i],L[i+1]; t=np.clip(((P-a)@(b-a))/((b-a)@(b-a)),0,1); d=np.linalg.norm(P-a-t[...,None]*(b-a),axis=-1); m=d<best; best[m]=d[m]; k[m]=(fade[i]+(fade[i+1]-fade[i])*t)[m]
    return fold(best,w)*k
def smooth(L,n=24):
    L=np.array(L,float); s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(L,axis=0),axis=1))]; c=[np.polyfit(s,L[:,i],min(3,len(L)-1)) for i in range(3)]; t=np.linspace(0,s[-1],n); return np.stack([np.polyval(q,t) for q in c],1)
def draw(V,F,uv,a,S=2048,out='creases.png'):
    face=(V[:,2]>a[33][2]-.045)&(V[:,1]>a[152][1]); P,on=places(V,F,uv,S,face); H=np.zeros((S,S,3)); ys,xs=np.where(on); Q=P[ys,xs]; x,y=Q[:,0],Q[:,1]; h=np.zeros((len(Q),3))
    so=lambda i:(lambda p:p[np.argsort(p[:,0])])(a[i]); br=so([70,63,105,66,107,336,296,334,293,300]); ha=so([54,103,67,109,10,338,297,332,284]); yb=np.interp(x,br[:,0],br[:,1])+.002; yt=np.interp(x,ha[:,0],ha[:,1]); wide=np.abs(br[:,0]).max(); up=np.where(y>yb-.004,1,0)
    for t,cx,ex,am,w,ph in((.20,.002,.74,.50,.0008,.3),(.46,-.003,.86,1.,.0010,1.7),(.76,.004,.80,.95,.0010,4.),(1.08,-.002,.62,.65,.0009,2.4),(.60,.022,.27,.40,.0006,0.),(.33,-.024,.27,.35,.0006,5.),(.92,-.018,.25,.35,.0006,3.)):
        lv=yb+t*(yt-yb)+.0008*np.sin(x*95+ph)+.0003*np.sin(x*260+2*ph); k=(1-ss(np.abs(x-cx)/wide,ex-.38,ex))*(.72+.28*np.sin(x*230+3*ph)); h[:,0]+=am*k*fold(y-lv,w*1.35)*up
    g,n=a[9],a[168]
    for x0,le,am,w,ti in((-.0078,.0095,1.,.0010,.16),(.0086,.0085,.9,.0010,-.18),(.0012,.0050,.35,.0008,.02)):
        cy=g[1]-.001; u=x-g[0]-x0-ti*(y-cy); h[:,1]+=am*fold(u,w)*(1-ss(np.abs(y-cy)/le,.45,1.15))
    for dy,am in((0,.55),(-.0055,.3)): h[:,1]+=am*fold(y-n[1]-dy+18*(x-n[0])**2,.0009)*(1-ss(np.abs(x-n[0]),.004,.010))
    for s in((203,206,216,212,33,127),(423,426,436,432,263,356)):
        h[:,2]+=along(Q,smooth(a[list(s[:4])]),.0030,np.interp(np.linspace(0,1,24),[0,.25,.7,1],[.55,.8,.45,0]))
        c=a[s[4]]; o=a[s[5]]-c; o=o/np.linalg.norm(o); v=np.array([0,1.,0]); v-=o*(v@o); v/=np.linalg.norm(v); r=Q-c; U,W=r@o,r@v
        for an,le,am in((24,.015,.55),(3,.017,.7),(-20,.016,.6),(-40,.012,.35)):
            q=np.radians(an); l=U*np.cos(q)+W*np.sin(q); d=-U*np.sin(q)+W*np.cos(q)+4*(l-.006)**2*np.sign(an+.1); h[:,2]+=am*fold(d,.0007)*ss(l,.0055,.0085)*(1-ss(l,le*.6,le))*(np.linalg.norm(r,axis=1)<.03)
    H[ys,xs]=h; o=np.clip(127.5+H*105,0,255).astype('u1'); o[~on]=128; o=cv2.GaussianBlur(o,(0,0),S/2048*.9); cv2.imwrite(out,o[...,::-1]); print('creases',on.mean().round(3),h.min(0).round(2),h.max(0).round(2)); return o

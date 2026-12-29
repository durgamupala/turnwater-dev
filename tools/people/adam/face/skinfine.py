# skinfine.py COL NRM RO -> OUTCOL OUTNRM OUTRO : enlarging a photograph to the head's picture pulled its fine grain into brush strokes, in the colour and in the relief: that is what looks painted. On bare skin the strokes go down; pores of the right size (.15 to .4 mm) take their place
import sys,cv2,numpy as np
c,n,r=[cv2.imread(p).astype('f4') for p in sys.argv[1:4]]; T=c.shape[0]; b=np.load('/tmp/ht_base.npz'); H=tuple(b['H']); P=b['P']; part=b['part']; rg=np.random.default_rng(5); G=lambda x,s:cv2.GaussianBlur(x,(0,0),s); ss=lambda x,p,q:(lambda t:t*t*(3-2*t))(np.clip((x-p)/(q-p),0,1))
X=np.zeros((T,T,3),'f4'); X[H]=P; L=c@np.array([.114,.587,.299],'f4')
# how many dots make a millimetre here, both ways: the face core is enlarged in the picture
dx=np.linalg.norm(cv2.Sobel(X,cv2.CV_32F,1,0,ksize=3)/8,axis=2)*1000; dy=np.linalg.norm(cv2.Sobel(X,cv2.CV_32F,0,1,ksize=3)/8,axis=2)*1000; mm=np.clip(np.sqrt(dx*dy+1e-9),.05,.5); mm=G(mm,9); face=np.zeros((T,T),'f4'); face[H]=(part[H]<=2); print('mm a dot',np.percentile(mm[face>0],[10,50,90]).round(3))
loc=G(L,14); dark=ss(loc-L,16,34); keep=np.clip(G(dark,5)*2.2,0,1); hair=1-ss(G(L,6),62,100); lips=ss(G(c[...,2]-c[...,1],6)-G(c[...,2]-c[...,1],60),6,16); eye=np.zeros((T,T),'f4')
h=np.zeros((T,T),'f4'); h[H]=((np.abs(np.abs(P[:,0])-.032)<.020)&(np.abs(P[:,1]-1.602)<.020)&(P[:,2]>.07)); eye=G(h,8); skin=face*(1-hair)*(1-keep)*(1-lips)*(1-.8*eye); skin=G(skin,3)
# pores: dark dips on a slightly shaken net, larger on nose and cheeks; between them the fine net of lines
yy,xx=np.mgrid[0:T,0:T].astype('f4')
def cells(step,seed):   # distance to the nearest of shaken points, in steps
    q=np.random.default_rng(seed); k=int(T/step)+2; jx,jy=q.random((2,k,k)).astype('f4'); amp=q.random((k,k)).astype('f4'); u,v=xx/step,yy/step; iu,iv=u.astype(int),v.astype(int); d1=np.full((T,T),9.,'f4'); d2=d1.copy(); a=d1*0
    for i in(-1,0,1):
        for j in(-1,0,1):
            gu,gv=np.clip(iu+i,0,k-1),np.clip(iv+j,0,k-1); d=np.hypot(gu+jx[gv,gu]-u,gv+jy[gv,gu]-v); m=d<d1; d2=np.where(m,d1,np.minimum(d2,d)); a=np.where(m,amp[gv,gu],a); d1=np.where(m,d,d1)
    return d1,d2,a
d1,d2,a=cells(5.2,1); e1,e2,_=cells(3.1,2); pore=np.exp(-(d1/.26)**2)*(.35+.65*a); net=np.exp(-((e2-e1)/.16)**2)
z=np.zeros((T,T),'f4'); z[H]=.45+.55*np.exp(-(((np.abs(P[:,0])-.022)/.026)**2+((P[:,1]-1.575)/.03)**2)); z=G(z,6)
lo=G(c,2.6); fine=c-lo; mott=G(rg.standard_normal((T,T)).astype('f4'),1.3); mott/=mott.std(); mott2=G(rg.standard_normal((T,T)).astype('f4'),5); mott2/=mott2.std()
new=lo+fine*.30; new*=(1-.105*pore*z-.030*net+.012*mott+.012*mott2)[...,None]; s=skin[...,None]; o=c*(1-s)+new*s
ht=(-(pore*z*1.0+net*.42)+.10*mott).astype('f4'); ht=G(ht,.6); gx=cv2.Sobel(ht,cv2.CV_32F,1,0,ksize=3)/4; gy=cv2.Sobel(ht,cv2.CV_32F,0,1,ksize=3)/4; k=.30
v=n[...,::-1]/127.5-1; q=v.copy(); q[...,0]=v[...,0]*.35-gx*k; q[...,1]=v[...,1]*.35+gy*k; q=v*(1-s)+q*s; hr=(hair*face)[...,None]; q=q*(1-.6*hr)+np.array([0,0,1.],'f4')*.6*hr; q/=np.linalg.norm(q,axis=2,keepdims=True)
R=cv2.resize(r,(T,T),interpolation=cv2.INTER_CUBIC); R[...,1]+=(20*pore*z+9*net-6*mott2*.6)*skin; R[...,1]=R[...,1]*(1-hair*face)+245*hair*face
cv2.imwrite(sys.argv[4],o.clip(0,255).astype('u1')); cv2.imwrite(sys.argv[5],((q[...,::-1]*.5+.5)*255).clip(0,255).astype('u1')); cv2.imwrite(sys.argv[6],R.clip(0,255).astype('u1')); cv2.imwrite('/tmp/skinmask.jpg',cv2.resize(skin*255,(700,700)))

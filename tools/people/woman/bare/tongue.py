# tongue.py : a tongue that lies behind the lower teeth and goes with the jaw; without one an open mouth reads as a hole with loose white pieces
import numpy as np,cv2
def add(parts,te,low):
    l=low>.5; T=te['V'][l]; f=T[np.abs(T[:,0])<.008]; zt=f[:,2].max()-.0085; yt=f[:,1].max()-.0012; zb=T[:,2].min()+.004; n,m=25,41; u,v=np.meshgrid(np.linspace(-1,1,n),np.linspace(0,1,m)); wx=min(.0185,np.abs(T[:,0]).max()-.0085)
    w=wx*np.sqrt(np.clip(1-np.clip((v-.40)/.60,0,1)**2.6,0,1)); s=np.sin(u*np.pi/2); x=w*s; z=zb+(zt-zb)*v-.0025*np.abs(s)**3*v; y=yt-.0005+.0050*np.clip(1-v,0,1)**1.3-.0085*np.abs(s)**3-.0050*v**6-.0013*np.exp(-(u/.13)**2)*(v>.1)*np.clip((1-v)*4,0,1)
    V=np.c_[x.ravel(),y.ravel(),z.ravel()]; i=np.arange(n*m).reshape(m,n); q=np.stack([i[:-1,:-1],i[1:,:-1],i[1:,1:],i[:-1,1:]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    def nm(V): N=np.zeros_like(V); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(N,F[:,c],f) for c in range(3)]; return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
    N=nm(V)
    if N[n*m//2,1]<0: F=F[:,::-1]; N=-N
    mo=[]; mn=[]
    for t in te['morph']:   # the same stiff turn as the lower teeth
        A=te['V'][l]; B_=A+t[l]; ca,cb=A.mean(0),B_.mean(0); U,_,Vt=np.linalg.svd((A-ca).T@(B_-cb)); R=(Vt.T@np.diag([1,1,np.sign(np.linalg.det(Vt.T@U.T))])@U.T); mo.append(((V-ca)@R.T+cb-V).astype('f4')); mn.append((N@R.T-N).astype('f4'))
    r=np.random.default_rng(2); H=256; a=cv2.GaussianBlur(r.normal(size=(H,H)).astype('f4'),(0,0),1.3); b=cv2.GaussianBlur(r.normal(size=(H,H)).astype('f4'),(0,0),14); a/=a.std(); b/=b.std(); yy,xx=np.mgrid[0:H,0:H]/H; c=np.array([104,100,172.])*(1+.07*a+.06*b-.16*np.exp(-((xx-.5)/.03)**2))[...,None]; c+=np.array([18,20,14.])*np.exp(-((xx-.5)/.28)**2)[...,None]
    c*=(.26+.74*np.clip((1-yy-.30)/.55,0,1)**1.2)[...,None]
    gx,gy=cv2.Sobel(a,5,1,0),cv2.Sobel(a,5,0,1); Nn=np.dstack([-gx*.10,gy*.10,np.ones_like(a)]); Nn/=np.linalg.norm(Nn,axis=2,keepdims=True); j=lambda z:cv2.imencode('.jpg',z.clip(0,255).astype('u1'),[1,92])[1].tobytes()
    parts.append(dict(name='woman_tongue',V=V,N=N,F=F,uv=np.c_[(u.ravel()+1)/2,1-v.ravel()],J=np.repeat(te['J'][:1],n*m,0),W=np.repeat(te['W'][:1],n*m,0),rough=.38,col=j(c),nrm=j((Nn*.5+.5)[...,::-1]*255),mnames=list(te['mnames']),morph=mo,mnorm=mn)); print('tongue tip',round(float(zt),4),'top',round(float(yt),4),'half width mm',round(float(wx)*1000,1))

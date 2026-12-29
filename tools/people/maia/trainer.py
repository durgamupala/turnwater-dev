# trainer.py : a plain canvas trainer of our own, built round her foot: a last that never touches the foot, sole with a rounded edge, toe cap, eyelet strips, tongue and laces
import numpy as np,cv2
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as g1
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
NT,NV=144,44
def grid(P):   # rings of points -> one net, closed round
    a,b,_=P.shape; V=P.reshape(-1,3); i=np.arange(a*b).reshape(a,b); q=np.stack([i[:-1],np.roll(i,-1,1)[:-1],np.roll(i,-1,1)[1:],i[1:]],-1).reshape(-1,4); F=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]
    du=np.roll(P,-1,1)-np.roll(P,1,1); dv=np.gradient(P,axis=0); N=nr(np.cross(du,dv)); return V,F,N.reshape(-1,3)
def outline(old):
    v=old['V']; k=(v[:,1]>.006)&(v[:,1]<.022); P=v[k][:,[0,2]]; h=cv2.convexHull(P.astype('f4'))[:,0]; h=np.r_[h,h[:1]]; s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))]; m=np.linspace(0,s[-1],1200); L=np.stack([np.interp(m,s,h[:,j]) for j in(0,1)],1); return L
def last(foot):   # the edge of a real shoe from above: her foot with 4 mm round it, a round toe a finger's breadth longer than her own, a round heel
    q=foot[foot[:,1]<.045][:,[0,2]]; t=np.linspace(0,2*np.pi,90); toe=np.c_[.1725+.0345*np.cos(t),.180+.038*np.sin(t)]; heel=np.c_[.1815+.0275*np.cos(t),.0035+.027*np.sin(t)]
    h=cv2.convexHull(np.r_[q,toe,heel].astype('f4'))[:,0]; h=np.r_[h,h[:1]]; d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(h,axis=0),axis=1))]; m=np.linspace(0,d[-1],1200,endpoint=False); L=np.stack([g1(np.interp(m,d,h[:,j]),14,mode='wrap') for j in(0,1)],1)
    n=np.roll(L,-1,0)-np.roll(L,1,0); n=np.c_[n[:,1],-n[:,0]]; n/=np.linalg.norm(n,axis=1,keepdims=True); n*=np.sign(((L-L.mean(0))*n).sum(1).mean()); L=L+n*.0042
    waist=np.exp(-((L[:,1]-.062)/.026)**2); L[:,0]+=np.where(L[:,0]<.18,.0008,-.0006)*waist; return L
def build(foot,footN):
    L=last(foot); th=np.linspace(-np.pi,np.pi,NT,endpoint=False)   # 0 = toe, + = towards +x
    zc=.088; xc=L[np.abs(L[:,1]-zc)<.01][:,0].mean(); sc=np.array([1.,2.]); an=lambda x,z:np.arctan2((x-xc)*2.1,z-zc); a=an(L[:,0],L[:,1]); o=np.argsort(a); a=a[o]; Lo=L[o]; O=np.stack([np.interp(th,np.r_[a-2*np.pi,a,a+2*np.pi],np.tile(Lo[:,j],3)) for j in(0,1)],1)
    O=np.stack([g1(O[:,j],1.6,mode='wrap') for j in(0,1)],1); k=(foot[:,1]>.06)&(foot[:,1]<.085); ank=foot[k]; ax=(ank[:,0].min()+ank[:,0].max())/2; hw=(np.ptp(ank[:,0]))/2+.004; zb=ank[:,2].min()-.004; zf=.092; mz,hz=(zb+zf)/2,(zf-zb)/2
    c,s=np.cos(th),np.sin(th); Op=np.c_[ax+s*hw+(xc-ax)*.5*ss(c,0,1),mz+c*hz]; yo=.056+.016*ss(-c,.3,1)+.020*ss(c,.1,.95)
    ysole=.0185+.0035*ss(O[:,1],.17,.215)+.0055*ss(-O[:,1],-.07,.0); ts=np.linspace(0,1,NV)[:,None]; b=ts**1.55; k_=ss(c,.25,.92)[None]; h=(1-(1-ts)**1.6)*(1-k_)+g1(np.interp(ts[:,0],[0,.10,.22,.5,.75,1],[0,.21,.31,.45,.70,1]),1.2,mode='nearest')[:,None]*k_; In=O+(np.c_[np.full(NT,xc),np.clip(O[:,1],.0,.17)]-O)*.018
    P=np.stack([In[:,0]*(1-b)+Op[:,0]*b,(ysole-.004)*(1-h)+yo*h,In[:,1]*(1-b)+Op[:,1]*b],-1); t=cKDTree(foot)
    for _ in range(14):
        d,i=t.query(P.reshape(-1,3),k=6); w=1/(d+1e-3); w/=w.sum(1,keepdims=True); q=(foot[i]*w[...,None]).sum(1); n=nr((footN[i]*w[...,None]).sum(1)); g=((P.reshape(-1,3)-q)*n).sum(1); P=P+(n*np.maximum(.0036-g,0)[:,None]).reshape(P.shape); Q=P.copy(); Q[1:-1]=.5*P[1:-1]+.125*(P[:-2]+P[2:]+np.roll(P,1,1)[1:-1]+np.roll(P,-1,1)[1:-1]); P[1:-1]=Q[1:-1]
    # the toe cap stands a hair higher, the opening is padded and rolls in
    Up=P; top=P[-1]; ctr=np.array([ax,0,mz]); inw=nr((ctr-top)*[1,0,1]); roll=[top+inw*r_+np.array([0,1,0])*u_ for r_,u_ in((.0008,.0016),(.0026,.0022),(.0044,.0010),(.0052,-.0030),(.0050,-.0120))]; Up=np.concatenate([P,np.array(roll)]); v_=np.r_[ts[:,0]*.92,.935,.95,.965,.98,1.]
    # sole
    prof=[(.0000,1),(.0018,0),(.0030,-1)]; R=[]; mid=np.array([xc,.09]); out=nr(O-np.roll(O,1,0)); nn=np.c_[out[:,1],-out[:,0]]; nn*=np.sign(((O-mid)*nn).sum(1))[:,None]
    for f,e in((0.,-.014),(0,-.004),(0.,-.0016),(.08,.0002),(.24,.0008),(.29,.0008),(.31,-.0004),(.35,-.0004),(.37,.0008),(.60,.0011),(.86,.0009),(.96,.0002),(1.,-.0010),(1.,-.0060)): Y=O+nn*e; y=ysole*f+.0065*ss(O[:,1],.165,.222)*(1-f); R.append(np.c_[Y[:,0],y,Y[:,1]])
    R=np.array(R); SV,SF,SN=grid(R); bot=R[0]; m=len(SV); SV=np.r_[SV,[[xc,.0,.09]]]; SN=np.r_[SN,[[0,-1.,0]]]; j=np.arange(NT); SF=np.r_[SF,np.c_[np.roll(j,-1),j,np.full(NT,m)]]
    UV,UF,UN=grid(Up); a_,b_=len(Up),NT+1; dup=lambda A:np.concatenate([A.reshape(a_,NT,3),A.reshape(a_,NT,3)[:,:1]],1).reshape(-1,3); UV,UN=dup(UV),dup(UN); i_=np.arange(a_*b_).reshape(a_,b_); q=np.stack([i_[:-1,:-1],i_[:-1,1:],i_[1:,1:],i_[1:,:-1]],-1).reshape(-1,4); UF=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; uu=np.c_[np.tile(np.arange(b_)/NT,a_),np.repeat(v_,b_)]
    # laces: flat bands that cross the tongue
    lac=[]; pt=lambda a_,t_:(lambda x,y:np.array([sum(w1*w2*Up[int(yy)%len(Up),int(xx)%NT] for xx,w1 in((np.floor(x),1-x%1),(np.floor(x)+1,x%1)) for yy,w2 in((np.floor(y),1-y%1),(np.floor(y)+1,y%1)))]))(((a_/(2*np.pi)+.5)*NT),t_*(NV-1))[0]
    return dict(UV=UV,UF=UF,UN=UN,UT=uu,SV=SV,SF=SF,SN=SN,pt=pt,ts=ts)
def lines(pt):   # where the laces run, in angle and height
    rows=np.linspace(.60,.93,5); half=lambda t:.30+.9*max(t-.5,0)*1.0; L=[]
    for i,t in enumerate(rows): h=half(t); L.append([pt(a,t) for a in np.linspace(-h,h,13)]); 
    for i in range(4):
        a0,a1=half(rows[i]),half(rows[i+1]); 
        for s in(1,-1): L.append([pt(s*(a0*(1-f)-a1*f),rows[i]*(1-f)+rows[i+1]*f) for f in np.linspace(0,1,13)])
    return L,rows,half
def picture(rows,half,W=2048,H=1024):
    v,u=np.mgrid[0:H,0:W]; a=(u/W-.5)*2*np.pi; t=v/H/.92; r=np.random.default_rng(3); n=cv2.GaussianBlur(r.standard_normal((H,W)).astype('f4'),(0,0),9); n/=n.std(); w=np.sin(u*np.pi/3.)*np.sin(v*np.pi/3.)
    c=np.ones((H,W,3))*np.array([205,202,195.]); h=.10*w; c*=(1+.012*w+.004*n)[...,None]
    hw=np.interp(t,[.5,1.],[.30,.75]); strip=(np.abs(a)<hw+.24)&(np.abs(a)>hw-.10)&(t>.52); tong=(np.abs(a)<=hw-.10)&(t>.52); cap=(np.abs(a)<1.25)&(t<.34-.10*(np.abs(a)/1.25)**2); heel=(np.abs(a)>2.75)
    for m,k,hh in((cap,(168,164,156),.9),(strip,(142,147,153),1.1),(heel,(128,134,142),1.),(tong,(176,177,176),-.7)): mm=m.astype('f4'); h=h+hh*cv2.GaussianBlur(mm,(0,0),1.3); c=np.where(m[...,None],np.array(k)*(1+.012*n)[...,None],c); ed=cv2.dilate(m.astype('u1'),np.ones((3,3)))-m.astype('u1'); c*=1-.45*cv2.GaussianBlur(ed.astype('f4'),(0,0),1.5)[...,None]; ins=cv2.erode(m.astype('u1'),np.ones((13,13)))-cv2.erode(m.astype('u1'),np.ones((17,17))); st=(ins>0)&(((u+v)//9)%2==0); h=h+.5*st-.25*((ins>0)&~st); c=np.where(st[...,None],np.array([222,220,212.]),c)
    seam=(np.abs(a)-1.55-.55*(t-.5)); line=lambda e,w_:np.exp(-((seam-e)/w_)**2)*(t>.02)*(t<.93); h=h-.8*line(0,.010); c=c*(1-.38*line(0,.008))[...,None]; dash=((v//9)%2==0)*(line(.035,.007)+line(.075,.007)); h=h+.5*dash; c=c*(1-.10*dash)[...,None]
    crease=sum(np.exp(-((t-.42-.022*k_-.02*np.cos(a*2+k_))/.0045)**2)*np.exp(-(a/.95)**2)*q_ for k_,q_ in((0,.9),(1,.6),(2,1.),(3,.5))); crease*=(t<.52); h=h-.9*crease; c=c*(1-.10*crease)[...,None]
    for tr in rows:
        for s in(1,-1): q=np.hypot((a-s*(half(tr)+.06))*W/(2*np.pi)/1.15,(t-tr)*H*.92); c=np.where((q<9)[...,None],np.array([120,122,126.]),c); c=np.where((q<5)[...,None],np.array([34,34,36.]),c); h=h+.8*np.exp(-((q-7)/2.2)**2)
    c*=((1-.30*(1-ss(t,0,.07))))[...,None]; c=np.where((t>1.0)[...,None],np.array([188,189,190.])*(1+.02*w)[...,None],c); h=h.astype('f4'); gx=cv2.Sobel(h,cv2.CV_32F,1,0,ksize=3)/4; gy=cv2.Sobel(h,cv2.CV_32F,0,1,ksize=3)/4; N=np.dstack([-gx*1.4,-gy*1.4,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2,keepdims=True); return c.clip(0,255).astype('u1')[...,::-1],((N*.5+.5)*255).astype('u1')[...,::-1]
def lace():   # a woven flat band
    y,x=np.mgrid[0:64,0:64]; h=np.abs(np.sin(np.pi*(x/8.)))*np.abs(np.sin(np.pi*(y/8.+(x//8)*.5))); e=np.clip(np.minimum(x,63-x)/7.,0,1)**.5; c=(np.array([214,218,221.])*(.74+.26*h)[...,None]*(.45+.55*e)[...,None]).clip(0,255).astype('u1'); h=h*e; gx=np.roll(h,-1,1)-np.roll(h,1,1); gy=np.roll(h,-1,0)-np.roll(h,1,0); N=nr(np.dstack([-gx*1.5,-gy*1.5,np.ones_like(h)])); return [cv2.imencode('.jpg',q,[1,94])[1].tobytes() for q in(c,((N*.5+.5)*255).astype('u1')[...,::-1])]

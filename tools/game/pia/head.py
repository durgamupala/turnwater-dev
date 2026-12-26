"""Pia's head for close talking, made on the finished pia.glb (its shape stays: skull, face, lids, lips).
   in: geo.json (dump.mjs of pia1.glb); out: new.json, skin.png (skin and eyes), hair.png (strands) for write.mjs
   Before: the portrait was painted over lids and lips (they tore at a blink), and her hair was a shell with a brim.
   Now: - skin painted by place on the head, plain lids and lips; eyes that turn; teeth and tongue
        - hair combed from the parting to the two plaits: one sheet per side that follows the strokes of the comb, loose strands over it
        - plaits of three strands that really go over and under each other"""
import sys,json,numpy as np,cv2
W=sys.argv[1] if len(sys.argv)>1 else '/tmp/p'
from geo import *
from front import front
from scipy.ndimage import gaussian_filter,gaussian_filter1d
from scipy.spatial import cKDTree
R=np.random.default_rng(11);G=load(W+'/geo.json');sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1));lin=lambda c:np.where(np.asarray(c)<=.04045,np.asarray(c)/12.92,((np.asarray(c)+.055)/1.055)**2.4)
# the far figure is stored a little smaller: both in the measure of the near one
FAR=(.652764/.668627,np.array([.001722,.001816,.002432])/.668627)
for k in ('body1','head1','hair1'): G[k]['p']=G[k]['p']*FAR[0]+FAR[1]
C0=np.array([0,.845,.0]);N=1024;BW=1024;SK=.84;Y0,Y1=.695,.980
def keep(o,m):
  i=o['i'][m];v,q=np.unique(i,return_inverse=True);o['i']=q.reshape(-1,3)
  for k in ('p','n','u','j','w','c','wd','col'):
    if k in o: o[k]=o[k][v]
  o['t']={n:t[v] for n,t in o['t'].items()}
def nrm(o,p=None):
  p=o['p'] if p is None else p;wd=np.unique(np.round(o['p']*20000).astype(int),axis=0,return_inverse=True)[1].ravel();i=o['i'];f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);s=np.zeros((wd.max()+1,3))
  for k in range(3): np.add.at(s,wd[i[:,k]],f)
  s=s[wd];return s/np.maximum(np.linalg.norm(s,axis=1,keepdims=True),1e-12)
# ---------- a little softer jaw: the face was wider at the mouth than at the eyes
def jaw(p): q=p.copy();k=1-.085*sm(.812,.752,p[:,1])*sm(.722,.752,p[:,1])*sm(-.02,.03,p[:,2]);q[:,0]=p[:,0]*k;return q
for k in ('head0','head1'):
  o=G[k];a=jaw(o['p']);o['t']={n:jaw(o['p']+t)-a for n,t in o['t'].items()};o['p']=a
h=G['head0'];skin=h['c']==0
# ---------- how far out the skin lies, seen from the middle of the head
def ang(p): d=p-C0;r=np.linalg.norm(d,axis=1);return np.arctan2(d[:,0],d[:,2]),np.arcsin(np.clip(d[:,1]/np.maximum(r,1e-9),-1,1)),r
def field(o,sel,sth=.012):
  a,e,r=ang(o['p']);q=dict(o);T=[];A=np.arange(-np.pi-.2,np.pi+.2,sth);E=np.arange(-1.25,1.571,sth);Z=np.full((len(E),len(A)),np.nan)
  tr=o['i'][sel[o['i'][:,0]]]
  for off in (-2*np.pi,0,2*np.pi):
    for t in tr:
      x=a[t].copy();
      if x.max()-x.min()>np.pi: x=np.where(x<0,x+2*np.pi,x)
      x=x+off;y=e[t];z=r[t]
      if x.max()<A[0] or x.min()>A[-1]: continue
      d=(x[1]-x[0])*(y[2]-y[0])-(y[1]-y[0])*(x[2]-x[0])
      if abs(d)<1e-12: continue
      xl,xh=np.searchsorted(A,[x.min(),x.max()]);yl,yh=np.searchsorted(E,[y.min(),y.max()])
      if xl==xh or yl==yh: continue
      xx,yy=np.meshgrid(A[xl:xh],E[yl:yh]);w1=((xx-x[0])*(y[2]-y[0])-(yy-y[0])*(x[2]-x[0]))/d;w2=((x[1]-x[0])*(yy-y[0])-(y[1]-y[0])*(xx-x[0]))/d;w0=1-w1-w2;v=w0*z[0]+w1*z[1]+w2*z[2];m=(w0>=-1e-6)&(w1>=-1e-6)&(w2>=-1e-6);s=Z[yl:yh,xl:xh];s[m]=np.fmax(s[m],v[m])
  for _ in range(12): m=np.isnan(Z);b=np.where(m,0,Z);w=gaussian_filter((~m).astype(float),2);Z=np.where(m,np.where(w>1e-3,gaussian_filter(b,2)/np.maximum(w,1e-6),np.nan),Z)
  return A,E,np.nan_to_num(Z,nan=np.nanmedian(Z))
A,E,RR=field(h,skin)
def look(Z,a,e): fx=np.clip((a-A[0])/(A[1]-A[0]),0,len(A)-1.01);fy=np.clip((e-E[0])/(E[1]-E[0]),0,len(E)-1.01);i,j=fx.astype(int),fy.astype(int);u,v=fx-i,fy-j;return (Z[j,i]*(1-u)+Z[j,i+1]*u)*(1-v)+(Z[j+1,i]*(1-u)+Z[j+1,i+1]*u)*v
SKULL=gaussian_filter(RR,5) # no ears, no brows
X,Y,Zf,_=front(h,skin,-.14,.14,.69,.98,.0005);Zf=np.where(Zf<-1,np.nan,Zf)
for _ in range(10): m=np.isnan(Zf);b=np.where(m,0,Zf);w=gaussian_filter((~m).astype(float),3);Zf=np.where(m,np.where(w>1e-4,gaussian_filter(b,3)/np.maximum(w,1e-6),np.nan),Zf)
Zf=np.nan_to_num(Zf,nan=-.02)
def z(x,y): fx=np.clip((x-X[0])/.0005,0,len(X)-1.01);fy=np.clip((y-Y[0])/.0005,0,len(Y)-1.01);a,b=fx.astype(int),fy.astype(int);u,v=fx-a,fy-b;return (Zf[b,a]*(1-u)+Zf[b,a+1]*u)*(1-v)+(Zf[b+1,a]*(1-u)+Zf[b+1,a+1]*u)*v
# ---------- where the comb goes. side s, a 0 at the forehead .. 1 at the nape, t 0 at the parting .. 1 at the plait
ROOT=lambda s:np.array([s*.099,.768,-.036]);unit=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
def part(a):
  """the parting over the skull, from the forehead (just above y .914) to the nape"""
  e=np.interp(a,[0,.12,.45,.8,1],[np.radians(q) for q in (33.5,52,100,160,213)]);return np.stack([0*e,np.sin(e),np.cos(e)],-1)
def comb(s,a,t,lift=0.,vol=1.):
  a,t=np.broadcast_arrays(np.asarray(a,float),np.asarray(t,float));p=part(a);q=unit(ROOT(s)-C0);q=np.broadcast_to(q,p.shape);w=np.arccos(np.clip((p*q).sum(-1),-1,1));tt=1-(1-t)**1.12
  d=(np.sin((1-tt)*w)[...,None]*p+np.sin(tt*w)[...,None]*q)/np.sin(w)[...,None]
  # over the temples the front strands swing forward a little, then back over the top of the ear
  f=np.exp(-(a/.16)**2)*np.sin(np.pi*t)**1.3;d=d+f[...,None]*np.array([s*.05,-.055,.115]);d=unit(d);az=np.arctan2(d[...,0],d[...,2]);el=np.arcsin(np.clip(d[...,1],-1,1))
  r=look(SKULL,az,el);edge=sm(0,.11,a)*sm(1.03,.90,a);full=(.0035+.0155*edge)*np.minimum(1,(.30+t*3.2))*vol;groove=np.exp(-(t/.03)**2)*.0024;x=C0+d*(r+full-groove+lift)[...,None]
  # and all come together in the plait
  k=sm(.70,1.,t)[...,None];g=2*np.pi*(a*.93+.10);end=ROOT(s)+np.stack([s*.0135*np.cos(g),.004*np.sin(g*1.)+.004,.0165*np.sin(g+.6)],-1);return x*(1-k)+end*k
# ---------- the picture of the skin: across = the way round the head, the face gets most of it
def U(th): q=np.abs(th)/np.pi;c=75/180;return .5+np.sign(th)*.5*np.where(q<c,q/c*.72,.72+(q-c)/(1-c)*.28)
Vv=lambda y:SK*(Y1-y)/(Y1-Y0)
def uv(o,s): th=np.arctan2(o['p'][:,0],o['p'][:,2]+.02);return np.stack([U(th),np.clip(Vv(o['p'][:,1]),.002,SK-.004)],1)
H=int(N*SK);uu=(np.arange(N)+.5)/N;q=np.abs(uu-.5)*2;TH=np.sign(uu-.5)*np.pi*np.where(q<.72,q/.72*75/180,75/180+(q-.72)/.28*(1-75/180));YY=Y1-(np.arange(H)+.5)/N/SK*(Y1-Y0);TH,YY=np.meshgrid(TH,YY)
fr=np.cos(TH)>.15;XX=np.zeros_like(TH);rr=np.full_like(TH,.11)
for _ in range(30): # the place on the skin under every point of the picture
  XX=np.sin(TH)*rr;ZZ=np.cos(TH)*rr-.02;zz=z(XX,YY);rr=np.where(fr&(np.abs(XX)<.125),.6*rr+.4*np.clip((zz+.02)/np.maximum(np.cos(TH),.15),.03,.2),.11)
XX=np.sin(TH)*rr;ZZ=np.cos(TH)*rr-.02;ax=np.abs(XX);g=lambda cx,cy,rx,ry:np.exp(-((ax-cx)/rx)**2-((YY-cy)/ry)**2)*fr
noise=lambda s,seed:(lambda n:n/n.std())(gaussian_filter(np.random.default_rng(seed).normal(size=TH.shape),s,mode='wrap'))
base=lin([.815,.640,.525])
# the neck and the hands in the picture of the body: the same skin as the face
bt=lin(cv2.imread(W+'/body.png')[...,::-1]/255.).astype(np.float32);bs=cv2.imread(W+'/body.png')[...,::-1].astype(np.float32)+1;rb=bs[...,0]/bs[...,2];gr=bs[...,1]/bs[...,0]
km=sm(1.22,1.32,rb)*sm(2.7,2.2,rb)*sm(.90,.86,gr)*sm(28,55,bs[...,0]);km=cv2.dilate(km.astype(np.float32),np.ones((3,3)));lu=bt@np.float32([.3,.6,.1]);md=np.median(lu[km>.9]);hue=bt/np.maximum(lu,1e-4)[...,None];hm=np.median(hue[km>.9],0);tg=base/(base@[.3,.6,.1]);nb=(base@[.3,.6,.1])*np.clip(lu/md,.12,1.5)[...,None]**.55*tg*(np.clip(hue/hm,.6,1.6)**.5);bt=bt*(1-km[...,None])+nb*km[...,None]
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,1)**(1/2.4)-.055);bt=srgb(np.clip(bt,0,1));cv2.imwrite(W+'/body_warm.png',cv2.resize((bt*255+.5).astype(np.uint8)[...,::-1],(BW,BW),interpolation=cv2.INTER_AREA))
col=np.ones(TH.shape+(3,))*base
def mix(c,k): global col;col=col*(1-k[...,None])+np.asarray(c)*k[...,None]
mix(lin([.93,.60,.51]),.62*g(.056,.792,.027,.024));mix(lin([.90,.60,.51]),.42*g(0,.795,.016,.012));mix(lin([.90,.60,.52]),.25*g(0,.722,.02,.012));mix(lin([.82,.60,.50]),.30*g(.040,.8445,.024,.007));mix(lin([.80,.60,.53]),.22*g(.038,.818,.022,.006))
ear=(np.abs(TH)>1.25)&(np.abs(TH)<2.1)&(YY>.775)&(YY<.85);mix(lin([.90,.58,.49]),.4*gaussian_filter(ear.astype(float),10))
# lips: along the drawn line between them, fuller below; a child's, hardly redder than the skin
yl=.7525-.0009*np.cos(ax/.026*np.pi*1.5);cx=np.clip(ax/.0265,0,1);top=yl+.0098*np.sqrt(1-cx**1.9)*(1-.17*np.exp(-(ax/.0045)**2))-.0002;low=yl-.0118*np.sqrt(1-cx**2.3);sd=np.minimum(top-YY,YY-low);lip=sm(-.0012,.0022,sd)*(ax<.0272)*fr
mix(lin([.80,.465,.415]),.88*lip);mix(lin([.60,.29,.25]),.55*np.exp(-((YY-yl)/.0013)**2)*(ax<.026)*fr);mix(lin([.90,.62,.56]),.30*np.exp(-((YY-(low+.0055))/.0028)**2)*np.exp(-(ax/.013)**2)*fr);col*=(1+.035*noise(1.1,3)*lip)[...,None]
# nostrils, the corner of the eye, the rim of the lids
mix(lin([.35,.17,.13]),.55*g(.0105,.7855,.0042,.0026));mix(lin([.62,.36,.31]),.5*np.exp(-((ax-.0205)/.003)**2-((YY-.829)/.0032)**2)*fr)
# freckles over nose and cheeks
F=np.zeros(TH.shape);k=0
while k<230:
  x,y=R.normal(0,.047),R.normal(.802,.0125)
  if y>.823 or y<.775 or abs(x)>.092 or (abs(x)<.013 and y<.79): continue
  k+=1;r=.00052+.0006*R.random()**2;d2=((XX-x)**2+(YY-y)**2)/r**2;F=np.maximum(F,np.exp(-d2)*(.22+.42*R.random())*np.exp(-(x/.075)**4)*fr)
mix(lin([.66,.415,.30]),F)
col*=(1+.022*noise(7,5)+.016*noise(2.2,6)+.012*noise(.8,7))[...,None]*np.stack([1+0*XX,1-.010*noise(9,8),1-.014*noise(9,9)],-1)
# scalp and the soft start of the hair: strokes of a fine brush, no edge
P=np.stack([XX,YY,ZZ],-1);hc=lin([.215,.145,.105]);pts=np.concatenate([comb(s,np.linspace(0,1,90)[:,None],np.linspace(0,1,90)[None]).reshape(-1,3) for s in (1,-1)]);ef=np.concatenate([comb(s,np.full(400,.0),np.linspace(0,1,400)) for s in (1,-1)])
ae=np.arctan2(ef[:,0],ef[:,2]+.02);hl=np.full(720,np.nan);bi=((ae+np.pi)/(2*np.pi)*720).astype(int)
for b,yv in zip(bi,ef[:,1]): hl[b]=np.nanmin([hl[b],yv]) if abs((b+.5)/720*2*np.pi-np.pi)<1.45 else hl[b]
ok=~np.isnan(hl);cent=(np.arange(720)+.5)/720*2*np.pi-np.pi;HL=np.interp(TH.ravel(),cent[ok],gaussian_filter1d(hl[ok],3)).reshape(TH.shape);HL=np.where(np.abs(TH)>1.45,.80,HL)
br=noise(1.,21);br=gaussian_filter(np.random.default_rng(4).normal(size=TH.shape),(14,.9));br/=br.std();cover=sm(-.004,.0065,YY-HL+.0022*br);cover=np.where(np.abs(TH)>1.45,sm(.785,.80,YY)*(np.abs(TH)>1.95),cover);mix(hc*.8,.93*cover);mix(lin([.80,.62,.52]),.5*np.exp(-(XX/.0012)**2)*(YY>HL+.004)*fr)
img=np.zeros((N,N,3));img[:H]=col;img[H:]=base
# the eye: white, a brown iris with rays, a dark ring, the pupil, the light of the sky in it
M=N-H-8;ey,ex=np.mgrid[0:M,0:M];ex=(ex+.5)/M*2-1;ey=1-(ey+.5)/M*2;r=np.hypot(ex,ey);w=np.arctan2(ey,ex);IR=.43;rays=sum(np.sin(w*f+p)*a for f,p,a in ((23,1,.3),(41,2.2,.3),(67,.4,.25),(11,3,.3)));e=np.ones((M,M,3))*lin([.90,.875,.85]);e*=(1-.30*sm(.55,1.,r))[...,None];mm=lambda c,k:e*(1-k[...,None])+np.asarray(c)*k[...,None]
ir=lin([.36,.205,.105])*(1+.30*rays*sm(.18,.4,r))[...,None]*(1+.75*sm(.2,-.9,ey/IR)*sm(.18,.33,r))[...,None];k=sm(IR+.03,IR-.03,r);e=e*(1-k[...,None])+ir*k[...,None];e=mm(lin([.10,.06,.045]),.85*np.exp(-((r-IR+.02)/.045)**2));e=mm([.004,.003,.003],sm(.205,.165,r));e=mm(lin([.97,.97,.95]),.93*sm(.085,.05,np.hypot(ex+.15,ey-.19)));e=mm(lin([.8,.8,.78]),.25*sm(.07,.02,np.hypot(ex-.15,ey+.17)))
img[H+4:H+4+M,4:4+M]=e
srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,1)**(1/2.4)-.055);cv2.imwrite(W+'/skin.png',(srgb(np.clip(img,0,1))*255+.5).astype(np.uint8)[...,::-1])
# ---------- strands for the hair: 512 wide, along = downwards; the last quarter has gaps for the loose ones
n=512;hr=np.random.default_rng(5);v=np.zeros((n,n))
for s,a in ((.7,.5),(1.6,.42),(5,.38),(14,.25)): q=gaussian_filter(hr.normal(size=(n,n)),(60 if s<2 else 110,s),mode='wrap');v+=a*q/q.std()
v/=v.std();c=lin([.235,.170,.132])*np.exp(.30*v)[...,None]*np.stack([1+.05*v,1+0*v,1-.05*v],-1);al=np.ones((n,n));q=np.arange(n)>=384
gap=gaussian_filter(hr.normal(size=(n,n)),(70,1.1),mode='wrap');gap/=gap.std();al[:,q]=sm(.15,.6,gap[:,q]);yy=np.linspace(0,1,n)[:,None];xx=(np.arange(n)-384)/128;al[:,q]*=((1-yy**3)*np.clip(1-np.abs(xx*2-1)**3,0,1)[None])[:,q]
cv2.imwrite(W+'/hair.png',np.dstack([(srgb(np.clip(c,0,1))*255+.5).astype(np.uint8)[...,::-1],(al*255).astype(np.uint8)]))
# ---------- head: new places in the picture
def dress(o,eyes):
  o['u']=uv(o,None);o['col']=np.ones((len(o['p']),3));th,e,r=ang(o['p']);out=look(gaussian_filter(RR,.6),th,e);p=o['p'];ax=np.abs(p[:,0]);sk=o['c']==0
  inn=sk&(p[:,2]>.02)&(p[:,2]<z(p[:,0],p[:,1])-.0075)&(((ax<.036)&(p[:,1]>.734)&(p[:,1]<.772))|((ax>.014)&(ax<.066)&(p[:,1]>.812)&(p[:,1]<.852))|((ax<.022)&(p[:,1]>.778)&(p[:,1]<.800)));o['col'][inn&(p[:,1]<.775)]=[.17,.055,.045];o['col'][inn&(p[:,1]>=.775)]=[.45,.22,.18];print('inside',inn.sum())
  seam=o['i'][np.ptp(np.arctan2(p[o['i'],0],p[o['i'],2]+.02),axis=1)>np.pi] # behind, where the picture ends
  for t in seam: o['u'][t,0]=np.where(o['u'][t,0]>.5,1.,0.)
  for c in eyes:
    m=o['c']==c;q=p[m];cx=(q[:,0].min()+q[:,0].max())/2;cy=(q[:,1].min()+q[:,1].max())/2;rad=np.ptp(q[:,1])/2;print('eye',c,round(cx,4),round(cy,4),round(rad,4),'front',q[:,2].max().round(4));cz=q[:,2].max()-rad
    side=np.sign(cx);tilt=.0 ;d=(q-[cx,cy,cz])/rad;o['u'][m]=np.stack([(4+M*(.5+.5*np.clip(d[:,0]-side*-.03,-1,1)))/N,(H+4+M*(.5-.5*np.clip(d[:,1]-.03,-1,1)))/N],1);back=d[:,2]<.05;u=o['u'][m];u[back]=[(4+M*.03+M*0)/N+.002,(H+4+M*.5)/N];o['u'][m]=u
    if o['t'] is not None and 'blink_L' in o['t']:
      for n,ax_ in (('look_side',1),('look_up',0)):
        an=.32;ca,sa=np.cos(an),np.sin(an);v=q-[cx,cy,cz];w=np.stack([v[:,0]*ca+v[:,2]*sa,v[:,1],-v[:,0]*sa+v[:,2]*ca],1) if ax_ else np.stack([v[:,0],v[:,1]*ca+v[:,2]*sa,-v[:,1]*sa+v[:,2]*ca],1);o['t'].setdefault(n,np.zeros_like(p));o['t'][n][m]=w-v
def close(o):
  p=o['p'];sk=o['c']==0
  for c in (1,2):
    q=p[o['c']==c];C=(q.max(0)+q.min(0))/2;rad=np.ptp(q[:,1])/2;C[2]=q[:,2].max()-rad;near=sk&(np.abs(p[:,0]-C[0])<.045)&(p[:,2]>.06);n='blink_L' if np.abs(o['t']['blink_L'][near]).max()>.005 else 'blink_R';b=o['t'][n].copy();d=-b[:,1];r_=np.linalg.norm(p-C,axis=1)
    mv=near&(d>.0008);env=lambda V,sg:np.array(sorted([tuple(a) for a in V if not ((np.abs(V[:,0]-a[0])<.0022)&(sg*(V[:,1]-a[1])>1e-5)).any()])) # the outermost points in each column
    lm=np.array([d[mv&(np.abs(p[:,0]-x)<.003)].max() for x in p[mv,0]]);U=env(p[mv][d[mv]>.6*lm][:,:2],-1);L=env(p[near&(p[:,1]<C[1]+.004)&(r_<rad+.0038)&(r_>rad+.0008)&(d<.0008)&(p[:,2]>C[2]+.004)][:,:2],1);X_=np.linspace(p[mv,0].min(),p[mv,0].max(),25);eu=np.interp(X_,U[:,0],U[:,1]);lo=np.interp(X_,L[:,0],L[:,1]);big=np.interp(X_,np.sort(p[mv,0]),np.maximum.accumulate(lm[np.argsort(p[mv,0])])*0+lm[np.argsort(p[mv,0])]);need=np.maximum(eu-lo+.0010,0);w=np.where(near&(d>.0003))[0];x=p[w,0];k=np.clip(1.2*d[w]/np.interp(x,X_,big),0,1);inner=(np.abs(p[w,1]-np.interp(x,X_,eu))<.0018)&(r_[w]<rad+.0045);k[inner]=1.;new=p[w]+b[w];new[:,1]=p[w,1]-k*np.maximum(np.interp(x,X_,need),np.interp(x,X_,big)*.6)
    v=new-C;l=np.linalg.norm(v,axis=1);out=np.maximum(l,rad+np.where(inner,.0004,.0014));out=np.where(k>.9,np.minimum(out,rad+np.where(inner,.0008,.0026)),out);g=(k>.3)&(v[:,2]>0);new[g]=C+v[g]/l[g,None]*out[g,None];o['t'][n][w]=new-p[w];o['t'][n][o['c']==c]=[0,0,-.0050];print(n,'lid edge',eu.round(4)[::3],'lower',lo.round(4)[::3],'old way',big.round(4)[::3])
close(h);dress(h,(1,2));dress(G['head1'],(1,2))
# where the face meets the neck both have one colour
def seam(H_,B_):
  pic=lin(cv2.GaussianBlur((srgb(np.clip(img,0,1))*255).astype(np.uint8),(0,0),3)/255.);q=H_['p'];a=np.where((H_['c']==0)&(q[:,1]<.79))[0];bq=B_['p'];uq=(B_['u']*(np.array(bt.shape[1::-1])-1)).astype(int);bl=lin(cv2.GaussianBlur((bt*255).astype(np.uint8),(0,0),2)/255.);bc=bl[uq[:,1],uq[:,0]];b=np.where((bq[:,1]>.60)&(np.abs(bq[:,0])<.075)&(bc[:,0]>bc[:,2]*1.5)&(bc[:,0]>.12))[0]
  uh=np.clip((H_['u'][a]*N).astype(int),0,N-1);ha=pic[uh[:,1],uh[:,0]];tb=cKDTree(bq[b]);d,i=tb.query(q[a],6);near=bc[b][i].mean(1);k=np.clip(near/ha,.45,1);g=(1-sm(.0,.055,d[:,0]))[:,None];H_['col'][a]*=1-g*(1-k);print('seam',len(a),len(b),near.mean(0).round(3),ha.mean(0).round(3))
seam(h,G['body0']);seam(G['head1'],G['body1'])
# ---------- shapes of the face that speaks
def shapes(p):
  x,y=np.abs(p[:,0]),p[:,1];sg=np.sign(p[:,0]);f=sm(.03,.07,p[:,2]);g=lambda a,b,rx,ry:np.exp(-((x-a)/rx)**2-((y-b)/ry)**2)*f;V=lambda dx,dy,dz:np.stack([sg*dx,dy,dz],1);lid=sm(.843,.850,y);br=lambda a,rx:np.exp(-((x-a)/rx)**2)*lid*(1-.8*sm(.862,.90,y))*f
  c=g(.0265,.7525,.012,.010);k=g(.046,.785,.02,.017);l=g(.039,.824,.02,.005)
  return {'smile':V(c*.0062+k*.0015,c*.0048+k*.005+l*.0016,-c*.0025+k*.0035),'pucker':V(-g(.0235,.7525,.012,.011)*.0075,0*x,np.exp(-(x/.018)**2-((y-.7525)/.011)**2)*f*.0042),'frown':V(-br(.018,.013)*.002,-br(.022,.016)*.0034,0*x),'worry':V(0*x,br(.018,.015)*.005,0*x),
   'brow_up_L':np.stack([0*x,br(.04,.026)*.006*(p[:,0]>0),0*x],1),'brow_up_R':np.stack([0*x,br(.04,.026)*.006*(p[:,0]<0),0*x],1)}
for n,t in shapes(h['p']).items(): h['t'][n]=np.where((h['c']==0)[:,None],t,0)
# the lids close over the ball, not through it
S=np.where(h['c']==0)[0];tr=cKDTree(h['p'][S])
def ride(q,k=4,soft=.0012): d,i=tr.query(q,k);w=1/(d+soft);w/=w.sum(1,keepdims=True);i=S[i];return {n:(t[i]*w[...,None]).sum(1) for n,t in h['t'].items()},h['j'][i[:,0]],h['w'][i[:,0]]
def locks(L,rings,sides=3):
  P,Nn,Co,I=[],[],[],[];b=0
  for path,w,c0,c1,flat in L:
    t=np.linspace(0,1,rings);q=path(t);d=np.gradient(q,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;out=np.array([0,.25,1.]);s=np.cross(d,out);s/=np.linalg.norm(s,axis=1,keepdims=True)+1e-9;o=np.cross(s,d);ww=w*np.sqrt(np.clip(1-t**2.2,0,1))*(.55+.45*np.minimum(1,t*4))+.00005
    for a in np.arange(sides)*2*np.pi/sides+np.pi/2: P.append(q+(s*np.cos(a)+o*np.sin(a)*flat)*ww[:,None]);m=s*np.cos(a)+o*(np.sin(a)+.55);Nn.append(m/np.linalg.norm(m,axis=1,keepdims=True));Co.append(c0+(c1-c0)*(t[:,None]**.8))
    for k in range(sides):
      k2=(k+1)%sides
      for r in range(rings-1): a,e,f,g=b+k*rings+r,b+k*rings+r+1,b+k2*rings+r,b+k2*rings+r+1;I+= [[a,f,e],[e,f,g]] if r<rings-2 else [[a,f,e]]
    b+=sides*rings
  return np.concatenate(P),np.concatenate(Nn),np.concatenate(Co),np.array(I)
dk=lin([.16,.10,.07])
def brows(n,w):
  L=[]
  for k in range(n):
    s=1 if k%2 else -1;u=((k//2)+R.random())/(n/2);x0=.0150+.0465*u;arch=.8540+.0032*np.sin(np.pi*min(1,u)**.9)-.0045*u**2;hg=.0062*np.sin(np.pi*np.clip(.16+.80*u,0,1))**.7;y0=arch-hg*.5+hg*R.random()*.85;a=np.radians(52-66*u**.7+R.normal(0,8));ln=(.0052+.0016*np.sin(np.pi*u))*(1+R.normal(0,.12))
    def path(t,s=s,x0=x0,y0=y0,a=a,ln=ln): x=x0+np.cos(a-.35*t)*ln*t;y=y0+np.sin(a-.35*t)*ln*t;return np.stack([s*x,y,z(s*x,y)-.0004+.0011*np.sin(np.pi*np.clip(.1+.75*t,0,1))],1)
    c=lin([.40,.285,.205])*(1+R.normal(0,.12));L.append((path,w*(1+R.normal(0,.15)),c*.8,c*1.15,.5))
  return locks(L,4)
def lashes(n,w):
  """rooted on the edge of the upper lid, wherever it goes"""
  b=h['t']['blink_L']+h['t']['blink_R'];L=[];rt=[]
  for s in (1,-1):
    m=(h['c']==0)&(np.sign(h['p'][:,0])==s)&(np.linalg.norm(b,axis=1)>.0062)&(h['p'][:,2]>z(h['p'][:,0],h['p'][:,1])-.004);q=h['p'][m];xs=np.linspace(q[:,0].min(),q[:,0].max(),13);ed=[]
    for a,c in zip(xs[:-1],xs[1:]):
      v=q[(q[:,0]>=a)&(q[:,0]<=c)]
      if len(v): ed.append(v[v[:,1].argmin()])
    ed=np.array(sorted(ed,key=lambda v:v[0]));print('lid edge',s,len(ed),ed[0].round(4),ed[len(ed)//2].round(4),ed[-1].round(4));xs=np.linspace(ed[0,0],ed[-1,0],n);cx=(ed[0,0]+ed[-1,0])/2
    for x in xs:
      x+=R.normal(0,.0003);o=np.array([x,np.interp(x,ed[:,0],ed[:,1]),np.interp(x,ed[:,0],ed[:,2])]);f=(x-cx)/(np.ptp(ed[:,0])/2);out=f*s;ln=(.0046+.0022*max(0,out))*(1+R.normal(0,.1));dx=f*.55
      def path(t,o=o,ln=ln,dx=dx): return o+np.stack([dx*ln*t,ln*(-.10*t+.75*t*t),ln*(.95*t-.25*t*t)],1)
      L.append((path,w,dk*.25,dk*.3,.6));rt.append(o)
  a=locks(L,4);return a,np.repeat(np.array(rt),12,0)
br=brows(210,.00052);la,root=lashes(34,.00038);fine=[br,la];pf=np.concatenate([a[0] for a in fine]);t1,j1,w1=ride(br[0]);t2,j2,w2=ride(root,2,.0002);
G['fuzz0']=dict(p=pf,n=np.concatenate([a[1] for a in fine]),col=np.concatenate([a[2] for a in fine]),i=np.concatenate([br[3],la[3]+len(br[0])]),t={n:np.r_[t1[n],t2[n]] for n in t1},j=np.r_[j1,j2],w=np.r_[w1,w2],u=np.zeros((len(pf),2)),bones=h['bones'])
# ---------- teeth, two big ones with a gap in front, and the tongue
def mouth(h):
  P,Co,I,low=[],[],[],[];ym=.7525;zm=float(z(np.array([0.]),np.array([ym]))[0]);print('mouth z',round(zm,4));a_,b_=16,6
  for b in range(b_+1):
    f=b/b_*np.pi/2
    for a in range(a_): w=a/a_*2*np.pi;P.append([.0225*np.cos(f)*np.cos(w),ym-.007+.0155*np.cos(f)*np.sin(w),zm-.013-.030*(abs(np.cos(w))*np.cos(f))**2*.5-.034*np.sin(f)]);Co.append(np.array([.24,.075,.06])*(1-.62*b/b_));low.append(float(1-sm(ym-.009,ym+.002,P[-1][1])))
  for b in range(b_):
    for a in range(a_): c=b*a_+a;d=b*a_+(a+1)%a_;I+=[[c,d,c+a_],[d,d+a_,c+a_]]
  def tooth(x0,x1,y0,y1,zz,bow,dn):
    e=len(P);up=y0>y1
    for x,sh in ((x0,.62),(x0*.72+x1*.28,1),(x0*.28+x1*.72,1),(x1,.62)):
      for y,q in ((y0,.6),(y0*.4+y1*.6,1.),(y1+(.0011 if sh<1 else 0)*np.sign(y0-y1),.97)): P.append([x,y,zz-bow*x*x-(.0010 if sh<1 else 0)]);Co.append(np.array([.93,.87,.76])*sh*q*(1-.45*min(1,abs(x)/.016)**3));low.append(dn)
    for g in range(3):
      for r in range(2): a=e+3*g+r;I.extend([[a,a+1,a+3],[a+3,a+1,a+4]] if up else [[a,a+3,a+1],[a+3,a+4,a+1]])
  zt=zm-.0105;X=[.0006,.0071,.0112,.0145,.0168]
  for s in (1,-1):
    for i in range(4): a,b=sorted((s*X[i],s*(X[i+1]-.0002)));tooth(a,b,ym+.0085,ym-(.0062 if i==0 else .0036 if i==1 else .0022),zt,22,0.)
    for i,(p,q) in enumerate(((.0002,.0042),(.0044,.0083))): a,b=sorted((s*p,s*q));tooth(a,b,ym-.0145,ym-.0082,zt-.0035,24,1.)
  e=len(P)
  for a in range(6):
    for b in range(7): u,v=a/5,b/6*2-1;P.append([v*.0112*np.sqrt(1-.72*u**4),ym-.0085+.0045*np.sin(np.pi*min(1,u+.25))*(1-.55*v*v)-.0010*np.exp(-(v/.15)**2),zm-.036+.0205*u]);Co.append(np.array([.42,.15,.12])*(.45+.55*u));low.append(1.)
  for a in range(5):
    for b in range(6): c=e+a*7+b;I+=[[c,c+7,c+1],[c+1,c+7,c+8]]
  P,Co,I,low=map(np.array,(P,Co,I,low));m=len(P);o=len(h['p']);q=S[np.argmin(np.linalg.norm(h['p'][S]-[0,.80,zm],axis=1))]
  lp=(h['c']==0)&(np.abs(h['p'][:,0])<.008)&(np.abs(h['p'][:,1]-(ym-.007))<.004)&(h['p'][:,2]>zm-.006);mv=h['t']['mouth_open'][lp].mean(0);print('jaw goes',mv.round(4))
  h['p']=np.r_[h['p'],P];h['u']=np.r_[h['u'],np.tile([[.5,Vv(.82)]],(m,1))];h['j']=np.r_[h['j'],np.tile(h['j'][q],(m,1))];h['w']=np.r_[h['w'],np.tile(h['w'][q],(m,1))];h['col']=np.r_[h['col'],Co/base*.8*np.array([1,1,1])];h['c']=np.r_[h['c'],np.full(m,99)];h['i']=np.r_[h['i'],I+o]
  for n in h['t']: h['t'][n]=np.r_[h['t'][n],low[:,None]*[[0,mv[1]*.92,mv[2]*.8]] if n=='mouth_open' else np.zeros((m,3))]
mouth(h)
# the skull under the hair is never seen
def bald(o,m):
  p=o['p'];ue=(p-C0)/np.linalg.norm(p-C0,axis=1)[:,None];s=[comb(k,np.linspace(.05,.93,60)[:,None],np.linspace(.0,.86,40)[None]).reshape(-1,3)-C0 for k in (1,-1)];s=np.concatenate(s);s/=np.linalg.norm(s,axis=1)[:,None];d,_=cKDTree(s).query(ue);rim=[comb(k,np.r_[np.full(80,.05),np.full(80,.93),np.linspace(.05,.93,80)],np.r_[np.linspace(0,.86,80),np.linspace(0,.86,80),np.full(80,.86)])-C0 for k in (1,-1)];rim=np.concatenate(rim);rim/=np.linalg.norm(rim,axis=1)[:,None];b,_=cKDTree(rim).query(ue);hid=(o['c']==0)&(d<.05)&(b>m)&(p[:,1]>.80);k=~hid[o['i']].all(1);print('unseen',(~k).sum());o['i']=o['i'][k]
bald(h,.10)
# ---------- hair
HB=h['bones'].index('Head');PL={}
def sheet(o,s,na,nt,lob,off=0.):
  """one side, combed: across from the forehead to the nape, along from the parting to the plait"""
  a=np.linspace(0,1,na)**1.12;t=np.linspace(0,1,nt);aa,tt=np.meshgrid(a,t,indexing='ij');rib=(.0011*np.sin(aa*2*np.pi*13+3*np.sin(tt*2.2+aa*5))+.0008*np.sin(aa*2*np.pi*29+tt*3))*sm(0,.06,aa)*np.sin(np.pi*np.clip(tt*.9+.05,0,1))*lob
  p=comb(s,aa,tt,rib+off);e=p.reshape(-1,3);i=np.arange(na*nt).reshape(na,nt);q=np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,4);f=np.r_[q[:,[0,1,2]],q[:,[1,3,2]]]
  if s<0: f=f[:,::-1]
  sh=(.72+.28*sm(0,.10,tt))*(1-.45*sm(.80,1,tt))*(1-.25*sm(.9,1.,aa))*(1+.10*np.sin(aa*2*np.pi*13+3*np.sin(tt*2.2+aa*5)+.6));u=np.stack([(aa*5.0)%1*.0+aa*.735+.005,tt*.92+.03],-1);add(o,e,f,u.reshape(-1,2),np.repeat(sh.reshape(-1,1),3,1),np.full((len(e),4),HB)*[1,0,0,0],np.tile([1.,0,0,0],(len(e),1)))
def add(o,p,i,u,col,j,w,n=None):
  b=o['n0'];o['P'].append(p);o['I'].append(i+b);o['U'].append(u);o['C'].append(col);o['J'].append(j);o['W'].append(w);o['n0']+=len(p)
  if n is None: q=dict(p=p,i=i);n=nrm(q)
  o['N'].append(n)
def wisps(o,s,n,rings,front_only=False):
  """loose strands over the sheet, flat ribbons whose picture has gaps; the first ones soften the line at the forehead"""
  for k in range(n):
    f=k<n*.42 or front_only;a0=(R.random()**1.6*.055 if f else R.random()*.95);t0=R.random()*(.35 if f else .5);t1=min(.93,t0+.30+.45*R.random());lift=(.0004+.0016*R.random()) if f else .0010+.0022*R.random();da=R.normal(-.010 if f else 0,.012);t=np.linspace(0,1,rings);tt=t0+(t1-t0)*t;a=np.clip(a0+da*np.sin(np.pi*t*.8),-.022,1);c=comb(s,a,tt,lift*np.sin(np.pi*np.clip(t*.9+.05,0,1))+.0003);d=unit(np.gradient(c,axis=0));out=unit(c-C0);sd=np.cross(d,out);w=(.0022+.0022*R.random())*(.6 if f else 1)*np.clip(np.minimum(t*5+.25,(1-t)*3+.12),0,1);p=np.r_[c-sd*w[:,None],c+sd*w[:,None]];i=np.arange(rings-1);q=np.r_[np.stack([i,i+rings,i+1],1),np.stack([i+1,i+rings,i+rings+1],1)];u0=.755+.17*R.random();u=np.r_[np.stack([0*t+u0,t*.95+.02],1),np.stack([0*t+u0+.065,t*.95+.02],1)];g=1.0+R.normal(0,.12);add(o,p,q,u,np.full((2*rings,3),g),np.full((2*rings,4),HB)*[1,0,0,0],np.tile([1.,0,0,0],(2*rings,1)),np.r_[out,out])
def plait(o,old,s,rings,sides,k_):
  """three strands, over and under"""
  m=np.isin(old['c'],[c for c in np.unique(old['c']) if (lambda q:q[:,1].min()<.3)(old['p'][old['c']==c])])&(np.sign(old['p'][:,0])==s);q=old['p'][m];J=old['j'][m];Wt=old['w'][m];tr=cKDTree(q);ys=np.linspace(q[:,1].min()+.012,.752,30);ce=np.array([q[np.abs(q[:,1]-y)<.022].mean(0) for y in ys]);ce[:,1]=ys;ce=gaussian_filter1d(ce,1.2,axis=0,mode='nearest');ce=ce[::-1];ce=np.r_[[ROOT(s)+[0,.004,0]],ce];L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(ce,axis=0),axis=1))];tot=L[-1];end=.80
  t=np.linspace(0,1,rings);cc=np.stack([np.interp(t*end*tot,L,ce[:,k]) for k in range(3)],1);d=unit(np.gradient(cc,axis=0));out=unit(np.stack([np.full(rings,s*.55),0*t,np.ones(rings)],1));out=unit(out-(out*d).sum(1)[:,None]*d);sd=np.cross(d,out);wd=(.0150-.0042*t)*sm(-.12,.06,t);turns=6.5
  def bone(p): _,i=tr.query(p,3);return J[i[:,0]],Wt[i[:,0]]
  for a in range(3):
    ph=2*np.pi*(turns*t+a/3);c=cc+sd*(wd*.62*np.sin(ph))[:,None]+out*(wd*.46*np.sin(2*ph))[:,None];dd=unit(np.gradient(c,axis=0));o1=unit(out-(out*dd).sum(1)[:,None]*dd);s1=np.cross(dd,o1);P_,U_,C_=[],[],[]
    for b in range(sides+1): w=b/sides*2*np.pi;P_.append(c+s1*(np.cos(w)*wd*.60)[:,None]+o1*(np.sin(w)*wd*.50)[:,None]);U_.append(np.stack([.02+.20*a+.20*b/sides+0*t,t*2.2%1*0+np.abs((t*4)%2-1)*.9+.05],1));C_.append(np.repeat((.62+.38*np.clip(.55+.6*np.sin(2*ph)*np.sin(w)+.35*np.sin(w),0,1))[:,None],3,1))
    p=np.concatenate(P_);i=np.arange((sides+1)*rings).reshape(sides+1,rings);qd=np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,4);j,w=bone(p);n=np.concatenate([s1*np.cos(b/sides*2*np.pi)+o1*np.sin(b/sides*2*np.pi) for b in range(sides+1)]);f=np.r_[qd[:,[0,2,1]],qd[:,[1,2,3]]];add(o,p,f,np.concatenate(U_),np.concatenate(C_),j,w,n)
  # the band and the tuft below it
  c0=cc[-1];d0=d[-1];rg=6;tt=np.linspace(0,1,rg);rest=(1-end)*tot*1.05+.012;cl=np.stack([np.interp(np.minimum(end*tot+rest*tt,tot),L,ce[:,k]) for k in range(3)],1)+d0*(np.maximum(0,end*tot+rest*tt-tot))[:,None];o0,s0=out[-1],sd[-1]
  for kind in ('tuft','band'):
    T=tt if kind=='tuft' else np.linspace(0,1,4);cp=cl if kind=='tuft' else c0+d0*((T-.5)*.0095)[:,None];rad=.0068+.0085*np.sin(np.pi*np.clip(T*.80+.06,0,1))-.0085*T**5 if kind=='tuft' else np.array([.0066,.0092,.0092,.0066]);sd2=8;P_,U_,N_=[],[],[]
    for b in range(sd2+1): w=b/sd2*2*np.pi;v=s0*np.cos(w)+o0*np.sin(w);P_.append(cp+v*(rad*(1+(.12*np.sin(5*w) if kind=='tuft' else 0)))[:,None]);N_.append(np.tile(v,(len(T),1)));U_.append(np.stack([.05+.5*b/sd2+0*T,T*.9+.05],1))
    p=np.concatenate(P_);i=np.arange((sd2+1)*len(T)).reshape(sd2+1,len(T));qd=np.stack([i[:-1,:-1],i[1:,:-1],i[:-1,1:],i[1:,1:]],-1).reshape(-1,4);j,w=bone(p);cc_=np.tile((.95-.35*np.repeat(0,1)),(len(p),3)) if kind=='tuft' else np.tile([.30,.24,.24],(len(p),1));add(o,p,np.r_[qd[:,[0,2,1]],qd[:,[1,2,3]]],np.concatenate(U_),cc_,j,w,np.concatenate(N_))
for k,(na,nt,rg,sd,nw,wr) in (('0',(56,16,40,6,110,6)),('1',(20,8,20,4,0,3))):
  old=G['hair'+k];o=dict(P=[],I=[],U=[],C=[],J=[],W=[],N=[],n0=0);
  if k=='1' and old['bones']!=G['hair0']['bones']: raise SystemExit('bones')
  for s in (1,-1): sheet(o,s,na,nt,1. if k=='0' else .5);wisps(o,s,nw,wr) if nw else None;plait(o,old,s,rg,sd,k)
  G['hair'+k]=dict(p=np.concatenate(o['P']),i=np.concatenate(o['I']),u=np.clip(np.concatenate(o['U']),0,1),col=np.clip(np.concatenate(o['C']),0,1.0),j=np.concatenate(o['J']),w=np.concatenate(o['W']),n=np.concatenate(o['N']),t={},bones=old['bones'])
h['n']=nrm(h);G['head1']['n']=nrm(G['head1'])
def tn(o): return {n:[np.clip(t,-.99,.99),np.clip(nrm(o,o['p']+t)-nrm(o),-1,1)*(np.linalg.norm(t,axis=1,keepdims=True)>1e-7)] for n,t in o['t'].items()}
# small leftovers of blouse and stockings under the skirt: they came through at the hips
def scraps(o):
  wd=np.unique(np.round(o['p']*20000).astype(int),axis=0,return_inverse=True)[1].ravel();a=wd[o['i']];n=wd.max()+1;_,l=cc(coo_matrix((np.ones(len(a)*2),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,2]])),(n,n)),False);l=l[wd];p=o['p'];bad=np.zeros(len(p),bool)
  for k in np.unique(l):
    m=l==k
    if m.sum()<60 and p[m][:,1].min()>-.45 and not (np.abs(p[m][:,0]).max()<.008 and p[m][:,2].min()>.115): bad|=m
  k=~bad[o['i']].any(1);print('scraps',(~k).sum());o['i']=o['i'][k]
scraps(G['body0'])
# the hems of blouse and bodice lie inside the waistband of the skirt, the blouse inside the bodice
def tuck(o):
  wd=np.unique(np.round(o['p']*20000).astype(int),axis=0,return_inverse=True)[1].ravel();a=wd[o['i']];n=wd.max()+1;_,l=cc(coo_matrix((np.ones(len(a)*2),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,2]])),(n,n)),False);l=l[wd];p=o['p'];tr=np.isin([o['bones'][j] for j in o['j'][:,0]],['pelvis','spine_01','spine_02','spine_03'])
  for k in np.unique(l):
    m=l==k;lo,hi=p[m][:,1].min(),p[m][:,1].max()
    if m.sum()<1500 or hi<.6 or lo<.1: continue
    blouse=hi>.70;v=m&tr&(p[:,1]<.36);q=1-(.11*sm(.222,.196,p[v][:,1])+(.045*sm(.35,.29,p[v][:,1]) if blouse else 0));c=np.array([0,-.005]);p[v]=np.c_[c[0]+(p[v][:,0]-c[0])*q,p[v][:,1],c[1]+(p[v][:,2]-c[1])*q];print('tucked','blouse' if blouse else 'bodice',v.sum())
tuck(G['body0'])
# ---------- skirt, stockings and boot tops anew, as clean rounds. The skirt was two layers that followed the thighs, so the legs came through it, and the
# stockings were cut-off trousers with ragged ends. Now the skirt is one cloth that hangs from the waist; the game lays it over the legs (hem.ts), marked by `s`.
def parts(o):
  wd=np.unique(np.round(o['p']*20000).astype(int),axis=0,return_inverse=True)[1].ravel();a=wd[o['i']];n=wd.max()+1;_,l=cc(coo_matrix((np.ones(len(a)*2),(np.r_[a[:,0],a[:,1]],np.r_[a[:,1],a[:,2]])),(n,n)),False);return l[wd]
def skirt_of(o):
  l=parts(o);p=o['p'];skirt=legs=None;tops=[]
  for k in np.unique(l):
    m=l==k;lo,hi=p[m].min(0),p[m].max(0);t=m[o['i'][:,0]].sum()
    if lo[1]<-.5 and .15<hi[1]<.3 and t>100: skirt=m
    elif lo[1]<-.8 and -.2<hi[1]<.05 and hi[0]>.2 and lo[0]<-.2: legs=m
    elif -1<lo[1]<-.85 and -.75<hi[1]<-.65: tops.append(m)
  return skirt,legs,tops
def ringw(o,m,y,h=.035):
  p=o['p'][m];k=np.exp(-((p[:,1]-y)/h)**2);k[abs(p[:,1]-y)>3*h]=0;b=np.zeros(len(o['bones']))
  for c in range(4): np.add.at(b,o['j'][m][:,c],o['w'][m][:,c]*k)
  return b/max(b.sum(),1e-9)
def loft(rows,U,close=True):
  """rows: list of (n,3) rings from above; U(k,a) picture place"""
  P=np.concatenate([np.r_[r,r[:1]] for r in rows]);n=len(rows[0])+1;I=[]
  for k in range(len(rows)-1):
    for a in range(n-1): q=k*n+a;I+=[[q,q+n,q+1],[q+1,q+n,q+n+1]]
  uv=np.array([U(k/(len(rows)-1),a/(n-1)) for k in range(len(rows)) for a in range(n)]);return P,np.array(I),uv
def sew(o,ref):
  far=o is not ref;sk,lg,tp=ref['parts'];bones=ref['bones'];pel=bones.index('pelvis');out=[];p=ref['p'];nx=22 if far else 60;ny=6 if far else 14
  # how far out the old skirt hung, by height and direction
  Y=np.linspace(.214,-.556,40);A=np.linspace(-np.pi,np.pi,73)[:-1];q=p[sk];ang=np.arctan2(q[:,0],q[:,2]);r=np.hypot(q[:,0],q[:,2]);D=np.zeros((40,72))
  for i,y in enumerate(Y):
    d=((q[:,1]-y)/.06)**2;e=(ang[:,None]-A[None]+np.pi)%(2*np.pi)-np.pi;k=np.exp(-d[:,None]-(e/.16)**2);D[i]=(k*r[:,None]**8).sum(0)/np.maximum(k.sum(0),1e-9)
  D=D**(1/8);D=gaussian_filter1d(gaussian_filter1d(D,2.2,axis=1,mode='wrap'),2.0,axis=0,mode='nearest')
  rows=[];GG=[];T=np.linspace(0,1,ny)
  for t in T:
    y=.214-.770*t;f=t*39;i=min(int(f),38);d=D[i]*(1-f+i)+D[i+1]*(f-i);th=np.arange(nx)/nx*2*np.pi-np.pi;x=(th+np.pi)/(2*np.pi)*72;j=x.astype(int)%72;rr=d[j]*(1-x%1)+d[(j+1)%72]*(x%1)
    # folds, gathered at the band, wider and deeper below
    g=np.sin(9*th+.7*np.sin(2*th+1))*.55+np.sin(14*th+1.3+.9*np.sin(3*th))*.45;rr=rr*(1+.05*sm(.02,.9,t)*g*(0 if far else 1))+.004*g*sm(.0,.08,t)*sm(.5,.1,t)*(0 if far else 1);GG.append(np.clip(.5+.5*g*(sm(0,.12,t)*.45+.55*t)-.18*sm(.10,.0,t),0,1));rows.append(np.stack([np.sin(th)*rr,np.full(nx,y)-.006*g*sm(.8,1,t),np.cos(th)*rr],1))
  # the band is turned in, so nobody looks into it
  top=rows[0].copy();top[:,[0,2]]*=.80;top[:,1]-=.02;rows=[top]+rows;P,I,uv=loft(rows,lambda k,a:(.325+.20*abs((a*4)%2-1),.485+.09*k));W=[]
  for yy in P[:,1]:
    b=ringw(ref,sk,yy) if yy>.0 else np.eye(len(bones))[pel];k=sm(.02,.14,yy);W.append(b*k+np.eye(len(bones))[pel]*(1-k))
  GG=[GG[0]*0]+GG;out.append((P,I,uv,np.array(W),.56+.44*np.concatenate([np.r_[x,x[:1]] for x in GG])))  # how high on a fold: 0.56 in the valley, 1 on its back
  # legs: the middle and the roundness of the old ones, by height
  for s in (-1,1):
    m=lg&(p[:,0]*s>.004);ys=np.linspace(-.14,-.865,8 if far else 17);n=7 if far else 14;q=p[m];mid=[];rad=[]
    for y in ys:
      k=np.exp(-((q[:,1]-y)/.03)**2)+1e-12;lo=[];c=np.array([np.average(q[:,0],weights=k),np.average(q[:,2],weights=k)]);
      sel=abs(q[:,1]-y)<.045;c=np.array([(q[sel][:,0].min()+q[sel][:,0].max())/2,(q[sel][:,2].min()+q[sel][:,2].max())/2]) if sel.sum()>5 else c;mid.append(c);rad.append(np.percentile(np.hypot(q[sel][:,0]-c[0],q[sel][:,2]-c[1]),55) if sel.sum()>5 else .07)
    mid=gaussian_filter1d(np.array(mid),1.6,axis=0,mode='nearest');rad=gaussian_filter1d(np.minimum(np.array(rad),.088),1.4,mode='nearest');ank=sm(-.60,-.80,ys);rad=rad*(1-ank)+.056*ank
    th=np.arange(n)/n*2*np.pi;rows=[np.stack([c[0]+np.sin(th)*r,np.full(n,y),c[1]+np.cos(th)*r],1) for c,r,y in zip(mid,rad,ys)];P,I,uv=loft(rows,lambda k,a:(.33+.18*k,.398+.02*abs((a*2)%2-1)));w=np.array([ringw(ref,m,yy) for yy in ys]);out.append((P,I,uv,np.repeat(w,n+1,0),0.));LEG[s]=(ys,mid,rad)
    # the boot goes up over the ankle and ends in a clean rim
    t=[x for x in tp if p[x][:,0].mean()*s>0][0];ys2=np.array([-.70,-.695,-.72,-.78,-.83,-.875,-.905]) if not far else np.array([-.70,-.78,-.89]);C=np.array([[np.interp(-y,-ys,mid[:,0]),np.interp(-y,-ys,mid[:,1])] for y in ys2]);rr=np.interp(-ys2,-ys,rad)+(np.array([.001,.0095,.010,.011,.013,.017,.020]) if not far else np.array([.011,.012,.018]));rows=[np.stack([c[0]+np.sin(th)*r,np.full(n,y),c[1]+np.cos(th)*r*(1+.10*sm(-.80,-.90,y))],1) for c,r,y in zip(C,rr,ys2)]
    P,I,uv=loft(rows,lambda k,a:(.836+.010*abs((a*2)%2-1),.262+.030*k));w=np.array([ringw(ref,t,yy,.05) for yy in ys2]);out.append((P,I,uv,np.repeat(w,n+1,0),0.))
  return out
LEG={};G['body0']['parts']=skirt_of(G['body0']);DR={}
for k in ('body0','body1'):
  o=G[k];S_=skirt_of(o) if k=='body1' else o['parts'];L_=sew(o,G['body0']);cut=S_[0]|S_[1]
  for t in S_[2]: cut|=t
  o['drop']=cut;DR['dress'+k[-1]]=L_
for k in ('body0','body1'):
  o=G[k];i=o['i'][~o['drop'][o['i']].any(1)];v,q=np.unique(i,return_inverse=True);o['i']=q.reshape(-1,3)
  for x in ('p','n','u','j','w','c','wd'):
    if x in o: o[x]=o[x][v]
  P=[];I=[];U_=[];W_=[];S1=[];b=0
  for (p,i,u,w,s) in DR['dress'+k[-1]]: P.append(p);I.append(i+b);U_.append(u);W_.append(w);S1.append(np.ones(len(p))*s);b+=len(p)
  w=np.concatenate(W_);j=np.argsort(-w,1)[:,:4];w=np.take_along_axis(w,j,1);w/=w.sum(1,keepdims=True);d=dict(p=np.concatenate(P),i=np.concatenate(I),u=np.concatenate(U_),j=np.where(w>0,j,0),w=w,s=np.concatenate(S1),t={},bones=o['bones']);d['n']=nrm(d);G['dress'+k[-1]]=d;print('dress'+k[-1],len(d['i']))
J={}
for k in ('body0','body1','dress0','dress1','head0','head1','hair0','hair1','fuzz0'):
  o=G[k];f=lambda a:np.asarray(a).ravel().round(6).tolist();tt=tn(o) if k in ('head0','fuzz0') else {}
  if 'col' in o: o['col']=np.clip(o['col'],0,1)
  if k[-1]=='1': o['p']=(o['p']-FAR[1])/FAR[0]
  J[k]=dict(p=f(o['p']),n=f(o['n']),u=f(np.clip(o['u'],0,1)),j=np.asarray(o['j']).ravel().astype(int).tolist(),w=f(o['w']),i=np.asarray(o['i']).ravel().tolist(),t={n:[f(a),f(b)] for n,(a,b) in tt.items()},col=f(o['col']) if 'col' in o else None,s=f(o['s']) if 's' in o else None);print(k,len(o['i']),'triangles',len(o['p']),'points',np.abs(o['p']).max().round(3))
json.dump(J,open(W+'/new.json','w'))

"""Old Tove's clothes made new on the finished figure (tove_r5.glb from the people makers): face, hands and boots stay.
   in: WORK/geo.json (../pia/dump.mjs of tove_r5.glb); out: WORK/new.json, WORK/wool.png for write.mjs
   Before: coat, hood and skirt were cut from hundreds of small pieces, with lumps, ragged edges and a foot through the hem.
   Now: coat with its sleeves is ONE surface (two soft volumes run into each other), and so is the hood with its rolled rim; belt, collar, placket, buttons
   and cuffs are clean strips laid on it; the skirt is one cloth that the game lays over her legs (hem.ts, `s`)."""
import sys,json,os,numpy as np,cv2
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'../pia'))
from geo import *
from skimage.measure import marching_cubes
W=sys.argv[1];G0=load(W+'/geo.json');G={k.lstrip('_').replace('tove_',''):v for k,v in G0.items()};B=G['body0']['bones'];ID={b:i for i,b in enumerate(B)}
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1));at=lambda xs,ys:(lambda v:np.interp(v,xs,ys))
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
# ---------- the measures of her coat: half width, half depth and middle by height (1 here is 0.797 m)
Y=[.10,.17,.24,.34,.44,.52,.58,.62,.65,.675,.70,.74]
AX=at(Y,[.222,.206,.200,.194,.204,.210,.196,.178,.150,.122,.104,.090]);ZF=at(Y,[.170,.166,.170,.174,.180,.164,.142,.128,.119,.112,.104,.09]);ZB=at(Y,[-.170,-.160,-.150,-.135,-.133,-.136,-.130,-.118,-.100,-.084,-.070,-.060])
def ring(y,th,grow=0.):
  """distance of the coat from the middle line, in the direction th (0 is ahead)"""
  a=AX(y)+grow;f,b=ZF(y)+grow,-ZB(y)+grow;s,c=np.sin(th),np.cos(th);d=np.where(c>0,f,b);return 1/np.sqrt((np.abs(s)/a)**2+(np.abs(c)/d)**2)
def torso(p):
  x,y,z=p[...,0],p[...,1],p[...,2];th=np.arctan2(x,z);r=np.hypot(x,z)
  # cloth: soft pulls towards the belt, and the back a little fuller above it
  fold=.0035*np.sin(9*th+.8*np.sin(2*th))*sm(.42,.22,y)+.007*sm(.17,.25,y)*sm(.42,.27,y);R=ring(y,th)+fold;e=.004;sl=(ring(y+e,th)-ring(y-e,th))/(2*e);return (r-R)/np.sqrt(1+sl**2)
SX=[.10,.17,.25,.36,.45,.50,.58,.66,.74];SR=at(SX,[.074,.084,.077,.068,.066,.066,.061,.056,.052])
def sleeve(p):
  x=np.abs(p[...,0]);y=p[...,1]-(.579-.004*sm(.2,.7,x));z=p[...,2]-.027;r=np.hypot(y,z);a=np.arctan2(z,y);sg=np.sign(p[...,0])
  # creases at the crook of the arm and above the cuff
  w=np.exp(-((x-.463)/.055)**2)*(.6+.4*np.cos(a-1.2));f=.0042*w*np.sin(x*175+2.2*np.cos(a)+sg)+.0026*sm(.56,.66,x)*np.sin(x*150+1.5*np.sin(a)+2*sg)+.0022*sm(.18,.28,x)*sm(.42,.3,x)*np.sin(x*70+3*np.cos(a+.5)+sg)
  return r-SR(x)-f
def coat(p): x=np.abs(p[...,0]);s=np.maximum(sleeve(p),.12-x);return smin(torso(p),s,.045)
def grid(f,lo,hi,h):
  ax=[np.arange(l,u+h,h) for l,u in zip(lo,hi)];P=np.stack(np.meshgrid(*ax,indexing='ij'),-1);v=f(P);p,i,_,_=marching_cubes(v,0.,spacing=(h,)*3);p=p+np.array(lo);e=1e-3;n=np.stack([f(p+e*np.eye(3)[k])-f(p-e*np.eye(3)[k]) for k in range(3)],1);n/=np.linalg.norm(n,axis=1,keepdims=True);q=p[i];fn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);
  if ((fn*n[i[:,0]]).sum(1)>0).mean()<.5: i=i[:,::-1]
  return p,n,i
def only(p,n,i,m): i=i[m[i].all(1)];v,q=np.unique(i,return_inverse=True);return p[v],n[v],q.reshape(-1,3)
def w4(d):
  """dict bone -> weights"""
  M=np.stack([d[k] for k in d],1);J=np.array([ID[k] for k in d]);
  if M.shape[1]<4: J=np.r_[J,np.zeros(4-M.shape[1],int)];M=np.c_[M,np.zeros((len(M),4-M.shape[1]))]
  o=np.argsort(-M,1)[:,:4];w=np.take_along_axis(M,o,1);w=w/np.maximum(w.sum(1,keepdims=True),1e-9);return np.where(w>0,J[o],0),w
def trunk(p):
  """the way her back goes, by height"""
  y=p[:,1];a=sm(.10,.17,y);b=sm(.17,.28,y);c=sm(.27,.40,y);d={'pelvis':1-a,'spine_01':a*(1-b),'spine_02':b*(1-c),'spine_03':c.copy()};cl=.55*sm(.46,.60,y)*sm(.05,.16,np.abs(p[:,0]));
  for e,s in (('l',1),('r',-1)): k=cl*(p[:,0]*s>0);d['clavicle_'+e]=k
  for k in ('pelvis','spine_01','spine_02','spine_03'): d[k]=d[k]*(1-cl)
  return d
def coatw(p):
  d=trunk(p);x=np.abs(p[:,0]);arm=sm(-.030,.085,torso(p)-np.maximum(sleeve(p),.12-x));el=sm(.395,.53,x);hd=.55*sm(.69,.735,x)
  for k in d: d[k]=d[k]*(1-arm)
  for e,s in (('l',1),('r',-1)): m=arm*(p[:,0]*s>0);d['upperarm_'+e]=m*(1-el);d['lowerarm_'+e]=m*el*(1-hd);d['hand_'+e]=m*hd
  return w4(d)
OUT={}
def piece(l,p,i,n=None,jw=None,col=None,s=0.,both=False):
  p=np.asarray(p,float);i=np.asarray(i)
  if n is None:
    wd=np.unique(np.round(p*20000).astype(int),axis=0,return_inverse=True)[1].ravel();f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);n=np.zeros((wd.max()+1,3))
    for k in range(3): np.add.at(n,wd[i[:,k]],f)
    n=n[wd];n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
  j,w=jw if jw is not None else coatw(p);col=np.ones((len(p),3)) if col is None else np.broadcast_to(np.asarray(col,float).reshape(-1,3) if np.ndim(col)>1 or np.size(col)==3 else np.repeat(np.asarray(col,float)[:,None],3,1),(len(p),3));OUT.setdefault(l,[]).append(dict(p=p,i=i,n=n,j=j,w=w,col=col,s=np.broadcast_to(np.asarray(s,float),(len(p),)).copy()))
def loft(rows,close=True):
  rows=[np.r_[r,r[:1]] if close else np.asarray(r) for r in rows];n=len(rows[0]);I=[]
  for k in range(len(rows)-1):
    for a in range(n-1): q=k*n+a;I+=[[q,q+n,q+1],[q+1,q+n,q+n+1]]
  return np.concatenate(rows),np.array(I)
def outward(p,i,c):
  """turned so that it looks away from c(p)"""
  q=p[i];f=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);m=q.mean(1);return i if ((f*(m-c(m))).sum(1)>0).mean()>.5 else i[:,::-1]
axis=lambda m:np.stack([0*m[:,0],m[:,1],0*m[:,2]+.01],1)
# ---------- coat
for l,h in (('0',.011),('1',.022)):
  p,n,i=grid(coat,(-.76,.12,-.2),(.76,.74,.22),h);p,n,i=only(p,n,i,(p[:,1]>.15)&(p[:,1]<.706)&(np.abs(p[:,0])<.712));x=np.abs(p[:,0]);ao=1-.38*sm(.055,.0,np.abs(torso(p)-sleeve(p)))*sm(.60,.50,p[:,1])*sm(.12,.17,x)-.30*sm(.655,.70,p[:,1])*sm(.16,.10,x)-.25*sm(.235,.19,p[:,1])
  # creases darker in the valley
  c0=np.where(x>.22,sleeve(p)+0*x,0.);r=np.hypot(p[:,1]-.577,p[:,2]-.027)-SR(x);ao=ao+np.where(x>.24,np.clip(r/.004,-1,1)*.13,0);piece(l,p,i,n,None,np.clip(ao,.45,1.08))
def strip(y0,y1,k,na,off,thick,th0=-np.pi,th1=np.pi,close=True):
  th=np.linspace(th0,th1,na,endpoint=not close);rows=[]
  for y,o in [(y0,-.006),(y0,off*.7),(y0+(y1-y0)*.12,off)]+[(y0+(y1-y0)*q,off+.0015*np.sin(np.pi*q)) for q in np.linspace(.12,.88,k)[1:-1]]+[(y0+(y1-y0)*.88,off),(y1,off*.7),(y1,-.006)]: R=ring(y,th)+o+.0035*np.sin(9*th+.8*np.sin(2*th))*sm(.42,.22,y);rows.append(np.stack([np.sin(th)*R,np.full(na,y),np.cos(th)*R],1))
  return loft(rows,close)
def beltw(p): a=sm(.12,.21,p[:,1])*.7+.15;return w4({'pelvis':1-a,'spine_01':a})
for l,na in (('0',52),('1',18)):
  p,i=strip(.142,.212,4,na,.013,0);piece(l,p,outward(p,i,axis),None,beltw(p),np.r_[np.full(na+1,.5),np.full(len(p)-2*(na+1),1.0),np.full(na+1,.5)])
# the edge where the coat is closed, from the collar to the belt, on her left over her right
def onfront(x,y,o): 
  z=np.full(np.broadcast(x,y).shape,.12);x=np.broadcast_to(x,z.shape).astype(float);y=np.broadcast_to(y,z.shape).astype(float)
  for _ in range(30): z=z-torso(np.stack([x,y,z],-1))
  return np.stack([x,y,z+o],-1)
ys=np.linspace(.205,.672,16);rows=[onfront(np.full(16,x),ys,o) for x,o in ((-.018,.0005),(-.0175,.0052),(-.012,.0062),(.012,.0062),(.030,.0045),(.034,.0002))];p,i=loft(rows,False);piece('0',p,outward(p,i,axis),None,None,np.r_[np.full(16,.42),np.full(16,.8),np.full(16,1.02),np.full(16,1.0),np.full(16,1.),np.full(16,.9)])
for y in (.275,.375,.475,.575):
  c=onfront(np.array(.004),np.array(y),.0068);e=onfront(np.array(.004),np.array(y+.01),.0068)-onfront(np.array(.004),np.array(y-.01),.0068);e/=np.linalg.norm(e);sx=np.array([1.,0,0]);nn=np.cross(sx,e);a=np.arange(12)/12*2*np.pi;rows=[c+np.outer(np.cos(a)*r,sx)+np.outer(np.sin(a)*r,e)+nn*h for r,h in ((.0128,-.001),(.0135,.0025),(.0118,.0048),(.0085,.0040),(.0030,.0036),(.0001,.0036))];p,i=loft(rows);
  piece('0',p,outward(p,i,lambda m:c-nn*.02+0*m),None,None,np.repeat(np.array([[.20,.18,.18],[.42,.36,.34],[.60,.50,.46],[.36,.30,.28],[.40,.34,.32],[.22,.2,.2]]),13,0))
# cuffs, turned in
for s in (1,-1):
  for l,n in (('0',22),('1',9)):
    a=np.arange(n)/n*2*np.pi;rows=[]
    for x,o in ((.668,-.004),(.669,.0045),(.676,.0065),(.712,.0062),(.7205,.004),(.7225,-.0015),(.719,-.0075),(.690,-.0125)): r=SR(x)+o;rows.append(np.stack([np.full(n,x*s),.579-.004+np.cos(a)*r,.027+np.sin(a)*r],1))
    p,i=loft(rows);i=outward(p[:(n+1)*4],loft(rows[:4])[1],lambda m:m*[1,0,0]+[0,.575,.027]) if False else i;f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);m=p[i].mean(1);g=(np.abs(m[:,0])>.67)&(np.abs(m[:,0])<.71)&(np.hypot(m[:,1]-.575,m[:,2]-.027)>SR(.7));flip=((f*(m*[0,1,1]-[0,.575,.027])).sum(1)[g]<0).mean()>.5;i=i[:,::-1] if flip else i;piece(l,p,i,None,None,np.repeat([.45,.75,1.,1.,.95,.7,.4,.25],n+1))
# ---------- collar: it stands round the neck and falls over on the coat, two soft points in front
def collarw(p): d=trunk(p);u=.35*sm(.66,.72,p[:,1])*sm(.17,.1,np.hypot(p[:,0],p[:,2]));d={k:v*(1-u) for k,v in d.items()};d['neck_01']=u;return w4(d)
for l,na in (('0',56),('1',16)):
  g=.05;th=np.linspace(g,2*np.pi-g,na);ph=np.minimum(th,2*np.pi-th);c,s=np.cos(th),np.sin(th)
  el=lambda a,f,b,cz=.018:1/np.sqrt((np.abs(s)/a)**2+(np.abs(c)/np.where(c>0,f,b))**2);drop=.052+.040*np.exp(-((ph-.42)/.30)**2);top=.712+.012*sm(.6,2.2,ph);rows=[];co=[]
  for y,(a,f,b),k in ((.672+0*th,(.110,.100,.080),.45),(top-.008,(.110,.096,.084),.6),(top,(.114,.101,.089),.9),(top+.0015,(.119,.107,.095),1.05)): r=el(a,f,b);rows.append(np.stack([s*r,y,.004+c*r],1));co.append(k)
  for q,o,k in ((.12,.020,1.05),(.35,.016,1.),(.65,.012,1.),(.92,.010,1.),(1.,.008,.95),(1.,.002,.6)):
    y=top-(top-.688+drop)*q;r=np.maximum(ring(y,th)+o,el(.119,.107,.095)+.004)
    P_=np.stack([s*r,y,c*r],1)
    for _ in range(12): v=coat(P_);g=np.stack([coat(P_+1e-3*np.eye(3)[k_])-coat(P_-1e-3*np.eye(3)[k_]) for k_ in range(3)],1);P_=P_+g/np.linalg.norm(g,axis=1,keepdims=True)*np.maximum(o-v,0)[:,None]   # it lies on the shoulder too
    rows.append(P_);co.append(k)
  p,i=loft(rows,False);i=i[::1];f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);m=p[i].mean(1);o=np.arange(len(i))//(2*(na-1))>=4;i=i if ((f*(m-axis(m))).sum(1)[o]>0).mean()>.5 else i[:,::-1];piece(l,p,i,None,collarw(p),np.repeat(co,na))
# ---------- hood: a soft shell round head and nape, open in front, its rim rolled
HC=np.array([0,.866,.022])
def hoodv(p):
  x,y,z=p[...,0],p[...,1],p[...,2]
  dz=z-HC[2];rz=np.where(dz>0,.175,.128);q=np.sqrt((x/.1445)**2+((y-HC[1])/.146)**2+(dz/rz)**2);head=(q-1)*.140
  a=np.interp(y,[.62,.68,.72,.78,.84],[.104,.104,.110,.128,.140]);f=np.interp(y,[.62,.68,.72,.78,.84],[.092,.092,.100,.122,.140]);b=np.interp(y,[.62,.68,.72,.78,.84],[.070,.072,.088,.112,.125]);th=np.arctan2(x,z-.006);r=np.hypot(x,z-.006);R=1/np.sqrt((np.sin(th)/a)**2+(np.cos(th)/np.where(np.cos(th)>0,f,b))**2);R=R+.0035*np.sin(11*th+1.2*np.sin(3*th))*sm(.80,.74,y);neck=np.maximum((r-R)*.93,np.maximum(y-.86,.55-y))
  bag=(np.sqrt((x/.098)**2+((y-.765)/.075)**2+((z+.055)/.082)**2)-1)*.08
  return smin(smin(head,neck,.035),bag,.04)
def hood(p):
  x,y,z=p[...,0],p[...,1],p[...,2];sh=np.abs(hoodv(p))-.0062;hh=np.where(y>.862,.121,.124);op=(np.sqrt((x/.104)**2+((y-.862)/hh)**2)-1)*.10;op=np.maximum(op,.045-z)  # inside the opening: minus
  k=.012;h=np.clip(.5-.5*(sh+op)/k,0,1);return sh*(1-h)+(-op)*h+k*h*(1-h)
def hoodw(p): y=p[:,1];h=sm(.715,.80,y);n=1-h;s=sm(.735,.675,y)*.75;return w4({'Head':h,'neck_01':n*(1-s),'spine_03':n*s})
for l,h in (('0',.0062),('1',.0125)):
  if l=='1': f=lambda p:np.maximum(hoodv(p)-.0062,-((np.sqrt((p[...,0]/.104)**2+((p[...,1]-.862)/.122)**2)-1)*.10)*0-9)
  p,n,i=grid(hood if l=='0' else (lambda p:np.maximum(np.maximum(np.abs(hoodv(p))-.0085,-np.maximum((np.sqrt((p[...,0]/.104)**2+((p[...,1]-.862)/.122)**2)-1)*.10,.045-p[...,2])),-9)),(-.18,.66,-.18),(.18,1.05,.23),h);ins=hoodv(p)<0;p,n,i=only(p,n,i,p[:,1]>.669);ins=hoodv(p)<-.001;rim=(np.sqrt((p[:,0]/.104)**2+((p[:,1]-.862)/.122)**2)-1)*.10;dp=np.where(ins,.62-.30*sm(.0,.05,.10-p[:,2]),1.);th=np.arctan2(p[:,0],p[:,2]);f=.0035*np.sin(11*th+1.2*np.sin(3*th))*sm(.80,.74,p[:,1]);piece(l,p,i,n,hoodw(p),np.clip(dp+f*32-.28*sm(.735,.69,p[:,1]),.2,1.06))
# ---------- skirt
SY=[-.86,-.62,-.38,-.18,.0,.10,.19];SA=at(SY,[.350,.320,.296,.282,.264,.236,.204]);SF=at(SY,[.315,.282,.254,.236,.218,.192,.166]);SB=at(SY,[-.330,-.292,-.262,-.242,-.222,-.196,-.158])
for l,nx,ny in (('0',84,17),('1',24,7)):
  th=np.sort(np.r_[np.linspace(-np.pi,np.pi,nx-3,endpoint=False),.050,.058,.075]) if l=='0' else np.linspace(-np.pi,np.pi,nx,endpoint=False);rows=[];gg=[]
  for t in np.linspace(0,1,ny):
    y=.19-1.05*t;s,c=np.sin(th),np.cos(th);r=1/np.sqrt((np.abs(s)/SA(y))**2+(np.abs(c)/np.where(c>0,SF(y),-SB(y)))**2);g=np.sin(7*th+.9*np.sin(2*th+1))*.6+np.sin(12*th+1.3+.9*np.sin(3*th))*.4;fr=1-.75*np.exp(-(th/.45)**2);g=g*fr
    r=r*(1+.045*sm(.03,.95,t)*g)
    if l=='0': r=r+.0055*np.where(th<=.0505,1,0)*np.exp(-((th-.05)/.35)**2)*sm(0,.05,t)   # the coat closes over itself down to the hem
    G_=np.clip(.62+.38*g*(sm(0,.15,t)*.4+.6*t),0,1)*(1 if l=='1' else 1-.75*((th>.051)&(th<.0745)))-.25*sm(.10,.0,t);gg.append(np.clip(G_,0,1));rows.append(np.stack([s*r,np.full(len(th),y)-.005*g*sm(.85,1,t),c*r],1))
  top=rows[0].copy();top[:,[0,2]]*=.84;top[:,1]-=.015;rows=[top]+rows;gg=[gg[0]*0]+gg;p,i=loft(rows);i=outward(p,i,axis);k=sm(.12,.20,p[:,1])*.5;piece(l,p,i,None,w4({'pelvis':1-k,'spine_01':k}),None,.56+.44*np.concatenate([np.r_[x,x[:1]] for x in gg]))
# ---------- the line of her hair: single grey hairs rooted on her forehead, combed back over the cap of hair, some loose at the temples
def strands(seed=3):
  from scipy.spatial import cKDTree
  R=np.random.default_rng(seed);h=G['hair0'];hd=G['head0'];C=np.array([0,.872,.030]);un=lambda v:v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-9);cap=max(np.unique(h['c']),key=lambda c:(h['c'][h['i'][:,0]]==c).sum())
  def dense(o,T):
    a,b,c=[o['p'][T[:,k]] for k in range(3)];u=R.random((10,len(T),1));v=R.random((10,len(T),1));f=u+v>1;u=np.where(f,1-u,u);v=np.where(f,1-v,v);return (a+(b-a)*u+(c-a)*v).reshape(-1,3)
  T=h['i'][h['c'][h['i'][:,0]]==cap];cs=dense(h,T);hs=dense(hd,hd['i']);A=np.r_[cs,hs];ta=cKDTree(un(A-C));ra=np.linalg.norm(A-C,axis=1)
  def rad(d): _,i=ta.query(d,14);return ra[i].max(-1)
  tc=cKDTree(un(cs-C));P=[];I=[];Col=[];N=[];b=0;n=0
  # where the cap begins in front: go down from the crown in many directions
  az=np.linspace(-1.75,1.75,141);el=np.linspace(1.25,-.5,220);edge=[]
  for a in az:
    d=np.stack([np.sin(a)*np.cos(el),np.sin(el),np.cos(a)*np.cos(el)],1);q,_=tc.query(d);k=np.nonzero(q>.045)[0];edge.append(el[k[0]] if len(k) else -.5)
  edge=np.convolve(np.pad(edge,4,mode='edge'),np.ones(9)/9,'valid');print('hair begins at',np.round(edge[::20],2))
  for k in range(540):
    if k<370: a=R.uniform(-1.6,1.6);e0=np.interp(a,az,edge)+R.normal(-.012,.028);ln=R.uniform(.25,.75);w=R.uniform(.00045,.0010)
    else: a=R.uniform(-1.5,1.5);e0=np.interp(a,az,edge)+R.uniform(.05,.55);ln=R.uniform(.5,1.1);w=R.uniform(.0010,.0021)
    m=5;t=np.linspace(0,1,m);sd=np.sign(a) if abs(a)>.03 else R.choice([-1,1])
    # from the middle outwards and back, as the comb went; up over the crown only a little
    e=e0+(.30*np.sin(np.pi*min(1,abs(a)/1.9+.25))*t-.28*t*t*min(1,abs(a)+.35))*ln*1.6+R.normal(0,.006)*np.sin(6*t);aa=a+sd*ln*t*(1.25)/np.maximum(np.cos(e),.35)*.8;d=np.stack([np.sin(aa)*np.cos(e),np.sin(e),np.cos(aa)*np.cos(e)],1);r=rad(d);r=np.convolve(np.pad(r,1,mode='edge'),[.25,.5,.25],'valid')
    c=C+d*(r+.0006+(.0018+.0022*R.random())*np.sin(np.pi*np.clip(t*.95+.03,0,1)))[:,None];tg=un(np.gradient(c,axis=0));s_=un(np.cross(tg,d));ww=w*np.clip(np.minimum(t*5+.12,(1-t)*3+.1),0,1)[:,None];P.append(np.r_[c-s_*ww,c+s_*ww]);N.append(np.r_[un(d-.35*s_),un(d+.35*s_)]);q=np.arange(m-1);I.append(np.r_[np.stack([q,q+m,q+1],1),np.stack([q+1,q+m,q+m+1],1)]+b);b+=2*m;g=R.choice([.20,.30,.42,.56],p=[.15,.3,.35,.2])*R.uniform(.85,1.15);Col.append(np.tile(np.array([1.,.97,.93])*g,(2*m,1)))
  p=np.concatenate(P);hid=False;return dict(p=p,n=np.concatenate(N),i=np.concatenate(I),j=np.tile([ID['Head'],0,0,0],(len(p),1)),w=np.tile([1.,0,0,0],(len(p),1)),col=np.concatenate(Col))
# ---------- what stays: hands, throat, boots and what is seen of the stockings
def skin_part(o,l):
  p=o['p'];T=o['i'];c=o['c'];x,y=np.abs(p[:,0]),p[:,1];cx=c[T[:,0]];keep=np.zeros(len(T),bool)
  for k in np.unique(cx):
    v=np.unique(T[cx==k]);lo,hi=p[v].min(0),p[v].max(0);q=np.abs(p[v][:,0])
    if q.min()>.695: keep|=cx==k                                    # hands
    elif hi[1]<-.60: keep|=cx==k                                    # boots
    elif lo[1]<-.75 and hi[1]<.1 and hi[2]<.2 and lo[2]>-.2: keep|=(cx==k)&(y[T].max(1)<-.30)   # stockings
    elif l=='0' and .40<lo[1]<.45 and hi[1]>.74 : keep|=(cx==k)&(y[T].min(1)>.60)  # throat
  print('kept',keep.sum(),'of',len(T));return keep
J={}
def out(k,o,extra={}):
  f=lambda a:np.asarray(a,float).ravel().round(6).tolist();J[k]=dict(p=f(o['p']),n=f(o['n']),j=np.asarray(o['j']).ravel().astype(int).tolist(),w=f(o['w']),i=np.asarray(o['i']).ravel().tolist(),**extra);print(k,len(o['i']),'triangles',len(o['p']),'points')
FAR=None
for l in '01':
  o=G['body'+l];kp=skin_part(o,l) if l=='0' else None
  if l=='0': i=o['i'][kp];v,q=np.unique(i,return_inverse=True);out('body0',dict(p=o['p'][v],n=o['n'][v],j=o['j'][v],w=o['w'][v],i=q.reshape(-1,3)),dict(u=o['u'][v].ravel().round(6).tolist()))
  else:
    p=o['p'];x=np.abs(p[:,0]);y=p[:,1];T=o['i'];im=cv2.imread(W+'/body.png')[...,:3].astype(int);S=im.shape[0];uu=np.clip((o['u'][T].mean(1)*S).astype(int),0,S-1);lum=im[uu[:,1],uu[:,0]].sum(1);kp=(x[T].min(1)>.70)|(y[T].max(1)<-.58)&(lum<150)&(p[T][...,2].max(1)<.24)&(np.hypot(np.abs(p[T][...,0].mean(1))-.22,p[T][...,2].mean(1)-.05)<.16);i=T[kp];v,q=np.unique(i,return_inverse=True);out('body1',dict(p=p[v],n=o['n'][v],j=o['j'][v],w=o['w'][v],i=q.reshape(-1,3)),dict(u=o['u'][v].ravel().round(6).tolist()))
  P=OUT[l];b=0;I=[]
  for q in P: I.append(q['i']+b);b+=len(q['p'])
  c={k:np.concatenate([q[k] for q in P]) for k in ('p','n','j','w','col','s')};c['i']=np.concatenate(I)
  if l=='1': c['p']=(c['p']*.796632+[.000501,-.012049,-.006618])/.784558  # the far figure is stored in a slightly other measure (its bind matrices)
  out('coat'+l,c,dict(col=np.clip(c['col'],0,1.06).ravel().round(4).tolist(),s=c['s'].round(4).tolist(),parts=[len(q['i']) for q in P]))
o=strands();out('fuzz0',o,dict(col=o['col'].ravel().round(4).tolist()))
json.dump(J,open(W+'/new.json','w'))
# ---------- the wool: a tile of 0.16 m, thick fibres in all directions, a hint of twill, single light and dark hairs
R=np.random.default_rng(5);N=512;H=np.zeros((N,N),np.float32)
def hairs(n,a,b,wid,L):
  global H
  for k in range(n):
    x,y=R.random(2)*N;t=R.normal(.75,.75) if R.random()<.6 else R.random()*np.pi;l=L*(.5+R.random());c=R.normal(0,.6);v=R.uniform(a,b);s=np.linspace(-.5,.5,7);X=x+l*s*np.cos(t)-l*c*s*s*np.sin(t);Y_=y+l*s*np.sin(t)+l*c*s*s*np.cos(t)
    for ox in (-N,0,N):
      for oy in (-N,0,N):
        q=np.stack([X+ox,Y_+oy],1)
        if q.max()<0 or q.min(0).min()>N or q[:,0].max()<0 or q[:,1].max()<0: continue
        cv2.polylines(H,[np.round(q*16).astype(np.int32)],False,float(v),wid,cv2.LINE_AA,4)
hairs(5200,-1,1,2,26);H=cv2.GaussianBlur(np.pad(H,8,mode='wrap'),(0,0),.8)[8:-8,8:-8];hairs(2600,-.9,1.2,1,20)
f=np.fft.fft2(R.normal(size=(N,N)));k=np.hypot(*np.meshgrid(np.fft.fftfreq(N),np.fft.fftfreq(N)));cl=np.real(np.fft.ifft2(f*np.exp(-(k*30)**2)));cl/=cl.std();mott=np.real(np.fft.ifft2(f*np.exp(-(k*9)**2)));mott/=mott.std();H=(H-H.mean())/H.std()
base=np.array([88,59,51],float);v=1+.105*H+.04*cl+.02*mott;im=base*np.clip(v,.35,1.8)[...,None]+np.stack([.8*cl,1.2*mott,1.6*mott],-1);im=np.clip(im,0,255).astype(np.uint8);cv2.imwrite(W+'/wool.png',im[...,::-1]);print('wool',im.reshape(-1,3).mean(0).round(1),im.std().round(1))

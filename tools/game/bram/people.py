"""Bram's face and clothes, made right on the finished model (his building files are gone).
in: geo.json (dump of bram2.glb), head.png (his head's picture); out: new.json for write.mjs
 - moustache and brows from single locks that grow out of his skin; the solid pad, the brow strips and the black lash tubes go
 - more face: smile, pucker, frown, worry, higher brows; the neck goes along with the jaw; the inside of the mouth is dark
 - cloth in layers: shirt under waistcoat under apron, and what nobody can see is cut away, so nothing can come through in any pose"""
import sys,json,re;sys.path.insert(0,'/tmp/k')
from geo import *
from front import front
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
import cv2
R=np.random.default_rng(7);G=load();sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def keep(o,m):
  """only these triangles, and only the points they use"""
  i=o['i'][m];v,k=np.unique(i,return_inverse=True);o['i']=k.reshape(-1,3)
  for q in ('p','n','u','j','w','wd','c'): o[q]=o[q][v]
  if 'col' in o: o['col']=o['col'][v]
  o['t']={n:t[v] for n,t in o['t'].items()}
def split(o,f,sel):
  """cuts the triangles of sel along f = 0, so that an edge runs smoothly; gives f for the new points too, and the cut"""
  f=np.where(np.abs(f)<1e-6,1e-6,f);new={};add=[];tri=[];cut=[];n0=len(o['p'])
  def mid(a,b):
    k=(min(a,b),max(a,b))
    if k not in new: new[k]=n0+len(add);t=f[k[0]]/(f[k[0]]-f[k[1]]);add.append((k[0],k[1],t))
    return new[k]
  for t,use in zip(o['i'],sel):
    q=f[t]>0
    if not use or q.all() or not q.any(): tri.append(t);continue
    k=[j for j in range(3) if q[j]!=q[(j+1)%3] and q[j]!=q[(j+2)%3]][0];a,b,c=t[k],t[(k+1)%3],t[(k+2)%3];d,e=mid(a,b),mid(a,c);tri+=[[a,d,e],[d,b,c],[d,c,e]];cut.append((d,e) if f[a]>0 else (e,d))
  o['i']=np.array(tri)
  if not add: return f,np.zeros((0,2),int)
  A=np.array([x[0] for x in add]);B=np.array([x[1] for x in add]);T=np.array([x[2] for x in add])[:,None];near=np.where(T[:,0]<.5,A,B)
  for q in ('p','n','u'): o[q]=np.r_[o[q],o[q][A]*(1-T)+o[q][B]*T]
  o['n'][n0:]/=np.linalg.norm(o['n'][n0:],axis=1,keepdims=True)+1e-9
  nb=len(o['bones']);W=lambda v:(lambda M:([np.add.at(M,(np.arange(len(v)),o['j'][v][:,q]),o['w'][v][:,q]) for q in range(4)],M)[1])(np.zeros((len(v),nb)));X=W(A)*(1-T)+W(B)*T;t=np.argsort(-X,1)[:,:4];y=np.take_along_axis(X,t,1);y/=y.sum(1,keepdims=True)
  o['j']=np.r_[o['j'],t];o['w']=np.r_[o['w'],y];o['c']=np.r_[o['c'],o['c'][near]]
  for q in ('col',):
    if q in o: o[q]=np.r_[o[q],o[q][A]*(1-T)+o[q][B]*T]
  o['t']={n:np.r_[v,v[A]*(1-T)+v[B]*T] for n,v in o['t'].items()};o['wd']=np.unique(np.round(o['p']*5000).astype(int),axis=0,return_inverse=True)[1].ravel();return np.r_[f,np.zeros(len(add))],np.array(cut)
def even(o,shirt):
  """round the shoulder joint the cloth follows chest and arm in one even passage: before, neighbours followed different bones and every fold tore into teeth"""
  p=o['p'];nb=len(o['bones']);n=len(p);M=np.zeros((n,nb))
  for q in range(4): np.add.at(M,(np.arange(n),o['j'][:,q]),o['w'][:,q])
  e=o['i'][np.isin(o['c'][o['i'][:,0]],shirt)];wd=np.unique(np.round(p*5000).astype(int),axis=0,return_inverse=True)[1].ravel();m=wd.max()+1;cnt=np.bincount(wd,minlength=m)[:,None];X=np.zeros((m,nb));np.add.at(X,wd,M);X/=cnt;W=np.zeros((m,3));np.add.at(W,wd,p);W/=cnt
  E=np.unique(np.sort(np.r_[wd[e[:,:2]],wd[e[:,1:]],wd[e[:,[2,0]]]],1),axis=0);deg=np.bincount(E.ravel(),minlength=m)[:,None];a=np.abs(W[:,0]);g=(sm(.10,.16,a)*(1-sm(.33,.42,a))*sm(.36,.44,W[:,1])*(deg[:,0]>0))[:,None]
  ln=np.linalg.norm(W[E[:,0]]-W[E[:,1]],axis=1).mean();print('  even: edge',ln.round(4))
  for _ in range(int(min(60,.06**2/ln**2)+4)):
    Y=np.zeros_like(X);np.add.at(Y,E[:,0],X[E[:,1]]);np.add.at(Y,E[:,1],X[E[:,0]]);X=X+(Y/np.maximum(deg,1)-X)*g*.7
  t=np.argsort(-X,1)[:,:4];y=np.take_along_axis(X,t,1);y/=y.sum(1,keepdims=True);v=np.isin(o['c'],shirt)&(g[wd,0]>0);o['j']=o['j'].copy();o['w']=o['w'].copy();o['j'][v]=t[wd[v]];o['w'][v]=y[wd[v]]
def armhole(o,shirt,vest):
  """His waistcoat was cut so deep at the arm that the side of the shirt stood out like a ball. Its cloth now goes on to where the sleeve begins, with a real edge"""
  even(o,shirt);p=o['p'];x,y,z=np.abs(p[:,0]),p[:,1],p[:,2]
  seam=.196+.072*sm(.70,.47,y)-.010*np.exp(-((y-.60)/.06)**2)+.25*sm(.475,.44,y);f=np.where((y>.24)&(y<.74),seam-x,-1.)
  sel=np.isin(o['c'],shirt)[o['i'][:,0]];f,cut=split(o,f,sel);c=o['i'];sel=np.isin(o['c'],shirt)[c[:,0]];p=o['p'];m=p[c].mean(1)
  # his collar lies on the waistcoat and stays linen
  V=np.unique(c[np.isin(o['c'],vest)[c[:,0]]]);vt=c[np.isin(o['c'],vest)[c[:,0]]];vm=p[vt].mean(1);vn=o['n'][vt].mean(1);vn=vn/np.linalg.norm(vn,axis=1,keepdims=True);from scipy.spatial import cKDTree as KD
  up=vn[:,1]>-.2;d,q=KD(vm[up]).query(m);e=m-vm[up][q];collar=(np.abs(m[:,0])<.152)&(m[:,1]>.62)&(((e*vn[up][q]).sum(1)>.0005)|(np.abs(m[:,0])<np.abs(vm[up][q][:,0])-.012));print('  collar',collar[sel].sum())
  # a hole in it would show as a tooth: whoever has two linen neighbours is linen too
  wt=o['wd'][c] if len(o.get('wd',()))==len(p) else c;ed={}
  for t in np.where(sel)[0]:
    for u in range(3): ed.setdefault(tuple(sorted((wt[t][u],wt[t][(u+1)%3]))),[]).append(t)
  for _ in range(3):
    k=np.zeros(len(c),int)
    for l in ed.values():
      if len(l)==2: k[l[0]]+=collar[l[1]];k[l[1]]+=collar[l[0]]
    collar=np.where(sel&(m[:,1]>.62)&(np.abs(m[:,0])<.152),(k+collar)>=2,collar)
  wool=sel&(f[c].min(1)>-1e-9)&(np.abs(m[:,0])>.105)&~collar&(m[:,1]<.695)
  # only what lies in the armhole: under the waistcoat it stays shirt (nobody sees it), at the open neck too
  v=np.unique(c[wool]);k=len(p);M=np.full(k,-1);M[v]=np.arange(len(v))+k
  for q in ('p','n','j','w','c'): o[q]=np.r_[o[q],o[q][v]]
  q=o['p'][v];o['u']=np.r_[o['u'],np.stack([.621+np.clip(q[:,2]*.14,-.034,.034),.378+np.clip((q[:,1]-.5)*.14,-.034,.034)],1)];o['t']={n:np.r_[t,t[v]] for n,t in o['t'].items()};o['c'][k:]=vest[0];c=c.copy();c[wool]=M[c[wool]]
  # the cloth has a thickness: it stands 4 mm off the sleeve, with a rim
  # its inner edge has points of its own, or the colour would run through the whole picture from wool to linen
  e=np.unique(cut[(M[cut]>=0).all(1)]) if len(cut) else np.zeros(0,int);k2=len(o['p']);E=np.full(k,-1);E[e]=np.arange(len(e))+k2
  for q in ('p','n','j','w','u','c'): o[q]=np.r_[o[q],o[q][M[e]]]
  o['t']={n:np.r_[t,t[M[e]]] for n,t in o['t'].items()};o['p'][k:k2]+=o['n'][k:k2]*.0042;rim=[]
  for a,b in cut:
    if M[a]>=0 and M[b]>=0: rim+=[[M[a],E[a],M[b]],[M[b],E[a],E[b]]]
  o['i']=np.r_[c,np.array(rim,int).reshape(-1,3)];o['wd']=np.unique(np.round(o['p']*5000).astype(int),axis=0,return_inverse=True)[1].ravel();print('armhole',wool.sum(),'rim',len(rim))
def hits(P,D,A,B,C,far=1.):
  """nearest way along D from P to the triangles, inf when none"""
  e1,e2=B-A,C-A;out=np.full(len(P),np.inf);last=np.full(len(P),-np.inf)
  for s in range(0,len(P),400):
    p,d=P[s:s+400,None],D[s:s+400,None];h=np.cross(d,e2[None]);a=(h*e1).sum(-1);a=np.where(np.abs(a)<1e-14,1e-14,a);q=p-A;u=(q*h).sum(-1)/a;c=np.cross(q,e1[None]);v=(d*c).sum(-1)/a;t=(c*e2).sum(-1)/a
    ok=(u>=-1e-4)&(v>=-1e-4)&(u+v<=1.0001)&(t>=0)&(t<=far);out[s:s+400]=np.where(ok,t,np.inf).min(1);last[s:s+400]=np.where(ok,t,-np.inf).max(1)
  return out,last
# ---------- cloth
def biggest(o,box):
  pass
def cloth(o,shirt,vest,bib,strap,neck,deep):
  p,n,wd=o['p'],o['n'],o['wd'];N=wd.max()+1
  def lay(under,over,gap,reach=.05,back=.03,most=.03):
    """whatever lies under comes at least gap below; tells which points are covered"""
    v=np.where(under)[0];w=np.unique(wd[v]);P=np.zeros((N,3));Q=np.zeros((N,3));np.add.at(Q,wd[v],n[v]);P[wd[v]]=p[v];Q=Q[w];Q/=np.maximum(np.linalg.norm(Q,axis=1,keepdims=True),1e-9);P=P[w];ax=P*[0,1,0];ax[:,1]=np.minimum(ax[:,1],.55);ax[:,2]=0;Q*=np.where(((P-ax)*Q).sum(1)<0,-1,1)[:,None] # a lining looks inwards: outwards is away from his middle
    t=o['i'][over[o['i'][:,0]]];_,l=hits(P-Q*back,Q,p[t[:,0]],p[t[:,1]],p[t[:,2]],back+reach);cov=np.isfinite(l);push=np.where(cov,np.clip(gap-(l-back),0,most),0.)
    F=np.zeros(N);K=np.zeros(N,bool);F[w]=push;K[w]=cov
    # softly: neighbours follow, never less than needed
    e=wd[o['i'][under[o['i'][:,0]]]];
    for _ in range(3):
      S=np.zeros(N);k=np.zeros(N)
      for a,b in ((0,1),(1,2),(2,0),(1,0),(2,1),(0,2)): np.add.at(S,e[:,a],F[e[:,b]]);np.add.at(k,e[:,a],1)
      F=np.maximum(F,.8*S/np.maximum(k,1))
    D=np.zeros((N,3));D[w]=-Q*F[w,None];p[v]+=D[wd[v]];return K
  def bury(under,K,rings):
    """cut away what is covered, but leave a rim of so many rows under the edge"""
    e=wd[o['i']];U=under[o['i'][:,0]];b=K.copy()
    for _ in range(rings):
      open_=(~b[e]).any(1)&U;x=np.zeros(N,bool);x[e[open_].ravel()]=True;b&=~x
    return ~(U&b[e].all(1))
  # the waistcoat moves as the shirt under it does: other weights at the shoulder let the shirt through when he reaches out
  nb=len(o['bones']);W=np.zeros((len(p),nb));[np.add.at(W,(np.arange(len(p)),o['j'][:,q]),o['w'][:,q]) for q in range(4)]
  for part,src in ((vest,shirt),(strap,shirt)):
    v=np.where(part)[0];sv=np.where(src&(~np.isin(np.argmax(W,1),[q for q,b in enumerate(o['bones']) if re.match('(lowerarm|hand)',b)])))[0];d,i=cKDTree(p[sv]).query(p[v],8);w=1/(d+.004)**2;w/=w.sum(1,keepdims=True);X=(W[sv][i]*w[...,None]).sum(1);t=np.argsort(-X,1)[:,:4];y=np.take_along_axis(X,t,1);y/=y.sum(1,keepdims=True);o['j'][v]=t;o['w'][v]=y
  ks=lay(shirt,vest,.007);kb=lay(shirt,bib,.012);kv=lay(vest,bib,.007);p[strap&(p[:,2]>.0)]+=[0,.002,.0075];kt=lay(vest,strap,.005,back=.02,reach=.03,most=.015);lay(shirt,strap,.005,back=.02,reach=.03,most=.012)
  m=bury(shirt,ks|kb,deep)&bury(vest,kv,deep)
  # little islands of shirt that still look out of the waistcoat, seen from in front: back under it
  from scipy.ndimage import label
  for go in range(6):
    r=(-.26,.26,.17,.74,.001);X,Y,Za,Ia=front(o,shirt&True,*r,ids=True,only=m);_,_,Zb,_=front(o,vest,*r,ids=True,only=m);L,q=label(Za>Zb);near=0
    for a in range(1,q+1):
      M=L==a
      if M.sum()>260: continue
      yy,xx=np.where(M);R0=Zb[max(0,yy.min()-3):yy.max()+4,max(0,xx.min()-3):xx.max()+4]
      if (R0>-8).mean()<.8: continue
      v=np.unique(wd[o['i'][np.unique(Ia[M])]]);p[np.isin(wd,v),2]-=.006;near+=1
    print('  islands pushed under',near)
    if not near: break
  # the apron's band round his neck runs under the collar: nobody sees it there
  c=p[o['i']].mean(1);m&=~(strap[o['i'][:,0]]&(c[:,2]<.02)&(c[:,1]>.6))
  print('cloth cut away',(~m).sum(),'of',len(m));return m
for k,ids,deep in (('body0',dict(shirt=[1],vest=[3],bib=[5,9],strap=[12,20],neck=[11]),2),('body1',dict(shirt=[1],vest=[3],bib=[5,6],strap=[16,8],neck=[7]),0)):
  o=G[k];armhole(o,ids['shirt'],ids['vest']);s={q:np.isin(o['c'],v) for q,v in ids.items()};m=cloth(o,**s,deep=deep);o['neck']=s['neck'];nk=s['neck'].copy();k2=o['i'][m];v=np.unique(k2);keep(o,m);o['neck']=nk[v]
# ---------- face
h=G['head0'];skin=h['c']==1;tex=cv2.imread('/tmp/k/head.png');X,Y,Z,C=front(h,skin,tex=tex);Zs=np.where(Z<-1,np.nan,Z)
def bowl(a):
  m=np.isnan(a);b=np.where(m,0,a);w=gaussian_filter((~m).astype(float),3);return np.where(m,gaussian_filter(b,3)/np.maximum(w,1e-6),a)
Zs=gaussian_filter(bowl(Zs),1.6)
def z(x,y): fx=np.clip((x-X[0])/.0005,0,len(X)-1.01);fy=np.clip((y-Y[0])/.0005,0,len(Y)-1.01);a,b=fx.astype(int),fy.astype(int);u,v=fx-a,fy-b;return (Zs[b,a]*(1-u)+Zs[b,a+1]*u)*(1-v)+(Zs[b+1,a]*(1-u)+Zs[b+1,a+1]*u)*v
def shapes(p):
  x,y=np.abs(p[:,0]),p[:,1];sg=np.sign(p[:,0]);f=sm(.03,.06,p[:,2]);g=lambda a,b,rx,ry:np.exp(-((x-a)/rx)**2-((y-b)/ry)**2)*f;V=lambda dx,dy,dz:np.stack([sg*dx,dy,dz],1)
  lid=sm(.846,.853,y);brow=lambda a,rx:np.exp(-((x-a)/rx)**2)*lid*(1-.75*sm(.862,.895,y))*f
  c=g(.030,.764,.014,.011)*sm(.738,.752,y);k=g(.044,.797,.018,.015);l=g(.036,.833,.018,.005)
  T={'smile':V(c*.007+k*.0015,c*.0062+k*.0058+l*.0022,-c*.002+k*.0035),
     'pucker':V(-g(.026,.762,.013,.011)*.008,0*x,np.exp(-(x/.02)**2-((y-.763)/.011)**2)*f*.0045),
     'frown':V(-brow(.018,.013)*.0028,-brow(.02,.016)*.0042,brow(.02,.014)*.001),
     'worry':V(-brow(.018,.013)*.001,brow(.019,.014)*.0062,0*x),
     'squint':V(0*x,g(.036,.833,.02,.0055)*.0034+k*.0015,k*.0015)}
  up=brow(.038,.024)*.0065;T['brow_up_L']=np.stack([0*x,up*(p[:,0]>0),0*x],1);T['brow_up_R']=np.stack([0*x,up*(p[:,0]<0),0*x],1);return T
NAMES=['blink_L','blink_R','brow_up_L','brow_up_R','mouth_open','smile','pucker','frown','worry','squint']
T=shapes(h['p'])
for n,t in T.items(): h['t'][n]=np.where(skin[:,None],t,0)
eye=~skin; jaw=h['t']['mouth_open']
# the inside of his mouth: dark, never skin
p=h['p'];ax=np.abs(p[:,0]);lip=z(p[:,0],np.full(len(p),.7705))-.0092;inside=skin&(ax<.031)&(p[:,1]>.735)&(p[:,1]<.7865)&(p[:,2]>.02)&(p[:,2]<np.where(p[:,1]<.7535,np.minimum(lip,z(p[:,0],p[:,1])-.006),lip))
h['col']=np.where(inside[:,None],[.16,.055,.045],[1.,1,1]);lash=np.maximum(np.linalg.norm(h['t']['blink_L'],axis=1),np.linalg.norm(h['t']['blink_R'],axis=1));h['col']=h['col']*(1-.62*sm(.0075,.0108,lash))[:,None];print('inside of the mouth',inside.sum())
tr=cKDTree(p[skin]);S=np.where(skin)[0]
def ride(q,k=4,soft=.0015,src=None):
  """what the skin does there, the hair does too"""
  d,i=tr.query(q,k);w=1/(d+soft);w/=w.sum(1,keepdims=True);i=S[i];return {n:(t[i]*w[...,None]).sum(1) for n,t in h['t'].items()},h['j'][i[:,0]],h['w'][i[:,0]]
def locks(L,rings,sides=3):
  """L: list of (path(t)->xyz, width, colour root, colour tip)"""
  P,Nn,Co,I=[],[],[],[];b=0
  for path,w,c0,c1,flat in L:
    t=np.linspace(0,1,rings);q=path(t);d=np.gradient(q,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;out=np.array([0,.25,1.]);s=np.cross(d,out);s/=np.linalg.norm(s,axis=1,keepdims=True)+1e-9;o=np.cross(s,d);W=w*np.sqrt(np.clip(1-t**2.2,0,1))*(.55+.45*np.minimum(1,t*4))+.00008
    for a in np.arange(sides)*2*np.pi/sides+np.pi/2:
      r=s*np.cos(a)+o*np.sin(a)*flat;P.append(q+r*W[:,None]);m=s*np.cos(a)+o*(np.sin(a)+.55);Nn.append(m/np.linalg.norm(m,axis=1,keepdims=True));Co.append(c0+(c1-c0)*(t[:,None]**.8))
    for k in range(sides):
      k2=(k+1)%sides
      for r in range(rings-1): a,e,f,g=b+k*rings+r,b+k*rings+r+1,b+k2*rings+r,b+k2*rings+r+1;I+= [[a,f,e],[e,f,g]] if r<rings-2 else [[a,f,e]]
    b+=sides*rings
  return np.concatenate(P),np.concatenate(Nn),np.concatenate(Co),np.array(I)
base=np.array([.075,.056,.042]);grey=np.array([.205,.168,.132]);dark=np.array([.035,.026,.020])
def tint(g=.5): a=np.clip(R.normal(g,.24),0,1);return base*(1-a)+grey*a
def tache(n,w,rings):
  L=[]
  for k in range(n):
    s=1 if k%2 else -1;lay=k/n;u=((k//2)+R.random())/(n/2)%1;u=(u*7)%1            # 0 middle, 1 at the end of the lip; layer 0 lowest
    x0=-.0022+.0335*u;y0=(.7805-.0125*u-.0006)-(.0095-.004*u)*R.random()*(1-.55*lay);out=.22+1.25*u+R.normal(0,.09);ln=(.0160+.0135*u**1.2)*(1+R.normal(0,.09))*(.82+.18*lay);dx,dy=np.sin(np.arctan(out)),-np.cos(np.arctan(out));lift=.0024+.0088*lay*(1-.3*u);tip=R.normal(0,.0012);curl=R.normal(0,.0010)
    def path(t,s=s,x0=x0,y0=y0,ln=ln,dx=dx,dy=dy,lift=lift,tip=tip,curl=curl,u=u):
      x=x0+dx*ln*t+curl*np.sin(3*t);y=y0+dy*ln*t-.0035*u*t**2.2;y=np.maximum(y,.7585-.013*sm(.018,.046,x)+tip*t);zz=z(s*x,y);return np.stack([s*x,y,zz-.0008+lift*np.sin(np.pi*np.clip(.06+.80*t,0,1))**.8+.0006*t],1)
    c=tint(.26+.18*lay);L.append((path,w*(1+R.normal(0,.18)),dark*.35+c*.65,c*1.12,.62))
  return locks(L,rings)
def brows(n,w,rings):
  L=[]
  for k in range(n):
    s=1 if k%2 else -1;u=((k//2)+R.random())/(n/2);ax,ay=((.0165,.854),(.060,.8495)) if s>0 else ((.0185,.8535),(.062,.8465));x0=ax[0]+(ay[0]-ax[0])*u*.93;arch=(1-u)*ax[1]+u*ay[1]+.0085*np.sin(np.pi*min(1,u*.98)**1.25);hgt=.0068*np.sin(np.pi*np.clip(.13+.80*u,0,1))**.6;y0=arch-hgt*.5+hgt*(R.random()*.9-.05);a=np.radians(58-78*u**.75+R.normal(0,9))-(.5*(y0-arch)/hgt);ln=(.0068+.0022*np.sin(np.pi*u))*(1+R.normal(0,.12))
    def path(t,s=s,x0=x0,y0=y0,a=a,ln=ln):
      x=x0+np.cos(a-.35*t)*ln*t;y=y0+np.sin(a-.35*t)*ln*t;return np.stack([s*x,y,z(s*x,y)-.0006+.0019*np.sin(np.pi*np.clip(.1+.75*t,0,1))],1)
    c=tint(.12);L.append((path,w*(1+R.normal(0,.15)),dark*.3+c*.7,c*1.05,.6))
  return locks(L,rings)
def flank(sg):
  """the side of his head: how far out the skin lies at (z,y)"""
  o=dict(h);o['p']=np.stack([-sg*h['p'][:,2],h['p'][:,1],sg*h['p'][:,0]],1);A,B,D,_=front(o,skin,-.11,.11,.74,.93,.0005);D=np.where(D<.02,np.nan,D);ear=(sg*-A[None,:]<.004)&(B[:,None]<.856)&(B[:,None]>.788);D=np.where(ear,np.nan,D)
  for _ in range(14): D=bowl(D)
  D=gaussian_filter(D,1.5);print('flank',np.isnan(D).sum())
  def at(zz,y): fx=np.clip((-sg*zz-A[0])/.0005,0,len(A)-1.01);fy=np.clip((y-B[0])/.0005,0,len(B)-1.01);a,b=fx.astype(int),fy.astype(int);u,v=fx-a,fy-b;return (D[b,a]*(1-u)+D[b,a+1]*u)*(1-v)+(D[b+1,a]*(1-u)+D[b+1,a+1]*u)*v
  return at
FL={sg:flank(sg) for sg in (1,-1)}
edge=lambda y:.0345+.029*sm(.797,.905,y)+.0022*np.sin(y*410) # the front line of the sideburn, not ruled
def burns(n,w,rings):
  L=[]
  for k in range(n):
    s=1 if k%2 else -1;at=FL[s];u=((k//2)+R.random())/(n/2);y0=.8035+.099*(u*7.31%1)**.9;zf=edge(y0);f=R.random();zb=.0035 if y0<.858 else -.030;z0=zb+(zf-zb)*f**.85+R.normal(0,.0012);ln=(.0125+.007*R.random())*(1 if y0>.815 else .75);a=R.normal(.26,.12)+.25*f;lift=.0013+.0014*R.random()
    def path(t,s=s,y0=y0,z0=z0,ln=ln,a=a,lift=lift,at=at):
      y=y0-ln*t*np.cos(a);zz=z0-ln*t*np.sin(a)*(.6+.6*t);return np.stack([s*(at(zz,y)-.0005+lift*np.sin(np.pi*np.clip(.1+.72*t,0,1))),y,zz],1)
    g=np.clip(R.normal(.42-.25*f,.25),0,1);c=np.array([.036,.031,.028])*(1-g)+np.array([.175,.155,.142])*g;L.append((path,w*(1+R.normal(0,.2)),c*.6,c*1.15,.5))
  return locks(L,rings)
def join(a,b): return np.concatenate([a[0],b[0]]),np.concatenate([a[1],b[1]]),np.concatenate([a[2],b[2]]),np.concatenate([a[3],b[3]+len(a[0])])
def hairy(a,b,rings,sides=3):
  P=np.concatenate([a[0],b[0]]);t,j,w=ride(P);m=len(a[0]);q=np.arange(m);root=q-q%rings;t['mouth_open'][:m]=np.clip(t['mouth_open'][root],-.0015,.0015) # it hangs from the upper lip, the jaw goes down without it
  return dict(p=P,n=np.concatenate([a[1],b[1]]),col=np.concatenate([a[2],b[2]]),i=np.concatenate([a[3],b[3]+len(a[0])]),t=t,j=j,w=w,u=np.zeros((len(P),2)))
G['tache0']=hairy(tache(420,.00138,5),join(brows(280,.00056,4),burns(560,.00125,4)),5);G['tache1']=hairy(tache(90,.0026,3),join(brows(50,.0013,3),burns(120,.0027,3)),3);G['tache1']['t']={}
print('hair triangles',len(G['tache0']['i']),len(G['tache1']['i']))
# the pads, strips and tubes go
keep(h,(h['c']!=2)[h['i'][:,0]]);keep(G['head1'],(G['head1']['c']!=2)[G['head1']['i'][:,0]])
for k in ('hair0','hair1'):
  o=G[k];gone=[c for c in np.unique(o['c']) if (lambda q:q[:,2].min()>.06 and q[:,1].min()>.826 and q[:,1].max()<.862)(o['p'][o['c']==c])];print(k,'strips and tubes gone',gone);keep(o,~np.isin(o['c'],gone)[o['i'][:,0]])
for k in ('hair0','hair1'):
  o=G[k];big=np.argmax(np.bincount(o['c'][o['i'][:,0]]));f=np.where((o['c']==big)&(o['p'][:,1]>.70),.001-o['p'][:,2],1.);f,_=split(o,f,(o['c']==big)[o['i'][:,0]]);keep(o,f[o['i']].min(1)>-1e-9)
for k in ('head0','head1'):
  o=G[k];q=o['p'];a=np.abs(q[:,0]);zf=edge(q[:,1]);m=sm(.0,.008,zf+.002-q[:,2])*sm(-.036,-.028,q[:,2])*sm(.790,.803,q[:,1])*(a>.055)*(o['c']==1)*(a<np.maximum(FL[1](np.clip(q[:,2],-.1,.1),q[:,1]),FL[-1](np.clip(q[:,2],-.1,.1),q[:,1]))+.004);o.setdefault('col',np.ones((len(q),3)));o['col']=o['col']*(1-m[:,None]*np.array([.70,.68,.64]))
# ---------- the neck goes with the jaw (and no finger does)
o=G['body0'];d,_,_=ride(o['p'],6,.004);dist=tr.query(o['p'])[0];o['t']={'mouth_open':d['mouth_open']*(o['neck']*(1-sm(.012,.05,dist)))[:,None]};
G['hair0']['t']={'mouth_open':np.zeros_like(G['hair0']['p'])}
for k in ('body1','head1','hair1'): G[k]['t']={}
h['t']={n:h['t'][n] for n in NAMES};G['tache0']['t']={n:G['tache0']['t'][n] for n in NAMES}
def mouth(h):
  """behind his lips: a dark hollow and the upper teeth (before, one looked into his empty head)"""
  P,Co,I=[],[],[];A,B=16,6
  for b in range(B+1):
    f=b/B*np.pi/2
    for a in range(A): w=a/A*2*np.pi;P.append([.0245*np.cos(f)*np.cos(w),.7545+.0165*np.cos(f)*np.sin(w),.0915-.030*(abs(np.cos(w))*np.cos(f))**2*.5-.034*np.sin(f)]);Co.append(np.array([.24,.075,.06])*(1-.62*b/B))
  for b in range(B):
    for a in range(A): c=b*A+a;d=b*A+(a+1)%A;I+=[[c,d,c+A],[d,d+A,c+A]]
  n0=len(P);low=[]
  def row(n,half,y0,y1,z0,bow,down):
    X=np.linspace(-half,half,n+1)
    for k in range(n):
      e=len(P)
      for x,sh in ((X[k]+.00012,.55),(X[k]*.65+X[k+1]*.35,1),(X[k]*.35+X[k+1]*.65,1),(X[k+1]-.00012,.55)):
        for y,q in ((y0,.55),(y1+(.0007 if sh<1 else 0)*np.sign(y0-y1),1)): P.append([x,y,z0-bow*x*x-(.0007 if sh<1 else 0)]);Co.append(np.array([.92,.83,.67])*sh*q*(1-.45*(abs(x)/half)**3));low.append(down)
      for g in range(3): a=e+2*g;I.extend([[a,a+1,a+2],[a+2,a+1,a+3]] if y0>y1 else [[a,a+2,a+1],[a+2,a+3,a+1]])
  row(8,.0168,.7665,.7553,.0958,24,0);row(8,.0148,.7520,.7618,.0925,26,1)
  # his tongue, behind the lower teeth
  n1=len(P)
  for a in range(6):
    for b in range(7): u,v=a/5,b/6*2-1;P.append([v*.0125*np.sqrt(1-.72*u**4),.7535+.0045*np.sin(np.pi*min(1,u+.25))*(1-.55*v*v)-.0012*np.exp(-(v/.15)**2),.066+.0235*u]);Co.append(np.array([.36,.12,.095])*(.45+.55*u));low.append(1)
  for a in range(5):
    for b in range(6): c=n1+a*7+b;I+=[[c,c+7,c+1],[c+1,c+7,c+8]]
  P,Co,I=np.array(P),np.array(Co),np.array(I);m=len(P);jaw=np.r_[1-sm(.752,.764,P[:n0,1]),np.array(low,float)];o=len(h['p']);q=np.argmin(np.linalg.norm(h['p']-[0,.79,.12],axis=1))
  h['p']=np.r_[h['p'],P];h['n']=np.r_[h['n'],np.tile([0,0,1.],(m,1))];h['u']=np.r_[h['u'],np.tile(h['u'][q],(m,1))];h['j']=np.r_[h['j'],np.tile(h['j'][q],(m,1))];h['w']=np.r_[h['w'],np.tile(h['w'][q],(m,1))];h['col']=np.r_[h['col'],Co];h['i']=np.r_[h['i'],I+o]
  for n in h['t']: h['t'][n]=np.r_[h['t'][n],jaw[:,None]*[[0,-.0185,-.0135]] if n=='mouth_open' else np.zeros((m,3))]
mouth(h)
def nrm(o):
  """how the light turns when the skin moves"""
  wd=np.unique(np.round(o['p']*20000).astype(int),axis=0,return_inverse=True)[1].ravel();i=o['i']
  def N(p): f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);s=np.zeros((wd.max()+1,3));[np.add.at(s,wd[i[:,k]],f) for k in range(3)];s=s[wd];return s/np.maximum(np.linalg.norm(s,axis=1,keepdims=True),1e-12)
  a=N(o['p']);return {n:np.clip(N(o['p']+t)-a,-1,1)*(np.linalg.norm(t,axis=1,keepdims=True)>0) if n not in() else t for n,t in o['t'].items()}
# ---------- face and neck are two skins with two pictures: where they meet they now have one colour, fading into each
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def look(o,v,pic,gain):
  t=lin(cv2.medianBlur(pic,9)[...,::-1]/255.);H_,W_=t.shape[:2];u=o['u'][v]%1;return np.clip(t[np.minimum((u[:,1]*H_).astype(int),H_-1),np.minimum((u[:,0]*W_).astype(int),W_-1)]*gain,.004,1)
from scipy.spatial import cKDTree as KD
bp=cv2.imread('/tmp/k/body.png')
for a,b in (('head0','body0'),('head1','body1')):
  A,B=G[a],G[b];va=np.where(A['c']==1)[0];va=va[A['p'][va,1]<.80];nk=B.get('neck');vb=np.where(nk)[0] if nk is not None and len(nk)==len(B['p']) else np.unique(B['i'][np.isin(B['c'][B['i'][:,0]],[7])]);ca=look(A,va,tex,1);cb=look(B,vb,bp,np.array([1.489,1.762,1.891]))
  pa,pb=A['p'][va],B['p'][vb];r=.014 if a=='head0' else .03;sa=KD(pb).query(pa)[0]<r;sb=KD(pa).query(pb)[0]<r
  def near(P,C,Q,sg=.018): d,j=KD(P).query(Q,min(40,len(P)));w=np.exp(-(d/sg)**2)+1e-9;return (C[j]*w[...,None]).sum(1)/w.sum(1)[:,None]
  if not sa.any() or not sb.any(): print(a,'no seam');continue
  for o,v,P,sg in ((A,va,pa,sa),(B,vb,pb,sb)):
    x,y=near(pa[sa],ca[sa],P),near(pb[sb],cb[sb],P);own=x if o is A else y;f=np.clip(np.minimum(x,y)/own,.35,1);dd=KD(np.r_[pa[sa],pb[sb]]).query(P)[0];g=(1-sm(.0,.05,dd))[:,None];o.setdefault('col',np.ones((len(o['p']),3)));o['col'][v]*=1-g*(1-f)
  print(a,'seam',sa.sum(),sb.sum(),'face',ca[sa].mean(0).round(3),'neck',cb[sb].mean(0).round(3))

J={}
for k,o in G.items():
  nt=nrm(o) if o['t'] and k!='tache0' else {n:np.zeros_like(t) for n,t in o['t'].items()}
  J[k]={'p':o['p'].ravel().tolist(),'n':o['n'].ravel().tolist(),'u':o['u'].ravel().tolist(),'j':np.asarray(o['j']).ravel().tolist(),'w':np.asarray(o['w']).ravel().tolist(),'i':o['i'].ravel().tolist(),'col':o['col'].ravel().tolist() if 'col' in o else None,'t':{n:[t.ravel().tolist(),nt[n].ravel().tolist()] for n,t in o['t'].items()}};print(k,len(o['i']),'triangles',len(o['p']),'points')
json.dump(J,open('/tmp/k/new.json','w'))

"""Bram's waistcoat, sewn new in one piece (before, its sides were a second skin stuck on the shirt that moved with the arm: every
reach tore it into teeth and slits). In: dumps (dump.mjs) of bram2.glb (the whole shirt) and of the finished glb (everything else).
 - the waistcoat is the smooth outside of the shirt, a finger's thickness further out, cut at the neck, the armholes and the hem, with a turned edge
 - everything on his chest (waistcoat, collar, apron, band, bow) follows one and the same soft field of bones, so no layer can cross another
 - the shirt nobody sees is cut away, what is left under the edges lies deeper
usage: tailor.py geo2.json geo3.json out.json"""
import sys,json,numpy as np
from scipy import ndimage as nd
from scipy.spatial import cKDTree as KD
from skimage.measure import marching_cubes
from geo import comp
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((np.asarray(x,float)-a)/(b-a),0,1))
def get(g):
  p=np.array(g['p']).reshape(-1,3);o=dict(p=p,n=np.array(g['n']).reshape(-1,3),u=np.array(g['u']).reshape(-1,2),j=np.array(g['j'],int).reshape(-1,4),w=np.array(g['w'],float).reshape(-1,4),i=np.array(g['i']).reshape(-1,3),bones=g['bones'])
  o['col']=np.array(g['col']).reshape(len(p),-1)[:,:3] if g['col'] else np.ones((len(p),3));o['m']=np.array(g['t'][0]).reshape(-1,3) if len(g['t'])==1 else np.zeros((len(p),3));o['w']/=o['w'].sum(1,keepdims=True);comp(o);return o
KEYS=('p','n','u','j','w','col','m')
def take(o,m):
  i=o['i'][m];v,k=np.unique(i,return_inverse=True);q={a:o[a][v].copy() for a in KEYS};q['i']=k.reshape(-1,3);q['bones']=o['bones'];return q
def dense(o): M=np.zeros((len(o['p']),len(o['bones'])));[np.add.at(M,(np.arange(len(M)),o['j'][:,q]),o['w'][:,q]) for q in range(4)];return M
def four(X): t=np.argsort(-X,1)[:,:4];y=np.take_along_axis(X,t,1);return t,y/y.sum(1,keepdims=True)
def sample(p,i,step):
  A,B,C=p[i[:,0]],p[i[:,1]],p[i[:,2]];ar=np.linalg.norm(np.cross(B-A,C-A),axis=1)/2;n=np.maximum(1,np.ceil(ar/step**2*2)).astype(int);t=np.repeat(np.arange(len(i)),n);R=np.random.default_rng(3);a,b=R.random(len(t)),R.random(len(t));f=a+b>1;a[f],b[f]=1-a[f],1-b[f];return A[t]*(1-a-b)[:,None]+B[t]*a[:,None]+C[t]*b[:,None],t,a,b
def normals(p,i,wd=None):
  wd=np.arange(len(p)) if wd is None else wd;f=np.cross(p[i[:,1]]-p[i[:,0]],p[i[:,2]]-p[i[:,0]]);s=np.zeros((wd.max()+1,3));[np.add.at(s,wd[i[:,k]],f) for k in range(3)];s=s[wd];return s/np.maximum(np.linalg.norm(s,axis=1,keepdims=True),1e-12)
def cut(p,i,f):
  """keeps f > 0, the edge runs exactly along f = 0"""
  v=f(p);v=np.where(np.abs(v)<1e-4,1e-4,v);P=list(p);new={};T=[]
  def mid(a,b):
    k=(min(a,b),max(a,b))
    if k not in new: new[k]=len(P);t=v[k[0]]/(v[k[0]]-v[k[1]]);P.append(p[k[0]]*(1-t)+p[k[1]]*t)
    return new[k]
  for t in i:
    q=v[t]>0
    if q.all(): T.append(t);continue
    if not q.any(): continue
    k=[j for j in range(3) if q[j]!=q[(j+1)%3] and q[j]!=q[(j+2)%3]][0];a,b,c=t[k],t[(k+1)%3],t[(k+2)%3];d,e=mid(a,b),mid(a,c)
    if q[k]: T.append([a,d,e])
    else: T+=[[d,b,c],[d,c,e]]
  T=np.array(T);P=np.array(P);u,k=np.unique(T,return_inverse=True);return P[u],k.reshape(-1,3)
def border(i):
  e=np.r_[i[:,:2],i[:,1:],i[:,[2,0]]];s=set(map(tuple,e));return np.array([x for x in map(tuple,e) if (x[1],x[0]) not in s])
def calm(p,i,n,only=None):
  """the points of an edge slide along it, so that no corner is left"""
  e=border(i);nx=dict(e);pv={b:a for a,b in e};v=[k for k in nx if k in pv]
  for _ in range(n): q=p.copy();[q.__setitem__(k,p[k]*.5+(p[nx[k]]+p[pv[k]])*.25) for k in v];p=q
  return p
def field(shirt,W):
  """bones of the chest as one soft field: what the arm did goes to collar bone and rib cage"""
  b=shirt['bones'];ix={n:k for k,n in enumerate(b)};X=W.copy()
  for s in 'lr':
    arm=[k for n,k in ix.items() if n.endswith('_'+s) and n.split('_')[0] in ('upperarm','lowerarm','hand','index','middle','ring','pinky','thumb')];a=X[:,arm].sum(1);X[:,arm]=0;X[:,ix['clavicle_'+s]]+=.55*a;X[:,ix['spine_03']]+=.45*a
  pts,t,a,c=sample(shirt['p'],shirt['i'],.012);i=shirt['i'][t];Y=X[i[:,0]]*(1-a-c)[:,None]+X[i[:,1]]*a[:,None]+X[i[:,2]]*c[:,None];k=np.abs(pts[:,0])<.34;tr=KD(pts[k]);Y=Y[k]
  def at(q,sg=.030,n=90):
    d,j=tr.query(q,n);w=np.exp(-((d-d[:,:1])/sg)**2);w/=w.sum(1,keepdims=True);return np.einsum('nk,nkb->nb',w,Y[j])
  return at
seam=lambda y,z:.198+.006*np.cos((y-.6)*14)+.40*sm(.485,.43,y)
def arm_cut(p): return seam(p[:,1],p[:,2])-np.abs(p[:,0])
def neck_cut(p):
  x,y,z=np.abs(p[:,0]),p[:,1],p[:,2];fr=np.clip(.012+(y-.40)*.36,-1,.112);bk=np.sqrt(np.clip(1-((.80-y)/.135)**2,0,1))*.125;bk=np.where(y<.665,-1,bk);w=sm(-.03,.03,z);return x-(fr*w+np.maximum(bk,-.2)*(1-w))
HEM=.158
def shell(shirt,vest,h,off):
  g=.004;lo=np.array([-.40,.06,-.36]);hi=np.array([.40,.80,.36]);N=np.ceil((hi-lo)/g).astype(int);S=np.zeros(N,bool)
  for o in (shirt,vest):
    q=sample(o['p'],o['i'],g*.7)[0];k=((q-lo)/g).round().astype(int);k=k[((k>=0)&(k<N)).all(1)];S[tuple(k.T)]=True
  # filled, not hollow: closed over gaps first, then slice by slice in all three directions
  S=np.pad(S,8);S=nd.distance_transform_edt(~S)<4.5
  for _ in range(2):
    for ax in (1,0,2):
      Q=np.moveaxis(S,ax,0)
      for k in range(len(Q)): Q[k]=nd.binary_fill_holes(Q[k])
  S=(nd.distance_transform_edt(S)>4.5)[8:-8,8:-8,8:-8]
  D=(nd.distance_transform_edt(~S)-nd.distance_transform_edt(S))*g;X=nd.gaussian_filter(D,.016/g)-off;X=np.minimum(X,D-off*.62);X=nd.gaussian_filter(X,.006/g)
  s=int(round(h/g));p,i,_,_=marching_cubes(X[::s,::s,::s],0.);p=p*g*s+lo;c=p[i];a=np.cross(c[:,1]-c[:,0],c[:,2]-c[:,0]);
  if ((c.mean(1)-[0,.45,0])*a).sum()<0: i=i[:,::-1]
  G=lambda q:nd.map_coordinates(X,((q-lo)/g).T,order=1,mode='nearest')
  for f in (lambda q:q[:,1]-HEM,arm_cut,neck_cut): p,i=cut(p,i,f)
  # crumbs away
  wd=np.arange(len(p));o=dict(p=p,i=i);comp(o);b=np.argmax(np.bincount(o['c'][i[:,0]]));i=i[o['c'][i[:,0]]==b];u,k=np.unique(i,return_inverse=True);p=p[u];i=k.reshape(-1,3)
  p=calm(p,i,40 if h<.03 else 4)
  # even triangles, still on the surface
  B=np.unique(border(i));inner=np.ones(len(p),bool);inner[B]=False;E=np.unique(np.sort(np.r_[i[:,:2],i[:,1:],i[:,[2,0]]],1),axis=0);deg=np.bincount(E.ravel(),minlength=len(p))[:,None]
  for _ in range(10):
    q=np.zeros_like(p);np.add.at(q,E[:,0],p[E[:,1]]);np.add.at(q,E[:,1],p[E[:,0]]);q/=deg;p=np.where(inner[:,None],p*.4+q*.6,p);gr=np.stack([G(p+np.eye(3)[k]*.004)-G(p-np.eye(3)[k]*.004) for k in range(3)],1)/.008;p=p-gr*(G(p)/np.maximum((gr**2).sum(1),.25))[:,None]*np.where(inner,1,.6)[:,None]
  return p,i,G
def edge(p,i,n,deep,back):
  """the cloth turns in at its edges: points and triangles of the rim"""
  e=border(i);B=np.unique(e);M=np.full(len(p),-1);M[B]=np.arange(len(B));out=np.zeros((len(p),3));T=i[np.isin(i,B).any(1)]
  for t in T:
    for k in t:
      if M[k]>=0: out[k]+=p[k]-p[t].mean(0)
  out/=np.linalg.norm(out,axis=1,keepdims=True)+1e-9;a=p[B]+out[B]*.0015-n[B]*deep*.45;b=p[B]-out[B]*back-n[B]*deep;P=np.r_[p[B],a,b];m=len(B);nr=np.r_[n[B]*.75+out[B]*.65,out[B],-n[B]*.3+out[B]*.9];nr/=np.linalg.norm(nr,axis=1,keepdims=True);I=[]
  for x,y in e:
    for r in (0,1): s,t=M[x]+r*m,M[y]+r*m;I+=[[s,s+m,t],[t,s+m,t+m]]
  return P,nr,np.array(I)
def beneath(p,i,bib,small):
  """under the apron the waistcoat lies flat behind it, and where nobody can see it there is none"""
  q=sample(bib['p'],bib['i'],.006)[0];q=q[q[:,1]>.10];tr=KD(q[:,:2]);d,k=tr.query(p[:,:2],12);z=np.where(d<.012,q[k][:,:,2],9).min(1);front=(p[:,2]>0)&(z<9);p=p.copy();p[:,2]=np.where(front,np.minimum(p[:,2],z-.006),p[:,2])
  # how far a point is from the outline of the apron
  g=.005;H=np.zeros((160,160),bool);c=((q[:,:2]-[-.4,0.])/g).astype(int);H[c[:,0].clip(0,159),c[:,1].clip(0,159)]=True;H=nd.binary_closing(H,iterations=2);H[:,:22]=True;D=nd.distance_transform_edt(H)*g;c=((p[:,:2]-[-.4,0.])/g).astype(int);deep=(D[c[:,0].clip(0,159),c[:,1].clip(0,159)]>(.028 if not small else .04))&front
  i=i[~deep[i].all(1)];u,k=np.unique(i,return_inverse=True);return p[u],k.reshape(-1,3)
def wool(p,n):
  """one patch of his cloth, laid straight on: ribs run down"""
  side=np.abs(n[:,0])>.75;a=np.where(side,p[:,2],p[:,0]);return np.stack([.621+np.clip(a*.13,-.034,.034),.378+np.clip((p[:,1]-.42)*.12,-.034,.034)],1)
def tailor(g2,g3,ids,h,off,small):
  a,b=get(g2),get(g3);ca,cb=a['c'][a['i'][:,0]],b['c'][b['i'][:,0]];shirt=take(a,ca==ids['shirt']);vest=take(a,ca==ids['vest']);bib=take(a,np.isin(ca,ids['bib']))
  # everything that is not shirt, waistcoat or strap stays as it is in the finished file
  cloth=take(a,np.isin(ca,[ids['shirt'],ids['vest']]+ids['strap']));tr=KD(np.round(cloth['p'],4));mid=b['p'][b['i']].mean(1)
  other=take(a,~np.isin(ca,[ids['shirt'],ids['vest']]+ids['strap']));to=KD(other['p']);d=to.query(b['p'])[0];near=(d[b['i']]<.0125).all(1);d2=KD(cloth['p']).query(b['p'])[0];sel=np.zeros(len(b['i']),bool)
  for c in np.unique(cb):
    k=cb==c;v=np.unique(b['i'][k]);sel[k]=np.median(d[v])<np.median(d2[v])-1e-6 or (np.median(d[v])<2e-4)
  rest=take(b,sel);print('kept as it is',sel.sum(),'of',len(sel),'other there',len(other['i']))
  W=dense(shirt);F=field(shirt,W);p,i,G=shell(shirt,vest,h,off);p,i=beneath(p,i,take(a,ca==ids['bib'][0]),small);n=normals(p,i);print('waistcoat',len(i),'triangles')
  bones=shirt['bones'];ix={q:k for k,q in enumerate(bones)}
  def give(q,sg=.030):
    """the waistcoat goes with the chest, and at the armhole a little with the arm"""
    X=F(q,sg);
    for s,sg in (('l',1),('r',-1)):
      if a['p'][np.argmax(dense(a)[:,ix['hand_'+s]]),0]*sg<0: sg=-sg
      f=ARM*sm(.13,.215,q[:,0]*sg)*sm(.40,.52,q[:,1]);X=X*(1-f)[:,None];X[:,ix['upperarm_'+s]]+=f
    return X
  P,N,I=edge(p,i,n,.011,.006 if not small else 0);q=np.r_[p,P];j,w=four(give(q));new=dict(p=q,n=np.r_[n,N],u=np.r_[wool(p,n),wool(P,np.r_[n[np.unique(border(i))]]*1 if False else np.repeat(n[np.unique(border(i))][None],3,0).reshape(-1,3))],j=j,w=w,i=np.r_[i,I+len(p)],col=np.r_[np.ones((len(p),3)),np.repeat([[1.,1,1],[.8,.8,.8],[.35,.35,.35]],len(P)//3,0)],m=np.zeros((len(q),3)))
  # shirt: collar and front go with the field, the sleeve with the arm, softly from one to the other
  s=shirt;x=np.abs(s['p'][:,0]);wd=np.unique(np.round(s['p']*5000).astype(int),axis=0,return_inverse=True)[1].ravel();m=wd.max()+1;cnt=np.bincount(wd,minlength=m)[:,None];Y=np.zeros((m,len(bones)));np.add.at(Y,wd,W);Y/=cnt;Q=np.zeros((m,3));np.add.at(Q,wd,s['p']);Q/=cnt;e=wd[s['i']];E=np.unique(np.sort(np.r_[e[:,:2],e[:,1:],e[:,[2,0]]],1),axis=0);E=E[E[:,0]!=E[:,1]];deg=np.maximum(np.bincount(E.ravel(),minlength=m),1)[:,None];ax=np.abs(Q[:,0]);gk=(sm(.10,.16,ax)*(1-sm(.34,.42,ax))*sm(.36,.44,Q[:,1]))[:,None]
  for _ in range(40 if not small else 6): Z=np.zeros_like(Y);np.add.at(Z,E[:,0],Y[E[:,1]]);np.add.at(Z,E[:,1],Y[E[:,0]]);Y=Y+(Z/deg-Y)*gk*.7
  Y=Y[wd];up=sm(.10,.20,s['p'][:,1])[:,None];k=((1-sm(.192,.262,x)))[:,None]*up;Y=Y*(1-k)+give(s['p'])*k;s['j'],s['w']=four(Y)
  # what the waistcoat hides
  inside=np.minimum.reduce([s['p'][:,1]-HEM,arm_cut(s['p']),neck_cut(s['p'])]);far=KD(p).query(s['p'])[0];under=(inside>0)&(far<.09)
  sink=sm(.0,.022,inside)*under*np.where(s['p'][:,1]<HEM+.05,.004,.014);ws=np.zeros((m,3));np.add.at(ws,wd,s['n']);ws/=np.linalg.norm(ws,axis=1,keepdims=True)+1e-9;s['p']-=ws[wd]*sink[:,None]
  rim_=np.where((x>.10)&(s['p'][:,1]>.30),.30,.03);hide=(under&(inside>rim_))[s['i']].all(1);shirt=take(s,~hide);print('shirt cut away',hide.sum(),'of',len(hide))
  # apron, band and bow on his chest: the same field, and outside the waistcoat
  # so does the skin of his neck and shoulders
  q=rest;r=np.minimum.reduce([q['p'][:,1]-.40,arm_cut(q['p']),neck_cut(q['p'])]);nk=(np.abs(q['p'][:,0])<.2)&((np.abs(q['p'][:,0])>.118)|(q['p'][:,1]<.60))&(q['p'][:,1]>.40)&(KD(bib['p']).query(q['p'])[0]>.02);print('skin nobody sees',((r>.012)&nk)[q['i']].all(1).sum());q=rest=take(q,~((r>.012)&nk)[q['i']].all(1))
  sp,st,_,_=sample(shirt['p'],shirt['i'],.006);sd,sj=KD(sp).query(q['p']);isn=(np.abs(q['p'][:,0])<.2)&(q['p'][:,1]>.40)&(KD(bib['p']).query(q['p'])[0]>.02);cov=isn&(q['p'][:,1]<.69)&(sd<.035)&(((sp[sj]-q['p'])*q['n']).sum(1)>-.004)
  open_=KD(q['p'][isn&~cov]).query(q['p'])[0];q['p']-=q['n']*(sm(.0,.02,open_)*cov*.010)[:,None];gone=(cov&(open_>np.where(np.abs(q["p"][:,0])>.125,.018,9)))[q['i']].all(1);print('skin under the shirt',gone.sum());q=rest=take(q,~gone)
  v=KD(bib['p']).query(q['p'])[0]<.02;v&=(q['p'][:,1]>-.12)
  bow=(q['p'][:,1]>.10)&(q['p'][:,2]<-.12)&(np.abs(q['p'][:,0])<.14);v=v|bow
  t=sm(-.08,.20,q['p'][:,1])*v;d0=G(q['p']);gr=np.stack([G(q['p']+np.eye(3)[k]*.004)-G(q['p']-np.eye(3)[k]*.004) for k in range(3)],1);gr/=np.linalg.norm(gr,axis=1,keepdims=True)+1e-9
  wool_there=(q['p'][:,1]>HEM-.02)&v&(np.minimum(arm_cut(q['p']),neck_cut(q['p']))>-.02);print('apron points that lay under the waistcoat',(d0[wool_there]<.003).sum(),'of',wool_there.sum());push=np.where(wool_there,np.clip(.0055-d0,0,.03),0);tp=KD(q['p']);dn,jn=tp.query(q['p'],24);push=np.where((dn<.022)&v[jn],push[jn],0).max(1)*v;q['p']+=gr*push[:,None]
  X=dense(q)*(1-t)[:,None]+give(q['p'],.075)*t[:,None];j,w=four(X);q['j']=np.where(v[:,None],j,q['j']);q['w']=np.where(v[:,None],w,q['w'])
  parts=[q,shirt,new]+([] if small else [strap(G,give,bib,sg,b) for sg in (1,-1)]);out={k:np.concatenate([o[k] for o in parts]) for k in KEYS};n0=0;I=[]
  for o in parts: I.append(o['i']+n0);n0+=len(o['p'])
  out['i']=np.concatenate(I);print('all',len(out['i']),'triangles',len(out['p']),'points');return out
def strap(G,give,bib,sg,b):
  """the apron's band over the shoulder, a flat clean ribbon from the bib to under the collar"""
  y=np.linspace(.500,.700,16);x=sg*(.086+.012*np.sin(np.linspace(0,1,16)*1.6));c=[]
  for X_,Y_ in zip(x,y):
    z=np.linspace(.36,-.05,400);v=G(np.stack([np.full(400,X_),np.full(400,Y_),z],1));k=np.argmax(v<.004);c.append([X_,Y_,z[k]])
  c=np.array(c);c[:,2]=np.convolve(np.pad(c[:,2],2,'edge'),[.1,.2,.4,.2,.1],'valid');dive=np.clip((np.linspace(0,1,16)-.88)/.12,0,1)[:,None]*.03;d=np.gradient(c,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);nr=np.stack([G(c+np.eye(3)[k]*.005)-G(c-np.eye(3)[k]*.005) for k in range(3)],1);nr/=np.linalg.norm(nr,axis=1,keepdims=True);s=np.cross(d,nr);s/=np.linalg.norm(s,axis=1,keepdims=True);c=c-nr*dive;w=.0125;R=[c-s*w-nr*.004,c-s*w+nr*.0012,c+nr*.0022,c+s*w+nr*.0012,c+s*w-nr*.004];Nn=[-s,nr-s*.3,nr,nr+s*.3,s];p=np.concatenate(R);n=np.concatenate(Nn);n/=np.linalg.norm(n,axis=1,keepdims=True);m=len(c);I=[]
  for r in range(4):
    for k in range(m-1): a,e=r*m+k,(r+1)*m+k;I+=[[a,e,a+1],[a+1,e,e+1]]
  I=np.array(I);f=np.cross(p[I[:,1]]-p[I[:,0]],p[I[:,2]]-p[I[:,0]]);
  if (f*n[I[:,0]]).sum()<0: I=I[:,::-1]
  # the cloth of the bib itself: the point of the bib that is nearest to its top corner, and a little round it
  q=bib['p'];o=np.argsort(np.linalg.norm(q-[sg*.06,.42,.2],axis=1))[0];u0=bib['u'][o];u=np.stack([u0[0]+np.repeat(np.linspace(-.006,.006,5),m),u0[1]+np.tile(np.linspace(-.012,.012,m),5)],1);j,wt=four(give(p));return dict(p=p,n=n,u=u,j=j,w=wt,i=I,col=np.ones((len(p),3))*np.repeat([.7,.95,1,.95,.7],m)[:,None],m=np.zeros((len(p),3)))
ARM=.45
if __name__=='__main__':
  A,B=json.load(open(sys.argv[1])),json.load(open(sys.argv[2]));O={}
  O['body0']=tailor(A['body0'],B['body0'],dict(shirt=1,vest=3,bib=[5,9],strap=[12,20]),.016,.010,False)
  O['body1']=tailor(A['body1'],B['body1'],dict(shirt=1,vest=3,bib=[5,6],strap=[16,8]),.036,.012,True)
  for k,o in O.items(): B[k]={**B[k],**{q:o[q].ravel().tolist() for q in ('p','n','u','j','w','i','col')},'t':[o['m'].ravel().tolist()] if B[k]['t'] else []}
  json.dump({k:B[k] for k in O},open(sys.argv[3],'w'))

# Paint hand skin detail into David's D-body atlas: knuckle creases (dorsal arcs + palm flexion lines), knuckle colour,
# nails (plate, cuticle, free edge, dirt under the edge), back-of-hand veins, pores; writes colour, height->normal, roughness.
import numpy as np, cv2, os, sys
E=lambda k,d: float(os.environ.get(k,d))
d=np.load('/tmp/dv/hand.npz'); RES=int(E('RES','4096'))
base=cv2.imread(os.environ.get('BASE','/tmp/dv/body_fix.png')); base=cv2.resize(base,(RES,RES),interpolation=cv2.INTER_LANCZOS4)
UV,PP,NN=d['uv'],d['p'],d['n']
P=np.zeros((RES,RES,3),np.float32); N=np.zeros((RES,RES,3),np.float32); M=np.zeros((RES,RES),bool)
for t,p,n in zip(UV,PP,NN):
  q=np.stack([t[:,0]*RES,(1-t[:,1])*RES],-1)
  x0,y0=np.floor(q.min(0)).astype(int)-1; x1,y1=np.ceil(q.max(0)).astype(int)+1
  x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,RES-1),min(y1,RES-1)
  xs,ys=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
  a,b,c=q; den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(den)<1e-9: continue
  w0=((b[1]-c[1])*(xs-c[0])+(c[0]-b[0])*(ys-c[1]))/den; w1=((c[1]-a[1])*(xs-c[0])+(a[0]-c[0])*(ys-c[1]))/den; w2=1-w0-w1
  e=-.02; ins=(w0>=e)&(w1>=e)&(w2>=e)
  if not ins.any(): continue
  W=np.stack([w0,w1,w2],-1)[ins]; yy=(ys[ins]-.5).astype(int); xx=(xs[ins]-.5).astype(int)
  P[yy,xx]=W@p; N[yy,xx]=W@n; M[yy,xx]=True
N/=np.maximum(np.linalg.norm(N,axis=-1,keepdims=True),1e-6)
iy,ix=np.nonzero(M); p=P[iy,ix]; n=N[iy,ix]; K=len(p); print('texels',K)
B=lambda k: d['B_'+k]
Hh=np.zeros(K,np.float32); dL=np.zeros(K,np.float32); dA=np.zeros(K,np.float32); dB=np.zeros(K,np.float32); R=np.full(K,E('R0','.56'),np.float32); nailm=np.zeros(K,np.float32)
rng=np.random.default_rng(7)
def seg_dist(p,a,b):
  ab=b-a; t=np.clip(((p-a)@ab)/(ab@ab),0,1); return np.linalg.norm(p-(a+t[:,None]*ab),axis=1),t
up=np.array([0,0,1.])
for side in 'lr':
  hand=B('hand_'+side); fingers=['index','middle','ring','pinky','thumb']
  segs=[]
  for f in fingers:
    names=[f'{f}_01_{side}',f'{f}_02_{side}',f'{f}_03_{side}']
    tip=B(f'{f}_04_leaf_{side}')[0]
    pts=[B(nm)[0] for nm in names]+[tip]
    for i in range(3): segs.append((f,i,pts[i],pts[i+1]))
  segs.append(('palm',0,hand[0],np.mean([B(f'{f}_01_{side}')[0] for f in ['index','middle','ring','pinky']],0)))
  sel=(np.sign(p[:,0])==(1 if side=='l' else -1))
  ds=np.stack([seg_dist(p,a,b)[0] for _,_,a,b in segs],1); near=ds.argmin(1)
  for si,(f,i,a,b) in enumerate(segs):
    m=sel&(near==si)
    if not m.any(): continue
    q=p[m]; nq=n[m]; ax=(b-a)/np.linalg.norm(b-a); L=np.linalg.norm(b-a)
    dors=up-(up@ax)*ax; dors/=np.linalg.norm(dors); lat=np.cross(ax,dors)
    s=(q-a)@ax; w=nq@dors; lt=(q-a)@lat
    if f=='palm':
      # veins on the back of the hand: 3 sinuous paths wrist -> knuckle gaps
      tt=np.clip(s/L,0,1); dw=np.clip(w,0,1)**1.5
      for k,(l0,l1,ph) in enumerate([(-.008,-.018,0.),(0.,.004,1.7),(.008,.02,3.1)]):
        c=l0+(l1-l0)*tt+.0025*np.sin(tt*7+ph)
        prof=np.exp(-((lt-c)/E('VW','.0011'))**2)*np.clip((tt-.08)/.2,0,1)*np.clip((.85-tt)/.2,0,1)*dw
        Hh[m]+=prof*E('VH','.35'); dL[m]-=prof*E('VL','7'); dB[m]-=prof*5; dA[m]-=prof*2
      continue
    # joint at a (proximal end of this segment): creases straddle it
    for jd,(j,env,arcs) in enumerate([(0,.0045,7)]):
      sd=s+ .0006*np.sin(lt*900+i*2.1)+rng.normal(0,.00012,len(s))
      dorsal=np.clip(w,0,1)**.7; ventral=np.clip(-w,0,1)**.7
      envl=np.exp(-(s/(env*(1.25 if i==0 else 1)))**2)
      cr=np.zeros_like(s)
      for k in range(-arcs//2,arcs//2+1):
        cr+=np.exp(-((sd-k*E('CSP','.0011'))/E('CWID','.00028'))**2)*(1-abs(k)/(arcs/2+1))
      latf=np.exp(-(lt/.008)**2)
      dc=cr*envl*dorsal*latf*(E('DKN','1.0') if i>0 else .55)
      Hh[m]-=dc*E('CH','.55'); dL[m]-=dc*E('CL','9'); R[m]+=dc*.08
      # palm flexion crease (one or two deep lines)
      pc=(np.exp(-((sd+.0007)/.00035)**2)+np.exp(-((sd-.0007)/.00035)**2)*(i==1))*ventral
      Hh[m]-=pc*.9; dL[m]-=pc*14; dA[m]+=pc*3
      # knuckle colour (dorsal, over the joint)
      kb=np.exp(-(s/.006)**2-(lt/.007)**2)*dorsal
      dL[m]-=kb*E('KL','5'); dA[m]+=kb*E('KA','5'); R[m]-=kb*.06
    if i==2:  # distal segment: nail
      u=s/L
      nail=np.clip((u-.38)/.04,0,1)*np.clip((1.02-u)/.03,0,1)*np.clip((.0058-np.abs(lt))/.0009,0,1)*np.clip((w-.35)/.15,0,1)
      edge=np.clip((u-.9)/.03,0,1)*nail        # white free edge
      cut=np.exp(-((u-.4)/.012)**2)*np.clip((.006-np.abs(lt))/.001,0,1)*np.clip((w-.3)/.2,0,1)  # cuticle line
      fold=np.exp(-((np.abs(lt)-.0059)/.0005)**2)*np.clip((u-.4)/.05,0,1)*np.clip((w-.2)/.2,0,1)   # lateral folds
      dirt=np.exp(-((u-.985)/.008)**2)*np.clip((.0055-np.abs(lt))/.0012,0,1)*np.clip((w-.2)/.2,0,1)
      dL[m]+=nail*E('NL','10')+edge*18-cut*14-fold*10-dirt*E('DIRT','38'); dA[m]+=nail*3-edge*4; dB[m]+=-nail*5-edge*4+dirt*6+cut*2
      Hh[m]+=nail*.25-cut*.5-fold*.4-dirt*.2; R[m]=R[m]*(1-nail)+nail*E('NR','.3')+dirt*.15; nailm[m]=np.maximum(nailm[m],nail)
# pores / fine skin texture
def img(v,fill=0.):
  o=np.full((RES,RES),fill,np.float32); o[iy,ix]=v; return o
Hi=img(Hh); 
nz=rng.normal(0,1,(RES,RES)).astype(np.float32); fine=cv2.GaussianBlur(nz,(0,0),.8)*E('PORE','.10')+cv2.GaussianBlur(nz,(0,0),1.6)*E('PORE2','.03')
NM=img(nailm); Hi+=fine*(1-NM)*M
# colour
lab=cv2.cvtColor(base,cv2.COLOR_BGR2LAB).astype(np.float32)
mot=cv2.GaussianBlur(rng.normal(0,1,(RES//16,RES//16)).astype(np.float32),(0,0),1.2); mot=cv2.resize(mot,(RES,RES))
for c,v in zip(range(3),[img(dL)+mot*E('MOT','2.5')*M,img(dA)+mot*1.2*M,img(dB)]):
  vv=cv2.GaussianBlur(v,(0,0),.6); lab[...,c]+=vv
col=cv2.cvtColor(np.clip(lab,0,255).astype(np.uint8),cv2.COLOR_LAB2BGR)
cv2.imwrite('/tmp/dv/body_col.png',col,[cv2.IMWRITE_PNG_COMPRESSION,1])
# normal (tangent space: +x = +u, +y = +v; image y is -v)
Hs=cv2.GaussianBlur(Hi,(0,0),.7)*E('NS','1.6')
gx=cv2.Sobel(Hs,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(Hs,cv2.CV_32F,0,1,ksize=3)/8
nx,ny=-gx,gy; nz_=np.ones_like(nx); l=np.sqrt(nx**2+ny**2+1); nrm=np.stack([nz_/l,ny/l,nx/l],-1)  # BGR
cv2.imwrite('/tmp/dv/body_nrm.png',((nrm*.5+.5)*255).astype(np.uint8))
Ri=img(R,.5)+cv2.GaussianBlur(rng.normal(0,1,(RES,RES)).astype(np.float32),(0,0),2)*.05*M
cv2.imwrite('/tmp/dv/body_rgh.png',(np.clip(Ri,0,1)*255).astype(np.uint8))
print('done')

"""Nora, 9: her own face, curls, collar and nightshirt out of the ten-year-old's figure. Order: nora_geo.mjs, nora_tex.mjs, shape.py, nora_build.mjs"""
import json, numpy as np, cv2
from scipy.spatial import cKDTree
D='/tmp/nora/'; O=D+'out/'; rng=np.random.default_rng(9)
g=json.load(open(D+'geo.json')); lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4); srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,0,1)**(1/2.4)-.055)
sm=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def M(o): return np.array(o['jw'][o['joints'].index('Head')]).reshape(4,4).T@np.array(o['IB']).reshape(4,4).T
for o in g.values():
    o['M']=M(o); P=np.array(o['P']).reshape(-1,3); o['X']=P@o['M'][:3,:3].T+o['M'][:3,3]; o['F']=np.array(o['F']).reshape(-1,3); o['uv']=np.array(o['uv']).reshape(-1,2)
    o['T']={n:np.array(t).reshape(-1,3)@o['M'][:3,:3].T for n,t in zip(o.get('tn') or [],o['T'])}; o['j']=np.array(o['j']).reshape(-1,4); o['w']=np.array(o['w']).reshape(-1,4)
def normals(X,F):
    _,i=np.unique(np.round(X,5),axis=0,return_inverse=True); i=i.ravel(); n=np.cross(X[F[:,1]]-X[F[:,0]],X[F[:,2]]-X[F[:,0]]); S=np.zeros((i.max()+1,3))
    for k in range(3): np.add.at(S,i[F[:,k]],n)
    N=S[i]; return N/(np.linalg.norm(N,axis=1,keepdims=True)+1e-12)
# ---------- the face
EL=np.array([.030,1.241,.106]); ER=EL*[-1,1,1]
def G(X,c,s): return np.exp(-(((X-np.array(c))/np.array(s))**2).sum(1)/2)[:,None]
def warp(X):
    X=X.copy(); 
    # eyes a little bigger and further apart, ball and lids alike
    for c,s in ((EL,1),(ER,-1)):
        r=np.linalg.norm((X-c)*[1,1,.8],axis=1); w=(1-sm(.017,.034,r))[:,None]; X+=w*((X-c)*.09+np.array([.0012*s,.001,0]))
    front=sm(.06,.10,X[:,2])[:,None]
    # nose: short, low bridge, round tip, wide wings
    X+=G(X,[0,1.236,.131],[.010,.014,.02])*[0,0,-.0030]; w=G(X,[0,1.206,.135],[.019,.0095,.016]); X[:,0]+=w[:,0]*X[:,0]*.30; X+=G(X,[0,1.208,.143],[.009,.009,.012])*[0,.0022,-.0005]
    # full lips
    w=G(X,[0,1.180,.130],[.021,.0105,.02]); X[:,2]+=w[:,0]*.0024; X[:,1]+=w[:,0]*(X[:,1]-1.180)*.24
    w=G(X,[0,1.180,.130],[.030,.012,.02]); X[:,0]+=w[:,0]*X[:,0]*.05
    # round high cheeks, narrow jaw, small chin
    for s in (1,-1): X+=G(X,[.043*s,1.210,.107],[.017,.015,.022])*[.0008*s,.001,.0036]; X+=G(X,[.066*s,1.165,.055],[.022,.022,.034])*[-.0072*s,.0008,0]; X+=G(X,[.04*s,1.155,.10],[.018,.016,.025])*[-.0042*s,.0015,-.001]
    X+=G(X,[0,1.153,.120],[.017,.012,.02])*[0,.0022,-.0010]
    # high round forehead
    X+=G(X,[0,1.300,.125],[.045,.026,.03])*[0,.001,.0045]
    return X
S={}
def put(name,o,X=None,T=None,**k):
    X=o['X'] if X is None else X; inv=np.linalg.inv(o['M']); r=dict(P=(X@inv[:3,:3].T+inv[:3,3]).ravel().tolist(),N=normals(X,o['F']).ravel().tolist(),**k)
    if T is not None: r['T']={n:(t@inv[:3,:3].T).ravel().tolist() for n,t in T.items()}; N0=normals(X,o['F']); r['TN']={n:(normals(X+t,o['F'])-N0).ravel().tolist() for n,t in T.items()}
    S[name]=r
for n in ('maia_head','maia_eyes','maia_teeth','maia_tongue','maia_inlip','maia_lash'):
    o=g[n]; T=dict(o['T']); open_=np.zeros_like(o['X'])
    for s in 'LR':
        if 'blink_'+s in T: b=T['blink_'+s]; open_-=.06*b; T['blink_'+s]=b*1.06
    if n in('maia_teeth','maia_tongue'): W=lambda X:X  # whole teeth are never bent
    else: W=warp
    A=W(o['X']+open_); T={k:W(o['X']+open_+t)-A for k,t in T.items()}; o['Y']=A;
    if n in ('maia_head','maia_lash'): # a shut lid goes over the ball, never through it
        E_=warp(g['maia_eyes']['X']); 
        for sd,c in (('L',EL),('R',ER)):
            c=warp(c[None])[0]; q=E_[np.sign(E_[:,0])==np.sign(c[0])]; c=np.array([(q[:,0].max()+q[:,0].min())/2,c[1],c[2]]) if abs(q[:,0].max()+q[:,0].min()-2*c[0])>.004 else c; R_=np.linalg.norm(q-c,axis=1).max(); R_+=.0006*(n=='maia_lash'); t=T['blink_'+sd]; mv=(np.linalg.norm(t,axis=1)>.0006); P_=A+t; d_=P_-c; r_=np.linalg.norm(d_,axis=1); near=mv&(r_<R_+.0024)&(d_[:,2]>0)&(r_>R_-.008); print('lid',sd,'ball',R_.round(4),'pushed',near.sum()); P_[near]=c+d_[near]/r_[near][:,None]*(R_+.0024); T['blink_'+sd]=P_-A
    put(n,o,A,T)
# a missing upper front tooth
o=g['maia_teeth']; X=o['X']; F=o['F']; _,wd=np.unique(np.round(X,5),axis=0,return_inverse=True); wd=wd.ravel(); par=np.arange(wd.max()+1)
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for f in F:
    a,b,c=(find(wd[i]) for i in f); par[b]=a; par[find(c)]=a
lab=np.array([find(i) for i in wd]); best=[]
for l in np.unique(lab):
    q=X[lab==l]; print('tooth part',l,len(q),q.mean(0).round(4),(np.ptp(q,axis=0)*1000).round(1)); 
    if np.ptp(q[:,0])<.014 and q.mean(0)[1]>1.18 and .001<q.mean(0)[0]<.009: best.append(l)
print('gone',best); keep=~np.isin(lab[F[:,0]],best[:1]); S['maia_teeth']['F']=F[keep].ravel().tolist()
# ---------- skin picture
im=cv2.imread(D+'maia_head_BaseColor.jpeg')[:,:,::-1]/255.; H=im.shape[0]; L=lin(im); lum=L.mean(2); yy,xx=np.mgrid[0:H,0:H]/H
face=(yy<.72); hair=(cv2.GaussianBlur((lum<.045).astype(np.float32),(0,0),9)>.5)&(yy<.67)
skin=lum>.06; wide=np.stack([cv2.GaussianBlur((L[:,:,c]*skin*face).astype(np.float32),(0,0),70) for c in range(3)],2)/(cv2.GaussianBlur((skin&face).astype(np.float32),(0,0),70)[:,:,None]+1e-4)
base=np.array([.33,.175,.098]) # what the old picture is on the whole
det=L/np.maximum(wide,.02); want=np.array([.222,.100,.057]); flat=np.clip(wide/base,.6,1.4)**.35; new=want*flat*det**np.array([.92,.98,1.0])
wall=(L[:,:,0]>L[:,:,1]*4.2)&(yy>.7); wall=cv2.GaussianBlur(wall.astype(np.float32),(0,0),2)[:,:,None]; low=(yy>.70)[:,:,None]
n2=want*np.clip((L/np.array([.42,.19,.10])),.75,1.25)**.6; new=np.where(low,n2,new); new=new*(1-wall)+L*.8*wall
# the lips: darker brown rose, a little dry
lip=np.exp(-(((xx-.5)/.085)**4+((yy-.615)/.042)**4))[:,:,None]; ro=np.clip((L[:,:,0]/(L[:,:,1]+1e-4)-2.0)/1.0,0,1); ro=cv2.GaussianBlur(ro.astype(np.float32),(0,0),4)[:,:,None]*lip; new=new*(1-ro)+ro*new*np.array([.98,.72,.86])
# dark squiggles where the picture of the lips was stretched over the slit
lz=(np.clip(1-np.abs(xx-.5)/.105,0,1)>0)&(yy>.575)&(yy<.655); lz=cv2.GaussianBlur(lz.astype(np.float32),(0,0),7)[:,:,None]; bl=np.stack([cv2.GaussianBlur(new[:,:,c].astype(np.float32),(0,0),sigmaX=22,sigmaY=7) for c in range(3)],2); new=new*(1-lz)+lz*np.clip(new,bl*.80,bl*1.22)
# dark under the eyes
for x in (.36,.64): e=np.exp(-(((xx-x)/.045)**2+((yy-.415)/.018)**2))[:,:,None]; new*=1-e*np.array([.20,.24,.18])
# her own brows: the old ones painted out, then new hairs, straighter and fuller
for s,x0 in ((1,.355),(-1,.645)):
    box=np.exp(-(((xx-x0)/.105)**6+((yy-.317)/.067)**10)); m=np.clip(box*1.4,0,1)[:,:,None].astype(np.float32)
    smo=np.stack([cv2.GaussianBlur(new[:,:,c].astype(np.float32),(0,0),3) for c in range(3)],2); src=want*np.clip(flat,.8,1.15); no=(rng.normal(0,1,(H,H))); no=cv2.GaussianBlur(no,(0,0),1.6)*.10+cv2.GaussianBlur(no,(0,0),7)*.35; new=new*(1-m)+m*src*(1+no[:,:,None])*1.02
br=np.zeros((H,H),np.float32)
for s in (1,-1):
    for _ in range(620):
        t=rng.random()**.85; bx=.5+s*(-.070-.150*t); arch=.300-.030*np.sin(np.pi*min(1,t*.62+.12))+.014*sm(.7,1,t); w=.0135*(1-t*.75)*(sm(-.05,.12,t)*.5+.5); by=arch+rng.uniform(-1,1)*w; a=np.deg2rad(62*(1-t)**2-14*t+4+rng.normal(0,8)-(by-arch)/w*-14); l=.019*(1-.3*t)*rng.uniform(.7,1.2)
        p0=np.array([bx,by]); p1=p0+np.array([-s*np.cos(a),-np.sin(a)])*l; p0=p0-(p1-p0)*.4; p1=p1-(p1-p0)*.28
        cv2.line(br,tuple(int(v*H*16) for v in p0),tuple(int(v*H*16) for v in p1),float(rng.uniform(.35,.8)),1,cv2.LINE_AA,4)
br=cv2.GaussianBlur(br,(0,0),.7)*.85+cv2.GaussianBlur(br,(0,0),8)*.52; br=np.clip(br,0,.80)[:,:,None]; new=new*(1-br)+br*np.array([.017,.010,.007])
# scalp under the curls
hair&=~((np.abs(xx-.5)<.21)&(yy>.24)&(yy<.62)) # brows and lashes are dark too, and no scalp
sc=cv2.GaussianBlur((hair|(yy<.17)&(yy<.72)).astype(np.float32),(0,0),14)[:,:,None]; sc=np.clip(sc*1.5,0,1)
from scipy.interpolate import LinearNDInterpolator as LI
hdX=g['maia_head']['Y']; hu=g['maia_head']['uv']; hq=(hu[:,1]<.40)&(hdX[:,2]>.0); _y,_x=np.mgrid[0:256,0:256]/255.; PM=LI(hu[hq],hdX[hq][:,:2])(_x,_y); PM=np.nan_to_num(PM,nan=-9).astype(np.float32); PM=cv2.resize(PM,(H,H),interpolation=cv2.INTER_LINEAR)
line=lambda x:1.3135-.22*np.maximum(0,np.abs(x)-.026)+.0012*np.sin(x*420+1)+.0008*np.sin(x*790)
mid_=np.clip((np.abs(PM[:,:,0])-.052)/.012,0,1)*1.; ok=(PM[:,:,1]>1.2)&(yy<.36); fr=sm(-.001,.007,PM[:,:,1]-line(PM[:,:,0])-.0045); sc=np.where(ok[:,:,None],(sc[:,:,0]*mid_+fr*(1-mid_))[:,:,None],sc)
# short soft hairs grow out over the edge of it
bh=np.zeros((H,H),np.float32); cy,cx=np.where((sc[:,:,0]>.25)&(sc[:,:,0]<.7)&(yy<.45)&(np.abs(xx-.5)<.32))
for q in rng.choice(len(cy),1500):
    a=np.pi/2+rng.normal(0,.75)+(cx[q]/H-.5)*-2.; l=rng.uniform(9,26); p=np.array([cx[q],cy[q]],float); bend=rng.normal(0,.16); v=rng.uniform(.25,.75)
    for _ in range(6): p2=p+np.array([np.cos(a),np.sin(a)])*l/6; cv2.line(bh,tuple((p*16).astype(int)),tuple((p2*16).astype(int)),float(v),1,cv2.LINE_AA,4); p=p2; a+=bend; v*=.85
sc=np.maximum(sc,bh[:,:,None]*.9); new=new*(1-sc)+sc*np.array([.014,.009,.006])*(1+.5*cv2.GaussianBlur(rng.normal(0,1,(H,H)),(0,0),2)[:,:,None])
cv2.imwrite(O+'head.png',(np.clip(srgb(new),0,1)*255).astype(np.uint8)[:,:,::-1])
rm=cv2.imread(D+'maia_head_MetallicRoughness.jpeg'); cv2.imwrite(O+'head_mr.png',rm)
nm=cv2.imread(D+'maia_head_Normal.jpeg').astype(np.float32); hh=nm.shape[0]; bm=np.zeros((hh,hh),np.float32)
Y2,X2=np.mgrid[0:hh,0:hh]/hh
for x0 in (.355,.645): bm=np.maximum(bm,np.exp(-(((X2-x0)/.105)**6+((Y2-.317)/.067)**10)))
bm=np.clip(cv2.GaussianBlur(np.maximum(bm,cv2.resize(sc[:,:,0].astype(np.float32),(hh,hh))),(0,0),4),0,1)[:,:,None]; nm=nm*(1-bm)+bm*cv2.GaussianBlur(nm,(0,0),14); cv2.imwrite(O+'head_n.png',nm.astype(np.uint8))
# hands: only the hands of that sheet are kept, all the rest becomes one even tone
hd=lin(cv2.imread(D+'maia_hands_BaseColor.jpeg')[:,:,::-1]/255.); h=hd.shape[0]; yy,xx=np.mgrid[0:h,0:h]/h; used=np.zeros((h,h),np.uint8); q=g['maia_hands']; 
for f in q['F']: cv2.fillConvexPoly(used,(q['uv'][f]*h).round().astype(np.int32),255)
used=cv2.dilate(used,np.ones((9,9),np.uint8))>0; av=np.median(hd[used],axis=0); print('hands',av,used.mean()); hw=np.array([.208,.094,.053])*np.clip(hd/av,.45,2.3)**np.array([.8,.9,.95]); hw=np.where(used[:,:,None],hw,np.array([.208,.094,.053])); cv2.imwrite(O+'hands.png',cv2.resize((np.clip(srgb(hw),0,1)*255).astype(np.uint8)[:,:,::-1],(1024,1024),interpolation=cv2.INTER_AREA))
# grey eyes
ey=cv2.resize(cv2.imread(D+'maia_eyes_BaseColor.jpeg')[:,:,::-1],(512,512))/255.; y,x=np.mgrid[0:512,0:512]; r=np.hypot(x-255.5,y-255.5)/512; a=np.arctan2(y-255.5,x-255.5); R=.147; fib=sum(np.sin(a*k+rng.uniform(0,6))*rng.uniform(.4,1) for k in (17,23,31,41,53,67))/4
iris=np.stack([.335+.05*fib,.350+.05*fib,.345+.05*fib],2)*(1-.62*sm(.105,.147,r))[:,:,None]*(1+.22*np.exp(-((r-.062)/.014)**2))[:,:,None]; iris+=np.exp(-((r-.058)/.012)**2)[:,:,None]*np.array([.06,.03,-.03]); pup=(1-sm(.046,.053,r))[:,:,None]; iris=iris*(1-pup)+.018*pup; up=(1-.35*(1-sm(.36,.5,y/512)))[:,:,None]; mi=(1-sm(R-.006,R+.006,r))[:,:,None]; ey=ey*.80*(1-mi)+iris*up*mi; cv2.imwrite(O+'eyes.png',(np.clip(ey,0,1)*255).astype(np.uint8)[:,:,::-1])
# ---------- new pieces, all in metres, bones by name
J=g['maia_head']['joints']; new_={}
def piece(name,X,uv,F,j,w,N=None): new_[name]=dict(P=np.asarray(X).ravel().tolist(),N=(normals(np.asarray(X),np.asarray(F)) if N is None else N).ravel().tolist(),uv=np.asarray(uv).ravel().tolist(),F=np.asarray(F).ravel().tolist(),j=np.asarray(j).ravel().tolist(),w=np.asarray(w).ravel().tolist()); print(name,len(F),'faces')
rig=lambda n,b:(np.tile([J.index(b),0,0,0],(n,1)),np.tile([1.,0,0,0],(n,1)))
# curls: a thick shell from the painted hair, then tufts all over it
o=g['maia_head']; X=o['Y']; F=o['F']; u=o['uv']; N=normals(X,F); hb=cv2.GaussianBlur(np.clip(hair|(np.mgrid[0:H,0:H][0]/H<.105),0,1).astype(np.float32),(0,0),6); px=np.clip((u*H).astype(int),0,H-1); fo=(np.abs(X[F].mean(1)[:,0])<.075)&(X[F].mean(1)[:,1]>1.27)&(X[F].mean(1)[:,2]>.02)&(u[F].max(1)[:,1]<.7)
for _ in range(3): # finer over the forehead, so that the hairline can bend
    Fo=F[fo]; n0=len(X); ab=np.stack([Fo[:,[0,1]],Fo[:,[1,2]],Fo[:,[2,0]]],1).reshape(-1,2); X=np.vstack([X,X[ab].mean(1)]); m_=N[ab].mean(1); N=np.vstack([N,m_/np.linalg.norm(m_,axis=1,keepdims=True)]); u=np.vstack([u,u[ab].mean(1)]); m_=(n0+np.arange(len(ab))).reshape(-1,3); Fn=np.vstack([np.stack([Fo[:,0],m_[:,0],m_[:,2]],1),np.stack([m_[:,0],Fo[:,1],m_[:,1]],1),np.stack([m_[:,2],m_[:,1],Fo[:,2]],1),m_]); F=np.vstack([F[~fo],Fn]); c_=X[F].mean(1); pq=np.clip((u*H).astype(int),0,H-1); hm=(hb[pq[:,1],pq[:,0]]>.45)|(X[:,1]>line(X[:,0]))&(np.abs(X[:,0])<.06); hc=hm[F].sum(1); fo=(np.arange(len(F))>=len(F)-len(Fn))&(hc>0)&(hc<3)
px=np.clip((u*H).astype(int),0,H-1); hv=(hb[px[:,1],px[:,0]]>.45)&(u[:,1]<.69)
hv|=(X[:,1]>1.334); fz=(np.abs(X[:,0])<.060)&(X[:,2]>.03)&(X[:,1]>1.27); hv=np.where(fz,(X[:,1]>line(X[:,0]))|hv,hv); hv&=~((np.abs(X[:,0])>.083)&(X[:,1]<1.255)&(X[:,2]>.018)&(X[:,2]<.07)); _,wd=np.unique(np.round(X,5),axis=0,return_inverse=True); wd=wd.ravel(); any_=np.zeros(wd.max()+1); np.maximum.at(any_,wd,(~hv).astype(float)); 
KN=cKDTree(X[(~hv)&(u[:,1]<.72)]); d=KN.query(X)[0]; Ff=F[hv[F].all(1)]; use=np.unique(Ff); back={v:i for i,v in enumerate(use)}
left=sm(.03,.075,X[:,0])*sm(1.20,1.24,X[:,1]); bk=sm(.02,-.04,-0*X[:,0]+X[:,2]) if False else 1-sm(-.045,.01,X[:,2]); T_=.031*(1-.55*left)*(1-.42*bk)
nz=sum(np.sin(X@rng.normal(0,1,3)*k+rng.uniform(0,6)) for k in (90,110,140,170,210,260))/6
th=np.minimum(d*1.0+.0012,T_*(1-np.exp(-d/.012)*.35))*(1+.30*nz); top=X+N*th[:,None]; c0=np.array([0,1.268,.035]); q=top-c0; rr=np.linalg.norm(q,axis=1); suv=np.stack([np.arctan2(q[:,0],q[:,2])*.105/.075,-np.arcsin(q[:,1]/rr)*.105/.075],1); 
sF=np.array([[back[i] for i in f] for f in Ff]); # the seam of the turn at the back
bad=np.ptp(suv[use][sF][:,:,0],axis=1)>3; SX=top[use]; SU=suv[use].copy(); per=2*np.pi*.105/.075
ex=[];eu=[]
for fi in np.where(bad)[0]:
    for k in range(3):
        v=sF[fi,k]
        if SU[v,0]<0: ex.append(SX[v]); eu.append(SU[v]+[per,0]); sF[fi,k]=len(SX)+len(ex)-1
if ex: SX=np.vstack([SX,ex]); SU=np.vstack([SU,eu])
piece('nora_shell',SX,SU,sF,*rig(len(SX),'Head'))
SN=normals(SX,sF); A=np.linalg.norm(np.cross(SX[sF[:,1]]-SX[sF[:,0]],SX[sF[:,2]]-SX[sF[:,0]]),axis=1); edge=KN.query(SX[sF].mean(1))[0]; pr=A*np.where(edge<.02,2.6,1.)*np.where(SX[sF].mean(1)[:,2]>.02,1.35,.8); fc=SX[sF].mean(1); pr*=np.where((np.abs(fc[:,0])<.03)&(fc[:,1]<1.352)&(fc[:,2]>.06),3.5,1.); pr/=pr.sum(); CX=[];CU=[];CF=[];CN=[];CC=[]
for fi in rng.choice(len(sF),1900,p=pr):
    b=rng.dirichlet([1,1,1]); p=b@SX[sF[fi]]; n=b@SN[sF[fi]]; n/=np.linalg.norm(n)+1e-9; e=KN.query(p)[0]; small=sm(.004,.026,e); t=np.cross(n,rng.normal(0,1,3)); t/=np.linalg.norm(t); 
    out=rng.uniform(.25,.95)*(.25+.75*small); go=t*np.sqrt(1-out*out)+n*out; side=np.cross(go,n); side/=np.linalg.norm(side); W=rng.uniform(.020,.030)*(.42+.58*small); l=W*rng.uniform(1.0,1.3); k=rng.integers(8); i0=len(CX); tone=rng.uniform(.55,1.0); p=p-n*.004*small-go*l*.25
    for r in range(3):
        a=r/2; m=p+go*l*a-n*l*.18*a*a
        for s in (-.5,.5): CX.append(m+side*W*s); CU.append([(k%4+.5+s*.96)/4,(k//4+1-a*.97-.015)/2]); nn=n*1.0+go*.25*a+side*s*.5; CN.append(nn/np.linalg.norm(nn)); CC.append([tone*(.55+.45*a)]*3)
    for r in range(2): a=i0+r*2; CF+=[[a,a+1,a+3],[a,a+3,a+2]]
piece('nora_curls',CX,CU,CF,*rig(len(CX),'Head'),N=np.array(CN)); new_['nora_curls']['C']=np.array(CC).ravel().tolist()
def nrm(hh_,k): gx=np.roll(hh_,-1,1)-np.roll(hh_,1,1); gy=np.roll(hh_,-1,0)-np.roll(hh_,1,0); n=np.dstack([-gx*k,-gy*k,np.ones_like(hh_)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return ((n*.5+.5)*255).astype(np.uint8)[:,:,::-1]
def coils(img,z,n,root,L_,amp,wide_,wrap=False):
    h,w=z.shape
    for _ in range(n):
        p,ang=root(); l=L_*rng.uniform(.75,1.2); A_=amp*rng.uniform(.6,1.25); turns=l/(A_*rng.uniform(1.0,1.5)); ph=rng.uniform(0,6.28); s=np.linspace(0,1,int(turns*18)+8); bend=rng.normal(0,.5); aa=ang+bend*s; dx=np.cumsum(np.cos(aa))*l/len(s); dy=np.cumsum(np.sin(aa))*l/len(s); c=ph+s*turns*6.28; px=p[0]+dx+(-np.sin(aa)*np.sin(c)+np.cos(aa)*np.cos(c)*.55)*A_*(.35+.65*s); py=p[1]+dy+(np.cos(aa)*np.sin(c)+np.sin(aa)*np.cos(c)*.55)*A_*(.35+.65*s); tone=rng.uniform(.55,1.25)
        for i in range(len(s)-1):
            f=.5+.5*np.cos(c[i]); v=tone*(.20+.80*f*f); w_=max(1,int(round(wide_*(.7+.4*f))))
            for ox in ((-w,0,w) if wrap else (0,)):
                for oy in ((-h,0,h) if wrap else (0,)):
                    a=(int((px[i]+ox)*16),int((py[i]+oy)*16)); b=(int((px[i+1]+ox)*16),int((py[i+1]+oy)*16)); cv2.line(img,a,b,float(v),w_,cv2.LINE_AA,4); cv2.line(z,a,b,1.,w_,cv2.LINE_AA,4)
col=lambda v:np.array([.0100,.0068,.0052])+np.clip(v,0,1.4)[:,:,None]**1.5*np.array([.092,.054,.034])
at=np.zeros((512,1024),np.float32); al=np.zeros_like(at)
for k in range(8):
    i=np.zeros((256,256),np.float32); a=np.zeros_like(i); coils(i,a,11,lambda:(np.array([128+rng.normal(0,40),250]),-np.pi/2+rng.normal(0,.33)),170,33,6); a[:,:5]=0;a[:,-5:]=0;a[:5]=0; at[k//4*256:k//4*256+256,k%4*256:k%4*256+256]=i; al[k//4*256:k//4*256+256,k%4*256:k%4*256+256]=a
rgba=np.dstack([srgb(col(at))[:,:,::-1],np.clip(al,0,1)]); cv2.imwrite(O+'curls_n.png',nrm(cv2.GaussianBlur(at,(0,0),1.2),2.4)); cv2.imwrite(O+'curls.png',(np.clip(rgba,0,1)*255).astype(np.uint8))
t=np.zeros((1024,1024),np.float32); z=np.zeros_like(t); coils(t,z,520,lambda:(rng.uniform(0,1024,2),rng.uniform(0,6.28)),260,46,9,True); cv2.imwrite(O+'shell.png',(np.clip(srgb(col(t*.8)),0,1)*255).astype(np.uint8)[:,:,::-1])
cv2.imwrite(O+'shell_n.png',cv2.resize(nrm(cv2.GaussianBlur(t,(0,0),2),2.2),(512,512)))
# ---------- the nightshirt: the soft folds stay, the knitting goes
def linen(h,rep): 
    n=rng.normal(0,1,(h,h)); a=cv2.GaussianBlur(n,(0,0),sigmaX=6,sigmaY=.7)*2.2+cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),sigmaX=.7,sigmaY=6)*2.2; b=cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),50); return a*.030+b/b.std()*.030
for n,sz in (('maia_knit',1024),('maia_breeches',512)):
    k=lin(cv2.resize(cv2.imread(D+n+'_BaseColor.jpeg'),(sz,sz))[:,:,::-1]/255.).mean(2); s=cv2.GaussianBlur(k.astype(np.float32),(0,0),9*sz/1024); s=np.clip(s/np.median(s),.6,1.25)**.55; c=np.array([.50,.455,.375])*s[:,:,None]*(1+linen(sz,1))[:,:,None]; cv2.imwrite(O+n+'.png',(np.clip(srgb(c),0,1)*255).astype(np.uint8)[:,:,::-1])
    m=cv2.resize(cv2.imread(D+n+'_Normal.jpeg'),(sz,sz)).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),7*sz/1024); cv2.imwrite(O+n+'_n.png',m.astype(np.uint8))
c=np.array([.52,.475,.39])*(1+linen(256,1))[:,:,None]; cv2.imwrite(O+'collar.png',(np.clip(srgb(c),0,1)*255).astype(np.uint8)[:,:,::-1])
kn=g['maia_knit']; hx=g['maia_head']
VB,VT=1.0785,1.112; vw=lambda y:.0165*np.clip((y-VB)/(VT-VB),-1,1.5)
def cut(X,F,extra,f):
    '''leave out where f<0; new points on the line between two old ones'''
    X=list(X); E=[list(e) for e in extra]; memo={}; out=[]; val=[f(x) for x in X]
    def mid(a,b):
        k=(min(a,b),max(a,b))
        if k not in memo:
            t=val[a]/(val[a]-val[b]); memo[k]=len(X); X.append(X[a]*(1-t)+X[b]*t); [e.append(e[a]*(1-t)+e[b]*t) for e in E]; val.append(0.)
        return memo[k]
    for a in F:
        s_=[val[i]>=0 for i in a]; 
        if all(s_): out.append(list(a)); continue
        if not any(s_): continue
        p=[]
        for i in range(3):
            u,v=a[i],a[(i+1)%3]
            if val[u]>=0: p.append(u)
            if (val[u]>=0)!=(val[v]>=0): p.append(mid(u,v))
        out+=[[p[0],p[i],p[i+1]] for i in range(1,len(p)-1)]
    return np.array(X),np.array(out),[np.array(e) for e in E]
NJ=len(J)
def dense(j,w): D_=np.zeros((len(j),NJ)); [np.add.at(D_,(np.arange(len(j)),j[:,k]),w[:,k]) for k in range(4)]; return D_
def sparse(D_): D_=np.asarray(D_); j=np.argsort(-D_,axis=1)[:,:4]; w=np.take_along_axis(D_,j,1); return j,w/w.sum(1,keepdims=True)
C0=np.array(kn['C']).reshape(len(kn['X']),-1)[:,:3]**.45 if kn.get('C') else np.ones((len(kn['X']),3)); jj_=kn['j']; ww_=kn['w']; X_,F_,ex=kn['X'],kn['F'],[kn['uv'],C0,dense(jj_,ww_)]
for _ in range(2): # finer round the opening first
    c=X_[F_].mean(1); sel=(np.abs(c[:,0])<.05)&(c[:,2]>.03)&(c[:,1]>1.045); Fo=F_[sel]; ed={}; add=[]
    def m2(a,b):
        k=(min(a,b),max(a,b))
        if k not in ed: ed[k]=len(X_)+len(add); add.append((a,b))
        return ed[k]
    nf=[]
    for t in Fo: a,b_,c_=t; x,y,z=m2(a,b_),m2(b_,c_),m2(c_,a); nf+=[[a,x,z],[x,b_,y],[z,y,c_],[x,y,z]]
    ad=np.array(add); X_=np.vstack([X_,X_[ad].mean(1)]); ex=[np.vstack([ex[0],ex[0][ad].mean(1)]),np.vstack([ex[1],ex[1][ad].mean(1)]),np.vstack([ex[2],ex[2][ad].mean(1)])]; rest=[]
    for t in F_[~sel]: # neighbours share the new points, or slits open
        p=[]
        for i in range(3):
            a,b_=t[i],t[(i+1)%3]; p.append(a); k=(min(a,b_),max(a,b_))
            if k in ed: p.append(ed[k])
        if len(p)==3: rest.append(p)
        elif len(p)==4: q0=[i for i in range(4) if p[i]>=len(X_)-len(add)][0]; p=p[q0:]+p[:q0]; rest+=[[p[0],p[1],p[2]],[p[0],p[2],p[3]]]
        else: q0=[i for i in range(len(p)) if p[i]>=len(X_)-len(add)][0]; p=p[q0:]+p[:q0]; rest+=[[p[0],p[i],p[i+1]] for i in range(1,len(p)-1)]
    F_=np.vstack([rest,nf])
X_,F_,ex=cut(X_,F_,ex,lambda p:(abs(p[0])-vw(p[1])) if (p[2]>.02 and p[1]>VB-.01) else 1.)
KW=cKDTree(X_); WD=ex[2]
def cloth_w(P):
    d_,i_=KW.query(np.asarray(P),k=8); q_=np.exp(-(d_/.006)**2)+1e-6/(d_+1e-5); return sparse((WD[i_]*(q_/q_.sum(1,keepdims=True))[:,:,None]).sum(1))
piece('nora_shirt',X_,ex[0],F_,*sparse(WD)); new_['nora_shirt']['C']=ex[1].ravel().tolist(); kn['X0']=kn['X']
KT=cKDTree(kn['X']); nk=g['maia_knit_neck']['X']; an=np.arctan2(nk[:,0],nk[:,2]-.02); 
def ring(a):
    w=np.exp(-((np.angle(np.exp(1j*(an-a))))/.16)**2)*(nk[:,1]); near=np.abs(np.angle(np.exp(1j*(an-a))))<.22; q=nk[near]; hi=q[:,1].max(); r=np.hypot(q[:,0],q[:,2]-.02).mean(); return r,hi
th_=np.linspace(-np.pi,np.pi,97); RR=np.array([ring(a) for a in th_]); pad=np.vstack([RR[-13:-1],RR,RR[1:13]]); ker=np.exp(-np.linspace(-2,2,13)**2); ker/=ker.sum(); RR=np.stack([np.convolve(pad[:,k],ker,'same')[12:-12] for k in (0,1)],1); print('ring r,y front',RR[48].round(4),'side',RR[72].round(4),'back',RR[0].round(4))
A0=.36; th2=np.linspace(A0,2*np.pi-A0,57); rows=[(-.0030,-.020),(-.0020,-.006),(.0000,.0055),(.0035,.0075),(.0070,.0045),(.0125,-.004),(.0200,-.0150)]; V=[];U=[]
for i,a in enumerate(th2):
    r=np.interp(np.angle(np.exp(1j*a)),th_,RR[:,0]); y=np.interp(np.angle(np.exp(1j*a)),th_,RR[:,1]); f=np.exp(-(min(a-A0,2*np.pi-A0-a)/.28)**2); s=np.sign(np.sin(a))
    for k,(dr,dy) in enumerate(rows):
        o_=max(0,(k-3)/3); R_=r+dr+.004*f*o_; dy2=dy-.012*f*o_; p=np.array([np.sin(a)*R_,y+dy2-.010*f*(1-o_)*0,.02+np.cos(a)*R_]); p[0]-=s*0.006*f*o_
        V.append(p); U.append([i*.25,k*.12])
nr=len(rows); FF=[]; V=np.array(V); from scipy.interpolate import LinearNDInterpolator as LI, NearestNDInterpolator as NI
from scipy.ndimage import gaussian_filter1d as gf
kq=kn['X']; se=(kq[:,1]>1.02)&(np.abs(kq[:,0])<.16); hf=LI(kq[se][:,[0,2]],kq[se][:,1]); hn=NI(kq[se][:,[0,2]],kq[se][:,1]); r0=np.hypot(V[4::nr][:,0],V[4::nr][:,2]-.02); y0=V[4::nr][:,1].copy(); last=y0
for k,dl in ((5,.0075),(6,.0165)): # the leaf lies on the shirt as on a hill round the neck
    R_=r0+dl; x=np.sin(th2)*R_; z=.02+np.cos(th2)*R_; hh_=hf(x,z); hh_=np.where(np.isnan(hh_),hn(x,z),hh_); y=np.clip(hh_+.0045,y0-(.013 if k==5 else .030),last-.003); y=gf(y,1.6,mode='nearest'); V[k::nr]=np.stack([x,y,z],1); last=y
for k in range(nr): V[k::nr]=gf(V[k::nr],.8,axis=0,mode='nearest')
for i in range(len(th2)-1):
    for k in range(nr-1): a=i*nr+k; FF+=[[a,a+nr,a+nr+1],[a,a+nr+1,a+1]]
V=np.array(V); FF=np.array(FF); cen=V[FF].mean(1); nn=np.cross(V[FF[:,1]]-V[FF[:,0]],V[FF[:,2]]-V[FF[:,0]]); outw=np.zeros_like(nn); 
if (nn[5::12]@np.array([0,1,0])).mean()<0 and False: FF=FF[:,::-1]
piece('nora_collar',V,U,FF,*cloth_w(V)); 
kj=kn['joints']; print('same bones',kj==J)
gy=np.linspace(.815,.115,26); V=[];U=[];j=[];w=[]; legs=dict(l=[J.index('thigh_l'),J.index('calf_l')],r=[J.index('thigh_r'),J.index('calf_r')]); pe=J.index('pelvis'); sp=J.index('spine_01')
for a_,y in enumerate(gy):
    t_=(.815-y)/.70; rx=.128+.050*sm(0,.35,t_)+.030*t_; rz=.084-.012*sm(.4,.8,t_)
    for i in range(41):
        a=i/40*2*np.pi; fo_=1+.05*t_*np.sin(a*11+1)+.02*np.sin(a*5); x=np.sin(a)*rx*fo_; V.append([x,y,.016+.022*sm(.75,.38,y)+np.cos(a)*rz*fo_]); U.append([i/8,t_*4]); L_=sm(-.09,.09,x); hipw=sm(.62,.80,y); kn_=1-sm(.30,.45,y); cand=[(pe,hipw),(legs['l'][0],(1-hipw)*(1-kn_)*L_),(legs['l'][1],(1-hipw)*kn_*L_),(legs['r'][0],(1-hipw)*(1-kn_)*(1-L_)),(legs['r'][1],(1-hipw)*kn_*(1-L_))]; cand=sorted(cand,key=lambda c_:-c_[1])[:4]; tot=sum(c_[1] for c_ in cand); j.append([c_[0] for c_ in cand]); w.append([c_[1]/tot for c_ in cand])
FF=[[p_,p_+41,p_+42] for a_ in range(25) for p_ in range(a_*41,a_*41+40)]+[[p_,p_+42,p_+1] for a_ in range(25) for p_ in range(a_*41,a_*41+40)]; piece('nora_gown',V,U,FF,j,w)
# button strip and buttons down the front, on the shirt
fr=(kn['X'][:,2]>.05)&(np.abs(kn['X'][:,0])<.05); zf=LI(kn['X'][fr][:,:2],kn['X'][fr][:,2]); zn=NI(kn['X'][fr][:,:2],kn['X'][fr][:,2])
def zz(x,y): v=zf(x,y); return float(v if v==v else zn(x,y))
ytop=RR[48][1]-.030; V=[];U=[];FF=[]; ys=np.linspace(ytop,.80,30); xs=[-.0125,-.0118,-.0100,0,.0100,.0118,.0125]; hs=[-.002,.0014,.0019,.0019,.0019,.0014,-.002]
for i,y in enumerate(ys):
    for x,h_ in zip(xs,hs): V.append([x,y,zz(x,y)+h_+.0012]); U.append([x*10,y*10])
for i in range(29):
    for k in range(6): a=i*7+k; FF+=[[a,a+7,a+8],[a,a+8,a+1]]
V=np.array(V); piece('nora_strip',V,U,FF,*cloth_w(V))
def disc(c,n,r,h_):
    a=np.linspace(0,2*np.pi,17)[:-1]; t=np.cross(n,[1,0,0]); t/=np.linalg.norm(t); s=np.cross(t,n); P=[c+n*h_*.7]; 
    for q,hh_ in ((.45,.7),(.72,1.),(1,.75),(1,0)): P+=[c+(t*np.cos(x)+s*np.sin(x))*r*q+n*h_*hh_ for x in a]
    F_=[[0,1+(i+1)%16,1+i] for i in range(16)]
    for k in range(3):
        for i in range(16): A_,B=1+k*16+i,1+k*16+(i+1)%16; F_+=[[A_,B,B+16],[A_,B+16,A_+16]]
    F_=np.array(F_); P=np.array(P); m=np.cross(P[F_[0,1]]-P[F_[0,0]],P[F_[0,2]]-P[F_[0,0]])@n; return P,(F_ if m>0 else F_[:,::-1])
for nm_,L_ in (('nora_buttons',[.030,.150]),('nora_button_odd',[.090])):
    PP=[];FF=[];jj=[];ww=[]
    for dy in L_:
        y=ytop-dy+.012; c=np.array([0,y,zz(0,y)+.0030]); n=np.array([0,zz(0,y-.008)-zz(0,y+.008),.016]); n/=np.linalg.norm(n); P,f=disc(c,n,.0052 if nm_=='nora_buttons' else .0062,.0024); FF+=(f+sum(map(len,PP))).tolist(); PP.append(P); i=KT.query(c)[1]; jj.append(np.tile(kn['j'][i],(len(P),1))); ww.append(np.tile(kn['w'][i],(len(P),1)))
    PP=np.vstack(PP); piece(nm_,PP,PP[:,:2]*20,FF,np.vstack(jj),np.vstack(ww))
# a narrow hem along the cut
V=[];U=[];FF=[]; fr2=(X_[:,2]>.03)&(np.abs(X_[:,0])<.06)&(X_[:,1]>1.0); zf2=NI(X_[fr2][:,:2],X_[fr2][:,2]); zl=LI(X_[fr2][:,:2],X_[fr2][:,2])
def zs_(x,y): v=float(zl(x,y)); return v if v==v else float(zf2(x,y))
path=[(-vw(y),y) for y in np.linspace(VT+.006,VB,12)]+[(vw(y),y) for y in np.linspace(VB,VT+.006,12)][1:]; path=np.array(path)
for i,(x,y) in enumerate(path):
    d_=path[min(i+1,len(path)-1)]-path[max(i-1,0)]; d_/=np.linalg.norm(d_); n_=np.array([-d_[1],d_[0]])*(1 if True else -1); n_=-n_ if n_@np.array([x,y-1.10])<0 else n_
    for k,(o_,h_) in enumerate([(-.0004,-.0022),(-.0009,.0006),(.0004,.0016),(.0036,.0015),(.0044,.0002)]): q_=np.array([x,y])+n_*o_; V.append([q_[0],q_[1],zs_(*(np.array([x,y])+n_*max(o_,.0006)))+h_]); U.append([i*.12,k*.1])
for i in range(len(path)-1):
    for k in range(4): a=i*5+k; FF+=[[a,a+5,a+6],[a,a+6,a+1]]
V=np.array(V); piece('nora_hem',V,U,FF,*cloth_w(V))
nek=(hx['uv'][:,1]>.72)&(np.abs(hx['Y'][:,0])<.04)&(hx['Y'][:,2]>.03)&(hx['Y'][:,1]<1.15); q=hx['Y'][nek]; nz_=LI(q[:,:2],q[:,2]); nn_=NI(q[:,:2],q[:,2]); skin_=lambda x,y:(lambda v:v if v==v else float(nn_(x,y)))(float(nz_(x,y)))
# clean linen, folded, under the shirt; only its edge is seen
V=[];U=[];FF=[]; ys=np.linspace(1.068,1.0885,8)
for a_,y in enumerate(ys):
    for b_ in range(17): x=(b_/16-.5)*.052; e_=min(1,(1-abs(b_/8-1))*8); V.append([x,y+.0008*np.sin(b_*1.3)+.0012*(x/.026)**2*2,skin_(x,max(y,1.074))+.0011+.0005*np.sin(b_*.9+a_)*e_]); U.append([b_*.12,a_*.12])
for k in range(17): p=V[-17].copy(); V.append([p[0],p[1]+.0002,p[2]-.0018]); U.append([k*.12,1.])
for a_ in range(8):
    for b_ in range(16): a=a_*17+b_; FF+=[[a,a+1,a+18],[a,a+18,a+17]]
V=np.array(V); ii=np.where(nek)[0][cKDTree(q).query(V)[1]]; piece('nora_linen',V,U,FF,hx['j'][ii],hx['w'][ii])
# dark iron, torn off something bigger: broken edges, one long face, a hooked tip, rust in the hollows
ysp=1.0945; r2=np.random.default_rng(4); c=np.array([.0008,ysp,skin_(.0008,ysp)]); prof=[(-.0098,.0009,.0005),(-.0072,.0024,.0016),(-.0040,.0035,.0023),(-.0008,.0031,.0029),(.0024,.0040,.0026),(.0048,.0027,.0024),(.0071,.0021,.0013),(.0086,.0006,.0007)]; ang=np.array([.1,.9,1.5,2.4,3.2,4.0,4.8,5.6]); V=[]
for i,(yy_,rx,rz) in enumerate(prof):
    for a in ang: k=r2.uniform(.82,1.15); V.append([np.cos(a)*rx*k+.0005*np.sin(i*1.9),yy_+r2.uniform(-.0009,.0009),np.sin(a)*rz*k+.0009])
V=np.array(V); t_=.22; V[:,:2]=V[:,:2]@np.array([[np.cos(t_),np.sin(t_)],[-np.sin(t_),np.cos(t_)]]); V=V+c; f=[]
for i in range(7):
    for k in range(8): a,b_=i*8+k,i*8+(k+1)%8; f+=[[a,a+8,b_+8],[a,b_+8,b_]]
f+=[[0,k,k+1] for k in range(1,7)]+[[56,57+k,56+k] for k in range(1,7)]; f=np.array(f); cen_=V[f].mean(1)-V.mean(0); nm2=np.cross(V[f[:,1]]-V[f[:,0]],V[f[:,2]]-V[f[:,0]]); f=np.where(((nm2*cen_*[1,0,1]).sum(1)<0)[:,None],f[:,::-1],f)
P2=V[f].reshape(-1,3); F2=np.arange(len(P2)).reshape(-1,3); fc=np.repeat(r2.random(len(f)),3); cc=np.where((fc<.24)[:,None],[.115,.052,.030],np.array([.062,.060,.062])*(.55+fc[:,None])); ii=np.where(nek)[0][cKDTree(q).query(c)[1]]
piece('nora_splinter',P2,P2[:,:2]*20,F2,np.tile(hx['j'][ii],(len(P2),1)),np.tile(hx['w'][ii],(len(P2),1))); new_['nora_splinter']['C']=cc.ravel().tolist(); print('splinter first point',P2[0])
json.dump(dict(old=S,new=new_,ib=[(np.array(m).reshape(4,4).T@np.linalg.inv(g['maia_head']['M'])).T.ravel().tolist() for m in g['maia_head']['ibs']]),open(D+'new.json','w'))
exec(open('/home/user/help/nora/tools/people/nora/coat.inc.py').read())

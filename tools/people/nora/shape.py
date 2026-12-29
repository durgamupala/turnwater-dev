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
det=L/np.maximum(wide,.02); want=np.array([.190,.083,.046]); flat=np.clip(wide/base,.6,1.4)**.35; new=want*flat*det**np.array([.92,.98,1.0])
wall=(L[:,:,0]>L[:,:,1]*4.2)&(yy>.7); wall=cv2.GaussianBlur(wall.astype(np.float32),(0,0),2)[:,:,None]; low=(yy>.70)[:,:,None]
n2=want*np.clip((L/np.array([.42,.19,.10])),.75,1.25)**.6; new=np.where(low,n2,new); new=new*(1-wall)+L*.8*wall
# the lips: darker brown rose, a little dry
lip=np.exp(-(((xx-.5)/.085)**4+((yy-.615)/.042)**4))[:,:,None]; ro=np.clip((L[:,:,0]/(L[:,:,1]+1e-4)-2.0)/1.0,0,1); ro=cv2.GaussianBlur(ro.astype(np.float32),(0,0),4)[:,:,None]*lip; new=new*(1-ro)+ro*new*np.array([.98,.72,.86])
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
sc=cv2.GaussianBlur((hair|(yy<.17)&(yy<.72)).astype(np.float32),(0,0),14)[:,:,None]; sc=np.clip(sc*1.5,0,1); new=new*(1-sc)+sc*np.array([.014,.009,.006])*(1+.5*cv2.GaussianBlur(rng.normal(0,1,(H,H)),(0,0),2)[:,:,None])
cv2.imwrite(O+'head.png',(np.clip(srgb(new),0,1)*255).astype(np.uint8)[:,:,::-1])
rm=cv2.imread(D+'maia_head_MetallicRoughness.jpeg'); cv2.imwrite(O+'head_mr.png',rm)
nm=cv2.imread(D+'maia_head_Normal.jpeg').astype(np.float32); hh=nm.shape[0]; bm=np.zeros((hh,hh),np.float32)
Y2,X2=np.mgrid[0:hh,0:hh]/hh
for x0 in (.355,.645): bm=np.maximum(bm,np.exp(-(((X2-x0)/.105)**6+((Y2-.317)/.067)**10)))
bm=np.clip(cv2.GaussianBlur(np.maximum(bm,cv2.resize(sc[:,:,0].astype(np.float32),(hh,hh))),(0,0),4),0,1)[:,:,None]; nm=nm*(1-bm)+bm*cv2.GaussianBlur(nm,(0,0),14); cv2.imwrite(O+'head_n.png',nm.astype(np.uint8))
# hands: only the hands of that sheet are kept, all the rest becomes one even tone
hd=lin(cv2.imread(D+'maia_hands_BaseColor.jpeg')[:,:,::-1]/255.); h=hd.shape[0]; yy,xx=np.mgrid[0:h,0:h]/h; used=np.zeros((h,h),np.uint8); q=g['maia_hands']; 
for f in q['F']: cv2.fillConvexPoly(used,(q['uv'][f]*h).round().astype(np.int32),255)
used=cv2.dilate(used,np.ones((9,9),np.uint8))>0; av=np.median(hd[used],axis=0); print('hands',av,used.mean()); hw=np.array([.178,.078,.043])*np.clip(hd/av,.45,2.3)**np.array([.8,.9,.95]); hw=np.where(used[:,:,None],hw,np.array([.178,.078,.043])); cv2.imwrite(O+'hands.png',cv2.resize((np.clip(srgb(hw),0,1)*255).astype(np.uint8)[:,:,::-1],(1024,1024),interpolation=cv2.INTER_AREA))
# grey eyes
ey=cv2.resize(cv2.imread(D+'maia_eyes_BaseColor.jpeg')[:,:,::-1],(512,512))/255.; y,x=np.mgrid[0:512,0:512]; r=np.hypot(x-255.5,y-255.5)/512; a=np.arctan2(y-255.5,x-255.5); R=.147; fib=sum(np.sin(a*k+rng.uniform(0,6))*rng.uniform(.4,1) for k in (17,23,31,41,53,67))/4
iris=np.stack([.335+.05*fib,.350+.05*fib,.345+.05*fib],2)*(1-.62*sm(.105,.147,r))[:,:,None]*(1+.22*np.exp(-((r-.062)/.014)**2))[:,:,None]; iris+=np.exp(-((r-.058)/.012)**2)[:,:,None]*np.array([.06,.03,-.03]); pup=(1-sm(.046,.053,r))[:,:,None]; iris=iris*(1-pup)+.018*pup; up=(1-.35*(1-sm(.36,.5,y/512)))[:,:,None]; mi=(1-sm(R-.006,R+.006,r))[:,:,None]; ey=ey*.80*(1-mi)+iris*up*mi; cv2.imwrite(O+'eyes.png',(np.clip(ey,0,1)*255).astype(np.uint8)[:,:,::-1])
# ---------- new pieces, all in metres, bones by name
J=g['maia_head']['joints']; new_={}
def piece(name,X,uv,F,j,w,N=None): new_[name]=dict(P=np.asarray(X).ravel().tolist(),N=(normals(np.asarray(X),np.asarray(F)) if N is None else N).ravel().tolist(),uv=np.asarray(uv).ravel().tolist(),F=np.asarray(F).ravel().tolist(),j=np.asarray(j).ravel().tolist(),w=np.asarray(w).ravel().tolist()); print(name,len(F),'faces')
rig=lambda n,b:(np.tile([J.index(b),0,0,0],(n,1)),np.tile([1.,0,0,0],(n,1)))
# curls: a thick shell from the painted hair, then tufts all over it
o=g['maia_head']; X=o['Y']; F=o['F']; u=o['uv']; N=normals(X,F); hb=cv2.GaussianBlur(np.clip(hair|(np.mgrid[0:H,0:H][0]/H<.105),0,1).astype(np.float32),(0,0),6); px=np.clip((u*H).astype(int),0,H-1); fo=(np.abs(X[F].mean(1)[:,0])<.075)&(X[F].mean(1)[:,1]>1.27)&(X[F].mean(1)[:,2]>.02)&(u[F].max(1)[:,1]<.7)
for _ in range(1): # finer over the forehead, so that the hairline can bend
    Fo=F[fo]; n0=len(X); ab=np.stack([Fo[:,[0,1]],Fo[:,[1,2]],Fo[:,[2,0]]],1).reshape(-1,2); X=np.vstack([X,X[ab].mean(1)]); m_=N[ab].mean(1); N=np.vstack([N,m_/np.linalg.norm(m_,axis=1,keepdims=True)]); u=np.vstack([u,u[ab].mean(1)]); m_=(n0+np.arange(len(ab))).reshape(-1,3); Fn=np.vstack([np.stack([Fo[:,0],m_[:,0],m_[:,2]],1),np.stack([m_[:,0],Fo[:,1],m_[:,1]],1),np.stack([m_[:,2],m_[:,1],Fo[:,2]],1),m_]); F=np.vstack([F[~fo],Fn]); fo=np.arange(len(F))>=len(F)-len(Fn)
px=np.clip((u*H).astype(int),0,H-1); hv=(hb[px[:,1],px[:,0]]>.45)&(u[:,1]<.69)
hv|=(X[:,1]>1.334)|((X[:,1]>1.324-.10*np.abs(X[:,0]))&(np.abs(X[:,0])<.055)&(X[:,2]>.03)); hv&=~((np.abs(X[:,0])>.083)&(X[:,1]<1.255)&(X[:,2]>.018)&(X[:,2]<.07)); _,wd=np.unique(np.round(X,5),axis=0,return_inverse=True); wd=wd.ravel(); any_=np.zeros(wd.max()+1); np.maximum.at(any_,wd,(~hv).astype(float)); 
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
SN=normals(SX,sF); A=np.linalg.norm(np.cross(SX[sF[:,1]]-SX[sF[:,0]],SX[sF[:,2]]-SX[sF[:,0]]),axis=1); edge=KN.query(SX[sF].mean(1))[0]; pr=A*np.where(edge<.02,2.6,1.)*np.where(SX[sF].mean(1)[:,2]>.02,1.35,.8); fc=SX[sF].mean(1); pr*=np.where((np.abs(fc[:,0])<.03)&(fc[:,1]<1.352)&(fc[:,2]>.06),3.5,1.); pr/=pr.sum(); CX=[];CU=[];CF=[];CN=[]
for fi in rng.choice(len(sF),1850,p=pr):
    b=rng.dirichlet([1,1,1]); p=b@SX[sF[fi]]; n=b@SN[sF[fi]]; n/=np.linalg.norm(n)+1e-9; e=KN.query(p)[0]; small=sm(.004,.026,e); t=np.cross(n,rng.normal(0,1,3)); t/=np.linalg.norm(t); 
    out=rng.uniform(.25,.95)*(.25+.75*small); go=t*np.sqrt(1-out*out)+n*out; side=np.cross(go,n); side/=np.linalg.norm(side); W=rng.uniform(.020,.030)*(.42+.58*small); l=W*rng.uniform(1.0,1.3); k=rng.integers(8); i0=len(CX); p=p-n*.004*small-go*l*.25
    for r in range(3):
        a=r/2; m=p+go*l*a-n*l*.18*a*a
        for s in (-.5,.5): CX.append(m+side*W*s); CU.append([(k%4+.5+s*.96)/4,(k//4+1-a*.97-.015)/2]); nn=n*1.0+go*.25*a+side*s*.5; CN.append(nn/np.linalg.norm(nn))
    for r in range(2): a=i0+r*2; CF+=[[a,a+1,a+3],[a,a+3,a+2]]
piece('nora_hair',CX,CU,CF,*rig(len(CX),'Head'),N=np.array(CN))
def coils(img,z,n,root,L_,amp,wide_,wrap=False):
    h,w=z.shape
    for _ in range(n):
        p,ang=root(); l=L_*rng.uniform(.75,1.2); A_=amp*rng.uniform(.6,1.25); turns=l/(A_*rng.uniform(1.0,1.5)); ph=rng.uniform(0,6.28); s=np.linspace(0,1,int(turns*18)+8); bend=rng.normal(0,.5); aa=ang+bend*s; dx=np.cumsum(np.cos(aa))*l/len(s); dy=np.cumsum(np.sin(aa))*l/len(s); c=ph+s*turns*6.28; px=p[0]+dx+(-np.sin(aa)*np.sin(c)+np.cos(aa)*np.cos(c)*.55)*A_*(.35+.65*s); py=p[1]+dy+(np.cos(aa)*np.sin(c)+np.sin(aa)*np.cos(c)*.55)*A_*(.35+.65*s); tone=rng.uniform(.55,1.25)
        for i in range(len(s)-1):
            f=.5+.5*np.cos(c[i]); v=tone*(.20+.80*f*f); w_=max(1,int(round(wide_*(.7+.4*f))))
            for ox in ((-w,0,w) if wrap else (0,)):
                for oy in ((-h,0,h) if wrap else (0,)):
                    a=(int((px[i]+ox)*16),int((py[i]+oy)*16)); b=(int((px[i+1]+ox)*16),int((py[i+1]+oy)*16)); cv2.line(img,a,b,float(v),w_,cv2.LINE_AA,4); cv2.line(z,a,b,1.,w_,cv2.LINE_AA,4)
col=lambda v:np.array([.0085,.0055,.0042])+np.clip(v,0,1.4)[:,:,None]**1.6*np.array([.048,.027,.016])
at=np.zeros((512,1024),np.float32); al=np.zeros_like(at)
for k in range(8):
    i=np.zeros((256,256),np.float32); a=np.zeros_like(i); coils(i,a,11,lambda:(np.array([128+rng.normal(0,40),250]),-np.pi/2+rng.normal(0,.33)),170,33,6); a[:,:5]=0;a[:,-5:]=0;a[:5]=0; at[k//4*256:k//4*256+256,k%4*256:k%4*256+256]=i; al[k//4*256:k//4*256+256,k%4*256:k%4*256+256]=a
rgba=np.dstack([srgb(col(at))[:,:,::-1],np.clip(al,0,1)]); cv2.imwrite(O+'curls.png',(np.clip(rgba,0,1)*255).astype(np.uint8))
t=np.zeros((1024,1024),np.float32); z=np.zeros_like(t); coils(t,z,520,lambda:(rng.uniform(0,1024,2),rng.uniform(0,6.28)),260,46,9,True); cv2.imwrite(O+'shell.png',(np.clip(srgb(col(t*.8)),0,1)*255).astype(np.uint8)[:,:,::-1])
def nrm(hh_,k): gx=np.roll(hh_,-1,1)-np.roll(hh_,1,1); gy=np.roll(hh_,-1,0)-np.roll(hh_,1,0); n=np.dstack([-gx*k,-gy*k,np.ones_like(hh_)]); n/=np.linalg.norm(n,axis=2,keepdims=True); return ((n*.5+.5)*255).astype(np.uint8)[:,:,::-1]
cv2.imwrite(O+'shell_n.png',cv2.resize(nrm(cv2.GaussianBlur(t,(0,0),2),2.2),(512,512)))
# ---------- the nightshirt: the soft folds stay, the knitting goes
def linen(h,rep): 
    n=rng.normal(0,1,(h,h)); a=cv2.GaussianBlur(n,(0,0),sigmaX=6,sigmaY=.7)*2.2+cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),sigmaX=.7,sigmaY=6)*2.2; b=cv2.GaussianBlur(rng.normal(0,1,(h,h)),(0,0),50); return a*.030+b/b.std()*.030
for n,sz in (('maia_knit',1024),('maia_breeches',512)):
    k=lin(cv2.resize(cv2.imread(D+n+'_BaseColor.jpeg'),(sz,sz))[:,:,::-1]/255.).mean(2); s=cv2.GaussianBlur(k.astype(np.float32),(0,0),9*sz/1024); s=np.clip(s/np.median(s),.6,1.25)**.55; c=np.array([.50,.455,.375])*s[:,:,None]*(1+linen(sz,1))[:,:,None]; cv2.imwrite(O+n+'.png',(np.clip(srgb(c),0,1)*255).astype(np.uint8)[:,:,::-1])
    m=cv2.resize(cv2.imread(D+n+'_Normal.jpeg'),(sz,sz)).astype(np.float32); m=cv2.GaussianBlur(m,(0,0),7*sz/1024); cv2.imwrite(O+n+'_n.png',m.astype(np.uint8))
c=np.array([.52,.475,.39])*(1+linen(256,1))[:,:,None]; cv2.imwrite(O+'collar.png',(np.clip(srgb(c),0,1)*255).astype(np.uint8)[:,:,::-1])
kn=g['maia_knit']; hx=g['maia_head']; nq=(hx['uv'][:,1]>.72)&(np.abs(hx['Y'][:,0])<.045)&(hx['Y'][:,2]>.02)&(hx['Y'][:,1]<1.15); KS=cKDTree(hx['Y'][nq][:,:2]); kx=kn['X'].copy(); n_=0
for i in np.where((kx[:,2]>.03)&(np.abs(kx[:,0])<.03)&(kx[:,1]>1.05))[0]:
    x,y,z=kx[i]; v=np.clip((y-1.074)/.030,0,1.4)*.017; k=float(np.clip((v-abs(x))/.004+.5,0,1))*(y>1.074)
    if k>0: kx[i,2]=z*(1-k)+k*(hx['Y'][nq][KS.query([x,y])[1]][2]-.006); n_+=1
print('shirt opened',n_); Tk=kn['T']; put('maia_knit',kn,kx); KT=cKDTree(kn['X']); nk=g['maia_knit_neck']['X']; an=np.arctan2(nk[:,0],nk[:,2]-.02); 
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
ii=KT.query(V)[1]; piece('nora_collar',V,U,FF,kn['j'][ii],kn['w'][ii]); 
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
V=np.array(V); ii=KT.query(V)[1]; piece('nora_strip',V,U,FF,kn['j'][ii],kn['w'][ii])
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
# the splinter at the open collar, on a clean strip of linen: dark iron
hx=g['maia_head']; nek=(hx['uv'][:,1]>.72)&(np.abs(hx['Y'][:,0])<.03)&(hx['Y'][:,2]>.03); q=hx['Y'][nek]; ysp=1.0935; zs=q[np.argmin(np.abs(q[:,1]-ysp)+np.abs(q[:,0]))][2]; print('splinter at',ysp,zs)
c=np.array([.001,ysp,zs]); P=np.array([[0,.0075,.001],[.0033,.001,.0005],[.0008,-.0085,.0005],[-.0030,-.001,.0005],[.0006,.0008,.0042],[0,0,-.003]])+c; f=[[0,3,4],[3,2,4],[2,1,4],[1,0,4],[0,5,3],[3,5,2],[2,5,1],[1,5,0]]
P2=np.vstack([P[i] for i in f]); F2=np.arange(24).reshape(8,3); ii=np.where(nek)[0][cKDTree(q).query(c)[1]]; piece('nora_splinter',P2,P2[:,:2]*20,F2,np.tile(hx['j'][ii],(24,1)),np.tile(hx['w'][ii],(24,1)))
json.dump(dict(old=S,new=new_,jw=[np.array(m).tolist() for m in g['maia_head']['jw']]),open(D+'new.json','w'))

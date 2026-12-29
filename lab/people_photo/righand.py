# righand.py : photo-sculpted hand -> both hands on the hero's finger bones. Joints come from the photo's marks; the palm (never seen by the sculptor) is evened and gets the palm photo.
import bpy,io,sys,numpy as np,lm; from PIL import Image; from glb import read; from mathutils.bvhtree import BVHTree; from scipy.ndimage import binary_opening,map_coordinates as mc,gaussian_filter as G; from scipy.interpolate import RBFInterpolator as R; from scipy.sparse import coo_matrix
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nrm=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True)
V,N,uv,F,g=read('../agole/engines/out/hand2_px.glb'); ph=np.asarray(Image.open('pics/hand2.png').convert('RGB'),'f4'); L=np.array([[475,690],[368,610],[302,515],[270,428],[240,370],[385,420],[387,278],[391,208],[393,172],[458,410],[452,268],[452,198],[451,158],[522,425],[516,298],[505,232],[497,195],[575,455],[566,355],[558,298],[553,268]],float)*1024/900  # by eye: the finder puts the thumb on the index finger here
L2=lm.hand('pics/palm.png'); ph2=np.asarray(Image.open('pics/palm.png').convert('RGB'),'f4')
def mask(p): bg=np.median(p[:60],axis=(0,1)); m=(p[...,0]-p[...,2]-(bg[0]-bg[2]))>22; return binary_opening(m,iterations=3)
m=mask(ph); ys,xs=np.where(m); top=ys.min(); x0,x1=np.percentile(xs,.02),np.percentile(xs,99.98); k=(x1-x0)/np.ptp(V[:,0]); print('px per unit',k.round(1),'by height',((ys.max()-top)/np.ptp(V[:,1])).round(1))
toM=lambda q:np.c_[(q[:,0]-(x0+x1)/2)/k+(V[:,0].min()+V[:,0].max())/2,V[:,1].max()-(q[:,1]-top)/k]
B=BVHTree.FromPolygons(V.tolist(),F.tolist()); P=np.zeros((21,3)); P[:,:2]=toM(L)
for i in range(21):
    h=[]
    for dx in(0,.012,-.012):
        a=B.ray_cast((P[i,0]+dx,P[i,1],9.),(0,0,-1))[0]; b=B.ray_cast((P[i,0]+dx,P[i,1],-9.),(0,0,1))[0]
        if a is not None: h.append((a.z+b.z)/2)
    if not h: j=np.argsort(np.linalg.norm(V[:,:2]-P[i,:2],axis=1))[:40]; P[i]=V[j].mean(0); print('edge mark moved',i)
    else: P[i,2]=np.mean(h)
print('joints',P[[0,5,9,17,12]].round(3).tolist())
# palm: welded, evened
_,kk,u=np.unique((V*20000).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); X=V[kk].copy(); n=len(X); E=np.vstack([u[F[:,[0,1]]],u[F[:,[1,2]]],u[F[:,[2,0]]]]); A=coo_matrix((np.ones(len(E)*2),(np.r_[E[:,0],E[:,1]],np.r_[E[:,1],E[:,0]])),(n,n)).tocsr(); A.data[:]=1; dg=np.asarray(A.sum(1)).ravel()
NX=np.zeros((n,3)); np.add.at(NX,u,N); NX=nrm(NX+1e-9); kn=P[[5,9,13,17]]; yk=np.interp(X[:,0],np.sort(kn[:,0]),kn[np.argsort(kn[:,0]),1]); mid=np.interp(X[:,1],P[[0,9],1],P[[0,9],2]); pal=ss(mid-X[:,2],-.01,.02)*ss(yk+.035-X[:,1],0,.05)*(1-ss(np.linalg.norm(X-P[3],axis=1),.17,.05)*0)
sd=lambda a,b:np.linalg.norm(X-a-np.clip(((X-a)@(b-a))/((b-a)@(b-a)),0,1)[:,None]*(b-a),axis=1); thumb=1-ss(np.minimum(sd(P[2]*.8+P[3]*.2,P[3]),sd(P[3],P[4])),.055,.085); w=(pal*(1-thumb))[:,None]
for _ in range(400): X=X+w*.6*((A@X)/dg[:,None]-X)
# natural fullness back into the palm: heel of the thumb and of the little finger
for c,r,h in((P[1]*.6+P[2]*.4,.075,.022),(P[0]*.45+P[17]*.55,.07,.014)): X[:,2]-=w[:,0]*h*np.exp(-((X[:,:2]-c[:2])**2).sum(1)/r**2)
V=X[u]; f=np.cross(X[u[F[:,1]]]-X[u[F[:,0]]],X[u[F[:,2]]]-X[u[F[:,0]]]); q=np.zeros((n,3)); [np.add.at(q,u[F[:,j]],f) for j in range(3)]; N=np.where(w[u]>.03,nrm(q+1e-12)[u],N)
np.savez('hand_parts.npz',V=V,N=N,uv=uv,F=F,P=P,L=L,L2=L2,x=np.array([x0,x1,top,k,V[:,0].min(),V[:,0].max(),V[:,1].max()]),pal=(w[:,0])[u],**{a:np.frombuffer(b,'u1') for a,b in g.items()})
sk=np.load('skel.npz'); nm=list(sk['names']); par=sk['parent']; ix={a:i for i,a in enumerate(nm)}; Bd=np.load('coat.npz')['Bind'].copy(); from importlib import import_module
def turn(a,b): a,b=nrm(a),nrm(b); c=np.cross(a,b); K=np.array([[0,-c[2],c[1]],[c[2],0,-c[0]],[-c[1],c[0],0]]); return np.eye(3)+K+K@K/(1+a@b)
fin=[('thumb',[1,2,3,4]),('index',[5,6,7,8]),('middle',[9,10,11,12]),('ring',[13,14,15,16]),('pinky',[17,18,19,20])]; out=[]
for s in 'rl':
    J=lambda a:Bd[ix[a+'_'+s]][:3,3].copy(); H=J('hand'); d=nrm(J('middle_01')-H); t=J('index_01')-J('pinky_01'); t=nrm(t-d*(t@d)); b=np.cross(t,d) if s=='r' else np.cross(d,t)   # along, thumb side, back of the hand
    M=P*([1,1,1] if s=='r' else [-1,1,1]); VV=V*([1,1,1] if s=='r' else [-1,1,1]); NN=N*([1,1,1] if s=='r' else [-1,1,1]); d0=nrm(M[9]-M[0]); t0=M[5]-M[17]; t0=nrm(t0-d0*(t0@d0)); b0=np.cross(t0,d0) if s=='r' else np.cross(d0,t0); print(s,'back faces',b0.round(2))
    sc=.184/(np.linalg.norm(M[9]-M[0])+np.linalg.norm(M[10]-M[9])+np.linalg.norm(M[12]-M[10])); Q=np.stack([d,t,b],1)@np.stack([d0,t0,b0]); f=lambda x:(x-M[0])*sc@Q.T+H; VW=f(VV); MW=f(M); NW=NN@Q.T; print('scale',sc.round(3),'middle tip bone',np.linalg.norm(J('middle_04_leaf')-H).round(3))
    seg=[]
    for a,q in fin:
        nb=[a+'_01',a+'_02',a+'_03',a+'_04_leaf']; old=[J(z) for z in nb]
        for e in range(4):
            i=ix[nb[e]+'_'+s]; D=turn(old[min(e,2)+1]-old[min(e,2)],MW[q[min(e,2)+1]]-MW[q[min(e,2)]]); Bd[i][:3,:3]=D@Bd[i][:3,:3]; Bd[i][:3,3]=MW[q[e]]
            if e<3: seg.append((a,e,i,MW[q[e]],MW[q[e+1]]))
    W=np.zeros((len(VW),len(nm))); y=(VW-H)@d; D=np.full((len(VW),5),9.)
    for a,e,i,p,r in seg:
        l=np.linalg.norm(r-p); tt=np.clip(((VW-p)@(r-p))/l**2,0,1.); D[:,[z[0] for z in fin].index(a)]=np.minimum(D[:,[z[0] for z in fin].index(a)],np.linalg.norm(VW-p-tt[:,None]*(r-p),axis=1))
    who=D.argmin(1)
    for j,(a,q) in enumerate(fin):
        m=who==j; p=[MW[z] for z in q]; ax=[nrm(p[1]-p[0]),nrm(p[2]-p[1]),nrm(p[3]-p[2])]; c0=ss((VW-p[0])@ax[0],-.012 if j else -.02,.012); c1=ss((VW-p[1])@nrm(ax[0]+ax[1]),-.006,.006); c2=ss((VW-p[2])@nrm(ax[1]+ax[2]),-.005,.005)
        for n_,v in(('_01_',c0*(1-c1)),('_02_',c0*c1*(1-c2)),('_03_',c0*c1*c2)): W[m,ix[a+n_+s]]=v[m]
        W[m,ix['hand_'+s]]=(1-c0)[m]
    fa=(1-ss(y,-.03,.012))[:,None]; W*=1-fa; W[:,ix['lowerarm_'+s]]+=fa[:,0]
    Wu=np.zeros((n,len(nm))); np.add.at(Wu,u,W); Wu/=np.bincount(u)[:,None]
    for _ in range(6): Wu=.5*Wu+.5*(A@Wu)/dg[:,None]
    W=Wu[u]; ce=H+y[:,None]*d; VW=np.where((y<0.02)[:,None],ce+(VW-ce)*(1-.24*ss(-y,-.02,.03))[:,None],VW); keep=(y>-.06); FF=F[keep[F].all(1)]; FF=FF if s=='r' else FF[:,::-1]; uu,ii=np.unique(FF,return_inverse=True); i4=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,i4,1); w4/=w4.sum(1,keepdims=True); out.append((s,VW[uu],NW[uu],uv[uu],ii.reshape(-1,3),i4[uu],w4[uu],uu))
# photographs on the skin: back photo where it faces out, palm photo on the other side
col=Image.open(io.BytesIO(g['col'])).convert('RGB').resize((2048,2048),Image.LANCZOS); C=np.asarray(col,'f4').copy(); toP=lambda q:np.c_[(q[:,0]-(V[:,0].min()+V[:,0].max())/2)*k+(x0+x1)/2,(V[:,1].max()-q[:,1])*k+top]
w2=R(P[:,:2],L2,kernel='thin_plate_spline',smoothing=1e-4); S=2048; UV=uv*S-.5; pos=np.zeros((S,S,6),'f4'); hit=np.zeros((S,S),bool)
for a in F:
    p=UV[a]; lo=np.maximum(np.floor(p.min(0)).astype(int)-1,0); hi=np.minimum(np.ceil(p.max(0)).astype(int)+2,S); De=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
    if abs(De)<1e-9 or (hi<=lo).any(): continue
    gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/De; c=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/De; m_=(b>-.2)&(c>-.2)&(b+c<1.2); o=np.stack([1-b-c,b,c],-1)[m_]; pos[gy[m_],gx[m_]]=o@np.c_[V[a],N[a]]; hit[gy[m_],gx[m_]]=True
p=pos[hit]; nz=p[:,5]/(np.linalg.norm(p[:,3:],axis=1)+1e-9); a1=toP(p[:,:2]); a2=w2(p[:,:2].astype(float)); sm=lambda I,q:np.stack([mc(I[...,c],[q[:,1],q[:,0]],order=1,mode='nearest') for c in range(3)],1); e1=G(mask(ph).astype('f4'),4); e2=G(mask(ph2).astype('f4'),4)
wb=ss(nz,.25,.6)*ss(mc(e1,[a1[:,1],a1[:,0]],order=1),.85,.99); wp=ss(-nz,.2,.55)*ss(mc(e2,[a2[:,1],a2[:,0]],order=1),.85,.99); s1,s2=sm(ph,a1),sm(ph2,a2); base=C[hit]; tone=np.median(s1[wb>.9],0)/np.median(base[wb>.9],0); print('skin tone x',tone.round(2)); side=np.median(s1[wb>.9],0)*.93
b_=base*tone; far=ss(-nz,.0,.3)[:,None]; b_=b_*(1-far*.85)+side*far*.85; s1*=[.80,.75,.72]; s2*=[.80,.75,.72]; b_=b_*[.80,.75,.72]; C[hit]=(b_*(1-wb[:,None])+s1*wb[:,None])*(1-wp[:,None])+s2*wp[:,None]; o=io.BytesIO(); Image.fromarray(C.clip(0,255).astype('u1')).save(o,'PNG',compress_level=1)
V2=np.concatenate([q[1] for q in out]); off=len(out[0][1]); wpal=w[u][:,0]
np.savez('hands.npz',V=V2,N=np.concatenate([q[2] for q in out]),uv=np.concatenate([q[3] for q in out]),F=np.concatenate([out[0][4],out[1][4]+off]),J=np.concatenate([q[5] for q in out]),W=np.concatenate([q[6] for q in out]),Bind=Bd,col=np.frombuffer(o.getvalue(),'u1'),nrm=np.frombuffer(g['nrm'],'u1')); print('hands',len(V2))

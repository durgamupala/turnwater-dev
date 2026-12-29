# finish.py HEAD_M.npz : calmer hair at the back of the head (its bumps were fish scales in the sun) and a collarless shirt in the opening of the coat
import bpy,sys,io,numpy as np; from PIL import Image,ImageFilter; from mathutils.bvhtree import BVHTree
d=dict(np.load(sys.argv[1])); V,F,uv=d['V'],d['F'],d['uv']; im={k:np.asarray(Image.open(io.BytesIO(d[k].tobytes())).convert('RGB'),'f4').copy() for k in('col','nrm')}; S=im['col'].shape[0]; Sn=im['nrm'].shape[0]
P=np.full((S,S,3),9.,'f4')
for a in F:
    p=uv[a]*S-.5; lo=np.maximum(np.floor(p.min(0)).astype(int)-2,0); hi=np.minimum(np.ceil(p.max(0)).astype(int)+3,S); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
    if abs(D)<1e-9 or (hi<=lo).any(): continue
    gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; c=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; m=(b>-.3)&(c>-.3)&(b+c<1.3); P[gy[m],gx[m]]=np.stack([1-b-c,b,c],-1)[m]@V[a]
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); C=im['col']; l=C.mean(2); lb=np.asarray(Image.fromarray(l.clip(0,255).astype('u1')).filter(ImageFilter.GaussianBlur(3)),'f4')
place=(P[...,0]<8)*ss(-P[...,2],-.045,-.02)*ss(P[...,1]-.55*np.clip(abs(P[...,0])-.035,0,.06),1.578,1.606)*(1-((abs(P[...,0])>.074)&(P[...,1]>1.64)&(P[...,1]<1.745)&(P[...,2]>-.03))); k=place*(1-ss(lb,62,92)); k=np.asarray(Image.fromarray((255*k).astype('u1')).filter(ImageFilter.GaussianBlur(2)),'f4')/255
t=np.array([1.0,.91,.84]); rr=np.random.default_rng(4); st=np.asarray(Image.fromarray((rr.random((S//9,S//2))*255).astype('u1')).resize((S,S),Image.BICUBIC),'f4')/255-.5; g=((l*.70+3)*(1+.8*st))[...,None]*t; im['col']=C*(1-k[...,None])+g*k[...,None]
kn=np.asarray(Image.fromarray((255*np.maximum(np.maximum(k,place*.45),.8*(P[...,0]<8)*(P[...,1]>1.56)*(1-ss(lb,48,80)))).astype('u1')).resize((Sn,Sn),Image.BILINEAR),'f4')[...,None]/255; q=1-.62*kn; im['nrm']=np.array([128,128,255.])*(1-q)+im['nrm']*q; br=ss(-abs(abs(P[...,0])-.046),-.034,-.022)*ss(-abs(P[...,1]-1.724),-.030,-.020)*(P[...,2]>.055)*(P[...,0]<8); br=np.asarray(Image.fromarray((255*br).astype('u1')).resize((Sn,Sn),Image.BILINEAR),'f4')[...,None]/255*.75; im['nrm']=np.array([128,128,255.])*br+im['nrm']*(1-br); print('hair',k.mean().round(3))
# what lies under collar and scarf is no bare skin; the peak of the cap shades his forehead a little
from scipy.spatial import cKDTree; co_=np.load('man_coat.npz'); q_=(P[...,0]<8)&(P[...,1]<1.60); dc=np.full((S,S),9.,'f4'); dc[q_]=cKDTree(co_['V']).query(P[q_])[0]; m_=((1-ss(dc,.022,.034))*(1-ss(P[...,1],1.535,1.565))); m_=np.maximum(m_,(P[...,1]<1.47)*1.)[...,None]; im['col']=im['col']*(1-m_)+np.array([40,36,31.])*m_
br_=(P[...,0]<8)*ss(P[...,1],1.722,1.752)*ss(P[...,2],.03,.07); im['col']*=(1-.30*br_)[...,None]
# the shirt: just inside the coat, up to the scarf
co=np.load('man_coat.npz'); bc=BVHTree.FromPolygons(co['V'].tolist(),co['F'].tolist()); bh=BVHTree.FromPolygons(V.tolist(),F.tolist()); hit=lambda b,x,y:(lambda h:h.z if h is not None else None)(b.ray_cast((x,y,1),(0,0,-1))[0])
xs=np.linspace(-.085,.085,13); ys=np.linspace(1.27,1.515,14); Z=np.full((14,13),np.nan)
for i,y in enumerate(ys):
    for j,x in enumerate(xs):
        c=hit(bc,x,y); h=hit(bh,x,y); Z[i,j]=max([c-.016 if c is not None and c>.02 else -1, h+.004 if h is not None and h>-.02 else -1])
if '-v' in sys.argv: print(Z.round(3)); print([[round(hit(bc,x,y) or 0,3) for x in xs[::3]] for y in ys])
# smooth and never in front of the cloth
for _ in range(40):
    Q=np.pad(Z,1,mode='edge'); A=(Q[:-2,1:-1]+Q[2:,1:-1]+Q[1:-1,:-2]+Q[1:-1,2:])/4; Z=Z*.4+A*.6
    for i,y in enumerate(ys):
        for j,x in enumerate(xs):
            c=hit(bc,x,y); h=hit(bh,x,y)
            if h is not None and h>-.02: Z[i,j]=max(Z[i,j],h+.003)
            if c is not None and c>.02: Z[i,j]=min(Z[i,j],c-(.012 if h is not None and h>c-.012 else .034))
n=len(V); X,Y=np.meshgrid(xs,ys); p=np.stack([X,Y,Z],2); gx=np.gradient(p,axis=1); gy=np.gradient(p,axis=0); N=np.cross(gx,gy); N/=np.linalg.norm(N,axis=2,keepdims=True); u=np.stack([.262+(X+.085)/.17*.15,.345-(Y-1.27)/.245*.034],2); f=[]
for i in range(13):
    for j in range(12): a=n+i*13+j; f+=[[a,a+1,a+14],[a,a+14,a+13]]
j=lambda m:list(np.load('skel.npz')['names']).index(m); w=ss(Y,1.44,1.56); J=np.zeros((14*13,4),int); J[:,0]=j('spine_03'); J[:,1]=j('neck_01'); W=np.zeros((14*13,4)); W[:,1]=(w*.5).ravel(); W[:,0]=1-W[:,1]
for a,x in(('V',p.reshape(-1,3)),('N',N.reshape(-1,3)),('uv',u.reshape(-1,2)),('J',J),('W',W)): d[a]=np.concatenate([d[a],x])
d['F']=np.concatenate([F,f]); d['morph']=np.concatenate([d['morph'],np.zeros((d['morph'].shape[0],182,3),'f4')],1)
r=np.random.default_rng(1); x0,x1,y0,y1=int(.255*S),int(.42*S),int(.306*S),int(.349*S); h,w_=y1-y0,x1-x0; e=np.array([112,106,97.])*(1+.05*r.standard_normal((h,w_,1))+.03*r.standard_normal((h,1,1))); mid=abs(np.linspace(-.5,.5,w_)*.17/.93); e*=(1-.35*np.exp(-((mid-.013)/.0012)**2))[None,:,None]; im['col'][y0:y1,x0:x1]=e; s=Sn; im['nrm'][int(.306*s):int(.349*s),int(.255*s):int(.42*s)]=[128,128,255]
for a in im: o=io.BytesIO(); Image.fromarray(im[a].clip(0,255).astype('u1')).save(o,'PNG',compress_level=1); d[a]=np.frombuffer(o.getvalue(),'u1')
np.savez(sys.argv[1],**d); print('faces',len(d['F']))

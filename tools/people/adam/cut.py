# cut.py (bpy) : Adam's clothes cut to his body, as even nets: shirt, trousers, apron -> man/raw.npz. All heights come from his joints.
import sys; sys.path[:0]=['/home/user/adam/bends']
import bpy,numpy as np
from scipy.spatial import cKDTree,ConvexHull; from scipy.sparse import coo_matrix,diags
z=np.load('/tmp/mhr_adam/suit2.npz'); V=z['V'].astype(float); Q=z['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; nm=[str(a) for a in z['names']]; J=lambda n:z['B'][nm.index(n)][:3,3]; W=z['W']
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def nrm(V,T):
    n=np.zeros_like(V); q=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],q) for c in range(3)]; return nr(n)
def nb(T,n): e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=(A>0).astype(float); return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
N=nrm(V,T); A=nb(T,len(V)); y=V[:,1]; HI,KN,AN=J('thigh_l')[1],J('calf_l')[1],J('foot_l')[1]; S,E,H=J('upperarm_l'),J('lowerarm_l'),J('hand_l'); NK=J('neck_01')
P=V*np.c_[np.sign(V[:,0]),np.ones((len(V),2))]; t1=((P-E)@(H-E))/((H-E)@(H-E)); armw=W[:,[i for i,a in enumerate(nm) if a[:-2] in('upperarm','lowerarm','hand') or a[:4] in('inde','midd','ring','pink','thum')]].sum(1); isarm=ss(np.abs(V[:,0]),S[0]-.01,S[0]+.06)*(y>.75)
WAIST=HI+.135; pw=lambda x,p:np.interp(x,*np.array(p).T)
off={}
off['pants']=pw(y,[(0,.034),(AN+.05,.034),(AN+.14,.028),(KN-.05,.023),(KN+.08,.020),(HI-.14,.017),(HI-.02,.011),(HI+.05,.007),(WAIST-.04,.0050),(WAIST+.1,.0050)])
trunk=pw(y,[(.80,.0016),(WAIST-.01,.0016),(WAIST+.030,.0034),(WAIST+.075,.0125),(1.20,.015),(1.30,.012),(1.38,.0065),(1.43,.0040),(1.50,.0025)]); sleeve=pw(t1,[(-1.2,.009),(-.6,.013),(-.15,.012),(0,.0095),(.10,.0110),(.17,.0045),(.40,.0030),(1.2,.003)])
off['shirt']=trunk*(1-isarm)+sleeve*isarm
def bridged(X,n):   # cloth spans hollows: smooth, but never inside of what it covers
    Y=X.copy()
    for _ in range(n): Z=Y+(A@Y-Y)*.6; d=((Z-X)*N).sum(1); Y=Z+N*np.maximum(-d,0)[:,None]
    return Y
def even(name,X,F,vox):
    from mathutils.bvhtree import BVHTree
    me=bpy.data.meshes.new(name); me.from_pydata(X.tolist(),[],F.tolist()); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; r=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); U=np.array([v.co[:] for v in r.vertices]); q=np.array([list(p.vertices) for p in r.polygons if len(p.vertices)==4]); A2=nb(np.r_[q[:,[0,1,2]],q[:,[2,3,0]]],len(U))   # (a diagonal does no harm here)
    b=BVHTree.FromPolygons(X.tolist(),F.tolist())
    for _ in range(12): U=U+(A2@U-U)*.6; U=np.array([b.find_nearest(p)[0][:] for p in U.tolist()])
    return U,q
def big(X,q):
    from scipy.sparse.csgraph import connected_components as cc
    u,iv=np.unique(q,return_inverse=True); X=X[u]; q=iv.reshape(-1,4); _,lb=cc(coo_matrix((np.ones(len(q)*3),(np.r_[q[:,0],q[:,1],q[:,2]],np.r_[q[:,1],q[:,2],q[:,3]])),shape=(len(X),)*2)); k=lb==np.bincount(lb).argmax(); q=q[k[q[:,0]]]; u,iv=np.unique(q,return_inverse=True); return X[u],iv.reshape(-1,4)
def trim(X,q,s,snap=.6):   # an even edge along s=0 (+ is kept): points near the line are moved onto it
    X=X.copy(); s=np.asarray(s,float); return X,q[(s[q]>-1e-9).all(1)]
out={}
X=bridged(V+N*off['pants'][:,None],60); cr=HI-.080; b=(y<cr)&(y>.05); s=np.sign(V[:,0]); X[b,0]=np.where(X[b,0]*s[b]<.0045,.0045*s[b],X[b,0]); HEM=AN-.012; hemy=lambda P:HEM+.36*np.clip(P[...,2]-(J('foot_l')[2]-.057),0,.14)   # cut on a slant: higher over the instep, as a tailor does
YC=AN+.185; keep=X[T][...,1].min(1)>YC; F_=T[keep]; e_=np.r_[F_[:,[0,1]],F_[:,[1,2]],F_[:,[2,0]]]; ks,ki,kc=np.unique(np.sort(e_,1),axis=0,return_index=True,return_counts=True); nx=dict(e_[ki[kc==1]].tolist()); Xs=[X]; Fs=[F_]; n=len(X)   # below the calf the leg of the trousers hangs straight as a tube, whatever the foot does
while nx:
    s0=next(iter(nx)); L=[s0]; q_=nx.pop(s0)
    while q_!=s0: L.append(q_); q_=nx.pop(q_)
    if X[L[0],1]>.5: raise SystemExit('open rim elsewhere')
    sg=np.sign(X[L[0],0]); c0=X[L].mean(0); ft=J('foot_l' if sg>0 else 'foot_r')+[0,0,.022]; prev=np.array(L); m=len(L)
    for j,yy in enumerate(np.linspace(c0[1],.02,12)[1:]):
        f=(c0[1]-yy)/(c0[1]-ft[1]); r=X[L]-c0; r[:,1]=0; l=np.linalg.norm(r,axis=1,keepdims=True); r=r/l*(l*(1-.5*min(f,1))+(.070+.012*np.clip(X[L][:,2:3]-c0[2],0,.05)/.05)*.5*min(f,1)); Xs.append(np.c_[c0[0]+(ft[0]-c0[0])*min(f,1)+r[:,0],np.full(m,yy)+(X[L][:,1]-c0[1])*(1-min(f*2,1)),c0[2]+(ft[2]-c0[2])*min(f,1)+r[:,2]]); new=np.arange(n,n+m); n+=m; a,b_=prev,np.roll(prev,-1); c,d=new,np.roll(new,-1); Fs.append(np.r_[np.c_[b_,a,c],np.c_[b_,c,d]]); prev=new
    Xs.append(Xs[-1].mean(0)[None]); Fs.append(np.c_[np.roll(prev,-1),prev,np.full(m,n)]); n+=1
U,q=even('pants',np.concatenate(Xs),np.concatenate(Fs),.0068); c=U[q].mean(1); U,q=big(U,q[(c[:,1]<WAIST)&(c[:,1]>hemy(c))&(np.abs(c[:,0])<.33)])
for lim in(lambda P:0*P[:,1]+WAIST,hemy): k=np.abs(U[:,1]-lim(U))<.0062; e=np.sort(np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]],1); u,n=np.unique(e,axis=0,return_counts=True); r=np.unique(u[n==1]); r=r[k[r]]; U[r,1]=lim(U[r])
out['pants_V'],out['pants_Q']=U,q; print('pants',len(U))
X=bridged(V+N*off['shirt'][:,None],40); U,q=even('shirt',X,T,.0066); c=U[q].mean(1); cp=c*np.c_[np.sign(c[:,0]),np.ones((len(c),2))]; t=((cp-E)@(H-E))/((H-E)@(H-E)); arm=np.abs(c[:,0])>S[0]+.05
nk=c[:,1]-(NK[1]-.005-.27*(c[:,2]-NK[2])); r=np.hypot(c[:,0],c[:,2]-NK[2]); keep=(~arm|(t<.255))&(arm|(c[:,1]>WAIST-.045))&~((nk>0)&(r<.12)&(c[:,1]>1.38)); U,q=big(U,q[keep]); out['shirt_V'],out['shirt_Q']=U,q; print('shirt',len(U))
# the apron: rows of a flat hide laid round the front
a=np.r_[out['pants_V'],out['shirt_V'][(np.abs(out['shirt_V'][:,0])<S[0]-.01)]]; BT,HM=1.300,KN-.045; ys=np.arange(BT,HM,-.0085); nc=79; G=[]
R_=.055; rnd=lambda y:R_-np.sqrt(max(R_**2-max(0,HM+.004+R_-y)**2,0))
half=lambda y:-rnd(y)+pw(y,[(.3,.335),(.80,.320),(WAIST-.05,.300),(WAIST-.02,.275),(WAIST+.02,.205),(WAIST+.07,.155),(WAIST+.14,.138),(BT,.122)])
last=None
for yr in ys:
    k=(a[:,1]>yr-.012)&(a[:,1]<(yr+.012 if yr>WAIST-.03 else max(yr+.012,min(WAIST-.02,yr+.40)))); p=a[k][:,[0,2]]; h=p[ConvexHull(p).vertices]; c0=h.mean(0); d=nr(h-c0); h=h+d*.006; cl=np.r_[h,h[:1]]; sg=np.r_[0,np.cumsum(np.linalg.norm(np.diff(cl,axis=0),axis=1))]; fine=np.linspace(0,sg[-1],1200,endpoint=False); pts=np.stack([np.interp(fine,sg,cl[:,i]) for i in(0,1)],1); i0=np.argmin(np.where(pts[:,1]>c0[1],np.abs(pts[:,0]),9)); pts=np.roll(pts,-i0,0); 
    if pts[20,0]<pts[0,0]: pts=np.r_[pts[:1],pts[1:][::-1]]
    al=np.linspace(-1,1,nc)*half(yr); f=np.mod(al,sg[-1])/sg[-1]*1200; pp=np.r_[pts,pts[:1]]; G.append(np.c_[np.interp(f,np.arange(1201),pp[:,0]),np.full(nc,yr),np.interp(f,np.arange(1201),pp[:,1])])
G=np.array(G); 
for _ in range(30): G[1:-1,:,[0,2]]=.5*G[1:-1,:,[0,2]]+.25*(G[:-2]+G[2:])[...,[0,2]]; G[:,1:-1,[0,2]]=.5*G[:,1:-1,[0,2]]+.25*(G[:,:-2]+G[:,2:])[...,[0,2]]
nr_,_=G.shape[:2]; id_=np.arange(nr_*nc).reshape(nr_,nc); q=np.stack([id_[:-1,:-1],id_[1:,:-1],id_[1:,1:],id_[:-1,1:]],-1).reshape(-1,4); G_=G.reshape(-1,3); n_=nrm(G_,np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]); 
if n_[id_[nr_//2,nc//2],2]<0: q=q[:,::-1]
u=np.linspace(-1,1,nc)[None]*np.array([half(v) for v in ys])[:,None]
uu,iv=np.unique(q,return_inverse=True); out['apron_V'],out['apron_Q']=G_[uu],iv.reshape(-1,4); out['apron_uv']=np.c_[u.ravel(),np.repeat(ys,nc)][uu]; print('apron',len(uu))
out.update(WAIST=WAIST,HEM=HEM,NK=NK); np.savez('/home/user/adam/man/raw.npz',**out)

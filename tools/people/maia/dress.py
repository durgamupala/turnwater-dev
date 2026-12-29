# dress.py : Maia's everyday clothes as nets on her own body. Jumper (her sibling's, too wide), pinafore, knee breeches, wool socks. Writes dress.npz. Blender lets jumper and skirt fall.
import bpy,numpy as np,sys,os
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix,diags
from scipy.spatial import cKDTree
z=np.load('/tmp/mhrm/suit2.npz'); K=1.345/1.70; V=z['V'].astype(float)*K; Q=z['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; nm=[str(a) for a in z['names']]; J=lambda n:z['B'][nm.index(n)][:3,3]*K; W=z['W']
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def nrm(V,T): n=np.zeros_like(V); q=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],q) for c in range(3)]; return nr(n)
def adj(n,e): A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(n,n)).tocsr(); A=(A>0).astype(float); return diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
te=lambda T:np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; qe=lambda q:np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]
N=nrm(V,T); y=V[:,1]; A=adj(len(V),te(T)); N=nr(A@(A@(A@N)))
E,H,S=J('lowerarm_l'),J('hand_l'),J('upperarm_l'); arm=W[:,[i for i,a in enumerate(nm) if a[-2:] in('_l','_r') and a[:4] in('uppe','lowe','hand','inde','midd','ring','pink','thum')]].sum(1); hipy=J('thigh_l')[1]; kn=J('calf_l')[1]; an=J('foot_l')[1]; print('hip',hipy.round(3),'knee',kn.round(3),'ankle',an.round(3),'elbow',E.round(3),'neck',J('neck_01').round(3))
side=lambda P:np.c_[np.abs(P[:,0]),P[:,1:]]; tf=lambda P:((side(P)-E)@(H-E))/((H-E)@(H-E)); tu=lambda P:((side(P)-S)@(E-S))/((E-S)@(E-S))   # how far down the forearm, the upper arm
def close(V,T):
    e=te(T); k=np.sort(e,1); u,i,c=np.unique(k,axis=0,return_index=True,return_counts=True); b=e[i[c==1]]; nx={a:q for a,q in b}; add=[];VV=[V];n=len(V)
    while nx:
        s=next(iter(nx)); L=[s]; q=nx.pop(s)
        while q!=s and q in nx: L.append(q); q=nx.pop(q)
        VV.append(V[L].mean(0)[None]); add+=[[L[(i+1)%len(L)],L[i],n] for i in range(len(L))]; n+=1
    return np.concatenate(VV),np.r_[T,np.array(add,int).reshape(-1,3)]
def bridged(X,A,N,n):
    Y=X.copy()
    for _ in range(n): Z=Y+(A@Y-Y)*.6; d=((Z-X)*N).sum(1); Y=Z+N*np.maximum(-d,0)[:,None]
    return Y
def even(X,T,vox,n=10):
    X,F=close(X,T); me=bpy.data.meshes.new('r'); me.from_pydata(X.tolist(),[],F.tolist()); o=bpy.data.objects.new('r',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox
    r=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); P=np.array([v.co[:] for v in r.vertices]); q=np.array([list(p.vertices) for p in r.polygons if len(p.vertices)==4]); b=BVHTree.FromPolygons(X.tolist(),F.tolist()); A2=adj(len(P),qe(q))
    for _ in range(n): P=P+(A2@P-P)*.6; P=np.array([b.find_nearest(p)[0][:] for p in P.tolist()])
    bpy.data.objects.remove(o); return P,q
def pick(P,q,keep):
    q=q[keep]; u,i=np.unique(q,return_inverse=True); P=P[u]; q=i.reshape(-1,4); from scipy.sparse.csgraph import connected_components as cc
    _,lb=cc(coo_matrix((np.ones(len(q)*3),(np.r_[q[:,0],q[:,1],q[:,2]],np.r_[q[:,1],q[:,2],q[:,3]])),shape=(len(P),)*2)); k=lb==np.bincount(lb).argmax(); q=q[k[q[:,0]]]; u,i=np.unique(q,return_inverse=True); return P[u],i.reshape(-1,4)
def fall(P,q,hold,solids,frames=60,mass=.25,bend=.4,shrink=0.,gap=.0025,rest=None):
    me=bpy.data.meshes.new('c'); me.from_pydata([(p[0],-p[2],p[1]) for p in P],[],q.tolist()); o=bpy.data.objects.new('c',me); sc=bpy.context.scene; sc.collection.objects.link(o); g=o.vertex_groups.new(name='h')
    for i in np.where(hold>0)[0]: g.add([int(i)],float(hold[i]),'REPLACE')
    c=o.modifiers.new('c','CLOTH'); s=c.settings; s.quality=8; s.mass=mass; s.tension_stiffness=s.compression_stiffness=18; s.shear_stiffness=6; s.bending_stiffness=bend; s.air_damping=2.; s.vertex_group_mass='h'; s.pin_stiffness=1.; s.shrink_min=shrink; c.collision_settings.use_self_collision=False; c.collision_settings.distance_min=gap; c.collision_settings.collision_quality=4; c.point_cache.frame_end=frames; cs=[]
    for SV,ST in solids:
        m=bpy.data.meshes.new('s'); m.from_pydata([(p[0],-p[2],p[1]) for p in SV],[],ST.tolist()); b=bpy.data.objects.new('s',m); sc.collection.objects.link(b); b.modifiers.new('k','COLLISION'); b.collision.thickness_outer=gap; b.collision.cloth_friction=12; cs.append(b)
    for f in range(1,frames+1): sc.frame_set(f)
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); R=np.array([v.co[:] for v in e.vertices]); [bpy.data.objects.remove(b) for b in cs+[o]]; sc.frame_set(1); return np.c_[R[:,0],R[:,2],-R[:,1]]
def out_of(P,SV,ST,g):   # never inside of what lies under it
    b=BVHTree.FromPolygons(SV.tolist(),ST.tolist()); n=0
    for i,p in enumerate(P):
        c,m,_,d=b.find_nearest(p.tolist()); h=(p-np.array(c))@np.array(m)
        if h<g and d<.05: P[i]=np.array(c)+np.array(m)*g; n+=1
    return P,n
out={}; rg=np.random.default_rng(4)
def save(k,P,q): out[k+'_V'],out[k+'_Q']=P,q; print(k,len(P),'points',P.min(0).round(3),P.max(0).round(3),flush=True)
yi=lambda P,a:np.interp(P[:,1],[b[0] for b in a],[b[1] for b in a])
# ---- breeches
off=yi(V,[(kn+.02,.004),(kn+.055,.0045),(kn+.075,.012),(hipy-.10,.010),(hipy,.006),(.78,.003)]); X=bridged(V+N*off[:,None],A,N,25); s=np.sign(V[:,0]); b=(y<hipy-.055)&(y>.05); X[b,0]=np.where(X[b,0]*s[b]<.004,.004*s[b],X[b,0]); body=arm<.4
P,q=even(X[:],T,.007); c=P[q].mean(1); P,q=pick(P,q,(c[:,1]<.79)&(c[:,1]>kn+.042)&(np.abs(c[:,0])<.17)); BR=(P,np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]); save('breeches',P,q)
# ---- jumper: wide, long, sleeves rolled up to below the elbow
t1=tf(V); isarm=ss(np.abs(V[:,0]),.125,.17)*(y>.60); tor=yi(V,[(.60,.013),(.70,.014),(.85,.014),(.95,.011),(1.03,.007),(1.09,.004),(1.14,.003)]); slv=np.interp(t1,[-1.2,-.6,-.1,.2,.42,.6],[.008,.011,.012,.012,.009,.009]); o_=tor*(1-isarm)+slv*isarm; X=bridged(V+N*o_[:,None],A,N,40)
P,q=even(X,T,.0065); c=P[q].mean(1); az=np.arctan2(c[:,0],c[:,2]-J('neck_01')[2]); col=1.128-.022*np.cos(az)*(np.cos(az)>0)+.006*(np.cos(az)<0); near=np.hypot(c[:,0],c[:,2]-J('neck_01')[2])<.10; isa=np.abs(c[:,0])>.18
P,q=pick(P,q,(c[:,1]>.665)&~(near&(c[:,1]>col))&(~isa|(tf(c)<.40))&(c[:,1]<1.16)); az=np.arctan2(P[:,0],P[:,2]-J('neck_01')[2]); e=qe(q); k=np.sort(e,1); u,i,n=np.unique(k,axis=0,return_index=True,return_counts=True); rim=np.unique(e[i[n==1]]); r_=np.zeros(len(P),bool); r_[rim]=True
nk=r_&(P[:,1]>1.05); P[nk,1]=(1.128-.022*np.cos(az)*(np.cos(az)>0)+.006*(np.cos(az)<0))[nk]; hm=r_&(P[:,1]<.72); P[hm,1]=.668
sl=r_&(np.abs(P[:,0])>.18)&(P[:,1]<1.05); ax=H-E; d=(.40-tf(P))[:,None]*ax*np.c_[np.sign(P[:,0]),np.ones((len(P),2))]; P[sl]+=d[sl]
A2=adj(len(P),qe(q)); near_=np.zeros(len(P)); near_[rim]=1
for _ in range(5): near_=np.maximum(near_,(A2@near_>0)*near_.max()*0+(A2@near_))
hold=np.where(P[:,1]>1.085,1.,0)+0.; hold=np.maximum(hold,ss(tf(P),.30,.38)*(np.abs(P[:,0])>.18)); hold=np.maximum(hold,1-ss(P[:,1],.675,.70)); G=fall(P,q,hold,[(V,T)],45,.3,.6,-.045); G,n=out_of(G,V,T,.003); print('jumper laid out of the body',n); print('moved mm',(np.percentile(np.linalg.norm(G-P,axis=1),[50,95,100])*1000).round(1)); P=G; JT=np.r_[q[:,[0,1,2]],q[:,[0,2,3]]]; JV=P; save('jumper',P,q)
# ---- skirt of the pinafore: gathered at the waist, hem just below the knee
nc,nw=220,64; th=np.arange(nc)/nc*2*np.pi; y0,y1=.782,kn-.045; allV=np.r_[JV,BR[0]]; allT=np.r_[JT,BR[1]+len(JV)]; cx=np.array([0,np.median(JV[np.abs(JV[:,1]-y0)<.01][:,2])]); zc=(JV[np.abs(JV[:,1]-y0)<.01][:,2].min()+JV[np.abs(JV[:,1]-y0)<.01][:,2].max())/2; print('waist middle',round(zc,3))
def radius(y_):   # how far out the clothes under it reach, any height from y_ down to the hip, by direction
    k=(np.abs(allV[:,1]-y_)<.010)&(np.abs(allV[:,0])<.18); p=allV[k]-[0,0,zc]; d=np.stack([np.sin(th),np.cos(th)],1); return (p[:,[0,2]]@d.T).max(0)
ys=y0-(y0-y1)*np.linspace(0,1,nw)**1.05; R0=radius(y0); ph=np.cumsum(rg.uniform(.6,1.4,nc)); ph=ph/ph[-1]*2*np.pi*27; P=np.zeros((nw,nc,3)); amp=rg.uniform(.6,1.4,28)[(ph/2/np.pi).astype(int)%28]
prev=R0*0
for i,yy in enumerate(ys):
    t=i/(nw-1); sup=radius(yy) if yy>.45 else prev-.002*0; sup=np.convolve(np.r_[sup[-9:],sup,sup[:9]],np.ones(19)/19,'valid'); prev=np.maximum(prev,sup) if i else sup; r=prev+.006+.010*ss(t,0,.25)+.030*t; f=(.0022+.0062*ss(t,.0,.35)+.004*t)*amp*np.sin(ph); r=r+f*(1 if i>1 else .4); P[i]=np.c_[np.sin(th)*r,np.full(nc,yy),zc+np.cos(th)*r]
P=P.reshape(-1,3); I=np.arange(nw*nc).reshape(nw,nc); q=np.stack([I[:-1],I[1:],np.roll(I,-1,1)[1:],np.roll(I,-1,1)[:-1]],-1).reshape(-1,4); hold=np.zeros((nw,nc)); hold[:2]=1; hold[2]=.5; print('hem round m',np.linalg.norm(np.diff(np.r_[P[I[-1]],P[I[-1,:1]]],axis=0),axis=1).sum().round(2))
G=fall(P,q,hold.ravel(),[(allV,allT)],70,.22,.35); G,n=out_of(G,allV,allT,.0025); print('skirt laid out of the clothes',n,'moved mm',(np.percentile(np.linalg.norm(G-P,axis=1),[50,95,100])*1000).round(1)); save('skirt',G,q); out['skirt_grid']=np.array([nw,nc]); out['waist']=np.array([0,y0,zc]); out['kn']=kn
np.savez('/home/user/maia/dress.npz',**out)

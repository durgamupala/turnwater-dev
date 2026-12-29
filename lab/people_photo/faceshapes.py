# faceshapes.py HEAD.npz OUT.npz : finer triangles round eyes, brows and lips, the lips cut apart along their own line, and the nine face shapes of the game (same names)
import bpy,bmesh,sys,numpy as np; from mathutils import Vector; from scipy.spatial import cKDTree
d=dict(np.load(sys.argv[1])); V,N,uv,F=d['V'],d['N'],d['uv'],d['F']; L=np.load('head_lmw.npz')['P']; ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
lip=[78,191,80,81,82,13,312,311,310,415,308]; low=[78,95,88,178,87,14,317,402,318,324,308]; q=(L[lip]+L[low])/2; q=q[np.argsort(q[:,0])]; x0,x1=q[0,0],q[-1,0]; line=lambda x:np.interp(x,q[:,0],q[:,1]); xm=(x0+x1)/2; hw=(x1-x0)/2
_,k,u=np.unique((V*50000).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); nn=np.zeros((len(k),3)); np.add.at(nn,u,N); nn/=np.linalg.norm(nn,axis=1,keepdims=True)+1e-9
bm=bmesh.new(); ln=bm.verts.layers.float_vector.new('n'); lu=bm.loops.layers.uv.new('u'); vs=[bm.verts.new(p) for p in V[k].tolist()]
for v,n in zip(vs,nn): v[ln]=Vector(n)
miss=0
for a in F:
    w=u[a]
    if len(set(w))<3: continue
    try: f=bm.faces.new([vs[i] for i in w])
    except ValueError: miss+=1; continue
    for l,i in zip(f.loops,a): l[lu].uv=uv[i]
def near(c):
    return c.z>.06 and ((abs(c.y-1.713)<.017 and .010<abs(c.x)<.047) or (abs(c.y-1.644)<.016 and abs(c.x-xm)<.032))
for size in(.0045,.0028):
    e=[e for e in bm.edges if e.calc_length()>size and near((e.verts[0].co+e.verts[1].co)/2)]; bmesh.ops.subdivide_edges(bm,edges=e,cuts=1); bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
# edges laid along both lids, so that an eye closes along its own line
LID={'R':([33,246,161,160,159,158,157,173,133],[33,7,163,144,145,153,154,155,133]),'L':([362,398,384,385,386,387,388,466,263],[362,382,381,380,374,373,390,249,263])}
def lay(ids,h=.0011):
    p=L[ids]; p=p[np.argsort(p[:,0])]; ln_=lambda x:float(np.interp(x,p[:,0],p[:,1])); a,b=p[0,0]-.0008,p[-1,0]+.0008; bm.verts.ensure_lookup_table()
    mv={v for v in bm.verts if v.co.z>.06 and a-.004<v.co.x<b+.004 and abs(v.co.y-ln_(v.co.x))<.011}
    for v in bm.verts: v.co.y-=ln_(v.co.x)
    fs=[f for f in bm.faces if all(v in mv for v in f.verts)]; bmesh.ops.bisect_plane(bm,geom=fs+list({e for f in fs for e in f.edges})+list(mv),dist=.00025,plane_co=(0,0,0),plane_no=(0,1,0))
    for v in bm.verts: v.co.y+=ln_(v.co.x)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
for a_,b_ in LID.values(): lay(a_); lay(b_)
# what was painted between the lids goes, the lids get a rim that turns in, and they lie on the ball (eyes.py)
from eyes import C as BALL,R as RB
def bnd(s,ids): p=L[ids]; p=p[np.argsort(p[:,0])]; return p
for s,(a_,b_) in (('l',LID['L']),('r',LID['R'])):
    c=Vector(BALL[s]); pu,pd=bnd(s,a_),bnd(s,b_); fu=lambda x:np.interp(x,pu[:,0],pu[:,1]); fd=lambda x:np.interp(x,pd[:,0],pd[:,1]); x0_,x1_=pu[0,0],pu[-1,0]
    kill=[f for f in bm.faces if (lambda m:m.z>.06 and x0_<m.x<x1_ and fd(m.x)<m.y<fu(m.x))(f.calc_center_median())]; before={e for e in bm.edges if e.is_boundary}; bmesh.ops.delete(bm,geom=kill,context='FACES')
    rim=[e for e in bm.edges if e.is_boundary and e not in before and (e.verts[0].co-c).length<.03]
    for v in bm.verts:
        qe=v.co-c
        if v.co.z>.09 and qe.length<RB+.00045: v.co=c+qe.normalized()*(RB+.00045)
    new={}
    for e in rim:
        f=e.link_faces[0]; lo={l.vert:l[lu].uv.copy() for l in f.loops}
        for v in e.verts:
            if v not in new: qe=(v.co-c); w=bm.verts.new(c+qe.normalized()*(RB-.0011)); w[ln]=v[ln]; new[v]=w
        a1,b1=e.verts
        if [l for l in f.loops if l.vert==a1][0].link_loop_next.vert==b1: a1,b1=b1,a1
        g=bm.faces.new([a1,b1,new[b1],new[a1]])
        for l,v in zip(g.loops,[a1,b1,b1,a1]): l[lu].uv=lo[v]
    print('eye',s,'taken out',len(kill),'rim',len(rim))
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3])
# the cut: points are shifted so that the lip line is straight, cut there, shifted back
bm.verts.ensure_lookup_table(); mv=[v for v in bm.verts if v.co.z>.08 and abs(v.co.y-line(v.co.x))<.012 and abs(v.co.x-xm)<hw+.006]; off={v:line(v.co.x) for v in bm.verts}
for v in bm.verts: v.co.y-=off[v]
ms=set(mv); fs=[f for f in bm.faces if all(v in ms for v in f.verts)]; es={e for f in fs for e in f.edges}; r=bmesh.ops.bisect_plane(bm,geom=fs+list(es)+mv,dist=.00015,plane_co=(0,0,0),plane_no=(0,1,0)); cut=[g for g in r['geom_cut'] if isinstance(g,bmesh.types.BMEdge)]
for v in bm.verts: v.co.y+=line(v.co.x)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>3]); cut=[e for e in cut if e.is_valid and all(abs(v.co.x-xm)<hw*.97 for v in e.verts)]; print('lip edges cut',len(cut),'lip x',round(x0,4),round(x1,4)); bmesh.ops.split_edges(bm,edges=cut)
bm.verts.index_update(); X=np.array([v.co for v in bm.verts]); Nn=np.array([v[ln] for v in bm.verts]); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-9; side=np.zeros(len(X))   # which lip a point belongs to
for f in bm.faces:
    c=f.calc_center_median(); s=1 if c.y>line(c.x) else -1
    for v in f.verts: side[v.index]+=s
T=[];key={};oV=[];oU=[];
for f in bm.faces:
    t=[]
    for l in f.loops:
        w=(l.vert.index,round(l[lu].uv.x,6),round(l[lu].uv.y,6))
        if w not in key: key[w]=len(oV); oV.append(l.vert.index); oU.append((l[lu].uv.x,l[lu].uv.y))
        t.append(key[w])
    T.append(t)
oV=np.array(oV); onl=abs(X[:,1]-line(X[:,0]))<.0004; dn=np.where(onl,side<0,X[:,1]<line(X[:,0]))   # below the line
M={}; x,y,z=X.T; fr=ss(z,.05,.08)
def bump(c,r): return np.exp(-(((X-np.array(c))[:,:2]/np.array(r))**2).sum(1))*fr
EY=LID
for s,(a,b) in EY.items():
    up,do=L[a],L[b]; up=up[np.argsort(up[:,0])]; do=do[np.argsort(do[:,0])]; U=np.interp(x,up[:,0],up[:,1]); D=np.interp(x,do[:,0],do[:,1]); inx=ss(x,up[0,0]-.003,up[0,0])*(1-ss(x,up[-1,0],up[-1,0]+.003)); o=np.maximum(U-D,0); g=(o+.0005*np.clip(o/.002,0,1))*inx*fr; m=np.zeros_like(X)
    ab=y>=U-.0003; t=np.clip((y-U)/.0075,0,1); lidw=1-ss(t**.62,0,1)   # the lid itself unrolls, the crease above it moves only a little
    ball=(~ab)&(y>D+.0003); m[:,1]=np.where(ab,-g*lidw,np.where(ball,-(y-D)*.6*inx*fr,0)); m[:,2]=np.where(ab,.0012*lidw*np.clip(o/.002,0,1)*inx*fr,np.where(ball,-.0022*np.clip(o/.002,0,1)*fr,0)); 
    c=BALL[s.lower()]; qe=X-c; r0=np.linalg.norm(qe,axis=1); inn=r0<RB-.0004; near_=(r0<.03)&(z>.09); p=qe+m; rr=np.linalg.norm(p,axis=1); want=np.where(inn,RB-.0011,np.maximum(rr,RB+.0005)); m=np.where((near_&(abs(m).sum(1)>1e-6))[:,None],p/rr[:,None]*want[:,None]-qe,m); M['blink_'+s]=m
for s,sg in(('L',1),('R',-1)): m=np.zeros_like(X); w=bump((sg*.030,1.7295,0),(.017,.0085)); m[:,1]=.0052*w; M['brow_up_'+s]=m
# the jaw turns about the joint before the ears
piv=np.array([0,1.672,.028]); rel=X-piv; an=.135; c,s_=np.cos(an),np.sin(an); J_=np.c_[X[:,0],piv[1]+c*rel[:,1]-s_*rel[:,2],piv[2]+s_*rel[:,1]+c*rel[:,2]]-X
u_=np.clip(abs(x-xm)/hw,0,1.6); depth=line(x)-y; inside=np.sqrt(np.clip(1-u_**2,0,1)); w=np.where(dn,np.maximum(inside*1.0,ss(depth,-.004,.024)),0)*np.where(dn,1,0); w=np.where(u_>=.97,ss(depth,-.010,.028),w)
w*=ss(z,.015,.075)*ss(y,1.565,1.592); w=np.where((~dn)&(u_<.97),0,w); M['mouth_open']=J_*w[:,None]
cL,cR=L[291],L[61]; m=np.zeros_like(X)
for c0,sg in((cL,1),(cR,-1)): b=bump((c0[0],c0[1],0),(.014,.013)); m+=b[:,None]*np.array([sg*.0042,.0044,-.0018]); b=bump((sg*.038,1.672,0),(.016,.014)); m+=b[:,None]*np.array([sg*.0006,.0022,.0012])
M['smile']=m; b=bump((xm,1.6435,0),(.024,.013)); m=np.zeros_like(X); m[:,0]=-(x-xm)*.30*b; m[:,2]=.0050*b; M['pucker']=m
m=np.zeros_like(X); f=np.zeros_like(X)
for sg in(1,-1): b=bump((sg*.018,1.7295,0),(.011,.0085)); m+=b[:,None]*np.array([-sg*.0012,.0046,.0003]); f+=b[:,None]*np.array([-sg*.0026,-.0040,.0010]); b=bump((sg*.036,1.7295,0),(.012,.008)); m+=b[:,None]*np.array([0,-.0012,0]); f+=b[:,None]*np.array([0,-.0018,0])
for c0,sg in((cL,1),(cR,-1)): b=bump((c0[0],c0[1],0),(.011,.011)); m+=b[:,None]*np.array([0,-.0018,0]); f+=b[:,None]*np.array([0,-.0022,0])
M['worry'],M['frown']=m,f
nm=['blink_L','blink_R','brow_up_L','brow_up_R','mouth_open','smile','pucker','worry','frown']; nb=int(d['J'].max())+1; WW=np.zeros((len(V),nb)); np.add.at(WW,(np.arange(len(V))[:,None],d['J']),d['W']); dd,n4=cKDTree(V).query(X[oV],k=4); w=1/(dd+1e-4); w/=w.sum(1,keepdims=True); W=(WW[n4]*w[...,None]).sum(1); J=np.argsort(-W,1)[:,:4]; w4=np.take_along_axis(W,J,1); w4/=w4.sum(1,keepdims=True)
d.update(V=X[oV],N=Nn[oV],uv=np.array(oU),F=np.array(T),J=J,W=w4,morph=np.stack([M[a][oV] for a in nm]).astype('f4'),mnames=np.array(nm)); np.savez(sys.argv[2],**d); print('faces',len(F),'->',len(T),'lost',miss,{a:round(float(np.linalg.norm(M[a],axis=1).max()*1000),1) for a in nm})
if len(sys.argv)>3:   # looks: a still glb for each shape
    for a in sys.argv[3].split(','):
        e=dict(d); mv=sum(d['morph'][nm.index(b)] for b in a.split('+')) if a!='rest' else 0; e['V']=d['V']+mv; e.pop('morph'); e.pop('mnames'); np.savez(f'/tmp/fs_{a}.npz',**e)

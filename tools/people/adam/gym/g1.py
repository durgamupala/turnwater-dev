# g1.py (bpy) : the two garments as even nets a little larger than she is
import bpy,numpy as np,sys
from scipy.spatial import cKDTree
z=np.load('/tmp/mhr_adam/suit2.npz'); V=z['V'].astype(float); Q=z['Q']; T=np.r_[Q[:,[0,1,2]],Q[:,[0,2,3]]]; B=z['B']; nm=[str(a) for a in z['names']]; J=lambda n:B[nm.index(n)][:3,3]
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
def nrm(V,T):
    n=np.zeros_like(V); q=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]); [np.add.at(n,T[:,c],q) for c in range(3)]; return nr(n)
def close(V,T):   # open rims get a lid
    e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; k=np.sort(e,1); u,i,c=np.unique(k,axis=0,return_index=True,return_counts=True); b=e[i[c==1]]; nx={a:q for a,q in b}; add=[];VV=[V];n=len(V)
    while nx:
        s=next(iter(nx)); L=[s]; q=nx.pop(s)
        while q!=s and q in nx: L.append(q); q=nx.pop(q)
        VV.append(V[L].mean(0)[None]); add+=[[L[(i+1)%len(L)],L[i],n] for i in range(len(L))]; n+=1; print('lid',len(L),VV[-1].round(2))
    return np.concatenate(VV),np.r_[T,np.array(add,int).reshape(-1,3)]
N=nrm(V,T); y=V[:,1]; arm=np.abs(V[:,0])>.17
hipy=J('thigh_l')[1]; kn=J('calf_l')[1]; an=J('foot_l')[1]; print('hip knee ankle',hipy,kn,an,'height',y.max())
def interp(x,P): P=np.array(P); return np.interp(x,P[:,0],P[:,1])
off=dict(pants=interp(y,[(an-.02,.002),(an+.015,.002),(an+.05,.016),(an+.14,.022),(kn-.05,.019),(kn+.08,.016),(hipy-.14,.013),(hipy,.007),(1.0,.0025),(1.1,.0025)]))
import os; PLAIN=os.environ.get('PLAIN')   # straight wool trousers in place of sweatpants
if PLAIN: off['pants']=interp(y,[(an-.04,.030),(an+.05,.034),(an+.14,.027),(kn-.05,.021),(kn+.08,.018),(hipy-.14,.014),(hipy,.007),(1.0,.0025),(1.1,.0025)])
E=J('lowerarm_l'); H=J('hand_l'); S=J('upperarm_l'); P=V*np.c_[np.sign(V[:,0]),np.ones((len(V),2))]
t1=((P-E)@(H-E))/((H-E)@(H-E)); isarm=ss(np.abs(V[:,0]),.16,.22)*(y>.75)
top=interp(y,[(.88,.012),(.96,.010),(1.05,.0085),(1.15,.0065),(1.25,.005),(1.36,.0045),(1.42,.0035),(1.46,.0022)]); slv=interp(t1,[(-1.2,.0055),(-.5,.0065),(0,.0075),(.45,.0075),(.8,.006),(.93,.002),(1.2,.002)]); off['top']=top*(1-isarm)+slv*isarm
from scipy.sparse import coo_matrix,diags
e=np.r_[T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]; A=coo_matrix((np.ones(len(e)*2),(np.r_[e[:,0],e[:,1]],np.r_[e[:,1],e[:,0]])),shape=(len(V),)*2).tocsr(); A=(A>0).astype(float); A=diags(1/np.maximum(np.asarray(A.sum(1)).ravel(),1))@A
def bridged(X,n):   # cloth spans hollows: smooth, but never inside of what it covers
    Y=X.copy()
    for _ in range(n): Z=Y+(A@Y-Y)*.6; d=((Z-X)*N).sum(1); Y=Z+N*np.maximum(-d,0)[:,None]
    return Y
def even(name,X,vox):
    X,F=close(X,T); me=bpy.data.meshes.new(name); me.from_pydata(X.tolist(),[],F.tolist()); o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); m=o.modifiers.new('r','REMESH'); m.mode='VOXEL'; m.voxel_size=vox; m.use_smooth_shade=True
    dg=bpy.context.evaluated_depsgraph_get(); r=o.evaluated_get(dg).to_mesh(); W=np.array([v.co[:] for v in r.vertices]); q=np.array([list(p.vertices) for p in r.polygons if len(p.vertices)==4]); print(name,len(W),len(q),len(r.polygons)); 
    # drawn onto the smooth shape itself, or the little steps of the net stay as ripples
    from mathutils.bvhtree import BVHTree
    b=BVHTree.FromPolygons(X.tolist(),F.tolist()); EE=np.r_[q[:,[0,1]],q[:,[1,2]],q[:,[2,3]],q[:,[3,0]]]; A2=coo_matrix((np.ones(len(EE)*2),(np.r_[EE[:,0],EE[:,1]],np.r_[EE[:,1],EE[:,0]])),shape=(len(W),)*2).tocsr(); A2=(A2>0).astype(float); A2=diags(1/np.maximum(np.asarray(A2.sum(1)).ravel(),1))@A2
    for _ in range(12): W=W+(A2@W-W)*.6; W=np.array([b.find_nearest(p)[0][:] for p in W.tolist()])
    return W,q
out={}
for name,n in((('pants',60),) if PLAIN else (('pants',60),('top',50))):
    k=1.0; X=V+N*off[name][:,None]; X=bridged(X,n)
    if name=='pants':
        cr=hipy-.075; b=(y<cr-.0)&(y>.05); s=np.sign(V[:,0]); X[b,0]=np.where(X[b,0]*s[b]<.0045,.0045*s[b],X[b,0])
    W,q=even(name,X,.0065); c=W[q].mean(1)
    if name=='pants': q=q[(c[:,1]<1.005)&(c[:,1]>an+.004)&(np.abs(c[:,0])<.25)]
    out[name+'_V'],out[name+'_Q']=W,q
np.savez('raw_plain.npz' if PLAIN else 'raw.npz',**out)

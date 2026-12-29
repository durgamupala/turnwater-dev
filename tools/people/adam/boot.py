# boot.py : the hero's sculpted lace boot (already paid for) on Adam's foot -> man/boot.npz (left one; the right is its mirror). Brown leather in place of black.
import sys,io; sys.path[:0]=['/home/user/adam/rc']
import numpy as np,cv2,bpy; from glb import read; from scipy.spatial.transform import Rotation as Rt
V,N,uv,F,g=read('/tmp/hero/boot_px.glb'); T=np.eye(3); LEN=.290
for _ in range(12):   # stood flat, toe ahead
    X=V@T.T; lo=X[X[:,1]<X[:,1].min()+.22*np.ptp(X[:,1])]; z=lo[:,2]; a,b=np.percentile(z,[4,96]); h=lo[z<a+.2*(b-a)]; t=lo[(z>b-.38*(b-a))&(z<b-.12*(b-a))]
    m=lambda q:np.array([(q[:,0].min()+q[:,0].max())/2,np.percentile(q[:,1],.5),q[:,2].mean()]); d=m(t)-m(h); yaw=np.arctan2(d[0],d[2]); pit=np.arctan2(d[1],d[2]); c=np.median(h[:,0]); rl=h[h[:,1]<h[:,1].min()+.05]; k=np.polyfit(rl[:,0],rl[:,1],1)[0] if len(rl)>30 else 0
    T=Rt.from_euler('y',-yaw).as_matrix()@Rt.from_euler('x',pit).as_matrix()@Rt.from_euler('z',-.3*np.clip(k,-.2,.2)).as_matrix()@T
X=V@T.T; s=LEN/np.ptp(X[:,2]); X*=s; X[:,1]-=np.percentile(X[:,1],.05); bot=X[X[:,1]<.05]; X[:,2]-=bot[:,2].min(); hl=X[(X[:,1]<.05)&(X[:,2]<.07)]; X[:,0]-=(hl[:,0].min()+hl[:,0].max())/2; print('left over',np.degrees([yaw,pit]).round(2),'size',np.ptp(X,0).round(3))
o_=X; print('shaft top',X[:,1].max().round(3)); 
for y in(.06,.10,.14,.17,.20): q=X[np.abs(X[:,1]-y)<.004]; print(y,q[:,[0,2]].min(0).round(3),q[:,[0,2]].max(0).round(3))
_,k,u=np.unique((X*1e5).round().astype(int),axis=0,return_index=True,return_inverse=True); u=u.ravel(); P=X[k]; Q=u[F]; ok=(Q[:,0]!=Q[:,1])&(Q[:,1]!=Q[:,2])&(Q[:,0]!=Q[:,2]); Q=Q[ok]; FF=F[ok]
me=bpy.data.meshes.new('b'); me.from_pydata(P.tolist(),[],Q.tolist()); l=me.uv_layers.new(); l.data.foreach_set('uv',uv[FF.ravel()].astype('f4').ravel()); me.polygons.foreach_set('use_smooth',[True]*len(Q)); o=bpy.data.objects.new('b',me); bpy.context.collection.objects.link(o); m=o.modifiers.new('d','DECIMATE'); m.ratio=14000/len(Q); e=o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles()
T_=np.array([t.vertices[:] for t in e.loop_triangles]); L=np.array([t.loops[:] for t in e.loop_triangles]); VV=np.array([v.co[:] for v in e.vertices]); UU=np.array([x.uv[:] for x in e.uv_layers[0].data]); NN=np.array([v.normal[:] for v in e.vertices])
key=np.c_[T_.ravel(),(UU[L.ravel()]*8192).round().astype(int)]; _,a,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); vi=T_.ravel()[a]
im=cv2.imdecode(np.frombuffer(g['col'],'u1'),1).astype('f4'); print('mean',im.mean((0,1)).round(),im.shape); l=im.mean(2,keepdims=True); br=np.array([44,70,112.]); lift=(l/np.median(l))**.8; im2=(br*.62*lift).clip(0,200); hi=l>105; im2=np.where(hi,np.minimum(l*[.55,.68,.80],170),im2)
en=lambda i,s,q=92:np.frombuffer(cv2.imencode('.jpg',cv2.resize(i.clip(0,255).astype('u1'),(s,s),interpolation=cv2.INTER_AREA),[1,q])[1].tobytes(),'u1')
nr_=cv2.imdecode(np.frombuffer(g['nrm'],'u1'),1) if 'nrm' in g else None
if nr_ is None: gg=np.log(np.maximum(l[...,0],8)).astype('f4'); hp=(cv2.GaussianBlur(gg,(0,0),.8)-cv2.GaussianBlur(gg,(0,0),4)).clip(-.3,.3); gx=cv2.Sobel(hp,cv2.CV_32F,1,0)/4; gy=cv2.Sobel(hp,cv2.CV_32F,0,1)/4; n=np.dstack([-gx*1.5,gy*1.5,np.ones_like(gx)]); n/=np.linalg.norm(n,axis=2,keepdims=True); nr_=(n[...,::-1]*.5+.5)*255
np.savez('/home/user/adam/man/boot.npz',V=VV[vi],N=NN[vi],uv=UU[L.ravel()][a],F=inv.reshape(-1,3),col=en(im2,1024),nrm=en(nr_,1024),vi=vi); print('triangles',len(T_))

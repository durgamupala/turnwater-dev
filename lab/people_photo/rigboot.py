# rigboot.py : the photo-sculpted boot, set flat on the ground, one mirrored for the other foot, on the foot and toe bones
import io,numpy as np; from glb import read; from PIL import Image; from scipy.spatial.transform import Rotation as Rt
exec(open('riglegs.py').read().split("V,N,uv,F,g=read")[0]); Bd=np.load('trousers.npz')['Bind']; J=lambda n,s:Bd[ix[n+'_'+s]][:3,3].copy()
V,N,uv,F,g=read('../agole/engines/out/boot_px.glb'); T=np.eye(3)
for _ in range(12):
    X=V@T.T; lo=X[X[:,1]<X[:,1].min()+.22*np.ptp(X[:,1])]; z=lo[:,2]; a,b=np.percentile(z,[4,96]); h=lo[z<a+.2*(b-a)]; t=lo[(z>b-.38*(b-a))&(z<b-.12*(b-a))]
    m=lambda q:np.array([(q[:,0].min()+q[:,0].max())/2,np.percentile(q[:,1],.5),q[:,2].mean()]); d=m(t)-m(h); yaw=np.arctan2(d[0],d[2]); pit=np.arctan2(d[1],d[2]); c=np.median(h[:,0]); rl=h[h[:,1]<h[:,1].min()+.05]; k=np.polyfit(rl[:,0],rl[:,1],1)[0] if len(rl)>30 else 0
    T=Rt.from_euler('y',-yaw).as_matrix()@Rt.from_euler('x',pit).as_matrix()@Rt.from_euler('z',-.3*np.clip(k,-.2,.2)).as_matrix()@T
print('left over yaw pitch',np.degrees([yaw,pit]).round(2)); X=V@T.T; M=N@T.T; s=.292/np.ptp(X[:,2]); X*=s; X[:,1]-=np.percentile(X[:,1],.05); bot=X[X[:,1]<.05]; X[:,2]-=bot[:,2].min(); hl=X[(X[:,1]<.05)&(X[:,2]<.07)]; X[:,0]-=(hl[:,0].min()+hl[:,0].max())/2; print('size',np.ptp(X,0).round(3)); ff=F[(X[F][:,:,1]<.175).all(1)]
out=[]; O=0; P_=[]
for s_ in 'lr':
    m=1 if s_=='l' else -1; A=J('foot',s_); f=nrm(np.array([.03*m,0,.13])); Q=np.stack([np.cross([0,1,0],f),[0,1,0],f],1); Y=(X*[m,1,1]-[0,0,.062])@Q.T+[A[0],0,A[2]]; n=(M*[m,1,1])@Q.T; z=X[:,2]; b=ss(z,.17,.215); W=np.zeros((len(X),len(nm))); W[:,ix['ball_'+s_]]=b; W[:,ix['foot_'+s_]]=1-b; P_.append((Y,n,uv,ff if m==1 else ff[:,::-1],W))
V=np.concatenate([p[0] for p in P_]);N=np.concatenate([p[1] for p in P_]);U=np.concatenate([p[2] for p in P_]);F=np.concatenate([P_[0][3],P_[1][3]+len(X)]);W=np.concatenate([p[4] for p in P_])
C=np.asarray(Image.open(io.BytesIO(g['col'])).convert('RGB'),'f4'); l=C.mean(2,keepdims=True); C=(l+(C-l)*.8)*.72; C=np.where(l>150,l*0+48,C); o=io.BytesIO(); Image.fromarray(C.clip(0,255).astype('u1')).save(o,'PNG',compress_level=1); g['col']=o.getvalue()
u,i=np.unique(F,return_inverse=True); i4=np.argsort(-W,1)[:,:4]; np.savez('boots.npz',V=V[u],N=N[u],uv=U[u],F=i.reshape(-1,3),J=i4[u],W=np.take_along_axis(W,i4,1)[u],Bind=Bd,**{k:np.frombuffer(v,'u1') for k,v in g.items()}); print('boots',len(F))
T_=np.load('trousers.npz')['V']; 
for y in(.05,.08,.12,.16):
    q=T_[(abs(T_[:,1]-y)<.01)&(T_[:,0]>0)]; b=V[(abs(V[:,1]-y)<.01)&(V[:,0]>0)]; print(y,'trouser',q.min(0).round(3)[[0,2]],q.max(0).round(3)[[0,2]],'boot',b.min(0).round(3)[[0,2]],b.max(0).round(3)[[0,2]]) if len(q) and len(b) else 0

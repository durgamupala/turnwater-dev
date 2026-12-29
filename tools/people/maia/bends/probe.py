import torch,numpy as np
torch.set_num_threads(4); m=torch.jit.load('mhr_model_lod1.pt').eval(); I=torch.zeros(1,45);E=torch.zeros(1,72)
def f(p,c=True):
    with torch.no_grad(): v,s=m(I,p,E,c)
    return v[0].numpy(),s[0].numpy()
z=torch.zeros(1,204); v0,s0=f(z); par=m.character_torch.skeleton.joint_parents.numpy() if hasattr(m.character_torch,'skeleton') else None
print('bbox',v0.min(0),v0.max(0)); 
from scipy.spatial.transform import Rotation as R
for i in range(136):
    p=z.clone(); p[0,i]=.5; v,s=f(p); q=R.from_quat(s[:,3:7])*R.from_quat(s0[:,3:7]).inv(); a=np.linalg.norm(q.as_rotvec(),axis=1); dp=np.linalg.norm(s[:,:3]-s0[:,:3],axis=1); j=np.where(a>.02)[0]; 
    if len(j): k=j[0]; print(i,'rot joint',k,'par',par[k],'at',s0[k,:3].round(1),'axis',(q[k].as_rotvec()/.5).round(2),'n',len(j))
    else: print(i,'moves',np.where(dp>.01)[0][:6],dp.max().round(2))
np.savez('rest.npz',v=v0,s=s0,par=par,f=m.character_torch.mesh.faces.numpy())

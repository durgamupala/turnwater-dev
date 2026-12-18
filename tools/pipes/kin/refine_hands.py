"""Refine a SOMA scan fit with hand targets found on the scan (lateral extremes at hand height)."""
import sys, time, numpy as np, torch, trimesh
from soma import SOMALayer
scan_p, fit_p, out_p = sys.argv[1:4]; iters=int(sys.argv[4]) if len(sys.argv)>4 else 200
torch.manual_seed(1)
m=trimesh.load(scan_p, process=False, force='mesh')
S=np.asarray(m.vertices,float); S=np.stack([S[:,0],S[:,2],-S[:,1]],1)
pts,_=trimesh.sample.sample_surface(trimesh.Trimesh(S,m.faces,process=False), 8000, seed=0)
P=torch.tensor(pts,dtype=torch.float32)
H=pts[:,1].max()-pts[:,1].min(); y0=pts[:,1].min()
band=pts[(pts[:,1]>y0+0.40*H)&(pts[:,1]<y0+0.52*H)]
cx=np.median(band[:,0])
tl=band[band[:,0]<cx]; tr_=band[band[:,0]>cx]
targets=[tl[np.argsort(tl[:,0])[:40]].mean(0), tr_[np.argsort(-tr_[:,0])[:40]].mean(0)]
print("hand targets", np.round(targets,3))
f=np.load(fit_p)
L=SOMALayer(identity_model_type="mhr", device="cpu"); names=list(L.public_joint_names); J=lambda n: names.index(n)-1
pz=torch.tensor(f['pose']).clone(); init=pz.clone()
# restart arms hanging straight down by the sides
for s,sg in [("Left",-1),("Right",1)]:
    pz[0,J(s+"Arm")]=torch.tensor([0,0,1.3*sg]); pz[0,J(s+"ForeArm")]=0; pz[0,J(s+"Hand")]=0
pz.requires_grad_(True)
idc=torch.tensor(f['idc'],requires_grad=True); sc=torch.tensor(f['sc'],requires_grad=True)
tr=torch.tensor(f['tr'],requires_grad=True); ctr=torch.tensor(f['ctr'])
armj=[J(s+k) for s in ("Left","Right") for k in ("Shoulder","Arm","ForeArm","Hand")]
mask=torch.zeros(77,1); mask[armj]=1; mask[0]=1
T=torch.tensor(np.array(targets),dtype=torch.float32)
def place(V,Jt):
    lo=V.min(0).values.detach(); mid=V.mean(0).detach(); off=-torch.stack([mid[0],lo[1],mid[2]])+ctr[0]+tr[0]
    return V+off, Jt+off
opt=torch.optim.Adam([pz,tr,idc,sc],lr=0.01); t0=time.time()
for i in range(iters):
    o=L(pz*mask+init*(1-mask) if i<iters//2 else pz, idc, scale_params=sc)
    V,Jt=place(o.vertices[0], o.joints[0])
    hands=torch.stack([Jt[J("LeftHand")],Jt[J("RightHand")]])
    dh=torch.cdist(hands,T); hand_loss=torch.minimum(dh[0,0]+dh[1,1], dh[0,1]+dh[1,0])
    idx=torch.randperm(V.shape[0])[:7000]; d=torch.cdist(V[idx],P)
    loss=d.min(1).values.mean()+d.min(0).values.mean()+0.5*hand_loss+1e-3*((pz-init)**2).sum()+1e-3*(idc**2).sum()+1e-2*(sc**2).sum()
    opt.zero_grad(); loss.backward(); opt.step()
    if i%50==0: print(i, round(float(loss),4), "hands", round(float(hand_loss),3), round(time.time()-t0),"s",flush=True)
np.savez(out_p, pose=pz.detach().numpy(), idc=idc.detach().numpy(), sc=sc.detach().numpy(), tr=tr.detach().numpy(), ctr=ctr.numpy(), loss=float(loss))
print("done", float(loss), float(hand_loss))

"""Fit SOMA skeleton + MHR identity to a real scan so the scan person lives on the
shared skeleton. Usage: fit_scan_soma.py SCAN.obj OUT.npz [iters]"""
import sys, time, numpy as np, torch, trimesh
from soma import SOMALayer
torch.manual_seed(0)
scan_p, out_p = sys.argv[1], sys.argv[2]; iters=int(sys.argv[3]) if len(sys.argv)>3 else 300
m=trimesh.load(scan_p, process=False, force='mesh')
S=np.asarray(m.vertices,float); S=np.stack([S[:,0],S[:,2],-S[:,1]],1)   # z-up -> y-up
pts,_=trimesh.sample.sample_surface(trimesh.Trimesh(S,m.faces,process=False), 8000, seed=0)
P=torch.tensor(pts,dtype=torch.float32)
L=SOMALayer(identity_model_type="mhr", device="cpu")
names=list(L.public_joint_names); J=lambda n: names.index(n)-1
init=torch.zeros(1,77,3)
init[0,J("LeftArm"),2]=-1.25; init[0,J("RightArm"),2]=1.25
# per-joint prior weight (relative to init): neck/head stiff, fingers frozen
w=torch.full((77,),1e-3)
for n in ["Neck1","Neck2","Head","Jaw","LeftEye","RightEye"]: w[J(n)]=5e-2
for n in ["Spine1","Spine2","Chest"]: w[J(n)]=1e-2
frozen=torch.zeros(77,1)
for n in names[1:]:
    if "Hand" in n and n not in ("LeftHand","RightHand") or n in ("Jaw","LeftEye","RightEye") or n.endswith("End"): frozen[J(n)]=1
w[0]=0
idc=torch.zeros(1,45,requires_grad=True); sc=torch.zeros(1,68,requires_grad=True)
ctr=torch.tensor([[float(pts[:,0].mean()), float(pts[:,1].min()), float(pts[:,2].mean())]])
def place(V, tr):
    lo=V.min(0).values.detach(); mid=V.mean(0).detach()
    return V - torch.stack([mid[0],lo[1],mid[2]]) + ctr[0] + tr[0]
def chamfer(V, P, sub=7000, w_b2s=1.0, w_s2b=1.0):
    idx=torch.randperm(V.shape[0])[:sub]; d=torch.cdist(V[idx],P)
    return w_b2s*d.min(1).values.mean()+w_s2b*d.min(0).values.mean()
def stage(pz, tr, steps, lr, free, log):
    params=[pz,tr]+([idc,sc] if free else [])
    opt=torch.optim.Adam(params, lr=lr)
    for i in range(steps):
        pp=init+(pz-init)*(1-frozen)
        V=place(L(pp, idc, scale_params=sc).vertices[0], tr)
        loss=chamfer(V,P)+(w[:,None]*(pz[0]-init[0])**2).sum()
        if free: loss=loss+1e-3*(idc**2).sum()+1e-2*(sc**2).sum()
        opt.zero_grad(); loss.backward(); opt.step()
        if log and i%50==0: print(i, round(float(loss),4), round(time.time()-t0),"s", flush=True)
    return float(loss)
t0=time.time(); best=None
for yaw in [0.0, np.pi]:
    pz=init.clone(); pz[0,0,1]=yaw; pz.requires_grad_(True); tr=torch.zeros(1,3,requires_grad=True)
    l=stage(pz,tr,60,0.03,False,False); print("yaw",round(yaw,2),round(l,4),flush=True)
    if best is None or l<best[0]: best=(l,pz,tr)
_,pz,tr=best
stage(pz,tr,iters//2,0.015,False,True)
l=stage(pz,tr,iters-iters//2,0.01,True,True)
pp=(init+(pz-init)*(1-frozen)).detach()
np.savez(out_p, pose=pp.numpy(), idc=idc.detach().numpy(), sc=sc.detach().numpy(), tr=tr.detach().numpy(),
         ctr=ctr.numpy(), loss=l)
print("done", l, round(time.time()-t0),"s")

import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import torch, numpy as np
from soma import SOMALayer
from raster import render
from PIL import Image
torch.manual_seed(3)
L={k:SOMALayer(identity_model_type=k, device="cpu") for k in ["mhr","anny"]}
names=list(L["mhr"].public_joint_names)
def J(n): return names.index(n)-1
cast=[("mhr",torch.zeros(1,45),"MHR adult avg"),
      ("mhr",torch.randn(1,45)*1.2,"MHR id A"),
      ("mhr",torch.randn(1,45)*1.2,"MHR id B"),
      ("anny",torch.tensor([[0.0,0.12,0.5,0.5,0.5,0.5]]),"Anny child"),
      ("anny",torch.tensor([[1.0,0.33,0.5,0.4,0.6,0.5]]),"Anny teen"),
      ("anny",torch.tensor([[0.0,0.95,0.3,0.8,0.4,0.5]]),"Anny elder")]
def pose(kind):
    p=torch.zeros(1,77,3)
    if kind=="stride":
        p[0,J("LeftLeg")]=torch.tensor([-0.5,0,0]); p[0,J("RightLeg")]=torch.tensor([0.4,0,0])
        p[0,J("RightShin")]=torch.tensor([0.6,0,0])
        p[0,J("LeftArm")]=torch.tensor([0.5,0,0]); p[0,J("RightArm")]=torch.tensor([-0.5,0,0])
        p[0,J("LeftForeArm")]=torch.tensor([0,0,0.4])
    return p
rows=[]
for kind,yaw in [("rest",0.0),("stride",np.pi/2)]:
    tiles=[]
    for idm,c,lab in cast:
        b=L[idm]
        sc=None
        if idm=="mhr": sc=torch.zeros(1,68)
        o=b(pose(kind), c, scale_params=sc)
        V=o.vertices[0].detach().numpy(); F=np.asarray(b.faces)
        if kind=="rest": print(lab, "height", round(float(V[:,1].max()-V[:,1].min()),3), V.shape)
        tiles.append((V,F,lab))
    allV=np.concatenate([t[0] for t in tiles]); 
    lo=np.array([-1.0,allV[:,1].min(),-1]); hi=np.array([1.0,allV[:,1].max(),1])
    imgs=[render(V,F,W=260,H=520,cam_yaw=yaw,bbox=(lo,hi)) for V,F,_ in tiles]
    rows.append(np.concatenate(imgs,1))
Image.fromarray(np.concatenate(rows,0)).save(sys.argv[1] if len(sys.argv)>1 else "lineup.png")

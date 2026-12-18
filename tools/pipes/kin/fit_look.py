import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, trimesh
from soma import SOMALayer
from raster import render
from PIL import Image
f=np.load(sys.argv[1]); L=SOMALayer(identity_model_type="mhr", device="cpu")
o=L(torch.tensor(f['pose']), torch.tensor(f['idc']), scale_params=torch.tensor(f['sc']))
V=o.vertices[0].detach().numpy(); V0=V.copy()
V=V-np.array([V0[:,0].mean(),V0[:,1].min(),V0[:,2].mean()])+f['ctr'][0]+f['tr'][0]
m=trimesh.load(sys.argv[2],process=False,force='mesh'); S=np.asarray(m.vertices); S=np.stack([S[:,0],S[:,2],-S[:,1]],1)
lo=np.minimum(V.min(0),S.min(0)); hi=np.maximum(V.max(0),S.max(0))
row=[]
for yaw in [0,np.pi/2,np.pi]:
    row.append(render(S,m.faces,300,560,yaw,(0.55,0.6,0.75),(lo,hi)))
    row.append(render(V,np.asarray(L.faces),300,560,yaw,(0.78,0.66,0.58),(lo,hi)))
Image.fromarray(np.concatenate(row,1)).save(sys.argv[3])

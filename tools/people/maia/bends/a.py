import torch,numpy as np,trimesh,time
torch.set_num_threads(4); t=time.time(); m=torch.jit.load('mhr_model_lod1.pt',map_location='cpu').eval(); print('load',time.time()-t)
print(m.code[:3000]); print([ (n,tuple(b.shape)) for n,b in m.named_buffers()][:60])
b=trimesh.load('base_body_lod1.obj',maintain_order=True,process=False); print(b.vertices.shape,b.faces.shape)

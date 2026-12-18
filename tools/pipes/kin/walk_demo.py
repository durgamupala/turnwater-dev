import sys; import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import numpy as np, torch, trimesh, time
from soma import SOMALayer
from splat import render
from wrap import bind, deform
from PIL import Image
Image.MAX_IMAGE_PIXELS=None
f=np.load(sys.argv[1]); scan=sys.argv[2]; tex=sys.argv[3]; out=sys.argv[4]
L=SOMALayer(identity_model_type="mhr", device="cpu"); names=list(L.public_joint_names); J=lambda n: names.index(n)-1
Fb=np.asarray(L.faces); idc=torch.tensor(f['idc']); sc=torch.tensor(f['sc'])
body=lambda p: L(torch.tensor(p,dtype=torch.float32),idc,scale_params=sc).vertices[0].detach().numpy()
pfit=f['pose'].copy(); V0=body(pfit)
off=-np.array([V0[:,0].mean(),V0[:,1].min(),V0[:,2].mean()])+f['ctr'][0]+f['tr'][0]
m=trimesh.load(scan,process=False,force='mesh'); S=np.asarray(m.vertices); S=np.stack([S[:,0],S[:,2],-S[:,1]],1); Fs=np.asarray(m.faces)
T=Image.open(tex).convert('RGB'); T=np.asarray(T.resize((4096,4096)))/255.0
uv=np.asarray(m.visual.uv); px=np.clip((uv[:,0]*4095).astype(int),0,4095); py=np.clip(((1-uv[:,1])*4095).astype(int),0,4095)
C=T[py,px]
b=bind(V0+off,Fb,S,Fs)
base=pfit.copy()
for s,sg in [("Left",-1),("Right",1)]:
    base[0,J(s+"Leg")]=0; base[0,J(s+"Shin")]=0; base[0,J(s+"Foot")]=0
    base[0,J(s+"Arm")]=[0,0,1.3*sg]; base[0,J(s+"ForeArm")]=[0,0.0,0]
frames=[]
N=6
for k in range(N):
    ph=2*np.pi*k/N; p=base.copy(); sw=0.45*np.sin(ph)
    p[0,J("LeftLeg"),0]-=sw; p[0,J("RightLeg"),0]+=sw
    p[0,J("LeftShin"),0]+=0.7*max(0,np.sin(ph+np.pi/2)); p[0,J("RightShin"),0]+=0.7*max(0,np.sin(ph-np.pi/2))
    p[0,J("LeftArm"),0]+=0.35*np.sin(ph); p[0,J("RightArm"),0]-=0.35*np.sin(ph)
    p[0,J("LeftForeArm"),2]-=0.25; p[0,J("RightForeArm"),2]+=0.25
    Vb=body(p); Vb=Vb-np.array([0,Vb[:,1].min(),0])+np.array([off[0],(V0+off)[:,1].min(),off[2]])
    frames.append(deform(b,Vb,Fb))
lo=np.array([-0.55,S[:,1].min()-0.02,-0.55]); hi=np.array([0.55,S[:,1].max()+0.03,0.55])
row1=[render(S,Fs,C,300,560,0.0,(lo,hi)), render(S,Fs,C,300,560,np.pi,(lo,hi))]
row1+= [render(frames[k],Fs,C,300,560,np.pi,(lo,hi)) for k in (1,4)]
row2=[render(Vs,Fs,C,300,560,np.pi/2,(lo,hi)) for Vs in frames[:4]]
Image.fromarray(np.concatenate([np.concatenate(row1,1),np.concatenate(row2,1)],0)).save(out)
np.save(out.replace('.png','_frames.npy'), np.array(frames,dtype=np.float32))

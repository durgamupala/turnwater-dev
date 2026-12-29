import torch,numpy as np
from PIL import Image,ImageDraw
torch.set_num_threads(4); m=torch.jit.load('mhr_model_lod1.pt').eval(); I=torch.zeros(1,45); P=torch.zeros(1,204)
F=m.character_torch.mesh.faces.numpy()
def run(e):
    with torch.no_grad(): return m(I,P,torch.tensor(e[None],dtype=torch.float32))[0][0].numpy()
z=run(np.zeros(72)); print(z.shape,z.min(0),z.max(0)); top=z[:,1].max(); D=[run(np.eye(72)[i])-z for i in range(72)]; D=np.array(D); np.savez('expr.npz',V=z,D=D,F=F)
for i in range(72):
    l=np.linalg.norm(D[i],axis=1); k=l.argmax(); print(i,'max cm %.2f'%l.max(),'at',z[k].round(1),D[i][k].round(2),'n',(l>.1).sum())
keep=(z[F][:,:,1].min(1)>top-26)&(z[F][:,:,2].mean(1)>z[z[:,1]>top-25][:,2].mean()-1)
F2=F[keep]; W,H=230,270
def draw(v):
    im=Image.new('RGB',(W,H),(200,205,210)); d=ImageDraw.Draw(im); n=np.cross(v[F2[:,1]]-v[F2[:,0]],v[F2[:,2]]-v[F2[:,0]]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; s=np.clip(n@np.array([.45,.55,.7]),0,1)*.8+.2; o=np.argsort(v[F2].mean(1)[:,2]); X=W/2+v[:,0]*11; Y=8+(top-v[:,1])*11
    for f in o:
        if n[f,2]<=0: continue
        c=int(235*s[f]); d.polygon([(X[a],Y[a]) for a in F2[f]],fill=(c,int(c*.82),int(c*.72)))
    return im
S=Image.new('RGB',(W*9,H*8))
for i in range(72):
    im=draw(z+D[i]); ImageDraw.Draw(im).text((4,4),str(i),fill=(200,0,0)); S.paste(im,((i%9)*W,(i//9)*H))
S.save('/tmp/vw/expr.jpg',quality=90)

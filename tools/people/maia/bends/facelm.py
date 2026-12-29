import numpy as np; from PIL import Image,ImageDraw,ImageFilter
z=np.load('expr.npz'); V=z['V']/100; F=z['F']; n=np.zeros_like(V); f=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]); [np.add.at(n,F[:,c],f) for c in range(3)]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
top=V[:,1].max(); cx,cy,S=0,top-.125,.32; k=V[F][:,:,1].min(1)>top-.28; F2=F[k]; W=2048
X=((V[:,0]-cx)/S+.5)*W; Y=((cy-V[:,1])/S+.5)*W; s=np.clip(n@np.array([.25,.35,.9]),0,1)*.75+.25; im=Image.new('RGB',(W,W),(205,210,215)); d=ImageDraw.Draw(im); fn=np.cross(V[F2[:,1]]-V[F2[:,0]],V[F2[:,2]]-V[F2[:,0]])[:,2]
for a in F2[np.argsort(V[F2].mean(1)[:,2])]:
    c=int(225*s[a].mean()); d.polygon([(X[i],Y[i]) for i in a],fill=(c,int(c*.8),int(c*.7)))
im.resize((1024,1024),Image.LANCZOS).save('/tmp/mhrm/front.png'); np.savez('/tmp/mhrm/geo.npz',V=V,F=F[V[F][:,:,1].min(1)>top-.30]); print(cx,cy,S)

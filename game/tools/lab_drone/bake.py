import numpy as np,cv2,json,struct
from scipy import ndimage as nd
T='/tmp/lab/out/f_drone/tmp/';O='/tmp/lab/f_drone/game/public/lab/drone/'
S=470.;X0=12.;Z0=440.;NR=156.;NX,NZ=-4.,340.   # photo square: size, world centre (image right=+x, down=+z); near patch size, centre
im=cv2.imread(T+'src16.png');N=im.shape[0];chm=np.load(T+'chm.npy');M=chm.shape[0]
# modern things out: wrapped bales (top left), house drive (bottom left): cover with ground from the same field, feathered
def clone(x,y,w,h,dx,dy):
    k=N/1200;x,y,w,h,dx,dy=[int(v*k) for v in (x,y,w,h,dx,dy)];m=np.zeros((h,w),'f4');m[40:-40,40:-40]=1;m=cv2.GaussianBlur(m,(0,0),16)[...,None];im[y:y+h,x:x+w]=(im[y:y+h,x:x+w]*(1-m)+im[y+dy:y+dy+h,x+dx:x+dx+w]*m).astype('u1')
clone(55,235,125,65,75,75);clone(0,870,62,150,90,-95)
L=(im[...,::-1]/255.).astype('f4');L=np.where(L<=.04045,L/12.92,((L+.055)/1.055)**2.4).astype('f4')
bp=np.percentile(L[::7,::7],.3,axis=(0,1));print('black',bp);L=np.maximum(L-.047,0)*np.array([1.0,.93,1.0],'f4')
Y=(L@np.array([.2126,.7152,.0722],'f4'))[...,None];L=np.maximum(Y+(L-Y)*1.22,0)*np.array([1.05,1.0,.90],'f4')*.78
# foot of hedges and trees is in shade
sh=cv2.resize(nd.gaussian_filter((chm>1.5).astype('f4'),3),(N,N));L*=(1-.45*sh)[...,None]
print('mean albedo',L.mean((0,1)),'stubble',L[4300:4700,4000:4600].mean((0,1)),'green',L[2000:2500,1000:2000].mean((0,1)),'pasture',L[1500:2000,3600:4600].mean((0,1)))
def enc(l):l=np.clip(l,0,1);return np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)
def save(l,n,f):
    l=cv2.resize(l,(n,n),interpolation=cv2.INTER_AREA) if l.shape[0]!=n else l;e=enc(l);b=cv2.GaussianBlur(e,(0,0),1.2);e=np.clip(e+(e-b)*.55,0,1);cv2.imwrite(f,(e[...,::-1]*255+.5).astype('u1'));return e
save(L,3072,T+'wide.png')
px=lambda x,z:(((x-X0)/S+.5)*N,((z-Z0)/S+.5)*N);a,b=px(NX-NR/2,NZ-NR/2);a,b=int(round(a)),int(round(b));w=int(round(NR/S*N));print('near',a,b,w);near=save(L[b:b+w,a:a+w],2048,T+'near.png')
# relief: slopes of the real ground (x and z), as a small map
dem=np.load(T+'dem16.npy').astype('f4');d=nd.gaussian_filter(dem,2.);gz,gx=np.gradient(d,S/dem.shape[0]);big=np.stack([np.clip(gx*2+.5,0,1),np.clip(gz*2+.5,0,1),cv2.resize(np.clip(nd.gaussian_filter(chm,1)/16,0,1),dem.shape[::-1])],-1)
cv2.imwrite(O+'relief.webp',(cv2.resize(big,(512,512),interpolation=cv2.INTER_AREA)[...,::-1]*255).astype('u1'),[cv2.IMWRITE_WEBP_QUALITY,90]);print('slope max',np.abs(gx).max(),np.abs(gz).max())
# plants where the photo and the lidar say: kind 0 bare tree, 1 bramble, 2 tuft
arena=lambda x,z:abs(x)<62 and 258<z<436
rng=np.random.default_rng(3);P=[];Ls=cv2.resize(L,(M,M),interpolation=cv2.INTER_AREA);taken=np.zeros((M,M),bool);w=lambda c,r:(X0+((c+.5)/M-.5)*S,Z0+((r+.5)/M-.5)*S)
ys,xs=np.nonzero(chm>1.0);o=np.argsort(-chm[ys,xs]+rng.random(len(ys))*3)
for i in o:
    r,c=ys[i],xs[i];h=float(chm[r,c])
    if taken[r,c]:continue
    x,z=w(c,r);A=arena(x,z);R=int(max(1.1,(.20*h if not A else .9))*M/S);yy,xx=np.ogrid[:M,:M];y0,y1,x0,x1=max(0,r-R),r+R+1,max(0,c-R),c+R+1;taken[y0:y1,x0:x1]|=((yy[y0:y1]-r)**2+(xx[:,x0:x1]-c)**2<=R*R)
    col=Ls[r,c]/(1-.45*min(1,sh[int((r+.5)*N/M),int((c+.5)*N/M)]))
    if A:P.append((1,x,z,.7+.12*min(h,6)*rng.uniform(.6,1.2),*col))
    else:
        if h>3:P.append((0,x,z,h*rng.uniform(.95,1.1),*col))
        P.append((1,x+rng.uniform(-1,1),z+rng.uniform(-1,1),min(h,1.6+rng.random()*1.2),*col))
nt=len(P);tr=sum(p[0]==0 for p in P)
nl=cv2.resize(L[b:b+w_ if (w_:=int(round(NR/S*N))) else 0,a:a+w_],(1024,1024),interpolation=cv2.INTER_AREA);l=nl.mean(2);hp=cv2.GaussianBlur(l,(0,0),1.2)-cv2.GaussianBlur(l,(0,0),9);g=nl[...,1]-nl[...,0];loc=cv2.GaussianBlur(l,(0,0),9)
cand=(hp<-.022)&(hp==nd.minimum_filter(hp,7))&(loc>.12);yy,xx=np.nonzero(cand);s=np.argsort(hp[yy,xx])[:3200];print('tufts found',cand.sum())
for i in s:
    x,z=NX+((xx[i]+.5)/1024-.5)*NR,NZ+((yy[i]+.5)/1024-.5)*NR;P.append((2,x,z,float(np.clip(-hp[yy[i],xx[i]]*7,.18,.6)),*nl[yy[i],xx[i]]))
P=np.array(P,'<f4');P[:,4:7]=np.clip(P[:,4:7],0,1);P.tofile(O+'plants.bin');print('plants',len(P),'trees',tr,'bramble',nt-tr)

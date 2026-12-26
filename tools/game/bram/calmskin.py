"""The packed picture of Bram's body holds blotches: its packing kept only a few colours, and evenSkin() in bram.ts makes them stronger.
Skin and linen get one even colour each (their light and dark, creases and folds stay). in: dump of the glb, body.png; out: body_calm.png"""
import sys,json,numpy as np,cv2
from geo import comp
f,src,out=sys.argv[1:4];g=json.load(open(f))['body0'];im=cv2.imread(src);S=im.shape[0]
o=dict(p=np.array(g['p']).reshape(-1,3),i=np.array(g['i']).reshape(-1,3));comp(o);u=np.array(g['u']).reshape(-1,2)*S-.5;cx=o['c'][o['i'][:,0]];lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,0,None)**(1/2.4)-.055)
def mask(T):
  m=np.zeros((S,S),np.uint8)
  for t in T: cv2.fillConvexPoly(m,np.round(u[t]*16).astype(np.int32),255,shift=4)
  return cv2.dilate(m,np.ones((7,7),np.uint8))>0
def pick(T,test):
  c=lin(im[...,::-1]/255.);q=np.clip(u[T].mean(1).round().astype(int),0,S-1);return T[test(c[q[:,1],q[:,0]])]
skin=[];linen=[]
for c in np.unique(cx):
  T=o['i'][cx==c];q=o['p'][np.unique(T)]
  if len(T)>3000 and np.abs(q[:,0]).min()>.5: skin.append(T)                                   # hands and forearms
  elif np.abs(q[:,0]).max()<.21 and q[:,1].min()>.38 and q[:,1].max()>.74 and len(T)>300: skin.append(T) # neck
  elif np.abs(q[:,0]).max()>.55 and len(T)>2000: linen.append(T)
isl=lambda c:(c[:,0]/np.maximum(c[:,2],.002)<2.6)&(c[:,0]>.22)
A=mask(np.concatenate(skin));B=mask(pick(np.concatenate(linen),isl))&~A;print('skin',A.mean(),'linen',B.mean())
L=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def soft(x,m,s): k=m.astype(np.float32);return cv2.GaussianBlur(x*k,(0,0),s)/np.maximum(cv2.GaussianBlur(k,(0,0),s),1e-3)
for m,s,b in ((A,26,1.6),(B,26,1.2)):
  for k in (1,2): L[...,k]=np.where(m,soft(L[...,k],m,s)*.5+L[...,k][m].mean()*.5,L[...,k])
  l=cv2.bilateralFilter(L[...,0],7,5,b*2);L[...,0]=np.where(m,l,L[...,0])
# hands a little less orange than his neck, which meets the face
H=mask(np.concatenate([T for T in skin if np.abs(o['p'][T]).max()>.5 and np.abs(o['p'][T][...,0]).min()>.5]));L[...,2]=np.where(H,L[...,2]*.945,L[...,2]);L[...,0]=np.where(H,L[...,0]*.955,L[...,0])
R=lin(np.clip(cv2.cvtColor(L,cv2.COLOR_LAB2RGB),0,1));r1,r2=R[...,0]/np.maximum(R[...,2],.002),R[...,0]/np.maximum(R[...,1],.002);print('skin red to blue',np.percentile(r1[A],[2,50,98]).round(2),'red to green',np.percentile(r2[A],[2,50,98]).round(2),'(evenSkin is whole from 2.7 and 2.05)')
# all skin clearly on the skin side of evenSkin
R[...,2]=np.where(A,np.minimum(R[...,2],R[...,0]/2.85),R[...,2]);R[...,1]=np.where(A,np.minimum(R[...,1],R[...,0]/2.14),R[...,1]);O=np.clip(srgb(R)*255+.5,0,255).astype(np.uint8)[...,::-1];O=np.where((A|B)[...,None],O,im);cv2.imwrite(out,O)

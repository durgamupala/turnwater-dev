"""One skin for Bram: neck, forearms and hands get the colour of his (neutral) face, straight in the picture. bram.ts no longer recolours skin in the shader:
that step knew skin by how orange it was, and on the neutral picture it switched on and off in blotches.
in: dump.mjs json, old body picture (all skin orange enough for the old step), new face picture; out: body_merged 1024 png"""
import sys,json,os,numpy as np,cv2
from geo import comp
f,src,face,out=sys.argv[1:5];G=json.load(open(f));g=G['body0'];im=cv2.imread(src);S=im.shape[0]
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,0,None)**(1/2.4)-.055)
o=dict(p=np.array(g['p']).reshape(-1,3),i=np.array(g['i']).reshape(-1,3));comp(o);u=np.array(g['u']).reshape(-1,2)*S-.5;cx=o['c'][o['i'][:,0]]
def mask(T,S,u,d):
  m=np.zeros((S,S),np.uint8)
  for t in T: cv2.fillConvexPoly(m,np.round(u[t]*16).astype(np.int32),255,shift=4)
  return cv2.dilate(m,np.ones((d,d),np.uint8))>0
arm=[];neck=[]
for c in np.unique(cx):
  T=o['i'][cx==c];q=o['p'][np.unique(T)]
  if len(T)>3000 and np.abs(q[:,0]).min()>.5: arm.append(T)
  elif np.abs(q[:,0]).max()<.21 and q[:,1].min()>.38 and q[:,1].max()>.74 and len(T)>300: neck.append(T)
A,N=mask(np.concatenate(arm),S,u,9),mask(np.concatenate(neck),S,u,9);print('arms',A.mean().round(4),'neck',N.mean().round(4))
# his face's colour: the skin just above the neck
h=G['head0'];hp=np.array(h['p']).reshape(-1,3);hi=np.array(h['i']).reshape(-1,3);hu=np.array(h['u']).reshape(-1,2);F=cv2.imread(face);hu=hu*F.shape[0]-.5
y=hp[hi][...,1].mean(1);lo=np.percentile(y,1);FM=mask(hi[(y<lo+.05)],F.shape[0],hu,1);FL=cv2.cvtColor(F.astype(np.float32)/255,cv2.COLOR_BGR2LAB);hue=np.degrees(np.arctan2(FL[...,2],FL[...,1]));C=np.hypot(FL[...,1],FL[...,2]);FM&=(C>7)&(hue>15)&(hue<85)&(FL[...,0]>25)
t=np.median(FL[FM],0);print('face below',t.round(1),'texels',FM.sum())
R=lin(im[...,::-1]/255.)*np.array([1.489,1.762,1.891]);L=cv2.cvtColor(np.clip(srgb(R),0,1).astype(np.float32),cv2.COLOR_RGB2LAB)
O=cv2.cvtColor(im.astype(np.float32)/255,cv2.COLOR_BGR2LAB)
def soft(x,m,s): k=m.astype(np.float32);return cv2.GaussianBlur(x*k,(0,0),s)/np.maximum(cv2.GaussianBlur(k,(0,0),s),1e-3)
for n,m in (('arms',A&~N),('neck',N)):
  Lm=L[...,0][m];print(n,'was',np.median(L[m],0).round(1),'spread of a, b',L[...,1][m].std().round(2),L[...,2][m].std().round(2));l=cv2.bilateralFilter(L[...,0],7,5,3)
  if n=='neck': l=soft(np.clip(l,np.median(Lm)-4,np.median(Lm)+5),m,12)   # dark blocks were painted on his throat; the light in the room makes the shade there
  k=t[0]/np.median(Lm) if n=='neck' else 1.
  O[...,0]=np.where(m,l*k**.6,O[...,0]);K=np.clip(l/np.median(Lm),.6,1.25)
  for c in (1,2): v=soft(L[...,c],m,5);v=np.clip((v-np.median(v[m]))*.25,-1.2,1.2);O[...,c]=np.where(m,(t[c]+v)*K**.5,O[...,c])
r=np.clip(cv2.cvtColor(O,cv2.COLOR_LAB2BGR),0,1)*255;r=np.where((A|N)[...,None],r,im);cv2.imwrite(out,cv2.resize(np.clip(r+.5,0,255).astype(np.uint8),(1024,1024),interpolation=cv2.INTER_AREA))
# the rims round each piece of the face picture kept the old orange (thin threads along the seams): they take the skin just inside
if len(sys.argv)>5:
  from scipy.ndimage import distance_transform_edt as edt
  s=F.shape[0];inn=mask(hi,s,hu,1);core=cv2.erode(inn.astype(np.uint8),np.ones((3,3)))>0;other=np.zeros_like(inn)
  for k,q in G.items():
    if k[:4] in('tach','hair') and len(q['u'] or [])>9: other|=mask(np.array(q['i']).reshape(-1,3),s,np.array(q['u']).reshape(-1,2)*s-.5,3)
  dist,(yy,xx)=edt(~core,return_indices=True);r=(dist>0)&(dist<9)&~other;N2=FL[yy,xx];sk=(N2[...,2]>5)&(N2[...,1]>4);r&=sk;print('rim',r.sum());O=F.copy();O[r]=F[yy[r],xx[r]];cv2.imwrite(sys.argv[5],O)

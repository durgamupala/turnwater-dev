# python3 face.py WORK : old Tove's face picture (WORK/head.png, as it is in tove_r5.glb) with lips that have the colour of lips, and without the bright painted rims round mouth and nose that read as cracks in the street's light -> WORK/face.png
import sys,cv2,numpy as np
W=sys.argv[1];I=cv2.imread(W+'/head.png',-1);im=I[...,:3].astype(np.float32);S=im.shape[0]/1024;y,x=np.mgrid[:I.shape[0],:I.shape[1]]/S
def box(a,b,c,d,f=6):s=lambda t:np.clip(t/f,0,1);return s(x-a)*s(b-x)*s(y-c)*s(d-y)
skin=np.array([134,143,174],np.float32)
face=box(158,364,336,520);L=im.mean(-1);m=(L>95).astype(np.float32);B=cv2.GaussianBlur(L*m,(0,0),13*S)/np.maximum(cv2.GaussianBlur(m,(0,0),13*S),.05);d=L-B
k=np.where(d>0,.72,.25)*face*m;new=(L-d*k)/np.maximum(L,1);im*=new[...,None]
# lips: an upper one with a bow, a fuller lower one; the line between them stays
u=(x-258)/43;mid=461+3.0*(1-u*u)-1.5;top=np.where(np.abs(u)<1,np.sqrt(np.clip(1-u*u,0,1)),0)
up=np.clip((y-(mid-8.5*top*(1-.22*np.exp(-(u/.16)**2))))/2.2,0,1)*np.clip((mid+1-y)/1.5,0,1);lo=np.clip((mid+11.5*top-y)/3,0,1)*np.clip((y-mid)/1.5,0,1);a=np.clip(up+lo,0,1)*(np.abs(u)<1);a=cv2.GaussianBlur(a.astype(np.float32),(0,0),1.2*S)*.62
l=im.mean(-1)/skin.mean();lip=np.array([104,104,158],np.float32);im=im*(1-a[...,None])+(lip*np.clip(l,.4,1.08)[...,None])*a[...,None]
I[...,:3]=np.clip(im,0,255);cv2.imwrite(W+'/face.png',I)

# earback.py : the skin behind the ears, where front and side photos met in flat patches with hard edges: real skin grain, a soft line of hair, no baked rim. Used by barebind.py on colour and relief
import numpy as np,cv2
POLY=[(246,60),(262,20),(286,60),(312,150),(334,250),(346,330),(352,430),(350,520),(338,580),(306,596),(276,572),(256,515),(240,455),(236,380),(240,250),(240,150)]   # in the picture's right half, from (1480,600); mirrored for the other ear
def mask(S=2048):
    k=S/2048; m=np.zeros((S,S),'u1'); p=(np.array(POLY,float)+(1480,600))*k; cv2.fillPoly(m,[p.astype(int)],255); q=(np.array(POLY,float)+(1480,600)+np.array([[0,0]]*4+[[12,4],[18,6],[22,8],[22,10],[16,12],[0,12],[0,10]]+[[0,0]]*5))*k; q[:,0]=S-q[:,0]; cv2.fillPoly(m,[q.astype(int)],255); return m
def soft(S=2048,seed=4):   # full inside, its edge broken up as hair and skin meet; lower down skin meets skin, softly
    yy=np.mgrid[0:S,0:S][0]*2048/S
    m=mask(S); d=cv2.distanceTransform(m,cv2.DIST_L2,5)-cv2.distanceTransform(255-m,cv2.DIST_L2,5); n=np.random.default_rng(seed).normal(size=(S,S)).astype('f4'); n=cv2.GaussianBlur(n,(0,0),sigmaX=5,sigmaY=1.1); n/=n.std(); t=np.clip((d+5+n*2.4*(yy<1130))/(12+16*(yy>1130)),0,1); return (t*t*(3-2*t)).astype('f4')
def colour(im):
    S=im.shape[0]; f=im.astype('f4'); t=soft(S)[...,None]; L=f.mean(2); hard=cv2.dilate(mask(S),np.ones((9,9),'u1'))>0
    good=((L>105)&~hard).astype('f4'); yy,xx=np.mgrid[0:S,0:S]*2048/S; near=((yy>560)&(yy<1330)&((xx>1640)|(xx<408))).astype('f4'); good*=near; b=lambda a,s:cv2.GaussianBlur(a,(0,0),s); skin=b(f*good[...,None],38)/(b(good,38)[...,None]+1e-4)
    src=f[int(1170*S/2048):int(1290*S/2048),int(1800*S/2048):int(1920*S/2048)]; g=src-b(src,7); g=np.block([[[g],[g[:,::-1]]],[[g[::-1]],[g[::-1,::-1]]]]) if 0 else np.concatenate([np.concatenate([g,g[:,::-1]],1),np.concatenate([g[::-1],g[::-1,::-1]],1)],0); r=S//g.shape[0]+1; g=np.tile(g,(r,r,1))[:S,:S]
    out=f*(1-t)+(skin*.93+g)*t; return out.clip(0,255).astype('u1')
def relief(nm):
    t=soft(nm.shape[0])[...,None]; return (nm*(1-t)+np.array([255,128,128.])*t).clip(0,255).astype('u1')

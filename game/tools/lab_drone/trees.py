# bare trees and brambles seen from the side, drawn twig by twig (no source image): 4 trees + 4 brambles in one 1024x512 atlas; luminance + alpha
import numpy as np,cv2
S=4;W,H=1024,512;A=np.zeros((H*S,W*S),'u1');Lm=np.full((H*S,W*S),110,'u1');rng=np.random.default_rng(11)
def seg(p,q,w,l,box):
    x0,y0,x1,y1=box
    if not(x0<q[0]<x1 and y0<q[1]<y1):return False
    a,b=[tuple(int(v*S*16) for v in t) for t in(p,q)];t=max(1,int(round(w*S)));cv2.line(A,a,b,255,t,cv2.LINE_AA,4);cv2.line(Lm,a,b,int(l),t+2,cv2.LINE_AA,4);return True
def grow(p,ang,ln,w,d,box,sp):
    n=max(2,int(ln/7));
    for i in range(n):
        ang+=rng.normal(0,.10);ang+=(-np.pi/2-ang)*(.05 if d<2 else .02);q=(p[0]+np.cos(ang)*ln/n,p[1]+np.sin(ang)*ln/n)
        if not seg(p,q,max(w,.30),75+110*rng.random()*(.4+.6*(d>2))+20,box):return
        p=q;w*=.94
        if d<7 and rng.random()<sp:grow(p,ang+rng.choice([-1,1])*rng.uniform(.35,.95),ln*rng.uniform(.38,.68),w*.55,d+1,box,sp)
    if d<7 and ln>5:
        for s in(-1,1):grow(p,ang+s*rng.uniform(.15,.55),ln*rng.uniform(.62,.86),w*.66,d+1,box,sp)
for k in range(4):
    x0=k*256;box=(x0+4,4,x0+252,256+3)
    for j in range(1+(k%2)):grow((x0+128+(j*2-1)*9*(k%2),256),-np.pi/2+rng.normal(0,.08)+(j-.5)*.3*(k%2),74,5.6-(k%2)*1.2,0,box,.42)
for k in range(4):
    x0=k*256;box=(x0+3,260,x0+253,511)
    for j in range(95):grow((x0+128+rng.normal(0,46),511),-np.pi/2+rng.normal(0,.45),rng.uniform(26,58),1.5,3,box,.22)
a=cv2.resize(A,(W,H),interpolation=cv2.INTER_AREA);l=cv2.resize(Lm,(W,H),interpolation=cv2.INTER_AREA)
g=(np.arange(H)%256/255.)[:,None];l=np.clip(l*(1.12-.5*g),0,255)
a=np.clip(a.astype('f4')*1.5,0,255);im=np.dstack([l,l,l,a]).astype('u1');cv2.imwrite('/tmp/lab/f_drone/game/public/lab/drone/bare.webp',im,[cv2.IMWRITE_WEBP_QUALITY,88])
v=(255-(255-l*0.6)*(a/255)).astype('u1');cv2.imwrite('/tmp/lab/out/f_drone/tmp/bare_view.png',v)

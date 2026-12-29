# head7.py : brows of single hairs with skin between them and a brown shaved lip; reads the head's picture taken out of fig.glb, writes the one for look7.mjs
import numpy as np, cv2
rng=np.random.default_rng(5)
I=cv2.imread('/tmp/tx_adam_head.jpg'); L=cv2.cvtColor(I.astype('f4')/255,cv2.COLOR_BGR2LAB); H,W=L.shape[:2]; yy,xx=np.mgrid[0:H,0:W].astype('f4')
def ell(cx,cy,rx,ry,soft=.35): r=np.sqrt(((xx-cx)/rx)**2+((yy-cy)/ry)**2); return np.clip((1+soft-r)/soft,0,1)
bl=lambda a,s:cv2.GaussianBlur(a,(0,0),s)
# --- brows: strands with skin between them, thinner from below, never black
box=np.maximum(ell(770,640,220,90,.15),ell(1280,640,230,90,.15)); skin=np.array([63,15,24],'f4')
# skin under the brow: fill from round about
m=((L[...,0]<48)&(box>0)).astype('u1'); m=cv2.dilate(m,np.ones((9,9),'u1')); small=cv2.resize(I,(W//2,H//2)); ms=cv2.resize(m,(W//2,H//2),interpolation=0); y0,y1,x0,x1=240,400,240,790
fill=small.copy(); fill[y0:y1,x0:x1]=cv2.inpaint(small[y0:y1,x0:x1],ms[y0:y1,x0:x1],7,cv2.INPAINT_TELEA); fill=bl(cv2.resize(fill,(W,H)).astype('f4'),6)
G=cv2.cvtColor(fill/255,cv2.COLOR_BGR2LAB)
dark=np.clip((58-bl(L[...,0],2))/30,0,1)*(box>0); lower=np.zeros((H,W),'f4')
# how far a point lies above the lower rim of the brow, 0 at the rim
b=dark>.5
for x in range(480,1540):
    c=np.where(b[500:730,x])[0]
    if len(c)>4: lo=500+c.max(); hi=500+c.min(); lower[hi:lo+1,x]=np.clip((lo-np.arange(hi,lo+1))/max(1,(lo-hi)),0,1)
lower=bl(lower,3)
# strands: short strokes along the brow, outward and a little up near the nose, down at the outer end
S=np.zeros((H,W),'f4')
cs=[(x,y) for x,y in zip(rng.integers(480,1540,26000),rng.integers(500,730,26000)) if b[y,x]]
for x,y in cs:
    side=-1 if x<1000 else 1; u=np.clip((abs(x-1000)-90)/420,0,1); ang=np.radians(62-85*u+rng.normal(0,9)); ln=rng.uniform(16,34); keep=.35+.65*np.clip(lower[y,x]/.45,0,1)
    if rng.random()>keep: continue
    dx,dy=side*np.cos(ang)*ln,-np.sin(ang)*ln; p=np.array([[x,y],[x+dx*.5,y+dy*.5],[x+dx,y+dy*.8]]); cv2.polylines(S,[np.round(p*8).astype('i4')],False,float(rng.uniform(.45,1)),1,cv2.LINE_AA,3)
S=np.clip(bl(S,.6)*1.15,0,1); l0=L[...,0].copy(); soft=bl(l0,5); lift=np.stack([np.clip(15+.72*soft+1.25*(l0-soft)+9*(S-.5)*dark,9,100),L[...,1]*.5+3,L[...,2]*.5+4.5],-1)
gone=np.clip((.42-lower)/.42,0,1)*np.clip(dark*1.5,0,1); gone=np.clip(gone*1.25-S*.55,0,.85)[...,None]; new=lift*(1-gone)+G*gone; k=(bl(np.clip(dark*1.3,0,1),2)*box*np.clip((735-yy)/20,0,1))[...,None]*(bl((lower>0).astype('f4'),4))[...,None]; L=L*(1-k)+new*k
# --- upper lip, chin, jaw: the shadow of a beard under skin is grey-brown, not lilac grey; the hairs themselves show as short strokes
mou=np.maximum(ell(880,1185,150,75),ell(1160,1185,170,75)); mou=np.maximum(mou,ell(1020,1110,200,45)); chin=ell(1030,1370,620,150); z=np.maximum(mou,chin*.8); lips=np.clip((L[...,1]-19)/5,0,1); z=z*(1-bl(lips,3))
low=bl(L,14); base=np.median(L[820:900,560:700].reshape(-1,3),0); d=np.clip((base[0]-low[...,0])/14,0,1); w=z*np.clip((base[2]-1-low[...,2])/5,0,1)
L[...,0]+=w*np.clip(base[0]-low[...,0],0,30)*.5; L[...,1]+=w*(base[1]-.5-low[...,1])*.8; L[...,2]+=w*(base[2]-4-low[...,2])*.8
D=np.zeros((H,W),'f4'); X=rng.integers(640,1420,30000);Y=rng.integers(1060,1480,30000)
for x,y in zip(X,Y):
    q=(w[y,x]*(1 if mou[y,x]>.2 else .5));
    if rng.random()>q*.55: continue
    an=np.radians(90+np.clip((x-1025)/3.2,-55,55)*-1+rng.normal(0,14)); ln=rng.uniform(3,8); cv2.line(D,(int(x*8),int(y*8)),(int((x+np.cos(an)*ln)*8),int((y+np.sin(an)*ln)*8)),float(rng.uniform(.3,.8)),1,cv2.LINE_AA,3)
D=bl(D,.55); L=L*(1-D[...,None]*.75)+np.array([30,5,8],'f4')*D[...,None]*.75
o=(np.clip(cv2.cvtColor(L.astype('f4'),cv2.COLOR_LAB2BGR),0,1)*255+.5).astype('u1'); cv2.imwrite('/tmp/head7.jpg',o,[1,93])
cv2.imwrite('/tmp/hd.jpg',np.vstack([I[540:1500,440:1620],o[540:1500,440:1620]]))

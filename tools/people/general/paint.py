# The General's colours, painted by the place on his head: python3 -P paint.py  (in: /tmp/hx_man_*_map.png, /tmp/gen_pm.npz; out: /tmp/g/*.png)
import numpy as np,cv2
rng=np.random.default_rng(5); S=1024; o=np.load('/tmp/gen_pm.npz'); pm,nm=o['pm'],o['nm']; ok=~np.isnan(pm[...,0]); P=np.nan_to_num(pm,nan=-9); x,y,z=P[...,0]*1000,P[...,1],P[...,2]
im=cv2.imread('/tmp/hx_man_head_map.png')[:,:,::-1].astype('f4')/255; L=im@np.array([.3,.59,.11],'f4'); B=lambda a,s:cv2.GaussianBlur(a.astype('f4'),(0,0),s)
S1=lambda a,lo,hi:np.clip((a-lo)/(hi-lo),0,1)**2*(3-2*np.clip((a-lo)/(hi-lo),0,1))
eyeblock=np.zeros((S,S),bool); eyeblock[300:540,255:436]=True
N3=lambda s,k:B(rng.normal(size=(S,S)),s)/B(rng.normal(size=(S,S)),s).std()*k
sat=(im.max(2)-im.min(2))/(im.max(2)+.02)
# where hair is: dark, by region; the beard more easily than the rest
scalp=(y>1.735)|(z<.03)|(np.abs(x)>62); beard=(y<1.668)&(y>1.585)&(z>-.02); brow=(y>1.7195)&(y<1.734)&(np.abs(x)>8)&(np.abs(x)<56)&(z>.05)
d=1-S1(B(L,1.2),.17,.37); lip=(np.abs(x)<27)&(np.abs(y-1.643)<.0075)&(z>.07)
b=np.where(beard,1-S1(B(L,2.5),.27,.52),0)*np.where(lip,.0,1); b=np.maximum(b,np.where(beard&(z<.04)&(y>1.59),d,0))
hair=np.clip(np.maximum(np.where(scalp&~beard,d,0),np.maximum(b,np.where(brow,1-S1(L,.2,.42),0))),0,1); hair[eyeblock]=0; hair*=ok
strand=np.clip(L/(B(L,3.5)+.02),.45,1.9)
# grey: salt and pepper, whiter at chin and temples
white=S1(1.63-y,-.01,.03)*.10+S1(np.abs(x),50,75)*.05; g=(.43+white+N3(14,.03))*strand**.9+N3(.7,.035); H=g[...,None]*np.array([1.02,1.0,.955])
soup=np.exp(-(((x-9)/5)**2+((y-1.622)/.004)**2))+.8*np.exp(-(((x+6)/3)**2+((y-1.612)/.003)**2)); H=H*(1-.35*soup[...,None]*np.array([.25,.6,1]))
# skin: paler, weathered, ruddy nose and cheeks, spots
fr=(z>.03)*S1(nm[...,2],-.1,.4); lum=np.clip(L,.02,1)[...,None]; K=lum+(im-lum)*.72; K=K**.86*np.array([1.03,1.0,.985])
red=np.exp(-((x/15)**2+((y-1.679)/.011)**2))*.8+np.exp(-(((np.abs(x)-40)/17)**2+((y-1.687)/.014)**2))*.6; red=red*fr*(1+N3(5,.25)); K*=1-np.clip(red,0,1)[...,None]*np.array([-.03,.13,.13])
veins=S1(np.abs(N3(2.2,1)),0,.12); K*=1-(1-veins)[...,None]*np.clip(red,0,1)[...,None]*np.array([.0,.12,.10])
spots=S1(N3(4.5,1),1.55,2.1)*(y>1.66); K*=1-spots[...,None]*np.array([.14,.22,.28]); K*=(1+N3(1.1,.028)+N3(30,.02))[...,None]
# lines (mm across, m up): dark in the fold, light under it
line=np.zeros((S,S),'f4'); nx,ny=nm[...,0],nm[...,1]
def ln(pts,w,k,sym=True):
    global line
    pts=np.array(pts,float); t=np.linspace(0,1,60); u=np.linspace(0,1,len(pts)); cx,cy=np.interp(t,u,pts[:,0]),np.interp(t,u,pts[:,1]); fade=np.minimum(1,np.minimum(t,1-t)*5+.15)
    for sg in ((1,-1) if sym else (1,)):
        jit=np.interp(t,np.linspace(0,1,9),rng.normal(size=9))*.7; D=np.zeros((S,S),'f4'); m=ok&(z>.02)&(nm[...,2]>-.3); X,Y=x[m]*sg,y[m]*1000; best=np.zeros(len(X),'f4')
        for a,bb,f,j in zip(cx,cy,fade,jit): best=np.maximum(best,f*np.exp(-((X-a)**2+(Y-bb*1000-j)**2)/(2*w*w)))
        D[m]=best; line=np.maximum(line,D*k)
for i,(h,k) in enumerate([(1.7385,.55),(1.7455,.85),(1.753,.8),(1.7605,.5)]): ln([(-50,h-.002),(-28,h+.001),(-6,h-.0012+.0006*i),(18,h+.0008),(48,h-.0025)],.85,k,False)
ln([(6,1.7215),(7,1.729),(5.5,1.7375)],.9,.9); ln([(10,1.7225),(11.5,1.729)],.7,.5)
for a in ((1.7205,.55),(1.714,.8),(1.7065,.7),(1.700,.45)): ln([(50,1.7105+(a[0]-1.7105)*.25),(58,1.7105+(a[0]-1.7105)*.7),(67,a[0])],.75,a[1])
ln([(14,1.7055),(24,1.6985),(36,1.6975),(47,1.7025)],1.3,.8); ln([(17,1.699),(28,1.692),(41,1.6925)],1.0,.5); ln([(16,1.7185),(30,1.7225),(47,1.7195)],1.0,.55)
ln([(17,1.678),(24,1.668),(31,1.655),(33,1.645)],1.6,.95); ln([(28,1.6435),(32,1.637),(32,1.629)],1.4,.5); ln([(40,1.688),(46,1.676),(47,1.664)],1.0,.4); ln([(55,1.693),(58,1.680),(56,1.668)],.9,.35)
up=np.roll(line,0); bag=np.exp(-(((np.abs(x)-30)/14)**2+((y-1.7015)/.0045)**2))*fr; K*=1-(bag*.13)[...,None]*np.array([.9,1.05,.85])
K*=1-line[...,None]*np.array([.33,.42,.45]); 
# an old scar across the bridge
sc=np.exp(-((y-1.6985-(x)*.00022)/.0009)**2)*(np.abs(x-1)<9)*fr; K=K*(1-.35*sc[...,None])+.35*sc[...,None]*np.array([.80,.64,.58])
out=K*(1-hair[...,None])+H*hair[...,None]
out=np.where(lip[...,None],out*np.array([.93,.93,.93]),out)
# eyes: grey instead of brown, the white older
eb=im[300:540,255:436].copy(); yy,xx=np.mgrid[0:240,0:181]; cy,cx=(292/667*1024-300),(223/667*1024-255); r=np.hypot(yy-cy,xx-cx); el=eb@np.array([.3,.59,.11],'f4'); iris=(1-S1(r,24,29))[...,None]; pup=S1(el,.08,.16)[...,None]
gi=np.clip(el[...,None]*1.55+.07,0,1)*np.array([.84,.95,1.0]); eb=eb*(1-iris*pup)+gi*iris*pup; eb=eb*(1-(1-iris)*.10*np.array([0,.4,1.2])); out[300:540,255:436]=eb
cv2.imwrite('/tmp/g/head.png',(np.clip(out,0,1)[:,:,::-1]*255).astype('u1'))
# the folds also stand in the relief: height from lines and wrinkles, in picture space
n=cv2.imread('/tmp/hx_man_head_normalMap.png')[:,:,::-1].astype('f4')/127.5-1; hgt=-line*2.4+N3(1.3,.10)*(1-hair)+N3(3,.12)*(1-hair)+(strand-1)*hair*1.0; hgt=B(hgt,.7); hgt[eyeblock]=0
gx=cv2.Sobel(hgt,cv2.CV_32F,1,0,ksize=3)/8; gy=cv2.Sobel(hgt,cv2.CV_32F,0,1,ksize=3)/8; n[...,0]-=gx*1.1; n[...,1]+=gy*1.1; n/=np.linalg.norm(n,axis=2,keepdims=True); cv2.imwrite('/tmp/g/head_n.png',((n[:,:,::-1]+1)*127.5).clip(0,255).astype('u1'))
# coat: dark brown army cloth, worn; horn buttons
c=cv2.imread('/tmp/hx_man_coat_map.png')[:,:,::-1].astype('f4')/255; l=c@np.array([.3,.59,.11],'f4'); s=c[...,0]-c[...,2]; but=B((s>.06).astype('f4'),1.2)[...,None]; rel=np.clip(l/(B(l,12)+.01),.62,1.5)
w=.215*rel**.9*(1+N3(40,.07)+N3(9,.035)+N3(.9,.05)); cloth=w[...,None]*np.array([1.18,.94,.70]); horn=np.clip(l,.2,.6)[...,None]*np.array([.42,.33,.25]); cv2.imwrite('/tmp/g/coat.png',(np.clip(cloth*(1-but)+horn*but,0,1)[:,:,::-1]*255).astype('u1'))
# hands paler and older; cap, trousers, boots, scarf by their places in the sheet
q=cv2.imread('/tmp/hx_man_gear_map.png')[:,:,::-1].astype('f4')/255; l=q@np.array([.3,.59,.11],'f4'); a=q.copy(); h=a[:512]; hl=l[:512,:,None]; h=hl+(h-hl)*.8; h=(h/(B(h,9)+1e-3))**1.35*B(h,9)*np.array([1.06,1.03,1.02]); sp=S1(N3(4,1)[:512],1.7,2.2)[...,None]; h*=1-sp*np.array([.16,.24,.3]); a[:512]=h
low=a[512:]; ll=l[512:,:,None]; tr=ll*np.array([1.12,1.0,.84]); a[512:]=tr
cv2.imwrite('/tmp/g/gear.png',(np.clip(a,0,1)[:,:,::-1]*255).astype('u1'))

# tex.py : Adam's cloth and leather, drawn as threads and grain: pictures of colour and relief (own work, no outside pictures) -> man/tx_*.png
import cv2,numpy as np
OUT='/home/user/adam/man/'
def noise(r,n,k,m=None):   # tiles without a seam; k: size in dots (x,y)
    m=m or n; a=r.standard_normal((m,n)).astype('f4'); f=np.fft.fft2(a); fx=np.fft.fftfreq(n); fy=np.fft.fftfreq(m); F=np.exp(-2*np.pi**2*((fx[None]*k[0])**2+(fy[:,None]*k[1])**2)); q=np.real(np.fft.ifft2(f*F)); return (q/q.std()).astype('f4')
def save(name,h,c,depth):
    gx=(np.roll(h,-1,1)-np.roll(h,1,1)); gy=(np.roll(h,-1,0)-np.roll(h,1,0)); N=np.dstack([-gx*depth,gy*depth,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2,keepdims=True); cv2.imwrite(f'{OUT}tx_{name}_nrm.png',((N*.5+.5)*255).clip(0,255).astype('u1')[...,::-1]); cv2.imwrite(f'{OUT}tx_{name}_col.png',c.clip(0,255).astype('u1')[...,::-1])
def weave(name,n,warp,weft,rgb,rgb2,slub,mott,depth,seed,twill=0,lo=.74):
    r=np.random.default_rng(seed); y,x=np.mgrid[0:n,0:n]/n; sw=noise(r,n,(1.2,90)); sf=noise(r,n,(90,1.2)); u=x*warp+.10*noise(r,n,(30,60)); v=y*weft+.10*noise(r,n,(60,30)); iu,iv=np.floor(u).astype(int),np.floor(v).astype(int); a=np.sin(np.pi*(u%1)); b=np.sin(np.pi*(v%1))
    over=((iu+iv)%2==0) if not twill else (((iu+ (iv if twill==1 else np.where((iu//twill)%2==0,iv,-iv)))%4)<2)
    a_=a**.6*(1+slub*sw*.25); b_=b**.6*(1+slub*sf*.25); h=np.where(over,.55*a_+.45*np.cos(np.pi*((v%1)-.5))*a_,.55*b_+.45*np.cos(np.pi*((u%1)-.5))*b_*.9); tone=np.where(over,1+slub*.055*sw,1+slub*.055*sf)*(1+mott*.05*noise(r,n,(45,45))+mott*.04*noise(r,n,(8,8)))
    c=np.where(over[...,None],np.array(rgb,float),np.array(rgb2,float))*tone[...,None]*(lo+(1.08-lo)*np.clip(h,0,1.1))[...,None]; save(name,cv2.GaussianBlur(h.astype('f4'),(0,0),.7)+.05*noise(r,n,(2,2)),c,depth)
weave('linen',1024,88,80,(214,205,186),(218,210,192),.9,.5,1.4,3,lo=.86)
weave('wool',1024,72,72,(74,69,66),(56,53,52),.8,1.1,1.5,5,twill=12)
weave('drill',1024,90,90,(120,104,80),(110,95,74),.8,.8,1.3,7)      # tape of the ties
# the hide of the apron: one picture for the whole of it (u across .70 m, v down .87 m), with what years at the bench leave on it
r=np.random.default_rng(11); W,H=1280,1600; y,x=np.mgrid[0:H,0:W].astype('f4'); pts=r.uniform(0,1,(W*H//42,2))*[W,H]
s=np.zeros((H,W),'u1'); s[pts[:,1].astype(int),pts[:,0].astype(int)]=1; d=cv2.distanceTransform(1-s,cv2.DIST_L2,3); grain=np.clip(d/4.2,0,1); big=noise(r,W,(160,160),H); mid=noise(r,W,(38,38),H); fine=noise(r,W,(3,3),H)
h=(1-grain)*.55+.10*fine; scr=np.zeros((H,W),'f4')
for _ in range(210): a=r.normal(0,.55)+np.pi/2*(r.random()<.35); p=r.uniform(0,1,2)*[W,H]; L=r.uniform(20,210); q=p+L*np.array([np.cos(a),np.sin(a)]); m=(p+q)/2+r.normal(0,L*.07,2); cv2.polylines(scr,[np.array([p,m,q]).astype('i4')],False,float(r.uniform(.25,1)),1,cv2.LINE_AA)
scr=cv2.GaussianBlur(scr,(0,0),.8); wear=np.exp(-(((x/W-.5)/.27)**2+((y/H-.56)/.22)**2)); wear=np.clip(wear+.16*mid+.10*big,0,1.2); glue=np.zeros((H,W),'f4')
for _ in range(26): c=(r.normal(.5,.17)*W,r.normal(.56,.17)*H); cv2.ellipse(glue,(int(c[0]),int(c[1])),(int(r.uniform(3,15)),int(r.uniform(3,20))),r.uniform(0,180),0,360,float(r.uniform(.3,1)),-1,cv2.LINE_AA)
glue=cv2.GaussianBlur(glue,(0,0),1.6); base=np.array([116,74,46.]); dark=np.array([66,41,27.]); pale=np.array([152,108,74.]); t=np.clip(.50+.09*big+.10*mid,0,1)[...,None]; c=dark*(1-t)+base*t; c=c*(1-.55*wear[...,None])+pale*.55*wear[...,None]; c=c*(1-.38*glue[...,None]*(1)) ; c=c+(np.array([186,146,108.])-c)*(.42*np.clip(scr,0,1))[...,None]; c*=(.90+.13*(1-grain)+.03*fine)[...,None]
sw=np.zeros((H,W),'f4'); cv2.imwrite(OUT+'tx_hide_wear.png',(wear.clip(0,1)*255).astype('u1')); save('hide',h-.35*scr+.12*mid,c,2.0)
# a stitch line to be drawn along edges and pockets, and boxwood for the ruler
n=1024; r=np.random.default_rng(4); y,x=np.mgrid[0:256,0:n].astype('f4'); g=noise(r,n,(120,1.6),256); c=np.array([196,158,92.])*(1+.05*g+.03*noise(r,n,(200,60),256))[...,None]; h=.1*g
for i in range(0,n,8): L=70 if i%128==0 else 48 if i%64==0 else 30 if i%16==0 else 18; c[:L,i:i+2]=[38,28,20]; c[-L:,i:i+2]=[38,28,20]
for i in range(1,8): cv2.putText(cc:=c.astype('u1').copy(),str(i),(i*128-34,120),cv2.FONT_HERSHEY_DUPLEX,1.3,(38,28,20),2,cv2.LINE_AA); c=cc.astype(float)
save('rule',h,c,1.)

# the small girl on the hill, painted at four times her size: a loose frock and long hair in the wind, seen against the light like the gun beside her.
# She is about 100 pixels tall on the sharpest phone, so shape, light and wind do the work, not a face.
from PIL import Image,ImageDraw,ImageFilter
import numpy as np
from scipy import ndimage as ndi
S=3;W,H=340*S,400*S;r=np.random.default_rng(3)
def mask(f,soft=1.2): L=Image.new('L',(W,H),0);f(ImageDraw.Draw(L));return np.asarray(L.filter(ImageFilter.GaussianBlur(soft*S)),'f4')/255
def limb(d,p,w):       # a tapering arm or leg through the points p
    P=np.array(p,float);t=np.linspace(0,1,40);u=np.linspace(0,1,len(P));x,y=np.interp(t,u,P[:,0]),np.interp(t,u,P[:,1]);x,y=(ndi.gaussian_filter1d(q,2.2,mode='nearest') for q in(x,y));ww=np.interp(t,np.linspace(0,1,len(w)),w)
    for a,b,q in zip(x,y,ww): d.ellipse([(a-q)*S,(b-q)*S,(a+q)*S,(b+q)*S],fill=255)
def poly(d,L_,R_): 
    from scipy.interpolate import CubicSpline
    def sp(q): q=np.array(q,float);t=np.linspace(q[0,1],q[-1,1],60);return [(CubicSpline(q[:,1],q[:,0])(v)*S,v*S) for v in t]
    d.polygon(sp(L_)+sp(R_)[::-1],fill=255)
yy,xx=np.mgrid[0:H,0:W].astype('f4')/S;out=np.zeros((H,W,4),'f4')
def lay(m,col): 
    global out
    m=m[...,None];out=out*(1-m)+np.concatenate([col*np.ones((H,W,3),'f4'),np.ones((H,W,1),'f4')],-1)*m
skin=np.array([.50,.34,.26]);dress=np.array([.60,.60,.61]);hair=np.array([.17,.105,.07])
lay(mask(lambda d:[limb(d,[(150,290),(144,338),(146,374)],[8,6.5,5]),limb(d,[(172,290),(180,332),(192,372)],[8,6.5,5])]),skin*.85)
lay(mask(lambda d:[limb(d,[(148,378),(134,384)],[7,5]),limb(d,[(193,376),(182,385)],[7,5])]),np.array([.13,.09,.07]))
def locks(d):
    for i in range(150):
        q=r.random();y0=60+48*q;L_=(40+34*r.random())*(1.1-.35*abs(q-.5)*2);t=np.linspace(0,1,26);b=.30+.5*q+.12*r.random();w=2.6+1.6*r.random()
        for s_ in t: x,y=152+L_*s_+4*np.sin(s_*5+q*3),y0+34*b*s_+9*np.sin(s_*3.6+q*1.5)*s_-10*s_;v=w*(1-s_*.85);d.ellipse([(x-v)*S,(y-v)*S,(x+v)*S,(y+v)*S],fill=int(255*(1-.45*s_)))
lay(np.clip(mask(locks,.8)*1.1,0,1),hair*1.15)
arm=mask(lambda d:[limb(d,[(166,138),(196,104),(204,44)],[9.5,7.5,5.5]),limb(d,[(134,140),(98,142),(74,98)],[9.5,7.5,5.5])]);lay(arm,skin)
lay(mask(lambda d:[limb(d,[(204,42),(206,24)],[6,3.5]),limb(d,[(74,98),(64,82)],[6,3]),limb(d,[(73,95),(76,80)],[4,2.5])]),skin)
sl=mask(lambda d:[limb(d,[(160,140),(186,118)],[14,12]),limb(d,[(140,140),(110,143)],[14,12])]);lay(sl,dress*.92)
f=.5+.5*np.sin((xx-128-(yy-150)*.30)/(5+(yy-130)*.045));sh=(.74+.40*f*np.clip((yy-170)/60,0,1))*(1.06-.0016*(xx-120))
lay(mask(lambda d:poly(d,[(131,128),(130,170),(124,230),(121,300)],[(169,128),(174,170),(196,230),(238,292)]),1.4),dress*sh[...,None])
hemm=mask(lambda d:d.polygon([(121*S,292*S)]+[((121+117*s)*S,(300-8*s+6*np.sin(s*11))*S) for s in np.linspace(0,1,30)]+[(238*S,284*S)],fill=255));lay(hemm,dress*.80)
lay(mask(lambda d:limb(d,[(150,118),(151,132)],[8,9])),skin*.7)
lay(mask(lambda d:d.ellipse([125*S,52*S,178*S,116*S],fill=255)),hair)                       # hair round the head
F=mask(lambda d:d.ellipse([130*S,66*S,165*S,115*S],fill=255),1.6);lay(F,skin)
lay(mask(lambda d:d.polygon([(127*S,86*S),(130*S,62*S),(150*S,55*S),(170*S,64*S),(168*S,82*S),(150*S,74*S),(136*S,79*S)],fill=255),1.5),hair)
lay(mask(lambda d:[d.ellipse([(x-2.6)*S,(y-2)*S,(x+2.6)*S,(y+2)*S],fill=150) for x,y in((140,92),(155,92))]+[d.line([(143*S,105*S),(148*S,107*S),(153*S,105*S)],fill=130,width=2*S)],.8),hair)
A=out[...,3];C=out[...,:3]/np.maximum(A,.01)[...,None];rim=np.zeros_like(A)
for g_,w_ in((2.2,1.),(5,.5)): g=ndi.gaussian_filter(A,g_*S);gy,gx=np.gradient(g);rim+=np.clip((gx*.85+gy*.7)*g_*S*2.2,0,1)*w_
glow=np.clip((yy-180)/120,0,1)*np.clip((xx-150)/80,0,1)*.16                                  # light through the blown skirt
C=np.clip(C+(np.clip(rim,0,1)[...,None]*np.array([.62,.52,.34]))+glow[...,None]*np.array([1,.85,.55]),0,1)
J=Image.fromarray((np.dstack([C,A]).clip(0,1)*255).astype('u1'));P=np.asarray(J,'f4')/255;P[...,:3]*=P[...,3:];q=P.reshape(H//S,S,W//S,S,4).mean((1,3));q[...,:3]/=np.maximum(q[...,3:],.004);J=Image.fromarray((q.clip(0,1)*255).astype('u1'));J=J.crop(J.point(lambda v:v if v>8 else 0).getbbox());print(J.size);J.save('/tmp/lab/kitchen/girl2.png')
s=Image.new('RGB',(1000,480),(150,190,220));s.paste(J,(0,0),J);h_=95;b=J.resize((round(J.width*h_/J.height),h_),3);s.paste(b,(560,300),b);b=b.resize((b.width*3,b.height*3),2);s.paste(b,(660,100),b);s.save('/tmp/lab/kitchen/y.png')

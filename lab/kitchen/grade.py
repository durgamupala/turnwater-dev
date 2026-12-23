# grade.py: from the path-traced frames to the pictures the page shows. No grain here: the page adds it, so the files stay small
import sys,glob,os,numpy as np,OpenEXR
from scipy import ndimage as ndi
from PIL import Image
B='/tmp/lab/out/c_models/r/'
def rd(f):
    P={k:c.pixels for p in OpenEXR.File(f).parts for k,c in p.channels.items()};k=[q for q in P if 'Combined' in q][0];z=[q for q in P if 'Depth' in q or q.endswith('.Z') and 'Pos' not in q][0];Z=P[z];return np.maximum(P[k][...,:3].astype('f4'),0),(Z[...,0] if Z.ndim==3 else Z).astype('f4')
L=lambda c:c@np.array([.2126,.7152,.0722],'f4')
GX,GY=.576,.285
def fbm(n,seed,o=6):
    rng=np.random.default_rng(seed);q=np.zeros((n,n),'f4')
    for k in range(o): c_=4*2**k;g_=rng.normal(size=(c_+3,c_+3));q+=ndi.zoom(g_,(n/c_,n/c_),order=3)[:n,:n].astype('f4')*.55**k
    return q/q.std()
def shot(C,far,age):
    """the gun's smoke and flame. age 1 = as the second stopped, 0 = before the shot"""
    if age<=0: return C
    H,W=far.shape;u=W/390.;C=C.copy()
    for i,(dx,dy,r,d_) in enumerate(((-13,-8,11,.75),(-23,-3,11,.65),(-33,-8,10,.5),(-20,-13,10,.6))):
        r_=r*(.35+.65*age);cx,cy=GX+dx*age/390,GY+dy*age/844;n=int(r_*2.6*u)|1;q=fbm(n,7+i);yy,xx=np.mgrid[0:n,0:n];d=np.hypot((xx-n/2)/(n/2),(yy-n/2)/(n/2));h=1-(d*1.32)**2+q*.20;al=np.clip(h*2.2,0,1)*d_*min(1,age*1.6)
        gy,gx=np.gradient(ndi.gaussian_filter(np.clip(h,0,1.5),n/45));lit=np.clip(.55+(gy*.75+gx*.6)*n*.30,.12,1.35);x,y=int(cx*W-n/2),int(cy*H-n/2);sl=np.s_[y:y+n,x:x+n];A=(al*far[sl])[...,None];K=lit[...,None]
        C[sl]=C[sl]*(1-A)+A*(np.array((1.15,.98,.78))*K+np.array((.20,.20,.23))*(1-np.minimum(K,1)))
    yy,xx=np.mgrid[0:H,0:W];dx=(xx/W-GX)*390;dy=(yy/H-GY)*844;an=np.arctan2(dy,dx);rr=np.hypot(dx,dy);ray=1+.30*np.sin(an*3+.7)+.22*np.sin(an*7+2)+.25*np.sin(an*2-1);s=.5+.5*age
    fl=np.clip(1-rr/s/(9.5*np.maximum(ray,.3)),0,1)**1.3;core=np.exp(-(rr/s/3.6)**2);return (C+age*((fl*6)[...,None]*np.array([1,.50,.14])+(core*14)[...,None]*np.array([1,.86,.55])+(np.exp(-(rr/20)**2)*.16)[...,None]*np.array([1,.45,.15]))*far[...,None]).astype('f4')
def grade(C,exp=1.55,bloom=.6,vig=.32,sat=1.12,con=1.08,sharp=.35,win=(0,1,0,1)):
    # win: which part of the full picture this is, so a close-up is lit and shaded exactly like the room around it
    H,W=C.shape[:2];S=W/780/(win[1]-win[0]);C=C*exp;hi=np.minimum(C*np.clip((L(C)-1)/1.5,0,1)[...,None],30)
    q=hi[::4,::4] if 0 else ndi.uniform_filter(hi,(4,4,0))[::4,::4];bl=ndi.gaussian_filter(hi,(3*S,3*S,0))*.10
    for s,w in((10,.08),(36,.07),(110,.06)): b=ndi.gaussian_filter(q,(s*S/4,s*S/4,0))*w;bl+=ndi.zoom(b,(H/b.shape[0],W/b.shape[1],1),order=1)
    C=C+bl*bloom;x=C*.72;o=np.clip((x*(2.51*x+.03))/(x*(2.43*x+.59)+.14),0,1);l=L(o)[...,None];sh=np.clip(1-l*2.2,0,1);hh=np.clip(l*1.6-.6,0,1);o=o*(1+sh*np.array([-.10,.015,.09]))+hh*np.array([.03,.0,-.04]);l=L(o)[...,None];o=np.clip(l+(o-l)*sat,0,1)
    o=np.where(o<=.0031308,o*12.92,1.055*np.maximum(o,1e-6)**(1/2.4)-.055);o=np.clip((o-.45)*con+.45,0,1);yy,xx=np.mgrid[0:H,0:W];o=o*(1-vig*np.clip(np.hypot((win[0]+xx/W*(win[1]-win[0])-.5)*.9,(win[2]+yy/H*(win[3]-win[2])-.47))/.62-.45,0,1)**1.4)[...,None]
    u=ndi.gaussian_filter(o,(S,S,0));return np.clip(o+(o-u)*sharp,0,1)
def farmask(f,shape):
    Z=rd(f)[1];m=np.clip((Z-6)/4,0,1);return np.clip(ndi.gaussian_filter(ndi.zoom(m,(shape[0]/m.shape[0],shape[1]/m.shape[1]),order=1),.6*shape[1]/780),0,1)
def img(o): return Image.fromarray((np.clip(o,0,1)*255+.5).astype('u1'))

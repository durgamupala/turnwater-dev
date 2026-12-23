import sys,json,math,numpy as np,OpenEXR
from PIL import Image
def load(n):
    f=OpenEXR.File(n);d={}
    for p in f.parts:
        for a,v in p.channels.items(): d[a]=v.pixels
    col=next((v for a,v in d.items() if 'Combined' in a),None);z=next((v for a,v in d.items() if 'Depth' in a or a.endswith('.Z')),None)
    if col is None or col.ndim<3: col=np.stack([next(v for a,v in d.items() if a.endswith('Combined.'+q)) for q in 'RGB'],-1)
    if z.ndim>2: z=z[...,0]
    return col[...,:3].astype('f4'),z.astype('f4')
def rays(J,h,w,fov=36):
    t=math.tan(math.radians(fov/2));y=np.linspace(1-1/h,-1+1/h,h)*t;x=np.linspace(-1+1/w,1-1/w,w)*t*w/h;E=np.array([0,J['ey'],J['ez']]);F=np.array([J.get('lx',0),J['ly'],J['lz']])-E;F/=np.linalg.norm(F);Rr=np.cross(F,[0,1,0]);Rr/=np.linalg.norm(Rr);U=np.cross(Rr,F);d=F+x[None,:,None]*Rr+y[:,None,None]*U;return E,d
def haze(col,z,J,D=.0085,cool=(.30,.37,.48),warm=(1.8,1.0,.48),fall=.045):
    h,w=z.shape;E,d=rays(J,h,w);L=np.linalg.norm(d,axis=-1);V=d/L[...,None];dist=np.minimum(z*1.,900)*L;S=np.array(J['sun']);m=np.clip((V*S).sum(-1),0,1)
    k=fall*V[...,1]*dist;amt=np.exp(-fall*E[1])*np.where(np.abs(k)>1e-3,(1-np.exp(-k))/np.where(np.abs(k)>1e-3,k,1),1);a=1-np.exp(-D*dist*amt);a=a[...,None];hc=np.array(cool)+np.array(warm)*(m**7*.9+.12*m)[...,None];return col*(1-a)+hc*a
def tone(c,ex=.8):
    c=np.maximum(c*ex,0);c=(c*(2.51*c+.03))/(c*(2.43*c+.59)+.14);c=np.clip(c,0,1);l=(c*[.2126,.7152,.0722]).sum(-1,keepdims=True);c=l+(c-l)*1.1;c=np.clip(c,0,1)**(1/2.2);return np.clip(.5+(c-.5)*1.08,0,1)
if __name__=='__main__':
    n=sys.argv[1];c,z=load(f'out_{n}.exr');J=json.load(open(f'out_{n}.json'));kw=dict(a.split('=') for a in sys.argv[2:]);c=haze(c,z,J,J.get('airD',.0035),J.get('airC',(.34,.42,.54)),J.get('airW',(2,1.1,.52)));Image.fromarray((tone(c,J.get('ex',.9)*.95)*255).astype('u1')).save(f'/tmp/v_{n}.jpg',quality=93);print(z.min(),np.median(c))

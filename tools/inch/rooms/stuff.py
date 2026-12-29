# pictures for the halls and shops: stuff.py WORK OUTDIR -> stuff_0..7.png (512, each of middling brightness: the colour comes from the room), things.png (1024)
import sys,numpy as np;from PIL import Image;from scipy.ndimage import gaussian_filter as G
W,O=sys.argv[1],sys.argv[2];r=np.random.default_rng(9);N=512;lum=np.array([.3,.59,.11])
lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);srgb=lambda c:np.where(c<=.0031308,c*12.92,1.055*np.clip(c,1e-9,1)**(1/2.4)-.055)
def op(p,box=None):
    im=Image.open(p).convert('RGB');im=im.crop(box) if box else im;return np.asarray(im.resize((N,N),Image.LANCZOS),'f4')/255
def even(c,sat=.5,con=1.,big=70):   # same brightness everywhere at large, so that a repeat does not show; mean .5
    l=(c@lum)[...,None];lo=G(l[...,0],big,mode='wrap')[...,None];h=(c/(l+1e-3)-1)*sat+1;v=.5*(l/lo)**con;return np.clip(v*h,0,1)
def nz(s,a=1): v=G(r.standard_normal((N,N)),(s,s*a),mode='wrap');return v/v.std()
def save(i,c): c=c/(c@lum).mean()*.5;Image.fromarray((np.clip(c,0,1)*255+.5).astype('u1')).save(f'{O}/stuff_{i}.png')
T=W+'/ph/tex/';yy,xx=np.mgrid[:N,:N]/N
save(0,even(op(T+'plastered_wall_col.jpg'),.6,1.3)*(1+.035*nz(26)+.025*nz(9))[...,None])
# wallpaper: small sprigs in stripes, faded, rubbed, with the joins of the lengths
c=np.ones((N,N,3))*.5;st=(np.abs(((xx*6)%1)-.5)<.17)[...,None];c=c*(1-.16*st)
def sprig(cx,cy,k):
    m=np.zeros((N,N))
    for a in range(5): t=a*2*np.pi/5+k;dx=(xx-cx-.013*np.cos(t)+.5)%1-.5;dy=(yy-cy-.013*np.sin(t)+.5)%1-.5;m=np.maximum(m,np.clip(1.4-np.hypot(dx,dy)/.0085,0,1))
    lf=np.zeros((N,N))
    for q in range(4): dx=(xx-cx-.018*np.sin(k+q*1.1)*(q%2*2-1)+.5)%1-.5;dy=(yy-cy-.022-.018*q+.5)%1-.5;u=dx*np.cos(q*1.7)+dy*np.sin(q*1.7);v=-dx*np.sin(q*1.7)+dy*np.cos(q*1.7);lf=np.maximum(lf,np.clip(1.3-np.hypot(u/.014,v/.006),0,1))
    return m,lf
for i in range(6):
    for j in range(5): a,b=sprig((i+.0)/6+.0,(j+(i%2)*.5)/5,i*1.3+j);c=c*(1-.85*a[...,None])+np.array([.50,.36,.30])*.85*a[...,None];c=c*(1-.8*b[...,None])+np.array([.33,.38,.30])*.8*b[...,None]
fade=np.clip(.72+.25*nz(40)+.15*nz(3),.1,1)[...,None];c=(c-.5)*fade*.9+.5;c*=(1+.03*nz(22)+.02*nz(1))[...,None];c*=(1-.12*np.exp(-((xx-.5)/.0035)**2))[...,None];save(1,c)
s=op(W+'/made/sage_col.png');save(2,even(s,.55,1.0))
save(3,even(op(W+'/made/floorscrub_col.png',(0,0,1024,1024)),.65,1.1,200));save(4,even(op(W+'/made/pine_col.png'),.7,1.1))
# hall tiles: octagons and dark squares, worn, some cracked, dark joints
k=4;u,v=(xx*k)%1,(yy*k)%1;du,dv=np.minimum(u,1-u),np.minimum(v,1-v);sq=(du+dv)<.29;ln=np.minimum(np.abs(du+dv-.29)/1.41,np.minimum(np.abs(u-.5)*0+du*0+9,9));edge=np.where(sq,9,np.minimum(du,dv));j=np.minimum(ln,edge)<.013;ix=(np.floor(xx*k)+k*np.floor(yy*k)).astype(int)%16;t=r.normal(1,.05,16)[ix];q2=r.normal(1,.15,16)[((np.round(xx*k)%k)+k*(np.round(yy*k)%k)).astype(int)]
c=np.where(sq[...,None],np.array([.20,.20,.21])*q2[...,None],np.array([.62,.57,.49])*t[...,None]);c*=(1+.05*nz(5)+.05*nz(1.2)+.05*nz(30))[...,None];c=np.where(j[...,None],np.array([.25,.22,.19]),c);save(5,c)
a=np.asarray(Image.open(W+'/made/clutter_col.png').crop((0,1536,1024,2048)).resize((N,N),Image.LANCZOS),'f4')/255;a=np.roll(a,0);m=a.mean((0,1));a=(m+(a-m)*.62)*(1+.05*nz(1.5))[...,None];save(6,a)
# the things: only what the halls hold, out of the kitchen's shared picture (its fields: clutter.json), and the scanned coat. 512 x 1024
import json;AT=json.load(open(W+'/made/clutter.json'));C=Image.open(W+'/made/clutter_col.png').convert('RGB');A=Image.new('RGB',(512,1024));M={}
def put(n,x,y,k):
    a=AT[n];b=(round(a[0]*2048),round((1-a[1]-a[3])*2048));w=round(a[2]*2048);A.paste(C.crop((*b,b[0]+w,b[1]+w)).resize((k,k),Image.LANCZOS),(x,y));M[n]=[a,[x/512,1-(y+k)/1024,k/512,k/1024]]
A.paste(Image.open(W+'/cloths_col.png').convert('RGB').resize((512,512),Image.LANCZOS),(0,0));put('rubber_boots',0,512,256);put('wicker_basket_02',256,512,256);put('metal_jug',0,768,256);put('wooden_candlestick',256,768,128);put('frame',384,768,128);put('photo',256,896,128)
A.save(O+'/things.png');json.dump(M,open(O+'/fields.json','w'))

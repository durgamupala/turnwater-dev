# one picture for everything that makes the room lived in: scans side by side, and woven cloth made here. clutter_pic.py WORK -> made/clutter_{col,nor,arm}.png, made/clutter.json (where each lies, 0..1, v up)
import sys,json,numpy as np;from PIL import Image,ImageDraw;from scipy.ndimage import gaussian_filter as G
W=sys.argv[1];N=2048;r=np.random.default_rng(5);C=np.zeros((N,N,3),'f4')+.4;Nn=np.zeros((N,N,3),'f4')+[.5,.5,1];A=np.zeros((N,N,3),'f4')+[1,.8,0];at={}
def put(n,x,y,w,h,c,no,a): C[y:y+h,x:x+w]=c;Nn[y:y+h,x:x+w]=no;A[y:y+h,x:x+w]=a;at[n]=[x/N,1-(y+h)/N,w/N,h/N]
op=lambda p,s:np.asarray(Image.open(p).convert('RGB').resize(s,Image.LANCZOS),'f4')/255
def tone(c,sat=1,gain=1,tint=(1,1,1)): l=(c@np.array([.3,.59,.11]))[...,None];return np.clip((l+(c-l)*sat)*gain*np.array(tint),0,1)
def scan(n,x,y,s,var='',**k):
    p=f'{W}/ph/{n}/textures/{n}{var}_';a=op(p+'arm_1k.jpg',(s,s)).copy();a[...,2]=0;put(n,x,y,s,s,tone(op(p+'diff_1k.jpg',(s,s)),**k),op(p+'nor_gl_1k.jpg',(s,s)),a)
scan('metal_jug',0,0,512,sat=.6,gain=1.05);scan('rubber_boots',512,0,512,'_dirty',sat=.25,gain=.75,tint=(1.05,.95,.85));scan('wicker_basket_02',1024,0,512,sat=.7);scan('mantel_clock_01',1536,0,512)
scan('brass_pot_02',0,512,512,sat=.6,gain=.75)
scan('yellow_onion',512,512,256,sat=.85);scan('sweet_potato',768,512,256,sat=.35,gain=1.2,tint=(1.02,.95,.70));scan('wooden_candlestick',512,768,256,sat=.8);scan('dustpan',768,768,256);scan('wooden_spoon',1024,512,256,sat=.7,gain=1.25)
# picture frame: the wood, and our own valley in brown in place of the photograph
p=f'{W}/ph/hanging_picture_frame_03/textures/hanging_picture_frame_03_';a=np.stack([np.ones((256,256)),op(p+'rough_1k.jpg',(256,256))[...,0],np.zeros((256,256))],-1);put('frame',1280,512,256,256,op(p+'diff_1k.jpg',(256,256)),op(p+'nor_gl_1k.jpg',(256,256)),a)
v=np.asarray(Image.open(W+'/valley.jpg').convert('L').resize((256,256)),'f4')/255;v=G(v,.8);v=(v-v.min())/(v.max()-v.min());v=.2+.75*v**.6;yy,xx=np.mgrid[:256,:256]/255-.5;v=v*(1-.9*(xx**2+yy**2));put('photo',1024,768,256,256,np.stack([v*1.0,v*.88,v*.68],-1),np.zeros((256,256,3))+[.5,.5,1],np.zeros((256,256,3))+[1,.35,0])
# woven cloth: threads, stripes, stains, washed out
def weave(w,h,base,f,wear=.05,t=2):
    yy,xx=np.mgrid[:h,:w];th=(np.sin(xx*np.pi/t*1.0)*np.sin(yy*np.pi/t));slub=G(r.standard_normal((h,w)),(.5,9))*3+G(r.standard_normal((h,w)),(9,.5))*3;low=G(r.standard_normal((h,w)),30);low/=low.std();c=f(xx/w,yy/h,np.broadcast_to(np.array(base,'f4'),(h,w,3)).copy());c=c*(1+.05*th+.05*slub+wear*low)[...,None]
    st=np.clip(G(r.standard_normal((h,w)),14)*14-1.7,0,1)[...,None]*.35;c=c*(1-st)+np.array([.42,.33,.22])*st;hh=th*.5+slub;dx=np.roll(hh,1,1)-np.roll(hh,-1,1);dy=np.roll(hh,1,0)-np.roll(hh,-1,0);n=np.stack([dx*.12,-dy*.12,np.ones_like(hh)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True);return np.clip(c,0,1),n*.5+.5,np.stack([np.ones((h,w)),np.full((h,w),.95),np.zeros((h,w))],-1)
def towel(x,y,c):
    for q,w,k in((.06,.012,.8),(.09,.03,.8),(.12,.012,.8),(.88,.012,.8),(.91,.03,.8),(.94,.012,.8)): m=(abs(y-q)<w/2)[...,None]*k;c=c*(1-m)+np.array([.20,.30,.46])*m
    return c*(1-.25*((x<.015)|(x>.985)|(y<.012)|(y>.988)))[...,None]
def check(x,y,c):
    m=(.5*((x*9%1)<.5)+.5*((y*11%1)<.5))[...,None]*.75;c=c*(1-m)+np.array([.36,.38,.36])*m;return c*(1-.2*((x<.02)|(x>.98)|(y<.015)|(y>.985)))[...,None]
put('towel',0,1024,512,512,*weave(512,512,(.80,.76,.66),towel));put('cloth',512,1024,512,512,*weave(512,512,(.74,.71,.62),check));put('shirt',1024,1024,512,512,*weave(512,512,(.78,.75,.68),lambda x,y,c:c,.04))
# rag rug: strips of old clothes, beaten together; each row another colour
h,w=512,1024;yy,xx=np.mgrid[:h,:w];pal=np.array([(.42,.38,.32),(.25,.28,.33),(.55,.49,.40),(.30,.25,.21),(.36,.41,.38),(.60,.56,.49),(.22,.21,.20),(.46,.36,.25)]);rows=64
seq=[];
while len(seq)<rows+4: k=r.integers(len(pal));seq+= [k]*int(r.integers(1,5))
wob=G(r.standard_normal((h,w)),(3,26))*22;q=yy/h*rows+wob;ri=np.clip(q.astype(int),0,rows+3);fr=q-np.floor(q);lump=G(r.standard_normal((rows+4,w)),(0,5));lump/=lump.std();l=lump[ri,xx];warp=np.cos(xx*np.pi/8+ri%2*np.pi)
c=pal[np.array(seq)[ri]]*(1+.16*l+.10*warp)[...,None]*(.45+.55*np.sin(np.clip(fr,0,1)*np.pi)**.5)[...,None];c*=(1+.10*(lambda z:z/z.std())(G(r.standard_normal((h,w)),40)))[...,None];hh=np.sin(fr*np.pi)*1.2+.25*l+.35*warp;dx=np.roll(hh,1,1)-np.roll(hh,-1,1);dy=np.roll(hh,1,0)-np.roll(hh,-1,0);n=np.stack([dx*.45,-dy*.45,np.ones_like(hh)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
put('rug',0,1536,1024,512,np.clip(c,0,1),n*.5+.5,np.stack([np.ones((h,w)),np.full((h,w),.97),np.zeros((h,w))],-1))
for n,a in(('col',C),('nor',Nn),('arm',A)): Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(f'{W}/made/clutter_{n}.png')
json.dump(at,open(W+'/made/clutter.json','w'))
# scrubbed boards: the scan loses its varnish
def scrub(src,out,sat,gain,tint,gam=1.): c=np.asarray(Image.open(f'{W}/ph/tex/{src}_col.jpg').convert('RGB'),'f4')/255;l=(c@np.array([.3,.59,.11]))[...,None];c=(l+(c-l)*sat);c=np.clip(c**gam*gain*np.array(tint),0,1);Image.fromarray((c*255+.5).astype('u1')).save(f'{W}/made/{out}_col.png')
scrub('wood_floor_worn','floorscrub',.50,1.12,(1.02,1,.96))
c=np.asarray(Image.open(W+'/ph/tex/coated_pine_col.jpg').convert('RGB'),'f4')/255;l=c@np.array([.3,.59,.11]);low=G(l,60,mode='wrap');v=.60*(l/low)**.62;hue=(c/(l[...,None]+1e-3));c=v[...,None]*(1+(hue-1)*.20)*np.array([1.02,1,.95]);Image.fromarray((np.clip(c,0,1)*255+.5).astype('u1')).save(W+'/made/pine_col.png')

import sys;sys.path.insert(0,'/tmp')
from rs import *
import rs
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter as G, map_coordinates as MC
B=cv2.resize(cv2.imread('/tmp/bf.jpg')[150:510,220:520],None,fx=3,fy=3,interpolation=cv2.INTER_CUBIC).astype(np.float32)/255
lin=B[...,::-1]**2.2; W3=np.array([.2126,.7152,.0722],np.float32)
H,W=lin.shape[:2]; YY,XX=np.mgrid[:H,:W].astype(np.float32)
# the eyes themselves are modelled: skin is laid over the painted ones
hole=np.zeros((H,W),np.uint8)
cv2.ellipse(hole,(355,530),(62,27),-9,0,360,255,-1); cv2.ellipse(hole,(594,489),(60,25),-3,0,360,255,-1)
# painted moustache and mouth, nostrils: the modelled one hangs there
must=np.zeros((H,W),np.uint8); cv2.fillPoly(must,[np.array([[395,680],[420,640],[470,672],[520,664],[560,632],[640,680],[735,770],[700,810],[600,815],[480,830],[330,870],[300,840]])],255); must=cv2.dilate(must,np.ones((13,13)))
u8=(lin**(1/2.2)*255).clip(0,255).astype(np.uint8); u8=cv2.inpaint(u8,hole,9,cv2.INPAINT_TELEA); lin=(u8/255.).astype(np.float32)**2.2
L=lin@W3; sat=lin[...,0]/np.maximum(lin[...,2],.002)
face=np.zeros((H,W),np.uint8); cv2.fillPoly(face,[np.array([[235,370],[330,300],[450,262],[600,275],[680,330],[770,500],[795,640],[800,790],[720,930],[560,990],[380,960],[250,850],[205,680],[205,520]])],255); face=G(face/255.,6)>.95
brow=np.zeros((H,W),np.uint8); cv2.fillPoly(brow,[np.array([[240,500],[250,430],[330,385],[400,372],[405,415],[330,440],[262,510]])],255); cv2.fillPoly(brow,[np.array([[475,375],[520,345],[620,340],[690,420],[670,440],[590,400],[490,400]])],255); brow=cv2.dilate(brow,np.ones((9,9)))
sk=(face&(must==0)&(brow==0)&(L>.02)).astype(np.float32)
def low(a,s): return G(a*sk,s)/np.maximum(G(sk,s),1e-4)
lg=np.log(np.maximum(lin,.002)); base=np.stack([low(lg[...,i],34) for i in range(3)],-1); d=lg-base     # what the skin is, without the lamp
d=np.where((must>0)[...,None],0,d); d=np.where(brow[...,None]>0,d,np.clip(d,-.75,.3)*.8)
g=(d@W3)[...,None]; d=np.where(brow[...,None]>0,np.clip(g,-1.35,.2)*np.array([.92,1.,1.04]),d*.75+g*.25)
keep=G(((must==0)&face).astype(np.float32),9)
# own places on his head -> places in the picture
P=[(323,450,352,530),(275,452,300,543),(365,458,412,528),(573,450,594,488),(538,458,537,500),(625,452,655,492),(300,392,325,425),(378,400,398,396),(590,392,590,372),(515,400,485,378),(655,410,682,420),(245,410,252,470),(450,600,508,625),(395,610,430,660),(508,610,565,642),(450,470,472,520),(450,712,555,775),(350,722,410,815),(555,722,690,768),(450,805,565,905),(160,550,205,620),(755,550,790,530),(200,730,245,850),(735,735,800,790),(450,280,440,285),(230,300,245,370),(670,300,670,310),(270,600,280,650),(640,600,700,600)]
P=np.array(P,float); f=RBFInterpolator(P[:,:2],P[:,2:],kernel='thin_plate_spline',smoothing=30)
z=np.load('/tmp/uvm.npz'); Po,No,T=z['P'],z['N'],z['T']; lt=np.load('/tmp/lt.npy'); K=np.where(T>=0,lt[T.clip(0)],-1); skin=K==1
px=(Po[...,0]/.13+1)*450; py=(1-(Po[...,1]-.84)/.13)*450
q=np.stack([px[skin],py[skin]],1); r=f(q)
D=np.stack([MC(d[...,i],[r[:,1],r[:,0]],order=1,mode='nearest') for i in range(3)],-1); k=MC(keep,[r[:,1],r[:,0]],order=1,mode='constant')
# smooth direction of the skin instead of the flat sides of triangles
wz=G((No[...,2]*skin),3)/np.maximum(G(skin.astype(np.float32),3),1e-3)
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
side=ss(np.abs(q[:,0]-452),285,215)*ss(q[:,1],235,300)*ss(q[:,1],815,770)*(Po[skin][:,2]>.02)*ss(wz[skin],.05,.3)
w=(k*side)[:,None]
old=(cv2.imread('/tmp/tx_2_map.png')[...,::-1]/255.).astype(np.float32)**2.2; o=old[skin]
TONE=np.array([.43,.215,.128],np.float32)
# where the old picture was laid: plain skin; elsewhere (ears, nape, clipped hair) what was there, brought to one tone
front=(Po[skin][:,2]>.015); med=np.median(o[~front&(o[:,0]>.25)],0); bl=o/med; ol=o@W3; red=(o[:,0]/np.maximum(o[:,1],.002)>2.9)
sideC=TONE*np.where(red[:,None],1,np.minimum(bl,1.05)**.8); plain=ss(Po[skin][:,2],.015,.055)*ss(q[:,1],250,330)
base0=sideC*(1-plain[:,None])+TONE*plain[:,None]
# a little blood in cheeks and nose, a shade of beard on jaw and lip, lips
def blob(cx,cy,sx,sy): return np.exp(-(((q[:,0]-cx)/sx)**2+((q[:,1]-cy)/sy)**2))[:,None]*front[:,None]
flush=blob(265,585,75,60)+blob(640,585,75,60)+.9*blob(450,600,50,45); base0=base0*(1-flush*np.array([.0,.075,.06]))
beard=(ss(q[:,1],640,740)*ss(np.abs(q[:,0]-452),330,260)*front)[:,None]; base0=base0*(1-beard*np.array([.2,.17,.12]))
lip=ss(((q[:,0]-452)/112)**2+((q[:,1]-722)/27)**2,1.05,.75)[:,None]*front[:,None]; base0=base0*(1-lip*np.array([.18,.42,.38]))
sock=blob(323,468,62,26)+blob(573,468,62,26); base0=base0*(1-.22*sock)
R=np.random.default_rng(4); pore=np.zeros(skin.shape,np.float32); pore=G(R.standard_normal(skin.shape),.8); pore/=pore.std(); base0=base0*np.exp(.035*pore[skin])[:,None]
new=base0*np.exp(D*w); out=old.copy(); out[skin]=new.clip(0,1)
from scipy.spatial import cKDTree
hp,hu,ht=mesh('bram_lod0_3'); hd=cKDTree(hp[ht].mean(1)).query(Po[skin])[0]; st=(ss(hd,.011,.002)*.62*ss(px[skin]*0+Po[skin][:,2],.075,.045))[:,None]; gr=(1+.35*pore[skin])[:,None]
out[skin]=(out[skin]*(1-st)+np.array([.075,.06,.05])*gr*st).clip(0,1)
eye=(K==3)|(K==4); el=out@W3; ir=eye&(el<.12)&(el>.0035); out[ir]=(out[ir]*np.array([4.6,3.6,2.8])).clip(0,.16); print('iris',ir.sum(),eye.sum(),np.percentile(el[eye],[5,20,40,60]))
mo=K==2; out[mo]=out[mo]*np.array([.62,.54,.47])
np.save('/tmp/skinmask.npy',skin); im=(out**(1/2.2)*255+.5).clip(0,255).astype(np.uint8); cv2.imwrite('/tmp/head_new.png',im[...,::-1])
b=im[...,::-1].copy(); cv2.imwrite('/tmp/a.jpg',np.hstack([view('bram_lod0_2',b,y) for y in (0,.7,-.7)]))
print('med',med,'red',red.mean())

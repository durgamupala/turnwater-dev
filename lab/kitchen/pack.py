# pack.py <out folder> [draft]: grade every frame and pack it for the page
import sys,struct,io;sys.path.insert(0,'/tmp/lab/kitchen');from grade import *
from concurrent.futures import ProcessPoolExecutor
O=sys.argv[1];draft=len(sys.argv)>2;qs=[1-(k/38)**2.1 for k in range(39)]+[-.35*(1-(1-u/8)**2) for u in range(1,9)]
def webp(o,q,w=None):
    i=img(o);i=i.resize((w,round(w*1688/780)),Image.LANCZOS) if w and i.width!=w else i;b=io.BytesIO();i.save(b,'WEBP',quality=q,method=5);return b.getvalue()
def mend(o):   # a sliver of sky showed where the wall meets the picture's right edge: the wall beside it is laid over
    H,W=o.shape[:2];u=W/780;y0,y1,w=int(205*u),int(275*u),int(30*u);a=np.clip(np.linspace(0,4,w),0,1)[None,:,None]*np.clip(6-np.abs(np.linspace(-6,6,y1-y0)),0,1)[:,None,None];o=o.copy();o[y0:y1,-w:]=o[y0:y1,-w:]*(1-a)+o[y0:y1,-2*w:-w][:,::-1]*a;return o
def back(k):
    f=f'{B}rew_{k:03d}.exr'
    if not os.path.exists(f): return None
    C,_=rd(f);far=farmask(f'{B}m_{k:03d}.exr',C.shape[:2]);age=float(np.clip((qs[k]-.45)/.55,0,1));return webp(mend(grade(shot(C,far,age))),73,624)
def idle(k):
    f=f'{B}idle_{k:03d}.exr'
    if not os.path.exists(f): return None
    C,_=rd(f);far=farmask(f'{B}m_000.exr',C.shape[:2]);return mend(grade(shot(C,far,1)))
def pack(L,f): open(f,'wb').write(struct.pack('<I',len(L))+b''.join(struct.pack('<I',len(b)) for b in L)+b''.join(L));print(f,len(L),sum(map(len,L)))
WIN,BL=(.15,.75,.19,.585),(.20,.70,.235,.56)
def fit():   # the hill was drawn without the room's glass and air in front of it: its colours are brought to what the window shows
    w=grade(rd(B+'window_000.exr')[0],win=WIN);H,W_=w.shape[:2];g=farmask(B+'gap_000.exr',(H,W_));b=grade(rd(B+'blast_000.exr')[0],win=BL);h,q=b.shape[:2]
    X=((np.arange(q)+.5)/q*(BL[1]-BL[0])+BL[0]-WIN[0])/(WIN[1]-WIN[0])*W_;Y=((np.arange(h)+.5)/h*(BL[3]-BL[2])+BL[2]-WIN[2])/(WIN[3]-WIN[2])*H;at=np.array(np.meshgrid(Y,X,indexing='ij'));T=np.stack([ndi.map_coordinates(ndi.gaussian_filter(w[...,c],1.5),at,order=1) for c in range(3)],-1);m=ndi.map_coordinates(g,at,order=1)>.985
    K=[]
    for c in range(3):       # the door's light mirrored in one pane is left out of the measuring
        x,y=np.minimum(b[...,c][m],1),T[...,c][m];k=np.polyfit(x,y,2)
        for _ in range(4): ok=np.abs(np.polyval(k,x)-y)<.05;k=np.polyfit(x[ok],y[ok],2)
        K.append(k*.5+np.array([0,1,0])*.5)      # half of the glare on the glass goes as the eye comes near: the hill gets its depth back
    # the panes show the same hill the blast is drawn on, so nothing jumps when the fire starts
    n=np.clip(np.stack([np.polyval(K[c],np.minimum(b[...,c],1)) for c in range(3)],-1),0,1);yy,xx=np.meshgrid(((np.arange(H)+.5)/H*(WIN[3]-WIN[2])+WIN[2]-BL[2])/(BL[3]-BL[2])*h,((np.arange(W_)+.5)/W_*(WIN[1]-WIN[0])+WIN[0]-BL[0])/(BL[1]-BL[0])*q,indexing='ij')
    n=np.stack([ndi.map_coordinates(n[...,c],[yy,xx],order=1,mode='nearest') for c in range(3)],-1);return K,w*(1-g[...,None])+n*g[...,None],g
def one(a): k,K=a;b=grade(rd(f'{B}blast_{k:03d}.exr')[0],win=BL);return webp(np.clip(np.stack([np.polyval(K[c],np.minimum(b[...,c],1)) for c in range(3)],-1),0,1),70)
def outside():
    if not os.path.exists(B+'window_000.exr'): return
    K,w,g=fit();print('fit',[k.round(2).tolist() for k in K]);open(O+'/window.webp','wb').write(webp(w,80));Image.fromarray((g*255).astype('u1')).convert('RGB').save(O+'/gap.webp',quality=88,method=5)
    N=[k for k in range(1,49) if os.path.exists(f'{B}blast_{k:03d}.exr')]
    with ProcessPoolExecutor(3) as ex: pack(list(ex.map(one,[(k,K) for k in N])),O+'/blast.bin')
    s=Image.new('RGBA',(616,400))
    for f,x,w_ in(('girl2',0,204),('kite0',208,200),('kite1',412,200)): s.paste(Image.open(f'/tmp/lab/kitchen/{f}.png').convert('RGBA').resize((w_,400),Image.LANCZOS),(x,0))
    s.save(O+'/small.webp',quality=88,method=5,exact=False)
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    with ProcessPoolExecutor(2) as ex: L=[b for b in ex.map(back,range(47)) if b]
    if L: pack(L,O+'/back.bin')
    I=[idle(k) for k in range(8)];I=[i for i in I if i is not None]
    if I:
        J=[I[0]]       # only what really moved is taken from the later pictures, so the room itself never shimmers
        for i in I[1:]: d=ndi.gaussian_filter(np.abs(i-I[0]).max(-1),2.5);m=ndi.gaussian_filter(ndi.maximum_filter((d>.035).astype('f4'),13),4)[...,None];J.append(I[0]*(1-m)+i*m)
        pack([webp(j,74) for j in J],O+'/idle.bin')
    W=mend(grade(rd(B+'whole_000.exr')[0]));open(O+'/whole.webp','wb').write(webp(W,80))
    open(O+'/close.webp','wb').write(webp(grade(rd(B+'close_000.exr')[0],win=(.38,.84,.58,1)),82))
    if os.path.exists(B+'night_000.exr'): N=mend(grade(rd(B+'night_000.exr')[0],exp=1.9));open(O+'/evening.webp','wb').write(webp(N,80));img(N*1.15).crop((20,980,540,1500)).resize((160,160),Image.LANCZOS).save(O+'/card.webp',quality=86)
    outside()
    a,b=farmask(B+'m_000.exr',(844,390)),farmask(B+'m_046.exr',(844,390));Image.fromarray((np.stack([a,b,a*0],-1)*255).astype('u1')).save(O+'/far.webp',quality=90,method=5);print(sum(os.path.getsize(O+'/'+f) for f in os.listdir(O)))

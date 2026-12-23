# pack.py <out folder> [draft]: grade every frame and pack it for the page
import sys,struct,io;sys.path.insert(0,'/tmp/lab/kitchen');from grade import *
from concurrent.futures import ProcessPoolExecutor
O=sys.argv[1];draft=len(sys.argv)>2;qs=[1-(k/38)**2.1 for k in range(39)]+[-.35*(1-(1-u/8)**2) for u in range(1,9)]
def webp(o,q,w=None):
    i=img(o);i=i.resize((w,round(w*1688/780)),Image.LANCZOS) if w and i.width!=w else i;b=io.BytesIO();i.save(b,'WEBP',quality=q,method=5);return b.getvalue()
def back(k):
    f=f'{B}rew_{k:03d}.exr'
    if not os.path.exists(f): return None
    C,_=rd(f);far=farmask(f'{B}m_{k:03d}.exr',C.shape[:2]);age=float(np.clip((qs[k]-.45)/.55,0,1));return webp(grade(shot(C,far,age)),66,624)
def idle(k):
    f=f'{B}idle_{k:03d}.exr'
    if not os.path.exists(f): return None
    C,_=rd(f);far=farmask(f'{B}m_000.exr',C.shape[:2]);return grade(shot(C,far,1))
def pack(L,f): open(f,'wb').write(struct.pack('<I',len(L))+b''.join(struct.pack('<I',len(b)) for b in L)+b''.join(L));print(f,len(L),sum(map(len,L)))
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    with ProcessPoolExecutor(2) as ex: L=[b for b in ex.map(back,range(47)) if b]
    if L: pack(L,O+'/back.bin')
    I=[idle(k) for k in range(8)];I=[i for i in I if i is not None]
    if I:
        J=[I[0]]       # only what really moved is taken from the later pictures, so the room itself never shimmers
        for i in I[1:]: d=ndi.gaussian_filter(np.abs(i-I[0]).max(-1),2.5);m=ndi.gaussian_filter(ndi.maximum_filter((d>.035).astype('f4'),13),4)[...,None];J.append(I[0]*(1-m)+i*m)
        pack([webp(j,74) for j in J],O+'/idle.bin')
    W=grade(rd(B+'whole_000.exr')[0]);open(O+'/whole.webp','wb').write(webp(W,80))
    open(O+'/close.webp','wb').write(webp(grade(rd(B+'close_000.exr')[0],win=(.38,.84,.58,1)),82))
    if os.path.exists(B+'night_000.exr'): open(O+'/evening.webp','wb').write(webp(grade(rd(B+'night_000.exr')[0],exp=1.9),80))
    a,b=farmask(B+'m_000.exr',(844,390)),farmask(B+'m_046.exr',(844,390));Image.fromarray((np.stack([a,b,a*0],-1)*255).astype('u1')).save(O+'/far.webp',quality=90,method=5);print(sum(os.path.getsize(O+'/'+f) for f in os.listdir(O)))

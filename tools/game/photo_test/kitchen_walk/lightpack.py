import numpy as np,sys,os,json,ctypes as C,glob; sys.path.insert(0,'/home/user/turnwater-dev/tools/pipes/explore')
from denoise import cover
from PIL import Image,ImageDraw; from scipy.ndimage import distance_transform_edt as edt
s,o=sys.argv[1:3]; a=np.load(s); H,W=a.shape[:2]
q=np.load(f'raw{W}.npy'); k=q>=0
def rt(col,alb,nrm):
    lib=C.CDLL(next(p for p in glob.glob('/tmp/w5/oi/x/**/libOpenImageDenoise.so*',recursive=True))); P=C.c_void_p; Z=C.c_size_t
    def f(n,r,*g): x=getattr(lib,n); x.restype=r; x.argtypes=g; return x
    dev=f('oidnNewDevice',P,C.c_int)(0); f('oidnCommitDevice',None,P)(dev); fl=f('oidnNewFilter',P,P,C.c_char_p)(dev,b'RT'); dst=np.zeros_like(col); im=f('oidnSetSharedFilterImage',None,P,C.c_char_p,P,C.c_int,Z,Z,Z,Z,Z); keep=[]
    for n,b in ((b'color',col),(b'albedo',alb),(b'normal',nrm),(b'output',dst)): b=np.ascontiguousarray(b,'f4') if n!=b'output' else dst; keep.append(b); im(fl,n,b.ctypes.data,3,W,H,0,0,0)
    b=f('oidnSetFilterBool',None,P,C.c_char_p,C.c_bool); b(fl,b'hdr',True); b(fl,b'cleanAux',True); f('oidnCommitFilter',None,P)(fl); f('oidnExecuteFilter',None,P)(fl); m=C.c_char_p(); e=f('oidnGetDeviceError',C.c_int,P,C.POINTER(C.c_char_p))(dev,C.byref(m)); assert not e,m.value
    return dst
N=np.load('nrm.npy'); st=4096//W; k=(np.abs((N**2).sum(2)-1)<.4)[::st,::st]; d,(y,x)=edt(~k,return_indices=True); q=q[y,x]; a=a[y,x]; n=N[::st,::st][y,x]
R=np.repeat(np.random.default_rng(4).uniform(.35,.8,(q.max()+2,1)),3,1).astype('f4'); 
from scipy.ndimage import maximum as mx
ins=edt(k); wide=np.asarray(mx(ins,q,np.arange(q.max()+1)))[q]; mix=np.clip((wide-7)/9,0,1).astype('f4')
raw=np.load(s); z=np.nonzero((mix<1).any(1))[0]; acc=np.zeros_like(raw); ws=np.zeros((H,W),'f4'); k1=k.astype('f4'); rad=6
P_=np.load('pos.npy')[::st,::st]
for dy in range(-rad,rad+1):
    for dx in range(-rad,rad+1):
        if dy*dy+dx*dx>rad*rad: continue
        ys=slice(max(0,dy),H+min(0,dy)); yd=slice(max(0,-dy),H+min(0,-dy)); xs=slice(max(0,dx),W+min(0,dx)); xd=slice(max(0,-dx),W+min(0,-dx))
        w=np.exp(-(dy*dy+dx*dx)/18)*k1[ys,xs]*(q[ys,xs]==q[yd,xd])*np.clip((n[ys,xs]*n[yd,xd]).sum(2),0,1)**4; ws[yd,xd]+=w; acc[yd,xd]+=w[...,None]*raw[ys,xs]
g_=np.where(ws[...,None]>1e-3,acc/np.maximum(ws,1e-3)[...,None],a); b=rt(np.where(k[...,None],raw,g_),R[q+1],n); b=b*mix[...,None]+g_*(1-mix[...,None]); b=b*np.array([.94,1,1.1],'f4')*(d<12)[...,None]
A=json.load(open('uv.json')); c=np.load('tchart.npy'); Z=np.load('uv.npz'); M=np.concatenate([np.full(r['ni']//3,r['i']) for r in A['m']]); of=np.zeros(c.max()+1,int); of[c]=M; qm=of[q]; lum=b.mean(2)
from scipy.ndimage import labeled_comprehension as lc
ids=np.unique(M); med=np.zeros(ids.max()+1); med[ids]=lc(lum[k],qm[k],ids,np.median,float,0); fl=med[qm]*.6; u=(wide<4)&(lum<fl); b[u]*=(fl/np.maximum(lum,1e-4))[u][:,None].clip(1,40); q0=np.load(f'raw{W}.npy'); v=(q0>=0)&(of[q0]==445); v=edt(~v)<3; b[v]=.22 if 'eve' not in sys.argv[1] else (.05,.04,.035)
if 'eve' not in sys.argv[1]: g1=(b@np.array([.3,.59,.11],'f4'))[...,None]; b=(g1+(b-g1)*.4).astype('f4')
J_={m['i']:m for m in json.load(open('meta.json'))['meta']}; q0=np.load(f'raw{W}.npy'); q1=np.where(q0>=0,of[np.maximum(q0,0)],-1)
for i_ in ids:
    j_=k&(qm==i_); n_=j_.sum()
    if n_<50: continue
    m_=J_[i_]; sz=max(a-b_ for a,b_ in zip(m_['hi'],m_['lo'])); p75=np.percentile(b[j_],75,axis=0); w_=(qm==i_)&(d<12)
    if 430<i_<450 and m_['lo'][1]>.9 and m_['hi'][1]<2.5 and min(m_['hi'][0]-m_['lo'][0],m_['hi'][2]-m_['lo'][2])<.12: b[w_]=np.minimum(b[w_],.30 if 'eve' not in sys.argv[1] else 9)
    elif sz<.7: b[w_]=np.maximum(b[w_],p75*.38)
print('narrow',(mix[k]<1).mean(),'zero',(raw[k].sum(1)==0).mean())
top=2.0; e=(np.cbrt(np.clip(b/top,0,1))*255+.5).astype('u1')[::-1]; Image.fromarray(e).save('/tmp/ptb/game/public/next/home/laid/'+o); print('top',top,'mean',b[k].mean(0),'covered',k.mean())

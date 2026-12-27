# pack.py DIR : light as cube root of light/2, textures beside it
import numpy as np,sys,shutil,os; from PIL import Image
sys.path.insert(0,'/tmp'); d=sys.argv[1]; o='/tmp/ptb/game/public/tt/'
import ctypes as C,glob; from scipy.ndimage import distance_transform_edt as edt
def dn(a,k):
    H,W=a.shape[:2]; y,x=edt(~k,return_distances=False,return_indices=True); col=np.ascontiguousarray(a[y,x],'f4'); lib=C.CDLL(next(p for p in glob.glob('/tmp/w5/oi/x/**/libOpenImageDenoise.so*',recursive=True))); P=C.c_void_p; Z=C.c_size_t
    def f(n,r,*g): x=getattr(lib,n); x.restype=r; x.argtypes=g; return x
    dev=f('oidnNewDevice',P,C.c_int)(0); f('oidnCommitDevice',None,P)(dev); fl=f('oidnNewFilter',P,P,C.c_char_p)(dev,b'RT'); dst=np.zeros_like(col); im=f('oidnSetSharedFilterImage',None,P,C.c_char_p,P,C.c_int,Z,Z,Z,Z,Z)
    for n,b in ((b'color',col),(b'output',dst)): im(fl,n,b.ctypes.data,3,W,H,0,0,0)
    f('oidnSetFilterBool',None,P,C.c_char_p,C.c_bool)(fl,b'hdr',True); f('oidnCommitFilter',None,P)(fl); f('oidnExecuteFilter',None,P)(fl); return dst
try: import cv2
except ImportError: cv2=None
for f in ('cloth','things'):
    a=np.load(f'{d}/{f}.npy')[::-1].astype('f4')
    k=np.ones(a.shape[:2],bool) if f=='cloth' else (np.load(f'{d}/{f}_k.npy')[::-1] if os.path.exists(f'{d}/{f}_k.npy') else a.sum(-1)>1e-5); print(f,'light median',np.median(a[k],0),'99%',np.percentile(a[k],99)); m=k.astype('f4'); z=lambda q:q.reshape(q.shape[0]//2,2,q.shape[1]//2,2,-1).sum((1,3)); w=z(m[...,None]); a=np.minimum(a,np.percentile(a[k],99.7)); q=z(a*m[...,None])/np.maximum(w,1); k2=w[...,0]>0; from scipy.ndimage import gaussian_filter as gf
    q=dn(q,k2); q=dn(q,k2) if f=='cloth' else q; a=np.stack([np.asarray(Image.fromarray(q[...,c]).resize((a.shape[1],a.shape[0]),1)) for c in range(3)],-1) if f=='cloth' else np.stack([np.asarray(Image.fromarray(gf(q[...,c],.7)).resize((a.shape[1],a.shape[0]),2)) for c in range(3)],-1); g=(a@np.array([.3,.59,.11],'f4'))[...,None]; a=(g+(a-g)*.5)*np.clip(g/.10,.05,2.2)**.32
    Image.fromarray((np.cbrt(np.clip(a/2,0,1))*255+.5).astype('u1')).save(o+f+'.png')
for f in ('t.json','t.bin','bowl.png'): shutil.copy(f'{d}/{f}',o+f)
P='/tmp/w11/ph/'
for n in ('tea_set_01','ceramic_vase_02','wooden_cutting_board','food_pears_asian_01','periwinkle_plant','flower_ursinia'):
    t=f'{P}{n}/textures/{n}_'; im=Image.open(t+'diff_1k.jpg').convert('RGB')
    if n in('periwinkle_plant','flower_ursinia'): a=np.asarray(im); al=((a.max(-1)>22)*255).astype('u1'); im=Image.fromarray(np.dstack([a,al]))
    im.save(o+n+'.png'); Image.open(t+'nor_gl_1k.jpg').convert('RGB').save(o+n+'_n.png')
    r=t+'arm_1k.jpg'; 
    if os.path.exists(r): Image.open(r).convert('RGB').save(o+n+'_r.png')
    else: g=Image.open(t+'rough_1k.jpg').convert('L'); Image.merge('RGB',(g,g,Image.new('L',g.size))).save(o+n+'_r.png')
Image.open('/tmp/w11/breads_col.png').convert('RGB').save(o+'bread.png'); Image.open('/tmp/w11/breads_nor.png').convert('RGB').save(o+'bread_n.png'); Image.open('/tmp/w11/crumb.png').convert('RGB').save(o+'crumb.png')
import colorsys
def tone(f,sat,shift=None,gain=1):   # sat: how much colour stays
    a=np.asarray(Image.open(o+f+'.png').convert('RGB'),'f4')/255; g=(a@np.array([.3,.59,.11],'f4'))[...,None]; d=a-g
    if shift is not None: d=np.linalg.norm(d,axis=-1,keepdims=True)*np.array(shift,'f4')
    Image.fromarray((np.clip((g+d*sat)*gain,0,1)*255+.5).astype('u1')).save(o+f+'.png')
tone('wooden_cutting_board',.55,None,.85); tone('bread',.8)
for n_,s_ in (('periwinkle_plant',.62),('flower_ursinia',.78)):
    al=Image.open(o+n_+'.png').getchannel('A'); tone(n_,s_); t_=Image.open(o+n_+'.png'); t_.putalpha(al); t_.save(o+n_+'.png')
for a,b in (('d',''),('n','_n'),('r','_r')): Image.open(f'/tmp/w9/ph/gingham_check_{a}.jpg').convert('RGB').save(o+'gingham'+b+'.png')
a=np.asarray(Image.open(o+'gingham.png'),'f4')/255; g=a.mean(-1,keepdims=True); k=np.clip((a[...,1:2]-a[...,0:1])/.33,0,1); lum=a@np.array([.3,.59,.11],'f4'); wh=np.array([.80,.78,.73]); bl=np.array([.25,.345,.46]); t=np.clip((lum-.12)/.72,0,1.15)[...,None]; c=bl+(wh-bl)*t; Image.fromarray((np.clip(c,0,1)*255).astype('u1')).save(o+'gingham.png'); print('gingham lum',np.percentile(lum,[1,10,50,90,99]))

from scipy.ndimage import median_filter
import sys; sys.path.insert(0,'/tmp/w10'); from pg import *
from scipy.ndimage import map_coordinates,gaussian_filter,minimum_filter,maximum_filter,distance_transform_edt as edt
import os,functools
POS=np.load('/tmp/w10/pos.npy'); NRM=np.load('/tmp/w10/nrm.npy'); OK=np.abs((NRM**2).sum(2)-1)<.4; H_,W_=OK.shape; ii=np.flatnonzero(OK); PP=POS.reshape(-1,3)[ii]; NN=NRM.reshape(-1,3)[ii]
MESH=np.load('/tmp/w10/of.npy')[np.load('/tmp/w10/raw4096.npy').ravel()[ii]]
def state(): return dict(L=np.zeros((len(ii),3),'f4'),W=np.zeros(len(ii),'f4'))
def lin(im): return (np.asarray(im).astype('f4')/255)**2.2
def splat(S,cam,base,edit,gain=1.0,keep=1.2,fix=False,mask=()):
    d,PV,at,H=depth(cam); w=PP+H; v=at-w; r=np.linalg.norm(v,axis=1); cos=np.abs((v*NN).sum(1))/r; q=np.c_[w,np.ones(len(w))]@PV.T; x=(q[:,0]/q[:,3]*.5+.5)*780-.5; y=(.5-q[:,1]/q[:,3]*.5)*1440-.5
    k=(q[:,3]>0)&(x>2)&(x<777)&(y>2)&(y<1437)&(cos>.12); k=np.flatnonzero(k); xi=np.round(x[k]).astype(int); yi=np.round(y[k]).astype(int)
    dm=maximum_filter(d,3); see=r[k]<dm[yi,xi]*1.004+.008; near=minimum_filter(d,17); far=maximum_filter(d,5); edge=(far-near)[yi,xi]>.12*r[k]+.02; see&=~(r[k]>near[yi,xi]*1.03+.05); k=k[see]; edge=edge[see]
    lr=np.log2((lin(edit.resize((780,1440)))+.004)/(lin(base)+.004)); lr=np.stack([gaussian_filter(lr[...,c],.8) for c in range(3)],-1)
    if not fix: S['m']=np.median(lr[::4,::4].reshape(-1,3),0)
    lr=lr-S['m']*.85
    c=np.stack([map_coordinates(lr[...,j],[y[k],x[k]],order=1) for j in range(3)],1)*gain
    cl=MESH[k]==702; cm=np.zeros(d.shape,bool); cm[np.round(y[k[cl]]).astype(int),np.round(x[k[cl]]).astype(int)]=True; cm=maximum_filter(cm,5)
    lm=lr.mean(-1); bad=((lr[...,2]-lr[...,0]>.7)|(lm>1.15))&~cm&(edt(~cm)<45); bad=maximum_filter(minimum_filter(bad,2),11); dc,(yc,xc)=edt(~cm,return_indices=True); lo=np.abs(gaussian_filter(lm,5)-median_filter(lm[::8,::8],21).repeat(8,0).repeat(8,1)[:lm.shape[0],:lm.shape[1]]); add=maximum_filter((lo>1.25)&~cm,21); bad&=True; S['added']=float(add.mean()); bad|=(dc<70)&(d>d[yc,xc]*1.02+.03)&~cm; bad=bad.copy()
    hard=np.zeros(bad.shape,bool)
    for r_ in mask: hard[r_[1]:r_[3],r_[0]:r_[2]]=True
    sane=(cl|~bad[np.round(y[k]).astype(int),np.round(x[k]).astype(int)])&~hard[np.round(y[k]).astype(int),np.round(x[k]).astype(int)]; k=k[sane]; c=c[sane]; edge=edge[sane]
    b=np.minimum(np.minimum(x[k],777-x[k])/70,np.minimum(y[k],1437-y[k])/70).clip(.02,1); wt=(cos[k].clip(0,1)**2*(2.2/r[k].clip(1.2))**2*b*np.where(edge,.05,1)).astype('f4')
    cur=full(S)[k]
    if fix:  # a second look at the same picture: what is still missing
        S['L'][k]=cur+c*np.minimum(1,wt/(S['W'][k]+1e-6))[:,None]*.7
    else:
        old=S['W'][k]*keep; S['L'][k]=(cur*old[:,None]+(cur+c)*wt[:,None])/(old+wt)[:,None]; S['W'][k]+=wt
    S['L']=S['L'].clip(-1.9,1.9); return len(k)
QQ=np.load('/tmp/w10/raw4096.npy'); from scipy.ndimage import distance_transform_edt
_A=__import__('json').load(open('/tmp/w10/uv.json')); GR={}; _k={}
for r in _A['m']: GR[r['i']]=_k.setdefault((r['name'],r['ni0']) if r['name'] else r['i'],r['i'])
GID=np.unique(np.array([GR.get(m,m) for m in range(max(GR)+1)])[MESH],return_inverse=True)[1]; NG=GID.max()+1; SHELL=np.zeros(NG,bool); SHELL[GID[(MESH<=470)&(MESH!=445)]]=True
_q=np.load('/tmp/w10/raw4096.npy'); BLIND=edt(~((_q>=0)&(np.load('/tmp/w10/of.npy')[_q]==445)))<3
def full(S):
    L,W=S['L'],S['W']; w=np.minimum(W,.3); n=np.bincount(GID,w,NG); med=np.stack([np.bincount(GID,w*L[:,c],NG) for c in range(3)],1)/(n+3)[:,None]; g0=med.mean(1,keepdims=True); med=np.where(SHELL[:,None],g0*.6+(med-g0)*.2,med); e=.02; M=med[GID]; R=(L-M)*(W/(W+e))[:,None]; out=np.empty_like(L)
    A=np.zeros((H_*W_//16,4)); yy_,xx_=np.divmod(ii,W_); q=(yy_//4)*(W_//4)+xx_//4; wq=(W>0)*1.; m_=H_*W_//16
    for c in range(3): A[:,c]=np.bincount(q,R[:,c]*wq,m_)
    A[:,3]=np.bincount(q,wq,m_); A=A.reshape(H_//4,W_//4,4); g=np.stack([gaussian_filter(A[...,c],9,truncate=2.5) for c in range(4)],-1); g=g[...,:3]/(g[...,3:]+1.)
    g=g.reshape(-1,3)
    cv=(A[...,3]>0); inn=np.bincount(q,None,m_).reshape(H_//4,W_//4)>0; f=np.clip(edt(np.pad(cv|~inn,1,constant_values=True))[1:-1,1:-1]/14,0,1).reshape(-1)[q]; f=f*f*(3-2*f)
    return (M+(R-g[q]*.2*wq[:,None])*f[:,None]).astype('f4')
def write(S,name='look.png'):
    a=np.zeros((H_*W_,3),'f4'); a[ii]=full(S); a=a.reshape(H_,W_,3); dd,(yy,xx)=edt(~OK,return_indices=True); a=a[yy,xx]; a[BLIND]=0
    Image.fromarray(((a/4+.50196).clip(0,1)*255+.5).astype('u1')[::-1]).save('/tmp/ptb/game/public/next/home/laid/'+name); look(name)

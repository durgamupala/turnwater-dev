# shapes.py DIR OUT : table.py's result written for the phone: shapes (table.bin), one picture of all the ware, its light by morning and evening
import numpy as np,sys,json,pickle; from PIL import Image; from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf
import ctypes as C,glob
D,O=sys.argv[1:3]; S=pickle.load(open(D+'/shapes.pkl','rb')); L=lambda a:a@np.array([.3,.59,.11],'f4')
ROUGH={'tea_set_01':.2,'ceramic_vase_02':.32,'wooden_cutting_board':.55,'bread':.8,'crumb':.95,'bowl':.16,'food_pears_asian_01':.46}
def pieces(p):   # which loose piece each triangle belongs to
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components as cc
    _,i=np.unique(np.round(p.reshape(-1,3)*2e4).astype(int),axis=0,return_inverse=True); i=i.reshape(-1,3); n=i.max()+1; return cc(coo_matrix((np.ones(len(i)*2),(np.r_[i[:,0],i[:,1]],np.r_[i[:,1],i[:,2]])),(n,n)),directed=False)[1][i[:,0]]
def keep(D,k):   # drops triangles
    for a in list(D):
        if a in('m','cup'): D[a]=D[a][k]
        elif a!='mats': D[a]=D[a].reshape(len(k),3,-1)[k].reshape(k.sum()*3,-1) if D[a].ndim==2 else D[a][k]
head=dict(parts=[]); body=b''
def swap(a): return np.stack([a[:,0],a[:,2],-a[:,1]],-1)   # Blender's up is z, the house's is y
def part(name,p,n,uv,w,tri=None,col=()):
    global body
    p=p.astype('<f4'); n=n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-9); nn=np.c_[np.round(n*127),np.round(np.broadcast_to(w,len(p))*127)].astype('i1'); u=np.round(np.clip(uv,0,1)*65535).astype('<u2'); rows=np.concatenate([p.view('u1').reshape(len(p),-1),nn.view('u1').reshape(len(p),-1),u.view('u1').reshape(len(p),-1)]+[c.view('u1').reshape(len(p),-1) for c in col],1)
    if tri is None: _,i,inv=np.unique(rows,axis=0,return_index=True,return_inverse=True); ix=inv.ravel(); 
    else: i=np.arange(len(p)); ix=tri.ravel()
    t=ix.reshape(-1,3); q=p[i][t]; ok=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-12; ix=t[ok].ravel(); e=dict(name=name,nv=len(i),ni=len(ix),at=[]); assert len(i)<65536
    for a in (p,nn,u,*col): 
        e['at'].append(len(body)); body+=np.ascontiguousarray(a[i]).tobytes(); body+=b'\0'*(-len(body)%4)
    e['at'].append(len(body)); body+=ix.astype('<u2').tobytes(); body+=b'\0'*(-len(body)%4); head['parts'].append(e); print(name,len(i),'points',len(ix)//3,'triangles')
# the cloth: close rows where it hangs, wide ones where it lies; bends of the fine cloth stay in the normals
G=S['cloth'].copy(); d=np.hypot(G[...,0]+1.4,-G[...,1]-1.4); k=np.clip((.60-G[...,2])/.13,0,1)*np.clip((.30-d)/.18,0,1); G[...,0]+=.026*k; G[...,1]-=.026*k   # one corner had swung against the table's leg: held off it
ny,nx,_=G.shape; rows=lambda n:np.unique(np.r_[np.arange(0,19,2),np.arange(19,27),np.linspace(26,n-27,round((n-53)/7)+1).round().astype(int),np.arange(n-27,n-19),np.arange(n-19,n,2),n-1]); X,Y=rows(nx),rows(ny)
g=np.stack([gf(G[...,k],.7) for k in range(3)],-1); N=np.cross(np.gradient(g,axis=1),np.gradient(g,axis=0)); N*=np.sign(N[ny//2,nx//2,2]); y,x=np.meshgrid(Y,X,indexing='ij'); I=np.arange(y.size).reshape(y.shape); a,b,c,d=I[:-1,:-1],I[:-1,1:],I[1:,1:],I[1:,:-1]
P=swap(G[y,x].reshape(-1,3)); tri=np.stack([a,b,c,a,c,d],-1).reshape(-1,3); q=P[tri]; n=swap(N[y,x].reshape(-1,3))
if (np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])*n[tri[:,0]]).sum()<0: tri=tri[:,::-1]
part('cloth',P,n,np.c_[x.ravel()/(nx-1),y.ravel()/(ny-1)],.95,tri)
T=S['things']; g=pieces(T['p']); q=swap(T['p'].reshape(-1,3)).reshape(-1,3,3); drop=np.zeros(len(g),bool)
for i in np.unique(g):   # crumbs beside the board looked like white specks in the picture
    s=g==i
    if s.sum()<=80: v=q[s].reshape(-1,3); drop|=s&bool(np.ptp(v,0).max()<.009 and (abs(v[:,0].mean()+2.2)>.17 or abs(v[:,2].mean()-.755)>.075))
print('crumbs off the cloth',len(np.unique(g[drop]))); keep(T,~drop); w=np.array([next(ROUGH[k] for k in ROUGH if m.startswith(k)) for m in T['mats']])[T['m']].repeat(3); p,n=swap(T['p'].reshape(-1,3)),swap(T['n'].reshape(-1,3)); uv=T['uv_L'].reshape(-1,2); cup=T['cup'].repeat(3)>0
part('things',p[~cup],n[~cup],uv[~cup],w[~cup]); c=np.array(S['cup']); part('cup',p[cup]-c,n[cup],uv[cup],w[cup]); head['cup']=c.tolist(); print('cup from',(p[cup]-c).min(0).round(4),'to',(p[cup]-c).max(0).round(4))
q=p[~cup]; on=lambda x,z,r:q[np.hypot(q[:,0]-x,q[:,2]-z)<r][:,1]; top=float(np.median(G[40:-40,40:-40,2])); head['top']=round(top,4); head['well']=round(float(np.median(q[(np.hypot(q[:,0]+1.75,q[:,2]-.70)<.085)&(n[~cup][:,1]>.9)][:,1])),4); r=np.hypot(q[:,0]+1.75,q[:,2]-.70); print('cloth lies at',head['top'],'plate well',head['well'],'rim',on(-1.75,.70,.14).max(),'hem',G[...,2].min(),'lowest thing',q[:,1].min(),'cup',c)
# flowers: two pictures side by side, the light a ball in their place took from each side
F=S['flowers']; g=pieces(F['p']); q=swap(F['p'].reshape(-1,3)).reshape(-1,3,3); drop=np.zeros(len(g),bool)
for i in np.unique(g):   # one flower stood so far out that its thin stem was lost: it seemed to float
    s=g==i; v=q[s].reshape(-1,3)
    drop|=s&bool(v[:,0].mean()<-2.155 or (v[:,0].mean()<-2.105 and v[:,1].mean()<1.02))
keep(F,~drop); p,n=swap(F['p'].reshape(-1,3)),F['n'].reshape(-1,3); uv=F['uv_a'].reshape(-1,2).copy(); two=np.array(['ursinia' in m for m in F['mats']])[F['m']]; v=uv.reshape(-1,3,2); v[...,1]-=np.floor(v[...,1].min(1)+1e-4)[:,None]; v[...,0]-=np.floor(v[...,0].min(1)+1e-4)[:,None]; print('flower picture places',uv.min(0),uv.max(0)); uv=np.clip(uv,.002,.998); uv[:,0]=(uv[:,0]+two.repeat(3))/2
def sh(n): x,y,z=n.T; return np.stack([np.ones_like(x),x,y,z,x*y,y*z,3*z*z-1,x*z,x*x-y*y],1)
def seen(B,n): l=np.clip(sh(n)@B,.004,None); g=L(l)[:,None]; l=(g+(l-g)*.5); return np.c_[np.round(np.cbrt(np.clip(l/2,0,1))*255),np.full(len(n),255)].astype('u1')
nn=np.where(n[:,2:]<0,-n,n) ; lit=[seen(np.load(f'{D}/ball_{m}.npy'),nn*.6+np.array([0,0,.4])) for m in ('morning','evening')]
part('flowers',p,swap(n),uv,.6,col=lit)
j=json.dumps(head).encode(); j+=b' '*(-len(j)%4); open(O+'/table.bin','wb').write(np.array([len(j)],'<u4').tobytes()+j+body); print('table.bin',len(body))
# ---- pictures
def dn(a,k):   # Open Image Denoise
    H,W=a.shape[:2]; y,x=edt(~k,return_distances=False,return_indices=True); col=np.ascontiguousarray(a[y,x],'f4'); lib=C.CDLL(next(p for p in glob.glob('/tmp/w5/oi/x/**/libOpenImageDenoise.so*',recursive=True))); P=C.c_void_p; Z=C.c_size_t
    def f(n,r,*g): x=getattr(lib,n); x.restype=r; x.argtypes=g; return x
    dev=f('oidnNewDevice',P,C.c_int)(0); f('oidnCommitDevice',None,P)(dev); fl=f('oidnNewFilter',P,P,C.c_char_p)(dev,b'RT'); dst=np.zeros_like(col); im=f('oidnSetSharedFilterImage',None,P,C.c_char_p,P,C.c_int,Z,Z,Z,Z,Z)
    for n,b in ((b'color',col),(b'output',dst)): im(fl,n,b.ctypes.data,3,W,H,0,0,0)
    f('oidnSetFilterBool',None,P,C.c_char_p,C.c_bool)(fl,b'hdr',True); f('oidnCommitFilter',None,P)(fl); f('oidnExecuteFilter',None,P)(fl); return dst
save=lambda a,f,q=92:Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).save(f'{O}/{f}.webp',quality=q,method=4)
hole=np.load(D+'/things_colour.npz')['c'][::-1].astype('f4').sum(-1)<1e-3; used=~hole; half=used.reshape(1024,2,1024,2).any((1,3))
for m in ('morning','evening'):
    for f in ('cloth','things'):
        z=np.load(f'{D}/{f}_{m}.npz'); a=z['c'][::-1].astype('f4'); k=z['k'][::-1]; k=np.ones_like(k) if f=='cloth' else half; med=np.median(L(a[k])); a=np.minimum(a,np.percentile(a[k],99.7)); q=dn(a,k); g=L(q)[...,None]; q=(g+(q-g)*(.5 if m=='morning' else .75))*np.clip(g/(.10 if m=='morning' else med),.05,2.2)**.32; print(m,f,'median',med,np.median(q[k],0),'99%',np.percentile(q[k],99)); q=np.cbrt(np.clip(q/2,0,1)); H,W=q.shape[:2]; q=np.stack([np.asarray(Image.fromarray(q[...,c].astype('f4')).resize((W*3//4,H*3//4),1)) for c in range(3)],-1); save(q,f'{f}_{m}_n',95)
z=np.load(D+'/things_colour.npz'); a=z['c'][::-1].astype('f4'); k=used; y,x=edt(~k,return_distances=False,return_indices=True); a=a[y,x]   # linear light, as Cycles kept it
srgb=lambda a:np.where(a<.0031308,a*12.92,1.055*np.clip(a,1e-9,None)**(1/2.4)-.055); a=srgb(a)
mi=np.zeros(a.shape[:2],'u1'); from PIL import ImageDraw; im=Image.new('L',a.shape[1::-1]); dr=ImageDraw.Draw(im); kind=np.array([2 if 'cutting' in m else 3 if m=='bread' else 1 for m in T['mats']])[T['m']]; q=T['uv_L'].reshape(-1,3,2)*2048; q[...,1]=2048-q[...,1]
for t,kk in zip(q,kind): dr.polygon([tuple(v) for v in t],fill=int(kk),outline=int(kk))
mi=np.asarray(im); y,x=edt(mi==0,return_distances=False,return_indices=True); mi=mi[y,x]; g=L(a)[...,None]
for i,(sat,gain) in {2:(.55,.85),3:(.8,1)}.items(): a=np.where((mi==i)[...,None],(g+(a-g)*sat)*gain,a)
save(np.asarray(Image.fromarray((np.clip(a,0,1)*255+.5).astype('u1')).resize((1280,1280),1),'f4')/255,'things_d'); P='/tmp/w11/ph/'; pic=np.zeros((512,1024,4),'u1')
for i,(n,s) in enumerate((('periwinkle_plant',.62),('flower_ursinia',.78))):
    q=np.asarray(Image.open(f'{P}{n}/textures/{n}_diff_1k.jpg').convert('RGB'),'f4')/255; al=(q.max(-1)>22/255); y,x=edt(~al,return_distances=False,return_indices=True); q=q[y,x]; g=L(q)[...,None]; q=np.dstack([np.clip(g+(q-g)*s,0,1),al]); q=q.reshape(512,2,512,2,4).mean((1,3)); pic[:,i*512:i*512+512]=(q*255+.5).astype('u1')
Image.merge('RGBA',[Image.fromarray(pic[...,c]).resize((512,256),1) for c in range(4)]).save(O+'/flowers_d.webp',quality=92,exact=True)
a=np.asarray(Image.open('/tmp/w9/ph/gingham_check_d.jpg').convert('RGB'),'f4')/255; g=L(a); wh=np.array([.80,.78,.73]); bl=np.array([.25,.345,.46]); t=np.clip((g-.12)/.72,0,1.15)[...,None]; q=bl+(wh-bl)*t; q=np.stack([np.asarray(Image.fromarray(q[...,c].astype('f4')).resize((512,512),1)) for c in range(3)],-1); save(q,'check_d',88)

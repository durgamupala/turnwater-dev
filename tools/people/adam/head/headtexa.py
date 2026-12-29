# headtex.py WR.npz OUT.png UV.npz [SIZE]: her photographs laid on the clean head. New uv: MakeHuman's own unfolding with the face given most of the picture.
import sys,numpy as np,cv2,bpy; from scipy.interpolate import RBFInterpolator as RBF; from scipy.spatial import cKDTree; from mathutils.bvhtree import BVHTree
w=np.load(sys.argv[1]); d=np.load('ex.npz'); T=int(sys.argv[4]) if len(sys.argv)>4 else 2048; vi=w['vi']; V=w['V'][vi]; a=w['a']; vis=w['vis']; re=np.full(len(w['V']),-1); re[vi]=np.arange(len(vi)); ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
Qa=d['body|Q']; fm=(re[Qa]>=0).all(1); Q=re[Qa[fm]]; U=d['body|uv'][fm]*1400; U=np.stack([U[...,0],1400-U[...,1]],-1); c=U.mean(1); O=np.zeros_like(U)
def take(im,q,how):
    n=len(q); m=-(-n//4096)*4096; z=np.zeros((m,2),'f4'); z[:n]=q; r=[cv2.remap(im,z[i:i+4096*4096][:,0].reshape(-1,4096),z[i:i+4096*4096][:,1].reshape(-1,4096),how,borderMode=cv2.BORDER_REPLICATE).reshape(-1,im.shape[2]) for i in range(0,m,4096*4096)]; return np.concatenate(r)[:n]
def ramp(x,k): xs,ys=zip(*k); return np.interp(x,xs,ys)   # the face core is magnified
from scipy.interpolate import PchipInterpolator as PC
head=(c[:,0]>880)&(c[:,1]<1200)&(c[:,1]>250); fx=PC([250,520,640,722.5,805,925,1195],[.004,.17,.29,.5,.71,.83,.996]); fy=PC([890,1010,1130,1200,1300,1395],[.004,.11,.24,.45,.66,.735]); O[head]=np.stack([fx(U[head][...,1]),fy(U[head][...,0])],-1)
def put(m,x0,y0,x1,y1): u=U[m]; lo=u.reshape(-1,2).min(0); hi=u.reshape(-1,2).max(0); O[m]=np.array([x0,y0])+(u-lo)/(hi-lo)*[x1-x0,y1-y0]
chest=(c[:,1]<300)&(c[:,0]<800)&(c[:,0]>280); mouth=(c[:,1]>1200)&(c[:,0]>1000); eL=(c[:,0]<112); eR=(c[:,0]>=112)&(c[:,0]<230); put(chest,.004,.745,.62,.996); put(mouth,.64,.745,.84,.996); put(eL,.85,.745,.92,.86); put(eR,.93,.745,.996,.86); assert (head|chest|mouth|eL|eR).all(), (~(head|chest|mouth|eL|eR)).sum()
N=np.zeros_like(V); f=nr(np.cross(V[Q[:,2]]-V[Q[:,0]],V[Q[:,3]]-V[Q[:,1]])); [np.add.at(N,Q[:,j],f) for j in range(4)]; N=nr(N)
pos=np.zeros((T,T,3),'f4'); nrm=np.zeros((T,T,3),'f4'); hit=np.zeros((T,T),bool); part=np.zeros((T,T),'u1'); pid=np.where(head,1,np.where(chest,2,np.where(mouth,3,4)))
for i,q in enumerate(Q):
    for t in((0,1,2),(0,2,3)):
        p=O[i,list(t)]*T-.5; q3=q[list(t)]; x0,y0=np.floor(p.min(0)).astype(int)-2; x1,y1=np.ceil(p.max(0)).astype(int)+3; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,T),min(y1,T); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-9: continue
        gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; e=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D
        for tol,ow in((.25,False),(.002,True)):
            m=(b>-tol)&(e>-tol)&(b+e<1+tol)
            if not ow: m&=~hit[y0:y1,x0:x1]
            o=np.stack([1-b-e,b,e],-1)[m]; pos[gy[m],gx[m]]=o@V[q3]; nrm[gy[m],gx[m]]=o@N[q3]; hit[gy[m],gx[m]]=True; part[gy[m],gx[m]]=pid[i]
np.savez(sys.argv[3],O=O,fm=fm); H=np.where(hit); P=pos[H].astype(float); Nn=nr(nrm[H].astype(float)); print('texels',len(P))
# 1. the sculptor's colour, as the base
base=np.zeros((len(P),3),'f4')   # the sculpt's own colour is not used
tris=np.concatenate([Q[:,[0,1,2]],Q[:,[0,2,3]]]); B=BVHTree.FromPolygons(V.tolist(),tris.tolist()); G=lambda im,s:cv2.GaussianBlur(im,(0,0),s)
ear_=(d['body|grp|ears'][vi]>.5)[cKDTree(V).query(P,workers=-1)[1]]
LMN=N[cKDTree(V).query(np.nan_to_num(a[:468]))[1]]
XY={}
EARP={'close_side':[(500,385),(545,385),(580,420),(588,470),(560,540),(510,580),(475,605),(435,598),(428,560),(440,480),(470,420)],'head_right':[(1160,440),(1130,480),(1135,540),(1165,590),(1210,640),(1265,660),(1300,640),(1290,590),(1270,540),(1250,460),(1210,422)]}
def photo(name,lm,mirror,keep,extra=None):
    im=cv2.imread(f'ph/pics/{name}.png'); Hh,Ww=im.shape[:2]; P2=np.load(lm)[:468,:2].astype(float); A3=a[:468].copy()
    if mirror: im=im[:,::-1].copy(); P2[:,0]=Ww-1-P2[:,0]; A3=A3  # the marks swap sides below
    ok=~np.isnan(A3[:,0]); I=[i for i in range(468) if ok[i] and keep(i)]; q2=P2[I]; p3=A3[I]
    if mirror: p3=p3*[-1,1,1]   # her other side is taken as the mirrored one
    if extra: p3=np.r_[p3,np.array([e[0] for e in extra])*([-1,1,1] if mirror else [1,1,1])]; x2=np.array([e[1] for e in extra],float); x2=np.c_[Ww-1-x2[:,0],x2[:,1]] if mirror else x2; q2=np.r_[q2,x2]
    p3=p3.reshape(-1,3); q2=q2.reshape(-1,2); X3=np.ascontiguousarray(p3*[1,-1,-1]); q2=np.ascontiguousarray(q2); best=None
    for F in np.arange(2.2,5,.4)*Ww:
        K=np.array([[F,0,Ww/2],[0,F,Hh/2],[0,0,1.]]); r_,r,t=cv2.solvePnP(X3,q2,K,None,flags=cv2.SOLVEPNP_SQPNP); r,t=cv2.solvePnPRefineLM(X3,q2,K,None,r,t); e=np.linalg.norm(cv2.projectPoints(X3,r,t,K,None)[0][:,0]-q2,axis=1); e=np.sqrt((e**2).mean())
        if best is None or e<best[0]: best=(e,F,K,r,t)
    e,F,K,r,t=best; R=cv2.Rodrigues(r)[0]; cam=(-R.T@t).ravel()*[1,-1,-1]; print(name,'miss px',round(float(e),2),'lens',F/Ww,'camera',cam.round(2)); pr=lambda X:cv2.projectPoints(X*[1,-1,-1],r,t,K,None)[0][:,0]
    if name in('close_side','head_right') and 0: pass
    if name=='head_back':   # seen straight from behind
        cam=np.array([0,1.60,-1.7]); po=lambda X:np.c_[X[:,0]/(X[:,2]+1.7),X[:,1:2]*0+(X[:,1:2]-1.60)/(X[:,2:3]+1.7)]; q0=po(p3); sx=np.polyfit(q0[:,0],q2[:,0],1); sy=np.polyfit(q0[:,1],q2[:,1],1); print('back',sx.round(1),sy.round(1)); pr=lambda X:po(X)*[sx[0],sy[0]]+[sx[1],sy[1]]
    vd=nr(cam-P); fc=(Nn*vd).sum(1); j=np.where(fc>.05)[0]; xy=np.zeros((len(P),2)); xy[j]=pr(P[j]); _=0
    g=RBF(p3,q2-pr(p3),kernel='thin_plate_spline',smoothing=3)
    # warp worked out on the mesh, then read at the texels
    vw=g(V)*np.exp(-np.maximum(cKDTree(p3).query(V)[0]-.02,0)/.025)[:,None]; dd,nn=cKDTree(V).query(P[j],k=3,workers=-1); ww=1/(dd+1e-6); xy[j]+=(vw[nn]*ww[...,None]).sum(1)/ww.sum(1)[:,None]
    see=np.zeros(len(P)); 
    # who is hidden: depth picture from the mesh
    zv=V@np.array([0,0,0]); SZ=1024; pv=pr(V)+vw; dv=np.linalg.norm(cam-V,axis=1); Z=np.full((Hh,Ww),9e9)
    for tq in tris:
        p=pv[tq]; x0,y0=np.maximum(np.floor(p.min(0)).astype(int),0); x1,y1=np.minimum(np.ceil(p.max(0)).astype(int)+1,[Ww,Hh]); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-6 or x1<=x0 or y1<=y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; e_=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; m=(b>=-.01)&(e_>=-.01)&(b+e_<=1.01); z=dv[tq[0]]*(1-b-e_)+dv[tq[1]]*b+dv[tq[2]]*e_; S_=Z[y0:y1,x0:x1]; S_[m]=np.minimum(S_[m],z[m])
    ix=np.round(xy[j]).astype(int); ins=(ix[:,0]>3)&(ix[:,0]<Ww-4)&(ix[:,1]>3)&(ix[:,1]<Hh-4); ix=np.clip(ix,0,[Ww-1,Hh-1]); dz=np.linalg.norm(cam-P[j],axis=1); see[j]=ins*(dz<Z[ix[:,1],ix[:,0]]+.004)
    smp=np.zeros((len(P),3),'f4'); smp[j]=take(im.astype('f4'),xy[j],cv2.INTER_CUBIC)
    if name in EARP:   # the photograph's ear belongs on the ear and nowhere else
        p_=np.array(EARP[name],float); p_=p_*.7778+[260,60] if name=='close_side' else (p_-[900,0])*.6222+[250,80]; m_=np.zeros((Hh,Ww),'u1'); cv2.fillPoly(m_,[p_.astype(int)],255); m_=cv2.dilate(m_,np.ones((15,15))); see[j]*=~((m_[ix[:,1],ix[:,0]]>0)&~ear_[j]&(P[j,2]<.045))
    XY[name]=(j,xy[j]*1,see[j]*1); dbg=im.copy(); [cv2.circle(dbg,(int(x),int(y)),2,(0,255,0),-1) for x,y in pv[(N*nr(cam-V)).sum(1)>.05][::9]]; cv2.imwrite(f'/tmp/ht_{name}{int(mirror)}.jpg',dbg); return smp,see*np.clip(fc,0,1),fc
lm_=a[[13,14]].mean(0); inn_=((vis<1)&(np.abs(V[:,0])<.034)&(np.abs(V[:,1]-lm_[1])<.018)&(V[:,2]>.09))[cKDTree(V).query(P,workers=-1)[1]]
np.savez('/tmp/ht_base.npz',inn=inn_,ear=ear_,base=base,P=P,Nn=Nn,H=np.array(H),part=part)
earv=d['body|grp|ears'][vi]>.5; eL_=V[earv&(V[:,0]>0)]; eR_=V[earv&(V[:,0]<0)]; hi=lambda E:E[np.argmax(E[:,1])]; lo=lambda E:E[np.argmin(E[:,1])]; rr=lambda E:E[np.argmin(E[:,2])]
rim=set([10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109])
if __name__=='__main__':
    fr=photo('close','lm_close.npy',False,lambda i:i not in rim)
    sL=photo('close_side','lm_close_side.npy',False,lambda i:False,[(a[i],q) for i,q in ((263,(415,375)),(291,(352,567)),(358,(338,464)),(152,(349,688)),(168,(283,355)),(4,(253,468)),(0,(282,546)),(17,(295,597)),(300,(447,352)))]+[(hi(eL_),(668,363)),(lo(eL_),(619,525)),(rr(eL_),(713,402))])
    sR=photo('head_right','lm_head_right.npy',False,lambda i:False,[(a[i],q) for i,q in ((33,(654,352)),(61,(704,517)),(129,(713,447)),(152,(695,624)),(168,(729,326)),(4,(784,431)),(0,(753,484)),(17,(744,537)),(70,(623,332)))]+[(hi(eR_),(433,344)),(lo(eR_),(480,487)),(rr(eR_),(395,372))])
    hd=V[V[:,1]>1.60]; wl=hd[np.argmax(hd[:,0])]; wr=hd[np.argmin(hd[:,0])]; top=V[np.argmax(V[:,1])]
    bkp=photo('head_back','lm_close.npy',False,lambda i:False,[(hi(eL_),(322,346)),(hi(eR_),(695,344)),(lo(eL_),(352,469)),(lo(eR_),(662,465)),(rr(eL_),(315,372)),(rr(eR_),(702,376)),(top,(510,98)),(wl,(332,269)),(wr,(688,269))])
    j_,x_,s_=XY['close']; at=lambda q:P[j_[np.argmin(np.linalg.norm(x_-q,axis=1)+1e3*(s_<=0))]]; print('hairline',[at(q).round(3) for q in((505,183),(329,190),(664,170))])
    tp=photo('head_top','lm_close.npy',False,lambda i:False,[(a[i],q) for i,q in ((70,(371,635)),(300,(671,632)),(4,(512,768)))]+[(hi(eR_),(282,424)),(hi(eL_),(744,418)),(rr(eR_),(276,425)),(rr(eL_),(750,414)),(at((505,183)),(507,592)),(at((420,185)),(425,565)),(at((590,170)),(590,560)),(wl,(733,345)),(wr,(293,345))])
    np.savez('/tmp/ht.npz',**{k:v for n,x in(('fr',fr),('sL',sL),('sR',sR),('bk',bkp),('tp',tp)) for k,v in((n+'_c',x[0]),(n+'_s',x[1]),(n+'_f',x[2]))})
    o=[cv2.resize(cv2.imread(f'/tmp/ht_{n}0.jpg'),(700,700)) for n in('close','close_side','head_right','head_back','head_top')]; cv2.imwrite('/tmp/vwa/ht.jpg',np.vstack([np.hstack(o[:2]),np.hstack(o[3:5])]))

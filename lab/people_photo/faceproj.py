# faceproj.py LOW.npz PHOTO.png OUT.npz : lays the photograph on the thinned head: camera from 478 marks, small warp for the rest, soft edge, and the sculptor's own colour pulled to the photo's tone everywhere else
import bpy,sys,io,numpy as np,cv2,lm; from PIL import Image; from scipy.ndimage import gaussian_filter as G, map_coordinates as mc; from scipy.interpolate import RBFInterpolator as R; from mathutils.bvhtree import BVHTree
d=dict(np.load(sys.argv[1])); P3=np.load('head_lmw.npz')['P']; ph=np.asarray(Image.open(sys.argv[2]).convert('RGB'),'f4')/255; q=lm.face(sys.argv[2])[:,:2]; H,Wd=ph.shape[:2]; best=None
Q=np.ascontiguousarray(P3*[1.,-1,-1]); q=np.ascontiguousarray(q)
for f in np.arange(1.2,5,.2)*Wd:
    K=np.array([[f,0,Wd/2],[0,f,H/2],[0,0,1.]]); ok,r,t=cv2.solvePnP(Q,q,K,None,flags=cv2.SOLVEPNP_SQPNP); e=np.sqrt(((cv2.projectPoints(Q,r,t,K,None)[0][:,0]-q)**2).sum(1)).mean()
    if best is None or e<best[0]: best=(e,f,K,r,t)
e,f,K,r,t=best; print('camera: mean miss %.2f px, lens %.1f'%(e,f/Wd)); pr=lambda X:cv2.projectPoints(np.asarray(X,float)*[1,-1,-1],r,t,K,None)[0][:,0]
wr=R(P3,q-pr(P3),kernel='thin_plate_spline',smoothing=1e-3,neighbors=60)
col=np.asarray(Image.open(io.BytesIO(d['col'].tobytes())).convert('RGB'),'f4')/255; X=col.shape[0]; pos=np.zeros((X,X,3),'f4'); nor=np.zeros((X,X,3),'f4'); hit=np.zeros((X,X),bool)
UV=d['uv']*X-.5; V,N,F=d['V'],d['N'],d['F']
for a in F:   # rasterise every triangle in the picture
    p=UV[a]; x0,y0=np.floor(p.min(0)).astype(int)-1; x1,y1=np.ceil(p.max(0)).astype(int)+2; x0,y0=max(x0,0),max(y0,0); x1,y1=min(x1,X),min(y1,X); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
    if abs(D)<1e-9 or x1<=x0 or y1<=y0: continue
    gx,gy=np.meshgrid(np.arange(x0,x1),np.arange(y0,y1)); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; c=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; m=(b>-.15)&(c>-.15)&(b+c<1.15); o=np.stack([1-b-c,b,c],-1)[m]
    pos[gy[m],gx[m]]=o@V[a]; nor[gy[m],gx[m]]=o@N[a]; hit[gy[m],gx[m]]=True
I=np.argwhere(hit); p=pos[hit].astype(float); n=nor[hit]; n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9; Rm=cv2.Rodrigues(r)[0]; cam=(-Rm.T@t).ravel()*[1,-1,-1]; vd=cam-p; vd/=np.linalg.norm(vd,axis=1,keepdims=True); fc=(n*vd).sum(1)
xy=pr(p); near=(abs(p[:,0])<.11)&(p[:,1]>P3[152,1]-.05)&(p[:,2]>0); k=np.where(near&(fc>0))[0]; B=[wr(p[z]) for z in np.array_split(k,max(1,len(k)//40000))]; fade=np.exp(-np.clip(np.linalg.norm((p[k]-P3[4])*[1,.8,.8],axis=1)-.085,0,None)/.02); xy[k]+=np.concatenate(B)*fade[:,None]
bv=BVHTree.FromPolygons(V.tolist(),F.tolist()); see=np.zeros(len(p),bool); idx=np.where(fc>.12)[0]
for z in idx: see[z]=bv.ray_cast((p[z]+n[z]*.0012).tolist(),vd[z].tolist())[0] is None
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); inside=(xy[:,0]>2)&(xy[:,0]<Wd-3)&(xy[:,1]>2)&(xy[:,1]<H-3); w=ss(fc,.25,.55)*see*inside; sm=np.stack([mc(ph[...,c],[xy[:,1],xy[:,0]],order=1,mode='nearest') for c in range(3)],1)
w*=ss(-abs(p[:,0]),-.088,-.066)*ss(p[:,1],1.56,1.60)
wm=np.zeros((X,X),'f4'); wm[hit]=w; wm=np.minimum(wm,G(wm,4)*1.4).clip(0,1); si=col.copy(); pm=np.zeros_like(col); pm[hit]=sm
# tone: skin and hair of the sculpt pulled to the photo's
l=col[hit].mean(1); sat=col[hit].max(1)-col[hit].min(1); hair=ss(-l,-.36,-.24)*ss(-sat,-.12,-.05); good=w>.8
def tone(m): a=col[hit][m&good]; b=sm[m&good]; return np.median(b,0)/np.maximum(np.median(a,0),.02)
ts,th=tone(hair<.2),tone(hair>.8) if (good&(hair>.8)).sum()>200 else np.ones(3); print('skin x',ts.round(2),'hair x',th.round(2)); si[hit]=col[hit]*(ts*(1-hair[:,None])+np.minimum(th,.8)*hair[:,None]); out=si*(1-wm[...,None])+pm*wm[...,None]
from scipy.spatial import cKDTree
gd=np.where(w>.6)[0][::3]; un=np.where((w<.95)&(p[:,1]<P3[152,1]+.03)&(p[:,1]>1.40)&(p[:,2]>.0)&(abs(p[:,0])<.08))[0]; dd,nn=cKDTree(p[gd]).query(p[un],k=40); k=np.exp(-(dd/(dd[:,:1]*.7+.004))**2); fl=(sm[gd][nn]*k[...,None]).sum(1)/k.sum(1,keepdims=True); o_=out[hit]; yy_=np.clip((p[un][:,1]-(P3[152,1]-.012))/.042,0,1); mx=((1-w[un])*np.exp(-dd[:,0]/.03)*(1-yy_*yy_*(3-2*yy_)))[:,None]   # fades out up the jaw, no line in the beard; o_[un]=o_[un]*(1-mx)+fl*mx; out[hit]=o_
z=io.BytesIO(); Image.fromarray((out.clip(0,1)*255).astype('u1')).save(z,'PNG',compress_level=1); d['col']=np.frombuffer(z.getvalue(),'u1'); np.savez(sys.argv[3],**d); print('laid on',(w>.5).mean().round(2))

# headback.py IN.npz OUT.npz : the photo of the back of his head and neck laid on where the head faces away
import sys,io,numpy as np; from PIL import Image; from scipy.ndimage import map_coordinates as mc,distance_transform_edt as ed,gaussian_filter as G
ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1)); d=dict(np.load(sys.argv[1])); V,N,uv,F=d['V'],d['N'],d['uv'],d['F']; C=np.asarray(Image.open(io.BytesIO(d['col'].tobytes())).convert('RGB'),'f4').copy(); S=C.shape[0]
ph=np.asarray(Image.open('pics/head_back.png').convert('RGB'),'f4'); k=ph.shape[0]/480
pos=np.zeros((S,S,6),'f4'); hit=np.zeros((S,S),bool); UV=uv*S-.5
for a in F:
    p=UV[a]; lo=np.maximum(np.floor(p.min(0)).astype(int)-2,0); hi=np.minimum(np.ceil(p.max(0)).astype(int)+3,S); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
    if abs(D)<1e-9 or (hi<=lo).any(): continue
    gx,gy=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; c=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; m=(b>-.3)&(c>-.3)&(b+c<1.3); o=np.stack([1-b-c,b,c],-1)[m]; pos[gy[m],gx[m]]=o@np.c_[V[a],N[a]]; hit[gy[m],gx[m]]=True
p=pos[hit]; nz=p[:,5]/(np.linalg.norm(p[:,3:],axis=1)+1e-9); s=.00110; cz=.0
# the neck and head widths of the photo and of the sculpt differ a little: x is stretched level by level so the outlines meet
bg=np.median(ph[:80],axis=(0,1)); rb=np.stack([np.median(ph[:,int(4*k):int(16*k)],1),np.median(ph[:,-int(16*k):-int(4*k)],1)],1); M=np.minimum(abs(ph-rb[:,None,0]).sum(2),abs(ph-rb[:,None,1]).sum(2))>70; yy=np.arange(1.50,1.84,.01); rx=[]; 
for y in yy:
    r=int(((1.834-y)/s+55)*k); x=np.where(M[r])[0]; x=x[(x>60*k)&(x<420*k)]; q=V[(abs(V[:,1]-y)<.02)&(V[:,2]<.06)]; q=q if len(q) else V[abs(V[:,1]-y)<.03]; x=x if len(x) else np.array([200*k,276*k]); rx.append(((x.max()-x.min())/2/k/max(np.ptp(q[:,0])/2,.03) if y>1.58 else 1/s, (x.max()+x.min())/2/k if y>1.58 else 238))
rx=np.array(rx); X=(np.interp(p[:,1],yy,G(rx[:,1],1.5))-p[:,0]*np.interp(p[:,1],yy,G(rx[:,0],1.5))*.95)*k; Y=((1.834-p[:,1])/s+55)*k
q=np.stack([mc(ph[...,c],[Y,X],order=1,mode='nearest') for c in range(3)],1); old=C[hit]; front=(nz>.6)&(p[:,1]>1.50)&(p[:,1]<1.57); neck=(nz<-.6)&(p[:,1]>1.52)&(p[:,1]<1.58); t=np.median(old[front],0)/np.median(q[neck],0); print('tone',t.round(2)); w=(ss(-nz,-.12,.3))[:,None]; ear=ss(abs(p[:,0]),.074,.080)*ss(p[:,1],1.635,1.65)*(1-ss(p[:,1],1.735,1.75))*ss(p[:,2],-.03,-.015); w=w*(1-ear[:,None])   # ears keep their own sculpted colour
dark=q.mean(1)<70; q=np.where(dark[:,None],q*t.mean(),q*t)
C[hit]=old*(1-w)+q*w; i=ed(~hit,return_distances=False,return_indices=True); C=C[i[0],i[1]]; o=io.BytesIO(); Image.fromarray(C.clip(0,255).astype('u1')).save(o,'PNG',compress_level=1); d['col']=np.frombuffer(o.getvalue(),'u1'); np.savez(sys.argv[2],**d)

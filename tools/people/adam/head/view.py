# view.py GEO.npz OUT.jpg [yaw,yaw..] SIZE cx cy : plain pictures straight on
import bpy
import sys,numpy as np,cv2
def shot(V,F,col,cx,cy,size,n,yaw=0,light=(.3,.4,.85)):
    a=np.radians(yaw); R=np.array([[np.cos(a),0,-np.sin(a)],[0,1,0],[np.sin(a),0,np.cos(a)]]); P=(V)@R.T; X=(P[:,0]-cx)/size*n+n/2; Y=(cy-P[:,1])/size*n+n/2; t=np.stack([X,Y,P[:,2]],1)[F]; fn=np.cross(P[F[:,1]]-P[F[:,0]],P[F[:,2]]-P[F[:,0]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)+1e-12; l=(np.clip(fn@(np.array(light)/np.linalg.norm(light)),0,1)*.75+.25) if light is not None else np.ones(len(F)); Z=np.full((n,n),-9e9); im=np.full((n,n,3),200,'f4'); lo=np.floor(t[...,:2].min(1)).astype(int); hi=np.ceil(t[...,:2].max(1)).astype(int)+1
    o=np.where((fn[:,2]>0)&(hi>0).all(1)&(lo<n).all(1))[0]
    for i in o:
        p=t[i]; x0,y0=np.maximum(lo[i],0); x1,y1=np.minimum(hi[i],n)
        if x1<=x0 or y1<=y0: continue
        gx,gy=np.meshgrid(np.arange(x0,x1)+.0,np.arange(y0,y1)+.0); D=(p[1,0]-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(p[1,1]-p[0,1])
        if abs(D)<1e-9: continue
        b=((gx-p[0,0])*(p[2,1]-p[0,1])-(p[2,0]-p[0,0])*(gy-p[0,1]))/D; e=((p[1,0]-p[0,0])*(gy-p[0,1])-(gx-p[0,0])*(p[1,1]-p[0,1]))/D; z=p[0,2]*(1-b-e)+p[1,2]*b+p[2,2]*e; m=(b>=-.01)&(e>=-.01)&(b+e<=1.01)&(z>Z[y0:y1,x0:x1]); Z[y0:y1,x0:x1][m]=z[m]; c=col[i] if col.ndim==2 else None; im[y0:y1,x0:x1][m]=c*l[i]
    return im
if __name__=='__main__':
    d=np.load(sys.argv[1]); V,F=d['V'],d['F']; C=cv2.imdecode(d['col'],1); u=(d['uv'][F].mean(1)*C.shape[0]).astype(int).clip(0,C.shape[0]-1); fc=C[u[:,1],u[:,0]].astype('f4'); s=float(sys.argv[4]); cx,cy=float(sys.argv[5]),float(sys.argv[6]); r=[]
    for y in sys.argv[3].split(','): r.append(np.vstack([shot(V,F,fc,cx,cy,s,700,float(y),None),shot(V,F,fc*0+190,cx,cy,s,700,float(y))]))
    cv2.imwrite(sys.argv[2],np.hstack(r))

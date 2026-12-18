import numpy as np
def render(V, F, W=400, H=800, cam_yaw=0.0, color=(0.78,0.66,0.58), bbox=None):
    """Tiny z-buffer rasteriser: orthographic front view (y up, looking along -z), Lambert + rim."""
    V=np.asarray(V,float).copy()
    c,s=np.cos(cam_yaw),np.sin(cam_yaw)
    V=V@np.array([[c,0,-s],[0,1,0],[s,0,c]]).T
    if bbox is None:
        lo,hi=V.min(0),V.max(0)
    else: lo,hi=bbox
    scale=0.9*min(W/(hi[0]-lo[0]+1e-9), H/(hi[1]-lo[1]+1e-9))
    cx=(lo[0]+hi[0])/2; base=lo[1]
    P=np.stack([W/2+(V[:,0]-cx)*scale, H-0.05*H-(V[:,1]-base)*scale, V[:,2]],1)
    tri=V[F]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-12
    L=np.array([0.4,0.6,0.7]); L/=np.linalg.norm(L)
    shade=np.clip(n@L,0,1)*0.75+0.25*np.clip(n[:,2],0,1)+0.08
    img=np.ones((H,W,3))*np.array([0.93,0.93,0.95]); z=np.full((H,W),-1e9)
    T=P[F]
    order=np.argsort(T[:,:,2].mean(1))
    for i in order:
        t=T[i]; x0=int(max(0,np.floor(t[:,0].min()))); x1=int(min(W-1,np.ceil(t[:,0].max())))
        y0=int(max(0,np.floor(t[:,1].min()))); y1=int(min(H-1,np.ceil(t[:,1].max())))
        if x1<x0 or y1<y0: continue
        xs,ys=np.meshgrid(np.arange(x0,x1+1)+0.5,np.arange(y0,y1+1)+0.5)
        (ax,ay),(bx,by),(cx_,cy)=t[0,:2],t[1,:2],t[2,:2]
        d=(by-cy)*(ax-cx_)+(cx_-bx)*(ay-cy)
        if abs(d)<1e-12: continue
        w0=((by-cy)*(xs-cx_)+(cx_-bx)*(ys-cy))/d; w1=((cy-ay)*(xs-cx_)+(ax-cx_)*(ys-cy))/d; w2=1-w0-w1
        m=(w0>=0)&(w1>=0)&(w2>=0)
        if not m.any(): continue
        zz=w0*t[0,2]+w1*t[1,2]+w2*t[2,2]
        sub=z[y0:y1+1,x0:x1+1]; upd=m&(zz>sub)
        sub[upd]=zz[upd]
        img[y0:y1+1,x0:x1+1][upd]=np.array(color)*shade[i]
    return (np.clip(img,0,1)*255).astype(np.uint8)

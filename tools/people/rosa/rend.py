import numpy as np, open3d as o3d
def rend(parts,az,at,dist,h=0,S=520,fov=24):
    """parts: list of (P,F,uv or None,img HxWx3/4 u8 or colour)"""
    V=[];T=[];off=0;own=[];loc=[]
    for k,(P,F,uv,img) in enumerate(parts): V.append(P);T.append(F+off);off+=len(P);own+= [k]*len(F);loc+=list(range(len(F)))
    V=np.concatenate(V).astype('f4');T=np.concatenate(T).astype('u4');own=np.array(own);loc=np.array(loc)
    s=o3d.t.geometry.RaycastingScene();s.add_triangles(o3d.core.Tensor(V),o3d.core.Tensor(T))
    a=np.radians(az);at=np.array(at,float);e=at+dist*np.array([np.sin(a),h,np.cos(a)]);f=(at-e)/np.linalg.norm(at-e);r=np.cross(f,[0,1,0]);r/=np.linalg.norm(r);u=np.cross(r,f);t=np.tan(np.radians(fov/2))
    y,x=np.mgrid[0:S,0:S];x=(x+.5)/S*2-1;y=1-(y+.5)/S*2;d=f+(x*t)[...,None]*r+(y*t)[...,None]*u;d/=np.linalg.norm(d,axis=-1,keepdims=True)
    out=np.full((S,S,3),150.);O=np.broadcast_to(e,d.shape).copy();live=np.ones((S,S),bool)
    N=np.cross(V[T[:,1]]-V[T[:,0]],V[T[:,2]]-V[T[:,0]]);VN=np.zeros_like(V)
    for i in range(3): np.add.at(VN,T[:,i],N)
    VN/=np.linalg.norm(VN,axis=1,keepdims=True)+1e-12
    for _ in range(5):
        c=s.cast_rays(o3d.core.Tensor(np.concatenate([O,d],-1).astype('f4')));tt=c['t_hit'].numpy();p=c['primitive_ids'].numpy();b=c['primitive_uvs'].numpy();hit=np.isfinite(tt)&live
        if not hit.any(): break
        ids=p[hit];bb=b[hit];B=np.stack([1-bb.sum(1),bb[:,0],bb[:,1]],1);col=np.zeros((len(ids),3));al=np.ones(len(ids),bool)
        for k,(P,F,uv,img) in enumerate(parts):
            m=own[ids]==k
            if not m.any(): continue
            if uv is None or np.ndim(img)==1: col[m]=img
            else:
                q=(uv[F[loc[ids[m]]]]*B[m][...,None]).sum(1);H,W=img.shape[:2];px=img[np.clip((q[:,1]*H).astype(int),0,H-1),np.clip((q[:,0]*W).astype(int),0,W-1)];col[m]=px[:,:3]
                if img.shape[2]==4: al[m]=px[:,3]>110
        n=(VN[T[ids]]*B[...,None]).sum(1);n/=np.linalg.norm(n,axis=1,keepdims=True)+1e-9;dd=d[hit];n*=-np.sign((n*dd).sum(1))[:,None];L=e+np.array([1.2,1.5,0])+0*at;l=r*.5+u*.7-f*.6;l/=np.linalg.norm(l);sh=.45+.75*np.clip((n*l).sum(1),0,1)
        yy,xx=np.where(hit);out[yy[al],xx[al]]=np.clip(col[al]*sh[al][:,None],0,255);live[yy[al],xx[al]]=False;O[yy,xx]+=d[yy,xx]*(tt[hit][:,None]+1e-4)
        live&=np.isfinite(tt)
    return out.astype('u1')
def sheet(L,cols,f):
    import cv2
    S=L[0].shape[0];n=len(L);r=-(-n//cols);o=np.zeros((r*S,cols*S,3),'u1')
    for i,x in enumerate(L): o[i//cols*S:i//cols*S+S,i%cols*S:i%cols*S+S]=x
    cv2.imwrite(f,o[...,::-1])

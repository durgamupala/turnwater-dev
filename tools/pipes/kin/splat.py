import numpy as np
def vnormals(V,F):
    n=np.zeros_like(V); fn=np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]])
    for k in range(3): np.add.at(n,F[:,k],fn)
    return n/(np.linalg.norm(n,axis=1,keepdims=True)+1e-12)
def render(V,F,C,W=400,H=800,yaw=0.0,bbox=None,ss=2,bg=(0.93,0.93,0.95)):
    """Vectorised z-buffer point splat of dense meshes: samples faces at 6 barycentric points + verts."""
    c,s=np.cos(yaw),np.sin(yaw); R=np.array([[c,0,-s],[0,1,0],[s,0,c]])
    V=V@R.T; N=vnormals(V,F)
    lo,hi=bbox if bbox is not None else (V.min(0),V.max(0))
    Wi,Hi=W*ss,H*ss; sc=0.92*min(Wi/(hi[0]-lo[0]),Hi/(hi[1]-lo[1]))
    bary=np.array([[1,0,0],[0,1,0],[0,0,1],[1/3,1/3,1/3],[.6,.2,.2],[.2,.6,.2],[.2,.2,.6],[.5,.5,0],[0,.5,.5],[.5,0,.5]])
    P=np.einsum('bk,fkd->fbd',bary,V[F]).reshape(-1,3)
    Nn=np.einsum('bk,fkd->fbd',bary,N[F]).reshape(-1,3); Nn/=np.linalg.norm(Nn,axis=1,keepdims=True)+1e-12
    Cc=np.einsum('bk,fkd->fbd',bary,C[F]).reshape(-1,3)
    L=np.array([0.35,0.55,0.75]); L/=np.linalg.norm(L)
    sh=np.clip(Nn@L,0,1)*0.8+0.25+0.1*np.clip(Nn[:,1],0,1)
    col=np.clip(Cc*sh[:,None],0,1)
    x=((P[:,0]-(lo[0]+hi[0])/2)*sc+Wi/2).astype(int); y=(Hi*0.97-(P[:,1]-lo[1])*sc).astype(int)
    img=np.ones((Hi,Wi,3))*np.array(bg); zb=np.full(Hi*Wi,-1e9)
    for dx,dy in [(0,0),(1,0),(0,1),(1,1)]:
        xx,yy=x+dx,y+dy; ok=(xx>=0)&(xx<Wi)&(yy>=0)&(yy<Hi)
        lin=yy[ok]*Wi+xx[ok]; z=P[ok,2]; cc=col[ok]
        o=np.lexsort((z,lin)); lin,z,cc=lin[o],z[o],cc[o]
        last=np.r_[lin[1:]!=lin[:-1],True]; lin,z,cc=lin[last],z[last],cc[last]
        upd=z>zb[lin]; zb[lin[upd]]=z[upd]; img.reshape(-1,3)[lin[upd]]=cc[upd]
    img=img.reshape(H,ss,W,ss,3).mean((1,3))
    return (img*255).astype(np.uint8)

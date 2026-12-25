import numpy as np, cv2, json
G=json.load(open('/tmp/bram_geo.json'))
def mesh(k):
  g=G[k]; return np.array(g['p'],np.float32).reshape(-1,3),np.array(g['u'],np.float32).reshape(-1,2),np.array(g['i']).reshape(-1,3)
def uvmap(k,N):
  """per texel: place in 3D, normal, triangle"""
  p,u,t=mesh(k); P=np.zeros((N,N,3),np.float32); Nn=np.zeros((N,N,3),np.float32); T=np.full((N,N),-1)
  fn=np.cross(p[t[:,1]]-p[t[:,0]],p[t[:,2]]-p[t[:,0]]); fn/=np.maximum(np.linalg.norm(fn,axis=1,keepdims=True),1e-9)
  q=u*N-.5
  for i,(a,b,c) in enumerate(t):
    A,B,C=q[a],q[b],q[c]; lo=np.floor(np.minimum(np.minimum(A,B),C)-1).astype(int).clip(0); hi=(np.ceil(np.maximum(np.maximum(A,B),C)+1).astype(int)+1).clip(0,N)
    X,Y=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); d=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
    if abs(d)<1e-9 or X.size==0: continue
    v=((X-A[0])*(C[1]-A[1])-(Y-A[1])*(C[0]-A[0]))/d; w=((B[0]-A[0])*(Y-A[1])-(B[1]-A[1])*(X-A[0]))/d; m=(v>-.35)&(w>-.35)&(v+w<1.35); inside=(v>=0)&(w>=0)&(v+w<=1); m&=inside|(T[Y,X]<0)
    y,x=Y[m],X[m]; vv,ww=v[m][:,None],w[m][:,None]; P[y,x]=p[a]*(1-vv-ww)+p[b]*vv+p[c]*ww; Nn[y,x]=fn[i]; T[y,x]=i
  return P,Nn,T
def view(k,img,yaw=0,cen=(0,.86,0),half=.17,S=700):
  p,u,t=mesh(k); c,s=np.cos(yaw),np.sin(yaw); r=np.stack([p[:,0]*c-p[:,2]*s,p[:,1],p[:,0]*s+p[:,2]*c],1)-[0,cen[1],0]; q=np.stack([(r[:,0]/half+1)*S/2,(1-r[:,1]/half)*S/2],1)
  Z=np.full((S,S),-9.,np.float32); O=np.zeros((S,S,3),np.uint8); H,W=img.shape[:2]
  for a,b,cc in t:
    A,B,C=q[a],q[b],q[cc]; d=(B[0]-A[0])*(C[1]-A[1])-(B[1]-A[1])*(C[0]-A[0])
    if d>=0: continue
    lo=np.floor(np.minimum(np.minimum(A,B),C)).astype(int).clip(0,S); hi=(np.ceil(np.maximum(np.maximum(A,B),C)).astype(int)+1).clip(0,S)
    if (hi<=lo).any(): continue
    X,Y=np.meshgrid(np.arange(lo[0],hi[0]),np.arange(lo[1],hi[1])); v=((X-A[0])*(C[1]-A[1])-(Y-A[1])*(C[0]-A[0]))/d; w=((B[0]-A[0])*(Y-A[1])-(B[1]-A[1])*(X-A[0]))/d; z=r[a,2]*(1-v-w)+r[b,2]*v+r[cc,2]*w; m=(v>=0)&(w>=0)&(v+w<=1)&(z>Z[Y,X]); y,x=Y[m],X[m]
    uv=u[a]*(1-v[m]-w[m])[:,None]+u[b]*v[m][:,None]+u[cc]*w[m][:,None]; Z[y,x]=z[m]; O[y,x]=img[(uv[:,1]*H).astype(int).clip(0,H-1),(uv[:,0]*W).astype(int).clip(0,W-1)]
  return O

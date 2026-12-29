# boot_fit.py SCULPT.npz OUT.npz : the sculpted boot set straight: sole on the ground, toe forward (+z), lid over the opening cut off, fewer triangles
import sys,numpy as np,trimesh,cv2; from scipy.spatial import cKDTree
import bpy
s=np.load(sys.argv[1]); V=s['V'].astype(float); F=s['F']; uv=s['uv']; nr=lambda v:v/(np.linalg.norm(v,axis=-1,keepdims=True)+1e-12)
h=trimesh.Trimesh(*[trimesh.Trimesh(V,F,process=False).convex_hull.vertices,trimesh.Trimesh(V,F,process=False).convex_hull.faces]); best=None
# the ground: the plane the hull rests on with most sole near it, looking downward
pts=V[::5]
for n,a,c in zip(h.face_normals,h.area_faces,h.triangles_center):
    if n[1]>-.5 or a<1e-7: continue
    d_=(c-pts)@n; k=d_<.012; sc=k.sum()
    if best is None or sc>best[0]: best=(sc,n,c)
n=-best[1]; print('sole',best[0],'up',n.round(2))
for _ in range(5):
    d_=(V-best[2])@n; k=d_<.012+d_.min(); q=V[k]
z=nr(np.array([0,0,1.])-n*n[2]); x=np.cross(n,z); R=np.stack([x,n,z]); P=V@R.T; P[:,1]-=P[:,1].min(); lo=P[P[:,1]<.02][:,[0,2]]; c=lo.mean(0); w,U=np.linalg.eigh(np.cov((lo-c).T)); ax=U[:,1]
an=np.arctan2(ax[0],ax[1]); C,S=np.cos(an),np.sin(an); T=lambda P:np.c_[P[:,0]*C-P[:,2]*S,P[:,1],P[:,0]*S+P[:,2]*C]; P=T(P)
top=P[P[:,1]>P[:,1].max()*.8][:,2].mean(); mid=(P[:,2].min()+P[:,2].max())/2
if top>mid: P=P*[-1,1,-1]   # the shaft stands at the back
lo=P[P[:,1]<.02]; P-=[(lo[:,0].min()+lo[:,0].max())/2,0,P[:,2].min()]; print('size x y z',np.ptp(P,0).round(3),'yaw',np.degrees(an).round(1)); k=1/np.ptp(P[:,2]); P*=k
np.savez(sys.argv[2],V=P,F=F,uv=uv,col=s['col'],N=s['N'])

# undercap.py HEAD.npz CAP.npz : takes away the head where the cap hides it (hair must not come through the cloth)
import sys,numpy as np,bpy; from mathutils.bvhtree import BVHTree
d=dict(np.load(sys.argv[1])); c=np.load(sys.argv[2]); b=BVHTree.FromPolygons(c['V'].tolist(),c['F'].tolist()); V,F=d['V'],d['F']; lo=c['V'][:,1].min()
def deep(p):   # inside or above the cap's rim by 12 mm
    h=b.ray_cast(p.tolist(),(0,-1,0))[0]; return h is not None and p[1]-h.z*0-h.y>.012
k=np.array([deep(p) for p in V])|(V[:,1]>lo+.045); dead=k[F].all(1)|(V[F][:,:,1].max(1)>lo+.055); d['F']=F[~dead]; print('under the cap',dead.sum(),'left',(~dead).sum()); np.savez(sys.argv[1],**d)

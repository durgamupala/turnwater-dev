"""Does every roll really lie on something? python gaps.py <basket.glb> <mesh> <given.glb> <rolls.json>: for each roll the distance to the nearest thing below its middle, and how deep it goes into any other (mm)"""
import sys, json, numpy as np, trimesh
B, NAME, G, J = sys.argv[1:5]; g = trimesh.load(G, process=False).geometry; b = trimesh.load(B, process=False).geometry[NAME]; bp = trimesh.sample.sample_surface(b, 60000, seed=1)[0]; R = []
for k, x, y, z, *q in json.load(open(J)): m = g[k + '_mid'].copy(); m.merge_vertices(merge_tex=True, merge_norm=True); M = trimesh.transformations.quaternion_matrix([q[3], *q[:3]]); M[:3, 3] = x, y, z; m.apply_transform(M); R.append(m)
worst = 0; deep = 0
for i, m in enumerate(R):
    low = 1.; pts = trimesh.sample.sample_surface(m, 1500, seed=2)[0]; pts = pts[pts[:, 1] < m.centroid[1]]
    for j, o in enumerate(R):
        if i == j or np.linalg.norm(o.centroid - m.centroid) > .125: continue
        d = trimesh.proximity.signed_distance(o, pts); low = min(low, -d.max()); deep = max(deep, d.max())
    from scipy.spatial import cKDTree
    low = min(low, cKDTree(bp).query(pts)[0].min()); worst = max(worst, low)
print('rolls', len(R), 'widest gap under one %.1f mm' % (worst * 1000), 'deepest into another %.1f mm' % (deep * 1000))

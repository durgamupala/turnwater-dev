# Apply scan_face_tex.py's layout move to a scan-first figure's face geometry and swap in its new texture:
#   blender -b -P scan_face_warp.py -- SCAN_RIG_bl.glb warp.npz tex.png OUT_bl.glb
# warp.npz: Gaussian RBF centres C (world x, z of the front shot), weights Wc (world dx, dz), sigma, y_front (Head bone
# head y). Only the front of the head moves: full weight in front of the Head bone head (-Y = face), fading to 0 at it,
# times the Head weight; the texture rides on the UVs, so features move with no texture warp.
import bpy, sys, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, WZ, TEX, OUT = A[:4]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
Z = np.load(WZ); C, Wc, sg, yf = Z['C'], Z['Wc'], float(Z['sigma']), float(Z['y_front'])
Mw = np.array(so.matrix_world); Mi = np.linalg.inv(Mw)
co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
P = co @ Mw[:3, :3].T + Mw[:3, 3]
gi = so.vertex_groups['Head'].index; wh = np.zeros(len(P))
for v in me.vertices:
  for g in v.groups:
    if g.group == gi: wh[v.index] = g.weight
k = np.where(wh > 0.05)[0]; X = P[k][:, [0, 2]]
d2 = ((X[:, None] - C[None]) ** 2).sum(-1); D = np.exp(-d2 / (2 * sg * sg)) @ Wc
me.update(); nv = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('normal', nv); nv = nv.reshape(-1, 3) @ Mw[:3, :3].T
# silhouette verts (normal sideways) stay put: a sideways x move there widens the cheek outline into a straight edge
fr = np.clip((yf - 0.02 - P[k, 1]) / 0.08, 0, 1) ** 1.5 * wh[k] * np.clip((-nv[k, 1] - 0.25) / 0.45, 0, 1)
# weld-consistent: UV-split copies of one point have different island normals, so average the move over 1.5 mm (also closes coincident cut edges)
from mathutils import Vector
from mathutils.kdtree import KDTree
mvk = np.c_[D[:, 0] * fr, D[:, 1] * fr]; kd = KDTree(len(k))
for j, i in enumerate(k): kd.insert(Vector(P[i]), j)
kd.balance(); out = mvk.copy()
for j, i in enumerate(k): hs = kd.find_range(Vector(P[i]), 1.5e-3); out[j] = mvk[[h[1] for h in hs]].mean(0)
mvk = out; P[k, 0] += mvk[:, 0]; P[k, 2] += mvk[:, 1]; fr = np.linalg.norm(mvk, axis=1); D = np.c_[np.ones(len(k)), np.zeros(len(k))]
co = P @ Mi[:3, :3].T + Mi[:3, 3]; me.vertices.foreach_set('co', co.ravel()); me.update()
mv = np.linalg.norm(D * fr[:, None], axis=1)
mat = so.material_slots[0].material; img = next(nd.image for nd in mat.node_tree.nodes if nd.type == 'TEX_IMAGE' and nd.image)
new = bpy.data.images.load(TEX); new.pack()
for nd in mat.node_tree.nodes:
  if nd.type == 'TEX_IMAGE' and nd.image == img: nd.image = new
new.name = img.name
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SCAN_FACE_WARP', json.dumps({'moved_verts': int((mv > 1e-4).sum()), 'move_mm_p95_max': [round(float(np.percentile(mv[mv > 1e-4], 95)) * 1000, 2), round(float(mv.max()) * 1000, 2)]}))

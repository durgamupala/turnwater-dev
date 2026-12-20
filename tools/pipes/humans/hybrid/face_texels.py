# Face texels <-> a camera view (face/skin thread, 20 Dec). For the scan mesh of a rigged figure: every texel of the
# triangles seen from CAM (front-facing, in front, inside the image) gets its 3D point and its pixel in that camera, so
# image-space edits (eyes, lips, marks), placed with MediaPipe landmarks on the render, are written back into the
# scan texture exactly where they belong.
#   blender -b -P face_texels.py -- IN.glb CAM.json OUT.npz [MAX_DEPTH_M]
# OUT.npz: tex (H,W,3 uint8 of the scan base colour image, also saved as OUT_tex.png), tu, tv (texel ints), px, py
# (pixel floats), p (3D), ndv (normal . to camera), img (name of the image)
import bpy, sys, json, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, CJ, OUT = A[:3]; MAXD = float(A[3]) if len(A) > 3 else 1.2
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
c = json.load(open(CJ)); Mc = Matrix(c['mat']); rx, ry = c['rx'], c['ry']; sw = c['sensor']; f = c['lens']
swx, shy = (sw, sw * ry / rx) if rx >= ry else (sw * rx / ry, sw)
o = max((o for o in bpy.data.objects if o.type == 'MESH' and o.data.uv_layers), key=lambda o: len(o.data.vertices))
img = None
for m in o.data.materials:
  for n in (m.node_tree.nodes if m and m.node_tree else []):
    if n.type == 'TEX_IMAGE' and n.image and (img is None or n.image.size[0] > img.size[0]): img = n.image
W, H = img.size
dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); me = e.to_mesh(); Mw = np.array(o.matrix_world)
V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ Mw[:3, :3].T + Mw[:3, 3]
me.calc_loop_triangles(); LT = me.loop_triangles
T = np.empty(len(LT) * 3, int); LT.foreach_get('vertices', T); T = T.reshape(-1, 3)
TL = np.empty(len(LT) * 3, int); LT.foreach_get('loops', TL); TL = TL.reshape(-1, 3)
UV = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', UV); UV = UV.reshape(-1, 2)
Ci = np.array(Mc.inverted())
def proj(P):
  q = np.c_[P, np.ones(len(P))] @ Ci.T; z = -q[:, 2]
  return np.c_[(q[:, 0] / z * f / swx + 0.5) * rx, (0.5 - q[:, 1] / z * f / shy) * ry], z
pp, zz = proj(V)
cam = np.array(Mc.translation)
P3 = V[T]; nrm = np.cross(P3[:, 1] - P3[:, 0], P3[:, 2] - P3[:, 0]); nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
cen = P3.mean(1); vd = cam - cen; dist = np.linalg.norm(vd, axis=1); vd /= dist[:, None]
ndv = (nrm * vd).sum(1)
pc = pp[T].mean(1)
keep = (ndv > 0.05) & (dist < MAXD) & (pc[:, 0] > 0) & (pc[:, 0] < rx) & (pc[:, 1] > 0) & (pc[:, 1] < ry)
# visibility: ray from camera to the centroid must hit this triangle's surface first
bvh = BVHTree.FromPolygons([Vector(v) for v in V], T.tolist())
vis = np.zeros(len(T), bool)
for i in np.where(keep)[0]:
  d = Vector(cen[i] - cam); L = d.length; h = bvh.ray_cast(Vector(cam), d / L, L + 1e-3)
  vis[i] = h[0] is not None and (h[0] - Vector(cen[i])).length < 2e-3
tu, tv, PX, PY, PP, ND = [], [], [], [], [], []
for i in np.where(vis)[0]:
  uv = UV[TL[i]] * [W, H]; a, b, cc = uv
  x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
  if (x1 - x0) * (y1 - y0) > 40000 or x1 <= x0 or y1 <= y0: continue
  gx, gy = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5); g = np.c_[gx.ravel(), gy.ravel()]
  Mt = np.array([b - a, cc - a]).T
  if abs(np.linalg.det(Mt)) < 1e-9: continue
  l = np.linalg.solve(Mt, (g - a).T).T; w = np.c_[1 - l.sum(1), l]
  ins = (w > -1e-4).all(1)
  if not ins.any(): continue
  w = w[ins]; gg = g[ins]
  p3 = w @ P3[i]; q, _ = proj(p3)
  tu.append(np.floor(gg[:, 0]).astype(np.int32)); tv.append(np.floor(gg[:, 1]).astype(np.int32)); PX.append(q[:, 0]); PY.append(q[:, 1]); PP.append(p3); ND.append(np.full(len(w), ndv[i]))
tu, tv, PX, PY, PP, ND = [np.concatenate(x) for x in (tu, tv, PX, PY, PP, ND)]
tex = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(tex); tex = tex.reshape(H, W, 4)[::-1, :, :3]
tex8 = np.clip(tex * 255 + 0.5, 0, 255).astype(np.uint8)
tv_img = H - 1 - tv   # image rows top-down
np.savez_compressed(OUT, tu=tu, tv=tv_img, px=PX.astype(np.float32), py=PY.astype(np.float32), p=PP.astype(np.float32), ndv=ND.astype(np.float32), img=img.name, W=W, H=H)
from PIL import Image; Image.fromarray(tex8).save(OUT.replace('.npz', '_tex.png'))
print('FACE_TEXELS', OUT, len(tu), 'texels', int(vis.sum()), 'tris', img.name, W, H)

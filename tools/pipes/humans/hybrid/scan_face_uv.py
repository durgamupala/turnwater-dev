# Export, for the face of a rigged scan at rest, each face triangle's scan UVs and the MakeHuman UVs of the fitted D body
# at the same surface points, plus a soft face weight. scan_face_tex.py uses it to carry a donor-blended MakeHuman face
# texture onto the scan's own (8k) texture.   blender -b -P scan_face_uv.py -- SCAN_bl.glb D_base_bl.glb OUT.npz
import bpy, sys, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; SCAN, DB, OUT = A[:3]
def load(p):
  bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=p)
  return [o for o in bpy.data.objects if o.type == 'MESH']
def tri(o):
  me = o.data; M = np.array(o.matrix_world); V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
  me.calc_loop_triangles(); T = np.array([tuple(t.vertices) for t in me.loop_triangles]); TL = np.array([tuple(t.loops) for t in me.loop_triangles])
  uv = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uv); return V, T, TL, uv.reshape(-1, 2)
def headw(o):
  gi = o.vertex_groups['Head'].index; w = np.zeros(len(o.data.vertices))
  for v in o.data.vertices:
    for g in v.groups:
      if g.group == gi: w[v.index] = g.weight
  return w
d = max(load(DB), key=lambda o: len(o.data.vertices)); DV, DT, DTL, Duv = tri(d)
eyem = {i for i, m in enumerate(d.data.materials) if m and 'eye' in m.name.lower()}
pm = np.array([t.material_index for t in d.data.loop_triangles]) if False else None
d.data.calc_loop_triangles(); keep = np.array([d.data.polygons[t.polygon_index].material_index not in eyem for t in d.data.loop_triangles])
DT, DTL = DT[keep], DTL[keep]; bvh = BVHTree.FromPolygons([Vector(p) for p in DV], DT.tolist())
so = next(o for o in load(SCAN) if o.name.endswith('_scan')); SV, ST, STL, Suv = tri(so); wH = headw(so)
fh = SV[wH > 0.6]; earY = np.median(fh[:, 1]); zc = np.percentile(fh[:, 2], 1); zb = np.percentile(fh[:, 2], 78)
xw = 0.42 * (np.percentile(fh[:, 0], 97) - np.percentile(fh[:, 0], 3)); xc = np.median(fh[:, 0])
c = SV[ST].mean(1); face = (wH[ST].min(1) > 0.5) & (c[:, 1] < earY) & (np.abs(c[:, 0] - xc) < xw * 1.3) & (c[:, 2] > zc) & (c[:, 2] < zb + 0.02)
ST, STL = ST[face], STL[face]
vid = np.unique(ST); mh = np.zeros((len(SV), 2)); dist = np.full(len(SV), 9.0)
for i in vid:   # nearest D surface point -> barycentric -> MakeHuman UV
  q, n, fi, dd = bvh.find_nearest(Vector(SV[i]))
  if q is None: continue
  t = DT[fi]; p0, p1, p2 = DV[t]; v0, v1, v2 = p1 - p0, p2 - p0, np.array(q[:]) - p0
  d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01 + 1e-18
  bv = (d11 * d20 - d01 * d21) / den; bw = (d00 * d21 - d01 * d20) / den; bc = np.clip([1 - bv - bw, bv, bw], 0, 1); bc /= bc.sum()
  mh[i] = bc @ Duv[DTL[fi]]; dist[i] = dd
# soft face weight: 1 in the middle of the face, 0 toward ears / hairline / under the jaw
cx = np.abs(SV[:, 0] - xc) / xw; cz = np.clip((SV[:, 2] - zc) / 0.03, 0, 1) * np.clip((zb + 0.02 - SV[:, 2]) / 0.03, 0, 1)
w = np.clip((1.25 - cx) / 0.35, 0, 1) * cz * (dist < 0.02)
np.savez(OUT, suv=Suv[STL], mh=mh[ST], w=w[ST])
print('SCAN_FACE_UV', OUT, 'tris', len(ST), 'mean_dist_mm', round(float(np.median(dist[vid])) * 1000, 2))

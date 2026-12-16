# BODY_VOLUME (16 Dec; owner on Ama: seat/butt and bust not in proportion to her frame; measured: seat 3-4 cm and bust
# ~2.5 cm shallower front-to-back than her own scan, and FIT_TORSO_DEPTH only gained 0.5-1 cm): pose the rigged G body in
# the scan's own stance (fit.json scan_pose), align it rigidly to the scan torso, and measure along each torso vertex's
# normal how far the scan surface lies outside it. Push the REST body out by that gap minus the clothing allowance
# (VOL_CLOTH_MM 6: the scan wears shorts and a top), smoothed over the surface, capped at VOL_MAX_CM (4.5), only on the
# trunk (pelvis, spine_01-03, top of the thighs: not arms, hands, head, neck, feet). Shape keys move with the basis.
# Usage: blender -b -P body_volume.py -- G.glb fit.json scan.glb OUT.glb
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; GIN, FJ, SCAN, OUT = A[:4]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GIN); mine = list(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SCAN); scan_objs = [o for o in bpy.data.objects if o not in mine and o.type == 'MESH']
arm = next(o for o in mine if o.type == 'ARMATURE')
body = max((o for o in mine if o.type == 'MESH' and any(m and m.name.startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices))
me = body.data; rep = {}
dg = bpy.context.evaluated_depsgraph_get()
def evald(o):
  e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); M = np.array(o.matrix_world)
  a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a); a = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
  n = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('normal', n); n = n.reshape(-1, 3) @ M[:3, :3].T
  n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; f = [tuple(p.vertices) for p in m.polygons]; e.to_mesh_clear(); return a, n, f
# rest (unposed) normals of the body for the push
P0, N0, _ = evald(body)
# scan surface
SV, SF = [], []
for o in scan_objs:
  a, n, f = evald(o); off = len(SV); SV += [Vector(p) for p in a]; SF += [[i + off for i in t] for t in f]
sbvh = BVHTree.FromPolygons(SV, SF); SVa = np.array([v[:] for v in SV])
# pose the body in the scan stance
sp = json.load(open(FJ))['scan_pose']
for pb in arm.pose.bones:
  if pb.name in sp: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(sp[pb.name])
bpy.context.view_layer.update()
P, N, _ = evald(body)
nv = len(P)
# trunk region weights from the skin weights
names = [g.name for g in body.vertex_groups]; W = {}
for v in me.vertices:
  for g in v.groups: W.setdefault(names[g.group], np.zeros(nv))[v.index] = g.weight
ws = lambda *pre: sum((w for k, w in W.items() if k.startswith(pre)), np.zeros(nv))
trunk = ws('pelvis', 'spine_0') + ws('thigh') * 1.0
bad = ws('upperarm', 'lowerarm', 'hand', 'neck', 'Head', 'clavicle', 'calf', 'foot', 'ball', 'index', 'middle', 'ring', 'pinky', 'thumb')
pz = (arm.matrix_world @ arm.pose.bones['pelvis'].head).z if 'pelvis' in arm.pose.bones else np.median(P[:, 2])
reg = np.clip(trunk - bad, 0, 1)
reg[(ws('thigh') > 0.3) & (P[:, 2] < pz - 0.16)] = 0   # thighs only up at the seat
# rigid align posed body trunk -> scan (point-to-nearest Kabsch, translation + small rotation)
sel = np.nonzero(reg > 0.5)[0]; sel = sel[::max(1, len(sel) // 3000)]
R_ = np.eye(3); t_ = np.zeros(3)
for it in range(int(E('VOL_ICP', '15'))):
  Q = P[sel] @ R_.T + t_; T = np.array([sbvh.find_nearest(Vector(q))[0][:] for q in Q])
  d = np.linalg.norm(T - Q, axis=1); k = d < np.percentile(d, 80)
  a, b = Q[k], T[k]; ca, cb = a.mean(0), b.mean(0); U, S, Vt = np.linalg.svd((a - ca).T @ (b - cb))
  D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Ri = Vt.T @ D @ U.T; R_ = Ri @ R_; t_ = Ri @ (t_ - ca) + cb
rep['icp_mm_median'] = round(float(np.median(d)) * 1000, 1)
Pa = P @ R_.T + t_; Na = N @ R_.T
# gap along the normal to the scan's outer surface (ray from just inside, outward); scan normal must face the same way
MAXC = float(E('VOL_MAX_CM', '4.5')) / 100; CL = float(E('VOL_CLOTH_MM', '6')) / 1000
gap = np.zeros(nv); idx = np.nonzero(reg > 0.05)[0]
for i in idx:
  o = Vector(Pa[i] - Na[i] * 0.005); n = Vector(Na[i]); hit = sbvh.ray_cast(o, n, MAXC + CL + 0.02)
  if hit[0] is None: continue
  if hit[1].dot(n) < 0.3: continue   # an inner wall / the other side
  g = (hit[0] - Vector(Pa[i])).dot(n) - CL
  gap[i] = max(0.0, min(MAXC, g))
# smooth the gap field over the mesh (a scan fold or a hand on the hip must not dimple the body)
ed = np.array([e.vertices[:] for e in me.edges]); deg = np.bincount(ed.ravel(), minlength=nv).astype(float)
def lap(x, n, a=0.5):
  for _ in range(n):
    s = np.zeros(nv); np.add.at(s, ed[:, 0], x[ed[:, 1]]); np.add.at(s, ed[:, 1], x[ed[:, 0]])
    x = (1 - a) * x + a * s / np.maximum(deg, 1)
  return x
# hands resting on the hips in the scan pose hide the cloth surface there: drop gaps that jump from their neighbours
med = lap(gap.copy(), 6); gap = np.where(gap > med + 0.012, med, gap)
gap = lap(gap, int(E('VOL_SMOOTH', '25'))) * lap(reg, 8)
gap *= float(E('VOL_GAIN', '1.0'))
rep['push_mm'] = {'p50': round(float(np.median(gap[idx])) * 1000, 1), 'p95': round(float(np.percentile(gap[idx], 95)) * 1000, 1), 'max': round(float(gap.max()) * 1000, 1), 'verts': int((gap > 0.002).sum())}
# per region: how much the seat (back, below the waist) and the bust (front, chest) moved
bk = (Na[:, 1] > 0.5) & (P[:, 2] < pz + 0.05); fr = (Na[:, 1] < -0.5) & (P[:, 2] > pz + 0.25)
rep['seat_mm_p90'] = round(float(np.percentile(gap[bk & (reg > 0.5)], 90)) * 1000, 1) if (bk & (reg > 0.5)).any() else 0
rep['bust_mm_p90'] = round(float(np.percentile(gap[fr & (reg > 0.5)], 90)) * 1000, 1) if (fr & (reg > 0.5)).any() else 0
# back to rest, push along the rest normals (object space)
for pb in arm.pose.bones: pb.rotation_quaternion = Quaternion((1, 0, 0, 0))
bpy.context.view_layer.update()
Mi = np.array(body.matrix_world.inverted())[:3, :3]
dl = (N0 * gap[:, None]) @ Mi.T
if me.shape_keys:
  for kb in me.shape_keys.key_blocks:
    a = np.empty(nv * 3); kb.data.foreach_get('co', a); kb.data.foreach_set('co', (a.reshape(-1, 3) + dl).ravel())
a = np.empty(nv * 3); me.vertices.foreach_get('co', a); me.vertices.foreach_set('co', (a.reshape(-1, 3) + dl).ravel()); me.update()
for o in scan_objs: bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_extras=True, export_image_format='AUTO')
print('BODY_VOLUME', OUT, json.dumps(rep))

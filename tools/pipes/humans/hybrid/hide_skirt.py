# Tunic skirt panel (20 Dec, era I Ama): the wear pipeline cuts garments from a body envelope, so anything below the
# crotch follows each thigh (a long tunic came out as a romper with shorts legs). A real tunic skirt hangs as ONE tube
# around both thighs. This lofts that tube from under the tunic hem down to mid-thigh: per 1 cm slice, the 2D convex
# hull of the body's hip/thigh points (arms excluded) + ease + downward flare, ragged hem, side slits.
# Weights blend pelvis (top) -> nearest body vertex (bottom, x SKIRT_FOLLOW) so it rides the legs without tearing.
#   blender -b -P hide_skirt.py -- TUNIC_bl.glb D_base_bl.glb OUT_bl.glb     (tunic = make.py output on that D body)
# env SKIRT_OVERLAP_CM 5 (under the tunic hem), SKIRT_KNEE_FRAC 0.45 (0 = hip, 1 = knee), SKIRT_EASE_CM 1.8,
# SKIRT_FLARE_CM 3.5, SKIRT_SLIT_CM 14, SKIRT_N 96, SKIRT_FOLLOW 0.75, SKIRT_THICK_MM 2.
import bpy, sys, os, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, DB, OUT = A[0], A[1], A[2]
E = lambda k, d: float(os.environ.get(k, d))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=DB); newo = [o for o in bpy.data.objects if o not in before]
body = next(o for o in newo if o.type == 'MESH' and o.name.startswith('body'))
coat = next(o for o in bpy.data.objects if o.type == 'MESH' and o.parent == arm and o.name != 'body' and not o.name.endswith('_sewn'))
def bh(n): return arm.matrix_world @ arm.data.bones[n].head_local
def wpos(o): return np.array([o.matrix_world @ v.co for v in o.data.vertices])
P = wpos(body); gi = {g.index: g.name for g in body.vertex_groups}
W = [{gi[g.group]: g.weight for g in v.groups} for v in body.data.vertices]
armw = np.array([sum(w for n, w in d.items() if any(k in n for k in ('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky'))) for d in W])
C = wpos(coat); hem = float(np.percentile(C[:, 2], 1.5))   # tunic hem height (low percentile: the ragged hem dips)
zt = hem + E('SKIRT_OVERLAP_CM', '5') / 100
kz = float(bh('calf_l').z); hz = float(bh('thigh_l').z); zb = hz - (hz - kz) * E('SKIRT_KNEE_FRAC', '0.45')
N = int(E('SKIRT_N', '96')); ease = E('SKIRT_EASE_CM', '1.8') / 100; flare = E('SKIRT_FLARE_CM', '3.5') / 100
rows = max(4, int(round((zt - zb) / E('SKIRT_ROW_CM', '1.0') * 100))); zs = np.linspace(zt, zb, rows + 1)
leg = (armw < 0.2)
ang = np.linspace(0, 2 * math.pi, N, endpoint=False); U = np.stack([np.cos(ang), np.sin(ang)], 1)
def hull_r(Q, c):
  # radius of the 2D convex hull of Q around c along every direction in U
  from scipy.spatial import ConvexHull
  h = ConvexHull(Q); H_ = Q[h.vertices]; E_ = np.roll(H_, -1, 0); r = np.zeros(N)
  for k, u in enumerate(U):
    for a_, b_ in zip(H_, E_):
      e_ = b_ - a_; M_ = np.array([[u[0], -e_[0]], [u[1], -e_[1]]])
      if abs(np.linalg.det(M_)) < 1e-12: continue
      t, s_ = np.linalg.solve(M_, a_ - c)
      if t > 0 and -1e-6 <= s_ <= 1 + 1e-6: r[k] = max(r[k], t)
  return r
rng = np.random.default_rng(3); V = []; cprev = None; RR = []; CC = []
for i, z in enumerate(zs):
  m = leg & (np.abs(P[:, 2] - z) < 0.012)
  Q = P[m, :2]; c = Q.mean(0) if cprev is None else cprev   # one centre down the skirt (no wobble)
  cprev = c; RR.append(hull_r(Q, c)); CC.append(c)
# HANG (20 Dec v7 review: stacked ridges under the seat = the tube followed the body in under the buttocks): below
# each direction's widest point the hide hangs, it does not tuck in; it may narrow by SKIRT_TAPER_MM per 1 cm row
RR = np.array(RR); TP = E('SKIRT_TAPER_MM', '1.5') / 1000 * E('SKIRT_ROW_CM', '1.0')
for i in range(1, len(RR)): RR[i] = np.maximum(RR[i], RR[i - 1] - TP)
from scipy.ndimage import uniform_filter1d as _uf   # rows: hull radius noise row to row read as horizontal bands
for _ in range(int(E('SKIRT_RSMOOTH', '0'))): RR = _uf(RR, 5, axis=0, mode='nearest'); RR = _uf(RR, 3, axis=1, mode='wrap')
for i, z in enumerate(zs):
  c = CC[i]; t = i / rows; r = RR[i] + ease + flare * t ** 1.3
  FA = E('SKIRT_FOLDS_CM', '0') / 100   # soft hanging folds: radial waves that grow toward the hem (hide falls in a few broad folds)
  if FA > 0: r = r + FA * t ** 1.5 * (0.6 * np.sin(ang * 7 + 0.4) + 0.4 * np.sin(ang * 11 + 2.1))
  zz = np.full(N, z)
  if i == rows: zz = zz + E('SKIRT_HEM_CM', '0.6') / 100 * np.sin(ang * 7 + 1.3) * rng.uniform(0.6, 1, N)   # soft cut hem (spiky noise showed dark slivers)
  V += [(c[0] + r[k] * U[k, 0], c[1] + r[k] * U[k, 1], zz[k]) for k in range(N)]
# side slits: columns nearest +x / -x get no faces in the bottom SKIRT_SLIT_CM
slit_rows = int(round(E('SKIRT_SLIT_CM', '14') / 100 / ((zt - zb) / rows)))
side = {int(np.argmin(np.abs(ang - 0))), int(np.argmin(np.abs(ang - math.pi)))}
# extra slits (panel skirt): SKIRT_SLITS='deg:cm,deg:cm' at angles of this ring (same frame as the side slits)
extra = {}
for it in [t for t in os.environ.get('SKIRT_SLITS', '').split(',') if t]:
  a_, c_ = it.split(':'); k_ = int(np.argmin(np.abs(np.angle(np.exp(1j * (ang - math.radians(float(a_)))))))); extra[k_] = int(round(float(c_) / 100 / ((zt - zb) / rows)))
F = []
for i in range(rows):
  for k in range(N):
    if k in side and i >= rows - slit_rows: continue
    if k in extra and i >= rows - extra[k]: continue
    k2 = (k + 1) % N; F.append((i * N + k, i * N + k2, (i + 1) * N + k2, (i + 1) * N + k))
me = bpy.data.meshes.new('hide_coat_skirt'); me.from_pydata(V, [], F); me.update()
uvl = me.uv_layers.new(name='UVMap')
for p in me.polygons:
  ks = [vi % N for vi in p.vertices]; wrap = max(ks) - min(ks) > N // 2
  for li, vi in zip(p.loop_indices, p.vertices):
    i, k = divmod(vi, N); k = k + N if wrap and k < N // 2 else k
    uvl.data[li].uv = (k / N * 2.0, 1 - i / rows * 0.6)
sk = bpy.data.objects.new('hide_coat_skirt', me); bpy.context.scene.collection.objects.link(sk)
me.materials.append(coat.data.materials[0])
# weights: pelvis at the top -> nearest body vertex weights lower down
from scipy.spatial import cKDTree
kd = cKDTree(P[leg]); li_ = np.nonzero(leg)[0]; FOL = E('SKIRT_FOLLOW', '0.75')
for n in arm.data.bones.keys(): sk.vertex_groups.new(name=n)
X = np.array(V); _, nn = kd.query(X, k=6)
for vi_ in range(len(V)):
  i = vi_ // N; t = min(1.0, i / rows) * FOL; acc = {'pelvis': 1 - t}
  for j in nn[vi_]:
    for n, w in W[li_[j]].items(): acc[n] = acc.get(n, 0) + t * w / len(nn[vi_])
  s = sum(acc.values())
  for n, w in acc.items():
    if w / s > 0.01 and n in sk.vertex_groups: sk.vertex_groups[n].add([vi_], w / s, 'REPLACE')
# smooth the weights round the ring and down the rows: nearest-vertex weights flip from one thigh to the other at
# the centre front/back (hem stepped there when posed) and banded across the seat (stacked ridges)
names_ = [g.name for g in sk.vertex_groups]; Wm = np.zeros((len(V), len(names_)))
for g in sk.vertex_groups:
  for vi_ in range(len(V)):
    try: Wm[vi_, g.index] = g.weight(vi_)
    except RuntimeError: pass
Wg = Wm.reshape(rows + 1, N, -1)
for _ in range(int(E('SKIRT_WSMOOTH', '12'))):
  Wg = (Wg + np.roll(Wg, 1, 1) + np.roll(Wg, -1, 1)) / 3
  Wg[1:-1] = (Wg[1:-1] * 2 + Wg[:-2] + Wg[2:]) / 4
Wm = Wg.reshape(len(V), -1); Wm /= np.maximum(Wm.sum(1, keepdims=True), 1e-9)
for g in sk.vertex_groups:
  col = Wm[:, g.index]; on = np.nonzero(col > 0.005)[0]; off = np.nonzero(col <= 0.005)[0]
  if len(off): g.remove([int(i) for i in off])
  for i in on: g.add([int(i)], float(col[i]), 'REPLACE')
# outward normals, thickness, rig
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
cz = np.array([p.center for p in me.polygons]); nz = np.array([p.normal for p in me.polygons])
if np.mean(np.sum((cz[:, :2] - cprev) * nz[:, :2], 1)) < 0: me.flip_normals()
so = sk.modifiers.new('thick', 'SOLIDIFY'); so.thickness = E('SKIRT_THICK_MM', '2') / 1000; so.offset = -1
bpy.context.view_layer.objects.active = sk; bpy.ops.object.modifier_apply(modifier='thick')
sk.parent = arm; am = sk.modifiers.new('arm', 'ARMATURE'); am.object = arm
for p in me.polygons: p.use_smooth = True
for o in list(bpy.data.objects):
  if o not in (arm, sk): bpy.data.objects.remove(o)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_image_format='JPEG')
print('SKIRT_DONE', OUT, 'rows', rows, 'z', round(zt, 3), '->', round(zb, 3), 'verts', len(V)); os._exit(0)

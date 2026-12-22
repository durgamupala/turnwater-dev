# Re-weight the tunic skirt so it follows each thigh harder in wide strides (thigh pushed through the back panel in Dodge_F)
# weight = (1-f) pelvis + f * mean of the nearest dress_body leg verts' weights, f = FOL * t**PW (t = 0 at skirt top, 1 at hem),
# then smoothed in space (radius SM_CM, both solidify shells get the same weights, no centre-seam step)
import bpy, sys, os, numpy as np
from scipy.spatial import cKDTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: float(os.environ.get(k, d))
FOL = E('RW_FOL', '0.95'); PW = E('RW_PW', '0.6'); SM = E('RW_SM_CM', '4') / 100; IT = int(E('RW_IT', '3')); T0 = E('RW_T0', '0.15')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
sk = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_coat_skirt'))
db = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body'))
gi = {g.index: g.name for g in db.vertex_groups}
legn = ('thigh', 'calf')
P = np.array([db.matrix_world @ v.co for v in db.data.vertices])
Wd = [{gi[g.group]: g.weight for g in v.groups} for v in db.data.vertices]
leg = np.array([sum(w for n, w in d.items() if n.startswith(legn)) > 0.5 for d in Wd])
li = np.nonzero(leg)[0]; kd = cKDTree(P[li])
X = np.array([sk.matrix_world @ v.co for v in sk.data.vertices]); zt, zb = X[:, 2].max(), X[:, 2].min()
names = sorted({n for d in Wd for n in d} | {'pelvis'}); ix = {n: i for i, n in enumerate(names)}
W = np.zeros((len(X), len(names)))
_, nn = kd.query(X, k=6)
for i in range(len(X)):
  t = np.clip(((zt - X[i, 2]) / (zt - zb) - T0) / (1 - T0), 0, 1); f = FOL * t ** PW
  W[i, ix['pelvis']] += 1 - f
  for j in nn[i]:
    for n, w in Wd[li[j]].items(): W[i, ix[n]] += f * w / len(nn[i])
skd = cKDTree(X); nb = skd.query_ball_point(X, SM)
for _ in range(IT): W = np.array([W[b].mean(0) for b in nb])
BS = E('RW_BACK_SM_CM', '0') / 100
if BS > 0:   # back panel: smooth across the two thighs so the seat hangs as one panel instead of two lobes
  cy = X[:, 1].mean(); bk = np.clip((X[:, 1] - cy) / 0.04, 0, 1); nb2 = skd.query_ball_point(X, BS)
  Wb = np.array([W[b].mean(0) for b in nb2]); W = W * (1 - bk[:, None]) + Wb * bk[:, None]
W /= W.sum(1, keepdims=True)
for g in list(sk.vertex_groups): sk.vertex_groups.remove(g)
for n in names:
  col = W[:, ix[n]]; on = np.nonzero(col > 0.005)[0]
  if not len(on): continue
  g = sk.vertex_groups.new(name=n)
  for i in on: g.add([int(i)], float(col[i]), 'REPLACE')
PU = E('RW_PUSH_MM', '0') / 1000
if PU > 0:
  c = X[:, :2].mean(0); Mi = sk.matrix_world.inverted()
  for i, v in enumerate(sk.data.vertices):
    t = np.clip(((zt - X[i, 2]) / (zt - zb) - T0) / (1 - T0), 0, 1); d = X[i, :2] - c; d = d / max(np.linalg.norm(d), 1e-6)
    p = X[i].copy(); p[:2] += d * PU * t ** 1.2; v.co = Mi @ __import__('mathutils').Vector(p)
print('SKIRT_RW', len(X), 'groups', len(sk.vertex_groups), 'z', round(zt, 3), round(zb, 3))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

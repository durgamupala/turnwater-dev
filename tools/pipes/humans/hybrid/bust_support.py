# BUST_SUPPORT (16 Dec; owner on Ama: "nipple throwing out", "breast sagging"): under a top people wear support, so the
# bust reads as one round, lifted form, with no nipple point. On the rest G body (front of the chest, spine_02/03
# weighted, between the underbust and the armpit line): Taubin smoothing of the shape (BUST_ITERS 20, removes the
# nipple point and the scan's sag creases) and a lift of BUST_LIFT_CM (1.2) at the lower bust, fading out to nothing at
# the region's edge (soft weights, so no step at the collarbone or the ribs). Shape keys move with the basis.
# Usage: blender -b -P bust_support.py -- IN.glb OUT.glb
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
body = max((o for o in bpy.data.objects if o.type == 'MESH' and any(m and m.name.startswith('skin') for m in o.data.materials)), key=lambda o: len(o.data.vertices))
me = body.data; nv = len(me.vertices); M = np.array(body.matrix_world); Mi = np.linalg.inv(M)
co = np.empty(nv * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); P = co @ M[:3, :3].T + M[:3, 3]
nn = np.empty(nv * 3); me.vertices.foreach_get('normal', nn); N = nn.reshape(-1, 3) @ M[:3, :3].T; N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12
names = [g.name for g in body.vertex_groups]; W = {}
for v in me.vertices:
  for g in v.groups: W.setdefault(names[g.group], np.zeros(nv))[v.index] = g.weight
ws = lambda *pre: sum((w for k, w in W.items() if k.startswith(pre)), np.zeros(nv))
J = lambda b: np.array((arm.matrix_world @ arm.data.bones[b].head_local)[:])
s3, s2 = J('spine_03'), J('spine_02'); cl = J('clavicle_l'); cr = J('clavicle_r'); cx = (cl[0] + cr[0]) / 2
# bust band: from 3 cm under spine_02 to just under the clavicles, front-facing, between the nipple lines + margin
z0 = s2[2] - 0.03; z1 = (cl[2] + cr[2]) / 2 - 0.06; ul, ur = J('upperarm_l'), J('upperarm_r'); hw = abs(ul[0] - ur[0]) / 2 - 0.03   # clavicle heads sit at the sternum: width from the shoulders
yf = np.percentile(P[(P[:, 2] > z0) & (P[:, 2] < z1) & (np.abs(P[:, 0] - cx) < hw), 1], 3)   # front-most (-Y)
def ramp(x, a, b): return np.clip((x - a) / max(1e-6, b - a), 0, 1)
w = (ramp(P[:, 2], z0, z0 + 0.04) * (1 - ramp(P[:, 2], z1 - 0.05, z1)) * (1 - ramp(np.abs(P[:, 0] - cx), hw - 0.05, hw))
     * ramp(-N[:, 1], 0.1, 0.5) * np.clip(ws('spine_02', 'spine_03') * 1.5, 0, 1) * (1 - np.clip(ws('upperarm', 'clavicle', 'neck') * 2, 0, 1)))
w *= (P[:, 1] < yf + 0.09)   # front half of the chest only
w = w ** 0.8
ed = np.array([e.vertices[:] for e in me.edges]); deg = np.bincount(ed.ravel(), minlength=nv).astype(float)
def avg(X):
  s = np.zeros_like(X); np.add.at(s, ed[:, 0], X[ed[:, 1]]); np.add.at(s, ed[:, 1], X[ed[:, 0]]); return s / np.maximum(deg, 1)[:, None]
for _ in range(2):   # soften the weights themselves
  w = 0.5 * w + 0.5 * avg(w[:, None])[:, 0]
X = P.copy(); act = w > 0.01
for _ in range(int(E('BUST_ITERS', '20'))):
  for lam in (0.55, -0.58):
    L = avg(X) - X; X[act] += lam * w[act, None] * L[act]
# BUST_FILL (iterations, 0 = off): a bust under a top is one round mound, not the bare MakeHuman cone (apex point
# with hollows above and below it). An outward-only membrane in the facing direction (-Y) fills those hollows: each
# pass a vertex moves forward to its neighbours' mean if that is further forward, never back (like cloth bridging from
# the apex), weighted by the band. Taubin above then removes the point at the apex.
for _ in range(int(E('BUST_FILL', '0'))):
  A_ = avg(X); fwd = np.minimum(A_[:, 1] - X[:, 1], 0); X[act, 1] += (w * fwd)[act]
if int(E('BUST_FILL', '0')):
  for _ in range(int(E('BUST_ITERS', '20'))):
    for lam in (0.55, -0.58):
      L = avg(X) - X; X[act] += lam * w[act, None] * L[act]
# BUST_DOME_CM (radius of curvature, 0 = off): the bare MakeHuman bust is a small cone; under a top (and support)
# the real one reads as a full round mound (Ama's scan side view, 16 Dec). Envelope the band from the front with a
# paraboloid of that radius (a morphological dilation in the facing direction: each vertex may come forward to
# min_j y_j + r_ij^2 / 2R over the band, r measured across x/z), forward only, weighted by the band.
# BUST_FWD_CM (0 = off): more volume, forward at the apex height (bell, sigma 6 cm), for a bust smaller than the
# person's own scan (measure the side view against it: Ama 16 Dec ~1.2 cm).
F_ = float(E('BUST_FWD_CM', '0')) / 100
if F_ > 0:
  za = X[act][np.argmin(X[act, 1]), 2]
  X[act, 1] -= F_ * w[act] * np.exp(-((X[act, 2] - za) / 0.06) ** 2)
R_ = float(E('BUST_DOME_CM', '0')) / 100
if R_ > 0:
  ia = np.where(act)[0]; Q = X[ia]
  r2 = (Q[:, None, 0] - Q[None, :, 0]) ** 2 + (Q[:, None, 2] - Q[None, :, 2]) ** 2
  tgt = (Q[None, :, 1] + r2 / (2 * R_)).min(1)
  X[ia, 1] += w[ia] * np.minimum(tgt - Q[:, 1], 0)
  for _ in range(6):
    for lam in (0.55, -0.58):
      L = avg(X) - X; X[act] += lam * w[act, None] * L[act]
# BUST_NIPPLE_CM (radius, 0 = off): the MakeHuman nipple is a sharp ~1 cm cone that every garment step copies as a
# point through the top (owner: "nipple throwing out"). Find the front-most band vertex on each side and relax the
# surface round it (plain Laplacian, bell weight of that radius) until the point is gone.
Rn = float(E('BUST_NIPPLE_CM', '0')) / 100
if Rn > 0:
  g_ = np.zeros(nv)
  for sd in (X[:, 0] < cx, X[:, 0] >= cx):
    m_ = act & sd
    if m_.any():
      a_ = X[np.where(m_)[0][np.argmin(X[m_, 1])]]; g_ = np.maximum(g_, np.exp(-(np.linalg.norm(X - a_, axis=1) / Rn) ** 2))
  g_ *= act
  for _ in range(int(E('BUST_NIPPLE_ITERS', '40'))):
    X += 0.5 * g_[:, None] * (avg(X) - X)
  rep_n = round(float(g_.sum()), 1)
# lift: most at the lower bust (the sag), none at the top of the band
low = 1 - ramp(P[:, 2], z0 + 0.02, z1 - 0.02)
X[:, 2] += float(E('BUST_LIFT_CM', '1.2')) / 100 * w * low
d = X - P; rep = {'verts': int(act.sum()), 'moved_mm_p95': round(float(np.percentile(np.linalg.norm(d[act], axis=1), 95)) * 1000, 1), 'band_z': [round(z0, 3), round(z1, 3)]}
dl = d @ Mi[:3, :3].T
if me.shape_keys:
  for kb in me.shape_keys.key_blocks:
    a = np.empty(nv * 3); kb.data.foreach_get('co', a); kb.data.foreach_set('co', (a.reshape(-1, 3) + dl).ravel())
me.vertices.foreach_set('co', (co + dl).ravel()); me.update()
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=True, export_morph=True, export_extras=True, export_image_format='AUTO')
print('BUST_SUPPORT', OUT, json.dumps(rep))

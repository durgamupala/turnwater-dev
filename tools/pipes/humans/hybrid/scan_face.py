# Scan-first faces (owner 17 Dec chose to animate the real scan; HSRD consent covers data collection only, so the
# face we ship must not be the scanned person's). Shape: GNM Head v3 (Apache-2.0) is fitted to the scan's own face at
# rest, its identity blended with a random draw of the same size (as gnm_head.py), and the DIFFERENCE (new - fitted)
# moves the scan's face vertices, softened by GNM's face mask: the scan keeps its skin, pores and hair, the bones of the
# face change. Texture identity: scan_face_tex.py (donor blend).
#   blender -b -P scan_face.py -- GNM.npz D_BODY_bl.glb SCAN_RIG_bl.glb OUT_bl.glb [--mix 0.45] [--seed 7]
# Gates printed: fit_rms_mm (scan face) <= 4, id_distance >= 0.5, moved_mm_p95 (how far the face moved).
import bpy, sys, os, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BODY, SCAN, OUT = A[:4]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
MIX = float(opt('--mix', '0.45')); rng = np.random.default_rng(int(opt('--seed', '7'))); rep = {'mix': MIX}
Z = np.load(NPZ, allow_pickle=True)
T = Z['template_vertex_positions'].astype(np.float64); V = len(T)
BID = Z['vertex_identity_basis'].astype(np.float64)
if BID.shape[1] != V: BID = np.transpose(BID, (1, 0, 2))
TRI = Z['triangles'].astype(np.int64); GN = [str(x) for x in Z['vertex_group_names']]; VG = Z['vertex_groups']
if VG.shape[0] != V: VG = VG.T
def exact(*names):
  cols = [i for i, n in enumerate(GN) if n in names]; return (VG[:, cols].max(1) > 0.5) if cols else np.zeros(V, bool)
EYE = exact('scleras', 'irises', 'pupils', 'eye_interiors'); TEETH = exact('upper_teeth_and_gums', 'lower_teeth_and_gums')
TONGUE = exact('tongue', 'mouth_sock'); FACE = exact('hockey_mask'); SKIN = ~(EYE | TEETH | TONGUE)
NECK_Y = float(Z['template_joint_positions'][0, 1]) + 0.01; BUST = T[:, 1] < NECK_Y; TRI = TRI[~BUST[TRI].any(1)]
def to_bl(P): return np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
Tb = to_bl(T); Bb = np.stack([to_bl(b) for b in BID])
def world(o):
  M = np.array(o.matrix_world); a = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', a)
  return a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
def headw(o):
  gi = o.vertex_groups['Head'].index; w = np.zeros(len(o.data.vertices))
  for v in o.data.vertices:
    for g in v.groups:
      if g.group == gi: w[v.index] = g.weight
  return w
# ---- coarse placement on the fitted D body (it has eyes: the surest lock), as gnm_head.py
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BODY)
body = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices)); P = world(body); wH = headw(body)
eyem = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
eyev = np.array([v for p in body.data.polygons if p.material_index in eyem for v in p.vertices], int)
hv = P[wH > 0.5]; face_c = hv[hv[:, 1] < np.median(hv[:, 1])].mean(0)
X0 = Tb + (hv.mean(0) - Tb[SKIN].mean(0)); X0 = X0 + (face_c - X0[FACE].mean(0))
if len(eyev): X0 = X0 + (P[eyev].mean(0) - X0[EYE].mean(0))
OFF = X0[0] - Tb[0]
# ---- the scan's face (rest pose): Head-weighted scan vertices only
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SCAN)
scan = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); S = world(scan); sH = headw(scan)
sm = scan.data; sm.calc_loop_triangles(); ST = np.array([tuple(lt.vertices) for lt in sm.loop_triangles])
hf = ST[(sH[ST] > 0.5).all(1)]; bvh = BVHTree.FromPolygons([Vector(p) for p in S], hf.tolist())
s, R, t = 1.0, np.eye(3), np.zeros(3)
def place(X): return s * (X @ R.T) + t
def shape(idc): return place(Tb + np.tensordot(idc, Bb, 1) + OFF)
for it in range(30):   # similarity ICP of GNM's face mask onto the scan face (hair is outside the mask)
  Q = place(X0)[FACE][::3]; near = np.array([bvh.find_nearest(Vector(q))[0] for q in Q]); d = np.linalg.norm(Q - near, axis=1)
  k = d < np.percentile(d, 80); A_, B_ = Q[k], near[k]; ma, mb = A_.mean(0), B_.mean(0); U, _, Vt = np.linalg.svd((A_ - ma).T @ (B_ - mb)); dR = Vt.T @ U.T
  if np.linalg.det(dR) < 0: Vt[-1] *= -1; dR = Vt.T @ U.T
  ds = float(np.clip(np.sqrt(((B_ - mb) ** 2).sum() / max(((A_ - ma) ** 2).sum(), 1e-12)), 0.95, 1.05)); R = dR @ R; s *= ds; t = ds * (dR @ (t - ma)) + mb
fw = R @ np.array([0, -1.0, 0]); rep['face_yaw_deg'] = round(float(np.degrees(np.arctan2(fw[0], -fw[1]))), 1); rep['face_pitch_deg'] = round(float(np.degrees(np.arcsin(np.clip(fw[2], -1, 1)))), 1)   # rest-pose face direction (0 = straight ahead)
I = Bb.shape[0]; lam = float(opt('--lam', '0.02')); idv = np.zeros(I); fsel = np.nonzero(FACE & SKIN)[0][::2]
for it in range(6):   # regularised linear identity fit to the scan face
  X = shape(idv); tgt = np.array([bvh.find_nearest(Vector(X[i]))[0] for i in fsel]); d = np.linalg.norm(X[fsel] - tgt, axis=1); ok = d < max(0.006, np.percentile(d, 85))
  sel, tg = fsel[ok], tgt[ok]; base = place(Tb[sel] + OFF)
  J = np.stack([s * (Bb[:, i] @ R.T) for i in sel], 0).transpose(1, 0, 2).reshape(I, -1).T
  JJ = J.T @ J; idv = np.linalg.solve(JJ + lam * np.trace(JJ) / I * np.eye(I), J.T @ (tg - base).reshape(-1))   # ridge relative to the basis scale
rep['idv_norm'] = float(np.linalg.norm(idv)); rep['Bb_abs'] = float(np.abs(Bb).mean()); rep['nsel'] = int(len(sel))
X_fit = shape(idv); dd = np.array([bvh.find_nearest(Vector(q))[3] for q in X_fit[FACE & SKIN][::2]]); rep['fit_rms_mm'] = round(float(np.sqrt((dd ** 2).mean())) * 1000, 2)
rnd = rng.standard_normal(I); rnd *= np.linalg.norm(idv) / max(np.linalg.norm(rnd), 1e-9)
id_new = MIX * idv + (1 - MIX) * rnd; rep['id_distance'] = round(float(np.linalg.norm(id_new - idv) / max(np.linalg.norm(idv), 1e-9)), 3)
X_new = shape(id_new)
# soft face weight on GNM (mask grown + smoothed over its mesh), 0 on the skull so the scan's hair stays seated
w = FACE.astype(np.float64); nb = [[] for _ in range(V)]
for a, b, c in TRI: nb[a] += [b, c]; nb[b] += [a, c]; nb[c] += [a, b]
nbi = [np.array(n, int) if n else np.array([i], int) for i, n in enumerate(nb)]
for _ in range(int(opt('--soft', '10'))): w = np.array([0.5 * w[i] + 0.5 * w[nbi[i]].mean() for i in range(V)])
w = np.clip(w * 1.5, 0, 1); D = w[:, None] * (X_new - X_fit)
# ---- move the scan face: each scan head vertex near the fitted GNM surface takes the delta of its nearest GNM points
gk = KDTree(V)
for i, p in enumerate(X_fit): gk.insert(Vector(p), i)
rep['sH_n'] = int((sH > 0.3).sum()); rep['scan_face_z'] = [round(float(x), 3) for x in S[sH > 0.5].mean(0)]; rep['gnm_face_c'] = [round(float(x), 3) for x in X_fit[FACE].mean(0)]
rep['D_mm_max'] = round(float(np.linalg.norm(D, axis=1).max()) * 1000, 1); rep['w_max'] = round(float(w.max()), 2)
gk.balance(); NEAR = float(opt('--near-mm', '15')) / 1000; mv = np.zeros_like(S); moved = []
for i in np.nonzero(sH > 0.3)[0]:
  hits = gk.find_n(Vector(S[i]), 4)
  if not hits or hits[0][2] > NEAR * 2: continue
  ww = np.array([1 / (h[2] + 1e-4) for h in hits]); dl = (ww[:, None] * D[[h[1] for h in hits]]).sum(0) / ww.sum()
  fall = float(np.clip((2 * NEAR - hits[0][2]) / NEAR, 0, 1)) * min(1.0, sH[i] / 0.8); mv[i] = dl * fall
# weld-consistent (UV-split islands share positions): average by position
wk = KDTree(len(S))   # weld by 0.2 mm (UV-split copies are not always bit-identical: a 1e-5 grid left cracks once smoothed)
for i, p in enumerate(S): wk.insert(Vector(p), i)
wk.balance(); rep_ = np.arange(len(S))
for i in np.nonzero(sH > 0.05)[0]: rep_[i] = min(j for _, j, _ in wk.find_range(Vector(S[i]), 2e-4))
_, wid = np.unique(rep_, return_inverse=True); wid = wid.ravel()
acc = np.zeros((wid.max() + 1, 3)); np.add.at(acc, wid, mv); cnt = np.bincount(wid); mv = acc[wid] / cnt[wid, None]
# smooth the move over the welded scan surface (--smooth passes): the GNM delta has creases where its soft mask and
# the scan's hairline/nose sides disagree (a ridge across the forehead read as a scar)
NS = int(opt('--smooth', '0'))
if NS:
  ev = np.empty(len(sm.edges) * 2, np.int64); sm.edges.foreach_get('vertices', ev); ev = wid[ev.reshape(-1, 2)]; ev = ev[ev[:, 0] != ev[:, 1]]
  nw = wid.max() + 1; mw = acc / cnt[:, None]; deg = np.bincount(ev.ravel(), minlength=nw).astype(float)
  for _ in range(NS):
    sacc = np.zeros_like(mw); np.add.at(sacc, ev[:, 0], mw[ev[:, 1]]); np.add.at(sacc, ev[:, 1], mw[ev[:, 0]])
    mw = np.where(deg[:, None] > 0, 0.5 * mw + 0.5 * sacc / np.maximum(deg, 1)[:, None], mw)
  mv = mw[wid]
mag = np.linalg.norm(mv, axis=1); rep['moved_verts'] = int((mag > 1e-4).sum()); rep['moved_mm_p95'] = round(float(np.percentile(mag[mag > 1e-4], 95)) * 1000, 2) if (mag > 1e-4).any() else 0
M = np.array(scan.matrix_world); Sl = (S + mv - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
sm.vertices.foreach_set('co', Sl.ravel()); sm.update()
rep['gates'] = {'fit': rep['fit_rms_mm'] <= 4.0, 'original': rep['id_distance'] >= 0.5}
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SCAN_FACE', OUT, json.dumps(rep))

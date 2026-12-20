# SCAN-FIRST (17 Dec; owner chose "rig the real scan"): every part we rebuilt from the scan (MakeHuman body, GNM face,
# card hair, fabric clothes) read worse than the scan itself under the same light (turnwater/people/
# ama_vs_real_honest_17dec.jpg). So the figure IS the scan: its own surface, colour, clothes and hair, bound to the
# game skeleton. The fitted D body (fit_scan.py) only lends its skin weights and the scan stance:
#  1. pose the D armature in the scan stance (fit.json scan_pose), lock its pelvis onto the scan's (scan_joints) and
#     refine with a rigid ICP of the posed body onto the scan surface;
#  2. each scan vertex takes the weights of the nearest posed-body surface point (barycentric), smoothed over the scan
#     surface (welded by distance: the scan comes as UV-split islands), at most 4 bones;
#  3. unpose: rest = (sum_j w_j * Pose_j * Rest_j^-1)^-1 * p, so the scan stands in the skeleton's own rest pose and every
#     game clip plays on it unchanged;
#  4. write one skinned mesh '<id>_scan' (scan UVs + scan texture) on the game skeleton; the D body is dropped.
#   blender -b -P scan_rig.py -- D_base_bl.glb fit.json scan.glb OUT_bl.glb [ID]
# env: RIG_SMOOTH (weight smoothing passes, 6), RIG_ICP (iterations, 10)
import bpy, sys, os, json
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; DIN, FJ, SCAN, OUT = A[:4]; ID = A[4] if len(A) > 4 else 'ama'
E = lambda k, d: os.environ.get(k, d); rep = {}
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=DIN); mine = list(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=SCAN); scan_objs = [o for o in bpy.data.objects if o not in mine and o.type == 'MESH']
arm = next(o for o in mine if o.type == 'ARMATURE')
body = max((o for o in mine if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
fj = json.load(open(FJ))
def evald(o):
  e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); M = np.array(o.matrix_world)
  a = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', a); a = a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
  m.calc_loop_triangles(); t = np.array([tuple(lt.vertices) for lt in m.loop_triangles]); e.to_mesh_clear(); return a, t
# ---- 1. pose in the scan stance, lock onto the scan
for pb in arm.pose.bones:
  pb.rotation_mode = 'QUATERNION'
  if pb.name in fj['scan_pose'] and pb.name not in E('RIG_REST', '').split(','):
    q = Quaternion(fj['scan_pose'][pb.name])
    if pb.name in E('RIG_NOTWIST', '').split(','):   # keep the fit's swing (where the head sits), drop its twist about the bone
      tw = Quaternion((q.w, 0, q.y, 0)); tw.normalize(); q = q @ tw.inverted()
    pb.rotation_quaternion = q
# the fit can twist the neck wrongly (Ama 042: 38 deg): RIG_HEAD_YAW (deg, measured by scan_face.py face_yaw_deg on a first
# rig) is added half to neck_01, half to Head about their own long axis, so the unposed face looks straight ahead
HY = float(E('RIG_HEAD_YAW', '0'))
if HY:   # about the world vertical through each bone's head (a turn about the bone axis also rolled the head)
  bpy.context.view_layer.update(); up = (arm.matrix_world.inverted().to_3x3() @ Vector((0, 0, 1))).normalized()
  for n in ('neck_01', 'Head'):
    pb = arm.pose.bones[n]; piv = pb.head.copy(); Rm = Quaternion(up, np.radians(HY / 2)).to_matrix().to_4x4()
    pb.matrix = Matrix.Translation(piv) @ Rm @ Matrix.Translation(-piv) @ pb.matrix; bpy.context.view_layer.update()
bpy.context.view_layer.update()
Aw = np.array(arm.matrix_world)
def jhead(n): return (Aw @ np.append(np.array(arm.pose.bones[n].head), 1))[:3]
shift = np.array(fj['scan_joints']['pelvis']) - jhead('pelvis') if 'pelvis' in fj.get('scan_joints', {}) else np.zeros(3)
P, T = evald(body); P = P + shift
# scan in world
so = scan_objs[0]
if len(scan_objs) > 1:
  for o in scan_objs: o.select_set(True)
  bpy.context.view_layer.objects.active = so; bpy.ops.object.join()
Ms = np.array(so.matrix_world); sm = so.data
S = np.empty(len(sm.vertices) * 3); sm.vertices.foreach_get('co', S); S = S.reshape(-1, 3) @ Ms[:3, :3].T + Ms[:3, 3]
sm.calc_loop_triangles(); ST = np.array([tuple(lt.vertices) for lt in sm.loop_triangles]); TF = [lt.polygon_index for lt in sm.loop_triangles]
sbvh = BVHTree.FromPolygons([Vector(p) for p in S], ST.tolist())
R_ = np.eye(3); t_ = np.zeros(3); sel = np.arange(0, len(P), max(1, len(P) // 4000))
for it in range(int(E('RIG_ICP', '10'))):
  Q = P[sel] @ R_.T + t_; Tg = np.array([sbvh.find_nearest(Vector(q))[0][:] for q in Q])
  d = np.linalg.norm(Tg - Q, axis=1); k = d < np.percentile(d, 75); a, b = Q[k], Tg[k]
  ca, cb = a.mean(0), b.mean(0); U, _, Vt = np.linalg.svd((a - ca).T @ (b - cb))
  D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); Ri = Vt.T @ D @ U.T; R_ = Ri @ R_; t_ = Ri @ (t_ - ca) + cb
rep['icp_mm_median'] = round(float(np.median(d)) * 1000, 1)
# body (posed) -> scan:  x_scan = R_ (x_body + shift) + t_  ;  bring the scan into the posed armature's frame instead
Sb = (S - t_) @ R_ - shift          # R_ orthonormal: inverse = R_.T, row-vector form (S - t) @ R_
# ---- 2. weights from the nearest posed-body surface point
Pb, Tb = evald(body)
bbvh = BVHTree.FromPolygons([Vector(p) for p in Pb], Tb.tolist())
names = [g.name for g in body.vertex_groups]; nb = len(names)
Wb = np.zeros((len(body.data.vertices), nb), np.float32)
for v in body.data.vertices:
  for g in v.groups: Wb[v.index, g.group] = g.weight
Wb /= np.maximum(Wb.sum(1, keepdims=True), 1e-9)
# normals decide between touching parts (hand resting on the hip: the hip skin faces out, the palm faces in), so each
# scan vertex takes the nearest posed-body vertex whose normal agrees (RIG_NDOT), else the plain nearest
def vnorm(V, Tr):
  fn = np.cross(V[Tr[:, 1]] - V[Tr[:, 0]], V[Tr[:, 2]] - V[Tr[:, 0]]); n = np.zeros_like(V)
  for c in range(3): np.add.at(n, Tr[:, c], fn)
  return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
Nb = vnorm(Pb, Tb); Ns = vnorm(S, ST) @ R_    # scan normals into the body frame
bkd = KDTree(len(Pb))
for i, p in enumerate(Pb): bkd.insert(Vector(p), i)
bkd.balance(); NDOT = float(E('RIG_NDOT', '0.2')); ns = len(Sb); Ws = np.zeros((ns, nb), np.float32); dist = np.zeros(ns); flip = 0; PJ = np.zeros(ns, int); J0 = np.zeros(ns, int)
for i in range(ns):
  cand = bkd.find_n(Vector(Sb[i]), 24); pick = None
  for co, j, dd in cand:
    if Nb[j] @ Ns[i] > NDOT: pick = (j, dd); break
  if pick is None: pick = (cand[0][1], cand[0][2])
  elif pick[0] != cand[0][1]: flip += 1
  Ws[i] = Wb[pick[0]]; dist[i] = pick[1]; PJ[i] = pick[0]; J0[i] = cand[0][1]
rep['normal_picks'] = flip
rep['nearest_mm_p50_p95'] = [round(float(np.percentile(dist, q)) * 1000, 1) for q in (50, 95)]
# smooth over the scan surface, welded by distance (UV seams split the scan into islands)
kd = KDTree(ns)
for i, p in enumerate(Sb): kd.insert(Vector(p), i)
kd.balance(); weld = np.arange(ns)
for i in range(ns):
  for _, j, _ in kd.find_range(Vector(Sb[i]), 1e-5):
    if j < weld[i]: weld[i] = j
ed = np.concatenate([ST[:, [0, 1]], ST[:, [1, 2]], ST[:, [2, 0]]]); ed = weld[ed]; ed = ed[ed[:, 0] != ed[:, 1]]
# scan colour per vertex (for the backing), from a small copy of its texture
img = next((n.image for m in sm.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)
Cs = np.full((ns, 3), 0.2)
if img is not None:
  sm_img = img.copy(); sm_img.scale(1024, 1024); px = np.empty(1024 * 1024 * 4, np.float32); sm_img.pixels.foreach_get(px)
  px = px.reshape(1024, 1024, 4)[..., :3]; px = np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)
  uvl = sm.uv_layers.active.data; uv = np.empty(len(uvl) * 2); uvl.foreach_get('uv', uv); uv = uv.reshape(-1, 2)
  lv = np.empty(len(sm.loops), np.int64); sm.loops.foreach_get('vertex_index', lv)
  uvv = np.zeros((ns, 2)); uvv[lv] = uv
  xi = np.clip((uvv[:, 0] % 1) * 1023, 0, 1023).astype(int); yi = np.clip((uvv[:, 1] % 1) * 1023, 0, 1023).astype(int)
  Cs = px[yi, xi]; bpy.data.images.remove(sm_img)
# limb labels by growth over the scan surface: a loose sleeve or shirt hem hanging beside the arm is closer to the arm
# in space but joined to the torso on the surface. Seeds = scan points that sit on one limb of the posed body without
# doubt; every other point takes the label of the nearest seed ALONG THE SURFACE, then its weights from that limb only
if E('RIG_GROW', '1') == '1':
  from scipy.sparse import csr_matrix
  from scipy.sparse.csgraph import dijkstra
  def chain5(n):
    side = n[-1] if n[-2:] in ('_l', '_r') else ''
    if any(k in n for k in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'pinky', 'ring', 'thumb')): return 1 if side == 'l' else 2
    if any(k in n for k in ('thigh', 'calf', 'foot', 'ball')): return 3 if side == 'l' else 4
    return 0
  bch = np.array([chain5(n) for n in names]); Cw = np.zeros((len(Pb), 5))
  for c in range(5): Cw[:, c] = Wb[:, bch == c].sum(1)
  Dch = np.argmax(Cw, 1); conf = Cw.max(1)
  ckd = {}
  for c in range(5):
    ids = np.nonzero(Dch == c)[0]; t = KDTree(len(ids))
    for k, j in enumerate(ids): t.insert(Vector(Pb[j]), int(j))
    t.balance(); ckd[c] = t
  dc = np.array([[ckd[c].find(Vector(p))[2] for c in range(5)] for p in Sb])   # distance to each limb of the posed body
  own = Dch[PJ]; d_own = dc[np.arange(ns), own]; dc_o = dc.copy(); dc_o[np.arange(ns), own] = 9; gap = dc_o.min(1) - d_own
  # a seed sits on one limb and is clearly farther from every other (RIG_SEED_GAP_MM): a hem beside the hand is not
  # loose clothes stand off the torso (a T-shirt 2-6 cm), limbs are tight: the torso may seed farther out (RIG_SEED_CORE_MM)
  lim = np.where(own == 0, float(E('RIG_SEED_CORE_MM', '60')), float(E('RIG_SEED_MM', '15'))) / 1000
  seed = (d_own < lim) & (gap > float(E('RIG_SEED_GAP_MM', '35')) / 1000) & (conf[PJ] > 0.9) & (weld == np.arange(ns))
  le = np.linalg.norm(Sb[ed[:, 0]] - Sb[ed[:, 1]], axis=1) + 1e-6
  G = csr_matrix((np.r_[le, le], (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(ns, ns))
  # surface distance from each limb's seeds; the torso wins near-ties (RIG_CORE_BIAS_MM: a hem over the thigh is shirt)
  Dl = np.full((5, ns), np.inf)
  for c in range(5):
    sid = np.nonzero(seed & (own == c))[0]
    if len(sid): Dl[c] = dijkstra(G, indices=sid, min_only=True)
  Dl[0] -= float(E('RIG_CORE_BIAS_MM', '45')) / 1000
  lab = np.where(np.isfinite(Dl.min(0)), np.argmin(Dl, 0), own)[weld]
  moved_ = 0
  for i in np.nonzero(lab != Dch[PJ])[0]:
    j = ckd[lab[i]].find(Vector(Sb[i]))[1]; Ws[i] = Wb[j]; moved_ += 1
  rep['grow_seeds'] = int(seed.sum()); rep['grow_relabel'] = moved_
# scalp hair (dark, grey-ish, above the neck base) rides the head: weighted to the shoulders it tore away from the chin
# whenever the head turned (Ama 042). Springs come on top later.
HL = float(E('RIG_HAIR_LUMA', '0.12'))
if HL > 0:
  mx_, mn_ = Cs.max(1), Cs.min(1); sat_ = (mx_ - mn_) / np.maximum(mx_, 1e-6); lum_ = Cs @ np.array([0.2126, 0.7152, 0.0722])
  nz = (Aw @ np.append(np.array(arm.pose.bones['neck_01'].head), 1))[2]
  hair = (lum_ < HL) & (sat_ < float(E('RIG_HAIR_SAT', '0.3'))) & (Sb[:, 2] > nz - 0.03)
  # shaded dark skin under the chin passes the colour test too (forced to Head it tore when the head turned): below eye
  # level only points standing off the posed body (hair volume) count as hair; skin lies on it
  ez = (Aw @ np.append(np.array(arm.pose.bones['Head'].head), 1))[2] + 0.06
  # (grey hair lying on the shoulder beside the face is not skin: only tinted dark points count, RIG_HAIR_SKIN_SAT)
  for i in np.nonzero(hair & (Sb[:, 2] < ez) & (sat_ > float(E('RIG_HAIR_SKIN_SAT', '0.18'))))[0]:
    if bbvh.find_nearest(Vector(Sb[i]))[3] < float(E('RIG_HAIR_OFF_MM', '12')) / 1000: hair[i] = False
  hi = names.index('Head'); Ws[hair] = 0; Ws[hair, hi] = 1; rep['hair_verts'] = int(hair.sum())
  # hair lying on the shoulders (below the neck base) rides the upper chest only: led by the arm bones it lifted past
  # the mouth whenever the arm moved (Ama 042, dark smear beside the mouth in profile)
  njx = (Aw @ np.append(np.array(arm.pose.bones['neck_01'].head), 1))[:3]
  shh = (lum_ < HL) & (sat_ < float(E('RIG_SHOULDER_HAIR_SAT', '0.3'))) & ~hair & (Sb[:, 2] > nz - float(E('RIG_SHOULDER_HAIR_CM', '10')) / 100) & (np.linalg.norm(Sb[:, :2] - njx[:2], axis=1) < 0.22)
  if E('RIG_SHOULDER_HAIR', 'drop') == 'chest': s3 = names.index('spine_03'); Ws[shh] = 0; Ws[shh, s3] = 1
  if E('RIG_SHOULDER_HAIR_SKIN', '') == '1':   # dark skin passes the dark+low-sat test: keep warm-hued points (face/skin thread, 20 Dec)
    shh &= ~((Cs[:, 0] > Cs[:, 1] * 1.04) & (Cs[:, 1] >= Cs[:, 2] * 0.85) & (sat_ > 0.12))
  rep['shoulder_hair_verts'] = int(shh.sum())
Ww = np.zeros_like(Ws); np.add.at(Ww, weld, Ws); cnt = np.bincount(weld, minlength=ns).astype(np.float32); Ww /= np.maximum(cnt, 1)[:, None]
ed_all = ed; ed = ed[np.abs(Ww[ed[:, 0]] - Ww[ed[:, 1]]).sum(1) < 1.2]   # no smoothing across a palm/hip seam
deg = np.bincount(ed.ravel(), minlength=ns).astype(np.float32)
for _ in range(int(E('RIG_SMOOTH', '6'))):
  s = np.zeros_like(Ww); np.add.at(s, ed[:, 0], Ww[ed[:, 1]]); np.add.at(s, ed[:, 1], Ww[ed[:, 0]])
  m_ = deg > 0; Ww[m_] = 0.5 * Ww[m_] + 0.5 * s[m_] / deg[m_, None]
# the neck carries the turn between head and chest (Ama 042: the fit's 33 deg neck twist): spread it over the whole neck
# band (extra smoothing there only) so unposing does not tear the skin under the chin (RIG_NECK_SMOOTH passes)
NSM = int(E('RIG_NECK_SMOOTH', '0'))
if NSM:
  hz = (Aw @ np.append(np.array(arm.pose.bones['Head'].head), 1))[2]; nz2 = (Aw @ np.append(np.array(arm.pose.bones['neck_01'].head), 1))[2]
  nb_ = np.array([n in ('Head', 'neck_01', 'spine_03') for n in names]); zb = np.zeros(ns, np.float32); zb[weld] = Sb[:, 2]
  band = nb_[np.argmax(Ww, 1)] & (zb > nz2 - 0.03) & (zb < hz + 0.03)
  if HL > 0: hw_ = np.zeros(ns, bool); hw_[weld[hair]] = True; band &= ~hw_
  dga = np.bincount(ed_all.ravel(), minlength=ns).astype(np.float32)
  for _ in range(NSM):   # all edges: the chin/collar jump is exactly what the seam filter above keeps out
    s = np.zeros_like(Ww); np.add.at(s, ed_all[:, 0], Ww[ed_all[:, 1]]); np.add.at(s, ed_all[:, 1], Ww[ed_all[:, 0]])
    m_ = band & (dga > 0); Ww[m_] = 0.5 * Ww[m_] + 0.5 * s[m_] / dga[m_, None]
  rep['neck_band'] = int(band.sum())
Ws = Ww[weld]
# shoes are stiff: the toe bend (ball_*) crumpled the scanned sneakers in every stride. Below RIG_SHOE_CM above the
# ground, points led by a foot/ball bone ride the foot bone alone (the shoe pivots at the ankle as one piece)
SH = float(E('RIG_SHOE_CM', '12')) / 100
if SH > 0:
  gz = Sb[:, 2].min()
  for side in ('l', 'r'):
    fb = [names.index(n) for n in ('foot_' + side, 'ball_' + side) if n in names]
    if len(fb) < 1: continue
    top = np.argmax(Ws, 1); k = np.isin(top, fb) & (Sb[:, 2] < gz + SH)
    Ws[k] = 0; Ws[k, names.index('foot_' + side)] = 1; rep['shoe_rigid_' + side] = int(k.sum())
# keep 4 strongest
idx4 = np.argsort(-Ws, 1)[:, :4]; W4 = np.take_along_axis(Ws, idx4, 1); W4 /= np.maximum(W4.sum(1, keepdims=True), 1e-9)
# ---- 3. unpose (armature space)
Ainv = np.linalg.inv(Aw)
Bm = {}
for j, n in enumerate(names):
  if n in arm.pose.bones:
    pb = arm.pose.bones[n]; Bm[j] = np.array(pb.matrix) @ np.linalg.inv(np.array(pb.bone.matrix_local))
# RIG_HEAD_CHEST=1 (face/skin thread, 20 Dec): neck and head unpose rigidly with the chest, so the scan's own neck and
# head carriage (straightened first by scan_neck.py) stand as scanned in the rest pose: no swing or twist is forced
# through the neck skin, which is what stretched it past the cut limits into shards under the chin
if E('RIG_HEAD_CHEST', '') == '1' and 'spine_03' in names:
  cj = names.index('spine_03')
  for j, n in enumerate(names):
    if n in ('neck_01', 'neck_02', 'Head') and j in Bm: Bm[j] = Bm[cj]
Sa = (np.c_[Sb, np.ones(ns)] @ Ainv.T)
R = np.zeros((ns, 3)); bad = 0
for i in range(ns):
  M = np.zeros((4, 4))
  for k in range(4):
    j = idx4[i, k]; w = W4[i, k]
    if w > 0 and j in Bm: M += w * Bm[j]
  if abs(np.linalg.det(M[:3, :3])) < 1e-6: R[i] = Sa[i, :3]; bad += 1; continue
  R[i] = (np.linalg.inv(M) @ Sa[i])[:3]
R = np.c_[R, np.ones(ns)] @ Aw.T; R = R[:, :3]; rep['unpose_singular'] = bad
# faces bridging parts that touched in the scan (palm on hip) stretch into webs at rest: cut them (RIG_CUT x scan length)
L0 = np.stack([np.linalg.norm(Sb[ST[:, a]] - Sb[ST[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
L1 = np.stack([np.linalg.norm(R[ST[:, a]] - R[ST[:, b]], axis=1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
# limb chains: a face that holds an arm vertex and a hip/leg vertex (or left and right legs) is contact, not skin
def chain(n):
  side = n[-1] if n[-2:] in ('_l', '_r') else ''
  if any(k in n for k in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'pinky', 'ring', 'thumb')): return 'arm' + side
  if any(k in n for k in ('thigh', 'calf', 'foot', 'ball')): return 'leg' + side
  if n in ('pelvis', 'spine_01', 'spine_02'): return 'hip'
  return 'core'
ch = np.array([chain(n) for n in names]); dom = ch[idx4[:, 0]]; fd = dom[ST]
def has(c): return (fd == c).any(1)
arm_any = has('arml') | has('armr'); low = has('hip') | has('legl') | has('legr')
contact = (arm_any & low) | (has('arml') & has('armr')) | (has('legl') & has('legr'))
if E('RIG_GROW', '1') == '1':
  # cut along the grown label border instead (smooth line, not the ragged dominant-bone border); legs meet at the
  # crotch seam, which is real cloth: no leg-leg cut
  lf = lab[ST]; armf = ((lf == 1) | (lf == 2)).any(1)
  lowv = ((lab == 0) & np.isin(dom, ['hip'])) | (lab == 3) | (lab == 4)
  contact = (armf & lowv[ST].any(1)) | ((lf == 1).any(1) & (lf == 2).any(1))
  # hair (on the head) lying on the shoulders/back is contact too: cut where Head meets the torso/arm bones
  hb_ = np.array([n == 'Head' for n in names])[idx4[:, 0]]; tb_ = np.array([n in ('spine_03', 'spine_02', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r') for n in names])[idx4[:, 0]]
  contact |= hb_[ST].any(1) & tb_[ST].any(1)
  limbf = armf | contact | hb_[ST].any(1)   # chin fused to the collar/neck when the scan's head was turned
  # inner thighs that touched in the scan (walking stride) fuse into a web that tears open between the knees in every
  # stride: faces joining left and right leg labels well below the crotch are contact (RIG_CROTCH_CM under the hip joints)
  hz_ = np.mean([(np.array(arm.matrix_world) @ np.append(np.array(arm.data.bones[b].head_local), 1))[2] for b in ('thigh_l', 'thigh_r')])
  cz_ = hz_ - float(E('RIG_CROTCH_CM', '10')) / 100
  legleg = (lf == 3).any(1) & (lf == 4).any(1) & (R[ST].mean(1)[:, 2] < cz_)
  rep['legleg_faces'] = int(legleg.sum())
else:
  limbf = np.ones(len(ST), bool)
st = (L1 / np.maximum(L0, 1e-5)).max(1)
cut = (contact & (st > 1.5)) | ((st > float(E('RIG_CUT', '5'))) & (L1.max(1) > 0.01) & limbf)
if E('RIG_GROW', '1') == '1': cut |= legleg
# shoulder hair (scan pose only: it hung there because her head was turned) goes; the head's fibres fall over the shoulders
if HL > 0 and E('RIG_SHOULDER_HAIR', 'drop') == 'drop': cut |= shh[ST].any(1)
if E('RIG_CUT_HEAD', '') and E('RIG_GROW', '1') == '1':   # under-chin skin stretches when the neck pose is corrected: own limit
  hf = hb_[ST].any(1) & ~armf & ~(hb_[ST].any(1) & tb_[ST].any(1))
  cut[hf] = (st[hf] > float(E('RIG_CUT_HEAD', '5'))) & (L1[hf].max(1) > 0.01)
rep['cut_faces'] = int(cut.sum()); rep['contact_faces'] = int(contact.sum())
if E('RIG_DEBUG', ''): np.savez(E('RIG_DEBUG', ''), b0=idx4[:, 0], names=np.array(names), lab=lab if E('RIG_GROW', '1') == '1' else dom, seed=seed if E('RIG_GROW', '1') == '1' else dom, Sb=Sb, R=R, ST=ST, dom=dom, cut=cut, P=Pb, Pdom=ch[np.argmax(Wb, 1)], Cs=Cs, Rr=R, hair=hair if HL > 0 else np.zeros(ns, bool))
# the scan's own hands are not usable when they were hidden (Ama: in her back pockets, fused with the denim): scan
# points that lie on the posed body's hands (RIG_HAND_CM) go; the backing body's hand comes out of the scan wrist
HANDK = ('hand', 'index', 'middle', 'pinky', 'ring', 'thumb'); Phand = np.array([any(k in names[j] for k in HANDK) for j in np.argmax(Wb, 1)])
hand = np.zeros(ns, bool); HCM = float(E('RIG_HAND_CM', '3')) / 100
if HCM > 0:
  for i in range(ns):
    co, j, dd = bkd.find(Vector(Sb[i])); hand[i] = Phand[j] and dd < HCM
cut |= hand[ST].any(1); rep['hand_verts'] = int(hand.sum())
# small things held in a hand (Ama 042: a bright green item) are not her: drop hand-region scan points whose colour is
# strongly saturated and outside skin hues (RIG_HELD_SAT; 0 = keep)
HS = float(E('RIG_HELD_SAT', '0.45'))
if HS > 0:
  hdom = np.array([any(k in names[j] for k in HANDK) for j in idx4[:, 0]])
  mx, mn = Cs.max(1), Cs.min(1); sat = (mx - mn) / np.maximum(mx, 1e-6)
  r, g, b = Cs[:, 0], Cs[:, 1], Cs[:, 2]; skinhue = (r >= g) & (g >= b * 0.8)
  held = hdom & (sat > HS) & ~skinhue
  cut |= held[ST].any(1); rep['held_verts'] = int(held.sum())
# the scan's neck skin only fits the scan's own head turn (Ama 042: 38 deg): unposed and posed again it tears into
# shards under the chin. RIG_NECK_SWAP=1 drops the scan's SKIN from the collar up to just under the chin (rest frame)
# and lets the fitted backing neck (smooth, one skin tone) show there; the backing under the jaw stays for it
NSW = E('RIG_NECK_SWAP', '') == '1'; nsw_z = None
if NSW:
  rz = lambda b: (Aw @ np.append(np.array(arm.data.bones[b].head_local), 1))[:3]
  hj, nj = rz('Head'), rz('neck_01')
  mx_, mn_ = Cs.max(1), Cs.min(1); sat_ = (mx_ - mn_) / np.maximum(mx_, 1e-6)
  skin_s = (Cs[:, 0] >= Cs[:, 1]) & (Cs[:, 1] >= Cs[:, 2] * 0.8) & (sat_ > 0.25) & (sat_ < 0.85)
  if HL > 0: skin_s &= ~hair
  hd = Ws.argmax(1) == names.index('Head')
  NR = vnorm(R, ST)   # the chin = lowest forward-facing face skin ahead of the jaw angle (under-chin faces point down)
  facef = skin_s & hd & (R[:, 1] < hj[1] - 0.06) & (NR[:, 1] < -0.6) & (np.abs(R[:, 0] - hj[0]) < 0.05)
  chin = float(np.percentile(R[facef, 2], 0.5)) if facef.sum() > 50 else hj[2] - 0.08
  rep['chin_dbg'] = [round(float(x), 3) for x in (hj[2], nj[2], np.percentile(R[facef, 2], 0.5), np.percentile(R[facef, 2], 5), R[facef, 1].min())]
  z0 = nj[2] - float(E('RIG_NECK_SWAP_LO_CM', '8')) / 100; z1 = chin - float(E('RIG_NECK_SWAP_GAP_CM', '0.5')) / 100
  nsw = skin_s & (R[:, 2] > z0) & (R[:, 2] < z1) & (np.abs(R[:, 0] - hj[0]) < 0.09)
  # the jaw underside rises toward the ears (above the chin height): skin there facing down tears the same way
  JU = float(E('RIG_NECK_SWAP_JAW_CM', '4')) / 100
  yfr = float(R[facef, 1].min()) if facef.sum() > 50 else hj[1] - 0.17
  nsw |= skin_s & (NR[:, 2] < -0.55) & (R[:, 1] > yfr + float(E('RIG_NECK_SWAP_BACK_CM', '4')) / 100) & (R[:, 2] < chin + JU) & (R[:, 2] > z0) & (np.abs(R[:, 0] - hj[0]) < 0.09)
  # the neck rises toward the ears above the chin height: neck skin there is led by the chest/neck bones, not the head
  nsw |= skin_s & ~hd & (R[:, 2] > z0) & (R[:, 2] < hj[2]) & (np.abs(R[:, 0] - hj[0]) < 0.09)
  # hair locks in front of the neck (Ama 042: hair that hung beside her turned face, led by the chest once the head is
  # straight) sit under the chin like a beard: dark, grey-ish, chest-led points ahead of the neck go (lit hair, not skin)
  lumc = Cs @ np.array([0.2126, 0.7152, 0.0722])
  lock = (lumc < float(E('RIG_NECK_LOCK_LUMA', '0.06'))) & (sat_ < 0.3) & ~hd & (R[:, 2] > z0) & (R[:, 2] < chin + 0.04) & (np.abs(R[:, 0] - hj[0]) < 0.12) & (R[:, 1] < nj[1] - 0.03)
  # thin dark hair shreds along the jaw below the mouth (Head-led, inside the face box so no fibres grow there)
  lock |= (lumc < float(E('RIG_JAW_SHRED_LUMA', '0.12'))) & (sat_ < 0.3) & hd & (R[:, 2] > z0) & (R[:, 2] < chin + float(E('RIG_JAW_SHRED_CM', '5')) / 100) & (np.abs(R[:, 0] - hj[0]) < 0.12) & (R[:, 1] < hj[1] - 0.02) & (R[:, 1] > yfr + 0.05)
  nsw |= lock; rep['neck_locks'] = int(lock.sum())
  nsw_z = (z0, z1 + 0.01, chin, hj[1]); nsw_col = np.median(Cs[nsw], 0) if nsw.sum() > 20 else None
  cut |= nsw[ST].any(1); rep['neck_swap'] = [int(nsw.sum()), round(chin, 3), round(z0, 3)]
# ---- 4. new skinned mesh
for pb in arm.pose.bones: pb.rotation_quaternion = Quaternion((1, 0, 0, 0)); pb.location = (0, 0, 0)
bpy.context.view_layer.update()
Mi = np.linalg.inv(Ms); Rl = np.c_[R, np.ones(ns)] @ Mi.T
sm.vertices.foreach_set('co', Rl[:, :3].ravel()); sm.update()
import bmesh
alive = np.arange(ns)
def drop_faces(fmask):
  global idx4, W4, ns, alive
  bm = bmesh.new(); bm.from_mesh(sm); bm.faces.ensure_lookup_table()
  bmesh.ops.delete(bm, geom=[bm.faces[k] for k in np.nonzero(fmask)[0]], context='FACES_ONLY')
  keep = np.ones(len(bm.verts), bool)
  for v in bm.verts:
    if not v.link_faces: keep[v.index] = False
  bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(sm); bm.free()
  idx4, W4, alive = idx4[keep], W4[keep], alive[keep]; ns = int(keep.sum())
if cut.any():
  dead = np.zeros(len(sm.polygons), bool); dead[np.array(TF)[cut]] = True; drop_faces(dead)
# the cut leaves shreds (torso bits riding on the arm, arm bits on the hip): drop pieces under RIG_MINPART faces,
# counting pieces welded by distance (the scan's UV islands are separate meshes)
V = np.empty(len(sm.vertices) * 3); sm.vertices.foreach_get('co', V); V = V.reshape(-1, 3); kd2 = KDTree(len(V))
for i, p in enumerate(V): kd2.insert(Vector(p), i)
kd2.balance(); par = np.arange(len(V))
def fnd(a):
  while par[a] != a: par[a] = par[par[a]]; a = par[a]
  return a
def uni(a, b):
  a, b = fnd(a), fnd(b)
  if a != b: par[max(a, b)] = min(a, b)
for e in sm.edges: uni(e.vertices[0], e.vertices[1])
for i in range(len(V)):
  for _, j, _ in kd2.find_range(Vector(V[i]), 1e-5): uni(i, j)
root = np.array([fnd(i) for i in range(len(V))])
fr = np.array([root[f.vertices[0]] for f in sm.polygons]); cntf = np.bincount(fr, minlength=len(V))
small = cntf[fr] < int(E('RIG_MINPART', '400')); rep['shred_faces'] = int(small.sum())
if small.any(): drop_faces(small)
# a cut leaves saw-tooth rims (faces hanging on by one edge): peel them for RIG_EAR passes, on the welded surface
for _ in range(int(E('RIG_EAR', '3'))):
  V = np.empty(len(sm.vertices) * 3); sm.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
  key = np.round(V / 1e-5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel()
  sm.calc_loop_triangles(); FT = np.array([tuple(lt.vertices) for lt in sm.loop_triangles]); FP = np.array([lt.polygon_index for lt in sm.loop_triangles])
  we = np.sort(np.stack([wid[FT[:, [0, 1]]], wid[FT[:, [1, 2]]], wid[FT[:, [2, 0]]]], 1), 2).reshape(-1, 2)
  _, inv, cnt = np.unique(we, axis=0, return_inverse=True, return_counts=True); bnd = (cnt[inv.ravel()] == 1).reshape(-1, 3).sum(1)
  ear = np.zeros(len(sm.polygons), bool); ear[FP[bnd >= 2]] = True
  if not ear.any(): break
  drop_faces(ear); rep['ear_faces'] = rep.get('ear_faces', 0) + int(ear.sum())
for g in list(so.vertex_groups): so.vertex_groups.remove(g)
vgs = [so.vertex_groups.new(name=n) for n in names]
for i in range(ns):
  for k in range(4):
    if W4[i, k] > 1e-3: vgs[idx4[i, k]].add([i], float(W4[i, k]), 'REPLACE')
so.name = sm.name = ID + '_scan'
for m in sm.materials:
  if m: m.name = 'skin_scan'   # 'skin' prefix: the body for the shared tools (shots, audits)
so.parent = arm; so.matrix_parent_inverse = arm.matrix_world.inverted()
mod = so.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
# small holes in the scanned hands (fingers the scanner could not see between) show the dark inside of the hand as
# black specks. Weld the hand region by distance (UV islands are split meshes) and close holes up to RIG_HOLE_SIDES
# edges; the new faces take the UV of their own vertices from a neighbouring face (a few mm of stretched skin)
HSD = int(E('RIG_HOLE_SIDES', '16'))
if HSD > 0:
  bmh = bmesh.new(); bmh.from_mesh(sm); dl = bmh.verts.layers.deform.verify(); uvh = bmh.loops.layers.uv.active
  oil = bmh.verts.layers.int.new('oi'); bmh.verts.ensure_lookup_table()
  for v in bmh.verts: v[oil] = v.index
  hidx = [names.index(n) for n in names if any(k in n for k in HANDK)]
  hverts = [v for v in bmh.verts if sum(v[dl].get(g, 0) for g in hidx) > 0.5]
  bmesh.ops.remove_doubles(bmh, verts=hverts, dist=2e-5)
  hs = set(v for v in bmh.verts if v.is_valid and sum(v[dl].get(g, 0) for g in hidx) > 0.5)
  bed = [e for e in bmh.edges if e.is_boundary and e.verts[0] in hs and e.verts[1] in hs]
  nf0 = len(bmh.faces); res = bmesh.ops.holes_fill(bmh, edges=bed, sides=HSD); newf = res['faces']
  for f in newf:
    for l in f.loops:
      old = next((l2 for l2 in l.vert.link_loops if l2.face not in newf), None)
      if old is not None: l[uvh].uv = old[uvh].uv
    f.material_index = 0
  bmh.verts.ensure_lookup_table(); oi_ = np.array([v[oil] for v in bmh.verts]); alive = alive[oi_]; idx4, W4 = idx4[oi_], W4[oi_]; ns = len(oi_)
  bmh.verts.layers.int.remove(oil); rep['hand_holes_filled'] = len(newf); bmh.to_mesh(sm); bmh.free(); sm.update()
# backing: the fitted D body (closed surface, same skeleton weights) kept RIG_BACK_MM under the scan wherever the scan
# is near, so spots the scan never saw (armpits, hip skin under her hands, hands) show a surface, not a hole; coloured
# per vertex from the nearest scan point (denim under the pockets, skin at the wrist)
BACK = float(E('RIG_BACK_MM', '6')) / 1000
for o in list(bpy.data.objects):
  if o.type == 'MESH' and o is not so and not (o is body and BACK > 0): bpy.data.objects.remove(o, do_unlink=True)
if BACK > 0:
  Rw = np.empty(len(sm.vertices) * 3); sm.vertices.foreach_get('co', Rw); Rw = Rw.reshape(-1, 3) @ Ms[:3, :3].T + Ms[:3, 3]
  sm.calc_loop_triangles(); RT = np.array([tuple(lt.vertices) for lt in sm.loop_triangles])
  rbvh = BVHTree.FromPolygons([Vector(p) for p in Rw], RT.tolist()); rkd = KDTree(len(Rw))
  for i, p in enumerate(Rw): rkd.insert(Vector(p), i)
  rkd.balance()
  bm_ = body.data; Mb = np.array(body.matrix_world); Vb = np.empty(len(bm_.vertices) * 3); bm_.vertices.foreach_get('co', Vb)
  Vb = Vb.reshape(-1, 3) @ Mb[:3, :3].T + Mb[:3, 3]; bm_.calc_loop_triangles(); Tb0 = np.array([tuple(lt.vertices) for lt in bm_.loop_triangles])
  Nb0 = vnorm(Vb, Tb0); moved = 0; Cb = np.zeros((len(Vb), 3))
  # neck backing shows under the chin: colour it from the nearest SKIN scan point (the nearest point was often the collar,
  # which painted shirt-coloured patches on the neck)
  Ca = Cs[alive]; mxa, mna = Ca.max(1), Ca.min(1); sata = (mxa - mna) / np.maximum(mxa, 1e-6)
  skin_a = (Ca[:, 0] >= Ca[:, 1]) & (Ca[:, 1] >= Ca[:, 2] * 0.8) & (sata > 0.25) & (sata < 0.85)
  skd = KDTree(int(skin_a.sum()))
  for j, i in enumerate(np.nonzero(skin_a)[0]): skd.insert(Vector(Rw[i]), int(i))
  skd.balance(); neckb = np.array([names[j] in ('neck_01', 'Head') for j in np.argmax(Wb, 1)])
  # the shirt side the arm touched is cut open: the torso backing seen through it took the nearest point (the arm's
  # skin) = dark smears. Torso backing takes the nearest TORSO-labelled cloth point instead (RIG_BACK_TORSO_CLOTH)
  tkd = None
  if E('RIG_BACK_TORSO_CLOTH', '1') == '1' and E('RIG_GROW', '1') == '1':
    tc = (lab[alive] == 0) & ~skin_a; tkd = KDTree(int(tc.sum()))
    for i in np.nonzero(tc)[0]: tkd.insert(Vector(Rw[i]), int(i))
    tkd.balance(); torsob = np.array([chain(names[j]) in ('core', 'hip') and names[j] not in ('neck_01', 'Head') for j in np.argmax(Wb, 1)])
    # hips/legs under the hem (the scan's hands hid her front crotch): never paint them from an ARM point (skin patch)
    na_ = ~np.isin(lab[alive], [1, 2]); nkd = KDTree(int(na_.sum()))
    for i in np.nonzero(na_)[0]: nkd.insert(Vector(Rw[i]), int(i))
    nkd.balance(); legb = np.array([chain(names[j]).startswith('leg') or chain(names[j]) == 'hip' for j in np.argmax(Wb, 1)])
  for i in range(len(Vb)):
    q, n, fi, dd = rbvh.find_nearest(Vector(Vb[i]))
    if q is not None and dd < 0.03:
      n = np.array(n[:]); n = n if n @ Nb0[i] >= 0 else -n; s_ = (Vb[i] - np.array(q[:])) @ n
      if s_ > -BACK: Vb[i] -= n * (s_ + BACK); moved += 1
    c1, j1, d1 = rkd.find(Vector(Vb[i])); j = j1
    if skin_a.any():   # an exposed neck/collar spot takes skin when skin is about as near as the collar cloth
      c2, j2, d2 = skd.find(Vector(Vb[i]))
      if neckb[i] or (not skin_a[j1] and d1 > BACK + 0.004 and d2 < 1.6 * d1 + 0.005): j = j2
    if tkd is not None and torsob[i] and not skin_a[j]:
      c3, j3, d3 = tkd.find(Vector(Vb[i]))
      if j3 is not None and d3 < 0.1: j = j3
    elif tkd is not None and torsob[i] and skin_a[j] and d1 > BACK + 0.004:   # arm skin painted on the torso side
      c3, j3, d3 = tkd.find(Vector(Vb[i]))
      if j3 is not None and d3 < 1.5 * d1 + 0.01: j = j3
    if tkd is not None and (legb[i] or torsob[i]) and lab[alive[j]] in (1, 2): j = nkd.find(Vector(Vb[i]))[1]
    Cb[i] = Cs[alive[j]]
  Vb = (Vb - Mb[:3, 3]) @ np.linalg.inv(Mb[:3, :3]).T; bm_.vertices.foreach_set('co', Vb.ravel()); bm_.update()
  ca = bm_.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[Cb, np.ones(len(Cb))].ravel().astype(np.float32))
  mat = bpy.data.materials.new('back_skin'); mat.use_nodes = True; nt = mat.node_tree
  bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); cn = nt.nodes.new('ShaderNodeVertexColor'); cn.layer_name = 'Col'
  nt.links.new(cn.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.65
  dimg = next((n.image for m in bm_.materials if m and m.use_nodes for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.size[0] >= 1024), None)
  bm_.materials.clear(); bm_.materials.append(mat)
  # the scan's head (face, hair) is whole: a backing head only pokes through the hair
  hv = np.array([names[j] == 'Head' for j in np.argmax(Wb, 1)])
  # backing that still lies OUTSIDE the scan (thin neck/collar: the nearest-point push picked the wrong side) shows as
  # flat patches on her neck: a vertex whose outward ray misses the scan but whose inward ray meets it within 3 cm goes
  Vw = np.c_[Vb, np.ones(len(Vb))] @ Mb.T; Vw = Vw[:, :3]; Nw = vnorm(Vw, Tb0); outside = np.zeros(len(Vb), bool)
  for i in range(len(Vb)):
    p = Vector(Vw[i]); nn = Vector(Nw[i])
    if rbvh.ray_cast(p + nn * 5e-4, nn, 0.05)[0] is None and rbvh.ray_cast(p - nn * 5e-4, -nn, 0.03)[0] is not None: outside[i] = True
  if nsw_z is not None:   # neck band backing: never 'outside' (the scan there is gone), under-jaw head backing kept
    xin = np.abs(Vw[:, 0] - hj[0]) < 0.1
    inb = (Vw[:, 2] > nsw_z[0]) & (Vw[:, 2] < nsw_z[1]) & xin
    far = np.array([rkd.find(Vector(p))[2] > float(E('RIG_NECK_SWAP_FAR_MM', '6')) / 1000 for p in Vw])   # where the scan skin was taken away
    zin = xin & (Vw[:, 2] > nsw_z[0] - 0.03) & (Vw[:, 2] < nsw_z[2] + 0.03)
    # backing in front of the collar: dropping it opens a hole into the shirt, keeping it paints skin on the collar;
    # tuck it behind the scan along its inward ray instead
    tuck = zin & outside & ~far; Vt = Vw.copy()
    for i in np.nonzero(tuck)[0]:
      h_ = rbvh.ray_cast(Vector(Vw[i] - Nw[i] * 5e-4), Vector(-Nw[i]), 0.03)
      if h_[0] is not None: Vt[i] = Vw[i] - Nw[i] * (h_[3] + BACK)
    if tuck.any():
      Vl = (Vt - Mb[:3, 3]) @ np.linalg.inv(Mb[:3, :3]).T; bm_.vertices.foreach_set('co', Vl.ravel()); bm_.update()
    rep['neck_tuck'] = int(tuck.sum()); outside &= ~zin
    jaw = xin & (Vw[:, 2] < nsw_z[2] + float(E('RIG_NECK_SWAP_JAW_CM', '4')) / 100 + 0.005) & (Vw[:, 1] < nsw_z[3] + 0.02); hv &= ~jaw
    # neck tone: nearest skin colour, smoothed over the backing surface (the albedo keeps shade under the chin)
    sm_ = inb | jaw
    for i in np.nonzero(sm_)[0]: Cb[i] = Cs[alive[skd.find(Vector(Vw[i]))[1]]]   # skin only (never the collar cloth)
    E2 = np.concatenate([Tb0[:, [0, 1]], Tb0[:, [1, 2]], Tb0[:, [2, 0]]]); E2 = E2[sm_[E2[:, 0]] & sm_[E2[:, 1]]]
    dg = np.bincount(E2.ravel(), minlength=len(Cb)).astype(float)
    for _ in range(int(E('RIG_NECK_SWAP_BLUR', '40'))):
      t = np.zeros_like(Cb); np.add.at(t, E2[:, 0], Cb[E2[:, 1]]); np.add.at(t, E2[:, 1], Cb[E2[:, 0]])
      k_ = sm_ & (dg > 0); Cb[k_] = 0.5 * Cb[k_] + 0.5 * t[k_] / dg[k_, None]
    Cb[sm_] *= float(E('RIG_NECK_SWAP_TONE', '0.85'))
    # the fitted body's own texture was baked from this scan in the scan pose: her real neck skin (creases, tone) at
    # 2k, far better than per-vertex colour. Neck-band faces take it (second material); the rest keeps vertex colour
    if dimg is not None and E('RIG_NECK_SWAP_TEX', '1') == '1':
      m2 = bpy.data.materials.new('back_neck_skin'); m2.use_nodes = True; n2 = m2.node_tree; b2 = next(n for n in n2.nodes if n.type == 'BSDF_PRINCIPLED')
      ti = n2.nodes.new('ShaderNodeTexImage'); ti.image = dimg; n2.links.new(ti.outputs['Color'], b2.inputs['Base Color']); b2.inputs['Roughness'].default_value = 0.6
      bm_.materials.append(m2); pi = np.zeros(len(bm_.polygons), np.int64)
      for f_ in bm_.polygons:
        if sm_[list(f_.vertices)].mean() > 0.5: pi[f_.index] = 1
      bm_.polygons.foreach_set('material_index', pi); rep['neck_tex_faces'] = int(pi.sum())
    ca.data.foreach_set('color', np.c_[Cb, np.ones(len(Cb))].ravel().astype(np.float32))
    rep['neck_back'] = int(inb.sum())
  rep['back_outside'] = int(outside.sum()); hv |= outside
  # the scan's shoes are whole: a backing foot only pokes through them as crumpled white skin when the foot swings
  hv |= np.array([names[j].startswith(('foot_', 'ball_')) for j in np.argmax(Wb, 1)])
  if hv.any():
    bmb = bmesh.new(); bmb.from_mesh(bm_); bmb.verts.ensure_lookup_table()
    bmesh.ops.delete(bmb, geom=[bmb.verts[k] for k in np.nonzero(hv)[0]], context='VERTS'); bmb.to_mesh(bm_); bmb.free()
  body.name = bm_.name = ID + '_back'; rep['back_moved'] = moved
rep['back_mm'] = BACK * 1000
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SCAN_RIG', OUT, json.dumps(rep))

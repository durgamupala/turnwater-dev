# Approach D (hybrid): clean parametric body (approach B, rigged by people/rig.py) posed onto a REAL scan (approach C),
# real shape detail shrinkwrapped on, real colour baked into the body's own UVs, then returned to rest pose.
#   blender -b -P fit_scan.py -- BODY_bl.glb SCAN.glb OUT_DIR ID [TEX_PX]
# Out: OUT/ID_rest.glb (rest/bind pose mesh with the scan's shape + baked albedo; re-rig with people/rig.py),
#      OUT/ID_albedo.png, OUT/fit.json (residuals per bone), OUT/fit_sheet.png (scan | fitted body | baked body).
# Env: OFFSET_MAX (m, 0.025) largest shape change taken from the scan; NO_OFFSET='hand,foot' regions kept parametric
#      (scan hands/feet are the weakest parts of a photogrammetry scan; shoes are clothing); ITERS (40);
#      FIT_TORSO_DEPTH=1: bust and seat take the scan's full depth (OFFSET_MAX_TORSO 0.06), narrow ridge cut there only
#      KP=DIR (scan/kp_shot.py + scan/kp_lm.py): MediaPipe Pose keypoints aim the limbs before and during the ICP.
# How: articulated ICP. Each pass, per bone from the root out: pair the bone's vertices (with its children's) with the
# nearest scan points (normals must agree, distance gate tightens over passes) AND scan points with their nearest body
# vertex (pulls limbs into empty scan regions), then the best rotation about the bone's head (Kabsch) is applied.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion, kdtree
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, SCAN, OUT, ID = A[:4]; TEXPX = int(A[4]) if len(A) > 4 else 2048
OMAX = float(os.environ.get('OFFSET_MAX', '0.025')); ITERS = int(os.environ.get('ITERS', '40'))
NOOFF = [x for x in os.environ.get('NO_OFFSET', 'hand,foot,ball,index,middle,ring,pinky,thumb').split(',') if x]
os.makedirs(OUT, exist_ok=True); rep = {'id': ID}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(p):
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
bo = imp(BODY); arm = [o for o in bo if o.type == 'ARMATURE'][0]
body = max([o for o in bo if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in bo:
  if o.type == 'MESH' and o != body: bpy.data.objects.remove(o, do_unlink=True)
so = [o for o in imp(SCAN) if o.type == 'MESH']
for o in bpy.data.objects: o.select_set(o in so)
bpy.context.view_layer.objects.active = so[0]
if len(so) > 1: bpy.ops.object.join()
scan = bpy.context.view_layer.objects.active; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
dg = bpy.context.evaluated_depsgraph_get()
sv = np.array([v.co[:] for v in scan.data.vertices]); sn = np.array([v.normal[:] for v in scan.data.vertices])
step = max(1, len(sv) // 40000); ss, ssn = sv[::step], sn[::step]   # scan samples for the pull term
skd = kdtree.KDTree(len(sv))
for i, p in enumerate(sv): skd.insert(p, i)
skd.balance()
# ---- body: skin weights -> dominant bone per vertex; bone chains (bone + descendants)
names = [g.name for g in body.vertex_groups]; nv = len(body.data.vertices)
W = np.zeros((nv, len(names)))
for v in body.data.vertices:
  for g in v.groups: W[v.index, g.group] = g.weight
dom = np.array(names)[W.argmax(1)]
bones = arm.data.bones
def desc(b): return [b.name] + [n for c in b.children for n in desc(c)]
order = []
def walk(b):
  order.append(b.name); [walk(c) for c in b.children]
[walk(b) for b in bones if b.parent is None]
FIT = [n for n in order if not any(k in n for k in ('leaf', 'index', 'middle', 'ring', 'pinky', 'thumb', 'ball'))]
chain = {n: np.isin(dom, desc(bones[n])) for n in FIT}
own = {n: dom == n for n in FIT}
def posed():
  dg.update(); e = body.evaluated_get(dg); m = e.to_mesh()
  P = np.array([v.co[:] for v in m.vertices]); N = np.array([v.normal[:] for v in m.vertices]); e.to_mesh_clear()
  return (np.array(body.matrix_world) @ np.c_[P, np.ones(len(P))].T).T[:, :3], N
def kabsch(X, Y, piv, w=None):
  X = X - piv; Y = Y - piv; w = np.ones(len(X)) if w is None else w
  H = (X * w[:, None]).T @ Y; U, S, Vt = np.linalg.svd(H); d = np.sign(np.linalg.det(Vt.T @ U.T))
  return Vt.T @ np.diag([1, 1, d]) @ U.T
def rotate_bone(n, R, piv):
  pb = arm.pose.bones[n]
  M = Matrix.Translation(Vector(piv)) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation(Vector(-piv))
  Aw = arm.matrix_world   # M is a WORLD rotation about a world pivot; pb.matrix is in armature space (the armature is
  # moved onto the scan, so without this the pivot was off by that move and every turn slid the bone's head off its parent)
  pb.matrix = (Aw.inverted() @ M @ Aw) @ pb.matrix; bpy.context.view_layer.update()
# ---- start: the arm angle (from the body: down by 80, 45 or 0 deg) whose arm vertices lie closest to the scan, per
# side (humans3: neutral 'Finger Spread' A/T-pose scans; the old rule always lowered the arms to 10 deg from the body)
def arm_to(n, deg):
  pb = arm.pose.bones[n]; pb.matrix_basis = Matrix.Identity(4); bpy.context.view_layer.update()
  head = np.array(arm.matrix_world @ pb.head); tail = np.array(arm.matrix_world @ pb.tail); d = (tail - head) / np.linalg.norm(tail - head)
  a = math.radians(deg); target = np.array([math.cos(a) * np.sign(d[0]), 0, -math.sin(a)])
  ax = np.cross(d, target); ang = math.asin(min(1, np.linalg.norm(ax)))
  if np.dot(d, target) < 0: ang = math.pi - ang
  if np.linalg.norm(ax) > 1e-6: rotate_bone(n, np.array(Matrix.Rotation(ang, 3, Vector(ax / np.linalg.norm(ax)))), head)
P, N = posed(); t = sv.mean(0) - P.mean(0); t[2] = sv[:, 2].min() - P[:, 2].min()
arm.location = Vector(t) + arm.location; bpy.context.view_layer.update()
rep['start_arm_deg'] = {}
# ---- keypoints (16 Dec, owner: Ama looked malformed; the ICP had swung her left calf 18 cm off and lost the arms):
# KP=DIR from scan/kp_shot.py + scan/kp_lm.py (MediaPipe Pose on front + side renders). x,z from the front view; depth
# from the side view (same side label, else the other label at the same height, else MediaPipe's world depth), then the
# middle of the scan's limb along that ray. Limbs are aimed at them before the ICP and pulled toward them during it.
KPB = {}
KPD = os.environ.get('KP'); KP_CAP = float(os.environ.get('KP_CAP', '6')); KP_SURF = os.environ.get('KP_SURF', '1') == '1'
KP_AIM = os.environ.get('KP_AIM', 'clavicle,upperarm,lowerarm').split(',')
KP_FREEZE = [x for x in os.environ.get('KP_FREEZE', '').split(',') if x]
KCH = {'clavicle': 'upperarm', 'upperarm': 'lowerarm', 'lowerarm': 'hand', 'thigh': 'calf', 'calf': 'foot'}
def kend(n):   # the joint a bone drives toward: its child's head (game bones keep their own rest directions)
  c = KCH[n[:-2]] + n[-2:]; pc = arm.pose.bones[c] if c in arm.pose.bones else arm.pose.bones[n]
  return np.array(arm.matrix_world @ (pc.head if c in arm.pose.bones else pc.tail))
def aim_to(n, T):
  pb = arm.pose.bones[n]; h = np.array(arm.matrix_world @ pb.head); t = kend(n)
  a = (t - h) / np.linalg.norm(t - h); b = (T - h) / np.linalg.norm(T - h); ax = np.cross(a, b); s_ = np.linalg.norm(ax)
  if s_ < 1e-6: return
  rotate_bone(n, np.array(Matrix.Rotation(math.atan2(s_, float(np.dot(a, b))), 3, Vector(ax / s_))), h)
if KPD and os.path.exists(os.path.join(KPD, 'kp_lm.json')):
  cm = json.load(open(os.path.join(KPD, 'kp_cam.json'))); lm = json.load(open(os.path.join(KPD, 'kp_lm.json')))
  S_, RX_, RY_ = cm['S'], cm['RX'], cm['RY']; c_ = cm['c']; wx = S_ * RX_ / RY_
  fr, sd = lm.get('front'), lm.get('side')
  bvk = BVHTree.FromObject(scan, dg)
  def kp3(i, j):   # j: the same joint on the other side
    u, v, vis = fr['px'][i]; x = c_[0] + (u / RX_ - 0.5) * wx; z = c_[2] - (v / RY_ - 0.5) * S_
    hint = None
    if sd:
      for k in (i, j):
        us, vs, _ = sd['px'][k]; zs = c_[2] - (vs / RY_ - 0.5) * S_
        if abs(zs - z) < 0.06: hint = c_[1] - (us / RX_ - 0.5) * wx; break
    if hint is None:
      hy = (fr['world'][23][2] + fr['world'][24][2]) / 2; hint = c_[1] + fr['world'][i][2] - hy
    hits = []; o = Vector((x, c_[1] - 2, z))
    while len(hits) < 12:
      loc, nrm, fi, dd = bvk.ray_cast(o, Vector((0, 1, 0)), 4)
      if loc is None: break
      hits.append(loc.y); o = Vector((x, loc.y + 1e-4, z))
    segs = [(hits[k] + hits[k + 1]) / 2 for k in range(0, len(hits) - 1, 2)]
    y = min(segs, key=lambda q: abs(q - hint)) if segs else hint
    if segs and abs(y - hint) > 0.12: y = hint
    return np.array([x, y, z]), vis
  MAPK = [('clavicle', 11, 12), ('upperarm', 13, 14), ('lowerarm', 15, 16), ('thigh', 25, 26), ('calf', 27, 28)]
  rep['kp'] = {}
  for side, off_ in (('l', 0), ('r', 1)):
    for bn, il, ir in MAPK:
      n = bn + '_' + side
      if n not in arm.pose.bones: continue
      i, j = (il, ir) if side == 'l' else (ir, il)
      T, vis = kp3(i, j)
      if bn == 'clavicle': T = T + np.array([0, 0, -float(os.environ.get('KP_SH_DROP', '0.035'))])   # MediaPipe's shoulder sits on top of the joint
      KPB[n] = (T, float(vis)); rep['kp'][n] = [round(float(q), 3) for q in T] + [round(float(vis), 2)]
  # sanity: the person's left joints must sit on the body's left (+X for a -Y facing body)
  sx = np.sign(np.array(arm.matrix_world @ arm.pose.bones['thigh_l'].head)[0] - np.array(arm.matrix_world @ arm.pose.bones['thigh_r'].head)[0])
  if np.sign(KPB['thigh_l'][0][0] - KPB['thigh_r'][0][0]) != sx:
    for bn, _, _ in MAPK: KPB[bn + '_l'], KPB[bn + '_r'] = KPB[bn + '_r'], KPB[bn + '_l']
    rep['kp_swapped'] = True
  for n in ('thigh_l', 'calf_l', 'thigh_r', 'calf_r', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'lowerarm_l', 'upperarm_r', 'lowerarm_r'):
    if n in KPB: aim_to(n, KPB[n][0])
  print('KP', rep['kp'], flush=True)
for n in ([] if KPB else ('upperarm_l', 'upperarm_r')):
  if n not in arm.pose.bones: continue
  best = None
  for deg in (80, 60, 45, 25, 0):
    arm_to(n, deg); P, _ = posed(); m = chain[n] if n in chain else np.isin(dom, desc(bones[n]))
    e = float(np.median([skd.find(p)[2] for p in P[m][::5]]))
    if best is None or e < best[1]: best = (deg, e)
  arm_to(n, best[0]); rep['start_arm_deg'][n] = best[0]
h = sv[:, 2].max()
# root: centre and height match
P, N = posed(); t = sv.mean(0) - P.mean(0); t[2] = sv[:, 2].min() - P[:, 2].min()
arm.location = Vector(t) + arm.location; bpy.context.view_layer.update()
hist = []
for it in range(ITERS):
  gate = max(0.03, (0.07 if KPB else 0.25) * (1 - it / (ITERS * 0.6)))   # keypoint start is already close: a wide gate pairs limbs with hair/torso
  P, N = posed()
  bkd = kdtree.KDTree(nv)
  for i, p in enumerate(P): bkd.insert(p, i)
  bkd.balance()
  # body -> scan pairs
  nb = np.array([skd.find(p)[1] for p in P]); Yb = sv[nb]; ok_b = (np.linalg.norm(Yb - P, axis=1) < gate) & ((N * sn[nb]).sum(1) > 0.3)
  # scan -> body pairs (pull)
  ns = np.array([bkd.find(p)[1] for p in ss]); ok_s = (np.linalg.norm(ss - P[ns], axis=1) < gate) & ((ssn * N[ns]).sum(1) > 0.3)
  err = float(np.median(np.linalg.norm(Yb - P, axis=1)[ok_b])) if ok_b.any() else 1
  hist.append(err)
  for n in FIT:
    pb = arm.pose.bones[n]
    if n == 'root' or pb.parent is None and n != 'pelvis' or n in KP_FREEZE:
      continue
    if n in KPB and n[:-2] in KP_AIM:   # shoulders and upper arms: surface pairs twisted the deltoid into a fin; aim at the keypoint only
      aim_to(n, KPB[n][0]); continue
    P, _ = posed()
    cm_ = (own[n] if KP_SURF and not n.startswith('clav') else np.zeros(nv, bool)) if n in KPB else chain[n]   # keypointed limbs: own surface only, the end joint comes from its keypoint
    m_b = cm_ & ok_b; idx_s = np.where(ok_s & cm_[ns])[0] if n not in KPB else np.zeros(0, int)   # no scan->body pull on keypointed limbs (hair pulled the shoulders up)
    X = np.r_[P[m_b], P[ns[idx_s]]]; Y = np.r_[Yb[m_b], ss[idx_s]]
    if len(X) < 30 and n not in KPB: continue
    piv = np.array(arm.matrix_world @ pb.head)
    if n == 'pelvis':   # whole body: rotation about the hips + translation
      c = Y.mean(0) - X.mean(0); arm.location = arm.location + Vector(c * 0.5); bpy.context.view_layer.update(); P, _ = posed()
      X = np.r_[P[m_b], P[ns[idx_s]]]
    w = None
    if n in KPB:   # keypoint pull: the bone's end joint toward its scan keypoint, ~KP_W of the surface pairs' weight
      end = kend(n); T, vis = KPB[n]; k = max(1, int(len(X) * float(os.environ.get('KP_W_ARM' if ('arm' in n or 'clav' in n) else 'KP_W', '2' if ('arm' in n or 'clav' in n) else '0.5')) * vis))
      X = np.r_[X, np.repeat(end[None], k, 0)]; Y = np.r_[Y, np.repeat(T[None], k, 0)]
    R = kabsch(X, Y, piv, w)
    if n in KPB:   # limbs: the twist about the bone is unconstrained by a round limb (spun the left leg into a spiral)
      ax_ = kend(n) - piv; ax_ /= np.linalg.norm(ax_); q = Matrix(R.tolist()).to_quaternion()
      v = np.array(q[1:]); proj = np.dot(v, ax_) * ax_; qt = Quaternion((q[0], *proj)); qt.normalize()
      R = np.array((q @ qt.inverted()).to_matrix())   # swing only (q = swing @ twist)
    cap_ = KP_CAP if KPB else 25
    ang = math.degrees(math.acos(max(-1, min(1, (np.trace(R) - 1) / 2))))
    if ang > cap_: R = np.array(Matrix(R.tolist()).to_quaternion().slerp(Matrix.Identity(3).to_quaternion(), 1 - cap_ / ang).to_matrix())
    rotate_bone(n, R, piv)
  print('FIT it', it, 'median %.4f' % err, 'pairs', int(ok_b.sum()), int(ok_s.sum()), flush=True)
# the scan person's own pose (16 Dec): local rotations of every bone after the fit. B and D rigs share the game
# skeleton's rest directions, so these play on the D/G/W figure: param/pose_scan.py (stills in the person's real
# stance; spine/neck/head as the person's natural posture for idle clips)
rep['scan_joints'] = {n: [round(x, 4) for x in (arm.matrix_world @ arm.pose.bones[n].head)] for n in ('pelvis', 'neck_01', 'Head', 'foot_l', 'foot_r') if n in arm.pose.bones}
rep['scan_pose'] = {pb.name: [round(x, 5) for x in pb.matrix_basis.to_quaternion()] for pb in arm.pose.bones if pb.matrix_basis.to_quaternion().angle > 1e-4}
P, N = posed()
d_all = np.array([(Vector(skd.find(p)[0]) - Vector(p)).length for p in P])
rep['iters'] = hist; rep['median_m'] = float(np.median(d_all)); rep['p90_m'] = float(np.percentile(d_all, 90))
rep['per_bone_median_m'] = {n: float(np.median(d_all[own[n]])) for n in FIT if own[n].any()}
# ---- face lock: bones only rotate, so a neck longer/shorter than the scan's leaves the face 2-4 cm off and the bake
# puts eyes and mouth in the wrong place. A similarity fit (rotation, shift <= 4 cm, scale 0.92-1.08) of the head
# vertices onto the scan moves the head for the BAKE only (rest shape keeps the clean MakeHuman face), blended into
# the neck by the head's skin weight.
face_v = np.zeros(nv, bool); wh = np.zeros(nv)
if 'Head' in names:
  wh = W[:, names.index('Head')] / np.maximum(W.sum(1), 1e-9); hv = np.nonzero(wh > 0.5)[0]
  zr = P[hv, 2].min() + 0.62 * np.ptp(P[hv, 2]); hv = hv[P[hv, 2] < zr]   # face, ears, jaw: the scalp meets hair volume
  face_v[hv] = True
  Hs = P[hv].copy(); Rt, tt, st = np.eye(3), np.zeros(3), 1.0
  for it in range(12):
    Q = (st * (Rt @ P[hv].T)).T + tt; nn = np.array([skd.find(q)[1] for q in Q]); Y = sv[nn]
    Nq = (Rt @ N[hv].T).T; ok = (np.linalg.norm(Y - Q, axis=1) < max(0.015, 0.05 * (1 - it / 8))) & ((Nq * sn[nn]).sum(1) > 0.5)
    if ok.sum() < 50: break
    X0 = P[hv][ok]; mx, my = X0.mean(0), Y[ok].mean(0); Xc, Yc = X0 - mx, Y[ok] - my
    U_, S_, Vt_ = np.linalg.svd(Xc.T @ Yc); d_ = np.sign(np.linalg.det(Vt_.T @ U_.T)); D_ = np.diag([1, 1, d_])
    Rt = Vt_.T @ D_ @ U_.T; st = float(np.clip((S_ * np.diag(D_)).sum() / (Xc ** 2).sum(), 0.92, 1.08)); tt = my - st * Rt @ mx
  piv = P[hv].mean(0); shift = (st * (Rt @ piv) + tt) - piv
  if np.linalg.norm(shift) > 0.04: tt -= shift * (1 - 0.04 / np.linalg.norm(shift))
  Pm = (st * (Rt @ P.T)).T + tt; P = P + (Pm - P) * wh[:, None] ** 0.5
  N = N + ((Rt @ N.T).T - N) * wh[:, None] ** 0.5
  ang = math.degrees(math.acos(max(-1, min(1, (np.trace(Rt) - 1) / 2))))
  # the stance export takes the face lock's turn too (the head ICP is pulled around by hair: chin 25 deg up)
  if 'Head' in arm.pose.bones and 'Head' in rep.get('scan_pose', {}):
    hb0 = arm.pose.bones['Head']; keep_ = hb0.matrix_basis.copy()
    rotate_bone('Head', Rt, np.array(arm.matrix_world @ hb0.head)); rep['scan_pose']['Head'] = [round(x, 5) for x in hb0.matrix_basis.to_quaternion()]
    hb0.matrix_basis = keep_; bpy.context.view_layer.update()
  rep['face_lock'] = {'shift_mm': round(float(np.linalg.norm(shift)) * 1000, 1), 'scale': round(st, 3), 'deg': round(ang, 1), 'pairs': int(ok.sum())}
  print('FACE_LOCK', rep['face_lock'], flush=True)
# ---- face warp: a similarity lock cannot match proportions (humans3 walker: nostrils baked onto a cheek, lips smeared
# under the nose). Both faces are rendered front-on with the same camera, MediaPipe finds 478 landmarks on each, the
# landmarks are cast onto the scan / body surfaces, and the body face (bake copy only) is moved by the smooth
# landmark-to-landmark field. Env LM_PY (python with mediapipe) + LM_MODEL (face_landmarker.task); else skipped.
LM_PY, LM_MODEL = os.environ.get('LM_PY'), os.environ.get('LM_MODEL')
def lm_pass(tag):
  """landmarks from the fitted head's view; if a face is missed (humans3d: Ama's fitted head looked down, so the camera
  saw the top of her head), retry with the camera levelled and pitched up/down"""
  for mode in (0, 'level', -25, 25, -45):
    r = _lm_once(tag, mode)
    if r is not None:
      if mode != 0: print('FACE_LM_VIEW', tag, mode, flush=True)
      rep.setdefault('face_lm_view', {})[tag] = mode; return r
  return None
def _lm_once(tag, mode):
  """render scan + body face with one camera, landmarks on both, cast to 3D -> (S3, B3) or None"""
  import subprocess
  polys = [list(p.vertices) for p in body.data.polygons]; bvb = BVHTree.FromPolygons([Vector(p) for p in P], polys)
  bvs = BVHTree.FromObject(scan, dg)
  hb_ = arm.pose.bones['Head']; Rh = np.array((arm.matrix_world @ hb_.matrix).to_3x3().normalized() @ hb_.bone.matrix_local.to_3x3().inverted())
  Rl = Rt if 'face_lock' in rep else np.eye(3)
  fwd = Rl @ Rh @ np.array([0, -1.0, 0]); up = Rl @ Rh @ np.array([0, 0, 1.0])   # the body faces -Y at rest
  fwd /= np.linalg.norm(fwd); up = up - fwd * up.dot(fwd); up /= np.linalg.norm(up); rt = np.cross(up, fwd)
  if mode == 'level': fwd = np.array([fwd[0], fwd[1], 0.0]); up = np.array([0, 0, 1.0])
  elif mode: a_ = math.radians(mode); fwd, up = math.cos(a_) * fwd + math.sin(a_) * up, math.cos(a_) * up - math.sin(a_) * fwd
  fwd /= np.linalg.norm(fwd); up = up - fwd * up.dot(fwd); up /= np.linalg.norm(up); rt = np.cross(up, fwd)
  fc = P[face_v].mean(0); SZ, PX = 0.30, 512
  fo = bpy.data.objects.new('face_tmp', body.data.copy()); fo.data.vertices.foreach_set('co', P.ravel()); fo.data.update()
  sc.collection.objects.link(fo)
  cam = bpy.data.objects.new('lm_cam', bpy.data.cameras.new('lm_cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
  cam.data.type = 'ORTHO'; cam.data.ortho_scale = SZ; c0 = fc + fwd
  cam.matrix_world = Matrix([[rt[0], up[0], fwd[0], c0[0]], [rt[1], up[1], fwd[1], c0[1]], [rt[2], up[2], fwd[2], c0[2]], [0, 0, 0, 1]])
  if not sc.world: sc.world = bpy.data.worlds.new('w')
  sc.world.color = (0.8, 0.8, 0.8); sc.render.engine = 'CYCLES'; sc.cycles.samples = 16
  sc.cycles.device = 'CPU'
  if os.environ.get('GPU'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
  sc.render.resolution_x = sc.render.resolution_y = PX
  li = bpy.data.objects.new('lm_sun', bpy.data.lights.new('lm_sun', 'SUN')); sc.collection.objects.link(li)
  li.data.energy = 3; li.rotation_euler = Vector(-(fwd + 0.4 * up)).to_track_quat('-Z', 'Y').to_euler()
  hide0 = {o.name: o.hide_render for o in bpy.data.objects}; shots = {}
  for k, show in (('scan', scan), ('body', fo)):
    for o in bpy.data.objects:
      if o.type == 'MESH': o.hide_render = o != show
    sc.render.filepath = os.path.join(OUT, 'lm_%s_%s.png' % (tag, k)); bpy.ops.render.render(write_still=True); shots[k] = sc.render.filepath
  for o in bpy.data.objects: o.hide_render = hide0.get(o.name, False)
  for o in (fo, li, cam): bpy.data.objects.remove(o, do_unlink=True)
  lmj = os.path.join(OUT, 'lm_%s.json' % tag)
  try: subprocess.run([LM_PY, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'face_lm.py'), LM_MODEL, lmj, shots['scan'], shots['body']], timeout=300, check=False)
  except Exception as e: print('FACE_LM fail', e)
  L = json.load(open(lmj)) if os.path.exists(lmj) else {}
  ls_, lb_ = L.get(shots['scan']), L.get(shots['body'])
  if not (ls_ and lb_): return None
  def cast(pts, tree):
    out = []
    for x, y, _ in pts:
      o = fc + rt * ((x / PX - 0.5) * SZ) + up * ((0.5 - y / PX) * SZ) + fwd * 0.5
      hit = tree.ray_cast(Vector(o), Vector(-fwd), 1.0); out.append(np.array(hit[0]) if hit[0] is not None else np.full(3, np.nan))
    return np.array(out)
  return cast(ls_, bvs), cast(lb_, bvb)
def head_apply(R2, s2, t2):
  """move the head (blended into the neck) by a similarity, folded into the face-lock transform"""
  global P, N, Rt, st, tt
  Pm = (s2 * (R2 @ P.T)).T + t2; f_ = wh[:, None] ** 0.5; P = P + (Pm - P) * f_; N = N + ((R2 @ N.T).T - N) * f_
  Rt, st, tt = R2 @ Rt, s2 * st, s2 * (R2 @ tt) + t2
warp_d = np.zeros_like(P)
if face_v.any() and LM_PY and LM_MODEL and os.path.exists(LM_MODEL):
  rep['face_warp'] = {}
  r = lm_pass('a')
  if r is not None:   # 1) similarity from landmark pairs (trimmed), replaces a poor ICP lock
    S3, B3 = r; ok = ~np.isnan(S3 - B3).any(1)
    for k in range(3):
      X0, Y0 = B3[ok], S3[ok]; mx, my = X0.mean(0), Y0.mean(0); U_, S_, Vt_ = np.linalg.svd((X0 - mx).T @ (Y0 - my))
      D_ = np.diag([1, 1, np.sign(np.linalg.det(Vt_.T @ U_.T))]); R2 = Vt_.T @ D_ @ U_.T
      s2 = float(np.clip((S_ * np.diag(D_)).sum() / ((X0 - mx) ** 2).sum(), 0.85, 1.15)); t2 = my - s2 * R2 @ mx
      res = np.linalg.norm((s2 * (R2 @ B3.T)).T + t2 - S3, axis=1); ok = ok & (np.nan_to_num(res, nan=9) < np.percentile(res[ok], 80))
    head_apply(R2, s2, t2)
    rep['face_warp'].update({'sim_pairs': int(ok.sum()), 'sim_scale': round(s2, 3), 'sim_shift_mm': round(float(np.linalg.norm(t2 + s2 * R2 @ P[face_v].mean(0) - P[face_v].mean(0))) * 1000, 1), 'sim_resid_mm': round(float(np.median(res[ok])) * 1000, 1)})
    r = lm_pass('b')
  if r is not None:   # 2) residual per-landmark warp, smooth (12 mm kernel), fades out away from the landmarks
    S3, B3 = r; D = S3 - B3; ok = ~np.isnan(D).any(1) & (np.linalg.norm(np.nan_to_num(D), axis=1) < 0.025)
    rep['face_warp'].update({'pairs': int(ok.sum()), 'median_mm': round(float(np.median(np.linalg.norm(D[ok], axis=1))) * 1000, 1) if ok.any() else None})
    if ok.sum() > 200:
      Bl, Dl = B3[ok], D[ok]; SG = 0.012; reg = math.exp(-3.1)
      idx = np.nonzero(wh > 0.05)[0]; g = np.exp(-((P[idx, None, :] - Bl[None]) ** 2).sum(-1) / (2 * SG * SG))
      disp = (g @ Dl) / (g.sum(1) + reg)[:, None]; P[idx] += disp * (wh[idx, None] ** 0.5); warp_d[idx] = disp * (wh[idx, None] ** 0.5)
      rep['face_warp']['moved_p95_mm'] = round(float(np.percentile(np.linalg.norm(disp, axis=1), 95)) * 1000, 1)
      # the warp is part of the person's face shape: it goes into the rest offsets too (below)
  print('FACE_WARP', rep['face_warp'], flush=True)
# ---- shape: nearest point on the scan SURFACE along the body, capped + smoothed; hands/feet stay parametric
bvh = BVHTree.FromObject(scan, dg)
# hair: the scalp may move further out (HAIR_MAX) so the scan's hair volume comes with it; scalp = head vertices above
# the head bone's midpoint, cap blends from OMAX at the ears to HAIR_MAX at the crown
HMAX = float(os.environ.get('HAIR_MAX', '0.07')); cap = np.full(nv, OMAX)
if 'Head' in arm.pose.bones:
  hb_ = arm.pose.bones['Head']; z0 = (arm.matrix_world @ hb_.head).z; z1 = (arm.matrix_world @ hb_.tail).z
  zm = z0 + 0.45 * (z1 - z0); hv = (dom == 'Head') & (P[:, 2] > zm)
  cap[hv] = OMAX + (HMAX - OMAX) * np.clip((P[hv, 2] - zm) / max(1e-3, (z1 - zm)), 0, 1)
rep['scalp_verts'] = int((cap > OMAX).sum())
# FIT_TORSO_DEPTH (Duet 16 Dec; Wavecairn: Ama's seat and bust 2-3 cm slimmer than her scan in side profile): the 2.5 cm
# cap and the cloth-ridge cut both shaved the body's real volume. With the flag, bust and seat (trunk bones, and the top
# of the thighs below the pelvis) take up to OFFSET_MAX_TORSO (0.06 m) from the scan, and there the ridge cut only takes
# NARROW ridges (collar, hem: over ~2 cm, RIDGE_NARROW_ITERS 3), not the broad swell of a bust or a seat.
FTD = bool(os.environ.get('FIT_TORSO_DEPTH'))
torso = np.zeros(nv, bool)
if FTD:
  _tb = ('spine_01', 'spine_02', 'spine_03', 'pelvis')
  torso = np.isin(dom, _tb)
  if 'pelvis' in arm.pose.bones:
    _hz = (arm.matrix_world @ arm.pose.bones['pelvis'].head).z
    torso |= (np.char.find(dom.astype(str), 'thigh') >= 0) & (P[:, 2] > _hz - 0.14)
  cap[torso] = np.maximum(cap[torso], float(os.environ.get('OFFSET_MAX_TORSO', '0.06')))
  rep['torso_depth'] = {'verts': int(torso.sum()), 'cap_m': float(os.environ.get('OFFSET_MAX_TORSO', '0.06'))}
off = np.zeros_like(P)
for i, p in enumerate(P):
  loc, nrm, fi, dist = bvh.find_nearest(Vector(p), cap[i] * 2)
  if loc is not None and Vector(nrm).dot(Vector(N[i])) > 0.3: off[i] = np.array(loc) - p
mag = np.linalg.norm(off, axis=1) + 1e-9; over = mag > cap; off[over] *= (cap[over] / mag[over])[:, None]
keep = np.ones(nv)
for k in NOOFF: keep[np.char.find(dom.astype(str), k) >= 0] = 0
# the face keeps the clean MakeHuman shape (scan faces are the noisiest part and any offset that lands a few mm off
# melts the nose and lids: humans2/3 walker); the face lock already lines the scan's colour up with it
# Once landmarks line the faces up (face_warp pairs), the scan's face shape is trusted again, capped at FACE_MAX
FACE_OK = rep.get('face_warp', {}).get('pairs', 0) > 200
if FACE_OK:
  fm = float(os.environ.get('FACE_MAX', '0.012')); fmag = np.linalg.norm(off[face_v], axis=1) + 1e-9
  off[face_v] *= np.minimum(1, fm / fmag)[:, None]; rep['face_shape'] = 'scan (landmark-aligned, cap %.3f)' % fm
else: keep[face_v] = 0; rep['face_shape'] = 'makehuman'
adj = [[] for _ in range(nv)]
for e in body.data.edges: a, b = e.vertices; adj[a].append(b); adj[b].append(a)
for _ in range(int(os.environ.get('SHAPE_SMOOTH', '4'))):   # soften the parametric/scan border and the scan's noise
  keep = np.array([0.5 * keep[i] + 0.5 * np.mean(keep[adj[i]]) if adj[i] else keep[i] for i in range(nv)])
  off = np.array([0.5 * off[i] + 0.5 * off[adj[i]].mean(0) if adj[i] else off[i] for i in range(nv)])
off *= keep[:, None]
# cloth ridges: the scans wear T-shirts/jeans, so collars, hems and folds stood out of the body as narrow outward ridges
# (a ring round the neck base of walker/elder D, 14 Dec). Body shape is broad; cloth is narrow: the outward part of the
# offset that stands above its own wide average (RIDGE_ITERS ~4 cm) by more than RIDGE_MM is taken off below the head
RI = int(os.environ.get('RIDGE_ITERS', '14')); RMM = float(os.environ.get('RIDGE_MM', '1.5')) / 1000
if RI > 0:
  import scipy.sparse as sp_
  ed = np.array([e.vertices[:] for e in body.data.edges]); A = sp_.coo_matrix((np.ones(len(ed) * 2), (np.r_[ed[:, 0], ed[:, 1]], np.r_[ed[:, 1], ed[:, 0]])), shape=(nv, nv)).tocsr()
  deg = np.asarray(A.sum(1)).ravel(); deg[deg == 0] = 1
  Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9); on = (off * Nn).sum(1); sm = on.copy()
  for _ in range(RI): sm = 0.5 * sm + 0.5 * (A @ sm) / deg
  hp = on - sm; cut_ = np.maximum(0, hp - RMM)
  if FTD:   # trunk: narrow ridges only (cloth), the broad swell stays
    sn = on.copy()
    for _ in range(int(os.environ.get('RIDGE_NARROW_ITERS', '3'))): sn = 0.5 * sn + 0.5 * (A @ sn) / deg
    cut_[torso] = np.minimum(cut_[torso], np.maximum(0, (on - sn)[torso] - RMM))
  rw = np.ones(nv); rw[face_v] = 0; rw[(dom == 'Head')] = 0
  for k in NOOFF: rw[np.char.find(dom.astype(str), k) >= 0] = 0
  off -= Nn * (cut_ * rw)[:, None]
  rep['ridge'] = {'verts': int(((cut_ * rw) > 0.0005).sum()), 'max_mm': round(float((cut_ * rw).max()) * 1000, 1)}
  print('RIDGE', rep['ridge'], flush=True)
rep['offset_p95_m'] = float(np.percentile(np.linalg.norm(off, axis=1), 95))
if FTD and torso.any():
  _on = (off * (N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9))).sum(1)
  rep['torso_depth'].update({'out_mm_p95': round(float(np.percentile(_on[torso], 95)) * 1000, 1), 'out_mm_max': round(float(_on[torso].max()) * 1000, 1)})
  print('TORSO_DEPTH', rep['torso_depth'], flush=True)
# ---- bake the scan colour into the body's UVs on the posed + shrinkwrapped shape
Pw = P + off
bake = bpy.data.meshes.new('bake'); bm = body.data.copy(); bm.vertices.foreach_set('co', Pw.ravel()); bm.update()
_es = [i for i, s_ in enumerate(body.material_slots) if s_.material and s_.material.name.lower().startswith('eye')]
if _es:   # helper eyes have their own planar UVs (param/eyes.py) over the middle of the skin atlas: baking them wrote face
  import bmesh   # colour over the hips island and skin_fill found no hips (humans3f, 12 Dec). Bake the skin faces only.
  B_ = bmesh.new(); B_.from_mesh(bm); bmesh.ops.delete(B_, geom=[f for f in B_.faces if f.material_index in _es], context='FACES'); B_.to_mesh(bm); B_.free(); bm.update()
bo_ = bpy.data.objects.new('bake_body', bm); sc.collection.objects.link(bo_)
img = bpy.data.images.new(ID + '_albedo', TEXPX, TEXPX, alpha=False); img.colorspace_settings.name = 'sRGB'
for m in list(bm.materials):
  pass
bm.materials.clear(); mt = bpy.data.materials.new('bake_target'); mt.use_nodes = True; bm.materials.append(mt)
tn = mt.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img; mt.node_tree.nodes.active = tn
for s in scan.material_slots:   # scan colour as emission: the bake copies colour, not lighting
  m = s.material
  if not m or not m.use_nodes: continue
  b = m.node_tree.nodes.get('Principled BSDF'); out = [n for n in m.node_tree.nodes if n.type == 'OUTPUT_MATERIAL'][0]
  em = m.node_tree.nodes.new('ShaderNodeEmission')
  if b and b.inputs['Base Color'].is_linked: m.node_tree.links.new(b.inputs['Base Color'].links[0].from_socket, em.inputs['Color'])
  elif b: em.inputs['Color'].default_value = b.inputs['Base Color'].default_value
  m.node_tree.links.new(em.outputs[0], out.inputs['Surface'])
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 4
if os.environ.get('GPU'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
for o in bpy.data.objects: o.select_set(False)
body.hide_render = True; arm.hide_render = True
scan.select_set(True); bo_.select_set(True); bpy.context.view_layer.objects.active = bo_
# humans1: 0.03/0.06 left half the torso unbaked where the arm fit was off; misses are filled from own skin later
bpy.ops.object.bake(type='EMIT', use_selected_to_active=True, cage_extrusion=float(os.environ.get('CAGE', '0.06')), max_ray_distance=float(os.environ.get('RAY', '0.2')), margin=8)
img.filepath_raw = os.path.join(OUT, ID + '_albedo.png'); img.file_format = 'PNG'; img.save()
if os.environ.get('POSED_OUT'):   # our body in the SCAN's pose with the scan colour (diagnostic: pose vs look on the photo bar)
  for o in list(sc.objects):
    if o is not bo_: o.hide_render = True
  pm = bpy.data.materials.new('posed_scan'); pm.use_nodes = True; pt = pm.node_tree.nodes.new('ShaderNodeTexImage'); pt.image = img
  pb = pm.node_tree.nodes['Principled BSDF']; pm.node_tree.links.new(pt.outputs['Color'], pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.6
  bm.materials.clear(); bm.materials.append(pm)
  for o in bpy.data.objects: o.select_set(o is bo_)
  bpy.context.view_layer.objects.active = bo_
  bpy.ops.export_scene.gltf(filepath=os.environ['POSED_OUT'], export_format='GLB', use_selection=True, export_image_format='JPEG')
px = np.array(img.pixels[:]).reshape(-1, 4); rep['baked_cover'] = float((px[:, :3].sum(1) > 0.01).mean())
# UV part map input for skin_fill.py: per-triangle UVs + the dominant bone of each corner
uv = body.data.uv_layers.active.data; tri = []; lab = []
for poly in body.data.polygons:
  if poly.material_index in _es: continue   # eyes: not on the skin atlas
  li = list(poly.loop_indices)
  for k in range(1, len(li) - 1):
    tri.append([uv[li[0]].uv[:], uv[li[k]].uv[:], uv[li[k + 1]].uv[:]])
    lab.append([dom[body.data.loops[j].vertex_index] for j in (li[0], li[k], li[k + 1])])
np.savez_compressed(os.path.join(OUT, 'uvparts.npz'), tri=np.array(tri, dtype=np.float32), lab=np.array(lab))
# offsets were measured on the locked (moved) head: turn them back into the head's own frame for the rest shape
off = off + warp_d   # landmark warp: the face moved to the scan's proportions, keep that shape at rest
if 'face_lock' in rep: back = (Rt.T @ off.T).T / st; off = off + (back - off) * wh[:, None] ** 0.5
# ---- back to rest: the offset is turned by the inverse of each vertex's blended bone transform
Ms = {}
for pb in arm.pose.bones: Ms[pb.name] = np.array(pb.matrix @ pb.bone.matrix_local.inverted())[:3, :3]
# ---- RELIEF (15 Dec): the scan's real surface on a subdivided copy, NOT capped/smoothed/ridge-cut. A real scan with its
# geometry smoothed fell from -2.6 to -5.1 on the 3-view photo check: folds, knees and muscle are what read as real.
# hybrid/scan_wear.py cuts the garment shell from this mesh. RELIEF_SUBDIV=0 skips it.
RSUB = int(os.environ.get('RELIEF_SUBDIV', '1'))
if RSUB > 0:
  rb = body.copy(); rb.data = body.data.copy(); rb.name = 'relief'; sc.collection.objects.link(rb)
  if rb.data.shape_keys: rb.shape_key_clear()
  am = [m_ for m_ in rb.modifiers if m_.type == 'ARMATURE']; am_obj = am[0].object if am else arm
  for m_ in list(rb.modifiers): rb.modifiers.remove(m_)
  sd_ = rb.modifiers.new('sd', 'SUBSURF'); sd_.levels = RSUB; sd_.subdivision_type = 'SIMPLE' if os.environ.get('RELIEF_SIMPLE') else 'CATMULL_CLARK'; sd_.uv_smooth = 'PRESERVE_BOUNDARIES'
  for o in bpy.data.objects: o.select_set(o is rb)
  bpy.context.view_layer.objects.active = rb; bpy.ops.object.modifier_apply(modifier='sd')
  ar_ = rb.modifiers.new('arm', 'ARMATURE'); ar_.object = am_obj
  dg.update(); e_ = rb.evaluated_get(dg); m_ = e_.to_mesh(); MW_ = np.array(rb.matrix_world)
  Pr = (MW_ @ np.c_[np.array([v.co[:] for v in m_.vertices]), np.ones(len(m_.vertices))].T).T[:, :3]; Nr = np.array([v.normal[:] for v in m_.vertices]) @ MW_[:3, :3].T; e_.to_mesh_clear()
  rn = [g.name for g in rb.vertex_groups]; nvr = len(rb.data.vertices); Wr = np.zeros((nvr, len(rn)))
  for v in rb.data.vertices:
    for g in v.groups: Wr[v.index, g.group] = g.weight
  domr = np.array(rn)[Wr.argmax(1)]
  RMAX = float(os.environ.get('RELIEF_MAX', '0.03')); offr = np.zeros_like(Pr)
  why = __import__('collections').Counter()
  for i, p in enumerate(Pr):
    if any(k in domr[i] for k in NOOFF) or domr[i] == 'Head': why['skip'] += 1; continue
    loc, nrm, fi, dist = bvh.find_nearest(Vector(p), RMAX)
    if loc is None: why['far'] += 1
    elif Vector(nrm).dot(Vector(Nr[i])) > 0.2: offr[i] = np.array(loc) - p; why['ok'] += 1
    else: why['normal'] += 1
  print('RELIEF_WHY', dict(why), flush=True)
  Wrn = Wr / np.maximum(Wr.sum(1, keepdims=True), 1e-9); roff = np.zeros_like(offr)
  for i in np.nonzero(np.abs(offr).sum(1) > 0)[0]:
    M = sum(Wrn[i, j] * Ms[rn[j]] for j in np.nonzero(Wrn[i])[0] if rn[j] in Ms)
    if isinstance(M, np.ndarray): U_, _, Vt_ = np.linalg.svd(M); roff[i] = (U_ @ Vt_).T @ offr[i]
    else: roff[i] = offr[i]
  rb.modifiers.clear(); Rr = np.array([v.co[:] for v in rb.data.vertices]); rb.data.vertices.foreach_set('co', (Rr + roff).ravel()); rb.data.update()
  rb.parent = None; rb.vertex_groups.clear(); rb.data.materials.clear()
  for o in bpy.data.objects: o.select_set(o is rb)
  bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_relief.glb'), export_format='GLB', use_selection=True)
  rep['relief'] = {'verts': nvr, 'moved': int((np.abs(roff).sum(1) > 0).sum()), 'p95_mm': round(float(np.percentile(np.linalg.norm(roff, axis=1), 95)) * 1000, 1)}
  print('RELIEF', rep['relief'], flush=True); bpy.data.objects.remove(rb)
Wn = W / np.maximum(W.sum(1, keepdims=True), 1e-9); rest_off = np.zeros_like(off)
for i in range(nv):
  M = sum(Wn[i, j] * Ms[names[j]] for j in np.nonzero(Wn[i])[0] if names[j] in Ms)
  if isinstance(M, np.ndarray):   # blended rotations shrink where bones disagree: use the nearest true rotation (polar)
    U_, _, Vt_ = np.linalg.svd(M); M = U_ @ Vt_
    rest_off[i] = M.T @ off[i]   # a rotation keeps length, so the cap holds (old solve() of the blend made 6 cm wrist spikes)
  else: rest_off[i] = off[i]
R0 = np.array([v.co[:] for v in body.data.vertices]); body.data.vertices.foreach_set('co', (R0 + rest_off).ravel()); body.data.update()
# rest export: mesh only (rig.py re-fits skeleton + weights), skin material with the baked albedo
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
body.modifiers.clear(); body.parent = None; body.vertex_groups.clear()
eye_slots = [i for i, s_ in enumerate(body.material_slots) if s_.material and s_.material.name.lower().startswith('eye')]
eye_p = np.array([p_.material_index in eye_slots for p_ in body.data.polygons])   # keep the helper eyes their own material
body.data.materials.clear(); sk = bpy.data.materials.new('skin'); sk.use_nodes = True; b = sk.node_tree.nodes['Principled BSDF']
t = sk.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; sk.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
b.inputs['Roughness'].default_value = 0.5; b.inputs['Specular IOR Level'].default_value = 0.2; body.data.materials.append(sk)
if eye_p.any():
  body.data.materials.append(bpy.data.materials.new('eye')); body.data.polygons.foreach_set('material_index', eye_p.astype(np.int32))
for o in bpy.data.objects: o.select_set(o == body)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_rest.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=92)
json.dump(rep, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
print('FIT_DONE', ID, 'median %.4f p90 %.4f offset_p95 %.4f baked %.2f' % (rep['median_m'], rep['p90_m'], rep['offset_p95_m'], rep['baked_cover']))

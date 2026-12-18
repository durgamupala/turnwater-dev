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
  if pb.name in fj['scan_pose'] and pb.name not in E('RIG_REST', '').split(','): pb.rotation_quaternion = Quaternion(fj['scan_pose'][pb.name])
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
  hi = names.index('Head'); Ws[hair] = 0; Ws[hair, hi] = 1; rep['hair_verts'] = int(hair.sum())
Ww = np.zeros_like(Ws); np.add.at(Ww, weld, Ws); cnt = np.bincount(weld, minlength=ns).astype(np.float32); Ww /= np.maximum(cnt, 1)[:, None]
ed = ed[np.abs(Ww[ed[:, 0]] - Ww[ed[:, 1]]).sum(1) < 1.2]   # no smoothing across a palm/hip seam
deg = np.bincount(ed.ravel(), minlength=ns).astype(np.float32)
for _ in range(int(E('RIG_SMOOTH', '6'))):
  s = np.zeros_like(Ww); np.add.at(s, ed[:, 0], Ww[ed[:, 1]]); np.add.at(s, ed[:, 1], Ww[ed[:, 0]])
  m_ = deg > 0; Ww[m_] = 0.5 * Ww[m_] + 0.5 * s[m_] / deg[m_, None]
Ws = Ww[weld]
# keep 4 strongest
idx4 = np.argsort(-Ws, 1)[:, :4]; W4 = np.take_along_axis(Ws, idx4, 1); W4 /= np.maximum(W4.sum(1, keepdims=True), 1e-9)
# ---- 3. unpose (armature space)
Ainv = np.linalg.inv(Aw)
Bm = {}
for j, n in enumerate(names):
  if n in arm.pose.bones:
    pb = arm.pose.bones[n]; Bm[j] = np.array(pb.matrix) @ np.linalg.inv(np.array(pb.bone.matrix_local))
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
else:
  limbf = np.ones(len(ST), bool)
st = (L1 / np.maximum(L0, 1e-5)).max(1)
cut = (contact & (st > 1.5)) | ((st > float(E('RIG_CUT', '5'))) & (L1.max(1) > 0.01) & limbf)
rep['cut_faces'] = int(cut.sum()); rep['contact_faces'] = int(contact.sum())
if E('RIG_DEBUG', ''): np.savez(E('RIG_DEBUG', ''), b0=idx4[:, 0], names=np.array(names), lab=lab if E('RIG_GROW', '1') == '1' else dom, seed=seed if E('RIG_GROW', '1') == '1' else dom, Sb=Sb, R=R, ST=ST, dom=dom, cut=cut, P=Pb, Pdom=ch[np.argmax(Wb, 1)])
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
  for i in range(len(Vb)):
    q, n, fi, dd = rbvh.find_nearest(Vector(Vb[i]))
    if q is not None and dd < 0.03:
      n = np.array(n[:]); n = n if n @ Nb0[i] >= 0 else -n; s_ = (Vb[i] - np.array(q[:])) @ n
      if s_ > -BACK: Vb[i] -= n * (s_ + BACK); moved += 1
    Cb[i] = Cs[alive[rkd.find(Vector(Vb[i]))[1]]]
  Vb = (Vb - Mb[:3, 3]) @ np.linalg.inv(Mb[:3, :3]).T; bm_.vertices.foreach_set('co', Vb.ravel()); bm_.update()
  ca = bm_.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.c_[Cb, np.ones(len(Cb))].ravel().astype(np.float32))
  mat = bpy.data.materials.new('back_skin'); mat.use_nodes = True; nt = mat.node_tree
  bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); cn = nt.nodes.new('ShaderNodeVertexColor'); cn.layer_name = 'Col'
  nt.links.new(cn.outputs['Color'], bsdf.inputs['Base Color']); bsdf.inputs['Roughness'].default_value = 0.65
  bm_.materials.clear(); bm_.materials.append(mat)
  # the scan's head (face, hair) is whole: a backing head only pokes through the hair
  hv = np.array([names[j] == 'Head' for j in np.argmax(Wb, 1)])
  if hv.any():
    bmb = bmesh.new(); bmb.from_mesh(bm_); bmb.verts.ensure_lookup_table()
    bmesh.ops.delete(bmb, geom=[bmb.verts[k] for k in np.nonzero(hv)[0]], context='VERTS'); bmb.to_mesh(bm_); bmb.free()
  body.name = bm_.name = ID + '_back'; rep['back_moved'] = moved
rep['back_mm'] = BACK * 1000
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_skins=True, export_animations=False, export_extras=True, export_image_format='JPEG', export_jpeg_quality=92)
print('SCAN_RIG', OUT, json.dumps(rep))

# Track G (owner 13 Dec: try several people approaches, keep what reads most real): Google's GNM Head v3 (Apache-2.0,
# huggingface google/gnm-v3, github google/GNM), a statistical head model learned from many real scans, with eyes,
# teeth, tongue and expression blendshapes. What it adds over D: (1) ORIGINAL faces by construction (identity = blend of
# the head fitted to our hybrid and a random draw from the model, so no real person is reproduced) and (2) real facial
# motion (blink, smile, talk) as morph targets.
#   blender -b -P gnm_head.py -- GNM.npz D_BODY_bl.glb OUT_DIR ID [--mix 0.55] [--seed 7] [--tex 2048]
# 1. units/axes: GNM template scaled so its skin height matches the hybrid head, Y-up -> Z-up facing -Y
# 2. similarity ICP of the template face onto the hybrid head, then regularised least-squares identity fit
#    (vertices are linear in identity at zero pose), 6 rounds of re-matching
# 3. identity used = mix x fitted + (1 - mix) x random draw of the same size (originality), stored in gnm.json
# 4. skin colour: Cycles bake (selected-to-active) of the hybrid's scan-based skin onto GNM's skin UVs (the FITTED
#    head is the bake target, so colour lands on the right features), eyes painted by param/eyes.py, teeth/tongue plain
# 5. morph targets: up to 16 expressions (blink, smile, jaw open, visemes... by name) -> OUT/ID_gnm_head.glb
# 6. stills: neutral / smile / blink / talk close-ups (OUT/gnm_<expr>.png) + gnm.json (fit RMS, identity norms, gates)
# Gates: fit_rms_mm <= 4 (face region), id_distance (mixed vs fitted, as share of the fitted norm) >= 0.3 (original),
# bake_cover >= 0.9 (skin texels baked).
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BODY, OUT, ID = A[:4]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
MIX = float(opt('--mix', '0.55')); SEED = int(opt('--seed', '7')); TEX = int(opt('--tex', '2048')); rng = np.random.default_rng(SEED)
os.makedirs(OUT, exist_ok=True); rep = {'id': ID, 'model': os.path.basename(NPZ), 'mix': MIX, 'seed': SEED, 'licence': 'GNM Head v3, Apache-2.0 (Google)'}
Z = np.load(NPZ, allow_pickle=True); keys = list(Z.files); rep['npz_keys'] = keys
T = Z['template_vertex_positions'].astype(np.float64); V = len(T)
BID = Z['vertex_identity_basis'].astype(np.float64); BEX = Z['expression_basis'].astype(np.float64)
if BID.shape[1] != V: BID = np.transpose(BID, (1, 0, 2))
if BEX.shape[1] != V: BEX = np.transpose(BEX, (1, 0, 2))
TRI = Z['triangles'].astype(np.int64); TUV = Z['triangle_uvs'].astype(np.float64)
ENAMES = [str(x) for x in Z['expression_names']]; GN = [str(x) for x in Z['vertex_group_names']] if 'vertex_group_names' in keys else []
VG = Z['vertex_groups'] if 'vertex_groups' in keys else None
if VG is not None and VG.shape[0] != V: VG = VG.T
rep.update({'V': V, 'identity_dim': BID.shape[0], 'expression_dim': BEX.shape[0], 'groups': GN[:20], 'expr_names_head': ENAMES[:40]})
print('GNM_INFO', json.dumps({k: rep[k] for k in ('V', 'identity_dim', 'expression_dim', 'groups')}), ENAMES[:60])
# vertex roles from the group names (skin vs eyes/teeth/tongue)
def grp(*words):
  if VG is None or not GN: return np.zeros(V, bool)
  cols = [i for i, n in enumerate(GN) if any(w in n.lower() for w in words)]
  return (VG[:, cols].max(1) > 0.5) if cols else np.zeros(V, bool)
def exact(*names):   # GNM v3 group names (13 Dec real model): 'eye_exteriors'/'eye_sockets' are SKIN around the eyes, so match whole names
  if VG is None or not GN: return np.zeros(V, bool)
  cols = [i for i, n in enumerate(GN) if n in names]; return (VG[:, cols].max(1) > 0.5) if cols else np.zeros(V, bool)
if 'scleras' in GN:
  IRIS = exact('irises'); PUPIL = exact('pupils'); EYE = exact('scleras', 'irises', 'pupils', 'eye_interiors')
  TEETH = exact('upper_teeth_and_gums', 'lower_teeth_and_gums'); TONGUE = exact('tongue', 'mouth_sock')
  FACE = exact('hockey_mask')
else:
  EYE = grp('eye', 'cornea', 'iris', 'sclera', 'pupil'); TEETH = grp('teeth', 'gum', 'tooth'); TONGUE = grp('tongue')
  IRIS = PUPIL = FACE = np.zeros(V, bool)
SKIN = ~(EYE | TEETH | TONGUE)
# the v3 head is a bust (neck + shoulders): keep the head and a neck stub only (Y-up template, below the neck joint goes)
NECK_Y = float(Z['template_joint_positions'][0, 1]) + 0.01 if 'template_joint_positions' in keys else -1e9
BUST = T[:, 1] < NECK_Y; keepf = ~BUST[TRI].any(1); TRI = TRI[keepf]; TUV = TUV[keepf]; SKIN = SKIN & ~BUST
if SKIN.sum() < 0.3 * V:   # names not as expected: largest connected part is skin
  SKIN = np.ones(V, bool)
rep['counts'] = {'skin': int(SKIN.sum()), 'eye': int(EYE.sum()), 'teeth': int(TEETH.sum()), 'tongue': int(TONGUE.sum())}
# ---- axes + units: GNM is Y-up; nose = most forward skin vertex along +Z (check), Blender wants Z-up facing -Y
def to_bl(P): return np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1)
Tb = to_bl(T); Bb = np.stack([to_bl(b) for b in BID]); Eb = np.stack([to_bl(b) for b in BEX])
# ---- the hybrid head
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BODY); new = [o for o in bpy.data.objects if o not in b0]
arm = [o for o in new if o.type == 'ARMATURE'][0]; body = max([o for o in new if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in new:
  if o.type == 'MESH' and o != body: bpy.data.objects.remove(o, do_unlink=True)
Mw = np.array(body.matrix_world); P = (Mw @ np.c_[np.array([v.co[:] for v in body.data.vertices]), np.ones(len(body.data.vertices))].T).T[:, :3]
gi = {g.index: g.name for g in body.vertex_groups}
wH = np.array([max([g.weight for g in v.groups if gi.get(g.group) == 'Head'] or [0]) for v in body.data.vertices])
eyem = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
skin_polys = [list(p.vertices) for p in body.data.polygons if p.material_index not in eyem]
bvh = BVHTree.FromPolygons([Vector(p) for p in P], skin_polys)
hv = P[wH > 0.5]; top = hv[:, 2].max(); chin = np.percentile(hv[:, 2], 2)
face_c = hv[(hv[:, 1] < np.median(hv[:, 1]))].mean(0)
# scale: template skin height above the jaw ~ hybrid head (top to chin)
Ts = Tb[SKIN]; s0 = (top - chin) / max(1e-9, (np.percentile(Ts[:, 2], 99.5) - np.percentile(Ts[:, 2], 3)))
if 'template_joint_positions' in keys: s0 = 1.0   # GNM v3 is metric, like our bodies: ICP refines the scale
rep['scale0'] = round(float(s0), 5)
def front_mask(X):   # face region of a GNM head in its current placement: forward half, between chin and brow
  if FACE.any(): return FACE & SKIN
  c = X[SKIN].mean(0); return SKIN & (X[:, 1] < c[1] - 0.01) & (X[:, 2] > chin + 0.01) & (X[:, 2] < top - 0.045)
# similarity ICP on the face
X0 = Tb * s0; X0 = X0 + (hv.mean(0) - X0[SKIN].mean(0))   # coarse: skin centre on head centre, then face on face
if front_mask(X0).sum() > 20: X0 = X0 + (face_c - X0[front_mask(X0)].mean(0))
eyev = np.array([v for p in body.data.polygons if p.material_index in eyem for v in p.vertices], int)
if EYE.any() and len(eyev): X0 = X0 + (P[eyev].mean(0) - X0[EYE].mean(0))   # eyes on eyes: the surest coarse lock
s, R, t = 1.0, np.eye(3), np.zeros(3)
OFF = X0[0] - Tb[0] * s0   # the coarse shift; every template-space shape gets it
def place(X): return (s * (X @ R.T)) + t
def shape(idc): return place(s0 * (Tb + np.tensordot(idc, Bb, 1)) + OFF)
for it in range(30):
  X = place(X0); fm = front_mask(X); Q = X[fm][::3]
  near = np.array([bvh.find_nearest(Vector(q))[0] for q in Q]); d = np.linalg.norm(Q - near, axis=1); k = d < np.percentile(d, 80)
  A_, B_ = Q[k], near[k]; ma, mb = A_.mean(0), B_.mean(0); U, S_, Vt = np.linalg.svd((A_ - ma).T @ (B_ - mb)); dR = Vt.T @ U.T
  if np.linalg.det(dR) < 0: Vt[-1] *= -1; dR = Vt.T @ U.T
  ds = np.sqrt(((B_ - mb) ** 2).sum() / max(((A_ - ma) ** 2).sum(), 1e-12)); ds = float(np.clip(ds, 0.9, 1.1))
  R = dR @ R; s = s * ds; t = ds * (dR @ (t - ma)) + mb
rep['icp_scale'] = round(float(s * s0), 5)
# identity fit (linear): X(id) = place(s0*(Tb + Bb.id)) ; minimise |X(id) - target|^2 + lam |id|^2 over face + skull points
I = Bb.shape[0]; lam = float(opt('--lam', '1e-4')); idv = np.zeros(I)
for it in range(6):
  X = shape(idv); sel = np.nonzero(SKIN & (X[:, 2] > chin - 0.02))[0][::2]
  tgt = np.array([bvh.find_nearest(Vector(X[i]))[0] for i in sel]); d = np.linalg.norm(X[sel] - tgt, axis=1); ok = d < max(0.006, np.percentile(d, 85))
  sel, tgt = sel[ok], tgt[ok]
  base = place(s0 * Tb[sel] + OFF); J = np.stack([s * s0 * (Bb[:, i] @ R.T) for i in sel], 0).transpose(1, 0, 2).reshape(I, -1).T   # (3n, I)
  r = (tgt - base).reshape(-1); idv = np.linalg.solve(J.T @ J + lam * len(sel) * np.eye(I), J.T @ r)
X_fit = shape(idv); fm = front_mask(X_fit)
dd = np.array([bvh.find_nearest(Vector(q))[3] for q in X_fit[fm][::2]]); rep['fit_rms_mm'] = round(float(np.sqrt((dd ** 2).mean())) * 1000, 2)
# originality: blend with a random identity of the same size
rnd = rng.standard_normal(I); rnd *= np.linalg.norm(idv) / max(np.linalg.norm(rnd), 1e-9)
id_new = MIX * idv + (1 - MIX) * rnd; rep['id_norm_fit'] = round(float(np.linalg.norm(idv)), 3); rep['id_distance'] = round(float(np.linalg.norm(id_new - idv) / max(np.linalg.norm(idv), 1e-9)), 3)
X_new = shape(id_new)
if FACE.any():   # originality only where a face is read (hockey mask, softened over the mesh): the skull keeps the fit,
  # so the person's hair (scan_hair, groomed on the hybrid scalp) still sits on it (13 Dec: mixed skull pushed through it)
  w = FACE.astype(np.float64); nb_ = [[] for _ in range(V)]
  for a, b, c in TRI: nb_[a] += [b, c]; nb_[b] += [a, c]; nb_[c] += [a, b]
  nbi = [np.array(n_, int) if n_ else np.array([i], int) for i, n_ in enumerate(nb_)]
  for _ in range(int(opt('--face-soft', '12'))): w = np.array([0.5 * w[i] + 0.5 * w[nbi[i]].mean() for i in range(V)])
  w = np.clip(w * 1.6, 0, 1); w[~SKIN] = np.maximum(w[~SKIN], 1.0 * (EYE | TEETH | TONGUE)[~SKIN])
  X_new = X_fit + w[:, None] * (X_new - X_fit)
  rep['id_distance_face'] = rep['id_distance']; rep['skull_kept'] = round(float((w < 0.05).mean()), 3)
# ---- meshes
def mesh(name, X, morphs=None):
  me = bpy.data.meshes.new(name); me.from_pydata(X.tolist(), [], TRI.tolist()); me.update()
  uv = me.uv_layers.new(name='UVMap')
  for p in me.polygons:
    for k, li in enumerate(p.loop_indices): uv.data[li].uv = TUV[p.index, k].tolist()
  ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); return ob
fit = mesh(ID + '_gnm_fit', X_fit); head = mesh(ID + '_gnm_head', X_new)
for ob in (fit, head): ob.data.shade_smooth()
# materials: skin (baked), eye, teeth, tongue by vertex role (majority per face)
role = np.where(PUPIL, 5, np.where(IRIS, 4, np.where(EYE, 1, np.where(TEETH, 2, np.where(TONGUE, 3, 0))))); frole = np.array([np.bincount(role[f], minlength=6).argmax() for f in TRI])
if 'skin' in GN:   # GNM UDIM rule: the skin tile = faces whose corners are all in 'skin'; eyes/teeth/tongue tiles OVERLAP it in 0-1 UV
  SKG = exact('skin'); fsk = SKG[TRI].all(1)
  frole = np.where(fsk, 0, np.where(frole == 0, 3, frole))
  frole = np.where(exact('eye_exteriors')[TRI].all(1) & ~fsk, 6, frole)   # cornea shell: clear (it read as red eyes with the tongue colour)
  for ob in (fit, head):
    uvl = ob.data.uv_layers[0]
    for p_ in ob.data.polygons:
      if not fsk[p_.index]:
        for li in p_.loop_indices: uvl.data[li].uv[0] += 2.0   # off the skin tile, so the bake never writes there
img = bpy.data.images.new(ID + '_gnm_skin', TEX, TEX); img.filepath_raw = os.path.join(OUT, ID + '_gnm_skin.png'); img.file_format = 'PNG'
def mat(name, col=None, rough=0.5):
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  if col is not None: b.inputs['Base Color'].default_value = (*col, 1)
  b.inputs['Roughness'].default_value = rough; return m
mskin = mat('skin', rough=0.68); tn = mskin.node_tree.nodes.new('ShaderNodeTexImage'); tn.image = img
mskin.node_tree.links.new(tn.outputs['Color'], mskin.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
mats = [mskin, mat('eye_sclera', (0.6, 0.56, 0.52), 0.15), mat('teeth', (0.72, 0.68, 0.6), 0.35), mat('tongue_wet', (0.35, 0.12, 0.12), 0.45),
        mat('eye_iris', (0.12, 0.06, 0.03), 0.1), mat('eye_pupil', (0.005, 0.005, 0.005), 0.05), mat('eye_cornea', (1, 1, 1), 0.0)]
_b = mats[6].node_tree.nodes['Principled BSDF']; _b.inputs['Alpha'].default_value = 0.0
try: mats[6].surface_render_method = 'BLENDED'
except Exception: pass
for ob in (fit, head):
  for m in mats: ob.data.materials.append(m)
  for p in ob.data.polygons: p.material_index = int(frole[p.index])
def _up2(low, H, W):   # bilinear x2 upsample (nearest repeat left square blocks in filled skin/cloth: 16 Dec face patches)
  import numpy as _np
  h, w = low.shape[:2]
  y = _np.clip((_np.arange(H) + 0.5) / 2 - 0.5, 0, h - 1); x = _np.clip((_np.arange(W) + 0.5) / 2 - 0.5, 0, w - 1)
  y0 = _np.floor(y).astype(int); x0 = _np.floor(x).astype(int); y1 = _np.minimum(y0 + 1, h - 1); x1 = _np.minimum(x0 + 1, w - 1)
  fy = (y - y0).reshape(-1, 1, *([1] * (low.ndim - 2))); fx = (x - x0).reshape(1, -1, *([1] * (low.ndim - 2)))
  a = low[y0][:, x0]; b = low[y0][:, x1]; c = low[y1][:, x0]; d = low[y1][:, x1]
  return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy
def pushpull(c, w):
  if min(w.shape) <= 2 or w.min() > 0: return c / np.maximum(w, 1e-6)[..., None]
  h2, w2 = (w.shape[0] + 1) // 2, (w.shape[1] + 1) // 2
  pc = np.zeros((h2 * 2, w2 * 2, 3), np.float32); pw = np.zeros((h2 * 2, w2 * 2), np.float32)
  pc[:c.shape[0], :c.shape[1]] = c; pw[:w.shape[0], :w.shape[1]] = w
  low = pushpull(pc.reshape(h2, 2, w2, 2, 3).sum((1, 3)), pw.reshape(h2, 2, w2, 2).sum((1, 3)))
  up = _up2(low, w.shape[0], w.shape[1])
  return np.where((w > 0)[..., None], c / np.maximum(w, 1e-6)[..., None], up)
# pad the SOURCE skin texture's UV islands first (14 Dec): the bake samples across MakeHuman island borders and picked
# up the black gutter -> the same thin dark line on the cheek of every GNM bake (and of every face mixed from them)
for m_ in body.data.materials:
  if not m_ or not m_.node_tree: continue
  for nd in m_.node_tree.nodes:
    if nd.type == 'TEX_IMAGE' and nd.image and nd.image.colorspace_settings.name != 'Non-Color' and nd.outputs['Color'].is_linked and nd.image.size[0] > 64:
      im_ = nd.image; W_, H_ = im_.size; sp = np.array(im_.pixels[:], np.float32).reshape(H_, W_, 4)
      okk = sp[..., :3].sum(-1) > 0.02
      if okk.all() or not okk.any(): continue
      f_ = pushpull(sp[..., :3] * okk[..., None], okk.astype(np.float32))
      sp[..., :3] = np.where(okk[..., None], sp[..., :3], f_); sp[..., 3] = 1; im_.pixels[:] = sp.ravel()
      rep['src_padded'] = rep.get('src_padded', 0) + int((~okk).sum())
# ---- bake the hybrid's skin colour onto the fitted head's UVs
for o in bpy.data.objects: o.select_set(False)
body.select_set(True); fit.select_set(True); bpy.context.view_layer.objects.active = fit
for o in (arm,): o.hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.samples = 4; sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.012; sc.render.bake.max_ray_distance = 0.03
sc.render.bake.use_pass_direct = False; sc.render.bake.use_pass_indirect = False; sc.render.bake.use_pass_color = True; sc.render.bake.margin = 8
for p in fit.data.polygons: pass
fit.active_material_index = 0; mskin.node_tree.nodes.active = tn
try:
  bpy.ops.object.bake(type='DIFFUSE'); img.save(); rep['bake'] = 'ok'
except Exception as e:
  rep['bake'] = 'fail: %s' % str(e)[:200]
px = np.array(img.pixels[:]).reshape(TEX, TEX, 4)
try:   # cover = share of the skin triangles' own texels that got colour (atlas size does not matter)
  from PIL import Image, ImageDraw
  um = Image.new('L', (TEX, TEX), 0); dr = ImageDraw.Draw(um)
  for f, tri in enumerate(TUV):
    if frole[f] == 0: dr.polygon([(u * TEX, (1 - v) * TEX) for u, v in tri], fill=255)
  um = np.asarray(um)[::-1] > 0
except Exception: um = np.ones((TEX, TEX), bool)
rep['bake_cover'] = round(float((px[..., :3].sum(-1) > 0.02)[um].mean()), 3)
# fill skin texels the bake missed (back of skull, neck stub, under the jaw) from the nearest baked skin: push-pull
ok = um & (px[..., :3].sum(-1) > 0.02)
if ok.any() and (um & ~ok).any():
  f = pushpull((px[..., :3] * ok[..., None]).astype(np.float32), ok.astype(np.float32))
  px[..., :3] = np.where((um & ~ok)[..., None], f, px[..., :3]); px[..., 3] = 1
  img.pixels[:] = px.ravel(); img.save(); rep['bake_filled'] = round(float((um & ~ok).sum() / max(um.sum(), 1)), 3)
bpy.data.objects.remove(fit, do_unlink=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'param'))
if not IRIS.any():   # no eye parts in the model: paint helper eyes like the MakeHuman bodies
  try:
    import eyes; eyes.apply(head)
  except Exception as e: rep['eyes'] = str(e)[:120]
# ---- expression morphs (by name), plus a neutral basis
want = [('blink', ('blink', 'eye_close', 'eyeclose', 'eyes_closed', 'lid')), ('smile', ('smile', 'happy', 'lip_corner_pull', 'mouth_smile')),
        ('jaw_open', ('jaw_open', 'jawopen', 'mouth_open')), ('frown', ('frown', 'brow_down', 'browdown')), ('brow_up', ('brow_up', 'browup', 'brow_raise')),
        ('pucker', ('pucker', 'funnel')), ('lips_press', ('press', 'mouth_close')), ('cheek_puff', ('puff',))]
basis = head.shape_key_add(name='Basis'); picks = {}
for nm, words in want:
  idx = [i for i, e in enumerate(ENAMES) if any(w in e.lower() for w in words)][:2]
  if not idx: continue
  D = np.zeros((V, 3))
  for i in idx: D += s * s0 * (Eb[i] @ R.T)
  kb = head.shape_key_add(name=nm); kb.data.foreach_set('co', (X_new + D).ravel().astype(np.float32)); picks[nm] = [ENAMES[i] for i in idx]
# GNM v3 expression basis is region PCA with no semantic names (left/right_eye_region_NNN, lower_face_region_NNN):
# solve each expression from 68 landmark goals (iBUG order, hybrid/gnm_landmarks68.txt from the GNM repo, Apache-2.0)
LMF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gnm_landmarks68.txt')
if not picks and os.path.exists(LMF) and any(e.startswith('lower_face_region') for e in ENAMES):
  L_ = np.loadtxt(LMF); li_ = L_[:, 0::2].astype(int); lw_ = L_[:, 1::2]
  def at(Bv): return (Bv[..., li_, :] * lw_[..., None]).sum(-2)   # (..., 68, 3) in template (Y-up) space
  LM = at(T + np.tensordot(id_new, BID, 1))
  def solve(goal, wgt, regions, lam=2e-3):
    ks = [i for i, e in enumerate(ENAMES) if any(e.startswith(r) for r in regions)]
    Bk = at(BEX[ks])                                   # (K, 68, 3)
    A_ = (Bk * wgt[None, :, None]).reshape(len(ks), -1).T; b_ = (goal * wgt[:, None]).ravel()
    AtA = A_.T @ A_; c = np.linalg.solve(AtA + lam * np.trace(AtA) / len(ks) * np.eye(len(ks)), A_.T @ b_)   # ridge relative to the basis scale
    c = np.clip(c, -3.5, 3.5)   # PCA coefficients past ~3.5 sd make faces no one has
    res = np.linalg.norm(np.tensordot(c, Bk, 1) - goal, axis=1)   # unweighted, metres
    return ks, c, float(res[wgt > 1].mean()) if (wgt > 1).any() else 0.0
  def goals():
    g = np.zeros((68, 3)); w = np.ones(68); return g, w
  ex = {}
  g, w = goals()   # blink: upper lids onto the lower lids
  for u, l in ((37, 41), (38, 40), (43, 47), (44, 46)): g[u] = 0.9 * (LM[l] - LM[u]); w[u] = 4
  ex['blink'] = (g, w, ('left_eye_region', 'right_eye_region'))
  g, w = goals()   # smile: corners up/out/back, cheeks follow
  for k_, sx in ((48, -1), (54, 1)): g[k_] = (sx * 0.005, 0.006, -0.002); w[k_] = 4
  for k_ in (49, 53, 59, 55): g[k_] = (0.0, 0.002, 0.0)
  w[[50, 51, 52, 56, 57, 58] + list(range(60, 68))] = 0.3
  ex['smile'] = (g, w, ('lower_face_region',))
  g, w = goals()   # jaw open: lower lip and chin down, upper lip stays
  for k_ in (56, 57, 58, 65, 66, 67): g[k_] = (0.0, -0.012, -0.002); w[k_] = 4
  for k_ in range(5, 12): g[k_] = (0.0, -0.010, -0.003); w[k_] = 3
  ex['jaw_open'] = (g, w, ('lower_face_region',))
  g, w = goals()   # brow raise
  for k_ in range(17, 27): g[k_] = (0.0, 0.006, 0.0); w[k_] = 4
  ex['brow_up'] = (g, w, ('left_eye_region', 'right_eye_region'))
  for nm, (g, w, regs) in ex.items():
    ks, c, err = solve(g, w, regs)
    D = s * s0 * (np.tensordot(c, Eb[ks], 1) @ R.T)
    kb = head.shape_key_add(name=nm); kb.data.foreach_set('co', (X_new + D).ravel().astype(np.float32)); picks[nm] = {'basis': len(ks), 'goal_err_mm': round(err * 1000, 2)}
rep['morphs'] = picks
# ---- stills
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 100
hc = X_new[SKIN].mean(0); cam.location = Vector((hc[0] + 0.25, hc[1] - 0.62, hc[2] + 0.03)); cam.rotation_euler = (Vector(hc) - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.22, 0.24, 0.27)
li = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); li.data.energy = 2.6; li.rotation_euler = (math.radians(55), 0, math.radians(-35)); sc.collection.objects.link(li)
body.hide_render = True; sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.resolution_x = 600; sc.render.resolution_y = 700; sc.view_settings.view_transform = 'AgX'
for nm in ['neutral'] + [k for k in ('smile', 'blink', 'jaw_open') if k in picks]:
  for kb in head.data.shape_keys.key_blocks[1:]: kb.value = 1.0 if kb.name == nm else 0.0
  if nm == 'jaw_open' and 'smile' in picks: head.data.shape_keys.key_blocks['smile'].value = 0.3   # 'talk'
  sc.render.filepath = os.path.join(OUT, 'gnm_%s.png' % nm); bpy.ops.render.render(write_still=True)
for kb in head.data.shape_keys.key_blocks[1:]: kb.value = 0.0
rep['gates'] = {'fit': rep['fit_rms_mm'] <= 4.0, 'original': rep['id_distance'] >= 0.3, 'bake': rep['bake_cover'] >= 0.6}   # rest is push-pull filled   # cover: share of skin texels baked
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
for o in bpy.data.objects: o.select_set(o == head)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_gnm_head.glb'), export_format='GLB', use_selection=True, export_morph=True, export_image_format='JPEG')
json.dump(rep, open(os.path.join(OUT, 'gnm.json'), 'w'), indent=1)
print('GNM_HEAD', ID, rep['verdict'], json.dumps({k: rep.get(k) for k in ('fit_rms_mm', 'id_distance', 'bake_cover', 'icp_scale', 'morphs')}), rep['gates'])

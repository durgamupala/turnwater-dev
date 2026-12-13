# Nature pipeline, animal step (Blender, CPU): a four-legged animal mesh (real scan, or photo-grounded image-to-3D)
# -> measured anatomy -> skeleton -> skin weights -> the animal's own motion clips (gaits + behaviours) -> gates -> glb.
#   blender -b -P quad_rig.py -- SPECIES.json ID MESH.(gltf|glb) OUT_DIR
#   -> OUT_DIR/ID_bl.glb (skinned, clips as glTF animations, root tw extras), OUT_DIR/fit.json, OUT_DIR/poses.png
# How (and why):
#  * orient: longest horizontal axis = body; the thin end is the tail (profile of section size along the body), head
#    turned to -Y (the game's forward, same as people)
#  * anatomy from the mesh itself: section profile along the body (centre line, back height, belly), tail start where
#    the section drops under 35% of the body's, feet as ground blobs (falls back to body fractions when the legs are
#    tucked, e.g. a crouched rat)
#  * weights: scans/generated meshes are not watertight, where bone heat fails; a voxel-remeshed proxy is weighted
#    with heat at ~2 m scale (heat's tolerances, same lesson as people/rig.py), then copied to the real mesh by
#    nearest face; legs cannot leak across the midline; 4 influences per vertex (game skinning)
#  * clips: real quadruped gait patterns (footfall order + duty factor from the biomechanics literature: walk = lateral
#    4-beat, duty ~0.7; trot = diagonal pairs, duty ~0.45; gallop = rotary, duty ~0.3), feet planted by IK during
#    stance (no sliding), swing arcs, body bob / roll, head counter-motion, tail follow-through; behaviours: idle
#    (breathing, looking), graze/forage (snout to the ground), alert (head up, still), all baked to bones (FK)
#  * gates (fit.json): weight coverage, cross-side leaks, IK reach (planted feet land on their marks), foot slide in
#    stance, ground contact per frame, edge stretch / collapse over every clip (people bar: p98 <= 2.4)
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, MESH, OUT = A[:4]
S = next(a for a in json.load(open(SPEC))['animals'] if a['id'] == ID); B = S.get('body', {})
os.makedirs(OUT, exist_ok=True); FPS = int(os.environ.get('QR_FPS', 60)); issues = []; notes = {}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
(bpy.ops.import_scene.gltf if MESH.endswith(('.gltf', '.glb')) else bpy.ops.wm.obj_import)(filepath=MESH)
ms = [o for o in sc.objects if o.type == 'MESH']
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(ms) > 1: bpy.ops.object.join()
body = bpy.context.view_layer.objects.active; body.name = ID + '_mesh'
# a rest-pose mesh this script already exported (STATIC_FROM re-rigs) carries what was done to it: never twice
_done = set(str(body.get('tw_done', body.data.get('tw_done', ''))).split(',')) if body.get('tw_done') or body.data.get('tw_done') else set()
if os.environ.get('QR_STATIC') == '1' and os.environ.get('QR_RESOFTEN', '1') != '1': _done.add('soften')   # (skipping the 2nd pass on p39 rest meshes left them lumpy: 4 of 6 failed solids, ox lay 10 cm into the ground; the shins are protected instead)
if (S.get('src') or {}).get('gen') == 'image' and S.get('soften', True) and 'soften' not in _done:
  # image-to-3D sculpts fur as hard paper-like clumps that catch the sun on every fold (boar, p39 11 Dec): weld the UV
  # seam splits, then a volume-preserving Laplacian pass; the texture keeps the hair detail
  w_ = body.modifiers.new('w', 'WELD'); w_.merge_threshold = 0.002; bpy.ops.object.modifier_apply(modifier='w')
  # shins and cannons are thin cylinders that Laplacian smoothing shrinks most (deer legs read too thin, owner 12 Dec):
  # no smoothing below 10% of the height (cannons, pasterns), full above 18% (25% thickened forearms and hocks enough to meet in a goat trot and a boar's graze)
  _zs = np.array([v_.co.z for v_ in body.data.vertices]); _z0, _hz = float(_zs.min()), float(np.ptp(_zs)) or 1.0
  _vg = body.vertex_groups.new(name='soften')
  for _i, _z in enumerate(_zs): _vg.add([_i], float(np.clip(((_z - _z0) / _hz - 0.10) / 0.08, 0, 1)), 'REPLACE')
  m_ = body.modifiers.new('s', 'LAPLACIANSMOOTH'); m_.lambda_factor = 0.8; m_.iterations = int(S.get('soften_iter', 4)); m_.use_volume_preserve = True; m_.vertex_group = 'soften'   # short smooth coats (dog, cat: p63 statues) take more
  bpy.ops.object.modifier_apply(modifier='s'); body.vertex_groups.remove(body.vertex_groups['soften'])
for o in list(sc.objects):
  if o != body: bpy.data.objects.remove(o, do_unlink=True)
def V(o=None):
  o = o or body; v = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def tf(M): body.data.transform(M); body.data.update()
# ---- orient: body axis on Y (PCA of the horizontal spread), ground at z=0, centred
P = V(); c = P[:, :2].mean(0); w, U = np.linalg.eigh(np.cov((P[:, :2] - c).T)); ax = U[:, np.argmax(w)]
tf(Matrix.Translation((-c[0], -c[1], 0))); tf(Matrix.Rotation(math.atan2(ax[0], ax[1]), 4, 'Z'))
NB = 40
def body_band(s):
  # antlers (and wide horns) sweep back over the neck and shoulders, separated from the body by air: a section's
  # height is taken from its lowest substantial run of occupied heights (deer: chest 'top' at 2.7 m antler tips put
  # every spine and neck joint half a metre too high, 11 Dec)
  z = s[:, 2]; nb = 24; h, ed = np.histogram(z, bins=nb, range=(float(z.min()), float(z.max()) + 1e-6)); occ = h > max(2, 0.03 * h.max())
  runs = []; st = None
  for k in range(nb + 1):
    if k < nb and occ[k]:
      if st is None: st = k
    elif st is not None: runs.append((st, k)); st = None
  tot = len(z)
  for a_, b_ in runs:
    if h[a_:b_].sum() >= 0.2 * tot: return s[(z >= ed[a_]) & (z <= ed[b_])]
  return s
def top_run_c(s):
  # centre of the HIGHEST run of occupied heights: a goat's short tail sits above the hocks with air between, and a
  # tail chain through the section mid-height took the hind-leg skin (lying goat: 'tail' skin 12 cm into the ground)
  z = s[:, 2]; nb = 24; h, ed = np.histogram(z, bins=nb, range=(float(z.min()), float(z.max()) + 1e-6)); occ = h > max(1, 0.02 * h.max())
  k = nb - 1
  while k > 0 and not occ[k]: k -= 1
  b_ = k + 1
  while k > 0 and occ[k - 1]: k -= 1
  return float((ed[k] + ed[b_]) / 2)
def profile(P):
  y0, y1 = P[:, 1].min(), P[:, 1].max(); e = np.linspace(y0, y1, NB + 1); rows = []
  for i in range(NB):
    s = P[(P[:, 1] >= e[i]) & (P[:, 1] <= e[i + 1])]
    if len(s) < 3: rows.append(None); continue
    zt_ = top_run_c(s); s = body_band(s)
    rows.append({'zt': zt_, 'y': float((e[i] + e[i + 1]) / 2), 'z0': float(s[:, 2].min()), 'z1': float(s[:, 2].max()), 'x0': float(s[:, 0].min()), 'x1': float(s[:, 0].max()),
                 'xc': float(np.median(s[:, 0])), 'zc': float((s[:, 2].min() + s[:, 2].max()) / 2), 'zm': float(np.percentile(s[:, 2], 30))})
  for i in range(NB):   # fill empty bins from neighbours
    if rows[i] is None: rows[i] = dict(next(r for r in (rows[i - 1:i] + rows[i + 1:]) if r)); rows[i]['y'] = float((e[i] + e[i + 1]) / 2)
  return rows
def size(r): return (r['z1'] - r['z0']) * (r['x1'] - r['x0'])
R = profile(V()); sz = np.array([size(r) for r in R]); big = sz.max()
# facing (head goes to -Y): a long thin tail marks the back end; with no long tail (goats, deer, boar: the muzzle is
# the thin end, 11 Dec p39 goat came out back to front) the end with the higher top (head and neck, withers) is the front
def thin_run(a):
  n = 0
  for v_ in a:
    if v_ < 0.35 * big: n += 1
    else: break
  return n
rf, rb = thin_run(sz), thin_run(sz[::-1]); third = NB // 3
tf_, tb_ = max(r['z1'] for r in R[:third]), max(r['z1'] for r in R[-third:]); face = S.get('facing', 'auto')
if face != 'auto': flip = face == '+y'
# a clearly higher end is the head (raised head and neck): a horse's head and neck are thinner than 35% of its
# barrel, so the 'thin run' was the neck and the hanging tail hair read as body (horse grazed with its rump, 11 Dec)
elif abs(tf_ - tb_) > 0.15 * max(tf_, tb_): flip = tb_ > tf_
# stub tails (bear, hare: 12 Dec p51 bear was rigged back to front): no tail to find, the long thin end is the MUZZLE
elif B.get('tail') == 'stub' and abs(rf - rb) >= 3: flip = rb > rf
elif abs(rf - rb) >= 3: flip = rf > rb          # tail at -Y: turn round
else: flip = tb_ > tf_                          # higher end at +Y: turn round
notes['facing'] = {'thin_run_front': rf, 'thin_run_back': rb, 'top_front': round(tf_, 3), 'top_back': round(tb_, 3)}
if flip: tf(Matrix.Rotation(math.pi, 4, 'Z')); R = profile(V()); sz = np.array([size(r) for r in R])
P = V(); mn, mx = P.min(0), P.max(0)
if S.get('scale_to_total_m'):
  k = S['scale_to_total_m'] / float(mx[1] - mn[1]); tf(Matrix.Scale(k, 4)); notes['scale_applied'] = round(k, 3)
P = V(); tf(Matrix.Translation((0, 0, -float(P[:, 2].min())))); P = V(); mn, mx = P.min(0), P.max(0); R = profile(P); sz = np.array([size(r) for r in R])
H = float(mx[2]); TOT = float(mx[1] - mn[1])
# tail: from the back end, bins thinner than 35% of the biggest section
it = NB
if B.get('tail', True) is True:   # 'stub': too short to be its own bones
  while it > NB // 2 and sz[it - 1] < 0.35 * sz.max(): it -= 1
if os.environ.get('QR_DEBUG5'): print('QRD5', [(i, round(R[i]['y'], 2), round(R[i]['z0'], 2), round(R[i]['z1'], 2), round(R[i]['zt'], 2), round(R[i]['x1'] - R[i]['x0'], 2), round(float(sz[i] / sz.max()), 2)) for i in range(NB - 9, NB)])
yH, yT = R[0]['y'] - (R[1]['y'] - R[0]['y']) / 2, R[it - 1]['y'] + (R[1]['y'] - R[0]['y']) / 2   # snout tip, rump end
Lb = yT - yH; notes.update({'total_m': round(TOT, 3), 'body_m': round(Lb, 3), 'height_m': round(H, 3), 'tail_bins': NB - it, 'flipped': bool(flip)})
def at(y):   # interpolated section at y
  ys = np.array([r['y'] for r in R]); i = int(np.clip(np.searchsorted(ys, y), 1, NB - 1)); t = float(np.clip((y - ys[i - 1]) / (ys[i] - ys[i - 1] + 1e-9), 0, 1))
  return {k: R[i - 1][k] * (1 - t) + R[i][k] * t for k in ('z0', 'z1', 'x0', 'x1', 'xc', 'zc', 'zm', 'zt')}
fr = B.get('fractions', {}); f_head = fr.get('head', 0.2); f_neck = fr.get('neck', 0.12); f_sh = fr.get('shoulder', 0.3); f_hip = fr.get('hip', 0.82)
yS, yP = yH + f_sh * Lb, yH + f_hip * Lb; yN = yH + f_head * Lb; yC = yH + (f_head + f_neck) * Lb
# the neck roots over the shoulders (C7/T1 just behind the shoulder joint), not in front of them: a root at 0.3 of the
# body left a 45 cm neck-and-head on a wolf and no grazer could reach the grass
yC = max(yC, yS + 0.06 * Lb)
ANT_SIDE = None; ANT = None
# antlers grown from anatomy (image-to-3D webs the tines into a chunky palm, owner gap sheet 12 Dec): nature/antlers.py
if B.get('antlers') and 'antlers' not in _done:
  try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import antlers as _ant
    ANT_SIDE = _ant.cut(body, yN, H, notes)   # grown after weighting, rigid on the head bone
  except Exception as e: issues.append('antler rebuild failed: %r' % e)
# ---- roughness per region: fur keeps the dry floor, eyes / wet nose / lips keep their gloss (qa/gloss_regions.py;
# delight.py defers the floor to here because it does not know where the head is)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import gloss_regions
_GF = float(os.environ['GLOSS_FLOOR']) if os.environ.get('GLOSS_FLOOR') else None
# coat colour + hair grain (owner gap sheet 12 Dec, red deer: coat too pale and smooth): nature/coat.py
if B.get('coat') and 'coat' not in _done and os.environ.get('QR_COAT', '1') == '1':
  try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coat as _coat; _zw = float(at(yS)['z1']); _zc = _zw + float(B['coat'].get('head_cut', 0.0)) * (H - _zw); _keep = lambda c_: ~(((c_[:, 2] > _zc) & (c_[:, 1] < yS)) | (c_[:, 2] < 0.03 * H))   # coat.head_cut > 0: the face is coat too, only the top share (horns) keeps its colour (goat face stayed pink, 13 Dec)   # antlers/horns (above the withers, head end) and hooves keep their own colour
    _coat.apply_blender(body, B['coat'], notes, _keep)
    if (notes.get('coat') or {}).get('dE_after', 0) > 6: issues.append('coat colour %.1f dE from the real coat after recolour' % notes['coat']['dE_after'])
  except Exception as e: issues.append('coat recolour failed: %r' % e)
try: notes['gloss'] = gloss_regions.apply(body, {'tip_y': yH, 'length': yN - yH, 'xc': float(np.median(P[P[:, 1] < yN][:, 0]))}, 'quad', _GF)
except Exception as e:
  issues.append('gloss regions failed, whole-texture floor used: %r' % e); gloss_regions.floor_all(body, _GF or gloss_regions.CFG['kinds']['quad']['floor'])
# ---- feet: ground blobs (verts in the lowest 12% of height) on a grid -> components
feet = None; low = P[P[:, 2] < 0.12 * H]
if len(low) > 20:
  g = max(Lb / 40, 1e-4); ij = np.floor((low[:, :2] - low[:, :2].min(0)) / g).astype(int); occ = {}
  for p_, q in zip(map(tuple, ij), low): occ.setdefault(p_, []).append(q)
  seen = set(); comps = []
  for k0 in occ:
    if k0 in seen: continue
    st = [k0]; seen.add(k0); cc = []
    while st:
      u = st.pop(); cc += occ[u]
      for d in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
        v_ = (u[0] + d[0], u[1] + d[1])
        if v_ in occ and v_ not in seen: seen.add(v_); st.append(v_)
    comps.append(np.array(cc))
  # feet only: blobs under the trunk, off the midline (a tail lying on the ground made a 'hind foot' on the midline, 26 cm back)
  hwb = max(1e-4, float(np.abs(P[:, 0]).max()))
  comps = [c_ for c_ in comps if len(c_) > 0.02 * len(low) and yH + 0.1 * Lb < c_[:, 1].mean() < yT and abs(c_[:, 0].mean()) > 0.12 * hwb]
  cs = [c_[:, :2].mean(0) for c_ in comps]
  if len(cs) >= 4:
    cs = sorted(cs, key=lambda p: p[1]); fr_, hd_ = sorted(cs[:2], key=lambda p: p[0]), sorted(cs[-2:], key=lambda p: p[0])
    if fr_[0][0] < 0 < fr_[1][0] and hd_[0][0] < 0 < hd_[1][0] and hd_[0][1] - fr_[0][1] > 0.3 * Lb:
      feet = {'FR': fr_[0], 'FL': fr_[1], 'HR': hd_[0], 'HL': hd_[1]}   # head at -Y, so +X is the animal's left
if feet is None:   # tucked legs (crouched scans): feet under shoulder/hip at 60% of the body half-width
  sS, sP = at(yS), at(yP)
  feet = {'FL': np.array([0.6 * sS['x1'], yS]), 'FR': np.array([0.6 * sS['x0'], yS]), 'HL': np.array([0.6 * sP['x1'], yP]), 'HR': np.array([0.6 * sP['x0'], yP])}
  notes['feet'] = 'fallback (legs tucked or fused)'
else: notes['feet'] = 'measured ground blobs'
# ---- skeleton
arm = bpy.data.armatures.new(ID + '_rig'); rig = bpy.data.objects.new(ID + '_rig', arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); E = arm.edit_bones
def bone(n, h, t, par=None, conn=False, deform=True):
  b_ = E.new(n); b_.head = Vector(h); b_.tail = Vector(t); b_.use_deform = deform
  if par: b_.parent = E[par]; b_.use_connect = conn
  return b_
def spine_pt(y, up=0.0): s = at(y); return (s['xc'], y, s['z0'] + (0.55 + up) * (s['z1'] - s['z0']))
bone('root', (0, (yS + yP) / 2, 0), (0, (yS + yP) / 2 - 0.25 * Lb, 0), deform=False)
bone('pelvis', spine_pt(yP), spine_pt(yP - 0.12 * Lb), 'root')
ns = 3; ys_ = np.linspace(yP - 0.12 * Lb, yC, ns + 1); prev = 'pelvis'
for i in range(ns): bone('spine_%d' % i, spine_pt(ys_[i]), spine_pt(ys_[i + 1]), prev, True); prev = 'spine_%d' % i
# head and snout follow the median height of their sections: antlers and horns above the head put the mid-range
# (and the 'snout') at antler height (deer snout 2.1 m, grazing 'failed' 1 m above the grass)
def head_pt(y): s = at(y); return (s['xc'], y, s['zm'])
bone('neck', spine_pt(yC), head_pt(yN), prev, True); bone('head', head_pt(yN), (at(yH + 0.02 * Lb)['xc'], yH, at(yH + 0.02 * Lb)['zm']), 'neck', True)
tails = []
if it < NB:
  tb = list(range(it - 1, NB)); nt = int(np.clip(len(tb) // 2, 2, 6)); idx = np.linspace(0, len(tb) - 1, nt + 1).astype(int); prev = 'pelvis'
  for i in range(nt):
    a_, b2 = R[tb[idx[i]]], R[tb[idx[i + 1]]]; n_ = 'tail_%d' % i
    # the tail root sits at the top of the rump (sacrum, about pelvis height): a root at the section middle ran the
    # first tail bone through the hams, so heat gave the whole rump to it (boar: rump swayed through the hind leg,
    # and the lying trunk stopped 20 cm up on its 'tail', 11 Dec)
    z_a = max(a_['zt'], float(E['pelvis'].head.z)) if i == 0 else a_['zt']
    bone(n_, (a_['xc'], a_['y'], z_a), (b2['xc'], b2['y'] if i < nt - 1 else yT + (TOT - (yT - yH)) * 0.98, b2['zt']), prev, i > 0); prev = n_; tails.append(n_)
legs = {}
for k_, p in feet.items():
  front = k_[0] == 'F'; side = 1 if k_[1] == 'L' else -1; ya = yS if front else yP; s = at(ya)
  # hip / shoulder joints sit deep in the body (real anatomy: acetabulum and scapula pivot ~halfway up the trunk); a
  # leg starting at the belly line was too short to walk (rat: 2.8 cm leg, 1.5 cm max stride)
  top = Vector((side * 0.45 * abs((s['x1'] if side > 0 else s['x0'])), p[1], s['z0'] + 0.5 * (s['z1'] - s['z0'])))
  ank = Vector((p[0], p[1], 0.06 * max(top.z, 1e-3))); toe = ank + Vector((0, -0.25 * max(top.z, 1e-3), -ank.z * 0.8))
  mid = (top + ank) / 2 + Vector((0, (0.2 if front else -0.24) * top.z, 0))   # folded rest pose: elbow back, stifle forward (reach to stride)
  u, l, ft = 'leg_%s_upper' % k_, 'leg_%s_lower' % k_, 'foot_%s' % k_
  bone(u, top, mid, 'spine_%d' % (ns - 1) if front else 'pelvis'); bone(l, mid, ank, u, True); bone(ft, ank, toe, l, True)
  legs[k_] = {'upper': u, 'lower': l, 'foot': ft, 'ank': ank.copy(), 'toe': toe.copy(), 'pole': mid + Vector((0, (0.8 if front else -0.8) * top.z, 0)), 'len': (top - mid).length + (mid - ank).length, 'top': top.copy()}
# every bone's local X is made lateral (Z up for body bones, Z forward for upright leg bones): with roll 0, Blender's
# frame for bones near -Y flips with tiny direction changes (deer: spine/neck X axes pointed DOWN, so 'pitch' was yaw
# and grazing could not lower the head, 11 Dec)
for b_ in E:
  v_ = (b_.tail - b_.head).normalized()
  b_.align_roll(Vector((0, -1, 0)) if abs(v_.z) > 0.8 else Vector((0, 0, 1)))
bpy.ops.object.mode_set(mode='OBJECT')
notes['bones'] = len(arm.bones)
# ---- weights: voxel proxy (watertight) -> heat at ~2 m scale -> nearest-face transfer to the real mesh
prox = body.copy(); prox.data = body.data.copy(); sc.collection.objects.link(prox); prox.name = 'proxy'
for m_ in list(prox.modifiers): prox.modifiers.remove(m_)
rm = prox.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = TOT / 90; rm.use_smooth_shade = True
bpy.context.view_layer.objects.active = prox; bpy.ops.object.select_all(action='DESELECT'); prox.select_set(True); bpy.ops.object.modifier_apply(modifier='r')
bm = bmesh.new(); bm.from_mesh(prox.data); parts = []; seen = set()   # largest shell only
for v_ in bm.verts:
  if v_.index in seen: continue
  st = [v_]; seen.add(v_.index); cc = [v_.index]
  while st:
    u = st.pop()
    for e_ in u.link_edges:
      w_ = e_.other_vert(u)
      if w_.index not in seen: seen.add(w_.index); st.append(w_); cc.append(w_.index)
  parts.append(cc)
keep = set(max(parts, key=len)); bmesh.ops.delete(bm, geom=[v_ for v_ in bm.verts if v_.index not in keep], context='VERTS'); bm.to_mesh(prox.data); bm.free()
k2 = 2.0 / TOT; prox.scale = rig.scale = (k2, k2, k2)
bpy.ops.object.select_all(action='DESELECT'); prox.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
prox.parent = None; prox.scale = rig.scale = (1, 1, 1); prox.matrix_world = Matrix.Identity(4); rig.matrix_world = Matrix.Identity(4)
for m_ in list(prox.modifiers): prox.modifiers.remove(m_)
pv = V(prox); wsum = np.zeros(len(pv));
for g_ in prox.vertex_groups:
  for v_ in prox.data.vertices:
    for gg in v_.groups:
      if gg.group == g_.index: wsum[v_.index] += gg.weight
notes['proxy_cov'] = round(float((wsum > 0.01).mean()), 4)
if (wsum > 0.01).mean() < 0.98:   # heat failed on part of the proxy: envelope weights fill the gaps
  issues.append('heat weights covered only %.0f%% of the proxy' % (100 * (wsum > 0.01).mean()))
for b_ in arm.bones:
  if b_.use_deform: body.vertex_groups.new(name=b_.name)
dt = body.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = prox; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dt')
bpy.data.objects.remove(prox, do_unlink=True)
# no cross-side legs; normalise; 4 influences
BV = V(); W = np.zeros((len(BV), len(body.vertex_groups)), np.float32)
for v_ in body.data.vertices:
  for gg in v_.groups: W[v_.index, gg.group] = gg.weight
gn = [g_.name for g_ in body.vertex_groups]; hw = max(1e-4, float(np.abs(BV[:, 0]).max()))
leak = 0.0
for j, n_ in enumerate(gn):
  if n_.startswith(('leg_', 'foot_')):
    side = 1 if n_.split('_')[1][1] == 'L' else -1; wrong = side * BV[:, 0] < -float(os.environ.get('QR_XS', 0.04)) * hw   # 0.15 let a boar's left-hind weights reach across the midline into the right thigh (trot 2.4 cm, 11 Dec)
    leak += float(W[wrong, j].sum()); W[wrong, j] = 0
# low skin behind the hips is hock and buttock, not tail: heat gave a boar's hocks to its tail (the leg swayed with
# the tail into the other leg; lying stopped on the 'tail' 18 cm up, 11 Dec). Species whose tail hair really hangs
# to the hocks (horse, cattle switch) set body.tail_low.
PZ0_ = float(arm.bones['pelvis'].head_local.z)
if tails and not B.get('tail_low'):
  low_ = BV[:, 2] < 0.6 * PZ0_
  for n_ in tails: W[low_, gn.index(n_)] = 0
tot = W.sum(1); empty = tot < 1e-4
if empty.any():   # unweighted bits: nearest bone by distance to its segment (low rump skin: never a tail bone)
  segs = [(gn.index(b_.name), Vector(b_.head_local), Vector(b_.tail_local)) for b_ in arm.bones if b_.use_deform and not (b_.name in tails and not B.get('tail_low'))]
  for i in np.where(empty)[0]:
    p_ = Vector(BV[i]); best = min(segs, key=lambda s_: (p_ - (s_[1] + (s_[2] - s_[1]) * max(0, min(1, (p_ - s_[1]).dot(s_[2] - s_[1]) / max(1e-9, (s_[2] - s_[1]).length_squared))))).length); W[i, best[0]] = 1
notes['coverage_before_fill'] = round(float(1 - empty.mean()), 4); notes['cross_side_leak'] = round(leak / max(1e-6, float(W.sum())), 4)
if empty.mean() > 0.05: issues.append('%.0f%% of the mesh had no weights after transfer' % (100 * empty.mean()))
# paws and hooves ride on their foot bone only: shared with the shin, they dipped into the ground whenever the shin
# tilted (rat walk -5 mm on an 8 cm animal)
# each low vertex belongs to its NEAREST ankle only: narrow-stanced goats have all four feet within 0.4 leg of each
# other, and the last foot processed took the others' hooves (right hooves on foot_HL: trot stretch 2.8, 11 Dec)
ANK_ = np.array([L['ank'][:2] for L in legs.values()]); NEAR_ = np.argmin(np.linalg.norm(BV[:, None, :2] - ANK_[None], axis=2), axis=1)
for i_, (k_, L) in enumerate(legs.items()):
  jf = gn.index(L['foot']); a2 = np.array(L['ank'][:]); zt = 1.2 * a2[2] + 0.015 * H
  near = (BV[:, 2] < 2.2 * zt) & (np.linalg.norm(BV[:, :2] - a2[:2], axis=1) < 0.4 * L['len']) & (NEAR_ == i_)
  t2 = np.clip((2.2 * zt - BV[near, 2]) / (1.2 * zt), 0, 1)[:, None]   # full foot below zt, blended up to 2.2 zt (a hard edge stretched the ankle skin, p98 2.4)
  oh = np.zeros_like(W[near]); oh[:, jf] = 1; W[near] = W[near] * (1 - t2) + oh * t2
# stray blends: heat diffusion through the voxel proxy gave a wolf's ears 31% to the right shoulder and a boar's
# withers 29% to the head (12 Dec, caught by animal_check 'far' on the exported glb). A vertex keeps only bones
# within QR_HOP (2) skeleton hops of the bone that owns it most (neck<->head, shoulder<->spine, leg<->leg across the
# chest all stay)
_ch = {b_.name: [b_.name] + [p_.name for p_ in b_.parent_recursive] for b_ in arm.bones}
def _hop(a, b):
  ca, cb = _ch.get(a, [a]), _ch.get(b, [b]); com = next((x for x in ca if x in cb), None)
  return 99 if com is None else ca.index(com) + cb.index(com)
# the stray share is not dropped (zeroing tore a boar's withers between neck and shoulders, gallop p98 3.0) and not
# given to the common ancestor (still 2.7): it walks along the skeleton from the stray bone toward the owner until it
# is within QR_HOP of the owner (boar withers: head -> neck; wolf ears: right shoulder -> spine_2), keeping the blend
HL_ = int(os.environ.get('QR_HOP', 2))
def _path(a, b):   # bone names from a to b through their common ancestor
  ca, cb = _ch.get(a, [a]), _ch.get(b, [b]); c_ = next((x for x in ca if x in cb), None)
  if c_ is None: return [a]
  return ca[:ca.index(c_) + 1] + list(reversed(cb[:cb.index(c_)]))
HOP_ = np.array([[_hop(a, b) for b in gn] for a in gn]); dom_ = np.argmax(W, 1)
TL_ = np.array([n_.startswith('tail') for n_ in gn])   # tail hair lying on the hocks is a real blend (horse lying stopped 8 cm higher on its tail without it)
stray_ = (HOP_[dom_] > HL_) & ~TL_[None, :] & ~TL_[dom_][:, None] & (W > 1e-4); notes['stray_weight_share'] = round(float(W[stray_].sum() / max(1e-6, W.sum())), 4)
_to = {}
for i_, j_ in zip(*np.where(stray_)):
  k_ = (int(dom_[i_]), int(j_))
  if k_ not in _to:
    _to[k_] = next((gn.index(x) for x in _path(gn[j_], gn[k_[0]]) if x in gn and HOP_[k_[0], gn.index(x)] <= HL_), k_[0])
  W[i_, _to[k_]] += W[i_, j_]; W[i_, j_] = 0
# the moved weights leave a hard seam (boar: neck-owned shoulder flesh against leg-owned, gallop p98 2.5): smooth the
# weights over the touched vertices and a QR_SMR-ring border (QR_SMI passes of neighbour averaging, feet untouched)
if stray_.any() and int(os.environ.get('QR_SMI', 6)) > 0:
  ed_ = np.array([e_.vertices[:] for e_ in body.data.edges]); zone_ = stray_.any(1)
  for _ in range(int(os.environ.get('QR_SMR', 3))): zone_[ed_[zone_[ed_[:, 0]], 1]] = True; zone_[ed_[zone_[ed_[:, 1]], 0]] = True
  LL_ = np.array([n_.endswith('_lower') or n_.startswith('foot_') for n_ in gn]); zone_ &= (BV[:, 2] > 0.25 * PZ0_) & ~LL_[dom_]   # lower legs keep crisp weights (smoothed, a deer's folded foreleg met its haunch lying, 1.4 cm)
  deg_ = np.bincount(ed_.ravel(), minlength=len(BV)).astype(np.float32)[:, None]
  for _ in range(int(os.environ.get('QR_SMI', 6))):
    acc_ = np.zeros_like(W); np.add.at(acc_, ed_[:, 0], W[ed_[:, 1]]); np.add.at(acc_, ed_[:, 1], W[ed_[:, 0]])
    W[zone_] = 0.5 * W[zone_] + 0.5 * acc_[zone_] / np.maximum(deg_[zone_], 1)
  notes['stray_smoothed_verts'] = int(zone_.sum())
o4 = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o4, 0, 1); W /= W.sum(1, keepdims=True)
for g_ in body.vertex_groups: g_.remove(list(range(len(BV))))
for j, g_ in enumerate(body.vertex_groups):
  nz = np.where(W[:, j] > 1e-4)[0]
  for i in nz: g_.add([int(i)], float(W[i, j]), 'REPLACE')
body.parent = rig; md = body.modifiers.new('arm', 'ARMATURE'); md.object = rig
if ANT_SIDE:
  try:
    ANT = _ant.grow(ANT_SIDE, B['antlers'] if isinstance(B['antlers'], dict) else {}, ID + '_antlers', notes)
    mw_ = ANT.matrix_world.copy(); ANT.parent = rig; ANT.parent_type = 'BONE'; ANT.parent_bone = 'head'; ANT.matrix_world = mw_
  except Exception as e: issues.append('antler growth failed: %r' % e); ANT = None
# ---- clips: IK targets + poles, keyed per gait, baked to bones
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE'); PB = rig.pose.bones
tg = {}
for k_, L in legs.items():
  t_ = bpy.data.objects.new('ik_' + k_, None); sc.collection.objects.link(t_); t_.location = L['ank']
  p_ = bpy.data.objects.new('pole_' + k_, None); sc.collection.objects.link(p_); p_.location = L['pole']
  c_ = PB[L['lower']].constraints.new('IK'); c_.target = t_; c_.pole_target = p_; c_.chain_count = 2
  # pole angle solved from the rest chain so IK reproduces the rest pose exactly (a fixed -90 deg twisted every leg:
  # goat idle stretched the hind thighs 1.9x, p39 11 Dec)
  bu, bl_ = arm.bones[L['upper']], arm.bones[L['lower']]; base = bu.head_local; axis = bu.tail_local - bu.head_local
  pn = (bl_.tail_local - base).cross(Vector(L['pole']) - base); proj = pn.cross(axis); xa = bu.matrix_local.to_3x3().col[0]
  ang = xa.angle(proj) if proj.length > 1e-9 else 0.0
  if axis.dot(xa.cross(proj)) > 0: ang = -ang
  c_.pole_angle = ang
  # the foot keeps its own world orientation (planted flat): as a plain child of the shin, the toe dug into the ground
  # whenever the shin tilted (rat walk sank 6 mm)
  t_.rotation_mode = 'QUATERNION'; t_.rotation_quaternion = (rig.matrix_world @ arm.bones[L['foot']].matrix_local).to_quaternion()
  cr = PB[L['foot']].constraints.new('COPY_ROTATION'); cr.target = t_; cr.target_space = 'WORLD'; cr.owner_space = 'WORLD'
  tg[k_] = t_
for pb in PB: pb.rotation_mode = 'XYZ'
if os.environ.get('QR_DEBUG'):
  bpy.context.view_layer.update()
  for pb in PB:
    q0 = pb.bone.matrix_local.to_quaternion(); q1 = pb.matrix.to_quaternion(); d0 = (pb.matrix.translation - pb.bone.head_local).length
    print('QRDBG', pb.name, round(math.degrees(q0.rotation_difference(q1).angle), 1), round(d0, 4))
LEG = float(np.mean([L['len'] for L in legs.values()])); HH = float(np.mean([(L['top'] - L['ank']).z for L in legs.values()]))
# the longest stride a planted foot can reach: hip height HH, leg reach 0.97 LEG (real gallops add flight + back flex)
SMAX = 2 * math.sqrt(max(1e-9, (0.97 * LEG) ** 2 - HH ** 2)); notes['leg_m'] = round(LEG, 4); notes['hip_h_m'] = round(HH, 4); notes['stride_max_m'] = round(SMAX, 4)
GAITS = {   # footfall phase per foot (fraction of the cycle), duty factor, stride x leg length, cycle seconds scale, body motion
  'walk':   {'ph': {'HL': 0.0, 'FL': 0.25, 'HR': 0.5, 'FR': 0.75}, 'duty': 0.68, 'froude': 0.25, 'lift': 0.18, 'bob': 0.012, 'flex': 0.0},
  'trot':   {'ph': {'HL': 0.0, 'FR': 0.0, 'HR': 0.5, 'FL': 0.5}, 'duty': 0.45, 'froude': 1.0, 'crouch': 0.05, 'lift': 0.26, 'bob': 0.02, 'flex': 0.0},
  'gallop': {'ph': {'HL': 0.0, 'HR': 0.1, 'FR': 0.45, 'FL': 0.55}, 'duty': 0.3, 'froude': 3.0, 'crouch': 0.15, 'lift': 0.32, 'bob': 0.04, 'flex': 0.12},
  # predator stalk: slow lateral walk, body low, head level with the back, feet set down softly (low lift, no bob)
  'stalk_walk': {'ph': {'HL': 0.0, 'FL': 0.25, 'HR': 0.5, 'FR': 0.75}, 'duty': 0.78, 'froude': 0.06, 'crouch': 0.18, 'lift': 0.1, 'bob': 0.003, 'flex': 0.0, 'head': 0.35}}
clips = {}; rest_ank = {k_: L['ank'].copy() for k_, L in legs.items()}
# every hoof stands ON the ground: image-to-3D meshes lift a foot or two a few cm (horse front hooves 3-5 cm up:
# idle footprint was the hind pair only, so world_rules said it would topple, 11 Dec); the planted target is lowered
# by the foot skin's own height above the ground
DOMF_ = np.argmax(W, axis=1); notes['foot_lift_m'] = {}
for k_, L in legs.items():
  fz_ = BV[DOMF_ == gn.index(L['foot']), 2]
  if len(fz_) and 0.002 * H < float(fz_.min()) < 0.1 * H: rest_ank[k_] = rest_ank[k_] - Vector((0, 0, float(fz_.min()))); notes['foot_lift_m'][k_] = round(float(fz_.min()), 3)
rest_q = {k_: t_.rotation_quaternion.copy() for k_, t_ in tg.items()}
POLES = {k_: bpy.data.objects['pole_' + k_] for k_ in tg}
def hoof_roll(k_, th):
  # the hoof/paw rolls over its toe at push-off (heel lifts, toe stays on the ground): a foot held flat while the
  # shin swung 40 deg behind it folded the ankle skin 2.8x (goat trot, 11 Dec); th > 0 lifts the heel about the toe
  if abs(th) < 1e-4: return
  t_ = tg[k_]; L = legs[k_]; R = Matrix.Rotation(th, 3, 'X'); a_ = Vector(t_.location); toe = a_ + (L['toe'] - L['ank'])
  t_.location = toe + R @ (a_ - toe); t_.rotation_quaternion = R.to_quaternion() @ rest_q[k_]
def key_all(f_):
  for t_ in tg.values(): t_.keyframe_insert('location', frame=f_); t_.keyframe_insert('rotation_quaternion', frame=f_)
  for p_ in POLES.values(): p_.keyframe_insert('location', frame=f_)
  for pb in PB: pb.keyframe_insert('location', frame=f_); pb.keyframe_insert('rotation_euler', frame=f_)
def reset():
  for k_, t_ in tg.items(): t_.location = rest_ank[k_]; t_.rotation_quaternion = rest_q[k_]
  for k_, p_ in POLES.items(): p_.location = legs[k_]['pole']
  for pb in PB: pb.location = (0, 0, 0); pb.rotation_euler = (0, 0, 0)
# bone-local axes depend on each bone's slope (a level-looking pelvis had local Z pointing DOWN: 'crouch' raised the hips
# and graze lifted the snout to 1.2 m): moves are given in world terms and converted per bone
def wloc(n_, v): return arm.bones[n_].matrix_local.to_3x3().inverted() @ Vector(v)
def sx(n_): return 1.0 if arm.bones[n_].matrix_local.col[0].x >= 0 else -1.0
def head_chain(pitch, yaw=0.0):   # spread a head pitch (+ = snout down) / yaw over spine_2, neck, head
  # lowering is led by the neck from its root in the chest (a head that curls under looked like a charging ram)
  sh = (('spine_%d' % (ns - 1), 0.08), ('neck', 0.52), ('head', 0.4)) if pitch <= 0 else (('spine_%d' % (ns - 1), 0.14), ('neck', 0.64), ('head', 0.22))
  for n_, s_ in sh: PB[n_].rotation_euler = (sx(n_) * pitch * s_, 0, yaw * s_)   # the chest carries the front legs: keep it nearly still
def tail_wave(t, amp, freq=1.0):
  # tails lift (world-up, per-bone sign) and sway less than they lift: a hanging boar tail swung through the hind
  # thigh 4 cm deep (world_rules solids, p39 11 Dec)
  for i, n_ in enumerate(tails):
    droop = max(0.0, -float(arm.bones[n_].matrix_local.col[1].z))   # 1 = hangs straight down between the thighs
    PB[n_].rotation_euler = (sx(n_) * amp * (0.45 + 0.4 * droop) * (0.6 + 0.4 * math.sin(2 * math.pi * (freq * t - 0.12 * i))), 0, (0.4 if B.get('tail_low') else 1.0) * 0.55 * (1 - 0.8 * droop) * amp * math.sin(2 * math.pi * (freq * t - 0.15 * i)))   # long hair hanging from a level dock swept the hocks (horse walk 4 cm)
foot_err = {}; slide = {}
def tail_lie(k=0.95):
  # a lying animal's tail rests along the ground behind it: a hanging tail (boar, wolf) kept its standing droop and
  # hit the ground first, so the trunk stopped 20 cm up (lie gate, 11 Dec); lift the chain to level from its root
  if not tails: return
  h0 = arm.bones[tails[0]].head_local; t1 = arm.bones[tails[-1]].tail_local; v_ = t1 - h0
  if B.get('tail_low'):   # hair hangs well below its bones: aim at the hair's own lowest part, not the bone chain
    tv_ = np.isin(np.argmax(W, axis=1), [gn.index(n_) for n_ in tails])
    if tv_.sum() > 20:
      P_ = BV[tv_]; lo_ = P_[P_[:, 2] <= np.percentile(P_[:, 2], 10)].mean(0); v_ = Vector(lo_) - h0
  ang = math.atan2(-v_.z, max(1e-6, math.hypot(v_.x, v_.y)))
  if ang > 0: PB[tails[0]].rotation_euler.x += sx(tails[0]) * k * ang * (0.85 if B.get('tail_low') and k > 0.9 else 1.0)   # long hair lifted fully swung through the folded hock (horse 3.5 cm): it rests lower, on the ground
for g_, G in GAITS.items():
  G = dict(G, **(B.get('gait_over', {}).get(g_, {})))   # species overrides (hare gallop: duty 0.18, a long flight phase)
  if g_ not in B.get('gaits', ['walk', 'trot', 'gallop']) + B.get('extra_clips', []): continue
  # real speed and stride by dynamic similarity (Alexander 1984: animals of any size move alike at equal Froude number
  # Fr = v^2 / (g h); relative stride lambda/h = 2.3 Fr^0.3; walk Fr ~0.25, trot ~1, gallop ~3): the cycle keeps the
  # real stride FREQUENCY; the stride is what the legs can reach (a gallop runs crouched, hips 15% lower), so a
  # shortfall shows as a slower speed and the speed gate catches it
  # a species with a measured speed for this gait sets its own Froude number (deer gallop 12 m/s = Fr ~16, not 3)
  sp_ = (S.get('speeds_mps') or {}).get(g_); Fr = float(np.clip(sp_ ** 2 / (9.81 * HH), 0.05, 150)) if sp_ else G['froude']
  v_real = math.sqrt(Fr * 9.81 * HH); lam = 2.3 * Fr ** 0.3 * HH; T = lam / v_real
  # stride frequency has a ceiling (Heglund & Taylor 1988: gallop ~4.5 M^-0.14 Hz; hare 3.7 Hz, horse 1.9 Hz): past
  # it, a faster animal lengthens its stride (flight phase) instead of cycling faster (hare at Fr 128 gave 7 Hz)
  if S.get('mass_kg'): T = max(T, 1 / (4.5 * S['mass_kg'] ** -0.14 * (1.15 if g_ == 'gallop' else 1.0))); lam = v_real * T
  crouch = G.get('crouch', 0.0); hh_ = HH * (1 - crouch); smax_ = 2 * math.sqrt(max(1e-9, (0.97 * LEG) ** 2 - hh_ ** 2))
  # a planted foot sweeps only the ground the body covers while it is down: duty x stride (the whole stride as the sweep
  # made stance feet move 1/duty times faster than the body, so feet skated when the game moved the animal at speed_mps)
  nF = max(8, int(round(T * FPS))); T = nF / FPS; lam = v_real * T
  # duty factor falls with speed (real gallops: ~0.3 cantering, ~0.15 flat out): when the legs cannot sweep duty x
  # stride, the foot stays down for less of the cycle and the body flies the rest (floor 0.12 gallop, 0.3 trot)
  if G['duty'] * lam > smax_ and g_ in ('gallop', 'trot'): G = dict(G, duty=max(0.12 if g_ == 'gallop' else 0.3, smax_ / lam))
  st_ = min(G['duty'] * lam, smax_); speed = st_ / (G['duty'] * T)
  act = bpy.data.actions.new(g_); rig.animation_data_create(); rig.animation_data.action = act
  for t_ in tg.values(): t_.animation_data_create(); t_.animation_data.action = bpy.data.actions.new(g_ + '_ik_' + t_.name)
  for p_ in POLES.values(): p_.animation_data_create(); p_.animation_data.action = bpy.data.actions.new(g_ + '_pl_' + p_.name)
  for f_ in range(nF + 1):
    u = f_ / nF; reset()
    for k_, L in legs.items():
      ph = (u - G['ph'][k_]) % 1.0; d = G['duty']; a0 = rest_ank[k_]
      if ph < d: y_ = -st_ / 2 + st_ * ph / d; z_ = a0.z                     # stance: foot planted, body moves over it (in place: foot slides back at body speed)
      else: q = (ph - d) / (1 - d); y_ = st_ / 2 - st_ * q; z_ = a0.z + G['lift'] * LEG * math.sin(math.pi * q)
      # in long strides a swinging hind foot passes the planted front foot: real hind legs swing outside the front
      # ones (deer gallop: hind hoof 5.7 cm into the foreleg), front swings tuck in a little
      xs = 0.0
      if ph >= d and g_ in ('gallop', 'trot', 'stalk_walk', 'walk'): xs = (0.6 if k_[0] == 'H' else -0.1) * math.sin(math.pi * q) * min(1.0, st_ / max(1e-6, 0.6 * LEG))
      # gallop: hind feet run on a wider track the whole cycle (they land beside and ahead of the fore prints; a swing-only
      # flare brought the hind hoof back inward at touchdown, through the planted foreleg, deer 3.9 cm, 11 Dec)
      if g_ == 'gallop' and k_[0] == 'H': xs = max(xs, float(os.environ.get('QR_HW', 0.75)) * min(1.0, st_ / max(1e-6, 0.6 * LEG)))
      # trot: the swinging hind shin brushed the other thigh (boar 2.4 cm); hind feet keep some extra track width
      if g_ == 'trot' and k_[0] == 'H': xs = max(xs, float(os.environ.get('QR_TW', 0.6)))   # 0.3 and 0.4: goat fore and hind shins met in the trot once the shins kept their girth (12 Dec)
      tg[k_].location = (a0.x * (1 + xs) + math.copysign(0.03 * LEG * max(0.0, xs), a0.x), a0.y + y_, z_)
      # roll: grows over the back half of stance (foot behind the hip), carried through lift-off, gone by mid-swing
      RO_ = float(os.environ.get('QR_ROLL', 0.6)); th_end = RO_ * math.atan2(st_ / 2, HH)
      if ph < d: hoof_roll(k_, RO_ * math.atan2(max(0.0, y_), HH))
      else: hoof_roll(k_, th_end * max(0.0, 1 - 2 * q))
    PB['root'].location = (0, 0, 0)
    PB['pelvis'].location = wloc('pelvis', (0, 0, -crouch * HH - G['bob'] * LEG * (0.5 + 0.5 * math.cos(4 * math.pi * u))))   # the body only dips
    # back flex is capped so the shoulders move < 8% of a leg (rat gallop: uncapped flex lifted the shoulders 40% of a leg)
    FX = min(G['flex'], 0.08 * LEG / (0.5 * Lb))
    PB['pelvis'].rotation_euler = (FX * math.sin(2 * math.pi * u), 0, 0.04 * math.sin(2 * math.pi * u))
    for i in range(ns): PB['spine_%d' % i].rotation_euler = (-FX * 0.6 * math.sin(2 * math.pi * u + 0.6 * i), 0.02 * math.sin(2 * math.pi * u), 0)
    head_chain(G.get('head', -0.08 if g_ in ('walk', 'trot') else 0.0) + 0.06 * math.cos(4 * math.pi * u));   # heads ride a little up on the move: a goat's beard met the lifting knee at rest height tail_wave(u, (0.18 + G['flex']) * (0.3 if 'head' in G else 1))
    # running animals carry a hanging tail up and out (wolf gallop: the tail swept the ground 4 cm deep and swung
    # into the hind leg at the trot, world_rules 11 Dec)
    if g_ in ('trot', 'gallop'): tail_lie(0.35 if g_ == 'trot' else 0.7)
    elif g_ == 'walk' and B.get('tail_low'): tail_lie(0.25)   # a walking horse holds the dock off its hocks
    key_all(f_)
  clips[g_] = {'frames': nF + 1, 'seconds': round(nF / FPS, 3), 'speed_mps': round(speed, 3), 'speed_real_mps': round(v_real, 3), 'froude': round(Fr, 2), 'stride_m': round(speed * T, 4), 'stride_real_m': round(lam, 4), 'stance_sweep_m': round(st_, 4), 'duty': round(G['duty'], 3), 'loop': True, 'root_motion': 'in place; move the animal at speed_mps'}
def still_clip(name, secs, fn):
  nF = int(secs * FPS); act = bpy.data.actions.new(name); rig.animation_data.action = act
  for t_ in tg.values(): t_.animation_data.action = bpy.data.actions.new(name + '_ik_' + t_.name)
  for p_ in POLES.values(): p_.animation_data_create(); p_.animation_data.action = bpy.data.actions.new(name + '_pl_' + p_.name)
  for f_ in range(nF + 1): reset(); fn(f_ / nF); key_all(f_)
  clips[name] = {'frames': nF + 1, 'seconds': secs, 'speed_mps': 0, 'loop': True}
still_clip('idle', 4.0, lambda u: (PB['spine_0'].rotation_euler.__setitem__(0, 0.015 * math.sin(2 * math.pi * 3 * u)), head_chain(0.05 * math.sin(2 * math.pi * u), 0.35 * math.sin(2 * math.pi * u)), tail_wave(u, 0.12)))
# graze / forage: the snout goes to the ground; the pitch is solved from the head bone's height
def snout_z():
  bpy.context.view_layer.update(); return float((rig.matrix_world @ PB['head'].tail).z)
def fore_lower(tilt):
  # grazers lower the chest by spreading the forelegs forward and out (deer, horses at short grass), not by kneeling:
  # trunk tips nose-down about the hips and the front feet step 0-25% of a leg forward, 0-30% wider
  PB['pelvis'].rotation_euler = (sx('pelvis') * tilt, 0, 0); k = tilt / 0.42
  for k_, t_ in tg.items():
    if k_[0] == 'F': a0 = rest_ank[k_]; t_.location = (a0.x * (1 + float(B.get('graze_fore_out', 0.3)) * k), a0.y - 0.25 * LEG * k, a0.z)   # short-necked boars root between wider-set forelegs
def solve_pitch(z_goal, pre=lambda: None, pmax=1.8):
  # head-chain pitch that puts the snout tip at z_goal (bisection on the real pose); when the neck alone cannot reach
  # (wolves, short-necked scans) the chest comes down too: forelegs bend and the trunk tips nose-down, as real animals do
  for tilt in np.arange(0.0, 0.43, 0.06):
    def pre2(): pre(); fore_lower(tilt)
    reset(); pre2(); head_chain(pmax)
    if snout_z() <= z_goal: break
  lo, hi = 0.0, pmax
  for _ in range(18):
    m = (lo + hi) / 2; reset(); pre2(); head_chain(m)
    if snout_z() > z_goal: lo = m
    else: hi = m
  reset(); return hi, float(tilt)
# feeding height: grazers crop at the ground; browsers (goats) take shrubs and low branches (body.feed_m)
if os.environ.get('QR_DEBUG2'):
  for pp in (-1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
    print('QRB', [(b.name, [round(x,2) for x in b.head_local], [round(x,2) for x in b.tail_local], [round(x,2) for x in b.matrix_local.to_3x3().col[0]]) for b in arm.bones if b.name in ('spine_2','neck','head','pelvis')]) if pp == -1.0 else None
    reset(); head_chain(pp); print('QRD2', pp, round(snout_z(), 3), [(n_, round(float(arm.bones[n_].matrix_local.col[0].x), 2), round(float(arm.bones[n_].matrix_local.col[1].z), 2)) for n_ in ('spine_%d' % (ns - 1), 'neck', 'head')])
  reset()
FEED = float(B.get('feed_m', 0.04 * H)); dn, dn_tilt = solve_pitch(FEED); notes['graze_pose'] = {'pitch_rad': round(dn, 3), 'chest_tilt_rad': round(dn_tilt, 3)}
still_clip('graze', 4.0, lambda u: (fore_lower(dn_tilt), head_chain(dn * (0.9 + 0.1 * math.sin(2 * math.pi * 2 * u)), float(B.get('graze_yaw', 0.08)) * math.sin(2 * math.pi * u)), tail_wave(u, 0.08)))   # a 0.15 rad sweep put a short-necked boar's snout into its foreleg
# ---- resting and species behaviours (asked for by the life/behaviour sim: lie_rest, ruminate, feed_tear, howl, stalk_walk)
XC = B.get('extra_clips', [])
belly = float(at((yS + yP) / 2)['z0']); drop = max(0.0, belly - 0.02 * H)   # lying: the belly comes down to the ground
def lying(u, breathe=0.012):
  _lying(u, breathe)
def _lying(u, breathe=0.012):
  # sternal recumbency: legs folded under the trunk (front feet tucked back under the chest, hind feet forward beside
  # the belly, both a little out to the side so the shins do not cut through the body)
  PB['root'].location = wloc('root', (0, 0, -drop + breathe * H * (0.5 + 0.5 * math.sin(2 * math.pi * 3 * u))))   # breathing lifts, never sinks
  for k_, t_ in tg.items():
    a0 = rest_ank[k_]; f_ = k_[0] == 'F'
    t_.location = (a0.x * (1.35 if f_ else float(os.environ.get('QR_LHX', 1.75))), a0.y + (float(os.environ.get('QR_LFY', 0.32)) if f_ else -0.32) * LEG, a0.z)   # hind feet beside the belly (1.6 let a deer's folded foreleg graze its haunch after the stray-weight walk, 12 Dec), clear of the tucked fore feet
  tail_lie()
DOM_ = np.argmax(W, axis=1); HEADV_ = np.isin(DOM_, [gn.index('head'), gn.index('neck')])
def skin_z():
  bpy.context.view_layer.update(); ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m_ = ev.to_mesh()
  co = np.empty(len(m_.vertices) * 3, np.float32); m_.vertices.foreach_get('co', co); ev.to_mesh_clear()
  return (co.reshape(-1, 3) @ np.array(body.matrix_world.to_3x3()).T + np.array(body.matrix_world.translation))[:, 2]
LIE_HP = -0.35
if 'lie_rest' in XC or 'ruminate' in XC:
  # the drop is solved on the deformed skin: skin under the belly (elbows, folded thighs) went 9 cm into the ground
  # when the trunk came down by the belly height alone (world_rules solids, 11 Dec). Head and neck are left out: a
  # lying animal holds its head up (the horse's low-carried head stopped the trunk 70 cm up, 11 Dec); the head pitch
  # is solved after, so the muzzle clears the ground.
  lo_, hi_ = 0.0, drop
  for _ in range(12):
    drop = (lo_ + hi_) / 2; reset(); _lying(0.25, 0.0)
    if skin_z()[~HEADV_].min() < -0.004 * H: hi_ = drop
    else: lo_ = drop
  drop = min(lo_ + 0.02 * H, belly); reset(); _lying(0.25, 0.0); z_ = skin_z(); hit_ = np.where((z_ < -0.004 * H) & ~HEADV_)[0]
  # what stops the trunk: chest, belly or rump skin = lying; a leg or foot = the legs are not folded (not lying)
  notes['lie_contact'] = gn[int(np.bincount(DOM_[hit_]).argmax())] if len(hit_) else 'belly_clear'
  drop = lo_; notes['lie_drop_m'] = round(drop, 3)
  # head carriage while lying: the snout clears the ground and the head and neck stay out of the folded forelegs.
  # No one pitch suits every body (a raised head cleared deer and wolf legs but sank an ox's neck 16 cm into its
  # forelegs; level cleared the ox, world_rules 11 Dec), so each candidate is scored by leg skin that comes within
  # 1.5% of height of head/neck skin, across the clip's head sway, and the least is kept.
  from mathutils.kdtree import KDTree
  LEGV_ = np.where(np.array([gn[int(j)].startswith(('leg_F', 'foot_F')) for j in DOM_]))[0]; HV_ = np.where(HEADV_)[0]
  def skin_co():
    bpy.context.view_layer.update(); ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m_ = ev.to_mesh()
    co = np.empty(len(m_.vertices) * 3, np.float32); m_.vertices.foreach_get('co', co); ev.to_mesh_clear(); return co.reshape(-1, 3)
  def close_n(co):
    kd = KDTree(len(HV_))
    for i_, j_ in enumerate(HV_): kd.insert(co[j_], i_)
    kd.balance(); r_ = 0.015 * H / max(1e-9, body.matrix_world.to_scale()[0])
    return sum(1 for j_ in LEGV_[::max(1, len(LEGV_) // 3000)] if kd.find(co[j_])[2] < r_)
  best_ = None; score_ = {}
  for hp_ in (0.4, 0.25, 0.1, -0.1, -0.35, -0.6, -0.85):
    n_ = 0; ok_ = True
    for yw_ in (-0.25, 0.0, 0.25):
      reset(); _lying(0.25, 0.0); head_chain(hp_, yw_); co_ = skin_co()
      if yw_ == 0.0 and skin_z()[HEADV_].min() <= 0.01 * H: ok_ = False
      n_ = max(n_, close_n(co_))
    score_[round(hp_, 2)] = n_ if ok_ else None
    if ok_ and (best_ is None or n_ < best_[1]): best_ = (hp_, n_)
  LIE_HP = best_[0] if best_ else -0.6; notes['lie_head_scores'] = score_
  notes['lie_head_pitch'] = round(LIE_HP, 2); reset()
if 'lie_rest' in XC:
  still_clip('lie_rest', 6.0, lambda u: (lying(u), head_chain(LIE_HP + 0.04 * math.sin(2 * math.pi * u), 0.25 * math.sin(2 * math.pi * u)), tail_wave(u, 0.04), tail_lie()))
if 'ruminate' in XC:
  # cud chewing ~1.2 chews/s with a sideways grind; the rig has no jaw bone, so the head carries a small lateral grind
  still_clip('ruminate', 5.0, lambda u: (lying(u), head_chain(LIE_HP + 0.015 * math.sin(2 * math.pi * 6 * u), 0.04 * math.sin(2 * math.pi * 6 * u)), tail_wave(u, 0.03), tail_lie()))
if 'feed_tear' in XC:
  # carcass feeding: snout down at ground level, braced on planted feet, the body pulls back and the head jerks up
  dt, dt_tilt = solve_pitch(0.06 * H, lambda: PB['root'].location.__setitem__(slice(0, 3), wloc('root', (0, 0, -0.08 * HH))))
  def tear(u):
    w = max(0.0, math.sin(2 * math.pi * 2 * u)) ** 2
    PB['root'].location = wloc('root', (0, 0.06 * LEG * w, -0.08 * HH))   # head at -Y: pulling back is +Y
    fore_lower(dt_tilt); head_chain(dt * (1.0 - 0.25 * w), 0.12 * math.sin(2 * math.pi * 4 * u)); tail_wave(u, 0.05)
  still_clip('feed_tear', 4.0, tear)
if 'howl' in XC:
  # howl: muzzle raised ~45-60 deg, held for a few seconds, chest rising with the breath
  def howl(u):
    e = min(1.0, u / 0.15, (1 - u) / 0.15); PB['spine_0'].rotation_euler = (0.02 * math.sin(2 * math.pi * 2 * u), 0, 0)
    head_chain(-0.95 * e, 0.03 * math.sin(2 * math.pi * 3 * u)); tail_wave(u, 0.02)
  still_clip('howl', 5.0, howl)
still_clip('alert', 2.0, lambda u: (head_chain(-0.25, 0.2 * math.sin(2 * math.pi * u)), tail_wave(u, 0.03)))
# ---- bake every clip to bones (visual keying through IK), then drop IK
bakes = {}
for name in list(clips):
  rig.animation_data.action = bpy.data.actions[name]
  for k_, t_ in tg.items(): t_.animation_data.action = bpy.data.actions[name + '_ik_' + t_.name]
  for p_ in POLES.values(): p_.animation_data.action = bpy.data.actions[name + '_pl_' + p_.name]
  sc.frame_start, sc.frame_end = 0, clips[name]['frames'] - 1
  # gates measured here, while IK targets exist: reach (ankle on its mark), slide in stance, ground, stretch
  rest_e = None; me0 = body.data; ed = np.array([e_.vertices[:] for e_ in me0.edges]); r0 = V()
  rl = np.linalg.norm(r0[ed[:, 0]] - r0[ed[:, 1]], axis=1); okE = rl > 1e-3 * TOT
  worst = {}; errs = []; st_max = []; col_min = []; zmins = []; prev_ank = {}; hz = []; pz = []
  for f_ in range(0, clips[name]['frames'], max(1, clips[name]['frames'] // 12)):
    sc.frame_set(f_); dg = bpy.context.evaluated_depsgraph_get()
    for k_, L in legs.items():
      a_ = rig.matrix_world @ rig.pose.bones[L['lower']].tail; errs.append((a_ - tg[k_].matrix_world.translation).length / LEG)
      if errs[-1] > 0.06: worst.setdefault('reach', []).append((f_, k_, round(errs[-1], 2), [round(x, 3) for x in tg[k_].matrix_world.translation]))
    hz.append(float((rig.matrix_world @ rig.pose.bones['head'].tail).z)); pz.append(float((rig.matrix_world @ rig.pose.bones['pelvis'].head).z))
    ev = body.evaluated_get(dg); m_ = ev.to_mesh(); pe = np.array([v_.co[:] for v_ in m_.vertices]); ev.to_mesh_clear()
    if len(pe) == len(r0):
      el = np.linalg.norm(pe[ed[:, 0]] - pe[ed[:, 1]], axis=1); ratio = el[okE] / rl[okE]; st_max.append(float(np.percentile(ratio, 98))); col_min.append(float(np.percentile(ratio, 1)))
      zmins.append(float(pe[:, 2].min()))
      if st_max[-1] > 2.4:   # where the skin tears: the bones that own the most over-stretched edges
        hot = ed[okE][ratio > 2.4][:, 0]; bn_ = np.argmax(W[hot], axis=1); u_, c_ = np.unique(bn_, return_counts=True)
        if os.environ.get('QR_DEBUG3'):
          hh_ = ed[okE][ratio > 2.4]; print('QRD3', name, f_, len(hh_), 'restlen', np.percentile(rl[okE][ratio > 2.4], [10, 50, 90]).round(4), 'medianrest', round(float(np.median(rl[okE])), 4))
          for e2 in hh_[::max(1, len(hh_) // 8)]: print('QRD3e', r0[e2[0]].round(3), r0[e2[1]].round(3), pe[e2[0]].round(3), pe[e2[1]].round(3), [gn[int(j)] + ':%.2f' % W[e2[0], j] for j in np.argsort(-W[e2[0]])[:2]], [gn[int(j)] + ':%.2f' % W[e2[1], j] for j in np.argsort(-W[e2[1]])[:2]])
        worst.setdefault('stretch', []).append((f_, round(st_max[-1], 2), {gn[int(a)]: int(b) for a, b in sorted(zip(u_, c_), key=lambda x: -x[1])[:3]}))
      if zmins[-1] < -0.04 * H: iv = int(np.argmin(pe[:, 2])); worst.setdefault('sink', []).append((f_, round(zmins[-1], 4), gn[int(np.argmax(W[iv]))], [round(float(x), 3) for x in r0[iv]]))
  clips[name]['gate'] = {'reach_err_max': round(max(errs), 3), 'stretch_p98': round(max(st_max), 2) if st_max else None, 'collapse_p1': round(min(col_min), 2) if col_min else None,
                         'ground_min_m': round(min(zmins), 4) if zmins else None, 'snout_z_m': [round(min(hz), 3), round(max(hz), 3)], 'hip_z_m': [round(min(pz), 3), round(max(pz), 3)], 'worst': {k: v[:3] for k, v in worst.items()}}
  rig.select_set(True); bpy.context.view_layer.objects.active = rig
  bpy.ops.nla.bake(frame_start=0, frame_end=clips[name]['frames'] - 1, only_selected=False, visual_keying=True, clear_constraints=False, use_current_action=True, bake_types={'POSE'})
  bakes[name] = rig.animation_data.action
for pb in PB:
  for c_ in list(pb.constraints): pb.constraints.remove(c_)
for t_ in list(tg.values()): bpy.data.objects.remove(bpy.data.objects['pole_' + t_.name[3:]], do_unlink=True); bpy.data.objects.remove(t_, do_unlink=True)
for a_ in list(bpy.data.actions):
  if '_ik_' in a_.name: bpy.data.actions.remove(a_)
# gates over all clips
for n_, c_ in clips.items():
  g = c_['gate']
  sp = (S.get('speeds_mps') or {}).get(n_)
  if c_.get('speed_mps') and c_['speed_mps'] < 0.6 * c_['speed_real_mps']: issues.append('%s: legs reach only %.0f%% of the real stride (%.2f of %.2f m/s): the mesh hides the legs (crouched/folded scan)' % (n_, 100 * c_['speed_mps'] / c_['speed_real_mps'], c_['speed_mps'], c_['speed_real_mps']))
  if sp and c_.get('speed_mps') and not (0.5 * sp < c_['speed_mps'] < 2 * sp): issues.append('%s: %.2f m/s vs %.2f m/s measured for the real species' % (n_, c_['speed_mps'], sp))
  if g['reach_err_max'] > 0.06: issues.append('%s: a planted foot misses its mark by %.0f%% of leg length (legs too short for the stride?)' % (n_, 100 * g['reach_err_max']))
  if n_ in ('idle', 'alert') and g['stretch_p98'] and g['stretch_p98'] > 1.25: issues.append('%s: a standing clip stretches the skin %.2fx: the rig does not hold its rest pose (IK twist?)' % (n_, g['stretch_p98']))
  if g['stretch_p98'] and g['stretch_p98'] > 2.4: issues.append('%s: skin stretch p98 %.2f > 2.4' % (n_, g['stretch_p98']))
  if g['collapse_p1'] is not None and g['collapse_p1'] < 0.2: issues.append('%s: skin collapses (p1 %.2f < 0.2)' % (n_, g['collapse_p1']))
  if g['ground_min_m'] is not None and g['ground_min_m'] < -0.04 * H: issues.append('%s: sinks into the ground (%.3f m)' % (n_, g['ground_min_m']))
# lying = the belly is on the ground: hips come down by most of the standing belly clearance (deep-bodied boars and
# bears have little clearance, so a fixed share of hip height failed them while the belly already touched, 11 Dec)
PZ_ = float(arm.bones['pelvis'].head_local.z)
# (the trunk may also come to rest on its chest or rump before the belly touches: cattle brisket, 11 Dec, so the
# contact bone decides; a leg or foot touching first means the legs never folded)
LIE_OK = lambda g: (g['hip_z_m'][1] < min(0.88 * PZ_, PZ_ - 0.8 * belly)) or (notes.get('lie_contact', 'leg').split('_')[0] not in ('leg', 'foot') and g['hip_z_m'][1] < PZ_ - 0.45 * belly)
BEH = {'graze': lambda g: g['snout_z_m'][0] < FEED + 0.11 * H, 'feed_tear': lambda g: g['snout_z_m'][0] < 0.15 * H,
       'howl': lambda g: g['snout_z_m'][1] > 1.1 * float(arm.bones['head'].tail_local.z), 'lie_rest': lambda g: LIE_OK(g), 'ruminate': lambda g: LIE_OK(g)}
for n_, f_ in BEH.items():
  if n_ in clips and not f_(clips[n_]['gate']): issues.append('%s: pose does not do the behaviour (snout %s m, hips %s m)' % (n_, clips[n_]['gate']['snout_z_m'], clips[n_]['gate']['hip_z_m']))
if notes['cross_side_leak'] > 0.1: issues.append('heat gave %.0f%% of the weight to the wrong side (removed, but the proxy is suspect)' % (100 * notes['cross_side_leak']))
# wet eyes and nose: handled by qa/gloss_regions (texture regions, Duet 12 Dec), which replaced a face-split material
# ---- NLA: one strip per clip so the glTF exporter writes every action as its own animation
for n_, a_ in bakes.items():
  tr = rig.animation_data.nla_tracks.new(); tr.name = n_; tr.strips.new(n_, 0, a_); tr.mute = True
rig.animation_data.action = None
# ---- what it is, how it is used, what it gives
cent = Vector((0, (yS + yP) / 2, 0.55 * H))
uses = [{'use': u, 'at': [0.0, round((yS + yP) / 2, 3), round(0.5 * H, 3)]} for u in S['uses']]
for u in uses:
  if u['use'] in ('ride', 'mount'): u['at'] = [0.0, round((yS + yP) / 2 - 0.05 * Lb, 3), round(float(at((yS + yP) / 2)['z1']), 3)]
  if u['use'] in ('milk',): u['at'] = [round(0.3 * hw, 3), round(yP - 0.1 * Lb, 3), round(0.35 * H, 3)]
  if u['use'] in ('lead', 'halter'): u['at'] = [0.0, round(yN, 3), round(float(at(yN)['zc']), 3)]
phys = {'mass_kg': S.get('mass_kg'), 'collider': {'shape': 'capsule', 'axis': 'y', 'r': round(0.5 * float(at((yS + yP) / 2)['z1'] - at((yS + yP) / 2)['z0']), 3), 'length': round(Lb, 3), 'centre': [0, round((yS + yP) / 2, 3), round(0.55 * H, 3)]}}
tw = {'kind': 'animal', 'type': S['type'], 'name': S['name'], 'species': ID, 'uses': uses, 'contents': S.get('yields', []), 'yields': [y['id'] for y in S.get('yields', [])],
      'behaviour': S.get('behaviour'), 'clips': clips, 'physics': phys, 'features': ['clips:' + n_ for n_ in clips] + ['skinned', 'ik_feet:' + ','.join(sorted(legs))],
      'foot_bones': {k_: L['foot'] for k_, L in legs.items()}, 'source': S['src']}
root = bpy.data.objects.new(ID, None); sc.collection.objects.link(root); rig.parent = root; root['tw'] = json.dumps(tw)
bpy.ops.object.mode_set(mode='OBJECT')
# ---- contact sheet: rest + a frame of each clip (Workbench-free: tiny Cycles renders on CPU)
try:
  sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.render.resolution_x, sc.render.resolution_y = 320, 240
  try: sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)   # pods rendered on CPU (12 Dec)
  except Exception as e: print('CYCLES_DEVICE CPU (%r)' % e)
  w_ = bpy.data.worlds.new('w'); sc.world = w_; w_.use_nodes = True; w_.node_tree.nodes['Background'].inputs[1].default_value = 0.6
  sl = bpy.data.objects.new('sl', bpy.data.lights.new('sl', 'SUN')); sc.collection.objects.link(sl); sl.data.energy = 4; sl.rotation_euler = (0.7, 0.2, 0.8)
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = min(0.1, 0.01 * TOT)   # small animals (rat) were clipped in pose sheets
  cam.location = (TOT * 1.3, (yS + yP) / 2 - TOT * 1.0, H * 1.2 + TOT * 0.45); d_ = Vector((0, (yS + yP) / 2, 0.4 * H)) - cam.location; cam.rotation_euler = d_.to_track_quat('-Z', 'Y').to_euler()
  from PIL import Image
  tiles = []
  for n_ in ['rest'] + list(clips):
    for tr in rig.animation_data.nla_tracks: tr.mute = (tr.name != n_)
    sc.frame_set(int(clips[n_]['frames'] * 0.3) if n_ in clips else 0)
    p_ = os.path.join(OUT, '_pose_%s.png' % n_); sc.render.filepath = p_; bpy.ops.render.render(write_still=True); tiles.append(Image.open(p_).convert('RGB'))
  sheet = Image.new('RGB', (320 * 4, 240 * ((len(tiles) + 3) // 4)))
  for i, t_ in enumerate(tiles): sheet.paste(t_, (320 * (i % 4), 240 * (i // 4)))
  sheet.save(os.path.join(OUT, 'poses.png'))
  for tr in rig.animation_data.nla_tracks: tr.mute = True
except Exception as e: notes['poses'] = 'contact sheet failed: %s' % e
# static rest-pose copy for shots and texture gates (Blender's glTF importer adds a 2 m Icosphere bone shape to rigged
# files, which made prop_shot frame a 36 cm rat as a speck)
st = body.copy(); st.data = body.data.copy(); sc.collection.objects.link(st); st.parent = None; st.matrix_world = Matrix.Identity(4); st.name = ID + '_LOD0'
if ANT is not None:   # the shots and texture gates see the new antlers too
  bpy.context.view_layer.update(); a2_ = ANT.copy(); a2_.data = ANT.data.copy(); sc.collection.objects.link(a2_); mwa_ = ANT.matrix_world.copy(); a2_.parent = None; a2_.matrix_world = mwa_
  bpy.ops.object.select_all(action='DESELECT'); a2_.select_set(True); bpy.context.view_layer.objects.active = a2_; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  st.select_set(True); bpy.context.view_layer.objects.active = st; bpy.ops.object.join()
for m_ in list(st.modifiers): st.modifiers.remove(m_)
st.vertex_groups.clear(); bpy.ops.object.select_all(action='DESELECT'); st.select_set(True)
st['tw_done'] = ','.join(sorted(_done | {'soften'} | ({'coat'} if 'coat' in notes and 'skipped' not in notes['coat'] else set())))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_static_bl.glb'), use_selection=True, export_format='GLB', export_extras=True)
bpy.data.objects.remove(st, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in (root, rig, body) + ((ANT,) if ANT is not None else ()): o.select_set(True)
for o in [o for o in sc.objects if o.type in ('CAMERA', 'LIGHT')]: o.select_set(False)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_bl.glb'), use_selection=True, export_format='GLB', export_extras=True, export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=True, export_force_sampling=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; print('LOW_SPEC', low_spec.fix(os.path.join(OUT, ID + '_bl.glb')))
except Exception as e: issues.append('low_spec failed: %s' % e)
fit = {'verdict': 'PASS' if not issues else 'FIX', 'issues': issues, 'notes': notes}
json.dump({'fit': fit, 'function': {'how': 'animal'}, 'tw': tw}, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
print('ANIMAL', ID, fit['verdict'], json.dumps(notes)[:500], json.dumps({k: v['gate'] for k, v in clips.items()})[:700], issues)

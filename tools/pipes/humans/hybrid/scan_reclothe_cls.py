# Scan clothes -> era clothes, step 1 (Blender): class every face of a scan-first figure's scan mesh by what it is
# (skin, hair, top, bottoms, shoe), on the welded surface, so printed text/graphics on a T-shirt count as the shirt.
# A face's class comes from its texture colour (3 corners + centre); unclear faces (print, shadowed seams) take the
# majority of their welded neighbours over a few passes. Writes OUT.npz: uv tris (n,3,2), class per tri, names.
#   blender -b -P scan_reclothe_cls.py -- RIG_bl.glb TEX.png OUT.npz
# Class colours are tuned per scan by env (Ama 042: lavender tee, blue denim, white sneakers):
#   RC_TOP_HUE 112-160, RC_BOT_HUE 88-112 (OpenCV hue 0-180), shoes = bright low-chroma under RC_SHOE_Z (m above floor)
import bpy, sys, os, json
import numpy as np
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; RIG, TEX, OUT = A[:3]
E = lambda k, d: os.environ.get(k, d)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=RIG)
so = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.endswith('_scan')); me = so.data
img = bpy.data.images.load(TEX); W, H = img.size
px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = (px.reshape(H, W, 4)[..., :3] * 255).astype(np.uint8)
me.calc_loop_triangles(); LT = me.loop_triangles; nt = len(LT)
uvl = np.empty(len(me.loops) * 2); me.uv_layers.active.data.foreach_get('uv', uvl); uvl = uvl.reshape(-1, 2)
TL = np.array([tuple(t.loops) for t in LT]); TV = np.array([tuple(t.vertices) for t in LT]); UV = uvl[TL]
V = np.array([so.matrix_world @ v.co for v in me.vertices]); C3 = V[TV].mean(1)
# sample: 3 corners pulled 20% in + centre
pts = np.concatenate([0.8 * UV + 0.2 * UV.mean(1, keepdims=True), UV.mean(1, keepdims=True)], 1)   # (n,4,2)
xi = np.clip((pts[..., 0] % 1) * (W - 1), 0, W - 1).astype(int); yi = np.clip((pts[..., 1] % 1) * (H - 1), 0, H - 1).astype(int)
rgb = px[yi, xi].astype(float) / 255   # (n,4,3) image rows bottom-up = blender v
def hsv(c):
  mx, mn = c.max(-1), c.min(-1); d = mx - mn + 1e-9; r, g, b = c[..., 0], c[..., 1], c[..., 2]
  h = np.where(mx == r, (g - b) / d % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 30   # opencv scale 0-180
  return h, np.where(mx > 0, d / np.maximum(mx, 1e-9), 0), mx
h, s, v = hsv(rgb)
def vote(m): return m.mean(1) >= 0.5
t0, t1 = map(float, E('RC_TOP_HUE', '112,160').split(',')); b0, b1 = map(float, E('RC_BOT_HUE', '88,112').split(','))
top = vote((h >= t0) & (h <= t1) & (s > 0.16) & (v > 0.24)); bot = vote((h >= b0) & (h < b1) & (s > 0.12) & (v > 0.2))
hair = vote((v < 0.22) & (s < 0.35)); skin = vote((h < 25) & (s > 0.28) & (v > 0.12) & (v < 0.85))
gz = V[:, 2].min(); shoe = vote((s < 0.16) & (v > 0.6)) & (C3[:, 2] < gz + float(E('RC_SHOE_Z', '0.16')))
NAMES = ['other', 'skin', 'hair', 'top', 'bottom', 'shoe', 'band', 'armskin']
cls = np.zeros(nt, int)
for k, m in ((1, skin), (2, hair), (3, top), (4, bot), (5, shoe)): cls[(cls == 0) & m] = k
cls[top & bot] = 0   # mixed: decide by neighbours
# welded adjacency (UV islands are split meshes): vertex key by position
key = np.round(V / 2e-5).astype(np.int64); _, wid = np.unique(key, axis=0, return_inverse=True); wid = wid.ravel(); TW = wid[TV]
from collections import defaultdict
ef = defaultdict(list)
for f, (a, b, c) in enumerate(TW):
  for e in ((a, b), (b, c), (c, a)): ef[(min(e), max(e))].append(f)
nb = [[] for _ in range(nt)]
for fs in ef.values():
  for f in fs:
    nb[f].extend(g for g in fs if g != f)
# unclear faces (print, seams): majority of neighbours over passes; then a smoothing pass for lone faces
for it in range(int(E('RC_PASSES', '60'))):
  ch = 0; new = cls.copy()
  for f in np.nonzero(cls == 0)[0]:
    c = [cls[g] for g in nb[f] if cls[g] > 0]
    if c: new[f] = max(set(c), key=c.count); ch += 1
  cls = new
  if ch == 0: break
for it in range(int(E('RC_SMOOTH', '3'))):
  new = cls.copy()
  for f in range(nt):
    c = [cls[g] for g in nb[f]]
    if len(c) >= 2:
      m = max(set(c), key=c.count)
      if m != cls[f] and c.count(m) >= 2 and cls[f] in (3, 4) and m in (3, 4): new[f] = m   # only top/bottom flips
  cls = new
# torso faces still 'other' with no classed neighbours: nearest classed face in 3D
left = np.nonzero(cls == 0)[0]
if len(left):
  kd = KDTree(int((cls > 0).sum())); ids = np.nonzero(cls > 0)[0]
  for i, f in enumerate(ids): kd.insert(C3[f], i)
  kd.balance()
  for f in left: cls[f] = cls[ids[kd.find(C3[f])[1]]]
# chest print: small non-top islands (skin/hair/other by colour) lying ON the shirt -> top. An island counts when most
# of its welded rim is top, it is small, and it sits near the torso axis (arms, neck and face are off-axis or big)
ax = np.median(C3[cls == 3][:, :2], 0); seen = np.zeros(nt, bool); nfix = 0
for f0 in np.nonzero((cls != 3) & (cls != 4) & (cls != 5))[0]:
  if seen[f0]: continue
  comp = [f0]; seen[f0] = True; i = 0; c0 = cls[f0]
  while i < len(comp):
    for g in nb[comp[i]]:
      if not seen[g] and cls[g] not in (3, 4, 5): seen[g] = True; comp.append(g)
    i += 1
  if len(comp) > int(E('RC_PRINT_FACES', '8000')): continue
  rim = [cls[g] for f in comp for g in nb[f] if cls[g] in (3, 4, 5)]
  d = np.linalg.norm(C3[comp][:, :2].mean(0) - ax)
  if len(comp) > 30 and d < 0.3: print('island', len(comp), 'rim top', round(rim.count(3) / max(len(rim), 1), 2), 'd', round(float(d), 3), 'z', round(float(C3[comp][:, 2].mean()), 2))
  if rim and rim.count(3) / len(rim) >= 0.8 and d < float(E('RC_PRINT_AXIS_M', '0.2')): cls[comp] = 3; nfix += len(comp)
# denim-hued print bits on the chest: small bottom-class islands ringed by shirt -> top
seen = np.zeros(nt, bool)
for f0 in np.nonzero(cls == 4)[0]:
  if seen[f0]: continue
  comp = [f0]; seen[f0] = True; i = 0
  while i < len(comp):
    for g in nb[comp[i]]:
      if not seen[g] and cls[g] == 4: seen[g] = True; comp.append(g)
    i += 1
  if len(comp) > 3000: continue
  rim = [cls[g] for f in comp for g in nb[f] if cls[g] != 4]
  if rim and rim.count(3) / len(rim) >= 0.8: cls[comp] = 3; nfix += len(comp)
print('print faces -> top', nfix)
# head faces (Head-weighted) are never clothes: eye whites, teeth and scarf print pass the tee/denim colour tests
hg = so.vertex_groups.get('Head')
if hg is not None:
  hw = np.zeros(len(me.vertices))
  for vv in me.vertices:
    for g in vv.groups:
      if g.group == hg.index: hw[vv.index] = g.weight
  headf = hw[TV].mean(1) > 0.5; bad = headf & np.isin(cls, (3, 4, 5))
  cls[bad] = np.where(vote(v < 0.22)[bad], 2, 1); print('head faces out of clothes', int(bad.sum()))
# tee collar band (navy/lavender rib at the neckline, dark enough to pass as hair, blue enough to pass as denim):
# neck/upper-chest faces with a blue-violet hue -> top
def wgt(name):
  g_ = so.vertex_groups.get(name); w_ = np.zeros(len(me.vertices))
  if g_ is None: return w_
  for vv in me.vertices:
    for g in vv.groups:
      if g.group == g_.index: w_[vv.index] = g.weight
  return w_
nw = (wgt('neck_01') + wgt('spine_03') + wgt('clavicle_l') + wgt('clavicle_r'))[TV].mean(1)
col = (nw > 0.5) & ~headf & vote((h >= 95) & (h <= 165) & (s > 0.15)) & (cls != 3)
col &= E('RC_COLLAR', '1') == '1'; cls[col] = 3; print('collar faces -> top', int(col.sum()), 'z', np.round(np.percentile(C3[col][:, 2], [5, 50, 95]), 2) if col.any() else '', 'neck z', round(float(V[:, 2].max()), 2))
# forearms that touched the tee in the scan carry its colour: lower-arm/hand faces are skin, re-coloured as skin later
aw = sum(wgt(n) for n in ('lowerarm_l', 'lowerarm_r', 'hand_l', 'hand_r'))[TV].mean(1)
uw = sum(wgt(n) for n in ('upperarm_l', 'upperarm_r'))[TV].mean(1)
arm = (aw > 0.5) & np.isin(cls, (3, 4))   # upper arm = sleeve, left alone
cls[arm] = 7; print('arm faces with cloth colour -> armskin', int(arm.sum()))
# headband (class 6, for era swaps): bright faces (any hue; dark hair and her darker skin fail) in the top RC_BAND_CM of
# the figure, grown over welded neighbours that stay bright, largest components only
zt = C3[:, 2].max(); vb = v.mean(1); sb = s.mean(1)
cand = (C3[:, 2] > zt - float(E('RC_BAND_CM', '14')) / 100) & ((vb > float(E('RC_BAND_V', '0.52'))) | ((sb < 0.12) & (vb > 0.42)) | (bad if hg is not None else False))   # scarf print has tee/denim hues too
seen = np.zeros(nt, bool); comps = []
for f0 in np.nonzero(cand)[0]:
  if seen[f0]: continue
  comp = [f0]; seen[f0] = True; i = 0
  while i < len(comp):
    for g in nb[comp[i]]:
      if not seen[g] and cand[g]: seen[g] = True; comp.append(g)
    i += 1
  comps.append(comp)
comps.sort(key=len, reverse=True); nb_ = 0
for comp in comps:
  if len(comp) < int(E('RC_BAND_MIN', '150')): break
  cls[comp] = 6; nb_ += len(comp)
print('band faces', nb_, 'components', [len(c) for c in comps[:6]])
rep = {n: int((cls == k).sum()) for k, n in enumerate(NAMES)}
np.savez_compressed(OUT, uv=UV.astype(np.float32), cls=cls.astype(np.int8), z=C3[:, 2].astype(np.float32), names=np.array(NAMES))
print('RECLOTHE_CLS', OUT, json.dumps(rep))

# Game hair for Ama's coils (20 Dec), BAKED FROM THE STRANDS (hair_fur_research: never hand-drawn atlases):
#  1. atlas: real ringlets grown with fibres/core.ringlets (same settings as coil_fibres.py), hung straight, rendered
#     side-on in Cycles (Principled Hair, soft light, transparent film) -> 8 columns RGBA, 1024x1024.
#  2. cards: one ribbon per ringlet centreline (coil_fibres.py OUT_rings.npy, helix smoothed out = spine), facing
#     out of the head, 8 segments, random atlas column, per-ringlet tone; uv.y = 0 root -> 1 tip drives the wind sway.
#  3. glb: one mesh 'ama_coils' (+ COLOR_0 tone), material alpha-tested, unlit-safe (albedo carries the baked light).
#   blender -b -P coil_cards.py -- RINGS.npy OUT_DIR [--cols 8] [--seg 8] [--width 0.016] [--head x,y,z]
import bpy, sys, os, json
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; RINGS, OUTD = A[:2]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..', 'fibres'))
from core import ringlets, to_curves, hair_material
os.makedirs(OUTD, exist_ok=True); rep = {}
COLS = int(opt('--cols', '8')); AT = int(opt('--atlas', '1024')); Lc = 0.11; Wc = Lc / 8   # one column: 13.75 mm wide x 110 mm
# --style NAME --colour C (hair_styles.json, tribe 20 Dec): atlas ringlets, colour and card width follow the preset
# 20 Dec phone check: clean zigzag coils = saw-tooth outline -> fuzzier ringlet tubes + halo strays in the atlas
SP = {'per': 150, 'coil_r': 0.0034, 'period': 0.012, 'spread': 0.0036, 'stray': 0.16, 'braid': 0}; CC = {'mel': 0.96, 'red': 0.15, 'rand': 0.08}; CW = 0.0165
if '--style' in A:
  _J = json.load(open(os.path.join(HERE, 'hair_styles.json'))); _p = _J[opt('--style', '')]; CC = _J['colours'][opt('--colour', 'black')]
  SP = {'per': int(_p['per'] * 2.5), 'coil_r': _p['coil_r'], 'period': _p['period'], 'spread': _p['spread'] * 1.3, 'stray': _p['stray'], 'braid': _p.get('braid', 0)}
  CW = max(0.008, 2.4 * (_p['coil_r'] + 2.2 * _p['spread'])); Lc = min(max(_p['len'] * 1.2, 0.04), 0.32)
  COLS = int(np.clip(round(Lc / CW), 2, 16)); Wc = Lc / COLS
# ---- 1. atlas from strands
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
# 20 Dec close-up fail (launch lead): ONE clean ringlet per column overran the column (coil dia > Wc) -> arms clipped at the
# column edge = saw-tooth outline. Now each column holds SUB ringlets (own phase, small root offsets) sized to fit inside
# 0.4 Wc, and alpha fades to 0 over the column's outer edge, so no card ever shows a cut edge.
SUB = int(opt('--sub', '3')); M = COLS * SUB; xo = np.random.default_rng(8).normal(0, 0.07 * Wc, M)
R = np.c_[np.repeat((np.arange(COLS) - (COLS - 1) / 2) * Wc, SUB) + xo, np.random.default_rng(9).normal(0, 0.05 * Wc, M), np.full(M, Lc * 0.995)]
rng = np.random.default_rng(7); col = np.full((M, 3), 0.012)
_cr = min(SP['coil_r'], float(opt('--coil-frac', '0.2')) * Wc); _sp = min(SP['spread'], float(opt('--spread-frac', '0.09')) * Wc)
VARY = float(opt('--vary', '0'))   # per-column coil radius/period/looseness jitter: identical columns read as a regular zigzag up close
def _col_ringlets(R, Ln, col, cr_, per_, sp_, seed):
  return ringlets(R, np.tile([0, 0, -1.0], (len(R), 1)), np.tile([0, -1.0, 0], (len(R), 1)), Ln, col,
                 {'seed': seed, 'K': 96, 'per': max(12, int(int(opt('--per', str(SP['per']))) / SUB * 1.2)), 'stiff': 0.9, 'gravity': 0.0, 'coil_r': cr_, 'coil_period': per_,
                  'spread': sp_, 'spread_tip': 0.5, 'stray': SP['stray'] * 0.5, 'stray_frizz': 0.0025, 'coil_ramp': 0.01 if SP['braid'] else 0.03, 'root_r': 7e-5, 'braid': SP['braid']})[0]
_Ln = np.full(M, Lc * 0.97) * np.random.default_rng(10).uniform(0.9, 1.0, M)
if VARY > 0:
  from core import Strands
  _rv = np.random.default_rng(12); parts = []
  for c_ in range(COLS):
    sl = slice(c_ * SUB, (c_ + 1) * SUB); u = _rv.uniform(1 - VARY, 1 + VARY, 3)
    parts.append(_col_ringlets(R[sl], _Ln[sl], col[sl], _cr * min(u[0], 1.0), SP['period'] * u[1], _sp * min(u[2], 1.0), 11 + c_))
  st = Strands(np.concatenate([q.P for q in parts]), np.concatenate([q.colour for q in parts]), np.concatenate([q.tip for q in parts]), np.concatenate([q.radius for q in parts]))
else:
  st = _col_ringlets(R, _Ln, col, _cr, SP['period'], _sp, 11)
ob = to_curves(st, 'atlas', hair_material('atlas_mat', melanin=CC['mel'], redness=CC['red'], rough=0.28, grey=CC.get('grey', 0)))
ob.data.materials[0].node_tree.nodes['Principled Hair BSDF'].inputs['Random Color'].default_value = CC['rand']
cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = COLS * Wc; cam.location = (0, -0.5, Lc / 2); cam.rotation_euler = (np.pi / 2, 0, 0)
sc.render.resolution_x = AT; sc.render.resolution_y = AT; cam.data.sensor_fit = 'HORIZONTAL'
# columns are COLS*Wc wide and Lc tall: the square frame covers COLS*Wc = Lc exactly
sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--spp', '96')); sc.cycles.use_denoising = False; sc.render.film_transparent = True
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.3
RIM = float(opt('--rim', '0'))   # back light: bright coil edges so each coil separates up close (launch lead 20 Dec)
for loc, e in (((0.3, -1.0, 0.6), 22), ((-0.5, -0.6, 0.3), 8)) + ((((0.0, 0.8, 0.5), RIM), ((0.6, 0.5, 0.2), RIM * 0.5)) if RIM > 0 else ()):
  l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e; l.data.size = 1.0; l.location = loc; sc.collection.objects.link(l)
  if loc[1] > 0: l.data.color = (1.0, 0.72, 0.5)   # rim warm: a cool/white rim read as silver springs up close (launch lead 20 Dec)
  from mathutils import Vector; l.rotation_euler = (Vector((0, 0, Lc / 2)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
sc.view_settings.view_transform = 'Standard'; sc.render.image_settings.color_mode = 'RGBA'
ATL = os.path.join(OUTD, 'ama_coils_atlas.png'); sc.render.filepath = ATL
if opt('--atlas-from', ''): import shutil; shutil.copy(opt('--atlas-from', ''), ATL)   # reuse a baked atlas (same style/colour/recipe): skips the Cycles bake
else: bpy.ops.render.render(write_still=True)
# bleed colour into the transparent texels (mip levels averaged hair with black/white there = pale card fringes on the phone)
from scipy import ndimage
ai = bpy.data.images.load(ATL); px = np.array(ai.pixels[:], np.float32).reshape(AT, AT, 4); op = px[..., 3] > 0.05
_, (iy, ix) = ndimage.distance_transform_edt(~op, return_indices=True); px[..., :3] = px[iy, ix, :3]
px[..., 3] = np.clip(ndimage.gaussian_filter(px[..., 3], float(opt('--alpha-blur', '1.0'))) * 1.25, 0, 1)
fx = (np.arange(AT) + 0.5) / AT * COLS % 1.0; win = np.clip((0.5 - np.abs(fx - 0.5)) / 0.14, 0, 1); win = win * win * (3 - 2 * win)
px[..., 3] *= win[None, :]   # soft column edge: never a clipped coil arm   # soft edges (alpha-to-coverage / hashed in game)
ai.pixels.foreach_set(px.ravel()); ai.filepath_raw = ATL; ai.file_format = 'PNG'; ai.save(); bpy.data.images.remove(ai)
# ---- 2. cards from ringlet centrelines
H = np.load(RINGS).astype(float)
KEEP = int(opt('--keep', '0'))   # phone LODs (launch budget 20 Dec: hair ~19k tris LOD0, ~3k LOD1): farthest-point subset of ringlets by root, cards widened
if 0 < KEEP < len(H):
  r0 = H[:, 0]; sel = [int(np.argmax(r0[:, 2]))]; dmin = np.linalg.norm(r0 - r0[sel[0]], axis=1)
  for _ in range(KEEP - 1): j = int(np.argmax(dmin)); sel.append(j); dmin = np.minimum(dmin, np.linalg.norm(r0 - r0[j], axis=1))
  H = H[np.array(sel)]
Mr, K = H.shape[:2]
k = np.ones(9) / 9; S = np.stack([np.stack([np.convolve(np.pad(H[:, :, j], ((0, 0), (4, 4)), mode='edge')[i], k, 'valid') for i in range(Mr)]) for j in range(3)], -1)   # spine = helix smoothed
SEG = int(opt('--seg', '6')); idx = np.linspace(0, K - 1, SEG + 1).round().astype(int); S = S[:, idx]
hc = np.array([float(x) for x in opt('--head', ','.join(map(str, np.r_[H[:, 0, :2].mean(0), H[:, 0, 2].max() - 0.12])) ).split(',')])
tg = np.gradient(S, axis=1); tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-9)
out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
HUG = float(opt('--hug', '0'))   # pull card spines toward the scalp (tribe sheet A 20 Dec: short/tied cards stood off the head like paper flakes)
if HUG > 0:
  _d = ((S - S[:, :1]) * out).sum(2, keepdims=True); S = S - HUG * np.maximum(_d, 0) * out
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
UP = float(opt('--no-up', '0'))   # drop ringlets whose tip rises above their root (Ama crown spike, reviewer 18:45)
if UP > 0:
  _ok = S[:, -1, 2] < S[:, 0, 2] + UP; S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['up_dropped'] = int((~_ok).sum())
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
FWD = float(opt('--no-forward', '0'))   # rest figures face -y: drop top-front ringlets whose tip falls forward over the band/forehead (Ama crown spike from below)
if FWD > 0:
  _top = S[:, 0, 2] > S[:, 0, 2].max() - 0.03; _ok = ~(_top & (S[:, -1, 1] < S[:, 0, 1] - FWD) & (S[:, 0, 1] < hc[1]))
  S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['fwd_dropped'] = int((~_ok).sum())
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
STAND = float(opt('--stand-max', '0'))   # drop ringlets that still stand off the head (flyaway sticks on tribe sheet B)
if STAND > 0:
  _r0 = np.linalg.norm(S[:, :1] - hc, axis=2); _ok = (np.linalg.norm(S - hc, axis=2) - _r0).max(1) < STAND
  S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['stand_dropped'] = int((~_ok).sum())
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
COL = opt('--collide', '')   # posecoat.py npz (dressed rig, rest + arms-down coat): face thread round 5, curls under the bulged shoulder cloth = dashes on the back
if COL:
  from scipy.spatial import cKDTree
  _z = np.load(COL); CP = np.r_[_z['P0'], _z['P1']]; CN = np.r_[_z['N0'], _z['N1']]; _kt = cKDTree(CP); GAP = float(opt('--collide-gap', '0.012'))
  _n0 = 0; _S0 = S.copy()
  for _it in range(4):
    _d, _ix = _kt.query(S.reshape(-1, 3), k=6); _q = CP[_ix].mean(1); _nn = CN[_ix].mean(1); _nn /= np.maximum(np.linalg.norm(_nn, axis=1, keepdims=True), 1e-9)
    _sd = ((S.reshape(-1, 3) - _q) * _nn).sum(1); _near = _d[:, 0] < 0.04
    _push = np.where(_near, np.maximum(GAP - _sd, 0), 0).reshape(S.shape[:2]); _push[:, 0] = 0
    _push = np.maximum.accumulate(_push, axis=1)   # once pushed, the tail keeps clear
    if _it == 0: _n0 = int((_push.max(1) > 1e-4).sum()); rep['collide_mm_max'] = round(float(_push.max()) * 1000, 1)
    S = S + _push[..., None] * _nn.reshape(S.shape)
  rep['collide_rings'] = _n0
  _d, _ix = _kt.query(S[:, 0], k=6); _rs = ((S[:, 0] - CP[_ix].mean(1)) * CN[_ix].mean(1)).sum(1)   # root itself under/at the cloth: can't be pushed
  _ok = (np.linalg.norm(S - _S0, axis=2).max(1) < float(opt('--collide-max', '0.018'))) & ~((_d[:, 0] < 0.04) & (_rs < GAP))   # pushed further = trapped under the cloth (flew off as spikes): drop
  S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['collide_dropped'] = int((~_ok).sum())
  _ISO = float(opt('--isolated', '0.02'))   # a lone curl left on the back after its neighbours went = black blob on the cloth
  if _ISO > 0:
    _pts = S[:, 1:].reshape(-1, 3); _own = np.repeat(np.arange(Mr), S.shape[1] - 1); _kd = cKDTree(_pts); _dd, _ii = _kd.query(_pts, k=24)
    _dd = np.where(_own[_ii] == _own[:, None], np.inf, _dd).min(1).reshape(Mr, -1); _ok = np.median(_dd, 1) < _ISO
    S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['isolated_dropped'] = int((~_ok).sum())
  tg = np.gradient(S, axis=1); tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-9)
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
SQZ = opt('--side-squeeze', '')   # r30 (6 m review): curls flared sideways like wings at ear level -> lateral offset past W (m from head centre x) scaled by k, faded in over the first 3 points
if SQZ:
  _w, _k = [float(x) for x in SQZ.split(',')]; _dx = S[:, :, 0] - hc[0]; _ex = np.abs(_dx) - _w
  _fade = np.clip(np.arange(S.shape[1]) / 3.0, 0, 1)[None, :]; _m = _ex > 0
  S[:, :, 0] = np.where(_m, hc[0] + np.sign(_dx) * (_w + _ex * (1 - (1 - _k) * _fade)), S[:, :, 0]); rep['side_squeezed'] = int(_m.any(1).sum())
TJ = float(opt('--tail-jitter', '0'))   # r30: ends cut in a straight line across the shoulders -> each ring keeps a random 1-U(0,TJ) of its points (ragged natural ends)
if TJ > 0:
  _keep = np.maximum(3, np.round(S.shape[1] * (1 - np.random.default_rng(11).uniform(0, TJ, Mr))).astype(int))
  for i_ in range(Mr):
    if _keep[i_] < S.shape[1]: S[i_, _keep[i_]:] = S[i_, _keep[i_] - 1] + (S[i_, _keep[i_]:] - S[i_, _keep[i_] - 1]) * 1e-3
  rep['tail_jittered'] = int((_keep < S.shape[1]).sum())
if SQZ or TJ > 0:
  tg = np.gradient(S, axis=1); tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-9)
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
SFL = opt('--side-floor', '')   # z,xw (round 9): card tails on the shoulders (|x|>xw, below z) went black sheets against the arms-down tunic: end the card there
if SFL:
  _zf, _xw = [float(x) for x in SFL.split(',')]; _bad = (S[:, :, 2] < _zf) & (np.abs(S[:, :, 0] - hc[0]) > _xw); _bad[:, 0] = False
  _first = np.where(_bad.any(1), _bad.argmax(1), S.shape[1]); _ok = _first >= 2
  for i_ in np.nonzero(_ok & (_first < S.shape[1]))[0]: S[i_, _first[i_]:] = S[i_, _first[i_] - 1] + (S[i_, _first[i_]:] - S[i_, _first[i_] - 1]) * 1e-3
  S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['side_floor_cut'] = int((_first < S.shape[1]).sum()); rep['side_floor_dropped'] = int((~_ok).sum())
  tg = np.gradient(S, axis=1); tg /= np.maximum(np.linalg.norm(tg, axis=2, keepdims=True), 1e-9)
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
RFL = opt('--root-floor', '')   # elder 21 Dec: no cards rooted below this z (clean short-back edge; the shell carries the nape)
if RFL:
  _ok = S[:, 0, 2] > float(RFL); S, H, tg = S[_ok], H[_ok], tg[_ok]; Mr = len(S); rep['root_floor_dropped'] = int((~_ok).sum())
  out = S - hc; out /= np.maximum(np.linalg.norm(out, axis=2, keepdims=True), 1e-9)
side = np.cross(tg, out); side /= np.maximum(np.linalg.norm(side, axis=2, keepdims=True), 1e-9); nrm = np.cross(side, tg)
WID = float(opt('--width', str(CW if '--style' in A else 0.0165))) * float(opt('--wmul', '1')) * np.random.default_rng(3).uniform(0.85, 1.2, (Mr, 1, 1))
L = np.linalg.norm(np.diff(S, axis=1), axis=2).sum(1); rep['rings'] = Mr; rep['len_mm_p50'] = round(float(np.median(L)) * 1000, 1)
cr = np.random.default_rng(5).integers(0, COLS, Mr); tone = np.random.default_rng(6).uniform(0.8, 1.15, Mr)
# crossed pair per ringlet (+-CROSS about the spine): a single flat ribbon read as a drawn zigzag side-on (r1 phone check)
CROSS = np.radians(float(opt('--cross', '50'))); NC = 2 if CROSS > 0 else 1
sides = [np.cos(CROSS) * side + np.sin(CROSS) * nrm, np.cos(CROSS) * side - np.sin(CROSS) * nrm] if NC == 2 else [side]
verts, uvs, faces, cols, nrms = [], [], [], [], []
FACE_OUT = opt('--face-out', '1') == '1'; UNDER_LIFT = float(opt('--under-lift', '0'))   # under-lift: tilt normals of low curls up (lit like the hair mass above)
hc_z = float(np.asarray(hc).reshape(-1, 3)[0][2]) if np.ndim(hc) else 0.0
for i in range(Mr):
 for ci in range(NC):
  sd = sides[ci]; cc = (cr[i] + 3 * ci) % COLS
  b = len(verts); vfrac = min(1.0, L[i] / Lc)   # a short ringlet uses the top part of its column (root..its length)
  for j in range(SEG + 1):
    t = j / SEG; wj = WID[i, 0, 0] * (0.8 + 0.2 * t)
    for sgn in (-1, 1):
      verts.append(S[i, j] + sd[i, j] * sgn * wj / 2); _n = 0.2 * nrm[i, j] + 0.8 * out[i, j] + UNDER_LIFT * max(0.0, min(1.0, (hc_z - S[i, j][2]) / 0.08)) * np.array([0, 0, 1.0]); nrms.append(_n / np.linalg.norm(_n))
      uvs.append(((cc + (sgn + 1) / 2) / COLS, 1 - t * vfrac)); cols.append((tone[i], tone[i], tone[i], t))   # alpha channel of COLOR_0 = sway weight
  for j in range(SEG):
    a = b + 2 * j; q = (a, a + 1, a + 3, a + 2)
    if FACE_OUT:   # wind each quad so its FRONT faces away from the head: double-sided shading flips normals on back faces (three + Cycles) -> underside read dark
      gn = np.cross(np.subtract(verts[a + 1], verts[a]), np.subtract(verts[a + 2], verts[a]))
      if np.dot(gn, out[i, j]) < 0: q = (a, a + 2, a + 3, a + 1)
    faces.append(q)
me = bpy.data.meshes.new('ama_coils'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.array([uvs[li] for p in me.polygons for li in p.vertices]).ravel())
ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.array(cols).ravel())
FIGB = opt('--fig-blend', '')   # coil_fibres.py OUT.blend of the rigged figure: its scan shell is already pulled in + darkened
if FIGB:
  bpy.ops.wm.open_mainfile(filepath=FIGB); me = bpy.data.meshes.new('ama_coils'); me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
  ul = me.uv_layers.new(name='UVMap'); ul.data.foreach_set('uv', np.array([uvs[li] for p in me.polygons for li in p.vertices]).ravel())
  ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.array(cols).ravel())
  for o in [o for o in bpy.data.objects if o.type in ('CURVES', 'CAMERA', 'LIGHT')]: bpy.data.objects.remove(o, do_unlink=True)
  RIG_ARM = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
else:
  for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
me.normals_split_custom_set_from_vertices([tuple(n_) for n_ in nrms]); me.update()
ob = bpy.data.objects.new(opt('--name', 'ama_coils'), me); bpy.context.scene.collection.objects.link(ob)
m = bpy.data.materials.new(opt('--name', 'ama_coils') + '_mat'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(ATL); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color']); gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = float(opt('--cutoff', '0.35'))
nt.links.new(tx.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], bs.inputs['Alpha'])   # glTF exporter -> alphaMode MASK, alphaCutoff
mt = nt.nodes.new('ShaderNodeMix'); mt.data_type = 'RGBA'; mt.blend_type = 'MULTIPLY'; mt.inputs[0].default_value = 1.0; mt.inputs[7].default_value = (*(float(opt('--tone', '0.8' if CC['mel'] > 0.8 else ('0.72' if CC.get('grey', 0) > 0.3 else '0.9'))),) * 3, 1)
nt.links.new(tx.outputs['Color'], mt.inputs[6]); nt.links.new(mt.outputs[2], bs.inputs['Base Color'])   # -> glTF baseColorFactor: baked atlas light is too grey on a lit head
bs.inputs['Roughness'].default_value = 0.85; bs.inputs['Specular IOR Level'].default_value = 0.0
m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None; m.use_backface_culling = False
try: m.surface_render_method = 'DITHERED'
except Exception: pass
me.materials.append(m); rep['tris'] = len(faces) * 2
RIG = opt('--rig', '')   # bind to the figure's own skeleton (same bone names): Head for the hair, fading to spine_03 below the jaw
if FIGB: arm = RIG_ARM
elif RIG:
  keep = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=RIG)
  arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE' and o not in keep)
  for o in [o for o in bpy.data.objects if o not in keep and o.type != 'ARMATURE']: bpy.data.objects.remove(o, do_unlink=True)
if FIGB or RIG:
  hz = (arm.matrix_world @ arm.data.bones['Head'].head_local).z; V_ = np.array(verts)
  wh = np.clip((V_[:, 2] - (hz - float(opt('--fade', '0.11')))) / 0.09, float(opt('--minhead', '0.45')), 1.0)
  gH = ob.vertex_groups.new(name='Head'); gS = ob.vertex_groups.new(name='spine_03')
  for i, w_ in enumerate(wh):
    gH.add([i], float(w_), 'REPLACE')
    if w_ < 1: gS.add([i], float(1 - w_), 'REPLACE')
  ob.parent = arm; mo = ob.modifiers.new('arm', 'ARMATURE'); mo.object = arm; rep['rig'] = os.path.basename(RIG)
if opt('--no-cards', '0') == '1': bpy.data.objects.remove(ob, do_unlink=True); rep['tris'] = 0
GLB = os.path.join(OUTD, opt('--glb', 'ama_with_coils.glb' if FIGB else 'ama_coils.glb'))
bpy.ops.export_scene.gltf(filepath=GLB, export_format='GLB', use_selection=False, export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
rep['glb_kb'] = os.path.getsize(GLB) >> 10; json.dump(rep, open(os.path.join(OUTD, 'cards.json'), 'w'))
print('COIL_CARDS', json.dumps(rep))

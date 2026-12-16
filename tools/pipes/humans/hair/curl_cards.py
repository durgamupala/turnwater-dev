# Game-ready natural curls: curl_fibers.py's look baked onto alpha cards, skinned to spring chains (people thread 16 Dec:
# round 2 fibres read natural; game needs ~25-35k tris, hair_cK_J chains + tw_springs as scan_hair.py so springs.py and
# gnm_attach keep working, woven band kept).
#   python(bpy) curl_cards.py -- FIG_bl.glb OUT_DIR ID [--cards 1300] [--scalp 380] [--seed 5] [--chains 10]
# FIG: rigged rest figure (armature + body + the scan hair shell, a mesh named *hair* that is not *strands*).
# 1. atlas    our own fibre clumps (helix coils of 30-40 Principled Hair fibres, same generator settings as curl_fibers)
#             rendered flat on a transparent film, 8 long (30 cm) + 8 short (12 cm) variants -> OUT/ID_curls_atlas.png
#             (RGBA; ambient light so the bake holds colour + fibre self-shadow, not a sun direction). Vertical
#             squash in the render is undone by the card UVs, so curls keep their real pitch on the card.
# 2. guides   as curl_fibers: clump guides walk down the scan shell outline in layers (-20..+4 mm), extra guides grow on
#             the scalp from under the band and lie back over the crown; front-half guides stop at the band.
# 3. cards    one ribbon per guide (2.4-3.4 cm wide, 2 cm segments, facing out of the shell, a small twist along the
#             length), outer-layer guides get a crossed second ribbon (volume from the side). Soft alpha (BLEND; CURL_ALPHA=mask for a 0.5 test), atlas faded at card sides.
# 4. under    the shell smoothed, pulled in 14 mm, decimated, near-black matte (no scalp through card gaps).
# 5. band     woven cotton strip + knot (original ochre/indigo print, procedural texture baked to OUT/ID_band.png).
# 6. springs  existing hair_c* bones dropped; K azimuth chains of 4 bones from the hanging hair, weights, colliders and
#             tw_springs extras exactly as scan_hair.py.
# Out: OUT/ID_hair_bl.glb (armature + one mesh ID_hair, materials curls/under/band), OUT/hair.json
# Gates: tris <= 35k, verts < 0.85 x body verts (gnm_attach/with_hair decimate bigger hair), clear (no vertex > 2 mm
# inside the body at rest), cover (scalp rays hit hair >= 0.9), hang (chains > 0). Original design.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
NC = int(opt('--cards', '950')); NS = int(opt('--scalp', '180')); SEED = int(opt('--seed', '5')); K = int(opt('--chains', '10')); NJ = 4
FIG, OUT, ID = A[:3]; os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(SEED); rep = {'id': ID, 'source': 'curl_cards', 'credit': 'outline: HSRD-100, Digital Reality Lab, CC-BY 4.0'}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=FIG)
arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
ms = [o for o in bpy.data.objects if o.type == 'MESH']
shell = max((o for o in ms if 'hair' in o.name.lower() and 'strand' not in o.name.lower()), key=lambda o: len(o.data.vertices))
body = max((o for o in ms if o.name.lower().startswith('body')), key=lambda o: len(o.data.vertices), default=None) or max((o for o in ms if o is not shell), key=lambda o: len(o.data.vertices))
for o in ms:
  if o not in (shell, body): bpy.data.objects.remove(o, do_unlink=True)
NBODY = len(body.data.vertices)
# ---------------- 1. atlas (own fibre renders)
ATL = 2048; COLS = 8; CW = 0.032                       # card width in metres = one column
LONG, SHORT = 0.30, 0.12; HL, HS = 1536, 512             # pixel rows
pxm = ATL / COLS / CW                                    # px per metre across
sqL, sqS = HL / (LONG * pxm), HS / (SHORT * pxm)         # vertical squash in the render
def clump_fibres(L, seed):
  r = np.random.default_rng(seed); out = []
  for sub in range(int(r.integers(4, 7))):            # 4-6 coils across the card: a mass of curls, not one zigzag (one coil
    out += one_clump(L * r.uniform(0.75, 1.0), r, r.uniform(-0.010, 0.010))   # per card read as leaf-shaped shingles, 16 Dec)
  return out
def one_clump(L, r, xo):
  s = np.arange(0, L, 0.0012); n = len(s)
  R = r.uniform(0.0035, 0.0065); pitch = r.uniform(0.016, 0.026); ph = r.uniform(0, 2 * np.pi)
  ramp = np.clip((s - 0.01) / 0.025, 0, 1); rad = R * ramp * (0.8 + 0.45 * s / L)
  ang = ph + 2 * np.pi * s / pitch * (1 + 0.08 * np.sin(s * 37 + ph))
  spine = np.stack([np.cos(ang) * rad + xo, np.sin(ang) * rad, -s], 1)   # root at z=0, hangs to -L
  out = []
  for j in range(int(r.uniform(36, 50))):
    o = r.normal(0, 0.0018, 2); fph = r.uniform(0, 2 * np.pi); jit = r.normal(0, 1, (n, 2)) * 0.0008
    for _ in range(4): jit[1:-1] = 0.25 * jit[:-2] + 0.5 * jit[1:-1] + 0.25 * jit[2:]
    fr = 0.0011 * np.sin(s * 2 * np.pi / r.uniform(0.004, 0.007) + fph); spread = 1 + 0.9 * (s / L) ** 2
    P = spine + np.stack([o[0] * spread + jit[:, 0] + fr, o[1] * spread + jit[:, 1] + fr * 0.6, np.zeros(n)], 1)
    cut = n - int(r.uniform(0, 0.2) * n); out.append(P[:max(cut, 4)][::3])
  return out
curves = []
for row, (L, sq, y0) in enumerate(((LONG, sqL, ATL), (SHORT, sqS, ATL - HL))):
  for c in range(COLS):
    cx = (c + 0.5) * CW
    for P in clump_fibres(L * 0.97, SEED * 100 + row * 10 + c):
      Q = P.copy(); Q[:, 0] = np.clip(Q[:, 0], -CW * 0.46, CW * 0.46) + cx   # stays inside its column
      Q[:, 2] = (y0 / pxm) + Q[:, 2] * sq - 0.004 * sq; Q[:, 1] = Q[:, 1] * 0.5
      curves.append(Q)
hc = bpy.data.hair_curves.new('atlas'); hc.add_curves([len(c) for c in curves])
hc.position_data.foreach_set('vector', np.concatenate(curves).astype(np.float32).ravel())
ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
ra.data.foreach_set('value', np.concatenate([np.linspace(0.00011, 0.00005, len(c)) for c in curves]).astype(np.float32))
ho = bpy.data.objects.new('atlas', hc); sc.collection.objects.link(ho)
mh = bpy.data.materials.new('fib'); mh.use_nodes = True; nt = mh.node_tree; nt.nodes.clear()
hb = nt.nodes.new('ShaderNodeBsdfHairPrincipled'); hb.parametrization = 'MELANIN'; hb.inputs['Melanin Redness'].default_value = 0.35
hb.inputs['Roughness'].default_value = 0.42; hb.inputs['Radial Roughness'].default_value = 0.55
hi = nt.nodes.new('ShaderNodeHairInfo'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs[3].default_value = 0.94; mr.inputs[4].default_value = 0.995
nt.links.new(hi.outputs['Random'], mr.inputs[0]); nt.links.new(mr.outputs[0], hb.inputs['Melanin'])
oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(hb.outputs[0], oo.inputs[0]); hc.materials.append(mh)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = ATL / pxm; cam.location = (ATL / pxm / 2, -1, ATL / pxm / 2); cam.rotation_euler = (math.pi / 2, 0, 0)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (1, 1, 1, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.6
sun = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); sc.collection.objects.link(sun); sun.data.energy = 2.0; sun.rotation_euler = (math.radians(55), 0, math.radians(10))   # self-shadow between coils (depth on a flat card)
for o in (shell, body): o.hide_render = True
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48; sc.cycles.use_denoising = False
sc.render.film_transparent = True; sc.render.resolution_x = sc.render.resolution_y = ATL; sc.view_settings.view_transform = 'Standard'
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'
atlas_path = os.path.join(OUT, ID + '_curls_atlas.png'); sc.render.filepath = atlas_path; bpy.ops.render.render(write_still=True)
for o in (shell, body): o.hide_render = False
ai = bpy.data.images.load(atlas_path); px = np.empty(ATL * ATL * 4, np.float32); ai.pixels.foreach_get(px); px = px.reshape(ATL, ATL, 4)
cu = (np.arange(ATL) % (ATL // COLS)) / (ATL // COLS); fu = np.clip(np.minimum(cu, 1 - cu) / 0.18, 0, 1) ** 0.8   # sides
px[..., 3] *= fu[None, :]
px[..., :3] *= 0.68   # albedo: the bake carries lit fibre highlights; in game they read silver on the crown
rows = np.arange(ATL)[:, None].astype(float)   # image rows run bottom-up: long row = top HL rows, short row = bottom HS rows
def vfade(lo, hi, fr):   # root at the top of each row: fade the root (no straight cut), last 12 % to the tips
  t = np.clip((hi - rows) / (hi - lo), 0, 1); return np.where((rows >= lo) & (rows < hi), np.clip(t / fr, 0, 1) * np.clip((1 - t) / 0.12, 0, 1), 1.0)
px[..., 3] *= vfade(ATL - HL, ATL, 0.07) * vfade(0, HS, 0.22)   # short (crown) cards: long root fade, their roots overlap the card before
ai.pixels.foreach_set(px.ravel()); ai.filepath_raw = atlas_path; ai.file_format = 'PNG'; ai.save(); bpy.data.images.remove(ai)
bpy.data.objects.remove(ho, do_unlink=True); bpy.data.objects.remove(cam, do_unlink=True); bpy.data.objects.remove(sun, do_unlink=True)
# ---------------- head frame, band plane (as curl_fibers)
bv = np.array([body.matrix_world @ v.co for v in body.data.vertices])
top = bv[:, 2].max(); hv = bv[bv[:, 2] > top - 0.24]; hv = hv[np.abs(hv[:, 0] - np.median(hv[:, 0])) < 0.15]
C = hv.mean(0); C[2] = top - 0.105
fwd = hv[np.argmin(hv[:, 1])] - C; fwd[2] = 0; fwd /= np.linalg.norm(fwd); side = np.cross(fwd, (0, 0, 1)); side /= np.linalg.norm(side)
dg = bpy.context.evaluated_depsgraph_get(); btree = BVHTree.FromObject(body, dg); Bi = body.matrix_world.inverted(); Bw = body.matrix_world
SV = np.array([shell.matrix_world @ v.co for v in shell.data.vertices]); rel = SV - C
fr = SV[(rel @ fwd > 0.05) & (np.abs(rel @ side) < 0.03)]
hl = fr[np.argmin(fr[:, 2])] if len(fr) else C + fwd * 0.09 + np.array((0, 0, 0.06))
p_front = hl + np.array((0, 0, 0.036)) - fwd * 0.006   # at the hairline, not over the forehead (12:09 review: read as a sweatband)
bk = SV[(rel @ fwd < -0.05) & (np.abs(rel @ side) < 0.03) & (np.abs(rel[:, 2]) < 0.02)]
p_back = bk.mean(0) if len(bk) else C - fwd * 0.1
bn = np.cross(p_front - p_back, side); bn /= np.linalg.norm(bn)
if bn[2] < 0: bn = -bn
bplane_d = float(bn @ ((p_front + p_back) / 2)); BAND_W = 0.030
def band_s(p): return p @ bn - bplane_d
bm = bmesh.new(); bm.from_mesh(shell.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.transform(shell.matrix_world); bm.normal_update()   # glTF splits verts at UV seams: weld
dead = []
for f in bm.faces:
  c = np.array(f.calc_center_median()); r = c - C
  if r @ fwd > 0.02 and band_s(c) < -BAND_W * 0.45 and c[2] > C[2] - 0.09: dead.append(f)
  elif r @ fwd > -0.01 and band_s(c) < BAND_W * 0.5 + 0.035 and c[2] > C[2] - 0.02: dead.append(f)
bmesh.ops.delete(bm, geom=dead, context='FACES'); bm.faces.ensure_lookup_table(); bm.normal_update(); stree = BVHTree.FromBMesh(bm)
def outward(p, n):
  ax = C.copy(); ax[2] = min(p[2], C[2]); return n if np.dot(n, p - ax) >= 0 else -n
def body_clear(p, clr=0.003):
  hit = btree.find_nearest(Bi @ Vector(p))
  if hit[0] is None: return p
  loc, nor = Bw @ hit[0], (Bw.to_3x3() @ hit[1]).normalized()
  return np.array(loc + nor * clr) if (Vector(p) - loc).dot(nor) < clr else p
STEP = 0.004; G = np.array((0, 0, -1.0))
def walk(p0, depth, maxlen):
  pts, nrm = [], []; p = p0.copy(); prev = None; down_seen = 0
  for _ in range(int(maxlen / STEP)):
    loc, n, fi, dist = stree.find_nearest(Vector(p))
    if loc is None or dist > 0.04: break
    loc = np.array(loc); n = outward(loc, np.array(n)); q = loc + n * depth
    if abs(band_s(q)) < BAND_W * 0.6 and (q - C) @ fwd > -0.14:   # under the band: pressed to 4 mm off the skin
      hb2 = btree.find_nearest(Bi @ Vector(q))
      if hb2[0] is not None: q = np.array(Bw @ hb2[0]) + np.array((Bw.to_3x3() @ hb2[1]).normalized()) * 0.004
    pts.append(body_clear(q, 0.004)); nrm.append(n)
    r = loc - C; r[2] = 0; rn = np.linalg.norm(r); r = r / rn if rn > 1e-6 else r
    front_top = (loc - C) @ fwd > -0.02 and band_s(loc) > 0
    g = G + 0.35 * r + (-0.9 * fwd if front_top else 0)
    if (loc - C) @ fwd > 0.0 and abs(band_s(loc)) < BAND_W * 0.7 and len(pts) > 3: break
    d = g - (g @ n) * n; dn = np.linalg.norm(d)
    if dn < 0.15:
      if len(pts) < 3: d = -fwd - (-fwd @ n) * n; dn = np.linalg.norm(d)
      if dn < 0.15: break
    d /= dn
    if prev is not None: d = 0.6 * d + 0.4 * prev; d /= np.linalg.norm(d)
    if d[2] < -0.3: down_seen += 1
    if down_seen > 4 and d[2] > -0.05: break
    prev = d; p = loc + d * STEP
  return np.array(pts), np.array(nrm)
def scalp_walk(p0, n0, lift, maxlen, gdir=None):
  pts, nrm = [], []; p = p0 + n0 * lift
  for _ in range(int(maxlen / STEP)):
    hit = btree.find_nearest(Bi @ Vector(p))
    if hit[0] is None: break
    loc = np.array(Bw @ hit[0]); n = np.array((Bw.to_3x3() @ hit[1]).normalized()); pts.append(loc + n * lift); nrm.append(n)
    g = (-fwd + 0.15 * bn) if gdir is None else gdir; d = g - (g @ n) * n; dn = np.linalg.norm(d)
    if dn < 0.1: break
    p = loc + d / dn * STEP
  return np.array(pts), np.array(nrm)
faces = [f for f in bm.faces if f.calc_area() > 0]
cen = np.array([f.calc_center_median() for f in faces]); nor = np.array([outward(np.array(f.calc_center_median()), np.array(f.normal)) for f in faces]); ar = np.array([f.calc_area() for f in faces])
ok = (nor[:, 2] > -0.35) & (cen[:, 2] > C[2] - 0.16)
ok &= ~(((cen - C) @ fwd > 0.03) & (np.array([band_s(c) for c in cen]) < -BAND_W * 0.4))
pr = ar * ok; pr /= pr.sum(); idx = rng.choice(len(faces), NC, p=pr)
BVv = np.array([Bw @ v.co for v in body.data.vertices]); BVn = np.array([(Bw.to_3x3() @ v.normal).normalized() for v in body.data.vertices])
bsv = BVv @ bn - bplane_d
SCALP = np.where((bsv > -BAND_W * 0.2) & (bsv < BAND_W * 0.5 + 0.05) & ((BVv - C) @ fwd > -0.03) & (BVn @ bn > -0.2) & (np.abs(BVv[:, 0] - C[0]) < 0.12))[0]
# ---------------- 3. cards
SEG = 0.025
def resample(P, N_, step):
  seg = np.linalg.norm(np.diff(P, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; t = np.r_[np.arange(0, s[-1], step), s[-1]] if s[-1] > 1e-4 else np.array([0.0])
  t = np.unique(t); return np.stack([np.interp(t, s, P[:, k]) for k in range(3)], 1), np.stack([np.interp(t, s, N_[:, k]) for k in range(3)], 1), t
cbm = bmesh.new(); cuv = cbm.loops.layers.uv.new(); ncard = 0; lens = []
def add_ribbon(S, N_, s, width, col, long_, rot, flat=False, coil=None):
  dz = 0.0 if flat else 0.6   # crown waves stay in the scalp's plane (depth waves lifted card edges: shingles)
  global ncard
  L = s[-1]; T = np.gradient(S, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
  Bn = np.cross(T, N_); Bn /= np.linalg.norm(Bn, axis=1, keepdims=True) + 1e-9
  if coil is not None:   # hanging curls: the card itself snakes (side + depth), a turn every 5-8 cm, straight at the root
    amp, wl, ph = coil; ramp = np.clip((s - min(0.01, 0.15 * L)) / min(0.03, 0.3 * L), 0, 1)
    S = S + (Bn * np.sin(2 * np.pi * s / wl + ph)[:, None] + N_ * dz * np.cos(2 * np.pi * s / wl + ph)[:, None]) * (amp * ramp)[:, None]
  tw = rot + (0.0 if flat else 0.35) * np.sin(s / max(L, 1e-3) * np.pi + col)   # crown cards lie flat on the head's curve (no edges up)
  X = Bn * np.cos(tw)[:, None] + N_ * np.sin(tw)[:, None]
  wv = width * (1 + 0.25 * s / max(L, 1e-3))                               # fans out toward the tips
  u0, u1 = col / COLS, (col + 1) / COLS
  if long_: v = 1 - (s / max(L, 1e-3)) * (HL / ATL)                         # root at the top of the long row
  else: v = (HS / ATL) * (1 - s / max(L, 1e-3))
  vl = [cbm.verts.new(S[i] - X[i] * wv[i] / 2) for i in range(len(S))]; vr = [cbm.verts.new(S[i] + X[i] * wv[i] / 2) for i in range(len(S))]
  for i in range(len(S) - 1):
    f = cbm.faces.new((vl[i], vr[i], vr[i + 1], vl[i + 1]))
    for l, uv in zip(f.loops, ((u0, v[i]), (u1, v[i]), (u1, v[i + 1]), (u0, v[i + 1]))): l[cuv].uv = uv
  ncard += 1
TEMPLE = np.where((bsv > -BAND_W * 0.5 - 0.02) & (bsv < -BAND_W * 0.5 + 0.002) & (np.abs((BVv - C) @ side) > 0.035) & ((BVv - C) @ fwd > 0.0) & (np.abs(BVv[:, 0] - C[0]) < 0.12))[0]
rep['temple_pool'] = int(len(TEMPLE))
jobs = [('f', int(i)) for i in idx] + ([('s', int(v)) for v in rng.choice(SCALP, NS)] if len(SCALP) else []) + ([('t', int(v)) for v in rng.choice(TEMPLE, 22)] if len(TEMPLE) else [])
for kind, fi in jobs:
  puff = False
  if kind == 's':   # crown: a curl clump arching off the scalp 1.5-2.5 cm (volume, gaps and highlights between clumps)
    S, N_ = scalp_walk(BVv[fi] + rng.normal(0, 0.002, 3), BVn[fi], 0.004, float(rng.uniform(0.06, 0.10))); depth = 0.0; scalp_card = True; puff = True
  elif kind == 't':   # temples: a few short curls in front of the band, running back under it
    sg = np.sign((BVv[fi] - C) @ side); S, N_ = scalp_walk(BVv[fi], BVn[fi], float(rng.uniform(0.002, 0.004)), float(rng.uniform(0.02, 0.035)), gdir=-fwd * 0.6 - bn * 0.5 + side * sg * 0.3)
    depth = 0.0; scalp_card = True
  else:
    f = faces[fi]; vs = [np.array(v.co) for v in f.verts]; wgt = rng.dirichlet(np.ones(len(vs))); p0 = sum(wi * v for wi, v in zip(wgt, vs))
    scalp_card = False; depth = float(rng.uniform(-0.020, 0.004)); S, N_ = walk(p0, depth, float(rng.uniform(0.10, 0.34)))
    if len(S) >= 6 and rng.random() < 0.7:
      d0 = S[-1] - S[-4]; d0 /= np.linalg.norm(d0) + 1e-9; q = S[-1].copy(); E = []
      for _ in range(int(rng.uniform(0.01, 0.07) / STEP)): d0 = d0 * 0.8 + G * 0.2; d0 /= np.linalg.norm(d0); q = body_clear(q + d0 * STEP, 0.004); E.append(q)
      if E: S = np.vstack([S, E]); N_ = np.vstack([N_, np.repeat(N_[-1:], len(E), 0)])
  if len(S) < 6: continue
  for _ in range(3): S[1:-1] = 0.25 * S[:-2] + 0.5 * S[1:-1] + 0.25 * S[2:]
  S, N_, s = resample(S, N_, 0.003 if kind == 't' else 0.015 if scalp_card else (SEG if float(np.mean(N_[:, 2])) >= 0.3 else 0.018))
  if len(S) < 3: continue
  N_ /= np.linalg.norm(N_, axis=1, keepdims=True) + 1e-9; L = s[-1]; lens.append(L)
  long_ = L > 0.15; col = int(rng.integers(COLS)); width = float(rng.uniform(0.005, 0.007) if kind == 't' else rng.uniform(0.017, 0.024) if scalp_card else rng.uniform(0.024, 0.034))
  top = float(np.mean(N_ @ bn)) > 0.35 or scalp_card
  hang_ = float(np.mean(N_[:, 2])) < 0.3 and not scalp_card
  if puff:
    rim = abs(float((S[len(S) // 2] - C) @ side)) > 0.045 or float(N_[len(N_) // 2] @ bn) < 0.55   # on the crown's outline (12:35 review: grey leaf shapes there)
    H = float(rng.uniform(0.009, 0.014) if rim else rng.uniform(0.013, 0.021)); S = S + N_ * (H * np.sin(np.pi * np.clip(s / max(L, 1e-3), 0, 1)) ** 0.7)[:, None]
    cl_ = (float(rng.uniform(0.005, 0.008)), float(rng.uniform(0.03, 0.05)), float(rng.uniform(0, 6.28))); w_ = float(rng.uniform(0.016, 0.022) if rim else rng.uniform(0.026, 0.034))
    for rr_ in (-0.25, 0.25):   # crossed pair: reads as a round clump from any side
      add_ribbon(S, N_, s, w_, int(rng.integers(COLS)), False, rr_ + float(rng.normal(0, 0.15)), coil=cl_)
    continue
  if top:   # crown: tips tucked toward the head (fade-out end lies on the hair, never lifts)
    S = S - N_ * (0.004 * np.clip((s - 0.6 * L) / (0.4 * L + 1e-6), 0, 1))[:, None]
  cl_ = (float(rng.uniform(0.004, 0.007)), float(rng.uniform(0.05, 0.08)), float(rng.uniform(0, 6.28))) if hang_ else \
        ((float(rng.uniform(0.002, 0.003)), float(rng.uniform(0.010, 0.014)), float(rng.uniform(0, 6.28))) if kind == 't' else   # temples: thin springy coils (were dark flakes)
         (float(rng.uniform(0.0025, 0.004)), float(rng.uniform(0.03, 0.045)), float(rng.uniform(0, 6.28))) if top else None)   # crown: small curl waves, not combed-flat strands
  add_ribbon(S, N_, s, width, col, long_, 0.0 if top else float(rng.normal(0, 0.15)), flat=top, coil=cl_)
  if depth > -0.006 and kind == 'f' and not top and rng.random() < 0.25:                # outer layer: crossed second ribbon
    add_ribbon(S, N_, s, width * 0.85, (col + 3) % COLS, long_, math.pi / 2 + float(rng.normal(0, 0.2)))
rep['cards'] = ncard; rep['card_len_p50_cm'] = round(float(np.median(lens)) * 100, 1)
# dark scalp cap under the crown clumps (2.5 mm off the skin)
capv = (bsv > -BAND_W * 0.25) & (np.linalg.norm(BVv - C, axis=1) < 0.17)
cbm2 = bmesh.new(); vmap = {}
for p_ in body.data.polygons:
  if all(capv[i] for i in p_.vertices):
    for i in p_.vertices:
      if i not in vmap: vmap[i] = cbm2.verts.new(BVv[i] + BVn[i] * 0.0025)
    try: cbm2.faces.new([vmap[i] for i in p_.vertices])
    except ValueError: pass
capme = bpy.data.meshes.new('cap'); cbm2.to_mesh(capme); cbm2.free(); rep['cap_verts'] = len(capme.vertices)
# ---------------- 4. under-layer
for _ in range(12): bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
bm.normal_update()
for v in bm.verts: v.co = Vector(body_clear(np.array(v.co) - outward(np.array(v.co), np.array(v.normal)) * 0.014, 0.002))
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')   # loose verts left by the face cuts
bm2_ = bm; bm2_.from_mesh(capme)   # cap joins the under-layer
um = bpy.data.meshes.new('under'); bm.to_mesh(um); bm.free(); uo = bpy.data.objects.new('under', um); sc.collection.objects.link(uo)
ntri = sum(len(p.vertices) - 2 for p in um.polygons); print('UNDER', len(um.vertices), ntri)
for o_ in bpy.data.objects: o_.select_set(o_ == uo)
bpy.context.view_layer.objects.active = uo; dm = uo.modifiers.new('d', 'DECIMATE'); dm.ratio = min(1.0, 2600 / max(ntri, 1)); bpy.ops.object.modifier_apply(modifier='d')
# ---------------- 5. band (as curl_fibers, lighter)
NA = 96; u_ax = fwd; v_ax = np.cross(bn, fwd); v_ax /= np.linalg.norm(v_ax); cpl = C + bn * (bplane_d - bn @ C); ring = []
for i in range(NA):
  th = 2 * np.pi * i / NA; d = np.cos(th) * u_ax + np.sin(th) * v_ax; row = []
  for h in np.linspace(-BAND_W / 2, BAND_W / 2, 5):
    o = cpl + bn * h; hit = stree.ray_cast(Vector(o + d * 0.3), Vector(-d)); hb_ = btree.ray_cast(Bi @ Vector(o + d * 0.3), Bi.to_3x3() @ Vector(-d))
    rs = (np.array(Bw @ hb_[0]) - o) @ d if hb_[0] is not None else 0.0
    r = rs + (0.0035 if d @ fwd > 0.55 else 0.0065 if d @ fwd > -0.3 else 0.010)   # forehead: cloth on the hairline   # pressed onto the head (16 Dec: band on the shell read as a crown sitting on a fur cap)
    row.append(o + d * r)
  ring.append(row)
ring = np.array(ring)
for _ in range(6): ring = 0.25 * np.roll(ring, 1, 0) + 0.5 * ring + 0.25 * np.roll(ring, -1, 0)
for i in range(NA):
  th = 2 * np.pi * i / NA; d = np.cos(th) * u_ax + np.sin(th) * v_ax
  for j in range(ring.shape[1]): ring[i, j] += d * (0.0016 * np.sin(th * 17 + j * 0.9 + 0.8 * np.sin(th * 5)) * (1 - abs(j - 2) / 3))
for j in (0, ring.shape[1] - 1):
  cv_ = ring[:, j] - cpl; cv_ -= np.outer(cv_ @ bn, bn); ring[:, j] -= cv_ / np.linalg.norm(cv_, axis=1, keepdims=True) * 0.0015
bb = bmesh.new(); buv = bb.loops.layers.uv.new(); nr = ring.shape[1]
V_ = [[bb.verts.new(ring[i, j]) for j in range(nr)] for i in range(NA)]
for i in range(NA):
  for j in range(nr - 1):
    f = bb.faces.new((V_[i][j], V_[(i + 1) % NA][j], V_[(i + 1) % NA][j + 1], V_[i][j + 1]))
    for l, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[buv].uv = (a / NA * 7, b / (nr - 1) * 0.5)
ki = int(np.argmax(ring[:, 2] @ (side * -1 + fwd * 0.2 + np.array((0, 0, 0.6))))); kp = ring[ki, 2]; kdir = (kp - C) / np.linalg.norm(kp - C)
kq = Vector(tuple(kdir)).to_track_quat('Z', 'Y').to_matrix().to_4x4()
kn = bmesh.ops.create_icosphere(bb, subdivisions=2, radius=1.0, matrix=Matrix.Translation(Vector(kp + kdir * 0.004)) @ kq @ Matrix.Diagonal((0.016, 0.012, 0.008, 1)))
for v in kn['verts']: v.co += Vector(tuple(rng.normal(0, 0.0012, 3)))
for f in {f for v in kn['verts'] for f in v.link_faces}:
  for l in f.loops: l[buv].uv = (0.3 + 5 * l.vert.co.x, 0.25 + 5 * l.vert.co.z)
for sgn in (-1, 1):
  t0 = kp + kdir * 0.01; td = kdir * 0.4 + np.array((0, 0, -1.0)) + sgn * fwd * 0.5; td /= np.linalg.norm(td); wv = np.cross(td, kdir); wv /= np.linalg.norm(wv); pv = None
  for k in range(8):
    c = t0 + td * 0.006 * k + kdir * 0.003 * math.sin(k * 1.3 + sgn); tw = 0.35 * k * sgn; wk = wv * math.cos(tw) + kdir * math.sin(tw) * 0.5; w_ = 0.009 * (1 + 0.25 * math.sin(k * 1.1)) * (1 - k / 12)
    a, b = bb.verts.new(c - wk * w_), bb.verts.new(c + wk * w_)
    if pv:
      f = bb.faces.new((pv[0], a, b, pv[1]))
      for l, uv in zip(f.loops, ((0.1 * (k - 1), 0.6), (0.1 * k, 0.6), (0.1 * k, 0.8), (0.1 * (k - 1), 0.8))): l[buv].uv = uv
    pv = (a, b)
bme = bpy.data.meshes.new('band'); bb.to_mesh(bme); bb.free(); bo = bpy.data.objects.new('band', bme); sc.collection.objects.link(bo)
sm = bo.modifiers.new('t', 'SOLIDIFY'); sm.thickness = 0.0016; sm.offset = 1; bpy.context.view_layer.objects.active = bo; bpy.ops.object.modifier_apply(modifier='t')
for p in bme.polygons: p.use_smooth = True
# band texture: baked procedural woven print (original), 512 x 512, tiles along u
BT = 512; yy, xx = np.mgrid[0:BT, 0:BT] / BT
du = np.abs(np.mod(xx * 3, 1) - 0.5); dvv = np.abs(np.mod(yy * 4, 1) - 0.5); dia = ((du + dvv) < 0.28) & ((du + dvv) >= 0.14)
ochre = np.array((0.42, 0.22, 0.06)); indigo = np.array((0.04, 0.05, 0.13)); colr = np.where(dia[..., None], indigo, ochre)
weave = 0.82 + 0.18 * (0.5 + 0.5 * np.sin(xx * BT * np.pi * 0.9)) * (0.5 + 0.5 * np.sin(yy * BT * np.pi * 0.9)); colr = colr * weave[..., None] * (0.9 + 0.1 * rng.random((BT, BT, 1)))
srgb = np.where(colr <= 0.0031308, colr * 12.92, 1.055 * np.clip(colr, 0, None) ** (1 / 2.4) - 0.055)
bimg = bpy.data.images.new(ID + '_band', BT, BT); bimg.pixels.foreach_set(np.concatenate([srgb, np.ones((BT, BT, 1))], 2).astype(np.float32).ravel())
band_path = os.path.join(OUT, ID + '_band.png'); bimg.filepath_raw = band_path; bimg.file_format = 'PNG'; bimg.save()
# ---------------- materials
def mat_tex(name, path, alpha, rough, spec):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; P = nt.nodes['Principled BSDF']
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path); nt.links.new(t.outputs['Color'], P.inputs['Base Color'])
  if alpha:
    if os.environ.get('CURL_ALPHA', 'blend') == 'mask':   # alpha test at 0.5 (glTF MASK)
      rd = nt.nodes.new('ShaderNodeMath'); rd.operation = 'ROUND'; nt.links.new(t.outputs['Alpha'], rd.inputs[0]); nt.links.new(rd.outputs[0], P.inputs['Alpha'])
    else: nt.links.new(t.outputs['Alpha'], P.inputs['Alpha'])   # soft fibre edges (glTF BLEND; hard 0.5 test read as paper shingles, 16 Dec)
    m.use_backface_culling = False
  P.inputs['Roughness'].default_value = rough; P.inputs['Specular IOR Level'].default_value = spec; return m
m_curl = mat_tex(ID + '_hair_curls', atlas_path, True, 0.6, 0.0)   # no card specular: at grazing angles it lit whole outline cards as grey leaves (12:35 review, 0.06-0.35 all did); the sheen lives in the atlas' own fibre highlights
m_band = mat_tex(ID + '_band_cotton', band_path, False, 0.9, 0.2)
m_under = bpy.data.materials.new(ID + '_hair_under'); m_under.use_nodes = True; pu = m_under.node_tree.nodes['Principled BSDF']
pu.inputs['Base Color'].default_value = (0.010, 0.008, 0.006, 1); pu.inputs['Roughness'].default_value = 1.0; pu.inputs['Specular IOR Level'].default_value = 0.0
cme = bpy.data.meshes.new(ID + '_hair'); cbm.to_mesh(cme); cbm.free(); co = bpy.data.objects.new(ID + '_hair', cme); sc.collection.objects.link(co)
for o_, m_ in ((co, m_curl), (uo, m_under), (bo, m_band)): o_.data.materials.clear(); o_.data.materials.append(m_)
bpy.data.objects.remove(shell, do_unlink=True)
for o in bpy.data.objects: o.select_set(o in (co, uo, bo))
rep['part_verts'] = {o_.name: len(o_.data.vertices) for o_ in (co, uo, bo)}; print('PARTS', rep['part_verts'])
bpy.context.view_layer.objects.active = co; bpy.ops.object.join(); hair = co
# shading: card normals bent 75 % toward the outward direction from the head axis, so light runs across the cards as
# over one mass of hair (flat card normals lit each card as its own plane: read as stacked paper strips, 16 Dec)
mats = [m.name for m in hair.data.materials]; ci = mats.index(m_curl.name)
ln = np.zeros((len(hair.data.loops), 3)); fn_ = [None] * len(hair.data.polygons)
for p_ in hair.data.polygons:
  for li in p_.loop_indices:
    q = np.array(hair.data.vertices[hair.data.loops[li].vertex_index].co); ax = C.copy(); ax[2] = min(q[2], C[2]); rr = q - ax; rr /= np.linalg.norm(rr) + 1e-9
    fnv = np.array(p_.normal); fnv = fnv if fnv @ rr >= 0 else -fnv
    ln[li] = 0.75 * rr + 0.25 * fnv if p_.material_index == ci else np.array(hair.data.vertices[hair.data.loops[li].vertex_index].normal)   # band/under keep smooth vertex normals
ln /= np.linalg.norm(ln, axis=1, keepdims=True) + 1e-9
for p_ in hair.data.polygons: p_.use_smooth = True
hair.data.normals_split_custom_set([tuple(x) for x in ln])
# clearance: nothing within 2 mm of the body at rest
V = np.array([v.co[:] for v in hair.data.vertices]); moved = 0
for i, p in enumerate(V):
  q = body_clear(p, 0.002)
  if q is not p: V[i] = q; moved += 1
for v, p in zip(hair.data.vertices, V): v.co = Vector(p)
rep['pushed'] = moved
# ---------------- 6. chains (scan_hair.py) on the hanging hair
P = bv; eyemat = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
EYE = P[np.unique([v for p in body.data.polygons if p.material_index in eyemat for v in p.vertices])] if eyemat else None
eye_z = EYE[:, 2].mean() if EYE is not None else top - 0.11
gi = {g.index: g.name for g in body.vertex_groups}; VW = [{gi[g.group]: g.weight for g in v.groups if g.weight > 0.01} for v in body.data.vertices]
def unit(v): return v / max(np.linalg.norm(v), 1e-9)
z_h = eye_z - 0.03; hang = V[(V[:, 2] < z_h) & (V[:, 1] > C[1] - 0.06)]; CH = []
if len(hang) > 200:
  az = np.arctan2(hang[:, 0] - C[0], hang[:, 1] - C[1]); order = np.argsort(az)
  for grp in np.array_split(order, K):
    G_ = hang[grp]; zt, zb = z_h, np.percentile(G_[:, 2], 3)
    if zt - zb < 0.04: continue
    zs = np.linspace(zt, zb, NJ + 1); path = []
    for z in zs:
      sl = G_[np.abs(G_[:, 2] - z) < 0.02]; path.append(sl.mean(0) if len(sl) else (path[-1] if path else G_.mean(0)))
    path = np.array(path); rad = [float(np.median(np.linalg.norm(G_[np.abs(G_[:, 2] - z) < 0.02] - p, axis=1))) if (np.abs(G_[:, 2] - z) < 0.02).any() else 0.01 for z, p in zip(zs, path)]
    CH.append({'path': path, 'rad': rad})
rep['chains'] = len(CH)
def chain_weights(V):
  best = []
  for c, ch in enumerate(CH):
    P_ = ch['path']; dbest = np.full(len(V), 9.0); jb = np.zeros(len(V), int); tb = np.zeros(len(V)); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
    for j in range(NJ):
      a, b = P_[j], P_[j + 1]; ab = b - a; tt = np.clip(((V - a) @ ab) / (ab @ ab), -0.5 if j == 0 else 0, 1.0); dd = np.linalg.norm(V - (a + tt[:, None] * ab), axis=1)
      m = dd < dbest; dbest[m] = dd[m]; jb[m] = j; tb[m] = tt[m]
    best.append((dbest, jb, tb, sl[jb] + np.clip(tb, 0, 1) * (sl[jb + 1] - sl[jb]) + np.minimum(tb, 0) * (sl[1] - sl[0])))
  D_ = np.array([b_[0] for b_ in best]); out = []
  for i in range(len(V)):
    o2 = np.argsort(D_[:, i])[:2]; c0 = o2[0]; wc = float(np.clip(best[c0][3][i] / 0.05, 0, 1))
    if V[i][2] > z_h + 0.01 or D_[c0, i] > 0.1 or wc <= 0: out.append({'Head': 1.0}); continue
    cw = {c0: 1.0}
    if len(o2) > 1 and D_[o2[1], i] < 1.6 * D_[c0, i] + 0.01:
      w0, w1 = 1 / (D_[c0, i] + 0.005) ** 2, 1 / (D_[o2[1], i] + 0.005) ** 2; cw = {c0: w0 / (w0 + w1), o2[1]: w1 / (w0 + w1)}
    w = {'Head': 1 - wc}
    for c, f in cw.items():
      j, tt = int(best[c][1][i]), float(np.clip(best[c][2][i], 0, 1))
      parts = {j: 0.5 + tt, j - 1: 0.5 - tt} if (tt < 0.5 and j > 0) else ({j: 1.5 - tt, j + 1: tt - 0.5} if (tt >= 0.5 and j < NJ - 1) else {j: 1.0})
      for jj, f2 in parts.items(): nm = 'hair_c%d_%d' % (c, jj); w[nm] = w.get(nm, 0) + wc * f * f2
    out.append(w)
  return out
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb_ = arm.data.edit_bones
for e in [e for e in eb_ if e.name.startswith('hair_c')]: eb_.remove(e)
if CH:
  Ai = np.array(arm.matrix_world.inverted())
  def lc(p): return Vector((Ai @ np.r_[p, 1])[:3])
  for c, ch in enumerate(CH):
    par = eb_['Head']
    for j in range(NJ):
      e = eb_.new('hair_c%d_%d' % (c, j)); e.head = lc(ch['path'][j]); e.tail = lc(ch['path'][j + 1]); e.parent = par; e.use_connect = j > 0
      e.align_roll(Vector((Ai[:3, :3] @ unit(ch['path'][j] - C)))); par = e
bpy.ops.object.mode_set(mode='OBJECT')
W = chain_weights(V) if CH else [{'Head': 1.0}] * len(V); groups = {}
# body anchoring (people thread 13:08: cards sat 13-34 mm inside neck/clavicles in Consume/Dance/Hit_Chest; scan hair <=8 mm):
# hair below the head joint and near the body takes the nearest body skin's weights (neck, clavicles, upper spine), as
# groom.py does, so the lowest cards ride the shoulders, not the head; everything keeps >= 30 % on body bones so the
# chains only add swing on top; and rest clearance there is 5 mm, not 2.
Aw_ = np.array(arm.matrix_world); zH = float((Aw_ @ np.r_[np.array(arm.data.bones['Head'].head_local), 1])[2]) if 'Head' in arm.data.bones else C[2] - 0.08
bvt_ = BVHTree.FromPolygons([Vector(p) for p in P], [list(p.vertices) for p in body.data.polygons])
anch = 0
for i, p in enumerate(V):
  loc, nrm_, fi, dist = bvt_.find_nearest(Vector(p))
  if loc is None: continue
  a = float(np.clip((zH + 0.01 - p[2]) / 0.05, 0, 1) * np.clip(1 - (dist - 0.03) / 0.10, 0, 1))   # hanging off the back too: the spine bends into it in forward bends
  w = dict(W[i]); sw = sum(w.values()); w = {k: x / sw for k, x in w.items()}
  if a > 0:
    vs = body.data.polygons[fi].vertices; bw = {}
    for vi in vs:
      for k, x in VW[vi].items(): bw[k] = bw.get(k, 0) + x / len(vs)
    sb = sum(bw.values()) or 1; w = {k: (1 - a) * x for k, x in w.items()}
    for k, x in bw.items(): w[k] = w.get(k, 0) + a * x / sb
    anch += 1
    if dist < 0.005 and (Vector(p) - loc).dot(nrm_) >= 0: V[i] = np.array(loc + nrm_ * 0.005)   # 5 mm clearance near neck/shoulders
  for ub in ('upperarm_l', 'upperarm_r'):   # hair lying over a shoulder is pushed by that arm (Push/FoldArms/Death: arm through the side hair)
    if ub not in arm.data.bones or p[2] > zH: continue
    h_ = (Aw_ @ np.r_[np.array(arm.data.bones[ub].head_local), 1])[:3]; t_ = (Aw_ @ np.r_[np.array(arm.data.bones[ub].tail_local), 1])[:3]; t_ = h_ + (t_ - h_) * 0.5
    ab = t_ - h_; tt = float(np.clip((p - h_) @ ab / (ab @ ab), 0, 1)); du = float(np.linalg.norm(p - (h_ + tt * ab)))
    u = 0.6 * float(np.clip(1 - (du - 0.05) / 0.06, 0, 1)) * (1 - tt * 0.5)   # 0.85 or a wider reach dragged hair into the clavicles (worse)
    if u > 0: w = {k: x * (1 - u) for k, x in w.items()}; w[ub] = w.get(ub, 0) + u
  body_share = sum(x for k, x in w.items() if not k.startswith('hair_c'))
  if body_share < 0.3:
    f_ = (1 - 0.3) / max(1 - body_share, 1e-6); w = {k: (x * f_ if k.startswith('hair_c') else x) for k, x in w.items()}; w['Head'] = w.get('Head', 0) + 0.3 - body_share
  W[i] = w
for v, p in zip(hair.data.vertices, V): v.co = Vector(p)
rep['anchored_verts'] = anch
for i, w in enumerate(W):
  s_ = sum(w.values())
  for g, x in w.items():
    if x / s_ < 0.02: continue
    if g not in groups: groups[g] = hair.vertex_groups.new(name=g)
    groups[g].add([i], x / s_, 'REPLACE')
hair.parent = arm; hair.matrix_parent_inverse = arm.matrix_world.inverted(); md = hair.modifiers.new('arm', 'ARMATURE'); md.object = arm
if CH:
  cols = []; Aw = np.array(arm.matrix_world); HR = [max(0.008, min(0.03, r)) for r in np.mean([c['rad'] for c in CH], 0)]
  for bnm in ('Head', 'neck_01', 'spine_03', 'spine_02', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'):
    if bnm not in arm.data.bones: continue
    bb_ = arm.data.bones[bnm]; h_ = (Aw @ np.r_[np.array(bb_.head_local), 1])[:3]; t_ = (Aw @ np.r_[np.array(bb_.tail_local), 1])[:3]
    if bnm.startswith('upperarm'): t_ = h_ + (t_ - h_) * 0.4
    pts = P[np.array([w.get(bnm, 0) for w in VW]) > 0.5]
    if len(pts) < 20: continue
    ab = t_ - h_; tt = np.clip(((pts - h_) @ ab) / (ab @ ab), 0, 1); r_ = float(np.percentile(np.linalg.norm(pts - (h_ + tt[:, None] * ab), axis=1), 35))
    for ch in CH:
      for j, q in enumerate(ch['path'][1:], 1):
        tq = np.clip(((q - h_) @ ab) / (ab @ ab), 0, 1); r_ = min(r_, float(np.linalg.norm(q - (h_ + tq * ab))) - HR[j] - 0.002)
    if r_ < 0.02: continue
    cols.append({'bone': bnm, 'head': [round(float(x), 4) for x in h_], 'tail': [round(float(x), 4) for x in t_], 'r': round(r_, 4)})
  arm['tw_springs'] = json.dumps({'version': 1, 'space': 'rest positions in metres, glTF Y-up after export (Blender Z-up here)',
    'stiffness': float(os.environ.get('SPRING_STIFF', '0.7')), 'drag': float(os.environ.get('SPRING_DRAG', '0.28')), 'gravity': float(os.environ.get('SPRING_GRAV', '0.3')),
    'wind_gain': 0.6, 'hit_radius': [round(x, 4) for x in HR], 'chains': [['hair_c%d_%d' % (c, j) for j in range(NJ)] for c in range(len(CH))], 'colliders': cols})
  rep['springs'] = {'chains': len(CH), 'colliders': [c['bone'] for c in cols]}
# ---------------- gates
Vw = np.array([(hair.matrix_world @ v.co)[:] for v in hair.data.vertices]); hbv = BVHTree.FromPolygons([Vector(p) for p in Vw], [list(p.vertices) for p in hair.data.polygons])
scalp = hv[(hv[:, 2] > eye_z + 0.04) & (hv[:, 1] > C[1] - 0.05)][::7]; hit = 0
for p in scalp:
  d = Vector(unit(p - C)); h_, _, _, _ = hbv.ray_cast(Vector(p) + d * 0.0005, d, 0.25); hit += h_ is not None
deep = 0.0
for p in Vw[::3]:
  r_ = btree.find_nearest(Bi @ Vector(p))
  if r_[0] is not None: deep = max(deep, -(Vector(p) - Bw @ r_[0]).dot((Bw.to_3x3() @ r_[1]).normalized()) if (Vector(p) - Bw @ r_[0]).length < 0.02 else 0)
rep.update({'cover': round(hit / max(1, len(scalp)), 3), 'tris': sum(len(p.vertices) - 2 for p in hair.data.polygons), 'verts': len(hair.data.vertices), 'body_verts': NBODY, 'rest_inside_mm': round(deep * 1000, 2)})
rep['gates'] = {'cover': rep['cover'] >= 0.9, 'budget': rep['tris'] <= 35000, 'verts': rep['verts'] < 0.85 * NBODY, 'clear': rep['rest_inside_mm'] <= 2.0, 'hang': len(CH) > 0}
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
bpy.data.objects.remove(body, do_unlink=True)
for o in bpy.data.objects: o.select_set(o in (arm, hair))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_hair_bl.glb'), export_format='GLB', use_selection=True, export_animations=False, export_extras=True, export_image_format='AUTO')
json.dump(rep, open(os.path.join(OUT, 'hair.json'), 'w'), indent=1)
print('CURL_CARDS', ID, rep['verdict'], json.dumps({k: rep[k] for k in ('cards', 'tris', 'verts', 'body_verts', 'cover', 'rest_inside_mm', 'chains', 'pushed')}), rep['gates'])

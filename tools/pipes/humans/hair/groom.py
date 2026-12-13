# Groomed game hair: the story's own looks (people/people.json), as alpha cards + a little real geometry.
#   blender -b -P groom.py -- BODY_bl.glb OUT_DIR ID --style braid|loose|curls [--length M] [--rgb r,g,b] [--grey 0..1]
#                             [--beard M] [--cards N] [--seed S]
#   braid: Ama, "dark braided hair tied back". Hair combed back in a few soft sections from a centre part to a tie at
#          the occiput, a three-strand plait down the spine (real tubes, so it reads in silhouette), a fibre cord at the
#          tie and the end, a loose tassel, face-framing strands and crown flyaways (breaks the skull outline).
#   loose: the Walker, "shoulder-length hair, short dark beard". Swept back off the forehead with a little lift,
#          tucked behind the ears, falling in clumped hanks behind the shoulders (never in front of the neck), uneven tips; --beard M adds a
#          short beard (short cards, skin showing between them at the edges) and a moustache that stays off the lips.
#   curls: the hybrid Ama (13 Dec owner: the scan woman's own look): shoulder-length ringlets (ringlet atlas, helix cards,
#          volume bursting out behind a printed headband, hair under the band pressed flat), on spring bone chains.
#   loose/curls hang on K spring chains hair_cK_J (SPRINGS=1 default): solver settings in the armature extras tw_springs,
#          baked by springs.py.
# Out: OUT/ID_hair_bl.glb (armature + skinned meshes ID_hair, ID_hair_ties, ID_beard), OUT/ID_hair_tex.png, OUT/hair.json
# Why this and not cards.py's long/coils (Wavecairn 12 Dec): a uniform shell reads as a helmet and long loose hair skinned
# only to the head swings through the shoulders (hair/solids.py: long hair inside the clavicles in all 43 clips).
#  * hairline: the Duet branch's (people_cpu hair.py scalp_roots, as in cards.py): high at the forehead, lower at the
#    temples, low at the nape. Strand settings from people_cpu characters.json (ama braid 0.42 m, walker loose 0.27 m,
#    beard 12 mm).
#  * everything below the head joint takes its skin weights from the nearest body skin (neck, upper back, clavicles),
#    so hair rides on the body in every motion instead of swinging through it; hair above stays on the Head bone.
#  * a clearance pass keeps every hair vertex >= 2 mm outside the body in the rest pose.
#  * depth: vertex colour darkens inner layers, roots and braid crevices (glTF COLOR_0 x base colour), so the volume
#    reads without a lit helmet edge. Atlas: 4 clumped strand cards (root dark, tips lighter), a tileable bundle for the
#    plait, a short-hair tile for the beard, a scalp block (solid -> stipple).
# Gates (hair.json): cover >= 0.95; loft p50 >= 12 mm (braid scalp: 8) and spread >= 2 mm; hairline <= 75 mm below the
# top; tris <= 14k hair (+ 4.5k beard); clear = no hair vertex deeper than 2 mm inside the body at rest. Motion: solids.py.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
A = sys.argv[sys.argv.index('--') + 1:]; BODY, OUT, ID = A[:3]
def opt(k, d):
  return A[A.index(k) + 1] if k in A else d
STYLE = opt('--style', 'loose'); L = float(opt('--length', {'braid': 0.42, 'loose': 0.27, 'curls': 0.36}[STYLE]))
CURLS = STYLE == 'curls'; HANGS = STYLE in ('loose', 'curls')   # curls = loose hanging hair with coils, volume and a headband
RGB = np.array([float(x) for x in opt('--rgb', '0.035,0.025,0.018').split(',')]); GREY = float(opt('--grey', '0'))
BEARD = float(opt('--beard', '0')); NC = int(opt('--cards', {'braid': 520, 'loose': 440, 'curls': 400}[STYLE]))
rng = np.random.default_rng(int(opt('--seed', '7'))); os.makedirs(OUT, exist_ok=True)
rep = {'id': ID, 'style': STYLE, 'length_m': L, 'beard_m': BEARD}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=BODY); new = [o for o in bpy.data.objects if o not in b0]
arm = [o for o in new if o.type == 'ARMATURE'][0]; ms = [o for o in new if o.type == 'MESH']
body = max(ms, key=lambda o: len(o.data.vertices))
for o in [o for o in ms if o != body]: bpy.data.objects.remove(o, do_unlink=True)
Mw = np.array(body.matrix_world); NV = len(body.data.vertices)
P = (Mw @ np.c_[np.array([v.co[:] for v in body.data.vertices]), np.ones(NV)].T).T[:, :3]
polys = [list(p.vertices) for p in body.data.polygons]; bvh = BVHTree.FromPolygons([Vector(p) for p in P], polys)
kd = KDTree(NV)
for i, p in enumerate(P): kd.insert(Vector(p), i)
kd.balance()
gi = {g.index: g.name for g in body.vertex_groups}
VW = [{gi[g.group]: g.weight for g in v.groups if g.weight > 0.01} for v in body.data.vertices]
wH = np.array([w.get('Head', 0.0) for w in VW])
eyemat = [i for i, m in enumerate(body.data.materials) if m and 'eye' in m.name.lower()]
EYE = P[np.unique([v for p in body.data.polygons if p.material_index in eyemat for v in p.vertices])] if eyemat else None
hv = P[wH > 0.5]; top = hv[:, 2].max(); cap = hv[hv[:, 2] > top - 0.13]
C = np.array([0.0, cap[:, 1].mean(), top - 0.1])            # head centre (body faces -Y)
back_y = hv[:, 1].max(); ear_x = np.abs(hv[(hv[:, 2] > top - 0.17) & (hv[:, 2] < top - 0.08)][:, 0]).max()
HZ = (np.array(arm.matrix_world) @ np.r_[np.array(arm.pose.bones['Head'].head), 1])[2]
NY = (np.array(arm.matrix_world) @ np.r_[np.array(arm.pose.bones['neck_01'].head), 1])[1] + 0.012   # neck plane: loose hair hangs behind it
def sd(q):
  """signed distance to the body (outside > 0), nearest point, its normal"""
  loc, nrm, _, d = bvh.find_nearest(Vector(q))
  if loc is None: return 1.0, np.asarray(q), np.array([0, 0, 1.0])
  s = (Vector(q) - loc).dot(nrm); return s, np.array(loc), np.array(nrm)
def clear(q, cl):
  s, loc, nrm = sd(q)
  return (loc + nrm * cl) if s < cl else np.asarray(q, float)
def skull(d, cl):
  d = d / max(np.linalg.norm(d), 1e-9); hit, _, _, _ = bvh.ray_cast(Vector(C), Vector(d))
  return clear((np.array(hit) if hit is not None else C + d * 0.09) + d * cl, cl)
def resample(path, n):
  s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
  if s[-1] <= 0: return np.repeat(path[:1], n, 0)
  u = np.linspace(0, s[-1], n); return np.stack([np.interp(u, s, path[:, k]) for k in range(3)], 1)
def unit(v): return v / max(np.linalg.norm(v), 1e-9)
# ---- scalp + Duet hairline (same function as cards.py keep())
def keep(x, band=0.008):
  back = np.clip((x[:, 1] - (C[1] - 0.03)) / 0.09, 0, 1)
  drop = float(os.environ.get('HAIRLINE', '0.045')) + 0.025 * np.clip(np.abs(x[:, 0]) / 0.065, 0, 1) * (1 - back) + 0.1 * back
  return np.clip((x[:, 2] - (top - drop)) / band, 0, 1)
tris = np.array([(p[0], p[k], p[k + 1]) for p in polys for k in range(1, len(p) - 1)])
ta, tb, tc = P[tris[:, 0]], P[tris[:, 1]], P[tris[:, 2]]; cen = (ta + tb + tc) / 3
area = 0.5 * np.linalg.norm(np.cross(tb - ta, tc - ta), axis=1)
headtri = (wH[tris].min(1) > 0.5); radial = ((cen - C) * np.cross(tb - ta, tc - ta)).sum(1) > 0
def sample(n, wt):
  pick = rng.choice(len(tris), n, p=wt / wt.sum()); u, v = rng.random(n), rng.random(n); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
  p = ta[pick] + (tb[pick] - ta[pick]) * u[:, None] + (tc[pick] - ta[pick]) * v[:, None]
  nn = np.cross(tb[pick] - ta[pick], tc[pick] - ta[pick]); return p, nn / (np.linalg.norm(nn, axis=1, keepdims=True) + 1e-12)
# ---- atlas: [0, .72) 4 card variants | [.72, .86) plait bundle (tileable) | [.86, .93) short hair | [.93, 1] scalp block
TX = 1024; img = np.zeros((TX, TX, 4)); yy = np.arange(TX).astype(float)
def tone(t, bright=1.0):
  base = RGB * (0.62 + 0.55 * rng.random()) * bright
  if GREY > 0 and rng.random() < GREY: base = np.array([0.58, 0.56, 0.53]) * (0.8 + 0.4 * rng.random())
  return base[None, :] * (0.72 + 0.4 * t[:, None]) + np.array([0.012, 0.006, 0.0]) * t[:, None] * (GREY == 0)   # roots dark, tips a touch warmer
RAG = np.random.default_rng(11)   # own stream: ragged roots must not reshuffle the card layout (gates)
def strands(x0, x1, ns, tip_alpha=True, tile=False, wav=2.5, conv=0.55, ln_min=0.55, frm=1.0):
  w = x1 - x0; nclump = 7; cl = x0 + 8 + rng.random(nclump) * (w - 16)
  for s in range(ns):
    cx = x0 + 4 + (rng.beta(2.2, 2.2) if not tile else rng.random()) * (w - 8); c = cl[np.argmin(np.abs(cl - cx))]   # denser in the middle, wispy edges
    ln = TX * (1.0 if tile else ln_min + (1 - ln_min) * rng.random()); ph = rng.random() * 6.3; fr = (0.006 + 0.01 * rng.random()) * (2 if tile else 1) * frm
    t = np.clip(yy / ln, 0, 1)
    xs = cx + (c - cx) * conv * t ** 1.6 + wav * rng.random() * np.sin(yy * fr + ph)
    y0 = 0.0 if tile else RAG.random() ** 1.5 * 0.14 * TX   # ragged root line: every strand starts at its own depth (square card roots read as steps, 12 Dec)
    wid = (1.5 if tile else 1.35) * (1 - (0.65 if tip_alpha else 0.0) * t); on = (yy < ln) & (yy >= y0)
    xg = np.arange(x0, x1)[None, :]; a = np.clip(1.1 - np.abs(xg - xs[:, None]) / np.maximum(wid[:, None], 0.4), 0, 1) * on[:, None]
    if tip_alpha: a *= (1 - t[:, None] ** 4) * np.clip((yy[:, None] - y0) / (0.07 * TX * (0.4 + rng.random())), 0, 1)   # soft root, tapered tip
    col = tone(t, 1.7 if rng.random() < 0.08 else 1.0); sl = img[:, x0:x1]; aa = a[..., None]
    sl[..., :3] = sl[..., :3] * (1 - aa) + col[:, None, :] * aa; sl[..., 3] = np.maximum(sl[..., 3], a)
CW = int(0.18 * TX)
def ringlets(x0, x1, nr):
  # coily hair reads as clumped ringlets, not single wavy hairs (13 Dec: fine curls blurred to a black sheet at game
  # distance): each ringlet is a helix seen from the side, ~14 fibres following it with jitter, the near half of every
  # turn lit and the far half shaded, so the coil has depth; frizz hairs around; tips thin out
  RG = np.random.default_rng(41 + x0); xg = np.arange(x0, x1)[None, :]
  # under-coat: an opaque mottled core down the card (coily hair is dense; sparse fibres read as black wire, 13 Dec)
  w_ = x1 - x0; bell = np.clip(1.25 - np.abs(np.arange(w_) - w_ / 2) / (w_ * 0.36), 0, 1)[None, :]; tt = (yy / TX)[:, None]
  mott = 0.5 + 0.5 * np.sin(yy[:, None] / 9.0 + np.sin(np.arange(w_)[None, :] / 6.0) * 2.5 + RG.random() * 6.3)
  core = bell * (1 - tt ** 2.2) * np.clip(yy[:, None] / (0.06 * TX), 0, 1)
  sl = img[:, x0:x1]; sl[..., :3] = (tone(yy / TX) * 0.75)[:, None, :] * (0.7 + 0.5 * mott[..., None]); sl[..., 3] = np.maximum(sl[..., 3], core)
  for _ in range(nr):
    xc = x0 + 18 + RG.random() * (x1 - x0 - 36); amp = 9 + 8 * RG.random(); lam = 38 + 26 * RG.random(); ph = RG.random() * 6.283
    ln = TX * (0.6 + 0.4 * RG.random()); y0 = RG.random() ** 1.5 * 0.1 * TX; on = (yy >= y0) & (yy < ln); t = np.clip((yy - y0) / max(ln - y0, 1), 0, 1)
    th = 6.283 * yy / lam + ph; drift = 4 * np.sin(yy / 170 + ph)
    for f in range(14):
      jit = RG.normal(0, 1.6); jp = RG.normal(0, 0.25)
      xs = xc + drift + (amp * (1 - 0.25 * t)) * np.sin(th + jp) + jit; front = np.cos(th + jp)
      a = np.clip(1.15 - np.abs(xg - xs[:, None]) / 1.25, 0, 1) * on[:, None] * (1 - t[:, None] ** 3)
      sh = (0.55 + 0.75 * np.clip(front, 0, 1) ** 1.5) * (0.85 + 0.3 * RG.random())
      col = tone(t) * sh[:, None]; sl = img[:, x0:x1]; aa = a[..., None]
      sl[..., :3] = sl[..., :3] * (1 - aa) + col[:, None, :] * aa; sl[..., 3] = np.maximum(sl[..., 3], a)
  for _ in range(40):   # frizz
    xc = x0 + RG.random() * (x1 - x0); y0 = RG.random() * 0.8 * TX; ln = 40 + 120 * RG.random(); yy_ = np.arange(int(y0), min(TX, int(y0 + ln)))
    xs = xc + 6 * np.sin(yy_ / (5 + 6 * RG.random()) + RG.random() * 6.283)
    for y_, x_ in zip(yy_, xs):
      xi = int(round(x_))
      if x0 <= xi < x1: img[y_, xi, :3] = tone(np.array([y_ / TX]))[0] * 1.2; img[y_, xi, 3] = max(img[y_, xi, 3], 0.8)
for col in range(4):
  if CURLS: ringlets(col * CW, (col + 1) * CW, 11)
  else: strands(col * CW, (col + 1) * CW, 150 if STYLE == 'braid' else 170)
BX0, BX1 = int(0.72 * TX), int(0.86 * TX); strands(BX0, BX1, 260, tip_alpha=False, tile=True, wav=1.5, conv=0.0); img[:, BX0:BX1, 3] = 1.0
SX0, SX1 = int(0.86 * TX), int(0.93 * TX)
for s in range(240):   # short hair (beard / baby hairs): short slightly curved strands, root at v=1
  x = SX0 + 3 + rng.random() * (SX1 - SX0 - 6); y0 = rng.random() * 0.25 * TX; ln = TX * (0.45 + 0.5 * rng.random()); bend = (rng.random() - 0.5) * 14
  t = np.clip((yy - y0) / ln, 0, 1); on = (yy >= y0) & (yy < y0 + ln); xs = x + bend * t ** 2
  xg = np.arange(SX0, SX1)[None, :]; a = np.clip(1.1 - np.abs(xg - xs[:, None]) / np.maximum(1.2 * (1 - 0.6 * t[:, None]), 0.4), 0, 1) * on[:, None] * (1 - t[:, None] ** 3)
  colr = tone(1 - t); sl = img[:, SX0:SX1]; aa = a[..., None]; sl[..., :3] = sl[..., :3] * (1 - aa) + colr[:, None, :] * aa; sl[..., 3] = np.maximum(sl[..., 3], a)
SOL = int(0.93 * TX); nz = rng.normal(0, 0.07, (TX, TX - SOL)); img[:, SOL:, :3] = RGB * (0.8 + nz[..., None]).clip(0.5, 1.4)
img[:, SOL:, 3] = 1.0   # solid: a stipple stretched over the scalp read as blocky squares (Wavecairn cards.py)
# scalp layer alpha ramps with the block's v (12 Dec): scalp verts carry v = how far inside the hairline they are, so the
# layer fades out along the smooth hairline function instead of ending on a polygon edge (read as steps at close range)
vv = 1 - (np.arange(TX) + 0.5) / TX; img[:, SOL:, 3] = np.clip((vv[:, None] - 0.12) / 0.6, 0, 1) ** 1.4
img[..., :3] = np.where(img[..., 3:] > 0.02, img[..., :3], RGB * 0.8)
from PIL import Image
tex_path = os.path.join(OUT, ID + '_hair_tex.png'); Image.fromarray((img.clip(0, 1) * 255).astype(np.uint8), 'RGBA').save(tex_path)
CORD = np.array([0.33, 0.25, 0.16])
ct = np.zeros((128, 128, 3)); cy, cx = np.mgrid[0:128, 0:128]
for k in range(5): ct += (0.5 + 0.5 * np.sin((cx + cy * 0.6 + k * 25.6) * 2 * math.pi / 25.6)[..., None]) / 5
ct = CORD * (0.65 + 0.5 * ct) * (0.9 + 0.2 * rng.random((128, 128, 1))); cord_path = os.path.join(OUT, ID + '_cord_tex.png')
Image.fromarray((ct.clip(0, 1) * 255).astype(np.uint8), 'RGB').save(cord_path)
def cardUV(variant):
  return (variant * 0.18 + 0.008, variant * 0.18 + 0.172)
# ---- mesh builder
class Mesh:
  def __init__(s): s.V, s.F, s.UV, s.COL, s.TAG = [], [], [], [], []
  def strip(s, g, wid, uv, shade, tag, norm=None, vrange=(0.0, 1.0)):
    n = len(g); u0, u1 = uv
    for k in range(n):
      tg = unit(g[min(k + 1, n - 1)] - g[max(k - 1, 0)]); nn = norm[k] if norm is not None else sd(g[k])[2]
      side = unit(np.cross(tg, nn)); w = wid[k] if hasattr(wid, '__len__') else wid; b = len(s.V)
      s.V += [g[k] - side * w / 2, g[k] + side * w / 2]; v = vrange[1] - (vrange[1] - vrange[0]) * k / (n - 1)
      s.UV += [(u0, v), (u1, v)]; sh = shade(k / (n - 1)); s.COL += [sh, sh]; s.TAG += [tag, tag]
      if k: s.F.append((b - 2, b - 1, b + 1, b))
  def tube(s, g, rad, sides, uv, shade, tag, vrep=1.0, flat=0.75, up=None):
    n = len(g); u0, u1 = uv; base = len(s.V)
    for k in range(n):
      tg = unit(g[min(k + 1, n - 1)] - g[max(k - 1, 0)]); a = unit(np.cross(tg, up[k] if up is not None else np.array([0, 1.0, 0]))); b = np.cross(a, tg)
      r = rad[k] if hasattr(rad, '__len__') else rad
      for j in range(sides + 1):
        th = 2 * math.pi * j / sides; s.V.append(g[k] + (a * math.cos(th) + b * math.sin(th) * flat) * r)
        s.UV.append((u0 + (u1 - u0) * j / sides, (k / (n - 1)) * vrep)); s.COL.append(shade(k / (n - 1), th)); s.TAG.append(tag)
    for k in range(n - 1):
      for j in range(sides):
        i0 = base + k * (sides + 1) + j; s.F.append((i0, i0 + 1, i0 + sides + 2, i0 + sides + 1))
  def tris(s): return sum(len(f) - 2 for f in s.F)
hair, ties, beard, band = Mesh(), Mesh(), Mesh(), Mesh()
LAYER_SHADE = (0.75, 0.88, 1.0) if CURLS else (0.5, 0.72, 0.95)
ROOT_TAPER = os.environ.get('ROOT_TAPER', '0') == '1'   # off: pod humans3f Ama loft fell to 7.9 mm (gate 8); card is 40% wide at the root, full by the 3rd ring (the root rings were full width: a straight card end at the hairline)
# ---- scalp roots
wt = area * keep(cen) * headtri * radial
rep['scalp_m2'] = round(float((area * (keep(cen) > 0.5) * headtri).sum()), 4)
roots, nrms = sample(NC, wt)
crown = C + np.array([0.0, 0.035, 0.1])
if STYLE == 'braid':
  T = skull(np.array([0.0, 1.0, -0.45]), 0.004)                       # the tie: on the occiput, above the nape
  rep['tie'] = [round(float(x), 3) for x in T]
  def guide(r, nn, layer):
    # centre part (x = 0 at the front), combed back to the tie over the skull; 5 soft sections give gentle ridges
    # pulled-back hair is sleek: thin even layers (was 3/7.5/12 mm + 2.5 mm random = lumpy top seen from the front)
    cl = (0.0025, 0.0045, 0.0065)[layer] + 0.0008 * rng.random(); ridge = 0.0008 * abs(math.sin(math.atan2(r[0], C[2] - r[2] + 0.06) * 5))
    pts = []
    for t in np.linspace(0, 1, 10):
      q = r + (T - r) * t; bulge = cl + ridge * math.sin(math.pi * t) + 0.003 * math.sin(math.pi * min(1, t * 1.4)) * (layer == 2)
      d = q - C; pts.append(skull(d, bulge * (0.35 + 0.65 * min(1, t * 3))))
    pts[0] = r + nn * 0.0015; g = np.array(pts)
    rd = np.linalg.norm(g - C, axis=1); rs = np.convolve(np.pad(rd, 2, mode='edge'), np.ones(5) / 5, 'valid'); rs = np.maximum(rs, rd - 0.001)
    g[1:] = C + (g[1:] - C) * (rs[1:] / np.maximum(rd[1:], 1e-6))[:, None]   # smooth the height over the skull (no bumps)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; g = g[s <= s[-1] - 0.012] if s[-1] > 0.03 else g   # ends under the cord
    return resample(g, 8)
else:
  PUFF = float(os.environ.get('PUFF', '0.026')); BAND_N = unit(np.cross([1.0, 0, 0], unit(np.array([0.0, float(os.environ.get('BAND_TILT', '-0.28')), 1.0]))))   # band plane normal (forward)
  HF = []   # per guide: arc fraction where the hair leaves the skull and starts to hang (helix + spring chains start there)
  def guide(r, nn, layer):
    # swept back with a little lift off the forehead, over the skull to behind the ear, then hangs in clumped hanks
    cl = ((0.005, 0.015, 0.027) if CURLS else (0.003, 0.008, 0.014))[layer] + 0.003 * rng.random(); front = np.clip((C[1] - 0.02 - r[1]) / 0.06, 0, 1)
    az = math.atan2(r[0], r[1] - C[1]); ea = math.copysign(min(abs(az) * 0.8 + math.radians(6) * rng.random(), math.radians(float(os.environ.get('SIDE_DEG', '88')) if CURLS else 82)), r[0] if abs(r[0]) > 1e-4 else rng.random() - 0.5)
    ex = skull(np.array([math.sin(ea), math.cos(ea), -0.5 - 0.25 * rng.random()]), cl)
    pts = []
    for t in np.linspace(0, 1, 9):
      lift = cl + 0.012 * front * math.sin(math.pi * min(1, t * 1.6)) * (1 - t)
      if CURLS:   # flat under the band, then the coils burst out behind it (the scan look: big volume behind a headband)
        qq = r + (ex - r) * t - C; lift += PUFF * float(np.clip((-(qq @ BAND_N) - 0.012) / 0.04, 0, 1)) * (0.7 + 0.6 * layer / 2)
      pts.append(skull(r + (ex - r) * t - C, lift * (0.3 + 0.7 * min(1, t * 2.5))))
    pts[0] = r + nn * 0.0015; pts = np.array(pts)
    rest = max(0.02, L * (0.78 + 0.35 * rng.random()) - np.linalg.norm(np.diff(pts, axis=0), axis=1).sum())
    sk = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum()
    out = ex - C; out[2] = 0; out = unit(out); p = ex.copy(); d = unit((0.5 if CURLS else 0.18) * out + np.array([0, 0.3, -1.0]))
    for k in range(8):   # tucked behind the shoulders: hanks never hang in front of the neck plane (crouch knees, chin tucks)
      ny_ = NY - (0.035 if CURLS and abs(p[0]) > 0.075 else 0.0)   # curls may fall over the shoulders at the sides (still never in front of the neck)
      q = p + d * (rest / 8); q[1] = max(q[1], ny_); q = clear(q, cl + 0.004 + 0.002 * k + (PUFF * 0.8 * (1 - k / 10) if CURLS else 0)); q[1] = max(q[1], ny_)
      d = unit(0.6 * d + 0.4 * unit(q - p) + np.array([0, 0, -0.15])); p = q; pts = np.vstack([pts, p])
    HF.append(sk / max(1e-6, sk + rest)); return resample(pts, 18 if CURLS else 12)
G = []
if STYLE == 'braid':   # pulled-back hair: the cards from the hairline (farthest from the tie) lie on top and run the whole way,
  # so no card starts mid-scalp on the outside (that showed as scales from the front); short cards near the tie go underneath
  far = np.linalg.norm(roots - T, axis=1); rank = np.argsort(np.argsort(far)) / max(1, len(far) - 1)
  LAY = np.where(rank > 0.6, 2, np.where(rank > 0.3, 1, 0))
else: LAY = np.arange(len(roots)) % 3
for i, (r, nn) in enumerate(zip(roots, nrms)): G.append((guide(r, nn, int(LAY[i])), int(LAY[i])))
if HANGS:   # clump the hanks: tips pull towards the mean tip of their clump (hanks, not a sheet)
  tips = np.array([g[-1] for g, _ in G]); K = 46; cc = tips[rng.choice(len(tips), K, replace=False)]
  lab = np.argmin(((tips[:, None] - cc[None]) ** 2).sum(-1), 1)
  for i, (g, l) in enumerate(G):
    m = tips[lab == lab[i]].mean(0); n = len(g)
    for k in range(n):
      t = max(0, (k - 6) / (n - 7)); g[k] = clear(g[k] + (m - g[-1]) * (0.1 if CURLS else 0.45) * t ** 1.5, 0.003 + 0.004 * l)
if CURLS:   # ringlets: each card spirals round its own hang line (pitch ~6 cm, radius growing to ~1 cm), own phase
  CR = np.random.default_rng(31)
  for i, (g, l) in enumerate(G):
    n = len(g); h0 = int(HF[i] * (n - 1)); ph = CR.random() * 6.283; pitch = 0.05 + 0.025 * CR.random(); rc = 0.007 + 0.006 * CR.random(); base = g.copy(); s_ = 0.0
    for k in range(h0 + 1, n):
      s_ += np.linalg.norm(base[k] - base[k - 1]); tg = unit(base[min(k + 1, n - 1)] - base[k - 1]); o_ = base[k] - C; o_[2] = 0
      a_ = unit(np.cross(tg, unit(o_))); b_ = np.cross(tg, a_); th_ = 6.283 * s_ / pitch + ph
      g[k] = clear(base[k] + rc * min(1, s_ / 0.04) * (math.cos(th_) * a_ + math.sin(th_) * b_), 0.004 + 0.004 * l)
for i, (g, layer) in enumerate(G):
  n = len(g); WID = {'loose': 0.019, 'curls': 0.024}.get(STYLE, 0.016); var = int(rng.integers(4))
  wid = [WID * (1 - 0.5 * k / (n - 1)) * (0.8 + 0.4 * rng.random()) * (min(1.0, 0.4 + 0.3 * k) if ROOT_TAPER else 1.0) for k in range(n)]   # pointed roots: square card ends read as a stepped hairline (12 Dec)
  tn_ = 0.85 + 0.3 * rng.random(); hair.strip(g, wid, cardUV(var), lambda t, l=layer, tn_=tn_: min(1.0, LAYER_SHADE[l] * tn_ * (0.78 + 0.22 * min(1, t * 3))), 'card')
# scalp layer: hair-coloured skin copy 1.2 mm out where hair grows (stops bald patches between cards); SCALP_CORE (0.3)
# keeps its polygon edge under the cards (0.3 showed a stepped hairline, 12 Dec)
sv = np.nonzero(wH > 0.5)[0]; sv = sv[keep(P[sv], 0.02) > 0.02]; core = set(sv[keep(P[sv], 0.02) > float(os.environ.get("SCALP_CORE", "0.45"))].tolist()); kdv = {int(q): float(keep(P[q][None], 0.02)[0]) for q in sv}; sset = set(sv.tolist()); mp = {}
vn = np.array([v.normal[:] for v in body.data.vertices]); vn = (Mw[:3, :3] @ vn.T).T; vn /= np.linalg.norm(vn, axis=1, keepdims=True) + 1e-9
FADE = os.environ.get('SCALP_FADE', '1') == '1'; JIT = np.random.default_rng(29)   # own stream (card layout unchanged)
for p in polys:
  if all(q in (sset if FADE else core) for q in p):   # FADE: every hair-side polygon, alpha from the hairline ramp below
    for q in p:
      if q not in mp:
        v_ = float(np.clip(kdv[q] / 0.75 + JIT.normal(0, 0.06), 0.0, 0.995)) if FADE else 0.995
        mp[q] = len(hair.V); hair.V.append(P[q] + vn[q] * 0.0012); hair.UV.append((0.965, v_)); hair.COL.append(0.42); hair.TAG.append('scalp')
    hair.F.append(tuple(mp[q] for q in p))
# ---- braid, ties, tassel, face framing (Ama)
if STYLE == 'braid':
  BL = max(0.12, L - 0.14); NS = 64; axis = [T + np.array([0, 0.012, -0.01])]
  for k in range(NS - 1):   # down the back, resting on it (clearance = plait radius + 4 mm)
    p = axis[-1] + np.array([0, 0.02, -1.0]) * (BL / (NS - 1)); t = (k + 1) / (NS - 1); w = 0.034 * (1 - t) + 0.02 * t
    axis.append(clear(p, w * 0.55 + 0.004))
  axis = resample(np.array(axis), NS); nrmA = [sd(p)[2] for p in axis]
  s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(axis, axis=0), axis=1))]; WD = 0.034 - 0.014 * s / s[-1]
  for k in range(3):   # three-strand plait: each lobe follows a figure-of-eight across the axis, phase 120 deg apart
    pts, ups = [], []
    for i, p in enumerate(axis):
      th = s[i] / 0.045 * 2 * math.pi + 2 * math.pi * k / 3; tg = unit(axis[min(i + 1, NS - 1)] - axis[max(i - 1, 0)])
      side = unit(np.cross(tg, nrmA[i])); dep = np.cross(side, tg)
      pts.append(p + side * WD[i] * 0.36 * math.sin(th) + dep * WD[i] * 0.2 * math.sin(2 * th)); ups.append(nrmA[i])
    hair.tube(np.array(pts), WD * 0.34, 7, (0.725, 0.855), lambda t, th: 0.62 + 0.38 * max(0, math.sin(th)), 'braid', vrep=s[-1] / 0.06, up=ups)
  def ring(c, tg, r, turns, h, nrm):   # cord wrapped round the plait
    a = unit(np.cross(tg, nrm)); b = np.cross(a, tg); pts = []
    for j in range(turns * 14 + 1):
      th = 2 * math.pi * j / 14; pts.append(c + (a * math.cos(th) + b * math.sin(th)) * r + tg * h * (j / (turns * 14) - 0.5))
    ties.tube(np.array(pts), 0.0028, 5, (0.0, 1.0), lambda t, th: 0.75 + 0.25 * math.sin(th), 'tie', vrep=6, up=[nrm] * len(pts))
  tg0 = unit(axis[2] - axis[0]); ring(axis[1], tg0, WD[0] * 0.55, 3, 0.012, nrmA[1])
  ie = int(NS * 0.93); tge = unit(axis[ie + 1] - axis[ie - 1]); ring(axis[ie], tge, WD[ie] * 0.5, 3, 0.01, nrmA[ie])
  end = axis[-1]
  for j in range(26):   # tassel: loose ends below the lower cord
    d = unit(tge + np.cross(tge, nrmA[-1]) * (rng.random() - 0.5) * 0.7 + nrmA[-1] * 0.1); ln = 0.035 + 0.03 * rng.random()
    g = resample(np.array([end - tge * 0.012 + np.cross(tge, nrmA[-1]) * (rng.random() - 0.5) * 0.012 + d * ln * t for t in np.linspace(0, 1, 4)]), 4)
    g = np.array([clear(q, 0.004) for q in g]); hair.strip(g, [0.012, 0.011, 0.009, 0.007], cardUV(int(rng.integers(4))), lambda t: 0.8, 'card', vrange=(0.0, 0.7))
  for side in (-1, 1):   # face-framing strands escaping at each temple (the lowest front-side hairline roots), falling by the ear
    tm = roots[(np.sign(roots[:, 0]) == side) & (np.abs(roots[:, 0]) > 0.04) & (roots[:, 1] < C[1] - 0.01)]
    for r in tm[np.argsort(tm[:, 2])[:4]]:
      dn = unit(np.array([side * 0.15, 0.12, -1.0])); ln = 0.06 + 0.04 * rng.random(); g = [r + sd(r)[2] * 0.002]
      for k in range(1, 6): g.append(clear(g[-1] + unit(dn + np.array([side * 0.04 * k, 0.02 * k, 0])) * ln / 5, 0.003 + 0.0012 * k))
      hair.strip(np.array(g), [0.007 * (1 - 0.5 * k / 5) for k in range(6)], cardUV(int(rng.integers(4))), lambda t: 0.85, 'card', vrange=(0.25, 1.0))
  for j in range(10):   # crown flyaways: thin arcs lifting off the pulled hair (breaks the clean skull outline)
    r = skull(np.array([rng.normal(0, 0.4), rng.normal(0.1, 0.4), 1.0]), 0.009); d = unit(np.array([rng.normal(0, 0.5), 0.6, 0.4])); g = [r]
    for k in range(1, 5): g.append(g[-1] + unit(d + np.array([0, 0.25, -0.3]) * k) * 0.01)
    hair.strip(np.array(g), 0.003, (0.865, 0.925), lambda t: 1.0, 'card')
# baby hairs on the front hairline (both styles): short wisps that soften the line
if True:
  fr_ = roots[np.argsort(roots[:, 1])[:60]]
  for r in fr_[::2]:
    nn = sd(r)[2]; d = unit(np.cross(nn, [1.0, 0, 0]) * np.sign(rng.random() - 0.5) * 0.3 + np.array([0, 0.3, 0.9]) + (r - C) * 0); g = np.array([clear(r + d * 0.012 * t, 0.002 + 0.002 * t) for t in np.linspace(0, 1, 3)])
    hair.strip(g, 0.006, (0.865, 0.925), lambda t: 0.9, 'card')
  # hairline veil (12 Dec): fine short strands lying back along the scalp from just in front of every front root, so the
  # square ends of the big cards are hidden under a soft edge (close-ups showed a stepped hairline)
  HV = np.random.default_rng(23); fr2 = roots[np.argsort(roots[:, 1])[:min(len(roots), 140)]]
  for r in fr2:
    nn = sd(r)[2]; back = unit((T if STYLE == 'braid' else C + np.array([0.0, 0.12, 0.02])) - r); back = unit(back - nn * back.dot(nn)); st = r - back * (0.003 + 0.004 * HV.random()) + nn * 0.0008
    g = [st]
    for k in range(1, 5): g.append(clear(g[-1] + unit(back + nn * 0.08 + np.cross(nn, back) * HV.normal(0, 0.15)) * (0.006 + 0.003 * HV.random()), 0.0012 + 0.0006 * k))
    hair.strip(np.array(g), [0.004, 0.006, 0.007, 0.007, 0.006], (0.865, 0.925), lambda t: 0.85 + 0.1 * t, 'card')
# ---- beard (Walker): short cards + shadow tint, from eye landmarks; moustache off the lips
if BEARD > 0 and EYE is not None:
  # landmarks from the face profile (x ~ 0): nose tip = most forward point under the eyes, subnasale = the dip under it,
  # mouth line 16 mm lower, chin bottom where the profile turns back under the jaw
  ez = EYE[:, 2].mean(); Q = P[(np.abs(P[:, 0]) < 0.004) & (P[:, 1] < C[1] - 0.05)]
  def prof(z): s_ = Q[np.abs(Q[:, 2] - z) < 0.002]; return s_[:, 1].min() if len(s_) else 0.0
  zs = np.arange(ez - 0.02, ez - 0.16, -0.002); py = np.array([prof(z) for z in zs])
  w1 = (zs < ez - 0.025) & (zs > ez - 0.065); nz_ = zs[w1][np.argmin(py[w1])]
  w2 = (zs < nz_ - 0.006) & (zs > nz_ - 0.022); sub = zs[w2][np.argmax(py[w2])]; mz = sub - 0.016
  w3 = zs < mz - 0.03; dy = np.diff(py[w3]); cz = zs[w3][1:][np.argmax(dy > 0.004)] if (dy > 0.004).any() else ez - 0.12
  ear_y = C[1] - 0.005
  rep['face'] = {'eye_z': round(float(ez), 3), 'nose_z': round(float(nz_), 3), 'mouth_z': round(float(mz), 3), 'chin_z': round(float(cz), 3)}
  def beard_w(p):
    ax = np.abs(p[:, 0]); front = p[:, 1] < ear_y; f = np.clip((ax - 0.03) / (ear_x * 0.95 - 0.03), 0, 1)
    upper = (mz + 0.012) + ((ez - 0.025) - (mz + 0.012)) * f        # cheek line: mouth corner -> sideburn in front of the ear
    upper = np.where(ax > ear_x * 0.8, ez + 0.005, upper)
    lower = (cz + 0.001) + ((ez - 0.075) - (cz + 0.001)) * f ** 1.5   # chin edge -> behind the jaw angle; none under the chin, where a
                                                                       # chin tucked to the chest (Slide, Crouch) folds the skin onto the throat
    BF = float(os.environ.get('BEARD_FEATHER', '0.016'))   # 12 Dec: a 6 mm edge read as a painted black patch; real beards thin out over 1-2 cm
    w = np.clip((upper - p[:, 2]) / BF, 0, 1) * np.clip((p[:, 2] - lower) / BF, 0, 1)
    lips = (ax < 0.027) & (p[:, 2] > mz - 0.015) & (p[:, 2] < mz + 0.009)
    mous = (ax < 0.033) & (p[:, 2] >= mz + 0.009) & (p[:, 2] < sub - 0.002)
    return np.where(lips, 0, np.maximum(w, mous.astype(float))) * front
  hdw = np.array([max(w.get('Head', 0), w.get('neck_01', 0)) for w in VW])
  mo_t = (np.abs(cen[:, 0]) < 0.033) & (cen[:, 2] > mz + 0.009)
  bw = area * beard_w(cen) ** 3 * (hdw[tris].min(1) > 0.4) * np.where(mo_t, 3.0, 1.0)   # moustache: short and dense
  if bw.sum() > 0:
    NB = int(opt('--beard-cards', 1050)); br, bn = sample(NB, bw)
    for r, nn in zip(br, bn):
      mo = abs(r[0]) < 0.033 and r[2] > mz; chin = r[2] < mz - 0.02
      grav = np.array([0.4 * np.sign(r[0]) if mo else 0.0, -0.6 if chin else -0.1, -1.0]); gdir = unit(grav - nn * np.dot(grav, nn))
      edge = float(beard_w(r[None])[0]); d = unit(gdir * 0.8 + nn * 0.25 + rng.normal(0, 0.15, 3)); ln = BEARD * (0.75 if mo else 0.9 if chin else 1.0) * (0.7 + 0.5 * rng.random()) * (0.5 + 0.5 * edge)
      g = np.array([clear(r + d * ln * t, 0.0006 + 0.0025 * t) for t in np.linspace(0, 1, 2)])
      tn_ = 0.6 + 0.5 * rng.random(); beard.strip(g, 0.0038 * (0.8 + 0.4 * rng.random()), (0.865, 0.925), lambda t, tn_=tn_: min(1.0, tn_ * (0.75 + 0.25 * t)), 'beard', norm=[nn] * 2)
    # no skin tint: a solid dark patch read as painted on; the skin showing between short hairs is what a real beard does
    rep['beard_cards'] = NB
# ---- headband (curls): a printed cloth band from behind one ear over the top to the other, a little behind the front
# hairline, hair under it pressed flat (tied look); its ends tuck into the hanging hair behind the ears
if CURLS and os.environ.get('HEADBAND', '1') == '1':
  HVt = np.array(hair.V); hb = BVHTree.FromPolygons([Vector(p) for p in HVt], hair.F); u_ = unit(np.array([0.0, float(os.environ.get('BAND_TILT', '-0.28')), 1.0])); xs_ = np.array([1.0, 0, 0])
  BW = 0.042; pts, ups = [], []
  BA = math.radians(96)
  for ph_ in np.linspace(-BA, BA, 41):
    d = unit(math.sin(ph_) * xs_ + math.cos(ph_) * u_ + np.array([0, 0.02 + 0.5 * math.sin(ph_) ** 4, -0.12 * math.sin(ph_) ** 4])); o = Vector(C); far = None   # ends sweep back behind the ears
    while True:
      h, _, _, _ = hb.ray_cast(o, Vector(d), 0.25)
      if h is None: break
      far = np.array(h); o = h + Vector(d) * 0.0003
    sk_ = skull(d, 0.0); depth = np.linalg.norm(far - C) if far is not None else np.linalg.norm(sk_ - C)
    end = min(1.0, (BA - abs(ph_)) / math.radians(30))   # ends sink into the hair
    r_ = np.linalg.norm(sk_ - C) + 0.003 + (min(depth - np.linalg.norm(sk_ - C), 0.006) + 0.001) * end   # sits low on the hair, hair under it pressed down
    pts.append(d); ups.append(r_)
  rr = np.convolve(np.pad(np.array(ups), 3, mode='edge'), np.ones(7) / 7, 'valid'); rr = np.maximum(rr, np.array(ups) - 0.002)   # no kinks over cards
  ups = [unit(d) for d in pts]; pts = np.array([C + d * r for d, r in zip(pts, rr)])
  BAND = []
  for i_, p in enumerate(pts):   # press: hair vertices under the band's width sink below it
    BAND.append((p, unit(pts[min(i_ + 1, 40)] - pts[max(i_ - 1, 0)])))
  press = 0
  for i_, (p, tg) in enumerate(zip(hair.V, hair.TAG)):
    if tg == 'scalp': continue
    q = np.asarray(p); d = q - C; dn = np.linalg.norm(d); du = d / max(dn, 1e-9)
    k_ = int(np.argmin(np.linalg.norm(pts - (C + du * np.linalg.norm(pts - C, axis=1).mean()), axis=1))); bp, btg = BAND[k_]
    off = (q - bp) - btg * np.dot(q - bp, btg); bn = unit(bp - C); along = off - bn * np.dot(off, bn)
    if np.linalg.norm(along) < BW * 0.9:
      rb = np.linalg.norm(bp - C) - 0.002; fall = 1 - max(0.0, np.linalg.norm(along) - BW * 0.55) / (BW * 0.85)
      if dn > rb: hair.V[i_] = C + du * (dn - (dn - rb) * min(1.0, fall)); press += 1
  band.tube(pts, BW / 2, 10, (0.0, 1.0), lambda t, th: 0.8 + 0.2 * math.sin(th), 'band', vrep=7, flat=0.16, up=ups)
  rep['headband'] = {'pressed': press, 'width_m': BW}
# ---- spring chains (loose/curls): the hanging hair rides K bone chains off the Head (hair_cK_J) that the game swings with
# a spring solver (settings in the armature's extras tw_springs, VRM-like: stiffness, drag, gravity, wind; capsule
# colliders on head/neck/chest/shoulders) and springs.py bakes into clips for renders and checks (owner 13 Dec: hair
# must move in the air)
CH = []
SPRINGS = HANGS and os.environ.get('SPRINGS', '1') == '1'
if SPRINGS:
  NJ = 4; K = int(os.environ.get('CHAINS', '10')); exs, hangs = [], []
  for i, (g, l) in enumerate(G):
    n = len(g); h0 = int(HF[i] * (n - 1)); seg = g[h0:]
    if len(seg) >= 3: exs.append(seg[0]); hangs.append(resample(seg, NJ + 1))
  exs = np.array(exs); hangs = np.array(hangs); az = np.arctan2(exs[:, 0], exs[:, 1] - C[1]); order = np.argsort(az)
  for grp in np.array_split(order, K):
    path = hangs[grp].mean(0); path[0] = exs[grp].mean(0)
    path = np.array([path[0]] + [clear(q, 0.008) for q in path[1:]])
    rad = [float(np.median(np.linalg.norm(hangs[grp][:, j] - path[j], axis=1))) for j in range(NJ + 1)]
    CH.append({'path': path, 'rad': rad})
  rep['chains'] = len(CH)
  def chain_weights(V):
    """per vertex: {bone: w} for hanging hair (nearest 2 chains, linear across joints, Head near the roots)"""
    V = np.asarray(V); best = []
    for c, ch in enumerate(CH):
      P_ = ch['path']; dbest = np.full(len(V), 9.0); jb = np.zeros(len(V), int); tb = np.zeros(len(V)); sl = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P_, axis=0), axis=1))]
      for j in range(NJ):
        a, b = P_[j], P_[j + 1]; ab = b - a; t = np.clip(((V - a) @ ab) / (ab @ ab), -0.5 if j == 0 else 0, 1.0); dd = np.linalg.norm(V - (a + t[:, None] * ab), axis=1)
        m = dd < dbest; dbest[m] = dd[m]; jb[m] = j; tb[m] = t[m]
      best.append((dbest, jb, tb, sl[jb] + np.clip(tb, 0, 1) * (sl[jb + 1] - sl[jb]) + np.minimum(tb, 0) * (sl[1] - sl[0])))
    D_ = np.array([b_[0] for b_ in best]); out = []
    for i in range(len(V)):
      o2 = np.argsort(D_[:, i])[:2]; c0 = o2[0]; s_along = best[c0][3][i]; wc = float(np.clip(s_along / 0.05, 0, 1))
      if D_[c0, i] > 0.09 or wc <= 0: out.append(None); continue
      cw = {c0: 1.0}
      if D_[o2[1], i] < 1.6 * D_[c0, i] + 0.01: w0, w1 = 1 / (D_[c0, i] + 0.005) ** 2, 1 / (D_[o2[1], i] + 0.005) ** 2; cw = {c0: w0 / (w0 + w1), o2[1]: w1 / (w0 + w1)}
      w = {'Head': 1 - wc}
      for c, f in cw.items():
        j, t = int(best[c][1][i]), float(np.clip(best[c][2][i], 0, 1))
        if t < 0.5 and j > 0: parts = {j: 0.5 + t, j - 1: 0.5 - t}
        elif t >= 0.5 and j < NJ - 1: parts = {j: 1.5 - t, j + 1: t - 0.5}
        else: parts = {j: 1.0}
        for jj, f2 in parts.items(): nm_ = 'hair_c%d_%d' % (c, jj); w[nm_] = w.get(nm_, 0) + wc * f * f2
      out.append(w)
    return out
# ---- clearance pass (rest pose): no hair vertex inside or touching the body (scalp copies sit 1.2 mm out by design)
NAPE = float(os.environ.get('NAPE', '0.007'))
def push(M, cl):
  moved = 0
  for i, (p, tg) in enumerate(zip(M.V, M.TAG)):
    if tg == 'scalp': continue
    s, loc, nrm = sd(p); c_ = cl
    if cl > 0.001 and p[1] > C[1] and HZ - 0.12 < p[2] < HZ + 0.03: c_ = max(cl, NAPE)   # nape: stand off the neck so a head tipped back can't fold hair into it
    if s >= c_: continue
    q = np.asarray(p, float)
    for _ in range(6):   # in a crease (nape into trapezius) one push along one normal can land inside the other side: settle it
      s, loc, nrm = sd(q)
      if s >= c_ - 1e-4: break
      q = loc + nrm * c_
    if sd(q)[0] < c_ - 5e-4:   # still inside (ear crease, cheek fold): walk out from the head centre until clear
      du = unit(q - C)
      for _ in range(30):
        q = q + du * 0.001
        if sd(q)[0] >= c_: break
    M.V[i] = q; moved += 1
  return moved
rep['pushed'] = push(hair, 0.002) + push(ties, 0.002) + push(beard, 0.0006) + push(band, 0.002)
# ---- objects, material, skin weights
def material(name, tex, alpha):
  mat = bpy.data.materials.new(name); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes['Principled BSDF']
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(tex)
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  nt.links.new(tn.outputs['Color'], mx.inputs['A']); nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
  if alpha:
    rd = nt.nodes.new('ShaderNodeMath'); rd.operation = 'ROUND'; nt.links.new(tn.outputs['Alpha'], rd.inputs[0]); nt.links.new(rd.outputs[0], bs.inputs['Alpha'])
    try: mat.surface_render_method = 'DITHERED'
    except Exception: pass
  bs.inputs['Roughness'].default_value = float(os.environ.get('HAIR_ROUGH', '0.6' if CURLS else '0.5')) if alpha else 0.8; bs.inputs['Specular IOR Level'].default_value = float(os.environ.get('HAIR_SPEC', '0.3' if CURLS else '0.35')) if alpha else 0.2
  mat.use_backface_culling = False; return mat
MAT = material('hair', tex_path, True); MATC = material('hair_tie', cord_path, False)
RISE = float(os.environ.get('RISE', '0.03'))   # hair this far above the head joint starts to ride the neck (head tipped back: Slide clips)
RIDE = {'Head', 'neck_01', 'spine_01', 'spine_02', 'spine_03', 'clavicle_l', 'clavicle_r'}
def make(M, name, mat, bent=True, skin=False, chains=False):
  if not M.F: return None
  CWS = chain_weights([p for p in M.V]) if chains and CH else None
  V = np.array(M.V); me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], M.F); me.update()
  uvl = me.uv_layers.new(name='UVMap')
  for lp in me.loops: uvl.data[lp.index].uv = M.UV[lp.vertex_index]
  ca = me.color_attributes.new('Col', 'BYTE_COLOR', 'POINT')
  for i, c in enumerate(M.COL): ca.data[i].color = (c, c, c, 1.0)
  if bent:
    nr = []
    for p, tg in zip(V, M.TAG):
      if tg in ('braid', 'tie'): nr.append(None); continue
      out = unit(p - C)
      if p[2] < HZ - 0.02 or tg == 'beard': out = unit(0.35 * out + 0.65 * sd(p)[2])
      nr.append(out)
    auto = {i for i, n_ in enumerate(nr) if n_ is None}
    if auto:   # tubes keep their own smooth normals
      me.shade_smooth(); vnr = [tuple(v.normal) for v in me.vertices]; nr = [vnr[i] if n_ is None else n_ for i, n_ in enumerate(nr)]
    me.normals_split_custom_set_from_vertices([tuple(map(float, n_)) for n_ in nr])
  ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); me.materials.append(mat)
  # skin: Head above the head joint (+RISE); below it the nearest body skin's weights take over over 8 cm
  groups = {}
  for i, p in enumerate(V):
    if skin:   # beard sits 0.6 mm off the skin: it takes the skin's own weights at that spot (jaw, throat crease), so it moves as the skin moves
      loc, _, fi, _ = bvh.find_nearest(Vector(p)); vs = polys[fi]; dd = np.linalg.norm(P[vs] - np.array(loc), axis=1); iw = 1 / (dd + 1e-4); iw /= iw.sum(); w = {}
      for j, a_ in zip(vs, iw):
        for gname, gw in VW[j].items(): w[gname] = w.get(gname, 0) + a_ * gw
      w = dict(sorted(w.items(), key=lambda x: -x[1])[:4]); s_ = sum(w.values()) or 1.0
      for gname, gw in w.items():
        if gw / s_ < 0.02: continue
        if gname not in groups: groups[gname] = ob.vertex_groups.new(name=gname)
        groups[gname].add([i], gw / s_, 'REPLACE')
      continue
    if CWS is not None:   # springs: hanging hair on its chains, everything else on the Head (no body ride: the solver collides)
      w = CWS[i] if (CWS[i] is not None and M.TAG[i] == 'card') else {'Head': 1.0}
      for gname, gw in w.items():
        if gw < 0.02: continue
        if gname not in groups: groups[gname] = ob.vertex_groups.new(name=gname)
        groups[gname].add([i], gw / sum(w.values()), 'REPLACE')
      continue
    b = float(np.clip((HZ + RISE - p[2]) / 0.08, 0, 1)) if p[1] > C[1] - 0.04 or p[2] < HZ - 0.03 else 0.0
    w = {'Head': 1 - b}
    if b > 0:
      near = kd.find_n(Vector(p), 4); tot = {}
      for co, j, d in near:
        for gname, gw in VW[j].items():
          if gname in RIDE: tot[gname] = tot.get(gname, 0) + gw / (d + 0.003)   # never the arms: a hank on the shoulder must not follow the upper arm out
      s_ = sum(tot.values()) or 1.0
      if not tot: tot = {'Head': 1.0}
      for gname, gw in tot.items(): w[gname] = w.get(gname, 0) + b * gw / s_
    w = dict(sorted(w.items(), key=lambda x: -x[1])[:4]); s_ = sum(w.values())
    for gname, gw in w.items():
      if gw / s_ < 0.02: continue
      if gname not in groups: groups[gname] = ob.vertex_groups.new(name=gname)
      groups[gname].add([i], gw / s_, 'REPLACE')
  ob.parent = arm; md = ob.modifiers.new('arm', 'ARMATURE'); md.object = arm; return ob
if CH:   # bones: chain J runs from path[J] to path[J+1], parented Head -> J0 -> J1 ...
  bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); Ai = np.array(arm.matrix_world.inverted()); eb_ = arm.data.edit_bones
  def lc(p): return Vector((Ai @ np.r_[p, 1])[:3])
  for c, ch in enumerate(CH):
    par = eb_['Head']
    for j in range(len(ch['path']) - 1):
      e = eb_.new('hair_c%d_%d' % (c, j)); e.head = lc(ch['path'][j]); e.tail = lc(ch['path'][j + 1]); e.parent = par; e.use_connect = j > 0
      e.align_roll(Vector((Ai[:3, :3] @ unit(ch['path'][j] - C)))); e.use_deform = True; par = e
  bpy.ops.object.mode_set(mode='OBJECT')
MATB = None
if band.F:   # printed cotton band: ochre/rust/cream wave print, tiles along the band
  bt = np.zeros((128, 512, 3)); yy_, xx_ = np.mgrid[0:128, 0:512] / np.array([128.0, 512.0])[:, None, None]
  wave = np.sin((xx_ * 6 + 0.15 * np.sin(yy_ * 6.283 * 2)) * 6.283); spot = np.sin(xx_ * 6.283 * 24) * np.sin(yy_ * 6.283 * 3)
  col = np.where(wave[..., None] > 0.35, [0.78, 0.52, 0.12], np.where(wave[..., None] < -0.5, [0.45, 0.16, 0.06], [0.86, 0.78, 0.6]))
  col = np.where((spot[..., None] > 0.85) & (wave[..., None] < 0.35), [0.2, 0.12, 0.08], col)
  bt = col * (0.9 + 0.1 * np.random.default_rng(5).random((128, 512, 1))); band_path = os.path.join(OUT, ID + '_band_tex.png')
  Image.fromarray((bt.clip(0, 1) * 255).astype(np.uint8), 'RGB').save(band_path); MATB = material('hair_band', band_path, False)
objs = [make(hair, ID + '_hair', MAT, chains=bool(CH)), make(ties, ID + '_hair_ties', MATC, bent=False), make(beard, ID + '_beard', MAT, skin=True),
        make(band, ID + '_hairband', MATB, bent=False) if band.F else None]
objs = [o for o in objs if o]
# ---- gates
HV = np.array(hair.V); hbvh = BVHTree.FromPolygons([Vector(p) for p in HV], hair.F)
sp = P[sv[keep(P[sv]) > 0.5]]; hit = 0; th = []; samp = sp[::max(1, len(sp) // 600)]
for p in samp:
  d = Vector(unit(p - C)); far = None; o = Vector(C) + d * (np.linalg.norm(p - C) + 0.0005)
  while True:
    h, _, _, dist = hbvh.ray_cast(o, d, 0.2)
    if h is None: break
    far = h; o = h + d * 0.0003
  if far is not None: hit += 1; th.append((far - Vector(p)).length)
th = np.array(th) if th else np.zeros(1)
fr = np.nonzero((np.abs(roots[:, 0]) < 0.03) & (roots[:, 1] < np.percentile(roots[:, 1], 10)))[0]
deep = [-sd(p)[0] for M in (hair, ties, beard, band) for p, tg in zip(M.V, M.TAG) if tg != 'scalp']
dtag = [(round(-sd(p)[0] * 1000, 1), tg, [round(float(x), 3) for x in p]) for M in (hair, ties, beard, band) for p, tg in zip(M.V, M.TAG) if tg != 'scalp' and -sd(p)[0] > 0.002]
rep['deep_examples'] = sorted(dtag, key=lambda x: -x[0])[:6]; rep['deep_count'] = len(dtag)
rep.update({'cover': round(hit / max(1, len(samp)), 3), 'loft_p50_mm': round(float(np.median(th)) * 1000, 1), 'loft_spread_mm': round(float(np.std(th)) * 1000, 1),
            'hairline_below_top_mm': round(float(top - roots[fr, 2].min()) * 1000, 1) if len(fr) else None,
            'tris': hair.tris() + ties.tris() + band.tris(), 'beard_tris': beard.tris(), 'cards': NC, 'rest_inside_mm': round(max(0.0, max(deep)) * 1000, 2)})
lmin = 8 if STYLE == 'braid' else 12
rep['gates'] = {'cover': rep['cover'] >= 0.95, 'loft': rep['loft_p50_mm'] >= lmin and rep['loft_spread_mm'] >= 2,
                'hairline': rep['hairline_below_top_mm'] is not None and rep['hairline_below_top_mm'] <= 75,
                'budget': rep['tris'] <= (20000 if CURLS else 14000) and rep['beard_tris'] <= 4500, 'clear': rep['rest_inside_mm'] <= 2.0}
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
if CH:   # solver settings for the game (armature node extras) and springs.py; colliders = capsules on body bones, radius
  # = 35th percentile distance of that bone's skin to the bone (inside the surface, so hair at rest touches but isn't pushed)
  cols = []; Aw = np.array(arm.matrix_world)
  for bn_ in ('Head', 'neck_01', 'spine_03', 'spine_02', 'clavicle_l', 'clavicle_r', 'upperarm_l', 'upperarm_r'):
    if bn_ not in arm.data.bones: continue
    bb = arm.data.bones[bn_]; h_ = (Aw @ np.r_[np.array(bb.head_local), 1])[:3]; t_ = (Aw @ np.r_[np.array(bb.tail_local), 1])[:3]
    if bn_.startswith('upperarm'): t_ = h_ + (t_ - h_) * 0.4
    wv = np.array([w.get(bn_, 0) for w in VW]) > 0.5; pts_ = P[wv]
    if len(pts_) < 20: continue
    ab = t_ - h_; tt = np.clip(((pts_ - h_) @ ab) / (ab @ ab), 0, 1); dd = np.linalg.norm(pts_ - (h_ + tt[:, None] * ab), axis=1)
    r_ = float(np.percentile(dd, 35)); HR_ = [max(0.008, min(0.03, r)) for r in np.mean([c['rad'] for c in CH], 0)]
    for ch in CH:   # no chain joint may start inside a collider: the solver would shove the rest pose out (13 Dec: hanks stuck out sideways like wings)
      for j, q in enumerate(ch['path'][1:], 1):
        tq = np.clip(((q - h_) @ ab) / (ab @ ab), 0, 1); r_ = min(r_, float(np.linalg.norm(q - (h_ + tq * ab))) - HR_[j] - 0.002)
    if r_ < 0.02: continue
    cols.append({'bone': bn_, 'head': [round(float(x), 4) for x in h_], 'tail': [round(float(x), 4) for x in t_], 'r': round(r_, 4)})
  arm['tw_springs'] = json.dumps({'version': 1, 'space': 'rest positions in metres, glTF Y-up after export (Blender Z-up here)',
    'stiffness': float(os.environ.get('SPRING_STIFF', '0.55')), 'drag': float(os.environ.get('SPRING_DRAG', '0.22')),
    'gravity': float(os.environ.get('SPRING_GRAV', '0.35')), 'wind_gain': 1.0, 'hit_radius': [round(max(0.008, min(0.03, r)), 4) for r in np.mean([c['rad'] for c in CH], 0)],
    'chains': [['hair_c%d_%d' % (c, j) for j in range(len(ch['path']) - 1)] for c, ch in enumerate(CH)], 'colliders': cols})
  rep['springs'] = {'chains': len(CH), 'bones': sum(len(ch['path']) - 1 for ch in CH), 'colliders': [c['bone'] for c in cols]}
for o in bpy.data.objects: o.select_set(o == arm or o in objs)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_hair_bl.glb'), export_format='GLB', use_selection=True, export_animations=False, export_extras=True)
json.dump(rep, open(os.path.join(OUT, 'hair.json'), 'w'), indent=1)
print('GROOM', ID, rep['verdict'], json.dumps({k: rep[k] for k in ('cover', 'loft_p50_mm', 'loft_spread_mm', 'hairline_below_top_mm', 'tris', 'beard_tris', 'rest_inside_mm', 'pushed')}), rep['gates'])

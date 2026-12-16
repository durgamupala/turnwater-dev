# Hands that read as real hands up close (16 Dec, owner: "fingers, palms, back of hand, wrist all very cm detailed",
# "nails", "some with nail polish"). Close-ups showed soft rubber mittens: no knuckle wrinkles, no palm lines, no
# tendons or veins, and nails only as a faint painted patch. The hand UVs carry 0.75 mm per texel at 2048, too coarse for
# a crease, so this step lifts the skin maps to HAND_TEX (default 4096, 0.37 mm per texel) and paints, from the rig's
# own joints (works on any MakeHuman-UV body: B, D, G, W):
#   fingers  dorsal: concentric wrinkle arcs over the middle and end knuckles, knuckle bumps over the base knuckles;
#            palmar: the double crease under the middle knuckle, single under the end knuckle, the base creases at the
#            web; fingertip pads a little pinker and fuller
#   palm     heart / head / life lines and a faint fate line in the hand's own frame, minor creases (ridged noise)
#   back     extensor tendons from the wrist to each knuckle, a dorsal vein arch with branches, rhombic micro-wrinkles
#   wrist    two or three bracelet creases, strong on the palm side, faint on the back
#   nails    plate with a crisp raised edge and fine lengthwise ridges, cuticle and nail fold, half-moon (thumb most),
#            pink-beige bed, off-white free edge; roughness drops to keratin sheen on the plate
#   polish   per person (cast.json "nails"), fitted to the era: finish "lacquer" (glossy colour, a hair gap at the
#            cuticle, chips at the free edge with wear), "stain" (plant dye, early eras: matte, uneven, grown out from the
#            cuticle by grow_mm, faint stain on the fold skin), "none"
# Height (mm) becomes a tangent-space normal map (made, or blended into the body's own), crease darkening goes into
# the albedo, dry/sheen into the glTF metallicRoughness G channel. Head and the rest of the body are left as they are
# (texels outside the hands are only resampled).
#   blender -b -P hand_real.py -- IN.glb OUT.glb [--cast hybrid/cast.json --id ama] [--nails '{"finish":"lacquer",...}']
#   env HAND_TEX (4096), HAND_AMT (1.0), HAND_NAILS (json, wins over cast)
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]
def opt(k, d):
  if k in A: i = A.index(k); v = A[i + 1]; del A[i:i + 2]; return v
  return d
HERE = os.path.dirname(os.path.abspath(__file__))
CAST = opt('--cast', os.path.join(HERE, 'cast.json')); PID = opt('--id', None); NJ = opt('--nails', os.environ.get('HAND_NAILS'))
AMT = float(opt('--amt', os.environ.get('HAND_AMT', '1.0'))); TEX = int(os.environ.get('HAND_TEX', '4096'))
IN, OUT = A[:2]
nails_cfg = {'finish': 'none'}
if PID and os.path.exists(CAST):
  for c in json.load(open(CAST))['cast']:
    if c['id'] == PID and 'nails' in c: nails_cfg = dict(c['nails'])
if NJ: nails_cfg = json.loads(NJ)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
cands = [o for o in ms if o.find_armature() and any(g.name.startswith('index_') for g in o.vertex_groups)
         and any(m and m.name.lower().startswith('skin') for m in o.data.materials)]   # not hair/cloth (they carry body weights too)
if not cands: print('HAND_REAL', OUT, json.dumps({'skipped': 'no rigged body with finger groups'})); sys.exit(0)
body = max(cands, key=lambda o: len(o.data.vertices)); arm = body.find_armature()
me = body.data; me.calc_loop_triangles(); Bw = body.matrix_world; Mw = arm.matrix_world; BN = arm.data.bones
J = lambda n: np.array((Mw @ BN[n].head_local)[:])
P = np.array([(Bw @ v.co)[:] for v in me.vertices]); NV = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
nv = len(P); names = [g.name for g in body.vertex_groups]
Wt = np.zeros((nv, len(names)), np.float32)
for v in me.vertices:
  for g in v.groups: Wt[v.index, g.group] = g.weight
def wsum(pred): ix = [i for i, n in enumerate(names) if pred(n)]; return Wt[:, ix].sum(1) if ix else np.zeros(nv, np.float32)
DIG = ['thumb', 'index', 'middle', 'ring', 'pinky']
SIDES = [s for s in ('l', 'r') if 'hand_' + s in BN]
# ---- fingertip pads (16 Dec round 3): the MakeHuman tips are low-poly and blunt (facets show at 20 cm). Taubin
# smoothing on the end segment, strongest at the tip, volume kept, plus a slight fullness on the pad side so the tip
# reads round under the nail; same offset on every shape key so face morphs stay intact. HAND_TIPS=0 skips.
TIPS = os.environ.get('HAND_TIPS', '0') not in ('0', '')   # opt-in: 8 Taubin passes made the tips pointed (16 Dec)
if TIPS:
  nbr = [[] for _ in range(nv)]
  for e in me.edges: a_, b_ = e.vertices; nbr[a_].append(b_); nbr[b_].append(a_)
  wt_tip = np.zeros(nv); padv = np.zeros((nv, 3))
  for s in SIDES:
    for d in DIG:
      j3, j4 = '%s_03_%s' % (d, s), '%s_04_leaf_%s' % (d, s)
      if j3 not in BN or j4 not in BN or j3 not in names: continue
      A3, A4 = J(j3), J(j4); ax_ = A4 - A3; L_ = np.linalg.norm(ax_); ax_ /= L_
      g = Wt[:, names.index(j3)]; t = ((P - A3) @ ax_) / L_
      w = np.clip(g, 0, 1) * np.clip((t - 0.25) / 0.45, 0, 1)
      wt_tip = np.maximum(wt_tip, w)
  sel = np.nonzero(wt_tip > 0.02)[0]
  if len(sel):
    Q = P.copy()
    def lap(X, lam):
      Y = X.copy()
      for i in sel:
        nb = nbr[i]
        if nb: Y[i] = X[i] + lam * wt_tip[i] * (X[nb].mean(0) - X[i])
      return Y
    for _ in range(int(os.environ.get('HAND_TIPS_ITERS', '8'))): Q = lap(lap(Q, 0.55), -0.58)
    dQ = Q - P
    Mi = np.array(Bw.inverted().to_3x3())
    dl = dQ @ Mi.T
    keys = me.shape_keys.key_blocks if me.shape_keys else None
    for i in sel:
      me.vertices[i].co += __import__('mathutils').Vector(dl[i])
      if keys:
        for kb in keys: kb.data[i].co += __import__('mathutils').Vector(dl[i])
    me.update(); me.calc_loop_triangles()
    P = np.array([(Bw @ v.co)[:] for v in me.vertices]); NV = np.array([(Bw.to_3x3() @ v.normal).normalized()[:] for v in me.vertices])
    TIPREP = {'verts': int(len(sel)), 'max_move_mm': round(float(np.linalg.norm(dQ, axis=1).max() * 1000), 2)}
  else: TIPREP = {'verts': 0}
# ---- which material carries the hands
hand_any = wsum(lambda n: n.startswith(('hand_',) + tuple(DIG)))
cnt = {}
for p in me.polygons:
  if hand_any[list(p.vertices)].mean() > 0.5: cnt[p.material_index] = cnt.get(p.material_index, 0) + 1
mi = max(cnt, key=cnt.get); mat = me.materials[mi]; nt = mat.node_tree; bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
# ---- per-vertex attributes to rasterise: position, normal, digit weights (5) per side are resolved later by position
Fv = [P, NV] + [wsum(lambda n, d=d: n.startswith(d + '_'))[:, None] for d in DIG] + [wsum(lambda n: n.startswith('hand_'))[:, None]]
Fv = np.concatenate(Fv, 1).astype(np.float64); K = Fv.shape[1]
wrist = {s: J('hand_' + s) for s in SIDES}
near = np.zeros(nv, bool)
for s in SIDES: near |= np.linalg.norm(P - wrist[s], axis=1) < 0.075
selv = (hand_any > 0.02) | near
uvl = me.uv_layers.active.data; S = TEX
acc = np.zeros((S, S, K), np.float32); cov = np.zeros((S, S), bool)
for t in me.loop_triangles:
  if t.material_index != mi: continue
  vi = list(t.vertices)
  if not selv[vi].any(): continue
  uv = np.array([uvl[l].uv[:] for l in t.loops]) * S
  x0, y0 = np.floor(uv.min(0)).astype(int); x1, y1 = np.ceil(uv.max(0)).astype(int)
  x0, y0 = max(x0, 0), max(y0, 0); x1, y1 = min(x1, S - 1), min(y1, S - 1)
  if x1 < x0 or y1 < y0: continue
  xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
  a, b, c = uv; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
  if abs(den) < 1e-12: continue
  l0 = ((b[1] - c[1]) * (xs - c[0]) + (c[0] - b[0]) * (ys - c[1])) / den; l1 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / den; l2 = 1 - l0 - l1
  m = (l0 >= -0.01) & (l1 >= -0.01) & (l2 >= -0.01)
  if not m.any(): continue
  val = l0[m, None] * Fv[vi[0]] + l1[m, None] * Fv[vi[1]] + l2[m, None] * Fv[vi[2]]
  yy = (ys[m] - 0.5).astype(int); xx = (xs[m] - 0.5).astype(int); acc[yy, xx] = val; cov[yy, xx] = True
yy, xx = np.nonzero(cov); T = acc[yy, xx].astype(np.float64); npx = len(yy)
p = T[:, 0:3]; n = T[:, 3:6]; n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
dw = T[:, 6:11]; hw = T[:, 11]
# texel size (mm per texel) from the rasterised positions
mmpp = np.full(npx, 0.4)
pg = np.full((S, S, 3), np.nan, np.float32); pg[yy, xx] = p
dx = np.linalg.norm(pg[yy, np.minimum(xx + 1, S - 1)] - pg[yy, xx], axis=1); dy = np.linalg.norm(pg[np.minimum(yy + 1, S - 1), xx] - pg[yy, xx], axis=1)
dd = np.nanmean(np.stack([dx, dy], 1), 1) * 1000; ok = np.isfinite(dd) & (dd > 0.05) & (dd < 3); mmpp[ok] = dd[ok]
mm_med = float(np.median(mmpp))
# ---- noise in texel space (UV islands of the hand are near-isometric)
rng = np.random.default_rng(int(os.environ.get('HAND_SEED', '7')))
_f = np.fft.fftfreq(S)
def noise(sig_mm, seed):
  r = np.random.default_rng(seed); s = sig_mm / mm_med
  g = np.exp(-2 * (np.pi * s) ** 2 * (_f[:, None] ** 2 + _f[None, :] ** 2)); z = np.real(np.fft.ifft2(np.fft.fft2(r.standard_normal((S, S)).astype(np.float32)) * g))
  z = z[yy, xx]; return z / (z.std() + 1e-9)
n1, n3, n8, n20 = noise(0.6, 1), noise(2.0, 2), noise(5, 3), noise(14, 4)
nA, nB = noise(1.2, 5), noise(0.9, 6)
def sstep(e0, e1, x): t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def unit(v): return v / max(np.linalg.norm(v), 1e-12)
H = np.zeros(npx); DK = np.zeros(npx); RO = np.zeros(npx); PINK = np.zeros(npx)   # height mm, darkening, roughness delta, pink
NAIL = np.zeros(npx); NAILC = np.zeros(npx); LUN = np.zeros(npx); FREE = np.zeros(npx); FOLD = np.zeros(npx); NAILA = np.zeros(npx)
def crease(u, u0, w, depth, dark):   # a valley with slightly lifted shoulders, returns weight
  g = np.exp(-((u - u0) / w) ** 2); sh = np.exp(-((np.abs(u - u0) - 1.6 * w) / (0.8 * w)) ** 2)
  return g, -depth * g + 0.25 * depth * sh, dark * g
def seg_dist(q, a, b):
  ab = b - a; t = np.clip(((q - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(q - (a + np.outer(t, ab)), axis=1), t
def poly_dist(q2, pts):
  d = np.full(len(q2), 1e9); tt = np.zeros(len(q2)); L = 0; tot = sum(np.linalg.norm(np.subtract(pts[i + 1], pts[i])) for i in range(len(pts) - 1))
  for i in range(len(pts) - 1):
    a, b = np.array(pts[i], float), np.array(pts[i + 1], float); ab = b - a; l = np.linalg.norm(ab)
    t = np.clip(((q2 - a) @ ab) / (ab @ ab), 0, 1); di = np.linalg.norm(q2 - (a + np.outer(t, ab)), axis=1)
    m = di < d; d[m] = di[m]; tt[m] = (L + t[m] * l) / tot; L += l
  return d, tt
# nail mask (MH UV) to find each digit's dorsal side, the thumb's included
nmask = None
try:
  from PIL import Image
  nmask = np.asarray(Image.open(os.path.join(HERE, '..', 'param', 'nail_uvmask.png')).convert('L').resize((S, S), Image.BILINEAR))[::-1][yy, xx] / 255.0
except Exception as e: print('HAND_REAL no nail mask', e)
NP = {}
rep = {'tips': TIPREP if TIPS else 'off', 'texels': npx, 'mm_per_texel': round(mm_med, 3), 'tex': S, 'nails': nails_cfg, 'sides': SIDES}
for s in SIDES:
  W0 = wrist[s]; side = np.linalg.norm(p - W0, axis=1) < 0.30
  hx = unit(J('middle_01_' + s) - W0); Lh = np.linalg.norm(J('middle_01_' + s) - W0)
  yv = J('pinky_01_' + s) - J('index_01_' + s); yv = unit(yv - (yv @ hx) * hx); Wd = (J('pinky_01_' + s) - J('index_01_' + s)) @ yv
  # dorsal: mean normal of nail texels on the four fingers, else cross product sign by palm-down rest
  Dn = {}
  for di, d in enumerate(DIG):
    a3, a4 = J('%s_03_%s' % (d, s)), J('%s_04_leaf_%s' % (d, s)); dist, _ = seg_dist(p, a3, a4)
    m = side & (dist < 0.012) & (dw[:, di] > 0.4)
    if nmask is not None: mm_ = m & (nmask > 0.5)
    else: mm_ = m & False
    ax = unit(a4 - a3)
    if mm_.sum() > 20: v = n[mm_].mean(0); v = unit(v - (v @ ax) * ax); Dn[d] = v
  fv = [Dn[d] for d in ('index', 'middle', 'ring', 'pinky') if d in Dn]
  Dh = unit(np.mean(fv, 0)) if fv else unit(np.cross(hx, yv))
  Dh = unit(Dh - (Dh @ hx) * hx)
  for d in DIG: Dn.setdefault(d, Dh)
  rep['dorsal_' + s] = {d: [round(x, 2) for x in Dn[d]] for d in DIG}
  # ---------- hand plate: palm + back + wrist
  q = p - W0; xn = (q @ hx) / Lh; yn = ((p - J('index_01_' + s)) @ yv) / Wd
  xm, ym = (q @ hx) * 1000, ((p - J('index_01_' + s)) @ yv) * 1000                 # mm in the hand frame
  facing = n @ Dh                                                                   # +1 back of hand, -1 palm
  digit = dw.max(1); onhand = side & (xn > -0.25) & (xn < 1.08) & (digit < 0.55)
  palm = onhand & (facing < -0.15); back = onhand & (facing > 0.15)
  pw = sstep(-0.15, -0.55, facing); bw = sstep(0.15, 0.55, facing)
  q2 = np.stack([yn, xn], 1)
  lines = [('heart', [(1.08, 0.70), (0.82, 0.73), (0.58, 0.79), (0.38, 0.87), (0.24, 0.96)], 0.34, 0.30),
           ('head', [(-0.06, 0.80), (0.18, 0.72), (0.45, 0.63), (0.72, 0.56), (0.86, 0.52)], 0.32, 0.28),
           ('life', [(-0.06, 0.80), (0.06, 0.66), (0.13, 0.50), (0.17, 0.33), (0.17, 0.16), (0.14, 0.02)], 0.36, 0.30),
           ('fate', [(0.50, 0.04), (0.49, 0.30), (0.47, 0.55)], 0.12, 0.10)]
  for nm_, pts, dep, dk in lines:
    dist, tt = poly_dist(q2, pts); dmm = dist * (Lh * 1000)                         # normalised -> ~mm (x scale)
    fade = sstep(0.0, 0.12, tt) * sstep(1.0, 0.85, tt) * np.clip(0.85 + 0.15 * n8, 0.6, 1)
    wv = 0.50 + 0.10 * n3
    g, h, k = crease(dmm + 0.12 * n3, 0, wv, dep, dk * 1.3)
    w = fade * pw * palm; H += AMT * w * h; DK += AMT * w * k
  # minor palm creases: ridged noise, faint
  rid = np.clip(1 - np.abs(nA) / 0.35, 0, 1) ** 3
  H += AMT * palm * pw * (-0.06 * rid); DK += AMT * palm * pw * 0.08 * rid
  # thenar / hypothenar fullness and palm tint, palm roughness (dry)
  H += AMT * palm * pw * 0.25 * np.exp(-(((yn + 0.02) / 0.22) ** 2 + ((xn - 0.32) / 0.30) ** 2))
  RO += AMT * pw * onhand * 0.06
  # wrist bracelets (palm strong, back faint)
  wr = side & (xn > -0.30) & (xn < 0.12) & (digit < 0.3)
  for k_, x0 in enumerate((-0.035, -0.085, -0.15)):
    g, h, k = crease(xm + 0.35 * n3, x0 * Lh * 1000, 0.40 + 0.1 * n8, 0.30 if k_ < 2 else 0.16, 0.25 if k_ < 2 else 0.12)
    w = wr * (0.35 + 0.65 * sstep(0.2, -0.5, facing)) * (0.7 + 0.3 * n8); H += AMT * w * h; DK += AMT * w * k
  # back: extensor tendons wrist -> each base knuckle, knuckle bumps, vein arch
  for d in ('index', 'middle', 'ring', 'pinky'):
    K0 = J('%s_01_%s' % (d, s)); st = W0 + hx * 0.18 * Lh + (K0 - J('middle_01_' + s)) * 0.35
    dist, t = seg_dist(p, st, K0); w = back * bw * sstep(0.0, 0.25, t) * sstep(1.02, 0.85, t)
    H += AMT * w * 0.45 * np.exp(-(dist * 1000 / 2.6) ** 2)
    kb = np.linalg.norm(p - (K0 + Dh * 0.004), axis=1) * 1000
    H += AMT * side * bw * 0.9 * np.exp(-(kb / 6.5) ** 2); DK += AMT * side * bw * 0.10 * np.exp(-(kb / 7) ** 2)
  vr = np.random.default_rng(31 if s == 'l' else 32)
  arch = [(vr.uniform(-0.05, 0.05) + y, 0.52 + 0.06 * math.sin(y * 3.1) + vr.uniform(-0.03, 0.03)) for y in np.linspace(-0.1, 1.05, 7)]
  veins = [arch]
  for y0 in (0.12, 0.55, 0.92):
    pts = [(y0 + vr.uniform(-0.05, 0.05), -0.25)]
    for xx_ in (0.05, 0.25, 0.45):
      pts.append((pts[-1][0] + vr.uniform(-0.09, 0.09), xx_))
    pts.append((min(max(pts[-1][0], 0), 1), 0.55)); veins.append(pts)
  for pts in veins:
    dist, tt = poly_dist(q2, pts); dmm = dist * Lh * 1000
    w = side & (facing > 0.1) & (digit < 0.6) & (xn < 0.75); w = w * bw * (0.6 + 0.4 * np.clip(n8 + 0.5, 0, 1))
    H += AMT * w * 0.30 * np.exp(-(dmm / 2.2) ** 2)
  # rhombic micro-wrinkles on the back of the hand
  for ang, sp in ((0.62, 0.95), (-0.55, 1.10)):
    u = (xm * math.cos(ang) + ym * math.sin(ang)) / sp + 0.35 * nB
    rr = np.clip(1 - np.abs(np.sin(np.pi * u)) / 0.22, 0, 1)
    H += AMT * back * bw * (-0.025) * rr * (0.6 + 0.4 * n3)
  # ---------- digits
  for di, d in enumerate(DIG):
    Js = [J('%s_0%d_%s' % (d, k, s)) for k in (1, 2, 3)] + [J('%s_04_leaf_%s' % (d, s))]
    own = side & (dw[:, di] > 0.25)
    if d == 'thumb': own = side & (dw[:, di] > 0.35)
    D0 = Dn[d]
    # chain coordinate: nearest segment
    best = np.full(npx, 1e9); seg = np.full(npx, -1); tpar = np.zeros(npx)
    for k in range(3):
      dist, t = seg_dist(p, Js[k], Js[k + 1]); m = dist < best; best[m] = dist[m]; seg[m] = k; tpar[m] = t[m]
    own &= best < 0.016
    if not own.any(): continue
    def frame(k):
      ax = unit(Js[k + 1] - Js[k]); Dk = unit(D0 - (D0 @ ax) * ax); return ax, Dk, np.cross(ax, Dk)
    a_mm = np.zeros(npx); th = np.zeros(npx); rad = np.zeros(npx)
    for k in range(3):
      m = own & (seg == k)
      if not m.any(): continue
      ax, Dk, Lk = frame(k); qq = p[m] - Js[k]; along = qq @ ax; rr_ = qq - np.outer(along, ax)
      # angle around the finger from the surface normal (the game rig's finger bones do not run through the middle of
      # the finger, so a radial vector from the bone reads every texel as palm side); radius from the lateral extent
      nn_ = n[m] - np.outer(n[m] @ ax, ax); a_mm[m] = along * 1000; th[m] = np.arctan2(nn_ @ Lk, nn_ @ Dk)
      lat = rr_ @ Lk; rad[m] = max(3.5, (np.percentile(lat, 95) - np.percentile(lat, 5)) * 500)
    seglen = [np.linalg.norm(Js[k + 1] - Js[k]) * 1000 for k in range(3)]
    dors = np.cos(th); arc = th * np.maximum(rad, 4)                                # arc mm around the finger from the dorsal line
    dorsw = sstep(0.15, 0.6, dors); palw = sstep(-0.15, -0.6, dors)
    # joint coordinate (mm from the joint) for joints 1 (PIP / thumb MCP) and 2 (DIP / thumb IP), from both sides
    for jk, (nl, sp, env, dep, dk, pal) in ((1, (6 if d != 'thumb' else 5, 1.05, 5.0, 0.16, 0.30, [(-0.6, 0.30), (1.2, 0.26)])),
                                          (2, (4, 0.85, 3.4, 0.12, 0.24, [(-0.3, 0.28)]))):
      m = own & ((seg == jk) | (seg == jk - 1))
      aj = np.where(seg == jk, a_mm, a_mm - seglen[jk - 1])                         # mm past joint jk
      # dorsal concentric arcs: lines bend toward the fingertip at the sides
      u = aj - (arc ** 2) / 14.0 + 0.30 * n1
      envw = np.exp(-(aj / env) ** 2) * dorsw * m
      for li in range(nl):
        u0 = (li - (nl - 1) / 2) * sp * (1 + 0.08 * math.sin(li * 2.3 + di))
        amp = 1 - 0.55 * abs(li - (nl - 1) / 2) / max(1, (nl - 1) / 2)
        g, h, k_ = crease(u, u0, 0.30 + 0.05 * np.abs(n3), dep * amp * 1.4, dk * amp * 1.6)
        H += AMT * envw * h; DK += AMT * envw * k_
      DK += AMT * m * dorsw * 0.10 * np.exp(-(aj / (env * 0.9)) ** 2)               # knuckle skin darker (on deep skin)
      RO += AMT * m * dorsw * 0.08 * np.exp(-(aj / env) ** 2)
      # palm-side flexion creases: straight across, sharp
      for off, dpt in pal:
        g, h, k_ = crease(aj + 0.15 * n1, off, 0.26, dpt, 0.38)
        w = m * palw * sstep(1.25, 0.9, np.abs(np.pi - np.abs(th))) ; H += AMT * w * h; DK += AMT * w * k_
    # base creases at the web (palmar digital), on segment 0
    m0 = own & (seg == 0)
    if d != 'thumb':
      for off, dpt in ((0.42, 0.30), (0.48, 0.20)):
        g, h, k_ = crease(a_mm + 0.25 * n1, off * seglen[0], 0.30, dpt, 0.34); w = m0 * palw; H += AMT * w * h; DK += AMT * w * k_
    # knuckle bumps on joints 1-2 dorsal, pads on the palm side of each segment
    for jk in (1, 2):
      aj = np.where(seg == jk, a_mm, a_mm - seglen[jk - 1]); m = own & ((seg == jk) | (seg == jk - 1))
      H += AMT * m * dorsw * 0.35 * np.exp(-(aj / 3.5) ** 2)
    for k in range(3):
      m = own & (seg == k); c_ = seglen[k] * (0.55 if k < 2 else 0.45)
      H += AMT * m * palw * 0.30 * np.exp(-((a_mm - c_) / (0.32 * seglen[k])) ** 2)
    mt = own & (seg == 2); PINK += AMT * mt * palw * sstep(0.2, 0.8, a_mm / seglen[2]) * 0.6
    # fingerprint whorls only where the texel can hold them (ridge 0.45 mm needs <= 0.2 mm texels)
    if mm_med <= 0.2:
      rr2 = np.sqrt((a_mm - 0.6 * seglen[2]) ** 2 + (arc * 1.2) ** 2)
      H += AMT * mt * palw * (-0.02) * np.clip(1 - np.abs(np.sin(np.pi * rr2 / 0.45)) / 0.3, 0, 1)
    # ---------- nail on the end segment
    m2 = own & (seg == 2)
    L2 = seglen[2]
    if nmask is not None and (m2 & (nmask > 0.5)).sum() > 10:
      mm_ = m2 & (nmask > 0.5)
      ac = float(np.percentile(a_mm[mm_], 6)); atip = float(np.percentile(a_mm[mm_], 99)); thw = float(np.percentile(np.abs(th[mm_]), 92))
    else:
      ac, atip, thw = 0.42 * L2, 1.02 * L2, 0.85
    # real plates are longer than wide (refs: index ~11 x 9 mm): start the cuticle ~2 mm before the painted mask,
    # keep the plate on the top ~100 deg of the finger
    ac = ac - 3.5; ac = min(ac, atip - 9.5); atip = max(atip, ac + 8)
    if d == 'thumb': ac = min(ac, atip - 9)
    thw = float(np.clip(thw * 0.85, 0.62, 0.90))
    s_mm = th * np.maximum(rad, 4); wn = thw * np.maximum(rad, 4)
    Rc = max(float(np.median(wn[m2])) if m2.any() else 5.0, 4.0)
    a_edge = ac + (s_mm ** 2) / (2 * Rc * 1.5)                                     # cuticle arc, U open to the tip
    inside_lat = sstep(thw + 0.04, thw - 0.10, np.abs(th))
    inside_prox = sstep(-0.15, 0.35, a_mm - a_edge)
    plate = m2 * inside_lat * inside_prox
    tip_end = atip + 2.0                                                            # plate runs over the tip curve
    plate *= sstep(tip_end + 0.6, tip_end - 0.2, a_mm)
    fwd = np.zeros(npx); fwd[m2] = n[m2] @ unit(Js[3] - Js[2]); plate *= sstep(0.75, 0.45, fwd)   # stop where the tip turns down (no plate on the end face)
    NAIL = np.maximum(NAIL, plate)
    # height: plate raised, crisp edges, lateral fold ridge, fine lengthwise ridges
    H += AMT * (0.16 * plate + 0.012 * plate * np.sin(2 * np.pi * s_mm / 0.55 + 2 * nB))
    fold_lat = m2 * sstep(thw + 0.30, thw + 0.05, np.abs(th)) * (1 - inside_lat) * inside_prox
    fold_prox = m2 * inside_lat * sstep(-1.6, -0.2, a_mm - a_edge) * (1 - inside_prox)
    FOLD = np.maximum(FOLD, np.clip(fold_lat + fold_prox, 0, 1))
    H += AMT * 0.10 * (fold_lat + fold_prox)
    # eponychium shadow line right at the cuticle, cuticle band (dry, lighter on deep skin)
    g = np.exp(-((a_mm - a_edge + 0.05) / 0.22) ** 2) * m2 * inside_lat
    DK += AMT * 0.45 * g; H += AMT * -0.10 * g
    # half-moon: thumb clear, index some, others little
    lr = {'thumb': 2.8, 'index': 2.0, 'middle': 1.8, 'ring': 1.3, 'pinky': 0.8}[d]
    lun = plate * sstep(lr + 0.3, lr - 0.3, a_mm - a_edge + 0.6 * (s_mm / np.maximum(wn, 1)) ** 2 * lr)
    LUN = np.maximum(LUN, lun)
    fe = plate * sstep(atip - 1.0, atip + 0.6, a_mm)                                  # free edge past the fingertip
    FREE = np.maximum(FREE, fe)
    NAILA = np.maximum(NAILA, np.clip((a_mm - a_edge) / max(atip - ac, 1), 0, 1.2) * (plate > 0.01))
    # true centre line of the end segment (the bone runs off-centre): mean texel position per 1 mm of length
    cb_, ca_ = [], []
    for b_ in np.arange(0.5, L2 + 6, 1.0):
      mm2 = m2 & (np.abs(a_mm - b_) < 0.8)
      if mm2.sum() > 25: ca_.append(b_); cb_.append(p[mm2].mean(0))
    NP[(s, d)] = dict(Js=Js, D0=D0, ac=ac, atip=atip, thw=thw, lr=lr, ca=np.array(ca_), cc=np.array(cb_))
    rep.setdefault('nail_' + s, {})[d] = {'cuticle_mm': round(ac, 1), 'tip_mm': round(atip, 1), 'end_seg_mm': round(L2, 1), 'half_width_rad': round(thw, 2)}
H = np.clip(H, -0.6, 1.2)
# ---- write maps at TEX
from PIL import Image
def linked_img(sock):
  if not sock.is_linked: return None, None
  nd = sock.links[0].from_node
  while nd.type != 'TEX_IMAGE' and nd.inputs and any(i.is_linked for i in nd.inputs): nd = next(i for i in nd.inputs if i.is_linked).links[0].from_node
  return (nd, nd.image) if nd.type == 'TEX_IMAGE' else (None, None)
def img_arr(im):
  a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a); return a.reshape(im.size[1], im.size[0], 4)
def resize(arr, R):
  if arr.shape[0] == R: return arr
  return np.stack([np.asarray(Image.fromarray(arr[..., k]).resize((R, R), Image.BICUBIC)) for k in range(arr.shape[-1])], -1).astype(np.float32)
def new_img(name, arr, noncolor):
  im = bpy.data.images.new(name, arr.shape[1], arr.shape[0], alpha=True)
  if noncolor: im.colorspace_settings.name = 'Non-Color'
  im.pixels.foreach_set(np.ascontiguousarray(arr, np.float32).ravel()); im.pack(); return im
# albedo
an, aim = linked_img(bs.inputs['Base Color'])
if aim is None:
  c = np.array(bs.inputs['Base Color'].default_value[:3]); c = np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)
  Al = np.ones((S, S, 4), np.float32); Al[..., :3] = c; an = nt.nodes.new('ShaderNodeTexImage'); nt.links.new(an.outputs['Color'], bs.inputs['Base Color'])
else: Al = resize(img_arr(aim), S)
rgb = Al[yy, xx, :3].astype(np.float64); lin = rgb ** 2.2
Lm = float(np.median(rgb @ [0.2126, 0.7152, 0.0722])); deep = float(np.clip((0.55 - Lm) / 0.25, 0, 1))
# creases: darker and a touch warmer on deep skin, redder on fair skin
crease_mul = deep * np.array((0.62, 0.56, 0.54)) + (1 - deep) * np.array((0.80, 0.66, 0.64))
dk = np.clip(DK, 0, 1)[:, None]; lin = lin * (1 - dk + dk * crease_mul)
# fingertip pads warmer / pinker
pk = np.clip(PINK, 0, 1)[:, None] * (0.25 + 0.25 * deep); lin = lin * (1 - pk) + pk * (lin * 0.5 + 0.5 * np.array((0.42, 0.22, 0.17)) * (0.6 + 0.8 * (1 - deep)))
# old nails.py footprint (painted into the body albedo earlier in run.sh): where it lies outside the new plate, put
# back the skin around it (normalised blur of the texels outside the old mask)
if nmask is not None:
  old = np.clip((nmask - 0.02) / 0.3, 0, 1) * (1 - np.clip(NAIL * 2, 0, 1))
  if (old > 0.05).any():
    keep_ = (nmask < 0.02).astype(np.float32)
    g1 = np.zeros((S, S, 3), np.float32); g1[yy, xx] = lin * keep_[:, None]; c1 = np.zeros((S, S), np.float32); c1[yy, xx] = keep_
    sig = 2.5 / mm_med; gk = np.exp(-2 * (np.pi * sig) ** 2 * (_f[:, None] ** 2 + _f[None, :] ** 2))
    bl_ = lambda x: np.real(np.fft.ifft2(np.fft.fft2(x) * gk)).astype(np.float32)
    cb = bl_(c1)[yy, xx]; fill = np.stack([bl_(g1[..., k])[yy, xx] for k in range(3)], 1) / np.maximum(cb, 1e-4)[:, None]
    ok_ = (cb > 0.05)[:, None] * old[:, None]; lin = lin * (1 - ok_) + fill * ok_
    rep['old_nail_footprint_texels'] = int((old > 0.5).sum())
# nails: bed = translucent keratin over pink, lighter than the skin around it (most on deep skin)
skin_lum = lin @ [0.2126, 0.7152, 0.0722]
bed = np.array((0.34, 0.17, 0.145)) * (0.8 + 0.4 * (1 - deep)) + 0.30 * lin   # pink-brown bed (16 Dec: 0.50 read chalky)
bed = bed * (1 + 0.03 * n3[:, None])
lunc = np.array((0.45, 0.36, 0.33)) * (0.8 + 0.2 * (1 - deep))
freec = np.array((0.55, 0.50, 0.42))
nl_ = np.clip(NAIL, 0, 1)[:, None]; lu = np.clip(LUN, 0, 1)[:, None]; fr = np.clip(FREE, 0, 1)[:, None]
nail_rgb = bed * (1 - lu) + lunc * lu
nail_rgb = nail_rgb * (1 - fr) + freec * fr
# onychodermal band: thin pink-white line just before the free edge
band = np.exp(-((FREE - 0.15) / 0.10) ** 2)[:, None] * nl_ * 0.5; nail_rgb = nail_rgb * (1 - band) + np.array((0.62, 0.45, 0.40)) * band
fo = np.clip(FOLD, 0, 1)[:, None]
lin = lin * (1 - fo * (0.18 * deep)) + fo * 0.0
# cuticle/fold skin on deep skin a bit greyer-lighter (dry)
lin = lin * (1 - 0.10 * fo)   # fold skin a shade darker (16 Dec: a lighter fold read as pale blotches beside the plate)
# polish / stain
PLATES = os.environ.get('HAND_PLATES', '1') != '0'
fin_mesh = nails_cfg.get('finish', 'none')
fin = nails_cfg.get('finish', 'none')
if PLATES and fin == 'lacquer': fin = 'none'   # lacquer lives on the plate meshes (16 Dec: painted lacquer smeared at the edges)
prgb = None; wear = float(nails_cfg.get('wear', 0.1)); grow = float(nails_cfg.get('grow_mm', 0.0))
cover = np.zeros(npx)
if fin in ('lacquer', 'stain'):
  prgb = (np.array([float(x) for x in str(nails_cfg.get('rgb', '120,30,45' if fin == 'lacquer' else '150,62,30')).split(',')]) / 255) ** 2.2
  # coverage: from a hair past the cuticle (lacquer) or grown out (stain / old lacquer) to the tip; chips at the free edge
  gap = 0.25 + grow
  cover = NAIL * sstep(gap * 0.06, gap * 0.06 + 0.05, NAILA)   # NAILA is a 0..1 fraction of plate length
  chip = (FREE > 0.3) & (n1 + 0.6 * n3 > 2.6 - 2.2 * wear)
  cover = cover * (1 - chip)
  if fin == 'stain':   # uneven dye, darker where it soaked in, also a faint stain on the fold skin
    var = 1 + 0.18 * n3 + 0.10 * n1; c_ = prgb[None, :] * var[:, None]
    nail_rgb = nail_rgb * (1 - 0.8 * cover[:, None]) + 0.8 * cover[:, None] * c_
    fs = fo * 0.35 * (1 - deep * 0.6); lin = lin * (1 - fs) + fs * (lin * prgb / max(prgb.mean(), 1e-3) * 0.9)
  else:
    c_ = prgb[None, :] * (1 + 0.03 * n8[:, None]); nail_rgb = nail_rgb * (1 - cover[:, None]) + cover[:, None] * c_
if PLATES: nail_rgb = lin * np.array((0.92, 0.86, 0.84))   # under the plate mesh: only a shade, so no pale rim shows past its edge
lin = lin * (1 - nl_) + nail_rgb * nl_
rgb = np.clip(lin, 0, 1) ** (1 / 2.2)
Al[yy, xx, :3] = rgb.astype(np.float32)
aimN = new_img('hand_real_albedo', Al, False); an.image = aimN
# roughness (glTF MR: G roughness, B metallic)
rn, rim = linked_img(bs.inputs['Roughness'])
if rim is None:
  MR = np.ones((S, S, 4), np.float32); MR[..., 1] = float(bs.inputs['Roughness'].default_value); MR[..., 2] = float(bs.inputs['Metallic'].default_value)
  rn = nt.nodes.new('ShaderNodeTexImage'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(rn.outputs['Color'], sp.inputs[0])
  nt.links.new(sp.outputs['Green'], bs.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], bs.inputs['Metallic'])
else: MR = resize(img_arr(rim), S)
g = MR[yy, xx, 1].astype(np.float64) + RO + 0.10 * np.clip(-H, 0, 1)
nail_r = 0.24 + 0.05 * n3; nail_r = np.where(FREE > 0.5, 0.36, nail_r)
if fin == 'lacquer': nail_r = nail_r * (1 - cover) + cover * (0.07 + 0.02 * np.abs(n8))
if fin == 'stain': nail_r = nail_r * (1 - cover) + cover * 0.34
g = g * (1 - NAIL) + nail_r * NAIL
g = g * (1 - FOLD) + FOLD * np.maximum(g, 0.62)
MR[yy, xx, 1] = np.clip(g, 0.05, 0.95); MR[yy, xx, 2] = 0
rimN = new_img('hand_real_mr', MR, True); rn.image = rimN
# normal map from the height (mm) and the texel size
Hg = np.zeros((S, S), np.float32); Hg[yy, xx] = H
cg = np.zeros((S, S), np.float32); cg[yy, xx] = 1
for _ in range(3):   # push heights a few texels past island edges (central differences at seams)
  z = cg == 0; sa = sum(np.roll(Hg * cg, sh, ax) for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1))); sc_ = sum(np.roll(cg, sh, ax) for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)))
  f_ = z & (sc_ > 0); Hg[f_] = sa[f_] / sc_[f_]; cg[f_] = 1
hx_ = (np.roll(Hg, -1, 1) - np.roll(Hg, 1, 1))[yy, xx] / (2 * mmpp); hy_ = (np.roll(Hg, -1, 0) - np.roll(Hg, 1, 0))[yy, xx] / (2 * mmpp)
STR = float(os.environ.get('HAND_NSTR', '1.0'))
dn = np.stack([-hx_ * STR, -hy_ * STR, np.ones(npx)], 1); dn /= np.linalg.norm(dn, axis=1, keepdims=True)
nn_node = next((l.from_node for l in bs.inputs['Normal'].links), None) if bs.inputs['Normal'].is_linked else None
base_im = None
if nn_node is not None and nn_node.type == 'NORMAL_MAP' and nn_node.inputs['Color'].is_linked:
  tn = nn_node.inputs['Color'].links[0].from_node
  if tn.type == 'TEX_IMAGE': base_im = tn.image
if base_im is not None:
  NM = resize(img_arr(base_im), S); b = NM[yy, xx, :3].astype(np.float64) * 2 - 1
  c = np.stack([b[:, 0] + dn[:, 0], b[:, 1] + dn[:, 1], b[:, 2] * dn[:, 2]], 1); c /= np.linalg.norm(c, axis=1, keepdims=True)
  NM[yy, xx, :3] = (c * 0.5 + 0.5).astype(np.float32); tn.image = new_img('hand_real_normal', NM, True)
else:
  NM = np.zeros((S, S, 4), np.float32); NM[..., 0] = 0.5; NM[..., 1] = 0.5; NM[..., 2] = 1; NM[..., 3] = 1
  NM[yy, xx, :3] = (dn * 0.5 + 0.5).astype(np.float32)
  tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = new_img('hand_real_normal', NM, True)
  nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
rep.update({'skin_luma': round(Lm, 3), 'deep': round(deep, 2), 'nail_texels': int((NAIL > 0.5).sum()), 'polish_texels': int((cover > 0.5).sum()),
            'crease_texels': int((DK > 0.15).sum()), 'height_mm_range': [round(float(H.min()), 2), round(float(H.max()), 2)]})
if os.environ.get('HAND_DEBUG'):
  dbg = np.zeros((S, S, 3), np.uint8); dbg[yy, xx, 0] = np.clip(NAIL * 255, 0, 255); dbg[yy, xx, 1] = np.clip((H + 0.6) / 1.8 * 255, 0, 255); dbg[yy, xx, 2] = np.clip(DK * 255, 0, 255)
  Image.fromarray(dbg[::-1]).save(os.environ['HAND_DEBUG'])
# ---- nail plates as real geometry (16 Dec round 2: painted plates sat on the blunt low-poly tip and read short and
# round). One thin skinned shell per finger and thumb, laid on the end segment's dorsal skin by ray casts, a free edge
# past the fingertip (nails length_mm, default 1.5), the proximal rim tucked under the cuticle fold, rounded free edge,
# lengthwise ridges in its normal map. Rigid on the end bone. Its own material: natural keratin, lacquer or dye.
if PLATES and NP:
  import bmesh
  from mathutils import Vector
  from mathutils.bvhtree import BVHTree
  dg = bpy.context.evaluated_depsgraph_get()
  bm0 = bmesh.new(); bm0.from_mesh(me); bm0.transform(Bw); bvh = BVHTree.FromBMesh(bm0)
  FREE_MM = float(nails_cfg.get('length_mm', 1.5)); TH = 0.00045
  NU, NV_ = 18, 13; verts = []; faces = []; uvs = []; groups = []
  for (s, d), q in NP.items():
    Js = q['Js']; ax = unit(Js[3] - Js[2]); Dk = unit(q['D0'] - (q['D0'] @ ax) * ax); Lk = np.cross(ax, Dk)
    ac, thw = q['ac'], float(os.environ.get('HAND_PLATE_HALF', '1.2'))   # ray angle from the finger centre (fingers are wider than tall)
    ca, cc = q['ca'], q['cc']
    if len(ca) > 5:   # the finger's own direction (the end bone points down into the pad in the rest pose)
      axc = unit(cc[-3] - cc[1]); Dk = unit(q['D0'] - (q['D0'] @ axc) * axc); Lk = np.cross(axc, Dk)
    else: axc = ax
    def centre(a):
      if len(ca) < 2: return Js[2] + ax * a / 1000
      if a >= ca[-1]: return cc[-1] + ax * (a - ca[-1]) / 1000
      return np.array([np.interp(a, ca, cc[:, k]) for k in range(3)])
    def hit(a, th):
      dr = np.cos(th) * Dk + np.sin(th) * Lk; o = centre(a) + dr * 0.03
      h, nn, _, _ = bvh.ray_cast(Vector(o), Vector(-dr), 0.05)
      return (np.array(h[:]), np.array(nn[:])) if h is not None else (None, None)
    vs = np.linspace(-1, 1, NV_)
    # where the dorsal surface stops (tip turns down), per column
    tipend = []
    for v in vs:
      th = v * thw; last = None
      seq = []
      for a in np.arange(ac, ac + 40, 0.25):
        h, nn = hit(a, th)
        seq.append(None if h is None else round(float(nn @ axc), 2))
        if h is None: break
        if nn @ axc < float(os.environ.get("HAND_TIP_NDOT", "0.40")): last = a          # furthest point still facing up (low-poly facets jump, so no early stop)
      if os.environ.get('HAND_DEBUG') and abs(v) < 0.01: print('SEQ', s, d, seq[-12:])
      tipend.append(last if last is not None else ac + 6)
    if os.environ.get('HAND_DEBUG'): print('PLATEDBG', s, d, round(ac, 1), np.round(tipend, 1).tolist(), len(ca), round(float(ca[-1]), 1) if len(ca) else None)
    tipend = np.array(tipend); tipend = np.full_like(tipend, np.median(tipend[NV_ // 4: -NV_ // 4]))   # one even line across   # one even line across
    LMAX = {'thumb': 13.5, 'pinky': 9.0}.get(d, 11.5); ac = max(ac, float(np.median(tipend)) - LMAX)   # nail-bed length (real plates ~11-12 mm), ending at the tip
    base = len(verts); grid = np.zeros((NU, NV_), int)
    for j, v in enumerate(vs):
      ac_v = ac + 1.4 * v * v; te = tipend[j] - 0.4 * v * v
      a_end = te + FREE_MM - 1.2 * v * v
      te = max(te, ac_v + 4)
      ptip, ntip = hit(te, v * thw)
      if ptip is None: ptip, ntip = hit(ac_v + 2, v * thw)
      if ptip is None: ptip, ntip = Js[2] + ax * te / 1000 + Dk * 0.004, Dk
      tdir = None
      for i, u in enumerate(np.linspace(0, 1, NU)):
        a = ac_v + u * (a_end - ac_v)
        wf = 0.80 + 0.20 * sstep(0, 0.18, u)                                       # rounded cuticle corners
        th = v * thw * wf
        if a <= te:
          h, nn = hit(a, th)
          if h is None: h, nn = ptip, ntip
          lift = 0.00030 - 0.00026 * (1 - sstep(0, 0.10, u))                       # proximal rim tucked under the fold
          p_ = h + nn * lift; ptip, ntip = h, nn
          h2, _ = hit(max(a - 0.6, ac_v), th)
          if h2 is not None and np.linalg.norm(h - h2) > 1e-5: tdir = unit(h - h2)
        else:
          k = (a - te) / 1000
          td = unit(axc - (axc @ ntip) * ntip) if tdir is None else unit(0.4 * tdir + 0.6 * unit(axc - (axc @ ntip) * ntip))   # straight on, not curling down
          p_ = ptip + ntip * 0.00030 + td * k - ntip * 0.06 * k * (k / max(FREE_MM / 1000, 1e-4))
        grid[i, j] = len(verts); verts.append(p_)
        U = 0.8 * (a - ac_v) / max(te - ac_v, 1) if a <= te else 0.8 + 0.2 * (a - te) / max(a_end - te, 0.1)
        uvs.append((min(U, 1.0), (v + 1) / 2)); groups.append('%s_03_%s' % (d, s))
    for i in range(NU - 1):
      for j in range(NV_ - 1): faces.append((grid[i, j], grid[i + 1, j], grid[i + 1, j + 1], grid[i, j + 1]))
  V_ = np.array(verts)
  for _ in range(int(os.environ.get('HAND_PLATE_SMOOTH', '6'))):   # Laplacian on each plate grid, borders kept in place along their own line
    for gb in range(0, len(V_), NU * NV_):
      G_ = V_[gb:gb + NU * NV_].reshape(NV_, NU, 3)
      L_ = G_.copy(); L_[1:-1, 1:-1] = 0.25 * (G_[:-2, 1:-1] + G_[2:, 1:-1] + G_[1:-1, :-2] + G_[1:-1, 2:])
      L_[0, 1:-1] = 0.5 * (G_[0, :-2] + G_[0, 2:]); L_[-1, 1:-1] = 0.5 * (G_[-1, :-2] + G_[-1, 2:])
      L_[1:-1, 0] = 0.5 * (G_[:-2, 0] + G_[2:, 0]); L_[1:-1, -1] = 0.5 * (G_[:-2, -1] + G_[2:, -1])
      V_[gb:gb + NU * NV_] = (0.5 * G_ + 0.5 * L_).reshape(-1, 3)
  verts = list(V_)
  nm_ = bpy.data.meshes.new('nails'); nm_.from_pydata([tuple(v) for v in verts], [], faces); nm_.update()
  uvl_ = nm_.uv_layers.new(name='UVMap')
  for poly in nm_.polygons:
    for li_ in poly.loop_indices: uvl_.data[li_].uv = uvs[nm_.loops[li_].vertex_index]
  nob = bpy.data.objects.new('nails', nm_); bpy.context.scene.collection.objects.link(nob)
  for gname in sorted(set(groups)): nob.vertex_groups.new(name=gname)
  for vi_, gname in enumerate(groups): nob.vertex_groups[gname].add([vi_], 1.0, 'REPLACE')
  # outward faces: the grid winding follows the finger's own frame, so check against the ray normals
  nm_.calc_loop_triangles() if hasattr(nm_, 'calc_loop_triangles') else None
  bmN = bmesh.new(); bmN.from_mesh(nm_); bmN.normal_update(); flip = 0
  for fc in bmN.faces:
    c = fc.calc_center_median(); r = bvh.find_nearest(c)
    if r[1] is not None and fc.normal.dot(r[1]) < 0: flip += 1
  if flip > len(bmN.faces) / 2: bmesh.ops.reverse_faces(bmN, faces=bmN.faces[:])
  bmN.to_mesh(nm_); bmN.free()
  sol = nob.modifiers.new('th', 'SOLIDIFY'); sol.thickness = TH; sol.offset = -1; sol.use_even_offset = True
  bpy.context.view_layer.objects.active = nob; nob.select_set(True); bpy.ops.object.modifier_apply(modifier='th')
  for poly in nm_.polygons: poly.use_smooth = True
  wn_ = nob.modifiers.new('wn', 'WEIGHTED_NORMAL'); wn_.keep_sharp = False
  bpy.ops.object.modifier_apply(modifier='wn')
  nob.parent = arm; nob.matrix_parent_inverse = arm.matrix_world.inverted()
  am = nob.modifiers.new('arm', 'ARMATURE'); am.object = arm
  # material + maps (U along the nail: 0 cuticle .. 0.8 fingertip .. 1 free edge; V across)
  TW, TH_ = 512, 128; Uu = (np.arange(TW) + 0.5) / TW; Vv = (np.arange(TH_) + 0.5) / TH_
  UU, VV = np.meshgrid(Uu, Vv); rr = np.random.default_rng(5)
  rid = np.zeros_like(UU)
  for k in range(9): rid += rr.uniform(0.3, 1) * np.sin(2 * np.pi * (VV * rr.uniform(14, 30) + rr.uniform(0, 1)))
  rid /= 9
  med_ = np.array(np.median(lin, 0)); bedc = np.clip(med_ * np.array((1.65, 1.30, 1.40)) + np.array((0.030, 0.014, 0.016)), 0, 0.6)   # a pinker, lighter shade of her own skin (16 Dec: a fixed pink read chalky on deep skin)
  freec_ = np.clip(bedc * 1.4 + np.array((0.12, 0.11, 0.09)), 0, 0.7)
  fe = sstep(0.78, 0.83, UU); lu = sstep(0.11, 0.07, UU + 0.25 * (2 * VV - 1) ** 2 * 0.1)
  col = bedc[None, None] * (1 + 0.006 * rid[..., None]) * (1 - lu[..., None] * 0.0)
  col = col * (1 - 0.5 * lu[..., None]) + 0.5 * lu[..., None] * (bedc * 1.18)   # faint half-moon
  band = np.exp(-((UU - 0.775) / 0.012) ** 2)[..., None]; col = col * (1 - 0.5 * band) + 0.5 * band * np.array((0.55, 0.40, 0.36))
  col = col * (1 - fe[..., None]) + fe[..., None] * freec_
  rough = 0.40 + 0.02 * rid; rough = rough * (1 - fe) + fe * 0.40   # natural keratin: soft sheen, not wet glare
  if fin_mesh == 'lacquer':
    pc = (np.array([float(x) for x in str(nails_cfg.get('rgb', '104,12,24')).split(',')]) / 255) ** 2.2
    wear_ = float(nails_cfg.get('wear', 0.0)); gap_ = 0.015 + 0.03 * float(nails_cfg.get('grow_mm', 0))
    cov_ = sstep(gap_, gap_ + 0.01, UU)
    if wear_ > 0.15:   # a few small chips on the free edge only
      chip = (UU > 0.93) & (np.sin(VV * 37 + 1.3) + np.sin(VV * 61) > 2.2 - wear_); cov_ = cov_ * (1 - chip)
    col = col * (1 - cov_[..., None]) + cov_[..., None] * pc[None, None]
    rough = rough * (1 - cov_) + cov_ * 0.05
  elif fin_mesh == 'stain':
    pc = (np.array([float(x) for x in str(nails_cfg.get('rgb', '150,58,26')).split(',')]) / 255) ** 2.2
    cov_ = sstep(0.04 + 0.04 * float(nails_cfg.get('grow_mm', 0)), 0.12 + 0.04 * float(nails_cfg.get('grow_mm', 0)), UU) * (0.75 + 0.1 * rid)
    col = col * (1 - 0.85 * cov_[..., None]) + 0.85 * cov_[..., None] * pc[None, None] * (1 + 0.15 * rid[..., None]); rough = rough * (1 - cov_) + cov_ * 0.32
  A4 = np.ones((TH_, TW, 4), np.float32); A4[..., :3] = np.clip(col, 0, 1) ** (1 / 2.2)
  R4 = np.ones((TH_, TW, 4), np.float32); R4[..., 1] = np.clip(rough, 0.03, 1); R4[..., 2] = 0
  Hn = 0.0 * rid   # 16 Dec: any lengthwise ridge in the normal map read as white glare streaks under sun * (1 - (cov_ if fin_mesh == 'lacquer' else 0) * 0.9)
  gx = np.gradient(Hn, axis=1) * TW / 12; gy = np.gradient(Hn, axis=0) * TH_ / 9   # mm over ~12 x 9 mm nail
  N4 = np.ones((TH_, TW, 4), np.float32); nn4 = np.stack([-gx * 12, -gy * 12, np.ones_like(gx)], -1); nn4 /= np.linalg.norm(nn4, axis=-1, keepdims=True); N4[..., :3] = nn4 * 0.5 + 0.5
  mt = bpy.data.materials.new('nail_plate'); mt.use_nodes = True; nt2 = mt.node_tree; b2 = next(n for n in nt2.nodes if n.type == 'BSDF_PRINCIPLED')
  ia = nt2.nodes.new('ShaderNodeTexImage'); ia.image = new_img('nail_albedo', A4, False); nt2.links.new(ia.outputs['Color'], b2.inputs['Base Color'])
  ir = nt2.nodes.new('ShaderNodeTexImage'); ir.image = new_img('nail_mr', R4, True); sp2 = nt2.nodes.new('ShaderNodeSeparateColor')
  nt2.links.new(ir.outputs['Color'], sp2.inputs[0]); nt2.links.new(sp2.outputs['Green'], b2.inputs['Roughness']); nt2.links.new(sp2.outputs['Blue'], b2.inputs['Metallic'])
  inn = nt2.nodes.new('ShaderNodeTexImage'); inn.image = new_img('nail_normal', N4, True); nmn = nt2.nodes.new('ShaderNodeNormalMap')
  nt2.links.new(inn.outputs['Color'], nmn.inputs['Color']); nt2.links.new(nmn.outputs['Normal'], b2.inputs['Normal'])
  if 'Coat Weight' in b2.inputs and fin_mesh == 'lacquer': b2.inputs['Coat Weight'].default_value = 0.6; b2.inputs['Coat Roughness'].default_value = 0.03
  nm_.materials.append(mt)
  rep['nail_plates'] = {'meshes': len(NP), 'verts': len(nm_.vertices), 'free_mm': FREE_MM, 'finish': fin_mesh}
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=False, export_animations=True, export_morph=True, export_image_format='AUTO')
print('HAND_REAL', OUT, json.dumps(rep))

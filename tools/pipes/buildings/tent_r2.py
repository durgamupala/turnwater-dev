# hide_tent round 2 (factory review 22 Dec, BLOCK on the round-1 shell): the shipped tent was one fused, remeshed
# 12k-tri shell (poles, stones and cover welded into one surface, 1 atlas), so its faults were geometry that a
# texture pass could not move. This recipe rebuilds it from real parts on CPU (system bpy 5.x, numpy, PIL):
#   poles   : 13 crooked, tapering bark poles standing INSIDE the cover, crossing in a lashed bundle above the smoke
#             hole; only the tips come out of the hole (review: poles ran down the outside of the cover)
#   cover   : sewn hide cone laid over the poles (it rests on them: its radius at every height is the pole polygon +
#             pole radius + clearance, slack between poles), flared hem lying on the ground, rolled smoke-hole rim,
#             arched door at the front lacing seam with wooden lacing pins above it. Solidify: outer = hide (hair side
#             scraped, tan/smoke-brown), inner = smoked dark liner (review: a flat pale patch showed through the door)
#   texture : one 2048x1024 development of the cone (the cover is cut as a half disc, as real tipi covers are):
#             irregular hide panels with stitched seams, mottling, smoke stain toward the hole, soil at the hem
#   door    : the door hide is tied back to one side, hanging against the cover (no pole stands in front of it)
#   stones  : 11 plain grey-brown fieldstones bedded 3-5 cm into the ground on the hem (review: smooth tan blobs, one
#             with three black holes like a face)
#   floor   : dark trodden earth inside, so the doorway reads as a dark shadowed interior
# Size kept: ~4.5 m across the hem, 4.35 m to the pole tips; door to Blender -Y (glTF +Z, the game turns +Z to the hearth).
#   python3 tent_r2.py OUT.glb [TEX_DIR=/tmp/btex]
import bpy, bmesh, sys, os, math, json, subprocess
import numpy as np
from mathutils import Vector, Matrix
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[1]; TEX = sys.argv[2] if len(sys.argv) > 2 else '/tmp/btex'
NPX = os.environ.get('NPX', 'npx -y @gltf-transform/cli')
WORK = OUT[:-4] + '_tex'; os.makedirs(WORK, exist_ok=True)
rng = np.random.default_rng(22)

# ------------------------------------------------------------------ noise
_P = {}
def vnoise(P, seed=0):
  if seed not in _P:
    g = np.random.default_rng(seed); p = g.permutation(256); _P[seed] = (np.concatenate([p, p, p]), g.uniform(-1, 1, 256))
  perm, val = _P[seed]; P = np.asarray(P, np.float64)
  Pi = np.floor(P).astype(np.int64); f = P - Pi; f = f * f * (3 - 2 * f); Pi &= 255
  def h(dx, dy, dz): return val[perm[perm[perm[Pi[..., 0] + dx] + Pi[..., 1] + dy] + Pi[..., 2] + dz]]
  x0 = h(0, 0, 0) * (1 - f[..., 0]) + h(1, 0, 0) * f[..., 0]; x1 = h(0, 1, 0) * (1 - f[..., 0]) + h(1, 1, 0) * f[..., 0]
  x2 = h(0, 0, 1) * (1 - f[..., 0]) + h(1, 0, 1) * f[..., 0]; x3 = h(0, 1, 1) * (1 - f[..., 0]) + h(1, 1, 1) * f[..., 0]
  y0 = x0 * (1 - f[..., 1]) + x1 * f[..., 1]; y1 = x2 * (1 - f[..., 1]) + x3 * f[..., 1]
  return y0 * (1 - f[..., 2]) + y1 * f[..., 2]
def fbm(P, freq, octs=4, seed=0, gain=0.5):
  P = np.asarray(P, np.float64); out = 0; a = 1.0; t = 0
  for o in range(octs): out = out + a * vnoise(P * freq * 2 ** o + o * 17.3, seed + o); t += a; a *= gain
  return out / t

# ------------------------------------------------------------------ dimensions
R = 2.12            # hem radius (pole feet just inside)
ZX = 3.80           # pole crossing (lashing)
ZC = 3.28           # cover top (smoke hole rim)
NP = 13
A_DOOR = -math.pi / 2
DOOR_W, DOOR_H = 0.86, 1.32
GAP = 0.02         # cover clearance over a pole
TH = 0.014          # hide thickness (solidify)

bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene

def wrap(a): return (a + math.pi) % (2 * math.pi) - math.pi

# ------------------------------------------------------------------ poles: centrelines
poles = []
gap_half = (DOOR_W / 2 + 0.16) / R           # door stands between two poles
free = 2 * math.pi - 2 * gap_half
for k in range(NP):
  a = A_DOOR + gap_half + free * k / (NP - 1) + rng.uniform(-0.04, 0.04) * (0 < k < NP - 1)
  rb_ = R - (0.11 if k in (0, NP - 1) else 0.07)        # the two door poles stand a little further in (the cut door edge sits close to them)
  base = np.array([math.cos(a) * rb_, math.sin(a) * rb_, -0.04])
  cr = 0.045 + rng.uniform(0, 0.02); ca = a + math.pi * 0.62 + rng.uniform(-0.3, 0.3)
  cross = np.array([math.cos(ca) * cr, math.sin(ca) * cr, ZX + rng.uniform(-0.04, 0.04)])
  d = cross - base; L0 = np.linalg.norm(d); t_tip = (L0 + rng.uniform(0.52, 0.72)) / L0
  n = 48; ts = np.linspace(0, t_tip, n)
  C = base[None] + ts[:, None] * d[None]
  # crooked: a slow bow + small kinks, sideways (tangential) and a little radial, zero at foot and crossing
  tang = np.array([-math.sin(a), math.cos(a), 0.0]); radl = np.array([math.cos(a), math.sin(a), 0.0])
  s = ts / t_tip; env = np.sin(np.clip(ts, 0, 1) * math.pi)
  bow = (0.035 * rng.uniform(0.5, 1.0) * rng.choice([-1, 1])) * env + 0.010 * fbm(np.stack([ts * 3, np.full(n, k * 7.1), np.zeros(n)], 1), 1.0, 3, 11)
  rad_off = -0.012 * env * rng.uniform(0, 1)     # bows inward only (never out through the cover)
  C = C + bow[:, None] * tang[None] + rad_off[:, None] * radl[None]
  r0 = rng.uniform(0.040, 0.050); r1 = rng.uniform(0.020, 0.026)
  rr = r0 + (r1 - r0) * s ** 0.8
  poles.append(dict(a=a, C=C, r=rr, ts=ts))

def pole_at_z(p, z):
  C = p['C']; i = np.searchsorted(C[:, 2], z)
  i = min(max(i, 1), len(C) - 1); t = (z - C[i - 1, 2]) / (C[i, 2] - C[i - 1, 2] + 1e-9)
  return C[i - 1] + (C[i] - C[i - 1]) * t, p['r'][i - 1] + (p['r'][i] - p['r'][i - 1]) * t

# ------------------------------------------------------------------ cover radius r(a, z)
def hull_r(a, z):
  """radius of the cover at azimuth a and height z: polygon through the pole surfaces (+ clearance), slack between"""
  pts = []
  for p in poles:
    c, r = pole_at_z(p, max(z, 0.0)); rc = math.hypot(c[0], c[1]); ac = math.atan2(c[1], c[0])
    pts.append((ac, rc + r * 1.13 + GAP + TH))
  pts.sort(); A = np.array([q[0] for q in pts]); Rr = np.array([q[1] for q in pts])
  # neighbours around a
  j = np.searchsorted(A, a) % len(A); i = (j - 1) % len(A)
  a0, a1 = A[i], A[j]; r0_, r1_ = Rr[i], Rr[j]
  span = wrap(a1 - a0) % (2 * math.pi); f = (wrap(a - a0) % (2 * math.pi)) / max(span, 1e-6)
  p0 = np.array([math.cos(a0) * r0_, math.sin(a0) * r0_]); p1 = np.array([math.cos(a1) * r1_, math.sin(a1) * r1_])
  # ray from axis at angle a meets segment p0-p1
  dv = np.array([math.cos(a), math.sin(a)]); e = p1 - p0; den = dv[0] * (-e[1]) + dv[1] * e[0]
  if abs(den) < 1e-9: rch = (r0_ + r1_) / 2
  else: rch = (p0[0] * (-e[1]) + p0[1] * e[0]) / den
  # the hide hangs slack between poles: up to 3.5 cm low, most low down where the span is wide
  sag = 0.06 * math.sin(math.pi * min(max(f, 0), 1)) ** 0.8 * (1 - z / ZX) ** 0.6
  return rch - sag, f

# ------------------------------------------------------------------ cover mesh (outer surface; solidify makes the liner)
S, NR = 168, 46
zs = np.concatenate([[0.012], np.linspace(0.06, ZC, NR)])
# hem flare: the lowest 0.28 m spreads out onto the ground
def hem_flare(z): return 0.12 * max(0.0, 1 - z / 0.30) ** 2
SLANT = math.hypot(R, ZX)                    # equivalent cone for the development (texture)
SIN_A = R / SLANT
DEV_R = SLANT * 1.02                          # texture: development radius in metres -> 1000 px
def dev_uv(a, z, r):
  phi = wrap(a - (A_DOOR + math.pi)) * SIN_A    # 0 at the back, +-pi*SIN_A at the front seam (the door)
  s_ = math.hypot(r, ZX - z) if z < ZX else 0.0
  rho = s_ / DEV_R
  x = 0.5 + 0.5 * rho * math.sin(phi) / 1.0 * 0.98; y = 1 - rho * math.cos(phi) * 0.98      # apex at (0.5, 1) top centre
  return (x, 1 - (1 - y) * 1.0)
def door_half(z):    # door arch half-width at height z (ellipse top), in metres along the circumference
  if z >= DOOR_H: return 0.0
  zz = z / DOOR_H; return DOOR_W / 2 * math.sqrt(max(0.0, 1 - max(0.0, (zz - 0.35) / 0.65) ** 2))

def clear_poles(a_, z, r):
  # never inside a pole: wherever this ray passes a pole, the hide lies on the pole's outer surface (+ clearance)
  for p_ in poles:
    c_, rp_ = pole_at_z(p_, max(z, 0.0)); rc_ = math.hypot(c_[0], c_[1]); da_ = wrap(a_ - math.atan2(c_[1], c_[0]))
    dl_ = abs(rc_ * math.sin(da_)); rq_ = rp_ * 1.13 + GAP   # the bark ring is up to 12 % proud of the nominal radius
    if abs(da_) < 1.0 and dl_ < rq_: r = max(r, rc_ * math.cos(da_) + math.sqrt(rq_ * rq_ - dl_ * dl_) + TH)
  return r
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
V = {}
for j, z in enumerate(zs):
  for i in range(S + 1):            # i = 0 and i = S: both edges of the front seam (separate vertices)
    a = A_DOOR + 2 * math.pi * i / S
    a_ = wrap(a); r, f = hull_r(a_, z)
    r += hem_flare(z)
    # folds: long diagonal stress folds from the poles, hem wrinkles, smoothly zero at the poles' lines
    sf = math.sin(math.pi * min(max(f, 0), 1)) ** 0.7
    fold = (0.014 * fbm(np.array([[math.cos(a_) * 2.2 + z * 0.9, math.sin(a_) * 2.2 - z * 0.6, z * 0.5]]), 1.6, 3, 3)[0]
            + 0.016 * fbm(np.array([[math.cos(a_) * 9.0, math.sin(a_) * 9.0, z * 0.7]]), 1.0, 2, 4)[0] * (0.4 + 0.6 * (1 - z / ZX))) * sf   # long drape folds down the slant
    hemw = 0.035 * fbm(np.array([[math.cos(a_) * 6.0, math.sin(a_) * 6.0, 0.7]]), 1.0, 2, 5)[0] * max(0.0, 1 - z / 0.4) if j > 0 else 0.0
    if j >= len(zs) - 2: r += 0.012 * (j - len(zs) + 3)   # smoke-hole rim rolled outward
    r += fold + hemw
    r = clear_poles(a_, z, r)
    zz = z
    if j == len(zs) - 1: zz = z + 0.035 * vnoise(np.array([math.cos(a_) * 3, math.sin(a_) * 3, 4.4]), 12)
    if j == 0: zz = -0.012 + 0.008 * (0.5 + 0.5 * vnoise(np.array([a_ * 6.0, 1.3, 2.1]), 8)); r += 0.03 * (0.5 + 0.5 * vnoise(np.array([a_ * 4.0, 3.3, 1.1]), 9))
    P = Vector((math.cos(a_) * r, math.sin(a_) * r, zz))
    V[i, j] = (bm.verts.new(P), a, z, r)
def in_door(a, z):
  dc = abs(wrap(a - A_DOOR)) * hull_r(A_DOOR, z)[0]
  return dc < door_half(z)
for j in range(len(zs) - 1):
  for i in range(S):
    am = A_DOOR + 2 * math.pi * (i + 0.5) / S; zm = (zs[j] + zs[j + 1]) / 2
    if in_door(am, zm): continue
    q = [V[i, j], V[i + 1, j], V[i + 1, j + 1], V[i, j + 1]]
    f = bm.faces.new([x[0] for x in q])
    for l, x in zip(f.loops, q):
      u = dev_uv(wrap(x[1]), x[2], x[3])
      if i + 1 == S and x is q[1] or (i + 1 == S and x is q[2]): u = (1.0 - dev_uv(wrap(x[1]), x[2], x[3])[0], u[1])   # seam edge on the other side
      l[uvl].uv = u
for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
# door edge: the grid cut leaves stair steps; slide every boundary vertex of the opening onto the arch curve
arch = [(sd * door_half(zq), zq) for zq in np.linspace(0.0, DOOR_H, 120) for sd in (-1, 1)]
arch = np.array(arch)
vmap = {id(x[0]): x for x in V.values()}
for e in bm.edges:
  if not e.is_boundary: continue
  for v in e.verts:
    zq = v.co.z
    if zq > DOOR_H + 0.12 or zq < 0.03: continue
    a = math.atan2(v.co.y, v.co.x)
    if abs(wrap(a - A_DOOR)) > 0.6: continue
    rr0 = math.hypot(v.co.x, v.co.y); cd = wrap(a - A_DOOR) * rr0
    k = np.argmin((arch[:, 0] - cd) ** 2 + (arch[:, 1] - zq) ** 2); cdn, zn = arch[k]
    an = A_DOOR + cdn / rr0; rn = clear_poles(wrap(an), zn, hull_r(wrap(an), zn)[0] + hem_flare(zn))
    v.co = Vector((math.cos(an) * rn, math.sin(an) * rn, zn))
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=0.0005)
for v in bm.verts:   # final pass: every vertex clears every pole (the door-edge slide moved some)
  a_ = math.atan2(v.co.y, v.co.x); r0_ = math.hypot(v.co.x, v.co.y); r1_ = clear_poles(a_, v.co.z, r0_)
  if r1_ > r0_: v.co.x *= r1_ / r0_; v.co.y *= r1_ / r0_
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
# normals must point outward
cen = sum((f.calc_center_median() - Vector((0, 0, f.calc_center_median().z)) for f in bm.faces), Vector()).length
if sum((f.normal.dot(Vector((f.calc_center_median().x, f.calc_center_median().y, 0))) for f in bm.faces)) < 0:
  for f in bm.faces: f.normal_flip()
me = bpy.data.meshes.new('cover'); bm.to_mesh(me); bm.free()
cover = bpy.data.objects.new('cover', me); sc.collection.objects.link(cover)
for p in me.polygons: p.use_smooth = True
sol = cover.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = TH; sol.offset = -1; sol.use_rim = True; sol.material_offset = 1; sol.material_offset_rim = 0
sol.use_even_offset = True

# ------------------------------------------------------------------ cover texture (development)
TW, TH_ = 2048, 1024
def load(name, kind):
  return np.asarray(Image.open(os.path.join(TEX, '%s_%s.jpg' % (name, kind))).convert('RGB'), np.float32) / 255
ys, xs = np.mgrid[0:TH_, 0:TW].astype(np.float64)
u = (xs + 0.5) / TW; v = 1 - (ys + 0.5) / TH_            # v up
# invert dev_uv: x = 0.5 + 0.49 rho sin(phi); y = 1 - 0.98 rho cos(phi) with texture aspect 2:1 -> u in [0,1] spans 2 units
dx = (u - 0.5) / 0.49 * 1.0; dy = (1 - v) / 0.98
# dev_uv uses x in [0,1] for rho sin(phi) in [-1,1] (half scale), y in [0,1] for rho cos(phi) in [0,1]: same metric because
# the texture is 2:1. Development plane coordinates in metres:
PX = dx * DEV_R; PY = dy * DEV_R
rho_m = np.hypot(PX, PY); phi = np.arctan2(PX, PY)
Pm = np.stack([PX, PY, np.zeros_like(PX)], -1)
# hide panels: sewn in rows (rings of the development, ~0.75-0.95 m deep), each row of irregular hides 0.8-1.4 m
# long; seams wander. lab = panel id, edge = metres to the nearest seam
wob = fbm(Pm, 1.8, 3, 41) * 0.07
rho_w = rho_m + wob; arc = phi * rho_m + fbm(Pm + 3.3, 1.5, 2, 43) * 0.08
bands = np.concatenate([[0.0], np.cumsum(rng.uniform(0.75, 0.95, 12))]) + 0.35
row = np.searchsorted(bands, rho_w); lab = np.zeros(PX.shape, np.int64); edge = np.full(PX.shape, 9.0)
for k in range(len(bands)):
  edge = np.minimum(edge, np.abs(rho_w - bands[k]))
for rI in range(len(bands) + 1):
  m = row == rI
  if not m.any(): continue
  cuts = np.cumsum(rng.uniform(0.8, 1.4, 20)) - 13.0 + rng.uniform(0, 0.8)
  col_ = np.searchsorted(cuts, arc[m]); lab[m] = rI * 100 + col_
  dmin = np.min(np.abs(arc[m][:, None] - cuts[None]), 1); edge[m] = np.minimum(edge[m], dmin)
seeds = np.zeros(int(lab.max()) + 1)
best = second = None
                                # metres to the nearest seam (approx)
ptone = rng.uniform(0.84, 1.12, len(seeds))[lab]; pwarm = rng.uniform(-0.03, 0.03, len(seeds))[lab]
# leather grain + light scraping marks (hair side scraped), from the CC0 leather scan, tiled 0.45 m, offset per panel
lw = load('leather_white', 'd').mean(-1); lh, lw_ = lw.shape
offx = rng.uniform(0, 1, len(seeds))[lab]; offy = rng.uniform(0, 1, len(seeds))[lab]
gi = (((PX / 0.45 + offx) % 1) * lw_).astype(int) % lw_; gj = (((PY / 0.45 + offy) % 1) * lh).astype(int) % lh
grain = lw[gj, gi]; grain = (grain - grain.mean()) / (grain.std() + 1e-6)
mott = fbm(Pm, 1.2, 4, 7) * 0.6 + fbm(Pm, 6.0, 3, 9) * 0.4
blot = np.clip(fbm(Pm, 0.7, 3, 13) * 2.2, -1, 1)
water = np.clip(fbm(np.stack([phi * 9, rho_m * 0.9, np.zeros_like(phi)], -1), 1.0, 3, 15) * 2.5 - 0.3, 0, 1)   # rain runs: darker vertical tide marks
L = 0.5 + 0.2 * mott + 0.03 * grain * 0.5 + 0.09 * blot - 0.12 * water
L = L * ptone
# smoke: dark toward the hole (rho small), soot runs downward (streaks along rho, i.e. narrow across phi)
streak = fbm(np.stack([phi * 22, rho_m * 0.8, np.zeros_like(phi)], -1), 1.0, 3, 17)
smoke = np.clip(1 - (rho_m - 0.5) / 1.9, 0, 1) ** 1.2 * (0.8 + 0.45 * streak)
L = L * (1 - 0.72 * np.clip(smoke, 0, 1))
# soil and splash at the hem (rho near the hem slant)
hem = np.clip((rho_m - (SLANT - 0.45)) / 0.45, 0, 1) ** 1.5 * (0.7 + 0.5 * fbm(Pm, 5, 3, 19))
L = L * (1 - 0.35 * np.clip(hem, 0, 1))
# seams: a darker overlap line with stitches (awl holes + sinew every ~2.2 cm)
seam = np.clip(1 - edge / 0.008, 0, 1)
L = L * (1 - 0.16 * seam)
along = (arc + rho_m) / 0.024
stitch = (np.clip(1 - np.abs(edge - 0.014) / 0.0045, 0, 1) * (np.sin(along * math.pi * 2) > 0.3))
L = L * (1 - 0.14 * stitch)
# colour: tan hide (smoked tan .. light buff), sRGB stored values
dark = np.array((0.15, 0.125, 0.10)); light = np.array((0.50, 0.43, 0.345))   # smoked buff hide, low saturation
Lc = np.clip(L, 0, 1.2)[..., None]
col = dark + (light - dark) * np.clip(Lc, 0, 1)
col = col * (1 + np.stack([pwarm, pwarm * 0.3, -pwarm], -1))
col = np.where(smoke[..., None] > 0, col * (1 - 0.15 * np.clip(smoke, 0, 1)[..., None] * np.array((0, 0.05, 0.12))), col)
lum = col @ np.array([0.299, 0.587, 0.114]); md = np.median(lum)
col = col * (((lum - md) * 1.5 + md) / np.maximum(lum, 1e-3))[..., None]   # wider tone range (smoke, stains, scraped light patches), hue kept
col = col * (0.285 / md)                                      # a little under the approved round-1 cover (lum 0.31): it went pale from the high back view
col = np.clip(col, 0.03, 0.62)
Image.fromarray((col * 255).astype(np.uint8)).save(os.path.join(WORK, 'cover_d.png'))
# height -> normal: grain, mottle wrinkles, seam ridge (doubled hide at the overlap), stitches pull in
hgt = 0.35 * grain + 1.2 * fbm(Pm, 9, 3, 23) + 2.0 * np.clip(1 - edge / 0.018, 0, 1) - 1.5 * stitch
hgt = np.asarray(Image.fromarray(((hgt - hgt.min()) / (np.ptp(hgt) + 1e-6) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
gx = np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1); gy = np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)
st = 2.2; nx, ny = -gx * st, gy * st; nz = np.ones_like(nx); nl = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
nrm = np.stack([nx / nl, ny / nl, nz / nl], -1) * 0.5 + 0.5
Image.fromarray((nrm * 255).astype(np.uint8)).save(os.path.join(WORK, 'cover_n.png'))
rgh = np.clip(0.86 + 0.06 * fbm(Pm, 4, 2, 29) - 0.05 * smoke, 0.78, 0.97)
orm = np.stack([np.ones_like(rgh), rgh, np.zeros_like(rgh)], -1)
Image.fromarray((orm * 255).astype(np.uint8)).save(os.path.join(WORK, 'cover_r.png'))

# ------------------------------------------------------------------ materials
def tex_mat(name, d, n=None, r=None, factor=None, rough=0.9, mapping=None):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
  def tx(path, cs):
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); t.image.colorspace_settings.name = cs; return t
  t = tx(d, 'sRGB')
  if factor:
    mu = nt.nodes.new('ShaderNodeMix'); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs['Factor'].default_value = 1.0
    nt.links.new(t.outputs['Color'], mu.inputs['A']); mu.inputs['B'].default_value = (*factor, 1); nt.links.new(mu.outputs['Result'], bs.inputs['Base Color'])
  else: nt.links.new(t.outputs['Color'], bs.inputs['Base Color'])
  if r:
    t2 = tx(r, 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t2.outputs['Color'], sp.inputs[0]); nt.links.new(sp.outputs[1], bs.inputs['Roughness'])
  else: bs.inputs['Roughness'].default_value = rough
  if n:
    t3 = tx(n, 'Non-Color'); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t3.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], bs.inputs['Normal'])
  bs.inputs['Metallic'].default_value = 0.0; bs.inputs['Specular IOR Level'].default_value = 0.15
  return m
W_ = lambda f: os.path.join(WORK, f)
M_cover = tex_mat('tent hide cover matte', W_('cover_d.png'), W_('cover_n.png'), W_('cover_r.png'))
M_liner = tex_mat('tent smoked hide liner matte', W_('cover_d.png'), W_('cover_n.png'), W_('cover_r.png'), factor=(0.56, 0.54, 0.53))   # smoked liner: dark but above the bake-void floor (era1_props_gate black), the cone shades it
cover.data.materials.append(M_cover); cover.data.materials.append(M_liner)

# bark poles: the willow bark scan, darkened and greyed a little (weathered, smoke-darkened poles)
def tinted(src, dst, mul, grey=0.0):
  a = load(src[0], src[1]); g = a.mean(-1, keepdims=True); a = (a * (1 - grey) + g * grey) * np.array(mul)
  Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(dst); return dst
def orm_from(src, dst, lo=0.82):
  a = load(src[0], src[1]).mean(-1); a = np.clip(lo + (1 - lo) * a, 0, 1)
  Image.fromarray((np.stack([np.ones_like(a), a, np.zeros_like(a)], -1) * 255).astype(np.uint8)).save(dst); return dst
M_pole = tex_mat('tent pole bark wood', tinted(('bark_willow', 'd'), W_('pole_d.png'), (1.05, 1.0, 0.95), 0.15),
                 os.path.join(TEX, 'bark_willow_n.jpg'), orm_from(('bark_willow', 'r'), W_('pole_r.png')))
M_stone = tex_mat('fieldstone rough stone', tinted(('rock_05', 'd'), W_('stone_d.png'), (0.62, 0.6, 0.6), 0.5),
                  os.path.join(TEX, 'rock_05_n.jpg'), orm_from(('rock_05', 'r'), W_('stone_r.png'), 0.8))
M_floor = tex_mat('trodden earth floor matte', tinted(('brown_mud_leaves_01', 'd'), W_('floor_d.png'), (0.64, 0.6, 0.56), 0.25),
                  os.path.join(TEX, 'brown_mud_leaves_01_n.jpg'), rough=0.95)
M_thong = tex_mat('rawhide thong matte', tinted(('leather_white', 'd'), W_('thong_d.png'), (0.56, 0.49, 0.41), 0.1), rough=0.9)
M_pin = tex_mat('peeled stick wood matte', tinted(('bark_brown_01', 'd'), W_('pin_d.png'), (1.25, 1.15, 1.0), 0.3), rough=0.85)

# ------------------------------------------------------------------ tube helper (poles, pins, lashing)
def tube(bm, uvl, C, rad, sides=10, cap_tip=True, cap_base=True, jag=0.0, seed=0, v_scale=0.6, u_scale=None):
  C = np.asarray(C, np.float64); n = len(C); rings = []
  T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
  ref = np.array([0, 0, 1.0]) if abs(T[0, 2]) < 0.9 else np.array([1.0, 0, 0])
  N0 = np.cross(T[0], ref); N0 /= np.linalg.norm(N0); Nk = N0
  slen = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))])
  for i in range(n):
    Nk = Nk - T[i] * np.dot(Nk, T[i]); Nk /= np.linalg.norm(Nk); B = np.cross(T[i], Nk)
    ring = []
    for k in range(sides):
      th = 2 * math.pi * k / sides
      irr = 1 + 0.07 * vnoise(np.array([k * 0.9, i * 0.35, seed * 3.1]), seed) + jag * vnoise(np.array([k * 2.1, i * 1.3, seed]), seed + 1)
      p = C[i] + (Nk * math.cos(th) + B * math.sin(th)) * rad[i] * irr
      ring.append(bm.verts.new(Vector(p)))
    rings.append(ring)
  us = u_scale or (2 * math.pi * float(np.mean(rad)))
  for i in range(n - 1):
    for k in range(sides):
      f = bm.faces.new((rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k]))
      for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uvl].uv = (kk / sides * us / v_scale, slen[ii] / v_scale)
  for end, ring in ((0, rings[0]), (n - 1, rings[-1])):
    if (end == 0 and not cap_base) or (end and not cap_tip): continue
    c = bm.verts.new(Vector(C[end] + (T[end] * (-1 if end == 0 else 1)) * float(rad[end]) * 0.5))
    for k in range(sides):
      f = bm.faces.new((ring[k], ring[(k + 1) % sides], c) if end else (ring[(k + 1) % sides], ring[k], c))
      for l in f.loops: l[uvl].uv = (l.vert.co.x / v_scale * 0.3, l.vert.co.y / v_scale * 0.3)
  return rings

# ------------------------------------------------------------------ poles mesh
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
for k, p in enumerate(poles):
  r = p['r'].copy(); n = len(r)
  r[-3:] *= np.array([0.85, 0.6, 0.3])       # tip: whittled / broken taper, not a flat saw cut
  tube(bm, uvl, p['C'], r, sides=11, seed=k + 3, jag=0.05)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('poles'); bm.to_mesh(me); bm.free(); polesO = bpy.data.objects.new('poles', me); sc.collection.objects.link(polesO)
me.materials.append(M_pole)
for q in me.polygons: q.use_smooth = True

# ------------------------------------------------------------------ lashing at the crossing (rawhide, several turns)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
def bundle_r(z):
  m = 0
  for p in poles:
    c, r = pole_at_z(p, z); m = max(m, math.hypot(c[0], c[1]) + r)
  return m
for t_ in range(4):
  z0 = ZX - 0.05 + t_ * 0.03
  ts_ = np.linspace(0, 2 * math.pi, 41)
  rr_ = np.array([bundle_r(z0 + 0.03 * tt / (2 * math.pi)) + 0.006 for tt in ts_])
  C = np.stack([np.cos(ts_ + t_) * rr_, np.sin(ts_ + t_) * rr_, z0 + 0.03 * ts_ / (2 * math.pi)], 1)
  tube(bm, uvl, C, np.full(len(C), 0.007), sides=6, seed=40 + t_, v_scale=0.3)
# tail of the lashing rope hangs down a little inside the bundle
C = np.stack([np.full(12, 0.08), np.full(12, 0.02), np.linspace(ZX - 0.06, ZX - 0.45, 12)], 1); C[:, 0] += np.linspace(0, 0.05, 12) ** 2 * 8
tube(bm, uvl, C, np.full(12, 0.006), sides=6, seed=49, v_scale=0.3)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('lashing'); bm.to_mesh(me); bm.free(); lash = bpy.data.objects.new('lashing', me); sc.collection.objects.link(lash); me.materials.append(M_thong)
for q in me.polygons: q.use_smooth = True

# ------------------------------------------------------------------ lacing pins up the front seam (above the door)
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
z = DOOR_H + 0.2
while z < ZC - 0.25:
  r, _ = hull_r(A_DOOR, z); r += hem_flare(z) + 0.012
  c = np.array([math.cos(A_DOOR) * r, math.sin(A_DOOR) * r, z]); t = np.array([-math.sin(A_DOOR), math.cos(A_DOOR), 0])
  ln = 0.15 * (0.6 + 0.4 * (1 - z / ZC)); C = np.stack([c - t * ln / 2 + np.array([0, 0, -0.01]), c, c + t * ln / 2 + np.array([0, 0, 0.012])], 0)
  tube(bm, uvl, C, np.array([0.008, 0.0095, 0.0065]), sides=7, seed=int(z * 100), v_scale=0.4)
  z += 0.19
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('lacing_pins'); bm.to_mesh(me); bm.free(); pins = bpy.data.objects.new('lacing_pins', me); sc.collection.objects.link(pins); me.materials.append(M_pin)
for q in me.polygons: q.use_smooth = True

# ------------------------------------------------------------------ door hide: rolled up above the doorway, tied with two thongs
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
RZ = DOOR_H + 0.03; RR = 0.042; half_a = (DOOR_W / 2 + 0.16) / R
ts_ = np.linspace(-half_a, half_a, 28); C = []
for t in ts_:
  a = A_DOOR + t; z = RZ + 0.025 * math.cos(t / half_a * math.pi / 2) - 0.01 * (t / half_a) ** 2
  r, _ = hull_r(wrap(a), z); r += RR + 0.004
  C.append((math.cos(a) * r, math.sin(a) * r, z))
C = np.array(C); rr = RR * (0.75 + 0.25 * np.sin(np.linspace(0, math.pi, len(C))) ** 0.4) * (1 + 0.06 * np.sin(np.linspace(0, 17, len(C))))
tube(bm, uvl, C, rr, sides=14, seed=71, jag=0.16, v_scale=1.0)
for f in bm.faces:
  for l in f.loops: l[uvl].uv = (0.36 + 0.06 * (l[uvl].uv[0] % 1.0), 0.25 + 0.25 * (l[uvl].uv[1] / 1.3))
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('door_hide'); bm.to_mesh(me); bm.free(); flap = bpy.data.objects.new('door_hide', me); sc.collection.objects.link(flap)
M_roll = tex_mat('tent rolled door hide matte', W_('cover_d.png'), W_('cover_n.png'), W_('cover_r.png'), factor=(0.72, 0.68, 0.64)); me.materials.append(M_roll)
for q in me.polygons: q.use_smooth = True
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
for tt in (-0.62, 0.62):
  i0 = int((tt + 1) / 2 * (len(C) - 1)); c0 = C[i0]; T = C[min(i0 + 1, len(C) - 1)] - C[max(i0 - 1, 0)]; T /= np.linalg.norm(T)
  out_ = np.array([c0[0], c0[1], 0]); out_ /= np.linalg.norm(out_); upv = np.cross(T, out_)
  ring_ = [c0 + (out_ * math.cos(th) + upv * math.sin(th)) * (rr[i0] + 0.005) + T * 0.004 * math.sin(th * 2) for th in np.linspace(0, 2 * math.pi, 19)]
  # the thong goes round the roll and into the cover above it (laced through a hole)
  tube(bm, uvl, np.array(ring_), np.full(len(ring_), 0.0055), sides=6, seed=72, v_scale=0.3)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
me = bpy.data.meshes.new('door_tie'); bm.to_mesh(me); bm.free(); tie = bpy.data.objects.new('door_tie', me); sc.collection.objects.link(tie); me.materials.append(M_thong)
for q in me.polygons: q.use_smooth = True
a_c = A_DOOR; FW = 0.0

# ------------------------------------------------------------------ fieldstones on the hem
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
NS = 14; placed = []
for k in range(NS):
  a = A_DOOR + (DOOR_W / 2 + 0.25) / R + (2 * math.pi - 2 * (DOOR_W / 2 + 0.25) / R) * (k + rng.uniform(0.2, 0.8)) / NS
  sz = rng.uniform(0.2, 0.34); h = sz * rng.uniform(0.42, 0.6)
  r0 = hull_r(wrap(a), 0.05)[0] + hem_flare(0.0) + 0.02 + sz * 0.1   # on the hem's edge: half on the hide, half on the ground
  c = Vector((math.cos(a) * r0, math.sin(a) * r0, 0))
  g = bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
  cutn = [np.array(x) / np.linalg.norm(x) for x in rng.normal(0, 1, (5, 3))]   # a few broken flat-ish faces: fieldstone, not a pebble
  yaw = rng.uniform(0, 6.3); sx, sy_ = rng.uniform(0.9, 1.25), rng.uniform(0.7, 0.95)
  for vv in g['verts']:
    p = np.array(vv.co[:])
    nz = fbm(p * 1.0 + k * 3.7, 1.1, 4, 80 + k) * 0.28 + fbm(p + k, 4.0, 2, 90) * 0.05
    q = p * (1 + nz)
    for cn in cutn:
      dpl = q @ cn - 0.62
      if dpl > 0: q = q - cn * dpl * 0.85
    q = np.array([q[0] * sx, q[1] * sy_, q[2]]) * sz / 2
    q[2] = q[2] * (h / sz) * (1.0 if q[2] > 0 else 0.6)
    q[2] = max(q[2], -0.045) if q[2] < 0 else q[2]
    xr = q[0] * math.cos(yaw) - q[1] * math.sin(yaw); yr = q[0] * math.sin(yaw) + q[1] * math.cos(yaw)
    vv.co = c + Vector((xr, yr, max(q[2] + h * 0.12 - 0.03, -0.045)))   # bedded: 3-5 cm below the ground, flat-ish face down
  for f in g['geom'] if 'geom' in g else []: pass
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
  n = f.normal; ax = int(np.argmax(np.abs(np.array(n[:]))))
  for l in f.loops:
    co = l.vert.co; uvv = [(co.y, co.z), (co.x, co.z), (co.x, co.y)][ax]; l[uvl].uv = (uvv[0] / 0.5, uvv[1] / 0.5)
me = bpy.data.meshes.new('hem_stones'); bm.to_mesh(me); bm.free(); stones = bpy.data.objects.new('hem_stones', me); sc.collection.objects.link(stones); me.materials.append(M_stone)
for q in me.polygons: q.use_smooth = True

# ------------------------------------------------------------------ floor (dark trodden earth) inside
bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
ring, ring2 = [], []
for i in range(64):     # inner ring at floor level, outer ring dips 2 cm under the ground beneath the hem: no light line at the wall foot
  a = 2 * math.pi * i / 64; r = hull_r(wrap(a), 0.02)[0]
  ring.append(bm.verts.new(Vector((math.cos(a) * (r - 0.08), math.sin(a) * (r - 0.08), 0.006))))
  ring2.append(bm.verts.new(Vector((math.cos(a) * (r + hem_flare(0.0) - 0.01), math.sin(a) * (r + hem_flare(0.0) - 0.01), -0.02))))
cc = bm.verts.new(Vector((0, 0, 0.006)))
for i in range(64):
  for f in (bm.faces.new((cc, ring[i], ring[(i + 1) % 64])), bm.faces.new((ring[i], ring2[i], ring2[(i + 1) % 64], ring[(i + 1) % 64]))):
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 1.2, l.vert.co.y / 1.2)
me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); floor = bpy.data.objects.new('floor', me); sc.collection.objects.link(floor); me.materials.append(M_floor)

# ------------------------------------------------------------------ join, LODs, export
parts = [cover, polesO, lash, pins, flap, tie, stones, floor]
for o in parts:
  bpy.context.view_layer.objects.active = o; o.select_set(True)
  for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
  o.select_set(False)
for o in parts: o.select_set(True)
bpy.context.view_layer.objects.active = cover; bpy.ops.object.join(); lod0 = cover
lod0.name = 'hide_tent_LOD0'; lod0.data.name = 'hide_tent_LOD0'
# Blender Z up -> the glTF exporter turns it Y up; door at Blender -Y = glTF +Z
bpy.ops.object.select_all(action='DESELECT')
nt0 = len(lod0.data.polygons); tri0 = sum(len(p.vertices) - 2 for p in lod0.data.polygons)
lods = [lod0]
for k, ratio in ((1, 0.4), (2, 0.14)):
  o = lod0.copy(); o.data = lod0.data.copy(); o.name = 'hide_tent_LOD%d' % k; o.data.name = o.name; sc.collection.objects.link(o)
  m = o.modifiers.new('dec', 'DECIMATE'); m.ratio = ratio; m.use_collapse_triangulate = True
  bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier='dec'); o.select_set(False); lods.append(o)
lod0['tw'] = json.dumps({'kind': 'item', 'type': 'building', 'uses': [], 'bedded_m': 0.05, 'recipe': 'buildings/tent_r2.py'})   # pole feet 4 cm, hem stones up to 4.5 cm into the ground
for o in lods: o.select_set(True)
dims = [round(x, 3) for x in lod0.dimensions]
raw = OUT[:-4] + '.raw.glb'
bpy.ops.export_scene.gltf(filepath=raw, export_format='GLB', use_selection=True, export_extras=True, export_apply=True,
                          export_vertex_color='NONE', export_yup=True)
t1 = OUT[:-4] + '.webp.glb'
subprocess.run('%s webp %s %s --quality 88' % (NPX, raw, t1), shell=True, check=True, capture_output=True)
subprocess.run('%s meshopt %s %s' % (NPX, t1, OUT), shell=True, check=True, capture_output=True)
os.remove(t1)
sys.path.insert(0, os.path.join(HERE, '..', 'qa')); sys.path.append('/tmp/w1/tools/pipes/qa')
try:
  import low_spec; print('LOW_SPEC', low_spec.fix(OUT))
except Exception as e: print('LOW_SPEC skipped', e)
print('TENT_R2', {'tris_lod0': tri0, 'dims': dims, 'size': os.path.getsize(OUT)})

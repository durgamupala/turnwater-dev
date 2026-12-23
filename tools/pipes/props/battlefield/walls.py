#!/usr/bin/env python3
"""Dry-stone field walls for the fight in the fields outside Deadstill (town round, 22-23 Dec).

  python3 walls.py CELLS_JSON OUTDIR [straight|end|breach ...]     (pip bpy; writes OUTDIR/<id>_raw.glb + <id>_build.json)

  town_stone_wall_straight  4.00 m run, 1.2 m high: two battered faces of individually shaped stones laid in courses
                            (bigger low down, joints broken course to course, a few through-stones standing proud),
                            dark hearting behind the joints, a coping of stones set on edge.
  town_stone_wall_breach    the same 4.00 m run with a cannon breach: a U-shaped gap down to ~0.2 m, ragged stones
                            at the break edges, rubble hearting showing, the fallen stones and copes spread on the ground
                            (most of them on the far side, +Y, away from the gun).
  town_stone_wall_end       a square pier 0.90 x 0.90 m, 1.42 m high with a cap slab, quoin blocks at the corners: ends
                            a run or turns a corner (a run attaches to any of its four faces, snap_* empties).

Method borrowed from buildings/cottage_real.py (jgerbs): every stone is its own nested block in wandering courses, each
with a random window of a real stone scan and its own tone/moss/mud in COLOR_0; and from vehicles/field_gun.py: one
512 atlas for the whole set, pivot/snap empties, webp + meshopt packing (build.sh).

TILING (straight + breach): Blender/glTF X runs along the wall, origin on the ground at the START end on the wall's
centre line, the run ends at x = 4.000 m (tw.snap_length_m). Place copies at x = 0, 4, 8, ... The course layout and every
noise used for shape, uv and colour is periodic in x with the 4 m period, and a stone that straddles the end is cut
exactly at x = 4 / x = 0, so neighbours continue each other's stones: no gap, no overlap, no visible seam. Breach and
straight share the same layout at both ends, so they interchange in a run. qa: bf_gate.py 'tile'.
"""
import sys, os, json, math, random
import bpy
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit
from kit import vn, fbm, sstep, lerp3, mul3, clamp3

L = 4.0            # snap length (period)
HF = 0.92          # top of the face courses (coping sits on it)
HB, HT = 0.33, 0.22   # half thickness at the foot / under the coping (batter)
JD = 0.035         # joint depth: stone rims dive this far behind the face plane
CORE_W = 0.045     # hearting surface behind the face plane
SEED = 1905

def half(z): return HB - (HB - HT) * (z / HF)

# ------------------------------------------------------------------ course layout (periodic)
WOFF = 0   # seed offset: town_stone_wall_straight_b is the same recipe with other stones (kills the 4 m repeat)

def courses(seed):
  r = random.Random(seed); hs = []; z = 0.0; k = 0
  while z < HF - 0.05:
    lo, hi = max(0.10, 0.19 - 0.018 * k), max(0.18, 0.31 - 0.02 * k)   # wider spread: level even courses read as brick
    h = r.uniform(lo, hi); hs.append(h); z += h; k += 1
  s = HF / sum(hs); hs = [h * s for h in hs]
  out = []; z = 0.0; prev = []
  for k, h in enumerate(hs):
    best = None
    for tr in range(40):
      lens = []; tot = 0.0
      while tot < L:
        l = r.uniform(1.1 * h, 3.4 * h) if r.random() > 0.2 else r.uniform(0.6 * h, 1.1 * h)
        lens.append(l); tot += l
      sc = L / tot; lens = [l * sc for l in lens]; ph = r.uniform(0, L)
      joints = []; a = ph
      for l in lens: joints.append(a % L); a += l
      # stagger: worst circular distance of a joint to a joint in the course below
      score = min([min(min(abs(j - q), L - abs(j - q)) for q in prev) for j in joints]) if prev else 1.0
      if best is None or score > best[0]: best = (score, ph, lens, joints)
      if score > 0.09: break
    _, ph, lens, joints = best; prev = joints
    stones = []; a = ph
    for l in lens: stones.append((a, a + l)); a += l
    out.append((z, z + h, stones)); z += h
  return out

def wrapped(a, b):
  """unwrapped stone [a, b) (a may be >= L) -> pieces [(a', b', shift)] inside [0, L], shift = unwrapped - local"""
  k = math.floor(a / L); a0, b0 = a - k * L, b - k * L; sh = k * L
  if b0 <= L + 1e-9: return [(a0, b0, sh)]
  return [(a0, L, sh), (0.0, b0 - L, sh + L)]

# ------------------------------------------------------------------ colours
MOSS = (0.50, 0.70, 0.30); MUD = (0.62, 0.53, 0.42)
def stone_tone(r):
  t = r.random()
  tint = (1.0, 0.96, 0.90) if t < 0.3 else (0.93, 0.97, 1.0) if t < 0.55 else (1.0, 0.99, 0.96) if t < 0.85 else (0.98, 0.93, 0.84)
  k = r.uniform(0.70, 1.0); return tuple(c * k for c in tint)   # one brightness per stone (per-channel draws gave blue/purple stones)

def wcol(base, x, y, z, nz, north, per=L, rim=0.0):
  """weathering: rising damp moss + mud splash at the foot, moss on the north face and on ledges, darker joints"""
  m = sstep(0.50, 0.78, fbm(x, z + 7 * north, 0.45, 11, per)) * (0.35 + 0.65 * sstep(0.55, 0.0, z)) * (1.0 if north else 0.55)
  m = max(m, sstep(0.55, 0.85, fbm(x, y, 0.3, 23, per)) * max(0.0, nz) * 0.9)
  c = lerp3(base, mul3(base, MOSS), min(1.0, m))
  c = lerp3(c, mul3(c, MUD), sstep(0.16, 0.0, z) * (0.6 + 0.4 * vn(x, z, 0.15, 5, per)))
  return clamp3(tuple(v * (1 - 0.32 * rim) for v in c))

# ------------------------------------------------------------------ face stones
def face_stone(mb, AT, side, a, b, c, d, r, bulge, cut=(), per=L, shift=0.0, uvwin=None, tone=None, keep=None):
  """one stone on the face 'side' (-1 front -Y, +1 back +Y), unwrapped extent [a, b] x [c, d]; built over the local
  piece [a - shift, b - shift] when cut (seam pieces). Shape, uv, colour are functions of unwrapped (u, v)."""
  lu, lv = b - a, d - c; iu, iv = min(0.05, 0.25 * lu), min(0.04, 0.25 * lv)   # small arris: flat split faces, not loaves
  # irregular outline: each corner pulled in (top corners most: the joints wander, the hearting shows in the gaps);
  # a stone that straddles the 4 m seam keeps straight ends so both halves stay on x = 0 / x = L
  jr = random.Random(int(a * 1000) * 7 + int(c * 1000) + side * 13)
  straddle = math.floor(a / L) != math.floor((b - 1e-9) / L)
  tl, tr = jr.uniform(0.0, 0.2) * lv, jr.uniform(0.0, 0.2) * lv; bl, br = jr.uniform(0.0, 0.08) * lv, jr.uniform(0.0, 0.08) * lv   # course lines wander
  if lu < 0.22: tl = tr = min(tl, tr)
  lb, lt_, rb, rt = [(0.0 if straddle else jr.uniform(0.0, 0.07) * min(lu, 0.4)) for _ in range(4)]
  tiltw = jr.uniform(-0.04, 0.04)   # some faces lean out at the top, some at the foot
  su = [a, a + iu, b - iu, b]; sv = [c, c + iv, d - iv, d]
  pa, pb = cut if cut else (a, b)
  cols = sorted(set([x for x in su if pa - 1e-9 <= x <= pb + 1e-9] + [pa, pb]))
  def W(u, v):
    fu = min(1.0, (u - a) / iu, (b - u) / iu); fv = min(1.0, (v - c) / iv, (d - v) / iv); f = max(0.0, min(fu, fv))
    nz = (vn(u, v, 0.09, 3, per) - 0.5) * 0.03 + (vn(u, v, 0.5, 8, per) - 0.5) * 0.03 + tiltw * (v - c) / lv
    return -JD + (bulge + JD) * (f ** 0.3) + nz * f
  def UVd(u, v):   # rim vertices pulled in: joints of varying width (the hearting shows through)
    du = dv = 0.0
    if abs(u - a) < 1e-9: du = 0.002 + 0.006 * vn(u, v, 0.07, 9, per)
    if abs(u - b) < 1e-9: du = -(0.002 + 0.006 * vn(u, v, 0.07, 9, per))
    if abs(v - c) < 1e-9 and c > 0.01: dv = 0.002 + 0.005 * vn(u, v, 0.07, 13, per)
    if abs(v - d) < 1e-9: dv = -(0.002 + 0.005 * vn(u, v, 0.07, 13, per))
    return du, dv
  S = AT.size('stone')[0] * max(1.0, (lu + 0.02) / AT.size('stone')[0], (lv + 0.02) / AT.size('stone')[0])   # long stones: window scaled to fit
  ou, ov = min(uvwin[0], max(0.0, 1 - (lu + 0.02) / S)), min(uvwin[1], max(0.0, 1 - (lv + 0.02) / S))
  tone = tone or stone_tone(r)
  grid = []
  for u in cols:
    colv = []
    for v in sv:
      du, dv = UVd(u, v); s_, t_ = (u - a) / lu, (v - c) / lv
      du += (1 - s_) * (lb + (lt_ - lb) * t_) - s_ * (rb + (rt - rb) * t_)
      dv += (1 - t_) * (bl + (br - bl) * s_) - t_ * (tl + (tr - tl) * s_)
      if not straddle and (abs(u - a) < 1e-9 or abs(u - b) < 1e-9) and (abs(v - c) < 1e-9 or abs(v - d) < 1e-9):   # round the corners: field stones, not bricks
        du += (0.3 if abs(u - a) < 1e-9 else -0.3) * iu; dv += (0.3 if abs(v - c) < 1e-9 else -0.3) * iv
      uu, vv = u + du, v + dv; w = W(u, v)
      y = side * (half(vv) + w); p = (uu - shift, y, vv)
      rim = 1.0 if (abs(u - a) < 1e-9 or abs(u - b) < 1e-9 or abs(v - c) < 1e-9 or abs(v - d) < 1e-9) else 0.0
      colr = wcol(tone, uu, y, vv, 0.0, side > 0, per, rim)
      colv.append((mb.v(p), AT.uv('stone', ou + (uu - a) / S, ov + (vv - c) / S), colr, p))
    grid.append(colv)
  for i in range(len(cols) - 1):
    for j in range(3):
      q = [grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]]
      if side > 0: q = q[::-1]
      mb.f([x[0] for x in q], [x[1] for x in q], [x[2] for x in q])
  for ci, x in ((0, pa), (len(cols) - 1, pb)):   # cut ends get a cap (inside a joined run it faces its twin)
    if x in (a, b): continue
    q = [grid[ci][j] for j in range(4)]
    if (ci == 0) == (side < 0): q = q[::-1]
    # cap uv: a window of the scan over (depth, height) - the column's own uvs collapse to a line
    uvc = [AT.uv('stone', ou + 0.3 + abs(e[3][1]) - HT, ov + (e[3][2] - c) / S) for e in q]
    mb.f([e[0] for e in q], uvc, [e[2] for e in q], flat=True)
  return max(tl, tr), straddle

def wall_faces(mb, AT, keep=None, through=True):
  """both faces of a 4 m run; keep(u, v) -> False drops a stone (breach). Returns the course tables."""
  tabs = {}
  for side, seed in ((-1, SEED + WOFF), (1, SEED + 77 + WOFF)):
    cs = courses(seed); tabs[side] = cs; r = random.Random(seed * 3)
    for k, (c, d, stones) in enumerate(cs):
      for si, (a, b) in enumerate(stones):
        rs = random.Random(seed * 1000 + k * 100 + si)
        bulge = rs.uniform(0.012, 0.045)
        if through and k == 2 and si % 3 == 1: bulge = 0.065   # through-stones stand proud
        uvwin = (rs.uniform(0, 0.25), rs.uniform(0, 0.55)); tone = stone_tone(rs)
        kp = keep(((a + b) / 2) % L, (c + d) / 2, side) if keep else True
        if not kp: continue
        if kp == 2: bulge += 0.045; tone = mul3(tone, (0.85, 0.85, 0.85))   # breach edge: stones half pulled out
        # some short stones are two thin ones laid in the course height (breaks the brick look)
        rows = [(c, d)]
        if (b - a) < 2.0 * (d - c) and rs.random() < 0.12 and bulge < 0.06 and (d - c) > 0.2:   # thin split stones read as yellow cards: fewer, only in tall courses
          m = c + (d - c) * rs.uniform(0.4, 0.6); rows = [(c, m), (m, d)]
        for ri, (c_, d_) in enumerate(rows):
          if ri: tone = stone_tone(rs); uvwin = (rs.uniform(0, 0.25), rs.uniform(0, 0.55))
          for (pa, pb, sh) in wrapped(a, b):
            cut = (pa + sh, pb + sh) if (pb - pa) < (b - a) - 1e-9 else ()
            gap, strad = face_stone(mb, AT, side, a, b, c_, d_, rs, bulge, cut=cut, shift=sh, uvwin=uvwin, tone=tone)
            if gap > 0.035 and not strad and (b - a) > 0.26 and ri == len(rows) - 1 and not cut:   # pinning stone in the gap a sunk top leaves
              face_stone(mb, AT, side, a + 0.22 * (b - a), b - 0.22 * (b - a), d_ - 0.85 * gap, d_ + 0.004, rs, 0.006, shift=sh, uvwin=(rs.uniform(0, .4), rs.uniform(0, .6)), tone=mul3(stone_tone(rs), (0.85, 0.85, 0.85)))
  return tabs

def core(mb, AT, x0=0.0, x1=L, top=None, rnd=None):
  """hearting behind the joints (dark), a prism; top(x) a broken profile for the breach (sampled)"""
  rnd = rnd or random.Random(4)
  hz = lambda z: half(z) - CORE_W
  HC = (0.50, 0.47, 0.43)   # hearting (mid-grey: 0.36 read as a black void through the breach): small stones packed in the dark between the faces (the stone scan, dark)
  if top is None:
    zt = HF + 0.02
    for side in (-1, 1):
      P = [Vector((x0, side * hz(0), 0)), Vector((x1, side * hz(0), 0)), Vector((x1, side * hz(zt), zt)), Vector((x0, side * hz(zt), zt))]
      if side > 0: P = [P[1], P[0], P[3], P[2]]
      kit.quad_grid(mb, AT, 'stone', P, Vector((0, side, 0.3 * 1)).normalized(), HC, rnd)
    kit.quad_grid(mb, AT, 'stone', [Vector((x0, -hz(zt), zt)), Vector((x1, -hz(zt), zt)), Vector((x1, hz(zt), zt)), Vector((x0, hz(zt), zt))], Vector((0, 0, 1)), HC, rnd)
    for x, sgn in ((x0, -1), (x1, 1)):
      P = [Vector((x, -hz(0), 0)), Vector((x, hz(0), 0)), Vector((x, hz(zt), zt)), Vector((x, -hz(zt), zt))]
      if sgn < 0: P = [P[1], P[0], P[3], P[2]]
      kit.quad_grid(mb, AT, 'stone', P, Vector((sgn, 0, 0)), HC, rnd)
    return
  # slices every 0.1 m plus a 12 mm riser wherever the (stepped) top jumps, so broken courses read as steps
  xs = set(round(x0 + (x1 - x0) * i / 40, 5) for i in range(41)); prev = top(x0); fine = 800
  for i in range(1, fine + 1):
    x = x0 + (x1 - x0) * i / fine; z = top(x)
    if abs(z - prev) > 0.05: xs.add(round(x - 0.006, 5)); xs.add(round(x + 0.006, 5))
    prev = z
  for k in range(1, 5): xs.add(round(0.85 * k, 5))   # uv repeat breaks (world-mapped below)
  xs = sorted(x for x in xs if x0 <= x <= x1)
  def wf(P, n, col, a1, a2):   # world-mapped uv (continuous across slices; the per-face random windows striped them)
    nn = (P[1] - P[0]).cross(P[3] - P[0])   # axes from the face's own normal: risers (x-facing) mapped on (y, z),
    if nn.length > 1e-9:                    # the x-mapped ones read as stretched plywood (review 23 Dec)
      ax = max(range(3), key=lambda i: abs(nn[i])); a1, a2 = [i for i in range(3) if i != ax]
    k = math.floor(((P[0][a1] + P[1][a1] + P[2][a1] + P[3][a1]) / 4) / 0.85)
    uvs = [AT.uv('stone', (p[a1] - k * 0.85) / 0.9, min(0.98, max(0.0, p[a2] + (0.45 if a2 != 2 else 0.0)) / (0.9 if a2 != 2 else 1.0))) for p in P]
    mb.f([mb.v(p) for p in P], uvs, [col] * 4, flat=True)
  # front/back sloping faces and a rubble top following top(x)
  for side in (-1, 1):
    for i in range(len(xs) - 1):
      xa, xb = xs[i], xs[i + 1]; za, zb = top(xa), top(xb)
      P = [Vector((xa, side * hz(0), 0)), Vector((xb, side * hz(0), 0)), Vector((xb, side * hz(zb), zb)), Vector((xa, side * hz(za), za))]
      n = Vector((0, side, 0))
      if side > 0: P = P[::-1]
      wf(P, n, HC, 0, 2)
  for i in range(len(xs) - 1):
    xa, xb = xs[i], xs[i + 1]; za, zb = top(xa), top(xb)
    P = [Vector((xa, -hz(za), za)), Vector((xa, hz(za), za)), Vector((xb, hz(zb), zb)), Vector((xb, -hz(zb), zb))][::-1]
    # rubble fill on top, in three strips across the width with the inner edges wandering in x (a single quad per slice
    # made every step riser one flat cut plane: plywood); colour mid-grey hearting, not black
    def jx(x, f): return 0.0 if (f in (0, 3) or x < x0 + 0.05 or x > x1 - 0.05) else 0.03 * (vn(round(x / 0.04) * 0.37, f * 1.7, 0.5, 91) - 0.5) * 2
    def pt(x, z, f): return Vector((x + jx(x, f), (-1 + 2 * f / 3) * hz(z), z))
    for f in range(3):
      P = [pt(xa, za, f), pt(xb, zb, f), pt(xb, zb, f + 1), pt(xa, za, f + 1)]
      wf(P, None, (0.48, 0.45, 0.41), 0, 1)
  for x, rev in ((x0, True), (x1, False)):
    z = top(x); P = [Vector((x, -hz(0), 0)), Vector((x, hz(0), 0)), Vector((x, hz(z), z)), Vector((x, -hz(z), z))]
    if rev: P = P[::-1]
    kit.face_uv(mb, AT, 'stone', P, Vector((-1 if rev else 1, 0, 0)), HC, rnd)

# ------------------------------------------------------------------ coping (stones on edge across the top)
def coping_layout(seed=None):
  seed = SEED + 5 + WOFF if seed is None else seed; r = random.Random(seed); ts = []; tot = 0.0
  while tot < L:
    t = r.uniform(0.07, 0.15); g = r.uniform(0.012, 0.024); ts.append((t, g)); tot += t + g
  s = L / tot; ts = [(t * s, g * s) for t, g in ts]; out = []; x = ts[0][1] / 2
  for i, (t, g) in enumerate(ts):
    out.append((x, x + t, random.Random(seed * 7 + i))); x += t + g
  return out

def cope_stone(mb, AT, x0, x1, r, z0=HF, hmul=1.0, tilt=0.0, yo=None):
  W = r.uniform(0.47, 0.55); yo = r.uniform(-0.025, 0.025) if yo is None else yo; h = r.uniform(0.20, 0.31) * hmul
  rr = [r.uniform(0.72, 1.0) for _ in range(5)]
  poly = [(yo - W / 2, z0), (yo + W / 2, z0), (yo + W / 2, z0 + h * rr[0] * 0.8), (yo + W * 0.28, z0 + h * rr[1]), (yo + W * 0.02, z0 + h * rr[2]),
          (yo - W * 0.26, z0 + h * rr[3]), (yo - W / 2, z0 + h * rr[4] * 0.8)]
  if tilt:
    cz = z0; poly = [(y, cz + (z - cz)) for y, z in poly]
  tone = stone_tone(r); tone = mul3(tone, (0.92, 0.92, 0.92))
  def cf(p, n):
    nz = n.z if n is not None else 0.0
    return wcol(tone, p.x, p.y, p.z, nz + 0.35, p.y > 0, L)
  kit.prism(mb, AT, 'stone', poly, x0, x1, tone, r, caps=True, colfn=cf, along=(0, 1, 0))
  return h

def coping(mb, AT, keep=None):
  lay = coping_layout(); kp = [not keep or keep((a + b) / 2) for a, b, _ in lay]
  for i, (x0, x1, r) in enumerate(lay):
    if not kp[i]: continue
    if keep and (not kp[i - 1] or not kp[(i + 1) % len(lay)]):   # last cope at a break: a rough loose block, leaning (a flat cut end faced the gap)
      tone = mul3(stone_tone(r), (0.9, 0.9, 0.9)); h = r.uniform(0.2, 0.26)
      kit.rblock(mb, AT, 'stone', ((x0 + x1) / 2, r.uniform(-0.03, 0.03), HF + h / 2), (x1 - x0, r.uniform(0.44, 0.5), h),
                 Matrix.Rotation(r.uniform(-0.12, 0.12), 3, 'X') @ Matrix.Rotation(r.uniform(-0.15, 0.15), 3, 'Z'), tone, r, bevel=0.03, jitter=0.02, skip_bottom=True, scale=0.6,
                 colfn=lambda p, n, t=tone: wcol(t, p.x, p.y, p.z, 0.3, p.y > 0, L))   # scale 0.6: the 0.9 m scan window smeared over a big face
      continue
    cope_stone(mb, AT, x0, x1, r)

# ------------------------------------------------------------------ variants
def tw_common(kind, extra):
  t = {'kind': 'prop', 'type': 'field_wall', 'frame': 'glTF: Y up, metres; X runs along the wall, origin on the ground at the start end on the centre line',
       'material': 'dry stone (no mortar): coursed face stones, hearting, coping on edge', 'cover': {'height_m': HF, 'blocks': 'rifle fire when crouched behind; cavalry must jump or go round'},
       'faces': {'front': '-Z (glTF), the gun side in the battle layout', 'back': '+Z'}}
  t.update(extra); return t

def build(variant, AT, mat, out):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat = kit.atlas_material(AT)
  ids = {'straight': 'town_stone_wall_straight', 'straight_b': 'town_stone_wall_straight_b', 'breach': 'town_stone_wall_breach', 'end': 'town_stone_wall_end'}
  global WOFF; WOFF = 500 if variant == 'straight_b' else 0
  wid = ids[variant]; root = kit.empty(wid, size=0.5); mb = kit.MB(wid + '_geo'); info = {}
  if variant in ('straight', 'straight_b'):
    wall_faces(mb, AT); core(mb, AT); coping(mb, AT)   # no dirt skirt: a hard-edged strip read as a plank (review batch15)
    kit.empty('snap_start', root, (0, 0, 0), (0, 0, math.pi)); kit.empty('snap_end', root, (L, 0, 0))
    tw = tw_common('straight', {'snap_length_m': L, 'tile_axis': [1, 0, 0], 'height_m': 1.2, 'base_width_m': 2 * HB, 'top_width_m': 0.55,
         'tiling': 'place copies every 4.000 m along +X (snap_end of one = snap_start of the next); straight and breach interchange; end pier attaches at any snap_* of town_stone_wall_end',
         'breaks_to': 'town_stone_wall_breach', 'variants': 'town_stone_wall_straight and town_stone_wall_straight_b are interchangeable (same snaps, other stones): alternate them, the joints do not line up across an A/B seam but there is no gap'})
  elif variant == 'breach':
    c0, c1, zb = 1.25, 2.85, 0.20   # gap: U from 1.25 to 2.85 m, floor at 0.20 m
    def prof(x):   # top of what stands (face courses + core): full height outside [c0, c1], a ragged U down to zb
      t = min(1.0, max(0.0, max(c0 + 0.55 - x, x - (c1 - 0.55)) / 0.55)); t = t * t * (3 - 2 * t)
      return zb + (HF + 0.02 - zb) * t + 0.12 * (vn(x, 0, 0.16, 31) - 0.5) * (t < 0.98)
    def keep(u, v, side):   # stones right at the break stand half pulled out (2)
      if not v + 0.05 < prof(u): return False
      return 2 if (prof(u) < HF - 0.05 and prof(u) - v < 0.30) else True
    wall_faces(mb, AT, keep=keep)
    def ctop(x):   # stepped like broken courses (a smooth slope read as a lit ramp)
      t = min(HF + 0.02, max(0.10, prof(x) - (0.16 - 0.06 * vn(x, 1, 0.12, 41)) * (1 - sstep(HF - 0.06, HF + 0.015, prof(x)))))
      return t if t >= HF + 0.01 else 0.10 + math.floor((t - 0.10) / 0.15) * 0.15
    core(mb, AT, top=ctop)   # hearting stays behind the stones left standing
    # loose hearting stones lying on the broken steps (the bare stepped section read as a clean staircase)
    rr = random.Random(99); x = c0 - 0.2
    while x < c1 + 0.2:
      z = ctop(x); x += rr.uniform(0.09, 0.15)
      if z > HF or z < 0.12: continue
      for _ in range(2):
        sx, sy, sz = rr.uniform(0.10, 0.18), rr.uniform(0.10, 0.20), rr.uniform(0.05, 0.09)
        cy = rr.uniform(-0.12, 0.12); yaw = rr.uniform(-0.8, 0.8); M = Matrix.Rotation(yaw, 3, 'Z'); cx = x + rr.uniform(-0.03, 0.03)
        zz = min(ctop(cx - 0.05), ctop(cx), ctop(cx + 0.05))
        pts = [M @ Vector((ix * sx / 2, iy * sy / 2, 0)) + Vector((cx, cy, zz - 0.01)) for ix, iy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        pts += [M @ Vector((ix * sx / 2 * 0.8, iy * sy / 2 * 0.8, sz)) + Vector((cx, cy, zz - 0.01)) for ix, iy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        t_ = mul3(stone_tone(rr), (0.75, 0.73, 0.7))
        kit.box_faces(mb, AT, 'stone', pts, t_, rr, skip=(0,), colfn=lambda p, n, t=t_: wcol(t, p.x, p.y, p.z, 0.0, False, L))
    coping(mb, AT, keep=lambda x: min(prof(x - 0.1), prof(x), prof(x + 0.1)) >= HF + 0.015)   # no copes cantilevered over the break
    rubble(mb, AT, c0, c1, prof)
    break_ends(mb, AT, c0, c1, prof)
    kit.empty('snap_start', root, (0, 0, 0), (0, 0, math.pi)); kit.empty('snap_end', root, (L, 0, 0))
    kit.empty('breach', root, ((c0 + c1) / 2, 0, zb))
    tw = tw_common('breach', {'snap_length_m': L, 'tile_axis': [1, 0, 0], 'height_m': 1.2, 'base_width_m': 2 * HB,
         'breach': {'from_x_m': c0, 'to_x_m': c1, 'floor_m': zb, 'node': 'breach', 'passable': 'infantry and horses cross at the breach'},
         'debris': 'fallen stones and copes on the ground, most on the back (+Z glTF) side', 'replaces': 'town_stone_wall_straight',
         'tiling': 'same 4.000 m ends as town_stone_wall_straight: swap a straight for this one when the cannon hits it'})
  else:
    tw = pier(mb, AT, root)
  ob = kit.to_blender(mb, mat, root, sharp_deg=50)
  n = kit.tris_of(root); tw['tris'] = n; root['tw'] = json.dumps(tw)
  assert (250 if variant == 'end' else 2000) <= n <= 5200, ('WALL_BUDGET', wid, n)
  bpy.context.view_layer.update()
  zs = [v.co.z for v in ob.data.vertices]; xs = [v.co.x for v in ob.data.vertices]
  assert min(zs) > -1e-4 and min(zs) < 0.003, ('WALL_GROUND', wid, min(zs))
  if variant != 'end':
    assert min(xs) > -1e-6 and max(xs) < L + 1e-6, ('WALL_TILE_BOUNDS', wid, min(xs), max(xs))
  kit.export(root, os.path.join(out, wid + '_raw.glb'))
  json.dump({'id': wid, 'tris': n, 'tw': tw}, open(os.path.join(out, wid + '_build.json'), 'w'), indent=1)
  print('BUILD', wid, n)

def rubble(mb, AT, c0, c1, prof):
  """the blown-out stones: a slumped mound of earth and hearting weighted to the back (+Y, blast from -Y), mixed
  stones half buried in it (bottoms on the ground, so they stand in the mound), chips, a few copes thrown clear."""
  r = random.Random(77); xc = (c0 + c1) / 2; hw = (c1 - c0) / 2 + 0.45
  X0, X1 = max(0.25, c0 - 0.55), min(L - 0.25, c1 + 0.55); Y0, Y1 = -HB - 0.75, HB + 2.0
  def H(x, y):
    fx = max(0.0, 1 - ((x - xc) / (hw + 0.1 * math.sin(y * 3))) ** 2) ** 1.6   # slumps into the ground, no edge
    if y > HB + 0.25: fy = math.exp(-((y - HB - 0.25) / 0.85) ** 2)
    elif y > -HB: fy = 1.0 - 0.25 * (HB + 0.25 - y) / (2 * HB + 0.25)
    else: fy = 0.75 * max(0.0, 1 - (-HB - y) / 0.75) ** 1.5
    h = 0.36 * fx * fy * (0.8 + 0.4 * vn(x, y, 0.25, 61))
    e = min(1.0, (x - X0) / 0.3, (X1 - x) / 0.3, (y - Y0) / 0.3, (Y1 - y) / 0.3)
    return max(0.0, h * max(0.0, e))
  nx, ny = 13, 14
  G = [[Vector((X0 + (X1 - X0) * i / nx, Y0 + (Y1 - Y0) * j / ny, 0)) for j in range(ny + 1)] for i in range(nx + 1)]
  for i in range(nx + 1):
    for j in range(ny + 1):
      p = G[i][j]
      if 0 < i < nx and 0 < j < ny: p.x += r.uniform(-0.04, 0.04); p.y += r.uniform(-0.04, 0.04)
      p.z = H(p.x, p.y)
  def mc(p, n):   # earth at the skirts, dark broken hearting on the crown
    t = sstep(0.05, 0.25, p.z)
    return lerp3((0.66, 0.58, 0.48), (0.46, 0.43, 0.39), t)   # soil-dark (read near-white from 50 m)
  for i in range(nx):
    for j in range(ny):
      P = [G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]]
      continue   # no mound surface: any ground-blend sheet without alpha showed a hard edge (cardboard, review batch15): it drew a dark square on the field
      cell = 'earth' if (P[0].z + P[2].z) / 2 < 0.12 else 'stone'
      S_ = AT.size(cell)[0]; u0, v0 = (P[0].x / S_) % 0.68, (P[0].y / S_) % 0.68
      uvs = [AT.uv(cell, u0 + (p.x - P[0].x) / S_, v0 + (p.y - P[0].y) / S_) for p in P]
      mb.f([mb.v(p) for p in P], uvs, [mc(p, None) for p in P])
  # stones in the mound: mixed sizes, most small, a few big face stones; bottoms on the ground, tops 30-60 % proud
  placed = []
  def ok(x, y, s):
    if not (X0 + s < x < X1 - s and Y0 + s < y < Y1 - s): return False
    if abs(y) < HB + 0.02 and min(prof(x - s), prof(x + s)) > 0.25: return False   # not inside the standing wall
    return all(math.hypot(x - a, y - b) > (s + c) * 0.6 for a, b, c in placed)
  n = t = 0
  while n < 25 and t < 4000:
    t += 1
    back = r.random() < 0.75
    y = (HB + 0.1 + abs(r.gauss(0, 0.9))) if back else (-HB - 0.05 - abs(r.gauss(0, 0.45)))
    if r.random() < 0.25: y = r.uniform(-HB, HB)
    x = r.gauss(xc, hw * 0.7)
    s = r.choice((0.08, 0.10, 0.12, 0.15, 0.18, 0.22, 0.26, 0.32)) if r.random() < 0.85 else r.uniform(0.33, 0.36)   # varied, none wider than ~0.4 m both ways (grounded rim-gap)
    if not ok(x, y, s): continue
    placed.append((x, y, s))
    h = 0.25 * H(x, y); vis = s * r.uniform(0.4, 0.6); top = h + vis   # no mound surface now: stones lie on the ground, a few stacked higher near the wall
    sx, sy = s, s * r.uniform(0.55, 0.85)
    tone = mul3(stone_tone(r), (0.95, 0.93, 0.9))
    kit.rblock(mb, AT, 'stone', (x, y, top / 2), (sx, sy, top), Matrix.Rotation(r.uniform(0, math.pi), 3, 'Z'), tone, r,
               bevel=min(0.04, s * 0.15), jitter=min(0.02, s * 0.06), skip_bottom=True, scale=0.65,
               colfn=lambda p, nn, tt=tone: wcol(tt, p.x, p.y, p.z, 0.0, False, L))
    n += 1
  # chips and spalls on and beside the mound
  k = t = 0
  while k < 10 and t < 2000:
    t += 1
    x = r.gauss(xc, hw * 0.7); y = r.uniform(-HB - 0.9, HB + 2.3) if r.random() < 0.3 else HB + 0.2 + abs(r.gauss(0, 1.0))
    if not (0.15 < x < L - 0.15) or abs(y) < HB + 0.03: continue
    if any(math.hypot(x - a, y - b) < (c + 0.06) * 0.6 for a, b, c in placed): continue
    s = r.uniform(0.05, 0.10); h = H(x, y); placed.append((x, y, s))
    tone = stone_tone(r)
    kit.rblock(mb, AT, 'stone', (x, y, s * 0.25), (s, s * 0.7, s * 0.5), Matrix.Rotation(r.uniform(0, 3), 3, 'Z'), tone, r,
               bevel=0.012, jitter=0.006, skip_bottom=True)
    k += 1
  # two copes thrown clear of the mound, lying on their sides
  m = t = 0
  while m < 2 and t < 500:
    t += 1; x = r.uniform(c0, c1); y = HB + 1.2 + r.uniform(0, 0.7)
    if not ok(x, y, 0.3) or H(x, y) > 0.02: continue
    placed.append((x, y, 0.3)); tone = mul3(stone_tone(r), (0.9, 0.9, 0.9))
    kit.rblock(mb, AT, 'stone', (x, y, 0.11), (0.48, 0.22, 0.22), Matrix.Rotation(r.uniform(-0.3, 0.3) + (math.pi / 2 if m else 0), 3, 'Z'), tone, r, bevel=0.03, jitter=0.015, skip_bottom=True,
               colfn=lambda p, nn, tt=tone: wcol(tt, p.x, p.y, p.z, 0.0, False, L))   # fresh fall: no moss (a saturated green box)
    m += 1

def break_ends(mb, AT, c0, c1, prof):
  """the broken ends of the standing wall: a through-stone in every band where the courses stop, stepping down into the
  gap, each pulled a little out of line (the core's cut risers read as flat plywood / a black void)"""
  r = random.Random(55); xc = (c0 + c1) / 2; n = 0
  for sgn in (-1, 1):
    z = 0.0
    while z < HF - 0.04:
      h = r.uniform(0.15, 0.23); zm = z + h / 2
      if zm + 0.05 < 0.24: z += h; continue   # the breach floor: kept all along
      xs_ = [c0 - 0.7 + i * 0.01 for i in range(int((xc - c0 + 0.7) / 0.01))] if sgn < 0 else [c1 + 0.7 - i * 0.01 for i in range(int((c1 + 0.7 - xc) / 0.01))]
      xe = None
      for x in xs_:
        if prof(x) > zm + 0.05: xe = x
        else: break
      if xe is None: break
      lb = r.uniform(0.22, 0.34); out = r.uniform(0.02, 0.08)
      x0, x1 = (xe - lb + 0.06, xe + out) if sgn < 0 else (xe - out, xe + lb - 0.06)
      wdt = 2 * half(min(HF, z + h)) - 0.01
      for side in (-1, 1):   # two stones across the width, staggered in and out (one through-stone showed a flat end)
        tone = mul3(stone_tone(r), (0.92, 0.92, 0.92)); o2 = r.uniform(-0.05, 0.05); w2 = wdt / 2 - 0.006
        a0, a1 = (x0 + o2, x1 + o2) if sgn < 0 else (x0 + o2, x1 + o2)
        kit.rblock(mb, AT, 'stone', ((a0 + a1) / 2, side * (w2 / 2 + 0.003), z + (h - 0.006) / 2), (a1 - a0, w2, h - 0.006), Matrix.Rotation(r.uniform(-0.12, 0.12), 3, 'Z'),
                   tone, r, bevel=0.035, jitter=0.02, skip_bottom=True, colfn=lambda p, nn, t=tone: wcol(t, p.x, p.y, p.z, 0.0, False, L))
      n += 1; z += h
  return n

def skirt(mb, AT):
  """dirt at the wall foot, feathered onto the ground (a light line showed where the base met the field)"""
  S = 16
  for side in (-1, 1):
    pts_o = [Vector((L * i / S, side * (HB + 0.10 + 0.06 * vn(L * i / S, side, 0.4, 81, L)), 0.0)) for i in range(S + 1)]
    pts_i = [Vector((L * i / S, side * (HB - 0.01), 0.05)) for i in range(S + 1)]
    for i in range(S):
      P = [pts_o[i], pts_o[i + 1], pts_i[i + 1], pts_i[i]]
      if side > 0: P = P[::-1]
      Se = AT.size('earth')[0]; uv = [AT.uv('earth', 0.05 + (i % 4) * 0.2 + (p.x - L * i / S) / Se, 0.2 + (abs(p.y) - HB + 0.02) / Se) for p in P]
      mb.f([mb.v(p) for p in P], uv, [(0.58, 0.50, 0.42) if p.z < 0.01 else (0.40, 0.36, 0.31) for p in P])

# ------------------------------------------------------------------ end / corner pier
PS, PH = 0.90, 1.42   # pier side, height (top of cap)
def pier(mb, AT, root):
  """square pier: origin at the centre of its +X face on the ground, so a run snapped there continues along +X.
  Four faces of coursed stones with quoins on every corner, a hearting block, a 0.98 m cap slab with a weathered top."""
  r = random.Random(SEED + 9); h = PS / 2; cx = -h   # pier centre at x = -0.45
  # courses (shared by the four faces so the quoins line up), quoins alternate long/short on adjacent faces
  hs = []; z = 0.0; k = 0
  while z < 1.20 - 0.05:
    hh = r.uniform(max(0.14, 0.24 - 0.02 * k), max(0.18, 0.29 - 0.02 * k)); hs.append(hh); z += hh; k += 1
  s = 1.20 / sum(hs); hs = [x * s for x in hs]
  # hearting block (inside the face stones)
  hc = h - CORE_W
  kit.box_faces(mb, AT, 'stone', [(cx - hc, -hc, 0), (cx + hc, -hc, 0), (cx + hc, hc, 0), (cx - hc, hc, 0), (cx - hc, -hc, 1.21), (cx + hc, -hc, 1.21), (cx + hc, hc, 1.21), (cx - hc, hc, 1.21)], (0.3, 0.28, 0.26), r, skip=(0,))
  # stones: every course is a ring of four (or six) through-blocks round the hearting, laid long-and-short: the long
  # blocks run the full face on two opposite faces, the short ones fill between on the other two, turned 90 deg each
  # course (bond breaks the corner joints); the long ones split 55/45 every other course
  z = 0.0; o = Vector((cx, 0, 0)); D = 0.30
  for k, hh in enumerate(hs):
    c, d = z + 0.004, z + hh - 0.004; z += hh
    blocks = []
    for sgn in (-1, 1):
      if k % 2 == 0:   # long on the +-Y faces
        sp = [(-h, h)] if k % 4 == 0 else [(-h, -h + 0.5), (-h + 0.5, h)] if sgn > 0 else [(-h, h - 0.5), (h - 0.5, h)]
        for a0, a1 in sp: blocks.append(((a0, a1), (sgn * h - sgn * D, sgn * h), 'y'))
        blocks.append(((sgn * h - sgn * D, sgn * h), (-h + D, h - D), 'x'))
      else:
        sp = [(-h, h)] if k % 4 == 1 else [(-h, -h + 0.45), (-h + 0.45, h)] if sgn > 0 else [(-h, h - 0.45), (h - 0.45, h)]
        for a0, a1 in sp: blocks.append(((sgn * h - sgn * D, sgn * h), (a0, a1), 'x'))
        blocks.append(((-h + D, h - D), (sgn * h - sgn * D, sgn * h), 'y'))
    for bi, ((x0, x1), (y0, y1), ax) in enumerate(blocks):
      rs = random.Random(k * 131 + bi * 17); g = 0.006
      x0, x1 = sorted((x0, x1)); y0, y1 = sorted((y0, y1))
      x0 += g; x1 -= g; y0 += g; y1 -= g
      # rough field-stone blocks (bevelled, corners jittered): the flat painted box read as a box with lines drawn on
      cx_ = cx + (x0 + x1) / 2 + (rs.uniform(0, 0.012) * (1 if x0 + x1 > 0 else -1)); cy_ = (y0 + y1) / 2 + rs.uniform(-0.006, 0.006)
      tone = mul3(stone_tone(rs), (0.6, 0.6, 0.6))   # a pale cube from 50 m at 0.9
      hb_ = d - c - rs.uniform(0, 0.025)   # stones of the course not all full height (the bond read as brick)
      kit.rblock(mb, AT, 'stone', (cx_, cy_, c + hb_ / 2), (x1 - x0 - rs.uniform(0, 0.03), y1 - y0 - rs.uniform(0, 0.03), hb_), Matrix.Rotation(rs.uniform(-0.04, 0.04), 3, 'Z'), tone, rs, bevel=min(0.045, 0.25 * (d - c)), jitter=0.022, scale=0.55,
                 skip_bottom=True, colfn=lambda p, n, t=tone: wcol(t, p.x, p.y, p.z, (n.z if n is not None else 0) * 0.5, p.y > 0, 0))
  # cap slab: 0.98 m square, 0.16 thick, chamfered top, overhanging all round
  cs = 0.49; z0 = 1.20; t = 0.16; ch = 0.05
  rs = random.Random(3); tone = mul3(stone_tone(rs), (0.55, 0.55, 0.55))   # near-white from 50 m at 0.95: matched to the copes
  cf = lambda p, n: wcol(tone, p.x, p.y, p.z, (n.z if n is not None else 0) + 0.2, p.y > 0, 0)
  bot = [Vector((cx - cs, -cs, z0)), Vector((cx + cs, -cs, z0)), Vector((cx + cs, cs, z0)), Vector((cx - cs, cs, z0))]
  mid = [p + Vector((0, 0, t - ch)) for p in bot]
  top = [Vector((cx + (p.x - cx) * 0.86, p.y * 0.86, z0 + t + rs.uniform(-0.01, 0.012))) for p in bot]
  for i in range(4):
    j_ = (i + 1) % 4
    kit.face_uv(mb, AT, 'stone', [bot[i], bot[j_], mid[j_], mid[i]], (bot[j_] - bot[i]).cross(Vector((0, 0, 1))).normalized(), tone, rs, colfn=cf)
    P = [mid[i], mid[j_], top[j_], top[i]]; n = (P[1] - P[0]).cross(P[3] - P[0]).normalized()
    kit.face_uv(mb, AT, 'stone', P, n, tone, rs, colfn=cf)
  kit.face_uv(mb, AT, 'stone', top, Vector((0, 0, 1)), tone, rs, colfn=cf)
  kit.face_uv(mb, AT, 'stone', bot[::-1], Vector((0, 0, -1)), tone, rs, colfn=cf)
  # snaps: a wall run attaches at the centre of any face, running away from the pier
  for nm, (x, y, yaw) in {'snap_px': (0.0, 0.0, 0.0), 'snap_py': (cx, h, math.pi / 2), 'snap_nx': (cx - h, 0.0, math.pi), 'snap_ny': (cx, -h, -math.pi / 2)}.items():
    kit.empty(nm, root, (x, y, 0), (0, 0, yaw))
  return tw_common('end', {'type': 'field_wall_pier', 'frame': 'glTF: Y up, metres; origin on the ground at the centre of the +X face (snap_px); the pier spans x -0.90..0',
                           'footprint_m': [PS, PS], 'height_m': PH, 'cap_m': 0.98,
                           'snaps': {'snap_px': 'a run starts here along +X', 'snap_py': 'a run along -Z (glTF) from the side face (corner)', 'snap_nx': 'a run along -X', 'snap_ny': 'a run along +Z (glTF)'},
                           'tiling': 'put a town_stone_wall_straight with its origin on a snap_* empty, its +X along the empty\'s +X: the wall end (0.66 m thick) lands inside the pier face (0.90 m)'})

if __name__ == '__main__':
  A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
  cells, out = A[0], A[1]; vs = A[2:] or ['straight', 'straight_b', 'breach', 'end']
  os.makedirs(out, exist_ok=True); AT = kit.Atlas(cells)
  for v in vs: build(v, AT, None, out)

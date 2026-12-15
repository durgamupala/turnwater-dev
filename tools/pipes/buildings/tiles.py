# Clay tile and slate roofs as they are laid and as they age (era III houses; house.py, ROOF_PIECES). A course of
# full-length strips reads as corrugated sheet; a real old roof is hundreds of separate pieces:
#   - courses that are never quite even: each row's exposed length varies a little, and its lower line wavers and sags
#     between the rafters
#   - pieces laid half-bond with dark joints between them; random widths for slate, near-even handmade plain tiles with
#     a slight camber; every piece sits a touch askew (a corner lifted, a degree of twist)
#   - chipped pieces (a lower corner broken off) and the odd slipped one, slid a few cm down the roof out of its row,
#     leaving a dark slot where it was
#   - moss and lichen where they really grow: moss thick on the shaded pitch, along the lower edges and in the joints
#     where water lingers, heaviest near the eaves; pale lichen spots on the sunny pitch
#   - a mortared ridge: half-round ridge tiles bedded in lime mortar, a ragged mortar fillet showing under both edges
#     and a mortar joint between every ridge tile
# Colour work goes to a vertex float_color layer 'tint' (rgb multiplier) that house.py folds into COLOR_0.
# Roof-local coordinates: u along the ridge, v across (0 = eave line of side 0 ... span), z up; deck(v) = z of the deck
# top surface at v; P3(u, v, z) -> world point.
import math, random
from mathutils import Vector, noise

def _n(x, y, s): return noise.noise(Vector((x, y, s)))

class Roof:
  def __init__(self, bm, uv, P3, u0, u1, v_e, v_r, deck, mi, seed=1, course=0.25, t=0.025, slate=False, shade=(0.6, 0.6), holes=(), tile=1.0):
    self.bm, self.uv, self.P3, self.u0, self.u1, self.v_e, self.v_r, self.deck, self.mi = bm, uv, P3, u0, u1, v_e, v_r, deck, mi
    self.seed, self.course, self.t, self.slate, self.shade, self.holes, self.tile = seed, course, t, slate, shade, list(holes), tile
    self.rnd = random.Random(seed * 131 + 17)
    self.tl = bm.verts.layers.float_color.get('tint') or bm.verts.layers.float_color.new('tint')   # before any vertex is made here
    self.n = {'pieces': 0, 'chipped': 0, 'slipped': 0, 'skipped': 0}
  # ---- one piece: a closed wedge on the deck, thick at its lower (butt) edge, thin where the next course covers it
  def piece(self, side, ua, ub, sa, sb, lift=(0.0, 0.0), chip=None, slip=0.0, moss=0.0, lichen=None):
    """ua..ub along the ridge, sa..sb distance up the slope from this side's eave line (sa = butt edge)"""
    run = self.v_r - self.v_e; L = math.hypot(run, self.deck(self.v_r) - self.deck(self.v_e)); k_ = run / L
    def V(s): return (self.v_e + s * k_) if side == 0 else (2 * self.v_r - self.v_e - s * k_)   # horizontal v of slope distance s
    sa -= slip; sb -= slip
    t0 = self.t * (1.0 + 0.15 * self.rnd.uniform(-1, 1)); t1 = 0.006
    # outline in (u, s): butt edge first; a chipped piece loses one butt corner
    if chip == 'l': out = [(ua + 0.04, sa), (ub, sa), (ub, sb), (ua, sb), (ua, sa + 0.035)]
    elif chip == 'r': out = [(ua, sa), (ub - 0.04, sa), (ub, sa + 0.035), (ub, sb), (ua, sb)]
    else: out = [(ua, sa), (ub, sa), (ub, sb), (ua, sb)]
    camber = 0.0 if self.slate else 0.006   # plain clay tiles are cambered across their width
    def Z(u, s, top):
      v = V(s); z = self.deck(v) + 0.002
      if not top: return v, z + (0.004 if slip else 0.0)
      f = (s - sa) / max(1e-6, sb - sa); th = t0 + (t1 - t0) * f
      lu = (u - ua) / max(1e-6, ub - ua)
      return v, z + th + lift[0] * (1 - lu) * (1 - f) + lift[1] * lu * (1 - f) + camber * math.sin(math.pi * lu) + (self.t * 0.8 if slip else 0.0)
    ou, ov = self.rnd.random() * 7.0, self.rnd.random() * 7.0   # each piece shows its own patch of the scan
    bot, top = [], []
    for u, s in out:
      v, z = Z(u, s, False); bot.append(self.bm.verts.new(self.P3(u, v, z)))
      v, z = Z(u, s, True); top.append(self.bm.verts.new(self.P3(u, v, z)))
    # colour: moss in the joints and along the butt (where water sits), lichen spots, each piece its own tone
    tone = 1.0 + 0.09 * self.rnd.uniform(-1, 1)
    for i, (u, s) in enumerate(out):
      butt = 1.0 if s < sa + 0.05 else 0.35
      edge = 1.0 if (abs(u - ua) < 0.02 or abs(u - ub) < 0.02) else 0.6
      m = max(0.0, min(1.0, moss * butt * edge * (0.7 + 0.6 * max(0.0, _n(u * 3.0, s * 3.0, self.seed + 31)))))
      r, g, b = tone, tone * (1.0 - 0.01 * self.rnd.random()), tone
      r, g, b = r * (1 - 0.48 * m), g * (1 - 0.3 * m), b * (1 - 0.62 * m)   # moss: dark olive green
      if lichen is not None and i == lichen: r, g, b = r * 1.2, g * 1.18, b * 1.02   # a pale yellow-grey lichen rosette
      for vv in (bot[i], top[i]): vv[self.tl] = (max(0.05, r), max(0.05, g), max(0.05, b), 1.0)
    n = len(out); fs = []
    fs.append(self.bm.faces.new(top)); fs.append(self.bm.faces.new(bot[::-1]))
    for i in range(n):
      j = (i + 1) % n; fs.append(self.bm.faces.new((bot[i], bot[j], top[j], top[i])))
    cen = sum((v.co for v in bot + top), Vector()) / (2 * n)
    for f in fs:
      f.material_index = self.mi; f.normal_update()
      if f.normal.dot(f.calc_center_median() - cen) < 0: f.normal_flip()
      for l in f.loops:   # top: u along ridge, v up the slope; sides: planar by dominant axis (small faces)
        co = l.vert.co; nn = f.normal
        if abs(nn.z) > 0.5: l[self.uv].uv = (ou + co.x / (2.5 * self.tile), ov + co.y / (2.5 * self.tile))
        elif abs(nn.x) > abs(nn.y): l[self.uv].uv = (ou + co.y / (2.5 * self.tile), ov + co.z / (2.5 * self.tile))
        else: l[self.uv].uv = (ou + co.x / (2.5 * self.tile), ov + co.z / (2.5 * self.tile))
    self.n['pieces'] += 1
  def slope(self, side):
    """lay one pitch: courses from the eave up, half bond, verge ends staggered"""
    rnd = self.rnd; S = self.seed + side * 17
    run = self.v_r - self.v_e; L = math.hypot(run, self.deck(self.v_r) - self.deck(self.v_e))
    shade = self.shade[side]
    s = 0.0; row = 0; rows = []
    while s < L - 0.02:
      h = self.course * (1.0 + 0.09 * rnd.uniform(-1, 1)); s1 = min(L, s + h)
      if L - s1 < self.course * 0.45: s1 = L   # the top course runs up under the ridge
      rows.append((s, s1)); s = s1; row += 1
    W = (0.17, 0.33) if self.slate else (0.165, 0.175)   # random-width slates; plain tiles near even (handmade)
    for r_, (sa, sb) in enumerate(rows):
      sbx = min(L, sb + 0.02)   # tucks under the next course
      u = self.u0 + (rnd.uniform(0.3, 0.7) * (W[0] + W[1]) / 2 if r_ % 2 else 0.0) + 0.003 * (r_ % 2)
      eave = max(0.0, 1.0 - sa / (L * 0.35))   # moss heaviest in the lower third (water runs down, eaves stay damp)
      first = True
      while u < self.u1 - 0.02:
        w = rnd.uniform(*W); ub_ = min(self.u1 - 0.003 * (r_ % 2), u + w)
        if self.u1 - ub_ < 0.06: ub_ = self.u1 - 0.003 * (r_ % 2)
        ua_ = u if not first else self.u0 + 0.003 * (r_ % 2); first = False
        gap = rnd.uniform(0.003, 0.007)
        # course line wavers and sags a little between rafters (~0.45 m centres)
        wv = 0.012 * _n(ua_ * 0.5, r_ * 0.37, S) + 0.004 * math.sin(math.pi * ((ua_ - self.u0) % 0.45) / 0.45)
        uc = (ua_ + ub_) / 2; vc = (self.v_e + (sa + sb) / 2 * run / L) if side == 0 else (2 * self.v_r - self.v_e - (sa + sb) / 2 * run / L)
        if any(a - 0.04 < uc < b + 0.04 and c - 0.04 < vc < d + 0.04 for a, b, c, d in self.holes): self.n['skipped'] += 1; u = ub_ + gap; continue   # cut round the stack: it covers the hole
        lift = (max(0.0, rnd.gauss(0.0, 0.0025)), max(0.0, rnd.gauss(0.0, 0.0025)))
        chip = None
        if rnd.random() < (0.05 if self.slate else 0.035) and ub_ - ua_ > 0.12: chip = rnd.choice('lr'); self.n['chipped'] += 1
        slip = 0.0
        if r_ > 0 and r_ < len(rows) - 1 and rnd.random() < 0.012: slip = rnd.uniform(0.04, 0.09); self.n['slipped'] += 1
        mpatch = max(0.0, _n(uc * 0.7, sa * 0.7, S + 41) + 0.25)   # moss grows in patches, not evenly
        moss = min(1.0, shade * (0.35 + 1.1 * eave) * (0.4 + 1.4 * mpatch))
        lichen = rnd.randrange(4) if (rnd.random() < (1.0 - shade) * 0.18) else None
        self.piece(side, ua_ + gap / 2, ub_ - gap / 2, sa + wv, sbx + wv * 0.3, lift, chip, slip, moss, lichen)
        u = ub_ + gap
    return len(rows)

def ridge(bm, uv, P3, u0, u1, zt, mi_tile, mi_mortar, seed=1, slope=0.8, r=0.13, seg=0.34, tile=1.0, tint=True, gaps=()):
  """Half-round ridge tiles along u (centre line v = 0, P3 takes (u, dv, z) with dv across the ridge), bedded in lime
  mortar: a ragged fillet under both edges and a mortar joint between tiles. zt(dv) = z of the roof covering top at
  dv from the ridge line; slope = tan(pitch)."""
  rnd = random.Random(seed * 71 + 3); tl = bm.verts.layers.float_color.get('tint') or bm.verts.layers.float_color.new('tint')
  zc = zt(0.0) - r * slope * 0.55;   # sunk so the edges come down toward the pitch (mortar fills the rest)
  th = 0.017; NS = 10; n = 0
  def shell(ua, ub, rr, dz, tilt):
    vs = []
    for uu in (ua, ub):
      ring = []
      for i in range(NS + 1):
        a = math.pi * i / NS
        for R in (rr, rr - th):
          ring.append(bm.verts.new(P3(uu, R * math.cos(a), zc + dz + R * math.sin(a) + tilt * (uu - (ua + ub) / 2))))
      vs.append(ring)
    fs = []
    A, B = vs
    for i in range(NS):
      o0, i0, o1, i1 = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
      fs.append(bm.faces.new((A[o0], A[o1], B[o1], B[o0])))      # outer
      fs.append(bm.faces.new((A[i1], A[i0], B[i0], B[i1])))      # inner
      fs.append(bm.faces.new((A[o0], A[i0], A[i1], A[o1])))      # end a
      fs.append(bm.faces.new((B[o1], B[i1], B[i0], B[o0])))      # end b
    for o_, i_ in ((0, 1), (2 * NS, 2 * NS + 1)):                 # the two long edges
      fs.append(bm.faces.new((A[o_], B[o_], B[i_], A[i_])))
    return fs, [v for ring in vs for v in ring]
  allf = []
  u = u0 - 0.03
  gaps = [(a - 0.02, b + 0.02) for a, b in gaps]
  ingap = lambda a, b: any(a < gb and b > ga for ga, gb in gaps)
  while u < u1 + 0.03:
    ub = min(u1 + 0.03, u + seg * rnd.uniform(0.97, 1.03))
    if u1 + 0.03 - ub < 0.12: ub = u1 + 0.03
    hit = [g for g in gaps if u < g[1] and ub > g[0]]
    if hit:
      ga, gb = hit[0]
      if ga - u > 0.1: ub = ga   # a short tile up to the stack
      else: u = gb; continue      # the stack takes the ridge here
    fs, vs = shell(u + 0.006, ub - 0.006, r * rnd.uniform(0.98, 1.02), rnd.uniform(-0.004, 0.004), rnd.uniform(-0.01, 0.01))
    tone = 1.0 + 0.1 * rnd.uniform(-1, 1)
    for v in vs: v[tl] = (tone, tone * 0.99, tone * 0.97, 1.0)
    for f in fs: f.material_index = mi_tile
    allf += fs; u = ub; n += 1
  # mortar: a lumpy bed along each side, from under the tile edge out onto the covering, and the joints between tiles
  mf = []; step = 0.06; nu = max(2, int((u1 - u0 + 0.06) / step))
  runs = []; lo_ = u0 - 0.03
  for ga, gb in sorted(gaps) + [(u1 + 0.03, u1 + 0.03)]:
    if ga - lo_ > 0.05: runs.append((lo_, ga))
    lo_ = max(lo_, gb)
  for (ra, rb), sd in [(rr_, sd_) for rr_ in runs for sd_ in (-1, 1)]:
    rows = []; nu = max(2, int((rb - ra) / step))
    for k in range(nu + 1):
      uu = ra + (rb - ra) * k / nu
      w = 0.035 + 0.03 * max(0.0, 0.5 + _n(uu * 4.0, sd, seed + 5)) + 0.012 * _n(uu * 13.0, sd, seed + 6)   # ragged outer edge
      a_in = r - th - 0.006; a_out = r + w
      z_top = zc + 0.004; z_out = zt(a_out) + 0.003; z_in = zt(a_in) + 0.002
      pts = [(sd * a_in, z_in), (sd * a_out, z_out), (sd * (r + 0.012), zc - 0.004 + 0.006 * _n(uu * 9.0, sd, seed + 7)), (sd * a_in, z_top)]
      rows.append([bm.verts.new(P3(uu, d_, z_)) for d_, z_ in pts])
    for k in range(nu):
      A, B = rows[k], rows[k + 1]
      for i in range(4):
        j = (i + 1) % 4; mf.append(bm.faces.new((A[i], A[j], B[j], B[i])))
    mf.append(bm.faces.new(rows[0][::-1])); mf.append(bm.faces.new(rows[-1]))
    for rw in rows:
      for v in rw: v[tl] = (1.0, 1.0, 1.0, 1.0)
  for f in mf: f.material_index = mi_mortar
  import bmesh as _bmesh
  _bmesh.ops.recalc_face_normals(bm, faces=allf + mf)   # every tile shell and mortar bed is closed: outward by connectivity
  for f in allf + mf:
    for l in f.loops: co = l.vert.co; l[uv].uv = (co.x / tile + co.z / tile * 0.3, co.y / tile + co.z / tile * 0.7)
  return {'ridge_tiles': n, 'mortar_faces': len(mf)}

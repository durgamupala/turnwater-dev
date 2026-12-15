# Thatch as a craftsman lays it (era I-III roofs; house.py and longhouse.py). Real thatch is a thick soft mass, not a
# board: it swells toward the eave, the eave is dressed to a slanted butt face with a rounded nose and a ragged,
# tufted lower edge that hangs a little below the rafters, the verges roll over the gable edge, an old roof sags
# between its gables, and the ridge is a separate thatch cap: a block-cut ridge roll whose apron edge is cut into a
# pattern, pinned with split-hazel liggers and cross spars. All of it is real geometry so it reads at house distance;
# the scan (thatch_roof_angled) runs down the slope (uv v = distance down the slope).
#
# Roof-local coordinates: u along the ridge, v across (horizontal), z up; P3(u, v, z) -> the caller's world point.
# Side 0 has its eave at v = ve and the ridge at v = vr; side 1 is the mirror (eave at 2 vr - ve). ze, zr: the UNDERSIDE
# (rafter plane) at the eave line and at the ridge, so walls, gables and posts that meet the underside are untouched.
#   body = thatch.Body(u0, u1, ve, vr, ze, zr, T, seed, **opts); body.build(bm, uv, P3, mi, tile)
#   thatch.ridge(bm, uv, P3, body, mi_thatch, (bm_h, uv_h, mi_h), tile)   block-cut ridge; liggers and spars into bm_h
#   body.top(u, v) -> z of the thatch top surface (chimneys and anything set on the roof sit on it)
import math, random
from mathutils import Vector, noise
import craft

def _n(x, y, s): return noise.noise(Vector((x, y, s)))

class Body:
  def __init__(self, u0, u1, ve, vr, ze, zr, T, seed=1, swell=0.18, drop=0.07, nose=0.07, lump=0.03, sag=0.045,
               verge=0.32, du=0.14, ns=14, quiet=(), lip=0.32):
    self.u0, self.u1, self.ve, self.vr, self.ze, self.zr, self.T, self.seed = u0, u1, ve, vr, ze, zr, T, seed
    self.swell, self.drop, self.nose, self.lump, self.sag, self.verge = swell, drop, nose, lump, sag, verge
    self.nu = max(4, int(round((u1 - u0) / du))); self.ns = ns
    self.quiet = list(quiet)   # (u0, u1, v0, v1): no lumps there (a chimney stands on a smooth patch)
    self.lip = lip   # the underside dips below the rafter plane only within `lip` (horizontal) of the eave line: keep it clear of the walls
    self.run = vr - ve; self.slope = math.hypot(self.run, zr - ze)
  def s_of(self, v):
    """0 at either eave line, 1 at the ridge"""
    return max(0.0, min(1.0, (v - self.ve) / self.run if v <= self.vr else (2 * self.vr - self.ve - v) / self.run))
  def under(self, v): return self.ze + (self.zr - self.ze) * self.s_of(v)
  def _quiet(self, u, v):
    k = 1.0
    for a, b, c, d in self.quiet:
      du_ = max(a - u, 0.0, u - b); dv_ = max(c - v, 0.0, v - d); k = min(k, min(1.0, math.hypot(du_, dv_) / 0.6))
    return k
  def thick(self, u, v):
    s = self.s_of(v); S = self.seed
    t = self.T * (1.0 + self.swell * (1.0 - s) ** 2)
    e = min(u - self.u0, self.u1 - u) / self.verge                        # verge roll: rounded over the gable edge
    if e < 1.0: t *= 0.5 + 0.5 * math.sqrt(max(0.0, 1.0 - (1.0 - max(e, 0.0)) ** 2))
    q = self._quiet(u, v)
    t += q * self.lump * (0.7 * _n(u * 0.55, v * 0.55, S + 0.3) + 0.3 * _n(u * 2.1, v * 1.6, S + 7.1))   # bellies and hollows
    L = self.u1 - self.u0; t -= self.sag * math.sin(math.pi * min(1.0, max(0.0, (u - self.u0) / L))) * (0.35 + 0.65 * s)   # old roof sags mid-length
    return max(self.T * 0.4, t)
  def top(self, u, v): return self.under(v) + self.thick(u, v)
  def build(self, bm, uv, P3, mi, tile=1.6):
    """closed thatch mass over both slopes; returns the faces made"""
    S = self.seed; nu, ns = self.nu, self.ns; faces = []
    us = [self.u0 + (self.u1 - self.u0) * i / nu for i in range(nu + 1)]
    def V(u, v, z): return bm.verts.new(P3(u, v, z))
    ridge_t = [V(u, self.vr, self.top(u, self.vr)) for u in us]
    ridge_b = [V(u, self.vr, self.zr) for u in us]
    sides = []
    for sd in (0, 1):
      sg = 1 if sd == 0 else -1; ve = self.ve if sd == 0 else 2 * self.vr - self.ve
      vrow = lambda s: ve + sg * self.run * s
      top = []; und = []; nose = []
      j_lip = 0.05; j_und = max(0.08, min(self.lip, self.run * 0.3))                     # the lip, then the rafter plane from here up
      su = [j_und / self.run + (1.0 - j_und / self.run) * k / ns for k in range(ns + 1)]
      for i, u in enumerate(us):
        col = []
        for j in range(ns):                                               # row ns = the shared ridge row
          s = j / ns; v = vrow(s); z = self.top(u, v)
          if j == 0: z += 0.045 * _n(u * 2.3, S + 1.7, sd) + 0.025 * _n(u * 6.1, S + 4.2, sd)   # ragged top of the butts
          col.append(V(u, v, z))
        col.append(ridge_t[i]); top.append(col)
        e = min(u - self.u0, self.u1 - u)
        ev = min(1.0, max(0.0, e / 0.25))                                 # at the verge the eave profile closes up
        dr = self.drop * (0.55 + 0.9 * max(0.0, _n(u * 2.7, S + 9.3, sd)) + 0.6 * max(0.0, _n(u * 7.9, S + 3.1, sd))) * ev   # hanging tufts
        no = self.nose * (0.75 + 0.5 * _n(u * 1.4, S + 5.5, sd))
        t0 = self.thick(u, ve)
        nose.append(V(u, ve - sg * no * ev, self.ze + t0 * 0.42 + 0.03 * _n(u * 3.3, S + 2.2, sd)))
        ucol = [V(u, ve + sg * j_lip, self.ze - dr)]
        for k in range(ns):
          s = su[k]; ucol.append(V(u, vrow(s), self.ze + (self.zr - self.ze) * s))
        ucol.append(ridge_b[i]); und.append(ucol)
      sides.append((top, und, nose, su, sg, ve))
    def F(vs, uvs):
      f = bm.faces.new(vs); f.material_index = mi; faces.append(f)
      if uv is not None:
        for l, q in zip(f.loops, uvs): l[uv].uv = (q[0] / tile, q[1] / tile)
      return f
    for top, und, nose, su, sg, ve in sides:
      sl = lambda s: s * self.slope
      for i in range(nu):
        ua, ub = us[i], us[i + 1]
        for j in range(ns):
          sa, sb = j / ns, (j + 1) / ns
          F((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]), ((ua, -sl(sa)), (ub, -sl(sa)), (ub, -sl(sb)), (ua, -sl(sb)))).smooth = True
        F((nose[i], nose[i + 1], top[i + 1][0], top[i][0]), ((ua, 0.25), (ub, 0.25), (ub, 0.0), (ua, 0.0))).smooth = True   # rounded nose
        F((und[i][0], und[i + 1][0], nose[i + 1], nose[i]), ((ua, 0.6), (ub, 0.6), (ub, 0.25), (ua, 0.25)))           # slanted butt face
        for k in range(ns + 1):                                                                                        # lip + underside
          F((und[i][k + 1], und[i + 1][k + 1], und[i + 1][k], und[i][k]), ((ua, k * 0.4), (ub, k * 0.4), (ub, k * 0.4 - 0.4), (ua, k * 0.4 - 0.4)))
      for i, sgn in ((0, -1), (nu, 1)):                                                                                # verge end caps
        col_t, col_u = top[i], und[i]
        F((nose[i], col_t[0], col_u[0]), ((0, 0.3), (0, 0), (0.2, 0.3)))
        for j in range(ns):
          F((col_t[j], col_t[j + 1], col_u[j + 1], col_u[j]), ((j * 0.3, 0), ((j + 1) * 0.3, 0), ((j + 1) * 0.3, 0.4), (j * 0.3, 0.4)))
        F((col_t[ns], col_u[ns + 1], col_u[ns]), ((ns * 0.3, 0), (ns * 0.3, 0.4), (ns * 0.3 - 0.3, 0.4)))
    import bmesh
    bmesh.ops.recalc_face_normals(bm, faces=faces)
    return faces

def ridge(bm, uv, P3, body, mi, hazel, tile=1.6, apron=1.0, roll_w=0.26, roll_h=0.17, bay=0.78, point=0.22, at=0.11, seed=None, gaps=()):
  """hazel = (bm, uv, material index) the liggers and spars go into (their own object). gaps: (u0, u1) spans the ridge stops short of (a chimney through the ridge); one cap per remaining run"""
  runs = [(body.u0 + 0.04, body.u1 - 0.04)]
  for g0, g1 in sorted(gaps):
    runs = [q for a, b in runs for q in ((a, min(b, g0 - 0.03)), (max(a, g1 + 0.03), b)) if q[1] - q[0] > 0.5]
  F_, H_ = [], []
  for k, (a, b) in enumerate(runs):
    f_, h_ = _ridge_run(bm, uv, P3, body, mi, hazel, tile, apron, roll_w, roll_h, bay, point, at, (body.seed if seed is None else seed) + 31 * k, a, b); F_ += f_; H_ += h_
  return F_, H_

def _ridge_run(bm, uv, P3, body, mi, hazel, tile, apron, roll_w, roll_h, bay, point, at, S, ua, ub):
  """block-cut ridge: a thick thatch cap over the apex, rounded into a roll along the top, its apron cut into points
  (long and short in turn, so the eye reads a rhythm and not a saw blade), pinned by hazel liggers along the roll
  foot and above the points, with a lattice of cross spars between them. Returns (faces, hazel faces)."""
  n = max(8, int(round((ub - ua) / (bay / 10.0))))
  us = [ua + (ub - ua) * i / n for i in range(n + 1)]
  cs = math.cos(math.atan2(body.zr - body.ze, body.run))
  def edge(u):   # apron length down the slope (horizontal run), points tips down
    t = ((u - ua) / bay) % 1.0; k = int((u - ua) / bay); P_ = point * (1.0 if k % 2 == 0 else 0.55)
    return (apron + P_ * (1.0 - abs(2 * t - 1))) * cs
  def ztop(u, v, d, w):   # cap top: sits on the thatch, thicker toward the ridge, the roll a dome over the apex
    zb = body.top(u, v) + 0.006
    th = at * (1.0 - 0.25 * min(1.0, d / max(w, 1e-6)))
    if d < roll_w: th += roll_h * math.sqrt(max(0.0, 1.0 - (d / roll_w) ** 2))
    return zb, zb + th
  faces = []; hz = []
  def F(vs, uvs):
    f = bm.faces.new(vs); f.material_index = mi; faces.append(f)
    if uv is not None:
      for l, q in zip(f.loops, uvs): l[uv].uv = (q[0] / tile, q[1] / tile)
    return f
  apex_b = []; apex_t = []
  for u in us:
    zb, zt = ztop(u, body.vr, 0.0, 1.0); apex_b.append(bm.verts.new(P3(u, body.vr, zb))); apex_t.append(bm.verts.new(P3(u, body.vr, zt)))
  sides = []
  for sd in (0, 1):
    sg = -1 if sd == 0 else 1; B = []; Tp = []
    for i, u in enumerate(us):
      w = edge(u); ds = [roll_w * 0.45, roll_w * 0.8, roll_w, roll_w + (w - roll_w) * 0.35, roll_w + (w - roll_w) * 0.7, w]
      cb = [apex_b[i]]; ct = [apex_t[i]]
      for d in ds:
        v = body.vr + sg * d; zb, zt = ztop(u, v, d, w); cb.append(bm.verts.new(P3(u, v, zb))); ct.append(bm.verts.new(P3(u, v, zt)))
      B.append(cb); Tp.append(ct)
    sides.append((B, Tp))
  for B, Tp in sides:
    m = len(B[0]) - 1
    for i in range(n):
      for k in range(m):
        F((Tp[i][k], Tp[i + 1][k], Tp[i + 1][k + 1], Tp[i][k + 1]), ((us[i], k * 0.3), (us[i + 1], k * 0.3), (us[i + 1], k * 0.3 + 0.3), (us[i], k * 0.3 + 0.3))).smooth = True
        F((B[i][k + 1], B[i + 1][k + 1], B[i + 1][k], B[i][k]), ((us[i], 0), (us[i + 1], 0), (us[i + 1], 0.3), (us[i], 0.3)))
      F((Tp[i][m], Tp[i + 1][m], B[i + 1][m], B[i][m]), ((us[i], 0), (us[i + 1], 0), (us[i + 1], 0.12), (us[i], 0.12)))   # the cut face of the points
    for i in (0, n):
      for k in range(m):
        F((Tp[i][k], Tp[i][k + 1], B[i][k + 1], B[i][k]), ((k * 0.3, 0), (k * 0.3 + 0.3, 0), (k * 0.3 + 0.3, 0.2), (k * 0.3, 0.2)))
  import bmesh
  bmesh.ops.recalc_face_normals(bm, faces=faces)
  # hazel: liggers (long split rods) and cross spars, lying on the cap top, a third of their thickness pressed in
  hb, huv, hmi = hazel; r = 0.013
  def on_cap(u, d, sg):
    w = edge(u); v = body.vr + sg * d; zb, zt = ztop(u, v, d, w); return Vector(P3(u, v, zt + r * 0.6))
  def line(d_of_u, sg, a=ua + 0.06, b=ub - 0.06, step=0.22):
    k = max(2, int((b - a) / step)); return [on_cap(a + (b - a) * i / k, d_of_u(a + (b - a) * i / k), sg) for i in range(k + 1)]
  dl = roll_w + 0.05; dh = apron * cs - 0.1
  for sg in (-1, 1):
    hz.append(craft.rod(hb, huv, line(lambda u: dl, sg), r, hmi, seed=S + sg))
    hz.append(craft.rod(hb, huv, line(lambda u: dh, sg), r, hmi, seed=S + 2 * sg))
    # cross spars: a lattice of diagonals between the two liggers, one pair per bay
    k = 0; u = ua + 0.1
    while u + bay * 0.5 < ub - 0.1:
      for a_, b_ in ((u, u + bay * 0.5), (u + bay * 0.5, u)):
        pts = [on_cap(a_ + (b_ - a_) * t, dl + 0.02 + (dh - dl - 0.04) * t, sg) for t in (0.0, 0.25, 0.5, 0.75, 1.0)]
        hz.append(craft.rod(hb, huv, pts, r * 0.85, hmi, seed=S + k))
      u += bay * 0.5; k += 1
  # one ligger along the crown of the roll
  hz.append(craft.rod(hb, huv, [Vector(P3(u_, body.vr, ztop(u_, body.vr, 0.0, 1.0)[1] + r * 0.6)) for u_ in [ua + 0.06 + (ub - ua - 0.12) * i / 40 for i in range(41)]], r, hmi, seed=S + 11))
  return faces, hz

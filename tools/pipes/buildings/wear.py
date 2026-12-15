# Later-era weathering (eras IV-VII houses, b3 later-exteriors-wear): where water, sun and soot actually mark a house.
# Everything is vertex colour (glTF COLOR_0 multiplies the base colour in the game and in Blender), so a colour can only
# darken or shift hue; pale marks (salt bloom) are made by leaving them clean while the wall round them is sooted/damp.
# Each mark has its own flag, on by default, 0 gives the build without it:
#   WEAR_STREAKS  rain streaks from sill ends, copings and parapet bands (narrow, noisy, fading down the wall)
#   WEAR_MOSS     moss/lichen/algae placed by sun: north faces and north slopes, copings, plinth tops, the damp wall foot
#   WEAR_EDGE     grime and chipping on the external corners (hands, bins, bikes at the foot; dust on the arris)
#   WEAR_MORTAR   brick: patchy darker, greyer brick where water runs (washed-out pointing sits back and holds shadow)
#   WEAR_SOOT     brick (era IV coal smoke): sooted wall, darkest where rain never reaches, black stack top
#   WEAR_EFFLOR   brick: salt bloom at the rising-damp tide line and under leaks (left clean on the sooted, damp wall)
#   WEAR_GUTTER   drips from gutter joints and stop-ends, wet streak behind each downpipe, splash at the shoe
#   WEAR_PAINT    window frames, sashes and fascias: chalked, yellowed paint on sunny faces, worst on bottom rails
#   WEAR_BALCONY  stained render/concrete under balcony slabs (drips off the slab ends, a soft wash under the edge)
import os, math
from mathutils import Vector, noise as _nz

def _f(name): return os.environ.get(name, '1') == '1'

class Wear:
  def __init__(self, era, W, D, N, H, seed, kit, sp, ox, oy):
    self.era, self.W, self.D, self.N, self.H, self.seed = era, W, D, N, H, seed
    self.ox, self.oy = ox, oy
    self.on = era in ('IV', 'V', 'VI', 'VII')
    self.STREAKS, self.MOSS, self.EDGE = _f('WEAR_STREAKS'), _f('WEAR_MOSS'), _f('WEAR_EDGE')
    self.MORTAR, self.SOOT, self.EFFLOR = _f('WEAR_MORTAR'), _f('WEAR_SOOT'), _f('WEAR_EFFLOR')
    self.GUTTER, self.PAINT, self.BALCONY = _f('WEAR_GUTTER'), _f('WEAR_PAINT'), _f('WEAR_BALCONY')
    self.age = {'IV': 1.0, 'V': 0.8, 'VI': 0.8, 'VII': 0.45}.get(era, 0.0)   # how long the weather has had: the newest houses stay cleanest
    ext = str(kit.get('ext', '')); self.brick = 'brick' in ext; self.concrete = 'concrete' in ext
    self.render = any(k in ext for k in ('stucco', 'render', 'plaster'))
    self.plinth_brick = 'brick' in str(kit.get('plinth', ''))
    nd = math.radians(float(sp.get('north_deg', 0.0)))
    self.south = Vector((math.sin(nd), -math.cos(nd), 0.0))   # horizontal unit vector toward the midday sun (north = +y at 0 deg)
    self.zt = N * H
    self.src = []      # streak sources: (ax, u0, wc, out, ztop, half width, length, strength, kind)
    self.cut = []      # (axis, value, zlo, zhi, wc or None): extra cut planes so the narrow marks have vertices
    self.chim = None   # chimney footprint (x0, y0, x1, y1, ztop) in mesh coords
    self.rnd_n = 0

  # ---------------------------------------------------------------- sources, registered by house.py as it builds
  def _r(self, *k): return _nz.noise(Vector((k[0] * 1.37 + self.seed * 3.1, (k[1] if len(k) > 1 else 0.0) * 2.11, 0.53 + self.rnd_n * 0.0)))
  def _add(self, ax, u0, wc, out, ztop, hw, L, k, kind, zlo=None):
    self.src.append((ax, u0, wc, out, ztop, hw, L, k, kind))
    zl = max(-0.05, ztop - L * 2.4) if zlo is None else zlo
    for du in (-hw, 0.0, hw): self.cut.append((ax, u0 + du, zl, ztop + 0.02, wc))
  def sill(self, ax, a0, a1, zs, c):
    """window sill (mesh coords, c = wall face line): dirty water runs off the ends of the sill (its ears) and streaks the wall"""
    if not (self.on and self.STREAKS): return
    out = 1.0 if c > 0 else -1.0
    hw, L, k = {'IV': (0.065, 1.3, 0.42), 'V': (0.06, 1.2, 0.38), 'VI': (0.075, 1.6, 0.38), 'VII': (0.045, 0.8, 0.3)}[self.era]
    for e_, u in enumerate((a0 + hw * 0.6, a1 - hw * 0.6)):
      j = 0.75 + 0.25 * self._r(u, zs)
      self._add(ax, u, c, out, zs - 0.01, hw, L * j, k * self.age * j, 'sill')
  def parapet(self, zb, PB):
    """flat roofs: rain off the coping and the projecting roof band streaks the wall below at irregular joints, heaviest
    at the corners (the band's mitre joints) and long on concrete"""
    if not (self.on and self.STREAKS): return
    W, D = self.W, self.D
    Ls = {'VI': 3.4, 'VII': 1.5}.get(self.era, 2.0); ks = {'VI': 0.4, 'VII': 0.3}.get(self.era, 0.32)
    for ax, wc, L_ in (('x', -D / 2, W), ('x', D / 2, W), ('y', -W / 2, D), ('y', W / 2, D)):
      out = 1.0 if wc > 0 else -1.0; lo = -L_ / 2
      for u in (lo + 0.18, lo + L_ - 0.18):                           # corners
        self._add(ax, u, wc, out, zb - 0.005, 0.16, Ls * 1.2, ks * self.age, 'coping')
      u = lo + 0.9
      while u < lo + L_ - 0.9:
        j = 0.5 + 0.5 * self._r(u, wc)
        if j > 0.38: self._add(ax, u, wc, out, zb - 0.005, 0.09 + 0.1 * j, Ls * (0.45 + 0.7 * j), ks * self.age * (0.5 + 0.6 * j), 'coping')
        u += 1.1 + 1.3 * (0.5 + 0.5 * self._r(u * 0.7, 9.0))
  def eaves(self, ax, wc, u_lo, u_hi, zg):
    """pitched roofs: the gutter on this wall drips at its joints (~every 2 m) and stop-ends; on the north side the drips go green"""
    if not (self.on and self.GUTTER): return
    out = 1.0 if wc > 0 else -1.0
    us = [u_lo + 0.12, u_hi - 0.12]; u = u_lo + 1.9 + 0.3 * self._r(wc, u_lo)
    while u < u_hi - 1.0: us.append(u); u += 1.8 + 0.6 * (0.5 + 0.5 * self._r(u, wc))
    for u in us:
      j = 0.5 + 0.5 * self._r(u * 1.3, zg)
      self._add(ax, u, wc, out, zg, 0.06 + 0.05 * j, 0.6 + 1.1 * j, 0.36 * self.age * (0.6 + 0.6 * j), 'gutter')
  def downpipe(self, ax, u, wc, ztop):
    """a downpipe on the wall face: wet streak behind it (leaking collars) and a splash fan round its shoe"""
    if not (self.on and self.GUTTER): return
    out = 1.0 if wc > 0 else -1.0
    self._add(ax, u, wc, out, ztop, 0.12, 3.0, 0.26 * self.age, 'pipe', zlo=-0.05)
    self._add(ax, u, wc, out, 0.75, 0.3, 0.35, 0.4 * self.age, 'splash', zlo=-0.05)
  def balcony(self, ax, a0, a1, wc, zslab):
    """balcony slab (its underside at zslab): water running off the slab ends stains the wall below in long tails, and a
    soft wash darkens the wall right under the slab's wall edge"""
    if not (self.on and self.BALCONY): return
    out = 1.0 if wc > 0 else -1.0
    for u in (a0 + 0.12, a1 - 0.12):
      j = 0.75 + 0.25 * self._r(u, zslab)
      self._add(ax, u, wc, out, zslab - 0.01, 0.16, 2.6 * j, 0.42 * self.age * j, 'balcony')
    self._add(ax, (a0 + a1) / 2, wc, out, zslab - 0.01, (a1 - a0) / 2, 0.5, 0.22 * self.age, 'wash')
  def chimney(self, x0, y0, x1, y1, ztop):
    self.chim = (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), ztop)

  # ---------------------------------------------------------------- cut planes, before house.py's coarse grid
  def cuts(self, name, bm, bmesh):
    """extra cut planes so a narrow streak has vertices to live on: only faces crossing the plane inside the streak's
    z range and on its wall line are cut (a whole-building plane per streak would triple the wall meshes)"""
    if not self.on or not any(k in name for k in ('walls_ext', 'plinth', 'roof_gables', 'roof_parapet', 'chimney', 'site_wall')): return
    planes = list(self.cut)
    if self.EDGE:   # corners: a band 0.12 m in from each external corner
      for ax, v in (('x', -self.W / 2 + 0.12), ('x', self.W / 2 - 0.12), ('y', -self.D / 2 + 0.12), ('y', self.D / 2 - 0.12)):
        planes.append((ax, v, -0.1, self.zt + 3.0, None))
    zcuts = []
    if (self.EFFLOR or self.MOSS or self.MORTAR) and ('walls_ext' in name or 'plinth' in name): zcuts = [0.15, 0.45, 0.75, 1.05]   # finer near the foot: tide line, algae
    if self.SOOT and self.brick and 'chimney' in name and self.chim: zcuts += [self.chim[4] - 0.6, self.chim[4] - 0.3]
    for ax, v, zlo, zhi, wc in planes:
      i = 0 if ax == 'x' else 1; j = 1 - i
      fs = []
      for f in bm.faces:
        cs = [l.vert.co for l in f.loops]
        lo_, hi_ = min(c[i] for c in cs), max(c[i] for c in cs)
        if not (lo_ + 1e-4 < v < hi_ - 1e-4): continue
        if max(c.z for c in cs) < zlo or min(c.z for c in cs) > zhi: continue
        if wc is not None and min(abs(c[j] - wc) for c in cs) > 0.6: continue
        fs.append(f)
      if not fs: continue
      es = list({e for f in fs for e in f.edges}); vs = list({v_ for f in fs for v_ in f.verts})
      no = Vector((1, 0, 0)) if ax == 'x' else Vector((0, 1, 0)); co = Vector((v, 0, 0)) if ax == 'x' else Vector((0, v, 0))
      bmesh.ops.bisect_plane(bm, geom=vs + es + fs, plane_co=co, plane_no=no)
    for z in zcuts:
      bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, z)), plane_no=Vector((0, 0, 1)))

  # ---------------------------------------------------------------- colour
  def sun(self, n):
    """0 = never sees the sun (north face, steep north slope) .. 1 = faces the midday sun"""
    h = Vector((n.x, n.y, 0.0))
    if h.length < 1e-6: return 0.75 if n.z > 0 else 0.0
    s = h.normalized().dot(self.south) * 0.5 + 0.5
    return max(0.0, min(1.0, s * (1.0 - abs(n.z)) + (0.6 + 0.4 * s) * max(0.0, n.z)))
  def _streak(self, p, n, kinds=None):
    """sum of streak darkness at p on an outward face (0..~0.6) and the strongest kind there"""
    tot, best, bk = 0.0, 0.0, None
    for ax, u0, wc, out, zt_, hw, L, k, kind in self.src:
      if kinds and kind not in kinds: continue
      if p.z > zt_ + 0.01: continue
      u, w = (p.x, p.y) if ax == 'x' else (p.y, p.x); nw = n.y if ax == 'x' else n.x
      if nw * out < 0.5 or abs(w - wc) > 0.12: continue
      du = (u - u0) / hw
      if abs(du) > 2.2: continue
      dz = zt_ - p.z
      across = math.exp(-du * du * 1.6) if kind != 'wash' else max(0.0, 1.0 - max(0.0, abs(du) - 0.85) * 5)
      along = math.exp(-dz / L) * (0.7 + 0.3 * _nz.noise(Vector((u0 * 3.1, p.z * 2.7, self.seed))))
      if kind == 'splash': along = math.exp(-max(0.0, p.z) / 0.3)   # thrown up round the shoe, highest at the ground
      s_ = k * across * along; tot += s_
      if s_ > best: best, bk = s_, kind
    return min(0.65, tot), bk
  def rgb(self, p, n, name, k, tint, ext_face=True):
    """adjust weather_rgb's (k, tint) for an exterior face at p (mesh coords) with normal n in group name"""
    if not self.on or not ext_face: return k, tint
    t = list(tint); a = self.age; sun = self.sun(n)
    fine = _nz.noise(Vector((p.x * 2.9, p.y * 2.9, p.z * 2.9 + self.seed * 5)))
    mid = _nz.noise(Vector((p.x * 0.8, p.y * 0.8, p.z * 0.8 + self.seed * 11)))
    roof = 'roof' in name and 'gutter' not in name and not any(q in name for q in ('gables', 'parapet', 'chimney', 'core'))
    wall = any(q in name for q in ('walls_ext', 'roof_gables', 'roof_parapet', 'roof_core', 'parapet_band', 'plinth', 'site_wall'))
    brickish = (self.brick and ('walls_ext' in name or 'gables' in name or 'chimney' in name or 'parapet' in name)) or (self.plinth_brick and 'plinth' in name) or 'chimney' in name
    vert = abs(n.z) < 0.5
    # -------- streaks (sills, copings, gutters, pipes, balconies)
    sv, kind = self._streak(p, n) if (wall and vert) else (0.0, None)
    wet = sv
    if sv > 0:
      k *= 1.0 - sv
      if kind in ('gutter', 'pipe', 'splash') and sun < 0.35 and self.MOSS:   # north drips grow algae
        g = min(1.0, sv * 2.5); t = [t[0] * (1 - 0.1 * g), t[1] * (1 - 0.01 * g), t[2] * (1 - 0.14 * g)]
      elif self.concrete or self.render:   # dirt in the streak reads grey-brown, not black
        t = [t[0], t[1] * (1 - 0.03 * sv), t[2] * (1 - 0.08 * sv)]
    # -------- moss, lichen, algae by sun
    if self.MOSS:
      if wall and vert and p.z < 1.3:   # damp wall foot: green algae on shaded faces (north, east-ish), less in the sun
        sh = max(0.0, 0.55 - sun) / 0.55
        g = sh * a * math.exp(-max(0.0, p.z) / 0.55) * (0.6 + 0.4 * max(0.0, mid)) * (0.8 if self.brick else 1.0)
        t = [t[0] * (1 - 0.16 * g), t[1] * (1 - 0.04 * g), t[2] * (1 - 0.2 * g)]; k *= 1 - 0.06 * g; wet += 0.2 * g
      if wall and n.z > 0.7:   # tops of copings, parapets, plinth courses, garden walls: lichen/moss cushions, more on the north edge
        sh = 1.0 - 0.7 * sun
        m_ = max(0.0, fine + 0.35) * sh * a
        t = [t[0] * (1 - 0.18 * m_), t[1] * (1 - 0.05 * m_), t[2] * (1 - 0.24 * m_)]; k *= 1 - 0.08 * m_
      if roof:   # slates/tiles: moss and lichen gather on the shaded slope and low on it (water lingers at the eaves)
        sh = max(0.0, 1.0 - sun * 1.25)
        low = max(0.0, 1.0 - max(0.0, p.z - self.zt) / 2.5)
        m_ = max(0.0, mid + 0.25 + 0.35 * fine) * (0.25 + 0.75 * sh) * (0.55 + 0.45 * low) * a
        t = [t[0] * (1 - 0.14 * m_), t[1] * (1 - 0.02 * m_), t[2] * (1 - 0.22 * m_)]; k *= 1 - 0.06 * m_
    # -------- corners: grime and chips at the foot, dust on the arris
    if self.EDGE and wall and vert:
      dx, dy = self.W / 2 - abs(p.x), self.D / 2 - abs(p.y)
      if min(dx, dy) < -0.08: pass   # off the house (garden walls)
      elif dx < 0.2 and dy < 0.25 or dy < 0.2 and dx < 0.25 or (min(dx, dy) < 0.2 and 'gables' in name):
        e_ = min(1.0, max(0.0, 1.0 - min(dx, dy) / 0.13))
        foot = math.exp(-max(0.0, p.z) / 0.9)
        k *= 1 - a * e_ * (0.08 + 0.26 * foot * (0.6 + 0.4 * max(0.0, fine)))
    # -------- brick: soot, washed-out pointing, salt bloom
    if brickish and (wall or 'chimney' in name):
      shelter = 0.0
      if 'walls_ext' in name or 'gables' in name:
        shelter = max(0.0, 1.0 - (self.zt - p.z) / 1.1) if p.z < self.zt + 0.05 else 0.6   # under the eaves; gables half sheltered
      if self.SOOT and self.era == 'IV':
        s_ = 0.14 + 0.24 * shelter + 0.08 * max(0.0, mid)
        if 'chimney' in name and self.chim:
          s_ = 0.1 + 0.45 * max(0.0, 1.0 - (self.chim[4] - p.z) / 0.7) * (0.75 + 0.25 * max(0.0, fine))   # the stack top: black with smoke
        s_ *= max(0.0, 1.0 - 1.6 * sv)   # rain-washed streak runs stay cleaner than the sooted brick round them
        k *= 1 - s_; t = [t[0], t[1] * (1 - 0.35 * s_), t[2] * (1 - 0.5 * s_)]
      if self.MORTAR and not 'chimney' in name:
        w_ = min(1.0, wet * 2.0 + math.exp(-max(0.0, p.z) / 0.8) * 0.6 + 0.4 * shelter)
        pt = max(0.0, fine - 0.05) * 1.6 * w_ * a
        k *= 1 - 0.2 * pt; t = [t[0] * (1 - 0.08 * pt), t[1] * (1 - 0.02 * pt), t[2]]
      if self.EFFLOR and vert and not 'chimney' in name:
        # rising damp: wet, darker brick up to a wavy tide line; the salts crystallise at the line and under leaks. A
        # multiply can't whiten, so the bloom is where the brick stays clean (and cool) while the wall round it is damp or sooted.
        hl = 0.62 + 0.16 * _nz.noise(Vector(((p.x + p.y) * 0.7, self.seed * 1.7, 2.0)))
        if p.z < hl - 0.08: d_ = 0.3 * a * (0.7 + 0.3 * max(0.0, mid)); k *= 1 - d_
        bloom = max(0.0, 1.0 - abs(p.z - hl) / 0.13) * (0.55 + 0.45 * max(0.0, fine + 0.3)) * a
        if kind == 'pipe' and sv > 0.04 and p.z < 1.4: bloom = max(bloom, min(1.0, sv * 3.0) * 0.7 * (1.0 - p.z / 1.4))   # leaking pipe joints: salts where the wet patch dries
        if bloom > 0:
          k = k + (1.0 - k) * 0.85 * bloom; t = [t[0] + (1 - t[0]) * bloom, t[1] + (1 - t[1]) * bloom, t[2] + (1 - t[2]) * bloom]
          t[0] *= 1 - 0.12 * bloom   # pull the red down a touch: salt-grey over the brick
    # -------- roof by the chimney: soot settles round a coal stack
    if roof and self.SOOT and self.brick and self.era == 'IV' and self.chim:
      x0, y0, x1, y1, _ = self.chim; d_ = math.hypot(max(x0 - p.x, 0, p.x - x1), max(y0 - p.y, 0, p.y - y1))
      if d_ < 1.4: k *= 1 - 0.14 * (1 - d_ / 1.4) * a
    return k, t
  def paint(self, p, n, zs_of=None):
    """painted joinery on an outward face (frames, sashes, fascias): chalking and yellowing by sun, dirt on the bottom
    rail. Returns an rgb multiplier"""
    if not (self.on and self.PAINT): return (1.0, 1.0, 1.0)
    sun = self.sun(n); a = self.age; fine = _nz.noise(Vector((p.x * 5.0, p.y * 5.0, p.z * 5.0 + self.seed)))
    f_ = a * (0.35 + 0.65 * sun) * (0.75 + 0.25 * fine)
    low = 0.0
    if zs_of is not None:
      zs = zs_of(p)
      if zs is not None: low = max(0.0, 1.0 - (p.z - zs) / 0.22)   # bottom rail and sill bar hold water: worst paint
    g = 1.0 - 0.08 * f_ - 0.1 * low * a
    return (g * (1 - 0.01 * f_), g * (1 - 0.03 * f_), g * (1 - 0.1 * f_))
  def slab(self, p, n, zlo, zhi):
    """balcony slab edge and soffit: water hangs on the drip and dirties the lower edge; the soffit stays damp and dark"""
    if not (self.on and self.BALCONY): return (1.0, 1.0, 1.0)
    a = self.age; fine = _nz.noise(Vector((p.x * 3.0, p.y * 3.0, self.seed * 2.0)))
    if n.z < -0.7: d_ = 0.26 * a * (0.8 + 0.2 * fine)
    elif n.z > 0.7: d_ = 0.06 * a
    else: d_ = a * (0.1 + 0.28 * ((zhi - p.z) / max(1e-3, zhi - zlo)) * (0.7 + 0.3 * max(0.0, fine)))
    g = 1.0 - d_
    return (g, g * (1 - 0.02 * d_), g * (1 - 0.06 * d_))

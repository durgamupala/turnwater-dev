# Town buildings mesh kit (town round 22 Dec): pure-python geometry accumulators that map every face into ONE shared
# atlas (town/atlas.py, cells.json) and carry per-corner weathering colour (COLOR_0, linear multiplier of the atlas).
# Used by clock_tower.py; houses can build with the same calls and the same atlas.
#
#   Region  a flat wall/roof plane with rectangular openings: cut on the scan's world grid (a tile cell can only be
#           mapped into [0,1] of its atlas cell, so every piece lies inside one repeat of the scan) and on a colour grid
#           (weathering streaks need vertices), openings left out. Conforming: every piece shares its corners.
#   poly    any convex polygon in a plane (spandrels, spire faces): clipped to the same grids.
#   hexa    a closed eight-corner block (quoins, sills, steps, voussoirs) mapped onto a dressed-stone crop at true
#           scale, a random window of the crop per face, so no joint line ever runs across one stone.
#   lathe / tube / sphere for the bell, finial, hip rolls and bars.
# Blender frame: Z up, metres. UVs written in Blender convention (v up); cells.json uv rects are image (v down).
import math, random
from mathutils import Vector, noise

class Atlas:
  def __init__(self, cells_json):
    import json; J = json.load(open(cells_json)); self.cells = J['cells']
  def uv(self, cell, lu, lv):
    """local (lu, lv) in [0,1] of a cell (lv up) -> Blender uv"""
    x0, y0, x1, y1 = self.cells[cell]['uv']
    return (x0 + lu * (x1 - x0), 1.0 - (y1 - lv * (y1 - y0)))
  def size(self, cell):
    s = self.cells[cell]['size_m']
    if s is None: return (1.0, 1.0)   # generated / crop cells: 1 m a repeat
    return (s, s) if isinstance(s, (int, float)) else tuple(s)

class MB:
  """one mesh: corners carry uv + colour; faces are n-gons (convex)"""
  def __init__(self, name, W=None):
    self.name, self.V, self.F, self.W = name, [], [], W
  def face(self, pts, uvs, cols=None, n=None):
    if len(pts) < 3: return
    if n is None:
      n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[2]) - Vector(pts[0]))
      if n.length < 1e-12:
        for k in range(len(pts) - 2):
          n = (Vector(pts[k + 1]) - Vector(pts[0])).cross(Vector(pts[k + 2]) - Vector(pts[0]))
          if n.length > 1e-12: break
      if n.length < 1e-12: return
      n = n.normalized()
    b = len(self.V); self.V += [tuple(p) for p in pts]
    if cols is None: cols = [self.W(Vector(p), n) if self.W else (1, 1, 1) for p in pts]
    self.F.append((tuple(range(b, b + len(pts))), [tuple(u) for u in uvs], [tuple(c) for c in cols]))
  def tris(self):
    return sum(len(f[0]) - 2 for f in self.F)

def _breaks(lo, hi, step, off, extra):
  """sorted cut positions in (lo, hi): multiples of step (shifted by -off) plus extra"""
  out = set()
  if step:
    k = math.floor((lo + off) / step) + 1
    while k * step - off < hi - 1e-6: out.add(round(k * step - off, 6)); k += 1
  for e in extra:
    if lo + 1e-4 < e < hi - 1e-4: out.add(round(e, 6))
  return [lo] + sorted(out) + [hi]

def _tile_local(c, size, off):
  k = math.floor((c + off) / size + 1e-9)
  return lambda x: min(1.0, max(0.0, (x + off - k * size) / size))

def _flip_tile(pl, cu, cv, su, sv, off, flip, fu, fv):
  ku, kv = math.floor((cu + off[0]) / su + 1e-9), math.floor((cv + off[1]) / sv + 1e-9)
  h = random.Random(hash((round(pl.O.x, 2), round(pl.O.y, 2), round(pl.O.z, 2), round(pl.N.x, 2), round(pl.N.y, 2), ku, kv)) & 0xffffffff)
  mu, mv = h.random() < 0.5, flip > 1 and h.random() < 0.5
  return ((lambda x, f=fu: 1.0 - f(x)) if mu else fu), ((lambda y, f=fv: 1.0 - f(y)) if mv else fv)

class Plane:
  """frame of a flat face: O + U*u + V*v, outward normal N = U x V"""
  def __init__(self, O, U, V):
    self.O, self.U, self.V = Vector(O), Vector(U).normalized(), Vector(V).normalized(); self.N = self.U.cross(self.V).normalized()
  def p(self, u, v, w=0.0): return self.O + self.U * u + self.V * v + self.N * w

def region(mb, AT, pl, u0, u1, v0, v1, cell, holes=(), off=(0.0, 0.0), grid=(0.5, 0.5), ub=(), vb=(), w=0.0, keep=None, local_u=(), flip=0):
  """flat rectangle [u0,u1]x[v0,v1] on plane pl minus rectangular holes (ua, ub, va, vb); tile cell mapped at world scale.
  Cut in horizontal bands: the tile grid, colour grid, hole edges and vb run right across; a hole's sides (and each
  local_u (ua, ub, va, vb) refinement, e.g. a rain streak's edges) only cut the bands they span. Where two bands
  meet, each cell edge carries the other band's corners as extra (collinear) vertices: no T-junction cracks."""
  # flip: 1 mirrors whole tiles in u, 2 in u and v, chosen per tile (hash of the face and tile index). A tileable scan
  # stays seamless under any mix of mirrored tiles (each seam is either the scan's own wrap or a mirror line, both
  # continuous), so the repeat grid up a 30 m face is broken without new texture memory (review batch8 D4 tiling).
  su, sv = AT.size(cell)
  hv = [h[2] for h in holes] + [h[3] for h in holes]   # streaks (local_u) refine across only, inside the bands they reach
  Vv = _dedup(sorted(set(_breaks(v0, v1, sv, off[1], list(vb) + hv)) | set(_breaks(v0, v1, grid[1], off[1], []))))
  base_u = sorted(set(_breaks(u0, u1, su, off[0], list(ub))) | set(_breaks(u0, u1, grid[0], off[0], [])))
  bands = []
  for j in range(len(Vv) - 1):
    c, d = Vv[j], Vv[j + 1]; extra = []
    for h in list(holes) + list(local_u):
      if h[2] < d - 1e-6 and h[3] > c + 1e-6: extra += [h[0], h[1]]
    bands.append(_dedup(sorted(set(base_u) | {x for x in extra if u0 + 1e-4 < x < u1 - 1e-4})))
  def inhole(cu, cv): return any(h[0] - 1e-6 <= cu <= h[1] + 1e-6 and h[2] - 1e-6 <= cv <= h[3] + 1e-6 for h in holes)
  for j in range(len(Vv) - 1):
    U = bands[j]; c, d = Vv[j], Vv[j + 1]
    below = bands[j - 1] if j > 0 else []; above = bands[j + 1] if j + 1 < len(bands) else []
    for i in range(len(U) - 1):
      a, b = U[i], U[i + 1]; cu, cv = (a + b) / 2, (c + d) / 2
      if inhole(cu, cv): continue
      if keep and not keep(cu, cv): continue
      fu, fv = _tile_local(cu, su, off[0]), _tile_local(cv, sv, off[1])
      if flip:
        fu, fv = _flip_tile(pl, cu, cv, su, sv, off, flip, fu, fv)
      bot = [a] + [x for x in below if a + 1e-5 < x < b - 1e-5] + [b]
      top = [b] + [x for x in reversed(above) if a + 1e-5 < x < b - 1e-5] + [a]
      ring = [(x, c) for x in bot] + [(x, d) for x in top]
      mb.face([pl.p(x, y, w) for x, y in ring], [AT.uv(cell, fu(x), fv(y)) for x, y in ring], n=pl.N)

def _dedup(L, eps=1e-4):
  out = []
  for x in L:
    if not out or x - out[-1] > eps: out.append(x)
  return out

def _clip(poly, axis, val, keep_lo):
  out = []
  n = len(poly)
  for k in range(n):
    a, b = poly[k], poly[(k + 1) % n]
    ina = (a[axis] <= val + 1e-9) if keep_lo else (a[axis] >= val - 1e-9)
    inb = (b[axis] <= val + 1e-9) if keep_lo else (b[axis] >= val - 1e-9)
    if ina: out.append(a)
    if ina != inb:
      t = (val - a[axis]) / (b[axis] - a[axis]); out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
  return out

def poly(mb, AT, pl, pts2, cell, off=(0.0, 0.0), grid=(0.5, 0.5), w=0.0, ub=(), vb=()):
  """convex polygon (list of (u, v) in plane coords, CCW seen from outside) clipped to the tile and colour grids"""
  su, sv = AT.size(cell)
  us = [p[0] for p in pts2]; vs = [p[1] for p in pts2]
  U = _dedup(sorted(set(_breaks(min(us), max(us), su, off[0], list(ub))) | set(_breaks(min(us), max(us), grid[0], off[0], []))))
  Vv = _dedup(sorted(set(_breaks(min(vs), max(vs), sv, off[1], list(vb))) | set(_breaks(min(vs), max(vs), grid[1], off[1], []))))
  for i in range(len(U) - 1):
    strip = _clip(_clip(pts2, 0, U[i], False), 0, U[i + 1], True)
    if len(strip) < 3: continue
    for j in range(len(Vv) - 1):
      pc = _clip(_clip(strip, 1, Vv[j], False), 1, Vv[j + 1], True)
      pc = _dedup_pts(pc)
      if len(pc) < 3 or _area(pc) < 1e-7: continue
      cu = sum(p[0] for p in pc) / len(pc); cv = sum(p[1] for p in pc) / len(pc)
      fu, fv = _tile_local(cu, su, off[0]), _tile_local(cv, sv, off[1])
      mb.face([pl.p(p[0], p[1], w) for p in pc], [AT.uv(cell, fu(p[0]), fv(p[1])) for p in pc], n=pl.N)

def _dedup_pts(pc):
  out = []
  for p in pc:
    if not out or abs(p[0] - out[-1][0]) + abs(p[1] - out[-1][1]) > 1e-7: out.append(p)
  if len(out) > 1 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-7: out.pop()
  return out
def _area(pc):
  return abs(sum(pc[k][0] * pc[(k + 1) % len(pc)][1] - pc[(k + 1) % len(pc)][0] * pc[k][1] for k in range(len(pc)))) / 2

# ---- dressed stone blocks
CROP_M = {'dressed0': (0.648, 0.364), 'dressed1': (0.732, 0.364), 'dressed2': (0.81, 0.374), 'dressed3': (0.852, 0.366), 'dressed4': (0.616, 0.342)}   # crop size in metres (2k scan, 2 m)
HEXA_FACES = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))   # bottom, top, then sides
STRETCH = []        # dressed faces magnified past STRETCH_MAX (texel density off the quoins'): the caller gates on it
STRETCH_MAX = 1.25
def hexa(mb, AT, c, cell, rnd, skip=(), wcell=None, scale=1.0):
  """closed block from 8 corners (0-3 bottom CCW from above, 4-7 top above them). cell: a dressed crop ('dressed'
  picks one at random per block), or a tile cell mapped at world scale on each face's own axes"""
  c = [Vector(p) for p in c]
  if not _signed_ok(c): c = [c[1], c[0], c[3], c[2], c[5], c[4], c[7], c[6]]
  dc = cell if cell != 'dressed' else 'dressed%d' % rnd.randrange(5)
  for fi, f in enumerate(HEXA_FACES):
    if fi in skip: continue
    P = [c[k] for k in f]
    n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.length < 1e-12: n = (P[2] - P[0]).cross(P[3] - P[0])
    if n.length < 1e-12: continue
    n = n.normalized()
    # face axes: e1 along the longest edge, e2 in-plane perpendicular
    e = max(((P[(k + 1) % 4] - P[k]) for k in range(4)), key=lambda x: x.length)
    if abs(n.z) < 0.7: e1 = Vector((-n.y, n.x, 0)).normalized() if Vector((-n.y, n.x, 0)).length > 1e-6 else e.normalized()   # walls: u horizontal
    else: e1 = e.normalized()
    e2 = n.cross(e1).normalized()
    uv2 = [((p - P[0]).dot(e1), (p - P[0]).dot(e2)) for p in P]
    mu, mv = min(q[0] for q in uv2), min(q[1] for q in uv2); uv2 = [(q[0] - mu, q[1] - mv) for q in uv2]
    fu_, fv_ = max(q[0] for q in uv2) or 1e-3, max(q[1] for q in uv2) or 1e-3
    if dc in CROP_M:
      cw, ch = CROP_M[dc]
      if max(fu_ / ch, fv_ / cw) < max(fu_ / cw, fv_ / ch) - 1e-6:   # a tall narrow face (jamb, reveal) takes the stone turned on end
        uv2 = [(q[1], q[0]) for q in uv2]; fu_, fv_ = fv_, fu_
      k = max(fu_ / cw, fv_ / ch, 1.0) * scale   # true scale; a face bigger than the crop is fitted (magnified)
      if k > STRETCH_MAX and fu_ * fv_ > 0.02: STRETCH.append((round(k, 2), round(fu_, 2), round(fv_, 2), tuple(round(x, 2) for x in sum(P, Vector()) / 4), round(n.z, 2)))
      ww, hh = fu_ / (cw * k), fv_ / (ch * k)
      ou, ov = rnd.uniform(0, 1 - ww), rnd.uniform(0, 1 - hh)
      uvs = [AT.uv(dc, ou + q[0] / (cw * k), ov + q[1] / (ch * k)) for q in uv2]
    else:
      su, sv = AT.size(dc); ou, ov = rnd.uniform(0, 1), rnd.uniform(0, 1)
      kk = max(1.0, (fu_ / su + ou), (fv_ / sv + ov))
      if fu_ / su + ou > 1: ou = max(0.0, 1 - fu_ / su)
      if fv_ / sv + ov > 1: ov = max(0.0, 1 - fv_ / sv)
      s_ = max(1.0, fu_ / su, fv_ / sv)
      uvs = [AT.uv(dc, ou + q[0] / su / s_, ov + q[1] / sv / s_) for q in uv2]
    mb.face([tuple(p) for p in P], uvs, n=n)

def box8(x0, y0, z0, x1, y1, z1):
  return [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]

def frame8(pl, u0, u1, v0, v1, w0, w1):
  """block in a plane's frame: u along the face, v up, w out of the face (w1 > w0)"""
  P = lambda u, v, w: tuple(pl.p(u, v, w))
  # bottom (v0) CCW seen from above, outward normals
  q = [P(u0, v0, w1), P(u1, v0, w1), P(u1, v0, w0), P(u0, v0, w0), P(u0, v1, w1), P(u1, v1, w1), P(u1, v1, w0), P(u0, v1, w0)]
  return q if _signed_ok(q) else [q[1], q[0], q[3], q[2], q[5], q[4], q[7], q[6]]

def _signed_ok(q):
  c = [Vector(p) for p in q]; ctr = sum(c, Vector()) / 8
  f = HEXA_FACES[1]; n = (c[f[1]] - c[f[0]]).cross(c[f[2]] - c[f[0]])
  return n.dot(c[f[0]] - ctr) > 0

def ring_pts(cx, cy, z, r, n, a0=0.0):
  return [(cx + r * math.cos(a0 + 2 * math.pi * k / n), cy + r * math.sin(a0 + 2 * math.pi * k / n), z) for k in range(n)]

def lathe(mb, AT, cell, axis_o, prof, n=16, cap_top=True, cap_bot=True, frame=None, uv_scale=(1.0, 1.0)):
  """surface of revolution about +Z through axis_o: prof = [(r, z), ...] bottom to top; frame: 3x3 Matrix to tilt"""
  O = Vector(axis_o); M = frame
  def P(r, z, k):
    a = 2 * math.pi * k / n; v = Vector((r * math.cos(a), r * math.sin(a), z))
    return tuple(O + (M @ v if M else v))
  s = [0.0]
  for i in range(1, len(prof)): s.append(s[-1] + math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1]))
  L = max(s[-1], 1e-6); circ = 2 * math.pi * max(r for r, _ in prof)
  for i in range(len(prof) - 1):
    for k in range(n):
      (r0, z0), (r1, z1) = prof[i], prof[i + 1]
      pts = [P(r0, z0, k), P(r0, z0, k + 1), P(r1, z1, k + 1), P(r1, z1, k)]
      if r0 < 1e-6: pts = [pts[0], pts[2], pts[3]]
      if r1 < 1e-6: pts = pts[:3]
      lu0, lu1 = k / n, (k + 1) / n; lv0, lv1 = s[i] / L, s[i + 1] / L
      uvq = [(lu0, lv0), (lu1, lv0), (lu1, lv1), (lu0, lv1)]
      if r0 < 1e-6: uvq = [uvq[0], uvq[2], uvq[3]]
      if r1 < 1e-6: uvq = uvq[:3]
      mb.face(pts, [AT.uv(cell, a * uv_scale[0], b * uv_scale[1]) for a, b in uvq])
  for cap, (r, z), top in ((cap_bot, prof[0], False), (cap_top, prof[-1], True)):
    if cap and r > 1e-6:
      pts = [P(r, z, k) for k in range(n)]
      if not top: pts = pts[::-1]
      mb.face(pts, [AT.uv(cell, 0.5 + 0.5 * math.cos(2 * math.pi * k / n) * (1 if top else -1) * 0.95, 0.5 + 0.5 * math.sin(2 * math.pi * k / n) * 0.95) for k in (range(n) if top else range(n)[::-1])])

def tube(mb, AT, cell, p0, p1, r, n=6, caps=True, r1=None):
  p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; L = d.length
  q = d.to_track_quat('Z', 'Y'); M = q.to_matrix()
  r1 = r if r1 is None else r1
  lathe(mb, AT, cell, p0, [(r, 0.0), (r1, L)], n=n, cap_top=caps, cap_bot=caps, frame=M, uv_scale=(min(1.0, 2 * math.pi * r / 1.0), min(1.0, L / 1.0)))

def bar(mb, AT, cell, p0, p1, a, b, up=(0, 0, 1), rnd=None, skip=()):
  """square-section bar a x b from p0 to p1 (a across in the plane of 'up', b along up)"""
  p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); upv = Vector(up)
  s = d.cross(upv)
  if s.length < 1e-6: s = d.cross(Vector((1, 0, 0)))
  s = s.normalized(); t = s.cross(d).normalized()
  def C(p, i, j): return tuple(p + s * (a / 2) * i + t * (b / 2) * j)
  c = [C(p0, -1, -1), C(p0, 1, -1), C(p0, 1, 1), C(p0, -1, 1), C(p1, -1, -1), C(p1, 1, -1), C(p1, 1, 1), C(p1, -1, 1)]
  if not _signed_ok(c): c = [c[1], c[0], c[3], c[2], c[5], c[4], c[7], c[6]]
  hexa(mb, AT, c, cell, rnd or random.Random(1), skip=skip)

# ---- Blender
def to_blender(mb, mat, parent=None, smooth=False, matrix=None, colors=True):
  """mesh object from world-space faces; matrix = the object's world matrix (its vertices are stored local to it)"""
  import bpy
  from mathutils import Matrix
  bpy.context.view_layer.update()
  me = bpy.data.meshes.new(mb.name); M = matrix or Matrix.Identity(4); Mi = M.inverted()
  me.from_pydata([tuple(Mi @ Vector(v)) for v in mb.V], [], [f[0] for f in mb.F])
  uvl = me.uv_layers.new(name='UVMap'); col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER') if colors else None
  for poly_, f in zip(me.polygons, mb.F):
    for k, l in enumerate(poly_.loop_indices):
      uvl.data[l].uv = f[1][k]; c = f[2][k]
      if col: col.data[l].color = (c[0], c[1], c[2], 1.0)
    poly_.use_smooth = smooth
  if col:
    me.color_attributes.active_color = col
    try: me.color_attributes.render_color_index = me.color_attributes.active_color_index
    except Exception: pass
  me.materials.append(mat); me.validate(clean_customdata=False); me.update()
  o = bpy.data.objects.new(mb.name, me); bpy.context.scene.collection.objects.link(o)
  if parent: o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
  o.matrix_world = M
  return o

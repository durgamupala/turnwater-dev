# Construction form for close-up buildings (b3 building-form job, 15 Dec): the parts that make a building read as
# BUILT rather than modelled. Renders of the camp tent, roundhouse, longhouse and Highward flat read as graphics
# because every part stopped where its box stopped: walls cut straight into a flat green plane, door posts were round
# sticks with a pole laid across, eaves showed no structure, nothing stood about. Each piece here is its own flag
# (env, '1' = on, '0' = the old build), all off at once with FORM=0:
#   FORM_GROUND   soil skirt banked against the wall foot (splash-darkened, a drip line under the eave) with grass
#                 clumps at its rim and in the corners where feet and hoes never reach
#   FORM_DOOR     hewn timber doorway (adzed jambs that show the wall's thickness, a lintel that projects and throws a
#                 shadow) and a threshold stone worn hollow where everyone steps
#   FORM_EAVES    wall plate on the wall top and rafter tails seen under the thatch eave
#   FORM_CLUTTER  a split-log bench, a stacked woodpile, a coil-built storage jar, a chopping block
#   FORM_FLAP     (tent) the hide flap hangs with folds and is laced to the cover with wooden pins
#   FORM_E2       (era II houses, house.py) stone footing under limewashed walls, ledged plank doors, timber lintels and
#                 stone sills, rafter tails under the thatch, chimney cap course with clay pots, worn threshold stones,
#                 and clutter that says who lives there (hay and a trough at the ox stable, sacks at the trader's)
# Every part uses its own random stream, so the builder's own parts stay exactly as each seed made them.
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix, noise

def on(name):
  return os.environ.get('FORM', '1') == '1' and os.environ.get(name, '1') == '1'

def vc_mat(m):
  """multiply the 'Col' vertex colour into base colour (the game multiplies COLOR_0 the same way)"""
  nt = m.node_tree; bs = nt.nodes['Principled BSDF']; lk = bs.inputs['Base Color'].links
  ca = nt.nodes.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs['Factor'].default_value = 1.0
  if lk: nt.links.new(lk[0].from_socket, mx.inputs['A'])
  else: mx.inputs['A'].default_value = tuple(bs.inputs['Base Color'].default_value)
  nt.links.new(ca.outputs['Color'], mx.inputs['B']); nt.links.new(mx.outputs['Result'], bs.inputs['Base Color'])
  return m

def flat_mat(name, rgb, rough=0.85):
  m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].default_value = (*rgb, 1.0); bs.inputs['Roughness'].default_value = rough
  try: bs.inputs['Specular IOR Level'].default_value = 0.3
  except Exception: pass
  return m

def water_mat(name):
  """still water in a trough: near-black body seen from above (the wood under it is in shadow), full dielectric shine"""
  m = flat_mat(name, (0.022, 0.026, 0.024), 0.04); bs = m.node_tree.nodes['Principled BSDF']
  try: bs.inputs['Specular IOR Level'].default_value = 0.5; bs.inputs['IOR'].default_value = 1.33
  except Exception: pass
  return m

class Acc:
  """one mesh built from many parts (one object per kind keeps the draw count down)"""
  def __init__(self, colour=False):
    self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap')
    self.col = self.bm.loops.layers.color.new('Col') if colour else None
  def done(self, obj, name, mat, parent):
    if not self.bm.faces: self.bm.free(); return None
    bmesh.ops.recalc_face_normals(self.bm, faces=self.bm.faces)
    return obj(name, self.bm, mat, parent)

def _frame(t, side):
  x = side - t * side.dot(t)
  if x.length < 1e-6: x = Vector((1, 0, 0)) - t * t.x
  x.normalize(); y = t.cross(x); return x, y

def tube(A, pts, section, side, seed=0, wob=0.0, cap=True, uscale=2.0):
  """sweep a closed 2D section [(x, y), ...] (metres, in the plane across the path) along pts; side fixes the x axis.
  wob: adze/knot unevenness (fraction of the section). UV: u round the section in metres, v along in metres"""
  bm, uv = A.bm, A.uv; rows = []; L = [0.0]
  for i in range(1, len(pts)): L.append(L[-1] + (pts[i] - pts[i - 1]).length)
  for i, p in enumerate(pts):
    t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); x, y = _frame(t, side)
    k = 1.0 + wob * noise.noise(Vector((L[i] * 3.1, seed * 0.37, 1.7)))
    row = []
    for j, (sx, sy) in enumerate(section):
      e = 1.0 + wob * 0.5 * noise.noise(Vector((L[i] * 7.0, j * 1.3, seed)))
      row.append(bm.verts.new(p + x * sx * k * e + y * sy * k * e))
    rows.append(row)
  per = [0.0]
  for j in range(1, len(section) + 1):
    a, b = section[j - 1], section[j % len(section)]; per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
  n = len(section)
  for i in range(len(rows) - 1):
    for j in range(n):
      f = bm.faces.new((rows[i][j], rows[i][(j + 1) % n], rows[i + 1][(j + 1) % n], rows[i + 1][j]))
      for l, (u, v) in zip(f.loops, ((per[j], L[i]), (per[j + 1], L[i]), (per[j + 1], L[i + 1]), (per[j], L[i + 1]))): l[uv].uv = (u * uscale, v / 2)
  if cap:
    for row, t_ in ((rows[0], pts[0] - pts[1]), (rows[-1], pts[-1] - pts[-2])):
      f = bm.faces.new(row)
      x, y = _frame(t_.normalized(), side)
      for l in f.loops: d = l.vert.co - row[0].co; l[uv].uv = (d.dot(x) * uscale, d.dot(y) * uscale)
  return rows

def sec_round(r, n=10, rnd=None):
  return [(math.cos(2 * math.pi * k / n) * r * (rnd.uniform(0.93, 1.05) if rnd else 1), math.sin(2 * math.pi * k / n) * r) for k in range(n)]
def sec_hewn(w, d, ch):
  """adzed squared timber w x d with chamfered (waney) corners"""
  a, b = w / 2, d / 2
  return [(a, -b + ch), (a, b - ch), (a - ch, b), (-a + ch, b), (-a, b - ch), (-a, -b + ch), (-a + ch, -b), (a - ch, -b)]
def sec_half(r, n=8):
  """split log, flat face on +y"""
  return [(r * math.cos(math.pi + math.pi * k / n), r * 0.92 * math.sin(math.pi + math.pi * k / n)) for k in range(n + 1)]

def rect_samples(hx, hy, step=0.12, rc=0.25):
  """closed loop round a rectangle's outer faces (half sizes hx, hy), corners rounded by rc: [(p, outward normal)]"""
  out = []; cs = ((hx - rc, -hy + rc, -math.pi / 2), (hx - rc, hy - rc, 0.0), (-hx + rc, hy - rc, math.pi / 2), (-hx + rc, -hy + rc, math.pi))
  for i, (cx, cy, a0) in enumerate(cs):
    for k in range(6):
      a = a0 + (math.pi / 2) * k / 6; n = Vector((math.cos(a), math.sin(a), 0)); out.append((Vector((cx, cy, 0)) + n * rc, n))
    nx, ny, _ = cs[(i + 1) % 4]; a = a0 + math.pi / 2; n = Vector((math.cos(a), math.sin(a), 0))
    p0 = Vector((cx, cy, 0)) + n * rc; p1 = Vector((nx, ny, 0)) + n * rc; L = (p1 - p0).length; m = max(1, int(L / step))
    for k in range(m): out.append((p0 + (p1 - p0) * (k / m), n))
  return out

def line(p0, p1, n):
  return [p0 + (p1 - p0) * (i / n) for i in range(n + 1)]

def uv_rescue(bm, uv, scale=2.0):
  """faces left with a collapsed UV (caps made by faces.new, flat rings of a lathe profile, stalk cards) get a planar map
  on their own plane, so glb_audit's uvcollapse sees texture, not a one-texel smear"""
  for f in bm.faces:
    a3 = f.calc_area()
    if a3 < 1e-9: continue
    us = [l[uv].uv.copy() for l in f.loops]; ua = 0.0
    for i in range(1, len(us) - 1):
      ua += 0.5 * abs((us[i].x - us[0].x) * (us[i + 1].y - us[0].y) - (us[i + 1].x - us[0].x) * (us[i].y - us[0].y))
    if ua > 1e-3 * a3: continue
    nn = f.normal; ax = max(range(3), key=lambda i: abs(nn[i])); i1, i2 = [i for i in range(3) if i != ax]
    for l in f.loops: l[uv].uv = (l.vert.co[i1] * scale, l.vert.co[i2] * scale)


class Form:
  def __init__(self, obj, mats, root, seed):
    """obj(name, bm, material, parent) -> object; mats: 'soil', 'grass', 'stone', 'wood', 'bark', 'clay' materials"""
    self.obj, self.M, self.root, self.seed = obj, mats, root, seed
    self.rnd = random.Random(seed * 7919 + 4111)

  # ---------------- ground contact
  def skirt(self, samples, width=(0.45, 0.85), bank=0.06, drip=None, flatten=None, name='ground_skirt', inner=-0.04, tread=None, closed=True):
    """samples: closed loop [(p at the wall foot (z 0), outward unit normal)]. The soil is banked up against the wall
    (rain splash throws it there), falls away to just under the terrain at its rim, darkest at the wall foot and in a
    shallow drip line at drip (m out from the wall). flatten(p) -> 0..1 where the bank is trodden flat (doorway)"""
    A = Acc(colour=True); bm, uv, col = A.bm, A.uv, A.col; rnd = self.rnd; S = self.seed
    D = [inner, 0.0, 0.06, 0.16, 0.3, 0.5, 0.72, 1.0]; rows = []; W = []   # inner: tucked under the wall face (houses: under 1 cm, so no vertex sits deep in the wall)
    for i, (p, n) in enumerate(samples):
      w = width[0] + (width[1] - width[0]) * (0.5 + 0.5 * noise.noise(Vector((p.x * 0.6, p.y * 0.6, S + 0.3)))) + 0.12 * noise.noise(Vector((p.x * 2.3, p.y * 2.3, S + 9.1)))
      W.append(w); fl = flatten(p) if flatten else 0.0; row = []
      for d_ in D:
        d = w * d_ if d_ > 0 else d_
        s = max(0.0, d) / w
        z = bank * (1 - fl) * (1 + 0.35 * noise.noise(Vector((p.x * 3, p.y * 3, S + 2)))) * (1 - s) ** 2.2 - 0.045 * s ** 1.3 - 0.016 * fl
        if tread is not None and fl > 0:   # trodden doorway: bare earth stays just above the turf most of the way out, then tucks under
          z = (1 - fl) * z + fl * (tread * (1 - s ** 2.5) - 0.02 * s ** 3)
        z = max(z, -0.017)   # dips under the terrain, never deeper than world_rules' 2 cm sink allowance
        z += s * (0.022 * noise.noise(Vector((p.x * 1.7, p.y * 1.7, S + 6))) + 0.012 * noise.noise(Vector((p.x * 5.3, p.y * 5.3, S + 7))))   # the rim dips under the terrain on a ragged line, never a drawn circle
        k = 0.66 + 0.34 * min(1.0, s * 1.6)
        if drip is not None:
          g = math.exp(-((d - drip) / 0.09) ** 2); z -= 0.012 * g * (1 - fl); k *= 1 - 0.13 * g
        k *= 1 + 0.08 * noise.noise(Vector((p.x * 4.1, p.y * 4.1, S + d * 3)))
        if fl > 0: k *= 1 - 0.06 * fl
        q = p + n * d; q = Vector((q.x, q.y, max(z, -0.017) + (0.0 if d_ > -0.01 else 0.02)))
        if d_ == 1.0:   # ragged rim
          q += n * (0.08 * noise.noise(Vector((p.x * 5, p.y * 5, S + 4))))
        row.append((bm.verts.new(q), k))
      rows.append(row)
    N = len(rows)
    for i in range(N if closed else N - 1):   # closed=False: an open strip (a windbreak's foot), ends left as they are
      a, b = rows[i], rows[(i + 1) % N]
      for j in range(len(D) - 1):
        q = (a[j], b[j], b[j + 1], a[j + 1]); f = bm.faces.new([v for v, _ in q])
        for l, (_, k) in zip(f.loops, q):
          l[uv].uv = (l.vert.co.x / 2, l.vert.co.y / 2); l[col] = (k, k * 0.97, k * 0.93, 1.0)
    o = A.done(self.obj, name, self.M['soil'], self.root)
    if o: o['tw_ground'] = 1
    return W

  def tufts(self, spots, name='grass_tufts'):
    """spots: [(centre, radius, height, lean_dir or None)] -> clumps of tapered, bending blades; base dark, tips
    sun-bleached (vertex colour), every blade two-sided"""
    A = Acc(colour=True); bm, uv, col = A.bm, A.uv, A.col; rnd = self.rnd
    for c, rad, hgt, lean in spots:
      nb = rnd.randint(10, 18)
      for b in range(nb):
        a = rnd.uniform(0, 2 * math.pi); r = rad * math.sqrt(rnd.random()); base = c + Vector((math.cos(a) * r, math.sin(a) * r, -0.01))
        h = hgt * rnd.uniform(0.5, 1.15); w = rnd.uniform(0.008, 0.016)
        out = Vector((math.cos(a), math.sin(a), 0)) * rnd.uniform(0.15, 0.55) + (lean * 0.4 if lean is not None else Vector())
        fa = rnd.uniform(0, math.pi); acr = Vector((math.cos(fa), math.sin(fa), 0))
        pts = [base + out * (h * t * t) + Vector((0, 0, h * t)) for t in (0.0, 0.45, 0.8, 1.0)]
        vs = []
        for t_, p in zip((0.0, 0.45, 0.8, 1.0), pts):
          ww = w * (1 - t_) ** 0.8
          if t_ == 1.0: vs.append([bm.verts.new(p)])
          else: vs.append([bm.verts.new(p - acr * ww), bm.verts.new(p + acr * ww)])
        tone = rnd.uniform(0.85, 1.15)
        def C(t_): k = 0.45 + 0.6 * t_; return (k * tone * 1.02, k * tone, k * tone * 0.8 * (0.9 + 0.3 * t_), 1.0)
        tv = (0.0, 0.45, 0.8, 1.0)
        for s in range(3):
          lo, hi = vs[s], vs[s + 1]
          f = bm.faces.new((lo[0], lo[1], hi[1], hi[0])) if len(hi) == 2 else bm.faces.new((lo[0], lo[1], hi[0]))
          for l in f.loops:
            l[uv].uv = (0.5 + (l.vert.co - base).dot(acr) * 10, (l.vert.co.z - base.z) * 3)
            tz = max(0.0, min(1.0, (l.vert.co.z - base.z) / max(h, 1e-3))); l[col] = C(tz)
    return A.done(self.obj, name, self.M['grass'], self.root)

  def rim_spots(self, samples, W, avoid=None, every=0.32, foot=True):
    """grass clumps along a skirt's rim (and some at the wall foot), none where avoid(p) is true"""
    rnd = self.rnd; out = []; acc = 0.0
    for i, (p, n) in enumerate(samples):
      nx = samples[(i + 1) % len(samples)][0]; acc += (nx - p).length
      if acc < every * rnd.uniform(0.6, 1.4): continue
      acc = 0.0; w = W[i]
      d = w * rnd.uniform(0.8, 1.15); q = p + n * d
      if not (avoid and avoid(q)): out.append((q, rnd.uniform(0.12, 0.26), rnd.uniform(0.2, 0.45), n))
      if rnd.random() < 0.35:
        q2 = p + n * (w * rnd.uniform(1.1, 1.5)) + Vector((rnd.uniform(-0.2, 0.2), rnd.uniform(-0.2, 0.2), 0))
        if not (avoid and avoid(q2)): out.append((q2, rnd.uniform(0.08, 0.16), rnd.uniform(0.12, 0.3), n))
      if foot and rnd.random() < 0.3:
        q3 = p + n * rnd.uniform(0.04, 0.1) + Vector((0, 0, 0.05))
        if not (avoid and avoid(q3)): out.append((q3, rnd.uniform(0.05, 0.1), rnd.uniform(0.15, 0.32), n))
    return out

  # ---------------- stones
  def slab(self, A, c, fwd, length, width, thick, dish=0.0, top=0.05, seed=0):
    """a rough flat stone bedded in the ground, top dished along fwd where feet wear it hollow"""
    bm, uv = A.bm, A.uv; side = Vector((-fwd.y, fwd.x, 0)); n = 22; rnd = self.rnd
    def outline(k, s):
      a = 2 * math.pi * k / n; ca, sa = math.cos(a), math.sin(a)
      e = 1 + 0.12 * noise.noise(Vector((ca * 2, sa * 2, seed + 1.3))) + 0.05 * noise.noise(Vector((ca * 6, sa * 6, seed)))
      x = math.copysign(abs(ca) ** 0.6, ca) * length / 2 * e * s; y = math.copysign(abs(sa) ** 0.6, sa) * width / 2 * e * s
      return c + fwd * x + side * y, x, y
    def topz(x, y):
      return top + 0.009 * noise.noise(Vector((x * 9, y * 9, seed))) + 0.006 * noise.noise(Vector((x * 23, y * 23, seed + 2))) - dish * math.exp(-(y / (width * 0.28)) ** 2) * max(0.0, 1 - (2 * x / length) ** 2)
    loops = []
    for s, zf in ((0.97, None), (1.0, top - thick * 0.45), (0.985, 'rim'), (0.8, 'top'), (0.55, 'top'), (0.28, 'top')):
      row = []
      for k in range(n):
        p, x, y = outline(k, s)
        z = top - thick if zf is None else (zf if not isinstance(zf, str) else topz(x, y) - (0.007 if zf == 'rim' else 0.0))
        row.append(bm.verts.new(Vector((p.x, p.y, z))))
      loops.append(row)
    cen = bm.verts.new(Vector((c.x, c.y, topz(0, 0))))
    for i in range(len(loops) - 1):
      for k in range(n):
        bm.faces.new((loops[i][k], loops[i][(k + 1) % n], loops[i + 1][(k + 1) % n], loops[i + 1][k]))
    for k in range(n): bm.faces.new((loops[-1][k], loops[-1][(k + 1) % n], cen))
    bm.faces.new(loops[0][::-1])
    for f in bm.faces:
      for l in f.loops:
        if not l[uv].uv.length: l[uv].uv = (l.vert.co.x * 1.5 + l.vert.co.z, l.vert.co.y * 1.5 + l.vert.co.z)

  # ---------------- the doorway
  def doorway(self, mid, dirv, side, DW, DH, T, step=True, wall_top=None, lintel_len=None):
    """hewn jambs (show the wall's depth, stand proud of both faces), a squared lintel that projects outward past the
    wall face and runs into the wall each side, and a threshold stone worn hollow. Jamb centres = the old pole posts,
    half-width under the old pole radius, so every door clearance stays as it was."""
    rnd = self.rnd; S = self.seed; up = Vector((0, 0, 1))
    pL = mid + side * (DW / 2 + 0.08); pR = mid - side * (DW / 2 + 0.08)
    jw, jd = 0.15, T + 0.05
    for nm, p, sd in (('door_post_l', pL, 1), ('door_post_r', pR, 2)):
      A = Acc(); top = DH + 0.06
      pts = line(p + up * -0.035, p + up * top, 8)
      tube(A, pts, sec_hewn(jw, jd, 0.025), side, seed=S + sd * 3, wob=0.035)
      A.done(self.obj, nm, self.M['wood'], self.root)
    A = Acc(); LL = lintel_len or (DW + 0.16 + 0.15 + 0.6); zc = DH + 0.06 + 0.08
    c = mid + dirv * 0.025 + up * zc
    pts = line(c - side * LL / 2, c + side * LL / 2, 10)
    tube(A, pts, sec_hewn(0.16, T + 0.1, 0.03), up, seed=S + 7, wob=0.03)
    A.done(self.obj, 'lintel', self.M['wood'], self.root)
    if step:
      A = Acc(); self.slab(A, mid + dirv * (T / 2 + 0.3), dirv, 0.62, DW + 0.18, 0.07, dish=0.022, top=0.035, seed=S + 11)
      A.done(self.obj, 'door_step', self.M['stone'], self.root)

  def hurdle(self, panel, W_, H_, t_, z0=0.02, mat=None):
    """swap a plain door slab for a woven hazel hurdle in the same box (x 0..W_, y +-t_/2, z z0..z0+H_): split sails
    standing up through it, rods woven in and out of them, a heavier top and bottom rod. Clearances stay as they were."""
    rnd = self.rnd; S = self.seed; A = Acc(); up = Vector((0, 0, 1)); amp = t_ / 2 - 0.013
    ns = max(4, int(round(W_ / 0.15))); xs = [0.03 + (W_ - 0.06) * i / ns for i in range(ns + 1)]
    for i, x in enumerate(xs):
      tube(A, line(Vector((x, 0, z0 + 0.005)), Vector((x, 0, z0 + H_ - 0.005)), 6), sec_round(0.019, 7, rnd), Vector((1, 0, 0)), seed=S + i, wob=0.08)
    nz = int((H_ - 0.1) / 0.042)
    for j in range(nz + 1):
      z = z0 + 0.05 + (H_ - 0.1) * j / nz; r = 0.017 if j in (0, nz) else rnd.uniform(0.01, 0.014); ph = (j % 2) * math.pi
      pts = []
      for k in range(ns * 4 + 1):
        u = k / (ns * 4); x = 0.012 + (W_ - 0.024) * u
        pts.append(Vector((x, amp * math.cos(ph + math.pi * u * ns) * (0.85 + 0.15 * noise.noise(Vector((j, k * 0.3, S)))), z + 0.006 * noise.noise(Vector((j * 1.3, u * 4, S + 3))))))
      tube(A, pts, sec_round(r, 6, rnd), up, seed=S + 100 + j, wob=0.1)
    me_old = panel.data; A.bm.normal_update(); bmesh.ops.recalc_face_normals(A.bm, faces=A.bm.faces)
    import uvfix; uvfix.fix_collapsed(A.bm)
    me = bpy.data.meshes.new('door_panel'); A.bm.to_mesh(me); A.bm.free()
    for m in ([mat] if mat else me_old.materials): me.materials.append(m)
    for p_ in me.polygons: p_.use_smooth = True
    panel.data = me; bpy.data.meshes.remove(me_old); me.name = 'door_panel'

  # ---------------- eaves: wall plate and rafter tails under the thatch
  def rafters(self, roof, runs, r=0.055, name='rafters', plate=None):
    """runs: [(p_in (on the wall centre line, z ignored), outward horizontal unit)]: each rafter follows the thatch
    underside (raycast) from over the wall to 0.14 m short of the eave, a finger's width under it"""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    bvh = BVHTree.FromObject(roof, dg); mw = roof.matrix_world; mi = mw.inverted()
    A = Acc(); rnd = self.rnd; S = self.seed; n_ok = 0
    for i, (p0, o) in enumerate(runs):
      hits = []
      for k in range(0, 40):
        q = p0 + o * (k * 0.05); org = mi @ Vector((q.x, q.y, -0.5)); h = bvh.ray_cast(org, Vector((0, 0, 1)), 20.0)
        if h[0] is None: break
        hits.append(mw @ h[0])
      if len(hits) < 6: continue
      a, b = hits[0], hits[max(1, len(hits) - 4)]
      rr = r * rnd.uniform(0.85, 1.15); a = a - Vector((0, 0, rr + 0.012)); b = b - Vector((0, 0, rr + 0.012))
      mid_ = (a + b) / 2; hm = bvh.ray_cast(mi @ Vector((mid_.x, mid_.y, -0.5)), Vector((0, 0, 1)), 20.0)
      if hm[0] is not None and (mw @ hm[0]).z < mid_.z + rr: continue   # underside sags below the chord: this one would show through
      tube(A, line(a, b, 4), sec_round(rr, 8, rnd), Vector((0, 0, 1)), seed=S + i, wob=0.06); n_ok += 1
    if plate:
      for pts, rp in plate: tube(A, pts, sec_round(rp, 10, rnd), Vector((0, 0, 1)), seed=S + 99, wob=0.05, cap=pts[0] != pts[-1])
    A.done(self.obj, name, self.M['bark'], self.root)
    return n_ok

  # ---------------- things standing about
  def bench(self, c, along, height=0.42, length=1.5):
    """split-log bench: half log, flat face up, on four splayed stake legs"""
    rnd = self.rnd; S = self.seed; up = Vector((0, 0, 1)); out = Vector((-along.y, along.x, 0)); r = 0.15
    A = Acc(); seat = c + up * (height - 0.0)
    tube(A, line(seat - along * length / 2, seat + along * length / 2, 8), [(x, y) for x, y in sec_half(r, 9)], out, seed=S + 21, wob=0.04)
    A.done(self.obj, 'bench_seat', self.M['wood'], self.root)
    B = Acc()
    for su in (-1, 1):
      for so in (-1, 1):
        top = seat + along * su * (length / 2 - 0.22) + out * so * 0.05 - up * 0.08
        foot = top + along * su * 0.1 + out * so * 0.12 - up * (height - 0.08 - 0.004)
        tube(B, line(top, foot, 2), sec_round(0.03, 7, rnd), along, seed=S + 30 + su * 2 + so)
    B.done(self.obj, 'bench_legs', self.M['bark'], self.root)

  def woodpile(self, c, along, length=1.3, rows=5, depth=0.45, name='woodpile'):
    """split billets stacked end-out against a wall, between two driven stakes"""
    rnd = self.rnd; up = Vector((0, 0, 1)); out = Vector((-along.y, along.x, 0)); A = Acc()
    z = 0.0
    for rw in range(rows):
      n = int(length / 0.15) - (rw % 2); rr_ = 0.065; x0 = -length / 2 + rr_ + (0.07 if rw % 2 else 0.0)
      shrink = 1 - 0.08 * rw
      for k in range(n):
        if x0 + k * 0.15 > length / 2 * shrink: break
        rr = rnd.uniform(0.045, 0.075); L = depth * rnd.uniform(0.85, 1.05)
        cc = c + along * (x0 + k * 0.15 + rnd.uniform(-0.015, 0.015)) + up * (z + rr) + out * rnd.uniform(-0.04, 0.04)
        sec = sec_round(rr, 7, rnd) if rnd.random() < 0.4 else sec_half(rr, 6)
        tube(A, line(cc - out * L / 2, cc + out * L / 2, 2), sec, Vector((0, 0, 1)) if rnd.random() < 0.5 else along, seed=self.seed + rw * 31 + k, wob=0.05)
      z += 0.115
    for s_ in (-1, 1):
      p = c + along * s_ * (length / 2 + 0.05)
      tube(A, line(p - up * 0.012, p + up * (z + 0.08), 3), sec_round(0.035, 7, rnd), along, seed=self.seed + 77 + s_)
    A.done(self.obj, name, self.M['bark'], self.root)

  def jar(self, c, h=0.62, name='storage_jar', z0=-0.012):
    """coil-built storage jar (lathe), lip and a little slump so it isn't a perfect turn"""
    rnd = self.rnd; S = self.seed; A = Acc(); bm, uv = A.bm, A.uv; n = 18
    prof = [(0.0, 0.0), (0.12, 0.0), (0.19, 0.12), (0.215, 0.3), (0.19, 0.5), (0.13, 0.64), (0.105, 0.72), (0.12, 0.79), (0.13, 0.81), (0.115, 0.82), (0.095, 0.77), (0.08, 0.68)]
    rows = []
    for i, (r, z) in enumerate(prof):
      row = []
      for k in range(n):
        a = 2 * math.pi * k / n; e = 1 + 0.035 * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, S + z * 4)))
        rr = max(r * e, 0.0); row.append(bm.verts.new(c + Vector((math.cos(a) * rr, math.sin(a) * rr, z * h / 0.82 + z0))))
      rows.append(row)
    for i in range(len(rows) - 1):
      for k in range(n):
        f = bm.faces.new((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]))
        for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uv].uv = (kk / n * 1.3, prof[ii][1] * 0.9)
    bm.faces.new(rows[-1][::-1])
    for f in bm.faces:
      if len(f.verts) == n:
        for l in f.loops: l[uv].uv = (l.vert.co.x * 2, l.vert.co.y * 2)
    bmesh.ops.remove_doubles(bm, verts=rows[0], dist=1e-5); bm.normal_update(); uv_rescue(bm, uv)
    A.done(self.obj, name, self.M['clay'], self.root)

  def block(self, c, name='chopping_block'):
    """a sawn log end-up, its top hacked"""
    rnd = self.rnd; A = Acc(); up = Vector((0, 0, 1))
    tube(A, line(c - up * 0.012, c + up * 0.44, 4), sec_round(0.21, 12, rnd), Vector((1, 0, 0)), seed=self.seed + 55, wob=0.05)
    A.done(self.obj, name, self.M['bark'], self.root)

  # ---------------- era II yard things
  def lathe(self, c, prof, n=16, name='lathe', mat='clay', wob=0.03, uvs=1.3):
    """a turned or coil-built body from a (radius, z) profile, bottom closed, top open or closed by a last r=0"""
    rnd = self.rnd; S = self.seed; A = Acc(); bm, uv = A.bm, A.uv; rows = []
    for i, (r, z) in enumerate(prof):
      row = []
      for k in range(n):
        a = 2 * math.pi * k / n; e = 1 + wob * noise.noise(Vector((math.cos(a) * 1.5, math.sin(a) * 1.5, S + z * 4 + c.x)))
        row.append(bm.verts.new(c + Vector((math.cos(a) * r * e, math.sin(a) * r * e, z))))
      rows.append(row)
    for i in range(len(rows) - 1):
      for k in range(n):
        f = bm.faces.new((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]))
        for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uv].uv = (kk / n * uvs, prof[ii][1] * 0.9)
    bm.faces.new(rows[0][::-1])
    bmesh.ops.remove_doubles(bm, verts=rows[0] + rows[-1], dist=1e-5); bm.normal_update(); uv_rescue(bm, uv)
    return A.done(self.obj, name, self.M[mat], self.root)

  def pots(self, cs, h=0.42, name='chimney_pots'):
    """clay chimney pots: a swelling body, a rolled lip, open at the top (a dark throat), set in a mortar fillet"""
    A = Acc(); bm, uv = A.bm, A.uv; n = 14; rnd = self.rnd
    for c in cs:
      hh = h * rnd.uniform(0.92, 1.08)
      prof = [(0.115, 0.0), (0.12, 0.08), (0.112, hh * 0.55), (0.1, hh - 0.04), (0.118, hh - 0.025), (0.12, hh), (0.085, hh), (0.082, hh - 0.25)]
      rows = []
      for (r, z) in prof:
        row = [bm.verts.new(c + Vector((math.cos(2 * math.pi * k / n) * r, math.sin(2 * math.pi * k / n) * r, z))) for k in range(n)]; rows.append(row)
      for i in range(len(rows) - 1):
        for k in range(n):
          f = bm.faces.new((rows[i][k], rows[i][(k + 1) % n], rows[i + 1][(k + 1) % n], rows[i + 1][k]))
          for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uv].uv = (kk / n, prof[ii][1])
      bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
    bm.normal_update(); uv_rescue(bm, uv)
    return A.done(self.obj, name, self.M['clay'], self.root)

  def trough(self, c, along, length=1.4, width=0.5, height=0.58, name='water_trough'):
    """a hollowed log trough on two chocks: water shows dark in it"""
    rnd = self.rnd; S = self.seed; up = Vector((0, 0, 1)); out = Vector((-along.y, along.x, 0)); A = Acc(); bm, uv = A.bm, A.uv
    n = 12; r = width / 2; zc = height - r; ends = []
    loops = []
    for i in range(7):
      t = i / 6; p = c + along * (t - 0.5) * length + up * zc
      ring = []
      for k in range(n + 1):   # half-pipe outside, flat cut top, hollow inside
        a = math.pi * (1 + k / n); rr = r * (1 + 0.04 * noise.noise(Vector((t * 3, k * 0.4, S))))
        ring.append(p + out * math.cos(a) * rr + up * math.sin(a) * rr)
      inner = [p + (q - p) * 0.78 + up * (0.0 if 0 < j < n else 0.0) for j, q in enumerate(ring)]
      loops.append([bm.verts.new(q) for q in ring] + [bm.verts.new(q) for q in inner[::-1]])
    m = len(loops[0])
    for i in range(6):
      for k in range(m):
        f = bm.faces.new((loops[i][k], loops[i][(k + 1) % m], loops[i + 1][(k + 1) % m], loops[i + 1][k]))
        for l, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))): l[uv].uv = (kk / m * 1.5, ii / 6 * length)
    bm.faces.new(loops[0][::-1]); bm.faces.new(loops[-1]); bm.normal_update(); uv_rescue(bm, uv)
    A.done(self.obj, name, self.M['wood'], self.root)
    B = Acc(); wz = zc - r * 0.22; rb = (zc - r) / 2 - 0.002
    for s_ in (-1, 1):   # two round bearers under it, the trough resting on them
      q = c + along * s_ * length * 0.33
      tube(B, line(q - out * (r + 0.08) + up * rb, q + out * (r + 0.08) + up * rb, 2), sec_round(rb, 8, rnd), up, seed=S + 61 + s_, wob=0.03)
    B.done(self.obj, name + '_bearers', self.M['bark'], self.root)
    W_ = Acc(); bmw, uvw = W_.bm, W_.uv; wr = math.sqrt(max(0.0, (r * 0.78) ** 2 - (zc - wz) ** 2)) - 0.006
    vs = [bmw.verts.new(c + along * sx * (length / 2 - 0.02) + out * sy * wr + up * wz) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bmw.faces.new(vs)
    W_.done(self.obj, name + '_water', self.M['water'], self.root)

  def hay(self, c, along, length=1.6, depth=1.0, height=0.9, name='hay_heap'):
    """a loose hay heap: a slumped mound with stalks combed out of its skin"""
    rnd = self.rnd; S = self.seed; A = Acc(); bm, uv = A.bm, A.uv; out = Vector((-along.y, along.x, 0)); nu, nv = 16, 9; rows = []
    for j in range(nv + 1):
      v = j / nv; row = []
      for i in range(nu):
        a = 2 * math.pi * i / nu; x = math.cos(a) * length / 2; y = math.sin(a) * depth / 2
        s = math.sqrt(max(0.0, 1 - v ** 2)); hz = height * (v ** 0.8) * (1 + 0.12 * noise.noise(Vector((x * 2, y * 2, S))))
        q = c + along * x * s * (1 + 0.08 * noise.noise(Vector((a, v * 3, S + 1)))) + out * y * s + Vector((0, 0, hz - 0.01))
        row.append(bm.verts.new(q))
      rows.append(row)
    for j in range(nv):
      for i in range(nu):
        f = bm.faces.new((rows[j][i], rows[j][(i + 1) % nu], rows[j + 1][(i + 1) % nu], rows[j + 1][i]))
        for l, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (ii / nu * 3, jj / nv * 1.5)
    bm.faces.new(rows[0][::-1])
    bmesh.ops.remove_doubles(bm, verts=rows[-1], dist=1e-4); bm.normal_update(); uv_rescue(bm, uv)
    A.done(self.obj, name, self.M['hay'], self.root)
    B = Acc(); bmb = B.bm
    for k in range(260):   # loose stalks lying on its skin and fallen round its foot
      a = rnd.uniform(0, 2 * math.pi); v = rnd.random() ** 0.7; s = math.sqrt(max(0.0, 1 - v ** 2)) * 1.02 + (0.12 if v < 0.08 else 0)
      p = c + along * math.cos(a) * length / 2 * s + out * math.sin(a) * depth / 2 * s + Vector((0, 0, height * (v ** 0.8) + 0.004))
      d = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-0.2, 0.3))).normalized() * rnd.uniform(0.12, 0.3); w = Vector((-d.y, d.x, 0)).normalized() * 0.003
      vs = [bmb.verts.new(p - w), bmb.verts.new(p + w), bmb.verts.new(p + d + w * 0.3), bmb.verts.new(p + d - w * 0.3)]; fs_ = bmb.faces.new(vs)
      for l, q in zip(fs_.loops, ((0, 0), (0.03, 0), (0.03, 1.0), (0, 1.0))): l[B.uv].uv = q   # one stalk down a strip of the straw
    B.done(self.obj, name + '_stalks', self.M['hay'], self.root)

  def sacks(self, c, along, n=4, name='grain_sacks'):
    """filled sacks leaning in a row against the wall: slumped bodies, a tied neck, cloth folds"""
    rnd = self.rnd; S = self.seed; A = Acc(); bm, uv = A.bm, A.uv; out = Vector((-along.y, along.x, 0)); nu = 12
    for k in range(n):
      cc = c + along * (k - (n - 1) / 2) * 0.5 + out * rnd.uniform(-0.04, 0.04); h = rnd.uniform(0.62, 0.78); tilt = rnd.uniform(-0.06, 0.06)
      prof = [(0.2, 0.0), (0.25, 0.08), (0.26, h * 0.4), (0.22, h * 0.75), (0.12, h * 0.9), (0.05, h * 0.95), (0.07, h * 1.02), (0.06, h * 1.08), (0.0, h * 1.08)]
      rows = []
      for (r, z) in prof:
        row = []
        for i in range(nu):
          a = 2 * math.pi * i / nu; e = 1 + 0.08 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, S + k * 3 + z * 5))) + (0.07 * math.cos(a * 2) if z < h * 0.8 else 0)
          q = cc + along * math.cos(a) * r * e * 1.15 + out * math.sin(a) * r * e * 0.8 + Vector((0, 0, z)) + out * (z * tilt)
          row.append(bm.verts.new(q))
        rows.append(row)
      for j in range(len(rows) - 1):
        for i in range(nu):
          f = bm.faces.new((rows[j][i], rows[j][(i + 1) % nu], rows[j + 1][(i + 1) % nu], rows[j + 1][i]))
          for l, (ii, jj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uv].uv = (ii / nu * 1.6, prof[jj][1] * 1.4)
      bm.faces.new(rows[0][::-1]); bmesh.ops.remove_doubles(bm, verts=rows[-1], dist=1e-4)
    bm.normal_update(); uv_rescue(bm, uv)
    A.done(self.obj, name, self.M['sack'], self.root)

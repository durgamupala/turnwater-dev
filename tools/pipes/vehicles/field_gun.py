#!/usr/bin/env python3
"""Field gun + ammunition limber recipe (town round, 22-23 Dec; Deadstill battle in the fields).

  python3 vehicles/field_gun.py specs/town_field_gun.json OUTDIR      (pip bpy 4.x/5.x, CPU Cycles bake)

Builds two glbs that share ONE baked 512 px atlas (colour, metal/rough, tangent normal): <gun_id>.glb and
<limber_id>.glb, plus raw (unpacked) copies for the Blender gates. Original late-19th-century design: steel
quick-firing breech-loader in a cradle with a recoil buffer, on a two-wheeled wooden-spoked carriage (iron tyres,
banded hubs, axle tree, riveted box trail converging to a spade and a lunette), riveted shield with a rolled top edge
and a barrel slot, screw elevating gear and traversing hand wheels, tangent sight + foresight, axle-tree seats;
limber with a closed planked chest (strapped lid its own node), frame, splinter bar + swingletrees, ironed pole with a
neck yoke on a pole prop, and a big pintle hook at the rear for the gun's lunette.

Node layout (glTF, Y up, metres, origin on the ground under the axle centre, muzzle / pole toward +Z):
  gun   : <gun_id> (root, extras tw) > carriage, wheel_left, wheel_right, cradle > barrel > muzzle,
          crew_1..crew_4, trail_eye
  limber: <limber_id> (root, extras tw) > limber_body, wheel_left, wheel_right, lid, hitch
  cradle: origin on the trunnion axis; elevation = rotation of the cradle about local -X (positive raises the muzzle);
          carries the trunnions, the trough and the recoil buffer.
  barrel: child of cradle at its origin (so it too pivots at the trunnions); bore = local +Z; recoil slides it along
          local -Z by tw.barrel.recoil_m on the cradle.
  crew_N: on the ground at a serving position, local +Z = the way the man faces (tw.crew[].facing / yaw_deg).
Every named node is a pivot EMPTY with its mesh as a child '<name>_geo' (meshopt quantization rewrites mesh-node
transforms). All four wheels share one mesh (one set of atlas texels: the texel budget goes to the plates and wood).
UVs are built per primitive in metres (strips along tubes/rings with the grain along U, planar per box face) and
packed without rotation, so wood grain is drawn in UV space along each part.
Recipe assertions (GUN_*, LIMBER_*) raise before export; qa/gun_gate.py re-checks the shipped glbs.
"""
import sys, os, json, math
import bpy, bmesh
from mathutils import Vector, Matrix

SPEC, OUT = sys.argv[-2], sys.argv[-1]
S = json.load(open(SPEC)); os.makedirs(OUT, exist_ok=True)
W = S['wheel']; G = S['gun']; L = S['limber']; R = W['radius']; TX = S['track'] / 2

MATS = ['paint_olive', 'paint_barrel', 'wood_paint', 'iron_tyre', 'steel_bare', 'bore', 'iron_band', 'chest_wood', 'leather_strap', 'iron_dark']
MI = {m: i for i, m in enumerate(MATS)}
GEO = {}
LAYERS = ('mud', 'riv', 'pu', 'pv', 'soot')
GS = (1.6, 70.0)   # grain: 1.6 cycles/m along, 70 across

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ------------------------------------------------------------------ geometry kit (bmesh, Blender frame Z up, UVs in metres)
class Part:
  def __init__(self, name):
    self.name = name; self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new('UVMap')
    self.L = {k: self.bm.verts.layers.float.new(k) for k in LAYERS}; self.gc = self.bm.verts.layers.float_vector.new('gc')
  def v(self, p): return self.bm.verts.new(p)
  def f(self, vs, mat, uvs=None):
    try: fc = self.bm.faces.new(vs)
    except ValueError: return None
    fc.material_index = MI[mat]
    if uvs is None:   # planar, U along the face's longest edge (grain / beam length)
      P = [v.co for v in vs]; n = Vector()
      for i in range(len(P)): a, b = P[i], P[(i + 1) % len(P)]; n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
      n = n.normalized() if n.length > 1e-9 else Vector((0, 0, 1))
      e = max(((P[(i + 1) % len(P)] - P[i]) for i in range(len(P))), key=lambda x: x.length); u = e.normalized(); w = n.cross(u)
      uvs = [((p - P[0]).dot(u), (p - P[0]).dot(w)) for p in P]
    for lp, uv in zip(fc.loops, uvs): lp[self.uv].uv = uv
    return fc
  def grain(self, v, along, a1, a2):   # grain space (metres x stretch): streaks run along the part's length
    v[self.gc] = (along * GS[0], a1 * GS[1], a2 * GS[1])
  def tag(self, verts, riv, pu, pv):
    for v in verts: v[self.L['riv']] = riv; v[self.L['pu']] = pu(v.co); v[self.L['pv']] = pv(v.co)

def frame(d):
  d = Vector(d).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
  a = d.cross(up).normalized(); b = a.cross(d).normalized(); return a, b, d

def box(P, c, size, mat, rot=None):
  c = Vector(c); hx, hy, hz = [s / 2 for s in size]; M = rot or Matrix.Identity(3)
  pts = [c + M @ Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
  vs = [P.v(p) for p in pts]; ax = max(range(3), key=lambda i: size[i]); o_ = [i for i in range(3) if i != ax]
  for v, (sz, sy, sx) in zip(vs, [(sz, sy, sx) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]):
    l_ = (sx * hx, sy * hy, sz * hz); P.grain(v, l_[ax] + c.length, l_[o_[0]], l_[o_[1]])
  for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): P.f([vs[i] for i in q], mat)
  return vs

def tube(P, p0, p1, r0, r1, segs, mat, caps=True, ell=1.0, phase=0.0, side=None, max_len=0.6):
  """tube, split every max_len along its length (short UV strips pack tightly without rotation)."""
  p0, p1 = Vector(p0), Vector(p1); a, b, d = frame(p1 - p0); rings = []; ln = (p1 - p0).length
  if side is not None:
    a = Vector(side); a = (a - d * a.dot(d)).normalized(); b = d.cross(a).normalized()
  ns = max(1, math.ceil(ln / max_len)); ts = [i / ns for i in range(ns + 1)]
  for t in ts:
    p = p0.lerp(p1, t); r = r0 + (r1 - r0) * t; ring = []
    for k in range(segs):
      ca, cb = r * math.cos(phase + 2 * math.pi * k / segs), r * ell * math.sin(phase + 2 * math.pi * k / segs)
      v = P.v(p + a * ca + b * cb); P.grain(v, t * ln + p0.length, ca, cb); ring.append(v)
    rings.append(ring)
  arc = 2 * math.pi * (r0 + r1) / 2 * (1 + ell) / 2 / segs; sl = ln / ns
  for i in range(ns):
    for k in range(segs):
      k2 = (k + 1) % segs; P.f([rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]], mat, [(0, k * arc), (0, (k + 1) * arc), (sl, (k + 1) * arc), (sl, k * arc)])
  if caps: P.f(rings[0][::-1], mat); P.f(rings[-1], mat)
  return rings

def revolve(P, prof, segs, mats, axis='x', origin=(0, 0, 0), phase=-math.pi / 2, closed=False):
  """prof [(s, r)], s along the axis ('x' = +X, '-y' = -Y); mats per band. r == 0 makes a pole vertex.
  UVs: U around (grain along the ring), restarting every quarter turn (packable strips), V along the profile."""
  o = Vector(origin); rings = []
  for s, r in prof:
    if r <= 1e-6:
      p = {'x': Vector((s, 0, 0)), '-y': Vector((0, -s, 0))}[axis]; rings.append([P.v(o + p)] * segs); continue
    ring = []
    for k in range(segs):
      t = phase + 2 * math.pi * k / segs
      p = Vector((s, r * math.cos(t), r * math.sin(t))) if axis == 'x' else Vector((r * math.cos(t), -s, r * math.sin(t)))
      v = P.v(o + p); v[P.gc] = (r * math.cos(t) * GS[0], r * math.sin(t) * GS[0], (s * 0.8 + r) * GS[1]); ring.append(v)   # along the ring, no seam
    rings.append(ring)
  n = len(prof) if closed else len(prof) - 1; Q = max(1, round(segs / 4))
  for i in range(n):
    i2 = (i + 1) % len(prof); A, B = rings[i], rings[i2]; m = mats[i] if isinstance(mats, list) else mats
    (sa, ra), (sb, rb) = prof[i], prof[i2]; bl = math.hypot(sb - sa, rb - ra); arc = 2 * math.pi * max(ra, rb, 1e-3) / segs
    for k in range(segs):
      k2 = (k + 1) % segs; q0 = (k // Q) * Q; u0, u1 = (k - q0) * arc, (k + 1 - q0) * arc
      q = [(A[k], (u0, 0)), (A[k2], (u1, 0)), (B[k2], (u1, bl)), (B[k], (u0, bl))]; vs = []; uvs = []
      for vv, uv in q:
        if vv in vs: continue
        vs.append(vv); uvs.append(uv)
      if len(vs) >= 3: P.f(vs, m, uvs)
  return rings

def torus(P, c, axis, Rr, r, su, sv, mat, arc=2 * math.pi, start=0.0):
  c = Vector(c); a, b, d = frame(axis); rings = []; full = arc >= 2 * math.pi - 1e-6; nu = su if full else su + 1
  for i in range(nu):
    t = start + arc * i / su; out = (a * math.cos(t) + b * math.sin(t)); cen = c + out * Rr
    rings.append([P.v(cen + out * (r * math.cos(2 * math.pi * j / sv)) + d * (r * math.sin(2 * math.pi * j / sv))) for j in range(sv)])
  du, dv = arc * Rr / su, 2 * math.pi * r / sv
  for i in range(su):
    A, B = rings[i], rings[(i + 1) % nu]
    for j in range(sv):
      j2 = (j + 1) % sv; P.f([A[j], B[j], B[j2], A[j2]], mat, [(i * du, j * dv), ((i + 1) * du, j * dv), ((i + 1) * du, (j + 1) * dv), (i * du, (j + 1) * dv)])
  if not full: P.f(rings[0][::-1], mat); P.f(rings[-1], mat)

def beam(P, p0, p1, w, h, mat, ext=0.0, riv=0):
  """box from p0 to p1 (extended by ext at both ends), w across (horizontal), h the other way. riv=2: rivet row on
  the centre line of the wide faces (pu along, pv across)."""
  p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); a = d.cross(Vector((0, 0, 1)))
  a = a.normalized() if a.length > 1e-6 else Vector((1, 0, 0)); b = a.cross(d).normalized()
  M = Matrix((a, d, b)).transposed(); vs = box(P, (p0 + p1) / 2, (w, (p1 - p0).length + 2 * ext, h), mat, M)
  if riv: P.tag(vs, riv, lambda q: (q - p0).dot(d), lambda q: (q - (p0 + p1) / 2).dot(a))
  return vs

def prism(P, poly, x0, x1, mat, xfun=None):
  """polygon [(y, z)] extruded along X from x0 to x1; xfun(y) adds an x offset (converging trail)."""
  off = xfun or (lambda y: 0.0)
  A = [P.v((x0 + off(y), y, z)) for y, z in poly]; B = [P.v((x1 + off(y), y, z)) for y, z in poly]; n = len(poly)
  P.f(A[::-1], mat, [(y, z) for y, z in poly][::-1]); P.f(B, mat, [(y, z) for y, z in poly])
  for i in range(n): j = (i + 1) % n; P.f([A[i], A[j], B[j], B[i]], mat)

def mesh_of(P, mudfn=None, sharp_deg=34):
  bm = P.bm
  if mudfn:
    for v in bm.verts: v[P.L['mud']] = max(0.0, min(1.0, mudfn(v.co)))
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  for e in bm.edges:
    e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(sharp_deg))
  for fc in bm.faces: fc.smooth = True
  me = bpy.data.meshes.new(P.name); bm.to_mesh(me); bm.free()
  for m in MATS: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
  return me

def node(name, parent, loc, me, rotz=0.0):
  # the named node is a pivot empty; its mesh is a child '<name>_geo' at identity (or turned 180 deg for a mirrored
  # wheel), so packing (meshopt quantization rewrites mesh-node transforms) never moves a pivot the game animates about
  piv = bpy.data.objects.new(name, None); piv.empty_display_size = 0.1; scn.collection.objects.link(piv)
  if parent: piv.parent = parent
  piv.location = loc
  ob = bpy.data.objects.new(name + '_geo', me); scn.collection.objects.link(ob); ob.parent = piv; ob.rotation_euler = (0, 0, rotz); GEO[name] = ob
  return piv

def finish(P, parent=None, loc=(0, 0, 0), mudfn=None, sharp_deg=34):
  return node(P.name, parent, loc, mesh_of(P, mudfn, sharp_deg))

def empty(name, parent, loc, yaw=0.0, size=0.15):
  e = bpy.data.objects.new(name, None); e.empty_display_size = size; scn.collection.objects.link(e)
  e.parent = parent; e.location = loc; e.rotation_euler = (0, 0, yaw); return e

def smooth01(e0, e1, x): t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ wheel (one mesh, shared by all four wheels)
def wheel_mesh():
  P = Part('wheel'); segs = W['segs']; tw_, tt = W['tyre_w'] / 2, W['tyre_t']; fw, fd = W['felloe_w'] / 2, W['felloe_d']
  revolve(P, [(-tw_, R - tt), (tw_, R - tt), (tw_, R), (-tw_, R)], segs, 'iron_tyre', 'x', closed=True)
  ri = R - tt - fd
  revolve(P, [(-fw, ri), (fw, ri), (fw, R - tt + 0.003), (-fw, R - tt + 0.003)], segs, 'wood_paint', 'x', closed=True)
  hr = W['hub_r']; hi, ho = W['hub_in'], W['hub_out']
  hub = [(-hi, 0.0), (-hi, 0.07), (-hi + 0.035, 0.092), (-0.05, hr), (0.05, hr), (ho - 0.03, 0.068), (ho, 0.05), (ho, 0.0)]
  revolve(P, hub, 8, ['paint_olive', 'iron_band', 'paint_olive', 'iron_band', 'paint_olive', 'iron_dark', 'iron_dark'], 'x')   # nave bands are hub rings
  n = W['spokes']; (a0, b0), (a1, b1) = W['spoke_hub'], W['spoke_rim']
  for k in range(n):
    t = 2 * math.pi * (k + 0.5) / n; d = Vector((0, math.cos(t), math.sin(t)))
    tube(P, d * (hr - 0.01), d * (ri + 0.025), a0 / 2, a1 / 2, 6, 'wood_paint', caps=False, ell=b0 / a0, side=(1, 0, 0))
  def wmud(c):   # wheel-local, height-driven: caked at the bottom of the wheel (tyre + lower felloe), gone ~40 cm up
    r = math.hypot(c.y, c.z); h = smooth01(-0.05 * R, -0.70 * R, c.z)
    return h * (0.58 if r > R - W['tyre_t'] - 0.002 else 1.0 if r > 0.6 * R else 0.70)   # tyre: clods in its cavities only (keeps the iron band)
  return mesh_of(P, mudfn=wmud)

WMESH = []
def wheel(name, parent, x, side):
  if not WMESH: WMESH.append(wheel_mesh())
  return node(name, parent, (x, 0, R), WMESH[0], rotz=0.0 if side > 0 else math.pi)

# ------------------------------------------------------------------ gun
def cheek_x(y):
  x0, x1 = G['cheek_x']; return x0 + (x1 - x0) * max(0.0, min(1.0, (y - 0.2) / (2.78 - 0.2)))

SH = G['shield']; SH_TILT = math.radians(SH['tilt_deg']); SH_R = Matrix.Rotation(-SH_TILT, 3, 'X')
def shp(x, z, d=0.0): return Vector((0, SH['y'], SH['z'][0])) + SH_R @ Vector((x, d, z - SH['z'][0]))

def gun_carriage(root):
  P = Part('carriage'); cw = G['cheek_w']; poly = G['cheek_profile']
  for sgn in (1, -1):
    xf = (lambda y, s=sgn: s * (cheek_x(y) - G['cheek_x'][0]))
    xc = sgn * G['cheek_x'][0]; prism(P, poly, xc - cw / 2, xc + cw / 2, 'paint_olive', xf)
    # riveted angle-iron flanges: along the cheek top (poly[1..6]) and the trail bottom (poly[8]..poly[9])
    for (y0, z0), (y1, z1) in zip(poly[1:6], poly[2:7]):
      beam(P, (sgn * cheek_x(y0), y0, z0 + 0.007), (sgn * cheek_x(y1), y1, z1 + 0.007), cw + 0.03, 0.014, 'iron_band', ext=0.006, riv=2)
    (y0, z0), (y1, z1) = poly[8], poly[9]
    beam(P, (sgn * cheek_x(y0), y0, z0 - 0.007), (sgn * cheek_x(y1), y1, z1 - 0.007), cw + 0.03, 0.014, 'iron_band', ext=0.006, riv=2)
    ty, tz = G['trunnion']; box(P, (sgn * (G['cheek_x'][0] + 0.005), ty, tz - 0.005), (cw + 0.026, 0.13, 0.10), 'iron_band')   # 2 mm proud of the flange (coplanar at x 0.255 in round 3)
    tube(P, (sgn * (G['cheek_x'][0] + cw / 2 + 0.008), ty, tz), (sgn * (G['cheek_x'][0] + cw / 2 + 0.03), ty, tz), 0.038, 0.038, 12, 'steel_bare')
  def zr(y):
    top = poly[1:7]; bot = poly[7:] + poly[:1]
    def at(pts, y):
      pts = sorted(pts)
      for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        if ya <= y <= yb: return za + (zb - za) * (y - ya) / max(1e-6, yb - ya)
      return pts[0][1] if y < pts[0][0] else pts[-1][1]
    return at(bot, y), at(top, y)
  for y, h in ((0.62, 0.10), (1.55, None), (2.40, None)):   # no front transom: the recoil buffer passes there
    b_, t_ = zr(y); z0, z1 = (b_ + 0.01, b_ + 0.01 + h) if h else (b_ + 0.01, t_ - 0.02); xi = cheek_x(y)
    box(P, (0, y, (z0 + z1) / 2), (2 * xi, 0.07, z1 - z0), 'paint_olive')
  ey, ez = G['trail_eye']
  box(P, (0, 2.80, 0.215), (2 * cheek_x(2.78) + cw + 0.016, 0.14, 0.13), 'iron_band')
  box(P, (0, 2.885, 0.205), (0.085, 0.07, 0.04), 'iron_band')
  torus(P, (0, ey, ez), (0, 0, 1), 0.048, 0.016, 14, 6, 'steel_bare')
  for sgn in (1, -1):
    xo = sgn * (cheek_x(2.5) + cw / 2); pts = [(xo, 2.36, 0.40), (xo + sgn * 0.13, 2.40, 0.42), (xo + sgn * 0.13, 2.62, 0.36), (xo, 2.66, 0.33)]
    for a, b in zip(pts, pts[1:]): tube(P, a, b, 0.016, 0.016, 5, 'iron_band')
  sp = G['spade']; y0, w2 = sp['y'], sp['w'] / 2; tb = sp['tip_back']; th = 0.024
  blade = [(y0 + tb, 0.0), (y0 + tb * 0.2 + 0.02, sp['top_z'] - 0.005), (y0 + 0.02 + th, sp['top_z'] - 0.005), (y0 + tb + th + 0.012, 0.03)]
  A = [P.v((-w2 + (0.06 if z < 0.02 else 0), y, z)) for y, z in blade]; B = [P.v((w2 - (0.06 if z < 0.02 else 0), y, z)) for y, z in blade]
  P.f(A[::-1], 'steel_bare'); P.f(B, 'steel_bare')
  for i in range(4): j = (i + 1) % 4; P.f([A[i], A[j], B[j], B[i]], 'steel_bare')
  for sgn in (1, -1):
    box(P, (sgn * (w2 - 0.03), y0 + 0.08, 0.17), (0.02, 0.18, 0.08), 'iron_band', Matrix.Rotation(-0.5, 3, 'X'))
  hub_in = TX - W['hub_in'] - 0.002
  box(P, (0, 0, R - 0.005), (2 * hub_in, 0.12, 0.12), 'paint_olive')
  box(P, (0, 0.0, R + 0.065), (2 * (cheek_x(0) + cw / 2) + 0.016, 0.14, 0.02), 'iron_band')
  # shield: riveted plate (rows on the edges, round the slot and on the stiffener lines), folded edges, rolled top
  z0, z1 = SH['z']; t = 0.012; hw, sw = SH['half_w'], SH['slot_half_w']; s0, s1 = SH['slot_z']
  inv = SH_R.inverted()
  def panel(xa, xb, za, zb):
    c = (shp(xa, za) + shp(xb, zb)) / 2; vs = box(P, c, (xb - xa, t, zb - za), 'paint_olive', SH_R)
    P.tag(vs, 1, lambda q: (inv @ (q - shp(0, z0))).x, lambda q: (inv @ (q - shp(0, z0))).z)
  panel(-hw, -sw, z0, z1); panel(sw, hw, z0, z1); panel(-sw, sw, s1, z1); panel(-sw, sw, z0, s0)
  for sgn in (1, -1):
    c = shp(sgn * (hw - 0.004), (z0 + z1) / 2, 0.035); box(P, c, (0.012, 0.07, z1 - z0), 'paint_olive', SH_R)
  tube(P, shp(-hw - 0.005, z1 + 0.008), shp(hw + 0.005, z1 + 0.008), 0.017, 0.017, 8, 'paint_olive')
  for z in (z0 + 0.22, s1 + 0.10):
    for sgn in (1, -1): box(P, (shp(sgn * (hw + sw) / 2, z, t / 2 + 0.018)), (hw - sw - 0.03, 0.036, 0.03), 'iron_band', SH_R)
  for z in (0.76, 0.98):
    for sgn in (1, -1):
      beam(P, (sgn * cheek_x(0), -0.28, z), shp(sgn * cheek_x(0), z, 0.0), 0.036, 0.04, 'iron_band', ext=0.01)
  # elevating gear: screw + nut box on the transom, cross shaft, hand wheel on the right (-X)
  ty, tz = G['trunnion']; br = G['barrel_profile'][4][1]; ys = 0.62; bz = tz - br - 0.004
  b_, _ = zr(ys); box(P, (0, ys, b_ + 0.14), (0.11, 0.11, 0.09), 'iron_band')
  tube(P, (0, ys, b_ + 0.18), (0, ys, bz - 0.02), 0.026, 0.026, 10, 'steel_bare')
  box(P, (0, ys, bz - 0.012), (0.11, 0.09, 0.022), 'steel_bare')
  def handwheel(hx, yy, hz, shaft_to):
    tube(P, (shaft_to, yy, hz), (hx, yy, hz), 0.016, 0.016, 8, 'steel_bare')
    torus(P, (hx, yy, hz), (1, 0, 0), 0.115, 0.013, 12, 4, 'iron_band')
    for k in range(4):
      t_ = k * math.pi / 2 + math.pi / 4; tube(P, (hx, yy, hz), (hx, yy + 0.112 * math.cos(t_), hz + 0.112 * math.sin(t_)), 0.008, 0.008, 5, 'iron_band', caps=False)
    tube(P, (hx, yy + 0.115, hz), (hx + math.copysign(0.07, hx), yy + 0.115, hz), 0.012, 0.012, 6, 'iron_band')   # crank handle
  handwheel(-(cheek_x(ys) + cw / 2 + 0.07), ys, b_ + 0.14, 0.0)
  # traversing gear on the left cheek (screw box + hand wheel), worked by the layer
  yt = 0.95; bt, tt_ = zr(yt); xt = cheek_x(yt) + cw / 2
  box(P, (xt + 0.03, yt, (bt + tt_) / 2), (0.06, 0.16, 0.10), 'iron_band')
  box(P, (xt + 0.007, yt, ((bt + tt_) / 2 + 0.04 + tt_) / 2), (0.014, 0.10, tt_ - (bt + tt_) / 2 - 0.04), 'iron_band')   # hanger from the top flange
  handwheel(xt + 0.14, yt, (bt + tt_) / 2, xt + 0.055)
  for sgn in (1, -1):
    xs = sgn * (cheek_x(0) + cw / 2 + 0.20)
    box(P, (xs, 0.03, R + 0.24), (0.30, 0.26, 0.035), 'wood_paint')
    for dy in (-0.07, 0.09): box(P, (xs, dy, R + 0.15), (0.03, 0.03, 0.17), 'iron_band')
    box(P, (xs, 0.17, R + 0.36), (0.28, 0.02, 0.18), 'iron_band', Matrix.Rotation(-0.15, 3, 'X'))
  mud = lambda c: (1.0 if c.y > 2.5 and c.z < 0.30 else 0.0) + smooth01(0.50, 0.04, c.z) * 1.0
  return finish(P, root, mudfn=mud)

def gun_cradle(root):
  """cradle (trunnions, trough, recoil buffer): the elevating mass; the barrel rides in it."""
  P = Part('cradle'); xi = G['cheek_x'][0] - G['cheek_w'] / 2 - 0.002; br0 = G['barrel_profile'][4][1]
  tube(P, (-xi, 0, 0), (xi, 0, 0), 0.05, 0.05, 10, 'paint_olive')                        # trunnion pins + bearing
  cy0, cy1 = -0.45, 0.32; top = -br0 - 0.002                                                  # s range (forward +) of the trough
  for sgn in (1, -1): box(P, (sgn * 0.085, -(cy0 + cy1) / 2, top - 0.05), (0.03, cy1 - cy0, 0.10), 'paint_olive')
  box(P, (0, -(cy0 + cy1) / 2, top - 0.11), (0.20, cy1 - cy0, 0.03), 'paint_olive')
  for s in (cy0 + 0.04, -0.06, cy1 - 0.04): box(P, (0, -s, top - 0.06), (0.14, 0.03, 0.10), 'iron_band')
  rz = top - 0.125 - 0.06; r0, r1 = -0.40, G.get('buffer_s', 0.98)                                                # recoil buffer under the barrel
  tube(P, (0, -r0, rz), (0, -r1, rz), 0.058, 0.058, 10, 'paint_barrel')
  for s in (r0 + 0.02, 0.45, r1 - 0.02): tube(P, (0, -s + 0.018, rz), (0, -s - 0.018, rz), 0.064, 0.064, 10, 'iron_band')
  tube(P, (0, -r1, rz), (0, -r1 - 0.025, rz), 0.035, 0.03, 10, 'steel_bare')
  for s in (r0 + 0.15, cy1 - 0.1): box(P, (0, -s, rz + 0.06), (0.06, 0.05, 0.05), 'iron_band')
  ty, tz = G['trunnion']
  return finish(P, root, (0, ty, tz), sharp_deg=30)

def gun_barrel(cradle):
  P = Part('barrel'); prof = [tuple(p) for p in G['barrel_profile']]; m0 = prof[-1][0]; br = G['bore_r']
  prof += [(m0, br), (m0 - G['bore_depth'], br), (m0 - G['bore_depth'], 0.0)]
  mats = ['steel_bare', 'steel_bare', 'steel_bare'] + ['paint_barrel'] * (len(G['barrel_profile']) - 4) + ['steel_bare', 'bore', 'bore']
  revolve(P, prof, 12, mats, '-y')
  ri = G['barrel_profile'][4][1]; s0 = prof[0][0]
  # breech ring: squared block round the breech end, carrier hinge on the right, lever across the face
  box(P, (0, -(s0 + 0.13), 0.005), (0.30, 0.24, 0.27), 'paint_barrel')
  tube(P, (-0.16, -s0, -0.09), (-0.16, -s0, 0.10), 0.026, 0.026, 8, 'steel_bare')
  box(P, (-0.05, -s0 + 0.022, -0.01), (0.20, 0.03, 0.035), 'steel_bare', Matrix.Rotation(0.35, 3, 'Y'))
  tube(P, (0.06, -s0 + 0.03, -0.05), (0.06, -s0 + 0.12, -0.05), 0.018, 0.018, 6, 'iron_band')
  box(P, (0.13, 0.50, ri + 0.03), (0.05, 0.07, 0.09), 'iron_dark')                        # tangent sight socket (left)
  box(P, (0.13, 0.50, ri + 0.14), (0.022, 0.022, 0.16), 'iron_dark')                      # sight bar: blackened steel, no bright edge
  box(P, (0.13, 0.50, ri + 0.225), (0.04, 0.018, 0.025), 'iron_dark')
  pm = G['barrel_profile'][10]; box(P, (0, -pm[0] - 0.03, pm[1] + 0.018), (0.01, 0.05, 0.04), 'iron_dark')
  for v in P.bm.verts: v[P.L['soot']] = smooth01(m0 - 0.80, m0 - 0.05, -v.co.y)   # powder soot over the last ~0.8 m
  return finish(P, cradle, (0, 0, 0), sharp_deg=30)

def build_gun():
  root = empty(S['gun_id'], None, (0, 0, 0), size=0.4)
  car = gun_carriage(root)
  wl = wheel('wheel_left', root, TX, 1); wr = wheel('wheel_right', root, -TX, -1)
  cra = gun_cradle(root); bar = gun_barrel(cra); cra.rotation_euler.x = -math.radians(G.get('rest_elev_deg', 0.0))
  m = empty('muzzle', bar, (0, -G['barrel_profile'][-1][0], 0), yaw=0.0, size=0.1)
  ey, ez = G['trail_eye']; te = empty('trail_eye', root, (0, ey, ez), yaw=math.pi, size=0.1)
  crew = []
  for c in G['crew']:
    x, y = c['pos']
    if 'face' in c: fx, fy = c['face']
    else: fx, fy = c['face_to'][0] - x, c['face_to'][1] - y
    n = math.hypot(fx, fy); fx, fy = fx / n, fy / n; yaw = math.atan2(fx, -fy)
    crew.append((empty(c['name'], root, (x, y, 0), yaw=yaw, size=0.25), c, (fx, fy)))
  return root, car, (wl, wr), bar, m, te, crew, cra

# ------------------------------------------------------------------ far LOD (one mesh, ~600 tris, same frame + atlas)
LOD_ID = S['gun_id'] + '_lod'
def build_gun_lod():
  """far stand-in for 15 m+: wheels (16-sided rim ring + 6 flat spokes + hub), cheeks, axle, shield, cradle, barrel
  at the rest elevation, seats, spade. Its mesh node is '<gun>_LOD1' so the gates' '_LOD' rules skip it."""
  root = empty(LOD_ID, None, (0, 0, 0), size=0.4); P = Part(S['gun_id'] + '_LOD1'); cw = G['cheek_w']
  for sx in (TX, -TX):
    o = Vector((sx, 0, R)); ri = R - W['tyre_t'] - W['felloe_d']
    revolve(P, [(-0.034, ri), (0.034, ri), (0.034, R), (-0.034, R)], 16, ['wood_paint', 'iron_tyre', 'iron_tyre', 'wood_paint'], 'x', origin=o, closed=True)
    for k in range(3):
      t = math.pi * k / 3 + math.pi / 6; box(P, o, (0.03, 2 * ri + 0.02, 0.04), 'wood_paint', Matrix.Rotation(t, 3, 'X'))
    box(P, o, (0.24, 0.18, 0.18), 'paint_olive')
  pr = G['cheek_profile']; sp = [pr[0], pr[1], pr[4], pr[5], pr[6], pr[7], pr[8], pr[9], pr[10]]
  for sgn in (1, -1):
    xc = sgn * G['cheek_x'][0]; prism(P, sp, xc - cw / 2, xc + cw / 2, 'paint_olive', lambda y, s_=sgn: s_ * (cheek_x(y) - G['cheek_x'][0]))
  box(P, (0, 0, R - 0.005), (2 * (TX - 0.12), 0.12, 0.12), 'paint_olive')
  box(P, (0, 2.86, 0.215), (2 * cheek_x(2.78) + cw, 0.27, 0.13), 'iron_band')   # trail end out to the lunette
  sd = G['spade']; box(P, (0, sd['y'] + 0.01, sd['top_z'] / 2 + 0.002), (sd['w'], 0.03, sd['top_z']), 'steel_bare', Matrix.Rotation(0.25, 3, 'X'))
  z0, z1 = SH['z']; box(P, shp(0, (z0 + z1) / 2), (2 * SH['half_w'], 0.02, z1 - z0), 'paint_olive', SH_R)
  for sgn in (1, -1): box(P, (sgn * (cheek_x(0) + cw / 2 + 0.20), 0.03, R + 0.24), (0.30, 0.26, 0.035), 'wood_paint')
  ty, tz = G['trunnion']; old = set(P.bm.verts); bp = G['barrel_profile']; m0 = bp[-1][0]
  revolve(P, [(bp[0][0], 0.0), (bp[0][0], bp[2][1]), (bp[6][0], bp[6][1]), (bp[8][0], bp[8][1]), (m0, bp[-3][1]), (m0, 0.0)], 8, 'paint_barrel', '-y', origin=(0, ty, tz))
  br0 = bp[4][1]; box(P, (0, ty + 0.06, tz - br0 - 0.06), (0.20, 0.80, 0.12), 'paint_olive')
  box(P, (0, ty - (G.get('buffer_s', 0.98) - 0.40) / 2, tz - br0 - 0.185), (0.12, G.get('buffer_s', 0.98) + 0.40, 0.12), 'paint_barrel')
  box(P, (0, ty - bp[0][0] - 0.13, tz + 0.005), (0.30, 0.24, 0.27), 'paint_barrel')
  nv = [v for v in P.bm.verts if v not in old]
  bmesh.ops.rotate(P.bm, verts=nv, cent=Vector((0, ty, tz)), matrix=Matrix.Rotation(-math.radians(G.get('rest_elev_deg', 0.0)), 3, 'X'))
  for v in nv: v[P.L['soot']] = smooth01(m0 - 0.55, m0 - 0.02, (Vector((0, ty, tz)) - v.co).length) if v.co.y < ty - 1.0 else 0.0
  for fc in P.bm.faces:   # far LOD: a third of the near texel density (seen from 15 m+), leaves the atlas to the near mesh
    for lp in fc.loops: lp[P.uv].uv *= 0.35
  node(P.name, root, (0, 0, 0), mesh_of(P, mudfn=lambda c: 1.0 if c.y > 2.5 else smooth01(0.45, 0.08, c.z) * 0.8))
  return root

# ------------------------------------------------------------------ limber
def build_limber():
  root = empty(S['limber_id'], None, (0, 0, 0), size=0.4); P = Part('limber_body'); ch = L['chest']; hz = R + 0.10
  hub_in = TX - W['hub_in'] - 0.002
  box(P, (0, 0, R - 0.005), (2 * hub_in, 0.12, 0.12), 'paint_olive')
  for x in (-0.45, 0.45): box(P, (x, -0.08, R + 0.095), (0.07, 1.32, 0.08), 'paint_olive')
  for x in (-0.09, 0.09): box(P, (x, -0.33, R + 0.09), (0.07, 0.86, 0.07), 'paint_olive')
  box(P, (0, 0.55, R + 0.10), (1.0, 0.08, 0.065), 'paint_olive')
  box(P, (0, -0.74, R + 0.10), (1.48, 0.08, 0.065), 'paint_olive')
  for x in (-0.47, 0.47):
    box(P, (x, -0.83, R + 0.095), (0.72, 0.055, 0.055), 'wood_paint'); box(P, (x, -0.79, R + 0.095), (0.05, 0.05, 0.05), 'iron_band')
    for sx in (-0.34, 0.34): box(P, (x + sx, -0.865, R + 0.095), (0.03, 0.03, 0.03), 'iron_band')
  # pole (12-sided, ironed: ferrules, tip iron, neck yoke rings), pole prop to the ground
  py0, py1 = 0.30, L['pole']['tip'][0]; r0, r1 = L['pole']['r']
  tube(P, (0, py0, hz), (0, py1, hz), r0, r1, 12, 'wood_paint')
  for s in (-0.95, -1.9, -2.9):
    rr = r0 + (r1 - r0) * (s - py0) / (py1 - py0) + 0.005; tube(P, (0, s + 0.03, hz), (0, s - 0.03, hz), rr, rr, 12, 'iron_dark')
  tube(P, (0, py1 + 0.12, hz), (0, py1 - 0.06, hz), r1 + 0.007, r1 - 0.004, 12, 'iron_dark')
  box(P, (0, py1 + 0.18, hz), (0.82, 0.055, 0.055), 'wood_paint')
  for sx in (-0.38, 0.38): torus(P, (sx, py1 + 0.18, hz - 0.045), (0, 1, 0), 0.03, 0.008, 10, 5, 'iron_band')
  pp = py1 + 0.70; tube(P, (0, pp, hz - r0 * 0.6), (0, pp + 0.215, 0.075), 0.026, 0.024, 8, 'wood_paint')
  tube(P, (0, pp + 0.205, 0.105), (0, pp + 0.24, 0.0), 0.029, 0.006, 8, 'iron_dark')   # iron shoe ending in a blunt point (round 3: a flat pad read as a placement block)
  box(P, (0, pp + 0.01, hz - 0.05), (0.08, 0.06, 0.035), 'iron_band')
  # chest: planked box on battens, iron corner straps + bands, handle irons, hasps, footboard
  cz0, cz1 = ch['z']; cy, cw2, cd2 = ch['y'], ch['w'] / 2, ch['d'] / 2
  for y in (cy - cd2 + 0.08, cy + cd2 - 0.08): box(P, (0, y, (R + 0.135 + cz0) / 2), (cw2 * 2 - 0.1, 0.07, cz0 - R - 0.135 + 0.004), 'paint_olive')
  box(P, (0, cy, (cz0 + cz1) / 2), (2 * cw2, 2 * cd2, cz1 - cz0), 'chest_wood')
  for sx in (-1, 1):
    for sy in (-1, 1): box(P, (sx * (cw2 - 0.01), cy + sy * (cd2 - 0.01), (cz0 + cz1) / 2), (0.045, 0.045, cz1 - cz0 + 0.004), 'iron_band')
  for z in (cz0 + 0.05, cz1 - 0.07): box(P, (0, cy, z), (2 * cw2 + 0.008, 2 * cd2 + 0.008, 0.035), 'iron_band')
  for sx in (-1, 1): torus(P, (sx * (cw2 + 0.006), cy, (cz0 + cz1) / 2 + 0.02), (1, 0, 0), 0.06, 0.011, 10, 5, 'iron_band', arc=math.pi)
  for sx in (-0.42, 0.42): box(P, (sx, cy + cd2 + 0.006, cz1 - 0.035), (0.05, 0.012, 0.07), 'iron_band')
  box(P, (0, cy - cd2 - 0.16, R + 0.25), (2 * cw2 - 0.06, 0.26, 0.025), 'wood_paint', Matrix.Rotation(0.30, 3, 'X'))
  for x in (-0.40, 0.40): box(P, (x, cy - cd2 - 0.13, R + 0.17), (0.03, 0.03, 0.17), 'iron_band')
  # pintle hook: plate on the rear bar, stem, open hook (the gun's lunette drops over it), latch
  hy, hzh = L['hitch']
  box(P, (0, 0.55 + 0.045, R + 0.10), (0.16, 0.012, 0.12), 'iron_band')
  beam(P, (0, 0.55 + 0.05, hzh), (0, hy - 0.05, hzh), 0.06, 0.05, 'iron_band')
  torus(P, (0, hy, hzh + 0.02), (1, 0, 0), 0.055, 0.02, 14, 8, 'steel_bare', arc=math.radians(250), start=math.radians(150))
  box(P, (0, hy - 0.035, hzh + 0.085), (0.03, 0.05, 0.02), 'iron_band', Matrix.Rotation(0.5, 3, 'X'))
  body = finish(P, root, mudfn=lambda c: max(smooth01(0.50, 0.04, c.z), smooth01(cz0 + 0.16, cz0 - 0.01, c.z) * 0.62 * (1.0 if abs(c.y - cy) < cd2 + 0.02 and abs(c.x) < cw2 + 0.02 else 0.0)))   # height-driven + splash on the chest bottom
  # lid: own node, hinged on the chest's front top edge: planked top with an overhanging lip, two leather straps,
  # strap hinges at the front, grab irons for the men riding on it
  Q = Part('lid'); lt = ch['lid_t']; d = 2 * cd2 + 0.03
  box(Q, (0, d / 2 - 0.015, lt / 2), (2 * cw2 + 0.03, d, lt), 'chest_wood')
  box(Q, (0, d / 2 - 0.015, -0.011), (2 * cw2 + 0.026, d - 0.004, 0.022), 'chest_wood')
  for sx in (-0.30, 0.30):
    box(Q, (sx, d / 2 - 0.015, lt + 0.003), (0.05, d + 0.012, 0.006), 'leather_strap')
    box(Q, (sx, d - 0.012, -0.03), (0.05, 0.006, 0.05), 'leather_strap')
  for sx in (-0.42, 0.0, 0.42): box(Q, (sx, 0.10, lt + 0.0025), (0.045, 0.20, 0.005), 'iron_band')
  for sx in (-1, 1):
    pts = [(sx * (cw2 - 0.04), 0.14, lt), (sx * (cw2 - 0.04), 0.14, lt + 0.10), (sx * (cw2 - 0.04), d - 0.14, lt + 0.10), (sx * (cw2 - 0.04), d - 0.14, lt)]
    for a, b in zip(pts, pts[1:]): tube(Q, a, b, 0.011, 0.011, 6, 'iron_band')
  for sx in (-0.4, 0.4): tube(Q, (sx, -0.012, -0.004), (sx + 0.12, -0.012, -0.004), 0.012, 0.012, 8, 'iron_band')
  lid = finish(Q, root, (0, cy - cd2 - 0.015, cz1 + 0.023))
  wl = wheel('L_wheel_left', root, TX, 1); wr = wheel('L_wheel_right', root, -TX, -1)
  hitch = empty('hitch', root, (0, hy, hzh), yaw=0.0, size=0.1)
  return root, body, lid, (wl, wr), hitch

# ------------------------------------------------------------------ materials (procedural, baked into one atlas)
UVK = [1.0]   # UV units per metre after packing (set by uv_all)

def nodes_for(mat, kind):
  mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
  def n(t, **kw):
    x = N.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x
  def math_(op, a, b=None, c=None):
    x = n('ShaderNodeMath', operation=op)
    for i, v in enumerate((a, b, c)):
      if v is None: continue
      if isinstance(v, (int, float)): x.inputs[i].default_value = v
      else: Lk.new(v, x.inputs[i])
    return x.outputs[0]
  def mix(fac, a, b):
    x = n('ShaderNodeMix', data_type='RGBA'); x.clamp_factor = True
    for sock, v in ((x.inputs[0], fac), (x.inputs[6], a), (x.inputs[7], b)):
      if isinstance(v, (int, float)): sock.default_value = v
      elif isinstance(v, tuple): sock.default_value = v + (1,) if len(v) == 3 else v
      else: Lk.new(v, sock)
    return x.outputs[2]
  def mixf(fac, a, b):
    x = n('ShaderNodeMix', data_type='FLOAT'); x.clamp_factor = True
    for sock, v in ((x.inputs[0], fac), (x.inputs[2], a), (x.inputs[3], b)):
      if isinstance(v, (int, float)): sock.default_value = v
      else: Lk.new(v, sock)
    return x.outputs[0]
  def ramp(v, a, b):
    x = n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); Lk.new(v, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = b; return x.outputs[0]
  geo = n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
  def noise(scale, detail=6.0, rough=0.6, w=0.0, vec=None):
    x = n('ShaderNodeTexNoise', noise_dimensions='4D'); Lk.new(vec or pos, x.inputs['Vector']); x.inputs['Scale'].default_value = scale
    x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['W'].default_value = w; return x.outputs['Fac']
  def attr(name):
    return n('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name=name).outputs['Fac']
  bev = n('ShaderNodeBevel', samples=8); bev.inputs['Radius'].default_value = 0.010
  dp = n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); Lk.new(bev.outputs[0], dp.inputs[0]); Lk.new(geo.outputs['Normal'], dp.inputs[1])
  edge = ramp(math_('SUBTRACT', 1.0, dp.outputs['Value']), 0.06, 0.16)   # true corners only: facet lines of tubes/rings stay paint
  ao = n('ShaderNodeAmbientOcclusion', samples=16); ao.inputs['Distance'].default_value = 0.14
  sep = n('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], sep.inputs[0]); up = math_('MAXIMUM', sep.outputs[2], 0.0)
  sxyz = n('ShaderNodeSeparateXYZ'); Lk.new(pos, sxyz.inputs[0])
  # grain space: UV back to metres, stretched along U (every part's U runs along its length / round its ring)
  gca = n('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='gc'); gcv = gca.outputs['Vector']
  grain = noise(1.0, 8, 0.7, 0.3, gcv)
  n1 = noise(3.0, 3, 0.45); n2 = noise(30.0, 8, 0.65, 1.7); n3 = noise(9.0, 6, 0.6, 3.1); n4 = noise(60.0, 4, 0.5, 7.7)
  mud = ramp(math_('ADD', math_('ADD', attr('mud'), math_('MULTIPLY', math_('SUBTRACT', 1.0, ao.outputs['AO']), 0.30)), math_('MULTIPLY', math_('SUBTRACT', n1, 0.5), 0.35)), 0.50, 0.62)   # gathers low + in cavities; n1 only wavers the line
  mudc = mix(ramp(n2, 0.35, 0.65), (0.030, 0.026, 0.022), (0.050, 0.045, 0.038))   # dark wet clay: the game's warm sun lifted round 3's lighter mud to tan
  grime = mixf(ao.outputs['AO'], 0.56, 1.0)
  # rivets (attributes riv/pu/pv): riv 1 = shield rows + columns in plate coordinates, riv 2 = a centre-line row
  def dist_row(along, across, at, sp):
    fr = math_('SUBTRACT', math_('FRACT', math_('DIVIDE', along, sp)), 0.5); dx = math_('MULTIPLY', fr, sp); dy = math_('SUBTRACT', across, at)
    return math_('SQRT', math_('ADD', math_('MULTIPLY', dx, dx), math_('MULTIPLY', dy, dy)))
  rivh = None
  if kind in ('paint_olive', 'iron_band'):
    pu, pv, rv = attr('pu'), attr('pv'), attr('riv'); z0, z1 = SH['z']; s0, s1 = SH['slot_z']; hw, sw = SH['half_w'], SH['slot_half_w']
    rows = [0.025, z1 - z0 - 0.035, s0 - z0 - 0.025, s1 - z0 + 0.025, 0.22, s1 + 0.10 - z0]
    cols = [hw - 0.025, -(hw - 0.025), sw + 0.025, -(sw + 0.025)]
    d = None
    for r_ in rows:
      x = dist_row(pu, pv, r_, 0.075); d = x if d is None else math_('MINIMUM', d, x)
    for c_ in cols: d = math_('MINIMUM', d, dist_row(pv, pu, c_, 0.075))
    m1 = math_('COMPARE', rv, 1.0, 0.25); m2 = math_('COMPARE', rv, 2.0, 0.25)
    rivh = math_('MAXIMUM', math_('MULTIPLY', ramp(d, 0.010, 0.003), m1), math_('MULTIPLY', ramp(dist_row(pu, pv, 0.0, 0.09), 0.009, 0.003), m2))
  P = {
    # field blue-grey (lighter than olive: separates from brown and green fields at 50 m), matte, worn edges lighter
    'paint_olive':  dict(c=(0.060, 0.068, 0.073), edge=(0.15, 0.155, 0.155), sub=(0.105, 0.100, 0.095), subm=0.0, r=0.90, chip=0.58, fade=(0.070, 0.078, 0.082)),
    'paint_barrel': dict(c=(0.056, 0.063, 0.068), edge=(0.12, 0.125, 0.128), sub=(0.10, 0.10, 0.102), subm=0.0, r=0.90, chip=0.60, fade=(0.060, 0.068, 0.072)),   # = shield paint: metal 0, same roughness (round 4: metal 0.15-0.25 caught the sky)
    'wood_paint':   dict(c=(0.058, 0.066, 0.070), edge=(0.085, 0.066, 0.046), sub=(0.075, 0.052, 0.032), subm=0.0, r=0.92, chip=0.60, fade=(0.064, 0.072, 0.076)),
    'chest_wood':   dict(c=(0.058, 0.066, 0.070), edge=(0.085, 0.066, 0.046), sub=(0.075, 0.052, 0.032), subm=0.0, r=0.92, chip=0.60, fade=(0.064, 0.072, 0.076)),
    # dark iron, rough, no metallic sheen (round 2's metal 0.35 chips read brown-gold in warm light)
    'iron_tyre':    dict(c=(0.018, 0.018, 0.019), edge=(0.090, 0.088, 0.086), sub=(0.060, 0.058, 0.056), subm=0.55, r=0.55, chip=0.50, fade=(0.020, 0.020, 0.021), metal=0.45),
    'iron_dark':    dict(c=(0.026, 0.027, 0.028), edge=(0.034, 0.035, 0.036), sub=(0.034, 0.035, 0.036), subm=0.0, r=0.60, chip=2.0, fade=(0.030, 0.031, 0.032)),
    'steel_bare':   dict(c=(0.085, 0.085, 0.088), edge=(0.20, 0.20, 0.205), sub=(0.17, 0.17, 0.175), subm=1.0, r=0.58, chip=0.50, fade=(0.10, 0.10, 0.10), metal=0.9),
    'bore':         dict(c=(0.022, 0.021, 0.020), edge=(0.03, 0.03, 0.03), sub=(0.03, 0.03, 0.03), subm=0.0, r=0.8, chip=2.0, fade=(0.022, 0.021, 0.02)),
    'iron_band':    dict(c=(0.036, 0.039, 0.040), edge=(0.12, 0.12, 0.12), sub=(0.10, 0.098, 0.095), subm=0.25, r=0.84, chip=0.60, fade=(0.048, 0.050, 0.050)),
    'leather_strap': dict(c=(0.045, 0.028, 0.017), edge=(0.07, 0.05, 0.035), sub=(0.05, 0.03, 0.018), subm=0.0, r=0.62, chip=2.0, fade=(0.055, 0.036, 0.022)),
  }[kind]
  base = mix(math_('MULTIPLY', up, 0.4), P['c'], P['fade'])
  base = mix(math_('MULTIPLY', math_('SUBTRACT', n1, 0.5), 0.5), base, mix(0.5, base, (0.0, 0.0, 0.0)))     # subtle mottle
  if kind in ('wood_paint', 'chest_wood'):   # paint follows the grain: streaky, and grain shows through the wear
    base = mix(math_('MULTIPLY', ramp(grain, 0.30, 0.70), 0.36), base, mix(0.55, base, (0.0, 0.0, 0.0)))   # paint streaked along the grain
    wv = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); Lk.new(gcv, wv.inputs['Vector']); wv.inputs['Scale'].default_value = 0.8
    wv.inputs['Distortion'].default_value = 8; sub = mix(wv.outputs['Fac'], P['sub'], (0.07, 0.046, 0.028))
  else: sub = P['sub']
  chip = math_('MULTIPLY', edge, ramp(n2, P['chip'] - 0.08, P['chip'] - 0.03))   # wear = thin edge chips only, never flat-face blotches
  edgehi = math_('MULTIPLY', edge, ramp(n4, 0.3, 0.6))
  if kind == 'iron_tyre':
    sx = n('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], sx.inputs[0]); runf = ramp(math_('SUBTRACT', 1.0, math_('ABSOLUTE', sx.outputs[0])), 0.7, 0.95)
    chip = math_('MAXIMUM', chip, math_('MULTIPLY', runf, 0.35))
  col = mix(edgehi, base, P['edge'])
  col = mix(chip, col, sub)
  plank = None
  if kind == 'chest_wood':   # plank joints: 0.108 m boards up the chest sides, 0.11 m boards across the lid top
    vz = ramp(math_('ABSOLUTE', sep.outputs[2]), 0.6, 0.4)
    gz = math_('FRACT', math_('DIVIDE', sxyz.outputs[2], 0.108)); gx = math_('FRACT', math_('DIVIDE', sxyz.outputs[0], 0.11))
    lz = ramp(math_('ABSOLUTE', math_('SUBTRACT', gz, 0.5)), 0.465, 0.495); lx = ramp(math_('ABSOLUTE', math_('SUBTRACT', gx, 0.5)), 0.465, 0.495)
    plank = mixf(vz, lx, lz)
    col = mix(math_('MULTIPLY', plank, 0.75), col, (0.02, 0.018, 0.016))
  if rivh is not None:
    col = mix(math_('MULTIPLY', rivh, 0.35), col, P['edge'])
  cg = n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); cg.inputs[0].default_value = 1.0
  Lk.new(col, cg.inputs[6]); g = n('ShaderNodeCombineColor'); [Lk.new(grime, g.inputs[i]) for i in range(3)]; Lk.new(g.outputs[0], cg.inputs[7])
  dust = math_('MULTIPLY', math_('MULTIPLY', up, up), mixf(n1, 0.35, 0.6))   # faint film, broad (n1 ~30 cm), no spots
  col = mix(math_('MULTIPLY', dust, 0.42), cg.outputs[2], (0.100, 0.094, 0.082))          # road dust settles on the tops
  soot = math_('MULTIPLY', attr('soot'), mixf(n1, 0.75, 1.0))
  col = mix(soot, col, (0.016, 0.015, 0.014))                                           # powder soot at the muzzle
  col = mix(mud, col, mudc)
  metal0 = P.get('metal', 0.0)
  metal = mixf(math_('MAXIMUM', mud, soot), mixf(chip, mixf(math_('MULTIPLY', edgehi, 0.6), metal0, P['subm']), P['subm']), 0.0)
  rough = mixf(mud, mixf(soot, mixf(math_('MULTIPLY', dust, 0.55), mixf(chip, math_('ADD', P['r'] - 0.04, math_('MULTIPLY', n1, 0.08)), 0.48 if P['subm'] > 0.5 else 0.82), 0.92), 0.9), 0.9)
  mr = n('ShaderNodeCombineColor'); mr.inputs[0].default_value = 0.0; Lk.new(rough, mr.inputs[1]); Lk.new(metal, mr.inputs[2])
  # height for the normal bake (metres): rivet domes, wood grain, plank joints, mud clods, paint orange peel
  h = math_('MULTIPLY', n4, 0.00025)
  if kind in ('wood_paint', 'chest_wood'): h = math_('ADD', h, math_('MULTIPLY', grain, 0.0022))
  if plank is not None: h = math_('SUBTRACT', h, math_('MULTIPLY', plank, 0.003))
  if rivh is not None: h = math_('ADD', h, math_('MULTIPLY', rivh, 0.006))
  h = math_('ADD', h, math_('MULTIPLY', math_('MULTIPLY', mud, n2), 0.006))
  bump = n('ShaderNodeBump'); bump.inputs['Distance'].default_value = 1.0; bump.inputs['Strength'].default_value = 1.0
  Lk.new(h, bump.inputs['Height'])
  dif = n('ShaderNodeBsdfDiffuse'); Lk.new(bump.outputs[0], dif.inputs['Normal'])
  em = n('ShaderNodeEmission'); out = n('ShaderNodeOutputMaterial')
  tex = n('ShaderNodeTexImage'); N.active = tex
  return nt, em, dif, out, col, mr.outputs[0], tex

def bake_atlas(objs):
  px = S['atlas_px']
  imgC = bpy.data.images.new('fieldgun_col', px, px, alpha=False); imgM = bpy.data.images.new('fieldgun_mr', px, px, alpha=False)
  imgN = bpy.data.images.new('fieldgun_nrm', px, px, alpha=False)
  for im in (imgM, imgN): im.colorspace_settings.name = 'Non-Color'
  rec = {m: nodes_for(bpy.data.materials[m], m) for m in MATS}
  scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = S['bake_samples']; scn.render.bake.margin = 6
  scn.view_settings.view_transform = 'Standard'
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = objs[0]
  for img, which in ((imgC, 'col'), (imgM, 'mr'), (imgN, 'nrm')):
    for m, (nt, em, dif, out, col, mr, tex) in rec.items():
      tex.image = img; nt.nodes.active = tex
      for l in list(em.inputs[0].links) + list(out.inputs['Surface'].links): nt.links.remove(l)
      if which == 'nrm': nt.links.new(dif.outputs[0], out.inputs['Surface'])
      else: nt.links.new(col if which == 'col' else mr, em.inputs[0]); nt.links.new(em.outputs[0], out.inputs['Surface'])
    if which == 'nrm': bpy.ops.object.bake(type='NORMAL', normal_space='TANGENT', margin=6, use_clear=True)
    else: bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)
    img.filepath_raw = os.path.join(OUT, img.name + '.png'); img.file_format = 'PNG'; img.save()
  return imgC, imgM, imgN

def blotch_gate(imgC, objs, limit_cv=0.30, limit_bright=0.04, imgM=None):
  """GUN_BLOTCH (round 3 review: felloes/pole read as camouflage / birch bark): sample the baked colour atlas over the
  painted parts ABOVE the mud line (world z > 0.55 m at bake time) and require an even paint: luminance coefficient of
  variation under limit_cv and under limit_bright of samples brighter than 1.5x the part's median (cream blotches)."""
  import numpy as np
  px = S['atlas_px']; A = np.asarray(imgC.pixels[:], dtype=np.float32).reshape(px, px, 4); MRA = np.asarray(imgM.pixels[:], dtype=np.float32).reshape(px, px, 4) if imgM else None; mr = {}
  lum = 0.2126 * A[..., 0] + 0.7152 * A[..., 1] + 0.0722 * A[..., 2]; rep = {}
  for o in objs:
    if '_LOD' in o.name: continue
    me = o.data; uvl = me.uv_layers.active.data; M = o.matrix_world; groups = {}
    for p in me.polygons:
      mat = MATS[p.material_index] if p.material_index < len(MATS) else None
      if mat not in ('wood_paint', 'chest_wood', 'paint_olive', 'paint_barrel'): continue
      if (M @ p.center).z < 0.55: continue
      uvs = [uvl[i].uv for i in p.loop_indices]; c = sum((Vector((u.x, u.y)) for u in uvs), Vector((0, 0))) / len(uvs)
      for q in [c] + [c.lerp(Vector((u.x, u.y)), 0.6) for u in uvs]:
        x, y = min(px - 1, int(q.x * px)), min(px - 1, int(q.y * px)); groups.setdefault(mat, []).append(lum[y, x])
        if MRA is not None: mr.setdefault(mat, []).append(MRA[y, x, 1:3])
    for mat, v in groups.items():
      v = np.array(v)
      if len(v) < 40: continue
      med = float(np.median(v)); cv = float(v.std() / max(1e-6, v.mean())); br = float((v > 1.5 * med).mean())
      rep['%s/%s' % (o.name, mat)] = {'n': len(v), 'cv': round(cv, 3), 'bright': round(br, 3), 'median': round(med, 4)}
  print('BLOTCH', json.dumps(rep))
  bad = {k: r for k, r in rep.items() if r['cv'] > limit_cv or r['bright'] > limit_bright}
  assert not bad, ('GUN_BLOTCH paint above the mud line is blotchy', bad)
  if mr:   # GUN_MAT_MATCH (round 4: barrel/felloes/flanges caught sky sheen the shield did not): every painted part metal ~0, roughness >= 0.85
    st = {k: (float(np.median(np.array(v)[:, 0])), float(np.median(np.array(v)[:, 1]))) for k, v in mr.items()}; print('MATMATCH', json.dumps(st))
    badm = {k: v for k, v in st.items() if v[1] > 0.04 or v[0] < 0.85}
    assert not badm, ('GUN_MAT_MATCH painted parts not matte/non-metal like the shield', badm)
  ref = rep.get('carriage_geo/paint_olive', {}).get('median')   # the shield + cheeks: every painted part must look like the same paint
  off = {k: r['median'] for k, r in rep.items() if ref and abs(r['median'] / ref - 1) > 0.25}
  assert not off, ('GUN_PAINT_MATCH painted parts off the shield paint value', ref, off)
  return rep

def atlas_material(imgC, imgM, imgN):
  m = bpy.data.materials.new('fieldgun_atlas'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
  bsdf = N['Principled BSDF']; tc = N.new('ShaderNodeTexImage'); tc.image = imgC; tm = N.new('ShaderNodeTexImage'); tm.image = imgM
  tn = N.new('ShaderNodeTexImage'); tn.image = imgN; nm = N.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
  sp = N.new('ShaderNodeSeparateColor'); nt.links.new(tc.outputs[0], bsdf.inputs['Base Color']); nt.links.new(tm.outputs[0], sp.inputs[0])
  nt.links.new(sp.outputs[1], bsdf.inputs['Roughness']); nt.links.new(sp.outputs[2], bsdf.inputs['Metallic'])
  bsdf.inputs['Specular IOR Level'].default_value = 0.05   # low specular: grazing sky sheen washed painted parts to sage (round 4)
  m.use_backface_culling = True   # closed solids: single-sided (LESSONS: double-sided undersides z-fight at range)
  return m

def drop_hidden(objs, reach=0.22):
  """delete faces no camera can see: every ray from the face (normal + 8 tilted directions, from its centre and two
  inner points) hits another surface within reach (faces inside other solids, faces lying against faces). They took
  ~40% of the atlas (box bottoms on battens, band boxes inside the chest, the lid's lip). Closed-ness of a part does
  not matter to the gates (penetrate's parity test works on open shells, grounded uses pieces)."""
  from mathutils.bvhtree import BVHTree
  dg = bpy.context.evaluated_depsgraph_get(); bm_all = bmesh.new()
  for o in [o for o in scn.objects if o.type == 'MESH']:
    t = bmesh.new(); t.from_mesh(o.data); t.transform(o.matrix_world); me_ = bpy.data.meshes.new('tmp'); t.to_mesh(me_); t.free(); bm_all.from_mesh(me_); bpy.data.meshes.remove(me_)
  tree = BVHTree.FromBMesh(bm_all); bm_all.free(); gone = 0; area = 0.0
  for o in objs:
    bm = bmesh.new(); bm.from_mesh(o.data); M = o.matrix_world; R3 = M.to_3x3(); dead = []
    for fc in bm.faces:
      n = (R3 @ fc.normal).normalized(); a, b, _ = frame(n); c = M @ fc.calc_center_median()
      pts = [c] + [M @ (fc.calc_center_median().lerp(v.co, 0.6)) for v in list(fc.verts)[:2]]
      dirs = [n] + [(n + (a * math.cos(k * math.pi / 4) + b * math.sin(k * math.pi / 4)) * 1.2).normalized() for k in range(8)]
      seen_ = False
      for p in pts:
        for dv in dirs:
          hit = tree.ray_cast(p + n * 0.0015, dv, reach)
          if hit[0] is None: seen_ = True; break
        if seen_: break
      if not seen_: dead.append(fc); area += fc.calc_area()
    gone += len(dead); bmesh.ops.delete(bm, geom=dead, context='FACES_ONLY'); bm.to_mesh(o.data); bm.free()
  print('hidden faces dropped: %d (%.2f m2)' % (gone, area))

def uv_all(objs):
  """UVs were built in metres per primitive; pack them (no rotation: U stays along each part = grain direction)."""
  meshes = []
  for o in objs:
    if o.data not in meshes: meshes.append(o.data)
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = objs[0]
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
  bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin_method='FRACTION', margin=0.004, shape_method='CONCAVE', scale=True)
  bpy.ops.object.mode_set(mode='OBJECT')
  lo, hi = [9, 9], [-9, -9]; a3 = a2 = 0.0
  for me in meshes:
    uvl = me.uv_layers.active.data
    for p in (me.polygons if '_LOD' not in me.name else []):
      a3 += p.area; Pp = [uvl[i].uv for i in p.loop_indices]
      a2 += abs(sum(Pp[i].x * Pp[(i + 1) % len(Pp)].y - Pp[(i + 1) % len(Pp)].x * Pp[i].y for i in range(len(Pp)))) / 2
    for d in uvl: lo = [min(lo[0], d.uv.x), min(lo[1], d.uv.y)]; hi = [max(hi[0], d.uv.x), max(hi[1], d.uv.y)]
  assert lo[0] >= -1e-3 and lo[1] >= -1e-3 and hi[0] <= 1.001 and hi[1] <= 1.001, ('GUN_UV out of 0-1', lo, hi)
  UVK[0] = math.sqrt(a2 / a3); print('UV density %.0f px/m, atlas use %.0f%%' % (UVK[0] * S['atlas_px'], 100 * a2))
  assert UVK[0] * S['atlas_px'] >= 90, ('GUN_TEXEL density too low', UVK[0] * S['atlas_px'])

# ------------------------------------------------------------------ recipe assertions
def world_bounds(ob):
  ob = GEO.get(ob.name, ob) if ob.type == 'EMPTY' else ob
  pts = [ob.matrix_world @ v.co for v in ob.data.vertices]; return min(p.z for p in pts), pts

def asserts(gun, limber):
  root, car, wheels, bar, muz, te, crew, cra = gun
  bpy.context.view_layer.update()
  for w in wheels:
    zmin, _ = world_bounds(w); assert abs(zmin) < 0.002, ('GUN_WHEEL not on the ground', w.name, zmin)
  zmin, pts = world_bounds(car); assert abs(zmin) < 0.002, ('GUN_SPADE not on the ground', zmin)
  spade = [p for p in pts if p.z < 0.01]; assert spade and min(p.y for p in spade) > 2.3, 'GUN_SPADE: the trail spade must be the carriage\'s ground point'
  assert abs((wheels[0].matrix_world.translation - wheels[1].matrix_world.translation).normalized().x) > 0.9999, 'GUN_AXLE wheels off one axle line'
  zb, bp = world_bounds(bar); assert zb > 0.85, ('GUN_BARREL low', zb)
  zc, cp = world_bounds(cra); assert zc > 0.62, ('GUN_CRADLE low (transom)', zc)
  assert (bar.matrix_world.to_3x3().inverted() @ (muz.matrix_world.translation - bar.matrix_world.translation)).normalized().y < -0.999, 'GUN_BORE: muzzle must lie on the barrel -Y (glTF +Z) axis'
  assert (bar.matrix_world.translation - cra.matrix_world.translation).length < 1e-6, 'GUN_PIVOT: barrel origin must be the cradle (trunnion) origin'
  sfoot = shp(0, SH['slot_z'][0]); near = [p for p in cp if abs(p.y - sfoot.y) < 0.05 and abs(p.x) < SH['slot_half_w']]
  assert not near or min(p.z for p in near) > SH['slot_z'][0] + 0.02, ('GUN_SLOT: recoil buffer meets the shield foot', min(p.z for p in near))
  solids = [p for o in (car,) + tuple(wheels) for p in world_bounds(o)[1]]
  for e, c, f in crew:
    q = e.matrix_world.translation; dmin = min(math.hypot(p.x - q.x, p.y - q.y) for p in solids if p.z < 1.7)
    assert dmin > 0.22, ('GUN_CREW inside the gun', c['name'], dmin)
  lroot, body, lid, lw, hitch = limber
  for w in lw:
    zmin, _ = world_bounds(w); assert abs(zmin) < 0.002, ('LIMBER_WHEEL not on the ground', w.name, zmin)
  zmin, lp = world_bounds(body); assert abs(zmin) < 0.002, ('LIMBER_PROP not on the ground', zmin)
  zl, lpts = world_bounds(lid); ch = L['chest']
  assert min(p.z for p in lpts) < ch['z'][1] + 0.005 and max(p.z for p in lpts) > ch['z'][1] + 0.04, 'LIMBER_LID: the chest must be closed by the lid'

def tow_pitch():
  ey, ez = G['trail_eye']; hz = L['hitch'][1]
  a0 = math.atan2(ez - R, ey); a1 = math.asin(max(-1, min(1, (hz - R) / math.hypot(ey, ez - R)))); return math.degrees(a1 - a0)

def g3(v): return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]   # Blender -> glTF frame

def tw_extras(gun, limber):
  root, car, wheels, bar, muz, te, crew, cra = gun; lroot, body, lid, lw, hitch = limber
  mv = lambda w: {'name': w.name.replace('L_', ''), 'kind': 'wheel', 'pivot_m': g3(w.location), 'axis': [1, 0, 0], 'radius_m': R}
  gtw = {'kind': 'vehicle', 'type': 'field_gun', 'frame': 'glTF node-local: Y up, metres, origin on the ground under the axle centre, muzzle toward +Z',
         'forward': [0, 0, 1], 'mass_kg': 1020,
         'cradle': {'node': 'cradle', 'pivot': 'node origin = trunnion axis', 'pivot_m': g3(cra.location), 'elevate_axis_local': [-1, 0, 0], 'elev_deg': G['elev_deg'], 'rest_elev_deg': G.get('rest_elev_deg', 0.0),
                    'note': 'shipped at rest_elev_deg; elevate the cradle; the barrel (its child at the same origin) follows'},
         'barrel': {'node': 'barrel', 'parent': 'cradle', 'pivot': 'node origin = trunnion axis (same as cradle)', 'pivot_m': g3(cra.location), 'bore_axis_local': [0, 0, 1],
                    'recoil_m': G['recoil_m'], 'axis': [0, 0, -1], 'recoil_axis_local': [0, 0, -1], 'return_s': 0.9,
                    'elevate_node': 'cradle', 'elevate_axis_local': [-1, 0, 0], 'elev_deg': G['elev_deg'], 'calibre_m': 2 * G['bore_r']},
         'muzzle': {'node': 'muzzle', 'parent': 'barrel', 'local_m': g3(muz.location), 'dir_local': [0, 0, 1], 'note': 'spawn flash + smoke here; +Z out of the bore'},
         'crew': [{'node': e.name, 'role': c['role'], 'pos_m': g3(e.location), 'facing': [round(f[0], 3), 0, round(-f[1], 3)],
                   'yaw_deg': round(math.degrees(math.atan2(f[0], -f[1])), 1), 'note': c['note']} for e, c, f in crew],
         'tow': {'trail_eye': 'trail_eye', 'trail_eye_m': g3(te.location), 'eye_inner_d_m': 0.064, 'limber': S['limber_id'], 'hitch_node': 'hitch',
                 'hitch_height_m': L['hitch'][1], 'tow_pitch_deg': round(tow_pitch(), 2),
                 'note': 'limbered: put trail_eye on the limber hitch; the gun pitches about its axle by tow_pitch_deg (trail up), wheels roll'},
         'movers': [mv(w) for w in wheels] + [{'name': 'cradle', 'kind': 'hinge', 'pivot_m': g3(cra.location), 'axis': [-1, 0, 0], 'range_deg': G['elev_deg']},
                                              {'name': 'barrel', 'kind': 'slide', 'pivot_m': g3(cra.location), 'axis': [0, 0, -1], 'slide_m': G['recoil_m']}],
         'uses': [{'use': 'serve', 'from': e.name, 'pos_m': g3(e.location)} for e, c, f in crew], 'stands_on': ['wheel_left', 'wheel_right', 'spade'], 'size_ref': S.get('size_ref')}
  ltw = {'kind': 'vehicle', 'type': 'gun_limber', 'frame': gtw['frame'].replace('muzzle', 'pole'), 'forward': [0, 0, 1], 'mass_kg': 720,
         'hitch': {'node': 'hitch', 'pos_m': g3(hitch.location), 'pintle_d_m': 0.04, 'gun': S['gun_id'], 'note': 'the gun trail_eye drops over this pintle hook'},
         'lid': {'node': 'lid', 'hinge_m': g3(lid.location), 'axis': [1, 0, 0], 'open_deg': 105, 'note': 'hinge on the chest front top edge; positive about +X lifts the rear edge'},
         'movers': [mv(w) for w in lw] + [{'name': 'lid', 'kind': 'hinge', 'pivot_m': g3(lid.location), 'axis': [1, 0, 0], 'open_deg': 105}],
         'uses': [{'use': 'open', 'from': 'lid'}, {'use': 'take', 'from': 'lid', 'what': 'round'}, {'use': 'couple', 'from': 'hitch'}, {'use': 'sit', 'from': 'lid'}],
         'stands_on': ['wheel_left', 'wheel_right', 'pole_prop'], 'rounds': 36}
  return gtw, ltw

def export(root, path, extra=()):
  if root.name == S['limber_id']:
    for o in list(root.children_recursive):
      if o.name.startswith('L_'):
        if o.name[2:] in bpy.data.objects: bpy.data.objects[o.name[2:]].name = 'G_' + o.name[2:]
        o.name = o.name[2:]
  bpy.ops.object.select_all(action='DESELECT')
  root.select_set(True)
  for o in root.children_recursive: o.select_set(True)
  for e in extra:
    e.select_set(True)
    for o in e.children_recursive: o.select_set(True)
  bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                            export_apply=False, export_attributes=False, export_image_format='AUTO')

if __name__ == '__main__':
  gun = build_gun(); lim = build_limber(); lod = build_gun_lod()
  asserts(gun, lim)
  # both are built at the origin: park the limber 8 m aside while hidden faces are found and AO is baked, or each
  # shades / hides the other (round 1's black shield blotches were the limber's chest baked into the gun's AO)
  lim[0].location.x = 8.0; lod.location.x = -8.0; bpy.context.view_layer.update()
  meshes = [o for o in scn.objects if o.type == 'MESH']
  bake_set = []; seen = set()
  for o in meshes:   # one object per mesh: the shared wheel mesh is baked once
    if o.data.name not in seen: seen.add(o.data.name); bake_set.append(o)
  if not os.environ.get("FG_KEEP_HIDDEN"): drop_hidden(bake_set)
  uv_all(bake_set)
  imgC, imgM, imgN = bake_atlas(bake_set)
  BLOTCH = blotch_gate(imgC, bake_set, imgM=imgM)
  am = atlas_material(imgC, imgM, imgN)
  for me in {o.data for o in meshes}:
    for k in LAYERS + ('gc',):
      if k in me.attributes: me.attributes.remove(me.attributes[k])
    me.materials.clear(); me.materials.append(am)
    for p in me.polygons: p.material_index = 0
  lim[0].location.x = 0.0; lod.location.x = 0.0; bpy.context.view_layer.update()
  gtw, ltw = tw_extras(gun, lim)
  tris = {}
  for root, tw in ((gun[0], gtw), (lim[0], ltw)):
    n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in root.children_recursive if o.type == 'MESH'); tris[root.name] = n
    tw['tris'] = n
    if root is gun[0]:
      nl = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in lod.children_recursive if o.type == 'MESH'); tris[LOD_ID] = nl
      tw['lod'] = {'near': {'node': root.name, 'tris': n, 'use_m': [0, 15]}, 'far': {'node': LOD_ID, 'mesh': S['gun_id'] + '_LOD1', 'tris': nl, 'use_m': [15, None]},
                   'note': 'two root nodes in one glb, same frame and atlas: show one. The far mesh is named *_LOD1 so the factory gates skip it'}
      assert G.get('near_tris_min', 2600) <= n <= S.get('near_tris_max', 3300), ('GUN_BUDGET near', n)
      assert S['lod_tris'][0] <= nl <= S['lod_tris'][1], ('GUN_BUDGET far LOD', nl)
    else: assert 2500 <= n <= 5200, ('GUN_BUDGET', root.name, n)
    root['tw'] = json.dumps(tw)
    export(root, os.path.join(OUT, root.name + '_raw.glb'), [lod] if root is gun[0] else [])
  json.dump({'blotch': BLOTCH, 'tris': tris, 'texel_px_per_m': UVK[0] * S['atlas_px'], 'gun_tw': gtw, 'limber_tw': ltw}, open(os.path.join(OUT, 'build.json'), 'w'), indent=1)
  print('BUILD OK', tris)

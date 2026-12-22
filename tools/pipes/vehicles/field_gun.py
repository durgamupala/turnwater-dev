#!/usr/bin/env python3
"""Field gun + ammunition limber recipe (town round, 22 Dec; Deadstill battle in the fields).

  python3 vehicles/field_gun.py specs/town_field_gun.json OUTDIR      (pip bpy 4.x/5.x, CPU Cycles bake)

Builds two glbs that share ONE baked atlas (512 px colour + metal/rough): <gun_id>.glb and <limber_id>.glb, plus raw
(unpacked) copies for the Blender gates. Original late-19th-century design: steel breech-loader on a two-wheeled
wooden-spoked carriage (iron tyres, hubs, axle tree, box trail converging to a spade and a lunette), shield with a
barrel slot, screw elevating gear with a hand wheel, tangent sight + foresight, axle-tree seats; limber with chest
(lid its own node), frame, splinter bar + swingletrees, pole with neck yoke on a pole prop, pintle hook.

Node layout (glTF, Y up, metres, origin on the ground under the axle centre, muzzle / pole toward +Z):
  gun   : <gun_id> (root, extras tw) > carriage, wheel_left, wheel_right, barrel > muzzle, crew_1..crew_4, trail_eye
  limber: <limber_id> (root, extras tw) > limber_body, wheel_left, wheel_right, lid, hitch
  barrel: origin on the trunnion axis; bore = local +Z; recoil slides along local -Z (tw.barrel.recoil_m);
          elevation = rotation about local -X (positive raises the muzzle).
  crew_N: on the ground at a serving position, local +Z = the way the man faces (tw.crew[].facing / yaw_deg).
Recipe assertions (GUN_*) raise before export; qa/gun_gate.py re-checks the shipped glbs.
Mud, chips and grime are procedural shader masks baked into the atlas (mud = a per-vertex 'mud' weight: wheel rim
by radius, trail end + spade by height), no scans needed at 512 px.
"""
import sys, os, json, math, subprocess
import bpy, bmesh
from mathutils import Vector, Matrix

SPEC, OUT = sys.argv[-2], sys.argv[-1]
S = json.load(open(SPEC)); os.makedirs(OUT, exist_ok=True)
W = S['wheel']; G = S['gun']; L = S['limber']; R = W['radius']; TX = S['track'] / 2

MATS = ['paint_olive', 'paint_barrel', 'wood_paint', 'iron_tyre', 'steel_bare', 'bore', 'iron_band', 'leather_seat']
MI = {m: i for i, m in enumerate(MATS)}
GEO = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene

# ------------------------------------------------------------------ geometry kit (bmesh, Blender frame Z up)
class Part:
  def __init__(self, name):
    self.name = name; self.bm = bmesh.new(); self.mud = {}
  def v(self, p): return self.bm.verts.new(p)
  def f(self, vs, mat):
    try: fc = self.bm.faces.new(vs)
    except ValueError: return None
    fc.material_index = MI[mat]; return fc

def frame(d):
  d = Vector(d).normalized(); up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
  a = d.cross(up).normalized(); b = a.cross(d).normalized(); return a, b, d

def box(P, c, size, mat, rot=None):
  c = Vector(c); hx, hy, hz = [s / 2 for s in size]; M = rot or Matrix.Identity(3)
  pts = [c + M @ Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
  vs = [P.v(p) for p in pts]
  for q in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)): P.f([vs[i] for i in q], mat)
  return vs

def tube(P, p0, p1, r0, r1, segs, mat, caps=True, ell=1.0, phase=0.0, side=None):
  p0, p1 = Vector(p0), Vector(p1); a, b, d = frame(p1 - p0); rings = []
  if side is not None:
    a = Vector(side); a = (a - d * a.dot(d)).normalized(); b = d.cross(a).normalized()
  for p, r in ((p0, r0), (p1, r1)):
    rings.append([P.v(p + a * (r * math.cos(phase + 2 * math.pi * k / segs)) + b * (r * ell * math.sin(phase + 2 * math.pi * k / segs))) for k in range(segs)])
  for k in range(segs):
    k2 = (k + 1) % segs; P.f([rings[0][k], rings[0][k2], rings[1][k2], rings[1][k]], mat)
  if caps: P.f(rings[0][::-1], mat); P.f(rings[1], mat)
  return rings

def revolve(P, prof, segs, mats, axis='x', origin=(0, 0, 0), phase=-math.pi / 2, closed=False):
  """prof [(s, r)], s along the axis ('x' = +X, '-y' = -Y); mats per band. r == 0 makes a pole vertex."""
  o = Vector(origin); rings = []
  for s, r in prof:
    if r <= 1e-6:
      p = {'x': Vector((s, 0, 0)), '-y': Vector((0, -s, 0))}[axis]; rings.append([P.v(o + p)] * segs); continue
    ring = []
    for k in range(segs):
      t = phase + 2 * math.pi * k / segs
      p = Vector((s, r * math.cos(t), r * math.sin(t))) if axis == 'x' else Vector((r * math.cos(t), -s, r * math.sin(t)))
      ring.append(P.v(o + p))
    rings.append(ring)
  n = len(prof) if closed else len(prof) - 1
  for i in range(n):
    A, B = rings[i], rings[(i + 1) % len(prof)]; m = mats[i] if isinstance(mats, list) else mats
    for k in range(segs):
      k2 = (k + 1) % segs; q = [A[k], A[k2], B[k2], B[k]]; u = []
      for x in q:
        if x not in u: u.append(x)
      if len(u) >= 3: P.f(u, m)
  return rings

def torus(P, c, axis, Rr, r, su, sv, mat, arc=2 * math.pi):
  c = Vector(c); a, b, d = frame(axis); rings = []; full = arc >= 2 * math.pi - 1e-6; nu = su if full else su + 1
  for i in range(nu):
    t = arc * i / su; cen = c + (a * math.cos(t) + b * math.sin(t)) * Rr; out = (a * math.cos(t) + b * math.sin(t))
    rings.append([P.v(cen + out * (r * math.cos(2 * math.pi * j / sv)) + d * (r * math.sin(2 * math.pi * j / sv))) for j in range(sv)])
  for i in range(su if full else su):
    A, B = rings[i], rings[(i + 1) % nu]
    for j in range(sv): j2 = (j + 1) % sv; P.f([A[j], B[j], B[j2], A[j2]], mat)
  if not full: P.f(rings[0][::-1], mat); P.f(rings[-1], mat)

def beam(P, p0, p1, w, h, mat, ext=0.0):
  """box from p0 to p1 (extended by ext at both ends), w across (horizontal), h the other way."""
  p0, p1 = Vector(p0), Vector(p1); d = (p1 - p0).normalized(); a = d.cross(Vector((0, 0, 1)))
  a = a.normalized() if a.length > 1e-6 else Vector((1, 0, 0)); b = a.cross(d).normalized()
  M = Matrix((a, d, b)).transposed(); box(P, (p0 + p1) / 2, (w, (p1 - p0).length + 2 * ext, h), mat, M)

def prism(P, poly, x0, x1, mat, xfun=None):
  """polygon [(y, z)] extruded along X from x0 to x1; xfun(y) adds an x offset (converging trail)."""
  off = xfun or (lambda y: 0.0)
  A = [P.v((x0 + off(y), y, z)) for y, z in poly]; B = [P.v((x1 + off(y), y, z)) for y, z in poly]; n = len(poly)
  P.f(A[::-1], mat); P.f(B, mat)
  for i in range(n): j = (i + 1) % n; P.f([A[i], A[j], B[j], B[i]], mat)

def finish(P, parent=None, loc=(0, 0, 0), mudfn=None, sharp_deg=34):
  bm = P.bm; bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  for e in bm.edges:
    e.smooth = not (len(e.link_faces) != 2 or e.calc_face_angle(0) > math.radians(sharp_deg))
  for fc in bm.faces: fc.smooth = True
  me = bpy.data.meshes.new(P.name); bm.to_mesh(me); bm.free()
  for m in MATS: me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
  # the named node is a pivot empty; its mesh is a child '<name>_geo' at identity, so packing (meshopt quantization
  # rewrites mesh-node transforms) never moves a pivot the game animates about (wheel hubs, trunnions, lid hinge)
  piv = bpy.data.objects.new(P.name, None); piv.empty_display_size = 0.1; scn.collection.objects.link(piv)
  if parent: piv.parent = parent
  piv.location = loc
  ob = bpy.data.objects.new(P.name + '_geo', me); scn.collection.objects.link(ob); ob.parent = piv; GEO[P.name] = ob
  if mudfn:
    at = me.attributes.new('mud', 'FLOAT', 'POINT')
    for i, v in enumerate(me.vertices): at.data[i].value = max(0.0, min(1.0, mudfn(v.co)))
  return piv

def empty(name, parent, loc, yaw=0.0, size=0.15):
  e = bpy.data.objects.new(name, None); e.empty_display_size = size; scn.collection.objects.link(e)
  e.parent = parent; e.location = loc; e.rotation_euler = (0, 0, yaw); return e

def smooth01(e0, e1, x): t = max(0.0, min(1.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)

# ------------------------------------------------------------------ wheel
def wheel(name, parent, x, side):
  P = Part(name); segs = W['segs']; tw_, tt = W['tyre_w'] / 2, W['tyre_t']; fw, fd = W['felloe_w'] / 2, W['felloe_d']
  revolve(P, [(-tw_, R - tt), (tw_, R - tt), (tw_, R), (-tw_, R)], segs, 'iron_tyre', 'x', closed=True)
  ri = R - tt - fd
  revolve(P, [(-fw, ri), (fw, ri), (fw, R - tt + 0.004), (-fw, R - tt + 0.004)], segs, 'wood_paint', 'x', closed=True)
  hr = W['hub_r']; hi, ho = W['hub_in'], W['hub_out']; s = side   # s = +1 outboard is +X
  hub = [(-hi, 0.0), (-hi, 0.062), (-hi + 0.02, 0.075), (-hi + 0.035, 0.092), (-0.05, hr), (0.05, hr), (0.085, 0.09), (ho - 0.03, 0.068),
         (ho - 0.03, 0.058), (ho, 0.05), (ho, 0.0)]
  if s < 0: hub = [(-a, r) for a, r in hub[::-1]]
  revolve(P, hub, 16, ['paint_olive', 'iron_band', 'iron_band', 'paint_olive', 'iron_band', 'paint_olive', 'paint_olive', 'iron_band', 'steel_bare', 'steel_bare'] if s > 0 else
          ['steel_bare', 'steel_bare', 'iron_band', 'paint_olive', 'paint_olive', 'iron_band', 'paint_olive', 'iron_band', 'iron_band', 'paint_olive'], 'x')
  n = W['spokes']; (a0, b0), (a1, b1) = W['spoke_hub'], W['spoke_rim']
  for k in range(n):
    t = 2 * math.pi * (k + 0.5) / n; d = Vector((0, math.cos(t), math.sin(t)))
    p0 = d * (hr - 0.01); p1 = d * (ri + 0.025)
    tube(P, p0, p1, a0 / 2, a1 / 2, 6, 'wood_paint', caps=False, ell=b0 / a0, side=(1, 0, 0))   # oval, long axis along the axle
  ob = finish(P, parent, (x, 0, R), mudfn=lambda c: smooth01(0.80 * R, 0.97 * R, math.hypot(c.y, c.z)) * 0.68)   # tyre + felloe caked, spokes clean-ish
  return ob

# ------------------------------------------------------------------ gun
def cheek_x(y):
  x0, x1 = G['cheek_x']; return x0 + (x1 - x0) * max(0.0, min(1.0, (y - 0.2) / (2.78 - 0.2)))

def gun_carriage(root):
  P = Part('carriage'); cw = G['cheek_w']; poly = G['cheek_profile']
  for sgn in (1, -1):
    xf = (lambda y, s=sgn: s * (cheek_x(y) - G['cheek_x'][0]))
    xc = sgn * G['cheek_x'][0]; prism(P, poly, xc - cw / 2, xc + cw / 2, 'paint_olive', xf)
    # flange strip along the cheek top (riveted angle iron reads as a line from above)
    for (y0, z0), (y1, z1) in zip(poly[1:6], poly[2:7]):
      beam(P, (sgn * cheek_x(y0), y0, z0 + 0.007), (sgn * cheek_x(y1), y1, z1 + 0.007), cw + 0.03, 0.014, 'iron_band', ext=0.006)
    # capsquare / trunnion bearing on the cheek top
    ty, tz = G['trunnion']; box(P, (sgn * (G['cheek_x'][0] + 0.004), ty, tz - 0.005), (cw + 0.022, 0.13, 0.10), 'iron_band')
    tube(P, (sgn * (G['cheek_x'][0] + cw / 2 + 0.008), ty, tz), (sgn * (G['cheek_x'][0] + cw / 2 + 0.03), ty, tz), 0.038, 0.038, 12, 'steel_bare')
  # transoms (between the cheeks)
  def zr(y):   # cheek bottom/top at y
    import bisect
    top = poly[1:7]; bot = poly[7:] + poly[:1]; bot = sorted(bot)
    def at(pts, y):
      pts = sorted(pts)
      for (ya, za), (yb, zb) in zip(pts, pts[1:]):
        if ya <= y <= yb: return za + (zb - za) * (y - ya) / max(1e-6, yb - ya)
      return pts[0][1] if y < pts[0][0] else pts[-1][1]
    return at(bot, y), at(top, y)
  for y, h in ((-0.22, None), (0.62, 0.10), (1.55, None), (2.40, None)):
    b_, t_ = zr(y); z0, z1 = (b_, b_ + h) if h else (b_ + 0.01, t_ - 0.02); xi = cheek_x(y)
    box(P, (0, y, (z0 + z1) / 2), (2 * xi, 0.07, z1 - z0), 'paint_olive')
  # trail shoe + lunette (trail eye) + trail handles
  ey, ez = G['trail_eye']
  box(P, (0, 2.80, 0.215), (2 * cheek_x(2.78) + cw + 0.016, 0.14, 0.13), 'iron_band')
  box(P, (0, 2.885, 0.205), (0.085, 0.07, 0.04), 'iron_band')
  torus(P, (0, ey, ez), (0, 0, 1), 0.048, 0.016, 14, 6, 'steel_bare')
  for sgn in (1, -1):
    xo = sgn * (cheek_x(2.5) + cw / 2); pts = [(xo, 2.36, 0.40), (xo + sgn * 0.13, 2.40, 0.42), (xo + sgn * 0.13, 2.62, 0.36), (xo, 2.66, 0.33)]
    for a, b in zip(pts, pts[1:]): tube(P, a, b, 0.016, 0.016, 6, 'iron_band')
  # spade: blade (tip forward), two stiffeners up to the trail
  sp = G['spade']; y0, w2 = sp['y'], sp['w'] / 2; tb = sp['tip_back']; th = 0.024
  blade = [(y0 + tb, 0.0), (y0 + tb * 0.2 + 0.02, sp['top_z'] - 0.005), (y0 + 0.02 + th, sp['top_z'] - 0.005), (y0 + tb + th + 0.012, 0.03)]
  A = [P.v((-w2 + (0.06 if z < 0.02 else 0), y, z)) for y, z in blade]; B = [P.v((w2 - (0.06 if z < 0.02 else 0), y, z)) for y, z in blade]
  P.f(A[::-1], 'steel_bare'); P.f(B, 'steel_bare')
  for i in range(4): j = (i + 1) % 4; P.f([A[i], A[j], B[j], B[i]], 'steel_bare')
  # blade tip corners chamfered so the bottom edge is the 0.32 m digging edge; wings up to the trail cheeks
  for sgn in (1, -1):
    box(P, (sgn * (w2 - 0.03), y0 + 0.08, 0.17), (0.02, 0.18, 0.08), 'iron_band', Matrix.Rotation(-0.5, 3, 'X'))
  # axle tree (ends on the hub inner faces)
  hub_in = TX - W['hub_in'] - 0.002
  box(P, (0, 0, R - 0.005), (2 * hub_in, 0.12, 0.12), 'paint_olive')
  box(P, (0, 0.0, R + 0.065), (2 * (cheek_x(0) + cw / 2) + 0.016, 0.14, 0.02), 'iron_band')
  # shield: two side panels, slot head and foot, folded side edges, top bead, brackets to the cheeks
  sh = G['shield']; tilt = math.radians(sh['tilt_deg']); Rt = Matrix.Rotation(-tilt, 3, 'X'); z0, z1 = sh['z']; t = 0.012
  def shp(x, z, d=0.0): return Vector((0, sh['y'], z0)) + Rt @ Vector((x, d, z - z0))
  def panel(xa, xb, za, zb):
    c = (shp(xa, za) + shp(xb, zb)) / 2; box(P, c, (xb - xa, t, zb - za), 'paint_olive', Rt)
  hw, sw = sh['half_w'], sh['slot_half_w']; s0, s1 = sh['slot_z']
  panel(-hw, -sw, z0, z1); panel(sw, hw, z0, z1); panel(-sw, sw, s1, z1); panel(-sw, sw, z0, s0)
  for sgn in (1, -1):
    c = shp(sgn * (hw - 0.004), (z0 + z1) / 2, 0.035); box(P, c, (0.012, 0.07, z1 - z0), 'paint_olive', Rt)
  tube(P, shp(-hw, z1 + 0.004), shp(hw, z1 + 0.004), 0.011, 0.011, 6, 'iron_band')
  for z in (z0 + 0.22, s1 + 0.10):   # horizontal stiffeners on the rear face (an angle iron each side of the slot)
    for sgn in (1, -1): box(P, (shp(sgn * (hw + sw) / 2, z, t / 2 + 0.018)), (hw - sw - 0.03, 0.036, 0.03), 'iron_band', Rt)
  for z in (0.76, 0.98):
    for sgn in (1, -1):
      beam(P, (sgn * cheek_x(0), -0.28, z), shp(sgn * cheek_x(0), z, 0.0), 0.036, 0.04, 'iron_band', ext=0.01)   # narrower than the cheek: no coplanar sides
  # elevating gear: screw + nut box on the transom, cross shaft, hand wheel on the right (-X)
  ty, tz = G['trunnion']; br = G['barrel_profile'][4][1]; ys = 0.62; bz = tz - br - 0.004
  b_, _ = zr(ys); box(P, (0, ys, b_ + 0.14), (0.11, 0.11, 0.09), 'iron_band')
  tube(P, (0, ys, b_ + 0.18), (0, ys, bz - 0.02), 0.026, 0.026, 10, 'steel_bare')
  box(P, (0, ys, bz - 0.012), (0.11, 0.09, 0.022), 'steel_bare')
  hx = -(cheek_x(ys) + cw / 2 + 0.07); hz = b_ + 0.14
  tube(P, (0, ys, hz), (hx, ys, hz), 0.016, 0.016, 8, 'steel_bare')
  torus(P, (hx, ys, hz), (1, 0, 0), 0.115, 0.012, 20, 6, 'iron_band')
  for k in range(4):
    t_ = k * math.pi / 2 + math.pi / 4; tube(P, (hx, ys, hz), (hx, ys + 0.112 * math.cos(t_), hz + 0.112 * math.sin(t_)), 0.008, 0.008, 5, 'iron_band', caps=False)
  # axle-tree seats (left and right, facing the rear), on two struts each
  for sgn in (1, -1):
    xs = sgn * (cheek_x(0) + cw / 2 + 0.20)
    box(P, (xs, 0.03, R + 0.24), (0.30, 0.26, 0.035), 'wood_paint')
    for dy in (-0.07, 0.09): box(P, (xs, dy, R + 0.15), (0.03, 0.03, 0.17), 'iron_band')
    box(P, (xs, 0.17, R + 0.36), (0.28, 0.02, 0.18), 'iron_band', Matrix.Rotation(-0.15, 3, 'X'))
  mud = lambda c: smooth01(0.34, 0.06, c.z) * (1.0 if c.y > 1.6 else 0.5)
  return finish(P, root, mudfn=mud)

def gun_barrel(root):
  P = Part('barrel'); prof = [tuple(p) for p in G['barrel_profile']]; m0 = prof[-1][0]; br = G['bore_r']
  prof += [(m0, br), (m0 - G['bore_depth'], br), (m0 - G['bore_depth'], 0.0)]
  mats = ['steel_bare', 'steel_bare', 'steel_bare'] + ['paint_barrel'] * (len(G['barrel_profile']) - 4) + ['steel_bare', 'bore', 'bore']
  revolve(P, prof, 18, mats, '-y')
  ri = G['barrel_profile'][4][1]
  # trunnions (stop 2 mm short of the cheeks), breech hinge + lever, sights
  xi = G['cheek_x'][0] - G['cheek_w'] / 2 - 0.002
  tube(P, (-xi, 0, 0), (xi, 0, 0), 0.05, 0.05, 14, 'paint_barrel')
  s0 = prof[0][0]
  tube(P, (-0.115, -s0 + 0.0, -0.06), (-0.115, -s0 + 0.0, 0.07), 0.024, 0.024, 8, 'steel_bare')
  box(P, (-0.045, -s0 + 0.022, -0.005), (0.15, 0.028, 0.03), 'steel_bare', Matrix.Rotation(0.35, 3, 'Y'))
  tube(P, (0.025, -s0 + 0.03, -0.035), (0.025, -s0 + 0.10, -0.035), 0.016, 0.016, 6, 'steel_bare')
  box(P, (0.095, 0.55, ri + 0.03), (0.04, 0.06, 0.08), 'steel_bare')                      # tangent sight socket (left)
  box(P, (0.095, 0.55, ri + 0.14), (0.012, 0.012, 0.16), 'steel_bare')                    # sight bar
  box(P, (0.095, 0.55, ri + 0.225), (0.03, 0.012, 0.02), 'steel_bare')                    # sight head
  pm = G['barrel_profile'][10]; box(P, (0, -pm[0] - 0.03, pm[1] + 0.018), (0.008, 0.05, 0.04), 'steel_bare')
  ty, tz = G['trunnion']
  return finish(P, root, (0, ty, tz), sharp_deg=30)

def build_gun():
  root = empty(S['gun_id'], None, (0, 0, 0), size=0.4)
  car = gun_carriage(root)
  wl = wheel('wheel_left', root, TX, 1); wr = wheel('wheel_right', root, -TX, -1)
  bar = gun_barrel(root)
  m = empty('muzzle', bar, (0, -G['barrel_profile'][-1][0], 0), yaw=0.0, size=0.1)
  ey, ez = G['trail_eye']; te = empty('trail_eye', root, (0, ey, ez), yaw=math.pi, size=0.1)
  crew = []
  for c in G['crew']:
    x, y = c['pos']
    if 'face' in c: fx, fy = c['face']
    else: fx, fy = c['face_to'][0] - x, c['face_to'][1] - y
    n = math.hypot(fx, fy); fx, fy = fx / n, fy / n; yaw = math.atan2(fx, -fy)
    crew.append((empty(c['name'], root, (x, y, 0), yaw=yaw, size=0.25), c, (fx, fy)))
  return root, car, (wl, wr), bar, m, te, crew

# ------------------------------------------------------------------ limber
def build_limber():
  root = empty(S['limber_id'], None, (0, 0, 0), size=0.4); P = Part('limber_body'); ch = L['chest']; hz = R + 0.10
  hub_in = TX - W['hub_in'] - 0.002
  box(P, (0, 0, R - 0.005), (2 * hub_in, 0.12, 0.12), 'paint_olive')                      # axle tree
  for x in (-0.45, 0.45): box(P, (x, -0.08, R + 0.095), (0.07, 1.32, 0.08), 'paint_olive')   # side rails (futchels)
  for x in (-0.09, 0.09): box(P, (x, -0.33, R + 0.09), (0.07, 0.86, 0.07), 'paint_olive')   # pole crotch
  box(P, (0, 0.55, R + 0.10), (1.0, 0.08, 0.065), 'paint_olive')                          # rear bar
  box(P, (0, -0.74, R + 0.10), (1.48, 0.08, 0.065), 'paint_olive')                        # splinter bar
  for x in (-0.47, 0.47):                                                                     # swingletrees
    box(P, (x, -0.83, R + 0.095), (0.72, 0.055, 0.055), 'wood_paint'); box(P, (x, -0.79, R + 0.095), (0.05, 0.05, 0.05), 'iron_band')
    for sx in (-0.34, 0.34): box(P, (x + sx, -0.865, R + 0.095), (0.03, 0.03, 0.03), 'steel_bare')
  # pole, horizontal, its tip ahead, neck yoke, pole prop to the ground
  py0, py1 = 0.30, L['pole']['tip'][0]; r0, r1 = L['pole']['r']
  tube(P, (0, py0, hz), (0, py1, hz), r0, r1, 10, 'wood_paint')
  tube(P, (0, py1 + 0.004, hz), (0, py1 - 0.06, hz), r1 + 0.006, r1 - 0.004, 10, 'steel_bare')
  box(P, (0, py1 + 0.18, hz + 0.0), (0.82, 0.055, 0.055), 'wood_paint')
  for sx in (-0.38, 0.38): torus(P, (sx, py1 + 0.18, hz - 0.045), (0, 1, 0), 0.03, 0.008, 10, 5, 'steel_bare')
  pp = py1 + 0.70; tube(P, (0, pp, hz - r0 * 0.6), (0, pp + 0.24, 0.0 + 0.018), 0.026, 0.024, 8, 'wood_paint')
  box(P, (0, pp + 0.24, 0.012), (0.10, 0.10, 0.024), 'iron_band')
  box(P, (0, pp + 0.01, hz - 0.05), (0.08, 0.06, 0.035), 'iron_band')
  # chest on battens, iron corner straps + bands, side handles, footboard
  cz0, cz1 = ch['z']; cy, cw2, cd2 = ch['y'], ch['w'] / 2, ch['d'] / 2
  for y in (cy - cd2 + 0.08, cy + cd2 - 0.08): box(P, (0, y, (R + 0.135 + cz0) / 2), (cw2 * 2 - 0.1, 0.07, cz0 - R - 0.135 + 0.004), 'paint_olive')
  box(P, (0, cy, (cz0 + cz1) / 2), (2 * cw2, 2 * cd2, cz1 - cz0), 'wood_paint')
  for sx in (-1, 1):
    for sy in (-1, 1): box(P, (sx * (cw2 - 0.01), cy + sy * (cd2 - 0.01), (cz0 + cz1) / 2), (0.045, 0.045, cz1 - cz0 + 0.004), 'iron_band')
  for z in (cz0 + 0.05, cz1 - 0.05): box(P, (0, cy, z), (2 * cw2 + 0.008, 2 * cd2 + 0.008, 0.035), 'iron_band')
  for sx in (-1, 1): torus(P, (sx * (cw2 + 0.006), cy, (cz0 + cz1) / 2 + 0.04), (1, 0, 0), 0.06, 0.009, 10, 5, 'steel_bare', arc=math.pi)
  box(P, (0, cy - cd2 - 0.16, R + 0.25), (2 * cw2 - 0.06, 0.26, 0.025), 'wood_paint', Matrix.Rotation(0.30, 3, 'X'))
  for x in (-0.40, 0.40): box(P, (x, cy - cd2 - 0.13, R + 0.17), (0.03, 0.03, 0.17), 'iron_band')
  # pintle hook (the gun's lunette drops over it)
  hy, hzh = L['hitch']
  box(P, (0, (0.55 + hy) / 2 - 0.01, hzh + 0.02), (0.09, hy - 0.55 + 0.03, 0.05), 'iron_band')
  tube(P, (0, hy, hzh - 0.065), (0, hy, hzh + 0.055), 0.021, 0.021, 10, 'steel_bare')
  box(P, (0, hy + 0.012, hzh + 0.065), (0.05, 0.06, 0.02), 'steel_bare')
  body = finish(P, root, mudfn=lambda c: smooth01(0.30, 0.05, c.z))
  # lid: own node, hinge on the chest's front top edge, a padded seat on it, two grab irons
  Q = Part('lid'); lt = ch['lid_t']; d = 2 * cd2 + 0.02
  box(Q, (0, d / 2 - 0.01, lt / 2), (2 * cw2 + 0.02, d, lt), 'wood_paint')
  box(Q, (0, d / 2 - 0.01, lt + 0.002), (2 * cw2 + 0.03, d + 0.01, 0.006), 'iron_band')
  box(Q, (0, d / 2 + 0.02, lt + 0.035), (2 * cw2 - 0.20, d - 0.26, 0.06), 'leather_seat')
  for sx in (-1, 1):
    pts = [(sx * (cw2 - 0.04), 0.12, lt), (sx * (cw2 - 0.04), 0.12, lt + 0.12), (sx * (cw2 - 0.04), d - 0.12, lt + 0.12), (sx * (cw2 - 0.04), d - 0.12, lt)]
    for a, b in zip(pts, pts[1:]): tube(Q, a, b, 0.011, 0.011, 6, 'iron_band')
  for sx in (-0.4, 0.4): tube(Q, (sx, -0.012, -0.004), (sx + 0.12, -0.012, -0.004), 0.012, 0.012, 8, 'steel_bare')
  lid = finish(Q, root, (0, cy - cd2 - 0.01, cz1 + 0.001))
  wl = wheel('L_wheel_left', root, TX, 1); wr = wheel('L_wheel_right', root, -TX, -1)
  hitch = empty('hitch', root, (0, hy, hzh), yaw=0.0, size=0.1)
  return root, body, lid, (wl, wr), hitch

# ------------------------------------------------------------------ materials (procedural, baked into one atlas)
def nodes_for(mat, kind):
  mat.use_nodes = True; nt = mat.node_tree; N = nt.nodes; Lk = nt.links; N.clear()
  def n(t, **kw):
    x = N.new(t)
    for k, v in kw.items(): setattr(x, k, v)
    return x
  def math_(op, a, b=None, clamp=False):
    x = n('ShaderNodeMath', operation=op, use_clamp=clamp)
    for i, v in enumerate((a, b)):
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
  def ramp(v, a, b):   # smoothstep a->b
    x = n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP'); Lk.new(v, x.inputs[0]); x.inputs[1].default_value = a; x.inputs[2].default_value = b; return x.outputs[0]
  geo = n('ShaderNodeNewGeometry'); pos = geo.outputs['Position']
  def noise(scale, detail=6.0, rough=0.6, w=0.0):
    x = n('ShaderNodeTexNoise', noise_dimensions='4D'); Lk.new(pos, x.inputs['Vector']); x.inputs['Scale'].default_value = scale
    x.inputs['Detail'].default_value = detail; x.inputs['Roughness'].default_value = rough; x.inputs['W'].default_value = w; return x.outputs['Fac']
  bev = n('ShaderNodeBevel', samples=8); bev.inputs['Radius'].default_value = 0.012
  dp = n('ShaderNodeVectorMath', operation='DOT_PRODUCT'); Lk.new(bev.outputs[0], dp.inputs[0]); Lk.new(geo.outputs['Normal'], dp.inputs[1])
  edge = ramp(math_('SUBTRACT', 1.0, dp.outputs['Value']), 0.01, 0.12)
  ao = n('ShaderNodeAmbientOcclusion', samples=12); ao.inputs['Distance'].default_value = 0.22
  sep = n('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], sep.inputs[0]); up = math_('MAXIMUM', sep.outputs[2], 0.0)
  attr = n('ShaderNodeAttribute', attribute_type='GEOMETRY', attribute_name='mud')
  n1 = noise(5.0, 4, 0.5); n2 = noise(26.0, 8, 0.65, 1.7); n3 = noise(11.0, 6, 0.6, 3.1)
  mud = ramp(math_('ADD', math_('MULTIPLY', attr.outputs['Fac'], 0.9), math_('MULTIPLY', math_('SUBTRACT', n3, 0.5), 1.4)), 0.55, 0.72)   # patchy: iron shows between clods
  mudc = mix(ramp(n2, 0.35, 0.65), (0.050, 0.040, 0.030), (0.105, 0.090, 0.070))
  grime = mixf(ao.outputs['AO'], 0.40, 1.0)
  P = {
    'paint_olive':  dict(c=(0.068, 0.074, 0.050), sub=(0.050, 0.048, 0.045), subm=0.75, r=0.72, chip=0.62, fade=(0.092, 0.095, 0.074)),
    'paint_barrel': dict(c=(0.060, 0.072, 0.086), sub=(0.20, 0.20, 0.205), subm=1.0, r=0.55, chip=0.55, fade=(0.085, 0.095, 0.105)),
    'wood_paint':   dict(c=(0.066, 0.071, 0.048), sub=(0.10, 0.070, 0.042), subm=0.0, r=0.76, chip=0.64, fade=(0.090, 0.092, 0.072)),
    'iron_tyre':    dict(c=(0.075, 0.070, 0.066), sub=(0.24, 0.235, 0.23), subm=1.0, r=0.62, chip=0.40, fade=(0.09, 0.085, 0.08), metal=0.75),
    'steel_bare':   dict(c=(0.105, 0.105, 0.108), sub=(0.20, 0.20, 0.205), subm=1.0, r=0.56, chip=0.45, fade=(0.18, 0.18, 0.18), metal=1.0),
    'bore':         dict(c=(0.022, 0.021, 0.020), sub=(0.03, 0.03, 0.03), subm=0.0, r=0.8, chip=2.0, fade=(0.022, 0.021, 0.02)),
    'iron_band':    dict(c=(0.050, 0.053, 0.040), sub=(0.17, 0.165, 0.16), subm=1.0, r=0.66, chip=0.58, fade=(0.068, 0.070, 0.056)),
    'leather_seat': dict(c=(0.070, 0.042, 0.024), sub=(0.05, 0.03, 0.018), subm=0.0, r=0.6, chip=2.0, fade=(0.085, 0.055, 0.035)),
  }[kind]
  base = mix(math_('MULTIPLY', up, 0.6), P['c'], P['fade'])
  base = mix(math_('MULTIPLY', math_('SUBTRACT', n1, 0.42), 1.6), base, mix(0.45, base, (0.0, 0.0, 0.0)))   # mottling darker
  if kind == 'wood_paint':
    wv = n('ShaderNodeTexWave', wave_type='BANDS', bands_direction='Z'); Lk.new(pos, wv.inputs['Vector']); wv.inputs['Scale'].default_value = 30; wv.inputs['Distortion'].default_value = 6
    sub = mix(wv.outputs['Fac'], P['sub'], (0.07, 0.044, 0.025))
  else: sub = P['sub']
  chip = ramp(math_('ADD', math_('MULTIPLY', edge, 0.45), n2), P['chip'], P['chip'] + 0.06)
  if kind == 'iron_tyre':   # running face (normal radial, i.e. no X component) is worn bright
    sx = n('ShaderNodeSeparateXYZ'); Lk.new(geo.outputs['Normal'], sx.inputs[0]); runf = ramp(math_('SUBTRACT', 1.0, math_('ABSOLUTE', sx.outputs[0])), 0.7, 0.95)
    chip = math_('MAXIMUM', chip, math_('MULTIPLY', runf, 0.85))
  col = n('ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); col.inputs[0].default_value = 1.0
  Lk.new(mix(chip, base, sub), col.inputs[6]); g = n('ShaderNodeCombineColor'); [Lk.new(grime, g.inputs[i]) for i in range(3)]; Lk.new(g.outputs[0], col.inputs[7])
  col = mix(mud, col.outputs[2], mudc)
  metal0 = P.get('metal', 0.0)
  metal = mixf(mud, mixf(chip, metal0, P['subm']), 0.0)
  rough = mixf(mud, mixf(chip, math_('ADD', P['r'] - 0.05, math_('MULTIPLY', n1, 0.1)), 0.42 if P['subm'] > 0.5 else 0.8), 0.88)
  mr = n('ShaderNodeCombineColor'); mr.inputs[0].default_value = 0.0; Lk.new(rough, mr.inputs[1]); Lk.new(metal, mr.inputs[2])
  em = n('ShaderNodeEmission'); out = n('ShaderNodeOutputMaterial'); Lk.new(em.outputs[0], out.inputs['Surface'])
  tex = n('ShaderNodeTexImage'); N.active = tex
  return nt, em, col, mr.outputs[0], tex

def bake_atlas(objs):
  px = S['atlas_px']
  imgC = bpy.data.images.new('fieldgun_col', px, px, alpha=False); imgM = bpy.data.images.new('fieldgun_mr', px, px, alpha=False)
  imgM.colorspace_settings.name = 'Non-Color'
  rec = {}
  for m in MATS: rec[m] = nodes_for(bpy.data.materials[m], m)
  scn.render.engine = 'CYCLES'; scn.cycles.device = 'CPU'; scn.cycles.samples = S['bake_samples']; scn.render.bake.margin = 6
  scn.view_settings.view_transform = 'Standard'
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = objs[0]
  for img, which in ((imgC, 'col'), (imgM, 'mr')):
    for m, (nt, em, col, mr, tex) in rec.items():
      tex.image = img; nt.nodes.active = tex
      for l in list(em.inputs[0].links): nt.links.remove(l)
      nt.links.new(col if which == 'col' else mr, em.inputs[0])
    bpy.ops.object.bake(type='EMIT', margin=6, use_clear=True)
    img.filepath_raw = os.path.join(OUT, img.name + '.png'); img.file_format = 'PNG'; img.save()
  return imgC, imgM

def atlas_material(imgC, imgM):
  m = bpy.data.materials.new('fieldgun_atlas'); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
  bsdf = N['Principled BSDF']; tc = N.new('ShaderNodeTexImage'); tc.image = imgC; tm = N.new('ShaderNodeTexImage'); tm.image = imgM
  sp = N.new('ShaderNodeSeparateColor'); nt.links.new(tc.outputs[0], bsdf.inputs['Base Color']); nt.links.new(tm.outputs[0], sp.inputs[0])
  nt.links.new(sp.outputs[1], bsdf.inputs['Roughness']); nt.links.new(sp.outputs[2], bsdf.inputs['Metallic'])
  bsdf.inputs['Specular IOR Level'].default_value = 0.175
  m.use_backface_culling = True   # closed solids: single-sided (LESSONS: double-sided undersides z-fight at range)
  return m

def uv_all(objs):
  bpy.ops.object.select_all(action='DESELECT')
  for o in objs: o.select_set(True)
  bpy.context.view_layer.objects.active = objs[0]
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
  bpy.ops.uv.smart_project(angle_limit=math.radians(50), island_margin=0.006, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
  bpy.ops.uv.select_all(action='SELECT')
  bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, margin_method='FRACTION', margin=0.006, shape_method='CONCAVE', scale=True)
  bpy.ops.object.mode_set(mode='OBJECT')
  lo, hi = [9, 9], [-9, -9]
  for o in objs:
    for d in o.data.uv_layers.active.data:
      lo = [min(lo[0], d.uv.x), min(lo[1], d.uv.y)]; hi = [max(hi[0], d.uv.x), max(hi[1], d.uv.y)]
  assert lo[0] >= -1e-3 and lo[1] >= -1e-3 and hi[0] <= 1.001 and hi[1] <= 1.001, ('GUN_UV out of 0-1', lo, hi)

# ------------------------------------------------------------------ recipe assertions
def world_bounds(ob):
  ob = GEO.get(ob.name, ob) if ob.type == 'EMPTY' else ob
  pts = [ob.matrix_world @ v.co for v in ob.data.vertices]; return min(p.z for p in pts), pts

def asserts(gun, limber):
  root, car, wheels, bar, muz, te, crew = gun
  bpy.context.view_layer.update()
  for w in wheels:
    zmin, _ = world_bounds(w); assert abs(zmin) < 0.002, ('GUN_WHEEL not on the ground', w.name, zmin)
  zmin, pts = world_bounds(car); assert abs(zmin) < 0.002, ('GUN_SPADE not on the ground', zmin)
  spade = [p for p in pts if p.z < 0.01]; assert spade and min(p.y for p in spade) > 2.3, 'GUN_SPADE: the trail spade must be the carriage\'s ground point'
  assert abs((wheels[0].matrix_world.translation - wheels[1].matrix_world.translation).normalized().x) > 0.9999, 'GUN_AXLE wheels off one axle line'
  zb, bp = world_bounds(bar); assert zb > 0.85, ('GUN_BARREL low', zb)
  assert (muz.matrix_world.translation - bar.matrix_world.translation).normalized().y < -0.999, 'GUN_BORE: muzzle must lie on the barrel -Y (glTF +Z) axis'
  # crew clear of wheels/carriage (0.25 m body) and inside 4 m
  solids = [p for o in (car,) + tuple(wheels) for p in world_bounds(o)[1]]
  for e, c, f in crew:
    q = e.matrix_world.translation; dmin = min(math.hypot(p.x - q.x, p.y - q.y) for p in solids if p.z < 1.7)
    assert dmin > 0.22, ('GUN_CREW inside the gun', c['name'], dmin)
  lroot, body, lid, lw, hitch = limber
  for w in lw:
    zmin, _ = world_bounds(w); assert abs(zmin) < 0.002, ('LIMBER_WHEEL not on the ground', w.name, zmin)
  zmin, lp = world_bounds(body); assert abs(zmin) < 0.002, ('LIMBER_PROP not on the ground', zmin)

def tow_pitch():
  ey, ez = G['trail_eye']; hz = L['hitch'][1]
  a0 = math.atan2(ez - R, ey); a1 = math.asin(max(-1, min(1, (hz - R) / math.hypot(ey, ez - R)))); return math.degrees(a1 - a0)

def g3(v): return [round(v[0], 4), round(v[2], 4), round(-v[1], 4)]   # Blender -> glTF frame

def tw_extras(gun, limber):
  root, car, wheels, bar, muz, te, crew = gun; lroot, body, lid, lw, hitch = limber
  mv = lambda w: {'name': w.name.replace('L_', ''), 'kind': 'wheel', 'pivot_m': g3(w.location), 'axis': [1, 0, 0], 'radius_m': R}
  gtw = {'kind': 'vehicle', 'type': 'field_gun', 'frame': 'glTF node-local: Y up, metres, origin on the ground under the axle centre, muzzle toward +Z',
         'forward': [0, 0, 1], 'size_m': None, 'mass_kg': 980,
         'barrel': {'node': 'barrel', 'pivot': 'node origin = trunnion axis', 'pivot_m': g3(bar.location), 'bore_axis_local': [0, 0, 1],
                    'recoil_m': G['recoil_m'], 'axis': [0, 0, -1], 'recoil_axis_local': [0, 0, -1], 'return_s': 0.9,
                    'elevate_axis_local': [-1, 0, 0], 'elev_deg': G['elev_deg'], 'calibre_m': 2 * G['bore_r']},
         'muzzle': {'node': 'muzzle', 'parent': 'barrel', 'local_m': g3(muz.location), 'dir_local': [0, 0, 1], 'note': 'spawn flash + smoke here; +Z out of the bore'},
         'crew': [{'node': e.name, 'role': c['role'], 'pos_m': g3(e.location), 'facing': [round(f[0], 3), 0, round(-f[1], 3)],
                   'yaw_deg': round(math.degrees(math.atan2(f[0], -f[1])), 1), 'note': c['note']} for e, c, f in crew],
         'tow': {'trail_eye': 'trail_eye', 'trail_eye_m': g3(te.location), 'eye_inner_d_m': 0.064, 'limber': S['limber_id'], 'hitch_node': 'hitch',
                 'hitch_height_m': L['hitch'][1], 'tow_pitch_deg': round(tow_pitch(), 2),
                 'note': 'limbered: put trail_eye on the limber hitch; the gun pitches about its axle by tow_pitch_deg (trail up), wheels roll'},
         'movers': [mv(w) for w in wheels] + [{'name': 'barrel', 'kind': 'slide', 'pivot_m': g3(bar.location), 'axis': [0, 0, -1], 'slide_m': G['recoil_m']}],
         'uses': [{'use': 'serve', 'from': e.name, 'pos_m': g3(e.location)} for e, c, f in crew], 'stands_on': ['wheel_left', 'wheel_right', 'spade']}
  ltw = {'kind': 'vehicle', 'type': 'gun_limber', 'frame': gtw['frame'].replace('muzzle', 'pole'), 'forward': [0, 0, 1], 'mass_kg': 720,
         'hitch': {'node': 'hitch', 'pos_m': g3(hitch.location), 'pintle_d_m': 0.042, 'gun': S['gun_id'], 'note': 'the gun trail_eye drops over this pintle'},
         'lid': {'node': 'lid', 'hinge_m': g3(lid.location), 'axis': [1, 0, 0], 'open_deg': 105, 'note': 'hinge on the chest front top edge; positive about +X lifts the rear edge'},
         'movers': [mv(w) for w in lw] + [{'name': 'lid', 'kind': 'hinge', 'pivot_m': g3(lid.location), 'axis': [1, 0, 0], 'open_deg': 105}],
         'uses': [{'use': 'open', 'from': 'lid'}, {'use': 'take', 'from': 'lid', 'what': 'round'}, {'use': 'couple', 'from': 'hitch'}],
         'stands_on': ['wheel_left', 'wheel_right', 'pole_prop'], 'rounds': 36}
  return gtw, ltw

def export(root, path):
  # glTF node names are the Blender object names, which must be unique per scene: the limber's wheels are built as
  # lwheel_* and swapped in only while the limber exports
  if root.name == S['limber_id']:
    for o in list(root.children_recursive):
      if o.name.startswith('L_'):
        if o.type == 'MESH' and o.data.name.startswith('L_'): o.data.name = o.data.name[2:]
        if o.name[2:] in bpy.data.objects: bpy.data.objects[o.name[2:]].name = 'G_' + o.name[2:]
        o.name = o.name[2:]
  bpy.ops.object.select_all(action='DESELECT')
  root.select_set(True)
  for o in root.children_recursive: o.select_set(True)
  bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                            export_apply=False, export_attributes=False, export_image_format='AUTO')

if __name__ == '__main__':
  gun = build_gun(); lim = build_limber()
  asserts(gun, lim)
  meshes = [o for o in scn.objects if o.type == 'MESH']
  uv_all(meshes)
  imgC, imgM = bake_atlas(meshes)
  am = atlas_material(imgC, imgM)
  for o in meshes:
    if 'mud' in o.data.attributes: o.data.attributes.remove(o.data.attributes['mud'])
    o.data.materials.clear(); o.data.materials.append(am)
    for p in o.data.polygons: p.material_index = 0
  gtw, ltw = tw_extras(gun, lim)
  tris = {}
  for root, tw in ((gun[0], gtw), (lim[0], ltw)):
    n = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in root.children_recursive if o.type == 'MESH'); tris[root.name] = n
    tw['tris'] = n; root['tw'] = json.dumps(tw)
    assert 2500 <= n <= 5200, ('GUN_BUDGET', root.name, n)
    export(root, os.path.join(OUT, root.name + '_raw.glb'))
  json.dump({'tris': tris, 'gun_tw': gtw, 'limber_tw': ltw}, open(os.path.join(OUT, 'build.json'), 'w'), indent=1)
  print('BUILD OK', tris)

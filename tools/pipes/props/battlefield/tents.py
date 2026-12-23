#!/usr/bin/env python3
"""Army camp tents for the battle camp outside Deadstill (town round, 22-23 Dec).

  python3 tents.py CELLS_JSON OUTDIR [a] [b]     (pip bpy; OUTDIR/<id>_raw.glb + _build.json)

  town_camp_tent_a  bell tent: 4.2 m across, 3.0 m to the pole cap, a 0.7 m wall, 16 cloths with the canvas sagging
                    between the seams, a door slit with both flaps tied back, the centre pole and its cap, 16 guy ropes
                    with wooden runners to pegs on a 3.6 m ring, wall pegs at the hem; weathered off-white cotton duck,
                    mud splashed at the hem, a grey water line, darker seams, rain streaks from the cap.
  town_camp_tent_b  officers' mess marquee: 7.2 x 4.6 m, ridge 3.5 m on two poles, hipped ends, 1.8 m walls on wall
                    poles, a scalloped valance, the front long wall rolled up and tied under the eave (a trestle table
                    and two benches inside), guy ropes from every wall pole to pegs.

Canvas is a closed shell: outside surface + a darker inside surface (single-sided material, back faces culled), so the
door and the rolled-up wall show the inside, not a see-through hole. Origin on the ground at the tent centre, door
toward glTF +Z (Blender -Y). Empties: door (centre of the opening, on the ground), use_enter (inside the door).
"""
import sys, os, json, math, random
import bpy
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import kit
from kit import vn, fbm, sstep, lerp3, mul3, clamp3

MUD = (0.55, 0.45, 0.33); GRASS = (0.62, 0.68, 0.42); IN = (0.95, 0.90, 0.80); WARM = (1.0, 0.80, 0.56)   # R well above G: shade reads tan-brown, not olive   # warmer duck: the shaded slopes read blue-green under sky light

def canvas_col(p, kind='out', hem=0.0, seam=0.0, top=3.0):
  """weathered duck: mottling, darker seams, rain streaks from above, a grey water line + mud splash at the hem"""
  x, y, z = p
  c = 0.88 + 0.12 * fbm(x + 3, y + z, 0.6, 2)
  streak = sstep(0.62, 0.85, vn(math.atan2(y, x) * 3.0, 0.0, 0.11, 4)) * sstep(0.2, 1.6, z) * 0.16
  c = (c - streak, c - streak * 1.05, c - streak * 1.2)
  c = mul3(c, (1 - 0.15 * seam,) * 3)
  m = sstep(0.32, 0.0, z) * (0.55 + 0.45 * vn(x * 2, y * 2 + z, 0.12, 7))
  c = lerp3(c, mul3(c, MUD), min(1.0, m * 1.2))
  g = sstep(0.10, 0.0, z) * sstep(0.45, 0.75, vn(x * 3, y * 3, 0.2, 17)) * 0.8   # grass stain where it lay on the turf
  c = lerp3(c, mul3(c, GRASS), g)
  c = mul3(c, WARM)
  if kind == 'in': c = mul3(c, IN)
  return clamp3(c)

# ------------------------------------------------------------------ shell helpers
def shell(mb, AT, rings, closed=True, colfn=None, inner=True, uscale=1.0, seam_every=0, skip=None):
  """rings: list of rings (each a list of Vector, same count), bottom to top; outside faces point away from the axis.
  Writes outside + inside surfaces, uv: canvas cell at world scale (u around by arc length, v up the slope)."""
  n = len(rings[0]); S = AT.size('canvas')[0]
  # arc-length coordinates
  vacc = [0.0]
  for i in range(1, len(rings)): vacc.append(vacc[-1] + (rings[i][0] - rings[i - 1][0]).length)
  uacc = []; ulen = []
  for ring in rings:
    acc_ = [0.0]
    for k in range(1, n): acc_.append(acc_[-1] + (ring[k] - ring[k - 1]).length)
    uacc.append(acc_); ulen.append(acc_[-1] + (ring[0] - ring[-1]).length)
  for side in ('out', 'in') if inner else ('out',):
    idx = [[mb.v(p) for p in ring] for ring in rings]
    for i in range(len(rings) - 1):
      for k in range(n if closed else n - 1):
        k2 = (k + 1) % n
        if skip and skip(i, k): continue
        q = [(i, k), (i, k2), (i + 1, k2), (i + 1, k)]
        if side == 'in': q = q[::-1]
        # continuous world-scale uv, mirrored every 2 m cell (a fresh window per quad column striped the marquee roof
        # like corrugated sheet in low sun, review batch15): u by arc length round the ring, v by slope length
        P = [rings[a][b] for a, b in q]
        def tri(x): x = x % 2.0; return x if x <= 1.0 else 2.0 - x
        uvs = [AT.uv('canvas', 0.02 + 0.96 * tri(uacc[a][b] / S), 0.02 + 0.96 * tri(vacc[a] / S)) for a, b in q]
        if k == n - 1 and closed:   # the seam quad of a closed ring: its far edge is the ring start (arc = full length)
          uvs = [AT.uv('canvas', 0.02 + 0.96 * tri((uacc[a][b] if b != 0 else ulen[a]) / S), 0.02 + 0.96 * tri(vacc[a] / S)) for a, b in q]
        cs = []
        for a, b in q:
          p = rings[a][b]; sm = 1.0 if (seam_every and b % seam_every == 0) else 0.0
          cs.append(colfn(p, side, sm) if colfn else canvas_col(p, side, seam=sm))
        mb.f([idx[a][b] for a, b in q], uvs, cs, flat=False)

def rope(mb, AT, p0, p1, sag=0.04, r=0.006, segs=3):
  p0, p1 = Vector(p0), Vector(p1); pts = []
  for i in range(segs + 1):
    t = i / segs; q = p0.lerp(p1, t); q.z -= sag * 4 * t * (1 - t); pts.append(q)
  kit.tube(mb, AT, 'rope', pts, r, n=3, caps=False, col=(0.85, 0.82, 0.76))

def peg(mb, AT, p, d, rnd, h=0.16):
  """wooden tent peg driven in, leaning back from the rope pull (d = direction away from the tent)"""
  p = Vector(p); d = Vector((d[0], d[1], 0)).normalized(); top = p + Vector((0, 0, h)) + d * 0.04
  a = d.cross(Vector((0, 0, 1))).normalized() * 0.018; b = d * 0.014
  c8 = [p - a - b, p + a - b, p + a + b, p - a + b, top - a - b, top + a - b, top + a + b, top - a + b]
  c8 = [Vector((q.x, q.y, max(0.0, q.z))) for q in c8]
  kit.box_faces(mb, AT, 'wood', c8, (0.75, 0.68, 0.58), rnd, skip=(0,))
  return top - d * 0.01 + Vector((0, 0, -0.03))

def runner(mb, AT, p, d, rnd):
  """wooden rope runner (slide) on a guy line"""
  d = Vector(d).normalized(); a = d.cross(Vector((0, 0, 1))).normalized() * 0.02; up = a.cross(d).normalized() * 0.012; L_ = d * 0.07
  c8 = [p - a - up - L_, p + a - up - L_, p + a - up + L_, p - a - up + L_, p - a + up - L_, p + a + up - L_, p + a + up + L_, p - a + up + L_]
  kit.box_faces(mb, AT, 'wood', c8, (0.8, 0.72, 0.6), rnd)

def pole(mb, AT, p0, p1, r=0.04):
  kit.tube(mb, AT, 'wood', [p0, p1], r, n=6, caps=True, col=(0.78, 0.66, 0.5), uscale=1.0)

# ------------------------------------------------------------------ bell tent
def bell(AT, root, mat):
  """bell tent as built: a 0.62 m vertical wall pegged at every seam (hem scalloped between pegs), a valance at the eave
  hoop, a straight cone to the cap; each of the 16 cloths sags between the guy points and creases at each guy; the door
  is a slit up the cone with both flaps rolled and tied back, so the lit inside shows (groundsheet, pole, bedrolls, kit)."""
  mb = kit.MB('town_camp_tent_a_geo'); r = random.Random(41)
  N = 32; Re, Ze, H = 2.05, 0.66, 2.95; R0 = Re - 0.01; rc, zc = 0.13, H
  door = (-math.pi / 2, 0.20)   # door at -Y (glTF +Z): the two cloths either side of the seam, a clean slit
  def ang(k): return 2 * math.pi * k / N
  def dang(a): return abs(math.atan2(math.sin(a - door[0]), math.cos(a - door[0])))
  # roof: straight cone eave -> cap; cloth sag between seams (odd verts), a crease (pulled out) at each guy seam near the eave
  NR = 8; roof = []
  for i in range(NR + 1):
    t = i / NR; rad = Re + (rc - Re) * t; z = Ze + (zc - Ze) * t
    ring = []
    for k in range(N):
      a = ang(k)
      if k % 2: sg = 0.07 * math.sin(math.pi * min(1.0, t * 1.15)) * (0.85 + 0.3 * vn(k, i, 1, 3))
      else: sg = -0.025 * max(0.0, 1 - t / 0.35)   # guy pulls the seam out at the eave: a crease
      nrm = Vector((math.cos(a) * (H - Ze), math.sin(a) * (H - Ze), Re - rc)).normalized()
      ring.append(Vector((rad * math.cos(a), rad * math.sin(a), z)) - nrm * sg)
    roof.append(ring)
  # door slit: the two cloths either side of -Y open from the hem to ~1.6 m
  def roof_skip(i, k):
    return dang(ang(k) + math.pi / N) < door[1] and i < 3   # the same two cloths open to 1.5 m: no hanging part-cloths
  shell(mb, AT, roof, seam_every=2, skip=roof_skip)
  # wall: vertical, hem pegged at each seam, scalloped (lifted 3 cm) between, a slight belly mid-height
  wall_rings = []
  for i, z in enumerate((0.0, Ze * 0.5, Ze)):
    ring = []
    for k in range(N):
      a = ang(k); rad = R0 + (Re - R0) * (z / Ze) - (0.02 if (k % 2 and i == 1) else 0.0)   # pulled in between the pegs (an outward belly read as a drum)
      zz = z + (0.03 if (k % 2 and i == 0) else 0.0)
      ring.append(Vector((rad * math.cos(a), rad * math.sin(a), zz)))
    wall_rings.append(ring)
  kd = [k for k in range(N) if dang(ang(k) + math.pi / N) < door[1]]
  start = (max(kd) + 1) % N; order = [(start + j) % N for j in range(N - len(kd) + 1)]
  shell(mb, AT, [[ring[k] for k in order] for ring in wall_rings], closed=False)
  # valance round the eave hoop: 14 cm skirt, scalloped
  vt = [Vector(((Re + 0.035) * math.cos(ang(k)), (Re + 0.035) * math.sin(ang(k)), Ze + 0.03)) for k in order]
  vb = [p + Vector((0, 0, -0.14 + (0.04 if kk % 2 else 0.0))) for p, kk in zip(vt, order)]
  shell(mb, AT, [vb, vt], closed=False, colfn=lambda p, s_, sm: mul3(canvas_col(p, s_), (0.85, 0.83, 0.78)))
  # door flaps rolled and tied back beside the opening: a canvas roll up each door edge, two ties each
  a0, a1 = ang(min(kd)), ang(max(kd) + 1)
  for aa, sgn in ((a0, -1), (a1, 1)):
    d = Vector((math.cos(aa), math.sin(aa), 0)); tang = Vector((-math.sin(aa), math.cos(aa), 0)) * sgn
    pts = []
    for z in (0.02, 0.35, Ze, 1.1, 1.5):
      rad = R0 + (Re - R0) * min(1.0, z / Ze) if z <= Ze else Re + (rc - Re) * (z - Ze) / (zc - Ze)
      pts.append(Vector((rad * math.cos(aa), rad * math.sin(aa), z)) + d * 0.07 + tang * 0.05)
    kit.tube(mb, AT, 'canvas', pts, 0.065, n=7, colfn=lambda p, n_: mul3(canvas_col(p), (0.93, 0.92, 0.9)), rfn=lambda i, n_: 0.065 - 0.025 * i / (n_ - 1))
    for z in (0.45, 1.15):
      q = pts[1].lerp(pts[2], 0.5) if z < 1 else pts[3]
      kit.tube(mb, AT, 'rope', [q + d * 0.07 + tang * 0.03, q + d * 0.08 - tang * 0.03, q - d * 0.02 - tang * 0.07], 0.009, n=3, caps=False, col=(0.7, 0.66, 0.58))
  # inside: groundsheet, two bedrolls and a kit bag in the door's view
  gs = [Vector(((R0 - 0.05) * math.cos(ang(k)), (R0 - 0.05) * math.sin(ang(k)), 0.004)) for k in range(0, N, 2)]
  for k in range(len(gs)):
    kit.face_uv(mb, AT, 'earth', [Vector((0, 0, 0.004)), gs[k], gs[(k + 1) % len(gs)]], Vector((0, 0, 1)), (0.78, 0.70, 0.60), r)   # trodden earth floor, dull (the straw cell read as a lime disc)
  for (x, y, yaw, cell, col) in ((-0.75, -0.55, 0.35, 'wool', (1.2, 1.1, 1.0)), (0.7, -0.6, -0.4, 'blanket', (1.0, 1.0, 1.0)), (-0.2, 0.9, 1.4, 'wool', (1.0, 0.95, 0.9))):
    M = Matrix.Rotation(yaw, 3, 'Z'); c = Vector((x, y, 0.004))
    kit.tube(mb, AT, cell, [c + M @ Vector((-0.4, 0, 0.11)), c + M @ Vector((0.4, 0, 0.11))], 0.11, n=7, col=col)
  kit.rblock(mb, AT, 'khaki', (0.25, -1.25, 0.16), (0.38, 0.26, 0.32), Matrix.Rotation(0.3, 3, 'Z'), (1.0, 1.0, 1.0), r, bevel=0.06, jitter=0.01, skip_bottom=True)
  # centre pole, cap (a hood over the apex ring) and finial
  pole(mb, AT, Vector((0, 0, 0.0)), Vector((0, 0, H + 0.22)), 0.045)
  hood = [[Vector(((rc + 0.04) * math.cos(ang(k)), (rc + 0.04) * math.sin(ang(k)), zc - 0.10)) for k in range(0, N, 2)],
          [Vector(((rc + 0.03) * math.cos(ang(k)), (rc + 0.03) * math.sin(ang(k)), zc + 0.08)) for k in range(0, N, 2)],
          [Vector((0.02 * math.cos(ang(k)), 0.02 * math.sin(ang(k)), zc + 0.17)) for k in range(0, N, 2)]]
  shell(mb, AT, hood, inner=False, colfn=lambda p, s, sm: mul3(canvas_col(p, s), (0.86, 0.85, 0.82)))
  kit.tube(mb, AT, 'wood', [Vector((0, 0, H + 0.17)), Vector((0, 0, H + 0.34))], 0.025, n=6, col=(0.6, 0.5, 0.38))
  # guy ropes from each seam at the eave to pegs on a 3.55 m ring (runners); a wall peg at the hem of each seam
  RG = 3.55
  for k in range(0, N, 2):
    a = ang(k)
    if dang(a) < door[1] + 0.05: continue
    e = Vector(((Re + 0.02) * math.cos(a), (Re + 0.02) * math.sin(a), Ze + 0.03)); d = Vector((math.cos(a), math.sin(a), 0))
    top = peg(mb, AT, d * RG, d, r, h=0.22)
    rope(mb, AT, e, top, sag=0.03, r=0.007, segs=5)   # smooth catenary: a 2-segment kink cast dark kinked shadow lines
    runner(mb, AT, e.lerp(top, 0.72), top - e, r)
    hp = d * (R0 + 0.06); peg(mb, AT, hp, d, r, h=0.10)
  tw = {'kind': 'prop', 'type': 'tent', 'style': 'army bell tent (canvas, single centre pole, 0.62 m wall, valance)', 'frame': 'glTF: Y up, metres; origin on the ground at the tent centre, door toward +Z',
        'footprint_m': [2 * RG + 0.1, 2 * RG + 0.1], 'canvas_diameter_m': 2 * R0, 'height_m': H + 0.34, 'sleeps': 8,
        'door': {'node': 'door', 'width_m': round(2 * R0 * math.sin(door[1]), 2), 'height_m': 1.5, 'note': 'flaps rolled and tied back'},
        'uses': [{'use': 'enter', 'from': 'use_enter'}], 'guy_ring_m': RG, 'cover': 'none: canvas stops no bullet'}
  kit.empty('door', root, (0, -R0, 0)); kit.empty('use_enter', root, (0, -R0 + 0.6, 0), (0, 0, math.pi))
  return mb, tw

# ------------------------------------------------------------------ marquee
def marquee(AT, root, mat):
  mb = kit.MB('town_camp_tent_b_geo'); r = random.Random(52)
  X, Y, WH, RH, RX = 3.6, 2.3, 1.85, 3.5, 1.75   # half length, half width, wall height (eave), ridge height, half ridge length
  # roof: four planes from the eave rectangle to the ridge (two hips + two long slopes), a slight sag in each bay
  def roof_pt(u, v, face):
    """face 0 front (-Y), 1 back (+Y): u along x in [-X, X], v 0 eave -> 1 ridge; face 2 left end (-X), 3 right end: u along y"""
    if face in (0, 1):
      s = -1 if face == 0 else 1; xr = u * (1 - v) + (max(-RX, min(RX, u))) * v
      p = Vector((xr, s * Y * (1 - v), WH + (RH - WH) * v))
    else:
      s = -1 if face == 2 else 1; p = Vector((s * (X * (1 - v) + RX * v), u * (1 - v), WH + (RH - WH) * v))
    amp = 0.03 + 0.08 * kit.fbm(u * 0.9 + face * 7, v * 1.3, 0.6, 71)   # sag from noise, no bays (evenly spaced waves read as corrugated sheet)
    sag = amp * math.sin(math.pi * v) ** 0.7 * min(1.0, abs(u - max(-RX, min(RX, u))) * 0 + 1.0) * (0.5 + 0.5 * kit.sstep(0.0, 0.5, min(abs(u - q) for q in (-3.6, -1.8, 0.0, 1.8, 3.6))))   # creased (less sag) at the wall-pole tops
    return p - Vector((0, 0, sag))
  for face in range(4):
    nu = 25 if face < 2 else 9; nv = 7
    us = [(-X + 2 * X * i / (nu - 1)) if face < 2 else (-Y + 2 * Y * i / (nu - 1)) for i in range(nu)]
    rings = [[roof_pt(u, j / nv, face) for u in us] for j in range(nv + 1)]
    rings = [ring[::-1] for ring in rings] if face in (2, 3) else rings   # outside out (0/2 were inside out: dark slopes)
    shell(mb, AT, rings, closed=False, seam_every=0, colfn=lambda p, s_, sm: clamp3(mul3(canvas_col(p, s_), (1.0, 0.93, 0.80) if s_ == 'out' else (1, 1, 1))))   # roof a touch warmer (read olive beside the walls from 50 m); no seam darkening: even dark lines every 0.6 m striped the roof
  # valance: a 0.28 m strip hanging from the eave all round, scalloped lower edge (darker trim band)
  corners = [Vector((-X, -Y, 0)), Vector((X, -Y, 0)), Vector((X, Y, 0)), Vector((-X, Y, 0))]
  for c in range(4):
    a, b = corners[c], corners[(c + 1) % 4]; L_ = (b - a).length; n = max(2, round(L_ / 0.45))
    m_ = (a + b) / 2; out = Vector((m_.x, m_.y, 0)).normalized() * 0.03   # outside the wall on every side
    topr = [a.lerp(b, i / n) + out + Vector((0, 0, WH + 0.02)) for i in range(n + 1)]
    botr = [p + Vector((0, 0, -0.26 + (0.0 if i % 2 == 0 else 0.07))) for i, p in enumerate(topr)]
    shell(mb, AT, [botr[::-1], topr[::-1]], closed=False, colfn=lambda p, s, sm: mul3(canvas_col(p, s), (0.8, 0.78, 0.74)))
  # walls: back + both ends down to the ground; the front long wall rolled up under the eave
  for c in (1, 2, 3):
    a, b = corners[c], corners[(c + 1) % 4]; L_ = (b - a).length; n = max(2, round(L_ / 0.6))
    n = 2 * max(1, round(L_ / 1.8)) * 2   # quarter-bay columns: the hem lifts between the wall-pole pegs (scalloped)
    def hz(i, z): return z + (0.032 * math.sin(math.pi * ((i / n * L_ / (L_ / (n / 2))) % 1.0)) if z == 0.0 else 0.0)
    rings = [[a.lerp(b, i / n) + Vector((0, 0, hz(i, z))) + (b - a).cross(Vector((0, 0, 1))).normalized() * (-0.03 * math.sin(math.pi * ((i * 2 / n) % 1.0)) if z > 0 and z < 1 else 0) for i in range(n + 1)][::-1] for z in (0.0, 0.9, WH)]
    shell(mb, AT, rings, closed=False)
  roll_y = -Y - 0.06
  rp = []   # the rolled wall: a soft roll that sags between its ties (a straight smooth tube read as plastic pipe)
  ties = (-X + 0.05, -2.4, -0.8, 0.8, 2.4, X - 0.05)
  for t0, t1 in zip(ties[:-1], ties[1:]):
    for f in (0.0, 0.25, 0.5, 0.75):
      x = t0 + (t1 - t0) * f; rp.append(Vector((x, roll_y - 0.012 * math.sin(math.pi * f), WH - 0.11 - 0.05 * math.sin(math.pi * f))))
  rp.append(Vector((ties[-1], roll_y, WH - 0.11)))
  kit.tube(mb, AT, 'canvas', rp, 0.07, n=7, rfn=lambda i, n_: 0.055 + 0.02 * ((i % 4) in (1, 2)) + 0.008 * math.sin(i * 2.3),
           colfn=lambda p, n_: mul3(canvas_col(p), (0.9, 0.88, 0.84)))
  for x in (-2.4, -0.8, 0.8, 2.4):   # roll ties
    kit.tube(mb, AT, 'rope', [Vector((x, roll_y + 0.03, WH - 0.01)), Vector((x, roll_y - 0.08, WH - 0.10)), Vector((x, roll_y + 0.02, WH - 0.19))], 0.008, n=3, caps=False)
  # poles: two ridge poles, a ridge pole between them, wall poles at the corners + every bay, guys from each wall pole
  for x in (-RX, RX): pole(mb, AT, Vector((x, 0, 0)), Vector((x, 0, RH + 0.18)), 0.055)
  kit.tube(mb, AT, 'wood', [Vector((x, 0, RH + 0.30)) for x in (-RX, RX)], 0.0, n=3, caps=False) if False else None
  wp = []
  for i in range(5): wp.append(Vector((-X + 2 * X * i / 4, -Y, 0))); wp.append(Vector((-X + 2 * X * i / 4, Y, 0)))
  wp += [Vector((-X, 0, 0)), Vector((X, 0, 0))]
  for p in wp:
    d = Vector((p.x / X if abs(abs(p.x) - X) < 1e-6 else 0, p.y / Y if abs(abs(p.y) - Y) < 1e-6 else 0, 0)).normalized()
    pp = p - d * 0.0 + d * 0.06
    pole(mb, AT, pp, pp + Vector((0, 0, WH + 0.12)), 0.03)
    top = pp + Vector((0, 0, WH + 0.10)) + d * 0.02; pg = pp + d * 1.9
    pk = peg(mb, AT, pg, d, r)
    rope(mb, AT, top, pk, sag=0.03, segs=5); runner(mb, AT, top.lerp(pk, 0.75), pk - top, r)
  # inside: groundsheet, trestle table + two benches (the mess), seen through the rolled-up front
  kit.quad_grid(mb, AT, 'canvas', [Vector((-X + 0.05, -Y + 0.05, 0.004)), Vector((X - 0.05, -Y + 0.05, 0.004)), Vector((X - 0.05, Y - 0.05, 0.004)), Vector((-X + 0.05, Y - 0.05, 0.004))], Vector((0, 0, 1)), (0.95, 0.80, 0.60), r, step=0.9)   # canvas groundsheet, warm and light (the earth floor read as a dark slab), finer grid (read as a black void) (the canvas floor read as blue-teal glass in shade)
  def blk(c, s, col=(1.0, 0.82, 0.62), cell='wood'):   # warm deal (0.85/0.78/0.66 read cold blue-grey in the shade)
    c = Vector(c); hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    kit.box_faces(mb, AT, cell, [c + Vector((sx * hx, sy * hy, sz * hz)) for sz in (-1, 1) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))], col, r)
  blk((0, 0.1, 0.74), (3.0, 0.85, 0.035), (1.0, 0.92, 0.80), 'khaki')    # table top with a cloth
  for x in (-1.2, 1.2):
    for y in (-0.25, 0.45): blk((x, y, 0.36), (0.05, 0.05, 0.72))
  for y in (-0.62, 0.82):
    blk((0, y, 0.44), (2.8, 0.26, 0.03))
    for x in (-1.2, 1.2): blk((x, y, 0.21), (0.04, 0.2, 0.42))
  tw = {'kind': 'prop', 'type': 'tent', 'style': "officers' mess marquee (canvas, two ridge poles, hipped ends, valance)", 'frame': 'glTF: Y up, metres; origin on the ground at the tent centre, open long side toward +Z',
        'footprint_m': [2 * X + 4.0, 2 * Y + 4.0], 'canvas_m': [2 * X, 2 * Y], 'height_m': RH + 0.18, 'wall_m': WH,
        'door': {'node': 'door', 'note': 'the front (+Z) wall is rolled up under the eave: walk in anywhere along it between the wall poles', 'clear_height_m': WH - 0.25},
        'uses': [{'use': 'enter', 'from': 'use_enter'}, {'use': 'sit', 'what': 'benches either side of the mess table'}], 'cover': 'none: canvas stops no bullet'}
  kit.empty('door', root, (0, -Y, 0)); kit.empty('use_enter', root, (0.9, -Y + 0.4, 0), (0, 0, math.pi))
  return mb, tw

def build(which, AT, out):
  bpy.ops.wm.read_factory_settings(use_empty=True)
  mat = kit.atlas_material(AT, rough=0.95); wid = {'a': 'town_camp_tent_a', 'b': 'town_camp_tent_b'}[which]
  root = kit.empty(wid, size=0.5)
  mb, tw = (bell if which == 'a' else marquee)(AT, root, mat)
  ob = kit.to_blender(mb, mat, root, sharp_deg=55)
  n = kit.tris_of(root); tw['tris'] = n; root['tw'] = json.dumps(tw)
  zs = [v.co.z for v in ob.data.vertices]; assert abs(min(zs)) < 1e-4, ('TENT_GROUND', min(zs))
  assert 1500 <= n <= 5200, ('TENT_BUDGET', wid, n)
  kit.export(root, os.path.join(out, wid + '_raw.glb'))
  json.dump({'id': wid, 'tris': n, 'tw': tw}, open(os.path.join(out, wid + '_build.json'), 'w'), indent=1)
  print('BUILD', wid, n)

if __name__ == '__main__':
  A = sys.argv[1:]; AT = kit.Atlas(A[0]); out = A[1]; os.makedirs(out, exist_ok=True)
  for w in A[2:] or ['a', 'b']: build(w, AT, out)

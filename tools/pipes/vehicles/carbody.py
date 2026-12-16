# Panelled car body (shared tool, 13 Dec). exec'd inside forms.py globals (like detail_kit.py), then:
#   body, side_y, top_z, half_prof = carbody(F, paint, ztop, zbot, hwid, zb_, xb, xn)
# Why: the one-loft hatchback plateaued at CPU field z ~-5.5 while a real scanned car scores -2.0 in the same shot.
# Real pressed bodies read real from their FEATURE LINES and PANEL BREAKS, not from the overall silhouette:
#   - a crisp shoulder line (two highlights: the flat upper side catches the sky, the lower side goes dark)
#   - a lower door sculpt: a concave band under a character line rising toward the tail
#   - wheel-arch flares (the side pushed out round each arch, a lip at the opening)
#   - a tucked sill (rocker) below the door bottom
#   - bonnet with two raised domes and a lower centre valley; crowned roof with a small edge radius
#   - shut lines that are real gaps through the skin: bonnet (along the fender tops and across the nose), tailgate
#     (round the hatch), fuel flap. Doors keep their own cut_panel gaps (vehicles thread), so the door band
#     (x DOOR_X0..DOOR_X1, sill..belt) stays one continuous skin.
# Contract with forms.hatchback (vehicles thread, 13 Dec): one object 'body' in paint; hollow 14 mm skin (solidify
# offset -1, inside the outer surface); side_y(x, z, lift) / top_z(x, y, lift) are exact on the section; the wheel arch
# cylinders are cut later by hatchback (R + arch_gap): every feature here only pushes OUT in y near the arch, never
# into the arch cylinder; nothing added within 2 cm of it.
# Spec keys (all optional, fit.body_*): body_shoulder (crease step m, 0.012), body_sculpt (door sculpt depth, 0.007),
# body_flare (arch flare m, 0.022), body_dome (bonnet dome height, 0.012), body_sill (rocker tuck, 0.018),
# body_shut (shut gap m, 0.004), body_stations (90), body_grooves (0: for bodies whose form cuts no opening panels)
import math as _cm
from mathutils import Vector as _CV


def carbody(F, paint, ztop, zbot, hwid, zb_, xb, xn, R=None, wb=None):
  R = R or F.get('wheel_r', 0.31); wb = wb or F.get('wheelbase_m', 2.55)
  W2 = W_ / 2; xr, xf = -wb / 2 - 0.05, wb / 2 - 0.05; arch_r = R + (float(F.get('arch_gap_tight', 0.065)) if int(F.get('arch_tight', 1)) else float(F.get('arch_gap', 0.09))); zac = R + 0.01
  SH = float(F.get('body_shoulder', 0.012)); SC = float(F.get('body_sculpt', 0.007)); FL = float(F.get('body_flare', 0.022))
  # Duet b3 car realism round 3 (16 Dec), 0 = old: shoulder_line, a crease along the doors that catches a line of light
  # (the 12 mm step and 7 mm sculpt vanished under the clear coat: the side read as one slab); arch_tight, arches 6.5 cm
  # over the tyre (was 9) with a stronger flare, the lower, filled-out look of a real car (motion check: bump and lock)
  if int(F.get('shoulder_line', 1)): SH = max(SH, 0.022); SC = max(SC, 0.013)
  if int(F.get('arch_tight', 1)): FL = max(FL, 0.032)
  DM = float(F.get('body_dome', 0.012)) * (0.0 if int(F.get('bonnet_clean', 1)) else 1.0); SL = float(F.get('body_sill', 0.018)); GAP = float(F.get('body_shut', 0.004))
  s0 = F.get('screen_base_x', 0.95); hx = F.get('hatch_x', -1.45)
  FAIR = int(F.get('body_fair', 1))   # Duet b3 car realism: 0 = the old (unfaired) body
  # bonnet_clean (Duet b3 car realism round 2, 16 Dec): under a sharp clear coat the bonnet's two 12 mm domes and centre
  # valley mirrored the sky and softboxes as lumps and a dent (crumpled metal). One clean crown, no domes (0 = the old domes)

  def smooth(e): e = max(0.0, min(1.0, e)); return e * e * (3 - 2 * e)

  def flare(x, z):
    """outward push of the side round each wheel arch: full at the opening, gone 17 cm out.
    15 Dec (b2): the flare used to drop to zero just inside arch_r + 5 mm and roll a 1 cm lip in at the edge. On the
    4-5 cm loft grid that left every face straddling the cut sloping inward, so the exact arch cut showed a stair of
    dark slopes round each arch (the 'jagged smears'). Now the push holds at full strength inside the opening, which the
    arch cylinder removes, so the skin meets the cut flat and flared; the lip is a separate rolled band (hatchback)."""
    f = 0.0
    for xa in (xr, xf):
      d = _cm.hypot(x - xa, z - zac); e = max(0.0, (d - arch_r) / 0.17)
      if e < 1: f = max(f, FL * (1 - smooth(e)))
    return f

  def zchar(x):   # lower character line: rises 6 cm from nose to tail
    return 0.52 + 0.06 * (xn - x) / (xn - xb)

  _PC = {}

  def half_prof(x):
    """half section, bottom centre -> roof centre, as (y, z). Index list kept in _PC[(x,'idx')]"""
    k_ = round(x, 4)
    if k_ in _PC: return _PC[k_]
    # 15 Dec (b2): on the bonnet (shoulder capped just under the top) the greenhouse leg used to run DOWN 9 mm from the
    # shoulder crease to the fender-top edge, and on a narrowed nose section (rounded plan corners) the edge sat OUTSIDE
    # the crease: two folds tighter than the 14 mm skin, whose inner skin crossed itself and broke the door cuts. The
    # shoulder now stays 6.5 cm under the top (the leg rises) and the fender-top edge stays 5 cm inside the crease.
    t_, b_, hw = ztop(x), zbot(x), hwid(x); zsh = max(b_ + 0.2, min(zb_(x), t_ - float(F.get('body_shoulder_drop', 0.065))))
    g = max(0.0, min(1.0, (t_ - zsh - 0.04) / 0.25))
    ye = min(hw * (F.get('roof_w0', 0.9) - F.get('roof_wg', 0.18) * g), hw * 0.985 - SH - 0.05); ze = t_ - 0.012 - 0.05 * g
    P = [(hw * 0.88 * j / 4, b_) for j in range(5)]                                   # floor pan
    zsill = b_ + 0.09
    for j in (1, 2, 3, 4):                                                             # tucked rocker, rounded
      a = _cm.pi / 2 * j / 4; P.append((hw * 0.88 + (hw * 0.97 - SL - hw * 0.88) * _cm.sin(a), b_ + (zsill - b_) * (1 - _cm.cos(a))))
    P.append((hw * 0.985 - SL * 0.3, zsill + 0.012))                                  # sill step out to the door bottom
    zc = min(zchar(x), zsh - 0.12)
    for j in range(1, 7):                                                              # lower door: slight bulge up to the character line
      u = j / 6; P.append((hw * (0.985 + 0.015 * u) + 0.008 * _cm.sin(_cm.pi * u), zsill + 0.012 + (zc - zsill - 0.012) * u))
    P.append((hw * 1.0 + 0.001, zc + 0.012)); P.append((hw * 1.0 - 0.001, zc + 0.03))  # character line (radius >= skin: a tighter fold makes the 14 mm inner skin cross itself and the exact booleans fail)
    for j in range(1, 7):                                                              # sculpt band: concave, then back out to the shoulder
      u = j / 7; P.append((hw * (1.0 - 0.004 * u) - SC * _cm.sin(_cm.pi * u), zc + 0.03 + (zsh - 0.04 - zc - 0.03) * u))
    P.append((hw * 0.999, zsh - 0.022)); P.append((hw * 1.0 + 0.001, zsh - 0.006))      # shoulder: lower edge
    P.append((hw * 1.0 - SH * 0.5, zsh + 0.008)); P.append((hw * 0.985 - SH, zsh + 0.022))   # shoulder crease: flat top steps in (spread over ~3 cm, see character line)
    for j in range(1, 7):                                                              # greenhouse / bonnet side, straight lean-in
      u = j / 6; P.append((hw * 0.985 - SH + (ye + 0.03 - hw * 0.985 + SH) * u + 0.005 * _cm.sin(_cm.pi * u), zsh + 0.022 + (ze - 0.02 - zsh - 0.022) * u))
    for j in (1, 2, 3):                                                                # roof / fender-top edge radius
      a = _cm.pi / 2 * j / 3; P.append((ye + 0.03 * _cm.cos(a), ze - 0.02 + 0.026 * _cm.sin(a)))
    i_edge = len(P) - 1
    bon = 1.0 if x > s0 + 0.04 else 0.0                                                # bonnet: two domes and a valley
    if FAIR:   # 15 Dec (Duet b3 car realism): the domes switched on in one station behind the scuttle (a step across the
      # bonnet) and kept full height where the plan narrows to the nose cap, so two narrow humps and a dent read as crumpled
      # metal. Ramp them in over 15 cm and fade them out as the half width falls below 92 % of the body's
      bon = smooth((x - s0 - 0.02) / 0.15) * smooth((hw / W2 - 0.78) / 0.14)
    for j in range(1, 9):
      u = j / 8; yy = ye * (1 - u); crown = (t_ - ze - 0.006) * (1 - (1 - u) ** 2)
      dome = DM * bon * (_cm.exp(-((yy - ye * 0.5) / (ye * 0.22)) ** 2) - 0.35 * _cm.exp(-(yy / (ye * 0.15)) ** 2))
      P.append((yy, ze + 0.006 + crown + dome))
    # arch flares: the side (sill step .. shoulder crease) pushed out round the arches
    P = [(y + (flare(x, z) if 8 <= i <= i_edge - 9 else 0.0), z) for i, (y, z) in enumerate(P)]
    _PC[k_] = P; _PC[(k_, 'edge')] = i_edge; return P

  def side_y(x, z, lift=0.006):
    P = half_prof(x); ie = _PC[(round(x, 4), 'edge')]; S = P[5:ie + 1]
    for (y0, z0), (y1, z1) in zip(S, S[1:]):
      if z0 <= z <= z1 and z1 > z0: return y0 + (y1 - y0) * (z - z0) / (z1 - z0) + lift
    return (S[-1][0] if z > S[-1][1] else S[0][0]) + lift

  def top_z(x, y, lift=0.008):
    P = half_prof(x); y = abs(y); jm = max(range(len(P)), key=lambda j: P[j][0])
    for j in range(len(P) - 1, jm, -1):
      (y0, z0), (y1, z1) = P[j], P[j - 1]
      if y0 <= y <= y1: return z0 + (z1 - z0) * (y - y0) / max(1e-6, y1 - y0) + lift
    return P[jm][1] + lift

  # 15 Dec (b2): pure cosine spacing put the last stations 1-5 mm apart. Where the plan rounds the nose, the rings there
  # converge on the bonnet's centre line into near-degenerate faces, and the even-offset skin shot single vertices 40 cm
  # out of the body (the door cuts then grabbed the whole car). body_station_mix blends cosine with even spacing (1 = old).
  NS = int(F.get('body_stations', 90)); L = xn - xb; secs = []; MX = float(F.get('body_station_mix', 1.0))
  for i in range(NS):
    u = i / (NS - 1); x = xb + 0.01 + (L - 0.02) * (MX * (1 - _cm.cos(_cm.pi * u)) / 2 + (1 - MX) * u); P = half_prof(x)
    secs.append([(x, y_, z_) for y_, z_ in P] + [(x, -y_, z_) for y_, z_ in reversed(P[1:-1])])
  if FAIR:   # 15 Dec (Duet b3 car realism): fair the loft along its length. Each station is built on its own, so where the plan
    # rounds into the nose (and the shoulder, fender-top edge and roof edge are re-placed per station) the panels rippled
    # from one station to the next: a lumpy, crumpled read under sky reflections. Smooth every profile line along x
    # (Taubin lambda/mu, x kept, y/z interpolated at the station's own x, so uneven spacing is fine). Lines run along the
    # car, so the section's feature lines (shoulder, character line, sill) stay crisp; the two end stations stay put.
    lam, mu = 0.5, -0.53; n_ = len(secs); m_ = len(secs[0])
    for it_ in range(2 * int(F.get('body_fair_iters', 16))):
      f_ = lam if it_ % 2 == 0 else mu; new_ = [list(r_) for r_ in secs]
      for i in range(2, n_ - 2):
        xa_, xb_, xc_ = secs[i - 1][0][0], secs[i][0][0], secs[i + 1][0][0]; t_ = (xb_ - xa_) / max(1e-6, xc_ - xa_)
        for k in range(m_):
          pa, pb, pc = secs[i - 1][k], secs[i][k], secs[i + 1][k]
          ty, tz = pa[1] + (pc[1] - pa[1]) * t_, pa[2] + (pc[2] - pa[2]) * t_
          new_[i][k] = (pb[0], pb[1] + f_ * (ty - pb[1]), pb[2] + f_ * (tz - pb[2]))
      secs = new_
  body = _loft(secs, paint, 'body')
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = float(F.get('skin_m', 0.014)); md.offset = -1; md.use_even_offset = True
  bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')

  if int(F.get('body_grooves', 0)):   # off by default: hatchback() already cuts bonnet, tailgate and fuel flap as opening panels (real gaps)
    # shut lines: thin vertical walls along a path, cut through the skin (exact boolean): a real dark gap
    import bmesh as _cbm
    walls = _cbm.new()

    def wall(pts, h0, h1, axis):
      """pts [(x,y,z)] along the surface; the wall spans z (axis 'z') or the outward normal (axis 'y' / 'x')"""
      vs = []
      for i, p in enumerate(pts):
        a = _CV(pts[min(i + 1, len(pts) - 1)]) - _CV(pts[max(i - 1, 0)]); a.normalize()
        if axis == 'z': n_ = _CV((0, 0, 1)); side = a.cross(n_).normalized() * GAP / 2
        else: n_ = _CV((0, _cm.copysign(1, p[1]), 0)) if axis == 'y' else _CV((-1 if p[0] < 0 else 1, 0, 0)); side = a.cross(n_).normalized() * GAP / 2
        c = _CV(p); vs.append([walls.verts.new(c + side + n_ * h0), walls.verts.new(c - side + n_ * h0), walls.verts.new(c - side + n_ * h1), walls.verts.new(c + side + n_ * h1)])
      for r0, r1 in zip(vs, vs[1:]):
        for k in range(4): walls.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
      walls.faces.new(vs[0][::-1]); walls.faces.new(vs[-1])

    # bonnet: along each fender top (on the top surface, 78 % out) from the screen base to the nose, then across
    xs = [s0 + 0.03 + (xn - 0.1 - s0 - 0.03) * i / 24 for i in range(25)]
    for sg in (-1, 1):
      wall([(x, sg * half_prof(x)[_PC[(round(x, 4), 'edge')]][0] * 0.8, top_z(x, half_prof(x)[_PC[(round(x, 4), 'edge')]][0] * 0.8, 0)) for x in xs], -0.04, 0.04, 'z')
    xe = xn - 0.1; ye_ = half_prof(xe)[_PC[(round(xe, 4), 'edge')]][0] * 0.8
    wall([(xe, -ye_ + 2 * ye_ * j / 16, top_z(xe, -ye_ + 2 * ye_ * j / 16, 0)) for j in range(17)], -0.04, 0.04, 'z')
    xs0 = s0 + 0.03; ys0 = half_prof(xs0)[_PC[(round(xs0, 4), 'edge')]][0] * 0.8   # rear bonnet edge under the scuttle
    wall([(xs0, -ys0 + 2 * ys0 * j / 16, top_z(xs0, -ys0 + 2 * ys0 * j / 16, 0)) for j in range(17)], -0.04, 0.04, 'z')
    # tailgate: down each side of the hatch (rear face, 0.3 m in from the side) and across at the bumper line
    zt0 = 0.55; zt1 = ztop(xb + 0.02) - 0.02; yt = W2 - 0.3
    for sg in (-1, 1):
      pts = []
      for j in range(13):
        z = zt0 + (zt1 - zt0) * j / 12; x = xb - 0.3
        h = _bvh_x(body, (xb - 0.5, sg * yt, z), (1, 0, 0))
        pts.append(h if h else (xb + 0.05, sg * yt, z))
      wall(pts, -0.05, 0.05, 'x')
    pts = []
    for j in range(17):
      y = -yt + 2 * yt * j / 16; h = _bvh_x(body, (xb - 0.5, y, zt0), (1, 0, 0)); pts.append(h if h else (xb + 0.05, y, zt0))
    wall(pts, -0.05, 0.05, 'x')
    # tailgate top: across the roof just aft of the hatch hinge line
    xh = hx + 0.06; yh = half_prof(xh)[_PC[(round(xh, 4), 'edge')]][0] * 0.82
    wall([(xh, -yh + 2 * yh * j / 16, top_z(xh, -yh + 2 * yh * j / 16, 0)) for j in range(17)], -0.04, 0.04, 'z')
    for sg in (-1, 1):   # hatch sides on the roof-to-rear corner, joining the top line to the side lines
      pts = []
      for j in range(9):
        x = xh - (xh - (xb + 0.15)) * j / 8; y = sg * min(yh, yt + (yh - yt) * (1 - j / 8)); pts.append((x, y, top_z(x, y, 0)))
      wall(pts, -0.04, 0.04, 'z')
    me_ = bpy.data.meshes.new('shut_walls'); walls.to_mesh(me_); walls.free(); co = bpy.data.objects.new('shut_walls', me_); bpy.context.collection.objects.link(co)
    nv = len(body.data.vertices); _cut(body, co)
    print('CARBODY grooves', nv, '->', len(body.data.vertices))
  print('CARBODY', NS, 'stations', len(body.data.polygons), 'faces')
  return body, side_y, top_z, half_prof


def _bvh_x(o, org, d):
  from mathutils.bvhtree import BVHTree as _B
  bv = _B.FromObject(o, bpy.context.evaluated_depsgraph_get()); h = bv.ray_cast(_CV(org), _CV(d), 3.0)
  return tuple(o.matrix_world @ h[0]) if h[0] is not None else None

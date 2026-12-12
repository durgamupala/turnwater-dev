# Era II tools (first farmers). Exec'd by devices/make.py with the other recipes_*.py (one namespace: _e2_ prefix).

# ======================================================================== antler hoe
def antler_hoe():
  # red-deer antler hoe (mattock) for breaking and weeding plots: a 240 mm length of antler beam, gently curved, a
  # 30 mm shaft hole bored through it 45 mm from the burr end, the far end ground to a broad chisel edge (38 mm wide,
  # bevel ground from the top); a straight ash handle 1.05 m, 30 mm thick, wedged through the hole so the blade stands
  # at right angles to it. Laid on the ground: handle along x, blade flat beside it.
  global KIND; parts = []; zc = 0.022; L_h = 1.05; rh = 0.015; Z = Vector((0, 0, 1))
  hx = 0.0   # handle passes through the antler at x = 0 (its head end), handle runs toward +x
  # handle: slightly swelling grip near the butt, a little proud (40 mm) beyond the antler on the head side
  rows = []
  for j in range(41):
    t = j / 40; x = -0.04 + (L_h + 0.04) * t; r_ = rh * (1.0 + 0.04 * math.sin(t * 23) * (1 - t)) * (0.94 if t > 0.92 else 1.0)
    rows.append(sec_ring(Vector((x, 0.0015 * math.sin(math.pi * t), zc)), Vector((0, 1, 0)), Z, r_, r_, 2.0, 20))
  parts.append(mesh_obj(ID + '_handle', bm_loft(rows), _e1_wood(), grain=0))
  # antler beam: from the burr end (y = +0.045 behind the handle) out to the blade (-y), curving gently, oval section
  brows = []; nb = 36; y0, y1 = 0.045, -0.195
  for j in range(nb + 1):
    u = j / nb; y = y0 + (y1 - y0) * u; cx = 0.012 * math.sin(math.pi * u) - 0.006 * u
    a_ = 0.024 - 0.004 * u; b_ = 0.020 - 0.002 * u   # half widths: across (x) and up (z)
    if u > 0.78:   # chisel: the underside ground away to a broad edge, flaring to 38 mm wide
      e = (u - 0.78) / 0.22; a_ = a_ + (0.019 - a_) * e; b_ = max(0.0009, b_ * (1 - e) ** 1.4)
    zc_ = zc - 0.020 + b_   # underside stays flat on the ground all along (it rests on its beam, edge down)
    ring = []
    for k in range(24):
      th = 2 * math.pi * k / 24; ct, st = math.cos(th), math.sin(th)
      bump = 1 + 0.035 * math.sin(k * 2.3 + j * 0.9) * (1 if u < 0.78 else 0.2)   # antler's pearled surface
      zz = st * b_ * (bump if u <= 0.78 else 1.0)   # chisel: ground down from the top to a broad edge
      ring.append(Vector((hx + cx + ct * a_ * bump, y, zc_ + zz)))
    brows.append(ring)
  bm_ = bm_loft(brows); ant = mesh_obj(ID + '_antler', bm_, mat_once('antler', lambda: flat_mat('worn red-deer antler', (0.36, 0.28, 0.19), rough=0.55, spec=0.3)))
  parts.append(ant)
  # burr: the rough rosette at the antler's base end
  bu = bm_lathe([(0, 0), (0.021, 0), (0.0235, 0.004), (0.022, 0.009), (0, 0.010)], 24, rfun=lambda t, z, r: r * (1 + 0.07 * math.sin(t * 19)))
  for v in bu.verts: v.co = Vector((hx + v.co.x, y0 + 0.002 + v.co.z * 0.6, zc + 0.006 + v.co.y))   # its rim stays above the beam's underside
  parts.append(mesh_obj(ID + '_burr', bu, mat_once('antlerburr', lambda: flat_mat('antler burr', (0.26, 0.20, 0.14), rough=0.7, spec=0.25))))
  # wooden wedge driven in beside the handle on the top of the hole
  parts.append(mesh_obj(ID + '_wedge', bm_box(0.010, 0.006, 0.020, (hx + 0.006, 0.012, zc + 0.012), bevel=0.001), _e1_wood()))
  parts = [weld(parts)]   # handle wedged through the antler: one rigid tool
  # lay it down: the antler (radius ~22 mm) props the head; tilt about y so the butt end rests on the ground too
  tilt = math.asin(((zc - rh * 0.94) - (zc - 0.020)) / L_h)   # butt underside down to the antler's underside
  M = Matrix.Rotation(tilt, 4, 'Y')   # +x end comes down
  for o in parts: o.data.transform(M)
  lo = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
  for o in parts: o.data.transform(Matrix.Translation((0, 0, -lo)))
  T = Matrix.Translation((0, 0, -lo)) @ M; P = lambda q: T @ Vector(q); D = lambda q: (T.to_3x3() @ Vector(q)).normalized()
  finish_static(parts); info['parts'] += ['ash handle', 'antler blade', 'wedge']
  tool_point('hold', tuple(P((0.82, 0, zc))), 'hold', grip_axis=list(D((1, 0, 0))), grip='power')
  tool_point('hold_front', tuple(P((0.45, 0, zc))), 'hold', grip_axis=list(D((1, 0, 0))), grip='power')
  # edge: the chisel end, across x; 'dig' = 5 mm back from the edge the blade is thin one way, broad the other
  tip = (hx - 0.006, y1 + 0.0005, zc - 0.020 + 0.0009)
  tool_point('dig', tuple(P(tip)), 'dig', tip=list(P(tip)), dir=list(D((0, -1, 0))), max_mm=44)
  tool_point('weed', tuple(P(tip)), 'scrape')
  KIND = 'tool'; era_meta(era='II', type='hoe', stable_margin_m=0.005, mass_kg=1.1, front=[0, -1], rest='ground', note='breaks and weeds the first field plots')
R_['antler_hoe'] = antler_hoe

# ======================================================================== ard (scratch plough)
def _e2_oak(): return mat_once('ardoak', lambda: scan_mat('adzed oak', 'rough_wood', '1k', rough_min=0.6, sat=0.6, target=(0.20, 0.15, 0.10), spec=0.25))
def ard_plough():
  # crook ard of the first ox-farmers: an oak beam 2.7 m, round 64 mm, rising forward at ~22 deg to the yoke; its rear
  # end passes through a mortise in the sole-and-stilt piece (one bent oak: a sole 0.65 m that runs in the furrow and
  # ends in a pointed share, and a stilt rising back to the ploughman's hand) and is locked with a wedge; a hardwood
  # pin through the beam's front end takes the yoke strap. It scratches, it does not turn the soil.
  # Built in the WORK pose (x forward, z up, ground z = 0, share point 8 cm deep), then laid on its side to rest.
  global KIND; parts = []; Y = Vector((0, 1, 0)); R = 0.045   # beam radius (real ard beams 8-12 cm); the sole's half width matches it so it lies on sole + beam
  tip = Vector((0.36, 0, -0.08)); heel = Vector((-0.42, 0, -0.025))
  # sole + share: deep rectangular section at the heel tapering to the point, underside straight
  srows = []; ns = 24
  for j in range(ns + 1):
    u = j / ns; c = heel.lerp(tip, u); hgt = 0.12 * (1 - u ** 1.6) + 0.006; wid = R * (1 - 0.86 * u ** 1.8)
    srows.append(sec_ring(c + Vector((0, 0, hgt / 2 - 0.004)), Y, Vector((0, 0, 1)), wid, hgt / 2, 3.2, 20))
  parts.append(mesh_obj(ID + '_sole', bm_loft(srows), _e2_oak()))
  # stilt: grows out of the heel, rises back to a turned knob at hand height
  s0 = Vector((-0.36, 0, 0.04)); s1 = Vector((-0.92, 0, 0.92)); pts = [s0.lerp(s1, t) + Vector((0, 0, 0.04 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 18)]
  parts.append(mesh_obj(ID + '_stilt', _k1_rod(pts, [0.042 - 0.022 * t ** 0.7 for t in np.linspace(0, 1, 18)], 16), _e2_oak()))
  kn = [s1 + (s1 - s0).normalized() * (k * 0.012) for k in range(-2, 9)]
  parts.append(mesh_obj(ID + '_knob', _k1_rod(kn, [0.020, 0.024, 0.028, 0.032, 0.033, 0.033, 0.032, 0.030, 0.026, 0.019, 0.008], 16), _e2_oak()))
  # beam: through the stilt/sole joint, rising forward at 22 deg with a gentle sag, hitch pin near the front end
  b0 = Vector((-0.40, 0, 0.06)); ang = math.radians(22); Lb = 2.70
  bp = [b0 + Vector((math.cos(ang), 0, math.sin(ang))) * (Lb * t) + Vector((0, 0, -0.05 * math.sin(math.pi * t))) for t in np.linspace(0, 1, 30)]
  parts.append(mesh_obj(ID + '_beam', _k1_rod(bp, [R * (1 - 0.18 * t) for t in np.linspace(0, 1, 30)], 18), _e2_oak()))
  hitch = bp[-3]; Rh = R * (1 - 0.18 * 27 / 29)
  pin = _k1_rod([hitch + Y * (-Rh * 0.95), hitch + Y * (Rh * 0.95)], [0.013, 0.013], 12)
  parts.append(mesh_obj(ID + '_pin', pin, mat_once('ardpin', lambda: flat_mat('yew pin', (0.26, 0.15, 0.08), rough=0.5, spec=0.3))))
  # wedge locking the beam in the mortise (driven in from above, behind the beam)
  wd = bm_box(0.026, 2 * R * 0.8, 0.06, (-0.47, 0, 0.12), bevel=0.003)
  parts.append(mesh_obj(ID + '_wedge', wd, _e2_oak()))
  parts = [weld(parts)]
  # rest: laid on its side (plane x-z becomes the ground plane): it lies on the sole's flank and the beam
  lay = Matrix.Rotation(math.radians(90), 4, 'X')
  for o in parts: o.data.transform(lay)
  lo = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
  for o in parts: o.data.transform(Matrix.Translation((0, 0, -lo)))
  T = Matrix.Translation((0, 0, -lo)) @ lay; P = lambda q: tuple(T @ Vector(q)); D = lambda q: list((T.to_3x3() @ Vector(q)).normalized())
  finish_static(parts); info['parts'] += ['oak beam', 'sole with share', 'stilt', 'wedge', 'yoke pin']
  work = T.inverted()   # rest -> work pose (rigid): the use check stands it up and pulls it
  hand = s0.lerp(s1, 0.86) + Vector((0, 0, 0.04 * math.sin(math.pi * 0.86)))   # the hand closes round the stilt's neck under the knob (knob 64 mm: a stop, too thick to hold)
  tool_point('hold', P(hand), 'hold', grip_axis=D(s1 - s0), grip='power')
  tool_point('dig', P(tip), 'dig', tip=list(P(tip)), dir=D(tip - heel), max_mm=40)
  tool_point('plough', P(tip), 'plough', tip=list(P(tip)), hitch=list(P(hitch + Y * (Rh * 0.95))), handle=list(P(hand)), work=[list(r) for r in work])
  KIND = 'tool'; era_meta(era='II', type='plough', stable_margin_m=0.01, mass_kg=14.0, rest='ground', note='scratch plough pulled by a pair of oxen or two people; breaks the first fields')
R_['ard_plough'] = ard_plough

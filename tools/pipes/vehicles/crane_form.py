# era VII all-terrain mobile crane (17 Dec, owner: "build one crane ... use latest car pipeline"). Built the way the
# hatchback got to the photo bar: clear-coated paint (tw_coat), a hollow cab you see into through clear glass (seat,
# wheel, dash), real tyre size with a loaded contact patch (tyre_seat), dark shut gaps, many small real parts (steps,
# handrails, lamps, beacons, mirrors, sheaves, hook block, outrigger pads). Original design, no brand, no lettering.
# Exec'd into the forms namespace (forms.py), like motorcar_form.py.

def mobilecrane():
  """era VII three-axle all-terrain mobile crane, parked for the road: a low carrier on six big tyres, the driver's cab
  forward on the left, the slewing upper behind on a turntable (operator's cab, counterweight, hoist winch), the
  telescopic box boom stowed level over the front right on a boom rest, hook block tied to the front bumper, four
  outrigger beams with jack legs and pads stowed in their boxes"""
  W_ = F.get('body_w', 2.55); R = F.get('wheel_r', 0.65); tr = F.get('track_m', 2.1); tyw = F.get('tyre_w', 0.42); xn, xb = L_ / 2, -L_ / 2
  axles = F.get('axles_x', [3.0, 1.35, -2.75]); steer_n = int(F.get('steer_axles', 2))
  paint = _mat('crane_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.62, 0.42, 0.03))), contrast=0.0, rough=float(F.get('paint_base_rough', 0.32)), smooth=True, spec=0.35)
  M[paint]['tw_coat'] = 1.0   # one sharp clear coat over a low-sheen base (hatchback paint_coat, 16 Dec)
  white = _mat('crane_white', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint2', (0.6, 0.6, 0.58))), contrast=0.0, rough=0.32, smooth=True, spec=0.35)
  M[white]['tw_coat'] = 1.0
  grey = _mat('chassis_grey', None, 'metal_plate', 3.0, target=(0.07, 0.072, 0.075), contrast=0.35, rough=0.55)
  cwt = _mat('counterweight', None, 'metal_plate', 3.0, target=(0.16, 0.16, 0.16), contrast=0.4, rough=0.6)
  black = _mat('black_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.03), contrast=0.3, rough=0.6)
  rubber = tread_rubber('tyre_tread') if 'tread_rubber' in globals() else _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  rim = _mat('rim_steel', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.1, rough=0.35, smooth=True)
  chrome = _mat('rod_chrome', None, 'metal_plate', 3.0, metal=1.0, target=(0.6, 0.6, 0.6), contrast=0.05, rough=0.15, smooth=True)
  steel = _mat('steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.39, 0.37), contrast=0.3, rough=0.4)
  rope = _mat('wire_rope', None, 'metal_plate', 3.0, metal=1.0, target=(0.25, 0.24, 0.23), contrast=0.5, rough=0.5)
  glass = clear_glass('cab_glass', tuple(F.get('glass_tint', (0.62, 0.68, 0.65))))
  cloth = _mat('seat_cloth', None, 'rough_linen', 2.0, target=(0.12, 0.12, 0.13), contrast=0.6)
  dash = _mat('dash_plastic', None, 'brown_leather', 4.0, target=(0.04, 0.04, 0.042), contrast=0.3, rough=0.55)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('tail_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  amber = _mat('amber_lens', None, 'metal_plate', 3.0, target=(0.55, 0.22, 0.01), contrast=0.05, rough=0.1, smooth=True)
  tread_ = _mat('step_tread', None, 'metal_plate', 3.0, target=(0.2, 0.2, 0.2), contrast=0.6, rough=0.6)
  # ---- wheels: six big crane tyres on painted steel rims, loaded contact patch
  for i_, xa in enumerate(axles):
    for sgn in (-1, 1):
      c_ = V3((xa, sgn * tr / 2, R)); n0_ = len(parts)
      tyre(c_, R, R * 0.42, tyw, rubber)
      for gy_ in (-0.12, 0.0, 0.12): ring(c_ + V3((0, gy_, 0)), R - 0.008, 0.006, black, seg=96, rseg=6)   # tread grooves
      Rr_ = R * 0.6
      sbar(c_ + V3((0, -sgn * 0.12, 0)), c_ + V3((0, sgn * 0.1, 0)), Rr_, rim, sides=48)                   # rim barrel and disc
      ring(c_ + V3((0, sgn * 0.11, 0)), Rr_ - 0.01, 0.018, rim, seg=64, rseg=8)                            # rim flange
      sbar(c_ + V3((0, sgn * 0.1, 0)), c_ + V3((0, sgn * 0.16, 0)), 0.2, grey, sides=32)                    # hub
      for k in range(10):
        a = 2 * math.pi * k / 10; nut = c_ + V3((math.cos(a) * 0.15, sgn * 0.16, math.sin(a) * 0.15)); sbar(nut, nut + V3((0, sgn * 0.025, 0)), 0.014, steel, sides=6)
      for k in range(8):   # vent holes in the rim disc
        a = 2 * math.pi * k / 8 + 0.2; h_ = c_ + V3((math.cos(a) * 0.29, sgn * 0.101, math.sin(a) * 0.29)); disc(h_, 0.045, 0.006, black, sides=16)
      n1_ = len(parts); tyre_seat(c_, R, R * 0.42, tyw, rubber)
      mover('wheel_%d_%s' % (i_ + 1, 'left' if sgn > 0 else 'right'), n0_, steer=(i_ < steer_n), objs=parts[n0_:n1_], carries=parts[n1_:] or None)
  # ---- carrier: frame, deck, side lockers, fenders
  zf0, zf1 = 0.72, 1.42; cw = 1.05
  panel(V3(((xb + 0.3 + xn - 0.4) / 2, 0, (zf0 + zf1) / 2)), (xn - 0.4 - xb - 0.3, cw, zf1 - zf0), grey, bevel=0.05)          # box frame
  zd = zf1 + 0.03
  for (x0_, x1_) in ((axles[1] + R + 0.12, axles[0] - R - 0.12), (axles[2] + R + 0.12, axles[1] - R - 0.12)):
    for sgn in (-1, 1):   # side lockers between the axles, painted, with dark shut lines and recessed handles
      L2 = x1_ - x0_; panel(V3(((x0_ + x1_) / 2, sgn * (W_ / 2 - 0.2), (0.82 + zd) / 2)), (L2, 0.38, zd - 0.82), paint, bevel=0.08)
      nd_ = max(1, int(L2 / 0.8))
      for k in range(nd_ + 1): panel(V3((x0_ + k * L2 / nd_, sgn * (W_ / 2 - 0.009), (0.86 + zd) / 2)), (0.008, 0.008, zd - 0.9), black, bevel=0.1)
      for k in range(nd_): panel(V3((x0_ + (k + 0.5) * L2 / nd_, sgn * (W_ / 2 - 0.006), zd - 0.12)), (0.12, 0.012, 0.03), black, bevel=0.3)
      sbar(V3((x0_ + 0.05, sgn * (W_ / 2 - 0.02), 0.84)), V3((x1_ - 0.05, sgn * (W_ / 2 - 0.02), 0.84)), 0.018, grey, sides=8)   # sill
  panel(V3(((xb + 0.2 + xn - 1.5) / 2, 0, zd + 0.015)), (xn - 1.5 - xb - 0.2, W_ - 0.06, 0.03), tread_, bevel=0.1)   # deck plate (chequer)
  for i_, xa in enumerate(axles):
    for sgn in (-1, 1): guard(V3((xa, sgn * tr / 2, R)), R + 0.1, 12, 168, tyw + 0.14, paint, drop=0.05, n=30, t=0.004)
  # ---- outriggers: boxes across the carrier fore and aft, beam ends with jack cylinders and stowed pads
  for xo in (axles[0] + R + 0.42, axles[2] - R - 0.42):
    panel(V3((xo, 0, 0.8)), (0.5, W_ - 0.12, 0.36), grey, bevel=0.06)   # low: the front box sits under the cab door
    for sgn in (-1, 1):
      e_ = V3((xo, sgn * (W_ / 2 - 0.04), 0.8)); panel(e_, (0.56, 0.1, 0.4), paint, bevel=0.15)        # beam end plate
      sbar(e_ + V3((0, sgn * 0.09, -0.3)), e_ + V3((0, sgn * 0.09, 0.22)), 0.11, white, sides=20)         # jack barrel
      sbar(e_ + V3((0, sgn * 0.09, -0.4)), e_ + V3((0, sgn * 0.09, -0.3)), 0.07, chrome, sides=16)       # jack rod
      disc(e_ + V3((0, sgn * 0.09, -0.43)), 0.2, 0.05, grey, sides=24, axis='z')                           # foot
      for k in range(2): rivet(e_ + V3((-0.15 + 0.3 * k, sgn * 0.051, 0.16)), V3((0, sgn, 0)), 0.012, steel)
      feat('outrigger_%s_%s' % ('front' if xo > 0 else 'rear', 'left' if sgn > 0 else 'right'), 'control', e_, does='beam slides out 3.5 m, jack lowers the pad to lift the crane off its tyres')
  # ---- driver's cab, forward left: a hollow shell you see into (clear glass, seat, wheel, dash)
  cx0, cx1 = xn - 1.45, xn - 0.08; cy0, cy1 = 0.12, W_ / 2 - 0.02; cz0, cz1 = 1.0, 3.18
  cab = panel(V3(((cx0 + cx1) / 2, (cy0 + cy1) / 2, (cz0 + cz1) / 2)), (cx1 - cx0, cy1 - cy0, cz1 - cz0), paint, bevel=0.12)   # bevel 0.28 broke the hollowing boolean (walls vanished, -5 t), 17 Dec
  zwb = 2.05   # window bottom
  holes = [((cx1 - 0.2, cy0 + 0.12, zwb), (cx1 + 0.2, cy1 - 0.1, cz1 - 0.14)),                 # windscreen
           ((cx0 + 0.076, cy1 - 0.2, cz0 + 0.096), (cx1 - 0.116, cy1 + 0.2, cz1 - 0.076)),      # left door opening (the door is its own slab: cutting it out of the hollow shell failed)
           ((cx0 + 0.14, cy0 - 0.2, zwb), (cx1 - 0.22, cy0 + 0.2, cz1 - 0.16)),                # right side window (boom side), ends short of the windscreen cut (shared sill = coplanar)
           ((cx0 + 0.06, cy0 + 0.06, cz0 + 0.06), (cx1 - 0.06, cy1 - 0.06, cz1 - 0.06))]       # the room
  boxes_cut(cab, holes)
  panel(V3((cx1 - 0.02, (cy0 + cy1) / 2, (zwb + cz1 - 0.14) / 2)), (0.008, cy1 - cy0 - 0.2, cz1 - 0.14 - zwb - 0.02), glass, bevel=0.05)
  panel(V3((cx0 + 0.03 + (cx1 - cx0 - 0.17) / 2, cy0 + 0.03, (zwb + cz1 - 0.16) / 2)), (cx1 - cx0 - 0.3, 0.008, cz1 - 0.16 - zwb - 0.02), glass, bevel=0.05)
  for zz in (zwb - 0.01, cz1 - 0.13): panel(V3((cx1 - 0.012, (cy0 + cy1) / 2, zz)), (0.03, cy1 - cy0 - 0.16, 0.03), black, bevel=0.2)   # screen seal
  # dark lower wrap round the cab front and sides (real cabs: black plastic bumper/step panel below the paint)
  panel(V3((cx1 + 0.012, (cy0 + cy1) / 2, cz0 + 0.055)), (0.03, cy1 - cy0 - 0.06, 0.1), black, bevel=0.2)
  panel(V3(((cx0 + cx1) / 2, cy0 - 0.012, cz0 + 0.14)), (cx1 - cx0 - 0.1, 0.03, 0.24), black, bevel=0.2)
  # door: cut from the left side with its window, hinged at its front edge
  dx0, dx1, dz0, dz1 = cx0 + 0.08, cx1 - 0.12, cz0 + 0.1, cz1 - 0.08
  # stop lips inside the opening (door frame rule: pushed past shut it meets its frame within 12 mm)
  panel(V3((dx0 + 0.005, cy1 - 0.07, (dz0 + dz1) / 2)), (0.05, 0.012, dz1 - dz0 - 0.06), black, bevel=0.2)
  panel(V3(((dx0 + dx1) / 2, cy1 - 0.07, dz0 + 0.005)), (dx1 - dx0 - 0.08, 0.012, 0.05), black, bevel=0.2)
  n0_ = len(parts); dx0, dx1, dz0, dz1 = cx0 + 0.08, cx1 - 0.12, cz0 + 0.1, cz1 - 0.08
  dr_ = panel(V3(((dx0 + dx1) / 2, cy1 - 0.03, (dz0 + dz1) / 2)), (dx1 - dx0, 0.056, dz1 - dz0), paint, bevel=0.15)
  box_cut(dr_, (dx0 + 0.08, cy1 - 0.2, zwb), (dx1 - 0.06, cy1 + 0.2, dz1 - 0.08))                          # door window
  panel(V3(((dx0 + 0.08 + dx1 - 0.06) / 2, cy1 - 0.03, (zwb + dz1 - 0.08) / 2)), (dx1 - dx0 - 0.14, 0.008, dz1 - 0.08 - zwb), glass, bevel=0.05)
  panel(V3((cx0 + 0.35, cy1 + 0.012, zwb - 0.35)), (0.16, 0.02, 0.035), black, bevel=0.3)                 # door handle
  mover('door_left', n0_, kind='door', pivot=(cx1 - 0.12, cy1 + 0.01, cz0 + 1.0), axis=(0, 0, 1), open_deg=-70.0)
  feat('door_left', 'openable', V3((cx0 + 0.6, cy1 + 0.02, cz0 + 1.0)), hinge=[0, 0, 1], node='door_left', does="driver's door, hinged at the front")
  # inside: seat, wheel on its column, dash, the floor
  sx_ = cx0 + 0.45; sy_ = (cy0 + cy1) / 2 + 0.05
  panel(V3((sx_, sy_, cz0 + 0.5)), (0.5, 0.5, 0.12), cloth, bevel=0.4); panel(V3((sx_ - 0.24, sy_, cz0 + 0.88)), (0.1, 0.48, 0.66), cloth, pitch=-0.18, bevel=0.4)
  panel(V3((sx_ - 0.27, sy_, cz0 + 1.3)), (0.08, 0.26, 0.2), cloth, bevel=0.45)                          # head rest
  panel(V3((cx1 - 0.3, (cy0 + cy1) / 2, zwb - 0.12)), (0.34, cy1 - cy0 - 0.16, 0.2), dash, bevel=0.3)
  sc0 = V3((cx1 - 0.35, sy_, zwb - 0.2)); sc1 = V3((sx_ + 0.42, sy_, zwb + 0.05)); sbar(sc0, sc1, 0.03, dash, sides=10)
  rw_ = ring(V3((0, 0, 0)), 0.22, 0.017, dash, seg=48, rseg=8); ax_ = (sc1 - sc0).normalized(); rw_.matrix_world = Matrix.Translation(sc1) @ V3((0, 1, 0)).rotation_difference(ax_).to_matrix().to_4x4()
  feat('steering_wheel', 'control', sc1, reach_from='drive', does='steers the front two axles')
  USE.append(('drive', sx_, sy_, cz0 + 0.6))
  # cab front: grille slots, lamps, beacons on the roof, mirrors on arms, steps and grab handles
  for k in range(5): panel(V3((cx1 + 0.004, (cy0 + cy1) / 2, cz0 + 0.35 + k * 0.07)), (0.01, cy1 - cy0 - 0.3, 0.025), black, bevel=0.2)
  for sgn_, y_ in ((1, cy1 - 0.2), (-1, cy0 + 0.2)):
    hl = V3((cx1 + 0.005, y_, cz0 + 0.18)); panel(hl, (0.03, 0.26, 0.13), black, bevel=0.3); panel(hl + V3((0.012, 0, 0)), (0.012, 0.22, 0.1), lens, bevel=0.3)
    disc(hl + V3((0.014, -sgn_ * 0.18, 0)), 0.04, 0.012, amber, sides=16, axis='x')
  feat('head_lamp_left', 'light', V3((cx1 + 0.03, cy1 - 0.2, cz0 + 0.18)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=1500, source='led')
  feat('head_lamp_right', 'light', V3((cx1 + 0.03, cy0 + 0.2, cz0 + 0.18)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=1500, source='led')
  for y_ in (cy0 + 0.25, cy1 - 0.25):
    b_ = V3((cx0 + 0.5, y_, cz1)); disc(b_, 0.1, 0.03, black, sides=20, axis='z'); _lathe(b_ + V3((0, 0, 0.015)), V3((0, 0, 1)), [(0.085, 0.0), (0.085, 0.09), (0.06, 0.13), (0.0, 0.14)], amber, seg=20)
  feat('beacon', 'light', V3((cx0 + 0.5, cy1 - 0.25, cz1 + 0.1)), dir=V3((0, 0, 1)), colour=[1.0, 0.6, 0.1], lumens=300, source='led', tags=['warning'])
  for sgn_, y_ in ((1, cy1), (-1, cy0)):
    a0 = V3((cx1 + 0.01, y_ - sgn_ * 0.08, cz1 - 0.3)); a1 = a0 + V3((0.12, sgn_ * 0.36, 0)); sbar(a0, a1, 0.016, black, sides=8)
    m_ = a1 + V3((0, 0, -0.3)); sbar(a1, m_ + V3((0, 0, 0.15)), 0.014, black, sides=8); panel(m_, (0.05, 0.22, 0.38), black, bevel=0.35); panel(m_ + V3((-0.027, 0, 0)), (0.004, 0.19, 0.34), chrome, bevel=0.3)
    feat('mirror_%s' % ('left' if sgn_ > 0 else 'right'), 'control', m_, does='wide-angle mirror on a folding arm')
  for k in range(2): panel(V3((cx0 + 0.35, cy1 - 0.12, 0.45 + k * 0.32)), (0.38, 0.22, 0.03), tread_, bevel=0.2)   # steps up to the door
  sbar(V3((cx0 - 0.04, cy1 - 0.12, cz0 + 0.3)), V3((cx0 - 0.04, cy1 - 0.12, zwb)), 0.016, black, sides=8)   # grab handle on the cab back, clear of the door
  # front bumper with tow eyes and a shackle bar for the hook block
  panel(V3((xn - 0.04, 0, 0.82)), (0.12, W_ - 0.1, 0.3), grey, bevel=0.15)
  panel(V3((xn - 0.13, 0, 0.66)), (0.08, W_ - 0.2, 0.06), grey, bevel=0.2)   # under-bumper lip
  panel(V3((xn - 0.25, -(W_ / 2 - (W_ / 2 - cy0 + 0.04) / 2), (0.98 + zd) / 2)), (0.3, W_ / 2 - cy0 + 0.04 - 0.02, zd - 0.98), paint, bevel=0.12)   # painted front fascia right of the cab (was an open black frame end)
  for y_ in (-0.5, 0.5): _hoop(V3((xn + 0.03, y_, 0.82)), V3((0, 1, 0)), 0.05, 0.075, -0.02, 0.02, steel, seg=20, bev=0.004)
  # ---- carrier covers: a real carrier deck is covered (engine and pump housings, tanks) with walk plates on top;
  # the open deck read as a flatbed trailer by eye (17 Dec). Painted housings with dark vent slats, one each side of the upper.
  for (hx0_, hx1_) in ((F.get('turntable_x', -1.6) + 1.45, xn - 1.6), (xb + 0.35, F.get('turntable_x', -1.6) - 2.0)):
    if hx1_ - hx0_ < 0.4: continue
    hz_ = 0.48 if hx0_ > 0 else 0.62
    panel(V3(((hx0_ + hx1_) / 2, 0, zd + 0.03 + hz_ / 2)), (hx1_ - hx0_, W_ - 0.34, hz_), paint, bevel=0.1)
    for sgn in (-1, 1):
      nv_ = max(2, int((hx1_ - hx0_ - 0.3) / 0.06))
      for k in range(nv_): panel(V3((hx0_ + 0.15 + k * (hx1_ - hx0_ - 0.3) / (nv_ - 1), sgn * (W_ / 2 - 0.166), zd + 0.03 + hz_ * 0.55)), (0.022, 0.01, hz_ * 0.5), black, bevel=0.2)
    panel(V3(((hx0_ + hx1_) / 2, 0, zd + 0.035 + hz_ + 0.01)), (hx1_ - hx0_ - 0.12, W_ - 0.5, 0.02), tread_, bevel=0.1)   # walk plate
  # ---- turntable and upper
  xt = F.get('turntable_x', -1.6); yb = F.get('boom_y', -0.5); zt0 = zd + 0.03
  disc(V3((xt, 0, zt0 + 0.04)), 1.0, 0.08, grey, sides=64, axis='z'); disc(V3((xt, 0, zt0 + 0.11)), 0.92, 0.06, black, sides=64, axis='z')   # slewing ring
  zu0, zu1 = zt0 + 0.14, zt0 + 0.86; ux0, ux1 = xt - 1.9, xt + 1.35
  panel(V3(((ux0 + ux1) / 2, yb, (zu0 + zu1) / 2)), (ux1 - ux0, 1.15, zu1 - zu0), paint, bevel=0.08)          # upper frame (boom feet)
  for sgn in (-1, 1): panel(V3((xt - 1.1, yb + sgn * 0.5, zu1 + 0.28)), (0.7, 0.12, 0.6), paint, bevel=0.15)   # boom foot cheeks
  sbar(V3((xt - 1.1, yb - 0.62, zu1 + 0.38)), V3((xt - 1.1, yb + 0.62, zu1 + 0.38)), 0.09, steel, sides=20)  # boom foot pin
  # counterweight slabs at the back with lifting eyes
  kx0 = ux0 - 0.95
  for k in range(3): panel(V3((kx0 + 0.45, 0, zu0 + 0.14 + k * 0.27)), (0.88, W_ - 0.18, 0.25), cwt, bevel=0.08)
  for y_ in (-0.7, 0.7): _hoop(V3((kx0 + 0.45, y_, zu0 + 0.96)), V3((1, 0, 0)), 0.05, 0.075, -0.02, 0.02, steel, seg=20, bev=0.004)
  # hoist winch: drum on the upper frame behind the boom foot, rope wound on it
  wc = V3((xt - 1.65, yb, zu1 + 0.32)); sbar(wc + V3((0, -0.42, 0)), wc + V3((0, 0.42, 0)), 0.27, black, sides=40)
  for sgn in (-1, 1): disc(wc + V3((0, sgn * 0.44, 0)), 0.36, 0.04, paint, sides=40)
  for k in range(14): ring(wc + V3((0, -0.39 + k * 0.06, 0)), 0.29, 0.012, rope, seg=40, rseg=5)
  # operator's cab on the upper, to the left of the boom: hollow, glazed front and side, a seat and two joystick pods
  ox0, ox1 = xt - 0.2, xt + 1.25; oy0, oy1 = yb + 0.66, yb + 1.5; oz0, oz1 = zu1 - 0.3, zu1 + 1.35
  oc = panel(V3(((ox0 + ox1) / 2, (oy0 + oy1) / 2, (oz0 + oz1) / 2)), (ox1 - ox0, oy1 - oy0, oz1 - oz0), white, bevel=0.1)
  boxes_cut(oc, [((ox1 - 0.2, oy0 + 0.08, oz0 + 0.35), (ox1 + 0.2, oy1 - 0.08, oz1 - 0.08)), ((ox0 + 0.12, oy1 - 0.03, oz0 + 0.4), (ox1 - 0.1, oy1 + 0.2, oz1 - 0.1)),
                 ((ox0 + 0.05, oy0 + 0.05, oz0 + 0.05), (ox1 - 0.05, oy1 - 0.05, oz1 - 0.05))])
  panel(V3((ox1 - 0.02, (oy0 + oy1) / 2, (oz0 + 0.35 + oz1 - 0.08) / 2)), (0.008, oy1 - oy0 - 0.18, oz1 - oz0 - 0.45), glass, bevel=0.05)
  panel(V3(((ox0 + 0.12 + ox1 - 0.1) / 2, oy1 - 0.02, (oz0 + 0.4 + oz1 - 0.1) / 2)), (ox1 - ox0 - 0.24, 0.008, oz1 - oz0 - 0.52), glass, bevel=0.05)
  panel(V3((ox0 + 0.5, (oy0 + oy1) / 2, oz0 + 0.42)), (0.46, 0.46, 0.1), cloth, bevel=0.4); panel(V3((ox0 + 0.27, (oy0 + oy1) / 2, oz0 + 0.78)), (0.09, 0.44, 0.6), cloth, pitch=-0.2, bevel=0.4)
  for sgn in (-1, 1):
    p_ = V3((ox0 + 0.6, (oy0 + oy1) / 2 + sgn * 0.3, oz0 + 0.45)); panel(p_, (0.36, 0.1, 0.12), dash, bevel=0.3); sbar(p_ + V3((0.1, 0, 0.05)), p_ + V3((0.1, 0, 0.2)), 0.012, dash, sides=8); disc(p_ + V3((0.1, 0, 0.21)), 0.025, 0.04, dash, sides=12, axis='z')
  feat('crane_controls', 'control', V3((ox0 + 0.6, (oy0 + oy1) / 2 + 0.3, oz0 + 0.5)), reach_from='operate', does='joysticks: slew, luff, telescope, hoist; load moment display')
  USE.append(('operate', ox0 + 0.5, (oy0 + oy1) / 2, oz0 + 0.5))
  for k in range(3): panel(V3((ox0 - 0.1 - k * 0.25, oy1 - 0.15, zu1 - 0.2 - k * 0.22)), (0.22, 0.24, 0.03), tread_, bevel=0.2)   # steps up to the operator's cab
  # ---- telescopic boom, stowed over the front right on a boom rest. 18 Dec round 2 (crane_r2, form rethink: real
  # truck cranes carry the boom foot high at the back and the boom slopes down past the cab to a rest at the front,
  # its head well out over the bumper; ours lay level and flat over the carrier like a box)
  R2_ = int(F.get('crane_r2', 1))
  bp = V3((xt - 1.1, yb, zu1 + (0.62 if R2_ else 0.38))); xr_ = (xn - 0.55) if R2_ else (xn - 1.15)
  hx_end = (xn + 1.05) if R2_ else (xn + 0.12)
  L3 = hx_end - (bp.x - 0.35)
  sections = [(bp.x - 0.35, bp.x - 0.35 + L3 * 0.66, 0.8, 0.98), (bp.x - 0.35 + L3 * 0.66, bp.x - 0.35 + L3 * 0.86, 0.69, 0.84), (bp.x - 0.35 + L3 * 0.86, hx_end, 0.58, 0.72)] if R2_ else \
             [(bp.x - 0.35, xn - 0.95, 0.8, 0.98), (xn - 0.95, xn - 0.35, 0.69, 0.84), (xn - 0.35, xn + 0.12, 0.58, 0.72)]
  zb0_ = bp.z + 0.05; drop_ = 0.45 if R2_ else 0.0
  slope_ = -drop_ / (hx_end - bp.x); th_ = math.atan(-slope_)
  def zbt(x): return zb0_ + (x - bp.x) * slope_          # boom top at x
  zb_ = zb0_
  for k, (a_, b_, w_, h_) in enumerate(sections):
    xm_ = (a_ + b_) / 2
    panel(V3((xm_, yb, zbt(xm_) - (0.98 - h_) / 2)), (b_ - a_, w_, h_), paint if k == 0 else white, pitch=th_, bevel=0.14)   # box sections: crisp-cornered plate (0.32 read as a round tank, 17 Dec)
    if k: panel(V3((a_ + 0.02, yb, zbt(a_) - (0.98 - h_) / 2)), (0.05, w_ + 0.024, h_ + 0.024), black, pitch=th_, bevel=0.2)       # wear pads / seal collar
  hx = sections[-1][1]; zh_ = zbt(hx)
  panel(V3((hx + 0.18, yb, zh_ - 0.12)), (0.36, 0.5, 0.52), white, pitch=th_, bevel=0.2)                                  # boom head
  for k in range(3):
    disc(V3((hx + 0.3, yb - 0.16 + k * 0.16, zh_ - 0.08)), 0.26, 0.07, grey, sides=40)                         # head sheaves
    disc(V3((hx + 0.3, yb - 0.16 + k * 0.16, zh_ - 0.08)), 0.08, 0.09, steel, sides=20)
  zrb_ = zbt(xr_) - 0.98 - 0.004                                                                                  # boom belly over the rest
  panel(V3((xr_, yb, (zd + zrb_ - 0.08) / 2)), (0.16, 0.5, zrb_ - 0.08 - zd), grey, bevel=0.1)                 # boom rest post
  panel(V3((xr_, yb, zrb_ - 0.04)), (0.3, 0.86, 0.08), black, bevel=0.2)                                         # rest pad
  # luffing cylinder from the upper frame to the boom's belly
  la = V3((xt + 0.9, yb, zu1 + 0.05)); lb = V3((xt + 2.4, yb, zbt(xt + 2.4) - 0.98 - 0.02)); lm = la + (lb - la) * 0.55
  sbar(la, lm, 0.17, white, sides=24); sbar(lm - (lb - la).normalized() * 0.05, lb, 0.11, chrome, sides=20)
  sbar(la + V3((0, -0.2, 0)), la + V3((0, 0.2, 0)), 0.07, steel, sides=16)
  # rope from the winch over the boom to the head, down to the hook block tied to the front bumper
  hk = V3((xn + 0.22, yb, 1.05))
  sbar(wc + V3((0.1, 0, 0.26)), V3((hx + 0.3, yb, zh_ + 0.18)), 0.011, rope, sides=6)
  for dy_ in (-0.05, 0.05): sbar(V3((hx + 0.52, yb + dy_, zh_ - 0.12)), hk + V3((0, dy_, 0.4)), 0.011, rope, sides=6)
  panel(hk + V3((0, 0, 0.25)), (0.22, 0.32, 0.4), paint, bevel=0.25)                                            # hook block cheeks
  disc(hk + V3((0, 0.165, 0.3)), 0.12, 0.02, black, sides=24); disc(hk + V3((0, -0.165, 0.3)), 0.12, 0.02, black, sides=24)
  _hoop(hk + V3((0, 0, -0.05)), V3((0, 1, 0)), 0.07, 0.12, -0.03, 0.03, steel, seg=24, a0=math.pi * 0.15, a1=math.pi * 1.6, bev=0.006)   # the hook
  sbar(hk + V3((-0.02, 0, -0.12)), V3((xn + 0.03, yb, 0.82)), 0.012, rope, sides=6)                             # tie-down to the bumper
  feat('hook', 'control', hk + V3((0, 0, 0.25)), does='the load hook; tied to the bumper for the road')
  # ---- rear: tail lamps, number-free plate holder, ladder up to the deck, handrails along the deck
  for sgn in (-1, 1):
    tl = V3((xb + 0.06, sgn * (W_ / 2 - 0.3), 0.85)); panel(tl, (0.03, 0.3, 0.12), black, bevel=0.3); panel(tl + V3((-0.012, 0, 0)), (0.012, 0.26, 0.09), red, bevel=0.3)
    feat('tail_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', tl + V3((-0.03, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.05, 0.03], lumens=80, source='led')
  panel(V3((xb + 0.1, 0, 0.8)), (0.12, W_ - 0.12, 0.26), grey, bevel=0.15)                                    # rear bumper
  for k in range(4): sbar(V3((xb + 0.15, -0.95, 0.55 + k * 0.28)), V3((xb + 0.15, -0.6, 0.55 + k * 0.28)), 0.016, tread_, sides=8)   # ladder rungs
  for y_ in (-0.95, -0.6): sbar(V3((xb + 0.15, y_, 0.45)), V3((xb + 0.15, y_, zd + 0.7)), 0.018, black, sides=8)
  for sgn in (-1, 1):
    for xs_ in (axles[1] - 0.3, axles[2] + 0.8): sbar(V3((xs_, sgn * (W_ / 2 - 0.07), zd + 0.03)), V3((xs_, sgn * (W_ / 2 - 0.07), zd + 0.9)), 0.018, black, sides=8)
    sbar(V3((axles[2] + 0.8, sgn * (W_ / 2 - 0.07), zd + 0.9)), V3((axles[1] - 0.3, sgn * (W_ / 2 - 0.07), zd + 0.9)), 0.018, black, sides=8)   # deck handrail
  feat('fuel_cap', 'openable', V3(((axles[0] + axles[1]) / 2, W_ / 2 - 0.01, zd - 0.2)), hinge=[0, 0, 1], does='diesel tank filler')
  # ---- 18 Dec round 1 (real cranes pasted into our shot score ~-4, ours -11.8: the object is the gap). Every real crane
  # photo shows diagonal warning stripes on the bumpers and beam ends, and used, dusty, chipped paint.
  if int(F.get('crane_r1', 1)):
    hz_y = _mat('hazard_yellow', None, 'rusty_painted_metal', 1.0, target=(0.64, 0.46, 0.02), contrast=0.0, rough=0.4, smooth=True, spec=0.35)
    def _bar_roll(c, size, roll, mat):   # a stripe bar turned in the y-z plane (panel() only yaws and pitches)
      bpy.ops.mesh.primitive_cube_add(size=1, location=c, rotation=(roll, 0, 0)); o = bpy.context.object
      o.scale = size; bpy.ops.object.transform_apply(scale=True, rotation=True); log_uv(o); return finish(o, mat)
    def hazard_x(xf_, sgnx, y0_, y1_, z0_, z1_, n_):   # plate on an x-facing face: yellow board, black 45 deg bars, clipped inside
      t_ = 0.012; panel(V3((xf_ + sgnx * t_ / 2, (y0_ + y1_) / 2, (z0_ + z1_) / 2)), (t_, y1_ - y0_, z1_ - z0_), hz_y, bevel=0.1)
      h_ = z1_ - z0_; w_ = (y1_ - y0_) / n_
      for k in range(n_):
        if k % 2: continue
        yc_ = y0_ + (k + 0.5) * w_; _bar_roll(V3((xf_ + sgnx * (t_ + 0.003), yc_, (z0_ + z1_) / 2)), (0.006, w_ * 0.45, h_ * 1.1), math.radians(35), black)
    def hazard_y(yf_, sgny, x0_, x1_, z0_, z1_, n_):   # plate on a y-facing face, bars pitched 45 deg
      t_ = 0.012; panel(V3(((x0_ + x1_) / 2, yf_ + sgny * t_ / 2, (z0_ + z1_) / 2)), (x1_ - x0_, t_, z1_ - z0_), hz_y, bevel=0.1)
      w_ = (x1_ - x0_) / n_; h_ = z1_ - z0_
      for k in range(0, n_, 2):
        xc_ = x0_ + (k + 0.5) * w_; panel(V3((xc_, yf_ + sgny * (t_ + 0.003), (z0_ + z1_) / 2)), (w_ * 0.5, 0.006, h_ * 0.9), black, pitch=math.radians(35), bevel=0.1)
    hazard_x(xb + 0.04, -1, -(W_ / 2 - 0.12), W_ / 2 - 0.12, 0.7, 0.9, 12)          # rear bumper face
    hazard_x(xn + 0.02, 1, -(W_ / 2 - 0.12), W_ / 2 - 0.12, 0.7, 0.94, 12)          # front bumper face
    for xo in (axles[0] + R + 0.42, axles[2] - R - 0.42):
      for sgn in (-1, 1): hazard_y(sgn * (W_ / 2 + 0.01), sgn, xo - 0.26, xo + 0.26, 0.64, 0.96, 6)   # outrigger beam ends
    # hydraulic hoses down the luffing cylinder and along the boom side
    for dy_ in (-0.06, 0.06):
      sbar(la + V3((0.05, dy_ + 0.18, 0.1)), lm + V3((0.0, dy_ + 0.18, 0.12)), 0.012, black, sides=8)
    sbar(V3((sections[0][0] + 0.4, yb + 0.42, zbt(sections[0][0] + 0.4) - 0.25)), V3((sections[0][1] - 0.2, yb + 0.42, zbt(sections[0][1] - 0.2) - 0.25)), 0.014, black, sides=8)
    paint_wear('crane_paint', chips_z=(0.4, 1.6), chip_col=(0.3, 0.29, 0.27), streaks_z=(0.6, 2.8), recess=0.5, dust=(0.2, 0.17, 0.13), mottle=0.3, rough_var=0.3)
    paint_wear('crane_white', chips_z=(1.8, 3.2), chip_col=(0.3, 0.29, 0.27), streaks_z=(1.8, 3.2), recess=0.5, dust=(0.2, 0.17, 0.13), mottle=0.3, rough_var=0.3)
  USE.append(('door', cx0 + 0.6, cy1 + 0.4, 0.1)); USE.append(('cab_steps', ox0 - 0.3, oy1, zu1 - 0.3))

# Motor car form pass (b3, 15 Dec, duet/b3-motorcar-form). Exec'd by forms.py after forms_late.py, so every helper is in
# reach (panel, sbar, stube, turned, _box, rivet, loop_tube, clear_glass, _mat, _detail, _geo, _mth, _smooth, _mixc ...).
# Motor car only: nothing here is called by another form. Owner said the car "still looks like basic graphics"; the
# renders showed why: a tub and bonnet of flat bevelled boxes, wings that stop in the air above a floating board, a
# brass box for a radiator, white discs for lamp lenses, ring tyres on ring felloes, a bare dash, an empty underside,
# blotchy paint, a plain black hood sheet. Each fix is behind its own flag, on by default; MC_<NAME>=0 builds it as
# before (all off = the old car, byte for byte):
#   MC_BODY      lofted tub with a barrelled side, tumblehome and rounded rear; floor to its outline; crowned bonnet
#                halves turned down over the side sheets; pressed louvres; a swept radiator shell; wings swept down
#                onto the running board with a rolled bead; splash aprons; board brackets
#   MC_PAINT     deep coach lacquer: low roughness, rubbed edges only in small patches, lighter road grime
#   MC_HOOD      hood cloth stretched over the bows (ridges, sag, gathered wrinkles), bound edges, stitched seams,
#                a celluloid rear window in a bound frame
#   MC_BRASS     tarnish in the recesses and patches, verdigris specks; a heavier windscreen frame with cast corners
#   MC_LAMPS     parabolic silvered reflectors, burners, stepped (Fresnel) clear glass lenses
#   MC_WHEELS    artillery wheels built as on the real thing: beaded pneumatic tyre on a steel clincher rim, a
#                wooden felloe, oval spokes tapering from a wedged rosette at the hub, bolted hub flanges, brass cap
#   MC_INTERIOR  dash instruments (gauge, clock, drip-feed lubricator, coil box), pedals, ribbed floor mat
#   MC_UNDER     engine (block, cylinders, priming cups, manifold) under the bonnet, sump, gearbox, prop shaft,
#                differential, exhaust and silencer, spring eyes and shackles
# Pass 2 (16 Dec, same branch: the after row still read as CG: flat even black paint with no reflections, a flat
# radiator, hood cloth with no fine wrinkles, tyres that sit on the ground like rings):
#   MC_CORE      radiator core built as real cells: vertical water tubes and horizontal fins 34 mm deep in front of
#                a dark back plate, recessed 10 mm behind the shell's lip (a texture on a flat face had no parallax)
#   MC_COAT      clear-coated lacquer (glTF clearcoat over the black), a faint orange peel and slow panel waviness
#                in the paint's normal, so reflections wander as on hand-finished coachwork
#   MC_PULL      hood cloth tension: diagonal pull wrinkles fanning from the bow ends, short drag wrinkles at the
#                bound side edges between the tacks, a taut ridge along each bow
#   MC_TYRE      tyres loaded: the car sits 4 mm lower on a flattened contact patch with the lower sidewall bulged,
#                and road dust on the lower tyre and outer sidewall (the flat turns with the wheel mover: a 4 mm
#                wobble when the game spins it; MC_TYRE=0 if that shows)


MC_KEYS = ('BODY', 'PAINT', 'HOOD', 'BRASS', 'LAMPS', 'WHEELS', 'INTERIOR', 'UNDER', 'CORE', 'COAT', 'PULL', 'TYRE')


def mc_flags():
  return {k: _wz_on('MC_' + k) for k in MC_KEYS}


def _mc_mesh(rows, mat, name, closed_u=False, thick=0.0, offset=-1.0, smooth=True):
  """a sheet through a grid of points rows[i][j] (optionally closed along i), solidified thick (offset -1 inward of
  the normals as built: the grid is wound so its normals face out), metre box UVs"""
  bm = bmesh.new(); G = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in rows]; ni = len(G) if closed_u else len(G) - 1
  for i in range(ni):
    for j in range(len(G[0]) - 1): bm.faces.new((G[i][j], G[(i + 1) % len(G)][j], G[(i + 1) % len(G)][j + 1], G[i][j + 1]))
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  if smooth:
    for p_ in me.polygons: p_.use_smooth = True
  if thick:
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = thick; md.offset = offset; md.use_even_offset = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
  log_uv(o); return finish(o, mat)


def _mc_sweep(path, prof, mat, name='sweep', closed=True):
  """sweep a closed section prof [(a, b)] round a path of (point, a_dir, b_dir) frames (a frame per point)"""
  bm = bmesh.new(); R_ = [[bm.verts.new(p_ + ad * a + bd * b) for a, b in prof] for p_, ad, bd in path]; m_ = len(prof)
  for i in range(len(R_) if closed else len(R_) - 1):
    for k in range(m_): bm.faces.new((R_[i][k], R_[i][(k + 1) % m_], R_[(i + 1) % len(R_)][(k + 1) % m_], R_[(i + 1) % len(R_)][k]))
  if not closed: bm.faces.new(R_[0][::-1]); bm.faces.new(R_[-1])
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  for p_ in me.polygons: p_.use_smooth = True
  log_uv(o); return finish(o, mat)


def _mc_rrect(cy, z0, z1, hw, r0, r1, arch=0.0, n=8):
  """closed rounded rectangle in the y-z plane (bottom corners r0, top corners r1, top arched up by arch), anticlockwise"""
  P = []
  for (cyy, czz, rr, a0) in ((hw - r0, z0 + r0, r0, -90), (hw - r1, z1 - r1, r1, 0), (-hw + r1, z1 - r1, r1, 90), (-hw + r0, z0 + r0, r0, 180)):
    for k in range(n + 1):
      a = math.radians(a0 + 90 * k / n); P.append((cy + cyy + rr * math.cos(a), czz + rr * math.sin(a)))
  zm = (z0 + z1) / 2
  return [(y, z + (arch * (1 - (y / hw) ** 2) if z > zm else 0.0)) for y, z in P]


# ---------------------------------------------------------------- body
def mc_tub(xb0, xs, xd, zf, bw, hs, hf, paint, leather, lining, wood):
  """the body tub: one lofted shell round the plan (open at the dash), sides barrelled (tucked under at the sill,
  fullest just below the waist, a little tumblehome to the rolled top), rear corners and back rounded, the top line
  falling in an S from the seat box to the footwell; a floor to its outline; the rolled leather top edge and the gold
  coachline follow the curved side. Returns the top-edge height function"""
  H = bw / 2; rc = 0.16
  def htop(x):
    t = min(1.0, max(0.0, (x - (xs - 0.14)) / 0.26)); t = t * t * (3 - 2 * t); return hs + (hf - hs) * t
  def inset(t):   # barrel: in-turn (m) at height fraction t
    return 0.035 * (1 - t / 0.45) ** 2 if t < 0.45 else 0.008 * ((t - 0.45) / 0.55) ** 2
  plan = []   # (x, y, nx, ny) outward normal; left side front->back, round the back, right side back->front
  xsd = sorted({xd - (xd - (xb0 + rc)) * (k / 22) ** 1.0 for k in range(23)} | {xs - 0.14 + 0.26 * k / 8 for k in range(9)}, reverse=True)
  xsd = [x for x in xsd if xb0 + rc <= x <= xd]
  for x in xsd: plan.append((x, H, 0.0, 1.0))
  for k in range(1, 8): a = math.radians(90 + 90 * k / 8); plan.append((xb0 + rc + rc * math.cos(a), H - rc + rc * math.sin(a), math.cos(a), math.sin(a)))
  for k in range(11):
    y = (H - rc) * (1 - 2 * k / 10); plan.append((xb0 - 0.03 * (1 - (y / (H - rc)) ** 2) if H > rc else xb0, y, -1.0, 0.0))
  for k in range(1, 8): a = math.radians(180 + 90 * k / 8); plan.append((xb0 + rc + rc * math.cos(a), -H + rc + rc * math.sin(a), math.cos(a), math.sin(a)))
  for x in reversed(xsd): plan.append((x, -H, 0.0, -1.0))
  NZ = 9; z0 = zf - 0.015
  def topz(x, y):   # round the back the seat-box height holds
    return zf + (hs if x < xb0 + rc + 0.01 else htop(x))
  def pt(p, t, lift=0.0):
    x, y, nx, ny = p; z = z0 + (topz(x, y) - z0) * t; d = inset(t) - lift; return V3((x - nx * d, y - ny * d, z))
  rows = [[pt(p, j / NZ) for j in range(NZ + 1)] for p in plan]
  o = _mc_mesh(rows, paint, 'tub', thick=0.016, offset=-1.0)
  # normals: the grid winding faces out on the left side (+y) by construction of the plan order; check and fix
  me = o.data; me.calc_loop_triangles() if hasattr(me, 'calc_loop_triangles') else None
  # floor: the tub outline at the sill, 2 cm in, a 3 cm board (top at zf + 0.015, as the old floor)
  bm = bmesh.new(); vs = [bm.verts.new(V3((x - nx * 0.06, y - ny * 0.06, zf - 0.015))) for x, y, nx, ny in plan]
  bm.faces.new(vs); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me2 = bpy.data.meshes.new('floor'); bm.to_mesh(me2); bm.free(); fl = bpy.data.objects.new('floor', me2); bpy.context.collection.objects.link(fl)
  if fl.data.polygons[0].normal.z < 0: fl.data.flip_normals()
  md = fl.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.03; md.offset = 1.0; bpy.context.view_layer.objects.active = fl; bpy.ops.object.modifier_apply(modifier='sh'); log_uv(fl); finish(fl, wood)
  # rolled leather top edge, laid on the shell's top
  stube([pt(p, 1.0, 0.008) + V3((0, 0, 0.004)) for p in plan], 0.022, leather, seg=7, sub=1)
  # gold coachlines: one just under the waist, one above the sill, hugging the barrel (half sunk in the paint)
  for tz in (0.82, 0.14):
    stube([pt(p, tz, 0.0025) for p in plan], 0.0028, lining, seg=4, sub=1)
  return htop


def mc_bonnet_half(sgn, x0, x1, zt, paint):
  """one top half of the bonnet: crowned from the centre hinge, its outer edge turned down in a 6 cm shoulder over
  the side sheet's top (4 mm clear). Shut, it lies as the old flat half did (same pivot, same 85 deg lift)"""
  sec = []
  for k in range(9):
    y = 0.02 + (0.245 - 0.02) * k / 8; sec.append((y, zt - 0.022 - 0.022 * (y / 0.245) ** 2))
  for k in range(1, 8):
    a = math.radians(90 - 90 * k / 7); sec.append((0.245 + 0.06 * math.cos(a), zt - 0.044 - 0.06 + 0.06 * math.sin(a)))
  rows = []
  for i in range(17):
    x = x0 + (x1 - x0) * i / 16; rows.append([V3((x, sgn * y, z)) for y, z in sec])
  if sgn < 0: rows = rows[::-1]
  o = _mc_mesh(rows, paint, 'bonnet_top', thick=0.003, offset=-1.0)
  if o.data.polygons[0].normal.z < 0 and abs(o.data.polygons[0].normal.y) < 0.5:   # crown faces up
    o.data.flip_normals()
  return o


def mc_louvres(x0, sgn, zc_, n, paint, black):
  """pressed louvres in a bonnet side: a dark slot behind each, its pressed lip standing proud above it"""
  for k in range(n):
    x = x0 + k * 0.055; y = sgn * 0.3
    _box(V3((x, y + sgn * 0.0025, zc_)), (0.012, 0.005, 0.2), black)
    sbar(V3((x + 0.009, y + sgn * 0.004, zc_ - 0.1)), V3((x + 0.009, y + sgn * 0.004, zc_ + 0.1)), 0.0065, paint, sides=8)


def mc_radiator_shell(xrad, zc, zt, brass):
  """the radiator shell: a swept brass frame round the core, rounded corners, arched top, rolled front lip"""
  out = _mc_rrect(0.0, zc, zt + 0.04, 0.315, 0.07, 0.07, arch=0.02, n=8); cy, cz = 0.0, (zc + zt) / 2; path = []
  for i, (y, z) in enumerate(out):
    yp, zp = out[i - 1]; yn, zn = out[(i + 1) % len(out)]; ty, tz = yn - yp, zn - zp; L_ = math.hypot(ty, tz) or 1.0
    ny, nz = tz / L_, -ty / L_   # outward for an anticlockwise loop
    path.append((V3((xrad, y, z)), V3((1, 0, 0)), V3((0, -ny, -nz))))   # a along x (front), b inward
  prof = [(-0.045, 0.002), (-0.045, 0.048), (0.03, 0.05), (0.042, 0.044), (0.046, 0.03), (0.046, 0.012), (0.04, 0.002), (0.028, -0.002), (0.0, 0.0)]
  return _mc_sweep(path, prof, brass, 'radiator_shell')


def mc_wing(c, Rg, a_far, a_board, land, w, mat, bead_mat, drop, sgn, n_arc=20, n_tail=9):
  """a pressed wing swept down onto the running board: over the wheel on radius Rg from a_far (deg) to a_board, then a
  smooth fall to land (x, z) on the board top, a short flat foot along it; turned-down valance edges fading out on
  the board, a rolled bead on the outer edge"""
  cx, cz = c.x, c.z
  arc = [(cx + Rg * math.cos(math.radians(a)), cz + Rg * math.sin(math.radians(a))) for a in [a_far + (a_board - a_far) * k / n_arc for k in range(n_arc + 1)]]
  ab = math.radians(a_board); sd = 1 if a_board > a_far else -1
  d = (-math.sin(ab) * sd, math.cos(ab) * sd)   # leaving the arc towards the board
  p3 = arc[-1]; hx = 1 if land[0] > p3[0] else -1; k_ = 0.11
  q0, q1, q2, q3 = p3, (p3[0] + d[0] * k_, p3[1] + d[1] * k_), (land[0] - hx * 0.09, land[1]), land
  tail = []
  for k in range(1, n_tail + 1):
    t = k / n_tail; u = 1 - t
    tail.append((u ** 3 * q0[0] + 3 * u * u * t * q1[0] + 3 * u * t * t * q2[0] + t ** 3 * q3[0], u ** 3 * q0[1] + 3 * u * u * t * q1[1] + 3 * u * t * t * q2[1] + t ** 3 * q3[1]))
  tail += [(land[0] + hx * 0.06 * k / 3, land[1]) for k in range(1, 4)]
  P = arc + tail; fade = [1.0] * len(arc) + [max(0.0, 1 - k / (n_tail * 0.6)) for k in range(1, len(tail) + 1)]
  rows = []; edge = []
  for i, (x, z) in enumerate(P):
    xp, zp = P[max(0, i - 1)]; xn, zn = P[min(len(P) - 1, i + 1)]; tx, tz = xn - xp, zn - zp; L_ = math.hypot(tx, tz) or 1.0
    nx, nz = -tz / L_, tx / L_
    if (x - cx) * nx + (z - cz) * nz < 0 and i < len(arc): nx, nz = -nx, -nz
    if i >= len(arc) and nz < 0: nx, nz = -nx, -nz
    row = []
    for j in range(9):
      v = -1 + 2 * j / 8; dr = drop * fade[i] * abs(v) ** 3
      row.append(V3((x - nx * dr, c.y + v * w / 2 * (1 - 0.12 * abs(v) ** 4), z - nz * dr)))
    rows.append(row); edge.append(row[8] if sgn > 0 else row[0])
  o = _mc_mesh(rows, mat, 'wing', thick=0.003, offset=0.0)
  stube([e + V3((0, sgn * 0.002, 0)) for e in edge], 0.0055, bead_mat, seg=5, sub=1)
  return o


# ---------------------------------------------------------------- wheels
def mc_art_wheel(c, R, wood, tread, cap, rimp, hubm, n=12, tyre_r=0.05, out=1, drum=None, sq=0.0):
  """an artillery wheel as built (original): beaded pneumatic tyre (tread in the shader) on a steel clincher rim, a
  wooden felloe under it, n oval spokes tapering out from a wedged rosette at the hub where they meet edge to edge,
  steel flange plates either side of the spoke roots with through-bolts, a brass hub cap; axis along y"""
  a_ = V3((0, out, 0)); Rm = R - tyre_r; N_ = 16
  sec = []
  for k in range(N_):
    b = -math.pi + 2 * math.pi * k / N_; cb, sb = math.cos(b), math.sin(b)
    sec.append((Rm + tyre_r * math.copysign(abs(cb) ** 0.8, cb), tyre_r * 0.98 * math.copysign(abs(sb) ** 0.75, sb)))
  arc = [0.0]
  for k in range(1, N_): arc.append(arc[-1] + math.hypot(sec[k][0] - sec[k - 1][0], sec[k][1] - sec[k - 1][1]))
  ty_ = turned(c, a_, sec, tread, seg=44, closed=True, v0=-arc[N_ // 2])
  if sq: mc_tyre_load(ty_, c, R, a_, sq)   # MC_TYRE: flat contact patch, bulged lower walls
  rb = R - 2 * tyre_r + 0.008
  turned(c, a_, [(rb - 0.006, -0.031), (rb + 0.011, -0.035), (rb + 0.013, -0.03), (rb + 0.002, -0.022), (rb - 0.004, 0.0), (rb + 0.002, 0.022),
                 (rb + 0.013, 0.03), (rb + 0.011, 0.035), (rb - 0.006, 0.031), (rb - 0.013, 0.0)], rimp, seg=44, closed=True)
  f1 = rb - 0.012; f0 = f1 - 0.05   # felloe
  turned(c, a_, [(f0 + 0.006, -0.027), (f1, -0.027), (f1, 0.027), (f0 + 0.006, 0.027), (f0, 0.021), (f0, -0.021)], wood, seg=44, closed=True)
  r0 = 0.072; S = [0.0, 0.07, 0.22, 0.55, 1.0]
  for k in range(n):
    a = 2 * math.pi * k / n; d_ = V3((math.cos(a), 0, math.sin(a))); t_ = V3((-math.sin(a), 0, math.cos(a)))
    bm = bmesh.new(); rows = []
    for s in S:
      r = r0 + (f0 + 0.006 - r0) * s
      wt = (0.96 * math.pi * r0 / n) * (1 - s / 0.22) + 0.016 * (s / 0.22) if s < 0.22 else 0.016 - 0.003 * (s - 0.22) / 0.78
      wa = 0.03 - 0.008 * min(1.0, s / 0.22) - 0.004 * max(0.0, s - 0.22) / 0.78
      p_ = 4.0 if s < 0.1 else 2.2
      row = []
      for m in range(10):
        th = 2 * math.pi * m / 10; ct, st = math.cos(th), math.sin(th)
        row.append(bm.verts.new(c + d_ * r + t_ * (wt * math.copysign(abs(ct) ** (2 / p_), ct)) + a_ * (wa * math.copysign(abs(st) ** (2 / p_), st))))
      rows.append(row)
    for i in range(len(rows) - 1):
      for m in range(10): bm.faces.new((rows[i][m], rows[i][(m + 1) % 10], rows[i + 1][(m + 1) % 10], rows[i + 1][m]))
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('spoke'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('spoke', me); bpy.context.collection.objects.link(o)
    for p_ in me.polygons: p_.use_smooth = True
    log_uv(o); finish(o, wood)
  # hub: barrel through, flange plates either side of the spoke roots, bolts through, brass cap
  turned(c, a_, [(0.0, -0.1), (0.05, -0.1), (0.058, -0.092), (0.058, 0.04), (0.05, 0.048), (0.05, 0.056)], hubm, seg=20, cap0=True, cap1=False)
  for s0 in (-0.036, 0.032):
    turned(c, a_, [(0.056, s0), (0.104, s0), (0.108, s0 + 0.002), (0.108, s0 + 0.006), (0.104, s0 + 0.008), (0.056, s0 + 0.008)], hubm, seg=20, closed=True)
  for k in range(n // 2):
    a = 2 * math.pi * (k + 0.5) / (n // 2); p_ = c + V3((math.cos(a) * 0.086, 0, math.sin(a) * 0.086))
    turned(p_ + a_ * 0.04, a_, [(0.0085, 0.0), (0.0085, 0.006), (0.0, 0.0065)], hubm, seg=6, cap0=False, cap1=True)   # hex nut
    rivet(p_ - a_ * 0.036, -a_, 0.008, hubm)
  turned(c, a_, [(0.046, 0.054), (0.05, 0.058), (0.05, 0.07), (0.044, 0.074), (0.04, 0.078), (0.04, 0.09), (0.034, 0.1), (0.022, 0.108), (0.0, 0.112)], cap, seg=20, cap0=True, cap1=False)
  if drum:
    pr_ = [(0.035, -0.1), (0.13, -0.104)]
    for k in range(3): z0_ = -0.11 - k * 0.014; pr_ += [(0.136, z0_), (0.14, z0_ - 0.005), (0.136, z0_ - 0.01)]
    pr_ += [(0.132, -0.156), (0.06, -0.158), (0.04, -0.15)]
    turned(c, a_, pr_, drum, seg=24, cap0=False, cap1=True)


# ---------------------------------------------------------------- lamps
def mc_lamp_mats():
  mir = _mat('lamp_mirror', None, 'metal_plate', 3.0, metal=1.0, target=(0.82, 0.82, 0.8), contrast=0.02, rough=0.05, smooth=True)
  gl = clear_glass('lamp_glass', (0.92, 0.92, 0.9), 0.02)
  return mir, gl


def mc_head_lamp(c, brass, glass, mirror, black):
  """the turned acetylene head lamp as before, with a parabolic silvered reflector, a burner at its focus and a
  stepped Fresnel lens of clear glass (the old lens was an opaque white disc in front of a black one)"""
  R_ = 0.085
  turned(c, (1, 0, 0), [(0.0, -0.125), (0.032, -0.122), (0.058, -0.108), (0.074, -0.09), (0.082, -0.07), (R_, -0.05), (R_, 0.012),
                        (0.091, 0.016), (0.093, 0.022), (0.091, 0.028), (R_ + 0.001, 0.032), (0.088, 0.036)], brass, seg=28, cap0=False, cap1=False)
  turned(c, (1, 0, 0), [(0.087, 0.034), (0.097, 0.038), (0.1, 0.046), (0.1, 0.058), (0.097, 0.066), (0.09, 0.07), (0.079, 0.07), (0.077, 0.064)], brass, seg=28, cap0=False, cap1=False)
  for k in range(2): turned(c + V3((0.045 + k * 0.009, 0, 0)), (1, 0, 0), [(0.1005, -0.0028), (0.1032, 0.0), (0.1005, 0.0028)], brass, seg=28, closed=True)
  sv = -0.02; f4 = 0.079 ** 2 / (0.045 - sv)
  turned(c, (1, 0, 0), [(r, sv + r * r / f4) for r in (0.012, 0.022, 0.034, 0.046, 0.058, 0.068, 0.076, 0.079)], mirror, seg=28, cap0=True, cap1=False)
  turned(c + V3((sv + f4 / 4 - 0.016, 0, 0)), (1, 0, 0), [(0.006, 0.0), (0.006, 0.012), (0.0035, 0.016), (0.0, 0.017)], brass, seg=10, cap0=True, cap1=False)   # burner jet at the focus
  turned(c, (1, 0, 0), [(0.0, 0.0745), (0.022, 0.0738), (0.022, 0.0712), (0.042, 0.0702), (0.042, 0.0676), (0.062, 0.0662), (0.062, 0.0636), (0.078, 0.0608), (0.078, 0.058)], glass, seg=28, cap0=False, cap1=True)
  ch = c + V3((-0.03, 0, R_ - 0.004))
  turned(ch, (0, 0, 1), [(0.03, 0.0), (0.028, 0.006), (0.016, 0.01), (0.015, 0.05), (0.024, 0.054), (0.026, 0.06), (0.02, 0.068), (0.012, 0.076), (0.006, 0.084), (0.0, 0.086)], brass, seg=20, cap0=True, cap1=False)
  for k in range(6):
    a = 2 * math.pi * k / 6; _box(ch + V3((math.cos(a) * 0.0152, math.sin(a) * 0.0152, 0.038)), (0.004, 0.004, 0.016), black)
  for s_ in (-1, 1): turned(c + V3((0, s_ * (R_ - 0.004), 0)), (0, s_, 0), [(0.014, 0.0), (0.016, 0.006), (0.012, 0.012), (0.012, 0.03), (0.016, 0.034), (0.0, 0.036)], brass, seg=14, cap0=True, cap1=False)
  return c + V3((0.074, 0, 0))


# ---------------------------------------------------------------- shader finishes (baked; no triangles)
def mc_brass_tarnish(name):
  """polished brass that has lived outdoors: darker brown tarnish packed into the recesses and in soft patches where
  the polish has not reached, specks of verdigris in the deepest corners"""
  def dark(n, L):
    g, X, Y, Z = _geo(n, L); rec = _smooth(n, L, g.outputs['Pointiness'], 0.43, 0.5, 1.0, 0.0)
    nz = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 16.0; nz.inputs['Detail'].default_value = 4.0
    return _mth(n, L, 'MAXIMUM', rec, _smooth(n, L, nz.outputs['Fac'], 0.5, 0.68, 0.0, 0.55))
  def verd(n, L):
    g, X, Y, Z = _geo(n, L); vo = n.new('ShaderNodeTexVoronoi'); L.new(g.outputs['Position'], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 140.0
    sp = n.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], sp.inputs[0])
    dot = _mth(n, L, 'MULTIPLY', _smooth(n, L, vo.outputs['Distance'], 0.08, 0.2, 1.0, 0.0), _mth(n, L, 'GREATER_THAN', sp.outputs[0], 0.8))
    return _mth(n, L, 'MULTIPLY', dot, _smooth(n, L, g.outputs['Pointiness'], 0.44, 0.49, 1.0, 0.0))
  def c_(n, L, uv, base_):
    c = _mixc(n, L, base_, dark(n, L), (0.42, 0.3, 0.2), 'MULTIPLY')
    return _mixc(n, L, c, verd(n, L), (0.05, 0.11, 0.08), 'MIX')
  h_ = lambda n, L, uv: _mth(n, L, 'MULTIPLY', verd(n, L), 0.0003)
  return _detail(name, h_, strength=1.0, dist=0.002, colour=c_)


def mc_canvas_seams(name, ys, x0, x1, dist=0.003):
  """hood cloth: stitched lengthwise seams at the widths ys (a sunk lap, a stitch row either side), a woven fine
  grain and slack wrinkles across it between the bows"""
  def seam(n, L):
    g, X, Y, Z = _geo(n, L); tot = None
    for y0 in ys:
      d = _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', Y, y0)); s_ = _smooth(n, L, d, 0.0015, 0.004, 1.0, 0.0)
      tot = s_ if tot is None else _mth(n, L, 'MAXIMUM', tot, s_)
    return tot
  def stitch(n, L):
    g, X, Y, Z = _geo(n, L); tot = None
    dash = _smooth(n, L, _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', X, 2 * math.pi / 0.007)), 0.2, 0.5, 0.0, 1.0)
    for y0 in ys:
      for o_ in (-0.007, 0.007):
        d = _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', Y, y0 + o_)); s_ = _smooth(n, L, d, 0.0006, 0.0013, 1.0, 0.0)
        tot = s_ if tot is None else _mth(n, L, 'MAXIMUM', tot, s_)
    return _mth(n, L, 'MULTIPLY', tot, dash)
  def wr(n, L):
    g, X, Y, Z = _geo(n, L); v = _wz_vec(n, L, X, Y, Z, 9.0, 1.2, 9.0)
    nz = n.new('ShaderNodeTexNoise'); L.new(v, nz.inputs['Vector']); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3.0
    return nz.outputs['Fac']
  def h_(n, L, uv):
    h = _mth(n, L, 'MULTIPLY', seam(n, L), -0.0012)
    h = _mth(n, L, 'ADD', h, _mth(n, L, 'MULTIPLY', stitch(n, L), 0.0004))
    return _mth(n, L, 'ADD', h, _mth(n, L, 'MULTIPLY', wr(n, L), 0.0012))
  def c_(n, L, uv, base_):
    c = _mixc(n, L, base_, _mth(n, L, 'MULTIPLY', seam(n, L), 0.6), (0.55, 0.55, 0.55), 'MULTIPLY')
    return _mixc(n, L, c, _mth(n, L, 'MULTIPLY', stitch(n, L), 0.5), (2.2, 2.1, 2.0), 'MULTIPLY')   # waxed thread catches the light
  return _detail(name, h_, strength=1.0, dist=dist, colour=c_)   # dist 1.0 (MC_PULL): heights are metres; at 0.003 they baked to nothing


# ---------------------------------------------------------------- cockpit
def mc_dash(xd, zf, brass, wood, black, glass):
  """instruments on the dash's driver face (x = xd - 0.02, looking back): a pressure gauge and a clock in turned
  brass bezels with enamel faces under glass, a drip-feed lubricator with three glass sight tubes, a wooden coil box
  with a brass switch"""
  face = _mat('gauge_face', None, 'metal_plate', 3.0, target=(0.62, 0.6, 0.52), contrast=0.05, rough=0.3, smooth=True)
  x_ = xd - 0.02; ax = (-1, 0, 0)
  for y, z, r in ((0.06, zf + 0.47, 0.048), (0.36, zf + 0.5, 0.036)):
    p_ = V3((x_, y, z))
    turned(p_, ax, [(r + 0.004, 0.0), (r + 0.006, 0.006), (r + 0.005, 0.014), (r - 0.002, 0.018), (r - 0.004, 0.014)], brass, seg=24, cap0=False, cap1=False)
    turned(p_, ax, [(0.0, 0.009), (r - 0.003, 0.009)], face, seg=24, cap0=False, cap1=False)
    turned(p_, ax, [(0.0, 0.0145), (r - 0.003, 0.0138)], glass, seg=24, cap0=False, cap1=False)
    for k in range(12 if r > 0.04 else 12):
      a = math.radians(-135 + 270 * k / 11) if r > 0.04 else 2 * math.pi * k / 12
      _box(p_ + V3((-0.0098, math.sin(a) * (r - 0.011), math.cos(a) * (r - 0.011))), (0.0012, 0.0022 if k % 3 else 0.003, 0.006 if k % 3 else 0.009), black)
    _box(p_ + V3((-0.0106, (r - 0.016) * 0.35, (r - 0.016) * 0.45)), (0.0012, 0.003, (r - 0.012)), black)   # needle
  pl = V3((x_ - 0.03, 0.22, zf + 0.4)); panel(pl, (0.06, 0.15, 0.08), brass, bevel=0.2)   # lubricator body
  for k in range(3):
    q = pl + V3((-0.012, -0.045 + 0.045 * k, 0.04))
    sbar(q, q + V3((0, 0, 0.055)), 0.008, glass, sides=10); turned(q + V3((0, 0, 0.055)), (0, 0, 1), [(0.011, 0.0), (0.011, 0.008), (0.006, 0.012), (0.0, 0.014)], brass, seg=10, cap0=True, cap1=False)
  cb = V3((x_ - 0.04, -0.06, zf + 0.33)); panel(cb, (0.08, 0.16, 0.11), wood, bevel=0.12)   # coil box
  turned(cb + V3((-0.04, 0, 0)), ax, [(0.016, 0.0), (0.016, 0.006), (0.008, 0.01), (0.006, 0.022), (0.0, 0.024)], brass, seg=12, cap0=True, cap1=False)


def mc_pedals(xd, xs, zf, black, rubber, boardm):
  for y in (-0.34, -0.17):
    a_ = V3((xd - 0.08, y, zf + 0.015)); b_ = V3((xd - 0.2, y, zf + 0.2)); sbar(a_, b_, 0.009, black, sides=8)
    panel(b_ + V3((-0.008, 0, 0.01)), (0.016, 0.06, 0.075), rubber, pitch=-0.35, bevel=0.2)
  sbar(V3((xd - 0.12, -0.09, zf + 0.015)), V3((xd - 0.17, -0.09, zf + 0.09)), 0.006, black, sides=6)   # throttle button
  panel(V3(((xs + xd) / 2 + 0.02, 0, zf + 0.0165)), (xd - xs - 0.1, 0.8, 0.004), boardm, bevel=0.2)   # ribbed floor mat


# ---------------------------------------------------------------- underside and engine
def mc_under(xr, xf, xd, xrad, R, zc, zt, cw, black, steel, brass):
  iron = _mat('cast_iron', None, 'metal_plate', 3.0, metal=0.5, target=(0.06, 0.058, 0.055), contrast=0.4, rough=0.6)
  # engine: crankcase and sump below, four cast cylinders in pairs above, priming cups, manifold to the exhaust
  xe0, xe1 = xf - 0.26, xrad - 0.13
  panel(V3(((xe0 + xe1) / 2, 0, zc - 0.07)), (xe1 - xe0, 0.42, 0.2), iron, bevel=0.3)
  panel(V3(((xe0 + xe1) / 2, 0, zc + 0.08)), (xe1 - xe0 + 0.02, 0.34, 0.12), iron, bevel=0.2)
  zb_, zt_ = zc + 0.14, min(zt - 0.12, zc + 0.46)
  for k in range(4):
    x = xe0 + 0.06 + (xe1 - xe0 - 0.12) * k / 3
    pr = [(0.058, 0.0), (0.058, zt_ - zb_ - 0.06)]
    for f in range(4): s0 = 0.03 + f * (zt_ - zb_ - 0.12) / 4; pr += []
    turned(V3((x, 0.02, zb_)), (0, 0, 1), [(0.06, 0.0), (0.06, zt_ - zb_ - 0.05), (0.066, zt_ - zb_ - 0.045), (0.066, zt_ - zb_ - 0.02), (0.05, zt_ - zb_), (0.0, zt_ - zb_)], iron, seg=16, cap0=False, cap1=True)
    turned(V3((x, 0.02, zt_)), (0, 0, 1), [(0.012, -0.004), (0.012, 0.018), (0.018, 0.022), (0.018, 0.03), (0.0, 0.034)], brass, seg=10, cap0=False, cap1=True)   # priming cup
  stube([V3((xe0 + 0.06, 0.09, zb_ + 0.18)), V3((xe1 - 0.06, 0.09, zb_ + 0.18))], 0.022, iron, seg=10, sub=1)   # exhaust manifold
  # exhaust: down from the manifold, under the rails, silencer, tail pipe past the rear axle
  ze = zc - 0.075
  stube([V3((xe0 + 0.02, 0.14, zb_ + 0.16)), V3((xe0 - 0.04, 0.22, zb_ + 0.05)), V3((xe0 - 0.1, 0.24, zc - 0.02)), V3((xe0 - 0.2, 0.24, ze)), V3((xr + 0.95, 0.24, ze))], 0.022, black, seg=10, sub=4)
  turned(V3((xr + 0.9, 0.24, zc - 0.085)), (-1, 0, 0), [(0.03, 0.0), (0.058, 0.03), (0.06, 0.06), (0.06, 0.44), (0.058, 0.47), (0.03, 0.5)], black, seg=18, cap0=True, cap1=True)   # silencer
  stube([V3((xr + 0.4, 0.24, ze)), V3((xr - 0.1, 0.24, ze)), V3((xr - 0.4, 0.22, ze + 0.01))], 0.018, black, seg=8, sub=3)
  # gearbox, prop shaft with its joint, differential on the rear axle
  panel(V3((xd - 0.02, 0, zc - 0.035)), (0.3, 0.26, 0.15), iron, bevel=0.25)
  pa = V3((xd - 0.19, 0, zc - 0.05)); pb = V3((xr + 0.16, 0, R + 0.01)); sbar(pa, pb, 0.024, steel, sides=12)
  for q in (pa, pb): turned(q, (pb - pa).normalized(), [(0.03, -0.025), (0.038, -0.018), (0.038, 0.018), (0.03, 0.025)], black, seg=12, cap0=True, cap1=True)
  turned(V3((xr, 0, R)), (0, 1, 0), [(0.034, -0.17), (0.07, -0.13), (0.105, -0.07), (0.118, 0.0), (0.105, 0.07), (0.07, 0.13), (0.034, 0.17)], iron, seg=20, cap0=True, cap1=True)
  turned(V3((xr + 0.06, 0, R)), (1, 0, 0), [(0.075, 0.0), (0.06, 0.06), (0.042, 0.1), (0.04, 0.12)], iron, seg=16, cap0=False, cap1=True)
  # spring eyes and shackles at both ends of every spring
  for sgn in (-1, 1):
    y = sgn * cw / 2
    for xa in (xr, xf):
      for e in (-1, 1):
        xe = xa + e * 0.45; ze_ = zc - 0.102 + 0.18 * 0.45 ** 2 - 0.0004
        sbar(V3((xe, y - 0.03, ze_)), V3((xe, y + 0.03, ze_)), 0.013, black, sides=10)
        for s_ in (-1, 1): sbar(V3((xe, y + s_ * 0.032, ze_)), V3((xe + e * 0.03, y + s_ * 0.032, zc - 0.05)), 0.006, black, sides=6)


# ---------------------------------------------------------------- pass 2
def mc_radiator_core(xrad, zc, zt):
  """tube-and-fin radiator core with real depth: a dark back plate, vertical water tubes standing 36 mm proud of it and
  horizontal fins 33 mm proud between them (fronts kept apart so no two faces lie in one plane), the cells' fronts
  10 mm behind the shell's rolled lip; tubes and fins are open boxes (front and sides only: the back is the plate)"""
  fin = _mat('core_fin', None, 'metal_plate', 3.0, metal=0.6, target=(0.1, 0.075, 0.045), contrast=0.12, rough=0.5)
  back = _mat('core_back', None, 'metal_plate', 3.0, target=(0.012, 0.011, 0.01), contrast=0.1, rough=0.75)
  M[fin]['tw_texel'] = 0.15; M[back]['tw_texel'] = 0.3   # thin and many: little atlas each, so the body keeps its texels
  y0, y1 = -0.262, 0.262; z0, z1 = zc + 0.06, zt - 0.02
  panel(V3((xrad - 0.008, 0, (z0 + z1) / 2)), (0.02, y1 - y0 + 0.02, z1 - z0 + 0.02), back, bevel=0.05)   # front face at xrad + 0.002
  bm = bmesh.new()
  def obox(xa, xb, ya, yb, za, zb):   # open-backed box: front (x = xb) and four sides
    v = {(i, j, k): bm.verts.new(V3(((xa, xb)[i], (ya, yb)[j], (za, zb)[k]))) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    for q in (((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), ((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)),
              ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1))):
      bm.faces.new([v[k_] for k_ in q])
  nt, nf = 44, 44
  for k in range(nt):   # water tubes, 1.4 mm wide faces
    y = y0 + (y1 - y0) * (k + 0.5) / nt; obox(xrad, xrad + 0.036, y - 0.0016, y + 0.0016, z0, z1)
  for k in range(nf):   # fins
    z = z0 + (z1 - z0) * (k + 0.5) / nf; obox(xrad, xrad + 0.033, y0, y1, z - 0.0007, z + 0.0007)
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('radiator_core'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('radiator_core', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, fin)


def mc_paint_coat(name):
  """hand-finished coach lacquer: a slow waviness across the panels (a few tenths of a mm over a hand span, the board
  and filler under the paint) and a fine orange peel, both in the normal so reflections wander; no colour change"""
  def h_(n, L, uv):
    g, X, Y, Z = _geo(n, L)
    w = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], w.inputs['Vector']); w.inputs['Scale'].default_value = 3.5; w.inputs['Detail'].default_value = 1.0
    p = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], p.inputs['Vector']); p.inputs['Scale'].default_value = 220.0; p.inputs['Detail'].default_value = 2.0
    return _mth(n, L, 'ADD', _mth(n, L, 'MULTIPLY', w.outputs['Fac'], 0.004), _mth(n, L, 'MULTIPLY', p.outputs['Fac'], 0.00006))
  return _detail(name, h_, strength=1.0, dist=1.0)   # heights in metres: the Bump node MULTIPLIES height by Distance (see LESSONS 16 Dec)


def mc_hood_pull(name, bows, ye):
  """hood cloth under tension: diagonal pull wrinkles fanning from each bow's ends toward the slack spans, a taut ridge
  over each bow, short drag wrinkles where the bound side edges are tacked down (ye = the half-width of the top)"""
  def h_(n, L, uv):
    g, X, Y, Z = _geo(n, L); ay = _mth(n, L, 'ABSOLUTE', Y); edge = _smooth(n, L, ay, ye * 0.55, ye * 0.95, 0.0, 1.0); tot = None
    for b_ in bows:
      dx = _mth(n, L, 'SUBTRACT', X, b_); adx = _mth(n, L, 'ABSOLUTE', dx)
      near = _mth(n, L, 'MULTIPLY', _smooth(n, L, adx, 0.015, 0.22, 1.0, 0.0), edge)
      ph = _mth(n, L, 'ADD', adx, _mth(n, L, 'MULTIPLY', ay, 0.8))   # lines running in from the bow end at about 50 deg
      wr = _mth(n, L, 'MULTIPLY', _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', ph, 2 * math.pi / 0.055)), near)
      ridge = _smooth(n, L, adx, 0.0, 0.02, 1.0, 0.0)
      t_ = _mth(n, L, 'ADD', _mth(n, L, 'MULTIPLY', wr, 0.0028), _mth(n, L, 'MULTIPLY', ridge, 0.002))
      tot = t_ if tot is None else _mth(n, L, 'ADD', tot, t_)
    drag = _mth(n, L, 'MULTIPLY', _mth(n, L, 'SINE', _mth(n, L, 'MULTIPLY', X, 2 * math.pi / 0.06)), _smooth(n, L, ay, ye * 0.86, ye * 1.02, 0.0, 1.0))
    return _mth(n, L, 'ADD', tot, _mth(n, L, 'MULTIPLY', drag, 0.0025))
  return _detail(name, h_, strength=1.0, dist=1.0)


def mc_tyre_load(o, c, R, a_, sq):
  """a loaded tyre: c is already sq lower than an unloaded wheel, so the tread is clamped flat at the ground (z = 0)
  over the contact patch and the lower sidewalls bulge out along the axle, most at the bottom"""
  mw = o.matrix_world; mi = mw.inverted(); a_ = V3(a_).normalized()
  for v in o.data.vertices:
    w = mw @ v.co; d = w - c; ay = d.dot(a_); low = max(0.0, min(1.0, (c.z - w.z - 0.2) / (R - 0.2))); low = low * low * (3 - 2 * low)
    w = w + a_ * (ay * 0.14 * low)
    if w.z < 0.0: w.z = 0.0
    v.co = mi @ w
  o.data.update(); return o


def mc_tyre_dust(name):
  """road dust on the lower tyre (world height, patchy) and a pale band on the outer sidewall, over the shader's
  groove dust"""
  def c_(n, L, uv, base_):
    g, X, Y, Z = _geo(n, L)
    nz = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 18.0; nz.inputs['Detail'].default_value = 5.0
    low = _mth(n, L, 'MULTIPLY', _smooth(n, L, Z, 0.02, 0.2, 0.55, 0.0), _smooth(n, L, nz.outputs['Fac'], 0.4, 0.7, 0.25, 1.0))
    return _mixc(n, L, base_, low, (0.2, 0.17, 0.13), 'MIX')
  return _detail(name, None, colour=c_)

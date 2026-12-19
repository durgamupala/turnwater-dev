# Hand tools (exec'd by devices/make.py). Each tool lies at rest on a surface the way it is put down (on its side), so
# photos, stability and contact checks see it as real ones are seen. Measured proportions in the comments.

def _wood(name, asset, tint=None, sat=None, gain=1.0):
  return scan_mat(name, asset, '2k', rough_min=0.45, tint=tint, sat=sat, gain=gain, spec=0.18)   # dev3d: 0.3 turned handle tops grey in sun

def _nail(nm, parent, loc, yaw, L=0.075, r=0.00165):
  # common wire nail: 3.3 mm shank, 7 mm flat head, diamond point; lies on its side (head keeps it slightly tilted)
  n = content(nm, 'wire nail 75 mm', 'part', ['hold', 'hammer_in', 'pull_out'], parent, loc, (0, 0, yaw), length_m=L)
  st = mat_once('nail', lambda: flat_mat('nail bright steel metal', (0.55, 0.55, 0.56), rough=0.35, metal=1.0))
  pts = [Vector((0.0012, 0, 0.0035)), Vector((L - 0.006, 0, 0.0035))]
  mesh_obj(n.name + '_shank', bm_tube(pts, r, 10), st, parent=n)
  h_ = bm_lathe([(0, 0), (0.0035, 0), (0.0035, 0.0012), (0, 0.0012)], 20)
  for v in h_.verts: v.co = Vector((-v.co.z, v.co.y, v.co.x + 0.0035))
  mesh_obj(n.name + '_head', h_, st, parent=n)
  tip = bm_lathe([(r, 0), (0, 0.006)], 4)
  for v in tip.verts: v.co = Vector((L - 0.006 + v.co.z, v.co.y, v.co.x + 0.0035))
  mesh_obj(n.name + '_point', tip, st, parent=n); return n

def claw_hammer():
  # 16 oz curved-claw hammer: 330 mm overall, head 130 mm face to claw tip, 30 mm face, hickory handle 34 x 25 mm oval.
  # Lies on its side: x = handle (butt at 0), y = head axis (face toward -y), z = up.
  global KIND; L = 0.33; xh = L - 0.02; zc = 0.0135
  steel = flat_mat('drop forged steel metal', (0.30, 0.30, 0.31), rough=0.4, metal=1.0)   # precheck: bright grimed head read as cast
  face_m = flat_mat('polished face steel metal', (0.62, 0.62, 0.63), rough=0.16, metal=1.0)
  wood = _wood('hickory handle', 'ash_veneer', tint=(0.68, 0.53, 0.38), sat=0.9)   # oiled hickory is amber, not raw ash (dev3d: handles read white)
  X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
  # head body: rings along y; a = half size along x (eye length), b = half width (z)
  prof = [(-0.066, 0.0125, 0.0125, 2.0), (-0.064, 0.0148, 0.0148, 2.0), (-0.050, 0.0150, 0.0150, 2.0), (-0.044, 0.0128, 0.0128, 2.0),
          (-0.030, 0.0105, 0.0110, 2.4), (-0.019, 0.0150, 0.0128, 3.0), (0.019, 0.0155, 0.0130, 3.0), (0.028, 0.0100, 0.0130, 3.0)]
  rings = [sec_ring((xh, y, zc), X, Z, a, b, p, 32) for y, a, b, p in prof]
  parts = [mesh_obj(ID + '_head', bm_loft(rings), steel, grain=1)]
  parts.append(mesh_obj(ID + '_face', bm_loft([sec_ring((xh, -0.0662, zc), X, Z, 0.0125, 0.0125, 2, 32), sec_ring((xh, -0.0668, zc), X, Z, 0.0118, 0.0118, 2, 32)]), face_m))
  # claw: two tines curving back toward the handle (radius 85 mm), V slot widening 1 -> 6 mm toward the tips
  Rc = 0.085; nseg = 9
  for side in (-1, 1):
    rr = []
    for i in range(nseg + 1):
      th = math.radians(48) * i / nseg; c = Vector((xh - Rc * (1 - math.cos(th)), 0.026 + Rc * math.sin(th), 0))
      tang = Vector((-math.sin(th), math.cos(th), 0)); nrm = Vector((math.cos(th), math.sin(th), 0))
      gap = 0.0006 + 0.0028 * (i / nseg) ** 1.3; tw_ = 0.0124 - gap - 0.0015 * (i / nseg)   # each tine's width (z)
      thick = 0.0095 * (1 - 0.55 * (i / nseg)) if i < nseg else 0.0025
      cz = zc + side * (gap + tw_ / 2) * 1.0
      c.z = cz; rr.append(sec_ring(c, nrm, Z, thick / 2, tw_ / 2, 2.6, 20))
    parts.append(mesh_obj(ID + '_claw%d' % side, bm_loft(rr), steel))
  # handle: oval, swelling to a grip near the butt, slimmer neck below the head; enters the eye
  hs = [(0.0, 0.0150, 0.0112), (0.004, 0.0170, 0.0128), (0.05, 0.0178, 0.0132), (0.12, 0.0165, 0.0124), (0.20, 0.0140, 0.0110), (0.27, 0.0135, 0.0105), (xh + 0.006, 0.0150, 0.0110)]
  hr = [sec_ring((x, 0, zc + (0.0132 - b) * 0.0), Y, Z, a, b, 2.2, 28) for x, a, b in hs]
  parts.append(mesh_obj(ID + '_handle', bm_loft(hr), wood, grain=0))
  finish_static(parts); info['parts'] += ['head', 'face', 'claws', 'handle']
  tool_point('hold', (0.07, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power', hand='right')
  tool_point('strike', (xh, -0.0668, zc), 'strike', normal=[0, -1, 0], face_d=0.025)
  th = math.radians(44); tool_point('pull', (xh - Rc * (1 - math.cos(th)), 0.026 + Rc * math.sin(th), zc), 'pull', slot_axis=[0, 0, 1], slot_mm=[1.5, 8])
  for k, (x, y, yaw) in enumerate(((0.12, -0.075, 0.25), (0.16, -0.09, -0.15), (0.20, -0.07, 0.4), (0.10, -0.10, 0.05), (0.21, -0.105, -0.3))):
    _nail('nail%d' % k, ROOT, (x, y, 0.0), yaw)
  KIND = 'tool'; era_meta(era='VI', type='hammer', mass_kg=0.62, head_kg=0.45, front=[0, -1], rest='side')
R_['claw_hammer'] = claw_hammer

def iron_hatchet():
  # hand-forged iron hatchet (era III, first iron): 380 mm haft, 150 mm head, 85 mm bearded bit, 24 mm thick at the eye
  # tapering to a ground edge. Lies flat: x = haft (butt at 0), head at the far end, bit toward -y, z up.
  global KIND; Lh = 0.38; zc = 0.0125; hx = Lh - 0.028
  iron = scan_mat('forged iron rust scale', 'rusty_metal_02', '2k', rough_min=0.62, sat=0.4, target=(0.22, 0.20, 0.18), spec=0.3)
  edge_m = flat_mat('ground iron edge metal', (0.47, 0.45, 0.42), rough=0.45, metal=1.0)
  wood = _wood('ash haft', 'ash_veneer', tint=(0.55, 0.42, 0.30), sat=0.8)   # dev3d: haft read near-white beside real hatchets (old oiled ash, hand-darkened)
  # head plate: v along -y from poll (y=+0.035) to the edge (y=-0.115 - beard bulge); u across x
  NU, NV = 14, 26
  def xr(v):   # half width along x at depth v (0 poll .. 1 edge): eye 0.034, neck 0.026, flaring bit 0.088 wide
    return 0.017 if v < 0.3 else (0.017 - 0.004 * (v - 0.3) / 0.2 if v < 0.5 else 0.013 + 0.031 * ((v - 0.5) / 0.5) ** 1.5)
  def yy(u, v):
    edge = -0.112 - 0.010 * (1 - (2 * u - 1) ** 2) - 0.012 * max(0, 0.5 - u)   # curved bit, slight beard toward the haft
    return 0.035 + v * (edge - 0.035)
  def th(v):   # thickness: 24 mm at the eye, wedge down to 1 mm at the edge
    return 0.024 if v < 0.3 else max(0.0009, 0.024 * (1 - (v - 0.3) / 0.7) ** 1.25)
  def head_grid(v0, v1, mat, nm):
    bm = bmesh.new(); top = [[None] * (NU + 1) for _ in range(NV + 1)]; bot = [[None] * (NU + 1) for _ in range(NV + 1)]
    for j in range(NV + 1):
      v = v0 + (v1 - v0) * j / NV
      for i in range(NU + 1):
        u = i / NU; x = hx + (2 * u - 1) * xr(v); y = yy(u, v); t = th(v) * (1 - 0.25 * (2 * u - 1) ** 4)
        top[j][i] = bm.verts.new((x, y, zc + t / 2)); bot[j][i] = bm.verts.new((x, y, zc - t / 2))
    for j in range(NV):
      for i in range(NU):
        bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i])); bm.faces.new((bot[j][i], bot[j + 1][i], bot[j + 1][i + 1], bot[j][i + 1]))
    for j in range(NV):
      bm.faces.new((top[j][0], top[j + 1][0], bot[j + 1][0], bot[j][0])); bm.faces.new((top[j][NU], bot[j][NU], bot[j + 1][NU], top[j + 1][NU]))
    for i in range(NU):
      bm.faces.new((top[0][i], bot[0][i], bot[0][i + 1], top[0][i + 1])); bm.faces.new((top[NV][i], top[NV][i + 1], bot[NV][i + 1], bot[NV][i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    for v_ in bm.verts: v_.co.z += 0.0006 * noise.noise(v_.co * 180)   # hammer marks
    return mesh_obj(ID + '_' + nm, bm, mat)
  parts = [head_grid(0.0, 0.9, iron, 'head'), head_grid(0.9, 1.0, edge_m, 'bit')]
  # haft: slightly swelled at the butt (knob), oval 32 x 24 mm, a gentle S in plan
  hs = [(0.0, 0.0175, 0.0108), (0.012, 0.0185, 0.0118), (0.035, 0.0150, 0.0110), (0.14, 0.0158, 0.0118), (0.26, 0.0150, 0.0115), (Lh, 0.0150, 0.0110)]
  hr = [sec_ring((x, 0.006 * math.sin(x / Lh * math.pi * 2), zc + 0.0005 - 0.0125 + b), Vector((0, 1, 0)), Vector((0, 0, 1)), a, b, 2.2, 28) for x, a, b in hs]
  parts.append(mesh_obj(ID + '_haft', bm_loft(hr), wood, grain=0))
  finish_static(parts); info['parts'] += ['head', 'bit', 'haft']
  tool_point('hold', (0.06, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  ey = yy(0.5, 1.0); tool_point('chop', (hx, ey, zc), 'chop', edge=[[hx - 0.04, yy(0.05, 1.0), zc], [hx + 0.04, yy(0.95, 1.0), zc]], blade_normal=[0, 0, 1], cut_dir=[0, -1, 0])
  tool_point('split', (hx, ey, zc), 'split', wedge_deg=round(math.degrees(2 * math.atan(0.012 / 0.1)), 1))
  # what comes with it: a whetstone to keep the edge (sandstone bar)
  n = content('whetstone', 'sandstone whetstone', 'tool', ['hold', 'sharpen', 'wet'], ROOT, (0.20, -0.10, 0.0), (0, 0, 0.35), grit='medium')
  st = mat_once('whetstone', lambda: scan_mat('whetstone sandstone', 'rock_04', '1k', rough_min=0.7, sat=0.6, target=(0.36, 0.33, 0.28), spec=0.2))   # 18 Dec: near-black bar darkened the frame centre (centre_luma z -2.9 vs checked refs); real sandstone whetstones are pale grey-buff. precheck 13 Dec: flat grey box read as CG
  wb = bm_box(0.15, 0.038, 0.022, (0, 0, 0.011), bevel=0.004, seg=3)
  bmesh.ops.subdivide_edges(wb, edges=[e for e in wb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and min(e.verts[0].co.z, e.verts[1].co.z) > 0.02], cuts=8, use_grid_fill=True)
  for v in wb.verts:   # sharpening hollow worn into the top face, deepest mid-length (2 mm)
    if v.co.z > 0.0215: v.co.z -= 0.002 * max(0.0, 1 - (v.co.x / 0.075) ** 2) * max(0.0, 1 - (v.co.y / 0.019) ** 2)
  mesh_obj(n.name + '_stone', wb, st, parent=n)
  KIND = 'tool'; era_meta(era='III', type='axe', mass_kg=0.95, head_kg=0.7, front=[0, -1], rest='side')
R_['iron_hatchet'] = iron_hatchet

def _old_steel(name, base, n=1024, rust=1.0):
  """used carbon-steel plate: brushed streaks along U, cloudy dull patches where hands and oil have been, a few small
  rust freckles (baked, metallic)"""
  g = np.random.default_rng(SEED + len(name) + 7).normal(0, 1, (n, n)).astype(np.float32)
  k = 48; c = np.cumsum(np.pad(g, ((0, 0), (k, 0)), mode='wrap'), 1); st = (c[:, k:] - c[:, :-k]) / math.sqrt(k); st = (st - st.mean()) / (st.std() + 1e-6)
  gg = np.random.default_rng(SEED + 91); cloud = _k1_smooth(gg, n, 5) + 0.5 * _k1_smooth(gg, n, 13); cloud = (cloud - cloud.mean()) / (cloud.std() + 1e-6)
  fr = np.clip(_k1_smooth(gg, n, 61) * 1.0 + 0.6 * _k1_smooth(gg, n, 9) - 1.7, 0, 1); fr = np.clip(fr * 4, 0, 1) * rust
  col = np.array(base, np.float32)[None, None, :] * (1 + 0.04 * st[..., None]) * (1 - 0.13 * np.clip(cloud, -1, 2)[..., None])
  col = col * (1 - fr[..., None]) + np.array((0.24, 0.13, 0.07), np.float32)[None, None, :] * fr[..., None]
  r = np.clip(0.44 + 0.05 * st + 0.07 * cloud + 0.35 * fr, 0.3, 0.85).astype(np.float32)
  m = image_mat(name, np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r, metal=1.0, spec=0.5); m['tile'] = 0.25; return m

def hand_saw():
  # carpenter's handsaw (era V): 550 mm taper-ground blade, 0.9 mm thick, 115 mm at the heel, 65 mm at the toe,
  # 8 points per inch, closed beech handle with three brass saw screws. Lies flat; heel on the handle, toe on the table.
  global KIND; Lb = 0.55; t = 0.0009; pitch = 0.0254 / 8; toothh = 0.0026
  blade = mat_once('sawsteel', lambda: _old_steel('saw blade steel', (0.50, 0.50, 0.50)))   # 14 Dec: clean brushed blade read as a mirror beside the real control's dull, spotted plate
  wood = _wood('beech handle', 'ash_veneer', tint=(0.62, 0.45, 0.30), sat=0.7)   # varnished, aged beech (fine_grained_wood read orange and rough)
  brass = flat_mat('brass screw metal', (0.62, 0.47, 0.22), rough=0.3, metal=1.0)
  # blade outline (x along blade, y up): teeth along y=0, straight back tapering heel -> toe, nib near the toe
  outl = [(0.0, 0.115), (0.0, toothh)]
  n_t = int((Lb - 0.004) / pitch)
  for k in range(n_t):
    x0 = 0.002 + k * pitch; outl += [(x0 + pitch * 0.6, 0.0), (x0 + pitch, toothh)]   # rip/crosscut tooth: steep front, raked back
  outl += [(Lb, toothh), (Lb, 0.065), (0.30, 0.093)]
  zc = 0.011
  parts = [mesh_obj(ID + '_blade', bm_extrude_outline(outl, zc - t / 2, zc + t / 2), blade)]
  hd = [(0.025, -0.004), (-0.02, -0.014), (-0.09, -0.012), (-0.125, 0.008), (-0.134, 0.04), (-0.118, 0.07), (-0.112, 0.10), (-0.118, 0.128), (-0.094, 0.152), (-0.04, 0.150), (0.025, 0.125)]
  hole = [(-0.022, 0.03), (-0.074, 0.032), (-0.088, 0.05), (-0.076, 0.085), (-0.066, 0.108), (-0.036, 0.108), (-0.022, 0.084)]
  def _chaikin(pts, n=2):   # cut corners twice: a real handle is all curves (the straight polygon read as a cut-out)
    for _ in range(n): pts = [q for i in range(len(pts)) for a_, b_ in [(pts[i], pts[(i + 1) % len(pts)])] for q in ((0.75 * a_[0] + 0.25 * b_[0], 0.75 * a_[1] + 0.25 * b_[1]), (0.25 * a_[0] + 0.75 * b_[0], 0.25 * a_[1] + 0.75 * b_[1]))]
    return pts
  hd = _chaikin(hd); hole = _chaikin(hole)
  hb = bm_extrude_outline(hd, zc - 0.011, zc + 0.011, holes=[hole])
  bmesh.ops.bevel(hb, geom=[e for e in hb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=0.004, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)
  parts.append(mesh_obj(ID + '_handle', hb, wood, grain=1))
  for k, (x, y) in enumerate(((-0.005, 0.02), (-0.005, 0.10), (0.012, 0.06))):
    for s_ in (-1, 1):
      d_ = bm_lathe([(0, 0), (0.0065, 0), (0.0065, 0.0012), (0.004, 0.002), (0, 0.002)], 24)
      for v in d_.verts: v.co = Vector((v.co.x + x, v.co.y + y, zc + s_ * (0.011 + v.co.z)))
      parts.append(mesh_obj(ID + '_screw%d%d' % (k, s_ + 1), d_, brass))
  parts = [weld(parts)]   # blade sits in the handle's kerf, screws through both: one rigid solid
  finish_static(parts); info['parts'] += ['blade', 'handle', 'screws']
  tool_point('hold', (-0.103, 0.075, zc), 'hold', grip_axis=[-0.2, 1, 0], grip='handsaw')
  tool_point('cut', (Lb / 2, 0.0, zc), 'cut', edge=[[0.01, 0.0, zc], [Lb - 0.01, 0.0, zc]], blade_normal=[0, 0, 1], cut_dir=[0, -1, 0], tpi=8)
  # lay it down: tilt about y so the toe's lower face touches the surface too
  ang = math.atan2(zc - t / 2, Lb - 0.025)   # pivot on the handle's front-bottom edge (x 0.025, z 0)
  place_all(Matrix.Translation((0.025, 0, 0)) @ Matrix.Rotation(ang, 4, 'Y') @ Matrix.Translation((-0.025, 0, 0)))
  n = content('pencil', "carpenter's pencil", 'tool', ['hold', 'mark', 'sharpen'], ROOT, (0.22, 0.14, 0.0), (0, 0, 0.12), lead='graphite')
  red = _wood('cedar pencil varnished', 'ash_veneer', tint=(0.60, 0.42, 0.27), sat=0.6)   # 14 Dec: plain cedar; the bright red pencil pulled the saw shot off its real photos (no pencil: PASS)
  pb = bm_box(0.175, 0.012, 0.0065, (0, 0, 0.00325), bevel=0.0015, seg=2); mesh_obj(n.name + '_body', pb, red, parent=n, grain=0)
  tipb = bm_box(0.014, 0.004, 0.0018, (0.0945, 0, 0.00325), bevel=0.0005); mesh_obj(n.name + '_lead', tipb, flat_mat('graphite', (0.05, 0.05, 0.055), rough=0.4, metal=0.3), parent=n)
  KIND = 'tool'; era_meta(era='V', type='saw', mass_kg=0.6, front=[0, -1], rest='side')
R_['hand_saw'] = hand_saw

def _metal(name, rgb, rough=0.35):
  return mat_once(name, lambda: flat_mat(name + ' metal', rgb, rough=rough, metal=1.0, spec=0.5))

def _bronze_patina(name, seed=7, n=512):
  # 18 Dec eye call: the knife read as a modern gold paring knife. Excavated/kept cast bronze = dull brown metal with
  # pitted, patchy green-brown patina (refs: Afanasievo, Malia, Zhou daggers). Baked into images (survives glTF).
  def mk():
    g = np.random.default_rng(seed)
    def wn(k):
      c = g.normal(0, 1, (k, k)).astype(np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32) * k / n; y0, x0 = y.astype(int), x.astype(int)
      ty, tx = y - y0, x - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
      return (c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty
    lo_, mid, hi = wn(5), wn(18), wn(70)
    m_ = np.clip((0.7 * lo_ + 0.3 * mid + 0.08 * hi - 0.15) * 1.3, 0, 1)[..., None]   # verdigris patches
    pit = (g.random((n, n)) < 0.0012).astype(np.float32); pit = np.clip(pit + np.roll(pit, 1, 0) + np.roll(pit, 1, 1), 0, 1)
    metal_c = np.array((0.13, 0.10, 0.065), np.float32) * (1 + 0.22 * mid[..., None] + 0.05 * hi[..., None])
    green = np.array((0.075, 0.115, 0.075), np.float32) * (1 + 0.15 * hi[..., None])
    col = metal_c * (1 - m_) + green * m_
    col = col * (1 - 0.55 * pit[..., None]) * (1 - 0.25 * np.clip(-hi, 0, 1)[..., None])
    col = np.clip(col, 0, 1); col = np.where(col <= 0.0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - 0.055)
    rgba = np.dstack([col.astype(np.float32), np.ones((n, n), np.float32)])
    r = np.clip(0.58 + 0.3 * m_[..., 0] + 0.1 * hi + 0.2 * pit, 0.3, 1).astype(np.float32)
    nrm = height_to_normal(0.25 * mid + 0.12 * hi - 0.6 * pit, 1.0).astype(np.float32)
    m = image_mat(name, rgba, r, metal=0.35, spec=0.35, nrm=nrm); m['tile'] = 0.3; return m
  return mat_once(name, mk)

def bronze_knife():
  # cast bronze knife-dagger (era III): leaf blade 150 mm with a raised midrib (diamond section, concave flanks), cast
  # in one with a crescent shoulder, ribbed oval grip and disc pommel; two rivets through the shoulder; 260 mm overall.
  # With a thick leather sheath bound with three cord wraps. Lies flat, edge toward -y.
  global KIND; parts = []; zc = 0.0085
  bronze = _bronze_patina('cast bronze patina')
  L = 0.15
  def w(t): return max(0.0004, 0.0165 * max(0.0, 1 - t ** 1.8) ** 0.9 * (1 + 0.25 * math.sin(math.pi * t)))
  rows = [sec_ring((0.004 + L * t, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), w(t), max(0.0004, 0.0032 * (1 - 0.75 * t)), 0.9, 24) for t in [j / 30 for j in range(31)]]
  bl = mesh_obj(ID + '_blade', bm_loft(rows), bronze); parts.append(bl)
  # hilt stations: x, half width (y), half height (z)
  st_ = [(-0.108, 0.006, 0.004), (-0.106, 0.015, 0.0075), (-0.101, 0.016, 0.008), (-0.096, 0.012, 0.0072), (-0.092, 0.0082, 0.0068),
         (-0.080, 0.0088, 0.0072), (-0.077, 0.0097, 0.0079), (-0.074, 0.0088, 0.0072), (-0.058, 0.0084, 0.0069), (-0.055, 0.0094, 0.0077),
         (-0.052, 0.0084, 0.0069), (-0.036, 0.0088, 0.0072), (-0.033, 0.0098, 0.0079), (-0.030, 0.0090, 0.0073), (-0.018, 0.0105, 0.0072),
         (-0.010, 0.019, 0.0058), (-0.002, 0.021, 0.0050), (0.006, 0.0185, 0.0040), (0.012, 0.0165, 0.0030)]
  hilt = mesh_obj(ID + '_grip', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), a, b, 2.4, 32) for x, a, b in st_]), bronze); parts.append(hilt)
  for k, y in enumerate((0.011, -0.011)):
    rv = bm_lathe([(0, 0), (0.0024, 0), (0.0024, 0.0004), (0.0019, 0.0009), (0, 0.0011)], 16); bmesh.ops.translate(rv, verts=rv.verts, vec=(-0.002, y, zc + 0.0047)); parts.append(mesh_obj(ID + '_rivet%d' % k, rv, bronze))
  finish_static(parts); info['parts'] += ['blade', 'grip', 'rivets']
  tool_point('hold', (-0.055, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('cut', (0.08, -0.015, zc), 'cut', edge=[[0.03, -0.0165, zc], [0.13, -0.008, zc]], blade_normal=[0, 0, 1], cut_dir=[0, -1, 0])
  n = content('sheath', 'leather knife sheath', 'tool', ['sheathe', 'draw', 'wear'], ROOT, (0.03, -0.075, 0.0), (0, 0, 0.06))
  def sw(t): return 0.026 * (1 - 0.82 * t ** 2) + 0.0025
  def sh_(t): return 0.0072 * (1 - 0.45 * t)
  zs = 0.0076; Ls = 0.17
  rows = [sec_ring((Ls * t, 0, zs), Vector((0, 1, 0)), Vector((0, 0, 1)), sw(t), sh_(t), 2.2, 32) for t in [j / 24 for j in range(25)]]
  leather = mat_once('sheathm', lambda: scan_mat('sheath leather', 'brown_leather', '1k', rough_min=0.55, spec=0.3, sat=0.4, gain=1.1))
  shp = [mesh_obj(n.name + '_leather', bm_loft(rows), leather, parent=n)]
  cord = mat_once('sheathcord', lambda: flat_mat('rawhide cord binding', (0.08, 0.06, 0.04), rough=0.8, spec=0.25))
  for k, t in enumerate((0.1, 0.42, 0.72)):
    bd = bm_loft([sec_ring((Ls * t + dx, 0, zs), Vector((0, 1, 0)), Vector((0, 0, 1)), sw(t) * 1.04 + 0.0006, sh_(t) * 1.03, 2.2, 32) for dx in (-0.0035, 0.0, 0.0035)])
    shp.append(mesh_obj(n.name + '_cord%d' % k, bd, cord, parent=n))
  # stitched welt along the back edge: a rolled seam you can see
  wpts = [Vector((Ls * t, sw(t) * 0.97, zs)) for t in [j / 20 for j in range(1, 20)]]
  shp.append(mesh_obj(n.name + '_welt', bm_tube(wpts, 0.0016, 8), leather, parent=n))
  weld(shp)
  KIND = 'tool'; era_meta(era='III', type='knife', mass_kg=0.2, front=[0, -1], rest='side')
R_['bronze_knife'] = bronze_knife

def bronze_hammer():
  # cast bronze smith's hammer (era III, sheet-metal work): a 92 mm head of cast tin-bronze, 30 x 32 mm section with a
  # cast oval eye, one broad slightly domed face (32 mm, rim mushroomed by use) and one narrow rounded cross-peen for
  # stretching sheet; an ash haft 300 mm, 28 x 22 mm oval, wedged through the eye. Comes with what it works: a hammered
  # bronze sheet blank and three cast rivets. Lies on its side like the claw hammer: x = haft, y = head (face -y).
  global KIND; L = 0.30; xh = L - 0.022; zc = 0.016
  bronze = _metal('cast bronze metal', (0.44, 0.30, 0.15), 0.38)
  bright = _metal('worked bronze face metal', (0.62, 0.45, 0.25), 0.22)
  wood = _wood('ash haft', 'ash_veneer', tint=(0.68, 0.53, 0.38), sat=0.9)
  X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
  # head: rings along y (a = half size along x, b = half size along z): broad face at -y, swell round the eye, peen at +y
  prof = [(-0.046, 0.0150, 0.0150, 2.2), (-0.0445, 0.0172, 0.0168, 2.6), (-0.040, 0.0160, 0.0155, 3.0), (-0.024, 0.0148, 0.0150, 3.2),
          (-0.012, 0.0168, 0.0158, 3.0), (0.012, 0.0168, 0.0158, 3.0), (0.024, 0.0146, 0.0148, 3.2), (0.036, 0.0120, 0.0145, 3.0),
          (0.042, 0.0070, 0.0140, 2.4), (0.0455, 0.0030, 0.0128, 2.0)]
  parts = [mesh_obj(ID + '_head', bm_loft([sec_ring((xh, y, zc), X, Z, a, b, p, 32) for y, a, b, p in prof]), bronze)]
  parts.append(mesh_obj(ID + '_face', bm_loft([sec_ring((xh, -0.0462, zc), X, Z, 0.0146, 0.0146, 2.2, 32), sec_ring((xh, -0.0470, zc), X, Z, 0.0120, 0.0120, 2.0, 32)]), bright))
  # haft: oval, slight swell at the grip, slimmer neck, enters the eye and ends 6 mm proud of the far side with a wedge
  hs = [(0.0, 0.0125, 0.0100), (0.004, 0.0142, 0.0112), (0.06, 0.0148, 0.0114), (0.15, 0.0132, 0.0104), (0.24, 0.0120, 0.0098), (xh + 0.006, 0.0118, 0.0096)]
  parts.append(mesh_obj(ID + '_haft', bm_loft([sec_ring((x, 0, zc), Y, Z, a, b, 2.2, 28) for x, a, b in hs]), wood, grain=0))
  parts.append(mesh_obj(ID + '_wedge', bm_box(0.003, 0.016, 0.016, (xh + 0.0175, 0, zc), bevel=0.0008), mat_once('wedgeoak', lambda: flat_mat('oak wedge', (0.30, 0.20, 0.11), rough=0.6, spec=0.3))))
  parts = [weld(parts)]
  finish_static(parts); info['parts'] += ['bronze head', 'worked face', 'ash haft', 'wedge']
  tool_point('hold', (0.07, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power', hand='right')
  tool_point('strike', (xh, -0.0470, zc), 'strike', normal=[0, -1, 0], face_d=0.024)
  # what it works: a sheet blank (hammered thin, edges ragged) and three rivets
  sh = content('sheet', 'bronze sheet blank 80 x 55 mm', 'part', ['hold', 'hammer'], ROOT, (0.13, -0.10, 0.0), (0, 0, 0.3), thickness_mm=1.2)
  sb = rrect_slab(0.08, 0.055, 0.0012, 0.008, 0.0, (0, 0, 0)); mesh_obj(sh.name + '_blank', sb, bronze, parent=sh, smooth=False)   # smooth shading on a 1.2 mm slab read as a pillow
  for k, (x, y) in enumerate(((0.06, -0.075), (0.075, -0.085), (0.21, -0.08))):
    rv = content('rivet%d' % k, 'cast bronze rivet 14 mm', 'part', ['hold', 'rivet'], ROOT, (x, y, 0.0), (0, 0, k * 0.9), length_m=0.014)
    b_ = bm_lathe([(0, 0), (0.0022, 0), (0.0022, 0.0105), (0.0040, 0.0108), (0.0040, 0.0140), (0, 0.0145)], 14)
    for v in b_.verts: v.co = Vector((v.co.z, v.co.y, v.co.x + 0.0040))   # lying on its side: axis along x, head keeps it propped
    mesh_obj(rv.name + '_body', b_, bronze, parent=rv)
  KIND = 'tool'; era_meta(era='III', type='smith_hammer', mass_kg=0.55, head_kg=0.42, rest='side', note='smith hammer for bronze sheet: cauldrons, armour, ornaments')
R_['bronze_hammer'] = bronze_hammer

def _wood_chisel_v1():
  # bevel-edged firmer chisel (era IV): 25 mm steel blade 120 mm long, 25 deg ground bevel, brass ferrule, ash
  # handle with a leather washer; 290 mm overall. Lies on its back, bevel up.
  global KIND; parts = []; zc = 0.014; st = _metal('chisel steel', (0.46, 0.46, 0.47), 0.38)
  bw, bt, bl0, bl1 = 0.025, 0.005, 0.165, 0.285
  prof = [(bl0, -bw / 2), (bl1 - 0.0005, -bw / 2), (bl1, -bw / 2 + 0.002), (bl1, bw / 2 - 0.002), (bl1 - 0.0005, bw / 2), (bl0, bw / 2)]
  bb = bm_extrude_outline(prof, zc - 0.0125, zc - 0.0125 + bt)   # lies on its back: flat face down on the surface
  for v in bb.verts:   # ground bevel: top face slopes to the edge over the last 11 mm (25 deg)
    if v.co.z > zc - 0.0125 + bt * 0.5 and v.co.x > bl1 - 0.011: v.co.z = zc - 0.0125 + 0.0003 + (bt - 0.0003) * (bl1 - v.co.x) / 0.011
  parts.append(mesh_obj(ID + '_blade', bb, st))
  parts.append(mesh_obj(ID + '_neck', bm_tube([Vector((0.13, 0, zc - 0.003)), Vector((bl0 + 0.002, 0, zc - 0.009))], 0.0055, 12), st))
  parts.append(mesh_obj(ID + '_ferrule', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0125, 0.0125, 2, 24) for x in (0.118, 0.132)]), _metal('ferrule brass', (0.62, 0.47, 0.22), 0.3)))
  parts.append(mesh_obj(ID + '_washer', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0128, 0.0128, 2, 24) for x in (0.110, 0.118)]), mat_once('washer', lambda: flat_mat('leather washer', (0.20, 0.12, 0.07), rough=0.6))))
  hr = [sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), r, r, 2.3, 24) for x, r in ((0.0, 0.010), (0.006, 0.0135), (0.04, 0.0140), (0.08, 0.0128), (0.110, 0.0118))]
  parts.append(mesh_obj(ID + '_handle', bm_loft(hr), _wood('chisel ash handle', 'ash_veneer', tint=(0.68, 0.53, 0.38), sat=0.9), grain=0))   # grain_u turn now in make.py mesh_obj
  finish_static(parts); info['parts'] += ['blade', 'neck', 'ferrule', 'washer', 'handle']
  tool_point('hold', (0.05, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('cut', (bl1, 0, zc - 0.0125 + 0.0003), 'cut', edge=[[bl1, -0.01, zc - 0.0125 + 0.0002], [bl1, 0.01, zc - 0.0125 + 0.0002]], blade_normal=[0, 0, 1], cut_dir=[1, 0, 0])
  tool_point('strike', (0.0, 0, zc), 'strike', normal=[-1, 0, 0], face_d=0.02, by='mallet')
  KIND = 'tool'; era_meta(era='IV', type='chisel', stable_margin_m=0.005, mass_kg=0.25, front=[0, -1], rest='side')
def _chisel_steel_mat(name, base, rough0, n=1024, rust=0.5, scr=1.0):
  """CHISEL_REAL: tool steel as a used chisel shows it: surface-grinding streaks along the blade, a darker oil-and-
  hand film in clouds, a few rust pinpricks, fine cross scratches from honing (scr); baked, metallic"""
  g = np.random.default_rng(SEED + len(name) + 41).normal(0, 1, (n, n)).astype(np.float32)
  k = 64; c = np.cumsum(np.pad(g, ((0, 0), (k, 0)), mode='wrap'), 1); st = (c[:, k:] - c[:, :-k]) / math.sqrt(k); st = (st - st.mean()) / (st.std() + 1e-6)
  gg = np.random.default_rng(SEED + 97 + len(name)); cloud = _k1_smooth(gg, n, 4) + 0.5 * _k1_smooth(gg, n, 11); cloud = (cloud - cloud.mean()) / (cloud.std() + 1e-6)
  xs = np.zeros((n, n), np.float32)
  for _ in range(int(120 * scr)):   # short honing scratches across
    r0 = gg.integers(0, n); c0 = gg.integers(0, n); L_ = gg.integers(n // 30, n // 8); xs[r0:r0 + L_, c0] = gg.uniform(0.3, 1.0)
  fr = np.clip(_k1_smooth(gg, n, 70) + 0.5 * _k1_smooth(gg, n, 12) - 1.8, 0, 1); fr = np.clip(fr * 5, 0, 1) * rust
  col = np.array(base, np.float32)[None, None, :] * (1 + 0.05 * st[..., None] + 0.06 * xs[..., None]) * (1 - 0.09 * np.clip(cloud, -1, 2)[..., None])
  col = col * (1 - fr[..., None]) + np.array((0.20, 0.10, 0.05), np.float32)[None, None, :] * fr[..., None]
  r = np.clip(rough0 + 0.05 * st + 0.08 * cloud - 0.05 * xs + 0.35 * fr, 0.15, 0.85).astype(np.float32)
  m = image_mat(name, np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r, metal=1.0, spec=0.5, nrm=height_to_normal(0.25 * st - 0.4 * xs, 1.0).astype(np.float32))
  m['tile'] = 0.14; return m

def _wood_chisel_real():
  # CHISEL_REAL (15 Dec, checked-photo re-score: real chisels are steel blades in wood or plastic handles): the same
  # 25 mm bevel-edged firmer, now with what a used one shows. Blade: both long top edges ground to side bevels (a
  # 1 mm land left at the sides), ground steel with streaks, oil film and rust pinpricks; the 25 deg primary bevel and
  # the last 30 mm of the flat back honed bright. Brass ferrule tarnished; ash handle with a mallet-mushroomed butt,
  # its end grain dark and battered. Lies on its back, bevel up.
  global KIND; parts = []; zc = 0.014
  st = mat_once('chisel_steel', lambda: _chisel_steel_mat('chisel ground steel', (0.38, 0.38, 0.385), 0.4))
  hone = mat_once('chisel_hone', lambda: _chisel_steel_mat('chisel honed edge steel', (0.74, 0.74, 0.73), 0.16, rust=0.0, scr=2.5))
  bw, bt, bl0, bl1 = 0.025, 0.005, 0.165, 0.285; zb = zc - 0.0125
  prof = [(bl0, -bw / 2), (bl1 - 0.0005, -bw / 2), (bl1, -bw / 2 + 0.002), (bl1, bw / 2 - 0.002), (bl1 - 0.0005, bw / 2), (bl0, bw / 2)]
  bb = bm_extrude_outline(prof, zb, zb + bt)
  bmesh.ops.bisect_plane(bb, geom=bb.verts[:] + bb.edges[:] + bb.faces[:], plane_co=(bl1 - 0.030, 0, 0), plane_no=(1, 0, 0))   # where the honed back starts
  bmesh.ops.bisect_plane(bb, geom=bb.verts[:] + bb.edges[:] + bb.faces[:], plane_co=(bl1 - 0.011, 0, 0), plane_no=(1, 0, 0))   # where the bevel starts
  for v in bb.verts:
    if v.co.z > zb + bt * 0.5:
      if v.co.x > bl1 - 0.011 - 1e-6: v.co.z = zb + 0.0003 + (bt - 0.0003) * (bl1 - v.co.x) / 0.011   # 25 deg ground bevel
      if abs(abs(v.co.y) - bw / 2) < 1e-6 or abs(abs(v.co.y) - (bw / 2 - 0.002)) < 1e-6: v.co.y -= math.copysign(0.0024, v.co.y) * min(1.0, (v.co.z - zb - 0.001) / (bt - 0.001)) if v.co.z > zb + 0.001 else 0.0   # side bevels
  bb.normal_update()
  for f in bb.faces:
    c_ = f.calc_center_median()
    f.material_index = 1 if ((f.normal.z > 0.2 and c_.x > bl1 - 0.0112) or (f.normal.z < -0.9 and c_.x > bl1 - 0.0302) or f.normal.x > 0.9) else 0
  parts.append(mesh_obj(ID + '_blade', bb, st, mats=[st, hone]))
  parts.append(mesh_obj(ID + '_neck', bm_tube([Vector((0.13, 0, zc - 0.003)), Vector((bl0 + 0.002, 0, zc - 0.009))], 0.0055, 12), st))
  parts.append(mesh_obj(ID + '_ferrule', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0125, 0.0125, 2, 24) for x in (0.118, 0.132)]), _metal('ferrule tarnished brass', (0.40, 0.29, 0.13), 0.42)))
  parts.append(mesh_obj(ID + '_washer', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0128, 0.0128, 2, 24) for x in (0.110, 0.118)]), mat_once('washer', lambda: flat_mat('leather washer', (0.20, 0.12, 0.07), rough=0.6))))
  hr = [sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), r, r, 2.3, 24) for x, r in ((0.0, 0.0122), (0.0015, 0.0137), (0.005, 0.0136), (0.012, 0.0134), (0.04, 0.0140), (0.08, 0.0128), (0.110, 0.0118))]   # butt mushroomed by the mallet
  hb = bm_loft(hr); hb.normal_update()
  for f in hb.faces: f.material_index = 1 if f.normal.x < -0.9 else 0
  endg = mat_once('chisel_endgrain', lambda: flat_mat('battered ash end grain wood', (0.17, 0.115, 0.07), rough=0.72, spec=0.35))
  wd = _wood('chisel ash handle', 'ash_veneer', tint=(0.62, 0.47, 0.32), sat=0.85)   # handled ash darkens toward honey
  parts.append(mesh_obj(ID + '_handle', hb, wd, grain=0, mats=[wd, endg]))
  finish_static(parts); info['parts'] += ['blade (side bevels, honed edge and back)', 'neck', 'ferrule', 'washer', 'handle (mushroomed butt)']
  tool_point('hold', (0.05, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('cut', (bl1, 0, zb + 0.0003), 'cut', edge=[[bl1, -0.01, zb + 0.0002], [bl1, 0.01, zb + 0.0002]], blade_normal=[0, 0, 1], cut_dir=[1, 0, 0])
  tool_point('strike', (0.0, 0, zc), 'strike', normal=[-1, 0, 0], face_d=0.02, by='mallet')
  KIND = 'tool'; era_meta(era='IV', type='chisel', stable_margin_m=0.005, mass_kg=0.25, front=[0, -1], rest='side')

def wood_chisel():
  # CHISEL_REAL=0 builds the earlier chisel exactly
  return _wood_chisel_real() if os.environ.get('CHISEL_REAL', '1') != '0' else _wood_chisel_v1()   # 18 Dec: real build default (honed edge + ground steel: detail_gate; the 15 Dec 'worse' score was on unchecked refs)
R_['wood_chisel'] = wood_chisel

_PUNCH = {'1': '..#.. .##.. ..#.. ..#.. ..#.. ..#.. .###.', '7': '##### ....# ...#. ..#.. .#... .#... .#...',
          'C': '.###. #...# #.... #.... #.... #...# .###.', 'R': '####. #...# #...# ####. #.#.. #..#. #...#',
          '-': '..... ..... ..... .###. ..... ..... .....', 'V': '#...# #...# #...# #...# .#.#. .#.#. ..#..'}
def _punch(txt, s):
  """letter punches as a 5 x 7 dot grid (what a forge stamps: plain strokes, no typeface), s pixels per dot"""
  rows = [[] for _ in range(7)]
  for ch in txt:
    for i, r in enumerate(_PUNCH[ch].split()): rows[i] += [1.0 if c == '#' else 0.0 for c in r] + [0.0]
  return np.kron(np.array(rows, np.float32)[:, :-1], np.ones((s, s), np.float32))
def _gblur(a, s):
  """separable gaussian blur (numpy only: Blender's own python has no scipy), edges wrap like a tiling texture"""
  r = max(1, int(3 * s)); k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2); k /= k.sum(); out = a.astype(np.float32)
  for ax in (0, 1): out = sum(np.roll(out, i, axis=ax) * w for i, w in zip(range(-r, r + 1), k))
  return out.astype(np.float32)

def _offset_poly(pts, d):
  """2D outline offset by d (d > 0 grows it outward, whichever way it winds; a list gives each vertex its own d),
  mitred corners (limit 3 d)"""
  n_ = len(pts); A = 0.5 * sum(pts[i][0] * pts[(i + 1) % n_][1] - pts[(i + 1) % n_][0] * pts[i][1] for i in range(n_)); sg = 1.0 if A > 0 else -1.0
  dd = d if isinstance(d, (list, tuple)) else [d] * n_
  def onrm(a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1.0; return (sg * dy / L, -sg * dx / L)   # outward
  out = []
  for i in range(n_):
    p, a, b = pts[i], onrm(pts[i - 1], pts[i]), onrm(pts[i], pts[(i + 1) % n_])
    m = (a[0] + b[0], a[1] + b[1]); L = math.hypot(*m)
    if L < 1e-9: m = a; L = 1.0
    m = (m[0] / L, m[1] / L); k = min(3.0, 1.0 / max(1e-3, m[0] * a[0] + m[1] * a[1]))
    out.append((p[0] + m[0] * dd[i] * k, p[1] + m[1] * dd[i] * k))
  return out

def _chamfer_prism(outline, z0, z1, c, holes=(), ch=None, cmask=None, mid=False):
  """flat forged part: an outline extruded z0..z1 with every top and bottom arris chamfered by c (holes by ch): four
  levels per outline (face inset, full at z0 + c, full at z1 - c, face inset), caps filled. Real forgings are never
  dead sharp; a box-edged extrusion read as laser-cut plate. cmask(x, y) -> 0..1 scales the outer chamfer per vertex
  (0 where another forged part grows out of this one: a chamfer there cut a groove across the neck)."""
  ch = c if ch is None else ch; bm = bmesh.new(); caps = ([], [])
  for k, poly in enumerate([outline] + list(holes)):
    cc = c if k == 0 else ch
    ins = _offset_poly(poly, [-cc * (cmask(*q) if cmask else 1.0) for q in poly] if k == 0 else cc)   # outer shrinks, a hole grows at the faces
    lz = ((ins, z0), (poly, z0 + cc)) + (((poly, (z0 + z1) / 2),) if mid else ()) + ((poly, z1 - cc), (ins, z1))   # mid: a loop at half thickness (ground V edges)
    lv = [[bm.verts.new((x, y, z)) for x, y in pp] for pp, z in lz]
    n_ = len(poly)
    for j in range(len(lv) - 1):
      for i in range(n_): bm.faces.new((lv[j][i], lv[j][(i + 1) % n_], lv[j + 1][(i + 1) % n_], lv[j + 1][i]))
    for side, ring in ((0, lv[0]), (1, lv[-1])): caps[side].extend(bm.edges.get((ring[i], ring[(i + 1) % n_])) for i in range(n_))
  for es in caps: bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _uv_box_fixed(bm, tile, offs):
  """box UVs in metres / tile with a FIXED offset per facing (uv_project's offset is random): offs = {'z+': (u0, v0),
  'z-': .., 'y': .., 'x': ..}. A baked detail map (stamps, parting line) then lands where it was drawn."""
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    n = f.normal; a = max(range(3), key=lambda i: abs(n[i])); key = ('z+' if n.z > 0 else 'z-') if a == 2 else ('y' if a == 1 else 'x')
    ax = (0, 1) if a == 2 else ((0, 2) if a == 1 else (1, 2)); u0, v0 = offs[key]
    for l in f.loops: l[uvl].uv = (l.vert.co[ax[0]] / tile + u0, l.vert.co[ax[1]] / tile + v0)

def _crv_mat(name, Wf, F, Dd, x_txt, T=0.25, U0=0.02, n=1024):
  """forged chrome-vanadium, satin web and polished flanges (two finishes as on a real drop-forged spanner), size and
  steel stamped into the web, the ground die parting line round the edge at mid thickness. All of it is baked into
  colour / roughness / normal images on _uv_box_fixed's layout (top faces v 0.5, bottom 0.25, sides 0.75), so the
  fine detail survives every LOD and the weathering bake (lesson 15 Dec: keep fine detail in a baked normal map).
  Wf(x), F, Dd(x): the shank's half width, flange width and recess depth, to find the web on the image."""
  g = np.random.default_rng(SEED + 17)
  rows, cols = np.mgrid[0:n, 0:n].astype(np.float32); u = cols / n; v = 1.0 - rows / n; x = (u - U0) * T
  # brushed polishing streaks along x, a soft cloud of handling
  k = 40; s_ = g.normal(0, 1, (n, n)).astype(np.float32); c_ = np.cumsum(np.pad(s_, ((0, 0), (k, 0)), mode='wrap'), 1); st = (c_[:, k:] - c_[:, :-k]) / math.sqrt(k); st = (st - st.mean()) / (st.std() + 1e-6)
  st = _gblur(st, 0.8); st = (st - st.mean()) / (st.std() + 1e-6)   # one-pixel streaks read as wood grain up close
  cloud = _k1_smooth(g, n, 6) + 0.5 * _k1_smooth(g, n, 19); cloud = (cloud - cloud.mean()) / (cloud.std() + 1e-6)
  W = np.vectorize(Wf)(np.clip(x, 0, 0.3)).astype(np.float32); D_ = np.vectorize(Dd)(np.clip(x, 0, 0.3)).astype(np.float32)
  web = np.zeros((n, n), np.float32)
  for vc in (0.5, 0.25):   # top and bottom faces
    y = (v - vc) * T; web = np.maximum(web, np.clip(((W - F - D_) - np.abs(y)) / 0.0004, 0, 1) * np.clip(D_ / 0.0004, 0, 1))
  # stamps: '17' near each head, 'CR-V' mid shank, read along the shank, debossed 0.15 mm (top face only)
  stamp = np.zeros((n, n), np.float32)
  for txt, xc in x_txt:
    gl = _punch(txt, 3); h_, w_ = gl.shape; r0 = int(0.5 * n - h_ / 2); c0 = int((xc / T + U0) * n - w_ / 2); stamp[r0:r0 + h_, c0:c0 + w_] = gl
  stamp = np.clip(_gblur(stamp, 0.7) * 1.4, 0, 1)
  vs = v - 0.75; part = np.exp(-(vs * T / 0.00018) ** 2)   # parting line ridge, ~0.3 mm wide, on every side face
  h = -0.9 * stamp + 0.35 * part + 0.012 * st + 0.10 * _gblur(g.normal(0, 1, (n, n)).astype(np.float32), 1.2) * web   # forge skin left on the satin web
  lin = np.array((0.53, 0.52, 0.51), np.float32)[None, None, :] * (1 + 0.02 * st[..., None]) * (1 - 0.06 * np.clip(cloud, -1.5, 2)[..., None])
  lin = lin * (1 - 0.10 * web[..., None]) * (1 - 0.55 * stamp[..., None])   # satin web a shade darker; grime packed in the letters
  lin = np.clip(lin, 0, 1); col = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
  r = np.clip(0.33 + 0.16 * web + 0.02 * st + 0.04 * cloud + 0.25 * stamp, 0.26, 0.8).astype(np.float32)
  m = image_mat(name, np.dstack([col, np.ones((n, n), np.float32)]).astype(np.float32), r, metal=1.0, spec=0.5, nrm=height_to_normal(h, 3.0).astype(np.float32))
  m['tile'] = T; return m

def spanner():
  # 17 mm combination spanner (era V), designed as a drop forging: 212 mm, chrome-vanadium. Open jaw turned 15 deg to
  # the shank (so it turns a nut in a 30 deg swing by flipping it); 12-point ring cranked 15 deg out of the shank plane
  # (clears the knuckles over a flat surface). I-section shank: two 2.6 mm flanges with a web recessed 0.8 mm on each
  # face, the recess dying out before each head; every arris chamfered 0.6 mm; size and steel stamped in the web.
  # Lies on its open head and shank with the cranked ring lifted off the table, as a real one does.
  global KIND; Ls = 0.21; S = 0.017; xr = 0.012; xj = Ls - 0.012; C = 0.0006; F = 0.0026
  Tr, Tj = 0.0037, 0.0033   # half thickness: ring head, open head (heads stand proud of the shank)
  x0s, x1s = 0.0222, Ls - 0.0135   # shank runs from inside the ring head (clear of its opening) to inside the jaw head
  def uu(x): return min(1.0, max(0.0, (x - x0s) / (x1s - x0s)))
  def Wf(x): u = uu(x); return 0.0078 + 0.0016 * math.exp(-u / 0.13) + 0.0010 * math.exp(-(1 - u) / 0.10)   # 15.6 mm mid shank (a hand needs 15)
  def Tf(x): u = uu(x); return 0.0029 + (Tr - 0.00006 - 0.0029) * math.exp(-u / 0.10) + (Tj - 0.00006 - 0.0029) * math.exp(-(1 - u) / 0.08)   # ends hidden 0.06 mm under the head faces (a 0.2 mm step read as a seam)
  def sst(e): e = min(1.0, max(0.0, e)); return e * e * (3 - 2 * e)
  def Dd(x): u = uu(x); return max(0.00006, 0.0008 * sst((u - 0.10) / 0.14) * sst((0.92 - u) / 0.14))
  def sect(x):
    W, T, D = Wf(x), Tf(x), Dd(x)
    q = [(-W, -T + C), (-W + C, -T), (-W + F, -T), (-W + F + D, -T + D), (W - F - D, -T + D), (W - F, -T), (W - C, -T), (W, -T + C),
         (W, T - C), (W - C, T), (W - F, T), (W - F - D, T - D), (-W + F + D, T - D), (-W + F, T), (-W + C, T), (-W, T - C)]
    return [Vector((x, y, z)) for y, z in q]
  bm = bm_loft([sect(x0s + (x1s - x0s) * j / 48) for j in range(49)])
  # ring head: round outside (r 14.5), 12-point star inside (lead-in chamfer 0.5 mm so the nut finds it)
  ro = [(xr + 0.0145 * math.cos(2 * math.pi * k / 64), 0.0145 * math.sin(2 * math.pi * k / 64)) for k in range(64)]
  rs = S / 2 / math.cos(math.pi / 12)
  ri = [(xr + rs * (1.0 if k % 2 == 0 else 0.93) * math.cos(2 * math.pi * k / 24), rs * (1.0 if k % 2 == 0 else 0.93) * math.sin(2 * math.pi * k / 24)) for k in range(24)]
  def neck(x, y, xs):   # 0 on the outline where the shank grows out of the head, 1 elsewhere (ramp over 1.5 mm)
    if (x - xs) * (xs - (xr if xs < 0.1 else xj)) < -1e-9: return 1.0
    e = (abs(y) - Wf(xs) - 0.0004) / 0.0015; e = min(1.0, max(0.0, e)); return e * e * (3 - 2 * e)
  rb = _chamfer_prism(ro, -Tr, Tr, C, holes=[ri], ch=0.0005, cmask=lambda x, y: neck(x, y, x0s))
  # open head: jaw opening S across the flats, turned 15 deg to the shank, chamfered mouth
  a = math.radians(15); c = Vector((xj, 0)); R2 = Matrix.Rotation(a, 2)
  jaw = [(-0.006, -0.016), (0.002, -0.0196), (0.010, -0.0207), (0.018, -0.0192), (0.023, -0.0160), (0.0245, -S / 2 - 0.0008), (0.024, -S / 2),
         (0.006, -S / 2), (0.0025, -S / 2 + 0.0015), (0.0018, -S / 2 + 0.004), (0.0018, S / 2 - 0.004), (0.0025, S / 2 - 0.0015), (0.006, S / 2),
         (0.024, S / 2), (0.0245, S / 2 + 0.0008), (0.023, 0.0160), (0.018, 0.0192), (0.010, 0.0207), (0.002, 0.0196), (-0.006, 0.016)]
  jaw += [(-0.006, 0.016 - 0.032 * k / 16) for k in range(1, 16)]   # back edge in steps, so the chamfer can stop where the shank grows out
  jaw = [tuple(R2 @ Vector(p) + c) for p in jaw]
  jb = _chamfer_prism(jaw, -Tj, Tj, C, cmask=lambda x, y: neck(x, y, x1s))
  st = mat_once('crv', lambda: _crv_mat('chrome vanadium forged steel', Wf, F, Dd, (('17', 0.056), ('CR-V', 0.108), ('17', 0.162))))
  offs = {'z+': (0.02, 0.5), 'z-': (0.02, 0.25), 'y': (0.02, 0.75), 'x': (0.5, 0.75)}
  ps = []
  for nm, b_ in (('shank', bm), ('ring', rb), ('jaw', jb)):
    b_.normal_update(); _uv_box_fixed(b_, 0.25, offs); ps.append(mesh_obj(ID + '_' + nm, b_, st, uv=False))
  body = weld(ps)   # one drop forging
  body.data.set_sharp_from_angle(angle=math.radians(40))   # chamfers and flanges keep crisp arrises; the curved neck stays smooth
  # crank: bend the ring end 15 deg up over 15 mm of neck (circular bend about y, neutral axis at mid thickness)
  th = math.radians(15); xb1, Lb = 0.046, 0.015; Rb = Lb / th
  def bend(p):
    s = xb1 - p.x
    if s <= 0: return Vector(p)
    f_ = min(s, Lb) / Rb; base = Vector((xb1 - Rb * math.sin(f_), p.y, Rb * (1 - math.cos(f_))))
    if s > Lb: base += Vector((-math.cos(th), 0, math.sin(th))) * (s - Lb)
    return base + Vector((math.sin(f_), 0, math.cos(f_))) * p.z
  for vtx in body.data.vertices: vtx.co = bend(vtx.co)
  zl = min(vtx.co.z for vtx in body.data.vertices)
  for vtx in body.data.vertices: vtx.co.z -= zl
  body.data.update(); lift = lambda p: bend(Vector(p)) - Vector((0, 0, zl))
  finish_static([body]); info['parts'] += ['forged body (I-section shank, cranked ring head, open head)']
  zs = -zl; tool_point('hold', (Ls * 0.55, 0, zs), 'hold', grip_axis=[1, 0, 0], grip='power', grip_across=[0, 1, 0], grip_min_mm=4)
  ja = R2 @ Vector((0.015, 0)) + c; tool_point('turn', (ja.x, ja.y, zs), 'fit', across=list(R2 @ Vector((0, 1))) + [0], size_mm=17)
  rc = lift((xr, 0, 0)); tool_point('ring', tuple(rc), 'fit', across=[0, 1, 0], axis=[round(math.sin(th), 4), 0, round(math.cos(th), 4)], size_mm=17, ring=True, offset_deg=15)
  n = content('bolt', 'M11 hex bolt and nut (17 mm)', 'part', ['hold', 'screw', 'unscrew'], ROOT, (0.09, -0.05, 0.0), size_mm=17)
  hx = [(0.0098 * math.cos(math.pi / 3 * k + math.pi / 6), 0.0098 * math.sin(math.pi / 3 * k + math.pi / 6)) for k in range(6)]
  zb = _metal('zinc bolt', (0.55, 0.56, 0.58), 0.4)
  mesh_obj(n.name + '_head', _chamfer_prism(hx, 0, 0.007, 0.0006), zb, parent=n)
  sb = bm_lathe([(0, 0.007), (0.0055, 0.007), (0.0055, 0.055), (0, 0.055)], 20); mesh_obj(n.name + '_shank', sb, zb, parent=n)
  mesh_obj(n.name + '_nut', _chamfer_prism(hx, 0.045, 0.054, 0.0006, holes=[[(0.0055 * math.cos(math.pi / 8 * k), 0.0055 * math.sin(math.pi / 8 * k)) for k in range(16)]], ch=0.0003), zb, parent=n)
  KIND = 'tool'; era_meta(era='V', type='spanner', stable_margin_m=0.005, mass_kg=0.2, front=[0, -1], rest='flat')
R_['spanner'] = spanner

def fire_extinguisher():
  # 6 kg dry-powder fire extinguisher (era VI), original label: red steel cylinder 160 mm x 480 mm, squeeze-grip
  # valve with carry handle, safety pin with tamper seal, pressure gauge, hose and nozzle clipped to the side; stands on
  # the floor with its wall bracket beside it.
  global KIND; parts = []; R0, Hc = 0.08, 0.48; red = flat_mat('red gloss enamel steel', (0.40, 0.022, 0.018), rough=0.2, spec=0.5)
  blk = plastic('valve', (0.03, 0.03, 0.032), 0.45); chrome = _metal('valve chrome', (0.75, 0.75, 0.76), 0.15)
  prof = [(0.0, 0.0), (R0 - 0.012, 0.0), (R0 - 0.002, 0.008), (R0, 0.03), (R0 + 0.0015, 0.034), (R0, 0.038), (R0, Hc - 0.09)] + [(R0 * math.cos(t), Hc - 0.09 + 0.075 * math.sin(t)) for t in np.linspace(0.15, 1.25, 8)] + [(0.028, Hc), (0.0, Hc)]   # rolled seam bead near the foot, round dome
  parts.append(mesh_obj(ID + '_cylinder', bm_lathe(prof, 64), red))
  lab = bm_lathe([(R0 + 0.0004, 0.12), (R0 + 0.0004, 0.32)], 64); lo = mesh_obj(ID + '_label', lab, face_mat('extinguisher label', 'extinguisher_label', rough=0.4), uv=False)
  uvl = lo.data.uv_layers.new()
  for l in lo.data.loops:
    co = lo.data.vertices[l.vertex_index].co; uvl.data[l.index].uv = (((math.atan2(co.y, co.x) / (2 * math.pi)) + 0.75) % 1.0, (co.z - 0.12) / 0.2)   # u 0.5 = front (-y)
  parts.append(lo)
  parts.append(mesh_obj(ID + '_valve', bm_lathe([(0, Hc), (0.026, Hc), (0.026, Hc + 0.03), (0.02, Hc + 0.05), (0, Hc + 0.05)], 32), chrome))
  parts.append(mesh_obj(ID + '_carry', bm_box(0.11, 0.028, 0.008, (0.035, 0, Hc + 0.05), bevel=0.003), blk))
  parts.append(mesh_obj(ID + '_head', bm_box(0.03, 0.03, 0.026, (-0.012, 0, Hc + 0.053), bevel=0.004), chrome))   # valve head: carry handle and lever pivot sit in it
  lev = node('lever', (-0.01, 0, Hc + 0.062), {'use': 'squeeze', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 12], 'locked_by': ID + '_pin'})
  mesh_obj(lev.name + '_bar', bm_box(0.12, 0.026, 0.007, (0.05, 0, 0.012), bevel=0.003), blk, parent=lev); lev.rotation_euler = (0, math.radians(-10), 0)
  pin = node('pin', (0.0, 0.0, Hc + 0.045), {'use': 'pull_pin', 'joint': 'detach', 'axis': [0, 1, 0]})
  mesh_obj(pin.name + '_ring', bm_tube([Vector((0, -0.018 + 0.012 * math.cos(a_), 0.012 * math.sin(a_))) for a_ in np.linspace(0, 2 * math.pi, 25)], 0.0015, 8), chrome, parent=pin)
  mesh_obj(pin.name + '_rod', bm_tube([Vector((0, -0.006, 0)), Vector((0, 0.03, 0))], 0.0015, 8), chrome, parent=pin)
  gg = to_front(bm_lathe([(0, 0), (0.014, 0), (0.014, 0.008), (0, 0.008)], 24), (0.0, -0.026, Hc + 0.03)); parts.append(mesh_obj(ID + '_gauge', gg, chrome))
  gf = to_front(bm_lathe([(0, 0.0081), (0.012, 0.0081), (0.012, 0.0082), (0, 0.0082)], 24), (0.0, -0.026, Hc + 0.03)); gfo = mesh_obj(ID + '_gaugeface', gf, mat_once('gface', lambda: flat_mat('gauge face', (0.85, 0.85, 0.82), rough=0.3)), uv=True); parts.append(gfo)
  hose = [Vector((0.03, 0.0, Hc + 0.02)), Vector((0.06, 0.02, Hc + 0.005)), Vector((0.085, 0.035, Hc - 0.06)), Vector((0.086, 0.035, 0.20))]
  parts.append(mesh_obj(ID + '_hose', bm_tube(smooth_path(hose), 0.008, 12), blk))
  parts.append(mesh_obj(ID + '_nozzle', bm_tube([Vector((0.086, 0.035, 0.20)), Vector((0.086, 0.035, 0.14))], 0.011, 16), blk))
  parts.append(mesh_obj(ID + '_clip', bm_box(0.012, 0.03, 0.02, (0.078, 0.03, 0.17), bevel=0.002), blk))
  finish_static(parts); info['parts'] += ['cylinder', 'label', 'valve', 'lever', 'pin', 'gauge', 'hose', 'nozzle']
  use_point('hold', (0.035, 0, Hc + 0.05), 'hold', grip_axis=[1, 0, 0], grip='carry', grip_across=[0, 1, 0], grip_min_mm=6)
  use_point('pull_pin', (0, -0.018, Hc + 0.045), 'pull_pin', target='pin')
  use_point('squeeze', (0.05, 0, Hc + 0.075), 'squeeze', target=ID + '_lever')
  use_point('aim', (0.086, 0.035, 0.14), 'aim', target=ID + '_nozzle', agent='dry powder ABC', discharge_s=14, range_m=5)
  use_point('read', (0, -0.6, Hc), 'read', target=ID + '_gaugeface', facing=[0, 1])
  n = content('bracket', 'wall bracket with screws', 'part', ['mount', 'hang'], ROOT, (0.0, R0 + 0.012, 0.0), (0, 0, math.pi))   # stands behind the cylinder, hook toward the wall
  mesh_obj(n.name + '_plate', bm_box(0.05, 0.006, 0.16, (0, 0, 0.08), bevel=0.002), red, parent=n)
  mesh_obj(n.name + '_hook', bm_box(0.05, 0.05, 0.006, (0, -0.025, 0.155), bevel=0.002), red, parent=n)
  KIND = 'tool'; era_meta(era='VI', type='fire_extinguisher', mass_kg=9.5, front=[0, -1], rest='upright', service='check gauge in green')
R_['fire_extinguisher'] = fire_extinguisher

def _xcuts(bm, step=0.008):
  """slice a prism across x every step (the coffin taper bends long faces: with no verts along them they shaded as facets)"""
  for k in range(1, int(0.23 / step)):
    g = bm.verts[:] + bm.edges[:] + bm.faces[:]; bmesh.ops.bisect_plane(bm, geom=g, plane_co=(k * step, 0, 0), plane_no=(1, 0, 0))
  return bm

def _outward(bm):
  """make a closed bmesh's normals point out (signed volume > 0): recalc_face_normals left the swizzled xz prisms
  inside-out, and an inside-out cutter makes the exact boolean cut nothing (18 Dec plane throat)"""
  bm.normal_update(); vol = 0.0
  for f in bm.faces:
    vs = [v.co for v in f.verts]
    for i in range(1, len(vs) - 1): vol += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
  if vol < 0: bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
  return bm

def _plane_end_grain(o, S=0.08):
  """18 Dec (asset-thread eye call: plane too clean, no end grain): the toe and heel of a real plane show END grain,
  darker than the side grain (open pores drink oil and dirt), with growth-ring arcs from a pith below the sole and
  beech's short ray flecks, plus a grimy hammer-tapped heel. Faces looking along x get their own baked texture,
  projected straight (u = y, v = z over S metres)."""
  n = 512; rs = np.random.RandomState(SEED + 501)
  yy, zz = np.meshgrid(np.linspace(-S / 2, S / 2, n), np.linspace(0, S, n)); zz = zz[::-1]
  py, pz = -0.16, 0.045   # plane bodies are quarter-sawn (rings stand up across the sole): pith far to one side, rings = steep arcs
  r = np.hypot(yy - py, zz - pz); th = np.arctan2(zz - pz, yy - py)
  wob = 0.0009 * np.sin(th * 7 + 1.3) + 0.0005 * np.sin(th * 17 + 0.4)
  ring = ((r + wob) / 0.0024) % 1.0   # ~2.4 mm rings
  late = np.clip((ring - 0.72) / 0.12, 0, 1) * np.clip((1.0 - ring) / 0.06, 0, 1)   # dense latewood band
  pores = (rs.rand(n, n) > 0.83).astype(np.float32) * 0.5
  ray = np.zeros((n, n), np.float32)
  for _ in range(900):   # rays: short streaks along the radius, 0.3-1.5 mm long
    i, j = rs.randint(0, n, 2); dy_, dz_ = yy[i, j] - py, zz[i, j] - pz; L_ = math.hypot(dy_, dz_)
    for t in np.linspace(0, rs.uniform(0.0003, 0.0015), 6):
      a_ = min(n - 1, max(0, int(round(i - t * dz_ / L_ / S * n)))); b_ = min(n - 1, max(0, int(round(j + t * dy_ / L_ / S * n))))
      ray[a_, b_] = 1.0
  base = np.array([0.15, 0.095, 0.058], np.float32)   # linear: oiled old beech end grain, well darker than the faces
  v = 1.0 - 0.28 * late - 0.18 * pores + 0.12 * ray + 0.06 * (rs.rand(n, n) - 0.5)
  blot = np.clip(np.cumsum(np.cumsum(rs.randn(n // 16, n // 16), 0), 1), -40, 40); blot = np.kron(blot / 40.0, np.ones((16, 16)))
  v = v * (1.0 - 0.10 * blot)
  col = np.clip(base[None, None, :] * v[..., None], 0, 1)
  h = -0.6 * late - 0.5 * pores + 0.3 * ray
  m = image_mat('plane beech end grain', np.dstack([col, np.ones((n, n))]).astype(np.float32), np.clip(0.72 + 0.12 * pores, 0, 1).astype(np.float32),
                spec=0.18, nrm=height_to_normal(h.astype(np.float32), 2.0).astype(np.float32))
  o.data.materials.append(m); k = len(o.data.materials) - 1
  bm_ = bmesh.new(); bm_.from_mesh(o.data); uvl = bm_.loops.layers.uv.verify(); bm_.normal_update()
  for f in bm_.faces:
    if abs(f.normal.x) > 0.6 and (f.calc_center_median().x < 0.03 or f.calc_center_median().x > 0.19):
      f.material_index = k
      for l in f.loops: l[uvl].uv = (l.vert.co.y / S + 0.5, l.vert.co.z / S)
  bm_.to_mesh(o.data); bm_.free(); return o

def hand_plane():
  # wooden smoothing plane (era IV): beech body 220 x 64 x 62 mm, steel iron bedded at 45 deg, bevel down (25 deg),
  # cutting edge 0.2 mm proud of the sole at a fine mouth, held by a beech wedge in the throat between two cheeks;
  # a closed tote behind the iron for the hand. With wood shavings and a board edge to plane. Sole down, front +x.
  global KIND; parts = []; W = 0.064; ch = 0.009; H = 0.062; ex = 0.09
  wood = _wood('plane beech', 'ash_veneer', tint=(0.66, 0.52, 0.38), sat=0.42)   # 14 Dec: centre saturation z +2.1, old beech is duller   # dev precheck: fine_grained_wood read dark red-brown and coarse
  steel = _metal('plane iron', (0.27, 0.26, 0.25), 0.5)   # 18 Dec: old irons are dark, the bright plate read as a scraper
  c45 = math.sqrt(0.5); U = Vector((-c45, 0, c45)); N = Vector((c45, 0, c45)); E = Vector((ex, 0, -0.0002))
  if True:   # 18 Dec rebuild (old open-cheek body: git e1026274) (checked refs, -11 vs ctl -4.4): ONE coffin body like the real ones: flat sides, flat top
    # rounding down at toe and heel, every arris worn round, and only a narrow throat through it (bed 45 deg, steep
    # escapement, fine mouth in the sole) instead of open cheeks over a trough
    side = [(0.0, 0.0), (0.22, 0.0), (0.22, 0.034), (0.214, H - 0.008), (0.2, H - 0.001), (0.17, H), (0.05, H), (0.022, H - 0.002), (0.006, H - 0.012), (0.0, 0.03)]
    bb = _outward(xz_extrude(side, -W / 2, W / 2))
    bmesh.ops.bevel(bb, geom=bb.edges[:], offset=0.0032, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
    _xcuts(bb, 0.006)
    for v in bb.verts:   # coffin plan: widest at the throat, narrowing to toe and heel
      v.co.y *= 1.0 - 0.18 * ((v.co.x - ex) / (0.13 if v.co.x > ex else ex)) ** 2
    body = mesh_obj(ID + '_body', bb, wood)
    thr = [(ex + 0.003, -0.003), (ex + 0.0042, -0.003), (ex + 0.0042, 0.004), (ex + 0.011, 0.016), (ex + 0.026, H + 0.012), (ex - H - 0.012, H + 0.012)]
    tc = _outward(xz_extrude(thr, -0.0235, 0.0235))
    _k1_cut(body, [tc]); _plane_end_grain(body); parts.append(body)
  # iron: bevel-down plate, sharp edge at E
  io = [(0.0, 0.0), (0.158, 0.0), (0.158, 0.0028), (0.006, 0.0028)]   # 18 Dec refs: iron and wedge stand well clear of the body
  ib = bm_extrude_outline(io, -0.022, 0.022)
  for v in ib.verts: v.co = E + U * v.co.x + N * v.co.y + Vector((0, -v.co.z, 0))
  bmesh.ops.recalc_face_normals(ib, faces=ib.faces[:]); parts.append(mesh_obj(ID + '_iron', ib, steel))
  # cap iron (chip breaker) on the iron, its screw head showing above the wedge (14 Dec: a bare plate read as CG)
  co_ = [(0.004, 0.0028), (0.152, 0.0028), (0.152, 0.0046), (0.012, 0.0046), (0.006, 0.0040)]
  cb2 = bm_extrude_outline(co_, -0.021, 0.021)
  for v in cb2.verts: v.co = E + U * v.co.x + N * v.co.y + Vector((0, -v.co.z, 0))
  bmesh.ops.recalc_face_normals(cb2, faces=cb2.faces[:]); parts.append(mesh_obj(ID + '_capiron', cb2, steel))
  sc_ = bm_lathe([(0, 0), (0.0062, 0), (0.0062, 0.0012), (0.0045, 0.0028), (0, 0.0031)], 20)
  for v in sc_.verts: v.co = E + U * (0.1475 + v.co.x) + N * (0.0046 + v.co.z) + Vector((0, -v.co.y, 0))
  bmesh.ops.recalc_face_normals(sc_, faces=sc_.faces[:]); parts.append(mesh_obj(ID + '_capscrew', sc_, _metal('cap screw brass', (0.55, 0.42, 0.20), 0.35)))
  # wedge on the cap iron, in the throat: tapered, its top cut to a rounded finial
  wo = [(0.03, 0.0046), (0.136, 0.0046), (0.142, 0.0085), (0.14, 0.0145), (0.131, 0.0175), (0.095, 0.0145), (0.06, 0.0095)]   # 18 Dec: slimmer wedge (the round lump dominated the plane)
  wb = bm_extrude_outline(wo, -0.02, 0.02)
  for v in wb.verts: v.co = E + U * v.co.x + N * v.co.y + Vector((0, -v.co.z, 0))
  bmesh.ops.recalc_face_normals(wb, faces=wb.faces[:]); parts.append(mesh_obj(ID + '_wedge', wb, wood))
  finish_static(parts); info['parts'] += ['body', 'cheeks', 'iron', 'wedge']
  # coffin smoother: no tote; the palm sits over the heel, fingers and thumb wrap the cheeks (hand span, not a fist)
  tool_point('hold', (0.03, 0, H * 0.55), 'hold', grip_axis=[1, 0, 0], grip='palm', grip_across=[0, 1, 0], grip_max_mm=75)
  tool_point('cut', (ex, 0, 0.0), 'cut', edge=[list(E + Vector((0, -0.018, 0))), list(E + Vector((0, 0.018, 0)))], blade_normal=list(N), cut_dir=list(-U), blade=ID + '_iron', shaving_mm=0.08)
  tool_point('adjust', (ex - 0.03, 0, 0.03), 'set', target=ID + '_wedge', how='tap the heel to back the iron, the iron head to advance it')
  n = content('shavings', 'curled beech shavings', 'part', ['pick_up', 'burn', 'kindle'], ROOT, (0.07, -0.09, 0.0))
  # 18 Dec (asset-thread eye call: the old shavings read as dark angular metal shards): fresh beech shavings are PALE
  # thin ribbons the width of the cut that roll into loose spirals (radius shrinking each turn, a little pitch so the
  # turns step sideways), edges a bit torn, the ribbon cupped across its width; a flat tail where it left the mouth.
  rs_ = random.Random(SEED + 77)
  kinds = [(0.013, 1.8, 0.009, 0.014, 0.022), (0.010, 1.5, 0.006, 0.011, 0.014), (0.015, 1.2, 0.012, 0.016, 0.030),
           (0.008, 2.2, 0.004, 0.008, 0.010), (0.012, 0.9, 0.008, 0.013, 0.034), (0.009, 1.7, 0.007, 0.010, 0.016)]
  spots = [(0.0, 0.0), (0.034, 0.016), (0.010, -0.030), (0.060, -0.014), (-0.028, 0.020), (0.040, -0.044)]
  for k, (R0, turns, pitch, hw_, tail) in enumerate(kinds):
    ox, oy = spots[k]; rot_ = rs_.uniform(-0.7, 0.7); ph = rs_.uniform(0, 6.0); cup = rs_.uniform(0.06, 0.16)
    shade = rs_.uniform(0.9, 1.06)
    cl = []   # centre line (x along the ribbon, z up), axial offset y, local radius of curvature
    for j in range(7): cl.append((-tail + tail * j / 6, 0.0, 0.0))
    nseg = int(turns * 30)
    for j in range(1, nseg + 1):
      a = 2 * math.pi * turns * j / nseg; rr = R0 * (1 - 0.45 * j / nseg)
      cl.append((rr * math.sin(a), pitch * a / (2 * math.pi), R0 - rr * math.cos(a) + (R0 - rr) * 0.0))
    sb = bmesh.new(); rows = []; NW = 5
    for j, (x, y, z) in enumerate(cl):
      jp, jn = cl[max(j - 1, 0)], cl[min(j + 1, len(cl) - 1)]
      tx, tz = jn[0] - jp[0], jn[2] - jp[2]; tl = math.hypot(tx, tz) or 1.0; nx, nz = -tz / tl, tx / tl   # in-plane normal
      e0 = hw_ * (1 + 0.05 * math.sin(0.41 * j + ph) + 0.025 * math.sin(1.3 * j)); e1 = hw_ * (1 + 0.05 * math.sin(0.29 * j + ph * 2) + 0.025 * math.cos(1.1 * j))
      ring = []
      for c in range(NW):
        u = -1 + 2 * c / (NW - 1); w_ = u * (e1 if u > 0 else e0); lift = cup * hw_ * 0.35 * u * u   # cupped: edges curl toward the roll
        lx, ly, lz = x + nx * lift, y + w_, z + nz * lift + 0.0003
        ring.append(Vector((ox + lx * math.cos(rot_) - ly * math.sin(rot_), oy + lx * math.sin(rot_) + ly * math.cos(rot_), max(0.0002, lz))))
      rows.append([sb.verts.new(p) for p in ring])
    for j in range(len(rows) - 1):
      for c in range(NW - 1): sb.faces.new((rows[j][c], rows[j][c + 1], rows[j + 1][c + 1], rows[j + 1][c]))
    sb.normal_update(); bmesh.ops.solidify(sb, geom=sb.faces[:], thickness=0.00035); sb.normal_update(); bmesh.ops.recalc_face_normals(sb, faces=sb.faces[:])
    col = tuple(min(1.0, c_ * shade) for c_ in (0.58, 0.43, 0.26))   # fresh-cut beech, linear (sRGB ~200,175,140)
    mesh_obj(n.name + '_curl%d' % k, sb, flat_mat('beech shaving %d' % k, col, rough=0.62, spec=0.25), parent=n, smooth=True, uv=False)
  KIND = 'tool'; era_meta(era='IV', type='plane', mass_kg=1.3, front=[0, -1], rest='sole')
R_['hand_plane'] = hand_plane

def screwdriver():
  # 6 mm flat-blade screwdriver (era V/VI): two-tone moulded handle with flats so it does not roll, chrome-vanadium
  # shaft, hardened flat tip 6.0 x 1.0 mm; lies on the handle's belly with the tip touching; three wood screws with it.
  global KIND; parts = []; zc = 0.016
  hp = plastic('screwdriver handle', (0.24, 0.03, 0.02), 0.3); hb = plastic('handle band', (0.03, 0.03, 0.03), 0.6)
  st = _metal('screwdriver shaft', (0.62, 0.62, 0.63), 0.3)
  def hr(x): return 0.012 + 0.004 * min(1.0, x / 0.03) - 0.001 * max(0.0, (x - 0.03) / 0.05) - 0.006 * max(0.0, (x - 0.08) / 0.02)
  rows = [sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), hr(x), hr(x), 2.8, 64) for x in [0.1 * j / 30 for j in range(31)]]
  hm = bm_loft(rows)
  for v in hm.verts:   # 18 Dec: eight moulded flutes along the grip (a smooth round blob read as a toy next to real drivers)
    y_, z_ = v.co.y, v.co.z - zc; r_ = math.hypot(y_, z_); x_ = v.co.x
    if r_ < 1e-6 or not 0.006 < x_ < 0.086: continue
    fade = min(1.0, (x_ - 0.006) / 0.01, (0.086 - x_) / 0.01); th = math.atan2(z_, y_)
    k_ = 1 - 0.09 * fade * (0.5 + 0.5 * math.cos(8 * th)) ** 6
    v.co.y, v.co.z = y_ * k_, zc + z_ * k_
  parts.append(mesh_obj(ID + '_handle', hm, hp))
  parts.append(mesh_obj(ID + '_band', bm_loft([sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), hr(x) + 0.0004, hr(x) + 0.0004, 2.8, 24) for x in (0.038, 0.048, 0.058, 0.068)]), hb))
  srows = []
  for j in range(25):
    x = 0.095 + 0.105 * j / 24; s = max(0.0, (x - 0.185) / 0.015)
    srows.append(sec_ring((x, 0, zc), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.003, 0.003 - 0.00255 * s ** 0.6, 2.0 + 6.0 * s, 20))
  parts.append(mesh_obj(ID + '_shaft', bm_loft(srows), st))
  parts = [weld(parts)]   # shaft moulded into the handle
  finish_static(parts); info['parts'] += ['handle', 'shaft', 'tip']
  tool_point('hold', (0.05, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  # lie it down: turn about the handle's front belly until the tip touches (use data given in the laid-down frame)
  ang = math.atan2(zc - 0.0005, 0.2 - 0.03); R3 = Matrix.Rotation(ang, 3, 'Y'); tp = Vector((0.03, 0, 0)) + R3 @ Vector((0.2 - 0.03, 0, zc))
  tool_point('drive', (0.2, 0, zc), 'drive', size_mm=6.0, tip=list(tp), dir=list(R3 @ Vector((1, 0, 0))), width_axis=[0, 1, 0], thick_axis=list(R3 @ Vector((0, 0, 1))))
  place_all(Matrix.Translation((0.03, 0, 0)) @ Matrix.Rotation(ang, 4, 'Y') @ Matrix.Translation((-0.03, 0, 0)))
  for k in range(3):
    n = content('screw%d' % k, 'wood screw 4 x 30 mm, slotted', 'part', ['drive', 'fix'], ROOT, (0.06 + k * 0.025, -0.05 - 0.008 * k, 0.0), (0, 0, 0.4 * k))
    sb = bm_tube([Vector((0.003, 0, 0.004)), Vector((0.03, 0, 0.004))], 0.002, 12); mesh_obj(n.name + '_shank', sb, _metal('zinc screw', (0.55, 0.56, 0.58), 0.4), parent=n)
    hd = bm_tube([Vector((0.0, 0, 0.004)), Vector((0.0035, 0, 0.004))], 0.004, 16); mesh_obj(n.name + '_head', hd, _metal('zinc screw', (0.55, 0.56, 0.58), 0.4), parent=n)
  KIND = 'tool'; era_meta(era='V', type='screwdriver', stable_margin_m=0.005, mass_kg=0.09, front=[0, -1], rest='side')
R_['screwdriver'] = screwdriver

def _loft_uv(rings, tile_u):
  """bm_loft that also lays UVs: u = distance along the loft / tile_u, v = once round (0..1), seam split per face.
  Caps get a small planar patch. For sleeves, grips and cords whose baked detail runs along or round them."""
  bm = bmesh.new(); k = len(rings[0]); R_ = [[bm.verts.new(v) for v in r] for r in rings]; uvl = bm.loops.layers.uv.verify()
  cs = [sum(rr, Vector()) / k for rr in rings]; s = [0.0]
  for j in range(1, len(rings)): s.append(s[-1] + (cs[j] - cs[j - 1]).length)
  for j in range(len(R_) - 1):
    for i in range(k):
      f = bm.faces.new((R_[j][i], R_[j][(i + 1) % k], R_[j + 1][(i + 1) % k], R_[j + 1][i]))
      for l, (jj, ii) in zip(f.loops, ((j, i), (j, i + 1), (j + 1, i + 1), (j + 1, i))): l[uvl].uv = (s[jj] / tile_u, ii / k)
  for j, rv in ((0, R_[0][::-1]), (len(R_) - 1, R_[-1])):
    f = bm.faces.new(rv)
    for l in f.loops: d = l.vert.co - cs[j]; l[uvl].uv = (s[j] / tile_u + 0.02 * d.length / 0.006, 0.5 + 0.5 * math.atan2(d.z, d.y) / math.pi)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

def _dip_grip_mat(name, n=1024, tile_u=0.12, body=(0.30, 0.045, 0.03), capc=(0.045, 0.047, 0.052), dust=0.0):
  """dipped vinyl grip on _loft_uv's layout (u along, v round): oxblood, a slate cap dipped over the butt end, moulded
  ribs across the palm, orange-peel skin, palm-polished where the hand closes, dirt packed in the ribs and at the lip"""
  g = np.random.default_rng(SEED + 29); rows, cols = np.mgrid[0:n, 0:n].astype(np.float32); u = cols / n; L = u * tile_u   # metres from the lip
  peel = _gblur(g.normal(0, 1, (n, n)).astype(np.float32), 1.6); peel /= peel.std() + 1e-6
  pal = np.clip((L - 0.012) / 0.006, 0, 1) * np.clip((0.070 - L) / 0.006, 0, 1)   # rib field between the guard and the cap
  rib = 0.5 - 0.5 * np.cos(2 * math.pi * L / 0.0019); rib = rib ** 3 * pal
  cap = np.clip((L - 0.074) / 0.0015, 0, 1)   # second dip over the butt end
  cloud = _k1_smooth(g, n, 5); cloud = (cloud - cloud.mean()) / (cloud.std() + 1e-6)
  lin = np.array(body, np.float32)[None, None, :] * (1 - cap[..., None]) + np.array(capc, np.float32)[None, None, :] * cap[..., None]
  lin = lin * (1 + 0.05 * peel[..., None] + 0.06 * cloud[..., None]) * (1 - 0.35 * (1 - rib)[..., None] * pal[..., None] * 0.25)
  lip = np.exp(-L / 0.002); lin = lin * (1 - 0.35 * lip[..., None]) * (1 - 0.30 * (rib < 0.05)[..., None] * pal[..., None] * 0.5)   # grime at the lip and between ribs
  if dust > 0:   # PLIERS_TONE (15 Dec): workshop dust settles grey in the ribs and the lip, and old vinyl chalks paler and
    # less red away from the palm (the hand keeps the palm band clean and dark); real grips read as muted brick, not wet red
    dz = np.clip(0.6 * (rib < 0.05) * pal + 0.8 * lip + 0.35 * (1 - pal) * (1 - cap) + 0.25 * np.clip(cloud, 0, 2), 0, 1) * dust
    lum = (lin * np.array((0.2126, 0.7152, 0.0722), np.float32)).sum(-1, keepdims=True)
    lin = lin * (1 - dz[..., None]) + (0.6 * lum + 0.4 * np.array((0.10, 0.095, 0.088), np.float32)) * dz[..., None]
  lin = np.clip(lin, 0, 1); col = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
  r = np.clip(0.55 + 0.15 * dust + 0.05 * peel - 0.12 * pal * (0.5 + 0.5 * cloud) - 0.05 * cap, 0.3, 0.8).astype(np.float32)
  h = 1.2 * rib + 0.05 * peel - 0.6 * np.exp(-((L - 0.0735) / 0.0005) ** 2)   # ribs, skin, the step where the cap dip ends
  m = image_mat(name, np.dstack([col, np.ones((n, n), np.float32)]).astype(np.float32), r, spec=0.5, nrm=height_to_normal(h, 4.0).astype(np.float32))
  m['tile'] = tile_u; return m

def _pliers_wavecairn():
  # combination pliers (era V/VI), 180 mm: two forged halves lapped at a riveted pivot (each half thinned to half
  # thickness inside the joint, so nothing passes through anything), serrated flat jaws, dipped grips; lies flat.
  # The lower half is fixed; the upper half turns on the rivet (squeeze closes, open spreads the jaws 25 deg).
  global KIND; t = 0.010; z0 = 0.002; rp = 0.011; g = 0.00005
  steel = _metal('pliers steel', (0.50, 0.50, 0.52), 0.38); grip = plastic('pliers grip', (0.30, 0.04, 0.025), 0.35)
  hw = 0.005   # half width of a handle bar
  def jaw_w(x): return 0.009 - 0.005 * max(0.0, x - rp) / (0.05 - rp)
  def yc(x): return 0.0057 + 0.17 * max(0.0, -x - rp)
  def arc(a0, a1, n=8): return [(rp * math.cos(a0 + (a1 - a0) * k / n), rp * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
  def cx(y): return math.sqrt(max(rp * rp - y * y, 0.0))
  def half(s, za, zb, zd0, zd1, nm, parent, hole=False):
    # s = +1: jaw on +y, handle on -y; outlines stop ON the pivot circle (inside it each half is a half-thickness lap)
    y0 = 0.0003; xs = [rp + (0.05 - rp) * k / 12 for k in range(13)]
    jaw = [(cx(y0), y0)] + [(x, y0) for x in xs] + [(0.05, jaw_w(0.05))] + [(x, jaw_w(x)) for x in xs[::-1][1:]] + [(cx(0.009), 0.009)] + arc(math.asin(0.009 / rp), math.asin(y0 / rp))[1:-1]
    hx = [-rp - (0.13 - rp) * k / 16 for k in range(17)]
    yl, yh = yc(-rp) - hw, yc(-rp) + hw
    hdl = [(-cx(yl), -yl)] + [(x, -(yc(x) - hw)) for x in hx] + [(x, -(yc(x) + hw)) for x in hx[::-1]] + [(-cx(yh), -yh)] + [(rp * math.cos(a), rp * math.sin(a)) for a in [math.pi + math.asin(yh / rp) - (math.asin(yh / rp) - math.asin(yl / rp)) * k / 8 for k in range(1, 8)]]
    if s < 0: jaw = [(x, -y) for x, y in jaw][::-1]; hdl = [(x, -y) for x, y in hdl][::-1]
    ps = [mesh_obj(nm + '_jaw', bm_extrude_outline(jaw, za, zb), steel, parent=parent), mesh_obj(nm + '_handle', bm_extrude_outline(hdl, za, zb), steel, parent=parent)]
    disc = [((rp - 0.0002) * math.cos(2 * math.pi * k / 40), (rp - 0.0002) * math.sin(2 * math.pi * k / 40)) for k in range(40)]   # running clearance: the other half turns round it
    holes = [[(0.0032 * math.cos(2 * math.pi * k / 16), 0.0032 * math.sin(2 * math.pi * k / 16)) for k in range(16)][::-1]] if hole else []
    ps.append(mesh_obj(nm + '_lap', bm_extrude_outline(disc, zd0, zd1, holes=holes), steel, parent=parent))
    gx = [x for x in hx if x <= -0.045]
    go = [(x, -(yc(x) - hw - 0.0013)) for x in gx] + [(x, -(yc(x) + hw + 0.0013)) for x in gx[::-1]]
    if s < 0: go = [(x, -y) for x, y in go][::-1]
    ps.append(mesh_obj(nm + '_grip', bm_extrude_outline(go, za - 0.0016 if za > 0.001 else za, zb + 0.0016), grip, parent=parent))
    return weld(ps)
  a_ = half(1, z0, z0 + t, z0, z0 + t / 2 - g, ID + '_lower', ROOT)
  rv = bm_lathe([(0, z0), (0.003, z0), (0.003, z0 + t), (0.0058, z0 + t + 0.0002), (0.0058, z0 + t + 0.0012), (0, z0 + t + 0.0014)], 24)
  a_ = weld([a_, mesh_obj(ID + '_rivet', rv, steel)])
  finish_static([a_]); info['parts'] += ['lower half', 'rivet', 'upper half', 'grips']
  up = node('upper', (0, 0, 0), {'use': 'squeeze', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [-25, 0], 'closed': 0})
  half(-1, z0, z0 + t, z0 + t / 2 + g, z0 + t, ID + '_upperhalf', up, hole=True)
  hx_ = -0.062; tool_point('hold', (hx_, 0, z0 + t / 2), 'hold', grip_axis=[1, 0, 0], grip='pair', grip_across=[0, 1, 0])   # the hand closes round BOTH handles: span across them
  tool_point('grip', (0.03, 0, z0 + t / 2), 'squeeze', target='upper', jaw_mm=0)
  n = content('wire', 'coil end of 2 mm steel wire', 'part', ['bend', 'cut', 'hold'], ROOT, (0, -0.06, 0))
  wp = [Vector((-0.06 + 0.012 * k, 0.012 * math.sin(k * 0.9), 0.001)) for k in range(11)]
  mesh_obj(n.name + '_wire', bm_tube(smooth_path(wp), 0.001, 8), _metal('wire', (0.55, 0.55, 0.56), 0.4), parent=n)
  KIND = 'tool'; era_meta(era='V', type='pliers', stable_margin_m=0.005, mass_kg=0.3, front=[0, -1], rest='flat')
def _pliers_duet(tone):
  # combination pliers (era V/VI), 184 mm, designed as two drop-forged halves lapped at a riveted pivot (each half
  # thinned to half thickness inside the joint, so nothing passes through anything; the rivet is peened domed on both
  # faces). Each jaw has three working zones from the tip back: serrated flat jaws (1.2 mm pitch cross teeth, tip meets
  # tip), a serrated round pipe grip, and side cutters ground to a V that meet at mid thickness. Handles thin from the
  # 10 mm head to 7 mm and bow gently apart; dipped vinyl grips (oxblood, slate cap) with a guard flare, moulded palm
  # ribs and a rounded butt. Lies flat on its grips. The lower half is fixed; the upper half turns on the rivet
  # (squeeze closes, open spreads the jaws 30 deg).
  global KIND; t = 0.010; zm = 0.0059; z0 = zm - t / 2; z1 = zm + t / 2; rp = 0.011; g = 0.00005; y0 = 0.0003; hw = 0.0042; C = 0.0005
  if tone:   # PLIERS_TONE=1 (15 Dec, photo re-score: colour too strong): ground-bright tool steel with few rust spots, grips a
    # muted brick red (R/G 3.4, was 6.7) with a graphite cap, dust in the ribs and chalked vinyl off the palm
    steel = mat_once('pliersteel', lambda: _old_steel('pliers forged steel', (0.56, 0.56, 0.565), rust=0.4))
    grip = mat_once('pliersgrip', lambda: _dip_grip_mat('pliers grip dipped vinyl plastic', body=(0.20, 0.06, 0.042), capc=(0.035, 0.036, 0.038), dust=0.35))
  else:
    steel = mat_once('pliersteel', lambda: _old_steel('pliers forged steel', (0.47, 0.47, 0.48)))
    grip = mat_once('pliersgrip', lambda: _dip_grip_mat('pliers grip dipped vinyl plastic'))
  def yc(x): d = max(0.0, -x - rp); return 0.0057 + 0.19 * d - 0.45 * d * d   # handle centreline: bows apart, then runs nearly straight
  def dyc(x): d = max(0.0, -x - rp); return 0.19 - 0.9 * d
  def jaw_w(x): q = min(1.0, max(0.0, (x - rp) / (0.05 - rp))); return 0.0045 + 0.0045 * (1 - q) ** 1.15
  def cx(y): return math.sqrt(max(rp * rp - y * y, 0.0))
  def arc(a0, a1, n=8): return [(rp * math.cos(a0 + (a1 - a0) * k / n), rp * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
  def zf(x):   # thickness factor: handles thin to 0.72 behind the head, jaws to 0.78 toward the tip
    if x < -0.018: e = min(1.0, (-x - 0.018) / 0.017); return 1 - 0.28 * e * e * (3 - 2 * e)
    if x > 0.03: return 1 - 0.22 * min(1.0, (x - 0.03) / 0.02)
    return 1.0
  # inner (working) edge of a jaw, pivot to tip, on +y
  inner = [(cx(y0), y0)] + [(0.0115 + 0.001 * k, y0) for k in range(10)]   # side cutters 11.5 - 20.5 mm
  for k in range(21):   # round pipe grip 21 - 31 mm, 2.6 mm deep, with its own teeth
    x = 0.021 + 0.0005 * k; e = (x - 0.026) / 0.005; inner.append((x, y0 + 0.0026 * math.sqrt(max(0.0, 1 - e * e)) + (0.0003 if k % 2 else 0.0)))
  for k in range(30):   # flat jaw teeth 32 - 49.4 mm: crests on y0 (tip meets tip), valleys 0.45 mm in
    inner.append((0.032 + 0.0006 * k, y0 + (0.00045 if k % 2 else 0.0)))
  inner.append((0.0496, y0)); iset = {(round(x, 7), round(y, 7)) for x, y in inner}
  cut = [p for p in inner if 0.0114 < p[0] < 0.0206]
  nose = [(0.0503, y0 + 0.001), (0.0505, 0.0025), (0.0500, 0.0039)]
  xo = [0.049 - (0.049 - rp - 0.0005) * k / 14 for k in range(15)]
  jaw = inner + nose + [(x, jaw_w(x)) for x in xo] + [(cx(0.009), 0.009)] + arc(math.asin(0.009 / rp), math.asin(y0 / rp))[1:-1]
  hx = [-rp - 0.0005 - (0.127 - rp - 0.0005) * k / 20 for k in range(21)]
  yl, yh = yc(-rp) - hw, yc(-rp) + hw
  hdl = [(-cx(yl), -yl)] + [(x, -(yc(x) - hw)) for x in hx] + [(-0.1275, -yc(-0.127))] + [(x, -(yc(x) + hw)) for x in hx[::-1]] + [(-cx(yh), -yh)] + \
        [(rp * math.cos(a), rp * math.sin(a)) for a in [math.pi + math.asin(yh / rp) - (math.asin(yh / rp) - math.asin(yl / rp)) * k / 8 for k in range(1, 8)]]
  def on_pivot(x, y): return abs(math.hypot(x, y) - rp) < 3e-4
  def half_bms(lap_lo, lap_hi, hole):
    """one half in the +y-jaw frame (bmesh list): jaw, handle, lap disc"""
    jb = _chamfer_prism(jaw, z0, z1, C, mid=True, cmask=lambda x, y: 0.0 if on_pivot(x, y) or (round(x, 7), round(y, 7)) in iset or (x, y) in nose[:1] else 1.0)
    for v in jb.verts:   # side cutters: grind each face back so the edges meet in a V at mid thickness
      if abs(v.co.y - y0) < 1e-6 and 0.0114 < v.co.x < 0.0206:
        e = min(1.0, (v.co.x - 0.0114) / 0.0015, (0.0206 - v.co.x) / 0.0015); v.co.y += 0.0024 * e * abs(v.co.z - zm) / (t / 2)
    hb = _chamfer_prism(hdl, z0, z1, C, cmask=lambda x, y: 0.0 if on_pivot(x, y) else 1.0)
    for b_ in (jb, hb):
      for v in b_.verts: v.co.z = zm + (v.co.z - zm) * zf(v.co.x)
    disc = [((rp - 0.0002) * math.cos(2 * math.pi * k / 48), (rp - 0.0002) * math.sin(2 * math.pi * k / 48)) for k in range(48)]   # running clearance: the other half turns round it
    holes = [[(0.0032 * math.cos(2 * math.pi * k / 20), 0.0032 * math.sin(2 * math.pi * k / 20)) for k in range(20)][::-1]] if hole else []
    return [jb, hb, bm_extrude_outline(disc, lap_lo, lap_hi, holes=holes)]
  def grip_bm():
    rows = []; xg0, xg1 = -0.042, -0.1335; bt = t * 0.72 / 2
    for j in range(45):
      u = j / 44; x = xg0 + (xg1 - xg0) * u; T_ = Vector((1, dyc(x) * -1, 0)).normalized(); N = Vector((-T_.y, T_.x, 0))
      fl = math.exp(-((u - 0.035) / 0.03) ** 2); sw = math.sin(math.pi * min(1.0, max(0.0, (u - 0.15) / 0.75)))
      a = hw + 0.0015 + 0.0018 * fl + 0.0005 * sw; b = bt + 0.0015 + 0.0004 * fl + 0.0003 * sw
      lp = min(1.0, u / 0.02); lp = lp * lp * (3 - 2 * lp); a = hw + 0.0005 + (a - hw - 0.0005) * lp; b = bt + 0.0005 + (b - bt - 0.0005) * lp   # rolled lip hugs the steel
      if u > 0.94: e = (u - 0.94) / 0.06; sc_ = max(0.12, math.sqrt(max(0.0, 1 - e * e))); a *= sc_; b *= sc_
      rows.append(sec_ring((x, -yc(x), zm), N, Vector((0, 0, 1)), a, b, 2.6, 28))
    return _loft_uv(rows, 0.12)
  def mirror(b_):
    for v in b_.verts: v.co.y = -v.co.y
    bmesh.ops.recalc_face_normals(b_, faces=b_.faces[:]); return b_
  def objs(bms, nm, parent, mats):
    out = []
    for k, (b_, m_) in enumerate(zip(bms, mats)):
      if m_ is grip: out.append(mesh_obj(nm + '_grip', b_, m_, parent=parent, uv=False))
      else: out.append(mesh_obj(nm + '_part%d' % k, b_, m_, parent=parent))
    return out
  # lower half (jaw +y, handle -y) with the rivet: one rigid solid
  lo = half_bms(z0, zm - g, False)
  rv = bm_lathe([(0, z0 - 0.0006), (0.0030, z0 - 0.00052), (0.0048, z0 - 0.0003), (0.0056, z0 - 0.00005), (0.0056, z0 + 0.0002), (0.0030, z0 + 0.0002),
                 (0.0030, z1 + 0.0002), (0.0056, z1 + 0.0002), (0.0056, z1 + 0.00045), (0.0048, z1 + 0.0007), (0.0030, z1 + 0.00092), (0, z1 + 0.001)], 28)
  ps = objs(lo + [rv], ID + '_lower', ROOT, [steel] * 4)
  a_ = weld(ps); a_.data.set_sharp_from_angle(angle=math.radians(40))
  gl = mesh_obj(ID + '_lower_grip', grip_bm(), grip, uv=False)
  finish_static([a_, gl]); info['parts'] += ['lower half (cutters, pipe grip, serrated jaw)', 'rivet', 'upper half', 'dipped grips']
  up = node('upper', (0, 0, 0), {'use': 'squeeze', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [-30, 0], 'closed': 0})
  ub = [mirror(b_) for b_ in half_bms(zm + g, z1, True)]
  u_ = weld(objs(ub, ID + '_upperhalf', up, [steel] * 3)); u_.data.set_sharp_from_angle(angle=math.radians(40))
  mesh_obj(ID + '_upperhalf_grip', mirror(grip_bm()), grip, parent=up, uv=False)
  hx_ = -0.07; tool_point('hold', (hx_, 0, zm), 'hold', grip_axis=[1, 0, 0], grip='pair', grip_across=[0, 1, 0])   # the hand closes round BOTH handles: span across them
  tool_point('grip', (0.04, 0, zm), 'squeeze', target='upper', jaw_mm=0, teeth_pitch_mm=1.2)
  tool_point('cut', (0.016, 0, zm), 'squeeze', target='upper', cutter='side', max_wire_mm=2.5)
  n = content('wire', 'coil end of 2 mm steel wire', 'part', ['bend', 'cut', 'hold'], ROOT, (0, -0.06, 0))
  wp = [Vector((-0.06 + 0.012 * k, 0.012 * math.sin(k * 0.9), 0.001)) for k in range(11)]
  mesh_obj(n.name + '_wire', bm_tube(smooth_path(wp), 0.001, 8), _metal('wire', (0.55, 0.55, 0.56), 0.4), parent=n)
  KIND = 'tool'; era_meta(era='V', type='pliers', stable_margin_m=0.005, mass_kg=0.3, front=[0, -1], rest='flat')
def pliers():
  # PLIERS_TONE (15 Dec): 1 (default) = Duet's b3-8 riveted combination pliers (duet/b3-spanner-pliers 4f11b92) in believable
  # colour; 0 = that build exactly as photo-scored (oxblood grips); 'base' = this branch's own earlier pliers
  t_ = os.environ.get('PLIERS_TONE', '0')
  if t_ == 'base': return _pliers_wavecairn()
  return _pliers_duet(t_ != '0')
R_['pliers'] = pliers

# ---------------------------------------------------------------- era III: smith's tongs (lapped pivot, like the pliers)
def smith_tongs():
  # flat-jaw smith's tongs (era III, first iron), 470 mm: two hand-forged iron halves lapped and riveted at the pivot
  # (each half thinned to half thickness inside the joint), 70 mm flat jaws, long reins that spread a little toward
  # the hand so the fist closes round both. Lies flat. The lower half is fixed, the upper turns on the rivet: squeezing
  # the reins closes the jaws on a bar; opened they spread 20 deg. Comes with the iron bar it holds at the forge.
  global KIND; t = 0.011; z0 = 0.0; rp = 0.013; g = 0.00005; hw = 0.0055; LJ = 0.075; LH = 0.395
  iron = scan_mat('forged iron rust scale', 'rusty_metal_02', '2k', rough_min=0.62, sat=0.4, target=(0.20, 0.18, 0.165), spec=0.3)
  def jaw_w(x): return 0.010 - 0.004 * max(0.0, x - rp) / (LJ - rp)
  def yc(x): return 0.0062 + 0.012 * max(0.0, -x - rp) / LH   # reins open ~25 mm over their length: one fist closes round both
  def arc(a0, a1, n=8): return [(rp * math.cos(a0 + (a1 - a0) * k / n), rp * math.sin(a0 + (a1 - a0) * k / n)) for k in range(n + 1)]
  def cx(y): return math.sqrt(max(rp * rp - y * y, 0.0))
  def half(s, za, zb, zd0, zd1, nm, parent, hole=False):
    y0 = 0.0003; xs = [rp + (LJ - rp) * k / 12 for k in range(13)]
    jaw = [(cx(y0), y0)] + [(x, y0) for x in xs] + [(LJ, jaw_w(LJ))] + [(x, jaw_w(x)) for x in xs[::-1][1:]] + [(cx(0.010), 0.010)] + arc(math.asin(0.010 / rp), math.asin(y0 / rp))[1:-1]
    hx = [-rp - (0.065 - rp) * k / 8 for k in range(9)]   # flat forged shoulder by the pivot; round reins beyond it
    yl, yh = yc(-rp) - hw, yc(-rp) + hw
    hdl = [(-cx(yl), -yl)] + [(x, -(yc(x) - hw)) for x in hx] + [(x, -(yc(x) + hw)) for x in hx[::-1]] + [(-cx(yh), -yh)] + [(rp * math.cos(a), rp * math.sin(a)) for a in [math.pi + math.asin(yh / rp) - (math.asin(yh / rp) - math.asin(yl / rp)) * k / 8 for k in range(1, 8)]]
    if s < 0: jaw = [(x, -y) for x, y in jaw][::-1]; hdl = [(x, -y) for x, y in hdl][::-1]
    ps = [mesh_obj(nm + '_jaw', bm_extrude_outline(jaw, za, zb), iron, parent=parent), mesh_obj(nm + '_rein', bm_extrude_outline(hdl, za, zb), iron, parent=parent)]
    disc = [((rp - 0.0002) * math.cos(2 * math.pi * k / 40), (rp - 0.0002) * math.sin(2 * math.pi * k / 40)) for k in range(40)]
    holes = [[(0.0035 * math.cos(2 * math.pi * k / 16), 0.0035 * math.sin(2 * math.pi * k / 16)) for k in range(16)][::-1]] if hole else []
    ps.append(mesh_obj(nm + '_lap', bm_extrude_outline(disc, zd0, zd1, holes=holes), iron, parent=parent))
    # rein: a round bar drawn out from the shoulder, tapering from 11 to 8 mm toward the hand, slightly hammered
    rx = [-0.058 - (LH - 0.058) * k / 30 for k in range(31)]
    pts = [Vector((x, -s * yc(x), (za + zb) / 2 + 0.0002 * math.sin(k * 1.7))) for k, x in enumerate(rx)]
    rs = [min(hw, (zb - za) / 2) * (1 - 0.27 * k / 30) * (1 + 0.03 * math.sin(k * 2.3)) for k in range(31)]
    ps.append(mesh_obj(nm + '_reinbar', _k1_rod(pts, rs, 14), iron, parent=parent))
    return weld(ps)
  a_ = half(1, z0, z0 + t, z0, z0 + t / 2 - g, ID + '_lower', ROOT)
  rv = bm_lathe([(0, z0), (0.0033, z0), (0.0033, z0 + t), (0.0065, z0 + t + 0.0003), (0.006, z0 + t + 0.0028), (0, z0 + t + 0.0032)], 24)   # hammered rivet head
  a_ = weld([a_, mesh_obj(ID + '_rivet', rv, iron)])
  finish_static([a_]); info['parts'] += ['lower half', 'rivet', 'upper half']
  up = node('upper', (0, 0, 0), {'use': 'squeeze', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [-20, 0], 'closed': 0})
  half(-1, z0, z0 + t, z0 + t / 2 + g, z0 + t, ID + '_upperhalf', up, hole=True)
  tool_point('hold', (-0.30, 0, z0 + t / 2), 'hold', grip_axis=[1, 0, 0], grip='pair', grip_across=[0, 1, 0])
  tool_point('grip', (0.045, 0, z0 + t / 2), 'squeeze', target='upper', jaw_mm=0)
  n = content('bar', 'bar of bloomery iron, 20 x 12 mm', 'part', ['hold', 'heat', 'forge'], ROOT, (0.0, -0.07, 0.0))
  mesh_obj(n.name + '_bar', bm_box(0.26, 0.020, 0.012, (0, 0, 0.006), bevel=0.0015), iron, parent=n)
  KIND = 'tool'; era_meta(era='III', type='tongs', stable_margin_m=0.005, mass_kg=0.9, front=[0, -1], rest='flat')
R_['smith_tongs'] = smith_tongs

# ---------------------------------------------------------------- era VI: first-aid kit (hinged case, stocked)
def first_aid_kit():
  # carry case first-aid kit: 260 x 180 x 90 mm moulded green case, hinged lid with the white first-aid cross (the
  # ISO safety-sign cross, not any society's emblem), fold-flat carry handle on the front, two snap latches. Stocked:
  # roll bandages, sterile pads, a box of plasters, scissors, gloves. Lies flat, lid down.
  global KIND; parts = []; W_, D_, Ht = 0.26, 0.18, 0.045; w = 0.0025
  case = plastic('first aid case', (0.055, 0.125, 0.075), 0.45); white = plastic('first aid cross white', (0.80, 0.80, 0.78), 0.45)   # precheck: green (0.04,0.24,0.10) was saturation z +2.7
  def tray(z0, h, up):   # open box: floor (top or bottom) + four walls, rounded corners outside
    o = rrect_slab(W_, D_, h, 0.014, 0.003, (0, 0, z0))
    inner = rrect_slab(W_ - 2 * w, D_ - 2 * w, h, 0.012, 0.0, (0, 0, z0 + (w if up else -w)))
    return o, inner
  o, inner = tray(0.0, Ht, True)
  base = mesh_obj(ID + '_base', o, case); _k1_cut(base, [inner]); parts.append(base)
  for sx in (-1, 1):   # hinge knuckles on the back edge (fixed halves)
    parts.append(mesh_obj(ID + '_knuckle%d' % (sx + 1), _k1_cyl((sx * 0.085 - 0.012, D_ / 2 + 0.003, Ht), (sx * 0.085 + 0.012, D_ / 2 + 0.003, Ht), 0.0035, 16), case))
  # carry handle on the front: a fold-flat bar on two lugs
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_lug%d' % (sx + 1), bm_box(0.012, 0.010, 0.014, (sx * 0.055, -D_ / 2 - 0.004, Ht * 0.5), bevel=0.002), case))
  hb = _k1_rod([Vector((-0.06, -D_ / 2 - 0.004, Ht * 0.5)), Vector((-0.052, -D_ / 2 - 0.030, Ht * 0.5)), Vector((0.052, -D_ / 2 - 0.030, Ht * 0.5)), Vector((0.06, -D_ / 2 - 0.004, Ht * 0.5))], [0.0065, 0.0085, 0.0085, 0.0065], 16)   # 17 mm bar, 21 mm of finger room
  parts.append(mesh_obj(ID + '_handle', hb, case))
  finish_static(parts); info['parts'] += ['case', 'lid', 'handle', 'latches', 'hinges']
  # lid: same shell upside down, hinged on the back edge at its top
  ld = node('lid', (0, D_ / 2 + 0.003, Ht), {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed': 0, 'open_deg': -105})
  lo_, li_ = tray(Ht + 0.0005, Ht - 0.008, False)
  for v in lo_.verts: v.co -= ld.location   # lid part is local to its hinge node; the cutter stays in world space
  lid = mesh_obj(ld.name + '_shell', lo_, case, parent=ld); _k1_cut(lid, [li_])
  zt = Ht + 0.0005 + Ht - 0.008 - ld.location.z
  # one plus-shaped plate (two crossed boxes shared a top plane: the overlap rendered black)
  a_, b_ = 0.025, 0.008; cy_ = -D_ / 2 - 0.003
  plus = [(b_, b_), (a_, b_), (a_, -b_), (b_, -b_), (b_, -a_), (-b_, -a_), (-b_, -b_), (-a_, -b_), (-a_, b_), (-b_, b_), (-b_, a_), (b_, a_)]
  mesh_obj(ld.name + '_cross', bm_extrude_outline([(x, y + cy_) for x, y in plus], zt - 0.0001, zt + 0.0007), white, parent=ld)
  for sx in (-1, 1):   # latch tabs on the lid's front edge
    mesh_obj(ld.name + '_latch%d' % (sx + 1), bm_box(0.022, 0.004, 0.012, (sx * 0.095, -D_ - 0.003 - 0.0028, -0.002), bevel=0.001), white, parent=ld)
  use_point('open', (0, -D_ / 2 + 0.01, 2 * Ht - 0.004), 'open', target='lid')
  use_point('hold', (0, -D_ / 2 - 0.030, Ht * 0.5), 'hold', grip_axis=[1, 0, 0], grip='carry', grip_across=[0, 1, 0], grip_min_mm=6)
  # stock, resting on the floor of the case
  fl = w; cloth = mat_once('bandage', lambda: flat_mat('cotton bandage cloth', (0.80, 0.78, 0.72), rough=0.9, spec=0.2))
  for k in range(2):
    n = content('bandage%d' % k, 'roll bandage 8 cm', 'medical', ['unroll', 'wrap'], ROOT, (-0.085 + k * 0.045, 0.035, fl))
    mesh_obj(n.name + '_roll', _k1_cyl((0, -0.04, 0.019), (0, 0.04, 0.019), 0.019, 24), cloth, parent=n)
  n = content('pads', 'sterile gauze pads (10)', 'medical', ['open', 'apply'], ROOT, (0.055, 0.040, fl))
  mesh_obj(n.name + '_pack', bm_box(0.10, 0.075, 0.016, (0, 0, 0.008), bevel=0.002), mat_once('padpk', lambda: flat_mat('pad pack paper', (0.86, 0.88, 0.90), rough=0.7, spec=0.25)), parent=n)
  n = content('plasters', 'box of plasters, assorted', 'medical', ['open', 'apply'], ROOT, (-0.07, -0.045, fl))
  mesh_obj(n.name + '_box', bm_box(0.09, 0.055, 0.022, (0, 0, 0.011), bevel=0.0015), mat_once('plbox', lambda: flat_mat('plaster box card', (0.75, 0.35, 0.30), rough=0.6, spec=0.25)), parent=n)
  n = content('gloves', 'pair of nitrile gloves in a pouch', 'medical', ['wear'], ROOT, (0.0, -0.045, fl))
  mesh_obj(n.name + '_pouch', bm_box(0.045, 0.06, 0.008, (0, 0, 0.004), bevel=0.002), mat_once('glpk', lambda: flat_mat('glove pouch print', (0.30, 0.45, 0.70), rough=0.6, spec=0.3)), parent=n)
  n = content('scissors', 'blunt-tip bandage scissors', 'tool', ['hold', 'cut'], ROOT, (0.085, -0.045, fl), (0, 0, 0.0))
  st_ = mat_once('scis', lambda: flat_mat('scissor steel metal', (0.6, 0.6, 0.62), rough=0.3, metal=1.0))
  mesh_obj(n.name + '_blades', bm_box(0.075, 0.010, 0.003, (0.0, 0, 0.0015), bevel=0.0008), st_, parent=n)
  mesh_obj(n.name + '_bows', bm_box(0.030, 0.034, 0.004, (-0.045, 0, 0.002), bevel=0.002), plastic('scissor bows', (0.05, 0.05, 0.05), 0.6), parent=n)
  KIND = 'household'; era_meta(era='VI', type='first_aid_kit', mass_kg=0.9, front=[0, -1], rest='flat', note='each item usable: bandages wrap, pads apply, plasters apply, gloves wear, scissors cut')
R_['first_aid_kit'] = first_aid_kit

# ---------------------------------------------------------------- era IV: printer's brayer with inking plate, ink, composing stick
def ink_brayer():
  # hand ink roller for a printing shop (era IV): 100 mm cast rubber-composition roller turning freely on a steel axle
  # held in a bent iron frame, turned beechwood handle; lies on its roller and the handle end. Comes with the slate
  # inking slab, a tin of black ink with its lid, and a composing stick with a line of set type.
  global KIND; parts = []; R = 0.016; HL = 0.05
  iron = mat_once('bframe', lambda: flat_mat('blackened iron frame metal', (0.16, 0.16, 0.17), rough=0.45, metal=1.0))
  rub = mat_once('broll', lambda: flat_mat('roller composition rubber', (0.05, 0.045, 0.04), rough=0.55, spec=0.35))
  beech = mat_once('bbeech', lambda: flat_mat('oiled beech handle', (0.36, 0.22, 0.11), rough=0.45, spec=0.35))
  # axle (fixed, through the roller's bore) and the U frame from the axle ends back to the handle
  def toy(b, c):   # lathe about z -> about y, centred at c
    for v in b.verts: v.co = Vector((v.co.x + c[0], v.co.z + c[1], v.co.y + c[2]))
    bmesh.ops.recalc_face_normals(b, faces=b.faces[:]); return b
  parts.append(mesh_obj(ID + '_axle', toy(bm_lathe([(0, -HL - 0.006), (0.0025, -HL - 0.006), (0.0025, HL + 0.006), (0, HL + 0.006)], 16), (0, 0, R)), iron))
  for sy in (-1, 1):
    pts = [Vector((0, sy * (HL + 0.0045), R)), Vector((0.012, sy * (HL + 0.0045), R + 0.012)), Vector((0.045, sy * 0.030, R + 0.030)), Vector((0.075, sy * 0.006, R + 0.040))]
    parts.append(mesh_obj(ID + '_arm%d' % (sy + 1), _k1_rod(pts, [0.0032, 0.0032, 0.003, 0.003], 12), iron))
  # handle: turned, along +x, rising gently; its far end rests on the table
  hx0, hx1 = 0.072, 0.185; hz0, hz1 = R + 0.040, 0.013
  rows = []
  for j in range(17):
    t = j / 16; c = Vector((hx0 + (hx1 - hx0) * t, 0, hz0 + (hz1 - hz0) * t)); r_ = 0.006 + 0.007 * math.sin(math.pi * min(1.0, t * 1.15) / 1.0) ** 0.7 if t < 0.97 else 0.006
    d_ = Vector((hx1 - hx0, 0, hz1 - hz0)).normalized(); rows.append(sec_ring(c, d_.cross(Vector((0, 1, 0))), Vector((0, 1, 0)), r_, r_, 2.0, 18))
  parts.append(mesh_obj(ID + '_handle', bm_loft(rows), beech, grain=0))
  parts = [weld(parts)]
  finish_static(parts); info['parts'] += ['roller', 'axle', 'frame', 'handle']
  # roller: a thick tube on the axle (0.5 mm running clearance in its bore), its own turning part
  rl = node('roller', (0, 0, R), {'use': 'turn', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 360], 'free_spin': True})
  mesh_obj(rl.name + '_rubber', toy(bm_lathe([(0.003, -HL), (R, -HL), (R, HL), (0.003, HL), (0.003, -HL)], 48), (0, 0, 0)), rub, parent=rl)
  use_point('hold', tuple(Vector((hx0, 0, hz0)).lerp(Vector((hx1, 0, hz1)), 0.55)), 'hold', grip_axis=list(Vector((hx1 - hx0, 0, hz1 - hz0)).normalized()), grip='power', grip_min_mm=15)
  use_point('roll', (0, 0, 2 * R), 'turn', target='roller')
  # slate inking slab, tin of ink, composing stick with a line of type
  n = content('plate', 'slate inking slab', 'tool', ['spread_ink'], ROOT, (0.03, -0.20, 0.0))
  mesh_obj(n.name + '_slab', bm_box(0.24, 0.16, 0.006, (0, 0, 0.003), bevel=0.0015), _k1_stone('honed slate', (0.16, 0.16, 0.17), rough=0.55), parent=n)
  mesh_obj(n.name + '_ink', bm_box(0.12, 0.09, 0.0006, (0.02, 0.0, 0.0063)), mat_once('bink', lambda: flat_mat('rolled-out black printing ink gloss', (0.012, 0.012, 0.014), rough=0.15, spec=0.5)), parent=n)
  n = content('ink', 'tin of black letterpress ink', 'part', ['open', 'scoop'], ROOT, (0.24, -0.17, 0.0))
  mesh_obj(n.name + '_tin', bm_lathe([(0, 0), (0.035, 0), (0.035, 0.040), (0, 0.040)], 32), mat_once('btin', lambda: flat_mat('tinplate can metal', (0.55, 0.55, 0.56), rough=0.35, metal=1.0)), parent=n)
  mesh_obj(n.name + '_lid', bm_lathe([(0, 0.0400), (0.0365, 0.0400), (0.0365, 0.046), (0, 0.046)], 32), mat_once('blid', lambda: flat_mat('lid paint', (0.10, 0.10, 0.11), rough=0.5, spec=0.4)), parent=n)
  n = content('stick', 'composing stick with a line of set type', 'tool', ['hold', 'set_type'], ROOT, (0.03, 0.15, 0.0), (0, 0, 0.0))
  st_ = mat_once('bstick', lambda: flat_mat('steel composing stick metal', (0.58, 0.58, 0.60), rough=0.3, metal=1.0))
  mesh_obj(n.name + '_base', bm_box(0.20, 0.035, 0.003, (0, 0, 0.0015)), st_, parent=n)
  mesh_obj(n.name + '_back', bm_box(0.20, 0.003, 0.018, (0, 0.0175, 0.012)), st_, parent=n)
  mesh_obj(n.name + '_knee', bm_box(0.004, 0.034, 0.016, (0.04, 0.0, 0.011)), st_, parent=n)
  lead = mat_once('btype', lambda: flat_mat('type metal lead alloy', (0.40, 0.40, 0.42), rough=0.4, metal=1.0))
  for k in range(17):
    mesh_obj(n.name + '_sort%d' % k, bm_box(0.0034 + 0.0008 * (k % 3), 0.0236, 0.0035, (-0.095 + k * 0.0078, 0.003, 0.00475)), lead, parent=n)
  KIND = 'tool'; era_meta(era='IV', type='brayer', stable_margin_m=0.005, mass_kg=0.45, front=[0, -1], rest='ground', note='prints: ink spread on the plate, rolled onto the set type, paper pressed on')
R_['ink_brayer'] = ink_brayer

# ======================================================================== corded electric drill (era V)
def corded_drill():
  # early mains pistol drill, original design: cast aluminium motor housing with a vented end cap, a one-hand pistol
  # grip of black hard rubber ending in a round pommel, a trigger switch, a 10 mm keyed chuck on the gear nose, and its
  # rubber mains cord from the pommel to a plug. It lies on its side on the bench (housing and pommel both touch).
  # Comes with the chuck key and a canvas roll of twist bits. Built in the drill's own frame (x = spindle, z = up,
  # y = side) and laid down by W(): world = (x, -z, y + R).
  global KIND; parts = []; R = 0.030
  def W(bm):
    for v in bm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y + R))
    return bm
  Pw = lambda x, y, z: (x, -z, y + R)
  cast = mat_once('cdcast', lambda: flat_mat('housing cast aluminium metal', (0.47, 0.47, 0.45), rough=0.58, metal=1.0))
  rub = plastic('grip black hard rubber', (0.03, 0.028, 0.027), 0.6); X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
  zc = 0.17
  hr = []
  for j in range(21):
    t = j / 20; x = -0.092 + 0.124 * t; r_ = R * (1 - 0.10 * max(0.0, (0.08 - t) / 0.08))
    hr.append(sec_ring(Vector((x, 0, zc)), Y, Z, r_, r_, 2.0, 32))
  parts.append(mesh_obj(ID + '_housing', W(bm_loft(hr)), cast))   # motor section
  gc = bm_lathe([(0, 0), (0.0315, 0), (0.0315, 0.004), (0.0265, 0.006), (0.0245, 0.040), (0.021, 0.048), (0, 0.048)], 40)   # bolted flange, then the narrower gear case
  for v in gc.verts: v.co = Vector((0.030 + v.co.z, v.co.y, zc + v.co.x))
  parts.append(mesh_obj(ID + '_gearcase', W(gc), cast))
  for k in range(4):   # flange bolts
    a = math.pi / 4 + k * math.pi / 2; b_ = bm_lathe([(0, 0), (0.0028, 0), (0.0028, 0.0025), (0, 0.0025)], 12)
    for v in b_.verts: v.co = Vector((0.034 + v.co.z, 0.0285 * math.cos(a) + v.co.x, zc + 0.0285 * math.sin(a) + v.co.y))   # heads on the flange's front face
    parts.append(mesh_obj(ID + '_bolt%d' % k, W(b_), mat_once('cdbolt', lambda: flat_mat('bolt steel metal', (0.35, 0.35, 0.36), rough=0.4, metal=1.0))))
  ec = bm_lathe([(0, 0), (0.026, 0), (0.0275, 0.006), (0.0275, 0.012), (0, 0.012)], 40)   # black end cap over the brushes
  for v in ec.verts: v.co = Vector((-0.090 - v.co.z, v.co.y, zc + v.co.x))
  parts.append(mesh_obj(ID + '_endcap', W(ec), rub))
  nose = bm_lathe([(0, 0), (0.019, 0), (0.016, 0.022), (0, 0.022)], 32)
  for v in nose.verts: v.co = Vector((0.078 + v.co.z, v.co.y, zc + v.co.x))
  parts.append(mesh_obj(ID + '_nose', W(nose), cast))
  for k in range(6):   # vent slots round the motor end
    a = math.radians(-60 + 24 * k); parts.append(mesh_obj(ID + '_vent%d' % k, W(bm_box(0.026, 0.003, 0.0016, (-0.070, 0.0272 * math.sin(a), zc + 0.0272 * math.cos(a)), bevel=0.0005)), rub))
  # pistol grip: oval, leaning back, thickening into a round pommel that the drill rests on
  rows = []; g0, g1 = Vector((-0.020, 0, zc - 0.012)), Vector((-0.042, 0, 0.036))
  for j in range(19):
    t = j / 18; c = g0 + (g1 - g0) * t; pm = max(0.0, (t - 0.78) / 0.22)
    rows.append(sec_ring(c, X, Y, 0.021 + 0.009 * pm ** 0.7, 0.018 + (R - 0.018) * pm ** 0.7, 2.2, 24))
  rows.append(sec_ring(g1 + (g1 - g0).normalized() * 0.010, X, Y, 0.024, R - 0.004, 2.2, 24))
  parts.append(mesh_obj(ID + '_grip', W(bm_loft(rows)), rub))
  parts = [weld(parts)]
  # trigger: its top bears on the housing's underside, its face 3.5 mm in front of the grip; slides 2 mm back
  tg = node('trigger', Pw(0.0095, 0, 0.125), {'use': 'press', 'joint': 'slide', 'axis': [-1, 0, 0], 'travel_m': 0.002})
  tb = rrect_slab(0.011, 0.012, 0.0285, 0.004, 0.0015, (0.0, 0, -0.012))
  mesh_obj(tg.name + '_finger', _cd_local(tb), rub, parent=tg)
  # keyed chuck: its own turning part 1.5 mm clear of the nose; geared back ring the key's pinion meshes with
  ck = node('chuck', Pw(0.1015, 0, zc), {'use': 'turn', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 720], 'opens_mm': [0, 10], 'key': 'chuck_key'})
  st = mat_once('cdsteel', lambda: flat_mat('chuck steel metal', (0.62, 0.62, 0.64), rough=0.3, metal=1.0))
  cb = bm_lathe([(0.0, 0.0), (0.019, 0.0), (0.020, 0.010), (0.016, 0.012), (0.0155, 0.040), (0.011, 0.050), (0.0, 0.050)], 40, rfun=lambda t, z, r: r * (1 - 0.07 * (abs(math.sin(t * 18)) ** 2)) if z < 0.011 and r > 0.018 else r)
  for v in cb.verts: v.co = Vector((v.co.z, v.co.y, v.co.x))
  mesh_obj(ck.name + '_body', _cd_local(cb), st, parent=ck)
  for k in range(3):
    a = 2 * math.pi * k / 3; mesh_obj(ck.name + '_jaw%d' % k, _cd_local(bm_box(0.007, 0.003, 0.003, (0.0525, 0.0042 * math.cos(a), 0.0042 * math.sin(a)), bevel=0.0006)), st, parent=ck)
  finish_static(parts); info['parts'] += ['cast housing', 'gear nose', 'pistol grip', 'trigger', 'keyed chuck', 'mains cord']
  use_point('hold', Pw(-0.030, 0, 0.100), 'hold', grip_axis=list(Vector(Pw(*(g1 - g0).normalized())) - Vector(Pw(0, 0, 0))), grip='power', grip_across=[1, 0, 0])
  use_point('trigger', Pw(0.016, 0, 0.125), 'press', target=ID + '_trigger', press='trigger: motor on while held')
  use_point('chuck', Pw(0.130, 0, zc + 0.02), 'turn', target='chuck')
  # mains cord out of the pommel, lying on the bench in a loose loop to its plug
  cm = plastic('cord black rubber', (0.025, 0.025, 0.025), 0.7); r_ = 0.0035; pe = Vector(Pw(*(g1 + (g1 - g0).normalized() * 0.010)))
  c_cable('cord', 'rubber mains cord with plug', [(pe.x, pe.y - 0.005, r_), (pe.x - 0.03, pe.y + 0.04, r_), (-0.10, 0.10, r_), (-0.20, 0.06, r_), (-0.24, -0.04, r_)], r_, cm, ['mains'],
          ends=((1, 0.030, 0.045, 0.022, plastic('plug black', (0.03, 0.03, 0.03), 0.5)),), fixed_to=ID + '_grip')
  # chuck key: T handle + pinion shank
  n = content('chuck_key', 'chuck key', 'tool', ['turn', 'tighten', 'loosen'], ROOT, (0.05, -0.27, 0.0), (0, 0, 0.4), fits_item=ID + '_chuck')
  mesh_obj(n.name + '_bar', _k1_cyl((-0.032, 0, 0.005), (0.032, 0, 0.005), 0.005, 16), st, parent=n)
  mesh_obj(n.name + '_shank', _k1_cyl((0, 0.004, 0.005), (0, 0.045, 0.005), 0.0035, 16), st, parent=n)
  mesh_obj(n.name + '_pinion', bm_lathe([(0, 0), (0.0075, 0), (0.0075, 0.007), (0, 0.007)], 16, rfun=lambda t, z, r: r * (1 - 0.18 * (abs(math.sin(t * 6)) ** 2)) if r > 0.007 else r), st, parent=n).location = (0, 0.020, 0.0)
  # canvas roll of twist bits, rolled up and tied
  n2 = content('bit_roll', 'canvas roll of twist drill bits', 'tool', ['unroll', 'fit'], ROOT, (0.07, 0.09, 0.0), (0, 0, 0.0), fits_item=ID + '_chuck', sizes_mm=[2, 3, 4, 5, 6, 8, 10])
  mesh_obj(n2.name + '_canvas', _k1_cyl((-0.09, 0, 0.022), (0.09, 0, 0.022), 0.022, 24), mat_once('cdcanvas', lambda: flat_mat('canvas cloth', (0.28, 0.25, 0.16), rough=0.85, spec=0.3)), parent=n2)
  mesh_obj(n2.name + '_tie', _k1_cyl((0.03, 0, 0.022), (0.042, 0, 0.022), 0.0232, 24), mat_once('cdtie', lambda: flat_mat('tie leather', (0.20, 0.10, 0.05), rough=0.6, spec=0.3)), parent=n2)
  KIND = 'tool'; era_meta(era='V', type='corded_drill', mass_kg=2.4, power_w=250, volts=230, features=['trigger', 'keyed_chuck', 'mains_cord'], sounds=['motor_whine', 'gear_grind'], front=[1, 0], rest='side')
def _cd_local(bm):
  """node children: the drill-frame mesh (x, y side, z up) rotated into the laid-down frame (x, -z, y) with no offset"""
  for v in bm.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
  return bm
R_['corded_drill'] = corded_drill

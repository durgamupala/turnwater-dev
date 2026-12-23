# 1905 home: tableware, the pan, the icebox's food and the oak / painted-wood furniture of the first corner's house
# (home thread ak7q2q, 22 Dec: "the home is set around 1905"; camera eye 1.6 m, fov 66; held and table things are seen at
# 0.3-0.6 m, furniture at 1-4 m). exec'd by make.py after contents.py, in its namespace.
# Draw-call budget (kitchen ~470 draws against 150): every item here uses ONE material per finish, with the detail in a
# baked atlas (china: plate + mug + saucer share one 1024 image; oak: four real boards from the scan in one 1024 atlas).
# Recipes added: dining_table_1905, pan_1905, kitchen_dresser_1905, sink_unit_1905, counter_1905, bed_double_1905,
# icebox_eggs / icebox_apple / icebox_juice (the icebox's food as small glbs). Node names follow ID like every recipe.

def _srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def _smooth_noise(n, k, seed, m=None):
  g = np.random.default_rng(seed); c = g.normal(0, 1, (k, k)).astype(np.float32); m = m or n
  y, x = np.mgrid[0:n, 0:m].astype(np.float32); y = y * k / n; x = x * k / m; y0, x0 = y.astype(int), x.astype(int)
  ty, tx = y - y0, x - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
  return (c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty
def _img_node(nt, a, nm_, data):
  h, w = a.shape[:2]; im = bpy.data.images.new(nm_, w, h, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(a[::-1]).ravel().astype(np.float32)); im.pack()
  if data: im.colorspace_settings.name = 'Non-Color'
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; return t

# ------------------------------------------------------------------ china (plate, mug, saucer): one atlas
# 1905 everyday tableware: white earthenware ("ironstone") with a cobalt line band, clear lead glaze (gloss, faint
# crazing), unglazed foot ring. Atlas (1024): top-left = plate top seen from above (radius CH_R -> 0.24 of the image),
# top-right = plate underside, bottom = mug wrap (u around, v height 0..0.42) + plain glaze strip (v 0.44..0.49).
CH_R = 0.128; CH_N = 1024
BAND = (0.10, 0.20, 0.47)   # cobalt under the glaze, display sRGB
def _china_images():
  n = CH_N; g = np.random.default_rng(SEED + 1905)
  base = np.array((0.925, 0.915, 0.875), np.float32)
  col = np.ones((n, n, 3), np.float32) * base; rough = np.full((n, n), 0.07, np.float32); h = np.zeros((n, n), np.float32)
  lo = _smooth_noise(n, 6, SEED + 1); mid = _smooth_noise(n, 40, SEED + 2)
  col *= (1 + 0.012 * lo + 0.006 * mid)[..., None]; rough *= (1 + 0.25 * lo + 0.15 * mid); h += 0.25 * mid   # glaze pooling / orange peel
  yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n   # v (yy) runs bottom-up in UV space: row 0 of this array is v = 1 - 0.5/n
  vv = 1 - yy
  def disc(cu, cv):   # radius in metres of plate seen in a disc centred at (cu, cv)
    return np.hypot(xx - cu, vv - cv) / 0.24 * CH_R
  def ring(r, r0, w, soft=0.00025):
    return np.clip(1 - (np.abs(r - r0) - w / 2) / soft, 0, 1)
  # crazing: a fine network of cells (worn tableware), barely darker, only on the glazed faces
  vor = np.zeros((n, n), np.float32)
  pts = g.random((900, 2)).astype(np.float32)
  try:
    from scipy.spatial import cKDTree
    d_, _ = cKDTree(pts, boxsize=1.0).query(np.dstack([xx, vv]).reshape(-1, 2) % 1.0, k=2); edge = (d_[:, 1] - d_[:, 0]).reshape(n, n)
    vor = np.clip(1 - edge / 0.0025, 0, 1).astype(np.float32)
  except Exception: pass
  col *= (1 - 0.035 * vor)[..., None]
  # --- plate top
  rt = disc(0.25, 0.75); top = rt < CH_R * 1.04
  band = np.maximum(ring(rt, 0.1135, 0.0042), ring(rt, 0.1065, 0.0011))   # broad line on the rim + a hair line inside it
  well = ring(rt, 0.0965, 0.0008)
  k = np.maximum(band, well) * top
  col = col * (1 - k[..., None]) + np.array(BAND, np.float32) * (0.92 + 0.08 * lo[..., None]) * k[..., None]
  lip = np.clip((rt - 0.1245) / 0.003, 0, 1) * top; col = col * (1 - 0.18 * lip[..., None]) + np.array((0.70, 0.62, 0.50), np.float32) * 0.18 * lip[..., None]   # glaze runs thin over the rolled edge
  # knife marks in the well: fine straight scratches in the roughness only (seen as the window sheen breaks)
  sc_ = np.zeros((n, n), np.float32)
  for i in range(60):
    a = g.uniform(0, math.pi); c = g.uniform(-0.07, 0.07, 2); L = g.uniform(0.01, 0.04); nx, ny = -math.sin(a), math.cos(a)
    px_ = (xx - 0.25) / 0.24 * CH_R - c[0]; py_ = (vv - 0.75) / 0.24 * CH_R - c[1]
    along = px_ * math.cos(a) + py_ * math.sin(a); across = px_ * nx + py_ * ny
    sc_ = np.maximum(sc_, np.clip(1 - np.abs(across) / 0.00012, 0, 1) * (np.abs(along) < L / 2))
  rough = np.where(top & (rt < 0.09), np.maximum(rough, 0.07 + 0.25 * sc_), rough)
  # --- plate underside: glazed, the foot ring bare biscuit
  ru = disc(0.75, 0.75); und = ru < CH_R * 1.04
  foot = ((ru > 0.074) & (ru < 0.083)) & und
  fk = np.clip(1 - np.abs(ru - 0.0785) / 0.0047, 0, 1) ** 0.4 * und
  col = col * (1 - fk[..., None]) + np.array((0.80, 0.74, 0.63), np.float32) * (0.95 + 0.05 * mid[..., None]) * fk[..., None]
  rough = np.where(foot, 0.72, rough); h += np.where(foot, 0.4 * g.normal(0, 1, (n, n)).astype(np.float32) * 0.2, 0)
  # --- mug wrap (v 0..0.42 = mug height bottom..top): band just under the rim, a hair line below it
  mz = vv / 0.42 * 0.094; mug = vv < 0.42
  mb = np.maximum(ring(mz, 0.0815, 0.0055), ring(mz, 0.0745, 0.0012)) * mug
  col = col * (1 - mb[..., None]) + np.array(BAND, np.float32) * mb[..., None]
  mfoot = mug & (mz < 0.0035); col = np.where(mfoot[..., None], np.array((0.80, 0.74, 0.63), np.float32), col); rough = np.where(mfoot, 0.7, rough)
  col = np.clip(col, 0, 1); rough = np.clip(rough, 0.04, 1)
  return np.dstack([col, np.ones((n, n), np.float32)]).astype(np.float32), rough.astype(np.float32), height_to_normal(h, 0.6).astype(np.float32)
def china_mat():
  def mk():
    rgba, r_, n_ = _china_images(); m = image_mat('china glaze earthenware', rgba, r_, spec=0.5, nrm=n_); m['tile'] = 1.0; return m
  return mat_once('china1905', mk)
def _uv_disc(bm, cu, cv, under_split=True):
  uvl = bm.loops.layers.uv.verify(); s = 0.24 / CH_R
  for f in bm.faces:
    down = under_split and f.normal.z < -0.3
    for l in f.loops:
      x, y = l.vert.co.x, l.vert.co.y
      l[uvl].uv = ((0.75 if down else cu) + x * s, cv + y * s)
def _seam_u(f):
  """u = angle around z for each loop of a face, unwrapped so a face across the u = 0/1 seam does not span the image
  (glb_audit uvstretch caught the tumbler and the bottle, 22 Dec)"""
  us = [(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0 for l in f.loops]
  if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
  return us
def _uv_wrap(bm, h, plain=False):
  """mug / bowl: outside = wrap (u around, v = height, the band row); inside, floors, rims and handles = planar onto the
  plain glaze at the centre of the plate-underside disc (real texture area: a thin strip collapsed and uv_repair threw
  it onto the band)."""
  uvl = bm.loops.layers.uv.verify(); s = 0.24 / CH_R
  cx = cz = None
  if plain:
    xs = [v.co.x for v in bm.verts]; zs = [v.co.z for v in bm.verts]; cx = (min(xs) + max(xs)) / 2; cz = (min(zs) + max(zs)) / 2
  for f in bm.faces:
    c = f.calc_center_median(); out = (f.normal.x * c.x + f.normal.y * c.y) > 0 and abs(f.normal.z) < 0.7
    if plain:
      for l in f.loops: l[uvl].uv = (0.75 + (l.vert.co.x - cx) * s, 0.75 + (l.vert.co.z - cz) * s + l.vert.co.y * s * 0.5)
      continue
    if not out:
      for l in f.loops: l[uvl].uv = (0.75 + l.vert.co.x * s * 0.8, 0.75 + l.vert.co.y * s * 0.8)
      continue
    us = [(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0 for l in f.loops]
    if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
    for l, u in zip(f.loops, us): l[uvl].uv = (u, 0.42 * min(1, max(0, l.vert.co.z / h)))

def c_plate_1905(nm, parent, loc, rot=(0, 0, 0), seg=80):
  # 10 in (254 mm) dinner plate: foot ring 5 mm, well (eggs rest at 12 mm), coved marly up to a sloping rim, rolled
  # edge. ONE closed solid (top + underside + lip), glaze sheen from the atlas, cobalt band.
  n = content(nm, 'dinner plate', 'tool', ['hold', 'place', 'eat'], parent, loc, rot)
  top = cr_profile([(0.0, 0.0115), (0.060, 0.0115), (0.088, 0.0125), (0.096, 0.0150), (0.102, 0.0195), (0.115, 0.0225), (0.124, 0.0245)], 2)
  lip = [(0.1262, 0.0244), (0.1272, 0.0228), (0.1268, 0.0210), (0.1250, 0.0200)]
  under = cr_profile([(0.1235, 0.0198), (0.112, 0.0178), (0.099, 0.0140), (0.090, 0.0095), (0.084, 0.0058)], 2)
  foot = [(0.0835, 0.0040), (0.0830, 0.0006), (0.0822, 0.0), (0.0752, 0.0), (0.0745, 0.0008), (0.0740, 0.0048), (0.0, 0.0052)]
  prof = [(0.0, 0.0115)] + top[1:] + lip + under + foot
  prof = list(reversed(prof))   # bottom (centre underside) -> foot -> underside -> lip -> top -> centre
  bm = bm_lathe(prof, seg); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); _uv_disc(bm, 0.25, 0.75)
  mesh_obj(n.name + '_plate', bm, china_mat(), parent=n, uv=False); return n

def c_cup_1905(nm, parent, loc, rot=(0, 0, 0), espresso=False, liquid=None, level=0.8, seg=40):
  # 1905 banded earthenware mug, 0.4 l: straight wall slightly waisted, rolled rim, foot, a pulled loop handle.
  # Inside: a plain cylinder 37 mm radius from 10 mm up (the home pours tea as a 36 mm disc rising 12 -> 74 mm).
  r, h = 0.0415, 0.094; ri = 0.0372
  vol = round(math.pi * ri * ri * (h - 0.01) * 1000, 2)
  n = content(nm, 'mug', 'tool', ['hold', 'drink'], parent, loc, rot, volume_l=vol)
  outer = cr_profile([(0.0355, 0.0), (0.0395, 0.0035), (0.0412, 0.012), (0.0402, 0.045), (0.0410, 0.080), (0.0418, 0.0915)], 2)
  prof = [(0.0, 0.0012), (0.030, 0.0012), (0.0345, 0.0)] + outer + [(0.0412, 0.0938), (0.0395, 0.0942), (0.0378, 0.0925), (ri, 0.088), (ri, 0.03), (0.0368, 0.0125), (0.034, 0.0100), (0.0, 0.0098)]
  bm = bm_lathe(prof, seg); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); _uv_wrap(bm, h)
  P = [Vector((0.0395, 0, 0.078)), Vector((0.052, 0, 0.083)), Vector((0.064, 0, 0.074)), Vector((0.066, 0, 0.052)), Vector((0.060, 0, 0.032)), Vector((0.048, 0, 0.022)), Vector((0.039, 0, 0.024))]
  sm = []
  for i in range(len(P) - 1):
    p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
    for k in range(3):
      t = k / 3; sm.append(0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
  sm.append(P[-1]); hd = bmesh.new(); rows = []
  for i, p in enumerate(sm):   # oval section, flattened across (a pulled strap handle): 11 x 7 mm, thicker at the top joint
    t_ = (sm[min(i + 1, len(sm) - 1)] - sm[max(i - 1, 0)]).normalized(); b_ = Vector((0, 1, 0)); nn = b_.cross(t_).normalized(); w = 0.0055 + 0.0012 * (1 - i / len(sm)); th = 0.0036
    rows.append([hd.verts.new(p + nn * math.cos(2 * math.pi * k / 10) * th + b_ * math.sin(2 * math.pi * k / 10) * w) for k in range(10)])
  for j in range(len(rows) - 1):
    for k in range(10): hd.faces.new((rows[j][k], rows[j][(k + 1) % 10], rows[j + 1][(k + 1) % 10], rows[j + 1][k]))
  hd.faces.new(rows[0][::-1]); hd.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(hd, faces=hd.faces[:]); hd.normal_update(); _uv_wrap(hd, h, plain=True)
  bm_merge(bm, hd)
  mesh_obj(n.name + '_cup', bm, china_mat(), parent=n, uv=False)
  c_use(n, 'drink', (r * 0.9, 0, h)); c_use(n, 'hold', (0.065, 0, 0.05), grip='one_hand')
  return n

# ------------------------------------------------------------------ pressed-glass tumbler
# 1905 tumbler: plain round wall 2.5 mm, a heavy 9 mm base, fire-polished rim. The game draws glass as see-through
# with a sharp shine (no refraction; the home turns transmission into opacity 0.22), so clear glass reads by a NEAR-
# COLOURLESS very low-alpha body (no grey fill: a grey or bright colour at alpha reads as milky plastic), a bright,
# denser rim line and a slightly green thick base. No flat panels: flat-shaded facets under alpha read as streaks.
def glass_mat():
  def mk():
    n = 256; m, nt, bs = _img_mat('pressed glass soda-lime'); m['tile'] = 1.0
    vv = 1 - (np.mgrid[0:n, 0:n][0].astype(np.float32) + 0.5) / n
    a = np.full((n, n), 0.08, np.float32)
    a = np.where(vv < 0.15, 0.085, a); a = np.where((vv >= 0.15) & (vv < 0.19), 0.085 - (vv - 0.15) / 0.04 * 0.005, a)   # thick base
    a = np.where(vv > 0.988, 0.17, a)   # the rim: the same clear glass, a hair denser and brighter (r2: a 0.5 white ring read as a plastic cup)
    col = np.dstack([np.full((n, n), c, np.float32) for c in (0.40, 0.43, 0.42)])   # near-neutral and darkish: through 4 faces a pale colour added a milky haze
    col = np.where((vv < 0.19)[..., None], np.array((0.60, 0.66, 0.62), np.float32), col)   # r5: lighter, the faint soda-lime green of a thick clear base (0.40/0.45/0.42 read as a murky blue-grey puddle)   # thick base: a faint green edge (r3: 0.52 green read milky blue-green)   # the thick base shows the soda-lime green
    col = np.where((vv > 0.988)[..., None], np.array((0.80, 0.84, 0.83), np.float32), col)
    t = _img_node(nt, np.dstack([col, a]).astype(np.float32), 'pressed glass_d', False)
    nt.links.new(t.outputs[0], bs.inputs['Base Color']); nt.links.new(t.outputs[1], bs.inputs['Alpha'])
    bs.inputs['Roughness'].default_value = 0.03; bs.inputs['Specular IOR Level'].default_value = 0.6; bs.inputs['IOR'].default_value = 1.52
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    try: m.blend_method = 'BLEND'
    except Exception: pass
    return m
  return mat_once('glass1905', mk)
JUICE_FILL = 0.140   # the cordial's level (in the shoulder's foot)
def bottle_glass_mat():   # r5: a period cordial bottle in thick dark-green glass, OPAQUE (four rounds of see-through glass
  # over an opaque liquid read as an orange candle in a sleeve; no transmission in the game). The contents show only as
  # they do through real dark glass: darker below the fill line, the empty shoulder and neck a lighter bottle green
  # (light through one wall), a faint level line, and the lip's thick rolled glass lightest. Gloss gives the highlights.
  # v = 0.25 + 0.6 z / H on the walls, 0.01-0.14 on the base.
  def mk():
    n = 256; vv = 1 - (np.mgrid[0:n, 0:n][0].astype(np.float32) + 0.5) / n; vf = 0.25 + 0.6 * JUICE_FILL / 0.205
    lo = _smooth_noise(n, 5, SEED + 77)
    full = np.array((0.006, 0.020, 0.009), np.float32); empty_ = np.array((0.020, 0.064, 0.030), np.float32); lip = np.array((0.045, 0.110, 0.060), np.float32)   # dark: glass scatters almost nothing back (0.05-0.12 read as pale green paint)
    col = np.where((vv < vf)[..., None], full, empty_)
    col = np.where((np.abs(vv - vf) < 0.006)[..., None], full * 0.75, col)   # the level line (the meniscus seen through the wall)
    col = np.where((vv > 0.82)[..., None], lip, col); col = np.where((vv < 0.15)[..., None], np.array((0.012, 0.034, 0.016), np.float32), col)   # rolled lip; the thick base heel
    col = col * (1 + 0.04 * lo[..., None])   # faint seeds and waves in old glass
    m = image_mat('cordial bottle coloured glass', np.dstack([_srgb(np.clip(col, 0, 1)), np.ones((n, n), np.float32)]).astype(np.float32), np.where(vv < 0.29, 0.62, 0.05).astype(np.float32), spec=0.5)   # the heel and lowest 12 mm matte: glossy, the down-facing heel mirrored the bright lower sky as a white ring (a coaster again)
    m['tile'] = 1.0; return m
  return mat_once('bottleglass1905', mk)
def water_mat():
  def mk():
    m, nt, bs = _img_mat('drinking water liquid'); bs.inputs['Base Color'].default_value = (0.36, 0.42, 0.43, 1); bs.inputs['Alpha'].default_value = 0.035   # faint: the glass is clear, water barely tints it
    bs.inputs['Roughness'].default_value = 0.02; bs.inputs['IOR'].default_value = 1.33; m['tile'] = 1.0
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m
  return mat_once('water1905', mk)
def water_top_mat():   # the water's surface: a brighter line so the water level reads
  def mk():
    m, nt, bs = _img_mat('drinking water surface'); bs.inputs['Base Color'].default_value = (0.50, 0.57, 0.58, 1); bs.inputs['Alpha'].default_value = 0.04
    bs.inputs['Roughness'].default_value = 0.02; m['tile'] = 1.0
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m
  return mat_once('watertop1905', mk)
def water_men_mat():   # the meniscus: a bright 3 mm ring where the water meets the glass - the only line water draws
  def mk():
    m, nt, bs = _img_mat('drinking water meniscus'); bs.inputs['Base Color'].default_value = (0.78, 0.84, 0.85, 1); bs.inputs['Alpha'].default_value = 0.30
    bs.inputs['Roughness'].default_value = 0.02; m['tile'] = 1.0
    try: m.surface_render_method = 'BLENDED'
    except Exception: pass
    return m
  return mat_once('watermen1905', mk)
def c_glass_1905(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'glass of water', 'drink', ['open', 'pour', 'drink'], parent, loc, rot, liquid='water', volume_l=0.22, close='none (open glass)')
  H = 0.110; seg = 48; Rb, Rt = 0.0335, 0.0352; WT = 0.0035   # r5: near-straight, 3.5 mm walls (a tapered 2.5 mm wall read as a disposable cup)
  ro = lambda z: Rb + (Rt - Rb) * z / H
  outer = [(0.0, 0.0012), (0.027, 0.0008), (0.031, 0.0), (ro(0.0025) - 0.0006, 0.0010), (ro(0.0025), 0.0025)] + [(ro(z), z) for z in (0.012, 0.03, 0.05, 0.07, 0.09, 0.102, H - 0.0015)] + [(ro(H) - 0.0008, H - 0.0004)]
  inner = [(Rt - WT - 0.0008, H - 0.0006), (Rt - WT, H - 0.003)] + [(ro(z) - WT, z) for z in (H - 0.008, 0.08, 0.05, 0.025, 0.016)] + [(Rb - WT - 0.003, 0.0102), (0.020, 0.0092), (0.0, 0.0090)]
  allp = outer + inner; bm = bmesh.new(); rows = []
  for r_, z in allp:
    rows.append([bm.verts.new((math.cos(2 * math.pi * k / seg) * r_, math.sin(2 * math.pi * k / seg) * r_, z)) for k in range(seg)])
  for j in range(len(rows) - 1):
    if allp[j][0] == 0.0 and allp[j + 1][0] == 0.0: continue
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    fl = abs(f.normal.z) > 0.7
    us = _seam_u(f)
    for l, u in zip(f.loops, us): l[uvl].uv = (u, 0.01 + 0.13 * min(1, math.hypot(l.vert.co.x, l.vert.co.y) / Rt) if (fl and l.vert.co.z < 0.02) else min(0.999, max(0.001, l.vert.co.z / H)))
  mesh_obj(n.name + '_glass', bm, glass_mat(), parent=n, uv=False)
  # water: 0.22 l, from the inner floor up to 80 mm; its node origin is the inner floor (the home scales it in y).
  # children[1] stays the water body; the surface disc is part of the same mesh (second material) so the order holds.
  zw = 0.080; wr = lambda z: ro(z) - WT - 0.0004
  wb = bm_lathe([(0.0, 0.0094), (0.0195, 0.0096), (Rb - WT - 0.0034, 0.0106), (wr(0.016), 0.016), (wr(zw - 0.0015), zw - 0.0015), (wr(zw) - 0.0004, zw), (wr(zw) - 0.0034, zw - 0.0004), (0.0, zw - 0.0004)], 48)
  bmesh.ops.recalc_face_normals(wb, faces=wb.faces[:]); wb.normal_update()
  for f in wb.faces:
    c_ = f.calc_center_median(); f.material_index = 0 if f.normal.z < 0.5 or c_.z < zw - 0.002 else (2 if math.hypot(c_.x, c_.y) > wr(zw) - 0.0036 else 1)
  mesh_obj(n.name + '_water', wb, water_mat(), parent=n, mats=[water_mat(), water_top_mat(), water_men_mat()])
  c_use(n, 'drink', (0, 0, H)); c_use(n, 'hold', (0, 0, 0.05), grip='one_hand'); return n

# ------------------------------------------------------------------ silver-plated flatware (Old English pattern)
def silver_mat():
  def mk():
    n = 512; g = np.random.default_rng(SEED + 77)
    lo = _smooth_noise(n, 5, SEED + 3); st = g.normal(0, 1, (n, n)).astype(np.float32)
    k = 24; c = np.cumsum(np.pad(st, ((0, 0), (k, 0)), mode='wrap'), 1); st = (c[:, k:] - c[:, :-k]) / math.sqrt(k); st = (st - st.mean()) / (st.std() + 1e-6)   # polishing lines along the piece
    col = np.array((0.82, 0.80, 0.76), np.float32)[None, None, :] * (1 + 0.025 * lo[..., None] + 0.004 * st[..., None])
    tarn = np.clip(_smooth_noise(n, 9, SEED + 4) * 0.5 + 0.1, 0, 1)   # faint warm tarnish in the hollows
    col = col * (1 - 0.10 * tarn[..., None]) + np.array((0.55, 0.45, 0.32), np.float32) * 0.10 * tarn[..., None]
    r = np.clip(0.15 + 0.012 * st + 0.06 * tarn + 0.02 * lo, 0.10, 0.4).astype(np.float32)   # polished plate: one soft sheen, no brushed streaks (read as steel)
    m = image_mat('cutlery silver plate metal', np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r, metal=1.0, spec=0.5, nrm=None)
    m['tile'] = 0.12; return m
  return mat_once('silver1905', mk)
def _ware(samples, seg=12):
  """flatware piece along +y from samples [(y, half_width, thickness, z_bottom, x_offset)]: superelliptic section,
  closed ends. z_bottom = height of the underside at that station above the table."""
  bm = bmesh.new(); rows = []
  for (y, w, t, zb, xo) in samples:
    row = []
    for k in range(seg):
      a = 2 * math.pi * k / seg; c, s = math.cos(a), math.sin(a)
      ex = 0.55   # superellipse: flat faces, rounded edges
      x = xo + w * math.copysign(abs(c) ** ex, c); z = zb + t / 2 + t / 2 * math.copysign(abs(s) ** ex, s)
      row.append(bm.verts.new((x, y, z)))
    rows.append(row)
  for j in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _interp(P, y):
  ys = [p[0] for p in P]; return [float(np.interp(y, ys, [p[i] for p in P])) for i in range(1, len(P[0]))]
def _stations(P, n):
  y0, y1 = P[0][0], P[-1][0]; out = []
  for i in range(n + 1):
    y = y0 + (y1 - y0) * (0.5 - 0.5 * math.cos(math.pi * i / n)); out.append((y, *_interp(P, y)))
  return out
def _knife():
  # 230 mm table knife, plated all through: oval handle swelling to a rounded end, bolster, blade 20 mm wide with a
  # straight back and a curved edge to a round tip. Lies on the flat of the blade; the handle rests on its belly.
  P = [(-0.115, 0.0050, 0.0050, 0.0003, 0), (-0.110, 0.0088, 0.0080, 0.0000, 0), (-0.080, 0.0094, 0.0090, 0.0000, 0), (-0.030, 0.0080, 0.0085, 0.0003, 0), (-0.0145, 0.0074, 0.0080, 0.0006, 0), (-0.0135, 0.0060, 0.0072, 0.0010, 0),
       (-0.0125, 0.0088, 0.0094, 0.0002, 0), (-0.0050, 0.0090, 0.0094, 0.0002, 0), (-0.0020, 0.0064, 0.0052, 0.0015, 0), (0.000, 0.0080, 0.0022, 0.0020, 0.0010), (0.060, 0.0098, 0.0018, 0.0014, 0.0005),
       (0.092, 0.0098, 0.0015, 0.0010, 0.0000), (0.104, 0.0086, 0.0014, 0.0008, -0.0006), (0.111, 0.0062, 0.0012, 0.0007, -0.0012), (0.115, 0.0030, 0.0011, 0.0007, -0.0016), (0.1165, 0.0008, 0.0010, 0.0007, -0.0016)]
  return _ware(_stations(P, 34), 10)   # r5: a bolster 7 mm long, proud of the handle, and a round-ended blade (r4: a modern stamped knife)
def _fork():
  # 200 mm table fork, Old English: handle turning down at the end (tip touches), thin shank, shoulders, 4 tines
  # bending up 6 mm so the tips touch the table.
  P = [(-0.100, 0.0040, 0.0024, 0.0000, 0), (-0.094, 0.0100, 0.0026, 0.0002, 0), (-0.070, 0.0090, 0.0028, 0.0010, 0), (-0.020, 0.0045, 0.0030, 0.0032, 0), (0.000, 0.0032, 0.0034, 0.0042, 0),
       (0.020, 0.0050, 0.0026, 0.0047, 0), (0.035, 0.0105, 0.0020, 0.0045, 0), (0.045, 0.0118, 0.0019, 0.0040, 0)]
  bm = _ware(_stations(P, 20), 10)
  for i in range(4):
    xo = (-1.5 + i) * 0.0058
    T = [(0.043, 0.0024, 0.0019, 0.0041, xo), (0.060, 0.0019, 0.0018, 0.0030, xo * 1.02), (0.085, 0.0014, 0.0016, 0.0012, xo * 1.04), (0.100, 0.0007, 0.0012, 0.0002, xo * 1.05)]
    bm_merge(bm, _ware(_stations(T, 6), 6))
  return bm
def _spoon():
  # 180 mm dessert spoon: Old English handle, oval bowl 34 x 52 mm, 9 mm deep, bowl rests on its keel.
  P = [(-0.090, 0.0040, 0.0024, 0.0060, 0), (-0.084, 0.0090, 0.0026, 0.0060, 0), (-0.060, 0.0078, 0.0028, 0.0058, 0), (-0.025, 0.0042, 0.0030, 0.0068, 0), (-0.005, 0.0033, 0.0032, 0.0088, 0), (0.008, 0.0040, 0.0026, 0.0092, 0)]
  bm = _ware(_stations(P, 14), 10)
  a, b, d, th, yc = 0.0170, 0.0260, 0.0085, 0.0013, 0.034; NR, NT = 6, 28; zr = 0.0102   # rim height above the table
  top = []; bot = []
  for i in range(NR + 1):
    rho = i / NR; rt, rb = [], []
    for k in range(NT):
      t = 2 * math.pi * k / NT; egg = 1 + 0.10 * math.sin(t)   # egg-shaped: wider at the tip
      x = a * rho * math.cos(t) * egg; y = yc + b * rho * math.sin(t); z = zr - d * (1 - rho ** 2) ** 1.0
      rt.append(Vector((x, y, z))); rb.append(Vector((x * (1 + th / a), y + (y - yc) * th / b, z - th)))
    top.append(rt); bot.append(rb)
  bw = bmesh.new(); T = [[bw.verts.new(p) for p in r] for r in top]; B = [[bw.verts.new(p) for p in r] for r in bot]
  for i in range(NR):
    for k in range(NT):
      k2 = (k + 1) % NT
      if i == 0:
        bw.faces.new((T[0][k], T[1][k], T[1][k2])) if False else None
      bw.faces.new((T[i][k], T[i + 1][k], T[i + 1][k2], T[i][k2])) if i > 0 else bw.faces.new((T[1][k], T[1][k2], T[0][k2])) if False else None
  # rebuild cleanly: fan at the centre, quads outward, then the underside mirrored, then the rim strip
  bw.free(); bw = bmesh.new(); T = [[bw.verts.new(p) for p in r] for r in top[1:]]; B = [[bw.verts.new(p) for p in r] for r in bot[1:]]
  ct = bw.verts.new(top[0][0]); cb = bw.verts.new(bot[0][0])
  for k in range(NT):
    k2 = (k + 1) % NT; bw.faces.new((ct, T[0][k], T[0][k2])); bw.faces.new((cb, B[0][k2], B[0][k]))
  for i in range(NR - 1):
    for k in range(NT):
      k2 = (k + 1) % NT; bw.faces.new((T[i][k], T[i + 1][k], T[i + 1][k2], T[i][k2])); bw.faces.new((B[i][k], B[i][k2], B[i + 1][k2], B[i + 1][k]))
  for k in range(NT):
    k2 = (k + 1) % NT; bw.faces.new((T[-1][k], B[-1][k], B[-1][k2], T[-1][k2]))
  bmesh.ops.recalc_face_normals(bw, faces=bw.faces[:]); bm_merge(bm, bw)
  # the bowl hangs 1.4 mm low of the keel: rest it on the table
  zmin = min(v.co.z for v in bm.verts); bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, -zmin))
  return bm
def _uv_planar_metal(bm, s=0.12):
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / s + 0.37 * l.vert.co.z / s, l.vert.co.y / s)
def c_cutlery_1905(nm, parent, loc, rot=(0, 0, 0), spoon=True):
  n = content(nm, 'knife, fork and spoon', 'tool', ['hold', 'cut', 'eat'], parent, loc, rot, finish='silver plate (EPNS)')
  st = silver_mat()
  k = _knife(); _uv_planar_metal(k)   # r3: 1905 table knife: carbon-steel blade and bolster, bone scale handle with two pins
  la = max((0, 1, 2), key=lambda i: max(v.co[i] for v in k.verts) - min(v.co[i] for v in k.verts))   # the knife's long axis
  for f in k.faces: f.material_index = 1 if f.calc_center_median()[la] < -0.0135 else 0   # bone from the bolster back
  ua = 2 if la != 2 else 1   # up
  for px in (-0.085, -0.040):
    near = [v.co for v in k.verts if abs(v.co[la] - px) < 0.006]; hz = max(c_[ua] for c_ in near)
    pin = bm_lathe([(0.0, 0.0), (0.0016, 0.0), (0.0016, 0.0004), (0.0, 0.0006)], 10); pos = [0.0, 0.0, 0.0]; pos[la] = px; pos[ua] = hz - 0.0003
    bmesh.ops.translate(pin, verts=pin.verts, vec=pos)
    for f in pin.faces: f.material_index = 2
    bm_merge(k, pin)
  bone = mat_once('bone1905', lambda: flat_mat('knife handle bone', (0.66, 0.60, 0.46), rough=0.45, spec=0.4))
  ko = mesh_obj(n.name + '_knife', k, steel_mat(), parent=n, uv=False, mats=[steel_mat(), bone, mat_once('brasspin', lambda: flat_mat('knife pin brass metal', (0.55, 0.42, 0.22), rough=0.45, metal=1.0))]); ko.location = (0.155, 0, 0)
  f = _fork(); _uv_planar_metal(f); mesh_obj(n.name + '_fork', f, st, parent=n, uv=False).location = (-0.155, 0, 0)
  if spoon:
    s_ = _spoon(); bmesh.ops.rotate(s_, verts=s_.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'Z')); _uv_planar_metal(s_)
    mesh_obj(n.name + '_spoon', s_, st, parent=n, uv=False).location = (0.0, 0.158, 0)
  return n

# ------------------------------------------------------------------ oak boards from the scan, no repeat
def board_atlas_mat(name, asset='oak_veneer_01', boards=4, target=(0.40, 0.27, 0.15), rough_add=0.0, spec=0.35, soft=1.0, sat=0.9, N=1024, res='2k'):
  """1024 atlas of `boards` strips, each a DIFFERENT 0.225 x 1.6 m region of the 1.83 m scan (long axis along u):
  a 1.6 m board shows real, non-repeating grain. BOARD_L/BOARD_W = metres one strip covers."""
  f = api('files/' + asset); paths = {}
  for key in ('Diffuse', 'Rough', 'nor_gl'):
    paths[key] = get(f[key][res]['jpg']['url'], os.path.join(CACHE, asset, '%s_%s.jpg' % (key, res)))
  from PIL import Image
  S = {'2k': 2048, '4k': 4096}[res]; px_m = S / 1.83; bw_px = int(0.225 * px_m); L_px = int(1.60 * px_m); sh = N // boards
  cols = [int(c) for c in np.linspace(0, S - bw_px, boards + 2)[1:-1]]; flips = [False, True, False, True]
  m, nt, bs = _img_mat(name); m['tile'] = 1.0; out = {}
  for key, path in paths.items():
    im = Image.open(path).convert('RGB'); a = np.asarray(im, np.float32) / 255.0; atlas = np.zeros((N, N, 3), np.float32)
    for b in range(boards):
      x0 = cols[b]; y0 = (b * 397) % (S - L_px)
      strip = a[y0:y0 + L_px, x0:x0 + bw_px]   # grain runs down the image: rotate so it runs along u
      strip = np.rot90(strip, 1 if not flips[b % 4] else -1)
      if key == 'nor_gl':   # rotating a normal map turns its x/y vectors too
        sx, sy = strip[..., 0] - 0.5, strip[..., 1] - 0.5
        strip = np.dstack([(-sy if not flips[b % 4] else sy) + 0.5, (sx if not flips[b % 4] else -sx) + 0.5, strip[..., 2]])
      atlas[b * sh:(b + 1) * sh] = np.asarray(Image.fromarray((np.clip(strip, 0, 1) * 255).astype(np.uint8)).resize((N, sh), Image.LANCZOS), np.float32) / 255.0
    if key == 'Diffuse':
      l_ = atlas @ np.array([0.2126, 0.7152, 0.0722], np.float32); atlas = l_[..., None] + (atlas - l_[..., None]) * sat
      if soft != 1.0: lm = float(l_.mean()); atlas = atlas * ((lm + (l_ - lm) * soft) / np.maximum(l_, 1e-3))[..., None]   # calmer grain (scrubbed oak: no streaky yellow figure)
      atlas *= np.array(target, np.float32) / np.maximum(atlas.reshape(-1, 3).mean(0), 1e-3)
      lo = _smooth_noise(N, 5, SEED + 11); atlas *= (1 + 0.05 * lo)[..., None]
    if key == 'Rough': atlas = np.clip(atlas + rough_add, 0.38, 1)
    out[key] = np.clip(atlas, 0, 1)
  # r5: over 1024 the albedo keeps its size (suffix _2k: make.py's 1024 cap skips it - r4's 2048 atlas was
  # silently cut to 1024) and the roughness goes to 512 (it was the heaviest image and shows no grain at 1 m)
  big = '_2k' if N > 1024 else ''
  if N > 1024:
    from PIL import Image as _I; out['Rough'] = np.asarray(_I.fromarray((out['Rough'] * 255).astype(np.uint8)).resize((512, 512), _I.LANCZOS), np.float32) / 255.0
  NR_ = out['Rough'].shape[0]
  t = _img_node(nt, np.dstack([out['Diffuse'], np.ones((N, N), np.float32)]).astype(np.float32), name + '_d' + big, False); nt.links.new(t.outputs[0], bs.inputs['Base Color'])
  t = _img_node(nt, np.dstack([out['Rough'], np.ones((NR_, NR_), np.float32)]).astype(np.float32), name + '_r', True); nt.links.new(t.outputs[0], bs.inputs['Roughness'])
  t = _img_node(nt, np.dstack([out['nor_gl'], np.ones((N, N), np.float32)]).astype(np.float32), name + '_n', True)   # the normal goes back to 1024 (size); nm = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(t.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bs.inputs['Normal'])
  bs.inputs['Specular IOR Level'].default_value = spec
  m['boards'] = boards; m['board_l'] = 1.6; m['board_w'] = 0.225; info['sources'].append(asset); return m
OAK_KW = dict(target=(0.345, 0.282, 0.215), rough_add=0.22, spec=0.30, sat=0.48)   # r5: one calmer brown oak for top, aprons and legs (0.41/0.31/0.21 sat 0.72 lit orange on the sunlit apron and foot)
def uv_board(bm, mat, board, grain, off=0.0):
  """map every face into strip `board` of a board atlas: u = along the grain axis / 1.6 m (+ off), v = across / 0.225 m
  measured from the part's own edge, so a part up to one board wide never bleeds into the next strip; end-grain faces
  take a small patch of the strip."""
  uvl = bm.loops.layers.uv.verify(); nb = mat['boards']; L, W = mat['board_l'], mat['board_w']; pad = 0.006
  lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
  for f in bm.faces:
    nrm = f.normal; a = max(range(3), key=lambda i: abs(nrm[i]))
    if a == grain:
      uax, vax = [i for i in range(3) if i != grain]; us = 0.12
    else:
      uax = grain; vax = [i for i in range(3) if i not in (grain, a)][0]; us = 1.0
    for l in f.loops:
      p = l.vert.co; u = (p[uax] - lo[uax]) / L * us + off
      w = min(1.0, max(0.0, (p[vax] - lo[vax]) / W))
      l[uvl].uv = (u, (board + pad + w * (1 - 2 * pad)) / nb)

P1905 = RECIPE.endswith('_1905') or RECIPE.startswith('icebox_')
if P1905:   # the 1905 recipes (and the contents they lay out) use the period pieces under the usual names
  c_plate, c_cup, c_glass, c_cutlery = c_plate_1905, c_cup_1905, c_glass_1905, c_cutlery_1905

# ------------------------------------------------------------------ recipes
PERIOD_RECIPES = {}
def _recipe(f): PERIOD_RECIPES[f.__name__[2:]] = f; return f
def _turned_leg(x, y, H, top_block=0.13, w=0.068, seg=24):
  """Edwardian table leg: square block where the aprons tenon in, then turned: ring, long taper with a bead, a
  collar and a short foot (one bmesh). Returns (block bmesh, turned bmesh)."""
  blk = bm_box(w, w, top_block, (x, y, H - top_block / 2), bevel=0.003, seg=2)
  D = w * 0.96; L = H - top_block
  # t from the block (0) down to the floor (1); each bead and collar has a hard shoulder (two points 1-2 mm apart)
  prof = [(0.0, D * 0.62), (0.006, D * 0.62), (0.008, D * 0.74), (0.022, D * 0.76), (0.030, D * 0.74), (0.032, D * 0.60), (0.045, D * 0.58),
          (0.050, D * 0.66), (0.060, D * 0.70), (0.070, D * 0.66), (0.075, D * 0.58), (0.085, D * 0.60), (0.20, D * 0.70), (0.30, D * 0.68),
          (0.45, D * 0.62), (0.60, D * 0.56), (0.74, D * 0.52), (0.765, D * 0.52), (0.770, D * 0.60), (0.785, D * 0.64), (0.800, D * 0.60),
          (0.805, D * 0.52), (0.82, D * 0.54), (0.845, D * 0.62), (0.850, D * 0.80), (0.875, D * 0.84), (0.900, D * 0.84), (0.905, D * 0.68),
          (0.915, D * 0.66), (0.920, D * 0.74), (0.945, D * 0.80), (0.975, D * 0.80), (0.990, D * 0.76), (1.0, D * 0.74)]
  prof = [(1 - t, d) for t, d in reversed(prof)]   # 0 = floor end
  tb = bm_turned((x, y, 0.0), (x, y, L + 0.004), prof, seg=seg)
  return blk, tb

@_recipe
def r_dining_table_1905():
  # 1905 oak kitchen-dining table, original design: 1.6 x 0.9 m top of four 32 mm boards (each its own run of real
  # grain from the board atlas, no repeat), moulded edge, 22 mm aprons with a bead, turned legs with square blocks.
  # 0.75 m high. Contents: two places laid (1905 banded earthenware, pressed-glass tumblers, plated flatware), a mug.
  oak = board_atlas_mat('oak waxed 1905', 'oak_veneer_01', 4, **OAK_KW, N=2048, res='4k')   # waxed, matte (rough ~0.6): oiled at 0.4 read dark red and glossy in game
  TL, TWd, TH, T = 1.6, 0.9, 0.75, 0.032; parts = []; NB = 4
  top = bmesh.new()
  for k in range(NB):
    bw = TWd / NB; yc = -TWd / 2 + bw * (k + 0.5)
    b_ = bm_box(TL, bw - 0.0006, T, (0, yc, TH - T / 2), bevel=0.006 if k in (0, NB - 1) else 0.0012, seg=3); b_.normal_update()
    uv_board(b_, oak, k, 0, off=0.0); bm_merge(top, b_)
  parts.append(mesh_obj(ID + '_top', top, oak, uv=False))
  legs = bmesh.new(); n_ = 0
  for sx in (-1, 1):
    for sy in (-1, 1):
      blk, tb = _turned_leg(sx * (TL / 2 - 0.09), sy * (TWd / 2 - 0.09), TH - T)
      blk.normal_update(); uv_board(blk, oak, n_ % 4, 2, off=0.31 * n_); tb.normal_update(); uv_board(tb, oak, (n_ + 1) % 4, 2, off=0.17 * n_ + 0.5)
      bm_merge(legs, blk); bm_merge(legs, tb); n_ += 1
  parts.append(mesh_obj(ID + '_legs', legs, oak, uv=False))
  ap = bmesh.new()
  for i, sy in enumerate((-1, 1)):
    a_ = bm_box(TL - 0.18 - 0.06, 0.022, 0.10, (0, sy * (TWd / 2 - 0.09 + 0.012), TH - T - 0.05), bevel=0.002); a_.normal_update(); uv_board(a_, oak, i, 0, off=0.2 + 0.3 * i); bm_merge(ap, a_)
    bd = bm_box(TL - 0.24, 0.006, 0.008, (0, sy * (TWd / 2 - 0.09 + 0.012 + 0.012), TH - T - 0.094), bevel=0.0025, seg=3); bd.normal_update(); uv_board(bd, oak, i + 2, 0, off=0.1); bm_merge(ap, bd)   # bead along the lower edge
  for i, sx in enumerate((-1, 1)):
    a_ = bm_box(0.022, TWd - 0.18 - 0.06, 0.10, (sx * (TL / 2 - 0.09 + 0.012), 0, TH - T - 0.05), bevel=0.002); a_.normal_update(); uv_board(a_, oak, i + 2, 1, off=0.6); bm_merge(ap, a_)
  parts.append(mesh_obj(ID + '_aprons', ap, oak, uv=False))
  finish_static(parts); info['parts'] += ['top', 'legs', 'aprons']
  use_point('place', (0, 0, TH), 'place', surface=[TL - 0.06, TWd - 0.06], height=TH)
  for k, (x, y, f) in enumerate(((-0.45, -TWd / 2 - 0.25, [0, 1]), (0.45, -TWd / 2 - 0.25, [0, 1]), (-0.45, TWd / 2 + 0.25, [0, -1]), (0.45, TWd / 2 + 0.25, [0, -1]))):
    use_point('eat%d' % k, (x, y, 0), 'eat', facing=f, chair_slot=True)
  for k, sx in enumerate((-0.45, 0.45)):   # two places laid on the near side
    c_plate('plate%d' % k, ROOT, (sx, -TWd / 2 + 0.2, TH)); c_cutlery('cutlery%d' % k, ROOT, (sx, -TWd / 2 + 0.2, TH))
    c_glass('glass%d' % k, ROOT, (sx + 0.16, -TWd / 2 + 0.36, TH))
  c_cup('mug', ROOT, (0.0, 0.1, TH), (0, 0, 2.2))
  META.update(era='1905', type='table', mass_kg=42)

# ------------------------------------------------------------------ cast-iron skillet (stove_c_pan)
def iron_mat():
  def mk():
    n = 512; g = np.random.default_rng(SEED + 55)
    yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n; vv = 1 - yy
    lo = _smooth_noise(n, 6, SEED + 21); mid = _smooth_noise(n, 48, SEED + 22); fine = g.normal(0, 1, (n, n)).astype(np.float32)
    col = np.array((0.125, 0.105, 0.088), np.float32)[None, None, :] * (1 + 0.12 * lo[..., None] + 0.05 * mid[..., None])   # warm black-brown (r2: blue-grey slate)
    r = np.clip(0.52 + 0.08 * lo + 0.06 * mid, 0.3, 0.8)
    # left half = inside (cooking face: oil polymerised smooth and darker, a little glossier where the food slides),
    # right half = outside and handle (sand-cast pebble, grey-brown, faint rust bloom on the base edge)
    ins = xx < 0.5; rr = np.hypot(xx - 0.25, vv - 0.5) / 0.24
    col = np.where(ins[..., None], col * 0.85, col * (1 + 0.25 * np.clip(mid, 0, 1))[..., None])
    rust = np.clip((_smooth_noise(n, 14, SEED + 23) - 0.9) * 1.5, 0, 1) * (~ins)
    col = col * (1 - 0.6 * rust[..., None]) + np.array((0.22, 0.10, 0.05), np.float32) * 0.6 * rust[..., None]
    wear = np.exp(-((rr - 0.55) / 0.22) ** 2) * (0.7 + 0.3 * lo)   # the cooking face: polished bare-iron grey where food and the spatula slide
    col = np.where(ins[..., None], col / 0.85 * (1.05 + 0.35 * wear[..., None]), col)
    r = np.where(ins, np.clip(0.56 + 0.05 * lo - 0.12 * wear + 0.08 * np.clip(rr - 0.9, 0, 1), 0.38, 0.75), r)   # matte seasoning, a slightly glossier worn centre (0.34 mirrored the sky)
    pit = np.clip(g.normal(0, 1, (n, n)) - 2.2, 0, None).astype(np.float32)   # cast pitting
    h = np.where(ins, 0.04 * mid - 0.25 * pit + 0.05 * fine, 0.25 * mid + 0.10 * fine)   # sand-cast outside is pebbly; the cooking face smooth
    m = image_mat('pan cast iron seasoned coat', np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r.astype(np.float32), metal=0.25, spec=0.5, nrm=height_to_normal(h, 0.5).astype(np.float32))
    m['tile'] = 1.0; return m
  return mat_once('iron1905', mk)
def c_pan_1905(nm, parent, loc, rot=(0, 0, 0)):
  # No. 8 cast-iron skillet (1905): 0.26 m over the rim, 45 mm sloped wall 5 mm thick, a heat ring under the base, two
  # pour lips, a long cast handle (U-channel, hanging hole) along +x and a helper lug opposite. Cooking face at
  # 10.5 mm (the home lays the fried eggs at 11.5 mm). One material: inside smooth seasoned, outside sand-cast.
  n = content(nm, 'cast-iron frying pan', 'tool', ['hold', 'cook'], parent, loc, rot, diameter_m=0.26, material='cast iron')
  im = iron_mat(); R0 = 0.13
  def lip(t, z, r):   # two pour lips at +-90 deg: the rim draws out 6 mm and dips 2 mm
    k = max(0.0, math.cos(t - math.pi / 2)) ** 24 + max(0.0, math.cos(t + math.pi / 2)) ** 24
    return r + 0.006 * k * max(0, (z - 0.030) / 0.016) if r > 0.09 else r
  outer = [(0.0, 0.0035), (0.030, 0.0035), (0.060, 0.0035), (0.090, 0.0035), (0.094, 0.0), (0.100, 0.0), (0.104, 0.004), (0.110, 0.006)] + cr_profile([(0.112, 0.008), (0.121, 0.028), (0.127, 0.044)], 3)[1:] + [(0.1300, 0.0455), (0.1302, 0.0470)]
  inner = [(0.1272, 0.0478), (0.1250, 0.0465)] + cr_profile([(0.1225, 0.044), (0.1165, 0.026), (0.1080, 0.0125)], 3)[1:] + [(0.1035, 0.0106), (0.085, 0.01055), (0.065, 0.0105), (0.045, 0.01045), (0.025, 0.0104), (0.010, 0.0104), (0.0, 0.0104)]   # r5: rings on the cooking face, 0.2 mm dished (one long fan of slivers drew a sawtooth shadow edge)
  prof = outer + inner
  bm = bm_lathe(prof, 112, rfun=lip); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()   # r3: 64 sides drew a sawtooth wall shadow on the cooking face
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    c = f.calc_center_median(); inside = (f.normal.x * c.x + f.normal.y * c.y) < -1e-6 or (f.normal.z > 0.5 and c.z > 0.009 and math.hypot(c.x, c.y) < 0.104)
    for l in f.loops:
      x, y = l.vert.co.x, l.vert.co.y; s = 0.24 / R0
      l[uvl].uv = ((0.25 if inside else 0.75) + x * s * 0.98, 0.5 + y * s * 0.98)
  # handle: short flat cast handle, one piece with the body: a rounded-edge bar 30 -> 23 mm wide, 10 mm thick, rising
  # 12 deg, 0.6 x the pan's width overall, ending in a round boss with a 15 mm hanging hole
  hd = bmesh.new(); L = 0.100; x0 = 0.1250; seg = 14; ang = math.radians(12)   # r2: 20 % shorter
  rows = []
  for i in range(seg + 1):
    t = i / seg; x = x0 + L * t * math.cos(ang); z = 0.040 + L * t * math.sin(ang); w = 0.030 - 0.007 * t; th = 0.010 - 0.001 * t; rr_ = 0.003
    pts = []
    for qy, qz, a0 in ((w / 2 - rr_, -rr_, 0), (-w / 2 + rr_, -rr_, 90), (-w / 2 + rr_, -th + rr_, 180), (w / 2 - rr_, -th + rr_, 270)):
      for k in range(3): a_ = math.radians(a0 + 45 * k); pts.append((qy + rr_ * math.cos(a_), qz + rr_ * math.sin(a_)))
    rows.append([hd.verts.new((x - qz * math.sin(ang), py, z + qz * math.cos(ang))) for py, qz in pts])
  NR = len(rows[0])
  for j in range(seg):
    for k in range(NR): k2 = (k + 1) % NR; hd.faces.new((rows[j][k], rows[j][k2], rows[j + 1][k2], rows[j + 1][k]))
  hd.faces.new(rows[0][::-1]); hd.faces.new(rows[-1])
  # cast fillet: a rounded boss flaring from the wall into the handle root (r3: the tapered box read as a sheet-metal fin)
  # r5: the 46 mm boss started inside the wall (a bright oval on the inner wall) and read as a flat bracket below: now a
  # slim round web under the handle root that starts within the wall's thickness and runs out along the underside
  z0_ = 0.0305; fil = bm_turned((0.1212, 0, z0_), (0.160, 0, 0.040 - 0.008 + 0.036 * math.tan(ang)), [(0.0, 0.0060), (0.12, 0.0110), (0.5, 0.0095), (0.85, 0.0060), (1.0, 0.0020)], seg=16)
  for v in fil.verts: v.co.y *= 1.15
  bm_merge(hd, fil)
  ring = bm_lathe([(0.0075, -0.0095), (0.0170, -0.0095), (0.0182, -0.0083), (0.0182, -0.0012), (0.0170, 0.0), (0.0075, 0.0), (0.0075, -0.0095)], 28)   # boss with the hole
  for v in ring.verts: v.co = Matrix.Rotation(-ang, 3, 'Y') @ v.co
  xe = x0 + (L + 0.010) * math.cos(ang); ze = 0.040 + (L + 0.010) * math.sin(ang)
  bmesh.ops.translate(ring, verts=ring.verts, vec=(xe, 0, ze)); bm_merge(hd, ring)
  lug = bm_tube([Vector((-0.124, -0.022, 0.040)), Vector((-0.142, -0.020, 0.043)), Vector((-0.150, 0.0, 0.044)), Vector((-0.142, 0.020, 0.043)), Vector((-0.124, 0.022, 0.040))], 0.0055, 10)
  bm_merge(hd, lug); bmesh.ops.recalc_face_normals(hd, faces=hd.faces[:]); hd.normal_update()
  uvl = hd.loops.layers.uv.verify()
  for f in hd.faces:
    for l in f.loops: l[uvl].uv = (0.75 + (l.vert.co.x - 0.22) * 2.0 * 0.5, 0.5 + l.vert.co.y * 2.0 + l.vert.co.z * 0.5)
  bm_merge(bm, hd)
  mesh_obj(n.name + '_pan', bm, im, parent=n, uv=False)
  c_use(n, 'hold', (0.25, 0, 0.065), grip='one_hand'); return n

@_recipe
def r_pan_1905():
  # the stove's pan alone (the home builds its own iron range and keeps the stove's pan by name): root ID, content
  # node ID_c_pan where the stove has it (origin = pan centre on the hot plate).
  c_pan_1905('pan', ROOT, (0, 0, 0)); META.update(era='1905', type='pan', mass_kg=2.4)

# ------------------------------------------------------------------ the icebox's food (small glbs, origin = resting point)
def eggshell_mat():
  def mk():
    n = 512; g = np.random.default_rng(SEED + 9); yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n
    lo = _smooth_noise(n, 6, SEED + 31); mid = _smooth_noise(n, 22, SEED + 32); fine = g.normal(0, 1, (n, n)).astype(np.float32)
    # brown shell: soft mottling at two scales and freckles of every size (blurred dots, 0.3-1.5 mm), low contrast
    fr = np.zeros((n, n), np.float32)
    for k_, (cnt, rad) in enumerate(((260, 1.2), (90, 2.4), (25, 4.0))):
      cy_, cx_ = g.integers(0, n, cnt), g.integers(0, n, cnt); dd = np.full((n, n), 1e9, np.float32)
      for y0, x0 in zip(cy_, cx_):
        y1, y2, x1, x2 = max(0, y0 - 12), min(n, y0 + 12), max(0, x0 - 12), min(n, x0 + 12)
        yy_, xx_ = np.mgrid[y1:y2, x1:x2]; dd[y1:y2, x1:x2] = np.minimum(dd[y1:y2, x1:x2], np.hypot(yy_ - y0, xx_ - x0) / rad)
      fr = np.maximum(fr, np.exp(-dd ** 2) * (0.5 + 0.5 * g.random()))
    brown = np.array((0.50, 0.44, 0.385), np.float32)[None, None, :]   # r5: -20 % saturation again (the sunlit egg read orange-terracotta); r4 had commented out the mottling and freckles below (flat CG shells)
    brown = brown * (1 + 0.08 * lo[..., None] + 0.05 * mid[..., None] + 0.015 * fine[..., None]) * (1 - 0.22 * fr[..., None])
    white = np.array((0.90, 0.87, 0.81), np.float32)[None, None, :] * (1 + 0.03 * lo[..., None] + 0.025 * mid[..., None] + 0.012 * fine[..., None])   # cream, faintly mottled
    col = np.where((xx > 0.5)[..., None], white, brown)
    r = np.clip(0.52 + 0.07 * lo + 0.05 * mid, 0.38, 0.7).astype(np.float32); pore = (g.random((n, n)) > 0.93).astype(np.float32); pore = 0.5 * pore + 0.25 * (np.roll(pore, 1, 0) + np.roll(pore, 1, 1))
    col = col * (1 - 0.05 * pore[..., None])   # r5: pores pit the shell and read as a faint stipple
    h = 0.06 * mid + 0.12 * fine - 0.9 * pore   # fine pores (r3: 0.03 went plastic-smooth; r2 0.5 mid read as stucco)
    m = image_mat('egg shell', np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r, spec=0.35, nrm=height_to_normal(h, 0.22).astype(np.float32)); m['tile'] = 1.0; return m
  return mat_once('egg1905', mk)
EGG_L, EGG_W = 0.057, 0.044
def _egg_r(x):   # x -1 (blunt end) .. +1 (pointed end): a hen's egg, widest 40 % of the way from the blunt end
  return EGG_W / 2 * math.sqrt(max(0.0, 1 - x * x)) * (1 - 0.14 * x) / 1.004
def egg_true_bm(rows=26, seg=32):
  prof = []
  for i in range(rows + 1):
    t = math.pi * i / rows; x = -math.cos(t); prof.append((_egg_r(x) if 0 < i < rows else 0.0, (x + 1) / 2 * EGG_L))
  return bm_lathe(prof, seg)
@_recipe
def r_icebox_eggs():
  # six eggs in a banded earthenware bowl (1905: no egg boxes; eggs came home loose and sat in a bowl in the cool).
  # Each egg is dropped in turn until it touches the bowl or the eggs already in (no overlap, real contact).
  n = content('eggs', 'bowl of six eggs', 'food', ['open', 'crack', 'cook', 'eat'], ROOT, (0, 0, 0), count=6, keep='cold')
  Rb, Hb = 0.085, 0.062
  outer = cr_profile([(0.040, 0.0), (0.046, 0.004), (0.068, 0.020), (0.082, 0.045), (0.0865, Hb)], 2)
  inner_p = [(r - 0.0045, z) for r, z in cr_profile([(0.046, 0.008), (0.068, 0.024), (0.082, 0.047), (0.0865, Hb - 0.001)], 2)]
  prof = [(0.0, 0.0015), (0.036, 0.0015), (0.039, 0.0)] + outer[1:] + [(0.0862, Hb + 0.002), (0.0835, Hb + 0.0015)] + list(reversed(inner_p)) + [(0.0, 0.0075)]
  bm = bm_lathe(prof, 48); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update(); _uv_wrap(bm, (Hb - 0.004) * 0.094 / 0.0815)
  mesh_obj(n.name + '_bowl', bm, china_mat(), parent=n, uv=False)
  ip = [(0.0, 0.0075)] + inner_p
  def zin(rr):
    if rr <= ip[1][0]: return ip[0][1] + (ip[1][1] - ip[0][1]) * rr / ip[1][0]
    for (r0, z0), (r1, z1) in zip(ip[1:], ip[2:]):
      if rr <= r1: return z0 + (z1 - z0) * (rr - r0) / max(r1 - r0, 1e-9)
    return 1.0   # outside the rim: treat as wall
  sh = eggshell_mat(); placed = []
  # settle: every egg in turn tries ~400 rests (position, heading, tilt) and takes the lowest one that touches the
  # bowl or an egg already in without overlap (numpy point tests against the true egg profile, 0.6 mm clearance)
  ipr = np.array([q[0] for q in ip]); ipz = np.array([q[1] for q in ip])
  def zin_np(rr): return np.where(rr <= ipr[-1], np.interp(rr, ipr, ipz), 1.0)
  def egg_r_np(x): return EGG_W / 2 * np.sqrt(np.clip(1 - x * x, 0, 1)) * (1 - 0.14 * x) / 1.004
  cb = egg_true_bm(14, 18); cpts = np.array([list(v.co) + [1.0] for v in cb.verts]); cb.free()
  def inside_np(Minv, P):
    q = P @ Minv.T; x = 2 * q[:, 2] / EGG_L - 1
    return bool(np.any((np.abs(x) < 1) & (np.hypot(q[:, 0], q[:, 1]) < egg_r_np(x) + 0.0006)))
  def mat_np(M): return np.array([list(r) for r in M])
  g_ = np.random.default_rng(SEED + 5); whites = [0, 1, 0, 0, 0, 1]
  for i in range(6):
    best = None
    for _ in range(420):
      rr, aa = 0.05 * math.sqrt(g_.random()), g_.random() * 6.283; x, y = rr * math.cos(aa), rr * math.sin(aa)
      yaw = g_.random() * 6.283; tilt = g_.uniform(-0.45, 0.25); roll = g_.random() * 6.283
      R_ = Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Rotation(math.pi / 2 + tilt, 4, 'Y') @ Matrix.Rotation(roll, 4, 'Z') @ Matrix.Translation((0, 0, -EGG_L / 2))
      Rn = mat_np(R_); P0 = cpts @ Rn.T
      def ok(z):
        P = P0 + np.array([x, y, z, 0.0])
        if np.any(P[:, 2] < zin_np(np.hypot(P[:, 0], P[:, 1])) + 0.0003): return False
        for (Mn, Mi, Po) in placed:
          Mz = Rn.copy(); Mz[:3, 3] += (x, y, z)
          if inside_np(Mi, P) or inside_np(np.linalg.inv(Mz), Po): return False
        return True
      lo_, hi_ = 0.0, 0.14
      if best is not None and not ok(best[0]): continue   # cannot rest lower than the best so far
      if best is not None: hi_ = best[0]
      elif not ok(hi_): continue
      for _ in range(16):
        m_ = (lo_ + hi_) / 2
        if ok(m_): hi_ = m_
        else: lo_ = m_
      cz = hi_ + 0.0003
      if best is None or cz < best[0]: best = (cz, R_, x, y)
    cz, R_, x, y = best; M = Matrix.Translation((x, y, cz)) @ R_; Mn = mat_np(M)
    placed.append((Mn, np.linalg.inv(Mn), cpts @ Mn.T))
    base = egg_true_bm(); white = whites[i]
    uvl = base.loops.layers.uv.verify()
    for f in base.faces:
      for l in f.loops: l[uvl].uv = (0.25 + 0.5 * white + l.vert.co.x * 3.6, 0.5 + (l.vert.co.z - EGG_L / 2) * 3.6)
    for v in base.verts: v.co = M @ v.co
    base.normal_update(); mesh_obj(n.name + '_egg%d' % i, base, sh, parent=n, uv=False)
  info['egg_z'] = [round(float(Mn[2, 3]), 4) for Mn, _, _ in placed]
  c_use(n, 'hold', (0, 0, Hb * 0.5), grip='two_hands'); META.update(era='1905', type='food')
APPLE_SCAN = dict(asset='food_apple_01', credit='Apple scan "food_apple_01" by Oliver Harries, Poly Haven (polyhaven.com/a/food_apple_01), CC0 1.0',
                  licence='CC0-1.0', origin='https://polyhaven.com/a/food_apple_01')
_apple_me = []
def scan_apple(name, parent, loc=(0, 0, 0), width=0.074, yaw=0.0, tilt=0.0):
  """a real apple: the CC0 Poly Haven photogrammetry scan (streaks running from the stalk, lenticels, stalk cavity and
  calyx are in the photo texture), resting on its base, `width` across. One mesh shared by every copy."""
  if not _apple_me:
    d = os.path.join(CACHE, APPLE_SCAN['asset']); g = os.path.join(d, APPLE_SCAN['asset'] + '_1k.gltf')
    if not os.path.exists(g):
      base = 'https://dl.polyhaven.org/file/ph-assets/Models/'
      os.makedirs(os.path.join(d, 'textures'), exist_ok=True)
      get(base + 'gltf/1k/food_apple_01/food_apple_01_1k.gltf', g); get(base + 'gltf/1k/food_apple_01/food_apple_01.bin', os.path.join(d, 'food_apple_01.bin'))
      for t in ('diff', 'nor_gl', 'rough'): get(base + 'jpg/1k/food_apple_01/food_apple_01_%s_1k.jpg' % t, os.path.join(d, 'textures', 'food_apple_01_%s_1k.jpg' % t))
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=g); new = [o for o in bpy.data.objects if o not in before]
    src = next(o for o in new if o.type == 'MESH'); me = src.data; me.transform(src.matrix_world)
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    k = width / max(max(xs) - min(xs), max(ys) - min(ys))
    me.transform(Matrix.Translation((0, 0, 0)) @ Matrix.Diagonal((k, k, k, 1)) @ Matrix.Translation((-(max(xs) + min(xs)) / 2, -(max(ys) + min(ys)) / 2, -min(zs))))
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
    me.name = 'apple_scan'; mt = me.materials[0]; mt.name = 'apple skin scan'; mt['tile'] = 1.0
    # held fruit: the 2K photo albedo (1K went soft at 3.5x), 12 % less saturated (the yellow back glowed orange in game)
    p2 = os.path.join(d, 'textures', 'food_apple_01_diff_2k.jpg'); p2d = os.path.join(d, 'textures', 'food_apple_01_diff_2k_d5b.png')
    if not os.path.exists(p2): get('https://dl.polyhaven.org/file/ph-assets/Models/jpg/2k/food_apple_01/food_apple_01_diff_2k.jpg', p2)
    from PIL import Image
    im_ = np.asarray(Image.open(p2).convert('RGB'), np.float32) / 255.0; l_ = (im_ @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    im_ = l_ + (im_ - l_) * 0.78
    import colorsys; mx = im_.max(-1); mn = im_.min(-1); hue = np.where(mx - mn > 1e-4, np.where(im_[..., 0] >= mx, ((im_[..., 1] - im_[..., 2]) / np.maximum(mx - mn, 1e-4)) % 6, np.where(im_[..., 1] >= mx, (im_[..., 2] - im_[..., 0]) / np.maximum(mx - mn, 1e-4) + 2, (im_[..., 0] - im_[..., 1]) / np.maximum(mx - mn, 1e-4) + 4)) * 60, 0)
    yel = np.clip(1 - np.abs(hue - 50) / 25, 0, 1)[..., None]   # r5: hue 25-75 deg (the straw-yellow back) went hot orange in the game sun
    l2 = (im_ @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]; im_ = im_ * (1 - 0.28 * yel); im_ = im_ + ((l2 * (1 - 0.28 * yel)) - im_) * 0.30 * yel   # 15 % still glowed in the hall sun
    Image.fromarray((np.clip(im_, 0, 1) * 255).astype(np.uint8)).save(p2d)   # r3: 22 % less saturated (the yellow back still glowed)
    pr_ = os.path.join(d, 'textures', 'food_apple_01_rough_1k.jpg'); prd = os.path.join(d, 'textures', 'food_apple_01_rough_1k_r.png')
    rr_ = np.asarray(Image.open(pr_).convert('L'), np.float32) / 255.0; Image.fromarray((np.clip(0.46 + 0.5 * (rr_ - rr_.mean()), 0.35, 0.8) * 255).astype(np.uint8)).save(prd)   # r3: natural bloom ~0.46 (the scan's gloss blew a waxy highlight)
    for nd in mt.node_tree.nodes:
      if nd.type == 'TEX_IMAGE' and any(lk.to_socket.name == 'Base Color' for o_ in nd.outputs for lk in o_.links): nd.image = bpy.data.images.load(p2d); nd.image.name = 'food_apple_01_diff_2k'
      elif nd.type == 'TEX_IMAGE' and nd.image and 'rough' in nd.image.name.lower(): nd.image = bpy.data.images.load(prd); nd.image.name = 'food_apple_01_rough_r'; nd.image.colorspace_settings.name = 'Non-Color'
    for p_ in me.polygons: p_.use_smooth = True
    info['sources'].append('polyhaven:' + APPLE_SCAN['asset'] + ' (CC0)'); META.setdefault('credits', []).append(APPLE_SCAN['credit'])
    _apple_me.append(me)
  o = bpy.data.objects.new(name, _apple_me[0] if len(_apple_me) == 1 and not _apple_me[0].users else _apple_me[0].copy()); sc.collection.objects.link(o); o.parent = parent   # one mesh per apple: the eaten-state shape keys are per content (a shared mesh shipped them at weight 1)
  o.location = loc; o.rotation_euler = (tilt, 0, yaw); o['tw'] = json.dumps({'credit': APPLE_SCAN['credit'], 'licence': APPLE_SCAN['licence'], 'origin': APPLE_SCAN['origin']})
  return o
@_recipe
def r_icebox_apple():
  n = content('apple0', 'apple', 'food', ['wash', 'cut', 'eat'], ROOT, (0, 0, 0), credit=APPLE_SCAN['credit'], licence=APPLE_SCAN['licence'])
  scan_apple(n.name + '_fruit', n, (0, 0, 0), 0.074, yaw=rnd.uniform(0, 6.28))
  META.update(era='1905', type='food')
def juice_mat():   # r3: opaque deep amber went near-black (cola) in back light and read as a candle. Opaque still (a
  # half-opaque liquid bands the background), a warmer amber with a faint emission for the light it would pass, and
  # rough 0.4 so the sky does not draw a hard band across its top third
  # r5: lime-juice cordial inside an opaque green bottle: only its surface shows (down the neck when the cork is out)
  return mat_once('juice1905', lambda: flat_mat('lime cordial liquid', (0.16, 0.20, 0.012), rough=0.30, spec=0.5, micro=False))
def juice_top_mat():
  return mat_once('juicetop1905', lambda: flat_mat('lime cordial surface liquid', (0.20, 0.24, 0.014), rough=0.10, spec=0.5, micro=False))
@_recipe
def r_icebox_juice():
  # r5: a pint cordial bottle (thick dark-green glass, cork) of lime-juice cordial: round shoulder, short neck with a lip
  n = content('juice', 'bottle of lime-juice cordial', 'drink', ['open', 'pour', 'drink'], ROOT, (0, 0, 0), liquid='lime cordial', volume_l=0.5, close='cork')
  Rb, H = 0.036, 0.205
  # r3: a period pint bottle - straight body, a long ROUNDED shoulder into a short neck, a rolled lip (the old shoulder
  # was square). CTRL is the outer wall; the inner wall is CTRL less 2.8 mm; the juice is the inner wall less 0.1 mm.
  CTRL = [(Rb, 0.010), (Rb, 0.108), (0.0340, 0.126), (0.0285, 0.142), (0.0205, 0.156), (0.0148, 0.167), (0.0135, 0.176)]
  outer = [(0.0, 0.0045), (0.012, 0.0040), (0.026, 0.0012), (0.030, 0.0)] + cr_profile([(0.0338, 0.0012), (0.0356, 0.0045)] + CTRL + [(0.0135, 0.188)], 3)[1:] + [(0.0150, 0.192), (0.0153, 0.199), (0.0140, H), (0.0105, H)]
  inner = [(0.0105, H - 0.004), (0.0108, 0.186)] + list(reversed([(r - 0.0028, z) for r, z in cr_profile(CTRL, 3)])) + [(0.029, 0.0062), (0.012, 0.0085), (0.0, 0.0092)]   # 5 mm base with a kick-up (r2: a 15 mm puck)
  bm = bmesh.new(); prof = outer + inner; seg = 40; rows = []
  for r_, z in prof:
    rows.append([bm.verts.new((math.cos(2 * math.pi * k / seg) * r_, math.sin(2 * math.pi * k / seg) * r_, z)) for k in range(seg)])
  for j in range(len(rows) - 1):
    if prof[j][0] < 1e-6 and prof[j + 1][0] < 1e-6: continue
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l, u in zip(f.loops, _seam_u(f)): l[uvl].uv = (u, 0.25 + 0.6 * min(1, l.vert.co.z / H) if l.vert.co.z > 0.0065 else 0.01 + 0.13 * math.hypot(l.vert.co.x, l.vert.co.y) / Rb)
  mesh_obj(n.name + '_bottle', bm, bottle_glass_mat(), parent=n, uv=False)
  # juice to 145 mm, its skin 0.4 mm inside the glass all the way up into the shoulder, a meniscus climbing 1.5 mm at
  # the wall (the level line reads), then a flat surface
  zl = JUICE_FILL; wall_ = [(r - 0.0028 - 0.0001, z) for r, z in cr_profile(CTRL, 8) if z <= zl + 0.004]   # level in the shoulder's curve: the surface is narrower than the body, no square edge
  def wr_(z):
    for (r0, z0), (r1, z1) in zip(wall_, wall_[1:]):
      if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / max(z1 - z0, 1e-9)
    return wall_[-1][0]
  jp = [(0.0, 0.0093), (0.012, 0.0086), (0.029, 0.0063), (Rb - 0.0029, 0.0102)] + [(r, z) for r, z in wall_ if 0.0102 < z < zl] + [(wr_(zl + 0.0015), zl + 0.0015), (wr_(zl) - 0.0025, zl + 0.0003), (wr_(zl) - 0.006, zl), (0.0, zl)]   # the juice sits on the glass floor; r5: its surface was lost behind this comment (an open tube from above)
  jb = bm_lathe(jp, 40); bmesh.ops.recalc_face_normals(jb, faces=jb.faces[:]); jb.normal_update()
  for f in jb.faces: f.material_index = 1 if (f.normal.z > 0.5 and f.calc_center_median().z > zl - 0.003) else 0
  mesh_obj(n.name + '_juice', jb, juice_mat(), parent=n, mats=[juice_mat(), juice_top_mat()])
  cap = empty(n.name + '_cap', (0, 0, H - 0.012), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.03, 'detach': True})
  ck = bm_lathe(cr_profile([(0.0, 0.0), (0.0100, 0.0), (0.0108, 0.012), (0.0122, 0.020), (0.0115, 0.022), (0.0, 0.0225)], 2), 20); bmesh.ops.recalc_face_normals(ck, faces=ck.faces[:])
  def cork_():   # cork: tan granules with dark pores (a flat tan read as plastic)
    n_ = 256; g = np.random.default_rng(SEED + 71); gr = _smooth_noise(n_, 60, SEED + 72); pores = (g.random((n_, n_)) > 0.985).astype(np.float32)
    pores = np.maximum(pores, np.roll(pores, 1, 0) * 0.7); col = np.array((0.60, 0.45, 0.29), np.float32)[None, None, :] * (1 + 0.16 * gr[..., None]) * (1 - 0.55 * pores[..., None])
    m_ = image_mat('cork stopper', np.dstack([np.clip(col, 0, 1), np.ones((n_, n_), np.float32)]).astype(np.float32), np.full((n_, n_), 0.85, np.float32), spec=0.25, nrm=height_to_normal(0.6 * gr - 0.8 * pores, 0.5).astype(np.float32)); m_['tile'] = 0.03; return m_
  cork = mat_once('cork', cork_)
  mesh_obj(cap.name + '_cork', ck, cork, parent=cap)
  c_use(n, 'pour', (0, 0, H)); c_use(n, 'hold', (0, 0, 0.08), grip='one_hand'); META.update(era='1905', type='drink')

def _boards(name, mat, x0, x1, y0, y1, z0, z1, n, grain=0, board0=0, bevel=0.002, off=0.0):
  """a panel glued from n boards (each its own strip of the board atlas), along `grain` (0 = x, 1 = y)"""
  bm = bmesh.new()
  for k in range(n):
    if grain == 0:
      a0 = y0 + (y1 - y0) * k / n; a1 = y0 + (y1 - y0) * (k + 1) / n; b_ = bm_box(x1 - x0, a1 - a0 - 0.0005, z1 - z0, ((x0 + x1) / 2, (a0 + a1) / 2, (z0 + z1) / 2), bevel=bevel, seg=2)
    else:
      a0 = x0 + (x1 - x0) * k / n; a1 = x0 + (x1 - x0) * (k + 1) / n; b_ = bm_box(a1 - a0 - 0.0005, y1 - y0, z1 - z0, ((a0 + a1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), bevel=bevel, seg=2)
    b_.normal_update(); uv_board(b_, mat, (board0 + k) % mat['boards'], grain, off=off + 0.23 * k); bm_merge(bm, b_)
  return mesh_obj(name, bm, mat, uv=False)

def _aniso_noise(n, su, sv, seed):
  """tileable noise, smooth over su px across and sv px along the image rows' direction (sv >> su: streaks along v)"""
  g = np.random.default_rng(seed); w = g.normal(0, 1, (n, n)); fy = np.fft.fftfreq(n)[:, None]; fx = np.fft.fftfreq(n)[None, :]
  f = np.real(np.fft.ifft2(np.fft.fft2(w) * np.exp(-2 * (math.pi ** 2) * ((fx * su) ** 2 + (fy * sv) ** 2)))); return ((f - f.mean()) / (f.std() + 1e-9)).astype(np.float32)
def paint_mat(name, rgb=(0.128, 0.158, 0.130)):   # r5: 10 deg cooler, 15 % less saturated (0.150/0.165/0.118 went khaki-mustard in full sun)
     # r3: warm grey sage (0.062/0.100/0.085 rendered turquoise teal in the hall)
  """1905 lead-oil paint over pine, matte eggshell: brush strokes and the board's grain show faintly through (along v =
  the grain axis of uv_project). A flat colour read as a featureless blur at 3.5x."""
  def mk():
    n = 1024; grain = _aniso_noise(n, 6.0, 160.0, SEED + 61); brush = _aniso_noise(n, 7.0, 70.0, SEED + 62); lo = _smooth_noise(n, 4, SEED + 63)   # wide soft strokes: 1-2 px lines read as brushed metal in the hall
    col = np.array(rgb, np.float32)[None, None, :] * (1 + 0.006 * lo[..., None])   # flat opaque lead paint; the strokes live only in a weak normal
    r = np.clip(0.70 + 0.04 * brush - 0.03 * lo, 0.55, 0.85).astype(np.float32)
    m = image_mat(name, np.dstack([_srgb(np.clip(col, 0, 1)), np.ones((n, n), np.float32)]).astype(np.float32), r, spec=0.30, nrm=height_to_normal(0.05 * grain + 0.25 * brush + 0.12 * _smooth_noise(n, 256, SEED + 64), 0.10).astype(np.float32))   # image_mat takes sRGB; rgb is linear (as flat_mat)
    m['tile'] = 0.5; return m
  return mat_once('paint1905', mk)
def steel_mat():   # carbon-steel cook's knife: darker and rougher than plate (plate went white in the game's window light)
  return mat_once('steel1905', lambda: flat_mat('knife carbon steel metal', (0.28, 0.272, 0.262), rough=0.60, metal=1.0, spec=0.5, bump=0.3))
def flat_big(mat, area=0.0015):
  """r3: painted carcass boxes were smooth-shaded: the bevel corners' normals bent the whole face, drawing a dark-to-
  light band across backs and sides in the sun. Faces over 15 cm2 shade flat; the bevels stay smooth."""
  for o in sc.objects:
    if o.type == 'MESH' and mat.name in [m_.name for m_ in o.data.materials if m_]:
      for p_ in o.data.polygons:
        if p_.area > area and o.data.materials[p_.material_index] == mat: p_.use_smooth = False
  paint_wear(mat)
def paint_wear(mat):
  """r5 (\"no edge wear: reads as new flat-pack\"): the boxes' 2-3 mm bevels are the edges hands and boots rub. Bevel
  faces (small, normal off the box axes) take a worn-paint material - paint rubbed thin to the pale primer and a little
  bare pine - in patches (a noise field over the edge), more on front and top edges, none on the back."""
  worn = mat_once('paintworn1905', lambda: flat_mat('paint worn edge', (0.44, 0.40, 0.30), rough=0.72, spec=0.3, bump=0.4))
  for o in sc.objects:
    if o.type != 'MESH' or mat.name not in [m_.name for m_ in o.data.materials if m_]: continue
    mw = o.matrix_world; nrm3 = mw.to_3x3().inverted().transposed(); wi = None; hit = 0
    for p_ in o.data.polygons:
      if o.data.materials[p_.material_index] != mat or p_.area > 0.0004: continue
      nw = (nrm3 @ p_.normal).normalized()
      if max(abs(nw.x), abs(nw.y), abs(nw.z)) > 0.97 or nw.y > 0.3: continue   # flat faces; back-facing edges
      c_ = mw @ p_.center; k_ = 0.25 if nw.y < -0.3 else 0.0; k_ += 0.15 if nw.z > 0.3 else 0.0
      if noise.noise(c_ * 9.0) + 0.35 * noise.noise(c_ * 31.0) + k_ > 0.18:
        if wi is None:
          if worn.name not in [m_.name for m_ in o.data.materials if m_]: o.data.materials.append(worn)
          wi = [m_.name if m_ else '' for m_ in o.data.materials].index(worn.name)
        p_.material_index = wi; hit += 1
def linen_mat():
  """r3: bed linen with a visible plain weave (the scan read flat at 3x): off-white 0.80 with slubs, warp/weft relief"""
  def mk():
    n = 1024; yy, xx = np.mgrid[0:n, 0:n].astype(np.float32); g = np.random.default_rng(SEED + 91)
    pw = 8.0; wx = np.sin(xx * 2 * math.pi / pw); wy = np.sin(yy * 2 * math.pi / pw)   # r5: 8 px threads over a 0.09 m tile (0.7 mm pitch: the 6 px / 0.17 m weave vanished at 512 px)
    weave = np.where(wx * wy > 0, np.abs(wx), np.abs(wy)).astype(np.float32)   # over-under
    slub = _aniso_noise(n, 1.0, 60.0, SEED + 92) * 0.5 + _aniso_noise(n, 60.0, 1.0, SEED + 93) * 0.5
    crease = _aniso_noise(n, 14.0, 90.0, SEED + 94) * 0.6 + _aniso_noise(n, 90.0, 22.0, SEED + 95) * 0.4   # soft creases of slept-in linen
    col = np.array((0.80, 0.79, 0.75), np.float32)[None, None, :] * (0.91 + 0.09 * weave[..., None] + 0.03 * slub[..., None] + 0.015 * crease[..., None])
    r = np.clip(0.82 - 0.05 * weave, 0.7, 0.9).astype(np.float32)
    m = image_mat('bed linen weave', np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)]).astype(np.float32), r, spec=0.3, nrm=height_to_normal(0.8 * weave + 0.3 * slub + 1.2 * crease, 0.9).astype(np.float32))
    m['tile'] = 0.09; return m
  return mat_once('linenweave1905', mk)
def brass_mat(): return mat_once('brass', lambda: flat_mat('tap brass metal', (0.62, 0.45, 0.20), rough=0.34, metal=1.0, bump=0.4))   # r2: 0.78 brass blew white in the sun
@_recipe
def r_kitchen_dresser_1905():
  # 1905 painted kitchen dresser, 1.50 x 0.48 m, 2.0 m: base with three drawers over two fielded-panel doors, a scrubbed
  # oak top (three boards, the board atlas: no stone, no smear), open plate rack with two shelves and plate rails, a
  # cornice. Paint: one satin green-grey with the wear the weather pass adds; inside, the top and the shelves bare oak.
  # Two materials for the whole carcass (paint, oak). Banded china on the rack, a bread crock and a milk jug on top.
  parts = []
  paint = paint_mat('dresser paint green')   # matte eggshell (0.56 shone in hotspots); WEATHER=0 for this item (the bake blotched the back)
  oak = board_atlas_mat('oak waxed 1905', 'oak_veneer_01', 4, **OAK_KW)
  Wd, Dp, Hb, T = 1.5, 0.48, 0.88, 0.022
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % sx, bm_box(T, Dp, Hb - 0.03, (sx * (Wd / 2 - T / 2), 0, (Hb - 0.03) / 2), bevel=0.002), paint, grain=2))
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 2 * T, 0.02, 0.08, (0, -Dp / 2 + 0.03, 0.04), bevel=0.002), paint, grain=0))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 0.01, 0.01, Hb - 0.03, (0, Dp / 2 - 0.005, (Hb - 0.03) / 2)), paint))
  parts.append(_boards(ID + '_bottom', oak, -Wd / 2 + T, Wd / 2 - T, -Dp / 2 + 0.03, Dp / 2 - 0.01, 0.08, 0.08 + T, 3, 0, 1, 0.0015))
  zs = 0.36; parts.append(_boards(ID + '_shelf', oak, -Wd / 2 + T, Wd / 2 - T, -Dp / 2 + 0.05, Dp / 2 - 0.01, zs - T / 2, zs + T / 2, 2, 0, 2, 0.0015, 0.4))
  dz = Hb - 0.03 - 0.17
  parts.append(mesh_obj(ID + '_drawerrail', bm_box(Wd - 2 * T, Dp - 0.02, T, (0, 0.0, dz - T / 2), bevel=0.0015), paint))
  for k in range(4): parts.append(mesh_obj(ID + '_stile%d' % k, bm_box(0.03 if k in (0, 3) else 0.02, 0.02, dz - T - 0.08, ((k - 1.5) / 1.5 * (Wd / 2 - T - 0.0), -Dp / 2 + 0.01, 0.08 + (dz - T - 0.08) / 2), bevel=0.002), paint, grain=2)) if k in (0, 3) else None
  parts = [p for p in parts if p]
  parts.append(mesh_obj(ID + '_toprail', bm_box(Wd - 2 * T, 0.022, 0.034, (0, -Dp / 2 + 0.011, Hb - 0.03 - 0.017), bevel=0.002), paint, grain=0))   # front rail under the top: the slit over the drawers showed the inside
  parts.append(_boards(ID + '_top', oak, -Wd / 2 - 0.02, Wd / 2 + 0.02, -Dp / 2 - 0.02, Dp / 2 + 0.01, Hb - 0.03, Hb, 3, 0, 0, 0.004))
  Dr = 0.26; Hr = 2.0; yb = Dp / 2 - Dr / 2
  for sx in (-1, 1):
    sd = bm_box(T, Dr, Hr - Hb - 0.08, (sx * (Wd / 2 - 0.02 - T / 2), yb, Hb + (Hr - Hb - 0.08) / 2), bevel=0.002)
    for v in sd.verts:   # the rack sides sweep in at the foot (shaped, as dressers were)
      if v.co.z < Hb + 0.25 and v.co.y < yb: v.co.y += (Hb + 0.25 - v.co.z) / 0.25 * 0.10 * (yb - v.co.y) / (Dr / 2)
    parts.append(mesh_obj(ID + '_rside%d' % sx, sd, paint, grain=2))
  # tongue-and-groove back boards: vertical boards with a V-joint (one mesh)
  bb = bmesh.new(); nbk = 12; bwk = (Wd - 0.04) / nbk
  for k in range(nbk):
    bm_merge(bb, bm_box(bwk - 0.003, 0.012, Hr - Hb - 0.08, (-Wd / 2 + 0.02 + bwk * (k + 0.5), Dp / 2 - 0.006, Hb + (Hr - Hb - 0.08) / 2), bevel=0.0015, seg=1))
  parts.append(mesh_obj(ID + '_rback', bb, paint, grain=2, smooth=False))   # flat boards, the chamfered V-joint (smooth shading read as inflated tubes)
  parts.append(mesh_obj(ID + '_rbackfill', bm_box(Wd - 0.045, 0.004, Hr - Hb - 0.09, (0, Dp / 2 - 0.0015, Hb + (Hr - Hb - 0.08) / 2)), paint))   # behind the V-joints: no light through
  cor = bm_box(Wd + 0.02, Dr + 0.04, 0.05, (0, yb - 0.02, Hr - 0.025), bevel=0.006, seg=2); bm_merge(cor, bm_box(Wd - 0.01, Dr + 0.01, 0.035, (0, yb - 0.005, Hr - 0.067), bevel=0.012, seg=3))
  parts.append(mesh_obj(ID + '_cornice', cor, paint, grain=0))
  rs = [Hb + 0.4, Hb + 0.78]
  for k, z in enumerate(rs):
    parts.append(mesh_obj(ID + '_rshelf%d' % k, bm_box(Wd - 0.04 - 2 * T, Dr - 0.012, T, (0, yb - 0.006, z - T / 2), bevel=0.0015), paint, grain=0))
    parts.append(mesh_obj(ID + '_rail%d' % k, bm_box(Wd - 0.04 - 2 * T, 0.012, 0.025, (0, Dp / 2 - 0.105, z + 0.035), bevel=0.002), paint, grain=0))
  finish_static(parts)
  dh = 0.15; dw = (Wd - 2 * T) / 3
  for k in range(3):
    x = (k - 1) * dw
    dr = empty(ID + '_drawer%d' % k, (x, -Dp / 2, dz), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.3, 'mass_kg': 2})
    fr = bm_box(dw - 0.006, 0.02, dh - 0.006, (0, -0.01, dh / 2), bevel=0.003)
    mesh_obj(dr.name + '_front', fr, paint, parent=dr, grain=0)
    db = bmesh.new(); bw, bd, bh = dw - 0.03, Dp - 0.08, dh - 0.03
    for (sx_, sy_, sz_, c_) in ((0.01, bd, bh, (-bw / 2 + 0.005, bd / 2, 0.006 + bh / 2)), (0.01, bd, bh, (bw / 2 - 0.005, bd / 2, 0.006 + bh / 2)), (bw, 0.01, bh, (0, bd - 0.005, 0.006 + bh / 2)), (bw, bd, 0.008, (0, bd / 2, 0.01))):
      bm_merge(db, bm_box(sx_, sy_, sz_, c_))
    db.normal_update(); uv_board(db, oak, k % 4, 1, off=0.3 * k); mesh_obj(dr.name + '_box', db, oak, parent=dr, uv=False)
    kb = bm_turned((0, 0, 0), (0, 0, 0.026), [(0.0, 0.020), (0.15, 0.018), (0.45, 0.014), (0.7, 0.030), (0.9, 0.034), (1.0, 0.026)], seg=16)
    for v in kb.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    kb.normal_update(); uv_board(kb, oak, 3, 1, off=0.1 * k); kn = mesh_obj(dr.name + '_knob', kb, oak, parent=dr, uv=False); kn.location = (0, -0.02, dh / 2)   # turned oak knob
  ddw = Wd / 2 - 0.002; dhh = dz - T - 0.09
  for side in (-1, 1):
    h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * Wd / 2, -Dp / 2, 0.085), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 100 * side, 'mass_kg': 5})
    fr = bmesh.new(); cx = -side * ddw / 2; S = 0.07   # frame: stiles + rails, a fielded panel inside it
    for (sx_, sz_, c_) in ((S, dhh, (cx - ddw / 2 + S / 2, dhh / 2)), (S, dhh, (cx + ddw / 2 - S / 2, dhh / 2)), (ddw - 2 * S, S, (cx, S / 2)), (ddw - 2 * S, S, (cx, dhh - S / 2))):
      bm_merge(fr, bm_box(sx_, 0.022, sz_, (c_[0], -0.011, c_[1]), bevel=0.003, seg=2))
    pn = bm_box(ddw - 2 * S + 0.01, 0.012, dhh - 2 * S + 0.01, (cx, -0.008, dhh / 2), bevel=0.0, seg=1)
    bm_merge(fr, pn); bm_merge(fr, bm_box(ddw - 2 * S - 0.06, 0.008, dhh - 2 * S - 0.06, (cx, -0.016, dhh / 2), bevel=0.012, seg=2))   # raised field
    mesh_obj(h.name + '_slab', fr, paint, parent=h, grain=2)
    hw = bmesh.new()   # r5: a real brass butt hinge at the door's outer front corner (r4: a faceted cup block): a knuckle of
    # three barrels on a pin with domed caps, a butterfly leaf screwed to the door face and a leaf turned round onto the
    # carcass side, both 1.5 mm plate with countersunk screw heads
    def screw(x, y, z, axis):
      sc_ = bm_lathe([(0.0, 0.0), (0.0026, 0.0), (0.0022, 0.0007), (0.0, 0.0010)], 8)
      for v in sc_.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y)) if axis == 'y' else Vector((side * v.co.z, v.co.x, v.co.y))
      bmesh.ops.translate(sc_, verts=sc_.verts, vec=(x, y, z)); return sc_
    for zh in (0.11, dhh - 0.11):
      kx, ky, KL = side * 0.0008, -0.0236, 0.064
      for i_ in range(3):   # three barrels, 0.6 mm apart
        z0b = zh - KL / 2 + i_ * KL / 3 + 0.0003; bm_merge(hw, bm_turned((kx, ky, z0b), (kx, ky, z0b + KL / 3 - 0.0006), [(0.0, 0.0084), (0.06, 0.0090), (0.94, 0.0090), (1.0, 0.0084)], seg=12))
      for sz_ in (-1, 1):   # pin caps
        bm_merge(hw, bm_turned((kx, ky, zh + sz_ * KL / 2), (kx, ky, zh + sz_ * (KL / 2 + 0.004)), [(0.0, 0.0062), (0.5, 0.0052), (1.0, 0.0016)], seg=12))
      wg = bmesh.new(); pts_ = [(0.002, -0.030), (0.040, -0.021), (0.043, -0.017), (0.043, 0.017), (0.040, 0.021), (0.002, 0.030)]   # butterfly leaf on the door face
      top_ = [wg.verts.new((-side * px, -0.0222 - 0.0015, zh + pz)) for px, pz in pts_]; bot_ = [wg.verts.new((v.co.x, -0.0222, v.co.z)) for v in top_]
      wg.faces.new(top_); wg.faces.new(bot_[::-1])
      for i_ in range(len(pts_)): j_ = (i_ + 1) % len(pts_); wg.faces.new((bot_[i_], bot_[j_], top_[j_], top_[i_]))
      bm_merge(hw, wg)
      bm_merge(hw, bm_box(0.0015, 0.044, 0.060, (side * 0.00075, -0.0015, zh), bevel=0.0005, seg=1))   # the leaf turned onto the carcass side
      for pz in (-0.014, 0.014): bm_merge(hw, screw(-side * 0.030, -0.0237, zh + pz, 'y'))
      for pz in (-0.018, 0.018): bm_merge(hw, screw(side * 0.0015, 0.010, zh + pz, 'x'))
    ex_, ez_ = -side * (ddw - 0.035), dhh * 0.62 - 0.05
    es = bmesh.new(); sh_ = [(0.0, 0.022), (0.011, 0.016), (0.012, -0.004), (0.006, -0.020), (0.0, -0.024), (-0.006, -0.020), (-0.012, -0.004), (-0.011, 0.016)]   # shield plate
    tp_ = [es.verts.new((ex_ + px, -0.0222 - 0.0016, ez_ + pz)) for px, pz in sh_]; bt_ = [es.verts.new((v.co.x, -0.0222, v.co.z)) for v in tp_]
    es.faces.new(tp_); es.faces.new(bt_[::-1])
    for i_ in range(len(sh_)): j_ = (i_ + 1) % len(sh_); es.faces.new((bt_[i_], bt_[j_], tp_[j_], tp_[i_]))
    bm_merge(hw, es)
    kh = bm_lathe([(0.0, 0.0), (0.0032, 0.0), (0.0032, 0.0006), (0.0, 0.0006)], 12)   # keyhole: a dark round hole and a slot below
    for v in kh.verts: v.co = Vector((v.co.x + ex_, -0.0222 - 0.0017 - v.co.z, v.co.y + ez_ + 0.006))
    bm_merge(kh, bm_box(0.0026, 0.0006, 0.009, (ex_, -0.0222 - 0.0020, ez_ + 0.0005)))
    bmesh.ops.recalc_face_normals(kh, faces=kh.faces[:]); mesh_obj(h.name + '_keyhole', kh, mat_once('dark', lambda: flat_mat('overflow recess dark glaze', (0.04, 0.04, 0.04), rough=0.5)), parent=h)
    bmesh.ops.recalc_face_normals(hw, faces=hw.faces[:]); mesh_obj(h.name + '_hinges', hw, mat_once('hwbrass', lambda: flat_mat('hinge brass old metal', (0.55, 0.40, 0.19), rough=0.5, metal=1.0, bump=0.6)), parent=h)   # dulled cabinet brass: flat plates at 0.34 mirrored the sky (gate blown)
    kb = bm_turned((0, 0, 0), (0, 0, 0.026), [(0.0, 0.020), (0.15, 0.018), (0.45, 0.014), (0.7, 0.030), (0.9, 0.034), (1.0, 0.026)], seg=16)
    for v in kb.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    kb.normal_update(); uv_board(kb, oak, 2, 1); kn = mesh_obj(h.name + '_knob', kb, oak, parent=h, uv=False); kn.location = (-side * (ddw - 0.035), -0.022, dhh * 0.62)
  cer = china_mat()
  n = content('bowls', 'stack of earthenware bowls', 'tool', ['hold', 'place', 'eat'], ROOT, (-0.35, 0.0, zs + T / 2), count=3)
  for k in range(3):
    bw_ = bm_lathe([(0.0, 0.0015), (0.036, 0.0015), (0.039, 0.0)] + cr_profile([(0.040, 0.0), (0.060, 0.016), (0.078, 0.040), (0.083, 0.056)], 2)[1:] + [(0.0828, 0.058), (0.080, 0.0575)] + [(r - 0.0045, z) for r, z in reversed(cr_profile([(0.046, 0.008), (0.064, 0.022), (0.078, 0.044), (0.0815, 0.055)], 2))] + [(0.0, 0.0075)], 40)
    bmesh.ops.recalc_face_normals(bw_, faces=bw_.faces[:]); bw_.normal_update(); _uv_wrap(bw_, 0.054 * 0.094 / 0.0815)
    mesh_obj(n.name + '_b%d' % k, bw_, cer, parent=n, uv=False).location = (0, 0, k * 0.0125)
  n = content('flour', 'crock of flour', 'ingredient', ['open', 'pour', 'cook'], ROOT, (0.3, 0.02, zs + T / 2), fill=0.7, mass_kg=1.5)
  ck = bm_lathe([(0.0, 0.0015), (0.060, 0.0015), (0.064, 0.0)] + cr_profile([(0.068, 0.004), (0.075, 0.06), (0.073, 0.15), (0.066, 0.185)], 2)[1:] + [(0.066, 0.19), (0.061, 0.19)] + [(r - 0.006, z) for r, z in reversed(cr_profile([(0.068, 0.012), (0.075, 0.06), (0.073, 0.15), (0.066, 0.185)], 2))] + [(0.0, 0.012)], 40)
  bmesh.ops.recalc_face_normals(ck, faces=ck.faces[:]); ck.normal_update(); _uv_wrap(ck, 0.17 * 0.094 / 0.0815)
  mesh_obj(n.name + '_crock', ck, cer, parent=n, uv=False)
  lid = empty(n.name + '_lid', (0, 0, 0.19), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.03, 'detach': True})
  ld = bm_lathe(cr_profile([(0.0, 0.0), (0.070, 0.0), (0.071, 0.012), (0.060, 0.018), (0.016, 0.020), (0.013, 0.038), (0.0, 0.040)], 2), 32); bmesh.ops.recalc_face_normals(ld, faces=ld.faces[:]); ld.normal_update(); uv_board(ld, oak, 1, 0)
  mesh_obj(lid.name + '_board', ld, oak, parent=lid, uv=False)
  for k in range(4):
    x = (k - 1.5) * 0.3
    p = c_plate('plate%d' % k, ROOT, (x, Dp / 2 - 0.035, rs[0]), seg=32)
    a78 = math.radians(78)
    p.rotation_euler = (a78, 0, 0); p.location = (x, Dp / 2 - 0.012 - 0.128 * math.cos(a78) - 0.001, rs[0] + 0.128 * math.sin(a78) - 0.0055)
  for k in range(4): c_cup('mug%d' % k, ROOT, ((k - 1.5) * 0.32, yb - 0.04, rs[1]), (0, 0, 2.4 + 0.5 * k), seg=28)
  n = content('milk', 'jug of milk', 'drink', ['hold', 'open', 'pour', 'drink'], ROOT, (0.45, -0.05, Hb), liquid='milk', volume_l=1.2, close='none (open jug)')
  jg = bm_lathe([(0.0, 0.0015), (0.052, 0.0015), (0.056, 0.0)] + cr_profile([(0.060, 0.004), (0.075, 0.07), (0.064, 0.16), (0.072, 0.20)], 2)[1:] + [(0.0715, 0.203), (0.068, 0.201)] + [(r - 0.0045, z) for r, z in reversed(cr_profile([(0.060, 0.010), (0.075, 0.07), (0.064, 0.16), (0.072, 0.198)], 2))] + [(0.0, 0.0095)], 40,
               rfun=lambda t, z, r: r + 0.014 * max(0, math.cos(t + math.pi / 2)) ** 16 * max(0, (z - 0.17) / 0.03))   # pouring lip
  bmesh.ops.recalc_face_normals(jg, faces=jg.faces[:]); jg.normal_update(); _uv_wrap(jg, 0.19 * 0.094 / 0.0815)
  hd = bm_tube([Vector((0.0, 0.068, 0.17)), Vector((0.0, 0.105, 0.155)), Vector((0.0, 0.108, 0.09)), Vector((0.0, 0.073, 0.055))], 0.008, 10); hd.normal_update(); _uv_wrap(hd, 0.2, plain=True)
  bm_merge(jg, hd); mesh_obj(n.name + '_jug', jg, cer, parent=n, uv=False)
  mesh_obj(n.name + '_milk', bm_lathe([(0.0, 0.0100), (0.058, 0.011), (0.0698, 0.06), (0.0658, 0.14), (0.0, 0.14)], 40), mat_once('milkliq', lambda: flat_mat('milk drink liquid white', (0.85, 0.84, 0.80), rough=0.15, spec=0.5)), parent=n)
  c_use(n, 'pour', (0.0, -0.085, 0.2)); c_use(n, 'hold', (0.0, 0.105, 0.12), grip='one_hand')
  n = content('bread', 'round loaf in a bread crock', 'food', ['hold', 'cut', 'eat'], ROOT, (-0.45, -0.02, Hb))
  cr = bm_lathe([(0.0, 0.0015), (0.11, 0.0015), (0.115, 0.0)] + cr_profile([(0.118, 0.004), (0.13, 0.09), (0.132, 0.13)], 2)[1:] + [(0.131, 0.133), (0.126, 0.132)] + [(r - 0.006, z) for r, z in reversed(cr_profile([(0.118, 0.010), (0.13, 0.09), (0.132, 0.13)], 2))] + [(0.0, 0.0075)], 48)
  bmesh.ops.recalc_face_normals(cr, faces=cr.faces[:]); cr.normal_update(); _uv_wrap(cr, 0.12 * 0.094 / 0.0815)
  mesh_obj(n.name + '_crock', cr, cer, parent=n, uv=False)
  lf = egg_bm(0.2, 0.2, 24, 12); zmin = min(v.co.z for v in lf.verts)
  for v in lf.verts: v.co.z = (v.co.z - zmin) * 0.5 + 0.008
  mesh_obj(n.name + '_loaf', lf, mat_once('crust', lambda: flat_mat('bread crust food', (0.42, 0.24, 0.10), rough=0.7, spec=0.35, bump=0.6)), parent=n)
  use_point('open_doors', (0, -Dp / 2 - 0.5, 0.9), 'open', target='door_l', reach=0.6); use_point('open_door_r', (0.3, -Dp / 2 - 0.5, 0.9), 'open', target='door_r', reach=0.6)
  use_point('open_drawer', (0, -Dp / 2 - 0.45, 1.0), 'open', target='drawer1', reach=0.6)
  use_point('store', (0, 0, 0.5), 'store', shelves=4, volume_l=round((Wd - 2 * T) * (Dp - 0.06) * 0.7 * 1000))
  use_point('place', (0, -0.08, Hb), 'place', surface=[Wd - 0.1, Dp - Dr - 0.04], height=Hb)
  flat_big(paint); META.update(era='1905', type='cupboard', mass_kg=95, front=[0, -1])

@_recipe
def r_sink_unit_1905():
  # 1905 scullery sink, 0.80 x 0.60 m: a deep white fireclay Belfast sink (0.56 x 0.44 x 0.25, 32 mm walls, rolled rim,
  # weir overflow slot, brass plug and chain) on a painted cupboard with two fielded doors; a fluted oak draining board
  # on its right, sloping into the sink; a brass bib tap on a brass supply pipe up the back, crutch handle on top
  # (the lever node: rotates about x, 0-70 deg). Materials: paint, fireclay glaze, brass, oak, water (+ soap, bristle).
  Wd, Dp = 0.80, 0.60; Hc = 0.655; parts = []   # Hc: cupboard top (the sink stands on it, the rim at ~0.905)
  paint = paint_mat('cupboard paint green')   # matte eggshell: the back showed a blotchy sheen
  clay = mat_once('fireclay', lambda: flat_mat('sink fireclay glaze', (0.86, 0.85, 0.81), rough=0.07, spec=0.6, bump=0.15))   # glossy glaze (0.14 + bump read chalky)
  brass = brass_mat()
  oak = board_atlas_mat('oak waxed 1905', 'oak_veneer_01', 4, **OAK_KW)
  def _sw():
    m_ = flat_mat('water stream liquid', (0.45, 0.55, 0.60), rough=0.05, alpha=0.30)
    try: m_.surface_render_method = 'BLENDED'
    except Exception: pass
    return m_
  water = mat_once('streamw', _sw)   # see-through water, not a transmission 'chrome rod' (the home hides the stream until the tap is on)
  T = 0.022
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % sx, bm_box(T, Dp - 0.02, Hc, (sx * (Wd / 2 - T / 2), 0.01, Hc / 2), bevel=0.002), paint, grain=2))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 2 * T - 0.002, 0.012, Hc - 0.03, (0, Dp / 2 - 0.006, (Hc - 0.03) / 2)), paint))   # back to the floor: from behind the base was open
  parts.append(mesh_obj(ID + '_bottom', bm_box(Wd - 2 * T, Dp - 0.04, T, (0, 0.01, 0.1 + T / 2), bevel=0.0015), paint))
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.01, 0.02, 0.1, (0, -Dp / 2 + 0.05, 0.05), bevel=0.002), paint))
  parts.append(_boards(ID + '_top', oak, -Wd / 2, Wd / 2, -Dp / 2, Dp / 2, Hc - 0.028, Hc, 3, 0, 0, 0.003))   # the sink and drainer stand on this
  # Belfast sink: outer box with rounded vertical corners, inner bowl, rolled rim, weir slot, plug hole
  sx0, sx1 = -Wd / 2 + 0.005, -Wd / 2 + 0.565; sy0, sy1 = -Dp / 2 - 0.012, -Dp / 2 + 0.44; sz0, sz1 = Hc, Hc + 0.25
  cx, cy = (sx0 + sx1) / 2, (sy0 + sy1) / 2; W2, D2 = (sx1 - sx0) / 2, (sy1 - sy0) / 2; wall = 0.032
  def rrect(w, d, r, n=6):
    pts = []
    for (qx, qy, a0) in ((w - r, d - r, 0), (-w + r, d - r, 90), (-w + r, -d + r, 180), (w - r, -d + r, 270)):
      for k in range(n + 1):
        a = math.radians(a0 + 90 * k / n); pts.append((qx + r * math.cos(a), qy + r * math.sin(a)))
      pts.append(None)
    out = []   # extra columns 15 mm from each corner on the straight runs: smooth normals no longer smear one blocky
    for i, p_ in enumerate(pts):   # highlight across the whole glazed front
      if p_ is not None: out.append(p_); continue
      a_, b_ = pts[i - 1], pts[(i + 1) % len(pts)]; L_ = math.hypot(b_[0] - a_[0], b_[1] - a_[1])
      for f_ in (0.015 / L_, 0.5, 1 - 0.015 / L_): out.append((a_[0] + (b_[0] - a_[0]) * f_, a_[1] + (b_[1] - a_[1]) * f_))
    return out
  ro = rrect(W2, D2, 0.03); ri = rrect(W2 - wall, D2 - wall, 0.045)
  bm = bmesh.new(); NV = len(ro)
  def ring(pts, z, ox=0.0): return [bm.verts.new((cx + x * (1 + ox / max(abs(x), 1e-6) * 0), cy + y, z)) for x, y in pts]
  rows = [ring(ro, sz0 + 0.002), ring(ro, sz0 + 0.008)]
  rows.append(ring(rrect(W2, D2, 0.03), sz1 - 0.012)); rows.append(ring(rrect(W2 - 0.002, D2 - 0.002, 0.03), sz1 - 0.003)); rows.append(ring(rrect(W2 - 0.008, D2 - 0.008, 0.032), sz1))   # rolled rim
  rows.append(ring(rrect(W2 - wall + 0.006, D2 - wall + 0.006, 0.04), sz1 - 0.002)); rows.append(ring(ri, sz1 - 0.012))
  zb = sz0 + 0.035
  rows.append(ring(ri, zb + 0.03)); rows.append(ring(rrect(W2 - wall - 0.012, D2 - wall - 0.012, 0.05), zb + 0.004)); rows.append(ring(rrect(W2 - wall - 0.04, D2 - wall - 0.04, 0.06), zb))
  for j in range(len(rows) - 1):
    for k in range(NV): bm.faces.new((rows[j][k], rows[j][(k + 1) % NV], rows[j + 1][(k + 1) % NV], rows[j + 1][k]))
  # floor (falls 6 mm to the waste) and the base (with a small chamfer at the foot)
  cf = bm.verts.new((cx, cy, zb - 0.006)); cb = bm.verts.new((cx, cy, sz0 + 0.0))
  bot = ring(rrect(W2 - 0.004, D2 - 0.004, 0.028), sz0)
  for k in range(NV):
    bm.faces.new((rows[-1][k], rows[-1][(k + 1) % NV], cf)); bm.faces.new((bot[(k + 1) % NV], bot[k], cb)); bm.faces.new((bot[k], bot[(k + 1) % NV], rows[0][(k + 1) % NV], rows[0][k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
  parts.append(mesh_obj(ID + '_bowl', bm, clay))
  slot = bm_box(0.06, 0.006, 0.012, (cx, sy1 - wall + 0.0005, sz1 - 0.05), bevel=0.003, seg=2)   # weir overflow slot (dark recess)
  parts.append(mesh_obj(ID + '_weir', slot, mat_once('dark', lambda: flat_mat('overflow recess dark glaze', (0.04, 0.04, 0.04), rough=0.5))))
  pl = bm_lathe([(0.020, zb - 0.0045), (0.021, zb - 0.0025), (0.030, zb - 0.0015), (0.034, zb - 0.002), (0.032, zb - 0.006), (0.020, zb - 0.006)], 32)   # brass waste flange: a ring round the plughole
  gr = bm_lathe([(0.0, zb - 0.0085), (0.0205, zb - 0.0085), (0.0205, zb - 0.0045)], 24)   # the hole: dark, sunk 4 mm under the flange
  bm_merge(gr, bm_box(0.034, 0.003, 0.0016, (0, 0, zb - 0.0075)))   # cross-bar grating
  bm_merge(gr, bm_box(0.003, 0.034, 0.0016, (0, 0, zb - 0.0075)))
  for b__ in (pl, gr): bmesh.ops.translate(b__, verts=b__.verts, vec=(cx + 0.12, cy, 0.0)); bmesh.ops.recalc_face_normals(b__, faces=b__.faces[:])
  parts.append(mesh_obj(ID + '_waste', pl, brass)); parts.append(mesh_obj(ID + '_plughole', gr, mat_once('dark', lambda: flat_mat('overflow recess dark glaze', (0.04, 0.04, 0.04), rough=0.5))))
  ch_ = bmesh.new()   # brass plug chain from the weir to the plug lying by the hole
  # chain path: from an eye under the weir straight down the back wall, round onto the floor, across to the plug
  yw = sy1 - wall - 0.0045; zt_ = sz1 - 0.07; P_ = [(cx + 0.02, yw, zt_), (cx + 0.02, yw, zb + 0.03), (cx + 0.03, yw - 0.02, zb + 0.004), (cx + 0.11 - 0.01, cy + 0.06 + 0.022, zb + 0.004)]
  segs = [(Vector(P_[i]), Vector(P_[i + 1])) for i in range(3)]; Ltot = sum((b_ - a_).length for a_, b_ in segs); NL = int(Ltot / 0.009)
  for k in range(NL):
    d_ = k / max(NL - 1, 1) * Ltot
    for a_, b_ in segs:
      if d_ <= (b_ - a_).length + 1e-9: pos = a_ + (b_ - a_).normalized() * d_; dirv = (b_ - a_).normalized(); break
      d_ -= (b_ - a_).length
    lk = bm_lathe([(0.0032, -0.0012), (0.0055, -0.0012), (0.0055, 0.0012), (0.0032, 0.0012), (0.0032, -0.0012)], 10)   # a ring link, alternately turned 90 deg
    q_ = dirv.to_track_quat('Y', 'Z'); rot_ = q_.to_matrix() @ (Matrix.Rotation(math.pi / 2, 3, 'Y') if k % 2 else Matrix.Rotation(math.pi / 2, 3, 'X'))
    for v in lk.verts: v.co = rot_ @ v.co + pos
    bm_merge(ch_, lk)
  pg = bm_lathe([(0.0, zb - 0.006), (0.019, zb - 0.006), (0.021, zb + 0.004), (0.0, zb + 0.006)], 20); bmesh.ops.translate(pg, verts=pg.verts, vec=(cx + 0.12 - 0.01, cy + 0.06, 0.0065)); bm_merge(ch_, pg)
  bmesh.ops.recalc_face_normals(ch_, faces=ch_.faces[:]); parts.append(mesh_obj(ID + '_chain', ch_, brass))
  # draining board: fluted oak, from the sink rim sloping 3 deg to the right, on two bearers
  dx0, dx1 = sx1 - 0.015, Wd / 2; dz1 = sz1 + 0.002; dz0 = dz1 + (dx1 - dx0) * math.tan(math.radians(3))
  db = _boards(ID + '_drainer', oak, dx0, dx1, -Dp / 2 + 0.01, Dp / 2 - 0.12, dz1 - 0.022, dz1, 2, 1, 1, 0.003)
  for v in db.data.vertices: v.co.z += (v.co.x - dx0) / (dx1 - dx0) * (dz0 - dz1)
  parts.append(db)
  fl = bmesh.new()
  for k in range(9):   # flutes: shallow grooves are drawn as thin raised ribs between them (each rib its own run of grain)
    y = -Dp / 2 + 0.05 + k * 0.045
    r_ = bm_box(dx1 - dx0 - 0.05, 0.010, 0.004, ((dx0 + dx1) / 2 + 0.01, y, dz1 + 0.0015), bevel=0.0018, seg=2)
    for v in r_.verts: v.co.z += (v.co.x - dx0) / (dx1 - dx0) * (dz0 - dz1)
    r_.normal_update(); uv_board(r_, oak, k % 4, 0, off=0.13 * k); bm_merge(fl, r_)
  parts.append(mesh_obj(ID + '_flutes', fl, oak, uv=False))
  lg = bmesh.new(); zt0 = dz1 - 0.022 + (dz0 - dz1)
  for i, (x, y) in enumerate(((dx1 - 0.03, -Dp / 2 + 0.035), (dx1 - 0.03, Dp / 2 - 0.15))):   # two square posts at the outer corners and a rail between them
    p_ = bm_box(0.036, 0.036, zt0 - Hc, (x, y, Hc + (zt0 - Hc) / 2), bevel=0.003); p_.normal_update(); uv_board(p_, oak, i, 2, off=0.4 * i); bm_merge(lg, p_)
  r_ = bm_box(0.022, Dp - 0.25, 0.05, (dx1 - 0.03, (-Dp / 2 + 0.035 + Dp / 2 - 0.15) / 2, Hc + 0.06), bevel=0.002); r_.normal_update(); uv_board(r_, oak, 2, 1); bm_merge(lg, r_)
  r_ = bm_box(0.022, Dp - 0.25, 0.04, (dx1 - 0.03, (-Dp / 2 + 0.035 + Dp / 2 - 0.15) / 2, zt0 - 0.02), bevel=0.002); r_.normal_update(); uv_board(r_, oak, 3, 1); bm_merge(lg, r_)
  parts.append(mesh_obj(ID + '_drainer_legs', lg, oak, uv=False))
  # brass supply pipe up the back, elbow forward, bib tap with a downturned spout over the sink
  tx = cx; ty = Dp / 2 - 0.035; zt = sz1 + 0.22
  pipe = bm_tube([Vector((tx, ty, Hc)), Vector((tx, ty, zt - 0.03)), Vector((tx, ty - 0.012, zt - 0.006)), Vector((tx, ty - 0.04, zt))], 0.0095, 16)
  bm_merge(pipe, bm_lathe([(0.0, 0.0), (0.022, 0.0), (0.022, 0.006), (0.012, 0.012), (0.0, 0.012)], 20)); 
  for v in pipe.verts[-(20 * 5):]: pass
  parts.append(mesh_obj(ID + '_pipe', pipe, brass))
  fl_ = bm_lathe([(0.0, 0.0), (0.024, 0.0), (0.024, 0.005), (0.014, 0.010), (0.0, 0.010)], 20); bmesh.ops.translate(fl_, verts=fl_.verts, vec=(tx, ty, Hc))
  parts.append(mesh_obj(ID + '_pipeflange', fl_, brass))
  REACH = 0.075   # the spout sits over the basin, 40 mm inside the back wall
  body = bm_turned((tx, ty - 0.04, zt), (tx, ty - 0.15 - REACH, zt), [(0.0, 0.026), (0.1, 0.030), (0.3, 0.036), (0.6, 0.040), (0.85, 0.034), (1.0, 0.026)], seg=20)
  bm_merge(body, bm_turned((tx, ty - 0.13 - REACH, zt), (tx, ty - 0.13 - REACH, zt - 0.075), [(0.0, 0.024), (0.5, 0.020), (0.85, 0.022), (0.92, 0.026), (1.0, 0.024)], seg=18))   # spout down
  bm_merge(body, bm_turned((tx, ty - 0.10 - REACH, zt), (tx, ty - 0.10 - REACH, zt + 0.045), [(0.0, 0.03), (0.3, 0.024), (0.7, 0.022), (1.0, 0.018)], seg=18))   # headwork
  for zc in (Hc + 0.12, zt - 0.07):   # wall brackets: a backplate screwed to the wall and a saddle clip round the pipe
    bm_merge(body, bm_box(0.05, 0.004, 0.03, (tx, Dp / 2 - 0.002, zc), bevel=0.0012, seg=1))
    bm_merge(body, bm_box(0.008, Dp / 2 - 0.004 - ty, 0.012, (tx, (Dp / 2 - 0.004 + ty) / 2, zc), bevel=0.001, seg=1))
    bm_merge(body, bm_turned((tx, ty, zc - 0.009), (tx, ty, zc + 0.009), [(0.0, 0.024), (1.0, 0.024)], seg=16))
  parts.append(mesh_obj(ID + '_tap', body, brass))
  finish_static(parts)
  lv = empty(ID + '_lever', (tx, ty - 0.10 - REACH, zt + 0.05), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 70], 'target': ID + '_water'})
  ch = bm_turned((0, 0, 0), (0, 0, 0.018), [(0.0, 0.014), (1.0, 0.010)], seg=14)
  bm_merge(ch, bm_tube([Vector((-0.045, 0, 0.022)), Vector((-0.02, 0, 0.019)), Vector((0.0, 0, 0.018)), Vector((0.02, 0, 0.019)), Vector((0.045, 0, 0.022))], 0.0055, 12))   # crutch handle
  mesh_obj(ID + '_lever_crutch', ch, brass, parent=lv)
  ws = empty(ID + '_water', (tx, ty - 0.13 - REACH, zt - 0.078), ROOT, {'use': 'water', 'flow_l_min': 6, 'on_by': 'use_lever', 'visible_when_on': True})
  wm = mesh_obj(ID + '_water_stream', bm_taper_leg((0, 0, 0), (0, 0, -(zt - 0.078 - zb) + 0.004), 0.0085, 0.007, round_=True, seg=12), water, parent=ws); wm.hide_render = True; wm['tw_hidden_until_on'] = 1
  dh = Hc - 0.028 - 0.1 - 0.006; dw = Wd / 2 - 0.004
  for sx in (-1, 1):
    hg = empty(ID + '_door_%s' % ('left' if sx < 0 else 'right'), (sx * Wd / 2, -Dp / 2, 0.1 + 0.003), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 110 * sx, 'mass_kg': 3})
    xc = -sx * dw / 2; fr = bmesh.new(); S = 0.06
    for (w_, h_, c_) in ((S, dh, (xc - dw / 2 + S / 2, dh / 2)), (S, dh, (xc + dw / 2 - S / 2, dh / 2)), (dw - 2 * S, S, (xc, S / 2)), (dw - 2 * S, S, (xc, dh - S / 2))):
      bm_merge(fr, bm_box(w_ - 0.002, 0.02, h_, (c_[0], -0.01, c_[1]), bevel=0.003, seg=2))
    bm_merge(fr, bm_box(dw - 2 * S + 0.01, 0.010, dh - 2 * S + 0.01, (xc, -0.007, dh / 2)))
    bm_merge(fr, bm_box(dw - 2 * S - 0.05, 0.008, dh - 2 * S - 0.05, (xc, -0.014, dh / 2), bevel=0.01, seg=2))
    mesh_obj(ID + '_door%d_frame' % sx, fr, paint, parent=hg, grain=2)
    kb = bm_turned((0, 0, 0), (0, 0, 0.024), [(0.0, 0.018), (0.4, 0.013), (0.75, 0.028), (1.0, 0.022)], seg=16)
    for v in kb.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    kb.normal_update(); uv_board(kb, oak, 1, 1); k_ = mesh_obj(ID + '_door%d_knob' % sx, kb, oak, parent=hg, uv=False); k_.location = (xc + sx * (dw / 2 - 0.035), -0.02, dh - 0.10)
  use_point('wash', (cx, cy, Hc + 0.18), 'wash', basin_l=round((2 * (W2 - wall)) * (2 * (D2 - wall)) * 0.2 * 1000 * 0.85))
  use_point('lever', (tx, ty - 0.10 - REACH, zt + 0.07), 'switch', target=ID + '_lever', press='turn')
  use_point('open_doors', (0, -Dp / 2 - 0.5, 0.5), 'open', target='door_left', reach=0.6)
  n = content('soap', 'bar of soap', 'tool', ['hold', 'wash'], ROOT, (dx0 + 0.10, -0.12, dz1 + 0.004 + (0.10 / (dx1 - dx0)) * (dz0 - dz1)), (0, math.radians(-3), 0.3))
  s_ = bm_round_box(0.085, 0.055, 0.026, (0, 0, 0.013), r=0.008, n=3)
  mesh_obj(n.name + '_bar', s_, mat_once('soap', lambda: flat_mat('soap yellow household', (0.62, 0.48, 0.16), rough=0.5, spec=0.4)), parent=n)
  n = content('brush', 'scrubbing brush', 'tool', ['hold', 'scrub', 'wash'], ROOT, (dx0 + 0.13, 0.06, dz1 + 0.004 + (0.13 / (dx1 - dx0)) * (dz0 - dz1)), (0, math.radians(-3), -0.4))
  st_ = bm_round_box(0.15, 0.055, 0.022, (0, 0, 0.026), r=0.008, n=3); st_.normal_update(); uv_board(st_, oak, 0, 0)
  mesh_obj(n.name + '_stock', st_, oak, parent=n, uv=False)
  bri = bm_box(0.14, 0.048, 0.016, (0, 0, 0.008), bevel=0.003, seg=1)
  for v in bri.verts: v.co.z += 0.0012 * noise.noise(v.co * 400)
  mesh_obj(n.name + '_bristle', bri, mat_once('bristle', lambda: flat_mat('bristle fibre', (0.30, 0.22, 0.12), rough=0.9, spec=0.2, bump=1.5)), parent=n)
  flat_big(paint); META.update(era='1905', type='sink', mass_kg=70, front=[0, -1])

def _apple_bm(R=0.038, seed=0):
  ph = random.Random(seed).uniform(0, 6.28)
  prof = cr_profile([(0.0, 0.010), (R * 0.35, 0.004), (R * 0.75, 0.008), (R * 0.97, 0.026), (R, 0.042), (R * 0.88, 0.062), (R * 0.55, 0.072), (R * 0.25, 0.071), (0.0, 0.064)], 2)
  bm = bm_lathe(prof, 28, rfun=lambda t, z, r: r * (1 + 0.035 * math.sin(5 * t + ph) * min(1, z / 0.03))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); bm.normal_update()
  uvl = bm.loops.layers.uv.verify(); off = random.Random(seed + 1).random() * 0.5
  for f in bm.faces:
    us = [(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0 for l in f.loops]
    if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
    for l, u in zip(f.loops, us): l[uvl].uv = (u * 0.9, min(0.999, max(0.001, l.vert.co.z / 0.074)))
  sk = bm_taper_leg((0, 0, 0.062), (0.004, 0.001, 0.084), 0.0032, 0.0022, round_=True, seg=6); uv2 = sk.loops.layers.uv.verify()
  for f in sk.faces:
    for l in f.loops: l[uv2].uv = (0.93 + 0.06 * ((math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0), 0.2 + 0.6 * (l.vert.co.z - 0.062) / 0.022)
  bm_merge(bm, sk); return bm

@_recipe
def r_counter_1905():
  # 1905 kitchen cupboard, 1.2 x 0.6 m, top at 0.87 m: painted carcass (same green as the dresser and the sink cupboard),
  # a plain oak top of three boards (board atlas), a full-width drawer over two fielded doors, turned oak knobs.
  # On it: an oak chopping board with a cook's knife, a banded china bowl of apples. In the drawer: a wooden tray of
  # plated flatware. Materials: paint, oak, china, apple skin, silver.
  paint = paint_mat('cupboard paint green')
  oak = board_atlas_mat('oak waxed 1905', 'oak_veneer_01', 4, **OAK_KW)   # scrubbed oak (0.50/0.39/0.26 read as orange pine)
  Wd, Dp, Hc, T = 1.2, 0.6, 0.87, 0.034; parts = []; S = 0.022
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % sx, bm_box(S, Dp - 0.02, Hc - T, (sx * (Wd / 2 - S / 2), 0.01, (Hc - T) / 2), bevel=0.002), paint, grain=2))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 2 * S - 0.002, 0.012, Hc - T, (0, Dp / 2 - 0.006, (Hc - T) / 2)), paint))   # back to the floor
  parts.append(mesh_obj(ID + '_bottom', bm_box(Wd - 2 * S, Dp - 0.04, S, (0, 0.01, 0.1 + S / 2), bevel=0.0015), paint))
  parts.append(_boards(ID + '_shelf', oak, -Wd / 2 + S, Wd / 2 - S, -Dp / 2 + 0.05, Dp / 2 - 0.012, 0.47, 0.47 + S, 2, 0, 1, 0.0015, 0.3))
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.01, 0.02, 0.1, (0, -Dp / 2 + 0.04, 0.05), bevel=0.002), paint))
  ztop = Hc - T - 0.17
  parts.append(mesh_obj(ID + '_rail', bm_box(Wd - 2 * S, 0.022, 0.03, (0, -Dp / 2 + 0.011 + 0.01, ztop - 0.015), bevel=0.002), paint, grain=0))
  parts.append(mesh_obj(ID + '_toprail', bm_box(Wd - 2 * S, 0.022, 0.02, (0, -Dp / 2 + 0.011 + 0.01, Hc - T - 0.01), bevel=0.002), paint, grain=0))
  parts.append(_boards(ID + '_top', oak, -Wd / 2 - 0.01, Wd / 2 + 0.01, -Dp / 2 - 0.015, Dp / 2, Hc - T, Hc, 3, 0, 0, 0.004))
  finish_static(parts)
  def knob(nm, par, loc, board):
    kb = bm_turned((0, 0, 0), (0, 0, 0.026), [(0.0, 0.020), (0.15, 0.018), (0.45, 0.014), (0.7, 0.030), (0.9, 0.034), (1.0, 0.026)], seg=16)
    for v in kb.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    kb.normal_update(); uv_board(kb, oak, board, 1); k_ = mesh_obj(nm, kb, oak, parent=par, uv=False); k_.location = loc
  def fielded(w, hgt, cx, cz):
    fr = bmesh.new(); F = 0.06
    for (w_, h_, x_, z_) in ((F, hgt, cx - w / 2 + F / 2, cz), (F, hgt, cx + w / 2 - F / 2, cz), (w - 2 * F, F, cx, cz - hgt / 2 + F / 2), (w - 2 * F, F, cx, cz + hgt / 2 - F / 2)):
      bm_merge(fr, bm_box(w_ - 0.002, 0.02, h_, (x_, -0.01, z_), bevel=0.003, seg=2))
    bm_merge(fr, bm_box(w - 2 * F + 0.01, 0.010, hgt - 2 * F + 0.01, (cx, -0.007, cz)))
    bm_merge(fr, bm_box(w - 2 * F - 0.05, 0.008, hgt - 2 * F - 0.05, (cx, -0.014, cz), bevel=0.01, seg=2)); return fr
  dh = ztop - 0.03 - 0.1
  for side in (-1, 1):
    dw = Wd / 2 - 0.004; h = empty(ID + '_door_%s' % ('l' if side < 0 else 'r'), (side * (Wd / 2 - 0.002), -Dp / 2 + 0.01, 0), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed_deg': 0, 'open_deg': 105 * side})
    mesh_obj(h.name + '_slab', fielded(dw, dh, -side * dw / 2, 0.1 + dh / 2), paint, parent=h, grain=2)
    knob(h.name + '_knob', h, (-side * (dw - 0.04), -0.02, 0.1 + dh - 0.09), 2)
  dr = empty(ID + '_drawer', (0, -Dp / 2 + 0.01, Hc - T - 0.085), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.4})
  mesh_obj(ID + '_drawer_front', bm_box(Wd - 2 * S - 0.006, 0.02, 0.13, (0, -0.01, 0.0), bevel=0.003), paint, parent=dr, grain=0)
  for x in (-0.3, 0.3): knob(ID + '_drawer_knob%d' % (x > 0), dr, (x, -0.02, 0.0), 3)
  ib_, id_ = Wd - 2 * S - 0.03, Dp - 0.08; db = bmesh.new()
  for (sx_, sy_, sz_, c_) in ((0.012, id_, 0.1, (-ib_ / 2 + 0.006, id_ / 2 + 0.001, -0.01)), (0.012, id_, 0.1, (ib_ / 2 - 0.006, id_ / 2 + 0.001, -0.01)), (ib_, 0.012, 0.1, (0, id_ - 0.005, -0.01)), (ib_, id_, 0.008, (0, id_ / 2 + 0.001, -0.056))):
    b_ = bm_box(sx_, sy_, sz_, c_, bevel=0.0008); b_.normal_update(); uv_board(b_, oak, len(db.verts) % 4, 0 if sx_ > sy_ else 1); bm_merge(db, b_)
  mesh_obj(ID + '_drawer_box', db, oak, parent=dr, uv=False)
  n = content('cutlery', 'cutlery tray of forks, knives and spoons', 'tool', ['hold', 'eat', 'lay'], dr, (0, 0.18, -0.052))
  tr = bmesh.new()
  for (sx_, sy_, sz_, c_) in ((0.34, 0.26, 0.006, (0, 0, 0.003)), (0.34, 0.008, 0.04, (0, -0.126, 0.02)), (0.34, 0.008, 0.04, (0, 0.126, 0.02)), (0.008, 0.26, 0.04, (-0.166, 0, 0.02)), (0.008, 0.26, 0.04, (0.166, 0, 0.02)), (0.006, 0.24, 0.035, (-0.055, 0, 0.0175)), (0.006, 0.24, 0.035, (0.055, 0, 0.0175))):
    b_ = bm_box(sx_, sy_, sz_, c_, bevel=0.001); b_.normal_update(); uv_board(b_, oak, 1, 0 if sx_ > sy_ else 1); bm_merge(tr, b_)
  mesh_obj(n.name + '_tray', tr, oak, parent=n, uv=False)
  st = silver_mat()
  for i, (mk, x) in enumerate(((_fork, -0.11), (_fork, -0.095), (_knife, 0.0), (_knife, 0.016), (_spoon, 0.10), (_spoon, 0.12))):
    b_ = mk(); _uv_planar_metal(b_); o = mesh_obj(n.name + '_piece%d' % i, b_, st, parent=n, uv=False); o.location = (x, 0, 0.006 + 0.004 * (i % 2)); o.scale = (1, 0.98 if mk is not _knife else 0.95, 1)
  use_point('place', (0, 0, Hc), 'place', surface=[Wd - 0.04, Dp - 0.04], height=Hc); use_point('prepare', (0, -Dp / 2 - 0.3, 0), 'prepare', facing=[0, 1])
  use_point('open_doors', (0, -Dp / 2 - 0.5, 0.5), 'open', target='door_l', reach=0.6); use_point('open_drawer', (0, -Dp / 2 - 0.75, 1.5), 'open', target='drawer', reach=0.6, look_at=[0, -Dp / 2 + 0.01 - 0.4 + 0.2, Hc - T - 0.14]); use_point('store', (0, 0, 0.3), 'store', volume_l=round((Wd - 0.04) * (Dp - 0.04) * 0.7 * 1000))
  n = content('board', 'chopping board and knife', 'tool', ['hold', 'cut', 'prepare'], ROOT, (-0.25, 0.0, Hc), (0, 0, 0.15))
  bd = bm_box(0.40, 0.22, 0.022, (0, 0, 0.011), bevel=0.005, seg=2); bd.normal_update(); uv_board(bd, oak, 2, 0, off=0.37)
  mesh_obj(n.name + '_board', bd, oak, parent=n, uv=False)
  # cook's knife: carbon-steel blade (the plated finish reads the same at this size), oak scales with two rivets
  # r5: a period cook's knife - straight spine, the edge sweeping up to the point, a steel bolster, flat oak scales
  # with three brass rivets (r4: a modern chef's profile on a round stick handle)
  bl = bmesh.new(); BP = [(0.0, 0.0), (0.0, 0.040), (0.140, 0.039), (0.200, 0.033), (0.188, 0.027), (0.165, 0.016), (0.125, 0.006), (0.075, 0.001)]
  top = [bl.verts.new((x, -0.04 + y, 0.0225 + 0.0016)) for x, y in BP]
  bot = [bl.verts.new((v.co.x, v.co.y, 0.0225)) for v in top]
  bl.faces.new(top); bl.faces.new(bot[::-1])
  for i in range(len(top)): j = (i + 1) % len(top); bl.faces.new((bot[i], bot[j], top[j], top[i]))
  bol = bm_round_box(0.012, 0.030, 0.012, (-0.006, -0.020, 0.0225 + 0.006), r=0.003, n=2); bm_merge(bl, bol)   # bolster
  bmesh.ops.recalc_face_normals(bl, faces=bl.faces[:]); bl.normal_update(); _uv_planar_metal(bl)
  mesh_obj(n.name + '_blade', bl, steel_mat(), parent=n, uv=True, smooth=False).location = (0.0, -0.035, 0)
  hd = bm_round_box(0.105, 0.027, 0.012, (-0.0645, -0.055, 0.0225 + 0.006), r=0.004, n=3)
  for v in hd.verts: v.co.y = -0.055 + (v.co.y + 0.055) * (1 + 0.12 * (v.co.x + 0.012) / -0.105)   # swells a little to the butt
  hd.normal_update(); uv_board(hd, oak, 0, 0)
  mesh_obj(n.name + '_handle', hd, oak, parent=n, uv=False)
  rv = bmesh.new()
  for x_ in (-0.030, -0.062, -0.094):
    r_ = bm_lathe([(0.0, 0.0), (0.0024, 0.0), (0.0024, 0.0004), (0.0, 0.0008)], 10); bmesh.ops.translate(r_, verts=r_.verts, vec=(x_, -0.055, 0.0225 + 0.012 - 0.0002)); bm_merge(rv, r_)
  bmesh.ops.recalc_face_normals(rv, faces=rv.faces[:]); mesh_obj(n.name + '_rivets', rv, mat_once('brasspin', lambda: flat_mat('knife pin brass metal', (0.55, 0.42, 0.22), rough=0.45, metal=1.0)), parent=n)
  n = content('fruitbowl', 'bowl of apples', 'tool', ['hold', 'place'], ROOT, (0.3, 0.05, Hc))
  fb = bm_lathe([(0.0, 0.0015), (0.050, 0.0015), (0.054, 0.0)] + cr_profile([(0.056, 0.004), (0.085, 0.022), (0.115, 0.050), (0.122, 0.066)], 2)[1:] + [(0.1215, 0.068), (0.118, 0.0675)] + [(r - 0.005, z) for r, z in reversed(cr_profile([(0.060, 0.009), (0.087, 0.025), (0.115, 0.052), (0.1205, 0.065)], 2))] + [(0.0, 0.0085)], 44)
  bmesh.ops.recalc_face_normals(fb, faces=fb.faces[:]); fb.normal_update(); _uv_wrap(fb, 0.062 * 0.094 / 0.0815)
  mesh_obj(n.name + '_bowl', fb, china_mat(), parent=n, uv=False)
  for k, a_ in enumerate((0.0, 2.1, 4.2)):
    na = content('apple%d' % k, 'apple', 'food', ['wash', 'cut', 'eat'], ROOT, (0.3 + 0.042 * math.cos(a_), 0.05 + 0.042 * math.sin(a_), Hc + 0.0105), (0.25 * math.cos(a_ + 1.57), 0.25 * math.sin(a_ + 1.57), rnd.uniform(0, 6.28)))
    t_ = json.loads(na['tw']); t_.update(credit=APPLE_SCAN['credit'], licence=APPLE_SCAN['licence']); na['tw'] = json.dumps(t_)
    ap_ = scan_apple(na.name + '_fruit', na, (0, 0, 0), 0.072); ap_.scale = (1 + 0.03 * k,) * 3   # the real scan (was a lathe: swirly)
  flat_big(paint); META.update(era='1905', type='counter', mass_kg=55, front=[0, -1])

def _spow(x, e): return math.copysign(abs(x) ** e, x)
_PILLOW_N = [0]
def c_pillow_1905(nm, parent, loc, rot=(0, 0, 0), w=0.66, d=0.44, th=0.17):
  """1905 feather pillow (r2: the two-grid pillow had a knife-thin seam and pinched paper corners in game): one closed
  superellipsoid, boxy in plan, a full rounded welt all round, sat on a flattened underside, soft rumples and a dent
  where the head lies. Linen case (the counterpane's weave)."""
  n = content(nm, 'pillow', 'tool', ['rest', 'hold'], parent, loc, rot)
  _PILLOW_N[0] += 1; pk = _PILLOW_N[0] % 2; gp = np.random.default_rng(SEED + 300 + pk)   # r5: the four were identical loaves; now the lower and the upper pillow of a stack differ (two shapes: the packer shares identical meshes, four shapes cost 50 kB)
  w *= gp.uniform(0.97, 1.03); d *= gp.uniform(0.96, 1.03); th *= gp.uniform(0.93, 1.0); dx_, dy_ = gp.uniform(-0.06, 0.06), gp.uniform(-0.03, 0.04); dd_ = gp.uniform(0.14, 0.34); no_ = gp.uniform(0, 50); sk_ = gp.uniform(-0.09, 0.09); tw_ = gp.uniform(-0.05, 0.05)
  NU, NV = 36, 28; bm_ = bmesh.new(); rows = []; a_, b_, c_ = w / 2, d / 2, th / 2   # r4: 34 rows (22 creased the flattened welt)
  for j in range(NV + 1):
    v = -math.pi / 2 + math.pi * j / NV; row = []
    for i in range(NU):
      u = 2 * math.pi * i / NU; cv = _spow(math.cos(v), 0.95)   # r3: fuller in the middle, thinner toward the seam (0.75 was a uniform slab)
      x = a_ * cv * _spow(math.cos(u), 0.5); y = b_ * cv * _spow(math.sin(u), 0.5); z = c_ * _spow(math.sin(v), 0.95)
      z = z * (0.71 + 0.29 * math.tanh(z / 0.02))   # resting: the underside flattened, blended through the welt (a hard 0.42 step creased it)
      ex = (abs(x) / a_) ** 6 * (abs(y) / b_) ** 6; x *= 1 + 0.09 * ex; y *= 1 + 0.09 * ex; z *= 1 - 0.3 * ex   # corner ears: pulled out and thinner (gate soft: 0.5 creased the corners)
      if z > 0:
        z *= 1 - dd_ * math.exp(-(((x - dx_) / (a_ * 0.45)) ** 2 + ((y - dy_) / (b_ * 0.5)) ** 2))   # head dent, its own place and depth
        z += (0.010 * noise.noise(Vector((x * 5, y * 5, no_))) + 0.004 * noise.noise(Vector((x * 10, y * 10, no_ + 3))) + 0.002 * noise.noise(Vector((x * 15, y * 15, no_ + 7)))) * min(1.0, z / 0.02)
        z *= 1 + sk_ * x / a_ + tw_ * y / b_   # one end and one side fuller
      sm = 1 + 0.010 * math.exp(-(z / 0.020) ** 2); x *= sm; y *= sm   # the piped seam round the welt
      row.append((x, y, z))
    rows.append(row)
  vs = []
  for j, row in enumerate(rows):
    if j in (0, NV): vs.append([bm_.verts.new((0.0, 0.0, sum(p[2] for p in row) / NU))] * NU)
    else: vs.append([bm_.verts.new(p) for p in row])
  for j in range(NV):
    for i in range(NU):
      q = [vs[j][i], vs[j][(i + 1) % NU], vs[j + 1][(i + 1) % NU], vs[j + 1][i]]; q2 = []
      for x_ in q:
        if x_ not in q2: q2.append(x_)
      if len(q2) >= 3: bm_.faces.new(q2)
  bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces[:]); bm_.normal_update()
  zmin = min(v.co.z for v in bm_.verts)
  for v in bm_.verts: v.co.z -= zmin
  lin = linen_mat()
  mesh_obj(n.name + '_pad', bm_, lin, parent=n); return n
def bedstead_1905(W_, L_, fz):
  """1905 iron bedstead parts (static, parented to ROOT by the caller's finish_static): black-enamelled tube posts with
  brass ball finials, an arched top rail, spindles, angle-iron side rails and a woven-wire spring base under the
  mattress. Head end at +y. Two materials: enamel paint, brass."""
  iron = mat_once('bediron', lambda: flat_mat('bedstead black enamel paint iron', (0.014, 0.014, 0.013), rough=0.38, spec=0.5, bump=0.3))
  brass = mat_once('brass', lambda: flat_mat('finial brass metal', (0.78, 0.60, 0.30), rough=0.24, metal=1.0, bump=0.4))
  ib = bmesh.new(); bb = bmesh.new(); xs = W_ / 2 + 0.012
  for (y, Hp, Ht, low) in ((L_ / 2 - 0.015, 1.30, 1.16, 0.40), (-L_ / 2 + 0.015, 0.98, 0.86, 0.36)):
    for sx in (-1, 1):
      bm_merge(ib, bm_turned((sx * xs, y, 0.0), (sx * xs, y, Hp), [(0.0, 0.046), (0.03, 0.044), (0.06, 0.038), (0.1, 0.038), (1.0, 0.038)], seg=16))
      bm_merge(bb, bm_lathe(cr_profile([(0.0, Hp - 0.004), (0.022, Hp - 0.004), (0.024, Hp + 0.004), (0.015, Hp + 0.012), (0.030, Hp + 0.040), (0.026, Hp + 0.060), (0.012, Hp + 0.071), (0.0, Hp + 0.073)], 2), 20, rfun=None))
      for v in bb.verts[-len(bb.verts):]: pass
      bmesh.ops.translate(bb, verts=[v for v in bb.verts if abs(v.co.x) < 0.035 and v.co.z > Hp - 0.01 and abs(v.co.y) < 0.05 + 0 * y], vec=(sx * xs, y, 0))
    # arched top rail through the posts, straight lower rails, spindles between the low rail and the arch
    arch = lambda x: Ht + 0.07 * (1 - (x / xs) ** 2)
    bm_merge(ib, bm_tube([Vector((x, y, arch(x))) for x in np.linspace(-xs, xs, 17)], 0.013, 12))
    for z in (low, 0.20):
      bm_merge(ib, bm_tube([Vector((-xs, y, z)), Vector((xs, y, z))], 0.011, 12))
    nsp = 15
    for k in range(1, nsp):
      x = -xs + 2 * xs * k / nsp
      bm_merge(ib, bm_tube([Vector((x, y, low)), Vector((x, y, arch(x)))], 0.0065, 8))
      if k in (nsp // 2, nsp // 2 + 1) or k % 4 == 0:   # brass knuckle collars
        zc = (low + arch(x)) / 2; bm_merge(bb, bm_turned((x, y, zc - 0.03), (x, y, zc + 0.03), [(0.0, 0.016), (0.3, 0.024), (0.5, 0.027), (0.7, 0.024), (1.0, 0.016)], seg=14))
  for sx in (-1, 1):   # angle-iron side rails between the ends: vertical flange outside, horizontal flange carrying the spring
    xr = sx * (W_ / 2 - 0.005)
    bm_merge(ib, bm_box(0.005, L_ - 0.04, 0.045, (xr, 0, fz - 0.0225), bevel=0.001))
    bm_merge(ib, bm_box(0.045, L_ - 0.04, 0.005, (xr - sx * 0.02, 0, fz - 0.0425), bevel=0.001))
  wire = bm_box(W_ - 0.06, L_ - 0.08, 0.008, (0, 0, fz - 0.036)); bm_merge(ib, wire)   # woven-wire spring base
  ib.normal_update(); bb.normal_update()
  return [mesh_obj(ID + '_bedstead', ib, iron), mesh_obj(ID + '_brass', bb, brass)]

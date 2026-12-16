# Decor: the small things that make a room lived in (exec'd by make.py after rooms.py; registers into ROOM_RECIPES).
# 13 Dec, buildings thread: rooms with our furniture already score like rooms with real scans, but detail z sits at
# -1.6..-2.8 because real rooms are full of small things. Each is its own glb, root tw decor=True, usable in its own way
# (plants are watered, books read, fruit eaten, clocks read). Original designs, no brands.
#   batch 1 (living): potted_plant, potted_plant_small, vase_flowers, book_stack, fruit_bowl, cushion, throw_blanket, wall_clock

def _img_cp(name, col, rough, h=None, bump=1.0, spec=0.35, tile=0.3):
  return cp_mat(name, np.clip(col, 0, 1).astype(np.float32), rough, h=h, bump=bump, spec=spec, tile=tile)

def m_soil():
  def mk():
    n = 256; g = _cg(301); f = _fbm(n, g, ks=(8, 24, 64)); sp = (g.random((n, n)) > 0.97).astype(np.float32)
    col = np.array((0.055, 0.038, 0.026))[None, None] * (1 + 0.45 * f[..., None]) + sp[..., None] * np.array((0.10, 0.08, 0.06))   # dark potting compost, perlite flecks
    return _img_cp('potting soil earth', col, 0.92, h=f * 0.8 + sp * 0.4, bump=2.0, spec=0.3, tile=0.15)
  return mat_once('dc_soil', mk)

def m_snake_leaf():
  """sansevieria-like strap leaf: dark green with pale cross bands, a yellow-green margin (u across, v along)"""
  def mk():
    n = 512; g = _cg(302); v = np.mgrid[0:n, 0:n][0] / n; u = np.mgrid[0:n, 0:n][1] / n
    band = 0.5 + 0.5 * np.sin(2 * math.pi * (v * 34 + 0.08 * _fbm(n, g, ks=(6, 18)) * 6))
    col = np.array((0.025, 0.06, 0.03))[None, None] * (1 + 0.9 * band[..., None] * np.array((1.0, 1.3, 0.9))[None, None])
    edge = np.clip((np.abs(u - 0.5) - 0.42) / 0.05, 0, 1)[..., None]
    col = col * (1 - edge) + edge * np.array((0.32, 0.36, 0.08))[None, None]
    return _img_cp('succulent leaf', col, 0.42, h=band * 0.2, bump=0.4, spec=0.45, tile=1.0)
  return mat_once('dc_snake', mk)

def m_glaze(name, rgb, rough=0.25):
  return mat_once('dc_gl_' + name, lambda: flat_mat('%s ceramic glaze' % name, rgb, rough=rough, spec=0.5))

def _pot(nm, R0, R1, H, mat, rim=0.012, soil_drop=0.03):
  """planter: tapered lathe, rolled rim, wall 8 mm, soil surface inside"""
  prof = [(0, 0), (R0, 0), (R0 + 0.004, 0.004), (R1, H - rim), (R1 + 0.004, H - rim * 0.5), (R1, H), (R1 - 0.008, H), (R1 - 0.009, H - 0.02), (R0 + (R1 - R0) * 0.9 - 0.008, H * 0.5), (R0 - 0.008, 0.012), (0, 0.012)]
  o = mesh_obj(ID + '_' + nm, bm_lathe(prof, 64), mat)
  rs = R1 - 0.009 - (R1 - R0) * soil_drop / H
  s = mesh_obj(ID + '_' + nm + '_soil', bm_lathe([(0, H - soil_drop + 0.004), (rs * 0.6, H - soil_drop + 0.006), (rs, H - soil_drop)], 48, rfun=lambda t, z, r: r * (1 + 0.01 * math.sin(7 * t))), m_soil(), uv=True)
  return [o, s], H - soil_drop

def _strap_leaf(base, ang, tilt, L, W, T, twist, seed):
  """leaf lofted along a gently curved spine: lens cross-section, tapering to a point"""
  g = random.Random(seed); bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); NJ, NK = 14, 8; rows = []
  for j in range(NJ + 1):
    f = j / NJ; w = W * (0.55 + 0.6 * math.sin(math.pi * min(1, f * 1.1)) ** 0.7) * (1 - f ** 3); th = T * (1 - 0.7 * f)
    spine = Vector((math.sin(tilt) * L * f + 0.08 * L * f * f * math.sin(tilt) , 0, L * f * math.cos(tilt * 0.6)))
    tw_ = twist * f; row = []
    for k in range(NK):
      a = 2 * math.pi * k / NK; x = math.cos(a) * w / 2; y = math.sin(a) * th / 2 + 0.25 * th * (math.cos(a) ** 2)   # V-ish channel
      p = Vector((x * math.cos(tw_) - y * math.sin(tw_), x * math.sin(tw_) + y * math.cos(tw_), 0))
      p = Vector((p.x, p.y + spine.x, spine.z))   # spine.x = how far the leaf has leaned out (local +y)
      row.append(bm.verts.new(p))
    rows.append(row)
  tip = bm.verts.new(Vector((0, math.sin(tilt) * L * 1.02 + 0.08 * L * math.sin(tilt), L * 1.02 * math.cos(tilt * 0.6))))
  for j in range(NJ):
    for k in range(NK):
      fc = bm.faces.new((rows[j][k], rows[j][(k + 1) % NK], rows[j + 1][(k + 1) % NK], rows[j + 1][k]))
      for l, (kk, jj) in zip(fc.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))): l[uvl].uv = (0.5 + 0.5 * math.cos(2 * math.pi * kk / NK), jj / NJ)
  for k in range(NK):
    fc = bm.faces.new((rows[-1][k], rows[-1][(k + 1) % NK], tip))
    for l in fc.loops: l[uvl].uv = (0.5, 1.0)
  fc = bm.faces.new(rows[0][::-1])
  R_ = Matrix.Rotation(ang, 4, 'Z'); bmesh.ops.transform(bm, matrix=Matrix.Translation(base) @ R_, verts=bm.verts[:])
  return bm

@room_recipe
def r_potted_plant():
  # floor plant: a clump of upright strap-leaved succulent (11 leaves, 0.45-0.75 m) in a 0.36 m matte stoneware
  # planter on a saucer. Watered weekly: 'water' use, soil holds the water.
  parts = []
  pot = m_glaze('stoneware charcoal matte', (0.10, 0.10, 0.095), rough=0.6)
  ps, zs = _pot('planter', 0.13, 0.18, 0.33, pot); parts += ps
  parts.append(mesh_obj(ID + '_saucer', bm_lathe([(0, 0), (0.16, 0), (0.175, 0.022), (0.168, 0.024), (0.15, 0.006), (0, 0.006)], 48), pot))
  for o in ps: o.location.z += 0.006
  zs += 0.006
  leaf = m_snake_leaf(); bm = bmesh.new()
  for i in range(11):
    a = 2.39996 * i + rnd.uniform(-0.2, 0.2); r = 0.015 + 0.06 * math.sqrt(i / 11)
    L = rnd.uniform(0.45, 0.75) * (1 - 0.25 * i / 11); tilt = 0.06 + 0.32 * i / 11 + rnd.uniform(-0.04, 0.04)
    bm_merge(bm, _strap_leaf(Vector((math.cos(a) * r, math.sin(a) * r, zs - 0.04)), a - math.pi / 2, tilt, L, rnd.uniform(0.05, 0.075), 0.008, rnd.uniform(-0.6, 0.6), i))
  parts.append(mesh_obj(ID + '_leaves', bm, leaf, uv=False))
  finish_static(parts)
  use_point('water', (0.4, -0.4, 0.0), 'water', soil=[0, 0, round(zs, 3)], litres=0.6, every_days=10)
  use_point('carry', (0.45, 0, 0.0), 'carry', grip=[0, 0, 0.3])
  META.update(era='VI', type='potted_plant', mass_kg=14, decor=True)

@room_recipe
def r_potted_plant_small():
  # table plant: broad glossy leaves on arching stalks from a terracotta pot (0.20 m) on a saucer.
  parts = []
  terra = mat_once('dc_terra2', lambda: flat_mat('terracotta clay pot', (0.42, 0.18, 0.09), rough=0.85, spec=0.3, bump=0.35))
  ps, zs = _pot('pot', 0.065, 0.095, 0.15, terra, rim=0.02, soil_drop=0.022); parts += ps
  parts.append(mesh_obj(ID + '_saucer', bm_lathe([(0, 0), (0.085, 0), (0.1, 0.016), (0.094, 0.018), (0.08, 0.005), (0, 0.005)], 48), terra))
  for o in ps: o.location.z += 0.005
  zs += 0.005
  lf = m_leaf(7, col=(0.03, 0.075, 0.025)); stem = mat_once('dc_stem', lambda: flat_mat('green plant stem', (0.06, 0.10, 0.03), rough=0.5))
  bl = bmesh.new(); bs = bmesh.new(); uvl = bl.loops.layers.uv.new()
  for i in range(9):
    a = 2.39996 * i; up = 0.10 + 0.08 * (i % 3) / 2; out = 0.04 + 0.05 * (i / 9)
    p0 = Vector((math.cos(a) * 0.01, math.sin(a) * 0.01, zs - 0.01)); p1 = Vector((math.cos(a) * out * 0.6, math.sin(a) * out * 0.6, zs + up * 0.8)); p2 = Vector((math.cos(a) * out, math.sin(a) * out, zs + up))
    bm_merge(bs, bm_tube([p0, p1, p2], 0.0028, 6))
    L = rnd.uniform(0.09, 0.13); W = L * 0.48; d = Vector((math.cos(a), math.sin(a), 0.35)).normalized(); side = Vector((-math.sin(a), math.cos(a), 0))
    NJ, NK = 10, 6; vs = []
    for j in range(NJ + 1):
      f = j / NJ; w = W * math.sin(math.pi * f) ** 0.8 * (1 - 0.3 * f); row = []
      for k in range(NK + 1):
        s_ = (k / NK - 0.5) * 2; c = p2 + d * (L * f) + Vector((0, 0, -0.35 * L * f * f)) + side * (s_ * w / 2) + Vector((0, 0, 0.012 * (1 - s_ * s_) * math.sin(math.pi * f)))
        row.append(bl.verts.new(c))
      vs.append(row)
    for j in range(NJ):
      for k in range(NK):
        fc = bl.faces.new((vs[j][k], vs[j][k + 1], vs[j + 1][k + 1], vs[j + 1][k]))
        for l, (kk, jj) in zip(fc.loops, ((k, j), (k + 1, j), (k + 1, j + 1), (k, j + 1))): l[uvl].uv = (kk / NK, jj / NJ)
  bl.normal_update(); bmesh.ops.solidify(bl, geom=bl.faces[:], thickness=0.0015)
  parts.append(mesh_obj(ID + '_leaves', bl, lf, uv=False)); parts.append(mesh_obj(ID + '_stems', bs, stem))
  finish_static(parts)
  use_point('water', (0.3, -0.3, 0.0), 'water', soil=[0, 0, round(zs, 3)], litres=0.15, every_days=5)
  use_point('carry', (0.3, 0, 0.0), 'carry', grip=[0, 0, 0.1])
  META.update(era='VI', type='potted_plant', mass_kg=2.2, decor=True)

@room_recipe
def r_vase_flowers():
  # stoneware bottle vase (0.16 m, 0.26 m tall) with five tulip-like cut flowers and two leaves; water inside.
  parts = []
  gl = m_glaze('celadon', (0.33, 0.42, 0.36), rough=0.18)
  prof = [(0, 0), (0.05, 0), (0.072, 0.03), (0.078, 0.10), (0.06, 0.18), (0.035, 0.225), (0.032, 0.25), (0.038, 0.26), (0.03, 0.262), (0.026, 0.24), (0.05, 0.17), (0.068, 0.10), (0.06, 0.02), (0.05, 0.012), (0, 0.012)]
  parts.append(mesh_obj(ID + '_vase', bm_lathe(prof, 64), gl))
  finish_static(parts)
  n = content('water', 'vase water', 'tool', ['fill', 'pour'], ROOT, (0, 0, 0.0125), holds='water', litres=0.5)
  mesh_obj(n.name + '_surface', bm_lathe([(0, 0), (0.045, 0), (0.062, 0.04), (0.066, 0.09), (0.056, 0.13), (0, 0.13)], 32), mat_once('dc_water', lambda: flat_mat('vase water liquid glass', (0.9, 0.95, 0.95), rough=0.02, transmission=1.0)), parent=n)
  st = mat_once('dc_stem', lambda: flat_mat('green plant stem', (0.06, 0.10, 0.03), rough=0.5))
  pet = mat_once('dc_petal', lambda: flat_mat('petal flower soft', (0.62, 0.10, 0.12), rough=0.55, spec=0.35))
  fl = content('flowers', 'cut tulips', 'tool', ['look', 'arrange', 'smell'], ROOT, (0, 0, 0.14))
  bs = bmesh.new(); bp = bmesh.new()
  for i in range(5):
    a = 2 * math.pi * i / 5 + 0.3; lean = 0.10 + 0.05 * (i % 2); top = Vector((math.cos(a) * 0.28 * lean * 2, math.sin(a) * 0.28 * lean * 2, 0.30 + 0.04 * (i % 3)))
    bm_merge(bs, bm_tube([Vector((math.cos(a) * 0.006, math.sin(a) * 0.006, 0.0)), Vector((top.x * 0.4, top.y * 0.4, 0.13)), top], 0.0028, 6))
    cup = bm_lathe([(0, 0), (0.012, 0.004), (0.02, 0.02), (0.021, 0.04), (0.016, 0.055), (0.013, 0.056), (0.017, 0.04), (0.016, 0.02), (0.009, 0.007), (0, 0.006)], 6, rfun=lambda t, z, r: r * (1 + 0.12 * math.cos(3 * t) * min(1, z / 0.03)))
    bmesh.ops.translate(cup, vec=top - Vector((0, 0, 0.004)), verts=cup.verts); bm_merge(bp, cup)
  for i in range(2):   # two long leaves curling out of the neck
    a = 2.0 + 2.6 * i; bm_merge(bs, _strap_leaf(Vector((math.cos(a) * 0.012, math.sin(a) * 0.012, 0.0)), a - math.pi / 2, 0.55, 0.22, 0.03, 0.0025, 0.4, 40 + i))
  mesh_obj(fl.name + '_stems', bs, st, parent=fl); mesh_obj(fl.name + '_blooms', bp, pet, parent=fl)
  use_point('water', (0.3, -0.3, 0.0), 'water', fill=[0, 0, 0.14], litres=0.5, every_days=3)
  META.update(era='VI', type='vase', mass_kg=1.4, decor=True)

def _book(nm_, parent, loc, rot, w, d, t, cov, pages):
  n = content(nm_, 'hardback book', 'tool', ['hold', 'read'], parent, loc, rot)
  bt = 0.0025
  mesh_obj(n.name + '_pages', bm_box(w - 0.006, d - 0.004, t - 2 * bt, (0.003, 0, t / 2), bevel=0.0008), pages, parent=n)
  for z_ in (bt / 2, t - bt / 2): mesh_obj(n.name + '_board%d' % (z_ > t / 2), bm_box(w, d, bt, (0, 0, z_), bevel=0.0008), cov, parent=n)
  mesh_obj(n.name + '_spine', bm_box(bt * 1.4, d, t, (-w / 2 + bt * 0.7, 0, t / 2), bevel=0.0015), cov, parent=n)
  return n

def _book_worn(nm_, k, parent, loc, rot, w, d, t, pages):
  # 16 Dec (owner review, book stack PRE-LAUNCH redo: "add spine titles, wear and uneven pages"): height w along x, spine
  # on the -y side (facing the camera: real stack photos show the spines), printed title spine (labels.py book_textures,
  # original titles), cloth boards rubbed at edges and corners and slightly warped, a rounded spine, and a page block whose
  # fore-edge swells and whose head/tail are uneven, with page-edge lines.
  n = content(nm_, 'hardback book', 'tool', ['hold', 'read'], parent, loc, rot)
  bt = 0.0025; sp = 0.004; rr = random.Random(500 + k)
  cov = mat_once('dc_bcov%d' % k, lambda: label_mat('book cloth cover %d' % k, 'book_cover_%d' % k, rough=0.7, spec=0.3))
  spn = mat_once('dc_bspn%d' % k, lambda: label_mat('book cloth spine %d gilt print' % k, 'book_spine_%d' % k, rough=0.6, spec=0.35))
  def _side_uv(bm, su, sv, outer=False):   # faces not facing the main axis: planar per normal at the same texel scale (else uvstretch/collapse)
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
      nx, ny, nz = (abs(c_) for c_ in f.normal)
      if outer and f.normal.y < -0.5: continue
      if not outer and nz > 0.7: continue
      for l in f.loops:
        c = l.vert.co
        if nx >= max(ny, nz): l[uvl].uv = (c.y / su + 0.5, c.z / sv + 0.5)
        elif ny >= nz: l[uvl].uv = (c.x / su + 0.5, c.z / sv + 0.5)
        else: l[uvl].uv = (c.x / su + 0.5, c.y / sv + 0.5)
  def keep_uv(bm, pick, uvf):
    uvl = bm.loops.layers.uv.verify(); kl = bm.faces.layers.int.get('uvkeep') or bm.faces.layers.int.new('uvkeep'); bm.normal_update()
    for f in bm.faces:
      if pick(f):
        f[kl] = 1
        for l in f.loops: l[uvl].uv = uvf(l.vert.co)
  for top in (0, 1):   # boards: rubbed corners come from the texture; warp: corners lift away from the block
    z_ = t - bt / 2 if top else bt / 2
    b = bm_round_box(w, d - sp * 0.5, bt, (0, sp * 0.25, z_), r=0.0011, n=6)
    for v in b.verts: v.co.z += (1 if top else -1) * 0.0012 * (abs(v.co.x) / (w / 2)) ** 3 * (max(0.0, v.co.y) / (d / 2)) ** 2
    keep_uv(b, lambda f: True, lambda c, f=None: (c.x / w + 0.5, (c.y - sp * 0.25) / d + 0.5))
    _side_uv(b, w, d)
    mesh_obj(n.name + '_board%d' % top, b, cov, parent=n)
  s_ = bm_round_box(w + 0.001, sp, t, (0, -d / 2 + sp / 2, t / 2), r=0.0016, n=8)   # rounded spine, bowed out
  for v in s_.verts:
    if v.co.y < -d / 2 + sp / 2: v.co.y -= 0.0022 * math.sin(math.pi * min(1, max(0, v.co.z / t)))
  keep_uv(s_, lambda f: True, lambda c: (c.x / (w + 0.001) + 0.5, min(1, max(0, c.z / t))))
  _side_uv(s_, w, t, outer=True)
  mesh_obj(n.name + '_spine', s_, spn, parent=n)
  pb = bm_round_box(w - 0.006, d - sp - 0.004, t - 2 * bt, (0, sp / 2 + 0.0005, t / 2), r=0.0012, n=10)
  ph = rr.uniform(0, 6)
  for v in pb.verts:
    zf = min(1, max(0, (v.co.z - bt) / (t - 2 * bt)))
    if v.co.y > 0.02: v.co.y += 0.0016 * math.sin(math.pi * zf) * (v.co.y / (d / 2))   # fore-edge swells
    if abs(v.co.x) > w / 2 - 0.02: v.co.x += math.copysign(0.0006, v.co.x) * math.sin(zf * 23 + ph) * (abs(v.co.x) / (w / 2)) ** 4   # uneven head/tail
  mesh_obj(n.name + '_pages', pb, pages, parent=n)
  return n

def _page_edges():
  # page-edge lines: rows of paper, each a slightly different cream, some darker gaps; V = height (tile 0.03 m)
  g = np.random.default_rng(31); H, W = 1024, 64
  row = np.repeat(g.normal(0, 1, H // 2), 2)[:, None]; base = np.array([0.60, 0.56, 0.47], np.float32)   # sRGB pixel values (image_mat images are sRGB): cream paper ~0.26 linear, under glb_audit's 0.3
  a = base[None, None] * (1 + 0.06 * row[..., None] - 0.18 * (g.random((H, 1)) < 0.06)[..., None]) * (1 + 0.02 * g.normal(0, 1, (H, W)))[..., None]
  m = image_mat('book paper pages edge', np.dstack([np.clip(a, 0, 1), np.ones((H, W))]).astype(np.float32), rough=0.85, spec=0.3); m['tile'] = 0.03
  return m

@room_recipe
def r_book_stack():
  # a stack of four hardbacks lying flat, slightly askew, the top one a small pocket book. Read them.
  pal = [(0.20, 0.04, 0.035), (0.04, 0.08, 0.17), (0.06, 0.13, 0.07), (0.30, 0.23, 0.13), (0.10, 0.10, 0.11), (0.55, 0.50, 0.38)]
  pages = mat_once('dc_pages', lambda: flat_mat('book paper pages', (0.68, 0.64, 0.55), rough=0.8, spec=0.3, bump=0.2))
  z = 0.0; base = empty(ID + '_stackbase', (0, 0, 0), ROOT, None)
  dims = [(0.24, 0.17, 0.034), (0.22, 0.155, 0.028), (0.205, 0.14, 0.03), (0.15, 0.105, 0.018)]
  if os.environ.get('BOOK_WORN', '1') == '1':   # 16 Dec: real stack photos (eye-checked refs) show 6-12 books, mixed sizes, spines out
    dims = [(0.25, 0.18, 0.036), (0.24, 0.165, 0.026), (0.235, 0.16, 0.031), (0.22, 0.152, 0.022), (0.215, 0.15, 0.033), (0.20, 0.138, 0.024), (0.19, 0.13, 0.028), (0.165, 0.112, 0.02)]
  for k, (w, d, t) in enumerate(dims):
    if os.environ.get('BOOK_WORN', '1') == '1':
      pg = mat_once('dc_pages_edge', _page_edges)
      _book_worn('book%d' % k, k, ROOT, (rnd.uniform(-0.006, 0.006), rnd.uniform(-0.005, 0.005), z), (0, 0, rnd.uniform(-0.05, 0.05) + math.pi * (k in (2, 5) and os.environ.get('BOOK_ALT', '1') == '1')), w, d, t, pg); z += t; continue   # book 1 turned: real stacks mix spines and page edges
    c = pal[(k * 2 + SEED) % len(pal)]; cov = mat_once('dc_cov%d' % k, lambda c=c, k=k: flat_mat('book cloth cover %d%s' % (k, ' linen' if c[0] > 0.5 else ''), c, rough=0.6, spec=0.35))
    _book('book%d' % k, ROOT, (rnd.uniform(-0.006, 0.006), rnd.uniform(-0.005, 0.005), z), (0, 0, rnd.uniform(-0.05, 0.05)), w, d, t, cov, pages); z += t
  bpy.data.objects.remove(base)
  use_point('read', (0, -0.6, 0.0), 'read', pick='top')
  META.update(era='VI', type='book_stack', mass_kg=4.6 if os.environ.get('BOOK_WORN', '1') == '1' else 2.8, decor=True)

@room_recipe
def r_fruit_bowl():
  # turned wooden bowl (0.28 m) with apples and oranges to eat.
  parts = []
  wood = scan_mat('turned bowl wood', 'oak_veneer_01', '1k', rough_min=0.5, spec=0.3, sat=0.8, target=(0.30, 0.19, 0.10))
  prof = [(0, 0), (0.06, 0), (0.065, 0.006), (0.13, 0.055), (0.14, 0.085), (0.135, 0.09), (0.125, 0.085), (0.115, 0.06), (0.10, 0.025), (0, 0.018)]
  parts.append(mesh_obj(ID + '_bowl', bm_lathe(prof, 64), wood, grain=1))
  finish_static(parts)
  for k, (kind_, r, a) in enumerate((('apple', 0.052, 0.3), ('orange', 0.055, 1.9), ('apple', 0.05, 3.4), ('orange', 0.052, 4.9))):
    c_fruit('fruit%d' % k, kind_, ROOT, (math.cos(a) * r, math.sin(a) * r, 0.018 + 0.0035 * (r > 0.051)))
  use_point('take', (0, -0.5, 0.0), 'take', from_='bowl')
  META.update(era='VI', type='fruit_bowl', mass_kg=1.6, decor=True)

@room_recipe
def r_cushion():
  # square scatter cushion 0.45 m, plump with pinched corners and a piped seam, woven cotton-linen cover.
  cov = scan_mat('cushion cover linen', 'rough_linen', '1k', rough_min=0.8, sat=0.7, target=(0.36, 0.30, 0.22))
  c = bm_round_box(0.44, 0.44, 0.16, (0, 0, 0), r=0.05, n=10)   # lies flat (stands on its own); room kits lean it on a sofa back
  for v in c.verts:
    ax_, az_ = min(1, abs(v.co.x) / 0.22), min(1, abs(v.co.y) / 0.22)
    v.co.z *= (1 - 0.6 * ax_ ** 2 * az_ ** 2)
    v.co += 0.002 * Vector((noise.noise(v.co * 18), noise.noise(v.co * 18 + Vector((3, 0, 0))), noise.noise(v.co * 18 + Vector((0, 7, 0)))))
  zmin = min(v.co.z for v in c.verts)
  for v in c.verts: v.co.z -= zmin
  parts = [mesh_obj(ID + '_pad', c, cov)]
  zm = -zmin   # piped seam round the middle edge
  pts = [Vector((0.212 * max(-1, min(1, 1.4 * math.cos(t))), 0.212 * max(-1, min(1, 1.4 * math.sin(t))), zm)) for t in np.linspace(0, 2 * math.pi, 41)]
  parts.append(mesh_obj(ID + '_piping', bm_tube(pts, 0.004, 6, caps=False), cov))
  finish_static(parts)
  use_point('rest', (0, -0.5, 0.0), 'rest', lean=True); use_point('hold', (0, -0.4, 0.0), 'hold', grip=[0, 0, 0.08])
  META.update(era='VI', type='cushion', mass_kg=0.6, decor=True, rests_on='seat')

@room_recipe
def r_throw_blanket():
  # knitted wool throw folded in three (0.50 x 0.36), the folds rounded, fringe at one end. Unfold to cover up.
  kn = scan_mat('throw knit wool', 'knitted_fleece', '1k', rough_min=0.85, sat=0.7, target=(0.50, 0.42, 0.34))
  bm = bmesh.new(); t = 0.018
  for k in range(3):
    b = bm_round_box(0.50 - 0.004 * k, 0.36 - 0.004 * k, t, (0.002 * k, 0, t / 2 + k * (t - 0.002)), r=0.008, n=6)
    for v in b.verts: v.co.z += 0.0015 * noise.noise(v.co * 25 + Vector((k, 0, 0))); v.co.x += 0.004 * math.sin(v.co.y * 12 + k)
    bm_merge(bm, b)
  parts = [mesh_obj(ID + '_folds', bm, kn)]
  fr = bmesh.new()
  for i in range(16): bm_merge(fr, bm_tube([Vector((0.25, -0.17 + i * 0.0227, 0.003)), Vector((0.29, -0.17 + i * 0.0227 + 0.004 * math.sin(i), 0.003))], 0.0025, 5))
  parts.append(mesh_obj(ID + '_fringe', fr, kn))
  finish_static(parts)
  use_point('cover', (0, -0.5, 0.0), 'cover', unfolded=[1.5, 1.2]); use_point('hold', (0, -0.4, 0.0), 'hold', grip=[0, 0, 0.05])
  META.update(era='VI', type='throw_blanket', mass_kg=1.1, decor=True)

def _wall_dial_img(n=512):
  yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1; rr = np.sqrt(xx * xx + yy * yy); a = np.arctan2(yy, xx)
  col = np.ones((n, n, 3), np.float32) * np.array((0.84, 0.83, 0.80), np.float32)   # off-white printed dial
  mins = (rr > 0.86) & (rr < 0.93) & (np.abs(((a / (2 * np.pi) * 60) + 0.5) % 1 - 0.5) < 0.05)
  hours = (rr > 0.74) & (rr < 0.93) & (np.abs(((a / (2 * np.pi) * 12) + 0.5) % 1 - 0.5) < 0.022)
  col[mins | hours] = (0.06, 0.06, 0.06)
  col *= (1 + 0.02 * np.random.default_rng(6).normal(0, 1, (n, n)))[..., None]
  return np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)])

@room_recipe
def r_wall_clock():
  # round wall clock 0.32 m: turned oak bezel, printed ivory dial, three hands that move, a battery movement behind.
  # Hangs like wall_picture: back = plane y=0 (the wall), the root is the hook.
  parts = []
  # 13 Dec (buildings bld30: read as a dark porthole in the e4 kitchen): light beech bezel, plain white dial without
  # the longcase's painted corners, and no cover glass (its reflection of the room read as a dark hole)
  oak = scan_mat('clock bezel beech', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35, target=(0.50, 0.38, 0.25))
  zc = -0.03 - 0.16
  bz = bm_lathe([(0, 0), (0.16, 0), (0.162, 0.012), (0.155, 0.04), (0.14, 0.045), (0.138, 0.038), (0.0, 0.038)], 64)
  for v in bz.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y + zc))
  parts.append(mesh_obj(ID + '_bezel', bz, oak, grain=0))
  dial = bmesh.new(); ring = [dial.verts.new((0.138 * math.cos(2 * math.pi * k / 64), -0.0385, zc + 0.138 * math.sin(2 * math.pi * k / 64))) for k in range(64)]
  f = dial.faces.new(ring[::-1]); uvl = dial.loops.layers.uv.verify()
  for l in f.loops: l[uvl].uv = (0.5 + l.vert.co.x / 0.276, 0.5 + (l.vert.co.z - zc) / 0.276)
  dm = mat_once('wdial', lambda: image_mat('painted clock dial print', _wall_dial_img(), 0.55, spec=0.4)); dm['tile'] = 0.276
  parts.append(mesh_obj(ID + '_dial', dial, dm, uv=False))
  finish_static(parts)
  blk = mat_once('dc_hand', lambda: flat_mat('clock hand black paint', (0.02, 0.02, 0.02), rough=0.4))
  for nm_, L_, w_, dy, ang in (('hour', 0.07, 0.007, -0.0395, 300), ('minute', 0.11, 0.005, -0.0400, 50), ('second', 0.12, 0.0015, -0.0405, 160)):
    h = empty(ID + '_hand_' + nm_, (0, dy, zc), ROOT, {'use': 'time', 'joint': 'hinge', 'axis': [0, -1, 0], 'hand': nm_})
    mesh_obj(h.name + '_m', bm_box(w_, 0.0006, L_, (0, 0, L_ / 2 - 0.015)), blk, parent=h); h.rotation_euler = (0, math.radians(ang), 0)
  n = content('battery', 'AA battery in the movement', 'tool', ['replace', 'power'], ROOT, (0, -0.012, zc - 0.002))
  mesh_obj(n.name + '_cell', bm_box(0.05, 0.014, 0.014, (0, 0, 0.007), bevel=0.003), flat_mat('battery cell plastic', (0.05, 0.05, 0.05), rough=0.4), parent=n)
  mesh_obj(ID + '_movement', bm_box(0.056, 0.016, 0.056, (0, -0.012, zc - 0.03), bevel=0.002), flat_mat('movement case plastic', (0.04, 0.04, 0.04), rough=0.5), parent=ROOT)
  use_point('read', (0, -1.5, zc), 'read', look_at=[0, -0.04, zc]); use_point('set', (0, -0.5, zc), 'set', target=ID + '_hand_minute')
  META.update(era='VI', type='wall_clock', mass_kg=0.9, decor=True, front=[0, -1], mount='wall', hang_h=1.9 - zc, wall_plane_y=0.0)

#   batch 2 (kitchen and more): dish_rack, storage_jars, chopping_board, tea_towel, magazine_pile, table_runner

@room_recipe
def r_dish_rack():
  # stainless wire dish drainer (0.46 x 0.32) on a drip tray: plates standing in the tines, two bowls, a mug, a
  # cutlery cup. Washed things dry here; take them out to use.
  parts = []
  st = flat_mat('drainer stainless steel metal', (0.72, 0.72, 0.72), rough=0.3, metal=1.0)
  tray = flat_mat('drip tray grey plastic', (0.20, 0.21, 0.21), rough=0.45, spec=0.4)
  tb = bm_round_box(0.46, 0.32, 0.018, (0, 0, 0.009), r=0.008, n=6); parts.append(mesh_obj(ID + '_tray', tb, tray))
  W2, D2, H2, z0 = 0.44, 0.30, 0.13, 0.026; wire = bmesh.new()
  for z in (z0, z0 + 0.06, z0 + H2):   # rectangular wire hoops
    pts = [Vector((x, y, z)) for x, y in ((-W2 / 2, -D2 / 2), (W2 / 2, -D2 / 2), (W2 / 2, D2 / 2), (-W2 / 2, D2 / 2), (-W2 / 2, -D2 / 2))]
    bm_merge(wire, bm_tube(pts, 0.0022, 6, caps=False))
  for x in np.linspace(-W2 / 2 + 0.02, W2 / 2 - 0.02, 9): bm_merge(wire, bm_tube([Vector((x, -D2 / 2, z0)), Vector((x, D2 / 2, z0))], 0.0022, 6))   # floor rods
  for k in range(7):   # plate tines: pairs of upright loops along the back half
    y = -0.02 + k * 0.022
    for x in (-0.16, -0.06): bm_merge(wire, bm_tube([Vector((x, y, z0)), Vector((x, y, z0 + 0.09)), Vector((x + 0.02, y, z0 + 0.09)), Vector((x + 0.02, y, z0))], 0.0018, 6, caps=False))
  for sx in (-1, 1):
    for sy in (-1, 1): bm_merge(wire, bm_tube([Vector((sx * W2 / 2, sy * D2 / 2, 0.018)), Vector((sx * W2 / 2, sy * D2 / 2, z0 + H2))], 0.0025, 6))   # corner posts stand on the tray
  parts.append(mesh_obj(ID + '_wire', wire, st))
  cup = bm_lathe([(0, 0), (0.035, 0), (0.038, 0.11), (0.035, 0.11), (0.032, 0.004), (0, 0.004)], 32)
  parts.append(mesh_obj(ID + '_cutlery_cup', cup, st)); parts[-1].location = (0.15, 0.08, z0 + 0.0022)
  finish_static(parts)
  for k in range(4):   # plates on edge between the tines, leaning a little
    y = -0.009 + k * 0.044; n = content('plate%d' % k, 'washed dinner plate', 'tool', ['hold', 'place', 'eat'], ROOT, (-0.10, y, z0 + 0.0022 + 0.135), (math.radians(90 - 6), 0, 0), support='wire')
    pl = bm_lathe([(0, 0.0), (0.08, 0.0), (0.085, 0.006), (0.1, 0.008), (0.135, 0.02), (0.133, 0.022), (0.098, 0.011), (0.08, 0.009), (0, 0.009)], 64)
    mesh_obj(n.name + '_plate', pl, mat_once('ceramic', m_ceramic), parent=n)
  n = content('mug', 'washed mug, upside down', 'tool', ['hold', 'drink_from'], ROOT, (0.07, -0.08, z0 + 0.0022), support='wire')
  mg = bm_lathe([(0, 0.0), (0.04, 0.0), (0.042, 0.095), (0.037, 0.095), (0.035, 0.006), (0, 0.006)], 40)
  for v in mg.verts: v.co.z = 0.095 - v.co.z   # upside down
  mesh_obj(n.name + '_body', mg, m_glaze('stone blue', (0.10, 0.16, 0.24), rough=0.3), parent=n)
  n = content('cutlery', 'forks, knives and spoons', 'tool', ['hold', 'cut', 'eat'], ROOT, (0.15, 0.08, z0 + 0.0062))
  cs = mat_once('cutlery', lambda: flat_mat('cutlery steel metal', (0.8, 0.8, 0.8), rough=0.25, metal=1.0)); cb = bmesh.new()
  for k in range(6):
    a = 2 * math.pi * k / 6; bm_merge(cb, bm_box(0.012, 0.003, 0.19, (math.cos(a) * 0.015, math.sin(a) * 0.015, 0.095), bevel=0.001))
  mesh_obj(n.name + '_set', cb, cs, parent=n)
  use_point('take', (0, -0.5, 0.0), 'take', from_='rack'); use_point('place', (0, 0, z0 + H2), 'place', what='washed dishes')
  META.update(era='VI', type='dish_rack', mass_kg=2.5, decor=True)

@room_recipe
def r_storage_jars():
  # three pantry jars in a row (rice, red lentils, almonds) with beech lids: open, scoop, pour.
  for k, (kind_, r, h) in enumerate((('rice', 0.05, 0.18), ('lentils', 0.045, 0.15), ('almonds', 0.04, 0.12))):
    c_store_jar('jar%d' % k, kind_, ROOT, (-0.105 + k * 0.1, 0, 0), fill=0.72 - 0.08 * k, r=r, h=h)
  use_point('take', (0, -0.5, 0.0), 'take', from_='jars')
  META.update(era='VI', type='storage_jars', mass_kg=2.4, decor=True)

@room_recipe
def r_chopping_board():
  # end-worn beech chopping board (0.42 x 0.26 x 0.022) with a juice groove, a cook's knife and half an onion's worth of
  # chopped pieces pushed to one side.
  parts = []
  wood = scan_mat('chopping board beech', 'fine_grained_wood', '1k', rough_min=0.6, sat=0.8, target=(0.52, 0.38, 0.24))
  b = bm_round_box(0.42, 0.26, 0.022, (0, 0, 0.011), r=0.006, n=12)
  for v in b.verts:   # knife-worn dip in the middle
    if v.co.z > 0.018: v.co.z -= 0.0012 * max(0, 1 - (v.co.x / 0.15) ** 2) * max(0, 1 - (v.co.y / 0.09) ** 2)
  parts.append(mesh_obj(ID + '_board', b, wood, grain=0))
  finish_static(parts)
  n = content('knife', "cook's knife", 'tool', ['hold', 'cut'], ROOT, (0.02, -0.07, 0.022), (0, 0, 0.12))
  steel = mat_once('cutlery', lambda: flat_mat('cutlery steel metal', (0.8, 0.8, 0.8), rough=0.25, metal=1.0))
  bl = bmesh.new(); vs = [bl.verts.new((x, y, 0.0)) for x, y in ((-0.11, 0.0), (0.07, 0.0), (0.09, 0.006), (0.07, 0.042), (-0.11, 0.04))]; f = bl.faces.new(vs)
  r_ = bmesh.ops.extrude_face_region(bl, geom=[f]); bmesh.ops.translate(bl, vec=(0, 0, 0.0022), verts=[e for e in r_['geom'] if isinstance(e, bmesh.types.BMVert)]); bmesh.ops.recalc_face_normals(bl, faces=bl.faces[:])
  mesh_obj(n.name + '_blade', bl, steel, parent=n)
  mesh_obj(n.name + '_handle', bm_round_box(0.12, 0.024, 0.018, (-0.17, 0.02, 0.009), r=0.006, n=4), mat_once('dc_hdl', lambda: flat_mat('knife handle dark wood', (0.07, 0.045, 0.03), rough=0.45)), parent=n)
  n = content('onion', 'chopped onion', 'food', ['cut', 'cook', 'eat'], ROOT, (0.12, 0.05, 0.022))
  on = flat_mat('onion flesh food', (0.26, 0.24, 0.17), rough=0.5, spec=0.4); ob = bmesh.new(); g = random.Random(5)
  for i in range(14):
    x, y = g.uniform(-0.04, 0.04), g.uniform(-0.03, 0.03); s_ = g.uniform(0.006, 0.011)
    bm_merge(ob, bm_round_box(s_, s_ * 0.8, 0.005, (x, y, 0.0025), r=0.0015, n=2))
  mesh_obj(n.name + '_pieces', ob, on, parent=n)
  use_point('cut', (0, -0.45, 0.0), 'cut', surface=[0.38, 0.22]); use_point('hold', (0.22, 0, 0.0), 'hold', grip=[0.2, 0, 0.011])
  META.update(era='VI', type='chopping_board', mass_kg=1.3, decor=True)

@room_recipe
def r_tea_towel():
  # cotton tea towel over a turned-wood wall peg (hook point = root, back on the wall plane y=0): the long half falls
  # behind against the wall, the short half hangs in front of the peg.
  parts = []
  oak = scan_mat('hook oak', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35, target=(0.34, 0.22, 0.12))
  # 15 Dec (buildings e5 kitchen: a towel on a small peg read as floating on bare plaster): an oak backboard as wide
  # as a towel rail, two turned brackets and a round rail the towel folds over; the rail ends show past the towel.
  parts.append(mesh_obj(ID + '_plate', bm_round_box(0.38, 0.012, 0.06, (0, -0.006, -0.035), r=0.004, n=4), oak, grain=0))
  for sx in (-1, 1):
    br = bm_lathe([(0, 0), (0.009, 0), (0.008, 0.012), (0.006, 0.018), (0.006, 0.024), (0, 0.024)], 16)
    for v in br.verts: v.co = Vector((sx * 0.165 + v.co.x, -0.012 - v.co.z, -0.035 + v.co.y))
    parts.append(mesh_obj(ID + '_bracket%d' % sx, br, oak, grain=1))
  parts.append(mesh_obj(ID + '_rail', bm_tube([Vector((-0.175, -0.034, -0.035)), Vector((0.175, -0.034, -0.035))], 0.0085, 16), oak, grain=1))
  finish_static(parts)
  n = content('towel', 'cotton tea towel', 'tool', ['dry', 'wipe', 'hold'], ROOT, (0, 0, 0), hangs=True)
  cl = mat_once('dc_teatowel', lambda: _img_cp('tea towel cotton linen', _check_img(), 0.85, h=None, spec=0.3, tile=0.44))
  path = [(-0.0025, -0.42), (-0.0025, -0.30), (-0.0025, -0.18), (-0.003, -0.12), (-0.010, -0.09), (-0.0135, -0.06), (-0.0135, -0.035), (-0.016, -0.0275), (-0.024, -0.0255), (-0.034, -0.0255), (-0.044, -0.0275), (-0.0495, -0.035), (-0.0505, -0.07), (-0.0505, -0.12), (-0.052, -0.165)]
  L_ = [0.0]
  for i in range(1, len(path)): L_.append(L_[-1] + math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1]))
  t = bmesh.new(); uvl = t.loops.layers.uv.new(); xs = np.linspace(-0.11, 0.11, 11); rows = []
  for j, (y, z) in enumerate(path):
    dz = 0.003 * math.sin(j * 1.3) * (z < -0.12)
    rows.append([t.verts.new((x, y - 0.0015 * (1 + math.sin(x * 40 + j)) * (z < -0.13 and y < -0.04), z + dz * math.cos(x * 20))) for x in xs])
  for j in range(len(path) - 1):
    for i in range(len(xs) - 1):
      fc = t.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
      for l, (ii, jj) in zip(fc.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))): l[uvl].uv = (ii / (len(xs) - 1), L_[jj] / L_[-1])
  t.normal_update(); bmesh.ops.solidify(t, geom=t.faces[:], thickness=0.0025)
  mesh_obj(n.name + '_cloth', t, cl, parent=n, uv=False)
  use_point('take', (0, -0.5, -0.2), 'take', from_='hook')
  META.update(era='VI', type='tea_towel', mass_kg=0.12, decor=True, front=[0, -1], mount='wall', hang_h=1.35, wall_plane_y=0.0)

def _check_img(n=256):
  """woven check: cream ground, two faded red stripes each way (original pattern)"""
  y, x = np.mgrid[0:n, 0:n] / n; col = np.ones((n, n, 3), np.float32) * np.array((0.70, 0.66, 0.56), np.float32)
  st = lambda u: ((np.abs(u - 0.18) < 0.035) | (np.abs(u - 0.26) < 0.012) | (np.abs(u - 0.82) < 0.035) | (np.abs(u - 0.74) < 0.012)).astype(np.float32)
  s = np.clip(st(x) + st(y), 0, 1)[..., None]; col = col * (1 - 0.75 * s) + s * 0.75 * np.array((0.34, 0.06, 0.05), np.float32)
  weave = 0.04 * np.sin(x * n * 1.6)[..., None] * np.sin(y * n * 1.6)[..., None]
  return np.clip(col * (1 + weave), 0, 1)

def _cover_img(seed, n=256):
  """an original magazine cover: block colour ground, a masthead bar, an abstract photo panel, coverline bars"""
  g = np.random.default_rng(seed); y, x = np.mgrid[0:n, 0:n] / n
  base = np.array(g.choice([(0.60, 0.55, 0.45), (0.10, 0.20, 0.30), (0.55, 0.10, 0.08), (0.80, 0.78, 0.72)]), np.float32)
  col = np.ones((n, n, 3), np.float32) * base
  photo = (x > 0.08) & (x < 0.92) & (y > 0.30) & (y < 0.88)
  hz = 0.58 + 0.06 * np.sin(x * 7 + seed)   # a muted photo: sky over hills, grain from fbm (no rainbow gradients)
  gg = np.random.default_rng(seed + 1); fb = _fbm(n, gg, ks=(4, 12, 36))[..., None]
  sky = np.array((0.42, 0.52, 0.62)) * (0.8 + 0.4 * (1 - y[..., None])) ; land = np.array((0.16, 0.20, 0.10)) * (1 + 0.6 * fb)
  pc = np.where((y < hz)[..., None], sky * (1 + 0.1 * fb), land)
  col[photo] = pc[photo]
  col[(y > 0.06) & (y < 0.18) & (x > 0.08) & (x < 0.92)] = (0.95, 0.94, 0.90) if base.mean() < 0.5 else (0.08, 0.08, 0.08)
  for k in range(3): col[(y > 0.205 + 0.03 * k) & (y < 0.22 + 0.03 * k) & (x > 0.08) & (x < 0.5 + 0.12 * k)] = (0.9, 0.9, 0.85)
  return np.clip(col, 0, 1).astype(np.float32)

@room_recipe
def r_magazine_pile():
  # four magazines in a loose pile (0.30 x 0.23), original covers (no titles, no brands). Pick one up and read it.
  pages = mat_once('dc_mpages', lambda: flat_mat('magazine paper pages gloss print', (0.70, 0.68, 0.62), rough=0.4, spec=0.4))
  z = 0.0
  for k in range(4):
    n = content('mag%d' % k, 'magazine', 'tool', ['hold', 'read'], ROOT, (0.004 * math.sin(k * 2.1), 0.003 * math.cos(k * 1.7), z), (0, 0, 0.05 * math.sin(k * 2.7)))
    t = 0.006 if k % 2 == 0 else 0.004
    cv = image_mat('magazine cover gloss print %d' % k, _rgba(_cover_img(SEED * 10 + k)), 0.35, spec=0.4); cv['tile'] = 1.0
    top = bmesh.new(); vs = [top.verts.new((x, y, t)) for x, y in ((-0.105, -0.14), (0.105, -0.14), (0.105, 0.14), (-0.105, 0.14))]; f = top.faces.new(vs); uvl = top.loops.layers.uv.verify()
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.21 + 0.5, l.vert.co.y / 0.28 + 0.5)
    mesh_obj(n.name + '_cover', top, cv, parent=n, uv=False)
    blk = bm_box(0.21, 0.28, t - 0.0012, (0, 0, (t - 0.0012) / 2)); fb = next(f for f in blk.faces if f.normal.z < -0.99)
    bmesh.ops.subdivide_edges(blk, edges=fb.edges[:], cuts=6, use_grid_fill=True)   # grid underside only: rest rays start from the bottom, not the thin sides
    mesh_obj(n.name + '_block', blk, pages, parent=n)
    z += t
  use_point('read', (0, -0.6, 0.0), 'read', pick='top')
  META.update(era='VI', type='magazine_pile', mass_kg=1.2, decor=True)

@room_recipe
def r_table_runner():
  # woven linen table runner 1.40 x 0.35, hemmed, lies flat down the middle of a table (3 mm with soft creases).
  ln = scan_mat('table runner linen', 'rough_linen', '1k', rough_min=0.85, sat=0.7, target=(0.48, 0.44, 0.36))
  b = bm_round_box(1.40, 0.35, 0.003, (0, 0, 0.0015), r=0.0012, n=16)
  for v in b.verts:
    if v.co.z > 0.0015: v.co.z += 0.0008 * (1 + math.sin(v.co.x * 9.0)) * (abs(math.sin(v.co.x * 2.3)) > 0.97)
  parts = [mesh_obj(ID + '_cloth', b, ln)]
  finish_static(parts)
  use_point('place', (0, 0, 0.003), 'place', surface=[1.36, 0.31]); use_point('fold', (0, -0.5, 0.0), 'fold')
  META.update(era='VI', type='table_runner', mass_kg=0.25, decor=True)

#   batch 3 (eras II-IV): clay_store_pot, woven_basket, herb_bunch, clay_jug

def m_clay():
  return mat_once('dc_clay', lambda: scan_mat('fired clay pot', os.environ.get('CLAY', 'clay_plaster'), '1k', rough_min=0.75, sat=0.6, target=(0.30, 0.18, 0.115)))   # weathered unglazed clay (0.38 red read as new terracotta under hut light)

@room_recipe
def r_clay_store_pot():
  # era II-IV storage pot of fired clay (0.32 dia x 0.42), a flat clay lid with a knob that lifts off, two thirds full of
  # barley; a finger-incised band round the shoulder.
  parts = []
  pr = [(0, 0), (0.09, 0), (0.14, 0.06), (0.16, 0.20), (0.15, 0.32), (0.115, 0.38), (0.105, 0.40), (0.112, 0.415), (0.105, 0.42), (0.094, 0.42), (0.09, 0.40), (0.10, 0.38), (0.136, 0.32), (0.146, 0.20), (0.126, 0.065), (0.08, 0.016), (0, 0.016)]
  def rf(t, z, r):   # hand-built wobble + incised band at the shoulder
    return r * (1 + 0.01 * math.sin(3 * t + 9 * z) + 0.006 * math.sin(7 * t)) - (0.0025 if abs(z - 0.30) < 0.012 and r > 0.13 and (int(t * 40 / 6.283) % 2 == 0) else 0.0)
  parts.append(mesh_obj(ID + '_pot', bm_lathe(pr, 72, rf), m_clay()))
  finish_static(parts)
  n = content('barley', 'store of barley', 'ingredient', ['open', 'scoop', 'cook'], ROOT, (0, 0, 0.016), fill=0.66)
  bm = bm_lathe([(0, 0.0005), (0.075, 0.0005), (0.12, 0.05), (0.14, 0.17), (0.138, 0.24), (0.07, 0.252), (0, 0.255)], 48)
  mesh_obj(n.name + '_grain', bm, mat_once('barley', lambda: flat_mat('barley grains', (0.30, 0.22, 0.11), rough=0.75, spec=0.3, bump=0.5)), parent=n)
  ld = empty(ID + '_lid', (0, 0, 0.42), ROOT, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.2, 'detach': True})
  mesh_obj(ld.name + '_disc', bm_lathe([(0, 0), (0.118, 0), (0.12, 0.012), (0.04, 0.018), (0.03, 0.04), (0.035, 0.045), (0, 0.047)], 48, lambda t, z, r: r * (1 + 0.008 * math.sin(4 * t))), m_clay(), parent=ld)
  use_point('scoop', (0, -0.5, 0.0), 'scoop', from_='pot')
  META.update(era='III', type='store_pot', mass_kg=9, decor=True)

@room_recipe
def r_woven_basket():
  # oval willow basket (0.42 x 0.32 x 0.20) with a bent-wood handle hoop, holding apples and onions: carry it, take food.
  parts = []
  wk = mat_once('dc_wicker', lambda: label_mat('basket wicker weave', 'wicker_weave', rough=0.7, spec=0.3)); wk['tile'] = 0.15
  def oval(a, b, z, n_=56): return [Vector((a * math.cos(2 * math.pi * k / n_), b * math.sin(2 * math.pi * k / n_), z)) for k in range(n_)]
  rings = [(0.15, 0.11, 0.0), (0.17, 0.125, 0.01), (0.19, 0.14, 0.06), (0.205, 0.152, 0.14), (0.21, 0.157, 0.2), (0.198, 0.147, 0.2), (0.192, 0.142, 0.14), (0.178, 0.132, 0.06), (0.16, 0.118, 0.018), (0.14, 0.104, 0.012)]
  bm = bmesh.new(); vr = [[bm.verts.new(p) for p in oval(*r)] for r in rings]
  for j in range(len(vr) - 1):
    for k in range(56): bm.faces.new((vr[j][k], vr[j][(k + 1) % 56], vr[j + 1][(k + 1) % 56], vr[j + 1][k]))
  cb = bm.verts.new((0, 0, 0)); ct = bm.verts.new((0, 0, 0.012))
  for k in range(56): bm.faces.new((cb, vr[0][(k + 1) % 56], vr[0][k])); bm.faces.new((ct, vr[-1][k], vr[-1][(k + 1) % 56]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); parts.append(mesh_obj(ID + '_body', bm, wk))
  rim = oval(0.204, 0.152, 0.2); rim.append(rim[0]); parts.append(mesh_obj(ID + '_rim', bm_tube(rim, 0.009, 8, caps=False), wk))
  hoop = [Vector((0, 0.15 * math.cos(t), 0.2 + 0.20 * math.sin(t))) for t in np.linspace(0, math.pi, 17)]
  parts.append(mesh_obj(ID + '_handle', bm_tube(hoop, 0.009, 8), mat_once('dc_hoop', lambda: scan_mat('bent willow', 'rough_wood', '1k', rough_min=0.6, sat=0.7, target=(0.40, 0.30, 0.19))), grain=1))
  finish_static(parts)
  for k, (x, y) in enumerate(((-0.08, -0.04), (0.0, 0.05), (0.08, -0.03))):
    c_fruit('fruit_apple%d' % k, 'apple', ROOT, (x, y, 0.008))
  oni = mat_once('dc_onion', lambda: flat_mat('onion skin food', (0.42, 0.20, 0.06), rough=0.5, spec=0.35))
  for k, (x, y) in enumerate(((-0.06, 0.06), (0.09, 0.07))):
    n = content('onion%d' % k, 'onion', 'food', ['peel', 'cut', 'cook', 'eat'], ROOT, (x, y, 0.012))
    mesh_obj(n.name + '_bulb', bm_lathe([(0, 0), (0.02, 0.004), (0.034, 0.025), (0.03, 0.045), (0.012, 0.06), (0.003, 0.075), (0, 0.075)], 24), oni, parent=n)
  use_point('carry', (0, -0.5, 0.0), 'carry', grip=[0, 0, 0.4]); use_point('take', (0, -0.45, 0.0), 'take', from_='basket'); use_point('store', (0, 0, 0.1), 'store', volume_l=12)
  META.update(era='III', type='basket', mass_kg=1.9, decor=True)

@room_recipe
def r_herb_bunch():
  # bunches of drying herbs tied with twine, hung from a wooden wall peg (root = peg hook, back on the wall plane y=0).
  parts = []
  wd = scan_mat('peg wood', 'rough_wood', '1k', rough_min=0.6, sat=0.7, target=(0.30, 0.22, 0.14))
  parts.append(mesh_obj(ID + '_peg', bm_taper_leg((0, -0.002, -0.016), (0, -0.07, -0.009), 0.022, 0.016, round_=True, seg=10), wd, grain=1))
  finish_static(parts)
  st = mat_once('dc_dried', lambda: flat_mat('dried herb stems', (0.10, 0.085, 0.045), rough=0.8, spec=0.3))
  lf = mat_once('dc_driedleaf', lambda: flat_mat('dried herb leaves', (0.065, 0.075, 0.035), rough=0.85, spec=0.3, bump=0.5))
  tw_ = mat_once('dc_twine', lambda: flat_mat('hemp twine', (0.26, 0.21, 0.13), rough=0.85, spec=0.3))
  for b_, (x, nstem) in enumerate(((-0.025, 14), (0.03, 11))):
    n = content('bunch%d' % b_, 'bunch of drying herbs', 'tool', ['hold', 'cook', 'smell'], ROOT, (x, -0.03, -0.022), hangs=True)   # stems fall back against the wall
    sb = bmesh.new(); lb = bmesh.new(); g = random.Random(b_)
    for i in range(nstem):   # stems hang head-down, fanning out from the tie
      a = g.uniform(-0.45, 0.45); L = g.uniform(0.22, 0.30); yb = g.uniform(0.004, 0.0262)
      p0 = Vector((0, 0, -0.01)); p1 = Vector((math.sin(a) * 0.03, yb * 0.5, -0.06)); p2 = Vector((math.sin(a) * L * 0.35, yb, -L))
      bm_merge(sb, bm_tube([p0, p1, p2], 0.0016, 5))
      for q in range(9):   # small dried leaves along the lower two thirds, each a thin curled blade at its own angle
        f = 0.35 + 0.075 * q; c = p1.lerp(p2, min(1.0, f))
        lfb = bm_round_box(0.007, 0.0015, 0.022, (0, 0, 0), r=0.0006, n=1)
        bmesh.ops.rotate(lfb, verts=lfb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(g.uniform(-0.9, 0.9), 3, 'Y') @ Matrix.Rotation(g.uniform(-0.5, 0.5), 3, 'X'))
        bmesh.ops.translate(lfb, vec=(c.x + g.uniform(-0.004, 0.004), c.y, c.z), verts=lfb.verts); bm_merge(lb, lfb)
    mesh_obj(n.name + '_stems', sb, st, parent=n); mesh_obj(n.name + '_leaves', lb, lf, parent=n)
    tie = bm_lathe([(0.0, -0.025), (0.009, -0.025), (0.009, -0.012), (0.0, -0.012)], 12); mesh_obj(n.name + '_tie', tie, tw_, parent=n)
    mesh_obj(n.name + '_loop', bm_tube([Vector((0, 0, -0.012)), Vector((-x * 0.5, 0, -0.002)), Vector((-x, 0.0, 0.006))], 0.0012, 4), tw_, parent=n)   # twine loop up onto the peg
  parts2 = [mesh_obj(ID + '_backboard', bm_round_box(0.10, 0.008, 0.05, (0, -0.004, -0.03), r=0.003, n=3), wd, grain=0)]; finish_static(parts2)
  use_point('take', (0, -0.5, -0.15), 'take', from_='peg')
  META.update(era='III', type='herb_bunch', mass_kg=0.2, decor=True, front=[0, -1], mount='wall', hang_h=1.7, wall_plane_y=0.0)

@room_recipe
def r_clay_jug():
  # era II-IV clay water jug with a pulled handle and a pinched spout (0.22 m), filled with drinking water.
  parts = []
  pr = [(0, 0), (0.05, 0), (0.07, 0.04), (0.072, 0.10), (0.055, 0.16), (0.04, 0.19), (0.045, 0.22), (0.04, 0.222), (0.035, 0.195), (0.048, 0.16), (0.064, 0.10), (0.062, 0.045), (0.045, 0.012), (0, 0.012)]
  def rf(t, z, r):   # pinched spout at +x near the lip
    return r * (1 + 0.35 * max(0, math.cos(t)) ** 6 * max(0, (z - 0.19) / 0.032)) * (1 + 0.006 * math.sin(5 * t))
  parts.append(mesh_obj(ID + '_jug', bm_lathe(pr, 64, rf), m_clay()))
  parts.append(mesh_obj(ID + '_handle', bm_tube([Vector((-0.04, 0, 0.19)), Vector((-0.085, 0, 0.18)), Vector((-0.09, 0, 0.12)), Vector((-0.068, 0, 0.08))], 0.009, 8), m_clay()))
  finish_static(parts)
  n = content('water', 'drinking water', 'drink', ['open', 'pour', 'drink'], ROOT, (0, 0, 0), volume_l=1.2, close='none (open jug)')
  mesh_obj(n.name + '_body', bm_lathe([(0, 0.0125), (0.044, 0.0125), (0.061, 0.045), (0.063, 0.10), (0.05, 0.15), (0, 0.15)], 48), mat_once('water', m_water), parent=n)
  use_point('pour', (0.3, 0, 0.0), 'pour', spout=[0.06, 0, 0.21]); use_point('carry', (-0.3, 0, 0.0), 'carry', grip=[-0.085, 0, 0.15])
  META.update(era='III', type='jug', mass_kg=1.9, decor=True)

# ---- 16 Dec (buildings thread: era II farmhouse store room -11.3 vs eye-checked real store rooms, which are whitewashed
# pantries with plank wall shelves, scalloped paper/cloth edging, stocked with glazed crocks, bowls, jugs, a pan, tubs)
def _glaze(nm, rgb, rough=0.22):
  return mat_once('dc_glz_' + nm, lambda: flat_mat('%s glaze stoneware' % nm, rgb, rough=rough, spec=0.5, bump=0.35))

def _crock(nm, parent, loc, r, h, glz, rot=0.0, cover=True, stuff='lard'):
  # salt-glazed stoneware crock: straight-sided, a rolled rim, two glaze tones (dark shoulder dip), a muslin cover tied on
  n = content(nm, 'stoneware crock of %s' % stuff, 'tool', ['open', 'store', 'hold', 'carry'], parent, loc, (0, 0, rot), holds=stuff)
  rr = random.Random(sum(map(ord, nm)))
  def wob(t, z, rad): return rad * (1 + 0.006 * math.sin(3 * t + rr.uniform(0, 6)) + 0.003 * math.sin(7 * t))
  pr = [(0, 0), (r - 0.006, 0), (r, 0.006), (r * 1.02, h * 0.55), (r * 0.97, h - 0.012), (r * 0.99, h - 0.004), (r * 0.95, h), (r * 0.88, h), (r * 0.88, h - 0.01), (r * 0.9, 0.012), (0, 0.012)]
  mesh_obj(n.name + '_body', bm_lathe(pr, 48, wob), glz, parent=n)
  dip = _glaze('dark brown dip', (0.10, 0.055, 0.025), 0.18)   # the dark top dip of a two-tone crock
  mesh_obj(n.name + '_dip', bm_lathe([(r * 1.0 + 0.0012, h * 0.72), (r * 0.975 + 0.0012, h - 0.012), (r * 0.995 + 0.0012, h - 0.004), (r * 0.955 + 0.0008, h + 0.0006), (r * 0.94, h + 0.0006), (r * 0.94, h * 0.72)], 48, wob), dip, parent=n)
  if cover:
    cl = mat_once('dc_muslin', lambda: scan_mat('muslin cloth cover', 'rough_linen', '1k', rough_min=0.8, sat=0.5, target=(0.50, 0.46, 0.38)))
    cv = bm_lathe([(0, h + 0.012), (r * 0.6, h + 0.010), (r * 0.98, h + 0.002), (r * 1.06, h - 0.012), (r * 1.06, h - 0.03), (r * 1.03, h - 0.03), (r * 1.03, h - 0.012), (r * 0.95, h + 0.0015), (0, h + 0.0035)], 32,
                  lambda t, z, rad: rad * (1 + 0.04 * max(0, math.sin(5 * t)) * (z < h - 0.008)))
    mesh_obj(n.name + '_cover', cv, cl, parent=n)
    mesh_obj(n.name + '_string', bm_lathe([(r * 1.065, h - 0.018), (r * 1.075, h - 0.018), (r * 1.075, h - 0.014), (r * 1.065, h - 0.014)], 32), mat_once('dc_twine', lambda: flat_mat('jute twine', (0.32, 0.24, 0.13), rough=0.85, spec=0.25)), parent=n)
  c_use(n, 'hold', (0, 0, h * 0.5), grip='two_hand' if r > 0.08 else 'one_hand')
  return n

@room_recipe
def r_crock_shelf():
  # era II-IV pantry wall shelves 1.20 x 0.30 x 1.60: a planked back on the wall, two side boards, four plank shelves with
  # a scalloped paper edging pinned under each front edge; stocked with glazed crocks (lard, salt, butter, pickles),
  # stacked bowls, two jugs, a lidded tub and an iron pan. Root = hang point at the top (wall plane y = 0).
  parts = []; W, D, H, T = 1.20, 0.30, 1.60, 0.022
  pine = scan_mat('pantry shelf pine plank', os.environ.get('SHELFSCAN', 'rough_wood'), '2k', rough_min=0.55, spec=0.3, sat=0.6, target=(0.36, 0.28, 0.19))
  for k in range(4):   # back: four upright planks with 3 mm gaps
    pw = (W - 3 * 0.003) / 4; x = -W / 2 + pw / 2 + k * (pw + 0.003)
    parts.append(mesh_obj(ID + '_back%d' % k, bm_box(pw, 0.016, H, (x, -0.008, -H / 2), bevel=0.0015), pine, grain=2))
  for sx in (-1, 1): parts.append(mesh_obj(ID + '_side%d' % (sx > 0), bm_box(T, D - 0.016, H, (sx * (W / 2 - T / 2), -0.016 - (D - 0.016) / 2, -H / 2), bevel=0.002), pine, grain=2))
  zs = [-1.54, -1.12, -0.70, -0.30]
  edge = mat_once('dc_edging', lambda: flat_mat('shelf edging white paper', (0.66, 0.63, 0.55), rough=0.8, spec=0.3, bump=0.4))
  for j, z in enumerate(zs):
    parts.append(mesh_obj(ID + '_shelf%d' % j, bm_box(W - 2 * T, D - 0.016, T, (0, -0.016 - (D - 0.016) / 2, z), bevel=0.002), pine, grain=0))
    # scalloped edging: a 4 cm paper strip under the front edge, 5 cm scallops, 1 mm proud of the board front
    bm = bmesh.new(); xs = np.linspace(-(W - 2 * T) / 2 + 0.004, (W - 2 * T) / 2 - 0.004, 97); y0 = -D - 0.0012
    top = [bm.verts.new((x, y0, z + T / 2 - 0.002)) for x in xs]
    bot = [bm.verts.new((x, y0 - 0.0006 * math.sin(x * 9 + j), z - T / 2 - 0.018 - 0.016 * abs(math.sin(math.pi * (x - xs[0]) / 0.05)) ** 0.7)) for x in xs]
    for i in range(len(xs) - 1): bm.faces.new((top[i], top[i + 1], bot[i + 1], bot[i]))
    bm.normal_update(); bmesh.ops.solidify(bm, geom=bm.faces[:], thickness=0.0006)
    parts.append(mesh_obj(ID + '_edging%d' % j, bm, edge))
  finish_static(parts)
  st = lambda j: zs[j] + T / 2; yc = -0.016 - (D - 0.016) / 2
  brown, cream, green = _glaze('brown salt', (0.20, 0.11, 0.05)), _glaze('cream', (0.40, 0.35, 0.25)), _glaze('grey green', (0.16, 0.18, 0.13))
  # bottom shelf: the big crocks and the lidded tub
  _crock('crock_lard', ROOT, (-0.40, yc, st(0)), 0.11, 0.30, brown, 0.3, stuff='lard')
  _crock('crock_pickles', ROOT, (-0.12, yc + 0.01, st(0)), 0.095, 0.26, cream, 1.4, stuff='pickled cabbage')
  tub = content('tub', 'lidded wooden tub of salted pork', 'tool', ['open', 'store', 'carry'], ROOT, (0.30, yc, st(0)), holds='salted pork')
  oakt = mat_once('dc_tub', lambda: scan_mat('stave tub oak', 'rough_wood', '1k', rough_min=0.6, sat=0.6, target=(0.30, 0.21, 0.13)))
  mesh_obj(tub.name + '_staves', bm_lathe([(0, 0), (0.118, 0), (0.128, 0.20), (0.117, 0.20), (0.108, 0.012), (0, 0.012)], 48, lambda t, z, rad: rad * (1 - 0.006 * (abs(math.sin(t * 9)) > 0.97))), oakt, parent=tub, grain=2)
  for zb in (0.035, 0.155): mesh_obj(tub.name + '_hoop%d' % (zb > 0.1), bm_lathe([(0.1195 + zb * 0.05, zb), (0.1245 + zb * 0.05, zb), (0.1245 + zb * 0.05, zb + 0.02), (0.1195 + zb * 0.05, zb + 0.02)], 48), mat_once('dc_hoopiron', lambda: flat_mat('iron hoop rust oxide', (0.06, 0.04, 0.03), rough=0.7, spec=0.35)), parent=tub)
  ld = empty(tub.name + '_lid', (0, 0, 0.20), tub, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.1, 'detach': True})
  mesh_obj(ld.name + '_board', bm_lathe([(0, 0), (0.131, 0), (0.131, 0.016), (0, 0.016)], 48), oakt, parent=ld, grain=0)
  mesh_obj(ld.name + '_knob', bm_box(0.08, 0.025, 0.025, (0, 0, 0.028), bevel=0.006), oakt, parent=ld, grain=0)
  # second shelf: salt and butter crocks, a stack of bowls
  _crock('crock_salt', ROOT, (-0.42, yc, st(1)), 0.075, 0.20, green, 2.1, stuff='salt')
  _crock('crock_butter', ROOT, (-0.22, yc + 0.02, st(1)), 0.07, 0.15, brown, 0.7, stuff='butter')
  bw = content('bowls', 'stack of glazed bowls', 'tool', ['hold', 'serve', 'carry'], ROOT, (0.18, yc, st(1)))
  for k in range(4):
    zb = k * 0.022
    mesh_obj(bw.name + '_bowl%d' % k, bm_lathe([(0, zb), (0.05, zb), (0.075, zb + 0.02), (0.112, zb + 0.06), (0.118, zb + 0.066), (0.11, zb + 0.066), (0.104, zb + 0.058), (0.068, zb + 0.026), (0.045, zb + 0.008), (0, zb + 0.008)], 48), cream if k % 2 else brown, parent=bw)
  # third shelf: two jugs and a small crock
  for k, (x, s, g) in enumerate(((-0.35, 1.0, brown), (0.05, 0.8, cream))):
    j_ = content('jug%d' % k, 'glazed jug', 'tool', ['pour', 'carry', 'store'], ROOT, (x, yc, st(2)), (0, 0, 2.8 + k))
    pr = [(0, 0), (0.05 * s, 0), (0.07 * s, 0.04 * s), (0.072 * s, 0.10 * s), (0.055 * s, 0.16 * s), (0.042 * s, 0.19 * s), (0.047 * s, 0.22 * s), (0.04 * s, 0.222 * s), (0.036 * s, 0.195 * s), (0.049 * s, 0.16 * s), (0.065 * s, 0.10 * s), (0.063 * s, 0.045 * s), (0.045 * s, 0.012 * s), (0, 0.012 * s)]
    mesh_obj(j_.name + '_body', bm_lathe(pr, 48, lambda t, z, rad, s=s: rad * (1 + 0.32 * max(0, math.cos(t)) ** 6 * max(0, (z - 0.19 * s) / (0.032 * s)))), g, parent=j_)
    mesh_obj(j_.name + '_handle', bm_tube([Vector((-0.042 * s, 0, 0.19 * s)), Vector((-0.086 * s, 0, 0.18 * s)), Vector((-0.092 * s, 0, 0.12 * s)), Vector((-0.07 * s, 0, 0.08 * s))], 0.008 * s, 8), g, parent=j_)
  _crock('crock_honey', ROOT, (0.36, yc, st(2)), 0.06, 0.14, green, 0.2, stuff='honey')
  # top shelf: an iron pan stood on its rim against the back, a small bowl, a crock without a cover (dripping pot)
  pan = content('pan', 'iron frying pan', 'tool', ['cook', 'hold', 'carry'], ROOT, (-0.27, yc, st(3)), (0, 0, math.pi + 0.25))
  irn = mat_once('dc_paniron', lambda: flat_mat('cast iron oxide seasoned', (0.035, 0.032, 0.03), rough=0.55, spec=0.4, bump=0.6))
  mesh_obj(pan.name + '_dish', bm_lathe([(0, 0.0), (0.11, 0.0), (0.13, 0.045), (0.125, 0.045), (0.105, 0.005), (0, 0.005)], 48), irn, parent=pan)
  hd = mesh_obj(pan.name + '_handle', bm_box(0.18, 0.025, 0.012, (0.21, 0, 0.035), bevel=0.004), irn, parent=pan)
  _crock('crock_dripping', ROOT, (0.05, yc, st(3)), 0.07, 0.16, cream, 1.0, cover=False, stuff='dripping')
  _crock('crock_flour', ROOT, (0.33, yc, st(3)), 0.085, 0.24, brown, 2.5, stuff='flour')
  use_point('take', (0, -0.7, -0.9), 'take', from_='shelves'); use_point('store', (0, -0.7, -0.9), 'store', shelves=len(zs))
  META.update(era='III', type='crock_shelf', mass_kg=48, decor=True, front=[0, -1], mount='wall', hang_h=1.62, wall_plane_y=0.0)

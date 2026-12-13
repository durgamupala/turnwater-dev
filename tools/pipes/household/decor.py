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

@room_recipe
def r_book_stack():
  # a stack of four hardbacks lying flat, slightly askew, the top one a small pocket book. Read them.
  pal = [(0.20, 0.04, 0.035), (0.04, 0.08, 0.17), (0.06, 0.13, 0.07), (0.30, 0.23, 0.13), (0.10, 0.10, 0.11), (0.55, 0.50, 0.38)]
  pages = mat_once('dc_pages', lambda: flat_mat('book paper pages', (0.68, 0.64, 0.55), rough=0.8, spec=0.3, bump=0.2))
  z = 0.0; base = empty(ID + '_stackbase', (0, 0, 0), ROOT, None)
  dims = [(0.24, 0.17, 0.034), (0.22, 0.155, 0.028), (0.205, 0.14, 0.03), (0.15, 0.105, 0.018)]
  for k, (w, d, t) in enumerate(dims):
    c = pal[(k * 2 + SEED) % len(pal)]; cov = mat_once('dc_cov%d' % k, lambda c=c, k=k: flat_mat('book cloth cover %d%s' % (k, ' linen' if c[0] > 0.5 else ''), c, rough=0.6, spec=0.35))
    _book('book%d' % k, ROOT, (rnd.uniform(-0.006, 0.006), rnd.uniform(-0.005, 0.005), z), (0, 0, rnd.uniform(-0.05, 0.05)), w, d, t, cov, pages); z += t
  bpy.data.objects.remove(base)
  use_point('read', (0, -0.6, 0.0), 'read', pick='top')
  META.update(era='VI', type='book_stack', mass_kg=2.8, decor=True)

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

@room_recipe
def r_wall_clock():
  # round wall clock 0.32 m: turned oak bezel, printed ivory dial, three hands that move, a battery movement behind.
  # Hangs like wall_picture: back = plane y=0 (the wall), the root is the hook.
  parts = []
  oak = scan_mat('clock bezel oak', 'oak_veneer_01', '1k', rough_min=0.45, spec=0.35, target=(0.34, 0.22, 0.12))
  zc = -0.03 - 0.16
  bz = bm_lathe([(0, 0), (0.16, 0), (0.162, 0.012), (0.155, 0.04), (0.14, 0.045), (0.138, 0.038), (0.0, 0.038)], 64)
  for v in bz.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y + zc))
  parts.append(mesh_obj(ID + '_bezel', bz, oak, grain=0))
  dial = bmesh.new(); ring = [dial.verts.new((0.138 * math.cos(2 * math.pi * k / 64), -0.0385, zc + 0.138 * math.sin(2 * math.pi * k / 64))) for k in range(64)]
  f = dial.faces.new(ring[::-1]); uvl = dial.loops.layers.uv.verify()
  for l in f.loops: l[uvl].uv = (0.5 + l.vert.co.x / 0.276, 0.5 + (l.vert.co.z - zc) / 0.276)
  dm = mat_once('dial', lambda: image_mat('painted clock dial print', _dial_img(), 0.5, spec=0.4)); dm['tile'] = 0.276
  parts.append(mesh_obj(ID + '_dial', dial, dm, uv=False))
  glass = flat_mat('clock cover glass', (0.95, 0.97, 0.97), rough=0.02, transmission=1.0)
  gb = bm_lathe([(0, 0.0), (0.139, 0.0), (0.139, 0.002), (0, 0.002)], 64)
  for v in gb.verts: v.co = Vector((v.co.x, -0.0405 - v.co.z, v.co.y + zc))
  parts.append(mesh_obj(ID + '_glass', gb, glass))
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

# Era I camp things (Turnwater, The Band), one original family drawn for Veyra's first people: what a band uses or
# sees every day around its fire. Catalog lines (catalog.json era I) this fills: infrastructure 'fire pit areas',
# industry 'drying racks, smoking racks', food_drink 'raw and roast meat', 'fish', 'berries, roots, nuts', 'honey',
# small_props 'flint cores, flakes', 'shell and bead strings', 'tally sticks'.
# exec'd by make.py in its namespace (helpers, ROOT, ID, USES, META, content(), c_use(), mat_once()); each recipe is a
# function in CAMP_RECIPES. Coordinates: z up, ground at z = 0, the front faces -y, metres.
#   fire_pit      stone-ringed hearth on a raked ash bed: star fire of three logs, glowing coal bed, flames shown when
#                 lit, a flat warming stone to set a pot on, pot-boiler stones in the ash, a fire stick, split firewood
#                 stacked by hand and a hewn log bench to sit on
#   roast_spit    two forked green-wood uprights driven into the ground, a peeled spit that turns, a haunch roasting
#                 on it (bored through, not stuck through) and fresh-cut ribs on a bark slab waiting their turn
#   smoking_rack  lashed four-post rack: split, spread fish hung by their tails from cross sticks over a smoulder of
#                 green wood in a scraped pit
#   fish_catch    the morning's catch laid on a bed of reed leaves: three whole fish and one opened and cleaned
#   forage_tray   folded birch-bark tray, root-stitched corners and a lashed rim, holding berries, roots and nuts
#   honeycomb     a broken slab of wild comb on a leaf on a bark plate, capped and open cells, honey pooled, a
#                 peeled dipping stick
#   knapping_kit  a worker's lap hide with a flint core (scars and chalky rind), struck flakes, a quartzite
#                 hammerstone and an antler billet
#   bead_string   a necklace laid loose: ochre-rubbed bone tubes, dark stone discs and small spiral shells on a
#                 sinew cord, a pierced ribbed shell pendant at the front
#   tally_sticks  three counting sticks (hazel, bone, antler) notched in moon groups, a flint burin beside them
# Materials: wood and bark come from Poly Haven scans (scan_mat; SCAN_OFFLINE=1 stand-ins say so in the glb). Food,
# stone, flint, shell, wax and hide are made here as baked images (no scan of them exists): colours are LINEAR albedo.
import bmesh as _bm

# ---------------------------------------------------------------- baked image helpers
def _cg(seed):
  return np.random.default_rng(SEED * 7919 + seed)
def _wn(n, k, g):
  """tileable smooth noise on an n x n grid from a k x k random lattice (smoothstep, wraps)"""
  c = g.normal(0, 1, (k, k)).astype(np.float32); y, x = np.mgrid[0:n, 0:n].astype(np.float32) * k / n; y0, x0 = y.astype(int), x.astype(int)
  ty, tx = y - y0, x - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
  return (c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty
def _fbm(n, g, ks=(4, 12, 36, 96), fall=0.55):
  out = np.zeros((n, n), np.float32); a = 1.0; s = 0.0
  for k in ks: out += a * _wn(n, k, g); s += a; a *= fall
  return out / s
def _enc(col):   # linear albedo -> sRGB pixel values (image_mat images are read as sRGB)
  col = np.clip(col, 0, 1); return np.where(col <= 0.0031308, 12.92 * col, 1.055 * col ** (1 / 2.4) - 0.055).astype(np.float32)
def _rgba(col):
  return np.dstack([_enc(col), np.ones(col.shape[:2], np.float32)])
def cp_mat(name, col, rough, h=None, bump=1.5, spec=0.35, tile=0.3, emit=None):
  """baked material from a linear colour image (H,W,3), a roughness image or value and a height image (-> normal).
  emit = (rgb image or None, strength): emission from an image, for coals that glow in their cracks"""
  m = image_mat(name, _rgba(col), rough if isinstance(rough, np.ndarray) else float(rough), spec=spec, nrm=height_to_normal(h, bump).astype(np.float32) if h is not None else None)
  m['tile'] = tile
  if emit is not None:
    nt = m.node_tree; bs = nt.nodes['Principled BSDF']; e_img, e_str = emit
    n_ = e_img.shape[0]; im = bpy.data.images.new(name + '_e', n_, n_, alpha=True)
    im.pixels.foreach_set(np.ascontiguousarray(_rgba(e_img)[::-1]).ravel()); im.pack()
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs['Emission Color'])
    bs.inputs['Emission Strength'].default_value = e_str
  return m

# shipped real scans (public/tex/pbr: Poly Haven CC0 at 1k, the ones the game already loads). Machines that can't reach
# Poly Haven (SCAN_OFFLINE=1) build from these instead of procedural stand-ins: they ARE the scans, at 1k. On the pod
# scan_mat fetches the 2k set from the API as every household recipe does.
SHIPPED = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'public', 'tex', 'pbr'))
SHIP_TILE = {'bark_brown_01': 1.0, 'rough_wood': 1.0, 'brown_leather': 3.0, 'rock_face_03': 2.0, 'burned_ground_01': 2.0, 'mossy_rock': 2.0}   # metres per tile (pipelines' values; scan_mat reads the API's on the pod)
def cp_scan(name, asset, rough_min=0.45, tint=None, sat=None, target=None, gain=1.0, spec=0.3, rough_mul=1.0):
  d_ = os.path.join(SHIPPED, asset + '_d.webp')
  if os.environ.get('SCAN_OFFLINE') != '1' or not os.path.exists(d_):
    return scan_mat(name, asset, '2k', rough_min=rough_min, tint=tint, sat=sat, target=target, gain=gain, spec=spec, rough_mul=rough_mul)
  from PIL import Image as _I
  info['sources'].append(asset); info.setdefault('shipped_1k', []).append(asset)
  px = np.asarray(_I.open(d_).convert('RGB'), np.float32)[::-1] / 255.0   # top row first in PIL; Blender pixels start at the bottom
  l_ = (px @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
  if sat is not None: px = l_ + (px - l_) * sat
  if tint is not None: px = px * np.array(tint, np.float32)
  px = px * gain
  if target is not None: px = px * np.array(target, np.float32) / np.maximum(px.reshape(-1, 3).mean(0), 1e-3)
  px = np.clip(px, 0, 1)
  arm = np.asarray(_I.open(os.path.join(SHIPPED, asset + '_arm.webp')).convert('RGB'), np.float32)[::-1] / 255.0
  r_ = np.clip(arm[..., 1] * rough_mul, rough_min, 1).astype(np.float32)
  nr = np.asarray(_I.open(os.path.join(SHIPPED, asset + '_n.webp')).convert('RGB'), np.float32)[::-1] / 255.0
  H_, W_ = px.shape[:2]; one = np.ones((H_, W_, 1), np.float32)
  m = image_mat(name, np.concatenate([px, one], 2)[::-1], r_[::-1], spec=spec, nrm=np.concatenate([nr, one], 2)[::-1])   # image_mat flips rows itself
  m['tile'] = SHIP_TILE.get(asset, 1.0); return m

def m_river_stone(sooted=False):
  def mk():
    n = 512; g = _cg(11 + sooted); f = _fbm(n, g); sp = g.normal(0, 1, (n, n)).astype(np.float32); sp2 = (g.random((n, n)) > 0.985).astype(np.float32)
    base = np.array((0.105, 0.098, 0.088) if not sooted else (0.034, 0.031, 0.029), np.float32)
    col = base[None, None] * (1 + 0.22 * f[..., None] + 0.06 * sp[..., None]) + (0.10 if not sooted else 0.03) * sp2[..., None] * np.array((1.0, 0.95, 0.85))   # granite speckle: feldspar flecks
    if not sooted:   # pale mineral veins, as river cobbles carry
      v = np.abs(np.sin(6.0 * (np.mgrid[0:n, 0:n][1] / n * 2 * math.pi) + 4.0 * _wn(n, 3, g)))
      col *= (1 + 0.35 * (v < 0.05)[..., None])
    r = np.clip(0.72 + 0.12 * f - (0.0 if not sooted else -0.1), 0.5, 1).astype(np.float32)
    return cp_mat('river stone sooted' if sooted else 'river stone', col, r, h=f * 0.6 + sp * 0.08, bump=2.0, spec=0.3, tile=0.35)
  return mat_once('cp_stone%d' % sooted, mk)
def m_ash():
  def mk():
    n = 512; g = _cg(21); f = _fbm(n, g, (6, 20, 64, 160)); sp = g.normal(0, 1, (n, n)).astype(np.float32)
    char = np.clip((_wn(n, 40, g) - 0.7) * 2.5, 0, 1).astype(np.float32) + 0.6 * (_wn(n, 9, g) > 1.2)   # flecks of charcoal through the ash
    col = np.array((0.125, 0.118, 0.108), np.float32)[None, None] * (1 + 0.35 * f[..., None] + 0.06 * sp[..., None])
    col = col * (1 - 0.75 * np.clip(char, 0, 1)[..., None])
    return cp_mat('wood ash bed', col, np.full((n, n), 0.95, np.float32), h=f * 0.4 + sp * 0.05, bump=1.0, spec=0.2, tile=0.5)
  return mat_once('cp_ash', mk)
def m_coals():
  def mk():
    n = 512; g = _cg(31); cells = _fbm(n, g, (10, 30, 90)); cr = np.abs(_wn(n, 22, g)) < 0.12   # glowing cracks between coal lumps
    glow = cr.astype(np.float32) * np.clip(0.6 + 0.6 * _wn(n, 5, g), 0, 1)
    col = np.array((0.022, 0.019, 0.017), np.float32)[None, None] * (1 + 0.3 * cells[..., None]) + glow[..., None] * np.array((0.45, 0.12, 0.02))
    em = glow[..., None] * np.array((1.0, 0.32, 0.05), np.float32)
    return cp_mat('glowing coals emissive', col, np.full((n, n), 0.85, np.float32), h=cells - 0.8 * glow, bump=1.5, spec=0.2, tile=0.2, emit=(em, 5.0))
  return mat_once('cp_coals', mk)
def m_flame():
  return mat_once('cp_flame', lambda: flat_mat('fire flame emissive', (1.0, 0.38, 0.07), emit=((1.0, 0.38, 0.07), 2.5)))
def m_bark(kind='bark_brown_01'):
  return mat_once('cp_bark_' + kind, lambda: cp_scan('log bark', os.environ.get('BARK', kind), rough_min=0.65, sat=0.6, tint=(0.94, 0.94, 0.96)))
def m_wood(asset='rough_wood', name='split wood', target=(0.30, 0.22, 0.14)):
  return mat_once('cp_wood_' + asset + name, lambda: cp_scan(name, asset, rough_min=0.6, sat=0.85, target=target))
def m_endgrain(seed=0):
  def mk():
    eg_rgba, eg_r, eg_n = end_grain(n=512, rings=24, grey=0.25)
    m = image_mat('log end grain', eg_rgba, eg_r, spec=0.25, nrm=eg_n); m['tile'] = 0.12; return m
  return mat_once('cp_end%d' % seed, mk)
def m_peeled(name='peeled green wood', base=(0.36, 0.27, 0.15)):
  def mk():
    n = 512; g = _cg(41); x = np.mgrid[0:n, 0:n][1] / n
    streak = _wn(n, 64, g) * 0.6 + np.sin(2 * math.pi * (x * 30 + 2 * _wn(n, 4, g))) * 0.4   # grain runs along V
    col = np.array(base, np.float32)[None, None] * (1 + 0.10 * streak[..., None] + 0.12 * _fbm(n, g)[..., None])
    col *= (1 - 0.35 * (_wn(n, 14, g) > 1.3)[..., None])   # knife-scraped patches of cambium left greenish-brown
    return cp_mat(name, col, np.full((n, n), 0.62, np.float32), h=streak * 0.3, bump=1.0, spec=0.3, tile=0.25)
  return mat_once('cp_peel' + name, mk)

# ---------------------------------------------------------------- geometry helpers
def cp_rock(rx, ry, rz, seed, lump=0.22, sub=3, flat=0.3):
  """river cobble / field stone: icosphere pushed by noise, the underside flattened where it bedded into soil.
  Returned with its lowest point at z = 0."""
  bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0); off = Vector((seed * 3.1, seed * 1.7, seed * 0.9))
  for v in bm.verts:
    d = v.co.normalized(); n_ = noise.noise(d * 1.3 + off) * 0.6 + noise.noise(d * 3.1 + off) * 0.25 + noise.noise(d * 7 + off) * 0.06
    v.co = Vector((d.x * rx, d.y * ry, d.z * rz)) * (1 + lump * n_)
  zl = min(v.co.z for v in bm.verts); zc = zl + flat * rz
  for v in bm.verts:
    if v.co.z < zc: v.co.z = zc - (zc - v.co.z) * 0.08   # bearing face: nearly flat, still a little rounded
  zl = min(v.co.z for v in bm.verts)
  for v in bm.verts: v.co.z -= zl
  return bm
def _cyl_uv(bm, r, tile, end_r=None, side=(0,)):
  """log UVs in local coords (axis x): bark sides u = arc length / tile, v = x / tile (furrows run along the log);
  end faces (material 1) map the whole end-grain disc image 0..1 over the cut; riven faces (material 2) x / radial"""
  uvl = bm.loops.layers.uv.verify(); er = end_r or r
  for f in bm.faces:
    us = [math.atan2(l.vert.co.z, l.vert.co.y) for l in f.loops]
    if max(us) - min(us) > math.pi: us = [u + 2 * math.pi if u < 0 else u for u in us]
    for l, u in zip(f.loops, us):
      c = l.vert.co
      if f.material_index == 1: l[uvl].uv = (0.5 + c.y / (2.1 * er), 0.5 + c.z / (2.1 * er))
      elif f.material_index in side: l[uvl].uv = (u * r / tile, c.x / tile)
      elif abs(f.normal.z) > 0.7: l[uvl].uv = (c.y / tile + 0.37, c.x / tile)   # hewn flat (bench seat): grain along the log
      else: l[uvl].uv = (math.hypot(c.y, c.z) / tile + 0.37, c.x / tile)
def cp_log(L, r, seed, ends=True, rough=0.06, taper=0.0, tile=1.0):
  """round log along x from -L/2 to L/2, axis at z = 0: bark sides (material 0), end grain (material 1), UVs set"""
  ph = [rnd.uniform(0, 6.28) for _ in range(4)]
  def rf(t, z, rr):
    if rr < 1e-6: return rr
    u = z / L
    return rr * (1 + rough * (0.6 * math.sin(3 * t + ph[0]) + 0.4 * math.sin(5 * t + ph[1] + 6 * u)) + 0.03 * math.sin(11 * u + ph[2])) * (1 - taper * u)
  prof = [(0.0, 0.0), (r * 0.94, 0.0)] + [(r, L * k / 24) for k in range(25)] + [(r * 0.94, L), (0.0, L)]   # a chamfer where the bark broke off the cut
  bm = bm_lathe(prof, 28, rf)
  for v in bm.verts: v.co = Vector((v.co.z - L / 2, v.co.y, -v.co.x))
  bm.normal_update()
  for f in bm.faces:
    if abs(f.normal.x) > 0.8: f.material_index = 1
  _cyl_uv(bm, r, tile); return bm
def cp_split(L, r, seed, a0=0.0, a1=math.pi / 2, tile=1.0):
  """split firewood: one wedge of a round (a0..a1 around the axis), riven faces a little rough, along x; UVs set"""
  bm = bmesh.new(); prof = [(0.012 * math.cos((a0 + a1) / 2), 0.012 * math.sin((a0 + a1) / 2))]   # split stops short of the pith
  arc = [(r * (1 + 0.04 * math.sin(7 * a + seed)) * math.cos(a), r * (1 + 0.04 * math.sin(7 * a + seed)) * math.sin(a)) for a in np.linspace(a0, a1, 10)]
  ring = prof + arc; rows = []
  for k in range(9):
    x = -L / 2 + L * k / 8; jit = 0.003 * math.sin(k * 2.1 + seed)
    rows.append([bm.verts.new((x, py * (1 + jit), pz * (1 + jit))) for py, pz in ring])
  n_ = len(ring)
  for k in range(8):
    for i in range(n_):
      f = bm.faces.new((rows[k][i], rows[k][(i + 1) % n_], rows[k + 1][(i + 1) % n_], rows[k + 1][i]))
      f.material_index = 0 if 1 <= i < n_ - 1 else 2   # bark arc / riven split face
  f = bm.faces.new(rows[0][::-1]); f.material_index = 1; f = bm.faces.new(rows[-1]); f.material_index = 1
  for v in bm.verts:   # riven faces are torn, not planed: a few mm of splinter relief
    if math.hypot(v.co.y, v.co.z) < r * 0.97: v.co += Vector((0, 0.0025 * noise.noise(v.co * 40 + Vector((seed, 0, 0))), 0.0025 * noise.noise(v.co * 40 + Vector((0, seed, 0)))))
  bm.normal_update(); _cyl_uv(bm, r, tile); return bm
def place_bm(bm, loc=(0, 0, 0), rz=0.0, rx=0.0, ry=0.0):
  M = Matrix.Translation(Vector(loc)) @ Euler((rx, ry, rz), 'XYZ').to_matrix().to_4x4(); bmesh.ops.transform(bm, matrix=M, verts=bm.verts); return bm
def zmin_bm(bm): return min(v.co.z for v in bm.verts)
def mesh_multi(name, bm, mats, parent=None, uv=True, grain=None):
  """mesh with several materials (face material_index already set); UVs boxed at the first material's tile unless
  the bmesh carries its own (uv=False: logs, splits)"""
  return mesh_obj(name, bm, mats[0], parent=parent, mats=mats, grain=grain, uv=uv)
def cp_flames(cx, cy, z0, r, n=7, h=(0.16, 0.30)):
  fb = bmesh.new()
  for k in range(n):
    a = 2 * math.pi * k / n + rnd.uniform(-0.3, 0.3); rr = r * math.sqrt(rnd.uniform(0.05, 1)); hh = rnd.uniform(*h)
    t = bm_lathe([(0, 0), (0.022, 0.0), (0.019, hh * 0.3), (0.008, hh * 0.72), (0, hh)], 10, lambda t_, z, r_: r_ * (1 + 0.3 * math.sin(3 * t_ + 25 * z)))
    for v in t.verts: v.co.x += 0.03 * math.sin(v.co.z * 14 + k) * v.co.z / hh   # tongues lick sideways as they rise
    bmesh.ops.translate(t, verts=t.verts, vec=(cx + rr * math.cos(a), cy + rr * math.sin(a), z0)); bm_merge(fb, t)
  return fb
def ground_ray(objs, x, y, ztop=3.0):
  """height of the top surface under (x, y) among already-made mesh objects (for laying things ON things)"""
  best = None
  for o in objs:
    M = o.matrix_world; Mi = M.inverted(); p = Mi @ Vector((x, y, ztop)); d = (Mi.to_3x3() @ Vector((0, 0, -1))).normalized()
    hit, loc, nrm, idx = o.ray_cast(p, d)
    if hit:
      z = (M @ loc).z
      if best is None or z > best: best = z
  return best

CAMP_RECIPES = {}
def recipe(fn): CAMP_RECIPES[fn.__name__.replace('r_', '', 1)] = fn; return fn

# ---------------------------------------------------------------- fire pit area
def m_char():
  def mk():   # charred wood: alligator checking (square-ish char blocks), a faint ember line in the deepest cracks
    n = 512; g = _cg(51); y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n
    cr = np.minimum(np.abs(_wn(n, 14, g)), 0.7 * np.abs(_wn(n, 30, g)) + 0.05)   # irregular checking, finer cracks between the big ones
    crack = (cr < 0.07).astype(np.float32); f = _fbm(n, g)
    col = np.array((0.018, 0.016, 0.015), np.float32)[None, None] * (1 + 0.5 * f[..., None]) * (1 - 0.6 * crack[..., None]) + np.array((0.05, 0.045, 0.04))[None, None] * (f[..., None] > 0.6)
    em = (crack * (cr < 0.03) * np.clip(_wn(n, 5, g), 0, 1))[..., None] * np.array((1.0, 0.3, 0.04), np.float32)
    return cp_mat('charred wood ember emissive', col, np.full((n, n), 0.8, np.float32), h=-crack + 0.3 * f, bump=2.0, spec=0.2, tile=0.25, emit=(em, 2.5))
  return mat_once('cp_char', mk)
def m_fired_clay(name, target, seed=140, tile=0.14):
  # 13 Dec: hand-made fired clay at real scale (the floor scans gave a 0.3 m pot a smooth balloon look, realness -11):
  # fine grit specks (temper), pits, mottled firing clouds and a little burnish, 1 px ~ 0.27 mm
  def mk():
    n = 512; g = _cg(seed); f = _fbm(n, g, ks=(3, 8, 24, 64)); cloud = _wn(n, 3, g) * 0.6 + _wn(n, 7, g) * 0.4
    r_ = g.random((n, n)).astype(np.float32); grit_l = (r_ > 0.9965).astype(np.float32); grit_d = (r_ < 0.004).astype(np.float32)
    k_ = np.ones((3, 3), np.float32) / 9.0
    def blur(a): return sum(np.roll(np.roll(a, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9.0
    gl, gd = np.clip(blur(grit_l) * 4, 0, 1), np.clip(blur(grit_d) * 4, 0, 1)
    pits = np.clip(blur((g.random((n, n)) < 0.002).astype(np.float32)) * 5, 0, 1)
    t = np.array(target, np.float32)[None, None]
    col = t * (1 + 0.10 * f[..., None] + 0.16 * cloud[..., None]) * (1 - 0.35 * gd[..., None] - 0.25 * pits[..., None]) + gl[..., None] * np.array((0.18, 0.16, 0.13))
    rough = np.clip(0.82 + 0.08 * f - 0.12 * np.clip(cloud, 0, 1), 0.6, 0.95).astype(np.float32)
    h = 0.35 * f + 0.5 * gl + 0.3 * gd - 0.8 * pits
    return cp_mat(name, col.astype(np.float32), rough, h=h.astype(np.float32), bump=1.2, spec=0.3, tile=tile)
  return mat_once('cp_fclay_' + name, mk)

def m_stone(tone):
  T = {'quartzite': (0.3, 0.27, 0.22), 'warm': (0.44, 0.39, 0.33), 'grey': (0.40, 0.39, 0.37), 'dark': (0.31, 0.30, 0.28), 'soot': (0.15, 0.14, 0.13)}   # display values, as scan_mat's target
  return mat_once('cp_st_' + tone, lambda: cp_scan('river stone %s' % tone if tone != 'soot' else 'river stone sooted', 'rock_face_03', rough_min=0.6, sat=0.35, target=T[tone]))

@recipe
def r_fire_ring():
  # the fire ring alone (ring, ash bed, coals, star fire): small_props' one hearth ring, so the game has one fire ring
  # (asset thread 12 Dec); fire_pit is this ring plus the camp around it (bench, pot-boilers, fire stick, firewood)
  r_fire_pit(ring_only=True)

@recipe
def r_fire_pit(ring_only=False):
  # The band's hearth (catalog infrastructure I 'fire pit areas'): a raked ash bed 0.62 m across on a skirt of scorched
  # earth, ringed by eleven river cobbles (bedded 2 cm, the faces toward the fire sooted) and one flat warming stone
  # for a pot; a star fire of three logs pushed in over the ring, a heap of glowing coals at the heart with flames
  # shown only when lit; three fist-size pot-boiler stones in the ash, a charred fire stick, split firewood cribbed by
  # hand, and a hewn log bench (adzed flat on top) on the windward side. Ring outer radius ~0.52 m.
  bpy.context.view_layer.update(); parts = []
  sts = m_stone('soot'); tones = ['warm', 'grey', 'dark']
  RA = 0.31
  # ash bed: low mound, thickest at the heart
  ab = bm_lathe([(0, 0), (RA, 0.0), (RA, 0.0035), (RA * 0.8, 0.010), (RA * 0.45, 0.018), (0, 0.022)], 64, lambda t, z, r: r * (1 + (0.07 * math.sin(3 * t + 0.4) + 0.04 * math.sin(8 * t + 2.0)) * (r / RA)))   # raked out unevenly
  for v in ab.verts:
    if v.co.z > 0.004: v.co.z += 0.002 * noise.noise(Vector((v.co.x * 20, v.co.y * 20, SEED)))
  parts.append(mesh_obj(ID + '_ash_bed', ab, m_ash()))
  def ash_z(x, y):
    r = math.hypot(x, y) / RA; return float(np.interp(r, [0, 0.45, 0.8, 1.0], [0.022, 0.018, 0.010, 0.0035]))
  # ring: eleven cobbles of three tones + one flat warming stone at the back (+y)
  RR = 0.43; ring = []; N = 12; slab_k = 3
  for k in range(N):
    a = 2 * math.pi * k / N + rnd.uniform(-0.05, 0.05); s_ = rnd.uniform(0.85, 1.2)
    if k == slab_k:
      bm = cp_rock(0.13, 0.095, 0.055, 50 + k, lump=0.08, flat=0.35)
      for v in bm.verts:   # top dressed flat by use: pots have sat here for generations
        if v.co.z > 0.07: v.co.z = 0.07 + (v.co.z - 0.07) * 0.12
    else:
      bm = cp_rock(0.085 * s_, rnd.uniform(0.055, 0.07) * s_, rnd.uniform(0.05, 0.07) * s_, 10 + k, lump=0.28, flat=0.25)
    place_bm(bm, (RR * math.cos(a), RR * math.sin(a), -0.02), rz=a + math.pi / 2 + rnd.uniform(-0.25, 0.25)); bm.normal_update()
    for f in bm.faces:   # soot on the faces that look into the fire
      c = f.calc_center_median(); rad = Vector((c.x, c.y, 0)).normalized()
      if f.normal.dot(-rad) > 0.2 + 0.15 * noise.noise(c * 30): f.material_index = 1
    o = mesh_multi(ID + '_ring%02d' % k, bm, [m_stone(tones[k % 3]), sts]); ring.append(o); parts.append(o)
  bpy.context.view_layer.update()
  slab = ring[slab_k]; sv = [slab.matrix_world @ v.co for v in slab.data.vertices]; slab_top = max(v.z for v in sv); sc_ = Vector((sum(v.x for v in sv), sum(v.y for v in sv), 0)) / len(sv)
  # star fire: three logs from the coal bed out over the ring stones (k = 1, 5, 9)
  bark, eg, ch = m_bark(), m_endgrain(), m_char()
  for j, k in enumerate((1, 5, 9)):
    o_ = ring[k]; vs = [o_.matrix_world @ v.co for v in o_.data.vertices]; a = math.atan2(sum(v.y for v in vs), sum(v.x for v in vs))
    d = Vector((math.cos(a), math.sin(a), 0)); rlog = 0.05 + 0.008 * j; L = 0.72 - 0.05 * j
    band = [v for v in vs if abs(v.x * -d.y + v.y * d.x) < rlog * 0.9]; top = max(v.z for v in band) if band else 0.1
    rs = sum(v.x * d.x + v.y * d.y for v in band) / max(1, len(band))
    r0 = 0.09; z0 = ash_z(r0 * d.x, r0 * d.y) + rlog; z1 = top + rlog + 0.003   # inner end on the ash, outer over the stone
    ang = math.atan((z1 - z0) / (rs - r0)); xc = r0 + L / 2 * math.cos(ang); zc = z0 + L / 2 * math.sin(ang)
    bm = cp_log(L, rlog, 70 + j, tile=1.0); place_bm(bm, ry=-ang); place_bm(bm, (xc * d.x, xc * d.y, zc), rz=a)
    for f in bm.faces:   # burnt back from the tip, the char line ragged
      c = f.calc_center_median(); u = c.x * d.x + c.y * d.y
      if f.material_index == 0 and u < r0 + 0.17 + 0.05 * noise.noise(c * 25): f.material_index = 2
      if f.material_index == 1 and u < 0.2: f.material_index = 2   # the burning end is char, not clean end grain
    uvl_ = bm.loops.layers.uv.verify()
    for f in bm.faces:   # 13 Dec glb_audit uvstretch: char ends kept the end-grain disc mapping (whole image on the cut, x22 its neighbours): rescale to char's real 0.25 m tile
      if f.material_index == 2 and abs(f.normal.dot(d)) > 0.6:
        for l in f.loops: l[uvl_].uv = ((l[uvl_].uv[0] - 0.5) * 2.1 * rlog / 0.25, (l[uvl_].uv[1] - 0.5) * 2.1 * rlog / 0.25)
    parts.append(mesh_multi(ID + '_log%d' % j, bm, [bark, eg, ch], uv=False))
  # coal bed: a heap of lumps between the log tips
  cb = bmesh.new()
  for i in range(64):
    a = rnd.uniform(0, 6.28); rr = 0.09 * math.sqrt(rnd.random()); s_ = rnd.uniform(0.7, 1.25)
    lump = cp_rock(0.02 * s_, 0.016 * s_, 0.012 * s_, 200 + i, lump=0.35, sub=2)
    zb = ash_z(rr * math.cos(a), rr * math.sin(a)) - 0.003 + (0.0 if i < 28 else 0.016 * (1 - rr / 0.09))
    place_bm(lump, (rr * math.cos(a), rr * math.sin(a), zb), rz=rnd.uniform(0, 6.28)); bm_merge(cb, lump)
  parts.append(mesh_obj(ID + '_coals', cb, m_coals()))
  mesh_obj(ID + '_fire_stream', cp_flames(0, 0, 0.03, 0.06, n=9, h=(0.12, 0.34)), m_flame(), parent=ROOT)
  if ring_only:
    finish_static(parts)
    stick = content('fire_stick', 'charred fire stick', 'tool', ['hold', 'poke', 'stir'], ROOT, (0.62, -0.38, 0))   # tending the fire (checklist: a stick/poker with every fire)
    bm = cp_log(0.95, 0.017, 400, rough=0.05, taper=0.35, tile=0.5)
    for f in bm.faces:
      if f.calc_center_median().x < -0.27 + 0.03 * noise.noise(f.calc_center_median() * 30) and f.material_index != 1: f.material_index = 2
    place_bm(bm, (0, 0, 0.017 - 0.001), rz=0.5)
    mesh_multi(stick.name + '_stick', bm, [m_peeled('weathered stick wood', base=(0.13, 0.11, 0.085)), eg, ch], parent=stick, uv=False)
    c_use(stick, 'hold', (0.2, 0.1, 0.02), grip='one_hand')
    empty(ID + '_light_fire', (0, 0, 0.25), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 3000, 'kelvin': 1850, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel_kg_h': 2.5, 'heat_w': 9000, 'smoke': True})
    bpy.context.view_layer.update(); co = sc.objects.get(ID + '_coals'); cv = [co.matrix_world @ v.co for v in co.data.vertices]; ct = max(cv, key=lambda v: v.z - 2 * math.hypot(v.x, v.y))
    use_point('light', (ct.x, ct.y, ct.z + 0.005), 'switch', target=ID + '_light_fire', press='strike', how=['fire drill', 'ember carried from another fire'])
    use_point('cook', (0, 0, 0.22), 'cook', heat='hot', over='coals'); use_point('cook_stone', (sc_.x, sc_.y, slab_top + 0.003), 'cook', heat='warm', over='warming stone')
    use_point('place', (sc_.x, sc_.y, slab_top), 'place', surface=[0.14, 0.1], height=round(slab_top, 3))
    use_point('warm', (0, -0.9, 0.0), 'warm', radius_m=2.2, heat_w=9000, facing=[0, 1])
    META.update(cue='amb_campfire', era='I', type='hearth', mass_kg=180, front=[0, -1], bedded_m=0.03, area_m=[1.2, 1.2]); return
  # bench: a felled log hewn flat on top, 1.1 m from the heart on the -y side, settled 1.5 cm into the soil
  Lb, rb = 1.5, 0.17; bm = cp_log(Lb, rb, 90, rough=0.04); hz = rb * 0.8
  for v in bm.verts:
    if v.co.z > hz: v.co.z = hz + (v.co.z - hz) * 0.02 + 0.0015 * noise.noise(v.co * 30)   # adze facets
  bm.normal_update()
  for f in bm.faces:
    if f.normal.z > 0.9 and f.material_index == 0: f.material_index = 2
  _cyl_uv(bm, rb, 1.0); place_bm(bm, (0, -1.1, rb - 0.015), rz=rnd.uniform(-0.06, 0.06))
  parts.append(mesh_multi(ID + '_bench', bm, [bark, eg, m_wood('rough_wood', 'hewn wood seat', target=(0.44, 0.35, 0.26))], uv=False))
  seat_h = rb - 0.015 + hz
  finish_static(parts)
  # contents: pot-boiler stones in the ash between the logs, fire stick, firewood
  pots = content('boiling_stones', 'pot-boiler stones', 'tool', ['hold', 'heat', 'cook', 'carry'], ROOT, (0, 0, 0), heat_c=500)
  for i, (a, rr) in enumerate(((math.radians(90), 0.19), (math.radians(212), 0.2), (math.radians(328), 0.19))):
    bm = cp_rock(0.036, 0.031, 0.027, 300 + i, lump=0.12, flat=0.25); x, y = rr * math.cos(a), rr * math.sin(a)
    place_bm(bm, (x, y, ash_z(x, y) - 0.002)); mesh_multi(pots.name + '_s%d' % i, bm, [m_stone('dark')], parent=pots)
  c_use(pots, 'hold', (0, 0.19, 0.06), grip='tongs'); c_use(pots, 'heat', (0, 0.19, 0.05), in_='coals')
  stick = content('fire_stick', 'charred fire stick', 'tool', ['hold', 'poke', 'stir'], ROOT, (0.66, -0.42, 0))
  bm = cp_log(0.95, 0.017, 400, rough=0.05, taper=0.35, tile=0.5)
  for f in bm.faces:
    if f.calc_center_median().x < -0.27 + 0.03 * noise.noise(f.calc_center_median() * 30) and f.material_index != 1: f.material_index = 2
  place_bm(bm, (0, 0, 0.017 - 0.001), rz=0.5)
  mesh_multi(stick.name + '_stick', bm, [m_peeled('weathered stick wood', base=(0.13, 0.11, 0.085)), eg, ch], parent=stick, uv=False)
  c_use(stick, 'hold', (0.2, 0.1, 0.02), grip='one_hand')
  # firewood: a crib of split rounds, three layers crossing, at the bench's end
  fw = content('firewood', 'split firewood', 'tool', ['carry', 'burn', 'hold'], ROOT, (-1.05, -0.5, 0), fuel_kg=12)
  wm = [m_bark('bark_brown_01'), m_endgrain(1), m_wood('rough_wood', 'riven split wood', target=(0.56, 0.44, 0.30))]
  Lw = 0.46; z = 0.0
  for layer in range(3):
    along_x = layer % 2 == 0; hmax = 0.0; nl = 3 if layer < 2 else 2
    for i in range(nl):
      q = rnd.choice((0, 1, 2, 3)); a0 = q * math.pi / 2; r_ = rnd.uniform(0.085, 0.105)
      bm = cp_split(Lw + rnd.uniform(-0.03, 0.03), r_, 500 + layer * 10 + i, a0, a0 + math.pi / 2)
      place_bm(bm, rx=math.pi / 2 - (a0 + math.pi / 4) + math.pi)   # bark up, split faces down: how hands stack it
      zl = zmin_bm(bm); zh = max(v.co.z for v in bm.verts); off = (i - (nl - 1) / 2) * 0.135
      place_bm(bm, (off if not along_x else 0, off if along_x else 0, z - zl + 0.001), rz=0 if along_x else math.pi / 2)
      hmax = max(hmax, zh - zl); mesh_multi(fw.name + '_w%d%d' % (layer, i), bm, wm, parent=fw, uv=False)
    z += hmax * 0.55   # the next layer rides on the crowns below (checked by the solids rule)
  c_use(fw, 'carry', (0, 0, z + 0.05), grip='two_hands')
  # light, cook, place, warm, sit, feed
  empty(ID + '_light_fire', (0, 0, 0.25), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 3000, 'kelvin': 1850, 'emitter': ID + '_fire_stream', 'fire': True, 'fuel': ID + '_c_firewood', 'fuel_kg_h': 2.5, 'heat_w': 9000, 'smoke': True})
  bpy.context.view_layer.update(); co = sc.objects.get(ID + '_coals'); cv = [co.matrix_world @ v.co for v in co.data.vertices]; ct = max(cv, key=lambda v: v.z - 2 * math.hypot(v.x, v.y))
  use_point('light', (ct.x, ct.y, ct.z + 0.005), 'switch', target=ID + '_light_fire', press='strike', how=['fire drill', 'ember carried from another fire'])
  use_point('cook', (0, 0, 0.22), 'cook', heat='hot', over='coals'); use_point('cook_stone', (sc_.x, sc_.y, slab_top + 0.003), 'cook', heat='warm', over='warming stone')
  use_point('place', (sc_.x, sc_.y, slab_top), 'place', surface=[0.14, 0.1], height=round(slab_top, 3))
  use_point('warm', (0, -0.9, 0.0), 'warm', radius_m=2.2, heat_w=9000, facing=[0, 1])
  use_point('sit', (0, -1.1, seat_h), 'sit', seat_h=round(seat_h, 3), low=True, facing=[0, 1], seats=3)
  use_point('feed', (0.5, -0.2, 0.1), 'burn', target=ID + '_c_firewood')
  META.update(cue='amb_campfire', era='I', type='hearth', mass_kg=420, front=[0, -1], bedded_m=0.03, area_m=[2.2, 1.9])

# ---------------------------------------------------------------- shared: sticks, forked posts, drapes, meat, fish
def orient_bm(bm, p0, p1):
  """a part built along x, centred on the origin, turned to run from p0 to p1"""
  p0, p1 = Vector(p0), Vector(p1); d = p1 - p0; q = Vector((1, 0, 0)).rotation_difference(d.normalized())
  bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=q.to_matrix()); bmesh.ops.translate(bm, verts=bm.verts, vec=(p0 + p1) / 2); return bm
def stick_bm(p0, p1, r, seed, rough=0.04, taper=0.15, tile=0.6):
  return orient_bm(cp_log((Vector(p1) - Vector(p0)).length, r, seed, rough=rough, taper=taper, tile=tile), p0, p1)
def fork_post(x, y, hf, r, seed, plant=0.3, arm_deg=24, arm_l=0.2, axis=(1, 0, 0)):
  """a green-wood post with a Y fork, driven `plant` m into the ground; the fork opens across `axis` (the pole's
  direction). Returns (bmesh, crotch point, arm angle, arm radius)."""
  ax = Vector(axis).normalized(); side = ax.cross(Vector((0, 0, 1))).normalized(); a = math.radians(arm_deg); ra = r * 0.72
  bm = stick_bm((x, y, -plant), (x, y, hf + 0.02), r, seed, rough=0.03, taper=0.12)
  F = Vector((x, y, hf))
  for s_, k in ((1, 1), (-1, 2)):
    d = side * s_ * math.sin(a) + Vector((0, 0, math.cos(a))); bm_merge(bm, stick_bm(F - d * 0.02, F + d * arm_l, ra, seed + k, rough=0.03, taper=0.25))
  return bm, F, a, ra
def pole_on_forks(F, a, ra, rs):
  """centre height of a pole of radius rs resting in a fork (tangent to both arms)"""
  return F.z + (rs + ra * 0.86 + 0.001) / math.sin(a)
def drape_bm(rp, la, lb, wfun, t=0.007, seg_w=6, n=40):
  """a strip hung over a pole along x at the origin (radius rp): side A hangs la down on -y, side B lb on +y.
  wfun(s) gives the width at arc length s in [0, 1]. Material 0 outside, 1 inside face and edges."""
  arc = math.pi * (rp + t / 2); L = la + arc + lb; bm = bmesh.new(); rows = []
  def path(s):   # point and outward normal at arc length s*L
    d = s * L
    if d < la: return Vector((0, -(rp + t / 2), -(la - d))), Vector((0, -1, 0))
    if d < la + arc:
      th = math.pi * (d - la) / arc; n_ = Vector((0, -math.cos(th), math.sin(th))); return n_ * (rp + t / 2), n_
    return Vector((0, rp + t / 2, -(d - la - arc))), Vector((0, 1, 0))
  for i in range(n + 1):
    s = i / n; p, nn = path(s); w = wfun(s); row = []
    for j in range(seg_w + 1):
      x = (j / seg_w - 0.5) * w
      row.append((bm.verts.new(p + nn * t / 2 + Vector((x, 0, 0))), bm.verts.new(p - nn * t / 2 + Vector((x, 0, 0)))))
    rows.append(row)
  for i in range(n):
    for j in range(seg_w):
      f = bm.faces.new((rows[i][j][0], rows[i][j + 1][0], rows[i + 1][j + 1][0], rows[i + 1][j][0])); f.material_index = 0
      f = bm.faces.new((rows[i][j][1], rows[i + 1][j][1], rows[i + 1][j + 1][1], rows[i][j + 1][1])); f.material_index = 1
    for j in (0, seg_w):
      a_, b_ = rows[i][j], rows[i + 1][j]; f = bm.faces.new((a_[0], b_[0], b_[1], a_[1]) if j == 0 else (a_[0], a_[1], b_[1], b_[0])); f.material_index = 1
  for i in (0, n):
    r_ = rows[i]; vs = [v[0] for v in r_] + [v[1] for v in r_][::-1]; f = bm.faces.new(vs if i == n else vs[::-1]); f.material_index = 1
  bm.normal_update()
  uv = bm.loops.layers.uv.new()
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.12 + 0.5, (l.vert.co.z + l.vert.co.y) / 0.12)
  return bm
def fish_bm(L, seed, depth=0.21, width=0.11):
  """a fresh river fish, head at +x, lying on its left side (back toward -y). Material 0 skin, 1 fins, 2 eye.
  UV u runs head to tail, v around the body (0.25 = back, 0.75 = belly)."""
  g = random.Random(seed); bm = bmesh.new(); NS, NA = 26, 16; rows = []; uv = bm.loops.layers.uv.new()
  def hd(u):   # half depth / half width along the body (u = 0 nose .. 1 base of the tail)
    b = (math.sin(math.pi / 2 * min(1, u / 0.36)) ** 0.7 if u < 0.36 else 1 - 0.66 * ((u - 0.36) / 0.52) ** 1.2) if u < 0.88 else 0.34 + 0.25 * (u - 0.88) / 0.12   # deepest a third back, a thick wrist before the tail
    return L * depth * 0.5 * max(0.04, b), L * width * 0.5 * max(0.04, b * (0.9 if u > 0.2 else 0.7 + 1.0 * u))
  for i in range(NS + 1):
    u = i / NS; h, w = hd(u); x = L * 0.5 - u * L * 0.88; row = []
    for k in range(NA):
      t = 2 * math.pi * k / NA; zz = h * math.sin(t) * (1.0 if math.sin(t) > 0 else 0.92); yy = w * math.cos(t)
      row.append(bm.verts.new((x, -zz, yy)))   # body built upright (back +z) then laid on its side: back -> -y, flank -> +z
    rows.append(row)
  for i in range(NS):
    for k in range(NA):
      f = bm.faces.new((rows[i][k], rows[i][(k + 1) % NA], rows[i + 1][(k + 1) % NA], rows[i + 1][k]))
      for l, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))): l[uv].uv = (ii / NS, 1 - kk / NA)   # image rows run top-down (image_mat flips): v here is the row in the skin array
  nose = bm.verts.new((L * 0.5 + 0.004, 0, 0))
  for k in range(NA): bm.faces.new((nose, rows[0][(k + 1) % NA], rows[0][k]))
  tail_c = bm.verts.new((L * 0.5 - L * 0.88, 0, 0))
  for k in range(NA): bm.faces.new((rows[-1][k], rows[-1][(k + 1) % NA], tail_c))
  def fin(pts, th=0.0018):   # a thin fin plate from an outline (x, -z) in the upright frame
    top = [bm.verts.new((x, -z, th)) for x, z in pts]; bot = [bm.verts.new((x, -z, -th)) for x, z in pts]
    f = bm.faces.new(top); f.material_index = 1; f = bm.faces.new(bot[::-1]); f.material_index = 1
    for i in range(len(pts)):
      f = bm.faces.new((top[i], bot[i], bot[(i + 1) % len(pts)], top[(i + 1) % len(pts)])); f.material_index = 1
  x0 = L * 0.5 - L * 0.88; ht = hd(1.0)[0]; sp = L * 0.12 * (1 + 0.1 * g.random())
  fin([(x0 + 0.01, ht * 0.6), (x0 - sp, ht + L * 0.09), (x0 - sp * 0.72, 0.0), (x0 - sp, -ht - L * 0.09), (x0 + 0.01, -ht * 0.6)])   # forked tail
  xd = L * 0.5 - L * 0.42; hdm = hd(0.42)[0]
  fin([(xd + L * 0.07, hdm * 0.9), (xd - L * 0.02, hdm + L * 0.075), (xd - L * 0.09, hdm * 0.88)])   # dorsal fin
  xa = L * 0.5 - L * 0.7; ha = hd(0.7)[0]
  fin([(xa + L * 0.05, -ha * 0.9), (xa - L * 0.01, -ha - L * 0.05), (xa - L * 0.06, -ha * 0.85)])   # anal fin
  hx, hz = L * 0.5 - L * 0.09, hd(0.09)[0] * 0.35; wx = hd(0.09)[1] * 0.92
  e = bm_lathe([(0, 0), (L * 0.018, 0.0), (L * 0.016, 0.003), (0, 0.0045)], 12)
  for v in e.verts: v.co = Vector((hx + v.co.x, -hz + v.co.y, wx + v.co.z - 0.002))
  for f in e.faces: f.material_index = 2
  bm_merge(bm, e); bm.normal_update(); return bm
def m_fish_skin(seed=0):
  def mk():
    n = 512; g = _cg(61 + seed); v = np.mgrid[0:n, 0:n][0] / n   # rows = v around the body
    back = np.clip(np.cos(2 * math.pi * (v - 0.25)), 0, 1) ** 0.8; belly = np.clip(np.cos(2 * math.pi * (v - 0.75)), 0, 1) ** 1.5
    spots = np.clip((_wn(n, 70, g) - 0.9) * 3, 0, 1).astype(np.float32) * (1 - belly)
    col = np.array((0.085, 0.08, 0.05))[None, None] * (1 - back[..., None]) + np.array((0.022, 0.03, 0.018))[None, None] * back[..., None]
    col = col * (1 - belly[..., None]) + np.array((0.42, 0.38, 0.30))[None, None] * belly[..., None]
    col = col * (1 - 0.8 * spots[..., None]) * (1 + 0.15 * _fbm(n, g)[..., None])
    col[:, :, 0] += 0.06 * np.clip(np.cos(2 * math.pi * (v - 0.55)), 0, 1) ** 6   # a faint rosy band along the flank
    scale = (np.abs(np.sin(math.pi * (np.mgrid[0:n, 0:n][1] / n * 90 + v * 40))) * np.abs(np.sin(math.pi * (np.mgrid[0:n, 0:n][1] / n * 90 - v * 40))))
    return cp_mat('fresh fish skin wet', col.astype(np.float32), np.full((n, n), 0.34, np.float32), h=scale * 0.3, bump=0.6, spec=0.45, tile=1.0)
  return mat_once('cp_fishskin%d' % seed, mk)
def m_fin(): return mat_once('cp_fin', lambda: flat_mat('fish fin', (0.12, 0.10, 0.08), rough=0.45, spec=0.35))
def m_eye(): return mat_once('cp_eye', lambda: flat_mat('fish eye', (0.02, 0.018, 0.015), rough=0.12, spec=0.5))
def m_meat(kind):
  def mk():
    n = 512; g = _cg({'roast': 71, 'raw': 72, 'jerky': 73, 'smoked_fish': 74}[kind]); f = _fbm(n, g); fat = np.clip((_wn(n, 18, g) - 0.9) * 3, 0, 1)
    if kind == 'roast':   # crust browned on the fire, darker where it faced the coals, fat rendered and glistening
      char = np.clip((_wn(n, 9, g) - 0.8) * 2, 0, 1)
      col = np.array((0.075, 0.028, 0.011))[None, None] * (1 + 0.7 * f[..., None] + 0.25 * g.normal(0, 1, (n, n, 1)).astype(np.float32)) * (1 - 0.75 * char[..., None]) * (1 + 0.25 * fat[..., None])   # rendered fat: a little lighter, mostly glisten (roughness)
      return cp_mat('roast meat crust', col.astype(np.float32), (0.5 - 0.12 * fat).astype(np.float32), h=f * 0.5 - char * 0.3 + 0.15 * g.normal(0, 1, (n, n)).astype(np.float32), bump=3.0, spec=0.4, tile=0.25)
    if kind == 'raw':
      fat = np.clip((np.abs(_wn(n, 10, g)) < 0.025) * 0.8 + (_wn(n, 30, g) > 1.7) * 0.4, 0, 1).astype(np.float32)   # thin marbling seams
      col = np.array((0.13, 0.022, 0.018))[None, None] * (1 + 0.35 * f[..., None]) * (1 - fat[..., None]) + fat[..., None] * np.array((0.21, 0.13, 0.09))
      return cp_mat('raw meat', col.astype(np.float32), (0.45 - 0.1 * fat).astype(np.float32), h=f * 0.3, bump=1.0, spec=0.4, tile=0.2)
    if kind == 'jerky':
      col = np.array((0.075, 0.025, 0.012))[None, None] * (1 + 0.5 * f[..., None]) + fat[..., None] * np.array((0.08, 0.05, 0.02))
      return cp_mat('smoked meat strip', col.astype(np.float32), np.full((n, n), 0.6, np.float32), h=f * 0.6, bump=2.0, spec=0.3, tile=0.15)
    col = np.array((0.36, 0.13, 0.035))[None, None] * (1 + 0.3 * f[..., None])   # smoked fish flesh: amber, with the flake lines
    flake = np.abs(np.sin(math.pi * (np.mgrid[0:n, 0:n][0] / n * 24 + 0.6 * _wn(n, 6, g))))
    col = col * (0.8 + 0.2 * flake[..., None])
    return cp_mat('smoked fish flesh', col.astype(np.float32), np.full((n, n), 0.55, np.float32), h=flake * 0.4, bump=1.0, spec=0.35, tile=0.15)
  return mat_once('cp_meat_' + kind, mk)
def m_bone(kind='raw'):
  c = {'raw': (0.30, 0.20, 0.15), 'roast': (0.16, 0.10, 0.055), 'dry': (0.40, 0.35, 0.27)}[kind]
  return mat_once('cp_bone' + kind, lambda: cp_mat('%s bone' % kind, np.full((64, 64, 3), c, np.float32), np.full((64, 64), 0.6, np.float32), spec=0.3, tile=0.1))
def m_leaf(seed=0, col=(0.05, 0.085, 0.025)):
  def mk():
    n = 256; g = _cg(81 + seed); u = np.mgrid[0:n, 0:n][1] / n; v = np.mgrid[0:n, 0:n][0] / n
    vein = (np.abs(u - 0.5) < 0.012) | (np.abs(np.sin(math.pi * (v * 14 + np.abs(u - 0.5) * 6))) < 0.08)
    c = np.array(col)[None, None] * (1 + 0.3 * _fbm(n, g)[..., None]) * (1 + 0.5 * vein[..., None])
    return cp_mat('fresh leaf', c.astype(np.float32), np.full((n, n), 0.5, np.float32), h=vein * 0.5, bump=0.8, spec=0.4, tile=0.2)
  return mat_once('cp_leaf%d' % seed, mk)
def leaf_bed(cx, cy, R, n, seed, z0=0.0, L=(0.18, 0.26), W=(0.07, 0.1), rot=None, dz=0.0004, cup=0.0015):
  """broad leaves laid overlapping on the ground, each a few mm above the last (one mesh: they touch, not cross)"""
  g = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
  for i in range(n):
    a = g.uniform(0, 6.28) if rot is None else rot + g.uniform(-0.5, 0.5); rr = R * math.sqrt(g.random()); b_ = g.uniform(0, 6.28); Lf = g.uniform(*L); Wf = g.uniform(*W)
    rows = []
    for k in range(9):
      s = k / 8; w = Wf * 0.5 * math.sin(math.pi * min(0.999, s) ** 0.8)
      rows.append([bm.verts.new((Lf * (s - 0.5), w * (j / 2 - 1), z0 + dz * i + cup * (j / 2 - 1) ** 2)) for j in range(5)])
    fs = []
    for k in range(8):
      for j in range(4):
        f = bm.faces.new((rows[k][j], rows[k][j + 1], rows[k + 1][j + 1], rows[k + 1][j])); fs.append(f)
        for l in f.loops: l[uv].uv = (l.vert.co.y / Wf + 0.5, l.vert.co.x / Lf + 0.5)
    vs = [v for r in rows for v in r]
    bmesh.ops.rotate(bm, verts=vs, cent=(0, 0, 0), matrix=Matrix.Rotation(a, 3, 'Z')); bmesh.ops.translate(bm, verts=vs, vec=(cx + rr * math.cos(b_), cy + rr * math.sin(b_), 0))
  bm.normal_update(); return bm

# ---------------------------------------------------------------- roast spit (food I 'raw and roast meat')
def haunch_bm(L, r, seed):
  """a haunch of venison along x (knuckle at +x), lumpy and a little flattened, with its knuckle bone out"""
  ph = [random.Random(seed).uniform(0, 6.28) for _ in range(4)]
  prof = [(0.0, 0.0), (r * 0.35, 0.0)] + [(r * (0.5 + 0.5 * math.sin(math.pi * min(1, (k / 14) / 0.85) ** 0.7)) * (1 - 0.55 * max(0, k / 14 - 0.7) / 0.3), L * k / 14) for k in range(1, 15)] + [(r * 0.2, L), (0.0, L)]
  def rf(t, z, rr):
    u = z / L; bulge = 0.16 * math.exp(-((u - 0.35) / 0.2) ** 2) * max(0, math.cos(t - ph[3]))   # the big thigh muscle on one side
    return rr * (1 + bulge + 0.09 * math.sin(2 * t + ph[0] + 3 * u) + 0.05 * math.sin(5 * t + ph[1]) + 0.05 * noise.noise(Vector((math.cos(t) * 3, math.sin(t) * 3, u * 6 + ph[2]))))
  bm = bm_lathe(prof, 40, rf)
  for v in bm.verts:   # lay along x, flatten the sides a little (muscle, not a sausage)
    v.co = Vector((v.co.z - L / 2, v.co.y * 0.86, -v.co.x))
  bm.normal_update(); return bm

@recipe
def r_roast_spit():
  # A haunch roasting over the band's fire (catalog food I 'raw and roast meat'): two forked hazel uprights driven
  # 30 cm into the ground 1.2 m apart (so they stand outside the fire_pit ring, outer radius 0.52 m), a peeled green
  # spit with a natural crook left on as the turning handle, a venison haunch skewered on it and browned, and a
  # rack of raw ribs waiting on fresh leaves beside the left upright.
  parts = []; bark = m_bark(); eg = m_endgrain(); peel = m_peeled('peeled green spit wood', base=(0.17, 0.12, 0.07))
  X = 0.6; hf = 0.5; forks = []
  for i, s_ in enumerate((-1, 1)):
    bm, F, a, ra = fork_post(s_ * X, 0, hf, 0.03, 600 + i, plant=0.3)
    parts.append(mesh_multi(ID + '_upright%d' % i, bm, [bark, eg], uv=False)); forks.append((F, a, ra))
  finish_static(parts)
  rs = 0.019; zs = max(pole_on_forks(F, a, ra, rs) for F, a, ra in forks)
  spit = content('roast_haunch', 'venison haunch on the spit', 'food', ['eat', 'cut', 'cook', 'turn', 'carry'], ROOT, (0, 0, zs), joint='rotate', axis=[1, 0, 0], range_deg=[0, 360], threaded=True, cooked='roasting')
  bm = stick_bm((-0.82, 0, 0), (0.78, 0, 0), rs, 610, rough=0.02, taper=0.1, tile=0.4)
  crook = stick_bm((0.74, 0, 0.004), (0.80, 0, -0.17), rs * 0.8, 611, rough=0.03, taper=0.3, tile=0.4)   # the side branch left on: the handle
  bm_merge(bm, crook)
  hm = haunch_bm(0.46, 0.10, 612)
  for f in hm.faces: f.material_index = 3
  _cyl_uv(hm, 0.1, 0.25, side=(3,)); place_bm(hm, (-0.03, 0, -0.016), rz=0.04)
  kn = stick_bm((0.19, 0, -0.016), (0.27, 0, -0.02), 0.017, 613, rough=0.08, taper=-0.35, tile=0.1)   # knuckle bone
  for f in kn.faces: f.material_index = 4
  bm_merge(bm, hm); bm_merge(bm, kn)
  mesh_multi(spit.name + '_spit', bm, [peel, eg, peel, m_meat('roast'), m_bone('roast')], parent=spit, uv=False)
  c_use(spit, 'turn', (0.80, 0, -0.17), grip='one_hand'); c_use(spit, 'cut', (0, -0.09, 0.0), tool='flint blade'); c_use(spit, 'eat', (0, -0.1, 0.0))
  # raw ribs on a bed of broad leaves, by the left upright
  lb = leaf_bed(-0.55, -0.42, 0.13, 16, 620, L=(0.22, 0.3), W=(0.08, 0.12), rot=0.3)
  leaves = mesh_obj(ID + '_leaves', lb, m_leaf(0), uv=False); finish_static([leaves])
  bpy.context.view_layer.update()
  ribs = content('raw_ribs', 'raw venison ribs', 'food', ['cut', 'cook', 'carry', 'eat'], ROOT, (-0.55, -0.42, 0))
  W, D, T = 0.30, 0.17, 0.034; NX, NY = 30, 18; bm = bmesh.new(); top = []; bot = []
  for i_ in range(NX + 1):
    rt = []; rb_ = []
    for j_ in range(NY + 1):
      x = (i_ / NX - 0.5) * W; y = (j_ / NY - 0.5) * D; e = min(1, (0.5 - abs(i_ / NX - 0.5)) * 8, (0.5 - abs(j_ / NY - 0.5)) * 6)
      z = T * (0.25 + 0.75 * math.sin(math.pi / 2 * e)) * (1 - 0.35 * (j_ / NY)) + 0.004 * max(0, math.cos(2 * math.pi * x / (W / 6))) * e + 0.002 * noise.noise(Vector((x * 30, y * 30, 3)))   # thicker at the spine, rib ridges across
      rt.append(bm.verts.new((x, y, z))); rb_.append(bm.verts.new((x, y, 0)))
    top.append(rt); bot.append(rb_)
  for i_ in range(NX):
    for j_ in range(NY):
      bm.faces.new((top[i_][j_], top[i_ + 1][j_], top[i_ + 1][j_ + 1], top[i_][j_ + 1])); bm.faces.new((bot[i_][j_], bot[i_][j_ + 1], bot[i_ + 1][j_ + 1], bot[i_ + 1][j_]))
  for i_ in range(NX):
    bm.faces.new((top[i_][0], bot[i_][0], bot[i_ + 1][0], top[i_ + 1][0])); bm.faces.new((top[i_ + 1][NY], bot[i_ + 1][NY], bot[i_][NY], top[i_][NY]))
  for j_ in range(NY):
    bm.faces.new((top[0][j_ + 1], bot[0][j_ + 1], bot[0][j_], top[0][j_])); bm.faces.new((top[NX][j_], bot[NX][j_], bot[NX][j_ + 1], top[NX][j_ + 1]))
  uvl = bm.loops.layers.uv.new()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.2, l.vert.co.y / 0.2 + l.vert.co.z / 0.2)
  for k in range(6):   # rib ends cut through, standing out of the thin side
    x = (k / 5 - 0.5) * W * 0.84; rb = stick_bm((x, D * 0.46, 0.008), (x + 0.004, D * 0.5 + 0.035, 0.0075), 0.0065, 630 + k, rough=0.05, taper=0.1, tile=0.08)
    for f in rb.faces: f.material_index = 1
    bm_merge(bm, rb)
  zt = max(ground_ray([leaves], -0.55 + dx, -0.42 + dy) or 0 for dx in (-0.08, 0, 0.08) for dy in (-0.05, 0, 0.05))
  place_bm(bm, (0, 0, zt - zmin_bm(bm) + 0.0005), rz=0.3)
  mesh_multi(ribs.name + '_ribs', bm, [m_meat('raw'), m_bone()], parent=ribs, uv=False)
  c_use(ribs, 'cut', (0, 0, 0.05), tool='flint blade'); c_use(ribs, 'carry', (0, 0, 0.05), grip='two_hands')
  use_point('cook', (0, 0, zs - 0.1), 'cook', over='coals', needs='fire_pit under the spit')
  use_point('turn', (0.8, -0.05, zs - 0.17), 'turn', target=spit.name, grip='one_hand')
  META.update(cue='roast_sizzle', era='I', type='roast_spit', mass_kg=9, front=[0, -1], bedded_m=0.3, planted_m=0.3, area_m=[1.6, 0.5], over='fire_pit')

# ---------------------------------------------------------------- smoking rack (infrastructure/industry I 'drying racks, smoking racks')
def m_smoked_skin():
  def mk():
    n = 512; g = _cg(91); f = _fbm(n, g); x = np.mgrid[0:n, 0:n][1] / n; y = np.mgrid[0:n, 0:n][0] / n
    scale = np.abs(np.sin(math.pi * (x * 60 + y * 30))) * np.abs(np.sin(math.pi * (x * 60 - y * 30)))
    col = np.array((0.09, 0.042, 0.012))[None, None] * (1 + 0.6 * f[..., None]) * (0.85 + 0.3 * scale[..., None])
    return cp_mat('smoked fish skin', col.astype(np.float32), np.full((n, n), 0.45, np.float32), h=scale * 0.4 + f * 0.3, bump=1.2, spec=0.4, tile=0.12)
  return mat_once('cp_smskin', mk)

@recipe
def r_smoking_rack():
  # The band's smoking rack (catalog infrastructure I 'drying racks' and industry I 'drying racks, smoking racks'):
  # four forked alder posts driven 35 cm in, two peeled poles 1.75 m long resting in the forks, split river fish
  # hung by the tail over the front pole (skin out, both halves down), strips of venison over the back pole, and a
  # smudge of punky wood and green boughs smouldering under it: smoke, not flame (the smoke itself is an effect).
  parts = []; bark = m_bark(); eg = m_endgrain(); peel = m_peeled('peeled pole wood', base=(0.20, 0.155, 0.095))
  X, Y, hf, rs = 0.75, 0.24, 1.05, 0.021; poles = {}
  for iy, y in enumerate((-Y, Y)):
    zp = 0
    for ix, x in enumerate((-X, X)):
      bm, F, a, ra = fork_post(x, y, hf + 0.03 * (ix - iy), 0.034, 700 + 2 * iy + ix, plant=0.35)
      parts.append(mesh_multi(ID + '_post%d%d' % (iy, ix), bm, [bark, eg], uv=False)); zp = max(zp, pole_on_forks(F, a, ra, rs))
    bm = stick_bm((-X - 0.13, y, zp), (X + 0.12, y, zp + 0.004), rs, 710 + iy, rough=0.02, taper=0.12, tile=0.4)
    parts.append(mesh_multi(ID + '_pole%d' % iy, bm, [peel, eg], uv=False)); poles[iy] = zp
  # smudge: a low heap of punky wood chunks with a few live coals, and a scatter of green boughs on top to make smoke
  sm = bmesh.new()
  for i in range(22):
    a = rnd.uniform(0, 6.28); rr = 0.17 * math.sqrt(rnd.random()); s_ = rnd.uniform(0.8, 1.4)
    lump = cp_rock(0.05 * s_, 0.03 * s_, 0.022 * s_, 720 + i, lump=0.3, sub=2); place_bm(lump, (rr * math.cos(a), rr * math.sin(a), -0.004), rz=rnd.uniform(0, 6.28)); bm_merge(sm, lump)
  parts.append(mesh_obj(ID + '_smudge_wood', sm, m_char()))
  cb = bmesh.new()
  for i in range(10):
    a = rnd.uniform(0, 6.28); rr = 0.05 * math.sqrt(rnd.random())
    lump = cp_rock(0.014, 0.011, 0.009, 740 + i, lump=0.3, sub=2); place_bm(lump, (rr * math.cos(a), rr * math.sin(a), -0.002)); bm_merge(cb, lump)
  parts.append(mesh_obj(ID + '_smudge_coals', cb, m_coals()))
  finish_static(parts); bpy.context.view_layer.update()
  # split fish over the front pole
  fish = content('smoked_fish', 'split smoked river fish', 'food', ['eat', 'cut', 'carry', 'hang'], ROOT, (0, 0, 0), hangs=True, smoked=True)
  sk, fl = m_smoked_skin(), m_meat('smoked_fish')
  for i in range(5):
    x = -0.56 + i * 0.28 + rnd.uniform(-0.02, 0.02); la = rnd.uniform(0.21, 0.27); lb = la + rnd.uniform(-0.02, 0.02)
    def wf(s, ww=rnd.uniform(0.075, 0.09)):
      d = abs(s - 0.5) * 2; return 0.016 + ww * math.sin(math.pi / 2 * min(1, max(0, d - 0.12) / 0.5)) ** 1.4 * (1 - 0.2 * max(0, (d - 0.8) / 0.2))
    bm = drape_bm(rs, la, lb, wf, t=0.008); place_bm(bm, (x, -Y, poles[0]), rz=rnd.uniform(-0.06, 0.06))
    mesh_multi(fish.name + '_f%d' % i, bm, [sk, fl], parent=fish, uv=False)
  c_use(fish, 'hang', (0, -Y, poles[0] + 0.03)); c_use(fish, 'eat', (0, -Y - 0.1, poles[0] - 0.15))
  strips = content('meat_strips', 'smoked venison strips', 'food', ['eat', 'cut', 'carry', 'hang'], ROOT, (0, 0, 0), hangs=True, smoked=True)
  jk = m_meat('jerky')
  for i in range(8):
    x = -0.6 + i * 0.17 + rnd.uniform(-0.015, 0.015); la = rnd.uniform(0.18, 0.3); lb = rnd.uniform(0.15, 0.3); w_ = rnd.uniform(0.035, 0.05)
    bm = drape_bm(rs, la, lb, lambda s, w_=w_: w_ * (1 - 0.15 * abs(s - 0.5)), t=0.006); place_bm(bm, (x, Y, poles[1]), rz=rnd.uniform(-0.12, 0.12))
    mesh_multi(strips.name + '_s%d' % i, bm, [jk, jk], parent=strips, uv=False)
  c_use(strips, 'hang', (0, Y, poles[1] + 0.03))
  empty(ID + '_light_smudge', (0, 0, 0.08), ROOT, {'use': 'light', 'on_by': 'use_smoke', 'lumen': 60, 'kelvin': 1700, 'emitter': ID + '_smudge_coals', 'fire': True, 'smoke': True, 'smoke_rate': 'thick', 'heat_w': 600})
  use_point('smoke', (0, 0, 0.05), 'smoke', target=ID + '_light_smudge', fuel='punky wood and green boughs')
  use_point('hang', (0, -Y, poles[0] + 0.02), 'hang', bar_m=1.75, load_kg=15)
  use_point('hang_back', (0, Y, poles[1] + 0.02), 'hang', bar_m=1.75, load_kg=15)
  META.update(cue='fire_smolder', era='I', type='smoking_rack', mass_kg=30, front=[0, -1], bedded_m=0.35, planted_m=0.35, area_m=[1.8, 0.7])

# ---------------------------------------------------------------- fish catch (food I 'fish')
@recipe
def r_fish_catch():
  # A morning's catch from the weir (catalog food I 'fish'): five river fish strung through the gills on a peeled
  # willow withy whose ends are twisted into a carrying loop, laid on a bed of cut rushes on the bank.
  rb = leaf_bed(-0.1, 0, 0.2, 80, 800, L=(0.42, 0.58), W=(0.012, 0.02), rot=0.15, dz=0.00008, cup=0.0008)
  rush = mesh_obj(ID + '_rushes', rb, m_leaf(1, col=(0.07, 0.08, 0.03)), uv=False); finish_static([rush]); bpy.context.view_layer.update()
  zt = 0.0
  for dx in (-0.15, 0, 0.15):
    for dy in (-0.2, 0, 0.2):
      z_ = ground_ray([rush], dx, dy); zt = max(zt, z_ or 0)
  catch = content('fish_string', 'string of fresh river fish', 'food', ['eat', 'cut', 'clean', 'cook', 'carry'], ROOT, (0, 0, 0))
  bm = bmesh.new(); gx = []
  for i in range(5):
    L = rnd.uniform(0.29, 0.36); f_ = fish_bm(L, 810 + i); fz = zmin_bm(f_)
    y = (i - 2) * 0.083; x0 = 0.06 - L * 0.5 * 0.78   # gills (u ~ 0.18 behind the nose) line up across the string
    place_bm(f_, (x0, y, zt - fz + 0.0008 - 0.0012 * (i % 2)), rz=rnd.uniform(-0.07, 0.07)); gx.append((0.06, y))
    bm_merge(bm, f_)
  # the withy: through every gill along y, then up and round into a twisted loop for the hand
  zc = zt + 0.018; pts = [Vector((0.06 - 0.004 * k, -0.24 + 0.48 * k / 12, zc)) for k in range(13)]
  for k in range(1, 12):
    t = math.pi * k / 12; pts.append(Vector((0.06 + 0.13 * math.sin(t), 0.24 * math.cos(t), zc + 0.004 * math.sin(t))))
  w = bm_tube(pts, 0.0045, seg=8, caps=False); before = set(bm.faces)
  bm_merge(bm, w)
  for f in bm.faces:
    if f not in before: f.material_index = 3
  mesh_multi(catch.name + '_fish', bm, [m_fish_skin(), m_fin(), m_eye(), m_peeled('peeled willow withy', base=(0.15, 0.12, 0.075))], parent=catch, uv=False)
  c_use(catch, 'carry', (0.19, 0, zc + 0.01), grip='one_hand'); c_use(catch, 'clean', (-0.05, -0.2, zt + 0.04), tool='flint blade')
  use_point('carry', (0.19, 0, zc + 0.01), 'carry', target=catch.name, grip='one_hand')
  META.update(era='I', type='fish_catch', mass_kg=2.0, front=[0, -1], area_m=[0.6, 0.6])

# ---------------------------------------------------------------- forage tray (food I 'berries, roots, nuts')
def rrect(W, D, rc, n=12):
  """rounded-rectangle outline (counter-clockwise), n points per corner"""
  pts = []
  for cx, cy, a0 in ((W / 2 - rc, D / 2 - rc, 0), (-W / 2 + rc, D / 2 - rc, 90), (-W / 2 + rc, -D / 2 + rc, 180), (W / 2 - rc, -D / 2 + rc, 270)):
    for k in range(n):
      a = math.radians(a0 + 90 * k / (n - 1)); pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
  return pts
def tray_bm(W, D, H, t=0.004, rc=0.05, flare=0.015):
  """a folded bark tray: material 0 outer bark, 1 inner bark (inside and rim); floor top at z = t"""
  bm = bmesh.new(); uv = bm.loops.layers.uv.new()
  ob = [bm.verts.new((x, y, 0)) for x, y in rrect(W, D, rc)]
  ot = [bm.verts.new((x, y, H)) for x, y in rrect(W + 2 * flare, D + 2 * flare, rc + flare)]
  it = [bm.verts.new((x, y, H)) for x, y in rrect(W + 2 * flare - 2 * t, D + 2 * flare - 2 * t, rc + flare - t)]
  ib = [bm.verts.new((x, y, t)) for x, y in rrect(W - 2 * t, D - 2 * t, rc - t)]
  n = len(ob); c0 = bm.verts.new((0, 0, 0)); c1 = bm.verts.new((0, 0, t)); per = [0.0]
  for i in range(1, n + 1): per.append(per[-1] + (ob[i % n].co - ob[i - 1].co).length)
  def face(vs, m, uvf):
    f = bm.faces.new(vs); f.material_index = m
    for l in f.loops: l[uv].uv = uvf(l.vert)
    return f
  for i in range(n):
    j = (i + 1) % n; u0, u1 = per[i] / 0.3, per[i + 1] / 0.3
    f = bm.faces.new((ob[i], ob[j], ot[j], ot[i])); f.material_index = 0
    for l, uvv in zip(f.loops, ((u0, 0), (u1, 0), (u1, H / 0.3), (u0, H / 0.3))): l[uv].uv = uvv
    f = bm.faces.new((it[i], it[j], ib[j], ib[i])); f.material_index = 1
    for l, uvv in zip(f.loops, ((u0, H / 0.3), (u1, H / 0.3), (u1, 0), (u0, 0))): l[uv].uv = uvv
    face((ot[i], ot[j], it[j], it[i]), 1, lambda v: (v.co.x / 0.3, v.co.y / 0.3))
    face((ob[j], ob[i], c0), 0, lambda v: (v.co.x / 0.3, v.co.y / 0.3))
    face((ib[i], ib[j], c1), 1, lambda v: (v.co.x / 0.3, v.co.y / 0.3))
  bm.normal_update(); return bm
def m_inner_bark():
  def mk():
    n = 512; g = _cg(101); x = np.mgrid[0:n, 0:n][1] / n
    fib = np.sin(2 * math.pi * (x * 70 + 1.5 * _wn(n, 5, g))) * 0.5 + 0.5 * _wn(n, 90, g)   # long fibres along u
    col = np.array((0.20, 0.12, 0.065))[None, None] * (1 + 0.12 * fib[..., None] + 0.2 * _fbm(n, g)[..., None])
    return cp_mat('inner bark', col.astype(np.float32), np.full((n, n), 0.6, np.float32), h=fib * 0.3, bump=0.8, spec=0.3, tile=0.3)
  return mat_once('cp_innerbark', mk)

@recipe
def r_forage_tray():
  # A morning's gathering (catalog food I 'berries, roots, nuts'): a tray folded from one sheet of bark, corners
  # tucked, holding a heap of dark wild berries, a pile of hazelnuts in their shells and four dug tubers still with
  # soil on them. Carried on the hip; the berries are eaten as they are, the nuts cracked on a stone, the roots
  # washed and roasted in the ash.
  W, D, H, t = 0.44, 0.27, 0.055, 0.004
  tray = mesh_multi(ID + '_tray', tray_bm(W, D, H, t), [m_bark(), m_inner_bark()], uv=False); finish_static([tray])
  bc = content('berries', 'wild bilberries', 'food', ['wash', 'eat', 'cook'], ROOT, (-0.12, 0.0, 0))
  def berry_m():
    n = 256; g = _cg(105); f = _fbm(n, g); bloom = np.clip(_wn(n, 6, g) * 0.5 + 0.5, 0, 1)
    col = np.array((0.025, 0.028, 0.06))[None, None] * (1 + 0.3 * f[..., None]) + bloom[..., None] * np.array((0.016, 0.018, 0.03))   # blue-black under a dusty bloom
    return cp_mat('wild berry skin', col.astype(np.float32), (0.45 + 0.2 * bloom).astype(np.float32), spec=0.4, tile=0.012)
  bb = bmesh.new(); ph = []
  for k in range(130):
    for _ in range(30):
      a_ = rnd.uniform(0, 6.28); rr = 0.072 * math.sqrt(rnd.random()); x, y = rr * math.cos(a_), rr * math.sin(a_)
      layer = 0 if k < 60 else (1 if k < 100 else 2); z = t + 0.0004 + layer * 0.0095
      if layer and rr > 0.072 * (1 - 0.32 * layer): continue
      if all(math.hypot(x - px, y - py) > 0.0105 or abs(z - pz) > 0.008 for px, py, pz in ph) and (layer == 0 or sum(1 for px, py, pz in ph if abs(pz - (z - 0.0095)) < 0.001 and math.hypot(x - px, y - py) < 0.011) >= 2): break
    else: continue   # no place for it that rests on two below: leave it out
    ph.append((x, y, z)); s_ = rnd.uniform(0.85, 1.1)
    b_ = bm_lathe([(0, 0), (0.0035 * s_, 0.0005), (0.0052 * s_, 0.004 * s_), (0.0047 * s_, 0.0078 * s_), (0.0022 * s_, 0.0094 * s_), (0.0012, 0.0088 * s_), (0, 0.009 * s_)], 12)   # the crown dimple of a bilberry on top
    place_bm(b_, (x, y, z), rz=rnd.uniform(0, 6.28)); bm_merge(bb, b_)
  mesh_obj(bc.name + '_berries', bb, mat_once('cp_berry', berry_m), parent=bc)
  nuts = content('hazelnuts', 'hazelnuts in the shell', 'food', ['crack', 'eat', 'carry'], ROOT, (0.03, 0.005, 0))
  nm_ = mat_once('cp_hazel', lambda: cp_mat('hazelnut shell', (np.array((0.17, 0.085, 0.032))[None, None] * (1 + 0.07 * np.sin(np.mgrid[0:256, 0:256][1] / 256 * 2 * math.pi * 9 + 3 * _wn(256, 4, _cg(102)))[..., None] + 0.2 * _fbm(256, _cg(102))[..., None])).astype(np.float32), np.full((256, 256), 0.42, np.float32), spec=0.4, tile=0.03))
  nb = bmesh.new(); placed = []
  for k in range(46):
    for _ in range(30):
      a = rnd.uniform(0, 6.28); rr = 0.058 * math.sqrt(rnd.random()); x, y = rr * math.cos(a), rr * math.sin(a)
      layer = 0 if k < 26 else (1 if k < 40 else 2); z = t + 0.0004 + layer * 0.0155
      if layer and rr > 0.058 * (1 - 0.3 * layer): continue
      if all(math.hypot(x - px, y - py) > 0.017 or abs(z - pz) > 0.012 for px, py, pz in placed) and (layer == 0 or sum(1 for px, py, pz in placed if abs(pz - (z - 0.0155)) < 0.001 and math.hypot(x - px, y - py) < 0.019) >= 2): break
    else: continue
    placed.append((x, y, z))
    nut = bm_lathe([(0, 0), (0.0062, 0.0008), (0.0085, 0.006), (0.0078, 0.012), (0.004, 0.0175), (0, 0.0195)], 14, lambda t_, z_, r_: r_ * (1 + 0.04 * math.sin(2 * t_ + k)))
    for v in nut.verts: v.co = Vector((v.co.z - 0.0098, v.co.y, v.co.x * 0.98 if False else -v.co.x))   # lying on its side
    for v in nut.verts: v.co.z += 0.0085
    place_bm(nut, (x, y, z), rz=rnd.uniform(0, 6.28)); bm_merge(nb, nut)
  mesh_obj(nuts.name + '_nuts', nb, nm_, parent=nuts)
  c_use(nuts, 'crack', (0, 0, 0.04), tool='hammerstone')
  roots = content('tubers', 'wild tubers', 'food', ['wash', 'peel', 'cook', 'eat'], ROOT, (0.155, 0.0, 0))
  rm_ = mat_once('cp_tuber', lambda: cp_mat('tuber skin with soil', (np.array((0.12, 0.075, 0.042))[None, None] * (1 + 0.5 * _fbm(256, _cg(103))[..., None])).astype(np.float32), np.full((256, 256), 0.85, np.float32), h=_fbm(256, _cg(104)), bump=1.5, spec=0.25, tile=0.06))
  tb = bmesh.new()
  for k, (y, rz) in enumerate(((-0.085, 0.2), (-0.03, -0.15), (0.03, 0.1), (0.088, -0.25))):
    s_ = rnd.uniform(0.85, 1.1); tu = cp_rock(0.038 * s_, 0.019 * s_, 0.017 * s_, 1050 + k, lump=0.35, flat=0.1)
    place_bm(tu, (0, y, t + 0.0004), rz=math.pi / 2 * 0 + rz); bm_merge(tb, tu)
  mesh_obj(roots.name + '_tubers', tb, rm_, parent=roots)
  use_point('carry', (0, -D / 2 - 0.02, H), 'carry', grip='hip')
  use_point('store', (0, 0, H), 'store', capacity_l=4.5)
  META.update(era='I', type='basket', mass_kg=0.35, front=[0, -1], area_m=[W, D])

# ---------------------------------------------------------------- honeycomb (food I 'honey')
def m_comb():
  def mk():
    n = 1024; y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n; s = 34.0   # cells ~5.3 mm across at tile 0.18 m
    qx = x * s; qy = y * s
    r_ = qy / 0.866; c_ = qx - 0.5 * r_
    rr, cc = np.round(r_), np.round(c_)   # nearest hex centre via cube rounding
    zz = -rr - cc; z_ = -r_ - c_; dr, dc, dz = np.abs(rr - r_), np.abs(cc - c_), np.abs(zz - z_)
    m1 = (dr > dc) & (dr > dz); rr = np.where(m1, -cc - zz, rr); m2 = ~m1 & (dc > dz); cc = np.where(m2, -rr - zz, cc)
    cx = cc + 0.5 * rr; cy = rr * 0.866; d = np.hypot(qx - cx, qy - cy) / 0.577   # 0 centre .. ~1 at the wall
    h_ = np.sin(rr * 12.9898 + cc * 78.233) * 43758.5453; rnd_ = h_ - np.floor(h_)
    cap = (_wn(n, 3, _cg(111)) > -0.45) | (rnd_ < 0.04)   # capped over most of the face, open cells in patches
    wall = np.clip((d - 0.82) * 8, 0, 1)
    honey = np.array((0.16, 0.06, 0.006)); wax = np.array((0.29, 0.165, 0.03)); wallc = np.array((0.36, 0.23, 0.06))
    col = np.where(cap[..., None], wax * (0.9 + 0.15 * (1 - d[..., None] ** 2)), honey * (0.7 + 0.4 * d[..., None]))
    col = col * (1 - wall[..., None]) + wallc * wall[..., None]
    rough = np.where(cap, 0.55, 0.12) * (1 - wall) + 0.5 * wall
    h = np.where(cap, 0.6 + 0.4 * (1 - d ** 2), 0.15 + 0.3 * d) * (1 - wall) + wall
    return cp_mat('honeycomb wax', col.astype(np.float32), rough.astype(np.float32), h=h.astype(np.float32), bump=2.2, spec=0.45, tile=0.18)
  return mat_once('cp_comb', mk)
def comb_bm(Wc, Hc, T, seed):
  """a piece of wild comb lying flat: tongue-shaped, cut straight across where it hung from the hollow"""
  g = random.Random(seed); out = []
  for k in range(40):
    a = math.pi * k / 39; out.append((Wc / 2 * math.cos(a) * (1 + 0.05 * math.sin(5 * a + seed)), -Hc * math.sin(a) ** 0.8 * (1 + 0.04 * math.sin(7 * a + seed))))
  bm = bmesh.new(); uv = bm.loops.layers.uv.new(); bot = [bm.verts.new((x, y + Hc / 2, 0)) for x, y in out]; top = [bm.verts.new((x, y + Hc / 2, T * (0.85 + 0.15 * math.cos(math.pi * x / Wc)))) for x, y in out]
  for f in (bm.faces.new(bot[::-1]), bm.faces.new(top)):
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.18, l.vert.co.y / 0.18)
  for i in range(len(out)):
    j = (i + 1) % len(out); f = bm.faces.new((bot[i], bot[j], top[j], top[i])); f.material_index = 1   # the cut edge: broken cells running with honey
    for l in f.loops: l[uv].uv = ((l.vert.co.x + l.vert.co.y) / 0.18, l.vert.co.z / 0.18)
  bm.normal_update(); return bm

@recipe
def r_honeycomb():
  # Wild honey (catalog food I 'honey'): two pieces of comb cut from a bee tree, lying on broad leaves; most cells
  # capped with wax, the broken edges and a few open cells full of honey, a pool of it run out on the leaves.
  lb = leaf_bed(0, 0, 0.09, 10, 1100, L=(0.24, 0.3), W=(0.1, 0.13), rot=0.5)
  leaves = mesh_obj(ID + '_leaves', lb, m_leaf(2, col=(0.045, 0.075, 0.02)), uv=False); finish_static([leaves]); bpy.context.view_layer.update()
  zt = max(ground_ray([leaves], dx, dy) or 0 for dx in (-0.08, 0, 0.08) for dy in (-0.06, 0, 0.06))
  comb = content('honeycomb', 'wild honeycomb', 'food', ['eat', 'cut', 'squeeze', 'carry'], ROOT, (0, 0, 0))
  bm = comb_bm(0.17, 0.13, 0.03, 1110); place_bm(bm, (-0.03, 0.01, zt + 0.0005), rz=0.25)
  b2 = comb_bm(0.10, 0.08, 0.026, 1111); place_bm(b2, (0.075, -0.07, zt + 0.0005), rz=-0.9); bm_merge(bm, b2)
  pool = bm_lathe([(0, 0), (0.035, 0.0), (0.036, 0.0012), (0.03, 0.0022), (0, 0.0026)], 32, lambda t_, z_, r_: r_ * (1 + 0.25 * math.sin(2 * t_ + 1) + 0.12 * math.sin(5 * t_)))
  for v in pool.verts: v.co.x *= 1.4
  for f in pool.faces: f.material_index = 1
  place_bm(pool, (0.03, 0.065, zt + 0.0003), rz=0.4); bm_merge(bm, pool)
  uvh = bm.loops.layers.uv.verify()
  for f in bm.faces:   # 13 Dec glb_audit uvstretch: honey faces had no real UVs (one point stretched over the pool): planar at 5 cm
    if f.material_index == 1:
      for l in f.loops: l[uvh].uv = (l.vert.co.x / 0.05, l.vert.co.y / 0.05)
  mesh_multi(comb.name + '_comb', bm, [m_comb(), mat_once('cp_honey', lambda: flat_mat('honey gloss', (0.21, 0.075, 0.006), rough=0.1, spec=0.5))], parent=comb, uv=False)
  c_use(comb, 'cut', (0, 0, zt + 0.04), tool='flint blade'); c_use(comb, 'eat', (0, -0.08, zt + 0.04))
  use_point('eat', (0, -0.1, zt + 0.04), 'eat', target=comb.name); use_point('carry', (0, 0, zt + 0.05), 'carry', target=comb.name, grip='two_hands', on='leaves')
  META.update(cue='bees_hive', era='I', type='honeycomb', mass_kg=0.8, front=[0, -1], area_m=[0.36, 0.3])

# ---------------------------------------------------------------- knapping kit (small_props I 'flint cores, flakes')
def m_flint():
  def mk():
    n = 512; g = _cg(121); f = _fbm(n, g); y = np.mgrid[0:n, 0:n][0] / n
    band = np.sin(2 * math.pi * (y * 7 + 0.8 * _wn(n, 3, g))) * 0.5 + 0.5   # faint banding through the nodule
    col = np.array((0.026, 0.022, 0.019))[None, None] * (1 + 0.45 * f[..., None] + 0.35 * band[..., None]) + np.clip(_wn(n, 12, g) - 1.2, 0, 1)[..., None] * np.array((0.025, 0.021, 0.015))   # 20 Dec: 0.062 + gloss read as milky grey plastic; real flint is near-black brown glass (speckle scaled with the base)
    ripple = np.sin(2 * math.pi * (np.hypot(np.mgrid[0:n, 0:n][1] / n - 0.1, y - 0.5) * 40 + 0.5 * _wn(n, 5, g)))   # conchoidal ripples
    return cp_mat('flint glossy fracture', col.astype(np.float32), np.full((n, n), 0.26, np.float32), h=ripple * 0.25 + f * 0.1, bump=1.2, spec=0.4, tile=0.08)
  return mat_once('cp_flint', mk)
def m_cortex():
  def mk():
    n = 256; g = _cg(122); f = _fbm(n, g); pit = np.clip(_wn(n, 50, g) - 1.0, 0, 1)
    col = np.array((0.075, 0.056, 0.034))[None, None] * (1 + 0.6 * f[..., None]) * (1 - 0.45 * pit[..., None])   # 20 Dec launch lead: pale cortex read as white plastic; the low sun hits the rind face-on, so keep it a stained brown rind
    return cp_mat('chalk cortex', col.astype(np.float32), np.full((n, n), 0.9, np.float32), h=f - pit, bump=2.0, spec=0.25, tile=0.06)
  return mat_once('cp_cortex', mk)
def knap_bm(base_bm, cuts, seed):
  """take facets off a nodule: each cut is (point, normal); new faces are flint (1), what is left of the skin cortex (0)"""
  g = random.Random(seed); bm = base_bm
  for f in bm.faces: f.material_index = 0
  for p, nrm in cuts:
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    r = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=Vector(p), plane_no=Vector(nrm).normalized(), clear_outer=True)
    edges = [e for e in bm.edges if e.is_boundary]
    if edges:
      res = bmesh.ops.holes_fill(bm, edges=edges, sides=0)
      for f in res['faces']:
        f.material_index = 1
        # a shallow scoop: flake scars are concave
        c = f.calc_center_median()
        for v in f.verts: pass
  bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4 and f.material_index == 1])
  bm.normal_update(); return bm
def flake_bm(L, W, T, seed, blade=False):
  """a struck flake lying ventral face down: flat underside with the bulb near the platform (+x), ridged back,
  feather-thin edges. All flint."""
  g = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); NA, NR = 20, 6; rings = []
  ridge = g.uniform(-0.2, 0.2)
  cv = sorted(g.sample(range(NA), 5)); corners = [1.0] * NA
  for i in range(NA):   # straight edges between a few corners: struck flakes are polygons, not pebbles
    a0 = max([c for c in cv if c <= i], default=cv[-1] - NA); a1 = min([c for c in cv if c > i], default=cv[0] + NA); t_ = (i - a0) / max(1, a1 - a0)
    corners[i] = 1.0 - 0.22 * math.sin(math.pi * t_)
  for k in range(1, NR + 1):
    rr = k / NR; ring = []
    for i in range(NA):
      a = 2 * math.pi * i / NA; ex = (1 + 0.12 * math.sin(3 * a + seed) + 0.06 * math.sin(7 * a + seed * 2)) * corners[i]; x = L / 2 * rr * math.cos(a) * ex; y = W / 2 * rr * math.sin(a) * ex
      if blade: y *= 1 - 0.3 * (x / L + 0.5) ** 2
      top = T * (1 - rr ** 1.4) * (1 - 0.8 * min(1, abs(y / (W / 2) - ridge))) * (0.6 + 0.4 * (x / L + 0.5)) + 0.0004
      bot = 0.0012 * math.exp(-((x - L * 0.38) ** 2 + y ** 2) / (0.006 ** 2)) * (1 - rr)   # bulb of percussion
      ring.append((bm.verts.new((x, y, top + bot)), bm.verts.new((x, y, bot if rr < 1 else 0.0004))))
    rings.append(ring)
    if k == NR:
      for i in range(NA): ring[i][0].co.z = ring[i][1].co.z = 0.0003
  ct, cb = bm.verts.new((0, 0, T + 0.0004)), bm.verts.new((0, 0, 0.0))
  for i in range(NA):
    j = (i + 1) % NA; bm.faces.new((ct, rings[0][i][0], rings[0][j][0])); bm.faces.new((cb, rings[0][j][1], rings[0][i][1]))
  for k in range(NR - 1):
    for i in range(NA):
      j = (i + 1) % NA
      bm.faces.new((rings[k][i][0], rings[k + 1][i][0], rings[k + 1][j][0], rings[k][j][0])); bm.faces.new((rings[k][i][1], rings[k][j][1], rings[k + 1][j][1], rings[k + 1][i][1]))
  bmesh.ops.remove_doubles(bm, verts=[v for r in rings[-1:] for p in r for v in p], dist=0.0002)
  for f in bm.faces:
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.08 + 0.5, l.vert.co.y / 0.08 + 0.5)
  bm.normal_update(); return bm
def m_hide_pad(): return mat_once('cp_hidepad', lambda: cp_scan('smoked hide pad', 'brown_leather', rough_min=0.65, sat=0.6, target=(0.36, 0.27, 0.19)))
def hide_pad_bm(W, D, T, seed):
  g = random.Random(seed); out = []
  for k in range(48):
    a = 2 * math.pi * k / 48; r = 1 + 0.06 * math.sin(3 * a + seed) + 0.04 * math.sin(7 * a) + 0.03 * g.uniform(-1, 1)
    c, s = math.cos(a), math.sin(a); e = max(abs(c), abs(s)); out.append((W / 2 * c / e ** 0.6 * r * 0.9, D / 2 * s / e ** 0.6 * r * 0.9))
  bm = bmesh.new(); uv = bm.loops.layers.uv.new(); bot = [bm.verts.new((x, y, 0)) for x, y in out]; top = [bm.verts.new((x, y, T)) for x, y in out]
  for f in (bm.faces.new(bot[::-1]), bm.faces.new(top)):
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.5, l.vert.co.y / 0.5)
  for i in range(len(out)):
    f = bm.faces.new((bot[i], bot[(i + 1) % len(out)], top[(i + 1) % len(out)], top[i]))
    for l in f.loops: l[uv].uv = (l.vert.co.x / 0.5 + l.vert.co.y / 0.5, l.vert.co.z / 0.5)
  bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.normal_update(); return bm

@recipe
def r_knapping_kit():
  # A knapper's working kit (catalog small_props I 'flint cores, flakes'): a smoked hide pad that saves the thigh,
  # a flint nodule worked down to a core (chalky cortex on one side, flake scars over the rest), a quartzite
  # hammerstone pitted at its striking end, an antler billet for the finer strokes, a scatter of struck flakes
  # and two finished blades laid apart, ready for hafting.
  T = 0.004; pad = mesh_obj(ID + '_pad', hide_pad_bm(0.52, 0.42, T, 1200), m_hide_pad(), uv=False); finish_static([pad])
  fl, cx = m_flint(), m_cortex()
  core = content('flint_core', 'flint core', 'tool', ['hold', 'knap', 'carry'], ROOT, (-0.07, 0.05, 0))
  bm = cp_rock(0.065, 0.05, 0.045, 1210, lump=0.3, sub=3, flat=0.2)
  cuts = []
  for k in range(28):
    a = 2 * math.pi * k / 28 + rnd.uniform(-0.12, 0.12); tilt = rnd.uniform(-0.3, 0.9)
    nrm = Vector((math.cos(a) * math.cos(tilt), math.sin(a) * math.cos(tilt) * 1.2, math.sin(tilt) + 0.2)).normalized()
    if nrm.x < -0.7 and nrm.z > 0.2: continue   # keep a patch of cortex on the back (a worked core is mostly scars)
    cuts.append((nrm * rnd.uniform(0.034, 0.043) + Vector((0, 0, 0.045)), nrm))
  cuts.append((Vector((0, 0, 0.078)), Vector((0.25, 0.1, 1))))   # the striking platform
  bm = knap_bm(bm, cuts, 1211); place_bm(bm, (0, 0, T - zmin_bm(bm) + 0.0003), rz=0.6)
  co_ = mesh_multi(core.name + '_core', bm, [cx, fl], parent=core)
  for p_ in co_.data.polygons: p_.use_smooth = p_.material_index == 0   # flake scars are flat and meet in sharp ridges
  c_use(core, 'knap', (0, 0, 0.09), tool='hammerstone or antler billet'); c_use(core, 'hold', (0, 0, 0.05), grip='one_hand')
  hs = content('hammerstone', 'quartzite hammerstone', 'tool', ['hold', 'strike', 'carry'], ROOT, (0.14, 0.1, 0))
  bm = cp_rock(0.042, 0.034, 0.03, 1220, lump=0.08, flat=0.3); place_bm(bm, (0, 0, T - zmin_bm(bm) + 0.0003), rz=-0.4)
  mesh_multi(hs.name + '_stone', bm, [m_stone('quartzite')], parent=hs); c_use(hs, 'hold', (0, 0, 0.05), grip='one_hand'); c_use(hs, 'strike', (0.04, 0, 0.03))
  ab = content('antler_billet', 'antler billet', 'tool', ['hold', 'press', 'strike'], ROOT, (0.13, -0.08, 0))
  pts = [Vector((-0.09 + 0.18 * k / 10, 0.012 * math.sin(math.pi * k / 10), 0)) for k in range(11)]
  bm = bm_tube(pts, 0.014, seg=14)
  for v in bm.verts:   # tapering toward the tine tip, burr knobbled at the butt
    u = (v.co.x + 0.09) / 0.18; v.co.y = pts[0].y + (v.co.y - 0.012 * math.sin(math.pi * u)) * (1.15 - 0.55 * u) + 0.012 * math.sin(math.pi * u); v.co.z *= (1.15 - 0.55 * u); v.co += Vector((0, 0, 0)) + 0.0015 * noise.noise(v.co * 200) * Vector((0, 1, 1))
  place_bm(bm, (0, 0, T - zmin_bm(bm) + 0.0003), rz=0.35)
  def antler_m():
    n = 256; g = _cg(125); x = np.mgrid[0:n, 0:n][1] / n; groove = np.abs(np.sin(2 * math.pi * (x * 14 + 0.6 * _wn(n, 3, g)))) ** 0.4; pearl = np.clip(_wn(n, 40, g) - 0.8, 0, 1)
    col = np.array((0.1, 0.07, 0.045))[None, None] * (0.7 + 0.3 * groove[..., None]) * (1 + 0.3 * _fbm(n, g)[..., None]) + pearl[..., None] * np.array((0.08, 0.07, 0.05))
    return cp_mat('antler bone', col.astype(np.float32), np.full((n, n), 0.6, np.float32), h=groove + pearl, bump=2.5, spec=0.3, tile=0.06)
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (math.atan2(l.vert.co.z, l.vert.co.y) * 0.014 / 0.06, l.vert.co.x / 0.06)
  mesh_multi(ab.name + '_antler', bm, [mat_once('cp_antler', antler_m)], parent=ab, uv=False); c_use(ab, 'hold', (0, 0, 0.03), grip='one_hand')
  fk = content('flakes', 'struck flint flakes', 'tool', ['hold', 'cut', 'scrape'], ROOT, (0, 0, 0))
  bm = bmesh.new(); spots = []
  for k in range(9):
    for _ in range(40):
      a = rnd.uniform(0, 6.28); rr = rnd.uniform(0.06, 0.19); x, y = -0.07 + rr * math.cos(a), 0.03 + rr * 0.8 * math.sin(a)
      if abs(x) < 0.23 and abs(y) < 0.17 and all(math.hypot(x - px, y - py) > 0.045 for px, py in spots) and math.hypot(x - 0.14, y - 0.1) > 0.07 and math.hypot(x - 0.13, y + 0.08) > 0.11: break
    spots.append((x, y)); f_ = flake_bm(rnd.uniform(0.028, 0.05), rnd.uniform(0.022, 0.035), rnd.uniform(0.004, 0.007), 1230 + k)
    place_bm(f_, (x, y, T + 0.0003), rz=rnd.uniform(0, 6.28)); bm_merge(bm, f_)
  o_ = mesh_obj(fk.name + '_flakes', bm, fl, parent=fk, uv=False)
  for p_ in o_.data.polygons: p_.use_smooth = False
  bl = content('blades', 'flint blades', 'tool', ['hold', 'cut', 'scrape', 'haft'], ROOT, (0, 0, 0))
  bm = bmesh.new()
  for k, (x, y, rz) in enumerate(((-0.17, -0.12, 0.15), (-0.1, -0.135, 0.05))):
    f_ = flake_bm(0.085, 0.022, 0.0055, 1250 + k, blade=True); place_bm(f_, (x, y, T + 0.0003), rz=rz); bm_merge(bm, f_)
  o_ = mesh_obj(bl.name + '_blades', bm, fl, parent=bl, uv=False)
  for p_ in o_.data.polygons: p_.use_smooth = False; c_use(bl, 'hold', (-0.13, -0.13, 0.02), grip='fingers')
  use_point('knap', (-0.07, 0.05, 0.1), 'knap', target=core.name, sit='cross-legged, pad on the thigh')
  use_point('hold', (0.14, 0.1, 0.06), 'hold', target=hs.name)
  META.update(cue='knap_flint', era='I', type='knapping_kit', mass_kg=2.2, front=[0, -1], area_m=[0.52, 0.42])

# ---------------------------------------------------------------- bead string (small_props I 'shell and bead strings')
def m_shell_bead():
  def mk():
    n = 128; g = _cg(131); f = _fbm(n, g); ring = np.sin(np.hypot(*(np.mgrid[0:n, 0:n] / n - 0.5)) * 60) * 0.5 + 0.5
    col = np.array((0.50, 0.45, 0.37))[None, None] * (1 + 0.12 * f[..., None] - 0.08 * ring[..., None])
    return cp_mat('shell bead', col.astype(np.float32), np.full((n, n), 0.45, np.float32), h=ring * 0.3 + f * 0.2, bump=0.6, spec=0.35, tile=0.01)
  return mat_once('cp_shellbead', mk)
def m_periwinkle():
  def mk():
    n = 128; g = _cg(132); v = np.mgrid[0:n, 0:n][0] / n; band = np.sin(2 * math.pi * v * 9) * 0.5 + 0.5
    col = np.array((0.09, 0.075, 0.06))[None, None] * (0.7 + 0.5 * band[..., None]) * (1 + 0.2 * _fbm(n, g)[..., None])
    return cp_mat('periwinkle shell', col.astype(np.float32), np.full((n, n), 0.4, np.float32), h=band * 0.3, bump=0.8, spec=0.35, tile=0.02)
  return mat_once('cp_peri', mk)
@recipe
def r_bead_string():
  # A necklace (catalog small_props I 'shell and bead strings'): a two-ply sinew cord tied in a loop, strung along
  # its front half with ground shell disc beads, pierced periwinkle shells traded up from the coast, and three
  # red deer canines bored through the root at the centre. Laid on the ground in a loose oval as it was taken off.
  N = 220; pts = []
  for k in range(N):
    a = 2 * math.pi * k / N; r = 1 + 0.06 * math.sin(3 * a + 0.5) + 0.04 * math.sin(5 * a + 1.3)
    pts.append(Vector((0.12 * r * math.cos(a), 0.085 * r * math.sin(a), 0)))
  per = [0.0]
  for k in range(1, N + 1): per.append(per[-1] + (pts[k % N] - pts[k - 1]).length)
  P = per[-1]
  def at(s):   # point and tangent at arc length s along the loop
    s %= P; k = max(0, min(N - 1, int(np.searchsorted(per, s, side='right')) - 1)); t = (s - per[k]) / max(1e-9, per[k + 1] - per[k])
    p0, p1 = pts[k], pts[(k + 1) % N]; return p0.lerp(p1, t), (p1 - p0).normalized()
  # the strung run: centre at the front (-y), half the loop
  # 14 Dec: strung all the way round with fuller disc beads (real strings in photos are packed loops; the half-strung
  # thin cord read as atypical, rank 0)
  s0 = per[int(N * 0.75)]; run = []; s = s0 - P * 0.47
  mid = ['peri', 'disc', 'disc', 'peri', 'disc', 'tooth', 'disc', 'tooth', 'disc', 'tooth', 'disc', 'peri', 'disc', 'disc', 'peri']
  size = {'disc': (0.0055, 0.0034), 'peri': (0.0075, 0.012), 'tooth': (0.007, 0.012)}
  side = []; tot = sum(size[k][1] + 0.0004 for k in mid)
  while tot + 2 * (size['disc'][1] + 0.0004) < P * 0.94:
    side.append('peri' if len(side) % 9 == 8 else 'disc'); tot += 2 * (size[side[-1]][1] + 0.0004)
  seq = side[::-1] + mid + side
  for kind in seq:
    r_, l_ = size[kind]; s += l_ / 2; run.append((kind, s)); s += l_ / 2 + 0.0004
  bm = bmesh.new(); hz = {}
  for kind, s in run:
    p, t = at(s); r_, l_ = size[kind]; q = Vector((0, 0, 1)).rotation_difference(t)
    if kind == 'disc':
      b_ = bm_lathe([(0.0011, -l_ / 2), (r_ * 0.92, -l_ / 2), (r_, 0), (r_ * 0.92, l_ / 2), (0.0011, l_ / 2), (0.0011, -l_ / 2)], 14)
      cz = r_; mi = 0
    elif kind == 'peri':   # lying on its side, the cord through the hole in its body whorl
      b_ = bm_lathe([(0, -0.006), (0.004, -0.0045), (0.0068, -0.0005), (0.006, 0.003), (0.0035, 0.0055), (0.0012, 0.0075), (0, 0.008)], 16, lambda tt, z, rr: rr * (1 + 0.06 * math.sin(3 * tt + z * 900)))
      cz = 0.0068 * 0.9; mi = 1
    else:   # canine: a curved cone, root toward the cord, crown pointing out of the loop
      b_ = bm_lathe([(0, 0.0), (0.0035, 0.002), (0.0045, 0.008), (0.0042, 0.014), (0.0028, 0.02), (0, 0.024)], 14)
      for v in b_.verts: v.co.x += 0.0025 * (v.co.z / 0.024) ** 2; v.co.y *= 0.75
      bmesh.ops.rotate(b_, verts=b_.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi / 2, 3, 'X'))   # crown along -y (local), outward
      cz = 0.0045 * 0.75; mi = 2
    if kind != 'tooth':
      bmesh.ops.rotate(b_, verts=b_.verts, cent=(0, 0, 0), matrix=q.to_matrix())
    else:
      out_ = Vector((p.x, p.y, 0)).normalized(); rz = math.atan2(out_.y, out_.x) + math.pi / 2
      bmesh.ops.rotate(b_, verts=b_.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(rz, 3, 'Z'))
    zmin = min(v.co.z for v in b_.verts); bmesh.ops.translate(b_, verts=b_.verts, vec=(p.x, p.y, -zmin))
    for f in b_.faces: f.material_index = mi
    hz[s] = -zmin; bm_merge(bm, b_)
  # the cord: two strands twisted round the loop, lifted to each bead's hole and lying on the ground between
  rc = 0.0009; ss = np.linspace(0, P, 900, endpoint=False); keys = np.array(sorted(hz)); vals = np.array([hz[k] for k in keys])
  def cz_at(s):
    d = np.abs(((keys - s) + P / 2) % P - P / 2); w = np.exp(-(d / 0.004) ** 2); return max(rc * 1.9, float((w * vals).max()) if len(keys) else 0)
  for strand in (0, 1):
    path = []
    for s in ss:
      p, t = at(s); nrm = t.cross(Vector((0, 0, 1))).normalized(); ph = s / 0.004 * 2 * math.pi + strand * math.pi
      path.append(Vector((p.x, p.y, cz_at(s))) + nrm * rc * 0.9 * math.cos(ph) + Vector((0, 0, rc * 0.9 * math.sin(ph))))
    path.append(path[0])
    tb = bm_tube(path, rc, seg=6, caps=False)
    for f in tb.faces: f.material_index = 3
    bm_merge(bm, tb)
  # the knot at the back
  p, t = at(per[int(N * 0.25)]); kn = cp_rock(0.004, 0.003, 0.0025, 1310, lump=0.3, sub=2); place_bm(kn, (p.x, p.y, 0))
  for f in kn.faces: f.material_index = 3
  bm_merge(bm, kn)
  cord = mat_once('cp_sinew', lambda: cp_mat('sinew cord', (np.array((0.2, 0.14, 0.075))[None, None] * (1 + 0.3 * _fbm(64, _cg(133))[..., None])).astype(np.float32), np.full((64, 64), 0.6, np.float32), spec=0.3, tile=0.01))
  tooth = mat_once('cp_tooth', lambda: cp_mat('deer tooth', (np.array((0.42, 0.36, 0.26))[None, None] * (1 + 0.15 * _fbm(64, _cg(134))[..., None])).astype(np.float32), np.full((64, 64), 0.4, np.float32), spec=0.4, tile=0.02))
  o = mesh_multi(ID + '_necklace', bm, [m_shell_bead(), m_periwinkle(), tooth, cord]); finish_static([o])
  use_point('wear', (0, 0, 0.01), 'wear', on='neck', length_m=round(P, 3))
  use_point('take_off', (0, -0.09, 0.01), 'take_off', grip='two_hands')
  META.update(era='I', type='jewellery', mass_kg=0.06, front=[0, -1], area_m=[0.26, 0.19], worn='neck')

# ---------------------------------------------------------------- tally sticks (small_props I 'tally sticks')
def notched_bm(L, r, notches, seed, depth=0.0035, hw=0.0022, flat=False, NS=None):
  """a stick (or a split half, flat face up) along x with V notches cut across its top. Material 0 bark/surface,
  1 end grain, 2 fresh cut wood in the notches"""
  NS = NS or int(L / 0.0011); NA = 16; g = random.Random(seed); bm = bmesh.new(); uv = bm.loops.layers.uv.new(); rows = []
  for i in range(NS + 1):
    x = -L / 2 + L * i / NS; dn = min([abs(x - xn) for xn in notches] or [1]); dep = depth * max(0, 1 - dn / hw)
    taper = 1 - 0.18 * (x / L + 0.5) ** 2; row = []
    for k in range(NA):
      a = 2 * math.pi * k / NA; up = math.cos(a - math.pi / 2)
      rr = r * taper * (1 + 0.03 * math.sin(3 * a + seed + x * 20))
      y, z = rr * math.cos(a), rr * math.sin(a)
      if flat: z = max(z, -r * 0.15)   # split face down: it lies still
      if up > 0.25: z -= dep * (up - 0.25) / 0.75
      row.append(bm.verts.new((x, y, z + (r if not flat else r))))
    rows.append((row, dep))
  for i in range(NS):
    for k in range(NA):
      f = bm.faces.new((rows[i][0][k], rows[i][0][(k + 1) % NA], rows[i + 1][0][(k + 1) % NA], rows[i + 1][0][k]))
      a = 2 * math.pi * (k + 0.5) / NA
      if max(rows[i][1], rows[i + 1][1]) > depth * 0.15 and math.cos(a - math.pi / 2) > 0.3: f.material_index = 2
      elif flat and math.sin(a) < -0.2: f.material_index = 2
      for l, (ii, kk) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))): l[uv].uv = (kk / NA * 2 * math.pi * r / 0.3, (-L / 2 + L * ii / NS) / 0.3)
  for row, idx in ((rows[0][0], 0), (rows[-1][0], 1)):
    c = bm.verts.new(sum((v.co for v in row), Vector()) / NA)
    for k in range(NA):
      f = bm.faces.new((row[(k + 1) % NA], row[k], c) if idx == 0 else (row[k], row[(k + 1) % NA], c)); f.material_index = 1
      for l in f.loops: l[uv].uv = (0.5 + (l.vert.co.y) / (2.1 * r), 0.5 + (l.vert.co.z - r) / (2.1 * r))
  bm.normal_update(); return bm
@recipe
def r_tally_sticks():
  # Counting sticks (catalog small_props I 'tally sticks'): a hazel rod with four runs of notches cut across its
  # top (a count of moons, or of what is owed), a split hazel tally lying on its split face with nicks across
  # its round back, and a deer rib with fine incised strokes in groups. Laid together on the ground.
  bark, eg = m_bark(), m_endgrain(); fresh = m_wood('rough_wood', 'fresh cut hazel', target=(0.62, 0.52, 0.36))
  parts = []
  xs = [-0.11 + 0.0075 * i for i in range(7)] + [-0.03 + 0.0075 * i for i in range(5)] + [0.035 + 0.0075 * i for i in range(9)] + [0.12 + 0.0075 * i for i in range(3)]
  bm = notched_bm(0.33, 0.0105, xs, 1400); place_bm(bm, (0, -0.05, 0), rz=0.06)
  parts.append(mesh_multi(ID + '_hazel_tally', bm, [bark, eg, fresh], uv=False))
  xs2 = [-0.09 + 0.012 * i for i in range(14)]
  bm = notched_bm(0.24, 0.012, xs2, 1401, depth=0.003, hw=0.0018, flat=True); place_bm(bm, (0.02, 0.035, -0.0102), rz=-0.12)
  parts.append(mesh_multi(ID + '_split_tally', bm, [bark, eg, fresh], uv=False))
  # the rib: a flattened, gently curved bone slab with grouped strokes cut into its face
  rib = bmesh.new(); NX, NY = 220, 6; W, Lr, T = 0.026, 0.21, 0.007; top = []; bot = []; uv = rib.loops.layers.uv.new()
  strokes = [-0.08 + 0.006 * i + 0.012 * (i // 5) for i in range(20)]
  for i in range(NX + 1):
    x = -Lr / 2 + Lr * i / NX; bend = 0.012 * (1 - (2 * x / Lr) ** 2); w = W * (1 - 0.3 * (2 * x / Lr) ** 4)
    dn = min(abs(x - s_) for s_ in strokes); cut = 0.0012 * max(0, 1 - dn / 0.0009)
    rt = []; rb_ = []
    for j in range(NY + 1):
      y = (j / NY - 0.5) * w; e = 1 - (2 * j / NY - 1) ** 2
      rt.append(rib.verts.new((x, y + bend, T * (0.55 + 0.45 * e) - cut * e))); rb_.append(rib.verts.new((x, y + bend, 0)))
    top.append(rt); bot.append(rb_)
  for i in range(NX):
    for j in range(NY):
      for f in (rib.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1])), rib.faces.new((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]))):
        for l in f.loops: l[uv].uv = (l.vert.co.x / 0.1, l.vert.co.y / 0.1)
    for f in (rib.faces.new((top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0])), rib.faces.new((top[i + 1][NY], bot[i + 1][NY], bot[i][NY], top[i][NY]))):
      for l in f.loops: l[uv].uv = (l.vert.co.x / 0.1, l.vert.co.z / 0.1)
  for c_, rng in ((top[0], 0), (top[-1], 1)):
    b_ = bot[0] if rng == 0 else bot[-1]
    for j in range(NY):
      f = rib.faces.new((c_[j + 1], c_[j], b_[j], b_[j + 1]) if rng == 0 else (c_[j], c_[j + 1], b_[j + 1], b_[j]))
      for l in f.loops: l[uv].uv = (l.vert.co.y / 0.1, l.vert.co.z / 0.1)
  rib.normal_update(); place_bm(rib, (0.01, 0.1, 0), rz=0.1)
  parts.append(mesh_multi(ID + '_rib_tally', rib, [m_bone('dry')], uv=False)); finish_static(parts)
  use_point('count', (0, -0.05, 0.03), 'count', target=ID + '_hazel_tally', tool='flint blade', notch=True)
  use_point('hold', (0, 0.035, 0.03), 'hold', grip='one_hand')
  META.update(era='I', type='tally_stick', mass_kg=0.15, front=[0, -1], area_m=[0.34, 0.2])

# ---------------------------------------------------------------- era II farm and shrine (buildings thread, 12 Dec)
def heap_bm(rx, ry, z0, h, seed, seg=40, rings=6, box=False):
  """a settled heap of loose grain: flat base at z0, crowned top `h` high (pours to ~25 deg), a little uneven;
  box=True fills a rectangle (a bin): grain levelled by the scoop, barely crowned, up against the walls"""
  rng_ = random.Random(seed); ph = [rng_.uniform(0, 6.28) for _ in range(3)]; bm = bmesh.new(); rows = []
  def rim(t):
    if not box: return rx * math.cos(t), ry * math.sin(t)
    c, s_ = math.cos(t), math.sin(t); k = 1.0 / max(abs(c) / rx, abs(s_) / ry); return k * c, k * s_
  base = [bm.verts.new((*rim(2 * math.pi * k / seg), z0)) for k in range(seg)]; rows.append(base)
  for i in range(1, rings + 1):
    f = 1 - i / (rings + 1); t_ = [2 * math.pi * k / seg for k in range(seg)]
    rows.append([bm.verts.new((rim(t)[0] * f, rim(t)[1] * f, z0 + (0.88 * h if box else 0) + (0.12 if box else 1.0) * h * (1 - f ** (2.0 if box else 1.6)) + (0.02 if box else 0.12) * h * math.sin(2 * t + ph[0]) * f + 0.004 * math.sin(7 * t + ph[1]))) for t in t_])
  top = bm.verts.new((0, 0, z0 + h))
  for j in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  for k in range(seg): bm.faces.new((rows[-1][k], rows[-1][(k + 1) % seg], top))
  bm.faces.new(list(reversed(base)))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

@recipe
def r_offering_stone():
  # Era II shrine altar (original): one block of local stone dressed square by pick and maul, 1.0 x 0.6 x 0.7 m, its
  # faces left with pick marks and the arrises softened by hands; a shallow oval hollow worked into the top (0.42 x
  # 0.26 m, 5 cm deep) holds the day's offering: a handful of barley and a small clay cup of milk. Set 4 cm into the
  # trodden floor of the shrine.
  SX, SY, H, nx, ny = 1.0, 0.6, 0.7, 40, 24; parts = []
  rng_ = random.Random(SEED + 11)
  stone = cp_scan('dressed altar stone', 'rock_face_03', rough_min=0.6, sat=0.3, target=(0.40, 0.39, 0.37))
  hx, hy, hd = 0.21, 0.13, 0.05
  def top_z(x, y):
    q = (x / hx) ** 2 + (y / hy) ** 2; dish = hd * (1 - q) ** 1.4 if q < 1 else 0.0
    return H - dish + 0.0025 * noise.noise(Vector((x * 9, y * 9, 1.3)))
  # 13 Dec: the old block was a crisp cuboid (read as a box, not a worked stone). Now a squared superellipse
  # outline (n 5), a little out of true, arrises rounded off r 5.5 cm by years of hands, sides batter in 3 cm to the top
  RA, NE, seg, nr = 0.055, 5.0, 112, 14
  def outline(a, z):
    c, s_ = math.cos(a), math.sin(a); bat = 0.03 * (z / H)
    ex = (SX / 2 - bat) * math.copysign(abs(c) ** (2 / NE), c); ey = (SY / 2 - bat) * math.copysign(abs(s_) ** (2 / NE), s_)
    w = 1 + 0.018 * noise.noise(Vector((math.cos(a) * 2.1, math.sin(a) * 2.1, z * 3 + 0.7)))
    return ex * w, ey * w
  def round_in(z):   # inset of the rounded arris at height z
    t = z - (H - RA); return 0.0 if t <= 0 else RA - math.sqrt(max(0.0, RA * RA - t * t))
  bm = bmesh.new(); rows = []
  for z in [-0.04, 0.1, 0.25, 0.4, 0.55, H - RA] + [H - RA + RA * math.sin(math.pi / 2 * k / 5) for k in range(1, 5)]:
    row = []
    for k in range(seg):
      a = 2 * math.pi * k / seg; x, y = outline(a, z); L_ = math.hypot(x, y); ins = round_in(z) + 0.004 * noise.noise(Vector((x * 11, y * 11, z * 11)))
      row.append(bm.verts.new((x * (1 - ins / L_), y * (1 - ins / L_), z)))
    rows.append(row)
  zt = H - RA + RA * math.sin(math.pi / 2 * 4 / 5); f0 = 1 - (RA - math.sqrt(max(0, RA * RA - (zt - H + RA) ** 2))) / (SY / 2)
  for j in range(1, nr + 1):   # the top: rings in to the middle, following the worn crown and the worked hollow
    f = f0 * (1 - j / (nr + 0.5)); row = []
    for k in range(seg):
      a = 2 * math.pi * k / seg; x, y = outline(a, H); x, y = x * f, y * f
      row.append(bm.verts.new((x, y, top_z(x, y))))
    rows.append(row)
  for j in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[j][k], rows[j][(k + 1) % seg], rows[j + 1][(k + 1) % seg], rows[j + 1][k]))
  ctr = bm.verts.new((0, 0, top_z(0, 0)))
  for k in range(seg): bm.faces.new((rows[-1][k], rows[-1][(k + 1) % seg], ctr))
  bm.faces.new(list(reversed(rows[0]))); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  parts.append(mesh_obj(ID + '_block', bm, stone, grain=None)); finish_static(parts)
  # the offering: barley in the hollow, a clay cup of milk beside it on the top
  off = content('offering_grain', 'offering of barley', 'ingredient', ['take', 'add', 'eat'], ROOT, (-0.03, 0, H - hd + 0.0))
  hb = heap_bm(0.085, 0.06, 0.0, 0.028, SEED + 5)
  for v in hb.verts:   # follow the dish under the heap: the grain lies on the worked stone, no gap, nothing sunk
    x, y = v.co.x - 0.03, v.co.y; v.co.z += top_z(x, y) - (H - hd) + (0.0 if v.co.z > 0.0005 else 0.0004)
  mesh_obj(off.name + '_barley', hb, grain_mat('barley'), parent=off)
  cup = content('offering_milk', 'clay cup of milk', 'drink', ['take', 'open', 'pour', 'drink'], ROOT, (0.34, -0.05, H + 0.0005), litres=0.15)
  clay = mat_once('clay cup', lambda: cp_scan('fired clay cup', 'clay_floor_001', rough_min=0.7, sat=0.6, target=(0.46, 0.30, 0.20)))
  mesh_obj(cup.name + '_cup', bm_lathe([(0, 0), (0.03, 0), (0.034, 0.005), (0.042, 0.06), (0.045, 0.075), (0.04, 0.075), (0.037, 0.062), (0.028, 0.008), (0, 0.008)], 36), clay, parent=cup)
  milk = mat_once('milk', lambda: flat_mat('white milk liquid', (0.80, 0.79, 0.74), rough=0.25, spec=0.5))
  mesh_obj(cup.name + '_milk', bm_lathe([(0, 0.008), (0.028, 0.008), (0.0352, 0.05), (0, 0.05)], 36), milk, parent=cup)
  c_use(cup, 'take', (0, 0, 0.04), grip='one_hand')
  use_point('place', (0, 0, H - hd + 0.01), 'place', surface=[2 * hx, 2 * hy], height=round(H - hd, 3), holds='offering')
  use_point('place_top', (0.3, 0, H), 'place', surface=[0.3, 0.45], height=H)
  use_point('pray', (0, -0.75, 0.0), 'pray', facing=[0, 1], kneel=True, stand_m=0.75)
  META.update(era='II', type='altar', mass_kg=round(SX * SY * H * 2500), front=[0, -1], bedded_m=0.04, planted_m=0.04, area_m=[SX, SY])

@recipe
def r_grain_bin():
  # Era II farm grain bin (original): four squared oak corner posts on stone pads, side boards of riven oak
  # pegged on the inside of the posts, a slatted floor raised off the ground on the pads (dry, mice kept out), and
  # a two-board lid hinged on the back with leather straps that opens until it leans back on the posts. 1.0 x 0.8 x 1.0 m; filled with
  # hulled barley two-thirds up, a carved wooden scoop lying on the grain.
  L, D, H, T, P = 1.0, 0.8, 1.0, 0.025, 0.07; parts = []
  oak = m_wood('rough_wood', 'riven oak boards', target=(0.40, 0.31, 0.22)); post_m = m_wood('rough_wood', 'squared oak posts', target=(0.36, 0.28, 0.20))
  for sx in (-1, 1):
    for sy in (-1, 1):
      parts.append(mesh_obj(ID + '_post%d%d' % (sx, sy), bm_box(P, P, H - 0.1, (sx * (L / 2 - P / 2), sy * (D / 2 - P / 2), 0.1 + (H - 0.1) / 2), bevel=0.006), post_m, grain=2))
      pad = cp_rock(0.065, 0.06, 0.05, 700 + 2 * sx + sy, lump=0.12, flat=0.5); zl = zmin_bm(pad)
      place_bm(pad, (sx * (L / 2 - P / 2), sy * (D / 2 - P / 2), -zl)); top = max(v.co.z for v in pad.verts)
      for v in pad.verts:
        if v.co.z > top - 0.012: v.co.z = 0.1   # the post sits on a flat-dressed top
      parts.append(mesh_multi(ID + '_pad%d%d' % (sx, sy), pad, [m_stone('grey')]))
  zb = 0.1 + 0.03; nb = 6; bh = (H - zb) / nb
  for k in range(nb):   # side boards, each a little uneven, butted edge to edge
    z = zb + bh * (k + 0.5); j = 0.002 * (k % 2)
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_board_y%d_%d' % (sy, k), bm_box(L - 2 * P, T, bh - 0.003, (0, sy * (D / 2 - P / 2 - T / 2 + j), z), bevel=0.003), oak, grain=0))
    for sx in (-1, 1): parts.append(mesh_obj(ID + '_board_x%d_%d' % (sx, k), bm_box(T, D - 2 * P, bh - 0.003, (sx * (L / 2 - P / 2 - T / 2 + j), 0, z), bevel=0.003), oak, grain=1))
  for k in range(6): parts.append(mesh_obj(ID + '_floor%d' % k, bm_box((L - 2 * P - 2 * T) / 6 - 0.006, D - 2 * P - 2 * T, 0.03, (-(L - 2 * P - 2 * T) / 2 + (k + 0.5) * (L - 2 * P - 2 * T) / 6, 0, 0.115), bevel=0.003), oak, grain=1))
  finish_static(parts)
  lid = empty(ID + '_lid', (0, D / 2, H), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -86, 'mass_kg': 14, 'stay': 'leans back against the posts', 'hinge': 'leather straps'})
  for k in range(2): mesh_obj(ID + '_lid_board%d' % k, bm_box(L / 2 + 0.01, D + 0.03, 0.03, ((k - 0.5) * (L / 2 + 0.01), -D / 2 - 0.0, 0.015), bevel=0.004), oak, parent=lid, grain=1)
  for sx in (-1, 1): mesh_obj(ID + '_lid_batten%d' % sx, bm_box(0.06, D - 2 * P - 2 * T - 0.04, 0.025, (sx * (L / 2 - 0.15), -D / 2, -0.0125), bevel=0.003), oak, parent=lid, grain=1)
  mesh_obj(ID + '_lid_grip', bm_box(0.14, 0.03, 0.025, (0, -D - 0.0, 0.0425), bevel=0.008), oak, parent=lid, grain=0)
  # grain: barley to two-thirds, crowned in the middle, against the walls at the sides
  fill = 0.6; zf = 0.13; ri_x, ri_y = L / 2 - P - T - 0.002, D / 2 - P - T - 0.002
  g = content('barley', 'hulled barley', 'ingredient', ['scoop', 'store', 'cook', 'sow', 'feed'], ROOT, (0, 0, zf), mass_kg=round((2 * ri_x) * (2 * ri_y) * (H - zf) * fill * 620), fill=fill)
  gb = heap_bm(ri_x, ri_y, 0.0, (H - zf) * fill, SEED + 9, seg=64, box=True)
  from mathutils.bvhtree import BVHTree as _BVH
  sx0, sy0 = 0.12, -0.05; tr_ = _BVH.FromBMesh(gb)
  hz = [tr_.ray_cast(Vector((sx0 + dx, sy0 + dy, 2.0)), Vector((0, 0, -1)))[0] for dx in (-0.04, 0, 0.04) for dy in (-0.04, 0, 0.04)]
  zs_ = zf + max(h.z for h in hz if h is not None)   # the scoop lies on the levelled grain (its base on the highest grain under it)   # the scoop lies on the grain where it is (its base on the highest grain under it)
  mesh_obj(g.name + '_grain', gb, grain_mat('barley'), parent=g)
  gtop = zf + (H - zf) * fill
  sc_ = content('scoop', 'carved wooden scoop', 'tool', ['scoop', 'hold', 'pour'], ROOT, (sx0, sy0, zs_ - 0.004))
  sb = bm_lathe([(0, 0), (0.05, 0.0), (0.075, 0.02), (0.085, 0.05), (0.08, 0.05), (0.07, 0.022), (0.047, 0.006), (0, 0.006)], 36, lambda t, z, r: r * (1.0 if math.cos(t) < 0.7 else 0.9))
  mesh_obj(sc_.name + '_bowl', sb, m_wood('fine_grained_wood', 'carved scoop wood', target=(0.50, 0.38, 0.26)), parent=sc_, grain=None)
  mesh_obj(sc_.name + '_handle', bm_taper_leg((0.075, 0, 0.022), (0.21, 0, 0.026), 0.014, 0.011, round_=True, seg=10), m_wood('fine_grained_wood', 'carved scoop wood', target=(0.50, 0.38, 0.26)), parent=sc_)
  c_use(sc_, 'hold', (0.15, 0, 0.06), grip='one_hand'); c_use(g, 'scoop', (0, 0, (H - zf) * fill), tool=sc_.name)
  use_point('open_lid', (0, -D / 2 - 0.45, 1.5), 'open', target='lid', reach=0.6, look='down')
  use_point('store', (0, 0, (zf + H) / 2), 'store', volume_l=round((2 * ri_x) * (2 * ri_y) * (H - zf) * 1000), holds='grain')
  use_point('scoop', (0, 0, gtop), 'scoop', target=g.name, tool=sc_.name)
  META.update(era='II', type='grain_bin', mass_kg=55, front=[0, -1], area_m=[L, D])

@recipe
def r_pottage_pot():
  # Era II hearth pot (original): a round-bellied coil-built cooking pot, blackened from the fire below the shoulder,
  # standing in a three-legged clay pot stand over the embers' edge; inside, thick barley pottage two-thirds up with a
  # carved wooden spoon resting across the rim. Pot 0.30 m across, 0.26 m tall.
  parts = []
  # 13 Dec (hh17 photo: realness -10..-12, read as an orange plastic pot on peg legs): duller reduced-fired brown-grey
  # ware, coil ridges + hand irregularity in the wall, and the pot rests on three hearth stones instead of clay pegs
  clay = cp_scan('fired clay pot', 'clay_floor_001', rough_min=0.7, sat=0.42, target=(0.33, 0.25, 0.18))   # m_fired_clay (procedural grit) tried 13 Dec: read paler and scored worse (-12.6 vs -11.5 outdoors)
  soot = mat_once('pot soot', lambda: cp_scan('sooted clay pot', 'clay_floor_001', rough_min=0.75, sat=0.08, target=(0.15, 0.14, 0.13)))
  R, Hp, T, z0 = 0.15, 0.26, 0.009, 0.07   # pot radius, height, wall, stand height under the pot
  out = [(0.0, 0.0), (0.06, 0.004), (0.12, 0.04), (R, 0.11), (R * 0.93, 0.19), (R * 0.78, 0.235), (R * 0.82, Hp - 0.006), (R * 0.84, Hp)]
  out = cr_profile(out[:-1], 5) + out[-1:]   # fine smooth rows (13 Dec: linear rows read faceted); rim kept crisp
  inn = [(R * 0.84 - T, Hp), (R * 0.80 - T, Hp - 0.008), (R * 0.76 - T, 0.235), (R * 0.93 - T, 0.19), (R - T, 0.11), (0.12 - T, 0.04 + T * 0.5), (0.06, 0.004 + T), (0.0, T)]
  inn = inn[:1] + cr_profile(inn[1:], 3)
  def _wall(t, z, r):   # hand-coiled: a little out of round, shallow coil ridges, thumb-smoothed unevenness
    return r * (1 + 0.012 * math.sin(3 * t + 0.7) * min(1, z / 0.1) + (0.0035 * math.sin(z * 2 * math.pi / 0.012) if 0.03 < z < Hp - 0.02 else 0)
                + 0.006 * noise.noise(Vector((math.cos(t) * 2.5, math.sin(t) * 2.5, z * 9))))
  pb = bm_lathe(out + inn, 128, _wall)
  for f in pb.faces:   # fire-blackened below the shoulder on the outside
    c = f.calc_center_median()
    a_ = math.atan2(c.y, c.x)
    if os.environ.get('WEATHER', '1') == '0' and c.z < 0.12 + 0.045 * math.sin(3 * a_ + 1.1) + 0.03 * noise.noise(c * 14) + 0.012 * noise.noise(c * 45) and math.hypot(c.x, c.y) > R * 0.55: f.material_index = 1
  place_bm(pb, (0, 0, z0)); parts.append(mesh_multi(ID + '_pot', pb, [clay, soot]))
  # three hearth stones carry the pot (their tops follow the pot's underside where it bears on them)
  prof_ = out[:]
  def zpot(r):
    for (r0, z0_), (r1, z1_) in zip(prof_, prof_[1:]):
      if r0 <= r <= r1 and r1 > r0: return z0 + z0_ + (z1_ - z0_) * (r - r0) / (r1 - r0)
    return None
  for k in range(3):
    a = 2 * math.pi * k / 3 + 0.3; x, y = 0.1 * math.cos(a), 0.1 * math.sin(a)
    st = cp_rock(0.055, 0.045, 0.06, 7 + k * 3, lump=0.18, sub=3); place_bm(st, (x, y, 0), rz=a)
    for v in st.verts:
      zp = zpot(math.hypot(v.co.x, v.co.y))
      if zp is not None and v.co.z > zp - 0.0005: v.co.z = zp - 0.0005
    parts.append(mesh_multi(ID + '_stone%d' % k, st, [m_stone('soot' if k == 1 else 'dark')]))
  finish_static(parts)
  # pottage: fills to 2/3, surface slightly domed, follows the inner wall
  zl = Hp * 0.62; rl = (R - T) * 0.95
  pt = content('pottage', 'barley pottage', 'food', ['stir', 'ladle', 'eat', 'cook'], ROOT, (0, 0, z0), hot=True, servings=6)
  pot_m = mat_once('pottage', lambda: flat_mat('barley pottage', (0.27, 0.19, 0.10), rough=0.45, spec=0.45))
  mesh_obj(pt.name + '_pottage', bm_lathe([(0, T + 0.0005), (0.06, 0.004 + T + 0.0005), (0.12 - T - 0.001, 0.04 + T), (rl * 0.99, zl - 0.04), (rl, zl), (rl * 0.5, zl + 0.004), (0, zl + 0.006)], 48), pot_m, parent=pt)
  sp = content('spoon', 'carved wooden spoon', 'tool', ['stir', 'hold', 'ladle'], ROOT, (0, 0, z0 + Hp))
  wd = m_wood('fine_grained_wood', 'carved spoon wood', target=(0.48, 0.36, 0.24))
  bowl = bm_lathe([(0, 0), (0.022, 0.0), (0.03, 0.012), (0.026, 0.012), (0.018, 0.004), (0, 0.004)], 24)
  place_bm(bowl, (-0.05, 0, zl - Hp + 0.003)); mesh_obj(sp.name + '_bowl', bowl, wd, parent=sp, grain=None)
  mesh_obj(sp.name + '_handle', bm_taper_leg((-0.04, 0, zl - Hp + 0.012), (0.17, 0, 0.012), 0.012, 0.009, round_=True, seg=10), wd, parent=sp)
  c_use(sp, 'hold', (0.15, 0, 0.012), grip='one_hand')
  use_point('stir', (0, 0, z0 + zl), 'stir', target=pt.name, tool=sp.name); use_point('eat', (0, 0, z0 + zl), 'eat', target=pt.name, serve='bowl')
  use_point('heat', (0, 0, 0.02), 'cook', heat='embers', over='embers under the stand')
  use_point('carry', (R * 0.8, 0, z0 + Hp - 0.02), 'carry', grip='two_hands', hot_cloth=True)
  META.update(era='II', type='cook_pot', mass_kg=4.5, front=[0, -1], area_m=[0.32, 0.32])

@recipe
def r_bread_board():
  # Era II bread board (original): a split-and-adzed oak board with a round barley loaf (scored cross, floury crust),
  # a third cut away into three slices, a wedge of hard sheep's cheese, and a bronze knife with a horn grip.
  parts = []
  oak = m_wood('rough_wood', 'oak bread board', target=(0.42, 0.33, 0.23))
  Lb, Wb, Tb = 0.46, 0.30, 0.03
  bb = bm_box(Lb, Wb, Tb, (0, 0, Tb / 2), bevel=0.006, seg=2)
  for v in bb.verts: v.co.z += 0.0015 * noise.noise(Vector((v.co.x * 8, v.co.y * 8, 2.0))) * (1 if v.co.z > Tb / 2 else 0)
  parts.append(mesh_obj(ID + '_board', bb, oak, grain=0)); finish_static(parts)
  crust = mat_once('crust_bar', lambda: flat_mat('barley bread crust', (0.30, 0.17, 0.07), rough=0.75, spec=0.3))
  crumb = mat_once('crumb_bar', lambda: flat_mat('barley bread crumb', (0.27, 0.19, 0.10), rough=0.85, spec=0.3))
  # loaf: domed round, a third cut off flat at x = +0.03 (the cut face is crumb)
  lf = content('loaf', 'round barley loaf', 'food', ['cut', 'tear', 'eat'], ROOT, (-0.06, 0, Tb))
  Rl, Hl, xc = 0.095, 0.075, 0.03
  lb = bm_lathe([(0, 0), (Rl * 0.9, 0), (Rl, 0.012), (Rl * 0.96, 0.04), (Rl * 0.7, 0.065), (0, Hl)], 48)
  bmesh.ops.bisect_plane(lb, geom=lb.verts[:] + lb.edges[:] + lb.faces[:], plane_co=(xc, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
  ed = [e for e in lb.edges if e.is_boundary]
  if ed: bmesh.ops.holes_fill(lb, edges=ed)
  for f in lb.faces: f.material_index = 1 if f.normal.x > 0.95 else 0
  lb.normal_update(); mesh_multi(lf.name + '_loaf', lb, [crust, crumb], parent=lf)
  ST = 0.014
  for k, (x_, y_, z_) in enumerate(((0.085, -0.05, 0.0), (0.175, -0.05, 0.0), (0.177, -0.049, ST))):   # slices laid flat, the third on the second
    sl = content('slice%d' % k, 'slice of barley bread', 'food', ['eat', 'spread'], ROOT, (x_, y_, Tb + z_))
    s_ = bm_lathe([(0, 0), (0.055, 0), (0.058, ST * 0.5), (0.055, ST), (0, ST)], 32, lambda t, z, r: r * (0.72 if abs(math.cos(t)) > 0.5 else 1.0) * (1 - 0.18 * max(0, math.sin(t))))   # a slice of a round loaf: oval, flatter on the top-crust side
    for f in s_.faces: f.material_index = 1 if abs(f.normal.z) > 0.8 else 0
    mesh_multi(sl.name + '_slice', s_, [crust, crumb], parent=sl)
  ch = content('cheese', "wedge of hard sheep's cheese", 'food', ['cut', 'eat'], ROOT, (0.14, 0.09, Tb))
  rind = mat_once('cheese_rind', lambda: flat_mat('cheese rind', (0.55, 0.42, 0.22), rough=0.7, spec=0.35)); paste = mat_once('cheese_paste', lambda: flat_mat('cheese paste', (0.42, 0.33, 0.15), rough=0.6, spec=0.35))
  wb = bmesh.new(); a0, a1, Rc, Hc = -0.45, 0.45, 0.085, 0.055
  pts = [(0, 0)] + [(Rc * math.cos(a0 + (a1 - a0) * i / 8), Rc * math.sin(a0 + (a1 - a0) * i / 8)) for i in range(9)]
  bot = [wb.verts.new((x, y, 0)) for x, y in pts]; top = [wb.verts.new((x, y, Hc)) for x, y in pts]
  wb.faces.new(bot[::-1]); wb.faces.new(top)
  for i in range(len(pts)): wb.faces.new((bot[i], bot[(i + 1) % len(pts)], top[(i + 1) % len(pts)], top[i]))
  bmesh.ops.recalc_face_normals(wb, faces=wb.faces[:])
  for f in wb.faces:
    c = f.calc_center_median(); f.material_index = 0 if (math.hypot(c.x, c.y) > Rc * 0.9 and abs(f.normal.z) < 0.5) else 1
  bmesh.ops.rotate(wb, verts=wb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(200), 3, 'Z'))
  mesh_multi(ch.name + '_wedge', wb, [rind, paste], parent=ch)
  kn = content('knife', 'bronze knife with a horn grip', 'tool', ['cut', 'hold'], ROOT, (0.02, -0.11, Tb))
  bronze = mat_once('bronze', lambda: flat_mat('blade bronze metal', (0.55, 0.38, 0.20), rough=0.35, metal=1.0))
  horn = mat_once('horn_grip', lambda: flat_mat('knife grip horn', (0.18, 0.14, 0.10), rough=0.45, spec=0.4))
  bl = bm_box(0.12, 0.022, 0.003, (0.06, 0, 0.0015), bevel=0.0008); mesh_obj(kn.name + '_blade', bl, bronze, parent=kn)
  mesh_obj(kn.name + '_grip', bm_box(0.09, 0.02, 0.016, (-0.045, 0, 0.008), bevel=0.005, seg=3), horn, parent=kn)
  c_use(kn, 'hold', (-0.045, 0, 0.01), grip='one_hand')
  use_point('cut', (0.0, 0, Tb + 0.04), 'cut', target=lf.name, tool=kn.name); use_point('place', (0, 0, Tb), 'place', surface=[Lb, Wb], height=Tb)
  META.update(era='II', type='bread_board', mass_kg=2.6, front=[0, -1], area_m=[Lb, Wb])

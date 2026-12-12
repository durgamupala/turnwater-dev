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
def m_stone(tone):
  T = {'warm': (0.44, 0.39, 0.33), 'grey': (0.40, 0.39, 0.37), 'dark': (0.31, 0.30, 0.28), 'soot': (0.15, 0.14, 0.13)}   # display values, as scan_mat's target
  return mat_once('cp_st_' + tone, lambda: cp_scan('river stone %s' % tone if tone != 'soot' else 'river stone sooted', 'rock_face_03', rough_min=0.6, sat=0.35, target=T[tone]))

@recipe
def r_fire_pit():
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
  META.update(era='I', type='hearth', mass_kg=420, front=[0, -1], bedded_m=0.03, area_m=[2.2, 1.9])

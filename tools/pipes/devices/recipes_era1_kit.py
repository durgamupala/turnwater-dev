# Era I camp kit, second set (exec'd by devices/make.py after recipes_era1.py, so its _e1_ materials and shaft /
# lashing / knapped helpers are in scope): the tools a band of Veyra's first people works with every day beyond the
# hunt (stone adze, fish spear, spear-thrower, sewing kit) and the first instruments (bone flute, frame drum, rawhide
# rattle). Every design is our own: Veyra's makers, built from the same stone, wood, bone, sinew, rawhide and pitch as
# the rest of era I, at measured real sizes. The instruments are tuned by physics (devices/acoustics.py), and
# devices/use_check.py recomputes every note from the exported mesh.
# Helpers here are prefixed _k1_ (all recipes_*.py share one namespace).
import sys as _k1_sys
if HERE not in _k1_sys.path: _k1_sys.path.insert(0, HERE)
import acoustics as _k1_ac

def _k1_smooth(g, n, k):
  """tileable smooth noise, k x k cells over an n x n image"""
  c = g.normal(0, 1, (k, k)).astype(np.float32); yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) * k / n; y0, x0 = yy.astype(int), xx.astype(int)
  ty, tx = yy - y0, xx - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
  return (c[y0 % k, x0 % k] * (1 - tx) + c[y0 % k, (x0 + 1) % k] * tx) * (1 - ty) + (c[(y0 + 1) % k, x0 % k] * (1 - tx) + c[(y0 + 1) % k, (x0 + 1) % k] * tx) * ty
def _k1_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def _k1_hide_image(seed, n=1024, paint=None, rim=None, base=(0.35, 0.29, 0.21), trans=0.0, tension=None, strike=None):   # dev3b5 (real heads in refs): pale beige-grey; 0.38/0.29/0.17 gave centre saturation z +4.9 under the warm hut light
  """dried rawhide: amber-cream, cloudy where it dried thinner, faint vein network, scattered follicle pits, darker
  handled rim. paint(n) -> (mask, rgb) adds red-ochre painting (matte, worn). Returns rgba (sRGB), rough, normal."""
  g = np.random.default_rng(seed); base = np.array(base, np.float32)
  cloud = 0.10 * _k1_smooth(g, n, 5) + 0.05 * _k1_smooth(g, n, 17)
  vein = np.clip(1 - np.abs(_k1_smooth(g, n, 9) + 0.5 * _k1_smooth(g, n, 23)) * 3.0, 0, 1) ** 3
  pits = (g.random((n, n)) > 0.9965).astype(np.float32); pits = np.maximum(pits, np.roll(pits, 1, 0) * 0.6)
  fine = g.normal(0, 1, (n, n)).astype(np.float32); fine = (fine + np.roll(fine, 1, 1) + np.roll(fine, 1, 0)) / 3
  col = base[None, None, :] * (1 + cloud[..., None] - 0.03 * vein[..., None] - 0.25 * pits[..., None] + 0.025 * fine[..., None])
  # dev3b (12 Dec): the head read as an even orange disc with puzzle-like vein lines, real heads are grey-cream with
  # big brown blotches where fat and blood dried in, so: paler, less saturated base, weak veins, warm blotch stains
  # owner review 13 Dec: blotches at 3 cells read as camouflage clouds; real heads mottle at a few cm with fine fat spots
  blot = np.clip(_k1_smooth(g, n, 7) * 1.1 + 0.6 * _k1_smooth(g, n, 19) + 0.35 * _k1_smooth(g, n, 47) - 0.25, 0, 1) ** 1.2
  col *= (1 - 0.26 * blot[..., None]) * np.array((1.0, 0.95, 0.86), np.float32)[None, None, :] ** blot[..., None]
  # dried fibre: short wavy streaks and pale scuffs (real heads show the dermis grain; ours read smooth: centre detail z -1.6)
  fb = g.normal(0, 1, (n, n)).astype(np.float32); kf = max(3, n // 128)
  c_ = np.cumsum(np.pad(fb, ((kf, 0), (0, 0)), mode='wrap'), 0); fb = (c_[kf:] - c_[:-kf]) / math.sqrt(kf)   # streaks along one axis
  fb = (fb - fb.mean()) / (fb.std() + 1e-6); scuff = np.clip(_k1_smooth(g, n, 31) * 1.6 - 1.0, 0, 1)
  col *= (1 + 0.05 * fb[..., None] + 0.10 * scuff[..., None])
  col *= np.array((1.0, 1.0, 1.0 - 0.15 * 0), np.float32)
  if trans > 0:   # DRUM_REAL (15 Dec): a dried head is translucent: where it dried thin it glows honey-amber with the fibre
    # web showing through, where thick (over the backbone, near the edge) it stays opaque and greyer
    thin = np.clip(0.55 + 3.2 * (_k1_smooth(g, n, 4) + 0.45 * _k1_smooth(g, n, 9)), 0, 1)
    if rim is not None: thin = thin * (1 - 0.8 * rim(n))
    amber = np.array((0.62, 0.41, 0.15), np.float32); opq = np.array((0.36, 0.29, 0.19), np.float32)
    tgt = opq[None, None, :] * (1 - thin[..., None]) + amber[None, None, :] * thin[..., None]
    col = col * (1 - trans) + (col / (base[None, None, :] + 1e-6)) * tgt * trans
    col *= (1 - 0.10 * trans * vein[..., None] * thin[..., None])   # vessels read darker against the glow
  if rim is not None: col *= (1 - (0.22 + 0.16 * trans) * rim(n))[..., None]
  rough = np.clip(0.62 - 0.6 * cloud + 0.12 * pits + 0.08 * blot, 0.48, 0.88).astype(np.float32)
  h = 0.6 * cloud - 0.2 * vein - 1.2 * pits + 0.15 * fine + 0.25 * blot + 0.35 * fb
  if tension is not None:   # stretch lines fanning in from each lacing point near the rim, a little paler where drawn tight
    tl = tension(n); h = h + 0.9 * tl; col *= (1 + 0.06 * tl[..., None])
  if strike is not None:   # beater wear: paler, fuzzier, rougher patch off centre
    sk = strike(n) * np.clip(0.6 + 0.6 * _k1_smooth(g, n, 30), 0, 1); col = col * (1 - 0.18 * sk[..., None]) + 0.18 * sk[..., None] * np.array((0.42, 0.37, 0.30), np.float32); rough = np.clip(rough + 0.12 * sk, 0.48, 0.92)
  if paint is not None:
    mk, rgb = paint(n, g); col = col * (1 - mk[..., None]) + np.array(rgb, np.float32)[None, None, :] * (1 + 0.08 * fine[..., None]) * mk[..., None]
    rough = np.maximum(rough, 0.75 * mk + rough * (1 - mk)); h = h + 0.3 * mk
  return np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), rough, height_to_normal(h, 1.2).astype(np.float32)
def _k1_rawhide():
  def mk():
    rgba, r, nm = _k1_hide_image(SEED + 11, 1024); m = image_mat('rawhide', rgba, r, spec=0.12, nrm=nm); m['tile'] = 0.35; return m
  return mat_once('rawhide', mk)
def _k1_bone_aged():
  """old bird bone: warm ivory, fibre streaks along the shaft (texture V), brown staining from hands and earth"""
  def mk():
    n = 1024; g = np.random.default_rng(SEED + 23); base = np.array((0.25, 0.195, 0.125), np.float32)   # dev3b: 0.40 read near-white in the hut shot; aged bone is tan
    st = g.normal(0, 1, (n, n)).astype(np.float32); k = 64; c = np.cumsum(np.pad(st, ((k, 0), (0, 0)), mode='wrap'), 0); st = (c[k:] - c[:-k]) / math.sqrt(k)
    st = (st - st.mean()) / (st.std() + 1e-6)
    stain = np.clip(_k1_smooth(g, n, 4) * 0.9 + 0.35 * _k1_smooth(g, n, 12), -1, 1)
    col = base[None, None, :] * (1 + 0.035 * st[..., None]) * (1 - 0.22 * np.clip(stain, 0, 1)[..., None]) * np.array((1, 0.97, 0.9), np.float32)[None, None, :] ** np.clip(stain, 0, 1)[..., None]
    rough = np.clip(0.5 + 0.08 * stain - 0.03 * st, 0.4, 0.7).astype(np.float32)
    m = image_mat('aged bone', np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), rough, spec=0.15, nrm=height_to_normal(0.3 * st + 0.2 * stain, 1.0).astype(np.float32))
    m['tile'] = 0.12; return m
  return mat_once('bone_aged', mk)
def _k1_buckskin():
  def mk():
    rgba, r, nm = _k1_hide_image(SEED + 41, 1024, base=(0.20, 0.13, 0.07)); m = image_mat('smoked buckskin hide', rgba, np.clip(r + 0.15, 0, 0.9), spec=0.3, nrm=nm); m['tile'] = 0.30; return m
  return mat_once('buckskin', mk)
def _k1_thong(): return mat_once('thong_dark', lambda: flat_mat('smoked rawhide thong', (0.17, 0.11, 0.06), rough=0.7, spec=0.3))
def _k1_stone(name, target, asset='rock_boulder_dry', rough=0.5, spec=0.25):
  return mat_once(name, lambda: scan_mat(name, asset, '1k', rough_min=rough, sat=0.5, target=target, spec=spec))
def _k1_greenstone():
  """ground and polished greenstone (dolerite/nephrite-like): dark green-grey, feathery lighter veining, fine dark
  flecks, polish worn duller toward the poll"""
  def mk():
    n = 1024; g = np.random.default_rng(SEED + 53); base = np.array((0.072, 0.080, 0.066), np.float32)   # 14 Dec: greyer; 0.060/0.080/0.056 read as green plastic
    veil = _k1_smooth(g, n, 6); vein = np.clip(1 - np.abs(_k1_smooth(g, n, 11) + 0.6 * _k1_smooth(g, n, 29)) * 4.0, 0, 1) ** 4
    fleck = (g.random((n, n)) > 0.985).astype(np.float32); fleck = np.maximum(fleck, np.roll(fleck, 1, 1) * 0.7)
    col = base[None, None, :] * (1 + 0.22 * veil[..., None] + 0.55 * vein[..., None] - 0.35 * fleck[..., None])
    rough = np.clip(0.40 + 0.08 * veil + 0.05 * fleck, 0.33, 0.6).astype(np.float32)
    m = image_mat('ground greenstone, polished by use', np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), rough, spec=0.4, nrm=height_to_normal(0.15 * veil - 0.2 * fleck, 0.6).astype(np.float32))
    m['tile'] = 0.10; return m
  return mat_once('greenstone', mk)
def _k1_evaluated(o):
  """apply the object's modifiers (booleans) without operator context: new mesh from the evaluated object"""
  dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
  bm_ = bmesh.new(); bm_.from_mesh(me); bmesh.ops.delete(bm_, geom=[v for v in bm_.verts if not v.link_faces], context='VERTS'); bm_.to_mesh(me); bm_.free()   # no stray points
  old = o.data; o.modifiers.clear(); o.data = me; bpy.data.meshes.remove(old); return o
def _k1_cut(o, cutters):
  """boolean difference of each cutter bmesh from object o (exact solver), cutters removed"""
  cs = []
  for k, bm in enumerate(cutters):
    me = bpy.data.meshes.new('cut%d' % k); bm.to_mesh(me); bm.free(); c = bpy.data.objects.new('cut%d' % k, me); sc.collection.objects.link(c); cs.append(c)
    m = o.modifiers.new('cut%d' % k, 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.use_self = True
    _k1_evaluated(o)   # one cut at a time: a later cutter never sees a half-made result
  for c in cs: bpy.data.objects.remove(c)
  # faces the cut made carry the cutter's (empty) UVs: zero UV area = a smeared texture strip (glb_audit uvstretch,
  # 13 Dec bone flute 3.8%). Box-project just those faces at the material's tile.
  bm_ = bmesh.new(); bm_.from_mesh(o.data); uvl = bm_.loops.layers.uv.verify(); bm_.normal_update()
  m_ = o.data.materials[0] if o.data.materials else None; tile = m_.get('tile', 1.0) if m_ else 1.0
  for f in bm_.faces:
    uv = [l[uvl].uv for l in f.loops]; ua = sum(abs((uv[i] - uv[0]).cross(uv[i + 1] - uv[0])) for i in range(1, len(uv) - 1)) / 2
    if ua < 1e-4 * f.calc_area() / tile ** 2:
      a = max(range(3), key=lambda i: abs(f.normal[i])); ax = [i for i in range(3) if i != a]
      for l in f.loops: l[uvl].uv = (l.vert.co[ax[0]] / tile, l.vert.co[ax[1]] / tile)
  bm_.to_mesh(o.data); bm_.free()
  return o
def _k1_uv_cyl(o, ax, c):
  """cylindrical UVs for a long thin rod along axis ax (centre line through c in the other two axes): u = arc length
  round the rod, v = length. Box projection gave a 5 mm rod ~0 u spread, so its decimated LOD slivers collapsed in UV
  (13 Dec glb_audit uvstretch on 1.6 m dart shafts)."""
  bm_ = bmesh.new(); bm_.from_mesh(o.data); uvl = bm_.loops.layers.uv.verify(); o_ = [i for i in range(3) if i != ax]
  m_ = o.data.materials[0] if o.data.materials else None; tile = m_.get('tile', 1.0) if m_ else 1.0
  for f in bm_.faces:
    pts = [(math.atan2(l.vert.co[o_[1]] - c[1], l.vert.co[o_[0]] - c[0]), math.hypot(l.vert.co[o_[0]] - c[0], l.vert.co[o_[1]] - c[1]), l.vert.co[ax]) for l in f.loops]
    a0 = pts[0][0]; R = max(1e-4, sum(p[1] for p in pts) / len(pts))
    for l, (a, r, x) in zip(f.loops, pts):
      while a - a0 > math.pi: a -= 2 * math.pi   # keep a face on one side of the wrap seam
      while a0 - a > math.pi: a += 2 * math.pi
      l[uvl].uv = (a * R / tile, x / tile)
  bm_.to_mesh(o.data); bm_.free(); return o
def _k1_cyl(p0, p1, r, seg=24):
  bm = bmesh.new(); d = Vector(p1) - Vector(p0); q = d.to_track_quat('Z', 'Y'); L = d.length
  rows = [[bm.verts.new(Vector(p0) + q @ Vector((math.cos(2 * math.pi * k / seg) * r, math.sin(2 * math.pi * k / seg) * r, z))) for k in range(seg)] for z in (0, L)]
  for k in range(seg): bm.faces.new((rows[0][k], rows[0][(k + 1) % seg], rows[1][(k + 1) % seg], rows[1][k]))
  bm.faces.new(rows[1]); bm.faces.new(rows[0][::-1]); return bm
def _k1_revolve(prof, seg=28):
  """closed solid of revolution about z: prof = [(r, z)] from the bottom pole (r = 0) to the top pole (r = 0); the
  poles are single vertices, so the cutter is a clean closed manifold (the exact boolean needs that)"""
  bm = bmesh.new(); bot = bm.verts.new((0, 0, prof[0][1])); top = bm.verts.new((0, 0, prof[-1][1]))
  rings = [[bm.verts.new((r * math.cos(2 * math.pi * k / seg), r * math.sin(2 * math.pi * k / seg), z)) for k in range(seg)] for r, z in prof[1:-1]]
  for k in range(seg):
    k1 = (k + 1) % seg; bm.faces.new((bot, rings[0][k1], rings[0][k])); bm.faces.new((top, rings[-1][k], rings[-1][k1]))
    for j in range(len(rings) - 1): bm.faces.new((rings[j][k], rings[j][k1], rings[j + 1][k1], rings[j + 1][k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def _k1_hollow_tube(xs, rout, a, zc, seg=40, cy=0.0):
  """closed hollow tube along +x: outer section rout(x, theta) (theta in the y-z plane, 90 deg = +z), straight
  cylindrical bore of radius a, annular ends"""
  bm = bmesh.new(); O = []; I = []
  for x in xs:
    O.append([bm.verts.new((x, cy + math.cos(t) * rout(x, t), zc + math.sin(t) * rout(x, t))) for t in (2 * math.pi * k / seg for k in range(seg))])
    I.append([bm.verts.new((x, cy + math.cos(t) * a, zc + math.sin(t) * a)) for t in (2 * math.pi * k / seg for k in range(seg))])
  for j in range(len(xs) - 1):
    for k in range(seg):
      k1 = (k + 1) % seg
      bm.faces.new((O[j][k], O[j][k1], O[j + 1][k1], O[j + 1][k]))   # outer: normals out
      bm.faces.new((I[j][k], I[j + 1][k], I[j + 1][k1], I[j][k1]))   # bore: normals into the bore
  for k in range(seg):
    k1 = (k + 1) % seg
    bm.faces.new((O[0][k], I[0][k], I[0][k1], O[0][k1])); bm.faces.new((O[-1][k], O[-1][k1], I[-1][k1], I[-1][k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm

# ======================================================================== bone flute
def bone_flute():
  # rim-blown notch flute from a large wading bird's wing bone (ulna), both joint ends sawn off, 300 mm. Four finger
  # holes on top and a thumb hole beneath, scraped round and slightly countersunk. The notch is a U cut in the top rim
  # at the blowing end. Veyra's own scale: five near-equal steps to the octave from 7-limit ratios
  # (1, 8/7, 21/16, 3/2, 12/7, 2) - close to no Earth instrument's tuning. Holes are PLACED BY PHYSICS
  # (acoustics.design_flute): bore 12.4 mm, wall measured at each hole.
  global KIND; L = 0.300; a = 0.0062; seg = 40
  def wall(x): return 0.0023 + 0.0013 * (math.exp(-x / 0.018) + math.exp(-(L - x) / 0.018))   # sawn joint ends keep a thicker collar
  def rout(x, t):
    R = a + wall(x) + 0.00025 * math.sin(x * 61 + 0.7)
    return R + 0.0009 * (1 - math.sin(t)) * math.cos(3 * t + 0.4) * (1 - math.exp(-((x - L / 2) / 0.09) ** 2) * 0.3)   # bone is never round: soft three-sided section, top kept true
  zc = max(rout(x, -math.pi / 2) for x in np.linspace(0, L, 121)) + 0.0002
  scale_c = [0, 231, 471, 702, 933, 1200]   # 1, 8/7, 21/16, 3/2, 12/7, 2/1
  diam = [0.0060, 0.0058, 0.0056, 0.0054, 0.0050]
  holes, f0 = None, None
  wl = [wall(0.2)] * 5
  for _ in range(2):   # design with the wall the bone really has where each hole lands
    holes, f0 = _k1_ac.design_flute(L, a, scale_c, diam, wl)
    wl = [rout(x, math.pi / 2) - a for x, _, _ in holes]
  xs = sorted(set(list(np.linspace(0, L, 151)) + [x + s * d for x, b, _ in holes for d in (b + 0.0015, b * 0.5) for s in (-1, 1)]))
  bone = mesh_obj(ID + '_bone', _k1_hollow_tube(xs, rout, a, zc, seg), _k1_bone_aged(), grain=0)
  cut = []
  for i, (x, b, t) in enumerate(holes):
    up = i < 4   # four finger holes on top, the highest (thumb) hole underneath
    s = 1 if up else -1; ro = rout(x, s * math.pi / 2); seg_ = 28
    # one cutter per hole: the straight hole through the wall, and a shallow countersink at the outer lip (scraped
    # round with a flint point)
    prof = [(0.0, a * 0.6), (b, a * 0.6), (b, ro - 0.0009), (b * 1.45, ro + 0.0002), (b * 1.45, ro + 0.004), (0.0, ro + 0.004)]
    if not up: prof = [(r_, -z_) for r_, z_ in reversed(prof)]   # built pointing down for the thumb hole (no mirroring)
    cb = _k1_revolve(prof, seg_)
    for v in cb.verts: v.co = Vector((v.co.x + x, v.co.y, zc + v.co.z))
    cut.append(cb)
  # U notch in the top rim at the blowing end
  nb = _k1_cyl((0.0045, 0, zc + a * 0.4), (0.0045, 0, zc + a + 0.006), 0.0029, 28); cut.append(nb)
  cut.append(bm_box(0.009, 0.0058, a + 0.006, (0.0, 0, zc + a * 0.4 + (a + 0.006) / 2)))
  _k1_cut(bone, cut)
  finish_static([bone]); info['parts'] += ['bone tube', 'finger holes', 'thumb hole', 'notch']
  ns = _k1_ac.notes(L, a, holes, list(range(len(holes))))
  design = {'bore_radius_m': a, 'length_m': L, 'holes': [{'x_m': round(x, 5), 'd_m': round(2 * b, 5), 'wall_m': round(t, 5), 'side': 'top' if i < 4 else 'under'} for i, (x, b, t) in enumerate(holes)],
            'scale_cents': scale_c, 'scale_ratios': ['1', '8/7', '21/16', '3/2', '12/7', '2'], 'notes_hz': [round(f, 1) for f in ns], 'note_hints': [_k1_ac.note_name(f) for f in ns],
            'model': 'devices/acoustics.py (transfer matrix, Keefe tone holes, embouchure %.2f a)' % _k1_ac.EMB_CORR}
  tool_point('hold', ((holes[1][0] + holes[2][0]) / 2, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='pair')
  tool_point('blow', (0.0, 0, zc + a + wall(0)), 'blow', axis=[[0, 0, zc], [L, 0, zc]], notch=[0.0045, 0, zc + a])
  tool_point('play', (holes[2][0], 0, zc + a + wall(holes[2][0])), 'play', instrument='flute', axis=[[0, 0, zc], [L, 0, zc]], lift_order='foot_up', design=design)
  KIND = 'tool'; era_meta(era='I', type='flute', stable_margin_m=0.005, mass_kg=0.03, front=[0, -1], rest='ground', notes_hz=design['notes_hz'], scale='Veyra five-step (1, 8/7, 21/16, 3/2, 12/7, 2)')
R_['bone_flute'] = bone_flute

# ======================================================================== frame drum
def _k1_turnwater_sign(n, g, R_uv=0.5):
  """red-ochre painting for the drum head (our own sign for the game's idea): a river runs in from the rim, meets
  itself and turns back into a spiral, with seven dots along its first reach. Worn by the beater in the middle.
  Returns (mask, linear rgb). Image space: centre (0.5, 0.5), head rim at radius R_uv."""
  yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n; mk = np.zeros((n, n), np.float32)
  pts = []
  for i in range(220):   # inflow: a gently meandering line from the rim towards the centre
    t = i / 219; r = R_uv * (0.95 - 0.58 * t); a = 2.25 + 0.55 * t + 0.10 * math.sin(t * 9.0); pts.append((0.5 + r * math.cos(a), 0.5 + r * math.sin(a)))
  r0, a0 = math.hypot(pts[-1][0] - 0.5, pts[-1][1] - 0.5), math.atan2(pts[-1][1] - 0.5, pts[-1][0] - 0.5)
  for i in range(1, 260):   # the turn: it curls back on itself, an inward spiral
    t = i / 259; a = a0 + 3.4 * math.pi * t; r = r0 * (1 - 0.80 * t ** 0.85); pts.append((0.5 + r * math.cos(a), 0.5 + r * math.sin(a)))
  P = np.array(pts, np.float32); w = 0.017 * R_uv / 0.5
  for i in range(len(P) - 1):   # stroke: distance to each segment (bounded box per segment keeps it quick)
    p0, p1 = P[i], P[i + 1]; x0, x1 = int(max(0, (min(p0[0], p1[0]) - 2 * w) * n)), int(min(n, (max(p0[0], p1[0]) + 2 * w) * n) + 1)
    y0, y1 = int(max(0, (min(p0[1], p1[1]) - 2 * w) * n)), int(min(n, (max(p0[1], p1[1]) + 2 * w) * n) + 1)
    X, Y = xx[y0:y1, x0:x1], yy[y0:y1, x0:x1]; d = p1 - p0; L2 = float(d @ d) + 1e-12
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1]) / L2, 0, 1); dist = np.hypot(X - p0[0] - t * d[0], Y - p0[1] - t * d[1])
    ww = w * (1.0 - 0.35 * i / len(P))   # the brush runs drier towards the spiral's eye
    mk[y0:y1, x0:x1] = np.maximum(mk[y0:y1, x0:x1], np.clip((ww - dist) / (0.25 * ww), 0, 1))
  for k in range(7):   # seven dots beside the inflow
    t = 0.08 + 0.11 * k; r = R_uv * (0.95 - 0.58 * t) ; a = 2.25 + 0.55 * t + 0.10 * math.sin(t * 9.0) - 0.085 * R_uv / 0.5 / max(r, 0.05) * 0.5
    cx_, cy_ = 0.5 + (r + 0.05 * R_uv / 0.5) * math.cos(a), 0.5 + (r + 0.05 * R_uv / 0.5) * math.sin(a)
    mk = np.maximum(mk, np.clip((0.013 * R_uv / 0.5 - np.hypot(xx - cx_, yy - cy_)) / 0.002, 0, 1))
  wear = np.clip(0.55 + 0.6 * _k1_smooth(g, n, 30) + 0.3 * g.normal(0, 1, (n, n)), 0, 1)   # dry-brush breakup
  beat = np.clip(1 - np.hypot(xx - 0.5, yy - 0.5) / (0.16 * R_uv / 0.5), 0, 1) ** 1.5   # worn off where the beater falls
  return np.clip(mk * wear * (1 - 0.75 * beat) * 0.92, 0, 1), (0.30, 0.075, 0.035)
def frame_drum():
  # single-headed frame drum: a hoop of steam-bent ash (420 mm across, 64 mm deep, 8 mm thick) closed with a scarf
  # overlap stitched with sinew; a wet rawhide head stretched over it, wrapped 2 cm down the side (cut edge left
  # wavy) and laced through holes in that edge, down the bare hoop and across the back in a sixteen-thong star
  # gathered into a wrapped cross grip. The head carries a red-ochre painting: a river that turns back on itself.
  # Played with a padded beater (in contents). Tension and head mass give the pitch (membrane (0,1) mode).
  global KIND; Rh = 0.210; H = 0.064; th = 0.008; z0 = 0.0042; parts = []
  # DRUM_REAL (b3 tools fix, 15 Dec; default on, 0 = the earlier build): checked-photo re-score had ours at -7.2 against a
  # real frame drum at -2.5. Real heads glow amber where the hide dried thin, show stretch lines fanning in to each lacing
  # point, are gathered into small pleats between laces with the cut edge pulled down at each hole, are laced with flat
  # pale rawhide thong (not dark round cord), and the hoop is darkened where hands hold it. The playing surface (flat top,
  # radius, thickness) is unchanged so the pitch check holds.
  real = os.environ.get('DRUM_REAL', '1') != '0'
  wood = _e1_wood() if not real else mat_once('drumhoop', lambda: scan_mat('handled ash drum hoop wood', 'ash_veneer', '1k', rough_min=0.5, sat=0.9, tint=(0.60, 0.47, 0.34), spec=0.14, mottle=0.12))
  seg = 96 if not real else 192; scarf_a, scarf_w = 1.2, 0.9
  def r_in(t):
    o = (t - scarf_a) % (2 * math.pi); return Rh - th - (0.004 * math.sin(math.pi * o / scarf_w) if o < scarf_w else 0.0)
  bm = bmesh.new(); rings = []
  for zz, kind in ((z0, 'o'), (z0 + H, 'o'), (z0 + H, 'i'), (z0, 'i')):
    rings.append([bm.verts.new(((Rh if kind == 'o' else r_in(2 * math.pi * k / seg)) * math.cos(2 * math.pi * k / seg), (Rh if kind == 'o' else r_in(2 * math.pi * k / seg)) * math.sin(2 * math.pi * k / seg), zz)) for k in range(seg)])
  for j in range(4):
    a_, b_ = rings[j], rings[(j + 1) % 4]
    for k in range(seg): bm.faces.new((a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(abs(v.co.z - (z0 + H)) < 1e-6 for v in e.verts)], offset=0.0025, segments=3, profile=0.5, affect='EDGES', clamp_overlap=True)   # rounded bearing edge under the head
  bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(abs(v.co.z - z0) < 1e-6 for v in e.verts)], offset=0.0012, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  parts.append(mesh_obj(ID + '_hoop', bm, wood, grain=2))
  # sinew stitches holding the scarf's outer end (over and under the hoop wall)
  te = scarf_a + scarf_w
  for k in range(6):
    zz = z0 + 0.012 + k * 0.0055; c_, s_ = math.cos(te), math.sin(te); tn = Vector((-s_, c_, 0))
    q0 = Vector((Rh * c_, Rh * s_, zz)); pts = [q0 - tn * 0.004 + Vector((c_, s_, 0)) * 0.0009, q0 + Vector((c_, s_, 0)) * 0.0012, q0 + tn * 0.004 + Vector((c_, s_, 0)) * 0.0009]
    parts.append(mesh_obj(ID + '_stitch%d' % k, bm_tube(pts, 0.0009, 6), _e1_sinew()))
  # head: rawhide 1.3 mm over the rounded top edge and down the outside to a wavy cut edge about 2 cm below the top
  hz = z0 + H; tk = 0.0013; g = 0.0004; ze = hz - 0.020
  nl = 16
  def wave(t):
    w_ = 0.0022 * math.sin(5 * t + 0.4) + 0.0012 * math.sin(11 * t + 1.9) + 0.0007 * math.sin(23 * t)
    if real: w_ -= 0.0040 * math.sin(nl * t / 2) ** 16   # each lace hole draws the cut edge down into a point
    return w_
  def pleat(t, z):   # gathers between laces: the hide bunches outward where nothing holds it, flat at each lace
    if not real or z > hz - 0.0055: return 0.0
    return (0.0011 + 0.0004 * math.sin(7 * t + 1.1)) * math.cos(nl * t / 2) ** 2 * min(1.0, (hz - 0.0055 - z) / 0.008)
  prof = [(0.0, hz + g + tk)]
  for k in range(1, 9): rr = (Rh - 0.003) * k / 8; prof.append((rr, hz + g + tk - 0.0006 * (k / 8) ** 4))   # stretched flat, tiny crown at the rim
  for k in range(1, 7):
    an = math.pi / 2 * k / 6; prof.append((Rh - 0.003 + (0.003 + g + tk) * math.sin(an), hz - 0.003 + (0.003 + g + tk) * math.cos(an)))
  for zz in (hz - 0.010, ze): prof.append((Rh + g + tk, zz))
  inner = [(Rh + g, ze), (Rh + g, hz - 0.010)] + [(Rh - 0.003 + (0.003 + g) * math.sin(math.pi / 2 * k / 6), hz - 0.003 + (0.003 + g) * math.cos(math.pi / 2 * k / 6)) for k in range(6, 0, -1)] + [((Rh - 0.003) * k / 8, hz + g) for k in range(8, 0, -1)] + [(0.0, hz + g)]
  hb = bm_lathe(prof + inner, seg)
  for v in hb.verts:
    t_ = math.atan2(v.co.y, v.co.x); pl = pleat(t_, v.co.z)
    if pl: v.co.x += math.cos(t_) * pl; v.co.y += math.sin(t_) * pl
    if v.co.z < ze + 1e-5: v.co.z += wave(t_)
  bmesh.ops.recalc_face_normals(hb, faces=hb.faces[:])
  def rim(n_):   # darker, handled edge band
    yy, xx = (np.mgrid[0:n_, 0:n_].astype(np.float32) + 0.5) / n_; r_ = np.hypot(xx - 0.5, yy - 0.5) / 0.5 * (Rh + 0.03) / Rh
    return np.clip((r_ - 0.86) / 0.14, 0, 1) ** 1.5
  def polar(n_):
    yy, xx = (np.mgrid[0:n_, 0:n_].astype(np.float32) + 0.5) / n_
    return np.hypot(xx - 0.5, yy - 0.5) / 0.5 * (Rh + 0.03) / Rh, np.arctan2(yy - 0.5, xx - 0.5)
  def tension(n_):   # fans of fine stretch ridges converging on each of the 16 lacing points just past the rim
    r_, a_ = polar(n_); d_ = (a_ - 2 * math.pi * 0.5 / nl) % (2 * math.pi / nl) - math.pi / nl
    q_ = d_ / np.clip(1.06 - r_, 0.04, None); env = np.clip((r_ - 0.70) / 0.26, 0, 1) ** 1.5 * (r_ < 1.04)
    return (env * ((0.5 + 0.5 * np.cos(q_ * 15)) ** 3 * np.exp(-(q_ / 0.55) ** 2) - 0.12)).astype(np.float32)
  def scuff(n_):   # where the beater lands, a hand's width off centre toward the player
    yy, xx = (np.mgrid[0:n_, 0:n_].astype(np.float32) + 0.5) / n_; R_ = 0.5 * Rh / (Rh + 0.03)
    return np.clip(1 - np.hypot(xx - 0.5 - 0.38 * R_, (yy - 0.5 + 0.10 * R_) * 1.15) / (0.22 * R_), 0, 1) ** 1.2
  def headmat():
    if real:
      rgba, r_, nm = _k1_hide_image(SEED + 31, 2048, paint=lambda n_, g_: _k1_turnwater_sign(n_, g_, R_uv=0.5 * Rh / (Rh + 0.03)), rim=rim, base=(0.40, 0.34, 0.25), trans=0.35, tension=tension, strike=scuff)
      m = image_mat('translucent rawhide drum head, red ochre paint', rgba, r_, spec=0.14, nrm=nm); m['tile'] = 1.0; return m
    rgba, r_, nm = _k1_hide_image(SEED + 31, 2048, paint=lambda n_, g_: _k1_turnwater_sign(n_, g_, R_uv=0.5 * Rh / (Rh + 0.03)), rim=rim)
    m = image_mat('rawhide drum head, red ochre paint', rgba, r_, spec=0.12, nrm=nm); m['tile'] = 1.0; return m
  uvh = hb.loops.layers.uv.verify(); S = 2 * (Rh + 0.03)   # planar from above: the painting sits true on the head
  for f in hb.faces:
    for l in f.loops: l[uvh].uv = (l.vert.co.x / S + 0.5, l.vert.co.y / S + 0.5)
  def innermat():   # flesh side of the hide: never painted, rougher, a little greyer and darker (owner review 13 Dec:
    # the painting showed through on the inside of the hoop because one planar map served both faces)
    rgba, r_, nm = _k1_hide_image(SEED + 37, 1024, rim=rim, base=(0.31, 0.26, 0.19), trans=0.45 if real else 0.0)
    m = image_mat('rawhide drum head flesh side', rgba, np.clip(r_ + 0.12, 0, 0.92), spec=0.2, nrm=nm); m['tile'] = 1.0; return m
  for f in hb.faces:
    f.normal_update(); c_ = f.calc_center_median()
    f.material_index = 1 if (f.normal.z < -0.3 and math.hypot(c_.x, c_.y) < Rh - 0.001) else 0
  hk, ik = ('drumhead_r', 'drumhead_in_r') if real else ('drumhead', 'drumhead_in')
  parts.append(mesh_obj(ID + '_head', hb, mat_once(hk, headmat), uv=False, mats=[mat_once(hk, headmat), mat_once(ik, innermat)]))
  # back lacing: 16 thongs through holes in the head's edge, down the bare hoop, under the back rim (the drum rests on
  # them there) and in to the cross grip at the centre
  gz = z0 + 0.022; th_r = 0.0016; Ro = Rh + g + tk + th_r; Rw = Rh + th_r + 0.0003
  for k in range(nl):
    t = 2 * math.pi * (k + 0.5) / nl; c, s_ = math.cos(t), math.sin(t); arm = 0.045
    gx = (arm if c > 0 else -arm) if abs(c) >= abs(s_) else 0.0; gy = (arm if s_ > 0 else -arm) if abs(s_) > abs(c) else 0.0
    zl = ze + wave(t) - 0.003
    pts = [Vector((Ro * c, Ro * s_, ze + wave(t) + 0.0045)), Vector((Ro * c, Ro * s_, zl)), Vector((Rw * c, Rw * s_, zl - 0.004)),
           Vector((Rw * c, Rw * s_, th_r + 0.0003)), Vector(((Rh - th * 0.5) * c, (Rh - th * 0.5) * s_, th_r + 0.0003)), Vector(((Rh - th - 0.01) * c, (Rh - th - 0.01) * s_, th_r + 0.0006))]
    for j in range(1, 7):
      u = j / 6; q = pts[-1].lerp(Vector((gx * 0.9 + c * 0.012, gy * 0.9 + s_ * 0.012, gz - 0.002)), u * u * (3 - 2 * u) if j < 6 else 1.0); pts.append(Vector((q.x, q.y, th_r + 0.0006 + (gz - 0.002 - th_r - 0.0006) * u ** 1.6)))
    if not real: parts.append(mesh_obj(ID + '_lace%d' % k, bm_tube(pts, th_r, 6), _k1_thong())); continue
    # flat rawhide thong about 4.5 x 1.4 mm, lying flat on the hoop wall and flat across the back, with a quarter twist
    # where it turns under the rim
    lb_ = bm_tube(pts, th_r, 8); rows_ = [lb_.verts[i * 8:(i + 1) * 8] for i in range(len(pts))]
    for i, row in enumerate(rows_):
      p_ = pts[i]; on_wall = p_.z > th_r + 0.0025
      fl = Vector((c, s_, 0)) if on_wall else Vector((0, 0, 1))
      for v in row:
        d_ = v.co - p_; a_ = d_.dot(fl); v.co = p_ + (d_ - fl * a_) * 1.8 + fl * a_ * 0.42 - (fl * th_r * 0.55 if on_wall else Vector((0, 0, th_r * 0.55)))
    parts.append(mesh_obj(ID + '_lace%d' % k, lb_, mat_once('rawlace', lambda: flat_mat('pale rawhide lacing thong', (0.30, 0.19, 0.085), rough=0.55, spec=0.35))))
  # cross grip: two thong bundles wrapped tight, about 22 mm thick, crossing at the centre; a wrap ridge spirals round
  grip = bmesh.new()
  for ax in (0, 1):
    # each bundle is one closed shell: the wrapping thong shows as a helical ridge in its surface (no loose overlap)
    rr_ = 0.0110 if ax == 0 else 0.0100; d_ = Vector((1, 0, 0)) if ax == 0 else Vector((0, 1, 0)); o1 = Vector((0, 0, 1)); o2 = d_.cross(o1)
    ns_, nr_ = 90, 20; ring_ = []
    for i in range(ns_ + 1):
      sx = -0.055 + 0.110 * i / ns_; taper = min(1.0, (0.055 - abs(sx)) / 0.008) ** 0.5 * 0.25 + 0.75
      row = []
      for k in range(nr_):
        th_ = 2 * math.pi * k / nr_; ph = th_ - sx / 0.0024 * 2 * math.pi / 2.2   # 2.2 turns per 10 mm pitch... a tight wrap
        rad = rr_ * taper * (1 + 0.06 * max(0.0, math.cos(ph)) ** 6)
        row.append(grip.verts.new(Vector((0, 0, gz)) + d_ * sx + (o1 * math.cos(th_) + o2 * math.sin(th_)) * rad))
      ring_.append(row)
    for i in range(ns_):
      for k in range(nr_): grip.faces.new((ring_[i][k], ring_[i][(k + 1) % nr_], ring_[i + 1][(k + 1) % nr_], ring_[i + 1][k]))
    c0 = grip.verts.new(Vector((0, 0, gz)) - d_ * 0.0555); c1 = grip.verts.new(Vector((0, 0, gz)) + d_ * 0.0555)
    for k in range(nr_): grip.faces.new((c0, ring_[0][(k + 1) % nr_], ring_[0][k])); grip.faces.new((c1, ring_[-1][k], ring_[-1][(k + 1) % nr_]))
  bmesh.ops.recalc_face_normals(grip, faces=grip.faces[:])
  parts.append(mesh_obj(ID + '_grip', grip, _k1_thong()))
  parts = [weld(parts)]   # head sewn to its lacing, lacing knotted round the grip: one laced-up body
  finish_static(parts); info['parts'] += ['ash hoop with stitched scarf', 'rawhide head with red-ochre painting', '16-thong back lacing', 'cross grip']
  T_head, rho_hide = 1800.0, 1150.0; sig = rho_hide * tk; f01 = _k1_ac.drum_f01(Rh - 0.003, T_head, sig)
  tool_point('hold', (0.03, 0, gz), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('strike', (0.0, 0.0, hz + g + tk), 'strike', normal=[0, 0, 1], face_d=0.30)
  tool_point('play', (0.10, 0.0, hz + g + tk), 'play', instrument='drum', centre=[0, 0, hz + g + tk], head_tension_n_m=T_head, head_density_kg_m3=rho_hide, head_thick_m=tk, f01_hz=round(f01, 1), note_hint=_k1_ac.note_name(f01), air_loading='real head sounds 10-25 % lower')
  n = content('beater', 'padded drum beater (ash stick, rawhide knob over a fur pad)', 'tool', ['hold', 'strike'], ROOT, (-0.06, -Rh - 0.05, 0.0), (0, 0, 0.12))
  lb = 0.30; rr = 0.0075
  mesh_obj(n.name + '_stick', bm_tube([Vector((x, 0, 0.018)) for x in np.linspace(0, lb, 12)], rr, 12), _e1_wood(), parent=n, grain=0)
  kn = bmesh.new(); bmesh.ops.create_uvsphere(kn, u_segments=24, v_segments=14, radius=1.0)
  for v in kn.verts: v.co = Vector((lb + 0.012 + v.co.x * 0.026, v.co.y * 0.018, 0.018 + v.co.z * 0.018))
  mesh_obj(n.name + '_knob', kn, _k1_buckskin(), parent=n)   # smoked hide cover over the pad (pale rawhide read as a white ball)
  mesh_obj(n.name + '_tie', bm_tube([Vector((lb - 0.012, math.cos(i * 0.9) * 0.0086, 0.018 + math.sin(i * 0.9) * 0.0086)) + Vector((i * 0.0011, 0, 0)) for i in range(28)], 0.0008, 5), _e1_sinew(), parent=n)
  c_use(n, 'hold', (0.07, 0, 0.018), grip_axis=[1, 0, 0]); c_use(n, 'strike', (lb + 0.038, 0, 0.018), normal=[1, 0, 0])
  KIND = 'tool'; era_meta(era='I', type='drum', stable_margin_m=0.02, mass_kg=0.75, front=[0, -1], rest='ground', f01_hz=round(f01, 1), painting='red ochre: a river that turns back on itself (our own sign)')
R_['frame_drum'] = frame_drum

# ======================================================================== rawhide rattle
def rawhide_rattle():
  # a rawhide globe (two cups moulded wet over a clay ball, dried, the clay shaken out, sewn along a raised seam) on a
  # split ash handle that runs right through it; a dozen small river pebbles inside. Lies on its side, butt down.
  global KIND; Rg = 0.046; wt = 0.0022; Lh = 0.20; rh = 0.0105; parts = []
  zc = Rg; cx = 0.0
  sh = bm_lathe([(0.0, -Rg)] + [(Rg * math.sin(math.pi * k / 24), -Rg * math.cos(math.pi * k / 24)) for k in range(1, 24)] + [(0.0, Rg), (0.0, Rg - wt)]
                + [((Rg - wt) * math.sin(math.pi * k / 24), (Rg - wt) * math.cos(math.pi * k / 24)) for k in range(23, 0, -1)] + [(0.0, -Rg + wt)], 48)
  bmesh.ops.recalc_face_normals(sh, faces=sh.faces[:])
  # moulded by hand over a clay ball: the dried globe is not a true sphere. Inner and outer move together (wall stays
  # 2.2 mm); the poles stay round where the handle passes through.
  rb = random.Random(SEED + 5); bumps = []
  for _ in range(7):
    d_ = Vector((rb.gauss(0, 1), rb.gauss(0, 1), rb.gauss(0, 1))).normalized(); bumps.append((d_, rb.uniform(-0.028, 0.028), rb.uniform(0.35, 0.7)))
  def lump(dv):
    if dv.length < 1e-9: return 1.0
    u = dv.normalized(); pole = min(1.0, (1 - abs(u.x)) / 0.25)   # x is the globe axis after the swap below
    return 1.0 + pole * sum(a_ * math.exp(-((u - d_).length / w_) ** 2) for d_, a_, w_ in bumps)
  for v in sh.verts:
    q = Vector((v.co.z, v.co.y, v.co.x)); v.co = Vector((cx, 0, zc)) + q * lump(q)   # axis of the globe along x
  globe = mesh_obj(ID + '_globe', sh, _k1_rawhide())
  lump_min = min(lump(Vector((math.cos(t) * math.sin(f_), math.sin(t) * math.sin(f_), math.cos(f_)))) for t in np.linspace(0, 2 * math.pi, 36) for f_ in np.linspace(0.2, 2.9, 18))
  # seam: the two cups' edges turned out and pressed together into a 3 mm ridge, whipped over with 44 sinew stitches
  ring = lambda t, dr: Vector((cx, math.cos(t), math.sin(t))) * 0 + Vector((cx, 0, zc)) + Vector((0, math.cos(t), math.sin(t))) * (Rg * lump(Vector((0, math.cos(t), math.sin(t)))) + dr)
  sm = bmesh.new(); nseg = 120; secs = []
  for k in range(nseg):
    t = 2 * math.pi * k / nseg; rad = Vector((0, math.cos(t), math.sin(t))); b0 = ring(t, -0.0004)
    secs.append([bm_v for bm_v in (sm.verts.new(b0 + Vector((-0.0016, 0, 0))), sm.verts.new(b0 + rad * 0.0018 + Vector((-0.0009, 0, 0))), sm.verts.new(b0 + rad * 0.0030 + Vector((-0.0003, 0, 0))),
                                    sm.verts.new(b0 + rad * 0.0030 + Vector((0.0003, 0, 0))), sm.verts.new(b0 + rad * 0.0018 + Vector((0.0009, 0, 0))), sm.verts.new(b0 + Vector((0.0016, 0, 0))))])
  for k in range(nseg):
    a_, b_ = secs[k], secs[(k + 1) % nseg]
    for j in range(5): sm.faces.new((a_[j], a_[j + 1], b_[j + 1], b_[j]))
    sm.faces.new((a_[5], a_[0], b_[0], b_[5]))
  bmesh.ops.recalc_face_normals(sm, faces=sm.faces[:])
  parts += [globe, mesh_obj(ID + '_seam', sm, _k1_rawhide())]
  st = bmesh.new()
  for k in range(44):
    t = 2 * math.pi * (k + 0.3) / 44; rad = Vector((0, math.cos(t), math.sin(t))); tg = Vector((0, -math.sin(t), math.cos(t)))
    pts = [ring(t, 0.0003) + Vector((-0.0024, 0, 0)), ring(t, 0.0026) + Vector((-0.0010, 0, 0)) + tg * 0.0007, ring(t, 0.0036) + tg * 0.0012, ring(t, 0.0026) + Vector((0.0010, 0, 0)) + tg * 0.0017, ring(t, 0.0003) + Vector((0.0024, 0, 0)) + tg * 0.0024]
    bm_merge(st, bm_tube(pts, 0.00065, 5))
  parts.append(mesh_obj(ID + '_stitches', st, _e1_sinew()))
  # handle: through both poles, a pitch collar where it leaves the globe
  parts.append(mesh_obj(ID + '_handle', bm_tube([Vector((x, 0, zc)) for x in np.linspace(-Rg - Lh + 0.035, Rg + 0.008, 24)], rh, 16), _e1_wood(), grain=0))
  parts.append(mesh_obj(ID + '_collar', bm_tube([Vector((x, 0, zc)) for x in np.linspace(-Rg - 0.016, -Rg + 0.004, 5)], rh + 0.0035, 16), _e1_pitch()))
  parts = [weld(parts)]
  # pebbles: rest in the low side of the cavity (the rattle lies with the globe on the ground)
  peb = _k1_stone('pebble', (0.24, 0.22, 0.20), rough=0.45)
  rk = random.Random(SEED + 7); placed = []
  for k in range(12):
    for _try in range(400):
      r = rk.uniform(0.0035, 0.0055); a_ = rk.uniform(0, 2 * math.pi); d = rk.uniform(0.0, (Rg - wt) * lump_min - r - 0.0020)
      p = Vector((cx + d * math.cos(a_), d * math.sin(a_) * 0.9, 0))
      r_lim = (Rg - wt) * lump_min - r * 1.08 - 0.0012
      # drop it onto the inner sphere floor (or onto the handle if it lies above it)
      if (p.x - cx) ** 2 + p.y ** 2 > r_lim ** 2: continue
      zf = zc - math.sqrt(max(0.0, r_lim ** 2 - (p.x - cx) ** 2 - p.y ** 2))
      p.z = zf
      if math.hypot(p.y, p.z - zc) < rh + r + 0.0008: continue
      if any((p - q).length < r + rq + 0.0008 for q, rq in placed): continue
      placed.append((p, r)); break
  for k, (p, r) in enumerate(placed):
    pb = bmesh.new(); bmesh.ops.create_icosphere(pb, subdivisions=2, radius=r)
    for v in pb.verts: v.co = Vector((v.co.x * 1.08, v.co.y, v.co.z * 0.8)) + p + Vector((0, 0, -0.2 * r))
    parts.append(mesh_obj(ID + '_pebble%d' % k, pb, peb))
  # lay it down: tilt about y so the butt touches the ground too
  tilt = math.asin((zc - rh) / (Rg + Lh - 0.035))
  M = Matrix.Translation((cx, 0, 0)) @ Matrix.Rotation(-tilt, 4, 'Y') @ Matrix.Translation((-cx, 0, 0))
  for o in parts: o.data.transform(M)
  lo = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
  for o in parts: o.data.transform(Matrix.Translation((0, 0, -lo)))
  finish_static(parts); info['parts'] += ['hand-moulded rawhide globe', 'seam ridge with 44 sinew stitches', 'ash handle', 'pitch collar', '%d river pebbles' % len(placed)]
  P = lambda p: (M @ Vector(p)) + Vector((0, 0, -lo))
  hp = P((-Rg - Lh * 0.55, 0, zc)); hd = (P((-Rg - 0.1, 0, zc)) - P((-Rg - 0.2, 0, zc))).normalized()
  tool_point('hold', tuple(hp), 'hold', grip_axis=list(hd), grip='power')
  tool_point('shake', tuple(P((cx, 0, zc))), 'shake', chamber=ID + '_globe', inner_r_min=round((Rg - wt) * lump_min, 4), loose=[ID + '_pebble%d' % k for k in range(len(placed))], centre=list(P((cx, 0, zc))), inner_r=Rg - wt)
  KIND = 'tool'; era_meta(era='I', type='rattle', stable_margin_m=0.004, mass_kg=0.16, front=[0, -1], rest='ground')
R_['rawhide_rattle'] = rawhide_rattle


# ======================================================================== stone adze
def _k1_band(c, n1, n2, a1, a2, along, x0, turns, r=0.0012, seg=28, p=3.0):
  """thong wound tight round a rounded-rectangle section (half sizes a1 along n1, a2 along n2): a helix of turns
  laid side by side along 'along', starting at c + along * x0"""
  pts = []
  for i in range(turns * seg + 1):
    t = 2 * math.pi * i / seg; ct, st = math.cos(t), math.sin(t)
    q = (abs(ct) ** (2 / p) * (1 if ct >= 0 else -1)) * (a1 + r) * n1 + (abs(st) ** (2 / p) * (1 if st >= 0 else -1)) * (a2 + r) * n2
    pts.append(c + along * (x0 + 2.05 * r * i / seg) + q)
  return bm_tube(pts, r, 6)
def _k1_loft_uv(rows, k, v0=0.3, vs=0.10):
  """bm_loft with V along the run of the rings (the shipped rough_wood scan's grain runs along V, so it follows the
  branch) and U round them"""
  bm = bm_loft(rows); bm.verts.ensure_lookup_table(); uv = bm.loops.layers.uv.verify(); cum = [0.0]
  for j in range(1, len(rows)): cum.append(cum[-1] + (sum(rows[j], Vector()) / k - sum(rows[j - 1], Vector()) / k).length)
  for fc in bm.faces:
    ii = [lp.vert.index % k for lp in fc.loops]; wrap = (k - 1) in ii and 0 in ii
    for lp in fc.loops:
      j_, i_ = divmod(lp.vert.index, k); lp[uv].uv = (((k if (wrap and i_ == 0) else i_) / k) * vs + v0, cum[min(j_, len(cum) - 1)] + 0.05)   # rough_wood's grain runs along V
  return bm
def _k1_section(bms, c, nrm):
  """2D section points of the given bmeshes cut by the plane (c, nrm): the plane-edge crossings"""
  out = []
  for bm in bms:
    for e in bm.edges:
      a, b = e.verts[0].co, e.verts[1].co; da, db = (a - c).dot(nrm), (b - c).dot(nrm)
      if (da <= 0 < db) or (db <= 0 < da): out.append(a + (b - a) * (da / (da - db)))
  return out
def _k1_wrap(bms, K, f, e1, e2, s0, turns, ha=0.0012, hb=0.00055, seg=48):
  """sinew wound tight round everything the cut planes along f meet (a blade lying on a haft): each turn follows the
  convex hull of the section offset by the thread's half thickness, so the thread rests ON the blade and ON the haft
  (spanning the gap between them, as a real lashing does) and never floats. Dried sinew is a flat ribbon (ha half width
  along f, hb half thickness), turns laid edge to edge. It starts and ends on the hidden back (-e1) where the ends are
  tucked under."""
  pitch = 1.96 * ha; secs = []
  for k in range(turns + 1):
    s = s0 + pitch * k; pts = _k1_section(bms, K + f * s, f)
    secs.append([((p - K).dot(e1), (p - K).dot(e2)) for p in pts])
  bm = bmesh.new(); rows = []; NR = 10
  for k in range(turns):
    P_ = secs[k] + secs[k + 1]
    for i in range(seg + (1 if k == turns - 1 else 0)):
      th = math.pi + 2 * math.pi * i / seg; d1, d2 = math.cos(th), math.sin(th)
      a, b = max(P_, key=lambda q: q[0] * d1 + q[1] * d2)
      s = s0 + pitch * (k + i / seg); out = e1 * d1 + e2 * d2
      c = K + f * s + e1 * a + e2 * b + out * hb   # centre of the ribbon, one half thickness off the surface
      ring = []
      for m in range(NR):
        t = 2 * math.pi * m / NR; ring.append(bm.verts.new(c + f * (ha * math.cos(t)) + out * (hb * math.sin(t))))
      rows.append(ring)
  for j in range(len(rows) - 1):
    for m in range(NR): bm.faces.new((rows[j][m], rows[j][(m + 1) % NR], rows[j + 1][(m + 1) % NR], rows[j + 1][m]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); return bm
def stone_adze():
  # elbow adze for hollowing and dressing wood (b2, 15 Dec: knapped + polished blade, fork haft, touching sinew wraps).
  # The haft is a branch fork: the handle is the stem, the foot is the side branch, and the stem runs on past the
  # crotch as a chopped-off stub, so it reads as a fork and not a bent dowel. The blade is a greenstone blank knapped to
  # shape and then ground: its flats and ridges are polished, the deeper flake scars are left matte, and the working end
  # is ground to one long bevel (30 deg) on the face toward the handle, with a slightly curved edge. The blade sits flat on
  # a shaved seat on the foot, held by three sinew wraps that are wound tight round blade and foot together. A sandstone
  # whetstone lies with it. Put down on its side.
  global KIND; parts = []; zc = 0.0245; Lh = 0.40; Z = Vector((0, 0, 1))
  wood = mat_once('adzehaft', lambda: cp_scan('seasoned branch haft, bark stripped', 'rough_wood', rough_min=0.55, sat=0.6, target=(0.50, 0.42, 0.33), spec=0.12))
  ang = math.radians(65); f = Vector((-math.cos(ang), -math.sin(ang), 0)); n_in = Vector((-f.y, f.x, 0))
  if n_in.dot(Vector((-1, 0, 0))) < 0: n_in = -n_in
  K = Vector((Lh, 0, zc)); seats = n_in
  # --- stem: handle from the worn butt to the crotch, then the stub of the stem past it, chopped off on a slant
  def hy(t): return 0.010 * math.sin(math.pi * min(t, 1.0)) * (1 - 0.45 * math.sin(2 * math.pi * min(t, 1.0)))
  stub = 0.034; rows = []; NS = 44; k_ = 20
  for j in range(NS + 1):
    x = (Lh + stub) * j / NS; t = x / Lh
    r_ = 0.0142 + 0.0012 * t + 0.0030 * math.exp(-((x - Lh) / 0.030) ** 2)   # thickens to the crotch, swells where the limb leaves
    r_ *= 1 + 0.045 * math.exp(-((t - 0.31) / 0.03) ** 2) + 0.035 * math.exp(-((t - 0.66) / 0.025) ** 2)   # two small healed knots
    if x < 0.012: r_ *= 0.80 + 0.20 * math.sqrt(x / 0.012) + 0.06 * (1 - x / 0.012)   # rounded, hand-worn butt
    ring = sec_ring(Vector((x, hy(t), zc)), Vector((0, 1, 0)), Z, r_ * 1.02, r_ * 0.97, 2.0, k_, rot=0.35 * t)
    if j >= NS - 1:   # the chop: one slanted cut across the stub, the far side bevelled where the stroke broke through
      x_cut = Lh + stub - (0.0 if j == NS else 0.004)
      ring = [Vector((x_cut + 0.55 * (p.y - hy(t)) - (0.004 if j == NS and (p.z - zc) > 0.006 else 0.0), p.y, p.z)) for p in ring]
    rows.append(ring)
  stem_bm = _k1_loft_uv(rows, k_)
  # --- foot: the side branch, flaring out of the stem at the crotch, shaved flat on the face the blade sits on
  frows = []; NF = 34; Lf = 0.128
  for j in range(NF + 1):
    u = j / NF; s = -0.010 + (Lf + 0.010) * u
    flare = 0.0058 * math.exp(-((s + 0.004) / 0.020) ** 2)
    w_ = 0.0143 - 0.0018 * u + flare; h_ = 0.0168 - 0.0016 * u + flare
    if u > 0.93: e_ = (u - 0.93) / 0.07; w_ *= 1 - 0.30 * e_ ** 2; h_ *= 1 - 0.22 * e_ ** 2   # end trimmed, arrises eased
    frows.append(sec_ring(K + f * s, seats, Z, w_, h_, 2.0 + 1.4 * min(1.0, max(0.0, (s - 0.02) / 0.02)), k_, rot=0.0))
  foot_bm = _k1_loft_uv(frows, k_, v0=0.42)
  def foot_half(s):   # half width of the foot toward the seat at s (the blade's bed)
    u = (s + 0.010) / (Lf + 0.010); return 0.0143 - 0.0018 * u + 0.0058 * math.exp(-((s + 0.004) / 0.020) ** 2)
  # --- blade: knapped greenstone, ground and polished, single bevel toward the handle (30 deg)
  bl0, bl1 = 0.034, 0.168; NB, KB = 96, 56; g_ = random.Random(SEED * 7 + 3)
  bev = math.tan(math.radians(30)); h0 = 0.0002; seat_d = 0.0014   # bed 1.4 mm into the shaved seat
  def wd(u): return 0.0165 + 0.0065 * u ** 1.4   # half width: 33 mm at the poll, 46 mm at the edge
  def tb(u): return 0.0192 * (0.66 + 0.34 * math.sin(math.pi / 2 * min(1.0, u / 0.45)))   # body thickness, poll thinner
  scars = []
  for q in range(40):   # flake scars struck in from both margins and across the crown
    u = g_.uniform(0.03, 0.80); side = g_.choice((-1, 1)); R = g_.uniform(0.006, 0.013) if q < 34 else g_.uniform(0.008, 0.014)
    a_ = side * wd(u) * g_.uniform(1.00, 1.18) if q < 34 else g_.uniform(-0.5, 0.5) * wd(u)   # margins: struck from the edge, they bite in from the side
    scars.append((u, a_ - side * R * g_.uniform(0.15, 0.40) * (1 if q < 34 else 0), R, g_.uniform(0.50, 0.85) if q < 34 else g_.uniform(0.12, 0.22)))   # crown scars: only their deepest part survived the grinding
  brows = []
  for j in range(NB + 1):
    u = 1 - (1 - j / NB) ** 1.35; ring = []   # rows closer together toward the edge
    for k in range(KB):
      th = 2 * math.pi * k / KB; ct, st = math.cos(th), math.sin(th)
      a = math.copysign(abs(ct) ** 0.42, ct) * wd(u); an = a / wd(u)
      s = bl0 + (bl1 - 0.0045 * an * an - bl0) * u   # slightly curved edge in plan
      d = (bl1 - 0.0045 * an * an) - s   # distance back from the edge
      if st >= 0:
        body = tb(u) * (1 - 0.22 * an * an) * abs(st) ** 0.55
        ground = body * 0.94; h = ground
        for (su, sa, R, dep) in scars:
          ds_ = (s - (bl0 + (bl1 - bl0) * su)); da_ = a - sa; dd = ds_ * ds_ + da_ * da_
          if dd < R * R:
            cut = body + R * (1 - dep) - math.sqrt(R * R - dd)   # dent from a sphere sitting just above the crown
            fade = max(0.0, min(1.0, (0.95 - u) / 0.10))   # the grinder took them off toward the edge
            cut = body - (body - cut) * fade
            h = min(h, cut)
        if u < 0.08:   # pecked poll: hammer-dressed, not ground
          h -= 0.0006 * (0.5 + 0.5 * math.sin(k * 2.3 + j * 3.1)) * (1 - u / 0.08)
        hb = h0 + bev * d
        h = min(h, hb)
        h = max(h, h0 * abs(st), 0.45 * min(hb, body))   # a scar never goes through
      else:
        h = -(0.0011 * (1 - an ** 4) * min(1.0, d / 0.02) + 0.00015) * abs(st) ** 0.5 * (1 if d > 0.0002 else 0.3)
      ring.append(K + f * s + seats * (foot_half(s) - seat_d + h) + Z * a)
    brows.append(ring)
  blade_bm = bm_loft(brows)
  # one texture in the blade's own (u, across) space, polished where it was ground and matte where a scar or the pecked
  # poll was left: the mask is the same scar arithmetic as the geometry, per pixel, so the patches have smooth edges
  # (per-face materials made staircase edges at this mesh size). Dorsal face in v 0-0.48, flat back in v 0.52-1.
  blade_bm.verts.ensure_lookup_table(); uvb = blade_bm.loops.layers.uv.verify(); nv_ = (NB + 1) * KB
  for fc in blade_bm.faces:
    for lp in fc.loops:
      i_ = lp.vert.index
      if i_ >= nv_: lp[uvb].uv = (0.5, 0.5); continue
      j_, k2 = divmod(i_, KB); th = 2 * math.pi * k2 / KB; ct, st = math.cos(th), math.sin(th)
      uu = 1 - (1 - j_ / NB) ** 1.35; an = math.copysign(abs(ct) ** 0.42, ct)
      lp[uvb].uv = (uu, (an + 1) / 2 * 0.48 + (0.0 if st >= 0 else 0.52))
  N_ = 1024; gu = (np.arange(N_) + 0.5) / N_; gv = (np.arange(N_) + 0.5) / N_
  U_, V_ = np.meshgrid(gu, gv); AN = np.clip(V_ / 0.48 * 2 - 1, -1, 1)
  S_ = bl0 + (bl1 - 0.0045 * AN * AN - bl0) * U_; A_ = AN * (0.0165 + 0.0065 * U_ ** 1.4); Dd = (bl1 - 0.0045 * AN * AN) - S_
  TB = 0.0192 * (0.66 + 0.34 * np.sin(np.pi / 2 * np.minimum(1.0, U_ / 0.45))); BODY = TB * (1 - 0.22 * AN * AN)
  depth = np.zeros_like(U_)
  for (su, sa, R, dep) in scars:
    dd = (S_ - (bl0 + (bl1 - bl0) * su)) ** 2 + (A_ - sa) ** 2; inn = dd < R * R
    dpt = np.where(inn, np.sqrt(np.maximum(R * R - dd, 0)) - R * (1 - dep) - 0.06 * BODY, 0.0) * np.clip((0.95 - U_) / 0.10, 0, 1)
    depth = np.maximum(depth, dpt)
  mask = np.clip((depth - 0.0004) / 0.0006, 0, 1)
  mask = np.maximum(mask, np.clip(1 - U_ / 0.08, 0, 1) ** 0.7)   # pecked poll
  mask = np.where(h0 + bev * Dd < 0.94 * BODY, 0.0, mask)   # the bevel was ground through everything
  mask = np.where(V_ > 0.50, 0.0, mask)   # flat back: ground
  g2 = np.random.default_rng(SEED + 53); veil = _k1_smooth(g2, N_, 6); vein = np.clip(1 - np.abs(_k1_smooth(g2, N_, 11) + 0.6 * _k1_smooth(g2, N_, 29)) * 4.0, 0, 1) ** 4
  fleck = (g2.random((N_, N_)) > 0.985).astype(np.float32); grit = g2.normal(0, 1, (N_, N_)).astype(np.float32); grit = (grit + np.roll(grit, 1, 0) + np.roll(grit, 1, 1)) / 3
  rip = np.sin(2 * np.pi * (_k1_smooth(g2, N_, 3) * 2.0 + U_ * 60))
  pol = np.array((0.072, 0.080, 0.066), np.float32)[None, None] * (1 + 0.22 * veil[..., None] + 0.32 * vein[..., None] - 0.35 * fleck[..., None])
  kn = np.array((0.108, 0.113, 0.098), np.float32)[None, None] * (1 + 0.18 * veil[..., None] + 0.05 * rip[..., None] + 0.07 * grit[..., None])
  M3 = mask[..., None].astype(np.float32); col = pol * (1 - M3) + kn * M3
  rough = (np.clip(0.40 + 0.08 * veil + 0.05 * fleck, 0.33, 0.6) * (1 - mask) + np.clip(0.68 + 0.06 * veil + 0.05 * grit, 0.55, 0.85) * mask).astype(np.float32)
  hgt = 0.15 * veil - 0.2 * fleck + mask * (0.25 * rip + 0.3 * grit)
  bmat = image_mat('greenstone blade, ground and polished, scars left matte', np.dstack([_k1_srgb(col), np.ones((N_, N_), np.float32)]).astype(np.float32), rough, spec=0.4, nrm=height_to_normal(hgt, 0.8).astype(np.float32))
  info.setdefault('blade_knapped_share', round(float(mask[V_ <= 0.48].mean()), 3))
  # --- sinew wraps, wound on the blade and foot as built (before they become objects)
  wraps = []; ha, hb_ = 0.0012, 0.00055
  for s0, tn in ((0.045, 7), (0.078, 6), (0.108, 6)):
    wraps.append(_k1_wrap([foot_bm, blade_bm], K, f, seats, Z, s0, tn, ha, hb_))
  for bm_ in [stem_bm, foot_bm, blade_bm] + wraps: bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces[:])   # the foot and the ribbon lofted inside out (found by the bind check)
  haft = weld([mesh_obj(ID + '_haft', stem_bm, wood, uv=False), mesh_obj(ID + '_foot', foot_bm, wood, uv=False)])
  blade = mesh_obj(ID + '_blade', blade_bm, bmat, uv=False)
  parts = [haft, blade] + [mesh_obj(ID + '_wrap%d' % (i + 1), w, mat_once('adzesinew', lambda: flat_mat('dried sinew lashing, aged', (0.13, 0.085, 0.045), rough=0.6, spec=0.3))) for i, w in enumerate(wraps)]   # 15 Dec: bright sinew read as yellow tape
  # lay it down: pivot about y near the blade so the butt comes down to the ground too
  rh = 0.0142 * 0.80; tilt = math.asin((zc - rh) / (Lh - 0.03))
  M = Matrix.Translation((Lh - 0.03, 0, 0)) @ Matrix.Rotation(tilt, 4, 'Y') @ Matrix.Translation((-(Lh - 0.03), 0, 0))
  for o in parts: o.data.transform(M)
  lo = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
  T = Matrix.Translation((0, 0, -lo)) @ M
  for o in parts: o.data.transform(Matrix.Translation((0, 0, -lo)))
  P = lambda q: T @ Vector(q); D = lambda q: (T.to_3x3() @ Vector(q)).normalized()
  finish_static(parts); info['parts'] += ['branch-fork haft', 'knapped and ground greenstone blade', 'three sinew wraps']
  e_mid = K + f * bl1 + seats * (foot_half(bl1) - seat_d + h0)
  tool_point('hold', tuple(P((0.10, hy(0.25), zc))), 'hold', grip_axis=list(D((1, 0, 0))), grip='power')
  ew = wd(1.0)
  tool_point('chop', tuple(P(e_mid)), 'chop', edge=[list(P(e_mid - Z * ew * 0.6)), list(P(e_mid + Z * ew * 0.6))], blade=ID + '_blade', blade_normal=list(D(seats)), cut_dir=list(D(f)))
  tool_point('hollow', tuple(P(e_mid)), 'hollow', edge=[list(P(e_mid - Z * ew * 0.6)), list(P(e_mid + Z * ew * 0.6))], swing_normal=list(D(Z)), swing_centre=list(P((0.05, 0, zc))))
  tool_point('bind', tuple(P(K + f * 0.085 + seats * foot_half(0.085))), 'bind', wraps=[ID + '_wrap%d' % (i + 1) for i in range(len(wraps))], parts=[ID + '_blade', ID + '_haft'], thread_mm=[ha * 2000, hb_ * 2000])
  n = content('whetstone', 'sandstone whetstone (worn hollow on top)', 'tool', ['hold', 'sharpen'], ROOT, (0.20, 0.08, 0.0), (0, 0, 0.3))
  # a flat river cobble of fine sandstone, its top worn into a long shallow hollow by sharpening
  ws = bmesh.new(); bmesh.ops.create_icosphere(ws, subdivisions=4, radius=1.0)
  for v in ws.verts:
    c_ = v.co.copy(); c_ *= 1 + 0.07 * noise.noise(c_ * 1.7 + Vector((SEED, 2, 0)))
    x_, y_, z_ = c_.x * 0.060, c_.y * 0.029, c_.z * 0.013
    if z_ > 0.006: z_ = 0.006 + (z_ - 0.006) * 0.25   # ground flat on top
    z_ -= 0.0035 * max(0.0, 1 - (x_ / 0.045) ** 2 - (y_ / 0.018) ** 2) * (1 if c_.z > 0 else 0)   # the worn hollow
    if z_ < -0.010: z_ = -0.010 + (z_ + 0.010) * 0.3   # flatter where it lies
    v.co = Vector((x_, y_, z_ + 0.0105))
  sand = mat_once('whet_sandstone', lambda: cp_scan('fine sandstone', 'rock_face_03', rough_min=0.72, sat=0.55, target=(0.36, 0.31, 0.24), spec=0.2))
  mesh_obj(n.name + '_stone', ws, sand, parent=n)
  c_use(n, 'hold', (0, 0, 0.01), grip_axis=[0, 1, 0]); c_use(n, 'sharpen', (0, 0, 0.0130), normal=[0, 0, 1])
  KIND = 'tool'; era_meta(era='I', type='adze', stable_margin_m=0.005, mass_kg=1.05, front=[0, -1], rest='ground', note='woodworking tool: hollows canoes and bowls')
R_['stone_adze'] = stone_adze

# ======================================================================== fish leister
def _k1_rod(pts, rs, seg=12):
  """round rod along a polyline with a radius per point (lofted rings, capped)"""
  rows = []
  for i, p in enumerate(pts):
    d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); a_ = d.orthogonal().normalized(); b_ = d.cross(a_)
    rows.append(sec_ring(p, a_, b_, max(rs[i], 0.0003), max(rs[i], 0.0003), 2.0, seg))
  return bm_loft(rows)
def fish_leister():
  # three-pronged fish spear for the shallows: a 2.3 m ash shaft; a bone centre point set in pitch in the split end; two
  # springy side prongs of green wood lashed to the shaft that open round a fish and close on it, each carrying a
  # bone barb turned inward and back so the fish cannot slip off. Put down on the ground, prongs flat.
  global KIND; L = 2.30; r = 0.0115; parts = []; Z = Vector((0, 0, 1))
  parts.append(shaft('shaft', L, r, 0.0098, _e1_wood(), z=r, bend=0.003))
  # centre point: polished bone, 150 mm, round, set 40 mm into the shaft end
  cp = [Vector((L - 0.040 + 0.150 * t, 0, r)) for t in np.linspace(0, 1, 16)]
  parts.append(mesh_obj(ID + '_point', _k1_rod(cp, [0.0060 - 0.0012 * t if t < 0.55 else (0.0053 - 0.0050 * ((t - 0.55) / 0.45) ** 0.9) for t in np.linspace(0, 1, 16)], 14), _k1_bone_aged()))
  parts.append(mesh_obj(ID + '_pitch', bm_loft([sec_ring((L - 0.030 + k * 0.006, 0, r), Vector((0, 1, 0)), Z, 0.0104 - 0.0006 * k, 0.0102 - 0.0006 * k, 2.0, 16) for k in range(6)]), _e1_pitch()))
  tipx = L + 0.110
  for sgn in (1, -1):
    # prong: lies against the shaft for 120 mm, opens to 34 mm off the axis, closes again toward the point
    pts, rs = [], []
    for t in np.linspace(0, 1, 26):
      x = L - 0.150 + 0.330 * t; off = (r + 0.0050) if x < L - 0.03 else (r + 0.0050) + 0.019 * math.sin(math.pi * min(1.0, (x - (L - 0.03)) / 0.20)) ** 0.8 - 0.012 * max(0.0, (x - (L + 0.12)) / 0.06)
      pts.append(Vector((x, sgn * off, r))); rs.append(0.0050 - 0.0018 * t)
    parts.append(mesh_obj(ID + '_prong%d' % (sgn > 0), _k1_rod(pts, rs, 12), _e1_wood(), grain=0))
    # barb: a curved sliver of bone lashed on the prong's inner face, tip turned in and back toward the shaft
    pe = pts[-1]; bp = [pe + Vector((-0.012, -sgn * 0.002, 0)), pe + Vector((0.004, -sgn * 0.004, 0)), pe + Vector((0.006, -sgn * 0.010, 0)), pe + Vector((-0.004, -sgn * 0.019, 0))]
    bp_s = [bp[0].lerp(bp[1], t) if t < 1 else bp[1] for t in np.linspace(0, 1, 5)] + [bp[1].lerp(bp[2], t) for t in np.linspace(0.25, 1, 4)] + [bp[2].lerp(bp[3], t) for t in np.linspace(0.25, 1, 5)]
    parts.append(mesh_obj(ID + '_barb%d' % (sgn > 0), _k1_rod(bp_s, [0.0026, 0.0028, 0.0029, 0.0029, 0.0028, 0.0026, 0.0024, 0.0022, 0.0020, 0.0016, 0.0012, 0.0008, 0.0005, 0.0003], 10), _k1_bone_aged()))
    parts.append(mesh_obj(ID + '_barblash%d' % (sgn > 0), _k1_band(pe + Vector((-0.020, -sgn * 0.0005, 0)), Vector((0, 1, 0)), Z, 0.0036, 0.0032, Vector((1, 0, 0)), 0.0, 5, 0.0007, 16, 2.4), _e1_sinew()))
    # barb tip for the check
    if sgn > 0: barb_tip = bp[3]
  # lashing: sinew round shaft and both prongs (two bands)
  for x0, tn in ((L - 0.140, 9), (L - 0.075, 7)):
    parts.append(mesh_obj(ID + '_lash%d' % int(x0 * 1000), _k1_band(Vector((0, 0, r)), Vector((0, 1, 0)), Z, r + 0.0100, r + 0.0002, Vector((1, 0, 0)), x0, tn, 0.0010, 28, 3.2), _e1_sinew()))
  parts = [weld(parts)]
  finish_static(parts); info['parts'] += ['ash shaft', 'bone centre point', 'two springy prongs', 'two bone barbs', 'sinew lashings']
  tip = L - 0.040 + 0.150
  tool_point('hold', (L * 0.45, 0, r), 'hold', grip_axis=[1, 0, 0], grip='overhand')
  tool_point('thrust', (tip, 0, r), 'thrust', tip=[tip, 0, r], dir=[1, 0, 0], max_mm=8)
  tool_point('spear_fish', (barb_tip.x, 0, r), 'spear_fish', axis=[[L, 0, r], [tip, 0, r]], barb_tips=[[barb_tip.x, barb_tip.y, r], [barb_tip.x, -barb_tip.y, r]], gap_mm=[3, 15], open_mm=[25, 70])
  KIND = 'tool'; era_meta(era='I', type='leister', stable_margin_m=0.005, mass_kg=0.85, front=[0, -1], rest='ground', note='fishing tool, no gore')
R_['fish_leister'] = fish_leister

# ======================================================================== spear-thrower and darts
def spear_thrower():
  # spear-thrower (a lever that lengthens the arm): a 560 mm board of seasoned wood, thick at the hand, thin and
  # slightly dished along the dart, ending in a carved antler spur that fits the cup in a dart's butt; two hide finger
  # loops at the hand end. Two darts lie with it: 1.6 m light shafts, knapped points, split-feather fletching and a
  # cupped butt. Lies flat.
  global KIND; parts = []; Ls = 0.560; Z = Vector((0, 0, 1))
  rows = []
  for j in range(41):
    t = j / 40; x = Ls * t
    w = 0.0135 + 0.0085 * math.sin(math.pi * min(1.0, t / 0.9)) ** 0.6 - 0.006 * max(0.0, (t - 0.9) / 0.1)   # narrow grip, broad middle, tapers to the spur
    h = 0.0080 - 0.0035 * min(1.0, t / 0.35) + 0.0006 * math.sin(t * 19)   # thick at the hand, thin toward the spur
    rows.append(sec_ring(Vector((x, 0, h)), Vector((0, 1, 0)), Z, w, h, 2.6, 20))
  board = bm_loft(rows)
  for v in board.verts:   # dish the upper face along the dart's line
    if v.co.z > 0.004 and abs(v.co.y) < 0.012: v.co.z -= 0.0012 * (1 - (v.co.y / 0.012) ** 2) * min(1.0, v.co.x / 0.15)
  parts.append(mesh_obj(ID + '_board', board, _e1_wood(), grain=0))
  # antler spur: rises from the far end, its tip turned back toward the hand (the dart's cup sits on it)
  sx = Ls - 0.018; sp = [Vector((sx + 0.010, 0, 0.003)), Vector((sx + 0.006, 0, 0.010)), Vector((sx, 0, 0.0160)), Vector((sx - 0.008, 0, 0.0185)), Vector((sx - 0.015, 0, 0.0190))]
  sp_s = [sp[i].lerp(sp[i + 1], t) for i in range(4) for t in (0, 0.5)] + [sp[4]]
  parts.append(mesh_obj(ID + '_spur', _k1_rod(sp_s, [0.0065, 0.0058, 0.0050, 0.0044, 0.0038, 0.0032, 0.0026, 0.0021, 0.0014], 14), _k1_bone_aged()))
  parts.append(mesh_obj(ID + '_spurlash', _k1_band(Vector((0, 0, 0.0045)), Vector((0, 1, 0)), Z, 0.0125, 0.0050, Vector((1, 0, 0)), sx - 0.004, 6, 0.0008, 24, 3.0), _e1_sinew()))
  # finger loops: two hide loops either side of the grip
  for sgn in (1, -1):
    lp = [Vector((0.085 + 0.022 * math.cos(a_) * 0.6, sgn * (0.0140 + 0.010 * (1 + math.sin(a_))), 0.004 + 0.0045 * math.cos(a_) * 0 + 0.0015)) for a_ in np.linspace(-math.pi / 2, 3 * math.pi / 2, 25)]
    parts.append(mesh_obj(ID + '_loop%d' % (sgn > 0), bm_tube(lp, 0.0015, 6), _k1_thong()))
  parts.append(mesh_obj(ID + '_griplash', _k1_band(Vector((0, 0, 0.008)), Vector((0, 1, 0)), Z, 0.0137, 0.0081, Vector((1, 0, 0)), 0.072, 7, 0.0011, 28, 2.6), _k1_thong()))
  parts = [weld(parts)]
  finish_static(parts); info['parts'] += ['thrower board', 'antler spur', 'hide finger loops']
  spur_tip = sp[4]
  tool_point('hold', (0.05, 0, 0.008), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('hook', tuple(spur_tip), 'hook', dir=[-1, 0, 0], dart='dart', lever_m=round(Ls - 0.05, 3))
  for k in range(2):
    n = content('dart%d' % k if k else 'dart', 'light dart with knapped point and cupped butt', 'tool', ['hold', 'throw'], ROOT, (-0.55, -0.06 - 0.035 * k, 0.0), (0, 0, 0.02 * (1 - 2 * k)), cup_d_mm=8.0)
    Ld, rd = 1.60, 0.0062
    rows = []
    for j in range(41):
      t = j / 40; rr = rd * (1 - 0.18 * abs(t - 0.45)) ; rows.append(sec_ring(Vector((Ld * t, 0, rd)), Vector((0, 1, 0)), Z, rr, rr, 2.0, 12))
    db = bm_loft(rows)
    _k1_uv_cyl(mesh_obj(n.name + '_shaft', db, _e1_wood(), parent=n, grain=0), 0, (0, rd))
    # cupped butt: a short collar of hide-wrapped wood, hollowed (the spur's tip sits in it)
    cup = bm_lathe([(0.0047, 0.0), (0.0068, 0.0), (0.0070, 0.018), (0.0062, 0.022), (0.0, 0.022)] + [(0.0, 0.006), (0.0040, 0.006), (0.0040, 0.0003)][::-1][::-1], 20)
    cup = _k1_revolve([(0.0, 0.006), (0.0040, 0.006), (0.0040, 0.0), (0.0069, 0.0), (0.0071, 0.016), (0.0063, 0.022), (0.0, 0.022)], 20)
    for v in cup.verts: v.co = Vector((v.co.z - 0.004, v.co.y, v.co.x + rd))
    mesh_obj(n.name + '_cup', cup, _k1_thong(), parent=n)
    pt = knapped('dart%d_point' % k, 0.060, 0.020, 0.0065, _e1_flint(), at=(Ld - 0.018, 0, rd), base=0.12, scars=20, parent=n)
    mesh_obj(n.name + '_ptlash', _k1_band(Vector((0, 0, rd)), Vector((0, 1, 0)), Z, rd + 0.0004, rd + 0.0004, Vector((1, 0, 0)), Ld - 0.030, 7, 0.0007, 20, 2.0), _e1_sinew(), parent=n)
    for sgn in (1, -1):   # two split half-feathers, tied fore and aft
      fb = bmesh.new(); fr = []
      for j in range(12):
        t = j / 11; x = 0.035 + 0.14 * t; hgt = 0.010 * math.sin(math.pi * min(1.0, t * 1.15)) ** 0.7
        fr.append((fb.verts.new((x, sgn * (rd + 0.0002), rd)), fb.verts.new((x + 0.012 * t, sgn * (rd + 0.0002 + hgt * 0.92), rd + 0.0006 + hgt * 0.38))))
      for j in range(11): fb.faces.new((fr[j][0], fr[j + 1][0], fr[j + 1][1], fr[j][1]))
      bmesh.ops.solidify(fb, geom=fb.faces[:], thickness=0.0005)
      mesh_obj(n.name + '_feather%d' % (sgn > 0), fb, mat_once('feather', lambda: flat_mat('split crane feather', (0.20, 0.17, 0.13), rough=0.6, spec=0.3)), parent=n)
    c_use(n, 'hold', (Ld * 0.45, 0, rd), grip_axis=[1, 0, 0]); c_use(n, 'nock', (-0.004, 0, rd), dir=[1, 0, 0], cup_d_mm=8.0); c_use(n, 'throw', (Ld * 0.5, 0, rd), tip=[Ld + 0.04, 0, rd], butt=[-0.004, 0, rd])
  KIND = 'tool'; era_meta(era='I', type='spear_thrower', stable_margin_m=0.004, mass_kg=0.25, front=[0, -1], rest='ground', note='hunting tool, no gore')
R_['spear_thrower'] = spear_thrower

# ======================================================================== sewing kit
def sewing_kit():
  # a sewing kit rolled out on its smoked-hide wrapper: a bird-bone needle case closed with a wooden plug on a thong,
  # three bone needles (one threaded with sinew), and a skein of twisted sinew thread.
  global KIND; parts = []; Z = Vector((0, 0, 1)); mt = 0.0025
  rk = random.Random(SEED + 9); out = []
  for k in range(48):   # the wrapper: an irregular cut hide, roughly 340 x 240 mm
    t = 2 * math.pi * k / 48; rr = 1 + 0.035 * math.sin(3 * t + 1) + 0.02 * math.sin(7 * t) + rk.uniform(-0.01, 0.01)
    ct, st = math.cos(t), math.sin(t); out.append((0.170 * rr * (abs(ct) ** 0.5) * (1 if ct >= 0 else -1), 0.120 * rr * (abs(st) ** 0.5) * (1 if st >= 0 else -1)))
  # 14 Dec: the flat cut slab read as a placemat (-4.5 vs control -0.8). Hide is now concentric rings (a radial grid), its
  # rim lifting and waving like a hide that has been rolled; the tie end (-x) and the middle where the kit lies stay flat
  def lift(x, y, s):
    a = math.atan2(y, x); away = 0.5 + 0.5 * math.cos(a)   # 0 at the tie end, 1 at the far end
    return 0.0 if s < 0.78 else ((s - 0.78) / 0.22) ** 1.6 * (0.004 + 0.007 * away) * (1 + 0.45 * math.sin(3 * a + 0.7))
  S = [1.0, 0.95, 0.9, 0.84, 0.78, 0.66, 0.52, 0.38, 0.24, 0.12, 0.04]
  top = [[Vector((x * s_, y * s_, mt + lift(x, y, s_))) for x, y in out] for s_ in S]
  bot = [[Vector((x * s_, y * s_, lift(x, y, s_))) for x, y in out] for s_ in S]
  mat_ = bm_loft(top[::-1] + bot)   # centre top -> rim -> centre bottom; caps close the two tiny centre rings
  parts.append(mesh_obj(ID + '_wrap', mat_, _k1_buckskin(), smooth=True))
  # thong ties sewn at one edge
  for k, y0 in enumerate((-0.03, 0.03)):
    tp = [Vector((-0.168 + 0.004 * math.sin(i), y0 + 0.003 * i * (1 if k else -1) * 0.3, mt + 0.0012)) + Vector((-0.012 * i, 0, 0)) * (1 if i < 1 else 1) for i in range(1)]
    tp = [Vector((-0.160, y0, mt + 0.0012)), Vector((-0.185, y0 + 0.006 * (1 if k else -1), mt + 0.0012)), Vector((-0.215, y0 + 0.004 * (1 if k else -1), mt + 0.0012)), Vector((-0.245, y0 + 0.012 * (1 if k else -1), mt + 0.0012))]
    pts_ = [tp[i].lerp(tp[i + 1], s_) for i in range(3) for s_ in (0, 0.5)] + [tp[3]]
    for p_ in pts_:
      if p_.x < -0.170: p_.z = 0.0012
    parts.append(mesh_obj(ID + '_tie%d' % k, bm_tube(pts_, 0.0012, 6), _k1_thong()))
  # needle case: crane leg bone, 120 mm, bore 9 mm; the far end closed with a pitch plug
  ro, ri, Lc = 0.0068, 0.0046, 0.120; cz = mt + ro + 0.0001; cx0 = -0.090; cy = 0.055
  case = _k1_hollow_tube(list(np.linspace(0, Lc, 31)), lambda x, t: ro * (1 + 0.04 * math.sin(x * 70)) + 0.0006 * math.exp(-x / 0.01), ri, cz, 28, cy)
  for v in case.verts: v.co.x += cx0
  parts.append(mesh_obj(ID + '_case', case, _k1_bone_aged(), grain=0))
  parts.append(mesh_obj(ID + '_casecap', _k1_rod([Vector((cx0 + Lc - 0.006 + 0.0015 * i, cy, cz)) for i in range(5)], [ri - 0.0001, ri - 0.0001, ri - 0.0001, ri - 0.0001, ri - 0.0002], 20), _e1_pitch()))
  finish_static(parts)
  pl = node('plug', (cx0, cy, cz), {'use': 'unstop', 'joint': 'slide', 'axis': [-1, 0, 0], 'range_m': [0, 0.03]})
  mesh_obj(pl.name + '_wood', _k1_rod([Vector((-0.009 + 0.0185 * t, 0, 0)) for t in np.linspace(0, 1, 9)], [0.0050, 0.0062, 0.0064, 0.0062, 0.0058, ri - 0.0003, ri - 0.0003, ri - 0.0004, ri - 0.0008], 20), _e1_wood(), parent=pl, grain=0)
  # needles: 75-95 mm, polished bone, an eye drilled through near the butt
  nd_ = []
  for k, (x0, y0, Ln, rot) in enumerate(((-0.040, -0.020, 0.090, 0.10), (-0.030, -0.045, 0.080, -0.05), (-0.025, -0.068, 0.072, 0.02))):
    rn = 0.0015; nz = mt + rn
    n = content('needle%d' % k if k else 'needle', 'bone needle', 'tool', ['hold', 'pierce', 'sew'], ROOT, (x0, y0, 0.0), (0, 0, rot))
    nb = _k1_rod([Vector((Ln * t, 0, nz)) for t in np.linspace(0, 1, 18)], [rn * min(1.0, 0.75 + 0.25 * t / 0.1) if t < 0.85 else max(0.00035, rn * (1 - (t - 0.85) / 0.15) ** 0.9) for t in np.linspace(0, 1, 18)], 12)
    needle = mesh_obj(n.name + '_bone', nb, _k1_bone_aged())   # cut in its own frame, then hung on its node
    _k1_cut(needle, [bm_box(0.0026, 0.004, 0.0009, (0.0065, 0, nz), bevel=0.0003, seg=2)])   # eye: 2.6 x 0.9 mm slot, through sideways
    needle.parent = n
    c_use(n, 'hold', (Ln * 0.4, 0, nz), grip_axis=[1, 0, 0]); c_use(n, 'pierce', (Ln, 0, nz), tip=[Ln, 0, nz], dir=[1, 0, 0])
    nd_.append((n, Ln, nz))
  # thread: sinew through the first needle's eye, its tails lying loose on the hide
  n0, Ln0, nz0 = nd_[0]; trd = 0.00030
  tp = [Vector((0.0065, -0.012, mt + trd)), Vector((0.0065, -0.006, mt + trd + 0.0006)), Vector((0.0065, -0.002, nz0)), Vector((0.0065, 0.0, nz0)), Vector((0.0065, 0.002, nz0)), Vector((0.0068, 0.006, mt + trd + 0.0006)), Vector((0.005, 0.012, mt + trd)), Vector((-0.02, 0.030, mt + trd)), Vector((-0.06, 0.026, mt + trd)), Vector((-0.09, 0.040, mt + trd))]
  mesh_obj(n0.name + '_thread', bm_tube(tp, trd, 6), _e1_sinew(), parent=n0)
  tp2 = [Vector((0.0065, -0.012, mt + trd)), Vector((-0.015, -0.020, mt + trd)), Vector((-0.040, -0.014, mt + trd)), Vector((-0.062, -0.022, mt + trd))]
  mesh_obj(n0.name + '_tail', bm_tube([tp2[0] + Vector((0, -0.0007, 0))] + tp2[1:], trd, 6), _e1_sinew(), parent=n0)
  # skein of twisted sinew thread
  sk = content('thread', 'skein of twisted sinew thread', 'tool', ['hold', 'sew'], ROOT, (0.085, -0.035, 0.0), (0, 0, 0.4))
  g_ = bmesh.new(); rs_ = random.Random(SEED + 14)
  for k in range(14):
    a0 = rs_.uniform(0, 6.28); r0 = rs_.uniform(0.020, 0.026); pts_ = []
    for s_ in range(40):
      a = a0 + 2 * math.pi * s_ / 39; pts_.append(Vector((math.cos(a) * r0 * 1.35, math.sin(a) * r0 * 0.8, mt + 0.0006 + 0.0011 * (k % 3) + 0.0004 * math.sin(a * 3 + k))))
    bm_merge(g_, bm_tube(pts_, 0.0006, 5))
  mesh_obj(sk.name + '_coil', g_, _e1_sinew(), parent=sk)
  c_use(sk, 'hold', (0, 0, mt + 0.003)); c_use(sk, 'sew', (0.03, 0, mt + 0.002))
  use_point('hold', (cx0 + 0.06, cy, cz), 'hold', grip_axis=[1, 0, 0], grip='pair')
  use_point('unstop', (cx0 - 0.009, cy, cz), 'unstop', target='plug')
  n0p = n0.matrix_world
  bpy.context.view_layer.update()
  eye_w = n0.matrix_world @ Vector((0.0065, 0, nz0)); ax_w = (n0.matrix_world.to_3x3() @ Vector((0, 1, 0))).normalized()
  tip_w = n0.matrix_world @ Vector((Ln0, 0, nz0)); dir_w = (n0.matrix_world.to_3x3() @ Vector((1, 0, 0))).normalized()
  use_point('thread', tuple(eye_w), 'thread', eye=list(eye_w), eye_axis=list(ax_w), needle=n0.name + '_bone', thread_d_mm=trd * 2000)
  use_point('pierce', tuple(tip_w), 'pierce', tip=list(tip_w), dir=list(dir_w), max_mm=2.5, part=n0.name + '_bone')
  use_point('sew', tuple(eye_w), 'sew', needle='needle', thread='thread')
  KIND = 'tool'; era_meta(era='I', type='sewing_kit', stable_margin_m=0.01, mass_kg=0.25, front=[0, -1], rest='ground')
R_['sewing_kit'] = sewing_kit

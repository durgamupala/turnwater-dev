# Highward sky-deck fight cover (22 Dec, factory round 2; exec'd by make.py like rooms.py). Season 0 needs list:
# "3-4 low pieces at waist height (planters, cargo crates, a bench, a broken railing section)" for the peak-era sky city
# deck fight, third-person camera 3.6 m behind the player, seen at 1.5-10 m. Every piece is 0.9-1.1 m tall where it
# shields, stands on its own base on the deck (z = 0), and carries 'cover' use points: a crouch spot behind it
# (tw {"use": "cover", "crouch": true, "height": h, "facing": [fx, fy]}: facing = the way the player looks over it,
# toward the threat). Front (threat side) is -y; the crouch spots are on +y. Original designs, no text or brands.
#   hw_cover_planter      precast concrete planter, bark mulch, real scanned shrubs + grasses (assets/scatter_bl)
#   hw_cover_crates       two sky-freight crates stacked: composite panels, extruded frames, corner castings, straps
#   hw_cover_rail_broken  glass balustrade bay: one pane crazed in place, the next gone (shards in its clamps and on
#                         the deck), a post bent over and the handrail kinked down with it
#   hw_cover_bench        city bench: powder-coated steel frames, hardwood slats, a high back (0.92 m)
COVER_RECIPES = {}
def cover_recipe(fn): COVER_RECIPES[fn.__name__.replace('r_', '', 1)] = fn; return fn

SCATTER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'assets', 'scatter_bl'))

def _cover_points(xs, depth, h, n_side=1):
  """crouch spots 0.45 m behind the back face (+y side), one per x, facing the threat (-y)"""
  for i, x in enumerate(xs):
    use_point('cover%d' % i, (x, depth / 2 + 0.45, 0.0), 'cover', crouch=True, height=round(h, 3), facing=[0, -1], peek=['left', 'right', 'over'])

def _plant(glb, pos, height, yaw=0.0, var=0):
  """a real scanned plant (Poly Haven scan, our scatter set: alpha leaf cards fixed): one variant, LOD0, scaled to
  height, base at pos. Its material is renamed '* leaf' so household/weather.py leaves it alone (SKIP)"""
  import re as _re
  f_ = os.path.join(SCATTER, glb)
  if not os.path.exists(f_): raise SystemExit('PLANT_MISSING ' + f_)
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f_); new_ = list(set(bpy.data.objects) - b0)
  vs_ = sorted(set(_re.sub(r'_LOD\d+(\.\d+)?$', '', o.name) for o in new_ if o.type == 'MESH' and '_LOD' in o.name))
  v_ = vs_[var % len(vs_)] if vs_ else None
  ms_ = [o for o in new_ if o.type == 'MESH' and (v_ is None or (_re.sub(r'_LOD\d+(\.\d+)?$', '', o.name) == v_ and _re.search(r'_LOD0(\.\d+)?$', o.name)))]
  for o in new_:
    if o not in ms_: bpy.data.objects.remove(o)
  bpy.ops.object.select_all(action='DESELECT')
  for o in ms_: o.select_set(True)
  bpy.context.view_layer.objects.active = ms_[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
  if len(ms_) > 1: bpy.ops.object.join()
  o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  zs_ = [v.co.z for v in o.data.vertices]; k_ = height / max(1e-3, max(zs_) - min(zs_))
  o.scale = (k_, k_, k_); o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, yaw); o.location = Vector(pos) - Vector((0, 0, min(zs_) * k_))
  bpy.context.view_layer.update(); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  for m_ in o.data.materials:
    if m_ is not None and 'leaf' not in m_.name: m_.name = m_.name + ' leaf'
  o.name = ID + '_plant_' + glb.replace('_bl.glb', ''); o.parent = ROOT
  return o

def _ring_prism(ox, oy, ix, iy, z0, z1):
  """rectangular ring (outer ox x oy, inner opening ix x iy, centred) from z0 to z1: one closed mesh"""
  bm = bmesh.new(); R = []
  for z in (z0, z1):
    R.append([bm.verts.new((sx * ox / 2, sy * oy / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    R.append([bm.verts.new((sx * ix / 2, sy * iy / 2, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
  ob, ib, ot, it_ = R
  for k in range(4):
    j = (k + 1) % 4
    bm.faces.new((ob[k], ob[j], ot[j], ot[k]))      # outer wall
    bm.faces.new((ib[j], ib[k], it_[k], it_[j]))    # inner wall
    bm.faces.new((ot[k], ot[j], it_[j], it_[k]))    # top
    bm.faces.new((ob[j], ob[k], ib[k], ib[j]))      # bottom
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def _prism(poly, y0, y1):
  """flat prism from a polygon in the x-z plane [(x, z), ...] (counter-clockwise seen from -y), between y0 and y1"""
  bm = bmesh.new(); a = [bm.verts.new((x, y0, z)) for x, z in poly]; b = [bm.verts.new((x, y1, z)) for x, z in poly]; n = len(poly)
  bm.faces.new(a); bm.faces.new(b[::-1])
  for k in range(n): bm.faces.new((a[(k + 1) % n], a[k], b[k], b[(k + 1) % n]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def _flat_prism(poly, z0, z1):
  """flat prism from a polygon in the x-y plane, between z0 and z1 (shards lying on the deck)"""
  bm = bmesh.new(); a = [bm.verts.new((x, y, z0)) for x, y in poly]; b = [bm.verts.new((x, y, z1)) for x, y in poly]; n = len(poly)
  bm.faces.new(a[::-1]); bm.faces.new(b)
  for k in range(n): bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return bm

def _xform(bm, M):
  for v in bm.verts: v.co = M @ v.co
  return bm

def _clip_rect(poly, x0, x1, z0, z1):
  """Sutherland-Hodgman: polygon [(x, z)] clipped to a rectangle"""
  def clip(P, inside, cut):
    out = []
    for i in range(len(P)):
      a, b = P[i - 1], P[i]; ia, ib = inside(a), inside(b)
      if ib:
        if not ia: out.append(cut(a, b))
        out.append(b)
      elif ia: out.append(cut(a, b))
    return out
  def cx(xc):
    return lambda a, b: (xc, a[1] + (b[1] - a[1]) * (xc - a[0]) / (b[0] - a[0]))
  def cz(zc):
    return lambda a, b: (a[0] + (b[0] - a[0]) * (zc - a[1]) / (b[1] - a[1]), zc)
  P = list(poly)
  for ins, cut in ((lambda p: p[0] >= x0, cx(x0)), (lambda p: p[0] <= x1, cx(x1)), (lambda p: p[1] >= z0, cz(z0)), (lambda p: p[1] <= z1, cz(z1))):
    if not P: break
    P = clip(P, ins, cut)
  return P

def _shrink(poly, d):
  """pull every vertex of a polygon d toward its centroid (crack gap)"""
  cx = sum(p[0] for p in poly) / len(poly); cz = sum(p[1] for p in poly) / len(poly); out = []
  for x, z in poly:
    dx, dz = cx - x, cz - z; L = math.hypot(dx, dz)
    out.append((x + dx / L * min(d, L * 0.3), z + dz / L * min(d, L * 0.3)) if L > 1e-9 else (x, z))
  return out

def _area(poly):
  return 0.5 * abs(sum(poly[i - 1][0] * poly[i][1] - poly[i][0] * poly[i - 1][1] for i in range(len(poly))))


@cover_recipe
def r_hw_cover_planter():
  # Precast concrete planter 1.8 x 0.8 m, coping top 0.95 m: a recessed dark plinth (shadow line, not a gap: it is
  # the base it stands on), the body with a planting pocket, a separate lighter coping, bark mulch 13 cm under the rim,
  # three shrubs and a row of grass tufts (real scans).
  Lx, Ly, H = 1.8, 0.8, 0.95; zp, zc, zs = 0.035, 0.89, 0.82   # plinth top, coping underside, mulch bed (body top in the pocket)
  # granular (fine exposed aggregate) precast: brushed_concrete's trowel swirls read as plaster at the 3x close-ups
  body_m = scan_mat('planter precast concrete', 'granular_concrete', '2k', rough_min=0.7, sat=0.6, target=(0.50, 0.49, 0.47), spec=0.3)
  cope_m = scan_mat('planter coping cast stone concrete', 'granular_concrete', '2k', rough_min=0.7, sat=0.5, target=(0.56, 0.555, 0.53), spec=0.3)
  body_m['tile'] *= 0.5; cope_m['tile'] *= 0.5   # 22 Dec 3.5x close-up: at the scan's own scale the aggregate pits read as pumice; precast planters use fine aggregate
  plinth_m = scan_mat('planter plinth dark concrete', 'concrete_floor_02', '2k', rough_min=0.75, sat=0.5, target=(0.22, 0.22, 0.21), spec=0.25)
  mulch_m = scan_mat('planter bark mulch wood chips', 'wood_chips', '2k', rough_min=0.8, sat=0.8, target=(0.20, 0.14, 0.09), spec=0.2)
  parts = []
  parts.append(mesh_obj(ID + '_plinth', bm_box(Lx - 0.06, Ly - 0.06, zp, (0, 0, zp / 2), bevel=0.004), plinth_m))
  # body: one closed shell with the planting pocket (inset top, pushed down)
  bm = bm_box(Lx, Ly, zc - zp, (0, 0, (zc + zp) / 2), bevel=0.0)
  top = [f for f in bm.faces if f.normal.z > 0.9][0]
  r_ = bmesh.ops.inset_individual(bm, faces=[top], thickness=0.1, depth=0.0)
  for v in top.verts: v.co.z = zs
  bm.normal_update()
  bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(abs(v.co.z - zc) > 1e-4 or True for v in e.verts) and e.calc_face_angle(0) > 1.2], offset=0.016, segments=1, affect='EDGES', clamp_overlap=True)
  # 23 Dec review: 8 mm arrises read dead-sharp at 1.5 m; precast is cast with 15-20 mm chamfer strips. Flat shaded: a
  # smooth-shaded single-quad face interpolates the corner normals (tilted toward the bevel) across the whole face
  parts.append(mesh_obj(ID + '_body', bm, body_m, smooth=False))
  # coping: a ring 6 cm thick, 2.5 cm overhang outside, flush with the pocket inside; drip groove line under the overhang
  bm = _ring_prism(Lx + 0.05, Ly + 0.05, Lx - 0.2, Ly - 0.2, zc, H)
  bmesh.ops.bevel(bm, geom=[e for e in bm.edges if e.calc_face_angle(0) > 1.2], offset=0.014, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)   # 23 Dec: 6 mm read unbevelled
  parts.append(mesh_obj(ID + '_coping', bm, cope_m, smooth=False))
  # mulch bed: a gently domed, lumpy 3 cm layer on the pocket floor, tucked to the pocket walls
  ix, iy = Lx - 0.2 - 0.004, Ly - 0.2 - 0.004; nx, ny = 36, 16
  bm = bmesh.new(); G = []
  g_ = random.Random(SEED + 7)
  bumps = [(g_.uniform(-ix / 2, ix / 2), g_.uniform(-iy / 2, iy / 2), g_.uniform(0.08, 0.2), g_.uniform(-0.008, 0.012)) for _ in range(40)]
  for i in range(nx + 1):
    row = []
    for j in range(ny + 1):
      x = -ix / 2 + ix * i / nx; y = -iy / 2 + iy * j / ny
      e = min(1.0, min(i, nx - i, j, ny - j) / 3.0)
      z = zs + 0.006 + e * (0.02 + 0.012 * (1 - (2 * x / ix) ** 2) * (1 - (2 * y / iy) ** 2) + sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (r * r)) for bx, by, r, a in bumps))
      row.append(bm.verts.new((x, y, z)))
    G.append(row)
  for i in range(nx):
    for j in range(ny): bm.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))
  # underside + skirt so the bed is a closed solid resting on the pocket floor
  B = [[bm.verts.new((v.co.x, v.co.y, zs + 0.0025)) for v in row] for row in G]
  for i in range(nx):
    for j in range(ny): bm.faces.new((B[i][j + 1], B[i + 1][j + 1], B[i + 1][j], B[i][j]))
  for i in range(nx):
    bm.faces.new((G[i][0], B[i][0], B[i + 1][0], G[i + 1][0])); bm.faces.new((G[i + 1][ny], B[i + 1][ny], B[i][ny], G[i][ny]))
  for j in range(ny):
    bm.faces.new((G[0][j + 1], B[0][j + 1], B[0][j], G[0][j])); bm.faces.new((G[nx][j], B[nx][j], B[nx][j + 1], G[nx][j + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  mulch = mesh_obj(ID + '_mulch', bm, mulch_m); parts.append(mulch)
  def zbed(x, y):
    e = min(1.0, min(x + ix / 2, ix / 2 - x, y + iy / 2, iy / 2 - y) / (3.0 * ix / nx))
    return zs + 0.006 + e * (0.02 + 0.012 * (1 - (2 * x / ix) ** 2) * (1 - (2 * y / iy) ** 2) + sum(a * math.exp(-((x - bx) ** 2 + (y - by) ** 2) / (r * r)) for bx, by, r, a in bumps))
  finish_static(parts)
  # planting: three shrubs along the middle, grass tufts toward the long edges (the owner's sky city is green)
  # 22 Dec look check: the shrub scans are sparse twigs at this size (read as dead weeds); ferns + grass clumps fill
  # the bed: five ferns along the middle, fourteen grass clumps along both long edges
  for k in range(5):
    x = -0.64 + 1.28 * k / 4 + g_.uniform(-0.04, 0.04); y = g_.uniform(-0.04, 0.04)
    _plant('fern_02_bl.glb', (x, y, zbed(x, y) - 0.01), g_.uniform(0.42, 0.52), yaw=g_.uniform(0, 6.28), var=k)
  for k in range(14):
    x = -0.74 + 1.48 * (k // 2 + g_.uniform(0.25, 0.75)) / 7; y = (0.19 if k % 2 else -0.19) + g_.uniform(-0.03, 0.03)
    _plant('grass_medium_01_bl.glb', (x, y, zbed(x, y) - 0.008), g_.uniform(0.3, 0.42), yaw=g_.uniform(0, 6.28), var=k % 11)
  _cover_points((-0.45, 0.45), Ly, H)
  META.update(era='VIII', type='cover_planter', mass_kg=780, front=[0, -1], cover_h=H, material='precast concrete')


@cover_recipe
def r_hw_cover_crates():
  # Two sky-freight crates stacked, 1.06 m to the top: a 1.6 x 1.1 x 0.62 m crate on two composite skids, a 1.0 x 0.9 x
  # 0.38 m crate on it, set back. Each: composite sandwich panels set 8 mm inside extruded aluminium edge frames,
  # pressed stiffening ribs, steel corner castings with lashing slots, two ratchet straps over both crates.
  parts = []
  comp_lo = flat_mat('crate composite panel slate blue paint', (0.09, 0.135, 0.16), rough=0.6, spec=0.4, bump=0.6)
  comp_hi = flat_mat('crate composite panel warm grey paint', (0.25, 0.245, 0.225), rough=0.6, spec=0.4, bump=0.6)
  # 23 Dec review: brushed_mat streaks + metal grime on 40 mm rails read as brown wood grain. Anodised extrusions are an
  # even satin: flat metal, faint micro, neutral tint
  alu = flat_mat('crate frame anodised aluminium metal', (0.62, 0.625, 0.63), rough=0.62, metal=1.0, spec=0.5, bump=0.0)   # look check: at 0.32 the rails mirrored the orange deck and read brown again; at 0.52 + micro bump the blue crate and the casting still mirrored in blotches
  cast = flat_mat('crate corner casting painted steel', (0.05, 0.05, 0.055), rough=0.55, spec=0.4)
  slot = flat_mat('crate casting slot shadow paint', (0.012, 0.012, 0.012), rough=0.9, spec=0.2, micro=False)
  skid_m = flat_mat('crate skid black composite rubber', (0.03, 0.03, 0.03), rough=0.75, spec=0.35)
  strap = flat_mat('crate strap polyester webbing cloth', (0.40, 0.22, 0.035), rough=0.8, spec=0.25, bump=1.5)
  buck = flat_mat('crate ratchet buckle zinc plated steel metal', (0.48, 0.49, 0.5), rough=0.28, metal=1.0, bump=0.2)   # 23 Dec review: 0.55/0.45 + grime read chalky white
  buck_d = flat_mat('crate ratchet handle black steel metal', (0.06, 0.06, 0.065), rough=0.4, metal=1.0, bump=0.2)
  guard = flat_mat('crate strap edge guard black plastic', (0.035, 0.035, 0.038), rough=0.55, spec=0.4, bump=0.3)
  fb, cs = 0.04, 0.075   # frame bar section, corner casting size
  def crate(nm, c, sx, sy, sz, panel_m, ribs_x):
    x0, y0, z0 = c[0] - sx / 2, c[1] - sy / 2, c[2]; x1, y1, z1 = c[0] + sx / 2, c[1] + sy / 2, c[2] + sz
    out = []
    # panel core (one closed box, 8 mm inside the frame's outer faces)
    out.append(mesh_obj(ID + '_' + nm + '_panels', bm_box(sx - 0.016, sy - 0.016, sz - 0.016, (c[0], c[1], z0 + sz / 2), bevel=0.003), panel_m))
    # 12 edge extrusions between the castings
    bm = bmesh.new()
    for yy in (y0 + fb / 2, y1 - fb / 2):
      for zz in (z0 + fb / 2, z1 - fb / 2): bm_merge(bm, bm_box(sx - 2 * cs + 0.004, fb, fb, (c[0], yy, zz), bevel=0.004))
    for xx in (x0 + fb / 2, x1 - fb / 2):
      for zz in (z0 + fb / 2, z1 - fb / 2): bm_merge(bm, bm_box(fb, sy - 2 * cs + 0.004, fb, (xx, c[1], zz), bevel=0.004))
      for yy in (y0 + fb / 2, y1 - fb / 2): bm_merge(bm, bm_box(fb, fb, sz - 2 * cs + 0.004, (xx, yy, z0 + sz / 2), bevel=0.004))
    out.append(mesh_obj(ID + '_' + nm + '_frame', bm, alu, grain=0, smooth=False))   # 23 Dec: smooth-shaded 40 mm bars interpolate the bevel normals across each long face: the reflections warped into blotches
    # stiffening ribs pressed into the long faces (proud 6 mm) and the end faces
    bm = bmesh.new()
    for xr in ribs_x:
      for yy, s_ in ((y0 + 0.008, -1), (y1 - 0.008, 1)): bm_merge(bm, bm_box(0.05, 0.012, sz - 2 * fb - 0.02, (c[0] + xr, yy + s_ * 0.006, z0 + sz / 2), bevel=0.004))
    for xx, s_ in ((x0 + 0.008, -1), (x1 - 0.008, 1)): bm_merge(bm, bm_box(0.012, 0.05, sz - 2 * fb - 0.02, (xx + s_ * 0.006, c[1], z0 + sz / 2), bevel=0.004))
    out.append(mesh_obj(ID + '_' + nm + '_ribs', bm, panel_m))
    # corner castings, each with dark lashing slots on its three outer faces
    bm = bmesh.new(); bs_ = bmesh.new()
    for xx, sxn in ((x0 + cs / 2, -1), (x1 - cs / 2, 1)):
      for yy, syn in ((y0 + cs / 2, -1), (y1 - cs / 2, 1)):
        for zz, szn in ((z0 + cs / 2, -1), (z1 - cs / 2, 1)):
          bm_merge(bm, bm_box(cs, cs, cs, (xx, yy, zz), bevel=0.006))
          bm_merge(bs_, bm_box(0.002, 0.032, 0.018, (xx + sxn * (cs / 2 + 0.0005), yy, zz), bevel=0.0))
          bm_merge(bs_, bm_box(0.032, 0.002, 0.018, (xx, yy + syn * (cs / 2 + 0.0005), zz), bevel=0.0))
          if szn > 0: bm_merge(bs_, bm_box(0.032, 0.018, 0.002, (xx, yy, zz + cs / 2 + 0.0005), bevel=0.0))
    out.append(mesh_obj(ID + '_' + nm + '_castings', bm, cast)); out.append(mesh_obj(ID + '_' + nm + '_slots', bs_, slot))
    return out
  hs = 0.06; Lx, Ly, Hl = 1.6, 1.1, 0.62; tx, ty, Ht = 1.0, 0.9, 0.38; toff = (-0.12, 0.04)
  # skids: two runners across the crate, forklift gap between
  bm = bmesh.new()
  for xs_ in (-0.55, 0.55): bm_merge(bm, bm_box(0.12, Ly - 0.04, hs, (xs_, 0, hs / 2), bevel=0.006))
  parts.append(mesh_obj(ID + '_skids', bm, skid_m))
  parts += crate('lower', (0, 0, hs), Lx, Ly, Hl, comp_lo, (-0.5, 0.0, 0.5))
  zt0 = hs + Hl
  parts += crate('upper', (toff[0], toff[1], zt0), tx, ty, Ht, comp_hi, (0.0,))
  # ratchet straps: two bands in the y-z plane over the upper crate and down the lower one, under it between the skids
  Htop = zt0 + Ht; t_ = 0.004; w_ = 0.05; o_ = 0.0015 + t_ / 2   # strap thickness, width, stand-off off the frames
  yl0, yl1 = -Ly / 2 - o_, Ly / 2 + o_; yu0, yu1 = toff[1] - ty / 2 - o_, toff[1] + ty / 2 + o_
  for xs_ in (toff[0] - 0.28, toff[0] + 0.28):
    path = [(yl0, hs - o_), (yl0, zt0 + o_), (yu0, zt0 + o_), (yu0, Htop + o_), (yu1, Htop + o_), (yu1, zt0 + o_), (yl1, zt0 + o_), (yl1, hs - o_)]
    bm = bmesh.new()
    for k in range(len(path)):
      (ya, za), (yb, zb) = path[k], path[(k + 1) % len(path)]
      if k == len(path) - 1: za = zb = hs - o_   # under the lower crate, between the skids (they stop 0.05 short of the strap path at x = +-0.55)
      cy, cz = (ya + yb) / 2, (za + zb) / 2; ly_, lz_ = abs(yb - ya), abs(zb - za)
      bm_merge(bm, bm_box(w_, max(ly_, t_) + (t_ if ly_ > t_ else 0), max(lz_, t_) + (t_ if lz_ > t_ else 0), (xs_, cy, cz), bevel=0.0))
    parts.append(mesh_obj(ID + '_strap%d' % (0 if xs_ < toff[0] else 1), bm, strap, grain=1, smooth=False))   # flat webbing: smooth shading made the band read as a round tube
    # 23 Dec review: the top run seemed to end in the air past the edge. Real lashings ride L-section edge guards where they
    # turn over a frame edge: one at each of the four turns (upper crate top edges, lower crate top edges), 3 mm proud of the strap
    bg = bmesh.new(); g_ = 0.003; lg = 0.055; wg = w_ + 0.016
    for (ye, ze, sy_) in ((yu0, Htop, -1), (yu1, Htop, 1), (yl0, zt0, -1), (yl1, zt0, 1)):
      ys = ye + sy_ * t_ / 2   # outer face of the strap's vertical run
      bm_merge(bg, bm_box(wg, lg, g_, (xs_, ys - sy_ * lg / 2 + sy_ * g_, ze + o_ + t_ / 2 + g_ / 2), bevel=0.001))   # top leg
      bm_merge(bg, bm_box(wg, g_, lg, (xs_, ys + sy_ * g_ / 2, ze + o_ + t_ / 2 + g_ - lg / 2), bevel=0.001))   # side leg
    parts.append(mesh_obj(ID + '_guards%d' % (0 if xs_ < toff[0] else 1), bg, guard, smooth=False))
    # ratchet buckle on the front run of the lower crate: a zinc base frame the strap passes under, a slotted spindle
    # across it with webbing wound on, two side plates and a black release handle folded down over the strap
    yb_ = yl0 - t_ / 2; zb_ = hs + Hl * 0.5
    bm = bm_box(w_ + 0.014, 0.004, 0.13, (xs_, yb_ - 0.002, zb_), bevel=0.0015)   # base plate on the strap
    for sx_ in (-1, 1):
      bm_merge(bm, bm_box(0.004, 0.03, 0.11, (xs_ + sx_ * (w_ / 2 + 0.005), yb_ - 0.019, zb_ + 0.005), bevel=0.0012))   # side cheeks
    bm_merge(bm, bm_turned((xs_ - w_ / 2 - 0.009, yb_ - 0.022, zb_ + 0.03), (xs_ + w_ / 2 + 0.009, yb_ - 0.022, zb_ + 0.03), [(0, 0.016), (1, 0.016)], seg=14))   # spindle (diameters)
    bm_merge(bm, bm_turned((xs_ - w_ / 2 + 0.002, yb_ - 0.022, zb_ + 0.03), (xs_ + w_ / 2 - 0.002, yb_ - 0.022, zb_ + 0.03), [(0, 0.027), (1, 0.027)], seg=16))   # webbing wound on it
    parts.append(mesh_obj(ID + '_buckle%d' % (0 if xs_ < toff[0] else 1), bm, buck))
    bh = bmesh.new()
    for sx_ in (-1, 1): bm_merge(bh, bm_box(0.004, 0.012, 0.1, (xs_ + sx_ * (w_ / 2 + 0.002), yb_ - 0.036, zb_ - 0.02), bevel=0.0012))
    bm_merge(bh, bm_box(w_ + 0.008, 0.014, 0.022, (xs_, yb_ - 0.038, zb_ - 0.075), bevel=0.003))   # grip bar
    parts.append(mesh_obj(ID + '_handle%d' % (0 if xs_ < toff[0] else 1), bh, buck_d))
  finish_static(parts)
  _cover_points((-0.4, 0.4), Ly, Htop)
  META.update(era='VIII', type='cover_crates', mass_kg=420, front=[0, -1], cover_h=round(Htop, 3), material='composite crates')


@cover_recipe
def r_hw_cover_rail_broken():
  # One 2.4 m bay of the deck-edge glass balustrade after a hit: three stainless posts on bolted base plates, glass
  # panes held in point clamps, a 42 mm handrail at 1.05 m. Left pane: laminated glass crazed in place from an impact
  # (one flat pane in its clamps, a torn hole at the impact, the crack web in its normal/roughness maps). Right pane:
  # gone; jagged remnants still in its lower clamps, shards on the deck both sides. The right post is bent over toward
  # the drop above 0.42 m and the handrail kinks down to it.
  g_ = random.Random(SEED + 31); parts = []
  ss = brushed_mat('deck guard brushed stainless steel metal', (0.62, 0.62, 0.61))
  glass = flat_mat('deck guard laminated glass', (0.80, 0.88, 0.86), rough=0.04, spec=0.5, transmission=1.0)
  pvb = flat_mat('deck guard glass interlayer pvb', (0.86, 0.90, 0.89), rough=0.25, spec=0.5, transmission=0.85)
  pad = flat_mat('deck guard clamp rubber pad', (0.03, 0.03, 0.03), rough=0.8, spec=0.35)
  H = 1.05; rp = 0.024; rh = 0.021; zb = 0.012; gt = 0.0088; zg0, zg1 = 0.12, 0.96   # post / handrail radius, base plate, half glass, pane span
  xs = (-1.2, 0.0, 1.2)
  # base plates + bolts
  bm = bmesh.new()
  for x in xs:
    bm_merge(bm, bm_box(0.16, 0.16, zb, (x, 0, zb / 2), bevel=0.003))
    for bx in (-0.055, 0.055):
      for by in (-0.055, 0.055): bm_merge(bm, bm_turned((x + bx, by, zb), (x + bx, by, zb + 0.008), [(0, 0.02), (1, 0.02)], seg=6))
  parts.append(mesh_obj(ID + '_bases', bm, ss))
  # posts: two straight, the right one bent at 0.42 m, 38 deg toward -y (the sky side), with a crease
  zk = 0.42; ak = math.radians(38); rk = 0.09   # kink height, bend angle, bend radius
  bent = [Vector((1.2, 0, zb)), Vector((1.2, 0, zk))]
  for k in range(1, 9):   # the bend: an arc of radius rk about an axis along x, on the -y side
    a = ak * k / 8; bent.append(Vector((1.2, -rk * (1 - math.cos(a)), zk + rk * math.sin(a))))
  dk = Vector((0, -math.sin(ak), math.cos(ak))); top_b = bent[-1] + dk * ((H - rh - bent[-1].z) / dk.z)
  bent.append(top_b)
  bm = bmesh.new()
  for x in xs[:2]: bm_merge(bm, bm_tube([Vector((x, 0, zb)), Vector((x, 0, H - rh))], rp, seg=20))
  bm_merge(bm, bm_tube(bent, rp, seg=20))
  parts.append(mesh_obj(ID + '_posts', bm, ss, grain=2))
  # handrail: straight over the left bay with end caps, kinked down over the right bay to the bent post's top
  ptop = Vector((1.2, top_b.y, top_b.z + rh))
  rail = [Vector((-1.28, 0, H)), Vector((0.0, 0, H))]
  for k in range(1, 9):
    t = k / 8; q = Vector((0, 0, H)).lerp(ptop, t); q.z += 0.06 * math.sin(math.pi * t) * (1 - t); q.x = 1.2 * t
    rail.append(q)
  rail.append(ptop + Vector((0.05, 0, 0)))
  parts.append(mesh_obj(ID + '_handrail', bm_tube(rail, rh, seg=20), ss, grain=0))
  # glass clamps: each a stem off the post and two jaw plates with rubber pads either side of the glass plane
  bm = bmesh.new(); bp = bmesh.new()
  def clamp(xp, side, z, y=0.0):
    xc = xp + side * (rp + 0.03)
    bm_merge(bm, bm_box(0.04, 0.016, 0.018, (xp + side * (rp + 0.012), y, z), bevel=0.003))   # stem from the post
    for sy in (-1, 1):
      bm_merge(bm, bm_box(0.05, 0.008, 0.06, (xc, y + sy * (gt + 0.002 + 0.004), z), bevel=0.002))   # jaw plate
      bm_merge(bp, bm_box(0.044, 0.002, 0.054, (xc, y + sy * (gt + 0.001), z), bevel=0.0))            # rubber pad on the glass
  for z in (0.22, 0.86):
    clamp(-1.2, 1, z); clamp(0.0, -1, z)
  clamp(0.0, 1, 0.22); clamp(1.2, -1, 0.22)   # right bay: lower clamps (the middle one still holds a remnant, the bent post's is empty)
  clamp(0.0, 1, 0.86)
  parts.append(mesh_obj(ID + '_clamps', bm, ss)); parts.append(mesh_obj(ID + '_clamp_pads', bp, pad))
  # left pane, crazed (round 3, 23 Dec review BLOCK: separate smooth-shaded glass cells read as crumpled olive
  # cellophane at fight distance): ONE flat laminated pane, flat-shaded, in its clamps, with a torn hole at the impact;
  # the crack web (jittered radial cracks, concentric ring cracks, a crushed zone of short cracks round the hole) is a
  # texture: sharp grooves in the normal map, rough frosted lines in the roughness map, a touch paler in the colour.
  # Clear glass with an edge-green tint (base colour), transmission 1, IOR 1.52: it refracts and reflects.
  px0, px1 = -1.2 + rp + 0.012, 0.0 - rp - 0.012; ic = (-0.48, 0.63); Wp, Hp = px1 - px0, zg1 - zg0
  TW = 1024; TH = int(TW * Hp / Wp)
  mask = np.zeros((TH, TW), np.float32)
  def to_px(x, z): return ((x - px0) / Wp * (TW - 1), (zg1 - z) / Hp * (TH - 1))
  def stroke(pts, w=1.0):
    for (xa, za), (xb, zb) in zip(pts[:-1], pts[1:]):
      (ua, va), (ub, vb) = to_px(xa, za), to_px(xb, zb); n_ = int(max(abs(ub - ua), abs(vb - va)) * 2) + 2
      uu = np.linspace(ua, ub, n_); vv = np.linspace(va, vb, n_)
      for du in range(-int(w), int(w) + 1):
        for dv in range(-int(w), int(w) + 1):
          if du * du + dv * dv > w * w + 0.5: continue
          iu = np.clip(np.round(uu + du).astype(int), 0, TW - 1); iv = np.clip(np.round(vv + dv).astype(int), 0, TH - 1)
          np.maximum.at(mask, (iv, iu), 1.0 - 0.35 * (du * du + dv * dv) / max(1.0, w * w))
  nr = 16; rays = sorted(2 * math.pi * (k + g_.uniform(-0.35, 0.35)) / nr for k in range(nr)); rh_ = 0.055   # hole radius
  ring_r = [0.09, 0.16, 0.26, 0.4, 0.58]
  ray_pts = []
  for a0 in rays:   # radial cracks wander a little and run to the pane edge
    pts = []; r_ = rh_; a_ = a0
    while r_ < 1.6:
      pts.append((ic[0] + math.cos(a_) * r_, ic[1] + math.sin(a_) * r_)); r_ += g_.uniform(0.02, 0.05); a_ += g_.uniform(-0.05, 0.05)
    ray_pts.append(pts); stroke(pts, 1.8)
    if g_.random() < 0.6:   # a branch
      k0 = g_.randrange(2, max(3, len(pts) // 2)); ab = a0 + g_.choice((-1, 1)) * g_.uniform(0.25, 0.5); bp = [pts[k0]]; r2 = math.hypot(pts[k0][0] - ic[0], pts[k0][1] - ic[1])
      for _ in range(g_.randrange(4, 12)): r2 += g_.uniform(0.02, 0.05); bp.append((ic[0] + math.cos(ab) * r2, ic[1] + math.sin(ab) * r2))
      stroke(bp, 1.0)
  for rr0 in ring_r:   # ring cracks: chords between neighbouring rays, a few left out
    for i in range(nr):
      if g_.random() < 0.18 * (1 + rr0): continue
      a0, a1 = rays[i], rays[(i + 1) % nr] + (2 * math.pi if i == nr - 1 else 0); r0 = rr0 * g_.uniform(0.9, 1.1); r1 = rr0 * g_.uniform(0.9, 1.1)
      m_ = (a0 + a1) / 2; rm = (r0 + r1) / 2 * g_.uniform(1.0, 1.08)
      stroke([(ic[0] + math.cos(a0) * r0, ic[1] + math.sin(a0) * r0), (ic[0] + math.cos(m_) * rm, ic[1] + math.sin(m_) * rm), (ic[0] + math.cos(a1) * r1, ic[1] + math.sin(a1) * r1)], 1.0)
  for _ in range(140):   # crushed zone: short criss-cross cracks just round the hole
    r_ = rh_ + abs(g_.gauss(0, 0.035)); a_ = g_.uniform(0, 2 * math.pi); L_ = g_.uniform(0.008, 0.03); t_ = a_ + g_.uniform(-1.4, 1.4)
    p0 = (ic[0] + math.cos(a_) * r_, ic[1] + math.sin(a_) * r_); stroke([p0, (p0[0] + math.cos(t_) * L_, p0[1] + math.sin(t_) * L_)], 0.7)
  edge = np.zeros_like(mask)   # 8 mm edge band reads greener (the iron tint seen through the pane's thickness)
  ev = int(TH * 0.008 / Hp) + 1; eu = int(TW * 0.008 / Wp) + 1; edge[:ev] = edge[-ev:] = 1; edge[:, :eu] = edge[:, -eu:] = 1
  base = np.array((0.88, 0.935, 0.915), np.float32); crack_c = np.array((0.93, 0.96, 0.95), np.float32); edge_c = np.array((0.55, 0.72, 0.64), np.float32)
  col = base[None, None] * (1 - mask[..., None]) + crack_c[None, None] * mask[..., None]; col = col * (1 - edge[..., None]) + edge_c[None, None] * edge[..., None]
  rgba = np.dstack([col, np.ones_like(mask)]).astype(np.float32)
  rough = (0.03 + 0.7 * mask).astype(np.float32)
  nrm = height_to_normal(-mask * 1.0, 3.0).astype(np.float32)
  cglass = image_mat('deck guard crazed laminated glass', rgba, rough, metal=0.0, spec=0.5, nrm=nrm)
  bsdf_ = cglass.node_tree.nodes['Principled BSDF']; bsdf_.inputs['Transmission Weight'].default_value = 1.0; bsdf_.inputs['IOR'].default_value = 1.52
  bm = bmesh.new()
  hole = []
  for k in range(18):
    a_ = 2 * math.pi * k / 18; r_ = rh_ * g_.uniform(0.75, 1.15)
    hole.append(bm.verts.new((ic[0] + math.cos(a_) * r_, -gt, ic[1] + math.sin(a_) * r_)))
  ol = [bm.verts.new((x, -gt, z)) for x, z in ((px0, zg0), (px1, zg0), (px1, zg1), (px0, zg1))]
  es = [bm.edges.new((L_[k], L_[(k + 1) % len(L_)])) for L_ in (hole, ol) for k in range(len(L_))]
  bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=es)
  ex = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:]); ev_ = [g for g in ex['geom'] if isinstance(g, bmesh.types.BMVert)]
  for v in ev_: v.co.y = gt
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  uvl = bm.loops.layers.uv.new('UVMap')
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = ((l.vert.co.x - px0) / Wp, (l.vert.co.z - zg0) / Hp)
  parts.append(mesh_obj(ID + '_pane_crazed', bm, cglass, smooth=False, uv=False))
  # right bay: one jagged remnant still in the middle post's lower clamp (the far post bent away and let its glass go)
  glass_f = flat_mat('deck guard broken glass', (0.78, 0.88, 0.85), rough=0.05, spec=0.5, transmission=1.0)
  rx0 = 0.0 + rp + 0.012
  P = [(rx0, zg0), (rx0 + 0.19, zg0), (rx0 + 0.12, 0.18), (rx0 + 0.16, 0.25), (rx0 + 0.08, 0.3), (rx0 + 0.06, 0.38), (rx0 + 0.02, 0.36), (rx0, 0.42)]
  parts.append(mesh_obj(ID + '_pane_remnant', _prism(P, -gt, gt), glass_f, smooth=False))
  # shards on the deck: 90 flat irregular pieces, 2-14 cm, a spray on the drop side of the missing pane and a scatter on
  # the deck side, a few bigger plates among them; slightly frosted edges so they catch the light at 3.6 m
  shard_m = flat_mat('deck guard glass shards', (0.80, 0.87, 0.85), rough=0.1, spec=0.5, transmission=0.82)
  bm = bmesh.new(); placed = []
  for k in range(90):
    for _try in range(60):
      x = g_.uniform(0.05, 1.3); y = min(0.3, g_.gauss(-0.3, 0.32)) if g_.random() < 0.75 else g_.uniform(0.05, 0.3)
      s = g_.uniform(0.02, 0.06) if g_.random() < 0.8 else g_.uniform(0.07, 0.14)
      if abs(y) < 0.11 and any(abs(x - xp) < 0.12 for xp in xs): continue
      if any(math.hypot(x - a, y - b) < (s + c) * 0.75 for a, b, c in placed): continue
      break
    placed.append((x, y, s)); n_ = g_.choice((3, 3, 4, 4, 5)); a0 = g_.uniform(0, 6.28)
    Pq = [(x + math.cos(a0 + 2 * math.pi * q / n_ + g_.uniform(-0.45, 0.45)) * s * g_.uniform(0.45, 1.0), y + math.sin(a0 + 2 * math.pi * q / n_ + g_.uniform(-0.45, 0.45)) * s * g_.uniform(0.45, 1.0)) for q in range(n_)]
    bm_merge(bm, _flat_prism(Pq, 0.0, 0.0088 if s > 0.05 else 0.006))
  parts.append(mesh_obj(ID + '_shards', bm, shard_m, smooth=False))
  finish_static(parts)
  _cover_points((-0.6, 0.6), 0.16, H)
  META.update(era='VIII', type='cover_rail_broken', mass_kg=95, front=[0, -1], cover_h=H, material='stainless + laminated glass', damage='crazed pane, missing pane, bent post')


@cover_recipe
def r_hw_cover_bench():
  # City bench 1.86 m: three powder-coated steel frames (front leg, raked back post, seat rail, armrests at the ends),
  # five hardwood seat slats at 0.455 m, four back slats on the raked posts up to 0.92 m (it shields a crouching player).
  parts = []
  # 23 Dec review: fine_grained_wood under full grime read as cracked rustic timber; kept city slats are clean oak, light wear
  wood = scan_mat('bench slat hardwood oiled oak wood', 'oak_veneer_01', '2k', rough_min=0.55, sat=0.8, target=(0.42, 0.32, 0.22), spec=0.3)
  # one satin coat on legs, rails, arms and back panel. 23 Dec look check: micro bump 1.0 (flat_mat default) on the big
  # sunlit back sheet read as beige plaster orange-peel; powder coat is near smooth (0.15)
  steel = flat_mat('bench frame graphite powder coat steel', (0.06, 0.063, 0.068), rough=0.72, spec=0.5, bump=0.15)   # 23 Dec: the leg 'split' (c_base_b) is the cast shadow of the solid back and seat on the rear legs (a capture with slats + panel removed shows uniform legs); matte coat keeps the lit part from a beige sheen
  pad = flat_mat('bench foot rubber pad', (0.03, 0.03, 0.03), rough=0.8, spec=0.35)
  bolt = flat_mat('bench slat bolt stainless steel metal', (0.6, 0.6, 0.59), rough=0.4, metal=1.0)
  L = 1.86; xf = (-0.84, 0.0, 0.84); bw = 0.05; zr = 0.42; Hb = 0.92
  ffront = ((-0.22, 0.0), (-0.20, zr)); fback = ((0.19, 0.0), (0.21, zr)); bpost = ((0.21, zr), (0.30, Hb - 0.01))
  bm = bmesh.new(); bp = bmesh.new()
  for x in xf:
    for (ya, za), (yb, zb_) in (ffront, fback, bpost):
      bm_merge(bm, bm_taper_leg((x, ya, za), (x, yb, zb_), bw, bw, bevel=0.004))
    bm_merge(bm, bm_box(bw, 0.50, bw, (x, -0.01, zr), bevel=0.004))   # seat rail
    for ya in (ffront[0][0], fback[0][0]):
      bm_merge(bm, bm_box(bw + 0.03, 0.09, 0.01, (x, ya, 0.012), bevel=0.003))   # foot plate
      bm_merge(bp, bm_box(bw + 0.02, 0.08, 0.007, (x, ya, 0.0035), bevel=0.0))      # rubber pad under it, on the deck
    if abs(x) > 0.5:   # armrests at the ends
      bm_merge(bm, bm_box(bw, 0.46, 0.04, (x, -0.0, 0.66), bevel=0.008))
      bm_merge(bm, bm_taper_leg((x, -0.20, zr), (x, -0.20, 0.64), 0.035, 0.035, bevel=0.003))
  parts.append(mesh_obj(ID + '_frames', bm, steel)); parts.append(mesh_obj(ID + '_pads', bp, pad))
  # foot plates sit on the pads: the legs start at z 0 inside the plates (welded), pads under them
  # seat slats on the rails
  ns = 5; sw = 0.085; gap = (0.48 - ns * sw) / (ns - 1); bmw = bmesh.new(); bmb = bmesh.new()
  for k in range(ns):
    y = -0.25 + sw / 2 + k * (sw + gap)
    bm_merge(bmw, bm_box(L, sw, 0.035, (0, y, zr + bw / 2 + 0.0175), bevel=0.006))
    for x in xf: bm_merge(bmb, bm_turned((x, y, zr + bw / 2 + 0.035), (x, y, zr + bw / 2 + 0.038), [(0, 0.016), (1, 0.012)], seg=12))
  # back slats on the raked posts (their front face), angled with the rake
  d_ = Vector((0, bpost[1][0] - bpost[0][0], bpost[1][1] - bpost[0][1])); Lb = d_.length; d_.normalize(); nrm = Vector((0, -d_.z, d_.y))   # forward normal
  ang = math.atan2(d_.y, d_.z)
  for k in range(4):
    t = 0.2 + k * 0.255
    c = Vector((0, bpost[0][0], bpost[0][1])) + d_ * (t * Lb) + nrm * (bw / 2 + 0.0175)
    b_ = bm_box(L, 0.035, 0.1, (0, 0, 0), bevel=0.006)
    _xform(b_, Matrix.Translation(c) @ Matrix.Rotation(-ang, 4, 'X')); bm_merge(bmw, b_)
    for x in xf:
      p0 = Vector((x, c.y, c.z)) + nrm * 0.0175; bm_merge(bmb, bm_turned(p0, p0 + nrm * 0.003, [(0, 0.016), (1, 0.012)], seg=12))
  # 23 Dec review: open slats gave almost no visual cover. A solid powder-coated steel back sheet on the rear face of the
  # raked posts, seat rail to the top slat, with a folded top lip: from behind and the side it is a wall a player can hide at
  bpn = bmesh.new()
  t0, t1 = 0.04, 0.985; cb = Vector((0, bpost[0][0], bpost[0][1])) + d_ * ((t0 + t1) / 2 * Lb) - nrm * (bw / 2 + 0.002)
  b_ = bm_box(L - 0.03, 0.004, (t1 - t0) * Lb, (0, 0, 0), bevel=0.0015); _xform(b_, Matrix.Translation(cb) @ Matrix.Rotation(-ang, 4, 'X')); bm_merge(bpn, b_)
  ct = Vector((0, bpost[0][0], bpost[0][1])) + d_ * (t1 * Lb) - nrm * (bw / 2 + 0.002) + nrm * 0.012
  b_ = bm_box(L - 0.03, 0.028, 0.004, (0, 0, 0), bevel=0.0015); _xform(b_, Matrix.Translation(ct) @ Matrix.Rotation(-ang, 4, 'X')); bm_merge(bpn, b_)
  for k in range(3):   # pressed stiffening ribs on the rear face, behind the slat gaps: a flat sheet that size reads as a wall
    t = 0.2 + (k + 0.5) * 0.255 + 0.04
    cr = Vector((0, bpost[0][0], bpost[0][1])) + d_ * (t * Lb) - nrm * (bw / 2 + 0.0055)
    b_ = bm_box(L - 0.16, 0.004, 0.02, (0, 0, 0), bevel=0.0018); _xform(b_, Matrix.Translation(cr) @ Matrix.Rotation(-ang, 4, 'X')); bm_merge(bpn, b_)
  parts.append(mesh_obj(ID + '_back_panel', bpn, steel, smooth=False))
  parts.append(mesh_obj(ID + '_slats', bmw, wood, grain=0)); parts.append(mesh_obj(ID + '_bolts', bmb, bolt))
  finish_static(parts)
  for k, x in enumerate((-0.5, 0.0, 0.5)): use_point('sit%d' % k, (x, -0.05, zr + bw / 2 + 0.035), 'sit', seat_h=round(zr + bw / 2 + 0.035, 3), facing=[0, -1])
  _cover_points((-0.45, 0.45), 0.62, Hb)
  META.update(era='VIII', type='cover_bench', mass_kg=70, front=[0, -1], cover_h=Hb, seats=3)

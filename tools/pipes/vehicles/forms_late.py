# Vehicles pipeline, later-era forms (exec'd by forms.py before its dispatch, inside invent/craft.py, so every helper
# there is in reach: panel, bar, tube, ring, _mat, _loft, _cut, _boot, open_vessel, feat, mover, feat_xf, finish, parts):
#   bus        - era VI city bus (original): low-floor body on two axles, flush black glazing band between a sea-teal
#                skirt and a sand-cream roof, raked wraparound windscreen under a destination band, two double-leaf
#                outward-swinging doors, a driver's cab with its own half door, engine hatch, roof hatches, front flap
#   motorcycle - era V touring motorcycle (original): loop frame, flat tank between the top tubes, an air-cooled single
#                with finned barrel, girder fork on a raked steering head, sprung saddle, rigid rear, side stand
#   cargoship  - era VI coastal multipurpose freighter (original): steel hull with bulb bow and transom, aft deckhouse,
#                two box holds under hydraulic hatch lids, two slewing deck cranes, gangway, mooring gear
# Frame while building: x along the length (front at +x), z up, ground (or the keel) at z = 0. Machined and pressed parts
# are true (sbar, no hand-made jitter); doors, hatches, lids, the stand and the gangway are movers (motion check at 60
# fps and the door frame tests: every frame and in-between, alone, together, with the wheels at full lock and bump).
from mathutils.bvhtree import BVHTree as _LB


def sbar(p0, p1, r, mat, sides=12):
  """a true machined bar or tube (bar() bends and roughens wood; steel tube and chrome are straight and round)"""
  d = p1 - p0; L = d.length
  bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=max(L, 1e-4), location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
  bpy.context.view_layer.update(); grain_uv(o, 'bar'); return finish(o, mat)


def tyre(c, R, h, w, mat, seg=64, rseg=14, axis='y'):
  """a tyre: torus of oval section (sidewall h tall, tread w wide), outer radius R, axle along y (or x)"""
  bm = bmesh.new(); rows = []; Rm = R - h / 2
  for i in range(seg):
    a = 2 * math.pi * i / seg; ca, sa = math.cos(a), math.sin(a); row = []
    for j in range(rseg):
      b = 2 * math.pi * j / rseg; sq_ = math.copysign(abs(math.cos(b)) ** 0.7, math.cos(b))   # squarer shoulders than a round torus
      rr = Rm + h / 2 * sq_; ax_ = w / 2 * math.copysign(abs(math.sin(b)) ** 0.8, math.sin(b))
      row.append(bm.verts.new(c + (V3((ax_, ca * rr, sa * rr)) if axis == 'x' else V3((ca * rr, ax_, sa * rr)))))
    rows.append(row)
  for i in range(seg):
    for j in range(rseg): bm.faces.new((rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][(j + 1) % rseg], rows[i][(j + 1) % rseg]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('tyre'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('tyre', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def tyre_seat(c, R, h, w, mat, arc=34.0, flat=13.0, bulge=0.07, seg=18, rseg=14):
  """the loaded bottom of a tyre (Duet b3 car realism, 16 Dec): a real tyre on the ground is flat over a short contact
  patch and its sidewalls bulge there; a round tyre touches at a point and reads as a toy set on the floor. A shell over
  the tyre's lower arc (+-arc deg from the bottom), same section as tyre(): the tread inside +-flat deg drops to the
  ground line (z = c.z - R, so the wheel's height and rest are unchanged), blending back to round by +-arc; the sidewalls
  bulge out by bulge x half-width at the bottom. It steers and rides with the wheel but does not roll (mover carries)."""
  bm = bmesh.new(); rows = []; Rm = R - h / 2; th1, thc = math.radians(arc), math.radians(flat)
  for i in range(seg + 1):
    th = -th1 + 2 * th1 * i / seg; a = -math.pi / 2 + th; ca, sa = math.cos(a), math.sin(a)
    t_ = min(1.0, max(0.0, (abs(th) - thc) / (th1 - thc))); wgt = 1 - t_ * t_ * (3 - 2 * t_)   # 1 in the patch, 0 at the arc ends
    wb = math.cos(min(abs(th), th1) / th1 * math.pi / 2) ** 2                                   # sidewall bulge weight
    row = []
    for j in range(rseg):
      b = 2 * math.pi * j / rseg; sq_ = math.copysign(abs(math.cos(b)) ** 0.7, math.cos(b))
      rr = (Rm + h / 2 * sq_) * 1.006; ax_ = w / 2 * math.copysign(abs(math.sin(b)) ** 0.8, math.sin(b)) * (1.012 + bulge * wb * max(0.0, 1 - abs(sq_ - 0.15)))
      p_ = V3((ca * rr, ax_, sa * rr))
      zf_ = -R   # flatten the tread toward the ground line: points of the tread (sq_ > 0) are pushed down to z = -R
      if sq_ > 0 and p_.z > zf_: p_.z += (zf_ - p_.z) * wgt * sq_ ** 2
      row.append(bm.verts.new(c + p_))
    rows.append(row)
  for i in range(seg):
    for j in range(rseg): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % rseg], rows[i][(j + 1) % rseg]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('tyre_seat'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('tyre_seat', me); bpy.context.collection.objects.link(o)
  o['tw_tyre_seat'] = 1   # wheel_fit: the loaded shell of its own wheel's tyre, not a part the wheel is sunk into
  log_uv(o); return finish(o, mat)


def stube(pts, r, mat, seg=12, sub=6):
  """a true bent pipe along a polyline (exhaust, handlebar, mirror arm): rounded through its corners (Catmull-Rom),
  constant radius, no hand-made wobble"""
  P = [V3(p_) for p_ in pts]; Q = []
  for i in range(len(P) - 1):
    p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
    for k in range(sub):
      t = k / sub; t2, t3 = t * t, t * t * t
      Q.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
  Q.append(P[-1]); bm = bmesh.new(); rows = []; prev = None
  for i, p in enumerate(Q):
    t = (Q[min(i + 1, len(Q) - 1)] - Q[max(i - 1, 0)]).normalized()
    if prev is None: a_ = t.cross(V3((0, 0, 1))); a_ = a_.normalized() if a_.length > 1e-6 else V3((0, 1, 0))
    else: a_ = (prev - t * prev.dot(t)).normalized()   # parallel transport: no twist
    prev = a_; b_ = t.cross(a_)
    rows.append([bm.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  for i in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('pipe'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pipe', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def helix(p0, p1, R, r, turns, mat):
  """a coil spring from p0 to p1 (wire r, coil R)"""
  d = p1 - p0; t = d.normalized(); a_ = t.cross(V3((0, 1, 0))) if abs(t.y) < 0.9 else t.cross(V3((1, 0, 0))); a_.normalize(); b_ = t.cross(a_)
  n = int(turns * 16); pts = [p0 + d * (k / n) + (a_ * math.cos(2 * math.pi * turns * k / n) + b_ * math.sin(2 * math.pi * turns * k / n)) * R for k in range(n + 1)]
  return stube(pts, r, mat, seg=6, sub=1)


def guard(c, Rg, a0, a1, w, mat, drop=0.035, n=28, t=0.003):
  """a pressed mudguard: a valanced strip round a wheel centred at c (axle along y), from angle a0 to a1 (deg, 0 = +x,
  90 = up), w wide, its edges turned down by drop"""
  bm = bmesh.new(); rows = []
  for i in range(n + 1):
    a = math.radians(a0 + (a1 - a0) * i / n); ca, sa = math.cos(a), math.sin(a); row = []
    for j in range(9):
      v = -1 + 2 * j / 8; rr = Rg - drop * (abs(v) ** 3)
      row.append(bm.verts.new(c + V3((ca * rr, v * w / 2 * (1 - 0.12 * abs(v) ** 4), sa * rr))))
    rows.append(row)
  for i in range(n):
    for j in range(8): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('guard'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('guard', me); bpy.context.collection.objects.link(o)
  md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = t; md.offset = 0.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
  log_uv(o); return finish(o, mat)


def disc(c, r, t, mat, sides=40, axis='y'):
  """a flat round plate (wheel disc, hub cap, hatch ring) of thickness t centred at c"""
  d_ = V3((0, t / 2, 0)) if axis == 'y' else V3((t / 2, 0, 0)) if axis == 'x' else V3((0, 0, t / 2))
  return sbar(c - d_, c + d_, r, mat, sides=sides)


def box_cut(o, lo, hi, op='DIFFERENCE'):
  """boolean o with an axis-aligned box lo..hi (exact)"""
  bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)]); cb = bpy.context.object
  cb.scale = [b - a for a, b in zip(lo, hi)]; bpy.ops.object.transform_apply(scale=True); _cut(o, cb, op)


def oval_clip(o, c, rx, rz):
  """trim a side sheet to an ellipse in the x-z plane centred at c (badge-free knee panels, pads)"""
  bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1, location=c, rotation=(math.pi / 2, 0, 0)); k = bpy.context.object
  k.scale = (rx, rz, 0.8); bpy.ops.object.transform_apply(scale=True, rotation=True); _cut(o, k, 'INTERSECT')


def boxes_cut(o, boxes, op='DIFFERENCE'):
  """one exact boolean with many axis-aligned boxes (window holes): one solve instead of one per hole"""
  cs = []
  for lo, hi in boxes:
    bpy.ops.mesh.primitive_cube_add(size=1, location=[(a + b) / 2 for a, b in zip(lo, hi)]); cb = bpy.context.object
    cb.scale = [b - a for a, b in zip(lo, hi)]; bpy.ops.object.transform_apply(scale=True); cs.append(cb)
  bpy.ops.object.select_all(action='DESELECT')
  for c_ in cs: c_.select_set(True)
  bpy.context.view_layer.objects.active = cs[0]
  if len(cs) > 1: bpy.ops.object.join()
  _cut(o, bpy.context.view_layer.objects.active, op)


def clear_glass(name, tint, rough=0.03):
  """real glass (craft.py keeps tw_clear parts out of the bake and ships them as KHR transmission glass), tinted"""
  if name in M: return name
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = 1.52
  b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Metallic'].default_value = 0.0
  m['tw_clear'] = 1; M[name] = m; return name


def cut_panel(body, name, lo, hi, gap=0.003):
  """an opening panel cut out of a skin: the skin inside the box lo..hi (shrunk by gap) becomes its own part, and the
  skin keeps a box hole grown by gap, so the panel sits in its own opening with a real shut gap all round"""
  d = body.copy(); d.data = body.data.copy(); d.name = name; bpy.context.collection.objects.link(d); parts.append(d)
  box_cut(d, [a + gap for a in lo], [b - gap for b in hi], 'INTERSECT')
  box_cut(body, [a - gap for a in lo], [b + gap for b in hi], 'DIFFERENCE')
  print('PANEL', name, len(d.data.vertices)); return d


def skin_sheet(body, cols, z0, z1, nz, lift, mat, thick, name='glass', reach=6.0):
  """a sheet laid on a skin (glass, a display band, a bumper): cols = [(origin_xy, dir_xy)] rays across the surface
  (outside in); each column cast at nz heights from z0 to z1, the hit moved out along the surface normal by lift"""
  dg = bpy.context.evaluated_depsgraph_get(); bv = _LB.FromObject(body, dg); grid = []
  for (ox, oy), (dx, dy) in cols:
    row = []
    for j in range(nz):
      z = z0 + (z1 - z0) * j / (nz - 1); h = bv.ray_cast(V3((ox, oy, z)), V3((dx, dy, 0)).normalized(), reach)
      if h[0] is None:   # 14 Dec: a missed ray used to drop the vertex 2 m along the ray (panelled hatchback tail lens: x25 UV stretch); take the nearest skin point instead
        f_ = bv.find_nearest(V3((ox, oy, z)))
        h = (f_[0], f_[1]) if f_[0] is not None else (V3((ox, oy, z)) + V3((dx, dy, 0)).normalized() * 2.0, -V3((dx, dy, 0)).normalized())
      n_ = h[1] if h[1].dot(V3((dx, dy, 0))) < 0 else -h[1]
      row.append(h[0] + body.matrix_world.to_3x3() @ n_ * (lift + thick / 2))
    grid.append(row)
  bm = bmesh.new(); vs = [[bm.verts.new(p_) for p_ in r_] for r_ in grid]
  for i in range(len(vs) - 1):
    for j in range(nz - 1): bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = thick; md.offset = 0.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
  log_uv(o); return finish(o, mat)


# ---------------------------------------------------------------------------------------------------------------- bus
def bus():
  """era VI city bus (original design, Turnwater's own): a long low-floor body, nearly square in section with a soft roof
  cove, the front raked back above the waist and rounded in plan; flush black glazing band all round over a sea-teal
  skirt, sand-cream above. Front: raked wraparound windscreen under an amber destination band, a slim lamp bar, square
  head lamps in the bumper corners, two forward-curving mirror arms. Left side (kerb, the world keeps left): front and
  middle doors, each two glazed leaves that swing outward on their jambs. Inside: low floor to the rear axle, a raised
  rear platform over it, moquette seats, amber grab poles and ceiling rails, stop buttons, a ticket validator, a driver's
  cab with its own half door. Engine hatch in the tail, two roof hatches, a front service flap."""
  R = F.get('wheel_r', 0.5); wb = F.get('wheelbase_m', 5.95); W2 = W_ / 2; xn, xb = L_ / 2, -L_ / 2
  xf = xn - F.get('front_overhang_m', 2.7); xr = xf - wb; zs = F.get('floor_under_z', 0.26); zr = F.get('roof_z', 2.95)
  zfl = zs + 0.1; zwl, zwt = 1.12, 2.42; rb, rt = 0.06, 0.3; rpf, rpr = 0.32, 0.24; RAKE = F.get('rake', 0.09)
  cream = F.get('paint', (0.5, 0.44, 0.33)); teal = F.get('paint_low', (0.012, 0.07, 0.068))
  paint = _mat('bus_paint', None, 'rusty_painted_metal', 1.0, target=tuple(cream), contrast=0.0, rough=0.14, smooth=True)
  _boot(M[paint], zwl - 0.02, tuple(0.03 * t / max(c, 1e-3) for t, c in zip(teal, cream)))   # sea-teal skirt up to the glazing band
  glass = clear_glass('bus_glass', (0.5, 0.58, 0.56))   # grey-green solar tint, real glass: the saloon shows through
  dglass = _mat('glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)   # mirror faces, hatch lights
  band = _mat('glazing_band', None, 'metal_plate', 3.0, target=(0.012, 0.013, 0.014), contrast=0.0, rough=0.2, smooth=True)
  trim = _mat('black_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.03), contrast=0.3, rough=0.6)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  steel = _mat('wheel_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.35, smooth=True)
  alloy = _mat('alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.05, rough=0.3, smooth=True)
  amber = _mat('pole_amber', None, 'metal_plate', 3.0, target=(0.52, 0.3, 0.05), contrast=0.0, rough=0.25, smooth=True)   # powder-coated poles
  copper = _mat('accent_copper', None, 'metal_plate', 3.0, target=(0.33, 0.11, 0.04), contrast=0.0, rough=0.2, smooth=True)
  moq = _mat('moquette', None, 'rough_linen', 1.5, target=tuple(F.get('moquette', (0.09, 0.05, 0.03))), contrast=0.9)   # warm rust moquette
  shell_ = _mat('seat_shell', None, 'brown_leather', 4.0, target=(0.05, 0.055, 0.06), contrast=0.3, rough=0.5)
  floor_ = _mat('floor_vinyl', None, 'rough_linen', 3.0, target=(0.07, 0.07, 0.065), contrast=0.5, rough=0.7)
  lining = _mat('lining', None, 'rough_linen', 2.0, target=(0.42, 0.4, 0.36), contrast=0.2, rough=0.6)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('tail_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  amb = _mat('amber_lens', None, 'metal_plate', 3.0, target=(0.45, 0.2, 0.02), contrast=0.05, rough=0.1, smooth=True)
  liner = _mat('arch_liner', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.03), contrast=0.4, rough=0.8)
  # body: one loft, rounded-rectangle sections, rounded in plan at both ends, hollow; then the front raked back above
  # the waist (a slab-fronted bus reads as a box; a few degrees of rake and the wraparound glass give it its face)
  def hw(x):
    if x > xn - rpf: d_ = x - (xn - rpf); return W2 - rpf + math.sqrt(max(0.0, rpf * rpf - d_ * d_))
    if x < xb + rpr: d_ = (xb + rpr) - x; return W2 - rpr + math.sqrt(max(0.0, rpr * rpr - d_ * d_))
    return W2
  def ring_(x):
    h_ = hw(x); pts = []
    for (cy, cz, r_, a0) in ((h_ - rb, zs + rb, rb, -90), (h_ - rt, zr - rt, rt, 0), (-h_ + rt, zr - rt, rt, 90), (-h_ + rb, zs + rb, rb, 180)):
      for k in range(9): a = math.radians(a0 + 90 * k / 8); pts.append((x, cy + r_ * math.cos(a), cz + r_ * math.sin(a)))
    return pts
  xs_ = sorted(set([xb + 0.002, xn - 0.002] + [xb + rpr * (1 - math.cos(math.pi / 2 * k / 7)) for k in range(1, 8)] + [xn - rpf * (1 - math.cos(math.pi / 2 * k / 7)) for k in range(1, 8)]
                   + [xb + rpr + (xn - rpf - xb - rpr) * k / 24 for k in range(1, 24)]))
  body = _loft([ring_(x) for x in xs_], paint, 'body')
  def rake_dx(x, z): return -RAKE * max(0.0, z - 1.05) * min(1.0, max(0.0, (x - (xn - 1.0)) / 1.0)) ** 2
  for v in body.data.vertices: v.co.x += rake_dx(v.co.x, v.co.z)
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.03; md.offset = -1; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')
  yfo, yro, yri = F.get('track_m', 2.14) / 2, W2 - 0.175, W2 - 0.475   # front tyre centre; rear duals outer / inner
  arch = R + float(F.get('arch_gap', 0.13))
  for xa in (xr, xf):   # wheel arches: room for full lock and full bump (motion check)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=arch, depth=W_ + 0.4, location=(xa, 0, R + 0.01), rotation=(math.pi / 2, 0, 0)); _cut(body, bpy.context.object)
  # openings: front and middle doorways on the kerb side (left, +y); the panels in them are separate leaves
  DOORS_ = (('front', 4.15, 5.40), ('middle', -0.05, 1.20)); zd0, zd1 = zs + 0.06, 2.38
  for nm_, xa_, xb_ in DOORS_: box_cut(body, (xa_, W2 - 0.3, zd0), (xb_, W2 + 0.3, zd1))
  # tail: engine hatch, front: service flap (cut from the skin), roof hatch holes
  eh = cut_panel(body, 'engine_hatch', (xb - 0.1, -0.9, 0.42), (xb + 0.05, 0.9, 1.08))
  sf = cut_panel(body, 'service_flap', (xn - 0.06, -0.7, 0.55), (xn + 0.1, 0.7, 0.92))
  RH = (('roof_hatch_fore', 2.2), ('roof_hatch_aft', -1.0))
  for nm_, xh_ in RH: box_cut(body, (xh_ - 0.42, -0.32, zr - 0.2), (xh_ + 0.42, 0.32, zr + 0.2))
  # glazing: a black band flush on the skin all round the saloon, panes laid on it with black gaps for pillars;
  # wraparound windscreen and destination band laid on the raked front by casting onto the skin
  # the band is a black frame (top and bottom rails, slim pillars); each pane is real glass set into a hole in the skin
  holes = []; zh0, zh1 = zwl + 0.06, zwt - 0.05
  def glazed_span(sgn, x0, x1, n):
    yb_ = sgn * (W2 + 0.0015)
    # rails lap 3 mm over the pane holes and pillars are 1 mm thinner and 6 mm wider than their gaps: no band face lies in
    # the plane of a hole edge or of another band piece (world_rules surfaces: 220 coplanar pairs, 12 Dec)
    xr0 = x0 + 0.072 if x0 < xb + rpr + 0.1 else x0   # rails start where the rear band (laid round the tail) ends: overlapping it they were coplanar
    panel(V3(((xr0 + x1) / 2, yb_, zwt - 0.028)), (x1 - xr0, 0.006, 0.056), band, bevel=0.02); panel(V3(((xr0 + x1) / 2, yb_, zwl + 0.033)), (x1 - xr0, 0.006, 0.066), band, bevel=0.02)
    L0 = (x1 - x0 - 0.06 * (n + 1)) / n
    for k in range(n + 1):
      xp_ = x0 + k * (L0 + 0.06)
      if k == 0 and x0 < xb + rpr + 0.1: continue   # the rear band laid round the tail already covers the first pillar (they were coplanar)
      panel(V3((xp_ + 0.03, yb_ + sgn * 0.004, (zwl + zwt) / 2)), (0.066, 0.008, zwt - zwl - 0.004), band, bevel=0.02)   # faces >= 2 mm off the rails' and skin's (coincident.py buckets planes by 1 mm)
    for k in range(n):
      a_ = x0 + 0.06 + k * (L0 + 0.06); holes.append(((a_, sgn * W2 - 0.2, zh0), (a_ + L0, sgn * W2 + 0.2, zh1)))
      panel(V3((a_ + L0 / 2, sgn * (W2 - 0.012), (zh0 + zh1) / 2)), (L0 + 0.03, 0.008, zh1 - zh0 + 0.03), glass, bevel=0.05)
  for sgn, spans in ((1, ((xb + rpr + 0.05, -0.12, 5), (1.27, 4.08, 2))), (-1, ((xb + rpr + 0.05, 4.2, 9), (4.3, 5.38, 1)))):
    for x0, x1, n in spans: glazed_span(sgn, x0, x1, n)
  def wrap_cols(x_side, n_side=4, n_arc=9, n_front=10):
    cols = []
    cx, cy = xn - rpf - 0.12, -(W2 - rpf)
    for k in range(n_side): x_ = x_side + (cx - x_side) * k / n_side; cols.append(((x_, -W2 - 1.0), (0, 1)))   # up to the arc's first ray (past it the sheet folded back: coplanar bumper top)
    for k in range(n_arc):
      a = math.radians(-90 + 90 * k / n_arc)
      cols.append(((cx + 2.0 * math.cos(a), cy + 2.0 * math.sin(a)), (-math.cos(a), -math.sin(a))))
    for k in range(n_front + 1): y_ = -(W2 - rpf) + 2 * (W2 - rpf) * k / n_front; cols.append(((xn + 1.0, y_), (-1, 0)))
    for c_ in cols[:n_side + n_arc][::-1]: cols.append(((c_[0][0], -c_[0][1]), (c_[1][0], -c_[1][1])))
    return cols
  skin_sheet(body, wrap_cols(5.45), 1.0, 2.40, 8, 0.004, glass, 0.01, 'windscreen')
  holes.append(((5.49, -W2 - 0.5, 1.05), (xn + 0.5, W2 + 0.5, 2.36)))   # the screen opening: the cab looks out through real glass
  skin_sheet(body, [c_ for c_ in wrap_cols(5.62)[4:-4]], 2.45, 2.82, 4, 0.004, band, 0.012, 'dest_band')   # destination band over the glass
  dcols = [((xn + 1.0, -0.72 + 1.44 * k / 8), (-1, 0)) for k in range(9)]
  dsp = skin_sheet(body, dcols, 2.52, 2.74, 3, 0.017, amb, 0.006, 'dest_display')
  feat('destination_display', 'light', V3((xn + rake_dx(xn, 2.63) + 0.024, 0, 2.63)), dir=V3((1, 0, 0.09)).normalized(), colour=[1.0, 0.55, 0.12], lumens=400, source='led', tags=['light', 'display'], does='route and destination, set from the cab')
  skin_sheet(body, [c_ for c_ in wrap_cols(5.55)[2:-2]], 0.27, 0.50, 3, 0.002, trim, 0.05, 'bumper_front')
  rcols = [((xb - 1.0, -(W2 - rpr) + 2 * (W2 - rpr) * k / 10), (1, 0)) for k in range(11)]
  skin_sheet(body, rcols, 0.27, 0.40, 2, 0.002, trim, 0.05, 'bumper_rear')
  def rear_cols(x_side, n_side=3, n_arc=7, n_back=10):   # rays around the tail: up one side, round the corner, across the back
    cols = []
    for k in range(n_side): x_ = x_side - (x_side - xb - rpr) * k / n_side; cols.append(((x_, -W2 - 1.0), (0, 1)))
    for k in range(n_arc):
      a = math.radians(-90 - 90 * k / n_arc); cx, cy = xb + rpr + 0.06, -(W2 - rpr)
      cols.append(((cx + 2.0 * math.cos(a), cy + 2.0 * math.sin(a)), (-math.cos(a), -math.sin(a))))
    for k in range(n_back + 1): y_ = -(W2 - rpr) + 2 * (W2 - rpr) * k / n_back; cols.append(((xb - 1.0, y_), (1, 0)))
    for c_ in cols[:n_side + n_arc][::-1]: cols.append(((c_[0][0], -c_[0][1]), (c_[1][0], -c_[1][1])))
    return cols
  rb_ = skin_sheet(body, rear_cols(xb + rpr + 0.12), zwl, zwt, 6, 0.0015, band, 0.006, 'rear_band')   # the glazing band runs on round the tail
  rw_ = ((xb - 0.2, -0.8, 1.52), (xb + 0.2, 0.8, 2.3)); holes.append(rw_); box_cut(rb_, *rw_)
  panel(V3((xb + 0.012, 0, 1.91)), (0.008, 1.66, 0.84), glass, bevel=0.1)                                             # rear window
  boxes_cut(body, holes)
  panel(V3((xb - 0.004, 0, 2.63)), (0.008, 1.1, 0.24), band, bevel=0.1); panel(V3((xb - 0.012, 0, 2.63)), (0.008, 0.7, 0.16), amb, bevel=0.2)
  feat('rear_display', 'light', V3((xb - 0.017, 0, 2.63)), dir=V3((-1, 0, 0)), colour=[1.0, 0.55, 0.12], lumens=150, source='led', tags=['light', 'display'], does='route number at the back')
  for sgn in (-1, 1):   # copper accent line along the skirt, broken at the doors
    for x0, x1 in (((xb + rpr + 0.02, -0.08), (1.23, 4.12), (5.43, xn - rpf - 0.02)) if sgn > 0 else ((xb + rpr + 0.02, xn - rpf - 0.02),)):
      if xr - arch - 0.02 < x1 and x0 < xr + arch + 0.02: segs_ = ((x0, xr - arch - 0.03), (xr + arch + 0.03, x1))
      else: segs_ = ((x0, x1),)
      for a_, b_ in segs_:
        if xf - arch - 0.02 < b_ and a_ < xf + arch + 0.02: segs2 = ((a_, xf - arch - 0.03), (xf + arch + 0.03, b_))
        else: segs2 = ((a_, b_),)
        for c0, c1 in segs2:
          if c1 - c0 > 0.1: panel(V3(((c0 + c1) / 2, sgn * (W2 + 0.003), 1.06)), (c1 - c0, 0.008, 0.035), copper, bevel=0.2)
  # lamps: square head lamps in the front corners over the bumper, a slim lamp bar under the glass, tail lamp columns
  for sgn in (-1, 1):
    hp = V3((xn + 0.02, sgn * 0.845, 0.71)); panel(hp, (0.05, 0.21, 0.21), trim, bevel=0.15)   # lamp pod: a black square cut into the skirt
    panel(hp + V3((0.026, 0, 0.035)), (0.008, 0.17, 0.09), lens, bevel=0.25); panel(hp + V3((0.024, 0, -0.06)), (0.008, 0.17, 0.035), amb, bevel=0.3)
    feat('head_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', hp + V3((0.035, 0, 0.035)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=2500, source='led', tags=['light'])
    tp = V3((xb - 0.02, sgn * 0.965, 0.95)); panel(tp, (0.04, 0.075, 0.62), trim, bevel=0.2); panel(tp + V3((-0.022, 0, 0.08)), (0.006, 0.06, 0.4), red, bevel=0.2)
    panel(tp + V3((-0.022, 0, -0.22)), (0.006, 0.06, 0.12), amb, bevel=0.2)
    feat('tail_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', tp + V3((-0.026, 0, 0.08)), dir=V3((-1, 0, 0)), colour=[1.0, 0.05, 0.03], lumens=80, source='led')
  panel(V3((xn + 0.012, 0, 0.95)), (0.016, 1.5, 0.026), lens, bevel=0.3)   # daytime lamp bar
  # wheels: oval-section tyres on ten-stud steel discs, a sea-teal hub cap; duals at the rear
  def wheelset(c_, sgn, dual):
    for k_, yo_ in enumerate((0.0, -sgn * 0.3) if dual else (0.0,)):
      cc = c_ + V3((0, yo_, 0)); tyre(cc, R, 0.2, 0.27, rubber)
      disc(cc + V3((0, sgn * 0.03 if k_ == 0 else -sgn * 0.03, 0)), R - 0.2, 0.02, steel, sides=48)
      ring(cc + V3((0, sgn * 0.08 if k_ == 0 else -sgn * 0.08, 0)), R - 0.21, 0.018, steel, seg=48, rseg=6)
    out = c_ + V3((0, sgn * 0.045, 0)); disc(out, 0.14, 0.03, steel, sides=32)
    for k in range(10):
      a = 2 * math.pi * k / 10; p_ = out + V3((math.cos(a) * 0.105, sgn * 0.02, math.sin(a) * 0.105)); sbar(p_ - V3((0, sgn * 0.01, 0)), p_ + V3((0, sgn * 0.012, 0)), 0.012, alloy, sides=6)
    disc(out + V3((0, sgn * 0.035, 0)), 0.075, 0.03, paint, sides=24)   # hub cap
  for xa, nm_ in ((xr, 'rear'), (xf, 'front')):
    for sgn in (-1, 1):
      n0_ = len(parts); wheelset(V3((xa, sgn * (yfo if xa == xf else yro), R)), sgn, xa == xr)
      mover('wheel_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), n0_, steer=(xa == xf))
  # inner wheel tubs: steel shells over each wheel set, full lock and full bump inside them
  for xa in (xr, xf):
    for sgn in (-1, 1):
      r0 = arch + 0.06 if xa == xf else R + 0.14; yo_ = W2 - 0.03; yi_ = 0.52 if xa == xf else 0.55
      bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r0 + 0.012, depth=yo_ - yi_, location=(xa, sgn * (yi_ + yo_) / 2, R + 0.01), rotation=(math.pi / 2, 0, 0)); tb = bpy.context.object
      # an open ring (inner cylinder longer than the shell at both ends) plus a separate inner wall disc, each cut off
      # under the floor: one shell with its wall made a U-shaped bottom face whose winding Blender read sideways, and its
      # triangles ran straight through the tyres (wheel_fit rest rule, 12 Dec)
      bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r0, depth=yo_ - yi_ + 0.1, location=(xa, sgn * (yi_ + yo_) / 2, R + 0.01), rotation=(math.pi / 2, 0, 0)); _cut(tb, bpy.context.object)
      # wall disc sits just inboard of the ring (butting, not sharing its end face: coplanar twins, 12 Dec)
      bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r0 + 0.012, depth=0.012, location=(xa, sgn * (yi_ - 0.006), R + 0.01), rotation=(math.pi / 2, 0, 0)); tw_ = bpy.context.object
      for o_ in (tb, tw_):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(xa, sgn * (yi_ + yo_) / 2, zfl - 1.0)); bx = bpy.context.object
        bx.scale = (2 * r0 + 0.4, yo_ - yi_ + 0.3, 2.0); bpy.ops.object.transform_apply(scale=True); _cut(o_, bx)
      log_uv(tw_); finish(tw_, liner)
      log_uv(tb); finish(tb, liner)
  tub_f, tub_r = R + 0.01 + arch + 0.072, R + 0.01 + R + 0.152   # tub crowns, front (room for full lock) and rear
  # floor: low floor from the front to the rear axle (only the aisle between the tubs), a raised platform over and
  # behind the rear axle up to the engine box; one step between
  zp = 0.80; xpl = xr + arch + 0.45; xeng = xb + 1.2; zst = (zfl + zp) / 2 + 0.01
  def floor_box(x0, x1, y0, y1, z):
    panel(V3(((x0 + x1) / 2, (y0 + y1) / 2, z - 0.03)), (x1 - x0, y1 - y0, 0.06), floor_, bevel=0.05)
  yfi = W2 - 0.06
  floor_box(xf + arch + 0.08, xn - 0.06, -yfi, yfi, zfl); floor_box(xf - arch - 0.08, xf + arch + 0.08, -0.49, 0.49, zfl); floor_box(xpl + 0.3, xf - arch - 0.08, -yfi, yfi, zfl)
  floor_box(xpl, xpl + 0.3, -0.5, 0.5, zst)   # step up to the rear platform, with its risers
  # risers stop 4 mm under the tread above and sit 3 mm back from its nosing (their tops and fronts were coplanar with the treads)
  panel(V3((xpl + 0.3 - 0.013, 0, (zfl + zst - 0.004) / 2)), (0.02, 0.994, zst - 0.004 - zfl), floor_, bevel=0.1); panel(V3((xpl - 0.013, 0, (zst + zp - 0.004) / 2)), (0.02, W_ - 0.126, zp - 0.004 - zst), floor_, bevel=0.1)
  floor_box(xr + arch + 0.08, xpl, -yfi, yfi, zp); floor_box(xr - arch - 0.08, xr + arch + 0.08, -0.52, 0.52, zp); floor_box(xeng + 0.02, xr - arch - 0.08, -yfi, yfi, zp)
  for xa, th_ in ((xr, tub_r), (xf, tub_f)):   # podium tops over the tubs (seats over the rear, a luggage shelf over the front kerb side)
    for sgn in (-1, 1): panel(V3((xa, sgn * (0.53 + W2 - 0.03) / 2, th_ + 0.025)), (2 * arch + 0.2, W2 - 0.56, 0.05), floor_, bevel=0.05)
  panel(V3(((xb + 0.03 + xeng) / 2, 0, 1.22)), (xeng - xb - 0.03, W_ - 0.1, 0.06), trim, bevel=0.05)   # engine bay deck (parcel shelf) under the rear window
  panel(V3((xeng - 0.03, 0, (zp + 1.245) / 2)), (0.04, W_ - 0.106, 1.245 - zp), trim, bevel=0.05)           # bay wall behind the back row (top under the deck's)
  panel(V3((xb + 0.75, 0, 0.78)), (0.9, 1.1, 0.55), alloy, bevel=0.05)                       # the engine, seen when the hatch lifts
  for yy_ in (-0.35, 0.0, 0.35): sbar(V3((xb + 0.45, yy_, 1.06)), V3((xb + 1.05, yy_, 1.06)), 0.03, trim, sides=10)
  panel(V3((xb + 0.18, 0.0, 0.78)), (0.05, 1.3, 0.55), trim, bevel=0.05)                    # radiator behind the hatch
  # seats: moulded shell, rust moquette, a grab handle on the aisle seat; poles and ceiling rails in amber
  def seat(x, y, z, aisle=None):
    panel(V3((x, y, z + 0.05)), (0.44, 0.43, 0.1), moq, bevel=0.35)
    panel(V3((x - 0.24, y, z + 0.34)), (0.07, 0.43, 0.56), moq, pitch=-0.12, bevel=0.3)
    panel(V3((x - 0.285, y, z + 0.32)), (0.025, 0.44, 0.6), shell_, pitch=-0.12, bevel=0.3)
    if aisle is not None: sbar(V3((x - 0.3, aisle, z + 0.6)), V3((x - 0.3, aisle, z + 0.68)), 0.013, amber, sides=8); sbar(V3((x - 0.3, aisle, z + 0.68)), V3((x - 0.3, y + (aisle - y) * 0.2, z + 0.68)), 0.013, amber, sides=8)
  def pair(x, side, zf_, legs=True):
    ys = (side * 0.98, side * 0.535); zc_ = zf_ + 0.38
    for k, y_ in enumerate(ys): seat(x, y_, zc_, aisle=(side * 0.31) if k == 1 else None)
    if legs: sbar(V3((x, side * 0.42, zf_)), V3((x, side * 0.42, zc_)), 0.025, alloy, sides=10)
    panel(V3((x, side * 0.76, zc_ - 0.017)), (0.3, 0.9, 0.04), alloy, bevel=0.2)   # seat frame rail (top 3 mm into the cushion: flush with a podium top it z-fought)
    if legs: panel(V3((x, side * (W2 - 0.05), zc_ - 0.1)), (0.2, 0.04, 0.2), alloy, bevel=0.2)   # wall bracket
  seat_rows = [(-1, x_, zfl) for x_ in (2.0, 1.25, 0.5, -0.25, -1.0)] + [(1, x_, zfl) for x_ in (-0.75,)]
  for sd_, x_, zf_ in seat_rows: pair(x_, sd_, zf_)
  for sgn in (-1, 1): pair(xr + 0.3, sgn, tub_r + 0.05 - 0.38, legs=False); pair(xr - 0.45, sgn, tub_r + 0.05 - 0.38, legs=False)
  for k in range(5): seat(xeng + 0.35, -0.98 + 0.49 * k, zp + 0.38)   # back row against the engine bay wall
  poles = [(4.06, 0.7), (5.48, 0.72), (2.5, 0.42), (2.5, -0.42), (1.6, -0.31), (0.1, -0.31), (xpl + 0.15, -0.31), (-0.3, 0.42), (1.3, 0.75), (xpl - 0.35, 0.5), (xpl - 0.35, -0.5), (xr - 1.0, 0.31), (xr - 1.0, -0.31)]
  for x_, y_ in poles:
    z0_ = zfl if x_ > xpl + 0.3 else zst if x_ > xpl else zp; sbar(V3((x_, y_, z0_)), V3((x_, y_, zr - 0.032)), 0.017, amber, sides=12)
  for k_, (x_, y_) in enumerate(poles[2:8]):   # stop buttons on the poles at seated hand height
    sp_ = V3((x_, y_ + (0.02 if y_ > 0 else -0.02), zfl + 1.25)); panel(sp_, (0.05, 0.04, 0.07), red, bevel=0.3)
    feat('stop_button_%d' % (k_ + 1), 'control', sp_, tags=['stop_button'], does='rings the chime and lights STOPPING in the destination band')
  for sgn in (-1, 1):   # ceiling handrails with drops to the roof
    sbar(V3((xr - 1.3, sgn * 0.45, 2.22)), V3((4.3, sgn * 0.45, 2.22)), 0.016, amber, sides=12)
    for k in range(7): x_ = xr - 1.2 + (4.2 - xr + 1.2) * k / 6; sbar(V3((x_, sgn * 0.45, 2.22)), V3((x_, sgn * 0.45, zr - 0.032)), 0.012, amber, sides=8)
    lt = V3((0.0, sgn * 0.72, zr - 0.05)); panel(lt, (8.6, 0.12, 0.03), lens, bevel=0.2)
    feat('saloon_light_%s' % ('left' if sgn > 0 else 'right'), 'light', lt + V3((0, 0, -0.016)), dir=V3((0, 0, -1)), colour=[1.0, 0.94, 0.84], lumens=2400, source='led', tags=['light'])
  panel(V3((0.4, 0, zr - 0.045)), (0.2, 0.2, 0.02), trim, bevel=0.3)
  feat('cabin_chime', 'sound', V3((0.4, 0, zr - 0.056)), cue='cabin_chime', does='rings when a stop is asked for; the driver talks through it')
  # wheelchair and pram bay opposite the middle door: padded back board, fold-down seat, a call button
  panel(V3((1.95, W2 - 0.06, zfl + 0.75)), (1.1, 0.05, 0.5), moq, bevel=0.2); panel(V3((1.95, W2 - 0.12, zfl + 0.35)), (0.9, 0.06, 0.08), alloy, bevel=0.2)
  feat('wheelchair_space', 'seat', V3((1.95, W2 - 0.1, zfl + 0.6)), does='room for a wheelchair or a pram, backed by the padded board')
  panel(V3((xf, W2 - 0.38, tub_f + 0.33)), (1.2, 0.5, 0.025), alloy, bevel=0.2)   # luggage shelf over the kerb-side front tub
  # ticket validator on its own post at the front entrance
  tv = V3((4.15, 0.62, zfl + 1.1)); sbar(V3((4.15, 0.62, zfl)), tv + V3((0, 0, -0.12)), 0.025, alloy, sides=10); panel(tv, (0.12, 0.2, 0.24), trim, bevel=0.2); panel(tv + V3((0.062, 0, 0.03)), (0.006, 0.14, 0.1), amb, bevel=0.3)
  feat('ticket_validator', 'control', tv + V3((0.07, 0, 0)), tags=['ticket'], does='tap a card or ticket on boarding')
  # driver's cab: raised floor, seat, steering wheel on a tilted column, dash, partition with its own half door
  panel(V3((5.12, -(0.36 + W2 - 0.06) / 2, zfl + 0.06)), (1.1, W2 - 0.42, 0.12), floor_, bevel=0.1)
  ds = V3((4.95, -0.78, zfl + 0.12 + 0.42)); panel(ds, (0.48, 0.48, 0.11), moq, bevel=0.35); panel(ds + V3((-0.26, 0, 0.36)), (0.09, 0.48, 0.62), moq, pitch=-0.15, bevel=0.3)
  sbar(V3((4.95, -0.78, zfl + 0.12)), ds + V3((0, 0, -0.06)), 0.04, alloy, sides=12)
  panel(V3((5.68, -0.74, 0.92)), (0.24, 0.84, 0.26), trim, bevel=0.2); panel(V3((5.7, 0.35, 0.86)), (0.2, 1.3, 0.14), trim, bevel=0.2)   # dash, console to the door side
  swc = V3((5.38, -0.78, 1.2)); ax_ = V3((-1, 0, 2.2)).normalized(); rim_ = ring(V3((0, 0, 0)), 0.24, 0.018, trim, seg=40, rseg=8)
  rim_.matrix_world = Matrix.Translation(swc) @ V3((0, 1, 0)).rotation_difference(ax_).to_matrix().to_4x4()
  sbar(swc - ax_ * 0.02, V3((5.62, -0.78, 0.98)), 0.04, trim, sides=12); sbar(swc - ax_ * 0.01, swc + ax_ * 0.04, 0.07, trim, sides=16)
  feat('steering_wheel', 'control', swc, reach_from='drive', does='steers the front axle; horn in the hub')
  feat('horn', 'sound', swc + ax_ * 0.04, cue='car_horn', reach_from='drive')
  sbar(swc + V3((0.1, 0.18, -0.08)), swc + V3((0.12, 0.32, -0.05)), 0.008, trim, sides=6)
  feat('wipers', 'control', swc + V3((0.12, 0.32, -0.05)), reach_from='drive', tags=['wipers'], does='two-speed wipers and washer on the column stalk')
  for bp_, nm_, dd_ in ((V3((5.58, -0.42, 1.06)), 'door_controls', 'opens and shuts each door, kneels the bus at the kerb'), (V3((5.58, -0.6, 1.06)), 'light_switch', 'lamps, saloon lights, hazard')):
    panel(bp_, (0.1, 0.12, 0.03), lens, bevel=0.3)
    feat(nm_, 'control', bp_, reach_from='drive', tags=['switch'], does=dd_)
  rd_ = V3((5.6, -1.0, 1.07)); panel(rd_, (0.1, 0.16, 0.05), band, bevel=0.3)
  feat('radio', 'sound', rd_, cue='radio', reach_from='drive', tags=['music', 'radio'], does='radio and the line to the depot')
  feat('intercom', 'sound', rd_ + V3((0, 0.05, 0.03)), cue='intercom', reach_from='drive', does='announcements to the saloon')
  for sgn in (-1, 1):   # wipers parked along the screen foot
    p0 = V3((xn + rake_dx(xn, 1.12) + 0.03, sgn * 0.12, 1.06)); sbar(p0, p0 + V3((0, sgn * 0.8, 0.02)), 0.009, trim, sides=6)
  for sgn in (-1, 1):   # mirror arms curving forward and down from the roof corners (the bus's ears)
    a0 = V3((5.35, sgn * (W2 - 0.02), 2.6)); m_ = V3((6.22, sgn * (W2 + 0.24), 2.02))
    stube([a0, a0 + V3((0.3, sgn * 0.12, 0.12)), a0 + V3((0.72, sgn * 0.24, 0.0)), m_ + V3((0, 0, 0.17))], 0.022, trim, seg=10)
    panel(m_, (0.06, 0.2, 0.34), trim, bevel=0.3); panel(m_ + V3((-0.031, 0, 0)), (0.004, 0.17, 0.3), dglass, bevel=0.2)
    feat('mirror_%s' % ('left' if sgn > 0 else 'right'), 'control', m_, tags=['mirrors'], does='kerb and offside mirrors, heated')
  panel(V3((xb + 1.4, 0, zr + 0.09)), (2.5, 1.8, 0.18), paint, bevel=0.35)   # cooling pod on the roof over the engine
  panel(V3((0.6, 0, zr + 0.06)), (1.1, 1.6, 0.12), paint, bevel=0.35)          # saloon air pod between the hatches
  # opening panels: door leaves (each its own node, swinging outward on its jamb), the cab half door, engine hatch,
  # service flap, roof hatch lids
  def leaf(name, x0, x1, hinge_x, deg):
    ys0, ys1 = W2 - 0.044, W2 - 0.004; z0_, z1_ = zd0 + 0.006, zd1 - 0.006; ob = []
    ob.append(panel(V3((x0 + 0.03, (ys0 + ys1) / 2, (z0_ + z1_) / 2)), (0.06, ys1 - ys0, z1_ - z0_), trim, bevel=0.1))   # stiles
    ob.append(panel(V3((x1 - 0.03, (ys0 + ys1) / 2, (z0_ + z1_) / 2)), (0.06, ys1 - ys0, z1_ - z0_), trim, bevel=0.1))
    ob.append(panel(V3(((x0 + x1) / 2, (ys0 + ys1) / 2, z1_ - 0.045)), (x1 - x0 - 0.12, ys1 - ys0, 0.09), trim, bevel=0.1))   # top rail
    ob.append(panel(V3(((x0 + x1) / 2, (ys0 + ys1) / 2, z0_ + 0.11)), (x1 - x0 - 0.12, ys1 - ys0, 0.22), trim, bevel=0.1))    # kick plate
    ob.append(panel(V3(((x0 + x1) / 2, (ys0 + ys1) / 2, (z0_ + 0.22 + z1_ - 0.09) / 2)), (x1 - x0 - 0.12, 0.012, z1_ - z0_ - 0.31), glass, bevel=0.05))
    ob.append(panel(V3(((x0 + x1) / 2, (ys0 + ys1) / 2, (z0_ + z1_) / 2 - 0.05)), (x1 - x0 - 0.12, 0.03, 0.05), trim, bevel=0.2))    # mid rail
    xg_ = x0 + 0.1 if hinge_x > x0 + 0.1 else x1 - 0.1; ob.append(sbar(V3((xg_, ys0 - 0.04, 0.95)), V3((xg_, ys0 - 0.04, 1.75)), 0.016, amber, sides=10))   # grab handle inside
    for z_ in (1.0, 1.7): ob.append(sbar(V3((xg_, ys0 - 0.045, z_)), V3((xg_, ys0, z_)), 0.01, amber, sides=6))
    mover(name, 0, kind='door', objs=ob, pivot=(hinge_x, W2 + 0.002, (z0_ + z1_) / 2), axis=(0, 0, 1), open_deg=deg)
  for nm_, xa_, xb_ in DOORS_:
    g_ = 0.004; xm_ = (xa_ + xb_) / 2
    leaf('door_%s_fore' % nm_, xm_ + 0.003, xb_ - g_, xb_ - g_, -92.0); leaf('door_%s_aft' % nm_, xa_ + g_, xm_ - 0.003, xa_ + g_, 92.0)
    panel(V3((xm_, W2 - 0.15, zd1 + 0.04)), (xb_ - xa_ - 0.1, 0.2, 0.05), trim, bevel=0.2)   # door engine housing over the opening, inside
    for zs_ in (zd0 + 0.025, zd1 - 0.025):   # rubber stop strips at sill and header, 3 mm inside the shut leaves: what a leaf shuts against (door_frames stop rule)
      panel(V3((xm_, W2 - 0.044 - 0.003 - 0.009, zs_)), (xb_ - xa_ - 0.02, 0.018, 0.05), rubber, bevel=0.2)
    for k, x_ in enumerate((xb_ - 0.3, xa_ + 0.3)):
      feat('door_%s_%s' % (nm_, 'fore' if k == 0 else 'aft'), 'openable', V3((x_, W2 - 0.024, 1.3)), hinge=[0, 0, 1], node='door_%s_%s' % (nm_, 'fore' if k == 0 else 'aft'), does='glazed leaf, swings out on its jamb, 92 deg')
  # cab half door: the aft part of the cab partition, hinged on its aft edge, opening into the entrance
  panel(V3((5.357, -0.325, 0.9)), (0.38, 0.03, 1.04), trim, bevel=0.1); panel(V3((5.357, -0.325, 1.62)), (0.38, 0.012, 0.42), glass, bevel=0.1)
  cd_ = [panel(V3((4.86, -0.325, 0.89)), (0.6, 0.03, 1.02), trim, bevel=0.1), panel(V3((4.86, -0.325, 1.61)), (0.6, 0.012, 0.4), glass, bevel=0.1)]
  cd_.append(sbar(V3((5.1, -0.29, 1.05)), V3((5.1, -0.29, 1.25)), 0.012, alloy, sides=8))
  panel(V3((5.16, -0.34 - 0.003 - 0.01, 0.9)), (0.06, 0.02, 1.0), trim, bevel=0.1)   # stop post on the partition's edge: the half door shuts against it
  mover('cab_door', 0, kind='door', objs=cd_, pivot=(4.558, -0.308, 0.9), axis=(0, 0, 1), open_deg=100.0)
  feat('cab_door', 'openable', V3((4.86, -0.325, 1.1)), hinge=[0, 0, 1], node='cab_door', reach_from='drive', does="the driver's half door, opens into the entrance")
  _hx = max((eh.matrix_world @ v.co).x for v in eh.data.vertices); panel(V3((_hx + 0.003 + 0.009, 0, 0.44)), (0.018, 1.7, 0.06), rubber, bevel=0.2)   # stop lip 3 mm inside the hatch's lower edge (measured)
  mover('engine_hatch', 0, kind='door', objs=[eh], pivot=(xb - 0.005, 0, 1.083), axis=(0, 1, 0), open_deg=72.0)
  feat('engine_hatch', 'openable', V3((xb - 0.01, 0.4, 0.8)), hinge=[0, 1, 0], node='engine_hatch', does='lifts on its top hinge to the engine')
  _fx = min((sf.matrix_world @ v.co).x for v in sf.data.vertices); panel(V3((_fx - 0.003 - 0.009, 0, 0.57)), (0.018, 1.3, 0.05), rubber, bevel=0.2)   # stop lip 3 mm inside the flap's lower edge (measured: the nose bulges)
  mover('service_flap', 0, kind='door', objs=[sf], pivot=(xn + 0.005, 0, 0.923), axis=(0, 1, 0), open_deg=-70.0)
  feat('service_flap', 'openable', V3((xn + 0.01, 0.3, 0.7)), hinge=[0, 1, 0], node='service_flap', does='front flap to the washer tank, fuses and tow eye')
  for nm_, xh_ in RH:   # hatch frames on the roof, lids hinged on the front edge, tilting up at the back
    for dx, dy, sx, sy in ((0.46, 0, 0.06, 0.76), (-0.46, 0, 0.06, 0.76), (0, 0.353, 0.86, 0.06), (0, -0.353, 0.86, 0.06)):   # off the hole sides and the roof's inner face
      panel(V3((xh_ + dx, dy, zr + 0.006)), (sx, sy, 0.064), trim, bevel=0.1)   # top 5 mm under the shut lid
    lid = [panel(V3((xh_, 0, zr + 0.058)), (0.98, 0.78, 0.03), trim, bevel=0.2), panel(V3((xh_, 0, zr + 0.076)), (0.84, 0.64, 0.008), dglass, bevel=0.2)]
    mover(nm_, 0, kind='door', objs=lid, pivot=(xh_ + 0.5, 0, zr + 0.074), axis=(0, 1, 0), open_deg=60.0)
    feat(nm_, 'openable', V3((xh_, 0.2, zr + 0.08)), hinge=[0, 1, 0], node=nm_, does='roof vent and escape hatch, tilts up at the back')
  USE.append(('drive', ds.x, ds.y, ds.z + 0.1)); USE.append(('board', 4.78, W2 + 0.4, zfl)); USE.append(('door', 0.58, W2 + 0.4, zfl))
  USE.append(('sit', 0.5, -0.76, zfl + 0.48)); USE.append(('stand', 1.0, 0.1, zfl)); USE.append(('load', 1.95, W2 - 0.4, zfl))


# --------------------------------------------------------------------------------------------------------- motorcycle
def motorcycle():
  """era V touring motorcycle (original design, Turnwater's own): a black loop frame cradling an upright air-cooled
  single, a flat-sided oxblood saddle tank with ivory knee panels lined in gold, a girder fork with its coil spring in
  front of the head, a drum headlamp, wide swept bars with lever controls, a sprung solo saddle, rigid rear end with a
  luggage rack and a toolbox, fishtail silencer. Parked leaning onto its side stand. Working parts: the front end steers
  about the raked head (fork, bars, lamp, wheel together) and the front wheel rides its spring along the fork, both
  wheels roll, the stand swings up, the toolbox lid opens."""
  R = F.get('wheel_r', 0.335); xr_, xf_ = F.get('rear_axle_x', -0.66), F.get('front_axle_x', 0.76)
  ra = V3((xr_, 0, R)); fa = V3((xf_, 0, R)); rake = math.radians(F.get('rake_deg', 26.0)); xg = xf_ + F.get('trail_m', 0.10)
  U = V3((-math.sin(rake), 0, math.cos(rake)))            # steering axis, pointing up
  def ax_at(z): return V3((xg - math.tan(rake) * z, 0, z))   # the axis line, at height z
  Pb = V3((-math.cos(rake), 0, -math.sin(rake)))          # in the side plane, square to the axis, pointing back
  paint = _mat('tank_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.16, 0.022, 0.026))), contrast=0.0, rough=0.12, smooth=True)
  ivory = _mat('ivory_panel', None, 'rusty_painted_metal', 1.0, target=(0.72, 0.64, 0.48), contrast=0.0, rough=0.15, smooth=True)
  gold = _mat('gold_line', None, 'metal_plate', 3.0, metal=1.0, target=(0.62, 0.45, 0.16), contrast=0.0, rough=0.2, smooth=True)
  enamel = _mat('frame_enamel', None, 'rusty_painted_metal', 1.0, target=(0.018, 0.018, 0.02), contrast=0.0, rough=0.2, smooth=True)
  nickel = _mat('nickel', None, 'metal_plate', 3.0, metal=1.0, target=(0.66, 0.65, 0.62), contrast=0.0, rough=0.14, smooth=True)
  alloy = _mat('cast_alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.49), contrast=0.1, rough=0.4, smooth=True)
  iron = _mat('cast_iron', None, 'metal_plate', 3.0, metal=1.0, target=(0.12, 0.12, 0.12), contrast=0.1, rough=0.5, smooth=True)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.03, 0.028, 0.026))
  leather = _mat('saddle_leather', None, 'brown_leather', 4.0, target=(0.16, 0.075, 0.035), contrast=0.6)
  red = _mat('tail_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.55, 0.55, 0.5), contrast=0.05, rough=0.08, smooth=True)
  tr = 0.016   # frame tube
  # wheels: oval-section tyres on wire-spoked rims, drum hubs
  def wheel(c, name, **kw):
    n0_ = len(parts); tyre(c, R, 0.085, 0.09, rubber, seg=56, rseg=12); ring(c, R - 0.085, 0.012, nickel, seg=56, rseg=8)
    disc(c, 0.075, 0.09, alloy, sides=28); disc(c, 0.088, 0.012, alloy, sides=28)   # drum and its rim
    sbar(c - V3((0, 0.085, 0)), c + V3((0, 0.085, 0)), 0.011, nickel, sides=10)       # spindle
    for k in range(40):
      sd = 1 if k % 2 else -1; a = 2 * math.pi * k / 40; a2 = a + sd * 0.35
      h_ = c + V3((math.cos(a) * 0.06, sd * 0.042, math.sin(a) * 0.06)); r_ = c + V3((math.cos(a2) * (R - 0.09), sd * 0.008, math.sin(a2) * (R - 0.09)))
      sbar(h_, r_, 0.0022, nickel, sides=4)
    return mover(name, n0_, **kw)
  # frame: head on the raked axis, top tube under the tank, a down tube into a twin cradle under the engine, seat tube,
  # chain and seat stays to the rear axle
  H0 = ax_at(0.74); H1 = ax_at(0.93); sbar(H0 - U * 0.01, H1 + U * 0.01, 0.024, enamel, sides=16)
  S = V3((-0.16, 0, 0.70)); E1 = V3((0.22, 0, 0.2)); E2 = V3((-0.2, 0, 0.17))
  sbar(H1 - U * 0.02, S, tr, enamel); sbar(H0, E1 + V3((0, 0, 0.02)), tr * 1.1, enamel)
  for sgn in (-1, 1):
    y_ = sgn * 0.06; stube([E1 + V3((0.0, 0, 0.02)), E1 + V3((0.01, y_, -0.04)), E1 + V3((-0.12, y_, -0.07)), E2 + V3((0.08, y_, -0.04)), E2 + V3((0, y_, 0))], tr * 0.85, enamel, seg=10)
    sbar(E2 + V3((0, y_, 0)), ra + V3((0, sgn * 0.08, 0)), 0.012, enamel)                     # chain stays
    sbar(S + V3((0.02, sgn * 0.085, -0.03)), ra + V3((0, sgn * 0.08, 0.0)), 0.011, enamel)        # seat stays, splayed clear of the tyre (wheel_fit 12 Dec: from y 0.02 they ran through its tread)
    sbar(ra + V3((-0.02, sgn * 0.08, 0)), ra + V3((0.02, sgn * 0.08, 0)), 0.02, enamel)      # rear fork ends
  sbar(S, E2 + V3((0, 0, 0.02)), tr, enamel)                                                  # seat tube
  sbar(S + V3((0.02, -0.095, -0.03)), S + V3((0.02, 0.095, -0.03)), 0.011, enamel)                  # stay bridge across the seat tube
  sbar(E2 + V3((0, -0.06, 0)), E2 + V3((0, 0.06, 0)), 0.012, enamel)
  # engine: a forward-leaning finned barrel and head on a round crankcase, gearbox behind, primary case on the left,
  # timing cover and pushrod tube on the right, magneto in front, carburettor behind
  cc = V3((0.03, 0, 0.29)); disc(cc, 0.125, 0.15, alloy, sides=40); disc(cc + V3((0.035, 0.085, -0.01)), 0.075, 0.025, alloy, sides=28)
  lean_e = math.radians(10); ue = V3((math.sin(lean_e), 0, math.cos(lean_e)))
  b0 = cc + ue * 0.1; b1 = b0 + ue * 0.2; sbar(b0, b1, 0.05, iron, sides=20)
  for k in range(10):   # barrel fins: thin plates square to the bore
    fc = b0 + ue * (0.02 + 0.018 * k); bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.08, depth=0.005, location=fc)
    o = bpy.context.object; o.rotation_euler = ue.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True); log_uv(o); finish(o, iron)
  hd = b1 + ue * 0.035; panel(hd, (0.15, 0.12, 0.07), alloy, pitch=lean_e, bevel=0.3)
  for k in range(4): panel(hd + ue * (0.045 + 0.013 * k), (0.17, 0.15, 0.005), alloy, pitch=lean_e, bevel=0.2)
  sbar(hd + ue * 0.1, hd + ue * 0.1 + V3((0, 0.06, 0)), 0.012, nickel, sides=10)   # rocker box cap
  sbar(cc + V3((0.07, -0.09, 0.07)), hd + V3((0.05, -0.07, -0.02)), 0.013, nickel, sides=10)   # pushrod tube
  gb = V3((-0.09, 0, 0.3)); panel(gb, (0.13, 0.12, 0.14), alloy, bevel=0.3)
  panel(V3((-0.03, 0.1, 0.26)), (0.27, 0.025, 0.12), alloy, bevel=0.45)   # primary chain case (right, the chain side)
  mg = V3((0.16, -0.02, 0.36)); sbar(mg + V3((-0.05, 0, 0)), mg + V3((0.06, 0, 0)), 0.035, enamel, sides=14)   # magneto
  cb = V3((-0.02, -0.02, 0.6)); sbar(hd + V3((-0.07, -0.02, 0.0)), cb, 0.016, alloy, sides=10); sbar(cb, cb + V3((-0.04, 0, -0.01)), 0.03, alloy, sides=14)
  sbar(cb + V3((-0.04, 0, -0.01)), cb + V3((-0.07, 0, -0.015)), 0.036, nickel, sides=16)   # bellmouth
  # exhaust: from the head forward and down, back along the right side, a fishtail silencer
  ep = hd + V3((0.08, 0.02, -0.01))
  ex = [ep, ep + V3((0.08, 0.04, -0.05)), V3((0.25, 0.13, 0.42)), V3((0.2, 0.16, 0.24)), V3((0.02, 0.17, 0.19)), V3((-0.3, 0.17, 0.22)), V3((-0.46, 0.17, 0.26))]
  stube(ex, 0.021, nickel, seg=12)
  sb0 = V3((-0.46, 0.17, 0.26)); sb1 = V3((-0.86, 0.175, 0.31)); sbar(sb0, sb1, 0.042, nickel, sides=18)
  ft = sb1 + (sb1 - sb0).normalized() * 0.05; panel(ft, (0.1, 0.035, 0.11), nickel, pitch=-0.12, bevel=0.4)   # fishtail
  sbar(V3((-0.62, 0.11, 0.29)), V3((-0.62, 0.165, 0.29)), 0.008, enamel, sides=6)   # silencer bracket
  # tank: flat sides, rounded top, the front cut parallel to the head; ivory knee panels lined in gold
  def tank_ring(u):
    xb_ = -0.06 + 0.49 * u; xt_ = -0.03 + 0.4 * u; zb_ = 0.725; zt_ = 0.9 - 0.025 * (2 * u - 1) ** 2
    hw_ = 0.118 - 0.025 * (1 - u) ** 2; rt_, rb_ = 0.055, 0.03; pts = []
    for (cy, cz, r_, a0) in ((hw_ - rb_, zb_ + rb_, rb_, -90), (hw_ - rt_, zt_ - rt_, rt_, 0), (-hw_ + rt_, zt_ - rt_, rt_, 90), (-hw_ + rb_, zb_ + rb_, rb_, 180)):
      for k in range(7):
        a = math.radians(a0 + 90 * k / 6); y_, z_ = cy + r_ * math.cos(a), cz + r_ * math.sin(a); f_ = (z_ - zb_) / (zt_ - zb_)
        pts.append((xb_ + (xt_ - xb_) * f_, y_, z_))
    return pts
  us = [0.0, 0.015, 0.05, 0.1] + [0.1 + 0.8 * k / 10 for k in range(1, 10)] + [0.9, 0.95, 0.985, 1.0]
  secs = [tank_ring(u) for u in us]
  for sec, u in zip(secs, us):   # round the two ends in plan so the tank is a soft slab, not a box
    if u < 0.1 or u > 0.9: e_ = (0.1 - u if u < 0.1 else u - 0.9) / 0.1; k_ = 1 - 0.35 * e_ ** 2
    else: k_ = 1.0
    for i, (x_, y_, z_) in enumerate(sec): sec[i] = (x_, y_ * k_, 0.725 + (z_ - 0.725) * (1 - 0.15 * (e_ ** 2 if (u < 0.1 or u > 0.9) else 0)))
  tk = _loft(secs, paint, 'tank')
  for sgn in (-1, 1):   # an ivory oval lined in gold on each flank, a black rubber knee pad at its back end
    cols = [((-0.02 + 0.36 * k / 18, sgn * 1.0), (0, -sgn)) for k in range(19)]
    oval_clip(skin_sheet(tk, cols, 0.745, 0.875, 9, 0.0006, gold, 0.002, 'tank_line'), V3((0.16, 0, 0.81)), 0.158, 0.058)
    oval_clip(skin_sheet(tk, cols, 0.745, 0.875, 9, 0.0022, ivory, 0.002, 'knee_panel'), V3((0.16, 0, 0.81)), 0.148, 0.05)
    cols = [((-0.03 + 0.14 * k / 10, sgn * 1.0), (0, -sgn)) for k in range(11)]
    oval_clip(skin_sheet(tk, cols, 0.74, 0.83, 7, 0.0042, rubber, 0.004, 'knee_pad'), V3((0.035, 0, 0.785)), 0.058, 0.036)
  fc_ = V3((0.2, 0.045, 0.905)); disc(fc_, 0.035, 0.022, nickel, sides=24, axis='z')
  feat('fuel_cap', 'control', fc_ + V3((0, 0, 0.012)), does='screw cap on the petrol side of the tank; oil the other side', reach_from='ride')
  dc_ = V3((0.2, -0.045, 0.903)); disc(dc_, 0.03, 0.018, nickel, sides=24, axis='z')
  # hand gear change on the tank's right side, in its gate
  gq = V3((0.17, 0.125, 0.76)); panel(gq + V3((0, 0.004, 0.02)), (0.1, 0.012, 0.04), nickel, bevel=0.3)
  gl_ = gq + V3((0.03, 0.035, 0.15)); sbar(gq + V3((0, 0.01, 0)), gl_, 0.006, nickel, sides=8); disc(gl_, 0.016, 0.03, rubber, sides=14, axis='z')
  feat('gear_lever', 'control', gl_, reach_from='ride', tags=['gears'], does='hand change: three speeds in the gate on the tank')
  # saddle on two coil springs, its nose on a pivot over the top tube; luggage rack and pillion pad over the rear wheel
  sn = V3((-0.1, 0, 0.73)); sbar(S + V3((0.03, 0, 0.0)), sn + V3((0, 0, -0.012)), 0.01, nickel, sides=8)
  ssec = []   # pear plan: a narrow nose widening to a broad round-backed seat, domed on top, with a drawn skirt
  for k in range(15):
    u = k / 14; x_ = -0.075 - 0.285 * u; w_ = 0.032 + 0.098 * math.sin(math.pi / 2 * min(1.0, u / 0.78)) ** 1.4
    if u > 0.8: w_ *= math.sqrt(max(0.04, 1 - ((u - 0.8) / 0.2) ** 2))
    zt_ = 0.752 + 0.024 * u + 0.012 * (1 - u) ** 6; zb_ = zt_ - 0.04 - 0.008 * u; ring_ = []
    for j in range(12):   # the top arc, side to side
      t_ = -1 + 2 * j / 11; ring_.append((x_, w_ * t_, zt_ - 0.022 * t_ ** 2))
    for j in range(1, 5): t_ = 1 - j / 5; ring_.append((x_, w_ * (0.93 + 0.07 * t_), zb_ + (zt_ - 0.022 - zb_) * t_))   # right skirt
    for j in range(6): t_ = 0.9 - 1.8 * j / 5; ring_.append((x_, w_ * 0.88 * t_, zb_ + 0.006 * (1 - t_ ** 2)))   # underside
    for j in range(1, 5): t_ = j / 5; ring_.append((x_, -w_ * (0.93 + 0.07 * t_), zb_ + (zt_ - 0.022 - zb_) * t_))   # left skirt
    ssec.append(ring_[::-1])
  _loft(ssec, leather, 'saddle')
  for sgn in (-1, 1):
    sp0 = V3((-0.3, sgn * 0.07, 0.62)); sp1 = V3((-0.3, sgn * 0.07, 0.735)); helix(sp0, sp1, 0.018, 0.004, 6, nickel)
    sbar(V3((-0.3, sgn * 0.07, 0.616)), V3((-0.3, sgn * 0.037, 0.584)), 0.007, enamel, sides=6)   # post down to the seat stay
  sbar(V3((-0.3, -0.085, 0.614)), V3((-0.3, 0.085, 0.614)), 0.008, enamel, sides=6); sbar(V3((-0.3, -0.07, 0.737)), V3((-0.3, 0.07, 0.737)), 0.008, nickel, sides=6)
  feat('saddle', 'seat', V3((-0.2, 0, 0.765)), does='sprung solo saddle')
  rk0, rk1, zr_ = -0.47, -0.9, 0.745
  for sgn in (-1, 1):
    sbar(V3((rk0, sgn * 0.075, zr_)), V3((rk1, sgn * 0.075, zr_)), 0.008, enamel, sides=8)
    sbar(V3((rk1 + 0.06, sgn * 0.075, zr_)), ra + V3((-0.02, sgn * 0.085, 0.0)), 0.008, enamel, sides=8)   # rack stays to the axle
    sbar(V3((rk0 + 0.02, sgn * 0.075, zr_)), V3((-0.34, sgn * 0.06, 0.64)), 0.008, enamel, sides=8)
  for x_ in (rk0, -0.6, -0.75, rk1): sbar(V3((x_, -0.075, zr_)), V3((x_, 0.075, zr_)), 0.007, enamel, sides=8)
  panel(V3((-0.62, 0, zr_ + 0.03)), (0.24, 0.17, 0.045), leather, bevel=0.45)   # pillion pad
  guard(ra, R + 0.045, 30, 198, 0.13, paint)
  for sgn in (-1, 1): sbar(ra + V3((0.0, sgn * 0.075, 0)), ra + V3((-0.3, sgn * 0.066, 0.22)), 0.006, enamel, sides=6)   # guard stays
  tl = V3((rk1 - 0.02, 0, zr_ - 0.03)); sbar(tl + V3((0.04, 0, 0)), tl + V3((-0.03, 0, 0)), 0.03, enamel, sides=14); disc(tl + V3((-0.032, 0, 0)), 0.025, 0.006, red, axis='x')
  feat('tail_lamp', 'light', tl + V3((-0.04, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.08, 0.04], lumens=8, source='bulb')
  # toolbox on the right of the rack, its outer face a lid hinged at the bottom
  tb = V3((-0.66, 0.17, 0.56)); panel(tb, (0.2, 0.07, 0.12), enamel, bevel=0.15)
  sbar(V3((-0.66, 0.075, zr_)), tb + V3((0, -0.03, 0.05)), 0.007, enamel, sides=6)
  lid = [panel(V3((-0.66, 0.2125, 0.56)), (0.196, 0.009, 0.116), enamel, bevel=0.2), sbar(V3((-0.69, 0.2215, 0.6)), V3((-0.63, 0.2215, 0.6)), 0.005, nickel, sides=6)]
  mover('toolbox_lid', 0, kind='door', objs=lid, pivot=(-0.66, 0.217, 0.502), axis=(1, 0, 0), open_deg=-95.0)
  feat('toolbox', 'openable', V3((-0.66, 0.218, 0.56)), hinge=[1, 0, 0], node='toolbox_lid', does='tyre levers, spanners, a spare plug')
  # footrests, brake pedal (left), kickstart (right), chain to the rear wheel (left)
  for sgn in (-1, 1): sbar(V3((-0.02, sgn * 0.07, 0.25)), V3((-0.02, sgn * 0.25, 0.25)), 0.014, rubber, sides=10)
  feat('footrests', 'control', V3((-0.02, 0.2, 0.25)), reach_from='ride')
  bp_ = [V3((-0.04, -0.1, 0.23)), V3((0.12, -0.12, 0.16))]; sbar(*bp_, 0.008, enamel, sides=6); panel(bp_[1] + V3((0.02, -0.01, 0)), (0.05, 0.04, 0.012), rubber, bevel=0.3)
  feat('rear_brake', 'control', bp_[1], reach_from='ride', tags=['brake'], does='foot pedal to the rear drum')
  ks0 = gb + V3((0.0, -0.065, 0.0)); ks1 = ks0 + V3((-0.12, -0.04, 0.16)); sbar(ks0, ks1, 0.009, nickel, sides=8); sbar(ks1, ks1 + V3((0, -0.06, 0)), 0.012, rubber, sides=8)
  feat('kickstart', 'control', ks1 + V3((0, -0.03, 0)), reach_from='ride', does='kick to start; the decompressor lever is on the bar')
  ch = []; s1_ = gb + V3((0.0, 0.105, -0.03)); s2_ = ra + V3((0, 0.105, 0))
  for k in range(41):
    u = k / 40
    if u < 0.5: q = s1_ + (s2_ - s1_) * (u * 2); rad = 0.045 + (0.09 - 0.045) * (u * 2); ch.append(q + V3((0, 0, rad)))
    else: q = s2_ + (s1_ - s2_) * ((u - 0.5) * 2); rad = 0.09 + (0.045 - 0.09) * ((u - 0.5) * 2); ch.append(q + V3((0, 0, -rad)))
  stube(ch, 0.005, iron, seg=6, sub=1); ring(s1_, 0.045, 0.006, iron, seg=24, rseg=6); ring(s2_, 0.09, 0.006, iron, seg=36, rseg=6)
  # front end (steers): girder fork (front and rear blades each side, braced, links at the crown and below the head,
  # the spring in front of the head), drum headlamp, bars with levers, klaxon, speedometer; the mudguard rides with the wheel
  n0s = len(parts); L_bl = 0.72
  for sgn in (-1, 1):
    y_ = sgn * 0.072
    f0 = fa + V3((0, y_, 0)); f1 = f0 + U * L_bl; r0_ = f0 + Pb * 0.055 + U * 0.06; r1_ = f0 + Pb * 0.055 + U * (L_bl - 0.02)
    sbar(f0 - U * 0.02, f1, 0.011, enamel, sides=10); sbar(r0_, r1_, 0.009, enamel, sides=10)
    for k in range(5): t_ = 0.09 + 0.11 * k; sbar(f0 + U * t_, f0 + Pb * 0.055 + U * (t_ + 0.06), 0.006, enamel, sides=6)   # truss
    panel(f0 + Pb * 0.02, (0.06, 0.014, 0.05), enamel, pitch=-rake, bevel=0.3)   # axle lug
  lk0 = ax_at(0.66); lk1 = ax_at(0.97)
  for lk in (lk0, lk1):
    fb_ = fa + U * ((lk.z - R) / U.z)   # the front blades at the link's height
    for sgn in (-1, 1): sbar(lk + V3((0, sgn * 0.02, 0)), fb_ + V3((0, sgn * 0.072, 0)), 0.01, enamel, sides=8)
    sbar(lk + V3((0, -0.085, 0)), lk + V3((0, 0.085, 0)), 0.012, enamel, sides=10)
  sbar(lk0 - U * 0.02, lk1 + U * 0.03, 0.012, nickel, sides=10)   # steerer through the head
  spc = ax_at(0.835) - Pb * 0.075; helix(spc - U * 0.07, spc + U * 0.07, 0.022, 0.005, 7, nickel)   # fork spring
  sbar(spc - U * 0.08, ax_at(0.66) - Pb * 0.06, 0.008, enamel, sides=6); sbar(spc + U * 0.08, ax_at(0.97) - Pb * 0.075, 0.008, enamel, sides=6)
  hl = V3((ax_at(0.88).x + 0.21, 0, 0.88))
  for sgn in (-1, 1): sbar(fa + V3((0, sgn * 0.072, 0)) + U * 0.5, hl + V3((-0.04, sgn * 0.075, -0.01)), 0.007, enamel, sides=6)
  sbar(hl + V3((-0.07, 0, 0)), hl + V3((0.05, 0, 0)), 0.082, enamel, sides=24); ring(hl + V3((0.05, 0, 0)), 0.078, 0.008, nickel, seg=32, rseg=6, axis='x')
  disc(hl + V3((0.054, 0, 0)), 0.074, 0.006, lens, sides=32, axis='x')
  for sgn in (-1, 1): sbar(hl + V3((-0.03, sgn * 0.075, -0.01)), hl + V3((-0.03, sgn * 0.085, -0.01)), 0.012, nickel, sides=8)
  feat('head_lamp', 'light', hl + V3((0.065, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.85, 0.6], lumens=300, source='bulb', tags=['light'])
  st_ = lk1 + U * 0.04; sbar(lk1, st_ + U * 0.02, 0.014, nickel, sides=10)   # bar clamp on the crown
  sp_c = st_ + V3((0.035, 0, 0.03)); sbar(sp_c - V3((0, 0, 0.02)), sp_c + V3((0, 0, 0.02)), 0.035, nickel, sides=20); disc(sp_c + V3((0, 0, 0.021)), 0.031, 0.003, lens, sides=20, axis='z')
  feat('speedometer', 'control', sp_c + V3((0, 0, 0.024)), reach_from='ride', tags=['gauge'], does='speed and miles, driven off the front hub')
  bw = F.get('bar_w', 0.72) / 2; bars = []
  for sgn in (-1, 1): bars.append([st_ + V3((-0.01, sgn * 0.02, 0.01)), st_ + V3((-0.04, sgn * 0.17, 0.03)), st_ + V3((-0.12, sgn * (bw - 0.1), 0.06)), st_ + V3((-0.2, sgn * bw, 0.07))])
  for b_ in bars: stube(b_, 0.011, nickel, seg=10)
  grips = [b_[-1] for b_ in bars]
  for g_ in grips: sbar(g_ + V3((0.035, 0, 0)), g_ + V3((-0.08, 0, 0)), 0.017, rubber, sides=12)
  for sgn, nm_ in ((-1, 'front_brake'), (1, 'clutch_lever')):
    g_ = grips[0 if sgn < 0 else 1]; pv_ = g_ + V3((0.07, -sgn * 0.0, 0.0)); sbar(pv_, pv_ + V3((0.012, 0, 0.012)), 0.012, nickel, sides=8)
    sbar(pv_ + V3((0.01, 0, -0.01)), g_ + V3((0.0, sgn * 0.05, -0.035)), 0.005, nickel, sides=6)
    feat(nm_, 'control', g_ + V3((0.0, sgn * 0.04, -0.03)), reach_from='ride', tags=['brake'] if sgn < 0 else ['clutch'])
  feat('throttle', 'control', grips[0] + V3((-0.02, 0, 0)), reach_from='ride', does='twist grip; air and spark levers beside it')
  kx = grips[1] + V3((0.12, -0.1, -0.035)); sbar(kx + V3((-0.04, 0, 0)), kx + V3((0.05, 0, 0)), 0.026, enamel, sides=16)
  sbar(kx + V3((0.05, 0, 0)), kx + V3((0.085, 0, 0)), 0.04, nickel, sides=16); disc(kx + V3((0.088, 0, 0)), 0.036, 0.004, iron, sides=16, axis='x')
  sbar(kx + V3((-0.02, 0, 0.02)), grips[1] + V3((0.12, -0.1, 0.0)), 0.005, nickel, sides=6)
  feat('horn', 'sound', kx + V3((0.09, 0, 0)), cue='klaxon', reach_from='ride', does='electric klaxon, button on the left bar')
  upper = parts[n0s:]
  n0g = len(parts); guard(fa, R + 0.04, -22, 118, 0.12, paint)
  for sgn in (-1, 1): sbar(fa + V3((0.0, sgn * 0.06, 0)), fa + V3((0.25, sgn * 0.058, 0.25)), 0.005, enamel, sides=6)   # guard stays from the spindle
  lower = parts[n0g:]
  n0w = len(parts); wheel(fa, 'wheel_front', steer=tuple(U), steer_pivot=tuple(ax_at(0.8)), bump_dir=tuple(U), phase=1.0)
  mover('front_guard', 0, kind='steer', objs=lower, steer=tuple(U), steer_pivot=tuple(ax_at(0.8)), bump_dir=tuple(U), phase=1.0)
  mover('fork_and_bars', 0, kind='steer', objs=upper, steer=tuple(U), steer_pivot=tuple(ax_at(0.8)), suspended=False)
  wheel(ra, 'wheel_rear', suspended=False)
  # parked: leaning a few degrees onto the side stand on the left (chain side), then set down on the ground
  lean = math.radians(F.get('lean_deg', 8)); Rx = Matrix.Rotation(lean, 4, 'X')
  for o in parts: o.matrix_world = Rx @ o.matrix_world
  bpy.context.view_layer.update(); z0 = min((o.matrix_world @ v.co).z for o in parts if o.type == 'MESH' for v in o.data.vertices)
  T_ = Matrix.Translation((0, 0, -z0))
  for o in parts: o.matrix_world = T_ @ o.matrix_world
  feat_xf(T_ @ Rx)
  piv = T_ @ Rx @ V3((-0.12, -0.12, 0.21)); foot = V3((piv.x + 0.05, piv.y - 0.2, 0.012))
  leg = [sbar(piv, foot, 0.01, enamel, sides=8), sbar(foot + V3((0.035, 0, 0)), foot + V3((-0.035, -0.012, 0)), 0.012, enamel, sides=8)]
  pvb = [sbar(piv + V3((0, 0.03, 0)), piv + V3((0, -0.012, 0)), 0.014, enamel, sides=10)]   # stand pivot lug on the frame
  sbar(piv + V3((0, 0.03, 0)), T_ @ Rx @ (E2 + V3((0.06, -0.06, 0))), 0.009, enamel, sides=8)
  d_open = (foot - piv).normalized(); d_shut = V3((-0.86, 0.0, 0.51)).normalized(); ax_s = d_open.cross(d_shut).normalized()
  ang_s = math.degrees(d_open.angle(d_shut))
  mover('side_stand', 0, kind='door', objs=leg, pivot=tuple(piv), axis=tuple(ax_s), open_deg=ang_s, rest='open')
  feat('side_stand', 'openable', foot, hinge=list(ax_s), node='side_stand', does='flick it up with a foot before riding off; it swings down to park')
  sad_ = T_ @ Rx @ V3((-0.2, 0, 0.77)); grip_ = T_ @ Rx @ grips[1]
  USE.append(('ride', sad_.x, sad_.y, sad_.z)); USE.append(('push', grip_.x, grip_.y, grip_.z)); USE.append(('stand_up', piv.x, piv.y, piv.z))


# ---------------------------------------------------------------------------------------------------------- cargo ship
def cargoship():
  """era VI coastal multipurpose freighter (original design, Turnwater's own): a long low spruce-green hull on a red
  bottom with a bulbous bow and a flat transom, a raised forecastle, two box holds under side-hinged steel hatch lids,
  two ochre slewing cranes on the port side between the holds, and a white accommodation block aft stepped up to a
  bridge with full-breadth wings, a raked exhaust stack and a free-fall lifeboat on a ramp over the stern.
  Working parts: each hatch lid swings up on its side hinges, the cranes slew outboard over the quay, the accommodation
  ladder swings down from the starboard rail."""
  L2 = F.get('hull_m', [88.0, 14.4, 7.6])[0] / 2; B2 = F.get('hull_m', [88.0, 14.4, 7.6])[1] / 2; D = F.get('hull_m', [88.0, 14.4, 7.6])[2]
  hullp = _mat('hull_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('paint', (0.018, 0.06, 0.045))), contrast=0.15, rough=0.35)
  _hp, _lp = F.get('paint', (0.018, 0.06, 0.045)), F.get('paint_low', (0.2, 0.035, 0.025))
  _boot(M[hullp], F.get('boot_z', 6.3), tuple(0.03 * t / max(c, 1e-3) for t, c in zip(_lp, _hp)))   # red bottom up to the load line
  deckp = _mat('deck_paint', None, 'metal_plate', 2.0, target=(0.07, 0.085, 0.075), contrast=0.3, rough=0.6)
  hatchp = _mat('hatch_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('hatch_paint', (0.03, 0.09, 0.07))), contrast=0.2, rough=0.4)
  white = _mat('house_white', None, 'rusty_painted_metal', 2.0, target=(0.62, 0.63, 0.6), contrast=0.1, rough=0.35)
  ochre = _mat('crane_ochre', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('crane_paint', (0.55, 0.36, 0.06))), contrast=0.15, rough=0.35)
  dglass = _mat('bridge_glass', None, 'metal_plate', 3.0, target=(0.02, 0.028, 0.032), contrast=0.0, rough=0.05, smooth=True)
  steel = _mat('bare_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.35, 0.35, 0.34), contrast=0.2, rough=0.5)
  black = _mat('black_paint', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.1, rough=0.4)
  orange = _mat('lifeboat_orange', None, 'rusty_painted_metal', 2.0, target=(0.62, 0.2, 0.03), contrast=0.05, rough=0.3, smooth=True)
  bronze = _mat('prop_bronze', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.33, 0.14), contrast=0.1, rough=0.3, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  zd = D

  # ---- hull form: one half-breadth function for the hull and the forecastle so their skins meet
  def zbot(x):
    if x < -30.0: return 5.0 * ((-30.0 - x) / 14.0) ** 1.1          # the run lifts to the transom
    if x > 36.0: return 3.4 * min(1.0, (x - 36.0) / 5.5) ** 2       # the forefoot lifts into the bulb
    return 0.0
  def ztop(x): return zd + 0.55 * max(0.0, (x - 20.0) / 24.0) ** 2   # a little sheer forward
  def xstem(z): return 41.5 + 2.6 * max(0.0, z - 3.4) / 7.4           # raked stem above the bulb
  def hb(x, z):
    zb = zbot(x); r = 1.3; dz = z - zb
    y = B2 - r + math.sqrt(max(0.0, r * r - (r - dz) ** 2)) if dz < r else B2
    if x > 18.0:
      s = min(1.0, max(0.0, (x - 18.0) / max(0.5, xstem(z) - 18.0))); p = 1.8 + 1.5 * min(1.0, z / 8.0)
      y *= max(0.0, 1.0 - s ** p) ** 0.72
    if x < -20.0:
      s = min(1.0, (-20.0 - x) / (L2 - 20.0)); w = 0.9 if z >= 5.6 else 0.9 * max(0.0, z / 5.6) ** 1.4
      y *= 1.0 - (1.0 - w) * s ** 1.8
    return max(0.0, y)
  def ring_at(x, z0, z1, nz=16, ny=9):
    zs = [z0 + (z1 - z0) * (k / (nz - 1)) ** 0.85 for k in range(nz)]
    st = [(x, hb(x, z), z) for z in zs]; yt, yb = st[-1][1], st[0][1]
    top = [(x, yt * (1 - 2 * j / (ny - 1)), z1) for j in range(1, ny - 1)]
    po = [(x, -y_, z_) for (x_, y_, z_) in st[::-1]]
    bot = [(x, -yb * (1 - 2 * j / (ny - 1)), z0) for j in range(1, ny - 1)]
    return st + top + po + bot
  xs = []
  x_ = -L2
  while x_ < 41.4:
    xs.append(x_); x_ += 0.6 if (x_ < -36 or x_ > 30) else 2.0
  xs += [41.6, 42.0, 42.4, 42.8, 43.2]
  secs = []
  for x_ in xs:
    z0 = zbot(x_); z1 = ztop(x_)
    if x_ > 41.5: z0 = max(z0, 3.4 + (x_ - 41.5) / 2.6 * 7.4)     # only the stem above the bulb this far forward
    secs.append(ring_at(x_, min(z0, z1 - 0.3), z1))
  hull = _loft(secs, hullp, 'hull')
  # bulbous bow
  bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(40.3, 0, 2.0)); bb_ = bpy.context.object
  bb_.scale = (3.9, 1.3, 1.55); bpy.ops.object.transform_apply(scale=True); log_uv(bb_); finish(bb_, hullp)
  # forecastle: the same skin carried up, a flat deck at 10.4
  zf = zd + 2.8; fsecs = []
  for x_ in [32.0 + 0.6 * k for k in range(int((xstem(zf) - 0.4 - 32.0) / 0.6) + 1)]:
    z0 = ztop(x_) - 0.2; fsecs.append(ring_at(x_, z0, zf, nz=8, ny=9))
  _loft(fsecs, hullp, 'forecastle')
  def outline(z, xa, xb, n):   # the deck edge (starboard) at height z between xa and xb
    return [(xa + (xb - xa) * k / (n - 1), hb(xa + (xb - xa) * k / (n - 1), z)) for k in range(n)]
  def wall(pts_xy_side, z0, z1, mat, thick, name):   # a bulwark: a vertical strip along a deck edge, both sides joined at the ends
    bm = bmesh.new(); lo_ = [bm.verts.new(V3((x_, y_, z0))) for x_, y_ in pts_xy_side]; hi_ = [bm.verts.new(V3((x_, y_, z1))) for x_, y_ in pts_xy_side]
    for i in range(len(lo_) - 1): bm.faces.new((lo_[i], lo_[i + 1], hi_[i + 1], hi_[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = thick; md.offset = 1.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    log_uv(o); return finish(o, mat)
  xsf = xstem(zf) - 0.45; edge = outline(zf - 0.05, 32.0, xsf, 22)
  wall(edge + [(x_, -y_) for x_, y_ in edge[::-1]], zf - 0.05, zf + 1.1, hullp, 0.16, 'fc_bulwark')
  for sgn in (-1, 1):   # an ochre sheer stripe under the deck edge, the cranes' colour carried along the hull
    skin_sheet(hull, [((x_, sgn * 12.0), (0, -sgn)) for x_ in [-43.6 + 1.0 * k for k in range(83)]], zd - 0.62, zd - 0.42, 2, 0.004, ochre, 0.01, 'sheer_stripe', reach=12.5)
  # main deck pipe rail, both sides, from the transom to the forecastle
  for sgn in (-1, 1):
    pts = [V3((x_, sgn * (hb(x_, ztop(x_)) - 0.12), ztop(x_))) for x_ in [-L2 + 0.4 + 2.0 * k for k in range(38)] if x_ < 31.8]
    for p_ in pts:
      sbar(p_, p_ + V3((0, 0, 1.05)), 0.03, white, sides=6)
    stube([p_ + V3((0, 0, 1.05)) for p_ in pts], 0.035, white, seg=6, sub=2); stube([p_ + V3((0, 0, 0.55)) for p_ in pts], 0.025, white, seg=6, sub=2)

  # ---- holds: coamings and side-hinged steel lids (each lid its own panel, hinged along the coaming side)
  HW = F.get('hatch_halfwidth', 5.0); zc = zd + 1.5; zl = zc + 0.006; tl = 0.6; lid_n = 0
  holds = [(18.0, 31.0, 2), (-13.5, 11.0, 2)]
  for hi_, (xa, xb, nseg) in enumerate(holds):
    panel(V3(((xa + xb) / 2, 0, (zd - 0.1 + zc) / 2)), (xb - xa, 2 * HW, zc - zd + 0.1), deckp, bevel=0.01)
    for sgn in (-1, 1):   # coaming stays
      for k in range(int((xb - xa) / 2.0) + 1):
        xk = xa + 0.4 + k * (xb - xa - 0.8) / int((xb - xa) / 2.0); panel(V3((xk, sgn * (HW + 0.25), zd + 0.45)), (0.05, 0.5, 0.9), deckp, bevel=0.05)
    seg = (xb - xa) / nseg
    for k in range(nseg):
      s0, s1 = xa + k * seg + 0.01, xa + (k + 1) * seg - 0.01
      for sgn, side in ((-1, 'port'), (1, 'stbd')):
        n0 = len(parts); yc = sgn * (0.01 + HW) / 2
        yc = sgn * (0.01 + HW + 0.06) / 2; panel(V3(((s0 + s1) / 2, yc, zl + tl / 2)), (s1 - s0, HW + 0.05, tl), hatchp, bevel=0.01)
        for j in range(1, 6):   # transverse ribs across the top
          xr = s0 + (s1 - s0) * j / 6; panel(V3((xr, yc, zl + tl + 0.06)), (0.14, HW - 0.3, 0.12), hatchp, bevel=0.1)
        sbar(V3((s0 + 0.2, sgn * 0.3, zl + tl + 0.08)), V3((s1 - 0.2, sgn * 0.3, zl + tl + 0.08)), 0.05, hatchp, sides=8)   # centre seal rib
        for xk in (s0 + 0.5, (s0 + s1) / 2, s1 - 0.5):   # hinge knuckles on the axis
          sbar(V3((xk - 0.3, sgn * (HW + 0.1), zl + 0.08)), V3((xk + 0.3, sgn * (HW + 0.1), zl + 0.08)), 0.05, steel, sides=10)
        nm = 'hatch_%d%s_%s' % (hi_ + 1, 'ab'[k], side)
        mover(nm, n0, kind='door', pivot=((s0 + s1) / 2, sgn * (HW + 0.1), zl + 0.08), axis=(1, 0, 0), open_deg=95.0 if sgn < 0 else -95.0)
        feat(nm, 'openable', V3(((s0 + s1) / 2, yc, zl + tl)), hinge=[1, 0, 0], node=nm, does='a steel lid on side hinges, lifted by rams to open the hold')
        lid_n += 1

  # ---- slewing cranes on the port side between the holds
  def crane(xc, yc, stow, slew, name):
    zp = zd + 4.9
    ring(V3((xc, yc, zd + 0.15)), 1.05, 0.15, deckp, seg=40, rseg=6, axis='z')
    sbar(V3((xc, yc, zd)), V3((xc, yc, zp)), 1.0, ochre, sides=32)    # pedestal
    for k in range(8):
      a = 2 * math.pi * k / 8; sbar(V3((xc + 1.0 * math.cos(a), yc + 1.0 * math.sin(a), zd)), V3((xc + 0.9 * math.cos(a), yc + 0.9 * math.sin(a), zd + 1.0)), 0.07, ochre, sides=6)
    n0 = len(parts); c, s_ = math.cos(stow), math.sin(stow); R_ = Matrix.Rotation(stow, 4, 'Z')
    def P(dx, dy, dz): return V3((xc, yc, 0)) + (R_ @ V3((dx, dy, 0))) + V3((0, 0, dz))
    disc(V3((xc, yc, zp + 0.11)), 1.15, 0.2, steel, sides=40, axis='z')                       # slewing ring
    sbar(V3((xc, yc, zp - 0.4)), V3((xc, yc, zp + 0.01)), 0.02, steel, sides=8)                # centre pin (in the hinge zone)
    hs = panel(P(-0.6, 0, zp + 1.5), (3.6, 2.6, 2.6), ochre, yaw=stow, bevel=0.06)           # machinery house
    panel(P(-2.5, 0, zp + 1.2), (0.8, 2.2, 1.8), ochre, yaw=stow, bevel=0.08)                 # counterweight
    panel(P(0.55, -1.0, zp + 2.0), (1.4, 1.1, 1.7), white, yaw=stow, bevel=0.08)              # operator's cab
    panel(P(1.27, -1.0, zp + 2.25), (0.04, 0.9, 0.8), dglass, yaw=stow, bevel=0.1)
    panel(P(0.55, -1.56, zp + 2.25), (1.0, 0.04, 0.7), dglass, yaw=stow, bevel=0.1)
    for sgn in (-1, 1): panel(P(0.88, sgn * 0.75, zp + 3.0), (0.6, 0.18, 0.9), ochre, yaw=stow, bevel=0.1)   # jib heel lugs (front 2 cm back of the house's)
    heel = P(0.9, 0, zp + 3.2); el = math.radians(F.get('jib_deg', 30.0)); Lj = F.get('jib_m', 20.0)
    dirj = (R_ @ V3((math.cos(el), 0, 0))) + V3((0, 0, math.sin(el)))
    side_ = R_ @ V3((0, 1, 0)); upj = dirj.cross(side_).normalized() * -1
    rs = []
    for k in range(9):   # box jib, tapering to the tip
      u = k / 8; w_ = 0.55 - 0.25 * u; h_ = 0.75 - 0.4 * u; c_ = heel + dirj * (Lj * u)
      rs.append([tuple(c_ + side_ * (w_ * a_) + upj * (h_ * b_)) for a_, b_ in ((1, -1), (1, 1), (-1, 1), (-1, -1))])
    _loft(rs, ochre, name + '_jib')
    tip = heel + dirj * Lj
    sbar(tip - side_ * 0.35, tip + side_ * 0.35, 0.3, steel, sides=16)                         # sheave
    lc0 = P(1.4, 0, zp + 2.5); lc1 = heel + dirj * 6.0 - upj * 0.5   # ram from the house front, high enough to clear an open lid
    sbar(lc0, lc0 + (lc1 - lc0) * 0.55, 0.18, ochre, sides=14); sbar(lc0 + (lc1 - lc0) * 0.5, lc1, 0.11, steel, sides=12)   # luffing ram
    hk = tip + V3((0, 0, -3.0)); sbar(tip - V3((0, 0, 0.3)), hk, 0.025, steel, sides=6)
    panel(hk - V3((0, 0, 0.35)), (0.5, 0.5, 0.7), black, yaw=stow, bevel=0.15); sbar(hk - V3((0, 0, 0.7)), hk - V3((0, 0, 1.0)), 0.06, steel, sides=8)
    mover(name, n0, kind='door', pivot=(xc, yc, zp), axis=(0, 0, 1), open_deg=slew)
    feat(name, 'openable', P(-0.6, 0, zp + 2.8), hinge=[0, 0, 1], node=name,
         does='slews the jib out over the quay; the hook lifts 25 t at 18 m')
    return n0
  crane(14.5, -4.9, 0.0, -90.0, 'crane_fore')         # stowed with its jib forward along the port side, over hold 1
  crane(-15.8, -4.9, 0.0, -90.0, 'crane_aft')          # stowed with its jib forward, over hold 2

  # ---- accommodation block aft: stepped tiers, a bridge with full-breadth wings, exhaust stack
  xh0, xh1 = -33.0, -20.0; tiers = [(zd, zd + 2.8, 6.0, 0.0), (zd + 2.8, zd + 5.6, 6.0, 0.0), (zd + 5.6, zd + 8.4, 5.6, 0.5), (zd + 8.4, zd + 11.2, 5.6, 1.0)]
  for t_, (za, zb_, hw_, fwd) in enumerate(tiers[:3]):
    xf_ = xh1 + fwd; panel(V3(((xh0 + 1.0 * t_ + xf_) / 2, 0, (za + zb_) / 2)), (xf_ - xh0 - 1.0 * t_, 2 * hw_, zb_ - za), white, bevel=0.01)
    panel(V3(((xh0 + 1.0 * t_ + xf_) / 2, 0, zb_ + 0.046)), (xf_ - xh0 - 1.0 * t_ + 0.3, 2 * hw_ + 0.3, 0.08), white, bevel=0.2)   # deck edge lip (6 mm over the next tier's floor plane: LOD0 decimation made them one plane)
    if t_ < 3:
      for sgn in (-1, 1):   # window rows on the sides
        for k in range(5):
          xw = xh0 + 1.0 * t_ + 1.6 + k * (xf_ - xh0 - 1.0 * t_ - 3.0) / 4; panel(V3((xw, sgn * (hw_ + 0.012), za + 1.55)), (1.0, 0.04, 0.8), dglass, bevel=0.1)
      for k in range(4): panel(V3((xf_ + 0.012, -3.9 + k * 2.6, za + 1.55)), (0.04, 1.2, 0.85), dglass, bevel=0.1)
  zb0, zb1 = zd + 8.4 + 0.012, zd + 11.2   # 4 mm over the tier below: floor, walls and wings sat on its lip's plane (z-fight)
  # wheelhouse: a real room (floor, walls, raked clear glazing across the front), wings out to the full breadth
  bx0, bx1, bw = xh0 + 3.0, xh1 + 1.0, 5.6; wt = 0.15
  bglass = clear_glass('bridge_glass_clear', (0.42, 0.5, 0.5), 0.03)
  panel(V3(((bx0 + bx1) / 2, 0, zb0 + 0.052)), (bx1 - bx0 - 0.04, 2 * bw - 0.04, 0.096), deckp, bevel=0.1)       # floor (2 cm inside the walls' faces: LOD0 decimation moves verts by mm)
  panel(V3((bx0 + wt / 2, 0, (zb0 + zb1) / 2)), (wt, 2 * (bw - wt), zb1 - zb0), white, bevel=0.05)             # back wall (between the side walls, not lapping them)
  for sgn in (-1, 1):
    panel(V3(((bx0 + bx1) / 2 - 0.004, sgn * (bw - wt / 2), (zb0 + zb1) / 2)), (bx1 - bx0 - 0.008, wt, zb1 - zb0), white, bevel=0.05)   # side walls (back ends beside the back wall, front ends inside the front wall)
    for k in range(4): panel(V3((bx0 + 2.0 + 2.2 * k, sgn * (bw + 0.012), zb0 + 1.9)), (1.4, 0.04, 0.9), dglass, bevel=0.1)
    panel(V3((xh1 - 0.4, sgn * (bw + (B2 - bw - 0.004) / 2), zb0 + 0.05)), (2.8, B2 - bw - 0.004, 0.1), white, bevel=0.1)        # wing deck (edge inside the bulwark)
    panel(V3((xh1 - 0.4, sgn * (B2 - 0.03), zb0 + 0.6)), (2.792, 0.06, 1.1), white, bevel=0.1)                     # wing bulwark
    panel(V3((xh1 - 1.75, sgn * (bw + (B2 - bw - 0.008) / 2), zb0 + 0.598)), (0.06, B2 - bw - 0.008, 1.096), white, bevel=0.1)
    panel(V3((xh1 + 0.2, sgn * (B2 - 0.6), zb0 + 1.6)), (1.4, 1.2, 0.08), white, bevel=0.2)                      # sidelight shelf
  panel(V3((bx1 - wt / 2 + 0.004, 0, zb0 + 0.604)), (wt, 2 * B2 - 0.016, 1.192), white, bevel=0.05)              # front wall below the glass (4 mm proud of the floor/wing ends, inside the bulwarks)
  rk_ = math.radians(12.0); nw = 9; hwin = 1.45; xg_ = bx1 - wt / 2 + (hwin / 2) * math.sin(rk_)
  for k in range(nw):
    yk = -(bw - 0.1) + 2 * (bw - 0.1) * (k + 0.5) / nw
    panel(V3((xg_, yk, zb0 + 1.2 + hwin / 2)), (0.03, 2 * (bw - 0.1) / nw - 0.1, hwin), bglass, pitch=rk_, bevel=0.05)
    if k: panel(V3((xg_, yk - (bw - 0.1) / nw, zb0 + 1.2 + hwin / 2)), (0.1, 0.1, hwin), white, pitch=rk_, bevel=0.05)   # mullions
  panel(V3((bx1 + 0.246, 0, zb1 - 0.04)), (0.792, 2 * bw + 0.4, 0.3), white, bevel=0.05)                         # visor over the windows (front 8 mm behind the roof edge)
  panel(V3(((bx0 + bx1) / 2 + 0.15, 0, zb1 + 0.08)), (bx1 - bx0 + 1.0, 2 * bw + 0.3, 0.16), white, bevel=0.2)   # bridge roof
  # radar mast on the bridge roof
  mx_ = xh1 - 4.0; mz = zb1 + 0.16
  sbar(V3((mx_, -0.4, mz)), V3((mx_, -0.25, mz + 5.2)), 0.12, white, sides=12); sbar(V3((mx_, 0.4, mz)), V3((mx_, 0.25, mz + 5.2)), 0.12, white, sides=12)
  panel(V3((mx_, 0, mz + 3.2)), (0.8, 3.6, 0.12), white, bevel=0.3)                              # radar platform
  for sgn in (-1, 1): panel(V3((mx_, sgn * 1.2, mz + 3.62)), (0.3, 2.3, 0.14), black, bevel=0.4); disc(V3((mx_, sgn * 1.2, mz + 3.42)), 0.2, 0.3, steel, sides=16, axis='z')   # radar scanners
  panel(V3((mx_, 0, mz + 5.2)), (0.6, 1.0, 0.1), white, bevel=0.3)
  mhl = V3((mx_ + 0.2, 0, mz + 5.45)); sbar(mhl - V3((0.12, 0, 0.15)), mhl + V3((-0.12, 0, 0.15)), 0.12, black, sides=12); disc(mhl + V3((0.03, 0, 0)), 0.09, 0.08, lensw, sides=16, axis='x')
  feat('masthead_light_aft', 'light', mhl + V3((0.07, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=600, source='led')
  for k in range(3): sbar(V3((mx_ - 0.3, -1.4 + k * 1.4, mz + 5.25)), V3((mx_ - 0.3, -1.4 + k * 1.4, mz + 7.8)), 0.025, steel, sides=6)   # whip aerials
  # sidelights on the wing ends, each in its black screen
  for sgn, nm_, ln_, col_ in ((-1, 'port_light', lensr, [1.0, 0.05, 0.03]), (1, 'starboard_light', lensg, [0.05, 1.0, 0.3])):
    sl = V3((xh1 + 0.35, sgn * (B2 - 0.25), zb0 + 1.85)); panel(sl + V3((0, -sgn * 0.08, 0)), (0.6, 0.04, 0.5), black, bevel=0.1)
    sbar(sl + V3((0, 0, -0.18)), sl + V3((0, 0, 0.18)), 0.13, black, sides=12); disc(sl + V3((0, sgn * 0.12, 0)), 0.1, 0.06, ln_, sides=16, axis='y')
    feat(nm_, 'light', sl + V3((0, sgn * 0.16, 0)), dir=V3((0, sgn, 0)), colour=col_, lumens=300, source='led')
  # exhaust stack: a raked, flattened funnel with two pipes and the whistle on its face
  fs = []
  for k in range(7):
    u = k / 6; zf_ = zb1 + 0.16 + 4.2 * u; cx_ = -30.8 - 0.9 * u; hl_ = 1.7 - 0.25 * u; hw2 = 1.05 - 0.15 * u
    fs.append([(cx_ + hl_ * math.cos(a) * (1.0 if math.cos(a) < 0 else 0.75), hw2 * math.sin(a), zf_) for a in [2 * math.pi * j / 20 for j in range(20)]])
  _loft(fs, white, 'stack')
  def grow(rg, k_, dz):
    mx = sum(p_[0] for p_ in rg) / len(rg); return [(mx + (x_ - mx) * k_, y_ * k_, z_ + dz) for (x_, y_, z_) in rg]
  _loft([grow(fs[4], 1.03, 0.1), grow(fs[4], 1.03, 0.8)], ochre, 'stack_band')
  _loft([grow(fs[6], 1.02, -0.4), grow(fs[6], 1.02, 0.05)], black, 'stack_top')
  for sgn in (-1, 1): sbar(V3((-31.4, sgn * 0.35, zb1 + 4.0)), V3((-31.6, sgn * 0.35, zb1 + 5.6)), 0.22, black, sides=12)
  wh = V3((-29.6, 0, zb1 + 2.9)); sbar(wh, wh + V3((0.5, 0, 0.15)), 0.08, steel, sides=10); sbar(wh + V3((0.5, 0, 0.15)), wh + V3((0.7, 0, 0.2)), 0.16, steel, sides=12)
  feat('ship_whistle', 'sound', wh + V3((0.75, 0, 0.2)), cue='ship_whistle', does='air whistle on the stack, pulled from the bridge')
  # bridge console inside the front windows: wheel, engine lever, radar, VHF, intercom
  ct = zb0 + 1.1; panel(V3((bx1 - 0.7, 0, (zb0 + 0.1 + ct) / 2)), (0.6, 4.0, ct - zb0 - 0.1), black, bevel=0.05)   # console under the glass
  panel(V3((bx1 - 1.65, 0, zb0 + 0.6)), (0.5, 0.5, 0.1), black, bevel=0.2); sbar(V3((bx1 - 1.65, 0, zb0 + 0.1)), V3((bx1 - 1.65, 0, zb0 + 0.55)), 0.06, steel, sides=8)   # pilot chair
  panel(V3((bx1 - 1.88, 0, zb0 + 0.95)), (0.08, 0.5, 0.65), black, bevel=0.2)
  dr = V3((bx1 - 1.6, 0, zb0 + 0.9))   # the master in the pilot chair
  wl = V3((bx1 - 1.1, 0, ct - 0.1)); ring(wl, 0.17, 0.018, black, seg=24, rseg=6, axis='x'); sbar(wl, wl + V3((0.12, 0, 0)), 0.03, steel, sides=8)
  feat('ships_wheel', 'control', wl, reach_from='drive', tags=['helm'], does='small hand wheel to the steering gear; autopilot beside it')
  el_ = V3((bx1 - 0.9, 0.15, ct)); sbar(el_, el_ + V3((0, 0, 0.15)), 0.02, steel, sides=8); disc(el_ + V3((0, 0, 0.17)), 0.04, 0.05, steel, sides=12, axis='z')
  feat('engine_telegraph', 'control', el_ + V3((0, 0, 0.17)), reach_from='drive', does='combinator lever: engine and pitch ahead / stop / astern')
  rd = V3((bx1 - 1.0, -0.4, ct + 0.16)); panel(rd, (0.06, 0.45, 0.32), dglass, pitch=0.35, bevel=0.1)
  feat('radar_display', 'control', rd, reach_from='drive', does='radar and chart display')
  vh = V3((bx1 - 0.95, 0.36, ct + 0.06)); panel(vh, (0.25, 0.3, 0.12), black, bevel=0.2)
  feat('radio', 'sound', vh + V3((0, 0, 0.07)), cue='radio', reach_from='drive', does='VHF set: harbour and ship to ship')
  ic = V3((bx1 - 0.85, -0.12, ct + 0.06)); panel(ic, (0.2, 0.15, 0.12), black, bevel=0.2)
  feat('intercom', 'sound', ic + V3((0, 0, 0.07)), cue='intercom', reach_from='drive', does='talkback to the engine room and the cranes')
  # free-fall lifeboat on its ramp over the stern
  ra0 = V3((-37.0, 0, zd + 5.0)); ang = math.radians(35.0); dl = V3((-math.cos(ang), 0, -math.sin(ang)))
  for sgn in (-1, 1): sbar(ra0 + V3((0, sgn * 1.1, -0.2)), ra0 + dl * 8.0 + V3((0, sgn * 1.1, -0.2)), 0.12, white, sides=8)
  for k in range(3): sbar(ra0 + dl * (1.5 + 3.0 * k) + V3((0, -1.3, -0.25)), ra0 + dl * (1.5 + 3.0 * k) + V3((0, 1.3, -0.25)), 0.1, white, sides=8)
  for d_ in (0.6, 6.5):
    for sgn in (-1, 1): q_ = ra0 + dl * d_ + V3((0, sgn * 1.1, -0.2)); sbar(q_, V3((q_.x, q_.y, zd)), 0.12, white, sides=8)
  ls = []
  for k in range(11):
    u = k / 10; w_ = 1.25 * math.sin(math.pi * (0.08 + 0.84 * u)) ** 0.5; h_ = 1.4 * math.sin(math.pi * (0.06 + 0.88 * u)) ** 0.45
    c_ = ra0 + dl * (0.4 + 7.0 * u) + V3((0, 0, 0.0)); nrm = V3((math.sin(ang), 0, -math.cos(ang))) * -1
    ls.append([tuple(c_ + V3((0, w_ * math.cos(a), 0)) + nrm * (h_ * (0.5 + 0.5 * math.sin(a)) - 0.05)) for a in [2 * math.pi * j / 16 for j in range(16)]])
  _loft(ls, orange, 'lifeboat'); lb_ = ra0 + dl * 3.9 + V3((math.sin(ang), 0, -math.cos(ang))) * -1.3
  feat('lifeboat', 'openable', lb_, hinge=[0, 1, 0], does='enclosed free-fall lifeboat: crew strap in and release it down the ramp')
  # stern: transom light, mooring deck gear
  stl = V3((-L2 + 0.25, 0, zd + 1.0)); panel(stl + V3((0.15, 0, 0)), (0.3, 0.4, 0.4), black, bevel=0.2); disc(stl, 0.1, 0.06, lensw, sides=16, axis='x')
  sbar(V3((stl.x + 0.15, 0, zd)), V3((stl.x + 0.15, 0, stl.z - 0.2)), 0.06, black, sides=8)
  feat('stern_light', 'light', stl + V3((-0.04, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=300, source='led')
  def winch(c, mat_):
    sbar(c + V3((0, -0.9, 0)), c + V3((0, 0.9, 0)), 0.45, mat_, sides=20); disc(c + V3((0, -0.95, 0)), 0.75, 0.1, mat_, sides=24); disc(c + V3((0, 0.95, 0)), 0.75, 0.1, mat_, sides=24)
    panel(c + V3((0, 0, -0.5)), (1.2, 2.4, 0.3), deckp, bevel=0.1)
  for sgn in (-1, 1):
    winch(V3((-39.0, sgn * 3.6, zd + 0.85)), black)
    for xb_ in (-42.0, -36.0, 26.0, -8.0): sbar(V3((xb_, sgn * (B2 - 1.2), zd)), V3((xb_, sgn * (B2 - 1.2), zd + 0.7)), 0.18, black, sides=12); sbar(V3((xb_ + 0.6, sgn * (B2 - 1.2), zd)), V3((xb_ + 0.6, sgn * (B2 - 1.2), zd + 0.7)), 0.18, black, sides=12)
  feat('mooring_winch', 'control', V3((-39.0, 3.6, zd + 1.4)), does='heaves the stern lines')
  # forecastle: windlass, anchors in their pockets, foremast with masthead light and bell
  wz = zf + 0.7
  for sgn in (-1, 1):
    sbar(V3((37.0, sgn * 1.5, wz)), V3((37.0, sgn * 2.4, wz)), 0.5, black, sides=20)
    ap = V3((40.3, sgn * (hb(40.3, zd + 0.6) + 0.15), zd + 0.6))
    sbar(ap + V3((0, 0, -0.1)), ap + V3((0, 0, -2.2)), 0.13, black, sides=10)                     # shank
    panel(ap + V3((0, 0, -2.4)), (0.9, 0.35, 0.4), black, bevel=0.2)                             # crown
    for s2 in (-1, 1): panel(ap + V3((s2 * 0.45, 0, -1.9)), (0.35, 0.3, 1.1), black, pitch=s2 * 0.35, bevel=0.2)   # flukes
    nm_ = 'anchor_%s' % ('port' if sgn < 0 else 'starboard')
    feat(nm_, 'control', ap + V3((0, sgn * 0.1, -1.2)), tags=['anchor'], does='let go from the windlass; heaved up into its pocket')
    sbar(V3((37.0, sgn * 1.9, wz - 0.4)), V3((37.0, sgn * 1.9, zf)), 0.3, black, sides=14)       # chain pipe to the locker
  panel(V3((37.0, 0, wz - 0.25)), (1.6, 2.6, 0.9), black, bevel=0.1)
  feat('windlass', 'control', V3((37.0, 0, wz + 0.3)), does='twin gypsies for both anchors and warping drums')
  fm = V3((39.0, 0, zf)); sbar(fm, fm + V3((-0.3, 0, 7.5)), 0.2, white, sides=14)
  fmh = fm + V3((-0.24, 0, 6.0)); panel(fmh + V3((-0.15, 0, -0.25)), (0.5, 0.5, 0.06), white, bevel=0.3)
  sbar(fmh + V3((0, 0, -0.18)), fmh + V3((0, 0, 0.18)), 0.12, black, sides=12); disc(fmh + V3((0.12, 0, 0)), 0.09, 0.06, lensw, sides=16, axis='x')
  feat('masthead_light_fore', 'light', fmh + V3((0.17, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=600, source='led')
  bl = fm + V3((-0.05, 0.4, 2.6)); sbar(bl + V3((0, -0.2, 0.35)), bl + V3((0, 0, 0.35)), 0.03, steel, sides=6)
  ls_ = [[tuple(bl + V3((r_ * math.cos(a), r_ * math.sin(a), z_))) for a in [2 * math.pi * j / 16 for j in range(16)]] for r_, z_ in ((0.06, 0.3), (0.14, 0.15), (0.2, 0.0))]
  _loft(ls_, bronze, 'ship_bell')
  feat('ship_bell', 'sound', bl + V3((0, 0, 0.1)), cue='ship_bell', does='rung for anchor watch and in fog')
  # bow thruster grilles, propeller, rudder, skeg
  for sgn in (-1, 1): disc(V3((37.6, sgn * (hb(37.6, 2.2) + 0.01), 2.2)), 0.9, 0.04, black, sides=24, axis='y')
  sk = []
  for k in range(9):
    x_ = -28.0 - 10.3 * k / 8; z1_ = zbot(x_) + 0.8; t_ = 0.45 - 0.15 * k / 8
    sk.append([(x_, t_, 0.005), (x_, t_, z1_), (x_, -t_, z1_), (x_, -t_, 0.005)])   # 5 mm over the flat keel's plane
  _loft(sk, hullp, 'skeg')
  pc = V3((-39.4, 0, 1.75)); sbar(pc + V3((1.2, 0, 0)), pc + V3((-0.3, 0, 0)), 0.42, bronze, sides=20)
  for k in range(4):   # four skewed blades, pitched about their own radius
    a = 2 * math.pi * k / 4 + 0.3; rows = []
    for r_, ch_, pt_ in ((0.38, 0.55, 0.75), (0.8, 0.85, 0.55), (1.2, 0.7, 0.42), (1.38, 0.3, 0.38)):
      ra_ = a + 0.25 * (r_ - 0.38); d_ = V3((0, math.cos(ra_), math.sin(ra_))); t_ = V3((0, -math.sin(ra_), math.cos(ra_)))
      cd = t_ * math.cos(pt_) + V3((1, 0, 0)) * math.sin(pt_); nd = V3((1, 0, 0)) * math.cos(pt_) - t_ * math.sin(pt_); c_ = pc + d_ * r_
      rows.append([tuple(c_ + cd * (ch_ / 2) * u_ + nd * 0.04 * w_) for u_, w_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    _loft(rows, bronze, 'blade')
  rx_ = -41.3; rz0 = 0.45; rz1 = zbot(rx_) + 0.3
  _loft([[(rx_ + 1.0, 0.0, rz0), (rx_ + 1.0, 0.0, rz1), (rx_ + 1.0, 0.0, rz1), (rx_ + 1.0, 0.0, rz0)],
         [(rx_ + 0.4, 0.28, rz0), (rx_ + 0.4, 0.28, rz1), (rx_ + 0.4, -0.28, rz1), (rx_ + 0.4, -0.28, rz0)],
         [(rx_ - 0.6, 0.22, rz0), (rx_ - 0.6, 0.22, rz1), (rx_ - 0.6, -0.22, rz1), (rx_ - 0.6, -0.22, rz0)],
         [(rx_ - 1.2, 0.0, rz0), (rx_ - 1.2, 0.0, rz1), (rx_ - 1.2, 0.0, rz1), (rx_ - 1.2, 0.0, rz0)]], hullp, 'rudder')
  # accommodation ladder on the starboard side by the house: stowed along the rail, swings down to the quay
  gx0 = -20.6; gz = zd - 0.35; gy = B2 + 0.65; n0 = len(parts)
  for sgn in (-1, 1): sbar(V3((gx0, gy + sgn * 0.42, gz)), V3((gx0 - 9.0, gy + sgn * 0.42, gz)), 0.06, steel, sides=8)
  for k in range(1, 30): panel(V3((gx0 - 0.3 * k, gy, gz - 0.02)), (0.08, 0.84, 0.03), steel, bevel=0.2)
  for sgn in (-1, 1):
    pts_ = [V3((gx0 - 1.5 * k, gy + sgn * 0.42, gz)) for k in range(7)]
    for p_ in pts_: sbar(p_, p_ + V3((0, 0, 1.0)), 0.02, steel, sides=6)
    stube([p_ + V3((0, 0, 1.0)) for p_ in pts_], 0.025, steel, seg=6, sub=1)
  sbar(V3((gx0, gy - 0.5, gz)), V3((gx0, gy + 0.5, gz)), 0.09, steel, sides=10)   # pivot pin
  mover('accommodation_ladder', n0, kind='door', pivot=(gx0, gy, gz), axis=(0, 1, 0), open_deg=-48.0)
  feat('gangway', 'openable', V3((gx0 - 4.5, gy, gz + 0.1)), hinge=[0, 1, 0], node='accommodation_ladder', does='lowered on its davit to the quay')
  panel(V3((gx0 + 0.65, gy, gz - 0.06)), (0.9, 0.9, 0.1), steel, bevel=0.1); panel(V3((gx0 + 0.65, B2 + 0.1, gz - 0.06)), (0.892, 0.3, 0.092), steel, bevel=0.1)   # top platform (fixed) on its bracket
  # use points
  USE.append(('drive', dr.x, dr.y, dr.z)); USE.append(('board', gx0 + 0.65, gy, gz + 0.05)); USE.append(('stand', -25.0, 3.0, zd + 0.05))
  USE.append(('load', 0.0, 0.0, zl + tl)); USE.append(('stand', 37.0, 0.0, zf + 0.05))


def cruiseship():
  """era VII small expedition cruise ship (original design, Turnwater's own): the coaster's fine steel hull with its bulb
  and transom, painted navy over a red bottom, carrying three long white passenger decks of picture windows and balcony
  doors, a sun-deck house aft with the funnel and a pool on its roof, and the bridge forward with full-breadth wings.
  Working parts: two tender lifeboats a side swing out on their davits over the rail, the accommodation ladder swings
  down to the quay."""
  L2 = F.get('hull_m', [88.0, 14.4, 7.6])[0] / 2; B2 = F.get('hull_m', [88.0, 14.4, 7.6])[1] / 2; D = F.get('hull_m', [88.0, 14.4, 7.6])[2]
  hullp = _mat('hull_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('paint', (0.018, 0.06, 0.045))), contrast=0.15, rough=0.35)
  _hp, _lp = F.get('paint', (0.018, 0.06, 0.045)), F.get('paint_low', (0.2, 0.035, 0.025))
  _boot(M[hullp], F.get('boot_z', 6.3), tuple(0.03 * t / max(c, 1e-3) for t, c in zip(_lp, _hp)))   # red bottom up to the load line
  deckp = _mat('deck_paint', None, 'metal_plate', 2.0, target=(0.07, 0.085, 0.075), contrast=0.3, rough=0.6)
  white = _mat('house_white', None, 'rusty_painted_metal', 2.0, target=(0.62, 0.63, 0.6), contrast=0.1, rough=0.35)
  ochre = _mat('crane_ochre', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('crane_paint', (0.55, 0.36, 0.06))), contrast=0.15, rough=0.35)
  dglass = _mat('bridge_glass', None, 'metal_plate', 3.0, target=(0.02, 0.028, 0.032), contrast=0.0, rough=0.05, smooth=True)
  steel = _mat('bare_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.35, 0.35, 0.34), contrast=0.2, rough=0.5)
  black = _mat('black_paint', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.1, rough=0.4)
  orange = _mat('lifeboat_orange', None, 'rusty_painted_metal', 2.0, target=(0.62, 0.2, 0.03), contrast=0.05, rough=0.3, smooth=True)
  bronze = _mat('prop_bronze', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.33, 0.14), contrast=0.1, rough=0.3, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  zd = D

  # ---- hull form: one half-breadth function for the hull and the forecastle so their skins meet
  def zbot(x):
    if x < -30.0: return 5.0 * ((-30.0 - x) / 14.0) ** 1.1          # the run lifts to the transom
    if x > 36.0: return 3.4 * min(1.0, (x - 36.0) / 5.5) ** 2       # the forefoot lifts into the bulb
    return 0.0
  def ztop(x): return zd + 0.55 * max(0.0, (x - 20.0) / 24.0) ** 2   # a little sheer forward
  def xstem(z): return 41.5 + 2.6 * max(0.0, z - 3.4) / 7.4           # raked stem above the bulb
  def hb(x, z):
    zb = zbot(x); r = 1.3; dz = z - zb
    y = B2 - r + math.sqrt(max(0.0, r * r - (r - dz) ** 2)) if dz < r else B2
    if x > 18.0:
      s = min(1.0, max(0.0, (x - 18.0) / max(0.5, xstem(z) - 18.0))); p = 1.8 + 1.5 * min(1.0, z / 8.0)
      y *= max(0.0, 1.0 - s ** p) ** 0.72
    if x < -20.0:
      s = min(1.0, (-20.0 - x) / (L2 - 20.0)); w = 0.9 if z >= 5.6 else 0.9 * max(0.0, z / 5.6) ** 1.4
      y *= 1.0 - (1.0 - w) * s ** 1.8
    return max(0.0, y)
  def ring_at(x, z0, z1, nz=16, ny=9):
    zs = [z0 + (z1 - z0) * (k / (nz - 1)) ** 0.85 for k in range(nz)]
    st = [(x, hb(x, z), z) for z in zs]; yt, yb = st[-1][1], st[0][1]
    top = [(x, yt * (1 - 2 * j / (ny - 1)), z1) for j in range(1, ny - 1)]
    po = [(x, -y_, z_) for (x_, y_, z_) in st[::-1]]
    bot = [(x, -yb * (1 - 2 * j / (ny - 1)), z0) for j in range(1, ny - 1)]
    return st + top + po + bot
  xs = []
  x_ = -L2
  while x_ < 41.4:
    xs.append(x_); x_ += 0.6 if (x_ < -36 or x_ > 30) else 2.0
  xs += [41.6, 42.0, 42.4, 42.8, 43.2]
  secs = []
  for x_ in xs:
    z0 = zbot(x_); z1 = ztop(x_)
    if x_ > 41.5: z0 = max(z0, 3.4 + (x_ - 41.5) / 2.6 * 7.4)     # only the stem above the bulb this far forward
    secs.append(ring_at(x_, min(z0, z1 - 0.3), z1))
  hull = _loft(secs, hullp, 'hull')
  # bulbous bow
  bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=(40.3, 0, 2.0)); bb_ = bpy.context.object
  bb_.scale = (3.9, 1.3, 1.55); bpy.ops.object.transform_apply(scale=True); log_uv(bb_); finish(bb_, hullp)
  # forecastle: the same skin carried up, a flat deck at 10.4
  zf = zd + 2.8; fsecs = []
  for x_ in [32.0 + 0.6 * k for k in range(int((xstem(zf) - 0.4 - 32.0) / 0.6) + 1)]:
    z0 = ztop(x_) - 0.2; fsecs.append(ring_at(x_, z0, zf, nz=8, ny=9))
  _loft(fsecs, hullp, 'forecastle')
  def outline(z, xa, xb, n):   # the deck edge (starboard) at height z between xa and xb
    return [(xa + (xb - xa) * k / (n - 1), hb(xa + (xb - xa) * k / (n - 1), z)) for k in range(n)]
  def wall(pts_xy_side, z0, z1, mat, thick, name):   # a bulwark: a vertical strip along a deck edge, both sides joined at the ends
    bm = bmesh.new(); lo_ = [bm.verts.new(V3((x_, y_, z0))) for x_, y_ in pts_xy_side]; hi_ = [bm.verts.new(V3((x_, y_, z1))) for x_, y_ in pts_xy_side]
    for i in range(len(lo_) - 1): bm.faces.new((lo_[i], lo_[i + 1], hi_[i + 1], hi_[i]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = thick; md.offset = 1.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    log_uv(o); return finish(o, mat)
  xsf = xstem(zf) - 0.45; edge = outline(zf - 0.05, 32.0, xsf, 22)
  wall(edge + [(x_, -y_) for x_, y_ in edge[::-1]], zf - 0.05, zf + 1.1, hullp, 0.16, 'fc_bulwark')
  for sgn in (-1, 1):   # an ochre sheer stripe under the deck edge, the cranes' colour carried along the hull
    skin_sheet(hull, [((x_, sgn * 12.0), (0, -sgn)) for x_ in [-43.6 + 1.0 * k for k in range(83)]], zd - 0.62, zd - 0.42, 2, 0.004, ochre, 0.01, 'sheer_stripe', reach=12.5)
  # main deck pipe rail, both sides, from the transom to the forecastle
  for sgn in (-1, 1):
    pts = [V3((x_, sgn * (hb(x_, ztop(x_)) - 0.12), ztop(x_))) for x_ in [-L2 + 0.4 + 2.0 * k for k in range(38)] if x_ < 31.8]
    for p_ in pts:
      sbar(p_, p_ + V3((0, 0, 1.05)), 0.03, white, sides=6)
    stube([p_ + V3((0, 0, 1.05)) for p_ in pts], 0.035, white, seg=6, sub=2); stube([p_ + V3((0, 0, 0.55)) for p_ in pts], 0.025, white, seg=6, sub=2)

  # ---- superstructure: three long passenger decks (windows on the lowest, balcony doors above), stepped back at each end
  xh0, xh1 = -33.0, 23.0; tiers = [(zd, zd + 2.8, 5.6), (zd + 2.8, zd + 5.6, 5.6), (zd + 5.6, zd + 8.4, 5.2)]
  for t_, (za, zb_, hw_) in enumerate(tiers):
    xa_ = xh0 + 1.0 * t_; xf_ = xh1 - 1.5 * t_
    panel(V3(((xa_ + xf_) / 2, 0, (za + zb_) / 2)), (xf_ - xa_, 2 * hw_, zb_ - za), white, bevel=0.01)
    panel(V3(((xa_ + xf_) / 2, 0, zb_ + 0.046)), (xf_ - xa_ + 0.3, 2 * hw_ + 0.3, 0.08), white, bevel=0.2)   # deck edge lip
    nwin = int((xf_ - xa_ - 3.2) / 3.2)
    for sgn in (-1, 1):
      for k in range(nwin):
        xw = xa_ + 1.6 + (k + 0.5) * (xf_ - xa_ - 3.2) / nwin
        panel(V3((xw, sgn * (hw_ + 0.012), za + (1.5 if t_ == 0 else 1.25))), (2.4 if t_ else 1.6, 0.04, 1.0 if t_ == 0 else 2.05), dglass, bevel=0.05)
    for k in range(5): panel(V3((xf_ + 0.012, -(hw_ - 1.4) + k * (hw_ - 1.4) / 2, za + 1.4)), (0.04, 1.8, 1.6), dglass, bevel=0.05)
  zh0 = zd + 8.4 + 0.012; zh1 = zd + 11.2   # sun-deck house aft (lounge + gym), the funnel and the pool on its roof
  hx0, hx1, hhw = -31.0, 9.0, 4.6
  panel(V3(((hx0 + hx1) / 2, 0, (zh0 + zh1) / 2)), (hx1 - hx0, 2 * hhw, zh1 - zh0), white, bevel=0.01)
  panel(V3(((hx0 + hx1) / 2, 0, zh1 + 0.08)), (hx1 - hx0 + 0.4, 2 * hhw + 0.4, 0.16), white, bevel=0.2)
  for sgn in (-1, 1):
    for k in range(10): panel(V3((hx0 + 2.0 + k * (hx1 - hx0 - 4.0) / 9, sgn * (hhw + 0.012), zh0 + 1.5)), (2.8, 0.04, 1.9), dglass, bevel=0.05)
  zr = zh1 + 0.16; poolm = _mat('pool_water', None, 'metal_plate', 3.0, target=(0.04, 0.2, 0.26), contrast=0.0, rough=0.05, smooth=True)
  px0, px1, pw = 1.0, 7.0, 2.4
  for (cx_, cy_, sx_, sy_) in (((px0 + px1) / 2, pw + 0.1, px1 - px0 + 0.4, 0.2), ((px0 + px1) / 2, -pw - 0.1, px1 - px0 + 0.4, 0.2), (px0 - 0.1, 0, 0.2, 2 * pw), (px1 + 0.1, 0, 0.2, 2 * pw)):
    panel(V3((cx_, cy_, zr + 0.4)), (sx_, sy_, 0.8), white, bevel=0.1)   # tub walls
  panel(V3(((px0 + px1) / 2, 0, zr + 0.3)), (px1 - px0 - 0.004, 2 * pw - 0.004, 0.6), poolm, bevel=0.02)   # the water in it
  feat('pool', 'openable', V3(((px0 + px1) / 2, 0, zr + 0.6)), does='heated pool on the sun deck: swim, float, sit on the edge')
  xh1 = 19.0   # the bridge and its wings stand forward on the top passenger deck
  zb0, zb1 = zd + 8.4 + 0.012, zd + 11.2   # 4 mm over the tier below: floor, walls and wings sat on its lip's plane (z-fight)
  # wheelhouse: a real room (floor, walls, raked clear glazing across the front), wings out to the full breadth
  bx0, bx1, bw = 12.0, xh1 + 1.0, 5.2; wt = 0.15
  bglass = clear_glass('bridge_glass_clear', (0.42, 0.5, 0.5), 0.03)
  panel(V3(((bx0 + bx1) / 2, 0, zb0 + 0.052)), (bx1 - bx0 - 0.04, 2 * bw - 0.04, 0.096), deckp, bevel=0.1)       # floor (2 cm inside the walls' faces: LOD0 decimation moves verts by mm)
  panel(V3((bx0 + wt / 2, 0, (zb0 + zb1) / 2)), (wt, 2 * (bw - wt), zb1 - zb0), white, bevel=0.05)             # back wall (between the side walls, not lapping them)
  for sgn in (-1, 1):
    panel(V3(((bx0 + bx1) / 2 - 0.004, sgn * (bw - wt / 2), (zb0 + zb1) / 2)), (bx1 - bx0 - 0.008, wt, zb1 - zb0), white, bevel=0.05)   # side walls (back ends beside the back wall, front ends inside the front wall)
    for k in range(4): panel(V3((bx0 + 2.0 + 2.2 * k, sgn * (bw + 0.012), zb0 + 1.9)), (1.4, 0.04, 0.9), dglass, bevel=0.1)
    panel(V3((xh1 - 0.4, sgn * (bw + (B2 - bw - 0.004) / 2), zb0 + 0.05)), (2.8, B2 - bw - 0.004, 0.1), white, bevel=0.1)        # wing deck (edge inside the bulwark)
    panel(V3((xh1 - 0.4, sgn * (B2 - 0.03), zb0 + 0.6)), (2.792, 0.06, 1.1), white, bevel=0.1)                     # wing bulwark
    panel(V3((xh1 - 1.75, sgn * (bw + (B2 - bw - 0.008) / 2), zb0 + 0.598)), (0.06, B2 - bw - 0.008, 1.096), white, bevel=0.1)
    panel(V3((xh1 + 0.2, sgn * (B2 - 0.6), zb0 + 1.6)), (1.4, 1.2, 0.08), white, bevel=0.2)                      # sidelight shelf
  panel(V3((bx1 - wt / 2 + 0.004, 0, zb0 + 0.604)), (wt, 2 * B2 - 0.016, 1.192), white, bevel=0.05)              # front wall below the glass (4 mm proud of the floor/wing ends, inside the bulwarks)
  rk_ = math.radians(12.0); nw = 9; hwin = 1.45; xg_ = bx1 - wt / 2 + (hwin / 2) * math.sin(rk_)
  for k in range(nw):
    yk = -(bw - 0.1) + 2 * (bw - 0.1) * (k + 0.5) / nw
    panel(V3((xg_, yk, zb0 + 1.2 + hwin / 2)), (0.03, 2 * (bw - 0.1) / nw - 0.1, hwin), bglass, pitch=rk_, bevel=0.05)
    if k: panel(V3((xg_, yk - (bw - 0.1) / nw, zb0 + 1.2 + hwin / 2)), (0.1, 0.1, hwin), white, pitch=rk_, bevel=0.05)   # mullions
  panel(V3((bx1 + 0.246, 0, zb1 - 0.04)), (0.792, 2 * bw + 0.4, 0.3), white, bevel=0.05)                         # visor over the windows (front 8 mm behind the roof edge)
  panel(V3(((bx0 + bx1) / 2 + 0.15, 0, zb1 + 0.08)), (bx1 - bx0 + 1.0, 2 * bw + 0.3, 0.16), white, bevel=0.2)   # bridge roof
  # radar mast on the bridge roof
  mx_ = xh1 - 4.0; mz = zb1 + 0.16
  sbar(V3((mx_, -0.4, mz)), V3((mx_, -0.25, mz + 5.2)), 0.12, white, sides=12); sbar(V3((mx_, 0.4, mz)), V3((mx_, 0.25, mz + 5.2)), 0.12, white, sides=12)
  panel(V3((mx_, 0, mz + 3.2)), (0.8, 3.6, 0.12), white, bevel=0.3)                              # radar platform
  for sgn in (-1, 1): panel(V3((mx_, sgn * 1.2, mz + 3.62)), (0.3, 2.3, 0.14), black, bevel=0.4); disc(V3((mx_, sgn * 1.2, mz + 3.42)), 0.2, 0.3, steel, sides=16, axis='z')   # radar scanners
  panel(V3((mx_, 0, mz + 5.2)), (0.6, 1.0, 0.1), white, bevel=0.3)
  mhl = V3((mx_ + 0.2, 0, mz + 5.45)); sbar(mhl - V3((0.12, 0, 0.15)), mhl + V3((-0.12, 0, 0.15)), 0.12, black, sides=12); disc(mhl + V3((0.03, 0, 0)), 0.09, 0.08, lensw, sides=16, axis='x')
  feat('masthead_light_aft', 'light', mhl + V3((0.07, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=600, source='led')
  for k in range(3): sbar(V3((mx_ - 0.3, -1.4 + k * 1.4, mz + 5.25)), V3((mx_ - 0.3, -1.4 + k * 1.4, mz + 7.8)), 0.025, steel, sides=6)   # whip aerials
  # sidelights on the wing ends, each in its black screen
  for sgn, nm_, ln_, col_ in ((-1, 'port_light', lensr, [1.0, 0.05, 0.03]), (1, 'starboard_light', lensg, [0.05, 1.0, 0.3])):
    sl = V3((xh1 + 0.35, sgn * (B2 - 0.25), zb0 + 1.85)); panel(sl + V3((0, -sgn * 0.08, 0)), (0.6, 0.04, 0.5), black, bevel=0.1)
    sbar(sl + V3((0, 0, -0.18)), sl + V3((0, 0, 0.18)), 0.13, black, sides=12); disc(sl + V3((0, sgn * 0.12, 0)), 0.1, 0.06, ln_, sides=16, axis='y')
    feat(nm_, 'light', sl + V3((0, sgn * 0.16, 0)), dir=V3((0, sgn, 0)), colour=col_, lumens=300, source='led')
  # exhaust stack: a raked, flattened funnel with two pipes and the whistle on its face
  fs = []
  for k in range(7):
    u = k / 6; zf_ = zb1 + 0.16 + 5.5 * u; cx_ = -24.0 - 1.2 * u; hl_ = 2.6 - 0.35 * u; hw2 = 1.6 - 0.2 * u
    fs.append([(cx_ + hl_ * math.cos(a) * (1.0 if math.cos(a) < 0 else 0.75), hw2 * math.sin(a), zf_) for a in [2 * math.pi * j / 20 for j in range(20)]])
  _loft(fs, white, 'stack')
  def grow(rg, k_, dz):
    mx = sum(p_[0] for p_ in rg) / len(rg); return [(mx + (x_ - mx) * k_, y_ * k_, z_ + dz) for (x_, y_, z_) in rg]
  _loft([grow(fs[4], 1.03, 0.1), grow(fs[4], 1.03, 0.8)], ochre, 'stack_band')
  _loft([grow(fs[6], 1.02, -0.4), grow(fs[6], 1.02, 0.05)], black, 'stack_top')
  for sgn in (-1, 1): sbar(V3((-25.0, sgn * 0.5, zb1 + 5.2)), V3((-25.2, sgn * 0.5, zb1 + 6.9)), 0.3, black, sides=12)
  wh = V3((-22.7, 0, zb1 + 2.9)); sbar(wh, wh + V3((0.5, 0, 0.15)), 0.08, steel, sides=10); sbar(wh + V3((0.5, 0, 0.15)), wh + V3((0.7, 0, 0.2)), 0.16, steel, sides=12)
  feat('ship_whistle', 'sound', wh + V3((0.75, 0, 0.2)), cue='ship_whistle', does='air whistle on the stack, pulled from the bridge')
  # bridge console inside the front windows: wheel, engine lever, radar, VHF, intercom
  ct = zb0 + 1.1; panel(V3((bx1 - 0.7, 0, (zb0 + 0.1 + ct) / 2)), (0.6, 4.0, ct - zb0 - 0.1), black, bevel=0.05)   # console under the glass
  panel(V3((bx1 - 1.65, 0, zb0 + 0.6)), (0.5, 0.5, 0.1), black, bevel=0.2); sbar(V3((bx1 - 1.65, 0, zb0 + 0.1)), V3((bx1 - 1.65, 0, zb0 + 0.55)), 0.06, steel, sides=8)   # pilot chair
  panel(V3((bx1 - 1.88, 0, zb0 + 0.95)), (0.08, 0.5, 0.65), black, bevel=0.2)
  dr = V3((bx1 - 1.6, 0, zb0 + 0.9))   # the master in the pilot chair
  wl = V3((bx1 - 1.1, 0, ct - 0.1)); ring(wl, 0.17, 0.018, black, seg=24, rseg=6, axis='x'); sbar(wl, wl + V3((0.12, 0, 0)), 0.03, steel, sides=8)
  feat('ships_wheel', 'control', wl, reach_from='drive', tags=['helm'], does='small hand wheel to the steering gear; autopilot beside it')
  el_ = V3((bx1 - 0.9, 0.15, ct)); sbar(el_, el_ + V3((0, 0, 0.15)), 0.02, steel, sides=8); disc(el_ + V3((0, 0, 0.17)), 0.04, 0.05, steel, sides=12, axis='z')
  feat('engine_telegraph', 'control', el_ + V3((0, 0, 0.17)), reach_from='drive', does='combinator lever: engine and pitch ahead / stop / astern')
  rd = V3((bx1 - 1.0, -0.4, ct + 0.16)); panel(rd, (0.06, 0.45, 0.32), dglass, pitch=0.35, bevel=0.1)
  feat('radar_display', 'control', rd, reach_from='drive', does='radar and chart display')
  vh = V3((bx1 - 0.95, 0.36, ct + 0.06)); panel(vh, (0.25, 0.3, 0.12), black, bevel=0.2)
  feat('radio', 'sound', vh + V3((0, 0, 0.07)), cue='radio', reach_from='drive', does='VHF set: harbour and ship to ship')
  ic = V3((bx1 - 0.85, -0.12, ct + 0.06)); panel(ic, (0.2, 0.15, 0.12), black, bevel=0.2)
  feat('intercom', 'sound', ic + V3((0, 0, 0.07)), cue='intercom', reach_from='drive', does='talkback to the engine room and the cabin address system')
  # tender lifeboats on davits, two a side, hung over the promenade outboard of the lowest passenger deck
  def tender(cx_, sgn, name):
    for dx_ in (-2.9, 2.9): panel(V3((cx_ + dx_, sgn * 5.63, zd + 5.3)), (0.3, 0.06, 0.4), white, bevel=0.2)   # davit foot plates on the house side (fixed)
    n0 = len(parts); yb_ = sgn * 7.05; zk_ = zd + 1.45; ls = []
    for k in range(11):
      u = k / 10; w_ = 1.2 * math.sin(math.pi * (0.08 + 0.84 * u)) ** 0.5; h_ = 1.35 * math.sin(math.pi * (0.06 + 0.88 * u)) ** 0.45
      c_ = V3((cx_ + 3.8 - 7.6 * u, yb_, zk_))
      ls.append([tuple(c_ + V3((0, w_ * math.cos(a), h_ * (0.5 + 0.5 * math.sin(a)) - 0.05))) for a in [2 * math.pi * j / 16 for j in range(16)]])
    _loft(ls, orange, name)
    zt_ = zk_ + 1.3; za_ = zd + 5.3
    for dx_ in (-2.9, 2.9):
      sbar(V3((cx_ + dx_, sgn * 5.72, za_)), V3((cx_ + dx_, yb_, za_)), 0.09, white, sides=10)            # davit arm (its root clears the house side as it turns)
      sbar(V3((cx_ + dx_, yb_, za_)), V3((cx_ + dx_, yb_, zt_ - 0.02)), 0.025, steel, sides=6)           # fall wire down to the boat's roof
    mover(name, n0, kind='door', pivot=(cx_, sgn * 5.72, za_), axis=(1, 0, 0), open_deg=sgn * 35.0)
    feat(name, 'openable', V3((cx_, yb_, zt_)), hinge=[1, 0, 0], node=name, does='enclosed tender lifeboat: swung out on its davits, lowered with everyone aboard; ferries guests ashore on calm days')
  for sgn in (-1, 1):
    for cx_, s_ in ((-12.0, 'aft'), (4.0, 'fwd')): tender(cx_, sgn, 'lifeboat_%s_%s' % ('port' if sgn < 0 else 'starboard', s_))
  # stern: transom light, mooring deck gear
  stl = V3((-L2 + 0.25, 0, zd + 1.0)); panel(stl + V3((0.15, 0, 0)), (0.3, 0.4, 0.4), black, bevel=0.2); disc(stl, 0.1, 0.06, lensw, sides=16, axis='x')
  sbar(V3((stl.x + 0.15, 0, zd)), V3((stl.x + 0.15, 0, stl.z - 0.2)), 0.06, black, sides=8)
  feat('stern_light', 'light', stl + V3((-0.04, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=300, source='led')
  def winch(c, mat_):
    sbar(c + V3((0, -0.9, 0)), c + V3((0, 0.9, 0)), 0.45, mat_, sides=20); disc(c + V3((0, -0.95, 0)), 0.75, 0.1, mat_, sides=24); disc(c + V3((0, 0.95, 0)), 0.75, 0.1, mat_, sides=24)
    panel(c + V3((0, 0, -0.5)), (1.2, 2.4, 0.3), deckp, bevel=0.1)
  for sgn in (-1, 1):
    winch(V3((-39.0, sgn * 3.6, zd + 0.85)), black)
    for xb_ in (-42.0, -36.0, 26.0, -8.0): sbar(V3((xb_, sgn * (B2 - 1.2), zd)), V3((xb_, sgn * (B2 - 1.2), zd + 0.7)), 0.18, black, sides=12); sbar(V3((xb_ + 0.6, sgn * (B2 - 1.2), zd)), V3((xb_ + 0.6, sgn * (B2 - 1.2), zd + 0.7)), 0.18, black, sides=12)
  feat('mooring_winch', 'control', V3((-39.0, 3.6, zd + 1.4)), does='heaves the stern lines')
  # forecastle: windlass, anchors in their pockets, foremast with masthead light and bell
  wz = zf + 0.7
  for sgn in (-1, 1):
    sbar(V3((37.0, sgn * 1.5, wz)), V3((37.0, sgn * 2.4, wz)), 0.5, black, sides=20)
    ap = V3((40.3, sgn * (hb(40.3, zd + 0.6) + 0.15), zd + 0.6))
    sbar(ap + V3((0, 0, -0.1)), ap + V3((0, 0, -2.2)), 0.13, black, sides=10)                     # shank
    panel(ap + V3((0, 0, -2.4)), (0.9, 0.35, 0.4), black, bevel=0.2)                             # crown
    for s2 in (-1, 1): panel(ap + V3((s2 * 0.45, 0, -1.9)), (0.35, 0.3, 1.1), black, pitch=s2 * 0.35, bevel=0.2)   # flukes
    nm_ = 'anchor_%s' % ('port' if sgn < 0 else 'starboard')
    feat(nm_, 'control', ap + V3((0, sgn * 0.1, -1.2)), tags=['anchor'], does='let go from the windlass; heaved up into its pocket')
    sbar(V3((37.0, sgn * 1.9, wz - 0.4)), V3((37.0, sgn * 1.9, zf)), 0.3, black, sides=14)       # chain pipe to the locker
  panel(V3((37.0, 0, wz - 0.25)), (1.6, 2.6, 0.9), black, bevel=0.1)
  feat('windlass', 'control', V3((37.0, 0, wz + 0.3)), does='twin gypsies for both anchors and warping drums')
  fm = V3((39.0, 0, zf)); sbar(fm, fm + V3((-0.3, 0, 7.5)), 0.2, white, sides=14)
  fmh = fm + V3((-0.24, 0, 6.0)); panel(fmh + V3((-0.15, 0, -0.25)), (0.5, 0.5, 0.06), white, bevel=0.3)
  sbar(fmh + V3((0, 0, -0.18)), fmh + V3((0, 0, 0.18)), 0.12, black, sides=12); disc(fmh + V3((0.12, 0, 0)), 0.09, 0.06, lensw, sides=16, axis='x')
  feat('masthead_light_fore', 'light', fmh + V3((0.17, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=600, source='led')
  bl = fm + V3((-0.05, 0.4, 2.6)); sbar(bl + V3((0, -0.2, 0.35)), bl + V3((0, 0, 0.35)), 0.03, steel, sides=6)
  ls_ = [[tuple(bl + V3((r_ * math.cos(a), r_ * math.sin(a), z_))) for a in [2 * math.pi * j / 16 for j in range(16)]] for r_, z_ in ((0.06, 0.3), (0.14, 0.15), (0.2, 0.0))]
  _loft(ls_, bronze, 'ship_bell')
  feat('ship_bell', 'sound', bl + V3((0, 0, 0.1)), cue='ship_bell', does='rung for anchor watch and in fog')
  # bow thruster grilles, propeller, rudder, skeg
  for sgn in (-1, 1): disc(V3((37.6, sgn * (hb(37.6, 2.2) + 0.01), 2.2)), 0.9, 0.04, black, sides=24, axis='y')
  sk = []
  for k in range(9):
    x_ = -28.0 - 10.3 * k / 8; z1_ = zbot(x_) + 0.8; t_ = 0.45 - 0.15 * k / 8
    sk.append([(x_, t_, 0.005), (x_, t_, z1_), (x_, -t_, z1_), (x_, -t_, 0.005)])   # 5 mm over the flat keel's plane
  _loft(sk, hullp, 'skeg')
  pc = V3((-39.4, 0, 1.75)); sbar(pc + V3((1.2, 0, 0)), pc + V3((-0.3, 0, 0)), 0.42, bronze, sides=20)
  for k in range(4):   # four skewed blades, pitched about their own radius
    a = 2 * math.pi * k / 4 + 0.3; rows = []
    for r_, ch_, pt_ in ((0.38, 0.55, 0.75), (0.8, 0.85, 0.55), (1.2, 0.7, 0.42), (1.38, 0.3, 0.38)):
      ra_ = a + 0.25 * (r_ - 0.38); d_ = V3((0, math.cos(ra_), math.sin(ra_))); t_ = V3((0, -math.sin(ra_), math.cos(ra_)))
      cd = t_ * math.cos(pt_) + V3((1, 0, 0)) * math.sin(pt_); nd = V3((1, 0, 0)) * math.cos(pt_) - t_ * math.sin(pt_); c_ = pc + d_ * r_
      rows.append([tuple(c_ + cd * (ch_ / 2) * u_ + nd * 0.04 * w_) for u_, w_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    _loft(rows, bronze, 'blade')
  rx_ = -41.3; rz0 = 0.45; rz1 = zbot(rx_) + 0.3
  _loft([[(rx_ + 1.0, 0.0, rz0), (rx_ + 1.0, 0.0, rz1), (rx_ + 1.0, 0.0, rz1), (rx_ + 1.0, 0.0, rz0)],
         [(rx_ + 0.4, 0.28, rz0), (rx_ + 0.4, 0.28, rz1), (rx_ + 0.4, -0.28, rz1), (rx_ + 0.4, -0.28, rz0)],
         [(rx_ - 0.6, 0.22, rz0), (rx_ - 0.6, 0.22, rz1), (rx_ - 0.6, -0.22, rz1), (rx_ - 0.6, -0.22, rz0)],
         [(rx_ - 1.2, 0.0, rz0), (rx_ - 1.2, 0.0, rz1), (rx_ - 1.2, 0.0, rz1), (rx_ - 1.2, 0.0, rz0)]], hullp, 'rudder')
  # accommodation ladder on the starboard side by the house: stowed along the rail, swings down to the quay
  gx0 = -20.6; gz = zd - 0.35; gy = B2 + 0.65; n0 = len(parts)
  for sgn in (-1, 1): sbar(V3((gx0, gy + sgn * 0.42, gz)), V3((gx0 - 9.0, gy + sgn * 0.42, gz)), 0.06, steel, sides=8)
  for k in range(1, 30): panel(V3((gx0 - 0.3 * k, gy, gz - 0.02)), (0.08, 0.84, 0.03), steel, bevel=0.2)
  for sgn in (-1, 1):
    pts_ = [V3((gx0 - 1.5 * k, gy + sgn * 0.42, gz)) for k in range(7)]
    for p_ in pts_: sbar(p_, p_ + V3((0, 0, 1.0)), 0.02, steel, sides=6)
    stube([p_ + V3((0, 0, 1.0)) for p_ in pts_], 0.025, steel, seg=6, sub=1)
  sbar(V3((gx0, gy - 0.5, gz)), V3((gx0, gy + 0.5, gz)), 0.09, steel, sides=10)   # pivot pin
  mover('accommodation_ladder', n0, kind='door', pivot=(gx0, gy, gz), axis=(0, 1, 0), open_deg=-48.0)
  feat('gangway', 'openable', V3((gx0 - 4.5, gy, gz + 0.1)), hinge=[0, 1, 0], node='accommodation_ladder', does='lowered on its davit to the quay')
  panel(V3((gx0 + 0.65, gy, gz - 0.06)), (0.9, 0.9, 0.1), steel, bevel=0.1); panel(V3((gx0 + 0.65, B2 + 0.1, gz - 0.06)), (0.892, 0.3, 0.092), steel, bevel=0.1)   # top platform (fixed) on its bracket
  # use points
  USE.append(('drive', dr.x, dr.y, dr.z)); USE.append(('board', gx0 + 0.65, gy, gz + 0.05)); USE.append(('stand', -36.0, 0.0, zd + 0.05))
  USE.append(('stand', 37.0, 0.0, zf + 0.05)); USE.append(('stand', -2.0, 0.0, zr + 0.02)); USE.append(('swim', 4.0, 0.0, zr + 0.35))




# -------------------------------------------------------------------------------------------------------------- truck
def truck():
  """era V light lorry (original design): ladder chassis on semi-elliptic leaf springs, single front and dual rear
  wheels on steel discs, an upright radiator ahead of a long bonnet whose top halves lift on a centre hinge, a steel cab
  with two front-hinged doors and a bench seat, and a timber flatbed with a fixed headboard, two drop sides and a
  tailgate, each hinged at its foot and lowered to hang straight down for loading"""
  R = F.get('wheel_r', 0.46); wb = F.get('wheelbase_m', 3.5); trf, trr = F.get('track_m', 1.6), F.get('track_rear_m', 1.42)
  L_ = F['bbox_m'][0]; xn, xb = L_ / 2, -L_ / 2; xf = xn - F.get('front_overhang_m', 1.05); xr = xf - wb
  paint = _mat('cab_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.06, 0.1, 0.07))), contrast=0.0, rough=0.35, smooth=True, spec=1.0)   # coach-enamelled cab and bonnet
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  steel = _mat('wheel_steel', None, 'metal_plate', 3.0, target=(0.05, 0.05, 0.05), contrast=0.3, rough=0.5)   # black-painted disc wheels
  chrome = _mat('bright_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.5), contrast=0.1, rough=0.25, smooth=True)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  wood = _mat('bed_timber', None, 'rough_wood', 2.2, target=tuple(F.get('timber', (0.13, 0.085, 0.05))), contrast=0.45, rough=0.8)   # weathered oiled hardwood boards
  leather = _mat('seat_leather', None, 'brown_leather', 3.0, target=(0.07, 0.04, 0.025), contrast=0.6, rough=0.55)
  glass = clear_glass('cab_glass', (0.6, 0.64, 0.62))
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('tail_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  dial = _mat('dial_face', None, 'metal_plate', 3.0, target=(0.45, 0.42, 0.36), contrast=0.05, rough=0.3, smooth=True)
  # wheels: oval-section tyres on pressed steel discs with a bright hub; duals at the rear
  def wheelset(c_, sgn, dual):
    for k_, yo_ in enumerate((0.0, -sgn * 0.25) if dual else (0.0,)):
      cc = c_ + V3((0, yo_, 0)); tyre(cc, R, 0.17, 0.22, rubber)
      disc(cc + V3((0, sgn * 0.02 if k_ == 0 else -sgn * 0.02, 0)), R - 0.17, 0.016, steel, sides=48)
      ring(cc + V3((0, sgn * 0.05 if k_ == 0 else -sgn * 0.05, 0)), R - 0.18, 0.014, steel, seg=48, rseg=6)
    out = c_ + V3((0, sgn * 0.035, 0)); disc(out, 0.12, 0.03, steel, sides=32)
    for k in range(8):
      a = 2 * math.pi * k / 8; p_ = out + V3((math.cos(a) * 0.09, sgn * 0.02, math.sin(a) * 0.09)); sbar(p_ - V3((0, sgn * 0.01, 0)), p_ + V3((0, sgn * 0.01, 0)), 0.011, chrome, sides=6)
    disc(out + V3((0, sgn * 0.03, 0)), 0.06, 0.03, chrome, sides=24)   # hub cap
  for xa, nm_ in ((xr, 'rear'), (xf, 'front')):
    for sgn in (-1, 1):
      n0_ = len(parts); wheelset(V3((xa, sgn * (trf if xa == xf else trr) / 2 + (0 if xa == xf else sgn * 0.125), R)), sgn, xa == xr)
      mover('wheel_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), n0_, steer=(xa == xf))
  # chassis: two channel rails, cross members, leaf springs, axles
  cw = F.get('chassis_w', 0.76); zc = R + 0.32; rh = 0.16; zrb = zc - rh / 2; zrt = zc + rh / 2
  xrr, xrf = xb + 0.2, xn - 0.15
  for sgn in (-1, 1):
    panel(V3(((xrr + xrf) / 2, sgn * cw / 2, zc)), (xrf - xrr, 0.06, rh), black, bevel=0.1)
    for xa, Ls in ((xf, 0.95), (xr, 1.15)):
      kq = 0.0405 / (Ls / 2) ** 2
      for q in range(4):
        Lq = Ls - q * 0.2; zq = zrb - 0.042 - q * 0.0125
        o = panel(V3((xa, sgn * cw / 2, zq)), (Lq, 0.06, 0.012), black, bevel=0.2)
        bm_ = bmesh.new(); bm_.from_mesh(o.data); mw_ = o.matrix_world
        bmesh.ops.subdivide_edges(bm_, edges=[e for e in bm_.edges if abs((mw_.to_3x3() @ (e.verts[0].co - e.verts[1].co)).normalized().x) > 0.9], cuts=10, use_grid_fill=True)
        bm_.to_mesh(o.data); bm_.free()
        for v in o.data.vertices: w_ = mw_ @ v.co; v.co = mw_.inverted() @ (w_ + V3((0, 0, kq * (w_.x - xa) ** 2 - 0.0004)))
      sbar(V3((xa, sgn * cw / 2, R + 0.045)), V3((xa, sgn * cw / 2, zq - 0.008)), 0.024, black, sides=8)   # spring seat on the axle
  for xq in (xrr + 0.05, xr - 0.75, xr + 0.75, 0.3, xf - 0.65, xrf - 0.1): panel(V3((xq, 0, zc)), (0.07, cw - 0.06, 0.1), black, bevel=0.1)   # cross members
  sbar(V3((xf, -0.62, R)), V3((xf, 0.62, R)), 0.04, black, sides=10)                                     # front beam axle
  sbar(V3((xr, -0.45, R)), V3((xr, 0.45, R)), 0.045, black, sides=12)                                    # rear axle casing
  panel(V3((xr, 0, R)), (0.3, 0.3, 0.3), black, bevel=0.45)                                              # final drive housing
  sbar(V3((xr + 0.16, 0, R + 0.02)), V3((xf - 0.9, 0, zc - 0.12)), 0.04, black, sides=10)                 # propeller shaft
  # radiator, bonnet, engine
  xrad = xf + 0.72; zbn = zrt; zt = F.get('bonnet_top_z', 1.55); xc1 = xf - 0.52
  panel(V3((xrad, 0, (zbn + zt) / 2 + 0.03)), (0.1, 0.84, zt - zbn + 0.06), paint, bevel=0.15)          # radiator shell
  panel(V3((xrad + 0.035, 0, (zbn + zt) / 2 + 0.01)), (0.05, 0.66, zt - zbn - 0.12), black, bevel=0.08)   # core behind the grille
  for k in range(9): panel(V3((xrad + 0.066, -0.3 + k * 0.075, (zbn + zt) / 2 + 0.01)), (0.012, 0.012, zt - zbn - 0.16), chrome, bevel=0.3)   # grille bars
  sbar(V3((xrad, 0, zt + 0.06)), V3((xrad, 0, zt + 0.12)), 0.03, chrome, sides=12)                      # radiator filler cap
  Lb = xrad - xc1; xb0_, xb1_ = xc1 + 0.024, xrad - 0.054; zst_ = zt - 0.044
  for sgn in (-1, 1):   # fixed louvred side sheets; the two top halves meet on the centre hinge and lift
    panel(V3((xc1 + Lb / 2, sgn * 0.4, (zbn + 0.01 + zst_) / 2)), (Lb - 0.06, 0.02, zst_ - zbn - 0.01), paint, bevel=0.2)
    for k in range(6): panel(V3((xc1 + 0.2 + k * 0.08, sgn * 0.412, zbn + 0.38)), (0.035, 0.01, 0.24), black, bevel=0.2)   # louvres
    n0_ = len(parts); panel(V3(((xb0_ + xb1_) / 2, sgn * 0.206, zt - 0.03)), (xb1_ - xb0_, 0.41, 0.02), paint, bevel=0.2)
    mover('bonnet_%s' % ('left' if sgn > 0 else 'right'), n0_, kind='door', pivot=((xb0_ + xb1_) / 2, 0, zt - 0.02), axis=(1, 0, 0), open_deg=sgn * 85)
  sbar(V3((xb0_, 0, zt - 0.02)), V3((xb1_, 0, zt - 0.02)), 0.012, chrome, sides=8)                       # bonnet hinge
  panel(V3((xc1 + Lb / 2 - 0.02, 0, zbn + 0.3)), (Lb - 0.4, 0.5, 0.56), black, bevel=0.1)               # engine block and head
  for k in range(4): sbar(V3((xc1 + 0.4 + k * 0.17, 0.25, zbn + 0.5)), V3((xc1 + 0.4 + k * 0.17, 0.33, zbn + 0.42)), 0.025, black, sides=8)   # manifold stubs
  # cab: one steel shell, doors cut from it
  Wc = F.get('cab_w', 1.95); zcf = F.get('cab_floor_z', 1.0); zr = F.get('cab_roof_z', 2.38); xc0 = xc1 - F.get('cab_l', 1.5); tw = 0.03
  bpy.ops.mesh.primitive_cube_add(size=1, location=((xc0 + xc1) / 2, 0, (zcf - tw + zr) / 2)); cab = bpy.context.object
  cab.scale = (xc1 - xc0, Wc, zr - zcf + tw); bpy.ops.object.transform_apply(scale=True)
  md = cab.modifiers.new('bv', 'BEVEL'); md.width = 0.09; md.segments = 5; bpy.ops.object.modifier_apply(modifier='bv')   # pressed-steel radii on every edge (a sharp box read as a crate)
  box_cut(cab, (xc0 + tw, -Wc / 2 + tw, zcf), (xc1 - tw, Wc / 2 - tw, zr - tw))
  xd1, xd0 = xc1 - 0.11, xc1 - 0.96; zd0, zd1 = zcf + 0.05, zr - 0.13
  holes = [((xc1 - 0.05, -0.85, 1.64), (xc1 + 0.05, -0.04, 2.2)), ((xc1 - 0.05, 0.04, 1.64), (xc1 + 0.05, 0.85, 2.2)),   # split windscreen
           ((xc0 - 0.05, -0.5, 1.72), (xc0 + 0.05, 0.5, 2.15))]                                            # back window
  for sgn in (-1, 1): holes.append(((xd0 + 0.08, sgn * Wc / 2 - 0.05, 1.62), (xd1 - 0.08, sgn * Wc / 2 + 0.05, zd1 - 0.06)))   # door windows
  boxes_cut(cab, holes); log_uv(cab); finish(cab, paint)
  for (lo, hi) in holes[:3]:
    if lo[0] > xc1 - 0.1: panel(V3((xc1 - tw / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)), (0.006, hi[1] - lo[1] - 0.004, hi[2] - lo[2] - 0.004), glass, bevel=0.05)
    else: panel(V3((xc0 + tw / 2, 0, (lo[2] + hi[2]) / 2)), (0.006, hi[1] - lo[1] - 0.004, hi[2] - lo[2] - 0.004), glass, bevel=0.05)
  for sgn in (-1, 1):
    nm_ = 'door_%s' % ('left' if sgn > 0 else 'right')
    d_ = cut_panel(cab, nm_, (xd0, sgn * Wc / 2 - 0.06 if sgn > 0 else -Wc / 2 - 0.01, zd0), (xd1, sgn * Wc / 2 + 0.01 if sgn > 0 else -Wc / 2 + 0.06, zd1))
    hl = holes[3 if sgn < 0 else 4]
    gp_ = panel(V3(((xd0 + xd1) / 2, sgn * (Wc / 2 - tw / 2), (hl[0][2] + hl[1][2]) / 2)), (hl[1][0] - hl[0][0] - 0.004, 0.006, hl[1][2] - hl[0][2] - 0.004), glass, bevel=0.05)
    hd_ = sbar(V3((xd0 + 0.12, sgn * (Wc / 2 + 0.03), 1.5)), V3((xd0 + 0.24, sgn * (Wc / 2 + 0.03), 1.5)), 0.012, chrome, sides=8)   # handle
    st_ = [sbar(V3((xd0 + x_, sgn * Wc / 2, 1.5)), V3((xd0 + x_, sgn * (Wc / 2 + 0.03), 1.5)), 0.008, chrome, sides=6) for x_ in (0.13, 0.23)]
    mover(nm_, 0, kind='door', objs=[d_, gp_, hd_] + st_, pivot=(xd1 + 0.003, sgn * Wc / 2, (zd0 + zd1) / 2), axis=(0, 0, 1), open_deg=-sgn * 80.0)
    # rubber-faced stop post behind the door's rear edge and a sill strip under it, 3 mm inside the shut door: what it shuts against
    panel(V3((xd0, sgn * (Wc / 2 - tw - 0.003 - 0.015), (zd0 + zd1) / 2)), (0.07, 0.03, zd1 - zd0 - 0.04), rubber, bevel=0.2)
    panel(V3(((xd0 + xd1) / 2, sgn * (Wc / 2 - tw - 0.003 - 0.015), zd0 + 0.03)), (xd1 - xd0 - 0.12, 0.03, 0.04), rubber, bevel=0.2)
    feat(nm_, 'openable', V3((xd0 + 0.18, sgn * (Wc / 2 + 0.01), 1.5)), hinge=[0, 0, 1], node=nm_, does='front-hinged cab door, opens 80 deg')
    for xm_ in (xc0 + 0.2, xc1 - 0.2): panel(V3((xm_, sgn * cw / 2, (zrt + zcf - tw) / 2)), (0.12, 0.08, zcf - tw - zrt - 0.002), rubber, bevel=0.2)   # cab mounts on the rails
    # step under each door, carried on a bracket from the rail
    zs_ = zrb - 0.02; panel(V3((xd0 + 0.42, sgn * 1.0, zs_)), (0.6, 0.24, 0.025), black, bevel=0.2)
    sbar(V3((xd0 + 0.42, sgn * (cw / 2 + 0.03), zc - 0.04)), V3((xd0 + 0.42, sgn * 0.9, zs_ + 0.0125)), 0.015, black, sides=6)
    # front wings over the wheels, stayed to the rails
    arc = [V3((xf + math.cos(a) * (R + 0.1), sgn * trf / 2, R + math.sin(a) * (R + 0.1))) for a in [math.radians(d) for d in range(8, 176, 12)]]
    tube(arc, 0.02, black, taper=0.0, seg=10, wide=7.5, tall=0.12)
    sbar(V3((xf, sgn * (cw / 2 + 0.03), zc)), V3((xf + 0.02, sgn * (trf / 2 - 0.1), R + R + 0.1 - 0.01)), 0.012, black, sides=6)
    # head lamps on stalks beside the radiator
    hp = V3((xrad + 0.02, sgn * 0.58, zbn + 0.38))
    sbar(hp + V3((-0.1, 0, 0)), hp + V3((0.04, 0, 0)), 0.09, black, sides=20); panel(hp + V3((0.045, 0, 0)), (0.01, 0.15, 0.15), lens, bevel=0.45)
    sbar(hp + V3((-0.04, -sgn * 0.0, -0.08)), V3((xrad - 0.02, sgn * 0.42, zbn + 0.18)), 0.012, black, sides=6)
    feat('head_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', hp + V3((0.052, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.9, 0.7], lumens=700, source='tungsten', tags=['light'])
    # mirrors on arms off the cab's front corners
    m0 = V3((xc1 + 0.004, sgn * (Wc / 2 - 0.06), 2.05)); m1 = V3((xc1 + 0.12, sgn * (Wc / 2 + 0.24), 2.05))
    sbar(m0, m1, 0.01, black, sides=6); panel(m1 + V3((0, 0, 0.0)), (0.02, 0.14, 0.2), chrome, bevel=0.3)
    feat('mirror_%s' % ('left' if sgn > 0 else 'right'), 'control', m1, tags=['mirrors'], does='wing mirror on its arm, set by hand')
  # bumper on brackets
  panel(V3((xn - 0.05, 0, R + 0.16)), (0.08, 1.95, 0.16), black, bevel=0.2)
  for sgn in (-1, 1): sbar(V3((xrf - 0.02, sgn * cw / 2, zc - 0.03)), V3((xn - 0.09, sgn * cw / 2, R + 0.16)), 0.025, black, sides=8)
  bar(V3((xrad + 0.18, 0, R + 0.24)), V3((xrad + 0.3, 0, R + 0.24)), 0.014, black, sides=6); bar(V3((xrad + 0.3, 0, R + 0.24)), V3((xrad + 0.3, 0, R + 0.06)), 0.014, black, sides=6)   # starting handle
  # cab interior: floor mat, dash with dials, bench seat, steering, levers
  panel(V3(((xc0 + xc1) / 2, 0, zcf + 0.004)), (xc1 - xc0 - 0.1, Wc - 0.12, 0.006), rubber, bevel=0.3)
  panel(V3((xc1 - tw - 0.035, 0, 1.5)), (0.06, Wc - 0.1, 0.26), paint, bevel=0.2)
  for k, y_ in enumerate((-0.58, -0.4, -0.22)): sbar(V3((xc1 - tw - 0.066, y_, 1.53)), V3((xc1 - tw - 0.07, y_, 1.53)), 0.05, dial, sides=20)
  xs = xc1 - 0.85; zct = zcf + F.get('seat_h', 0.42)
  panel(V3((xs, 0, zcf + 0.15)), (0.42, Wc - 0.3, 0.3), black, bevel=0.15)                               # seat box (tools under the cushion)
  panel(V3((xs, 0, zct - 0.06)), (0.5, Wc - 0.2, 0.12), leather, bevel=0.4)                               # cushion
  panel(V3((xs - 0.27, 0, zct + 0.3)), (0.1, Wc - 0.2, 0.56), leather, pitch=-0.18, bevel=0.4)           # backrest
  seats = {'drive': V3((xs + 0.02, -0.45, zct + 0.06)), 'sit': V3((xs + 0.02, 0.45, zct + 0.06))}
  sc0 = V3((xc1 - 0.12, -0.45, zcf + 0.12)); sc1 = V3((xs + 0.5, -0.45, zct + 0.4)); bar(sc0, sc1, 0.024, black, sides=10)
  rim = ring(V3((0, 0, 0)), 0.22, 0.016, black, seg=48, rseg=8)
  ax_ = (sc1 - sc0).normalized(); rim.matrix_world = Matrix.Translation(sc1) @ V3((0, 1, 0)).rotation_difference(ax_).to_matrix().to_4x4()
  for k in range(3):
    a = 2 * math.pi * k / 3; d_ = rim.matrix_world.to_3x3() @ V3((math.cos(a), 0, math.sin(a))); bar(sc1, sc1 + d_ * 0.21, 0.01, black, sides=6)
  feat('steering_wheel', 'control', sc1, reach_from='drive', does='steers the front wheels')
  feat('horn', 'sound', sc1 + ax_ * 0.03, cue='car_horn', reach_from='drive', does='horn button in the wheel hub')
  for xo, y_, nm_, ds in ((0.36, -0.12, 'gear_lever', 'four speeds and reverse'), (0.3, -0.75, 'hand_brake', 'locks the rear wheels')):
    a_ = V3((xs + xo, y_, zcf + 0.01)); b_ = a_ + V3((0.06, 0, 0.55)); bar(a_, b_, 0.015, black, sides=8); sbar(b_, b_ + V3((0, 0, 0.05)), 0.025, black, sides=10)
    feat(nm_, 'control', b_ + V3((0, 0, 0.03)), reach_from='drive', does=ds, tags=['brake'] if 'brake' in nm_ else [])
  feat('light_switch', 'control', V3((xc1 - tw - 0.07, -0.35, 1.47)), reach_from='drive', tags=['switch'], does='side and head lamps')
  for y_ in (-0.45, 0.45):   # wipers on the windscreen's top rail, outside
    sbar(V3((xc1 + 0.012, y_, 2.22)), V3((xc1 + 0.012, y_ + 0.15, 1.8)), 0.006, black, sides=6)
  feat('wipers', 'control', V3((xc1 - tw - 0.07, -0.62, 1.47)), reach_from='drive', tags=['wipers'], does='vacuum wipers, knob on the dash')
  cp_ = V3((xc1 - 0.18, 0.75, zcf + 0.6)); open_vessel(cp_, (0.1, 0.12, 0.16), black, wall=0.004)       # door-side pocket for a flask and papers
  feat('cup_holder', 'holder', cp_, r=0.05, depth=0.14, reach_from='sit', tags=['cup_holder'], does='holds a flask, the log book, gloves')
  if not F.get('tipper'):
    # flatbed: bearers on the rails (clear of the rear wheels), boards, fixed headboard and rear posts, drop sides, tailgate
    xh = xc0 - 0.12; xk = xb + 0.02; zd = F.get('deck_z', 1.04); Wb = F.get('bed_w', 2.2); ts = 0.04; hs = F.get('side_h', 0.5)
    for xq in [x_ for x_ in (xk + 0.12, xk + 0.55, xr - 0.62, xr + 0.62, (xr + 0.62 + xh - 0.12) / 2, xh - 0.12) if abs(x_ - xr) > R + 0.12]:
      panel(V3((xq, 0, (zrt + 0.001 + zd - 0.045) / 2)), (0.1, Wb - 0.04, zd - 0.045 - zrt - 0.001), wood, bevel=0.12)
    nb = 9; bwid = (Wb - 0.02) / nb
    for k in range(nb): panel(V3(((xk + xh) / 2, -Wb / 2 + 0.01 + (k + 0.5) * bwid, zd - 0.0225)), (xh - xk, bwid - 0.006, 0.043), wood, bevel=0.15)
    panel(V3((xh - 0.03, 0, zd + 0.31)), (0.06, Wb - 2 * ts - 0.006, 0.6), wood, bevel=0.1)                # headboard
    for sgn in (-1, 1): panel(V3((xk + ts + 0.003 + 0.04, sgn * (Wb / 2 - ts - 0.003 - 0.04), zd + hs / 2 + 0.002)), (0.08, 0.08, hs - 0.004), black, bevel=0.15)   # rear corner posts
    for sgn in (-1, 1):
      nm_ = 'drop_side_%s' % ('left' if sgn > 0 else 'right'); y0_ = sgn * (Wb / 2 - ts / 2)
      ob = [panel(V3(((xk + ts + 0.006 + xh - 0.006) / 2, y0_, zd + 0.004 + hs / 2)), (xh - xk - ts - 0.012, ts, hs - 0.008), wood, bevel=0.12)]
      for xq in (xk + 0.4, (xk + xh) / 2, xh - 0.4): ob.append(panel(V3((xq, sgn * (Wb / 2 + 0.006), zd + 0.004 + hs / 2)), (0.05, 0.012, hs - 0.04), black, bevel=0.2))   # iron straps outside
      mover(nm_, 0, kind='door', objs=ob, pivot=((xk + xh) / 2, sgn * (Wb / 2 + 0.012), zd - 0.03), axis=(1, 0, 0), open_deg=-sgn * 175.0)   # hinge under the deck edge, outside the straps: a hinge on the deck corner swung the straps into the board ends
      for xq in (xk + 0.3, (xk + xh) / 2, xh - 0.3): panel(V3((xq, sgn * (Wb / 2 + 0.001), zd - 0.03)), (0.05, 0.022, 0.02), black, bevel=0.2)   # hinge knuckles off the deck edge
      feat(nm_, 'openable', V3(((xk + xh) / 2, sgn * Wb / 2, zd + hs)), hinge=[1, 0, 0], node=nm_, does='drop side: unpin at both ends, lowers to hang straight down for side loading')
    tg = [panel(V3((xk + ts / 2, 0, zd + 0.004 + hs / 2)), (ts, Wb - 0.012, hs - 0.008), wood, bevel=0.12)]
    for y_ in (-0.6, 0.0, 0.6): tg.append(panel(V3((xk - 0.006, y_, zd + 0.004 + hs / 2)), (0.012, 0.05, hs - 0.04), black, bevel=0.2))
    for y_ in (-0.6, 0.6): panel(V3((xk + 0.001, y_, zd - 0.03)), (0.022, 0.05, 0.02), black, bevel=0.2)
    mover('tailgate', 0, kind='door', objs=tg, pivot=(xk - 0.012, 0, zd - 0.03), axis=(0, 1, 0), open_deg=-175.0)
    feat('tailgate', 'openable', V3((xk, 0.3, zd + hs)), hinge=[0, 1, 0], node='tailgate', does='lowers to hang below the deck; load from the back')
  else:   # tipper: a steel body on a subframe, tipped by a ram about hinges at its rear foot; open scow end with a low lip
    xh = xc0 - 0.12; xk = xb + 0.02; Wb = F.get('bed_w', 2.2); hs = F.get('side_h', 0.6); st = 0.008
    tsteel = _mat('tipper_steel', None, 'metal_plate', 3.0, target=tuple(F.get('body_paint', (0.12, 0.09, 0.03))), contrast=0.45, rough=0.55)
    zs0 = zrt + 0.001; zs1 = zs0 + 0.12
    for sgn in (-1, 1): panel(V3(((xk + xh) / 2, sgn * cw / 2, (zs0 + zs1) / 2)), (xh - xk, 0.08, zs1 - zs0), black, bevel=0.1)   # subframe on the rails
    for xq in (xk + 0.3, (xk + xh) / 2, xh - 0.3): panel(V3((xq, 0, zs1 - 0.04)), (0.08, cw - 0.08 - 0.004, 0.08), black, bevel=0.1)   # subframe cross members
    zd = zs1 + 0.003 + st
    bd = open_vessel(V3(((xk + xh) / 2, 0, zd + hs)), (xh - xk, Wb - 2 * st, hs), tsteel, wall=st)
    box_cut(bd, (xk - 0.05, -Wb, zd - st - 0.02), (xk + 0.002, Wb, zd + hs + 0.05)); log_uv(bd)   # open rear end
    body = [bd]
    for sgn in (-1, 1):
      for xq in (xk + 0.35, xk + 0.95, xh - 0.95, xh - 0.35): body.append(panel(V3((xq, sgn * (Wb / 2 + 0.015), zd + hs / 2)), (0.06, 0.03, hs - 0.02), tsteel, bevel=0.2))   # side ribs
      body.append(panel(V3(((xk + xh) / 2, sgn * (Wb / 2 + 0.02), zd + hs - 0.03)), (xh - xk - 0.02, 0.04, 0.06), tsteel, bevel=0.2))   # top rail
    body.append(panel(V3((xk + 0.002 + 0.006, 0, zd + 0.09)), (0.012, Wb - 2 * st - 0.002, 0.18), tsteel, bevel=0.2))   # low rear lip (scow end): the load slides out over it when tipped
    pv = V3((xk + 0.002, 0, zd - st))
    for sgn in (-1, 1): sbar(pv + V3((0, sgn * (cw / 2 - 0.06), 0)), pv + V3((0, sgn * (cw / 2 + 0.06), 0)), 0.022, steel, sides=12)   # hinge pins at the subframe ends
    mover('tipper_body', 0, kind='door', objs=body, pivot=tuple(pv), axis=(0, 1, 0), open_deg=-F.get('tip_deg', 50.0))
    feat('tipper_body', 'openable', V3(((xk + xh) / 2, Wb / 2 + 0.02, zd + hs - 0.03)), hinge=[0, 1, 0], node='tipper_body', does='tips back on its rear hinges, lifted by the ram, to dump the load')
    panel(V3((xh - 0.62, 0, (zs0 + zd - st - 0.003) / 2)), (0.22, 0.22, zd - st - 0.003 - zs0), black, bevel=0.2)   # ram housing, closed under the body front
    a_ = V3((xs + 0.3, 0.12, zcf + 0.01)); b_ = a_ + V3((0.06, 0, 0.5)); bar(a_, b_, 0.013, black, sides=8); sbar(b_, b_ + V3((0, 0, 0.04)), 0.022, black, sides=10)
    feat('tipping_lever', 'control', b_ + V3((0, 0, 0.03)), reach_from='drive', does='power take-off to the ram: up tips the body, down lowers it')
  for sgn in (-1, 1):   # mud flaps behind the rear wheels, tail lamps under the deck's rear corners
    panel(V3((xr - R - 0.16, sgn * (trr / 2 + 0.125), (R - 0.1 + zd - 0.055) / 2)), (0.01, 0.4, zd - 0.055 - R + 0.1), rubber, bevel=0.2)
    tp = V3((xk + 0.08, sgn * 0.9, zd - 0.16)); panel(tp, (0.05, 0.12, 0.08), red, bevel=0.4); sbar(tp + V3((0.03, 0, 0)), tp + V3((0.03, 0, 0.11)), 0.01, black, sides=6)
    feat('tail_lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', tp + V3((-0.026, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.05, 0.03], lumens=40, source='tungsten')
  # fuel tank on the right rail, tool box on the left, exhaust along the right
  sbar(V3((xc0 + 0.05, -(cw / 2 + 0.2), zc - 0.12)), V3((xc1 - 0.65, -(cw / 2 + 0.2), zc - 0.12)), 0.17, black, sides=24)
  sbar(V3((xc1 - 0.75, -(cw / 2 + 0.2), zc + 0.05)), V3((xc1 - 0.75, -(cw / 2 + 0.2), zc + 0.1)), 0.035, chrome, sides=12)
  feat('fuel_cap', 'openable', V3((xc1 - 0.75, -(cw / 2 + 0.2), zc + 0.1)), hinge=[0, 1, 0], does='petrol filler')
  tb = V3((xr + R + 0.45, cw / 2 + 0.22, zrt - 0.16)); panel(tb, (0.55, 0.3, 0.28), black, bevel=0.1); panel(tb + V3((0, 0, 0.15)), (0.57, 0.32, 0.02), black, bevel=0.2)
  feat('toolbox', 'openable', tb + V3((0, 0, 0.16)), hinge=[1, 0, 0], does='jack, wheel brace, chains, tyre levers')
  sbar(V3((xc1 - 0.2, -0.24, zc - 0.17)), V3((xk + 0.5, -0.24, zc - 0.17)), 0.03, black, sides=10)
  feat('bonnet', 'openable', V3((xc1 + Lb / 2, 0, zt)), hinge=[1, 0, 0], node='bonnet_left', does='each top half lifts 85 deg on the centre hinge to the engine')
  feat('starting_handle', 'control', V3((xrad + 0.3, 0, R + 0.06)), does='swings the engine over to start it')
  USE.append(('drive', seats['drive'].x, seats['drive'].y, seats['drive'].z)); USE.append(('sit', seats['sit'].x, seats['sit'].y, seats['sit'].z))
  USE.append(('door', xd0 + 0.4, -(Wc / 2 + 0.5), zrb)); USE.append(('door', xd0 + 0.4, Wc / 2 + 0.5, zrb))
  USE.append(('load', (xk + xh) / 2, 0, zd + 0.02)); USE.append(('load', xk - 0.6, 0, 0.02)); USE.append(('crank', xrad + 0.5, 0, 0.02))


# -------------------------------------------------------------------------------------------------------------- coach
def _lathe(c, ax, prof, mat, seg=24):
  """a turned part (a wheel's nave): profile [(d, r)] along the axis ax (unit), d from c; closed both ends"""
  a_ = ax.cross(V3((0, 0, 1))); a_ = a_.normalized() if a_.length > 1e-6 else V3((1, 0, 0)); b_ = ax.cross(a_)
  bm = bmesh.new(); rows = [[bm.verts.new(c + ax * d + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)] for d, r in prof]
  for i in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('nave'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('nave', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def _rod(p0, p1, a_, w0, d0, w1, d1, mat, seg=12, swell=0.06):
  """a shaved oval rod (a spoke): w across a_ (in the wheel's plane), d along the axle, tapering p0 -> p1"""
  t = (p1 - p0).normalized(); a_ = (a_ - t * a_.dot(t)).normalized(); b_ = t.cross(a_); bm = bmesh.new(); rows = []
  for f, sw in ((0.0, 0.0), (0.18, swell), (0.55, swell * 0.4), (1.0, 0.0)):
    p = p0.lerp(p1, f); w = (w0 + (w1 - w0) * f) * (1 + sw); d = (d0 + (d1 - d0) * f) * (1 + sw)
    rows.append([bm.verts.new(p + a_ * math.cos(2 * math.pi * k / seg) * w / 2 + b_ * math.sin(2 * math.pi * k / seg) * d / 2) for k in range(seg)])
  for i in range(len(rows) - 1):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k]))
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('spoke'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('spoke', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def _hoop(c, ax, r0, r1, y0, y1, mat, seg=96, a0=0.0, a1=None, bev=0.004):
  """a band of rectangular section round the axis ax (unit) through c: radius r0..r1, from y0 to y1 along ax, swept from
  angle a0 to a1 (None = closed ring). A felloe segment, an iron tyre, a nave band. Edges broken by bev."""
  a_ = ax.cross(V3((0, 0, 1))); a_ = a_.normalized() if a_.length > 1e-6 else V3((1, 0, 0)); b_ = ax.cross(a_)
  sec = [(r0 + bev, y0), (r1 - bev, y0), (r1, y0 + bev), (r1, y1 - bev), (r1 - bev, y1), (r0 + bev, y1), (r0, y1 - bev), (r0, y0 + bev)]
  closed = a1 is None; n = seg if closed else max(3, int(seg * abs(a1 - a0) / (2 * math.pi)) + 1)
  bm = bmesh.new(); rows = []
  for i in range(n if closed else n + 1):
    a = a0 + (2 * math.pi if closed else (a1 - a0)) * i / n; d_ = a_ * math.cos(a) + b_ * math.sin(a)
    rows.append([bm.verts.new(c + d_ * r + ax * y) for r, y in sec])
  m = len(sec)
  for i in range(n if closed else n):
    j = (i + 1) % len(rows)
    for k in range(m): bm.faces.new((rows[i][k], rows[i][(k + 1) % m], rows[j][(k + 1) % m], rows[j][k]))
  if not closed: bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1])
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('hoop'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('hoop', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def _loop_tube(pts, r, mat, seg=8, sub=4):
  """a closed true moulding or a painted line along a closed polyline (Catmull-Rom, cyclic, no caps, no twist)"""
  P = [V3(p_) for p_ in pts]; n = len(P); Q = []
  for i in range(n):
    p0, p1, p2, p3 = P[(i - 1) % n], P[i], P[(i + 1) % n], P[(i + 2) % n]
    for k in range(sub):
      t = k / sub; t2, t3 = t * t, t * t * t
      Q.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
  N = len(Q); T = [(Q[(i + 1) % N] - Q[(i - 1) % N]).normalized() for i in range(N)]
  nrm = (Q[N // 3] - Q[0]).cross(Q[2 * N // 3] - Q[0]); nrm = nrm.normalized() if nrm.length > 1e-9 else V3((0, 0, 1))
  bm = bmesh.new(); rows = []
  for i, p in enumerate(Q):
    a_ = nrm.cross(T[i]).normalized(); b_ = T[i].cross(a_)   # in-plane normal and the loop's own normal: closes without twist
    rows.append([bm.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  for i in range(N):
    j = (i + 1) % N
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[j][(k + 1) % seg], rows[j][k]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('moulding'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('moulding', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def _rrect(x0, z0, x1, z1, rc, n=4):
  """a rounded rectangle's outline in a unit-free (s, t) plane, corners of radius rc"""
  pts = []
  for cx, cz, a0 in ((x1 - rc, z0 + rc, -90), (x1 - rc, z1 - rc, 0), (x0 + rc, z1 - rc, 90), (x0 + rc, z0 + rc, 180)):
    for k in range(n + 1): a = math.radians(a0 + 90 * k / n); pts.append((cx + rc * math.cos(a), cz + rc * math.sin(a)))
  return pts


def coach_wheel(c, R, n, sgn, paint, iron, black, brass, lining, k=1.0):
  """a road coach's wooden wheel, axle along y, sgn = which way is outboard (15 Dec, b2 coach rethink): a turned nave with
  iron bands front and back and a brass axle cap; n shaved spokes of oval section (deeper along the axle than across the
  wheel), driven into the nave in two staggered rows and dished outward to the felloe; the felloe sawn in n/2 segments,
  two spokes to each, with their joints between spokes; a flat iron tyre shrunk on over it; a fine gold line round the
  felloe face. Road coaches ran 12 spokes in the fore wheels and 14 in the hind (the counts are the caller's)."""
  ax = V3((0, sgn, 0)); tt = 0.016 * k; fd = 0.066 * k; fw = 0.056 * k; dish = 0.034 * k
  rf1 = R - tt + 0.005; rf0 = R - tt - fd   # felloe outer runs 5 mm into the tyre (no coincident faces)
  prof = [(-0.165, 0.060), (-0.150, 0.077), (-0.095, 0.092), (-0.035, 0.104), (0.025, 0.104), (0.070, 0.094), (0.110, 0.080), (0.122, 0.074)]
  _lathe(c, ax, [(d * k, r * k) for d, r in prof], paint, seg=28)
  _hoop(c, ax, 0.074 * k, 0.088 * k, -0.162 * k, -0.136 * k, iron, seg=40, bev=0.002)          # back band
  _hoop(c, ax, 0.077 * k, 0.093 * k, 0.090 * k, 0.118 * k, iron, seg=40, bev=0.002)            # front band
  sbar(c + ax * (0.110 * k), c + ax * (0.150 * k), 0.058 * k, brass, sides=28)                  # axle cap: a short brass drum
  sbar(c + ax * (0.150 * k), c + ax * (0.166 * k), 0.040 * k, brass, sides=24)                  # its nut face
  for i in range(n):
    a = 2 * math.pi * (i + 0.5) / n; d_ = V3((math.cos(a), 0, math.sin(a))); tg = V3((-math.sin(a), 0, math.cos(a)))
    st_ = (0.026 if i % 2 else -0.026) * k   # staggered mortises: alternate spokes enter the nave ahead of and behind the line
    _rod(c + d_ * (0.080 * k) + ax * st_, c + d_ * (rf0 + 0.022 * k) + ax * dish, tg, 0.038 * k, 0.052 * k, 0.028 * k, 0.040 * k, paint, seg=10)
  m = n // 2; gap = 0.004 / R
  for j in range(m):   # felloes: one per pair of spokes, joints midway between pairs
    a0 = 2 * math.pi * j / m + gap; a1 = 2 * math.pi * (j + 1) / m - gap
    _hoop(c + ax * dish, ax, rf0, rf1, -fw / 2, fw / 2, paint, seg=72, a0=a0, a1=a1, bev=0.006 * k)
  _hoop(c + ax * dish, ax, R - tt, R, -fw / 2 + 0.004, fw / 2 - 0.004, iron, seg=110, bev=0.003)   # iron tyre, a little narrower than the felloe (no coincident side faces)
  ring(c + ax * (dish + fw / 2 + 0.0004), (rf0 + rf1) / 2 - 0.004, 0.0028, lining, seg=96, rseg=6)  # gold line on the felloe face


def _tufted(c, w, h, t, mat, dirn, pitch=0.0, pitch_u=0.075, rows=3):
  """15 Dec (b3 coach form): a deep-buttoned squab: a cushion w wide (along y) by h tall, t thick, its face toward +dirn x
  pulled in at buttons set on a diamond lattice (rows of buttons, every other row offset half a pitch) so the leather
  puffs into diamonds between them; the back is flat. Returns the cushion and the button centres (world)."""
  nu, nv = max(8, int(w / 0.025)), max(6, int(h / 0.025)); bm = bmesh.new(); B = []
  pv_ = h / (rows + 1)
  for r_ in range(rows):
    off_ = 0.5 * pitch_u if r_ % 2 else 0.0; zb_ = -h / 2 + pv_ * (r_ + 1); k0_ = int(-w / 2 / pitch_u) - 1
    for k_ in range(k0_, -k0_ + 2):
      yb_ = k_ * pitch_u + off_
      if abs(yb_) < w / 2 - 0.05: B.append((yb_, zb_))
  def puff(y_, z_):
    d_ = min([math.hypot(y_ - a_, z_ - b_) for a_, b_ in B] + [9.0]); e_ = min(w / 2 - abs(y_), h / 2 - abs(z_))
    return min(1.0, d_ / 0.045) ** 0.7 * min(1.0, max(0.0, e_) / 0.03) ** 0.5
  F_ = [[bm.verts.new((t * (0.45 + 0.55 * puff(-w / 2 + w * i / nu, -h / 2 + h * j / nv)), -w / 2 + w * i / nu, -h / 2 + h * j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
  K_ = [[bm.verts.new((0.0, -w / 2 + w * i / nu, -h / 2 + h * j / nv)) for j in range(nv + 1)] for i in range(nu + 1)]
  for i in range(nu):
    for j in range(nv): bm.faces.new((F_[i][j], F_[i + 1][j], F_[i + 1][j + 1], F_[i][j + 1])); bm.faces.new((K_[i][j], K_[i][j + 1], K_[i + 1][j + 1], K_[i + 1][j]))
  for i in range(nu): bm.faces.new((F_[i][0], K_[i][0], K_[i + 1][0], F_[i + 1][0])); bm.faces.new((F_[i][nv], F_[i + 1][nv], K_[i + 1][nv], K_[i][nv]))
  for j in range(nv): bm.faces.new((F_[0][j], F_[0][j + 1], K_[0][j + 1], K_[0][j])); bm.faces.new((F_[nu][j], K_[nu][j], K_[nu][j + 1], F_[nu][j + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  Mx_ = mathutils.Matrix.Translation(c) @ mathutils.Matrix.Rotation(pitch, 4, 'Y') @ (mathutils.Matrix.Scale(-1, 4, V3((1, 0, 0))) if dirn < 0 else mathutils.Matrix())
  bm.transform(Mx_); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('squab'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('squab', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); finish(o, mat)
  return o, [Mx_ @ V3((t * 0.45 + 0.002, a_, b_)) for a_, b_ in B]


def _curtain(x0, x1, z0, z1, y, mat, folds=5, depth=0.018, waist=0.55, side=-1):
  """15 Dec (b3 coach form): a gathered window curtain hung inside the glass at y, x0..x1 wide at the top, drawn to one
  side and tied: the folds (a sine across the width, along y) bunch toward the tie at mid height (waist = width there).
  A thin double-faced sheet with real thickness."""
  nx_, nz_ = folds * 6, 14; bm = bmesh.new(); R_ = []
  for j in range(nz_ + 1):
    t_ = j / nz_; z_ = z0 + (z1 - z0) * t_; g_ = 1 - (1 - waist) * math.exp(-((t_ - 0.45) / 0.22) ** 2)   # drawn in at the tie
    xa_, xb_ = (x0, x0 + (x1 - x0) * g_) if side < 0 else (x1 - (x1 - x0) * g_, x1)
    row_ = []
    for i in range(nx_ + 1):
      u_ = i / nx_; x_ = xa_ + (xb_ - xa_) * u_; d_ = depth * (0.6 + 0.4 * (1 - g_) / max(1e-6, 1 - waist)) * math.sin(u_ * folds * 2 * math.pi)
      row_.append((x_, y + d_, z_))
    R_.append(row_)
  th_ = 0.003; A_ = [[bm.verts.new((x_, y_ - th_, z_)) for (x_, y_, z_) in r_] for r_ in R_]; Bv_ = [[bm.verts.new((x_, y_ + th_, z_)) for (x_, y_, z_) in r_] for r_ in R_]
  for j in range(nz_):
    for i in range(nx_): bm.faces.new((A_[j][i], A_[j][i + 1], A_[j + 1][i + 1], A_[j + 1][i])); bm.faces.new((Bv_[j][i], Bv_[j + 1][i], Bv_[j + 1][i + 1], Bv_[j][i + 1]))
    bm.faces.new((A_[j][0], A_[j + 1][0], Bv_[j + 1][0], Bv_[j][0])); bm.faces.new((A_[j][nx_], Bv_[j][nx_], Bv_[j + 1][nx_], A_[j + 1][nx_]))
  for i in range(nx_): bm.faces.new((A_[0][i], Bv_[0][i], Bv_[0][i + 1], A_[0][i + 1])); bm.faces.new((A_[nz_][i], A_[nz_][i + 1], Bv_[nz_][i + 1], Bv_[nz_][i]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('curtain'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('curtain', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def coach():
  """era IV closed road coach (original design), drawn by a pair: a panelled cabin hung between large rear wheels, a
  door each side between two facing benches, a driver's box over the front boot, a hinged rear boot, a roof rail. The
  front axle, its bolster, the lower turntable ring and the pole turn together on a centre pin under the upper ring
  (a fifth wheel), so the front wheels steer by the pole; the axles are carried rigid (bump not modelled).
  15 Dec (b2 coach rethink, the old body read as a toy box): the lower body turns under at both ends as well as at the
  sides and belly, so the side elevation is a rounded tub under a straight waist; corner pillars and a roof cornice are
  beaded; window frames are beaded; the lower panels and the door are lined in gold; the front boot hangs low on the
  perch with shaped (ogee) sides and a rounded front; the rear boot is a hollow shaped box; real coach wheels."""
  Rr = F.get('wheel_r', 0.72); Rf = F.get('wheel_r_front', 0.52); trr = F.get('track_m', 1.6); trf = F.get('track_front_m', 1.5)
  xr = F.get('rear_axle_x', -1.9); xf = F.get('front_axle_x', 1.1)
  paint = _mat('coach_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.11, 0.02, 0.025))), contrast=0.0, rough=0.25, smooth=True, spec=1.0)   # coach-painted and varnished panels
  gear = _mat('undercarriage', None, 'rough_wood', 1.0, target=tuple(F.get('gear_paint', (0.16, 0.1, 0.02))), contrast=0.3, rough=0.4)   # painted wheels and carriage
  wpaint = _mat('wheel_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('gear_paint', (0.16, 0.1, 0.02))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)   # wheels coach-painted and varnished like the body
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  iron = _mat('tyre_iron', None, 'metal_plate', 3.0, metal=1.0, target=(0.2, 0.2, 0.2), contrast=0.4, rough=0.55)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.26, 0.17, 0.07), contrast=0.6)
  leather = _mat('seat_leather', None, 'brown_leather', 3.0, target=(0.06, 0.035, 0.02), contrast=0.6, rough=0.55)
  cloth = _mat('seat_cloth', None, 'rough_linen', 1.5, target=(0.08, 0.06, 0.04), contrast=0.8)
  wood = _mat('varnished_wood', None, 'rough_wood', 1.0, target=(0.1, 0.055, 0.028), contrast=0.6, rough=0.4)
  glass = clear_glass('coach_glass', (0.62, 0.64, 0.6))
  lining = _mat('coach_lining', None, 'rusty_painted_metal', 1.5, target=(0.42, 0.29, 0.07), contrast=0.0, rough=0.3, smooth=True, spec=1.0)   # gold lining on the waist beading (real coaches: lined panels)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.45), contrast=0.05, rough=0.1, smooth=True)
  real_w = F.get('coach_wheels', False)
  # 15 Dec (b3 coach form): each spec key on = the new part, off/absent = the old build
  lamps2_, steps2_, springs2_, brakes_, lined_, button_, curt_ = (bool(F.get(k_, False)) for k_ in ('glass_lamps', 'forged_steps', 'leaf_springs', 'brake_gear', 'lined_interior', 'buttoned_squabs', 'curtains'))
  if lined_: lining_in = _mat('coach_lining_cloth', None, 'rough_linen', 1.5, target=tuple(F.get('lining_cloth', (0.3, 0.23, 0.15))), contrast=0.6, rough=0.85)   # buff wool cloth inside, as most closed coaches were trimmed
  if curt_: ctn_ = _mat('coach_curtain', None, 'rough_linen', 1.5, target=tuple(F.get('curtain_col', (0.2, 0.045, 0.04))), contrast=0.5, rough=0.8)
  if lamps2_: refl_ = _mat('lamp_reflector', None, 'metal_plate', 3.0, metal=1.0, target=(0.78, 0.77, 0.74), contrast=0.05, rough=0.08, smooth=True); wax_ = _mat('candle_wax', None, 'rough_linen', 1.0, target=(0.72, 0.68, 0.58), contrast=0.1, rough=0.6); lglass_ = clear_glass('lamp_glass', (0.9, 0.88, 0.8))
  # wheels; the front pair steers about the turntable's centre pin
  piv = V3((xf, 0, Rf)); carried = []
  for sgn in (-1, 1):
    n0_ = len(parts)
    if real_w: coach_wheel(V3((xr, sgn * trr / 2, Rr)), Rr, int(F.get('spokes_rear', 14)), sgn, wpaint, iron, black, brass, lining, k=1.0)
    else: wood_wheel(V3((xr, sgn * trr / 2, Rr)), Rr, gear, iron, black, n=14, tyre_r=0.03)
    mover('wheel_rear_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
  sbar(V3((xr, -trr / 2, Rr)), V3((xr, trr / 2, Rr)), 0.035, black, sides=10)                                 # rear axle
  # front gear (turns as one): axle, bolster, lower ring, pole, splinter bar
  n1_ = len(parts)
  sbar(V3((xf, -trf / 2, Rf)), V3((xf, trf / 2, Rf)), 0.035, black, sides=10)
  panel(V3((xf, 0, Rf + 0.08)), (0.12, 1.0, 0.09), gear, bevel=0.15)                                          # front bolster on the axle
  sbar(V3((xf, 0, Rf + 0.125)), V3((xf, 0, Rf + 0.142)), 0.36, black, sides=48)   # lower turntable ring (a plate)
  pt0 = V3((xf + 0.1, 0, Rf + 0.06)); pt1 = V3((xf + 2.75, 0, 0.042))
  sbar(pt0, pt1, 0.042, gear, sides=12)                                                                       # draught pole, its tip on the ground when parked
  for sgn in (-1, 1): sbar(V3((xf + 0.05, sgn * 0.45, Rf + 0.04)), pt0 + (pt1 - pt0) * 0.3, 0.02, black, sides=6)   # pole hounds back to the axle
  sbar(V3((xf + 0.4, -0.62, Rf + 0.02)), V3((xf + 0.4, 0.62, Rf + 0.02)), 0.03, gear, sides=10)               # splinter bar
  for sgn in (-1, 1): sbar(V3((xf + 0.4, sgn * 0.6, Rf + 0.02)), V3((xf + 0.47, sgn * 0.6, Rf + 0.02)), 0.012, black, sides=6)   # trace hooks
  carried = parts[n1_:]
  for sgn in (-1, 1):
    n0_ = len(parts)
    if real_w: coach_wheel(V3((xf, sgn * trf / 2, Rf)), Rf, int(F.get('spokes_front', 12)), sgn, wpaint, iron, black, brass, lining, k=0.85)
    else: wood_wheel(V3((xf, sgn * trf / 2, Rf)), Rf, gear, iron, black, n=12, tyre_r=0.028)
    mover('wheel_front_%s' % ('left' if sgn > 0 else 'right'), n0_, steer=(0, 0, 1), steer_pivot=tuple(piv), suspended=False, carries=carried if sgn > 0 else None)
  # fixed carriage: upper ring and bolster on the pin, perch back under the body, rear bed on the hind axle
  zu = Rf + 0.146; sbar(V3((xf, 0, zu)), V3((xf, 0, zu + 0.016)), 0.36, black, sides=48)
  panel(V3((xf, 0, zu + 0.016 + 0.045)), (0.12, 0.9, 0.09), gear, bevel=0.15)
  zp = zu + 0.106; panel(V3(((xf + 0.06 - 0.2) / 2, 0, zp + 0.04)), (xf + 0.06 + 0.2, 0.12, 0.08), gear, bevel=0.15)   # perch
  if F.get('end_tuck_rear'): panel(V3((xr + 0.2, 0, Rr + 0.08)), (0.6, 1.1, 0.08), gear, bevel=0.15)          # hind bed on the rear axle, long enough for springs under the turned-under body
  else: panel(V3((xr + 0.1, 0, Rr + 0.08)), (0.4, 1.1, 0.08), gear, bevel=0.15)                               # hind bed on the rear axle
  # cabin: a curved, panelled body (not a box): the sides swell out to the waist rail and tuck in under it, the
  # underside sweeps up at both ends (the coach's belly), the lower ends turn under, the roof is arched across; one
  # shell, doors cut each side
  Wc = F.get('cab_w', 1.4); xc0, xc1 = F.get('cab_x', [-1.85, 0.0]); zcf = F.get('cab_floor_z', 1.05); zr = F.get('cab_roof_z', 2.5); tw = 0.03
  zw_ = F.get('waist_z', 1.62); crown = F.get('roof_crown', 0.07); tuck = F.get('cab_tuck', 0.13); lean = 0.05; sw_ = F.get('belly_sweep', 0.16); su_ = F.get('belly_start', 0.45)
  etr_ = F.get('end_tuck_rear', 0.0); etf_ = F.get('end_tuck_front', 0.0); zle_ = zcf - tw + sw_
  def zbo(x):   # outer underside: flat over the middle, sweeping up at the ends
    u = abs(2 * (x - xc0) / (xc1 - xc0) - 1); return zcf - tw + sw_ * max(0.0, (u - su_) / (1 - su_)) ** 2
  def wo(z, zb):   # outer half-width at height z
    if z <= zw_: return Wc / 2 - tuck * ((zw_ - z) / max(0.05, zw_ - zb)) ** 1.6
    return Wc / 2 - lean * (z - zw_) / (zr - zw_)
  def ein(z, et):   # 15 Dec: the lower ends turn under in side elevation: none from the waist up, full at the swept-up bottom corner
    return 0.0 if z >= zw_ else et * min(1.0, (zw_ - z) / (zw_ - zle_)) ** 1.7
  def section(u, inset):
    a0, a1 = (xc0, xc1) if inset == 0 else (xc0 + inset, xc1 - inset); x = a0 + (a1 - a0) * u
    zb = zbo(x) if inset == 0 else max(zcf + inset - tw, zbo(x) + inset); ztop_ = zr - inset
    def w(z): return wo(z, zbo(x)) - inset
    zs = [zb + (ztop_ - zb) * (k / 13.0) for k in range(14)]
    rs = [(w(z), z) for z in zs]; wt = rs[-1][0]
    roof = [(wt * (1 - 2 * j / 10.0), ztop_ + crown * (1 - (1 - 2 * j / 10.0) ** 2)) for j in range(1, 10)]
    ls_ = [(-y_, z_) for (y_, z_) in rs[::-1]]; wb = rs[0][0]
    bot = [(-wb * (1 - 2 * j / 6.0), zb) for j in range(1, 6)]
    return [(a0 + ein(z_, etr_) + (a1 - ein(z_, etf_) - a0 - ein(z_, etr_)) * u, y_, z_) for (y_, z_) in rs + roof + ls_ + bot]
  nxs = 26
  outer = [section(k / (nxs - 1), 0.0) for k in range(nxs)]
  cab = _loft(outer, paint, 'cabin')
  inner = [section(k / (nxs - 1), tw) for k in range(nxs)]
  ib = _loft(inner, paint, 'cabin_inner'); parts.remove(ib)
  ibx = _loft([section(k / (nxs - 1), tw + 0.005) for k in range(nxs)], paint, 'cabin_fit'); parts.remove(ibx)   # kept: the interior is cut to fit 5 mm inside the skin
  md = cab.modifiers.new('hollow', 'BOOLEAN'); md.object = ib; md.operation = 'DIFFERENCE'; md.solver = 'EXACT'
  bpy.context.view_layer.objects.active = cab; bpy.ops.object.modifier_apply(modifier='hollow'); bpy.data.objects.remove(ib, do_unlink=True)
  dg = bpy.context.evaluated_depsgraph_get(); skin = _LB.FromObject(cab, dg)   # the whole skin, before any hole: mouldings and lines are laid on it
  def on_skin(x, z, sgn, off):   # the side skin at (x, z), moved out along its normal by off
    h = skin.ray_cast(V3((x, sgn * 2.0, z)), V3((0, -sgn, 0)), 3.0)
    if h[0] is None: return None
    n_ = h[1] if h[1].y * sgn > 0 else -h[1]; return h[0] + n_ * off
  def under(x, y, objs_bv):   # lowest underside among BVHs at (x, y), seen from below
    zs_ = [h[0].z for h in (bv.ray_cast(V3((x, y, 0.05)), V3((0, 0, 1)), 4.0) for bv in objs_bv) if h[0] is not None]
    return min(zs_) if zs_ else None
  def x_end(z, front):   # the cabin's outer end at height z (side elevation)
    return xc1 - ein(z, etf_) if front else xc0 + ein(z, etr_)
  xd0, xd1 = F.get('door_x', [-1.1, -0.55]); zd0, zd1 = zcf + 0.06, zr - 0.18
  holes = [((xc0 - 0.08, -0.35, 1.85), (xc0 + 0.08, 0.35, 2.2))]                                              # back light
  for sgn in (-1, 1):
    y0_, y1_ = (Wc / 2 - 0.12, Wc / 2 + 0.05) if sgn > 0 else (-Wc / 2 - 0.05, -Wc / 2 + 0.12)
    holes += [((xd0 + 0.07, y0_, 1.75), (xd1 - 0.07, y1_, zd1 - 0.07)),                                      # door glass
              ((xc0 + 0.15, y0_, 1.75), (xd0 - 0.12, y1_, 2.2)),                                              # quarter lights
              ((xd1 + 0.12, y0_, 1.75), (xc1 - 0.12, y1_, 2.2))]
  boxes_cut(cab, holes); log_uv(cab); finish(cab, paint)
  if lined_:   # 15 Dec (b3 coach form): the inside of the shell (every face a wall's thickness in from the outer skin) is trimmed
    # in cloth, so the room reads lined through the glass; the doors are cut from this shell after, so they carry it too
    cab.data.materials.append(M[lining_in] if lining_in in M else lining_in); li_ = len(cab.data.materials) - 1; Mw_ = cab.matrix_world
    for f_ in cab.data.polygons:
      c_ = Mw_ @ f_.center; h_ = skin.find_nearest(c_)
      if h_[0] is not None and h_[3] > tw * 0.6: f_.material_index = li_
  def wmid(z): return wo(z, zbo((xd0 + xd1) / 2)) - tw / 2
  panel(V3((xc0 + tw / 2, 0, 2.025)), (0.006, 0.696, 0.346), glass, bevel=0.05)
  if curt_: sbar(V3((xc0 + tw + 0.05, -0.34, 2.185)), V3((xc0 + tw + 0.05, 0.34, 2.185)), 0.017, ctn_, sides=12)   # back light blind, rolled up
  for (lo, hi) in holes[1:]:
    if lo[0] > xd0 and hi[0] < xd1: continue
    sg_ = 1 if lo[1] > 0 else -1; panel(V3(((lo[0] + hi[0]) / 2, sg_ * wmid((lo[2] + hi[2]) / 2), (lo[2] + hi[2]) / 2)), (hi[0] - lo[0] - 0.004, 0.006, hi[2] - lo[2] - 0.004), glass, bevel=0.05)
    if curt_:   # 15 Dec (b3 coach form): inside each fixed light a rolled-up blind under the top rail and a gathered curtain drawn
      # back toward the door and tied, so the glass shows a furnished room, not a painted pane
      yc_ = sg_ * (wmid((lo[2] + hi[2]) / 2) - 0.062); w_ = hi[0] - lo[0]
      sbar(V3((lo[0] + 0.01, yc_, hi[2] - 0.012)), V3((hi[0] - 0.01, yc_, hi[2] - 0.012)), 0.017, ctn_, sides=12)
      dr_ = 1 if hi[0] <= xd0 else -1
      _curtain(hi[0] - 0.32 * w_ if dr_ > 0 else lo[0], hi[0] if dr_ > 0 else lo[0] + 0.32 * w_, lo[2] - 0.02, hi[2] - 0.035, yc_ + sg_ * 0.004, ctn_, folds=4, side=dr_)
  # waist moulding (gold-lined beading) round the body, broken at the door shut lines; the doors carry their own piece
  ym_ = wo(zw_, zcf) + 0.008
  for sgn in (-1, 1):
    for a_, b_ in ((xc0 + 0.03, xd0 - 0.006), (xd1 + 0.045, xc1 - 0.03)): sbar(V3((a_, sgn * ym_, zw_)), V3((b_, sgn * ym_, zw_)), 0.012, lining, sides=8)
  for x_ in (xc0 - 0.008, xc1 + 0.008): sbar(V3((x_, -(ym_ - 0.03), zw_)), V3((x_, ym_ - 0.03, zw_)), 0.012, lining, sides=8)
  loops_ = F.get('panel_loops', False)
  if F.get('panel_lining', False) and not loops_:   # 14 Dec: fine gold line following the belly sweep on the lower panels (real coaches are lined)
    zl_ = float(F.get('lining_h', 0.06))
    for sgn in (-1, 1):
      pl_ = []
      for k_ in range(41):
        x_ = xc0 + 0.06 + (xc1 - xc0 - 0.12) * k_ / 40; z_ = zbo(x_) + zl_
        pl_.append(V3((x_, sgn * (wo(z_, zbo(x_)) + 0.0025), z_)))
      tube(pl_, 0.0035, lining, taper=0.0, seg=6, wide=1.0, tall=1.0)
  def skin_loop(st, sgn, off, r, mat, mapf):   # a closed line on the side skin: st = [(s, t)] mapped to (x, z) by mapf
    pts = [on_skin(*mapf(s_, t_), sgn, off) for s_, t_ in st]; pts = [p_ for p_ in pts if p_ is not None]
    return _loop_tube(pts, r, mat, seg=6 if r < 0.006 else 10, sub=3) if len(pts) > 8 else None
  def zbot(x):   # the cabin's outer bottom at x (centre line)
    z_ = under(x, 0.0, [skin]); return z_ if z_ is not None else zbo(x)
  def quarter(front, ins):   # a lower quarter panel inset by ins, as (s, t) -> (x, z): end curve to the door post, belly to waist
    def f(s_, t_):
      z_ = zw_ - 0.08
      for _ in range(3):
        xa_ = x_end(z_, front) + (-ins if front else ins); xb_ = (xd1 + 0.10) if front else (xd0 - 0.085)
        x_ = xa_ + (xb_ - xa_) * s_; zb_ = zbot(x_) + ins; z_ = zb_ + (zw_ - 0.075 - zb_) * t_
      return (x_, z_)
    return f
  mould_ = []   # door-side pieces, per door: (gold panel line, window frame)
  if loops_:
    rr_ = _rrect(0, 0, 1, 1, 0.12, n=3)
    for sgn in (-1, 1):
      for front in (False, True): skin_loop(rr_, sgn, 0.0015, 0.0035, lining, quarter(front, 0.065))   # gold lines on the lower quarters
      for (lo, hi) in holes[1:]:   # beaded window frames (fixed lights): bead centred on the opening's edge
        sg_ = 1 if lo[1] > 0 else -1
        if sg_ != sgn or (lo[0] > xd0 and hi[0] < xd1): continue
        skin_loop(_rrect(lo[0], lo[2], hi[0], hi[2], 0.035, n=3), sgn, 0.003, 0.011, paint, lambda s_, t_: (s_, t_))
      hl_ = holes[1 if sgn < 0 else 4]
      dl_ = skin_loop(_rrect(xd0 + 0.065, zd0 + 0.07, xd1 - 0.065, zw_ - 0.12, 0.04, n=3), sgn, 0.0015, 0.0035, lining, lambda s_, t_: (s_, t_))
      df_ = skin_loop(_rrect(hl_[0][0], hl_[0][2], hl_[1][0], hl_[1][2], 0.035, n=3), sgn, 0.003, 0.011, paint, lambda s_, t_: (s_, t_))
      mould_.append([o_ for o_ in (dl_, df_) if o_ is not None])
    for front in (False, True):   # corner pillar beads where the sides meet the ends, following the turned-under end
      ring_ = outer[-1 if front else 0]
      for sgn in (-1, 1):
        cp_ = [V3(p_) for p_ in ring_[:14]]
        if sgn < 0: cp_ = [V3((p_.x, -p_.y, p_.z)) for p_ in cp_]
        cp_ = cp_[1:] + [cp_[-1] + V3((0, 0, 0.012))]
        stube(cp_, 0.017, paint, seg=10, sub=3)
    zc_ = zr - 0.004; yc_ = wo(zr, zcf) + 0.008; rc_ = 0.07   # roof cornice: a bead round the roof edge, standing proud of sides and ends
    cn_ = [V3((sx_, sz_, zc_)) for sx_, sz_ in _rrect(xc0 - 0.008, -yc_, xc1 + 0.008, yc_, rc_, n=4)]
    _loop_tube(cn_, 0.022, paint, seg=12, sub=3)
  for sgn in (-1, 1):
    nm_ = 'door_%s' % ('left' if sgn > 0 else 'right')
    di_ = max(0.2, tuck + 0.1)   # 14 Dec: the door box reaches past the tucked bottom skin (else a strip of it stayed on the body inside the door)
    lo_d, hi_d = (xd0, Wc / 2 - di_ if sgn > 0 else -Wc / 2 - 0.02, zd0), (xd1, Wc / 2 + 0.02 if sgn > 0 else -Wc / 2 + di_, zd1)
    hx_, hy_ = xd1 + 0.003, sgn * wo(1.6, zcf); Ld_ = hx_ - xd0
    if F.get('arc_shut', False):   # 14 Dec: with the lower panel tucked under, the door's trailing edge swings back into the
      # pillar behind it (by sqrt(L^2 + t^2) - L, 3.5 cm at a 20 cm tuck). Real doors: the shut face is an arc about the
      # hinge. The pillar keeps the sliver outside the arc; the door keeps what lies inside it.
      sl_ = cab.copy(); sl_.data = cab.data.copy(); bpy.context.collection.objects.link(sl_)
      box_cut(sl_, [a - 0.003 for a in lo_d], [b + 0.003 for b in hi_d], 'INTERSECT')
      bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Ld_ + 0.003, depth=4.0, location=(hx_, hy_, 1.5)); _cut(sl_, bpy.context.object)
    d_ = cut_panel(cab, nm_, lo_d, hi_d)
    if F.get('arc_shut', False):
      bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Ld_ - 0.003, depth=4.0, location=(hx_, hy_, 1.5)); _cut(d_, bpy.context.object, 'INTERSECT')
      sl_.name = 'pillar_%s' % nm_; parts.append(sl_)   # own part: joined into the cabin, the touching shells broke the next EXACT boolean (left door came out empty)
    hl = holes[1 if sgn < 0 else 4]
    gp_ = panel(V3(((hl[0][0] + hl[1][0]) / 2, sgn * wmid((hl[0][2] + hl[1][2]) / 2), (hl[0][2] + hl[1][2]) / 2)), (hl[1][0] - hl[0][0] - 0.004, 0.006, hl[1][2] - hl[0][2] - 0.004), glass, bevel=0.05)
    yh_ = wo(1.55, zcf)
    hd_ = sbar(V3((xd0 + 0.08, sgn * (yh_ + 0.03), 1.55)), V3((xd0 + 0.17, sgn * (yh_ + 0.03), 1.55)), 0.011, brass, sides=8)
    st_ = [sbar(V3((xd0 + x_, sgn * (yh_ - 0.004), 1.55)), V3((xd0 + x_, sgn * (yh_ + 0.03), 1.55)), 0.007, brass, sides=6) for x_ in (0.09, 0.16)]
    dm_ = sbar(V3((xd0 + 0.01, sgn * ym_, zw_)), V3((xd1 - 0.045, sgn * ym_, zw_)), 0.012, lining, sides=8)
    # 14 Dec: the hinge line follows the tucked side (real coach doors hang on the curved pillar): axis on the chord from the
    # door's bottom to its top, so every point of the door sits on or outboard of it and none swings forward into the body
    yb_, yt_ = wo(zd0, zcf), wo(zd1, zcf); ax_ = V3((0, sgn * (yt_ - yb_), zd1 - zd0)).normalized() if F.get('hinge_chord', False) else V3((0, 0, 1))
    pv_ = (xd1 + 0.003, sgn * (yb_ + yt_) / 2, (zd0 + zd1) / 2) if F.get('hinge_chord', False) else (xd1 + 0.003, sgn * (wo(1.6, zcf) - 0.0), (zd0 + zd1) / 2)
    mo_ = mould_[0 if sgn < 0 else 1] if mould_ else []
    mover(nm_, 0, kind='door', objs=[d_, gp_, hd_, dm_] + st_ + mo_, pivot=pv_, axis=tuple(ax_), open_deg=-sgn * 95.0)
    # stop: rods down the door's front edge inside the body, each placed by a ray onto the door's own inner face, 12 mm in
    for k_ in range(10):
      za_, zb_ = zd0 + 0.04 + k_ * (zd1 - zd0 - 0.08) / 10 + 0.002, zd0 + 0.04 + (k_ + 1) * (zd1 - zd0 - 0.08) / 10 - 0.002
      def yin_(z_, d_=d_, sgn=sgn):
        Mi_ = d_.matrix_world.inverted(); ok_, hp_, _n, _i = d_.ray_cast(Mi_ @ V3((xd0 + 0.02, 0.0, z_)), (Mi_.to_3x3() @ V3((0, sgn, 0))).normalized())
        return (d_.matrix_world @ hp_).y - sgn * 0.012 if ok_ else sgn * (wo(z_, zcf) - tw - 0.02)
      sbar(V3((xd0 + 0.012, yin_(za_), za_)), V3((xd0 + 0.012, yin_(zb_), zb_)), 0.008, wood, sides=8)
    feat(nm_, 'openable', V3((xd0 + 0.12, sgn * (yh_ + 0.01), 1.55)), hinge=[0, 0, 1], node=nm_, does='cabin door, opens 95 deg on its front edge')
    # iron step under the door
    xs_ = (xd0 + xd1) / 2
    if steps2_:   # 15 Dec (b3 coach form): a forged step iron: a flat bar stem bolted under the floor, swept out and down in one curve
      # to a pierced tread with a raised rim and grip bars across it (the old step was a plate on a stick)
      zt_ = zcf - 0.38; yi_ = Wc / 2 - 0.2; yo_ = Wc / 2 + 0.1
      for dx_ in (-0.06, 0.06):
        tube([V3((xs_ + dx_, sgn * yi_, zcf - tw - 0.006)), V3((xs_ + dx_, sgn * (Wc / 2 - 0.02), zcf - tw - 0.03)), V3((xs_ + dx_ * 0.8, sgn * (Wc / 2 + 0.06), zcf - 0.2)), V3((xs_ + dx_ * 0.7, sgn * (yo_ - 0.01), zt_ + 0.012))], 0.009, black, taper=0.0, seg=8, wide=1.8, tall=1.0)
      panel(V3((xs_, sgn * yo_, zt_)), (0.32, 0.17, 0.014), black, bevel=0.45)
      _loop_tube([V3((xs_ + a_, sgn * yo_ + b_, zt_ + 0.009)) for a_, b_ in _rrect(-0.155, -0.08, 0.155, 0.08, 0.05, n=3)], 0.006, black, seg=6, sub=2)
      for k_ in range(5): sbar(V3((xs_ - 0.12 + 0.06 * k_, sgn * (yo_ - 0.065), zt_ + 0.009)), V3((xs_ - 0.12 + 0.06 * k_, sgn * (yo_ + 0.065), zt_ + 0.009)), 0.005, black, sides=6)
    else:
      panel(V3((xs_, sgn * (Wc / 2 + 0.1), zcf - 0.38)), (0.3, 0.16, 0.02), black, bevel=0.2)
      sbar(V3((xs_, sgn * (Wc / 2 - 0.2), zcf - tw - 0.002)), V3((xs_, sgn * (Wc / 2 + 0.1), zcf - 0.37)), 0.014, black, sides=6)
    # coach lamps on the front corners
    lp = V3((xc1 + 0.06, sgn * (Wc / 2 + 0.09), 1.95))
    if lamps2_:   # 15 Dec (b3 coach form): a real coach lamp: a black square body whose front half is a glass case (front and outer
      # side glazed, brass-framed), a silvered dish reflector at the back behind a candle in its brass tube, a stepped
      # top with a pierced chimney cap, standing in an iron socket on the body corner
      hw_, hh_ = 0.06, 0.12
      panel(lp + V3((-0.04, 0, 0)), (0.05, 2 * hw_, 2 * hh_), black, bevel=0.15)                                   # rear box
      for yy_ in (-hw_ + 0.006, hw_ - 0.006):
        for zz_ in (-hh_ + 0.006, hh_ - 0.006): sbar(lp + V3((-0.015, yy_, zz_)), lp + V3((0.062, yy_, zz_)), 0.0055, brass, sides=6)   # case edges
      for xx_ in (-0.013, 0.06):
        for yy_ in (-hw_ + 0.006, hw_ - 0.006): sbar(lp + V3((xx_, yy_, -hh_ + 0.006)), lp + V3((xx_, yy_, hh_ - 0.006)), 0.0055, brass, sides=6)
      panel(lp + V3((0.024, 0, -hh_ - 0.004)), (0.08, 2 * hw_ + 0.012, 0.012), black, bevel=0.2); panel(lp + V3((0.024, 0, hh_ + 0.004)), (0.08, 2 * hw_ + 0.012, 0.012), black, bevel=0.2)
      panel(lp + V3((0.0615, 0, 0)), (0.004, 2 * hw_ - 0.016, 2 * hh_ - 0.016), lglass_, bevel=0.05)                # front glass
      panel(lp + V3((0.024, sgn * (hw_ - 0.0015), 0)), (0.062, 0.004, 2 * hh_ - 0.016), lglass_, bevel=0.05)       # outer side glass
      panel(lp + V3((0.024, -sgn * (hw_ - 0.0015), 0)), (0.066, 0.004, 2 * hh_ - 0.012), black, bevel=0.2)          # inner side plate
      _lathe(lp + V3((-0.0145, 0, 0.0)), V3((1, 0, 0)), [(0.0, 0.004), (0.004, 0.03), (0.012, 0.047), (0.016, 0.05)], refl_, seg=28)   # dish reflector
      sbar(lp + V3((0.026, 0, -hh_ + 0.01)), lp + V3((0.026, 0, -0.02)), 0.011, brass, sides=12)                    # candle tube
      sbar(lp + V3((0.026, 0, -0.02)), lp + V3((0.026, 0, 0.01)), 0.0085, wax_, sides=10)                          # candle
      _lathe(lp + V3((-0.008, 0, hh_ + 0.01)), V3((0, 0, 1)), [(0.0, 0.075), (0.018, 0.06), (0.03, 0.04), (0.034, 0.03)], black, seg=20)   # stepped top
      sbar(lp + V3((-0.008, 0, hh_ + 0.044)), lp + V3((-0.008, 0, hh_ + 0.085)), 0.018, black, sides=12)          # chimney
      _lathe(lp + V3((-0.008, 0, hh_ + 0.085)), V3((0, 0, 1)), [(0.0, 0.03), (0.012, 0.034), (0.022, 0.02), (0.03, 0.004)], brass, seg=16)   # cap
      sbar(lp + V3((-0.04, 0, -hh_ - 0.01)), lp + V3((-0.04, 0, -hh_ - 0.09)), 0.014, black, sides=8)             # socket stem
      sbar(lp + V3((-0.04, 0, -hh_ - 0.06)), V3((xc1 - 0.01, sgn * (Wc / 2 - 0.12), 1.95 - hh_ - 0.06)), 0.01, black, sides=6)   # socket bracket to the body
      sbar(lp + V3((-0.065, 0, 0)), V3((xc1 - 0.01, sgn * (Wc / 2 - 0.12), 1.95)), 0.012, brass, sides=6)
    else:
      sbar(lp + V3((0, 0, -0.14)), lp + V3((0, 0, 0.14)), 0.065, black, sides=12); panel(lp + V3((0.065, 0, 0)), (0.01, 0.09, 0.16), lens, bevel=0.4)
      sbar(lp + V3((0, 0, 0.14)), lp + V3((0, 0, 0.2)), 0.025, brass, sides=10); sbar(lp + V3((-0.065, -sgn * 0.0, 0)), V3((xc1 - 0.01, sgn * (Wc / 2 - 0.12), 1.95)), 0.012, brass, sides=6)
    feat('lamp_%s' % ('left' if sgn > 0 else 'right'), 'light', lp + V3((0.072, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.78, 0.5], lumens=40, source='candle', tags=['light'])
  # inside: floor cloth, two facing benches with backs against the end walls; with the ends turned under, the seat boxes
  # are cut to the inner skin (box AND inner shell) so nothing pokes through the belly or the ends
  def inside(o_):
    k_ = ibx.copy(); k_.data = ibx.data.copy(); bpy.context.collection.objects.link(k_); _cut(o_, k_, 'INTERSECT'); log_uv(o_); return o_
  if etr_ or etf_: inside(panel(V3(((xc0 + xc1) / 2, 0, zcf + 0.009)), (xc1 - xc0 - 0.1, Wc - 0.2, 0.006), cloth, bevel=0.3))
  else: panel(V3(((xc0 + xc1) / 2, 0, zcf + 0.004)), (xc1 - xc0 - 0.1, Wc - 0.36, 0.006), cloth, bevel=0.3)
  bz = zcf + F.get('seat_h', 0.42)
  for x0_, dirn, kind, et_ in ((xc0 + tw, 1, 'sit', etr_), (xc1 - tw, -1, 'passenger', etf_)):
    xb_ = x0_ + dirn * (ein(bz - 0.12, et_) + 0.004); xk_ = x0_ + dirn * ein(bz + 0.03, et_)   # seat front and back follow the turned-under end
    xm_ = xb_ + dirn * 0.25
    if et_: inside(panel(V3((xm_ - dirn * 0.1, 0, zcf + 0.152)), (0.6, Wc - 0.2, 0.3), wood, bevel=0.15))
    else: panel(V3((xm_, 0, zcf + 0.152)), (0.4, Wc - 0.36, 0.3), wood, bevel=0.15)
    panel(V3((xm_ + dirn * 0.02, 0, bz - 0.06)), (0.46, Wc - 0.18, 0.12), leather, bevel=0.4)
    if button_:   # 15 Dec (b3 coach form): the back is a deep-buttoned leather squab (diamonds puffing between the buttons)
      sq_, bt_ = _tufted(V3((xk_ + dirn * 0.035, 0, bz + 0.33)), Wc - 0.14, 0.58, 0.075, leather, dirn, pitch=dirn * 0.12)
      for b_ in bt_: sbar(b_ - V3((dirn * 0.004, 0, 0)), b_ + V3((dirn * 0.006, 0, 0)), 0.009, leather, sides=8)
    else: panel(V3((xk_ + dirn * 0.07, 0, bz + 0.33)), (0.08, Wc - 0.12, 0.6), leather, pitch=dirn * 0.12, bevel=0.4)
    for y_ in (-0.32, 0.32): USE.append((kind, xm_ + dirn * 0.04, y_, bz + 0.06))
  bpy.data.objects.remove(ibx, do_unlink=True)
  # driver's box over the front boot; footboard in front of it
  xb0 = xc1 + 0.003; zb0, zb1 = F.get('box_z', [1.3, 1.85]); zbd = F.get('boot_drop_z', zb0)
  if 'boot_drop_z' in F:   # 15 Dec: the front boot hangs low on the perch, below the body's swept-up front: shaped
    # (ogee) sides that flare out to carry the box seat, a rounded front that leans forward as it rises, the bottom
    # sweeping up toward the front; its back follows the body's turned-under front
    def fxb(z): return xc1 - ein(z, etf_) + 0.005
    def fxf(z): t_ = min(1.0, max(0.0, (z - zbd) / (zb1 - zbd))); return xc1 + 0.36 + 0.28 * math.sin(t_ * math.pi / 2) ** 0.8
    def bzl(u): return zbd + 0.10 * u ** 2
    def bzt(u): return zb1 - 0.06 * max(0.0, (u - 0.78) / 0.22) ** 2
    def bw(u, t_): return (0.47 + 0.13 * (3 * t_ * t_ - 2 * t_ ** 3)) * (1 - 0.035 * u)
    bsec = []
    for k in range(14):
      u = k / 13.0; zl_, zt_ = bzl(u), bzt(u)
      pr_ = [(bw(u, t_), zl_ + (zt_ - zl_) * t_) for t_ in [m_ / 9.0 for m_ in range(10)]]; wt_ = pr_[-1][0]; wb_ = pr_[0][0]
      ring_ = pr_ + [(wt_ * (1 - 2 * q_ / 6.0), zt_ + 0.02 * (1 - (1 - 2 * q_ / 6.0) ** 2)) for q_ in range(1, 6)] + [(-y_, z_) for (y_, z_) in pr_[::-1]] + [(-wb_ * (1 - 2 * q_ / 4.0), zl_) for q_ in range(1, 4)]
      bsec.append([(fxb(z_) + (fxf(z_) - fxb(z_)) * u, y_, z_) for (y_, z_) in ring_])
    fb_ = _loft(bsec, paint, 'front_boot'); bvb_ = _LB.FromObject(fb_, bpy.context.evaluated_depsgraph_get())
    def bmap(s_, t_):   # (s, t) on the boot side -> (x, z)
      u = 0.08 + 0.80 * s_; tt_ = 0.12 + 0.74 * t_; z_ = bzl(u) + (bzt(u) - bzl(u)) * tt_; return (fxb(z_) + (fxf(z_) - fxb(z_)) * u, z_)
    for sgn in (-1, 1):   # beaded and lined boot side panels
      pts_ = []
      for s_, t_ in _rrect(0, 0, 1, 1, 0.14, n=3):
        x_, z_ = bmap(s_, t_); h_ = bvb_.ray_cast(V3((x_, sgn * 2.0, z_)), V3((0, -sgn, 0)), 3.0)
        if h_[0] is not None: n_ = h_[1] if h_[1].y * sgn > 0 else -h_[1]; pts_.append(h_[0] + n_ * 0.0015)
      if len(pts_) > 8: _loop_tube(pts_, 0.0035, lining, seg=6, sub=3)
    xft_ = fxf(zb1); zfoot = F.get('foot_z', 1.47)
    for sgn in (-1, 1):   # box stays: boot bottom down to the perch
      xa_ = xc1 + 0.30; za_ = under(xa_, sgn * 0.3, [bvb_]) or zbd
      sbar(V3((xa_, sgn * 0.3, za_ + 0.01)), V3((xf - 0.18, sgn * 0.04, zp + 0.08)), 0.016, black, sides=6)
    pf_ = 0.3; xr_ = fxf(zfoot) + 0.012; Lf_ = 0.44
    fc_ = V3((xr_ + Lf_ / 2 * math.cos(pf_), 0, zfoot + Lf_ / 2 * math.sin(pf_)))
    panel(fc_, (Lf_, 1.0, 0.025), wood, pitch=-pf_, bevel=0.2)                                                  # footboard, rising forward
    for sgn in (-1, 1):   # its irons: from the boot front under the board out to its front edge
      zl2_ = zfoot - 0.16; xa_ = fxf(zl2_) - 0.004
      sbar(V3((xa_, sgn * 0.42, zl2_)), V3((xr_ + Lf_ * 0.85 * math.cos(pf_), sgn * 0.42, zfoot + Lf_ * 0.85 * math.sin(pf_) - 0.022)), 0.012, black, sides=6)
    rail_x = xft_ - 0.05; xrn_ = xr_ + 0.30 * math.cos(pf_); zrn_ = zfoot + 0.30 * math.sin(pf_) + 0.02
  else:
    xb1 = xc1 + 0.85
    bsec = []   # the front boot under the box: wider at the top, its underside sweeping up toward the front, the top edge rounded over
    for k in range(10):
      u = k / 9.0; x_ = xb0 + (xb1 - xb0) * u; zl_ = zb0 + 0.14 * u ** 2; zt_ = zb1 - 0.05 * max(0.0, (u - 0.75) / 0.25) ** 2
      pr_ = [(0.6 - 0.12 * (1 - t_) ** 1.5, zl_ + (zt_ - zl_) * t_) for t_ in [m_ / 7.0 for m_ in range(8)]]
      ring_ = pr_ + [(0.6 * (1 - 2 * q_ / 6.0), zt_ + 0.02 * (1 - (1 - 2 * q_ / 6.0) ** 2)) for q_ in range(1, 6)] + [(-y_, z_) for (y_, z_) in pr_[::-1]] + [(-0.48 * (1 - 2 * q_ / 4.0), zl_) for q_ in range(1, 4)]
      bsec.append([(x_, y_, z_) for (y_, z_) in ring_])
    _loft(bsec, paint, 'front_boot')
    for sgn in (-1, 1): sbar(V3((xb1 - 0.08, sgn * 0.45, zb0 + 0.01)), V3((xf - 0.18, sgn * 0.04, zp + 0.08)), 0.016, black, sides=6)   # box stays to the perch
    panel(V3((xb1 + 0.25, 0, zb0 + 0.16)), (0.45, 1.0, 0.025), wood, pitch=-0.35, bevel=0.2)   # footboard
    for sgn in (-1, 1): sbar(V3((xb1 - 0.02, sgn * 0.45, zb0 + 0.04)), V3((xb1 + 0.44, sgn * 0.45, zb0 + 0.3)), 0.012, black, sides=6)
    rail_x = xb1 - 0.05; xrn_ = xb1 + 0.3; zrn_ = zb0 + 0.3
  panel(V3((xb0 + 0.42, 0, zb1 + 0.06)), (0.44, 1.0, 0.12), leather, bevel=0.4)
  panel(V3((xb0 + 0.12, 0, zb1 + 0.32)), (0.06, 1.0, 0.36), leather, pitch=-0.2, bevel=0.4)                  # driver's backrest
  dp = V3((xb0 + 0.45, -0.22, zb1 + 0.18))
  USE.append(('drive', dp.x, dp.y, dp.z))
  for y_ in (-0.3, 0.3): sbar(V3((rail_x, y_, zb1 - 0.04)), V3((rail_x, y_, zb1 + 0.16)), 0.01, brass, sides=6)
  sbar(V3((rail_x, -0.32, zb1 + 0.16)), V3((rail_x, 0.32, zb1 + 0.16)), 0.012, brass, sides=8)   # rein rail
  for y_ in (-0.12, 0.12): tube([V3((rail_x, y_, zb1 + 0.172)), V3((rail_x + 0.15, y_, zb1 + 0.05)), V3((xrn_, y_, zrn_))], 0.008, leather, taper=0.0, seg=6, wide=2.0, tall=0.6)   # reins over the rail, down to the footboard
  feat('reins', 'control', V3((rail_x, -0.12, zb1 + 0.17)), reach_from='drive', does='the pair is driven by the reins from the box')
  def bside(x_, z_, sg_, dflt):   # the boot's side at (x, z), for parts fixed to it
    if 'boot_drop_z' not in F: return dflt
    h_ = bvb_.ray_cast(V3((x_, sg_ * 2.0, z_)), V3((0, -sg_, 0)), 3.0); return abs(h_[0].y) if h_[0] is not None else dflt
  ys_ = bside(xb0 + 0.5, zb0 + 0.25, -1, 0.6)
  bl0 = V3((xb0 + 0.50, -(ys_ + 0.035), zb0 + 0.25)); bl1 = bl0 + V3((-0.05, 0, 0.65)); sbar(bl0, bl1, 0.016, black, sides=8); sbar(bl1, bl1 + V3((0, 0, 0.08)), 0.024, wood, sides=10)
  sbar(V3((xb0 + 0.50, -(ys_ - 0.005), zb0 + 0.25)), V3((xb0 + 0.50, -(ys_ + 0.05), zb0 + 0.25)), 0.03, black, sides=10)   # its quadrant boss on the boot side
  feat('brake_lever', 'control', bl1 + V3((0, 0, 0.05)), reach_from='drive', tags=['brake'], does='screws the brake blocks on the rear tyres')
  wp = V3((xb0 + 0.3, -(bside(xb0 + 0.3, zb1 - 0.08, -1, 0.608) + 0.032), zb1 + 0.12)); open_vessel(wp, (0.03, 0.03, 0.2), brass, wall=0.004, round_=True)   # on the box side, not sunk in it
  feat('whip_socket', 'holder', wp, r=0.025, depth=0.19, reach_from='drive', does='holds the whip upright')
  feat('front_boot', 'seat', V3((xb0 + 0.42, 0.2, zb1 + 0.12)), does='box seat for the driver and one beside him')
  # rear boot with a lid hinged on its front edge; roof rail
  xk0, xk1 = xc0 - 0.55, xc0 - 0.003; zk0, zk1 = 1.55, 2.0
  skin_bv = [skin]
  if F.get('shaped_rear_boot', False):   # 15 Dec: a hollow shaped boot: back leaning out toward the top, bottom sweeping up
    # to the back, sides tucked in low; its front follows the body's turned-under back
    zk0 = 1.5; xk0 = xc0 - 0.58
    def kxf(z): return xc0 + ein(z, etr_) - 0.005
    def kxb(z): t_ = min(1.0, max(0.0, (z - zk0) / (zk1 - zk0))); return xk0 + 0.13 * (1 - t_) ** 1.5
    def ksec(u, ins):
      zb_ = zk0 + 0.12 * u ** 2.2 + ins; zt_ = zk1 + (0.05 if ins else 0.0)
      pr_ = [(0.59 - 0.05 * (1 - t_) ** 1.6 - ins, zb_ + (zt_ - zb_) * t_) for t_ in [m_ / 7.0 for m_ in range(8)]]
      ring_ = pr_ + [(pr_[-1][0] * (1 - 2 * q_ / 4.0), zt_) for q_ in range(1, 4)] + [(-y_, z_) for (y_, z_) in pr_[::-1]] + [(-pr_[0][0] * (1 - 2 * q_ / 4.0), zb_) for q_ in range(1, 4)]
      return [((kxf(z_) - ins) + ((kxb(z_) + ins) - (kxf(z_) - ins)) * u, y_, z_) for (y_, z_) in ring_]
    kb_ = _loft([ksec(k / 11.0, 0.0) for k in range(12)], paint, 'rear_boot_shell')
    ki_ = _loft([ksec(k / 11.0, 0.02) for k in range(12)], paint, 'rear_boot_in'); parts.remove(ki_); _cut(kb_, ki_); log_uv(kb_)
    bvk_ = _LB.FromObject(kb_, bpy.context.evaluated_depsgraph_get())
    for sgn in (-1, 1):   # boot irons: boot bottom to the body's underside
      xa_ = xk0 + 0.2; za_ = under(xa_, sgn * 0.32, [bvk_]); xc_ = xc0 + 0.32; zc2_ = under(xc_, sgn * 0.32, skin_bv)
      if za_ is not None and zc2_ is not None: sbar(V3((xa_, sgn * 0.32, za_ - 0.012)), V3((xc_, sgn * 0.32, zc2_ - 0.012)), 0.014, black, sides=6)
    lid = panel(V3(((xk0 - 0.02 + xk1 - 0.001) / 2, 0, zk1 + 0.015)), (xk1 - 0.001 - xk0 + 0.02, 1.24, 0.022), paint, bevel=0.2)
  else:
    panel(V3(((xk0 + 0.022 + xk1) / 2, 0, zk0 + 0.01)), (xk1 - xk0 - 0.022, 1.156, 0.02), paint, bevel=0.2)   # floor between the walls (full-size, its faces lay in the walls' planes)
    for sgn in (-1, 1): panel(V3(((xk0 + xk1) / 2, sgn * 0.59, (zk0 + zk1) / 2)), (xk1 - xk0, 0.02, zk1 - zk0), paint, bevel=0.2)
    panel(V3((xk0 + 0.01, 0, (zk0 + zk1) / 2)), (0.02, 1.16, zk1 - zk0), paint, bevel=0.2)
    for sgn in (-1, 1): sbar(V3((xk0 + 0.05, sgn * 0.5, zk0)), V3((xc0 + 0.1, sgn * 0.5, zcf - tw - 0.002)), 0.014, black, sides=6)   # boot irons
    lid = panel(V3(((xk0 + xk1) / 2 - 0.01, 0, zk1 + 0.015)), (xk1 - xk0 + 0.02, 1.24, 0.022), paint, bevel=0.2)
  mover('rear_boot', 0, kind='door', objs=[lid], pivot=(xk1 - 0.004, 0, zk1 + 0.026), axis=(0, 1, 0), open_deg=80.0)
  feat('rear_boot', 'openable', V3(((xk0 + xk1) / 2, 0.3, zk1 + 0.03)), hinge=[0, 1, 0], node='rear_boot', does='lid lifts on its front edge to the luggage')
  # springs and hangers, now that the body is built: each ends on the underside it carries (found by a ray from below)
  for sgn in (-1, 1):   # elliptic springs, hind bed to the cabin's rear underside
    xs2_ = xr + 0.12 if not (etr_ or etf_) else xr + 0.30
    zt2_ = (under(xs2_, sgn * 0.45, skin_bv) if (etr_ or etf_) else None) or (zcf - tw)
    if springs2_:   # 15 Dec (b3 coach form): a real elliptic spring: two leaf sets (five leaves each, every leaf shorter than the
      # one it lies on), clipped at the middle to the bed below and the body above, their ends joined by shackle eyes
      zb2_ = Rr + 0.12; zm_ = (zb2_ + zt2_) / 2; th2_ = 0.0105; nl_ = 5; B_ = (zt2_ - zb2_) / 2 - th2_ * nl_ - 0.012; L2_ = 0.24
      for up_ in (-1, 1):
        for k_ in range(nl_):
          f_ = 1.0 - 0.17 * k_; t0_ = math.pi / 2 * (1 - f_)
          pts_ = [V3((xs2_ + L2_ * math.cos(t0_ + (math.pi - 2 * t0_) * q_ / 16), sgn * 0.45, zm_ + up_ * (B_ * math.sin(t0_ + (math.pi - 2 * t0_) * q_ / 16) + th2_ * (k_ + 0.5)))) for q_ in range(17)]
          tube(pts_, th2_ / 2 * 0.98, black, taper=0.0, seg=8, wide=4.2, tall=1.0)
        panel(V3((xs2_, sgn * 0.45, zm_ + up_ * (B_ + th2_ * nl_ + 0.006))), (0.07, 0.06, 0.012), black, bevel=0.2)   # centre clip plate
        for dy_ in (-0.034, 0.034): sbar(V3((xs2_ - 0.03, sgn * 0.45 + dy_, zm_ + up_ * (B_ + 0.002))), V3((xs2_ - 0.03, sgn * 0.45 + dy_, zm_ + up_ * (B_ + th2_ * nl_ + 0.012))), 0.005, black, sides=6)   # clip bolts
      for e_ in (-1, 1): sbar(V3((xs2_ + e_ * (L2_ + 0.004), sgn * 0.45 - 0.03, zm_)), V3((xs2_ + e_ * (L2_ + 0.004), sgn * 0.45 + 0.03, zm_)), 0.017, black, sides=12)   # shackle eyes
    else:
      ell = [V3((xs2_ + 0.24 * math.cos(a), sgn * 0.45, (Rr + 0.12 + zt2_) / 2 + ((zt2_ - Rr - 0.12) / 2 - 0.01) * math.sin(a))) for a in [2 * math.pi * k / 24 for k in range(25)]]
      tube(ell, 0.012, black, taper=0.0, seg=8, wide=3.0, tall=1.0)
  if brakes_:   # 15 Dec (b3 coach form): the brake the lever works: a wooden beam across in front of the hind wheels, an
    # iron-shod block on each end standing 6 mm off the tyre (on when screwed up), a rod forward under the body and up
    # to the lever's quadrant under the box
    ph_ = math.radians(12.0); d_ = V3((math.cos(ph_), 0, math.sin(ph_))); yt_ = trr / 2 + 0.034
    for sgn in (-1, 1):
      cb_ = V3((xr, sgn * yt_, Rr)) + d_ * (Rr + 0.006 + 0.022)
      panel(cb_, (0.044, 0.07, 0.15), wood, pitch=-ph_, bevel=0.15)                                         # block
      panel(cb_ + d_ * 0.028, (0.012, 0.074, 0.155), black, pitch=-ph_, bevel=0.2)                           # its iron shoe
    cbm_ = V3((xr, 0, Rr)) + d_ * (Rr + 0.006 + 0.034 + 0.032)
    sbar(V3((cbm_.x, -yt_ + 0.03, cbm_.z)), V3((cbm_.x, yt_ - 0.03, cbm_.z)), 0.026, gear, sides=10)           # beam (clear of the tyres' sides)
    xrd_ = 0.15; zrd_ = cbm_.z
    sbar(V3((cbm_.x + 0.02, -0.26, zrd_)), V3((xrd_, -0.26, zrd_)), 0.009, black, sides=6)                    # pull rod
    zt3_ = under(xrd_, -0.26, skin_bv + ([bvb_] if 'boot_drop_z' in F else []))
    if zt3_ is not None: sbar(V3((xrd_, -0.26, zrd_ - 0.012)), V3((xrd_, -0.26, zt3_ - 0.004)), 0.009, black, sides=6); panel(V3((xrd_, -0.26, zrd_)), (0.05, 0.03, 0.04), black, bevel=0.2)   # up to the box, crank at the corner
  for sgn in (-1, 1):   # front hangers, perch up to the body (or the dropped boot) above it
    xh_ = -0.12; zh_ = (under(xh_ + 0.04, sgn * 0.3, skin_bv + ([bvb_] if 'boot_drop_z' in F else [])) if (etr_ or etf_) else None) or (zcf - tw)
    sbar(V3((xh_, sgn * 0.05, zp + 0.08)), V3((xh_ + 0.04, sgn * 0.3, zh_ - 0.002)), 0.018, black, sides=6)
  for sgn in (-1, 1): sbar(V3((xc0 + 0.1, sgn * (Wc / 2 - 0.1), zr + crown + 0.03)), V3((xc1 - 0.1, sgn * (Wc / 2 - 0.1), zr + crown + 0.03)), 0.012, brass, sides=8)
  for x_ in (xc0 + 0.1, xc1 - 0.1):
    sbar(V3((x_, -(Wc / 2 - 0.1), zr + crown + 0.03)), V3((x_, Wc / 2 - 0.1, zr + crown + 0.03)), 0.012, brass, sides=8)
    for sgn in (-1, 1): sbar(V3((x_, sgn * (Wc / 2 - 0.1), zr - 0.005)), V3((x_, sgn * (Wc / 2 - 0.1), zr + crown + 0.03)), 0.01, brass, sides=6)
  if F.get('baked_detail', False):   # 15 Dec (b3): a coach in daily use. Trim: a black iron rain drip over each door
    # (real coaches carry one so water off the roof clears the door gap). Wear, all in the shader and baked into the
    # atlas (vehicles/bakedetail.py, no triangles): varnish rubbed through to the red-brown ground coat on edges and
    # mouldings, stone chips low on the belly and boots, rain tracks down the upper panels from the cornice, dust packed
    # in the beading, the roof canvas lapped in strips across the roof; craft's grime pass carries road dirt up the body
    dmat = _mat('drip_iron', None, 'metal_plate', 3.0, target=(0.028, 0.028, 0.028), contrast=0.4, rough=0.5)
    zdr_ = zd1 + 0.04
    for sgn in (-1, 1):
      yd_ = sgn * (wo(zdr_, zcf) + 0.004)
      sbar(V3((xd0 - 0.05, yd_, zdr_)), V3((xd1 + 0.05, yd_, zdr_)), 0.008, dmat, sides=8)
      for xe_ in (xd0 - 0.05, xd1 + 0.05): sbar(V3((xe_, yd_, zdr_)), V3((xe_ + (0.025 if xe_ < xd0 else -0.025), yd_, zdr_ - 0.03)), 0.006, dmat, sides=6)   # turned-down ends
    paint_wear('coach_paint', chips_z=(zcf - 0.15, zcf + 0.3), chip_col=(0.13, 0.06, 0.035), streaks_z=(zr - 0.03, zw_ + 0.05),
               rub=0.6, rub_col=(0.16, 0.08, 0.045), recess=0.4, dust=(0.15, 0.125, 0.095),
               seams=[(0, 0.46, xc0, zr + 0.02, zr + crown + 0.05, 0.004)])
    paint_wear('wheel_paint', rub=0.45, rub_col=(0.09, 0.06, 0.035), recess=0.6, dust=(0.15, 0.125, 0.095))
  if F.get('belly_satin', False) and 'coach_paint' in M:   # 15 Dec (b3 coach form): under the clear coat the turned-under belly
    # and boot bottoms mirrored the sunlit ground and read as white plastic. Faces that look down keep the same paint and
    # wear but lose the lacquer (road film dulls them on a real coach): a copy of the material with a satin spec
    mu_ = M['coach_paint'].copy(); mu_.name = 'coach_paint_under'; mu_['tw_spec'] = 0.5; M['coach_paint_under'] = mu_
    for o_ in [o_ for o_ in bpy.data.objects if o_.type == 'MESH' and M['coach_paint'].name in [m_.name for m_ in o_.data.materials if m_]]:
      R_ = o_.matrix_world.to_3x3(); k0_ = [m_.name if m_ else '' for m_ in o_.data.materials].index(M['coach_paint'].name)
      o_.data.materials.append(mu_); k1_ = len(o_.data.materials) - 1
      for f_ in o_.data.polygons:
        if f_.material_index == k0_ and (R_ @ f_.normal).normalized().z < -0.25: f_.material_index = k1_
  USE.append(('door', xs_, -(Wc / 2 + 0.5), 0.02)); USE.append(('door', xs_, Wc / 2 + 0.5, 0.02)); USE.append(('load', xk0 - 0.5, 0, 0.02)); USE.append(('harness', xf + 1.5, 0.6, 0.02))


# --------------------------------------------------------------------------------------------------------- locomotive
def locomotive():
  """era IV four-coupled side-tank shunting locomotive (original design): inside cylinders between plate frames (no
  outside rods to swing), a domed boiler on a running plate, side tanks with hinged filler lids, a hinged smokebox door,
  an enclosed cab with spectacle windows, waist-high cab gates, a firebox door on the backplate and the crew's controls,
  a coal bunker behind. Parked off the rails: the flanges are the lowest points (the game seats the treads on rail)"""
  R = F.get('wheel_r', 0.6); wb = F.get('wheelbase_m', 2.3); g2 = F.get('gauge_m', 1.435) / 2 + 0.035   # tread centre off the rail gauge
  L_ = F['bbox_m'][0]; xn, xb = L_ / 2, -L_ / 2; xf, xr = wb / 2 + F.get('wheel_shift_x', 0.15), -wb / 2 + F.get('wheel_shift_x', 0.15)
  # 21 Dec (factory fix, LOCO_WEAR=0 builds the old loco): the frozen loco read as a toy at 8-10 m on a phone (pale mint
  # boxes, no rivets, seams, lining or grime; a featureless black disc for a smokebox door). A working tank engine: deep
  # green paint with lining, riveted plate work, a dished smokebox door with its dart, straps and a blank plate, sooted
  # smokebox and chimney, oily frames, tarnished brass, the detail every steam loco carries (see the end of this form)
  _lw = _wz_on('LOCO_WEAR')
  if _lw:   # the green paint scan (made grey, tinted) gives the paint its breakup; metal_plate is a TREAD plate (diamond
    # pattern read printed on the smokebox and frames)
    paint = _mat('loco_paint', None, 'green_metal_rust', 1.2, target=tuple(F.get('paint', (0.03, 0.06, 0.035))), contrast=0.4, rough=0.62, smooth=True, spec=0.5)   # lined deep green, worn: dull (0.5 rough + spec 0.7 read as lime plastic in the game, bunker inside)
    black = _mat('black_iron', None, 'green_metal_rust', 1.5, target=(0.022, 0.021, 0.02), contrast=0.6, rough=0.6)
    smoke = _mat('smokebox_black', None, 'green_metal_rust', 1.5, target=(0.018, 0.017, 0.016), contrast=0.7, rough=0.85)   # heat-resisting matt black
    red = _mat('buffer_red', None, 'green_metal_rust', 1.5, target=(0.12, 0.012, 0.009), contrast=0.4, rough=0.55)
    steel = _mat('bright_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.33, 0.32, 0.31), contrast=0.15, rough=0.38, smooth=True)
    brass = _mat('brass', None, 'green_metal_rust', 2.0, metal=1.0, target=(0.2, 0.13, 0.05), contrast=0.5, rough=0.42)   # tarnished, not polished
  else:
    paint = _mat('loco_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.03, 0.06, 0.035))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)   # lined deep green
    black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.025, 0.025, 0.025), contrast=0.5, rough=0.55)
    smoke = _mat('smokebox_black', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.6, rough=0.85)   # heat-resisting matt black
    red = _mat('buffer_red', None, 'rusty_painted_metal', 1.5, target=(0.16, 0.012, 0.01), contrast=0.1, rough=0.45)
    steel = _mat('bright_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.45, 0.45, 0.45), contrast=0.2, rough=0.3, smooth=True)
    brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.2, 0.08), contrast=0.4, rough=0.3)
  wood = _mat('cab_wood', None, 'rough_wood', 1.0, target=(0.09, 0.05, 0.025), contrast=0.6, rough=0.5)
  coal = _mat('coal', None, 'rock_boulder_dry', 2.0, target=(0.015, 0.015, 0.015), contrast=0.8, rough=0.7)
  glass = clear_glass('loco_glass', (0.6, 0.62, 0.6))
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.45), contrast=0.05, rough=0.1, smooth=True)
  dial = _mat('dial_face', None, 'metal_plate', 3.0, target=(0.45, 0.42, 0.36), contrast=0.05, rough=0.3, smooth=True)
  # wheels: cast spoked centres, balance weight, tyre with flange inside; stub axle to the frame (the axle between the
  # frames is hidden; a through axle would run through the fixed plates)
  for xa, nm_ in ((xr, 'rear'), (xf, 'front')):
    for sgn in (-1, 1):
      n0_ = len(parts); c_ = V3((xa, sgn * g2, R))
      ring(c_, R - 0.05, 0.05, steel, seg=72, rseg=10)                                                     # tyre
      ring(c_ - V3((0, sgn * 0.055, 0)), R - 0.06, 0.035, steel, seg=72, rseg=8)                          # flange, inner side
      for k in range(12):
        a = 2 * math.pi * k / 12; d_ = V3((math.cos(a), 0, math.sin(a)))
        sbar(c_ + d_ * 0.12, c_ + d_ * (R - 0.1), 0.028, paint, sides=8)
      sbar(c_ + V3((0, -0.06, 0)), c_ + V3((0, 0.06, 0)), 0.13, paint, sides=20)                          # boss
      bw_ = panel(c_ + V3((0, 0, -(R - 0.22))), (0.42, 0.05, 0.16), paint, bevel=0.3)                       # balance weight
      sbar(c_ - V3((0, sgn * 0.06, 0)), c_ - V3((0, sgn * (g2 - 0.63), 0)), 0.07, steel, sides=16)          # stub axle to 3 mm off the frame
      mover('wheel_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), n0_, suspended=False)
  # frames, buffer beams, running plate with splashers
  zrp = F.get('running_plate_z', 1.24)
  for sgn in (-1, 1): panel(V3((0, sgn * 0.6, (0.34 + zrp - 0.012) / 2)), (L_ - 0.96, 0.03, zrp - 0.012 - 0.34), black, bevel=0.1)
  for xe in (xn - 0.45 - 0.06, xb + 0.45 + 0.06):
    panel(V3((xe, 0, 1.03)), (0.12, 2.5, 0.4), red, bevel=0.1)                                             # buffer beams
    sd = 1 if xe > 0 else -1
    for sgn in (-1, 1):
      sbar(V3((xe + sd * 0.06, sgn * 0.87, 1.05)), V3((xe + sd * 0.3, sgn * 0.87, 1.05)), 0.09, black, sides=16)   # buffer stock
      sbar(V3((xe + sd * 0.3, sgn * 0.87, 1.05)), V3((xe + sd * 0.38, sgn * 0.87, 1.05)), 0.05, steel, sides=12)
      sbar(V3((xe + sd * 0.38, sgn * 0.87, 1.05)), V3((xe + sd * 0.42, sgn * 0.87, 1.05)), 0.19, steel, sides=24)   # buffer head
    sbar(V3((xe + sd * 0.06, 0, 1.0)), V3((xe + sd * 0.25, 0, 1.0)), 0.035, black, sides=8)                       # drawhook
    panel(V3((xe + sd * 0.27, 0, 0.95)), (0.04, 0.08, 0.14), black, bevel=0.3)
  panel(V3((0, 0, zrp - 0.006)), (L_ - 0.9, 2.56, 0.012), black, bevel=0.1)                                # running plate (2 cm over the tyres)
  # boiler, firebox, smokebox, chimney, dome, safety valves
  zb = F.get('boiler_z', 1.98); rb = 0.62; xsb, xfb = xn - 1.0, -0.45
  sbar(V3((xfb, 0, zb)), V3((xsb + 0.02, 0, zb)), rb, paint, sides=48)   # runs 2 cm into the smokebox
  for x_ in (xfb + 0.6, xfb + 1.35, xfb + 2.1): sbar(V3((x_ - 0.02, 0, zb)), V3((x_ + 0.02, 0, zb)), rb + 0.012, brass, sides=48)   # boiler bands
  sbar(V3((xsb, 0, zb)), V3((xn - 0.62, 0, zb)), rb + 0.06, smoke, sides=48)                               # smokebox
  panel(V3(((xsb + xn - 0.62) / 2, 0, (zrp + zb - 0.3) / 2)), (xn - 0.62 - xsb - 0.012, 0.9, zb - 0.3 - zrp), smoke, bevel=0.1)   # saddle, ends inside the smokebox's ends
  zd_ = zb; dz_ = V3((xn - 0.62 + 0.005, 0, zd_))
  if _lw:   # a dished door (pressed, rim flat on the smokebox ring), two hinge straps to knuckles on the hinge side, the
    # centre dart boss with its locking handle and hand wheel, and a blank cast plate (no number, no lettering)
    dprof_ = [(rb - 0.035, 0.0), (rb - 0.035, 0.022), (rb - 0.07, 0.045), (0.42, 0.082), (0.25, 0.105), (0.0, 0.115)]
    def ds_(r_):   # the door face's height at radius r_
      for (ra, sa), (rb_, sb) in zip(dprof_[1:], dprof_[2:]):
        if rb_ <= r_ <= ra: return sa + (sb - sa) * (ra - r_) / max(1e-6, ra - rb_)
      return 0.022 if r_ > dprof_[1][0] else 0.115
    sd_ = turned(dz_, (1, 0, 0), dprof_, smoke, seg=48, cap0=True, cap1=False)
    hd_ = turned(dz_ + V3((0.11, 0, 0)), (1, 0, 0), [(0.06, 0.0), (0.06, 0.03), (0.045, 0.05), (0.03, 0.05), (0.03, 0.09), (0.0, 0.09)], black, seg=16)   # dart boss
    hw_ = ring(dz_ + V3((0.2, 0, 0)), 0.13, 0.013, steel, seg=24, rseg=6, axis='x')                         # hand wheel
    hx_ = [sbar(dz_ + V3((0.2, 0, 0)) + V3((0, math.cos(a_) * 0.005, math.sin(a_) * 0.005)), dz_ + V3((0.2, 0, 0)) + V3((0, math.cos(a_) * 0.125, math.sin(a_) * 0.125)), 0.01, steel, sides=6) for a_ in (0.4, 0.4 + math.pi * 2 / 3, 0.4 + math.pi * 4 / 3)]
    ht_ = sbar(dz_ + V3((0.165, -0.16, -0.02)), dz_ + V3((0.165, 0.16, -0.02)), 0.016, steel, sides=8)   # locking handle
    hs_ = []
    for z_ in (-0.3, 0.3):   # straps following the dish, from the knuckle across most of the door
      ys_ = [-(rb - 0.02) + k_ * 0.1 for k_ in range(9)]
      pts_ = [dz_ + V3((ds_(math.hypot(y_, z_)) + 0.012, y_, z_)) for y_ in ys_]
      for p0_, p1_ in zip(pts_[:-1], pts_[1:]): hs_.append(sbar(p0_, p1_, 0.017, black, sides=6))
      hs_.append(sbar(V3((xn - 0.62 + 0.03, -(rb - 0.02), zd_ + z_ - 0.06)), V3((xn - 0.62 + 0.03, -(rb - 0.02), zd_ + z_ + 0.06)), 0.024, black, sides=12))   # knuckle on the hinge axis
      ln_ = V3((xn - 0.62 - 0.08, -(math.sqrt((rb + 0.06) ** 2 - z_ * z_) + 0.015), zd_ + z_)); panel(ln_, (0.14, 0.07, 0.08), black, bevel=0.2)   # hinge lug on the smokebox side (half in the wrapper), clear of the knuckle's turn
    pz_ = 0.34; tl_ = -0.134; nrm_ = V3((math.cos(tl_), 0, -math.sin(tl_))); pl_ = dz_ + V3((ds_(pz_), 0, pz_))   # tilted to the dish's slope
    hp_ = [panel(pl_ + nrm_ * 0.011, (0.03, 0.4, 0.15), brass, pitch=tl_, bevel=0.2), panel(pl_ + nrm_ * 0.027, (0.006, 0.36, 0.11), black, pitch=tl_, bevel=0.2)]   # blank plate: cast rim, black face (no number, no lettering)
    mover('smokebox_door', 0, kind='door', objs=[sd_, hd_, hw_, ht_] + hx_ + hs_ + hp_, pivot=(xn - 0.62 + 0.03, -(rb - 0.02), zd_), axis=(0, 0, 1), open_deg=-100.0)
  else:
    sd_ = sbar(dz_, dz_ + V3((0.05, 0, 0)), rb - 0.04, smoke, sides=40)
    hd_ = sbar(dz_ + V3((0.05, -0.0, 0.0)), dz_ + V3((0.11, 0, 0)), 0.03, steel, sides=8)                     # dart handle
    hs_ = [sbar(dz_ + V3((0.025, -(rb - 0.1), z_)), dz_ + V3((0.025, -(rb - 0.02), z_)), 0.018, black, sides=8) for z_ in (-0.25, 0.25)]   # hinge straps
    mover('smokebox_door', 0, kind='door', objs=[sd_, hd_] + hs_, pivot=(xn - 0.62 + 0.03, -(rb - 0.02), zd_), axis=(0, 0, 1), open_deg=-100.0)
  feat('smokebox_door', 'openable', dz_ + V3((0.06, 0.2, 0)), hinge=[0, 0, 1], node='smokebox_door', does='swings open on its side hinges to clean out the ash')
  xch = xn - 0.92
  if _lw:   # turned castings: a chimney with a flared base on the smokebox and a bell-mouthed, rolled cap (hollow, sooted
    # inside), a dome with its skirt down onto the barrel and a rounded cover, a trumpet casing round the safety valves
    zc0_ = zb + rb - 0.04
    turned(V3((xch, 0, zc0_)), (0, 0, 1), [(0.27, 0.0), (0.25, 0.06), (0.215, 0.13), (0.202, 0.2), (0.2, 0.62), (0.21, 0.7), (0.255, 0.79), (0.275, 0.84), (0.27, 0.875),
                                           (0.235, 0.885), (0.18, 0.86), (0.17, 0.5)], smoke, seg=40, cap0=True, cap1=True)
    turned(V3((0.7, 0, zb + rb - 0.2)), (0, 0, 1), [(0.43, 0.0), (0.42, 0.15), (0.37, 0.2), (0.31, 0.25), (0.3, 0.41), (0.31, 0.43), (0.29, 0.47), (0.24, 0.52), (0.15, 0.555), (0.0, 0.57)], brass, seg=40, cap0=True, cap1=True)
    xsv_ = 0.12   # ahead of the cab front plate (the casing is 0.4 m across)
    turned(V3((xsv_, 0, zb + rb - 0.12)), (0, 0, 1), [(0.2, 0.0), (0.18, 0.06), (0.13, 0.1), (0.1, 0.16), (0.09, 0.3), (0.12, 0.36), (0.13, 0.38), (0.1, 0.38), (0.0, 0.37)], brass, seg=28, cap0=True, cap1=True)   # safety valve casing
    for y_ in (-0.045, 0.045): sbar(V3((xsv_, y_, zb + rb + 0.2)), V3((xsv_, y_, zb + rb + 0.33)), 0.028, brass, sides=10)   # valve columns out of the casing
    wh = V3((xfb + 0.12, 0.25, zb + rb - 0.04)); sbar(wh, wh + V3((0, 0, 0.14)), 0.018, brass, sides=8)
    turned(wh + V3((0, 0, 0.13)), (0, 0, 1), [(0.03, 0.0), (0.045, 0.02), (0.045, 0.16), (0.05, 0.18), (0.02, 0.2), (0.0, 0.2)], brass, seg=16)   # whistle bell
  else:
    sbar(V3((xch, 0, zb + rb - 0.05)), V3((xch, 0, zb + rb + 0.8)), 0.2, smoke, sides=32)                    # chimney
    sbar(V3((xch, 0, zb + rb + 0.8)), V3((xch, 0, zb + rb + 0.9)), 0.26, smoke, sides=32)                    # cap
    sbar(V3((0.7, 0, zb + rb - 0.05)), V3((0.7, 0, zb + rb + 0.25)), 0.3, brass, sides=32)                   # dome
    sbar(V3((0.7, 0, zb + rb + 0.25)), V3((0.7, 0, zb + rb + 0.33)), 0.24, brass, sides=32)
    for y_ in (-0.08, 0.08): sbar(V3((xfb + 0.25, y_, zb + rb - 0.05)), V3((xfb + 0.25, y_, zb + rb + 0.3)), 0.04, brass, sides=12)   # safety valves
    wh = V3((xfb + 0.12, 0.25, zb + rb - 0.02)); sbar(wh, wh + V3((0, 0, 0.12)), 0.02, brass, sides=8); sbar(wh + V3((0, 0, 0.12)), wh + V3((0, 0, 0.3)), 0.045, brass, sides=16)   # whistle
  feat('whistle', 'sound', wh + V3((0, 0, 0.25)), cue='ship_whistle', does='steam whistle, pulled from the cab')
  # side tanks with filler lids
  xt0, xt1 = -0.25, xsb - 0.05; zt0, zt1 = zrp + 0.004, F.get('tank_top_z', 2.42); yt0, yt1 = 0.66, 1.25
  for sgn in (-1, 1):
    panel(V3(((xt0 + xt1) / 2, sgn * (yt0 + yt1) / 2, (zt0 + zt1) / 2)), (xt1 - xt0, yt1 - yt0, zt1 - zt0), paint, bevel=0.05)
    lc = V3((xt1 - 0.35, sgn * 0.95, zt1)); sbar(lc, lc + V3((0, 0, 0.06)), 0.16, black, sides=24)       # filler neck
    nm_ = 'tank_lid_%s' % ('left' if sgn > 0 else 'right')
    ld_ = sbar(lc + V3((0, 0, 0.064)), lc + V3((0, 0, 0.084)), 0.18, black, sides=24)
    mover(nm_, 0, kind='door', objs=[ld_], pivot=(lc.x - 0.18, lc.y, lc.z + 0.074), axis=(0, 1, 0), open_deg=-100.0)
    feat(nm_, 'openable', lc + V3((0, 0, 0.09)), hinge=[0, 1, 0], node=nm_, does='filler lid: water in from the column')
  # cab: spectacle plate, sides with gateways, roof, back plate; floor (footplate)
  xc1, xc0 = xt0 - 0.005, F.get('cab_back_x', -1.95); zcr = F.get('cab_roof_z', 3.45); Wc = 2.5; tw = 0.025
  bpy.ops.mesh.primitive_cube_add(size=1, location=((xc0 + xc1) / 2, 0, (zrp + zcr) / 2)); cab = bpy.context.object
  cab.scale = (xc1 - xc0, Wc, zcr - zrp); bpy.ops.object.transform_apply(scale=True)
  md = cab.modifiers.new('bv', 'BEVEL'); md.width = 0.05; md.segments = 4; bpy.ops.object.modifier_apply(modifier='bv')
  box_cut(cab, (xc0 + tw, -Wc / 2 + tw, zrp), (xc1 - tw, Wc / 2 - tw, zcr - tw))
  xg0, xg1 = xc0 + 0.35, xc1 - 0.35; zg1 = zrp + 1.6
  holes = [((xg0, -Wc / 2 - 0.05, zrp + 0.01), (xg1, -Wc / 2 + 0.05, zg1)), ((xg0, Wc / 2 - 0.05, zrp + 0.01), (xg1, Wc / 2 + 0.05, zg1)),   # gateways
           ((xc0 - 0.05, -0.7, zrp + 1.6), (xc0 + 0.05, -0.2, zrp + 1.95)), ((xc0 - 0.05, 0.2, zrp + 1.6), (xc0 + 0.05, 0.7, zrp + 1.95))]   # back windows
  boxes_cut(cab, holes)
  # the spectacle plate's round lookouts over the tanks, either side of the firebox
  for sgn in (-1, 1):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.17, depth=0.2, location=(xc1, sgn * 0.85, zt1 + 0.45), rotation=(0, math.pi / 2, 0)); _cut(cab, bpy.context.object)
  log_uv(cab); finish(cab, paint)
  for sgn in (-1, 1):
    sbar(V3((xc1 - tw / 2 - 0.003, sgn * 0.85, zt1 + 0.45)), V3((xc1 - tw / 2 + 0.003, sgn * 0.85, zt1 + 0.45)), 0.166, glass, sides=32)
    ring(V3((xc1 + 0.008, sgn * 0.85, zt1 + 0.45)), 0.18, 0.012, brass, seg=32, rseg=6, axis='x')
  for k, (lo, hi) in enumerate(holes[2:]): panel(V3((xc0 + tw / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2)), (0.006, hi[1] - lo[1] - 0.004, hi[2] - lo[2] - 0.004), glass, bevel=0.05)
  panel(V3(((xc0 + xc1) / 2, 0, zrp + 0.02)), (xc1 - xc0 - 0.06, Wc - 0.06, 0.03), wood, bevel=0.2)       # wooden footplate boards
  # firebox in the cab with its backplate, fire door, gauges and controls
  xbp = xc1 - 0.55; panel(V3(((xbp + xc1 - tw) / 2 - 0.0015, 0, (zrp + 0.035 + zb + 0.5) / 2)), (xc1 - tw - xbp - 0.003, 1.3, zb + 0.5 - zrp - 0.035), paint, bevel=0.1)   # firebox back, up to the cab front
  fd0 = V3((xbp - 0.003, 0, zrp + 0.75))
  fd_ = panel(fd0 + V3((-0.02, 0, 0)), (0.04, 0.42, 0.32), black, bevel=0.2); fh_ = sbar(fd0 + V3((-0.04, 0.12, 0)), fd0 + V3((-0.12, 0.12, 0)), 0.015, steel, sides=8)
  panel(V3((xbp - 0.015, -0.21 - 0.03 - 0.003, fd0.z)), (0.03, 0.06, 0.4), black, bevel=0.2)               # door frame jamb on the hinge side
  panel(V3((xbp - 0.015, 0.21 + 0.003 + 0.025, fd0.z)), (0.03, 0.05, 0.4), black, bevel=0.2)               # latch side stop
  mover('fire_door', 0, kind='door', objs=[fd_, fh_], pivot=(xbp - 0.043, -0.21, fd0.z), axis=(0, 0, 1), open_deg=95.0)
  feat('fire_door', 'openable', fd0 + V3((-0.05, 0.1, 0)), hinge=[0, 0, 1], node='fire_door', reach_from='fireman', does='swings open to fire the box')
  rg = V3((xbp - 0.1, 0.0, zb + 0.38))   # between the gauges, above the fire door's swing; sbar(rg + V3((0.1, 0, 0)), rg, 0.025, steel, sides=8); sbar(rg, rg + V3((0, -0.35, -0.12)), 0.018, steel, sides=8)
  feat('regulator', 'control', rg + V3((0, -0.3, -0.1)), reach_from='driver', does='opens steam to the cylinders')
  for k, y_ in enumerate((-0.35, 0.35)):
    gp_ = V3((xbp - 0.03, y_, zb + 0.45)); sbar(gp_ + V3((0.03, 0, 0)), gp_, 0.08, brass, sides=24); sbar(gp_ + V3((-0.004, 0, 0)), gp_ + V3((-0.008, 0, 0)), 0.068, dial, sides=24)
  feat('pressure_gauge', 'control', V3((xbp - 0.04, -0.35, zb + 0.45)), reach_from='driver', does='boiler pressure')
  for y_ in (-0.5, 0.5): sbar(V3((xbp - 0.04, y_, zrp + 1.05)), V3((xbp - 0.04, y_, zrp + 1.4)), 0.02, glass, sides=8)   # water gauge glasses
  rv0 = V3((xc0 + 0.6, -0.95, zrp + 0.05)); rv1 = rv0 + V3((0.15, 0, 0.85)); sbar(rv0, rv1, 0.02, steel, sides=8); sbar(rv1, rv1 + V3((0, 0, 0.08)), 0.03, wood, sides=10)
  panel(V3((rv0.x, -0.95, zrp + 0.06)), (0.2, 0.08, 0.05), black, bevel=0.2)                                # reverser quadrant foot
  feat('reverser', 'control', rv1 + V3((0, 0, 0.05)), reach_from='driver', does='forward / back gear and cut-off')
  bk = V3((xc0 + 0.25, -0.95, zrp + 1.1)); sbar(bk + V3((0, 0, -0.5)), bk, 0.03, black, sides=10); sbar(bk, bk + V3((0, 0.12, 0.0)), 0.014, black, sides=8)
  feat('hand_brake', 'control', bk + V3((0, 0.1, 0)), reach_from='driver', tags=['brake'], does='screw brake: wind it on')
  cd_ = V3((xbp - 0.15, -0.6, zcr - 0.1)); sbar(cd_, cd_ + V3((0, 0, -0.5)), 0.006, black, sides=6)
  feat('whistle_cord', 'control', cd_ + V3((0, 0, -0.5)), reach_from='driver', does='pull for the whistle')
  # waist-high gates in the gateways, hinged on their aft post, swinging out
  for sgn in (-1, 1):
    nm_ = 'cab_gate_%s' % ('left' if sgn > 0 else 'right'); yg = sgn * (Wc / 2 - tw / 2)
    gt = [panel(V3(((xg0 + xg1) / 2, yg, zrp + 0.6)), (xg1 - xg0 - 0.008, 0.02, 0.8), paint, bevel=0.2)]
    gt.append(sbar(V3((xg1 - 0.12, yg + sgn * 0.02, zrp + 0.9)), V3((xg1 - 0.06, yg + sgn * 0.02, zrp + 0.9)), 0.01, brass, sides=6))
    mover(nm_, 0, kind='door', objs=gt, pivot=(xg0 + 0.003, sgn * Wc / 2, zrp + 0.6), axis=(0, 0, 1), open_deg=sgn * 95.0)
    panel(V3((xg1, sgn * (Wc / 2 - tw - 0.003 - 0.015), zrp + 0.6)), (0.07, 0.03, 0.8), black, bevel=0.2)   # stop post inside the gateway's fore edge
    feat(nm_, 'openable', V3((xg1 - 0.1, sgn * Wc / 2, zrp + 0.9)), hinge=[0, 0, 1], node=nm_, does='cab gate, swings out on its back post')
    for k, zs_ in enumerate((0.55, 0.92)): panel(V3(((xg0 + xg1) / 2, sgn * (Wc / 2 + 0.1), zs_)), (0.4, 0.2, 0.03), black, bevel=0.2)   # steps
    sbar(V3(((xg0 + xg1) / 2, sgn * (Wc / 2 - 0.05), zrp - 0.015)), V3(((xg0 + xg1) / 2, sgn * (Wc / 2 + 0.1), 0.565)), 0.015, black, sides=6)
    for x_ in (xg0 - 0.04, xg1 + 0.04): sbar(V3((x_, sgn * (Wc / 2 + 0.04), zrp + 0.2)), V3((x_, sgn * (Wc / 2 + 0.04), zrp + 1.5)), 0.016, brass, sides=8)   # handrails
  # bunker behind the cab, open on top (coal) with a coal heap
  xk0 = xn - L_ + 0.45 + 0.12 + 0.003; bk_c = V3(((xk0 + xc0 - 0.003) / 2, 0, F.get('bunker_top_z', 2.55)))
  open_vessel(bk_c, (xc0 - 0.003 - xk0, 2.4, bk_c.z - zrp - 0.004), paint, wall=0.02)
  feat('coal_bunker', 'holder', bk_c, r=0.8, depth=0.9, does='coal, shovelled through the cab back')
  hp_ = panel(V3((bk_c.x, 0, zrp + 0.004 + 0.003 + 0.175)), ((xc0 - xk0) - 0.12, 2.2, 0.35), coal, bevel=0.45)                  # coal heap in the bottom of the bunker
  # lamps: oil lamps on irons at both ends
  for sd, xe in ((1, xn - 0.45 - 0.06), (-1, xb + 0.45 + 0.06)):
    # on the buffer beam face, below the smokebox door's swing; a short iron from the beam
    lp = V3((xe + sd * (0.06 + 0.015 + 0.07), 0.45, 1.05)); panel(lp, (0.14, 0.18, 0.22), black, bevel=0.2); panel(lp + V3((sd * 0.072, 0, 0)), (0.006, 0.12, 0.12), lens, bevel=0.3)
    sbar(V3((xe + sd * 0.057, 0.45, 1.05)), lp + V3((-sd * 0.068, 0, 0)), 0.012, black, sides=6)
    feat('lamp_%s' % ('front' if sd > 0 else 'back'), 'light', lp + V3((sd * 0.078, 0, 0)), dir=V3((sd, 0, 0)), colour=[1.0, 0.85, 0.6], lumens=60, source='oil', tags=['light'])
  if _lw:   # 21 Dec: the parts every working steam loco carries that the first build left out, then its wear
    # boiler handrails on stanchions (above the tank tops, clear of the dome, bands and chimney)
    for sgn in (-1, 1):
      yh_, zh_ = sgn * 0.56, zb + 0.45; sbar(V3((-0.2, yh_, zh_)), V3((3.0, yh_, zh_)), 0.014, steel, sides=8)
      for x_ in (0.45, 1.3, 2.2, 2.98):
        ys_ = 0.47 if x_ > xsb else 0.40; sbar(V3((x_, yh_, zh_)), V3((x_, sgn * ys_, zh_)), 0.011, steel, sides=6)
        turned(V3((x_, sgn * 0.5, zh_)), (0, sgn, 0), [(0.022, 0.0), (0.022, 0.012), (0.0, 0.03)], steel, seg=8, cap0=True)   # stanchion knob
      # running-plate valance: angle iron along each edge, 5 mm proud of the plate edge, split at the cab step hanger
      xm_ = (xg0 + xg1) / 2
      for x0_, x1_ in ((xb + 0.57, xm_ - 0.05), (xm_ + 0.05, xn - 0.57)):
        panel(V3(((x0_ + x1_) / 2, sgn * 1.279, zrp - 0.075)), (x1_ - x0_, 0.012, 0.15), black, bevel=0.1)
      # sandboxes under the running plate ahead of the front wheels, filler caps through the plate, pipes to the rail
      sbx_ = xf + R + 0.25; panel(V3((sbx_, sgn * 0.76, zrp - 0.15)), (0.3, 0.22, 0.31), black, bevel=0.1)
      turned(V3((sbx_ + 0.05, sgn * 0.76, zrp - 0.02)), (0, 0, 1), [(0.06, 0.0), (0.06, 0.05), (0.045, 0.06), (0.0, 0.062)], black, seg=12)
      sbar(V3((sbx_ - 0.05, sgn * 0.76, zrp - 0.28)), V3((xf + R + 0.07, sgn * 0.76, 0.14)), 0.018, black, sides=6)
      # brake blocks 12 mm off each tread on the side facing the other axle, hung from the frames, a pull rod between
      for xa_, sd_ in ((xr, 1), (xf, -1)):
        xbk_ = xa_ + sd_ * (R + 0.012 + 0.03); panel(V3((xbk_, sgn * g2, R)), (0.06, 0.1, 0.34), black, bevel=0.15)
        sbar(V3((xbk_ + sd_ * 0.02, sgn * g2, R + 0.15)), V3((xbk_ + sd_ * 0.06, sgn * 0.6, zrp - 0.1)), 0.016, black, sides=6)   # hanger up into the frame
      sbar(V3((xr + R + 0.06, sgn * g2, 0.47)), V3((xf - R - 0.06, sgn * g2, 0.47)), 0.016, black, sides=6)   # pull rod
      # clack valve on the barrel (brass), lamp iron on the bunker back
      turned(V3((2.3, sgn * 0.32, zb + 0.5)), (0, sgn * 0.5, 0.87), [(0.06, 0.0), (0.06, 0.06), (0.04, 0.09), (0.045, 0.13), (0.0, 0.14)], brass, seg=12)
    panel(V3((xk0 - 0.008, 0, F.get('bunker_top_z', 2.55) - 0.1)), (0.025, 0.07, 0.13), black, bevel=0.2)   # lamp iron on the bunker back
    # cab roof: a sheet arched over the cab, overhanging all round, two rain strips
    Rr_, hw_ = 6.0, Wc / 2 + 0.06; crown_ = zcr + 0.15; zr_ = lambda y_: crown_ - (Rr_ - math.sqrt(Rr_ * Rr_ - y_ * y_))
    prof_ = [(y_, zr_(y_)) for y_ in [-hw_ + 2 * hw_ * k_ / 20 for k_ in range(21)]] + [(hw_, zr_(hw_) - 0.022), (Wc / 2 - 0.04, zcr - 0.01), (-Wc / 2 + 0.04, zcr - 0.01), (-hw_, zr_(hw_) - 0.022)]
    bm_ = bmesh.new(); xa0_, xa1_ = xc0 - 0.06, xc1 + 0.06
    v0_ = [bm_.verts.new((xa0_, y_, z_)) for y_, z_ in prof_]; v1_ = [bm_.verts.new((xa1_, y_, z_)) for y_, z_ in prof_]
    bm_.faces.new(v0_[::-1]); bm_.faces.new(v1_)
    for k_ in range(len(prof_)): bm_.faces.new((v0_[k_], v0_[(k_ + 1) % len(prof_)], v1_[(k_ + 1) % len(prof_)], v1_[k_]))
    bm_.normal_update(); bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); me_ = bpy.data.meshes.new('cab_roof'); bm_.to_mesh(me_); bm_.free()
    ro_ = bpy.data.objects.new('cab_roof', me_); bpy.context.collection.objects.link(ro_); me_.uv_layers.new(); log_uv(ro_); finish(ro_, black)
    for y_ in (-0.85, 0.85): sbar(V3((xa0_ + 0.05, y_, zr_(y_) + 0.006)), V3((xa1_ - 0.05, y_, zr_(y_) + 0.006)), 0.012, black, sides=6)   # rain strips
    # ---- riveted plate work, joints and lining (shader, baked: no triangles)
    i_ = 0.045; rows_ = []; seams_ = []; beam_ = []; frame_ = []
    xm2_ = (xt0 + xt1) / 2
    for sgn in (-1, 1):
      y1_ = sgn * yt1; y0_ = sgn * yt0
      # tank sides: edges and a butt strap at mid-length (double row either side of the joint)
      for z_ in (zt0 + i_, zt1 - i_): rows_.append(('row', (xt0 + i_, y1_, z_), (xt1 - i_, y1_, z_), 0.075))
      for x_ in (xt0 + i_, xt1 - i_, xm2_ - 0.03, xm2_ + 0.03): rows_.append(('row', (x_, y1_, zt0 + i_), (x_, y1_, zt1 - i_), 0.075))
      seams_.append(((xm2_, y1_, zt0), (xm2_, y1_, zt1)))
      # tank tops (outer and inner edges) and fronts
      for y_ in (y1_ - sgn * i_, y0_ + sgn * i_): rows_.append(('row', (xt0 + i_, y_, zt1), (xt1 - i_, y_, zt1), 0.075))
      for y_ in (y0_ + sgn * i_, y1_ - sgn * i_): rows_.append(('row', (xt1, y_, zt0 + i_), (xt1, y_, zt1 - i_), 0.075))
      rows_.append(('row', (xt1, y0_ + sgn * i_, zt1 - i_), (xt1, y1_ - sgn * i_, zt1 - i_), 0.075))
      # cab sides: corner angles front and back, the waist under the windows; cab front plate edges
      yc_ = sgn * Wc / 2
      for x_ in (xc0 + i_, xc1 - i_): rows_.append(('row', (x_, yc_, zrp + i_), (x_, yc_, zcr - i_), 0.08))
      rows_.append(('row', (xg0 + 0.04, yc_, zg1 + 0.06), (xg1 - 0.04, yc_, zg1 + 0.06), 0.08))
      rows_.append(('row', (xc1, sgn * (Wc / 2 - i_), zt1 + 0.05), (xc1, sgn * (Wc / 2 - i_), zcr - i_), 0.08))
      rows_.append(('row', (xc0, sgn * (Wc / 2 - i_), zrp + i_), (xc0, sgn * (Wc / 2 - i_), zcr - i_), 0.08))
      # bunker sides
      bt_ = F.get('bunker_top_z', 2.55)
      for z_ in (zrp + i_, bt_ - i_): rows_.append(('row', (xk0 + i_, sgn * 1.2, z_), (xc0 - i_, sgn * 1.2, z_), 0.08))
      rows_.append(('row', (xk0 + i_, sgn * 1.2, zrp + i_), (xk0 + i_, sgn * 1.2, bt_ - i_), 0.08))
      # buffer beam faces (the beam is riveted to the frames) and the frames themselves
      for xe_ in (xn - 0.45, xb + 0.45):
        for z_ in (0.88, 1.18): beam_.append(('row', (xe_, sgn * 0.3, z_), (xe_, sgn * 1.15, z_), 0.1))
      for z_ in (0.42, zrp - 0.06): frame_.append(('row', (xb + 0.6, sgn * 0.615, z_), (xn - 0.6, sgn * 0.615, z_), 0.12))
    rows_.append(('row', (xk0, -1.15, F.get('bunker_top_z', 2.55) - i_), (xk0, 1.15, F.get('bunker_top_z', 2.55) - i_), 0.08))   # bunker back
    # smokebox: wrapper seams front and back, the front ring, the door rim; boiler ring seams beside the bands
    sbx_rows_ = [('ring', (xsb + 0.05, 0, zb), (1, 0, 0), rb + 0.06, 40), ('ring', (xn - 0.67, 0, zb), (1, 0, 0), rb + 0.06, 40),
                 ('ring', (xn - 0.62, 0, zb), (1, 0, 0), rb + 0.0, 36), ('ring', (xn - 0.62 + 0.012, 0, zb), (1, 0, 0), rb - 0.06, 30),
                 ('row', (xsb + 0.05, 0, zb + rb + 0.06), (xn - 0.67, 0, zb + rb + 0.06), 0.07)]
    boil_ = [('ring', (x_, 0, zb), (1, 0, 0), rb, 44) for x_ in (xfb + 0.6 - 0.05, xfb + 1.35 - 0.05, xfb + 2.1 - 0.05)]
    PLATEWORK = {'rivets': [dict(lines=rows_, r=0.011, h=0.006, crown=(0.06, 0.075, 0.06), crown_k=0.35),
                            dict(lines=beam_, r=0.014, h=0.007, crown=(0.1, 0.03, 0.02), crown_k=0.3),
                            dict(lines=frame_ + sbx_rows_, r=0.012, h=0.006, crown=(0.06, 0.055, 0.05), crown_k=0.3),
                            dict(lines=boil_, r=0.011, h=0.005)],
                 'seams': [dict(segs=seams_ + [((xn - 0.67 - 0.03, 0, zb - rb - 0.06), (xn - 0.67 - 0.03, 0, zb + rb + 0.06))], w=0.0025)],
                 'lining': [dict(rects=[(1, sgn * yt1, 0, xt0, xt1, zt0, zt1) for sgn in (-1, 1)] + [(1, sgn * 1.2, 0, xk0, xc0, zrp, F.get('bunker_top_z', 2.55)) for sgn in (-1, 1)],
                                 bands=[(0.06, 0.095, (0.008, 0.008, 0.008)), (0.11, 0.118, (0.42, 0.2, 0.045))])]}
    globals()['PLATEWORK'] = PLATEWORK
    # ---- wear: a loco in daily yard work, cleaned now and then. Paint dulled and mottled, rubbed dark at edges (never
    # pale), rain runs down the tank sides, soot fallen on every top near the chimney; smokebox burnt brown-grey in
    # patches with ash at its foot; the frames and motion oily (dark, a little glossy) and rusting at edges; buffer
    # beams rubbed; brass tarnished; tyres bright only on the tread
    _pnt, _all = ('loco_paint',), ('loco_paint', 'black_iron', 'buffer_red', 'smokebox_black', 'brass', 'bright_steel')
    def _tread(Q):   # tyre tread (bright where the rail runs) vs the faces and flange (oxide)
      dx = _np.minimum(_np.abs(Q.x - xr), _np.abs(Q.x - xf)); r_ = _np.sqrt(dx * dx + (Q.z - R) ** 2)
      return Q.sm(r_, R - 0.03, R - 0.012) * Q.sm(_np.abs(Q.ny), 0.65, 0.45)
    import numpy as _np
    PLATEWORK['zones'] = [
      dict(mats=_pnt, fac=lambda Q: 0.3 * Q.noise(1.3, 0.42, 0.68, seed=1) + 0.15 * Q.noise(7.0, 0.42, 0.68, seed=2), col=(0.6, 0.6, 0.6), mul=True),   # resprayed and polished patches never match
      dict(mats=_pnt, fac=lambda Q: 0.55 * Q.noise(18.0, 0.55, 0.68, stretch=(1, 1, 0.04), seed=3) * Q.sm(Q.z, zt0 + 0.15, zt1 - 0.05) * Q.sm(_np.abs(Q.nz), 0.5, 0.2), col=(0.03, 0.027, 0.022), rough=0.7),   # rain runs down the sides
      dict(mats=_all, fac=lambda Q: 0.6 * Q.noise(26.0, 0.5, 0.68, stretch=(1, 1, 0.05), seed=4) * Q.sm(Q.z, zrp + 0.55, zrp - 0.3), col=(0.06, 0.05, 0.038), rough=0.85),   # road dust and spray up the lower body
      dict(mats=_all, fac=lambda Q: Q.sm(Q.nz, 0.25, 0.75) * Q.sm(Q.x, xc0, xch) * (0.35 + 0.65 * Q.noise(2.5, 0.3, 0.7, seed=5)), col=(0.016, 0.015, 0.014), rough=0.85),   # soot fallen on every top, heaviest forward
      dict(mats=('smokebox_black',), fac=lambda Q: Q.sm(Q.z, zb + 0.3, zb - 0.6) * (0.25 + 0.75 * Q.noise(4.0, 0.45, 0.68, seed=6)), col=(0.075, 0.05, 0.035), rough=0.95),   # heat-burnt smokebox paint
      dict(mats=('smokebox_black',), fac=lambda Q: 0.45 * Q.sm(Q.z, zb - 0.35, zb - 0.64) * Q.noise(9.0, 0.45, 0.65, seed=7), col=(0.075, 0.072, 0.068), rough=1.0),   # ash at the smokebox foot
      dict(mats=('black_iron', 'buffer_red'), fac=lambda Q: 0.6 * Q.noise(30.0, 0.66, 0.78, seed=8) * Q.sm(Q.z, 1.3, 0.2), col=(0.1, 0.045, 0.022), rough=0.9, bump=-0.0003),   # rust at edges and low down
      dict(mats=('black_iron',), fac=lambda Q: 0.55 * Q.sm(Q.z, zrp, 0.3) * Q.noise(1.0, 0.5, 0.7, stretch=(5, 5, 0.9), seed=9), col=(0.008, 0.0075, 0.007), rough=0.35),   # oil and grease runs: dark, a little glossy
      dict(mats=('buffer_red',), fac=lambda Q: 0.45 * Q.noise(9.0, 0.5, 0.7, seed=10), col=(0.05, 0.035, 0.025), rough=0.8),   # buffer beams rubbed and dusty
      dict(mats=('brass',), fac=lambda Q: Q.noise(6.0, 0.35, 0.7, seed=11), col=(0.07, 0.055, 0.025), rough=0.6),   # tarnish
      dict(mats=('brass',), fac=lambda Q: 0.4 * Q.noise(14.0, 0.7, 0.8, seed=12), col=(0.05, 0.075, 0.055), rough=0.8),   # a little verdigris
      dict(mats=('bright_steel',), fac=lambda Q: (1 - _tread(Q)) * Q.sm(Q.z, 1.4, 1.2), col=(0.06, 0.05, 0.042), rough=0.75),   # oxide off the tread
      dict(mats=_pnt, fac=lambda Q: 0.9 * Q.noise(55.0, 0.8, 0.84, seed=13, octaves=1) * Q.sm(Q.z, zrp + 0.7, zrp + 0.05), col=(0.07, 0.04, 0.022), bump=-0.0004),   # stone and coal chips low on the tanks
      dict(mats=_pnt, fac=lambda Q: 0.9 * ((Q.x > xk0 + 0.01) & (Q.x < xc0 - 0.01) & (_np.abs(Q.y) < 1.19)).astype(_np.float32) * (0.6 + 0.4 * Q.noise(5.0, 0.3, 0.7, seed=14)), col=(0.012, 0.012, 0.011), rough=0.95),   # coal dust inside the bunker
      dict(mats=('smokebox_black',), fac=lambda Q: Q.sm(Q.z, zb + rb + 0.7, zb + rb + 0.85), col=(0.008, 0.008, 0.008), rough=1.0)]   # the chimney mouth caked black
  USE.append(('driver', xbp - 0.45, -0.5, zrp + 0.95)); USE.append(('fireman', xbp - 0.45, 0.5, zrp + 0.95))
  USE.append(('board', (xg0 + xg1) / 2, Wc / 2 + 0.6, 0.02)); USE.append(('board', (xg0 + xg1) / 2, -Wc / 2 - 0.6, 0.02))
  USE.append(('couple', xn + 0.3, 0, 0.02)); USE.append(('couple', xb - 0.3, 0, 0.02)); USE.append(('water', xt1 - 0.35, 1.6, 0.02))


def packsaddle():
  """era II sawbuck pack saddle (original design) as it is kept in camp: on its rack (a rail on two A-legs, the height
  and crest of a pack animal's back). A shaped felt-and-hide pad over the crest, two side boards on the pad, a crossbuck
  of two pegged and lashed bars at each end, two wooden pannier boxes hung from the bucks on rawhide loops, each with a
  lid hinged on its outer edge on leather straps (it opens away from the animal), a girth with a wooden cinch ring and a
  coiled lead rope. Loaded evenly, one pannier each side"""
  wood = F.get('wood', 'oak'); zr = F.get('rack_z', 0.62); rr = 0.06; xl = L_ / 2 - 0.04
  if F.get('timber'): wood = _mat('saddle_timber', None, 'rough_wood', 2.2, target=tuple(F['timber']), contrast=0.45, rough=0.75)   # weathered grey-brown, not the orange oak tint (pod p56: luma 0.06 vs real 0.17)
  pad = _mat('saddle_pad', None, 'brown_leather', 2.0, target=(0.2, 0.17, 0.125), contrast=0.5, rough=0.8)
  strap = _mat('strap_leather', None, 'brown_leather', 3.0, target=(0.12, 0.075, 0.042), contrast=0.6, rough=0.55)
  # the rack: rail on two A-legs, lashed
  bar(V3((-xl, 0, zr - rr)), V3((xl, 0, zr - rr)), rr, wood, sides=12)
  for xe in (-xl + 0.07, xl - 0.07):
    for sgn in (-1, 1): bar(V3((xe, 0, zr - rr)), V3((xe, sgn * 0.32, 0.035)), 0.035, wood, sides=8)
    lash(V3((xe, 0, zr - rr)), V3((1, 0, 0)), rr * 1.05)
  # the pad: stiffened felt under hide, shaped to the back (crest arc over the rail, then the sides)
  a = math.radians(F.get('bar_angle_deg', 55.0)); R = rr + 0.013; zc = zr - rr; Ls = 0.32; tp = 0.022; xp = 0.33
  prof = [V3((0, R * math.sin(t_), zc + R * math.cos(t_))) for t_ in [-a + 2 * a * i / 10 for i in range(11)]]
  def side(s, d):   # point on the straight side s, d along it from the crest
    return V3((0, s * R * math.sin(a), zc + R * math.cos(a))) + V3((0, s * math.cos(a), -math.sin(a))) * d
  prof = [side(-1, Ls * (1 - k / 4)) for k in range(4)] + prof + [side(1, Ls * k / 4) for k in range(1, 5)]
  bm = bmesh.new(); rows = []
  for x_ in (-xp, xp): rows.append([bm.verts.new(p_ + V3((x_, 0, 0))) for p_ in prof])
  for i in range(len(prof) - 1): bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
  me = bpy.data.meshes.new('pad'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pad', me); bpy.context.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; md = o.modifiers.new('w', 'SOLIDIFY'); md.thickness = tp; md.offset = 0.0
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='w')
  me.uv_layers.new(); log_uv(o); finish(o, pad)
  # side boards on the pad, crossbucks at both ends
  bt = 0.025; bw = 0.15; nrm = lambda s: V3((0, s * math.sin(a), math.cos(a)))
  for sgn in (-1, 1):
    c_ = side(sgn, 0.16) + nrm(sgn) * (tp / 2 + bt / 2 + 0.003)
    o = panel(V3((0, 0, 0)), (0.6, bw, bt), wood, bevel=0.2); o.data.transform(Matrix.Translation(c_) @ Matrix.Rotation(-sgn * a, 4, 'X')); o.data.update()
  xb_ = F.get('buck_x', 0.27); top_ = {}
  for xs in (-xb_, xb_):
    for sgn in (-1, 1):   # each buck bar runs from one board's upper part up across the crest; the two cross over it
      x_ = xs + sgn * 0.027; p0 = side(sgn, 0.12) + nrm(sgn) * (tp / 2 + bt + 0.003 + 0.022)
      p1 = V3((x_, -sgn * 0.11, zr + 0.24)); p0 = V3((x_, p0.y, p0.z)); bar(p0, p1, 0.024, wood, sides=8); top_[(xs, -sgn)] = p1
    sbar(V3((xs - 0.07, 0, zr + 0.135)), V3((xs + 0.07, 0, zr + 0.135)), 0.011, wood, sides=6)   # peg through the crossing
    lash(V3((xs, 0, zr + 0.135)), V3((1, 0, 0)), 0.04)
  # panniers: wooden boxes hung from the bucks, lids hinged on the outer edge
  pl, pw, pd = F.get('pannier_l', 0.5), F.get('pannier_w', 0.28), F.get('pannier_d', 0.42); yi = F.get('pannier_in_y', 0.30); zt = F.get('pannier_top_z', 0.58); wl = 0.012
  for sgn in (-1, 1):
    sd_ = 'left' if sgn > 0 else 'right'; yc = sgn * (yi + pw / 2)
    open_vessel(V3((0, yc, zt)), (pl, pw, pd), wood, wall=wl)
    for xs in (-1, 1):   # rawhide loop from the end wall up over the buck's top
      xr_ = xs * (pl / 2 + wl + 0.022); tt = top_[(xs * xb_, sgn)]
      tube([V3((xr_, yc - sgn * 0.06, zt - 0.12)), V3((xr_, sgn * (yi - 0.01), zt + 0.1)), V3((tt.x, tt.y + sgn * 0.03, tt.z + 0.03)), V3((tt.x, tt.y - sgn * 0.03, tt.z - 0.01))], 0.011, 'hide', taper=0.0, seg=8)
    yo = sgn * (yi + pw + wl)   # outer face of the box
    lid = [panel(V3((0, yc + sgn * wl / 2, zt + 0.003 + 0.01)), (pl + 2 * wl + 0.006, pw + wl + 0.006, 0.02), wood, bevel=0.2)]
    for xh in (-0.15, 0.15):
      lid.append(panel(V3((xh, yo + sgn * 0.006, zt + 0.013)), (0.05, 0.006, 0.02), strap, bevel=0.2))       # strap hinge, lid leaf (on the lid's edge only)
      panel(V3((xh, yo + sgn * 0.004, zt - 0.034)), (0.05, 0.006, 0.04), strap, bevel=0.2)                    # strap hinge, box leaf (clear of the lid's edge when it hangs open)
    lid.append(panel(V3((0, sgn * (yi - wl - 0.004), zt + 0.0)), (0.05, 0.006, 0.04), strap, bevel=0.2))       # tab over the inner wall
    nm_ = 'pannier_lid_%s' % sd_
    mover(nm_, 0, kind='door', objs=lid, pivot=(0, yo + sgn * 0.003, zt), axis=(1, 0, 0), open_deg=-sgn * 92.0)
    feat(nm_, 'openable', V3((0, yc, zt + 0.03)), hinge=[1, 0, 0], node=nm_, does='lid lifts away from the animal to load the box')
    feat('pannier_%s' % sd_, 'holder', V3((0, yc, zt)), r=0.17, depth=pd, does='carries the load, one box each side, matched in weight')
    USE.append(('load', 0.0, yc, zt + 0.03))
  # girth with a cinch ring, hanging from the right board's foot; lead rope coiled on the front buck
  gp = side(-1, 0.25) + nrm(-1) * (tp / 2 + bt + 0.004)
  tube([gp, gp + V3((0, -0.01, -0.06)), gp + V3((0, -0.004, -0.14))], 0.006, strap, taper=0.0, seg=6)
  ring(gp + V3((0, -0.004, -0.17)), 0.03, 0.007, wood, seg=20, rseg=6, axis='x')
  feat('girth', 'control', gp + V3((0, 0, -0.1)), does='girth passes under the belly and cinches through the ring')
  cl = V3((xl - 0.03, 0, zc - 0.002))   # hung round the rail's end, resting on its top
  for k in range(2): ring(cl + V3((k * 0.017, 0, 0)), 0.07, 0.008, 'hide', seg=24, rseg=5, axis='x')
  feat('lead_rope', 'control', cl, does='lead rope: the drover walks at the animal\'s head')
  USE.append(('lead', L_ / 2 + 0.5, 0.0, 0.02))


def _rail_wheelsets(R, wb, g2, steel, paint, spokes=10, xs=0.0):
  """two axles of spoked rail wheels (tyre, inside flange, spokes, boss, balance weight), each wheel its own mover with
  a stub journal out to 3 mm off its axlebox (a through axle would run through the fixed brake beam)"""
  xr, xf = -wb / 2 + xs, wb / 2 + xs
  for xa, nm_ in ((xr, 'rear'), (xf, 'front')):
    for sgn in (-1, 1):
      n0_ = len(parts); c_ = V3((xa, sgn * g2, R))
      ring(c_, R - 0.05, 0.05, steel, seg=72, rseg=10)
      ring(c_ - V3((0, sgn * 0.055, 0)), R - 0.06, 0.035, steel, seg=72, rseg=8)
      for k in range(spokes):
        a = 2 * math.pi * k / spokes; d_ = V3((math.cos(a), 0, math.sin(a)))
        sbar(c_ + d_ * 0.1, c_ + d_ * (R - 0.09), 0.024, paint, sides=8)
      sbar(c_ + V3((0, -0.05, 0)), c_ + V3((0, 0.05, 0)), 0.11, paint, sides=20)
      sbar(c_ + V3((0, sgn * 0.05, 0)), c_ + V3((0, sgn * 0.11, 0)), 0.06, steel, sides=16)   # journal, out to 3 mm off the axlebox
      mover('wheel_%s_%s' % (nm_, 'left' if sgn > 0 else 'right'), n0_, suspended=False)
  return xr, xf


def _rail_ends(Lb, zbuf, red, black, steel, detail=False):
  """headstocks with sprung buffers and a drawhook at both ends; returns the headstock centre x. detail (goods van
  fit.van_couplings, 15 Dec b3 work vehicles form): turned buffer housings bolted on through a flange, domed heads of
  greased dark steel (the bright faces read as white discs), and a three-link coupling hanging from each drawhook"""
  xe = Lb / 2 + 0.06
  if detail: grease = _mat('buffer_head', None, 'metal_plate', 3.0, metal=1.0, target=(0.11, 0.105, 0.1), contrast=0.35, rough=0.42)
  for sd in (-1, 1):
    xh = sd * xe; panel(V3((xh, 0, zbuf - 0.11)), (0.12, 2.4, 0.31), red, bevel=0.1)
    for sgn in (-1, 1):
      if detail:   # flange, tapered housing with a collar, plunger, domed head; four bolts through the flange
        ax_ = V3((sd, 0, 0)); c_ = V3((xh + sd * 0.059, sgn * 0.87, zbuf))
        _lathe(c_, ax_, [(0.0, 0.14), (0.022, 0.14), (0.026, 0.1), (0.05, 0.088), (0.2, 0.075), (0.205, 0.085), (0.235, 0.085), (0.24, 0.07), (0.241, 0.03)], black, seg=24)
        sbar(c_ + ax_ * 0.236, c_ + ax_ * 0.325, 0.045, steel, sides=12)
        _lathe(c_ + ax_ * 0.32, ax_, [(0.0, 0.05), (0.008, 0.17), (0.03, 0.18), (0.042, 0.172), (0.052, 0.13), (0.058, 0.06), (0.06, 0.01)], grease, seg=32)
        for a_ in (45, 135, 225, 315):
          q_ = c_ + V3((0, math.cos(math.radians(a_)) * 0.112, math.sin(math.radians(a_)) * 0.112))
          _lathe(q_ + ax_ * 0.018, ax_, [(0.0, 0.017), (0.012, 0.017), (0.016, 0.011), (0.018, 0.004)], black, seg=6)
      else:
        sbar(V3((xh + sd * 0.06, sgn * 0.87, zbuf)), V3((xh + sd * 0.3, sgn * 0.87, zbuf)), 0.08, black, sides=16)
        sbar(V3((xh + sd * 0.3, sgn * 0.87, zbuf)), V3((xh + sd * 0.38, sgn * 0.87, zbuf)), 0.045, steel, sides=12)
        sbar(V3((xh + sd * 0.38, sgn * 0.87, zbuf)), V3((xh + sd * 0.42, sgn * 0.87, zbuf)), 0.18, steel, sides=24)
    sbar(V3((xh + sd * 0.06, 0, zbuf - 0.05)), V3((xh + sd * 0.25, 0, zbuf - 0.05)), 0.035, black, sides=8)
    panel(V3((xh + sd * 0.27, 0, zbuf - 0.1)), (0.04, 0.08, 0.14), black, bevel=0.3)
    if detail:   # three links hanging from the hook's eye, each turned a quarter to the one above (they interlock clear)
      lw_, ll_, lr_ = 0.075, 0.15, 0.012; zl_ = zbuf - 0.17 - 2 * lr_ + 0.002   # the top link's bar bears on the hook's underside
      for i_ in range(3):
        zc_ = zl_ - ll_ / 2 + lr_ - i_ * (ll_ - 2.6 * lr_); xc_ = xh + sd * 0.27
        if i_ % 2 == 0: pts_ = [V3((xc_ + u_, 0, zc_ + v_)) for u_, v_ in _rrect(-lw_ / 2, -ll_ / 2, lw_ / 2, ll_ / 2, lw_ / 2 - 0.001, n=4)]
        else: pts_ = [V3((xc_, u_, zc_ + v_)) for u_, v_ in _rrect(-lw_ / 2, -ll_ / 2, lw_ / 2, ll_ / 2, lw_ / 2 - 0.001, n=4)]
        _loop_tube(pts_, lr_, black, seg=8, sub=2)
    USE.append(('couple', xh + sd * 0.7, 0, 0.02))
  return xe


def goodsvan():
  """era IV four-wheeled covered goods van (original design): plank body on an iron underframe, arched roof under
  tarred canvas, a sliding door each side hung from a rail outside the body (it runs back over the side, clear of the
  strapping), door stops, sprung buffers and drawhooks, axleguards with axleboxes and leaf springs, brake blocks on a
  beam and a long hand-brake lever on one side worked from the ground"""
  R = F.get('wheel_r', 0.48); wb = F.get('wheelbase_m', 3.0); g2 = F.get('gauge_m', 1.435) / 2 + 0.035
  Lb = L_ - 0.96; Wb = F.get('body_w', 2.5); zb0 = F.get('body_z', 1.05); tw = 0.04; zfl = zb0 + tw; zs = zb0 + 2.25; rise = 0.28
  boards = _mat('van_boards', None, 'rough_wood', 2.0, target=tuple(F.get('paint', (0.1, 0.035, 0.022))), contrast=0.25, rough=0.6, spec=0.3)   # oxide-painted planks: the grain shows through
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  red = _mat('buffer_red', None, 'rusty_painted_metal', 1.5, target=(0.16, 0.012, 0.01), contrast=0.1, rough=0.45)
  steel = _mat('bright_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.4, 0.4), contrast=0.2, rough=0.35, smooth=True)
  canvas = _mat('roof_canvas', None, 'brown_leather', 2.0, target=(0.11, 0.11, 0.103), contrast=0.4, rough=0.85)
  wood = _mat('brake_block', None, 'rough_wood', 1.0, target=(0.08, 0.05, 0.03), contrast=0.6, rough=0.7)
  _vw = _wz_on('VAN_WEAR')   # wear pass (end of goodsvan): the wheels get their own steel so tread and faces can differ
  wsteel = _mat('wheel_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.4, 0.4), contrast=0.2, rough=0.35, smooth=True) if _vw else steel
  xr, xf = _rail_wheelsets(R, wb, g2, wsteel, black)
  # 15 Dec (b3 work vehicles form): each fit key on = the built part, off/absent = the old build
  vcoup_, vgear_, vbolt_, vdoor_ = (bool(F.get(k_, False)) for k_ in ('van_couplings', 'van_running_gear', 'van_bolts', 'van_doors'))
  def bolt_(p_, n_, r_=0.013, h_=0.012):   # a forged bolt head (domed, six-sided) standing out of a face along n_, set 2 mm in
    return _lathe(p_ - n_ * 0.002, n_, [(0.0, r_), (h_ * 0.45, r_), (h_ * 0.8, r_ * 0.7), (h_, r_ * 0.25)], black, seg=6)
  # underframe: solebars (1 cm into the body floor), headstocks, axleguards, axleboxes, leaf springs
  for sgn in (-1, 1): panel(V3((0, sgn * 0.95, zb0 + 0.01 - 0.15)), (Lb + 0.06, 0.08, 0.3), black, bevel=0.1)
  xe = _rail_ends(Lb, F.get('buffer_z', 0.95), red, black, steel, detail=vcoup_)
  for xa in (xr, xf):
    for sgn in (-1, 1):
      if vgear_:   # 15 Dec (b3 work vehicles form): the running gear as built. The axleguard is a W of two forged legs with
        # a tie bar under the box (the old solid plate hid the box); the axlebox has a hinged front cover with four bolts and
        # an oil lid; the spring is six graduated leaves cambered up to shoes under the solebar, clipped by a buckle that
        # sits on the box; the brake block is shaped to the tyre and hung from the solebar
        y_ = sgn * 0.93; ny_ = V3((0, sgn, 0)); ag_ = sgn * 0.982
        panel(V3((xa, y_, R)), (0.22, 0.05, 0.25), black, bevel=0.2)                                             # axlebox body
        panel(V3((xa, sgn * 0.961, R - 0.005)), (0.17, 0.014, 0.19), black, bevel=0.4)                            # front cover
        sbar(V3((xa - 0.06, sgn * 0.962, R + 0.098)), V3((xa + 0.06, sgn * 0.962, R + 0.098)), 0.011, black, sides=8)   # cover hinge
        for dx_ in (-0.06, 0.06):
          for dz_ in (-0.075, 0.055): bolt_(V3((xa + dx_, sgn * 0.968, R + dz_)), ny_, 0.011, 0.01)
        panel(V3((xa + 0.04, y_, R + 0.129)), (0.07, 0.035, 0.01), black, bevel=0.3)                              # oil lid
        zt_ = zb0 - 0.28
        for d_ in (-1, 1):   # axleguard legs, solebar to below the box, either side of it
          a_, b_ = V3((xa + d_ * 0.3, ag_, zt_ + 0.02)), V3((xa + d_ * 0.145, ag_, R - 0.16)); v_ = a_ - b_
          panel((a_ + b_) / 2, (0.06, 0.025, v_.length), black, pitch=math.atan2(v_.x, v_.z), bevel=0.15)
        panel(V3((xa, ag_, R - 0.17)), (0.38, 0.025, 0.04), black, bevel=0.2)                                     # tie bar
        th_, cb_ = 0.013, 0.035; zc_ = zb0 - 0.32 - cb_ - th_ / 2   # top leaf's middle; its ends bear in the shoes
        for k_ in range(6):   # leaves, longest on top
          hl_ = 0.55 - 0.08 * k_
          tube([V3((xa + hl_ * u_, y_, zc_ - k_ * th_ + cb_ * (hl_ * u_ / 0.55) ** 2)) for u_ in [i_ / 6 - 1 for i_ in range(13)]], th_ / 2 * 0.97, black, taper=0.0, seg=8, wide=5.2, tall=1.0)
        panel(V3((xa, y_, zc_ - 2.5 * th_)), (0.1, 0.082, 6 * th_ + 0.026 + (zc_ - 2.5 * th_ - R - 0.124 - (6 * th_ + 0.026) / 2) * 2), black, bevel=0.25)   # buckle, down onto the box
        for d_ in (-1, 1):   # spring shoes under the solebar, the top leaf's ends bearing in them
          panel(V3((xa + d_ * 0.55, y_, (zc_ + cb_ + th_ / 2 - 0.002 + zb0 - 0.28) / 2)), (0.1, 0.07, zb0 - 0.28 - (zc_ + cb_ + th_ / 2 - 0.002)), black, bevel=0.2)
        ac_ = math.pi if xa > 0 else 0.0; cw_ = V3((xa, 0, R))
        y0_ = sgn * g2 - 0.045; _hoop(cw_, V3((0, 1, 0)), R + 0.004, R + 0.065, y0_, y0_ + 0.09, wood, seg=72, a0=ac_ - 0.22, a1=ac_ + 0.22, bev=0.006)   # brake block
        xb_ = xa - math.copysign(R + 0.0845, xa); panel(V3((xb_, sgn * g2, R)), (0.04, 0.05, 0.07), black, bevel=0.2)   # block head to the beam
        ah_ = ac_ + 0.2 * (1 if ac_ > 0 else -1)
        top_ = V3((xa + (R + 0.035) * math.cos(ah_), sgn * g2, R - (R + 0.035) * math.sin(ah_)))
        xh_ = xa - math.copysign(0.44, xa); sbar(top_, V3((xh_, sgn * 0.875, zb0 - 0.27)), 0.014, black, sides=8)   # block hanger
        panel(V3((xh_, sgn * 0.895, zb0 - 0.24)), (0.06, 0.05, 0.1), black, bevel=0.2)                            # hanger bracket on the solebar
        continue
      panel(V3((xa, sgn * 0.93, R)), (0.22, 0.05, 0.25), black, bevel=0.2)                                   # axlebox (journal ends 3 mm short of it)
      panel(V3((xa, sgn * 0.975, (R - 0.18 + zb0 - 0.28) / 2)), (0.42, 0.03, zb0 - 0.28 - R + 0.18), black, bevel=0.1)   # axleguard plate to the solebar
      for k in range(4): panel(V3((xa, sgn * 0.93, R + 0.17 + k * 0.022)), (1.1 - k * 0.22, 0.07, 0.02), steel if k else black, bevel=0.2)   # leaf spring
      bpos = V3((xa - math.copysign(R + 0.035 + 0.004, xa), sgn * g2, R)); panel(bpos, (0.07, 0.09, 0.3), wood, bevel=0.2)   # brake block, 4 mm off the tread
    bx = xa - math.copysign(R + 0.035 + 0.004 + 0.035, xa); sbar(V3((bx - math.copysign(0.03, xa), -g2, R)), V3((bx - math.copysign(0.03, xa), g2, R)), 0.03, black, sides=10)   # brake beam
  if vgear_:   # brake rigging: a cross shaft under the floor carried in V hangers, worked by the hand lever, a crank at its
    # middle and a pull rod from it to each brake beam
    zsh_ = zb0 - 0.35; sbar(V3((-0.3, -1.0, zsh_)), V3((-0.3, 0.99, zsh_)), 0.025, black, sides=10)
    for sgn in (-1, 1):
      for d_ in (-1, 1): sbar(V3((-0.3 + d_ * 0.22, sgn * 0.95, zb0 - 0.285)), V3((-0.3 + d_ * 0.02, sgn * 0.95, zsh_)), 0.012, black, sides=6)
    panel(V3((-0.3, 0, zsh_ - 0.075)), (0.05, 0.03, 0.19), black, bevel=0.2)                                     # crank
    for xa in (xr, xf):
      bx_ = xa - math.copysign(R + 0.104, xa); sbar(V3((-0.3, 0, zsh_ - 0.15)), V3((bx_, 0, R)), 0.014, black, sides=8)   # pull rod
  lv0 = V3((-0.3, -1.03, zb0 - 0.3)); lv1 = V3((xr - 0.85, -1.05, 0.55))
  panel(V3((lv0.x, -1.005, lv0.z)), (0.1, 0.03, 0.12), black, bevel=0.2); sbar(lv0 + V3((0.05, 0, 0)), lv1, 0.018, black, sides=8)   # hand-brake lever on its fulcrum
  panel(V3((lv1.x + 0.2, -1.005, 0.62)), (0.04, 0.03, 0.3), black, bevel=0.2)                                  # pin rack
  feat('hand_brake', 'control', lv1, reach_from='stand', tags=['brake'], does='lever down and pinned: the blocks bear on the tyres')
  USE.append(('stand', lv1.x, -1.6, 0.0))   # feet on the ground beside the lever (was 0.95: hands 1.9 m up, reach FIX on p59)
  # body: plank box with an arched top, hollowed, two doorways
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (zb0 + zs + rise) / 2)); body = bpy.context.object
  body.scale = (Lb, Wb, zs + rise - zb0); bpy.ops.object.transform_apply(scale=True)
  Rr = (rise ** 2 + (Wb / 2) ** 2) / (2 * rise); zc = zs + rise - Rr
  bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Rr, depth=Lb + 0.2, location=(0, 0, zc), rotation=(0, math.pi / 2, 0)); _cut(body, bpy.context.object, 'INTERSECT')
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (zfl + zs + rise) / 2)); inner = bpy.context.object
  inner.scale = (Lb - 2 * tw, Wb - 2 * tw, zs + rise - zfl); bpy.ops.object.transform_apply(scale=True)
  bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Rr - tw, depth=Lb + 0.2, location=(0, 0, zc), rotation=(0, math.pi / 2, 0)); _cut(inner, bpy.context.object, 'INTERSECT')
  _cut(body, inner); dw = F.get('door_w', 1.6); dh = F.get('door_h', 2.0)
  boxes_cut(body, [((-dw / 2, s * Wb / 2 - 0.1, zfl), (dw / 2, s * Wb / 2 + 0.1, zfl + dh)) for s in (-1, 1)])
  pw_ = F.get('plank_w', 0.15); gd, gw = 0.004, 0.008; gr = []   # plank joints: shallow vee-grooves between the boards, sides and ends
  for s in (-1, 1):
    for k in range(1, int(Lb / pw_)): x_ = -Lb / 2 + k * pw_; gr.append(((x_ - gw / 2, s * Wb / 2 - gd if s > 0 else -Wb / 2 - 0.01, zb0 - 0.01), (x_ + gw / 2, Wb / 2 + 0.01 if s > 0 else -Wb / 2 + gd, zs + rise + 0.01)))
    for k in range(1, int(Wb / pw_)): y_ = -Wb / 2 + k * pw_; gr.append(((s * Lb / 2 - gd if s > 0 else -Lb / 2 - 0.01, y_ - gw / 2, zb0 - 0.01), (Lb / 2 + 0.01 if s > 0 else -Lb / 2 + gd, y_ + gw / 2, zs + rise + 0.01)))
  boxes_cut(body, gr)
  log_uv(body); finish(body, boards)
  # roof canvas: an arc 4 mm over the boards, overhanging the sides
  bm = bmesh.new(); hw = Wb / 2 + 0.06; a1 = math.asin(hw / (Rr + 0.008)); rows = []
  for x_ in (-Lb / 2 - 0.05, Lb / 2 + 0.05):
    rows.append([bm.verts.new(V3((x_, (Rr + 0.008) * math.sin(t_), zc + (Rr + 0.008) * math.cos(t_)))) for t_ in [-a1 + 2 * a1 * i / 40 for i in range(41)]])
  for i in range(40): bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
  me = bpy.data.meshes.new('roof'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('roof', me); bpy.context.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; md = o.modifiers.new('w', 'SOLIDIFY'); md.thickness = 0.008; md.offset = 0.0
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='w'); me.uv_layers.new(); log_uv(o); finish(o, canvas)
  # side strapping (clear of the door's run), sliding doors on rails, stops
  ls_ = dw + 0.1; trav = F.get('door_travel_m', 1.75); zl0 = zfl - 0.05; zl1 = zfl + dh + 0.05
  for sgn in (-1, 1):
    sd_ = 'left' if sgn > 0 else 'right'; yf = sgn * (Wb / 2 + 0.01)
    for x_ in (-Lb / 2 + 0.03, -2.1, -1.4, Lb / 2 - 0.03):
      panel(V3((x_, yf, (zb0 + zs) / 2)), (0.05, 0.02, zs - zb0 - 0.02), black, bevel=0.1)
      if vbolt_:   # 15 Dec (b3 work vehicles form): each strap bolted through the planks every 28 cm
        for k_ in range(8): bolt_(V3((x_, sgn * (Wb / 2 + 0.02), zb0 + 0.12 + k_ * (zs - zb0 - 0.24) / 7)), V3((0, sgn, 0)))
    yl = sgn * (Wb / 2 + 0.03 + 0.015)
    lf_ = panel(V3((0, yl, (zl0 + zl1) / 2)), (ls_, 0.03, zl1 - zl0), boards, bevel=0.1); yo_ = yl + sgn * 0.015
    boxes_cut(lf_, [((-ls_ / 2 + k * pw_ - gw / 2, min(yo_ + sgn * 0.01, yo_ - sgn * gd), zl0 - 0.01), (-ls_ / 2 + k * pw_ + gw / 2, max(yo_ + sgn * 0.01, yo_ - sgn * gd), zl1 + 0.01)) for k in range(1, int(ls_ / pw_) + 1) if k * pw_ < ls_ - 0.03])
    leaf = [lf_]
    for z_ in (zl0 + 0.15, (zl0 + zl1) / 2, zl1 - 0.15): leaf.append(panel(V3((0, yl + sgn * 0.02, z_)), (ls_ - 0.04, 0.01, 0.08), black, bevel=0.2))   # leaf straps
    hx = -ls_ / 2 + 0.12; leaf.append(sbar(V3((hx, yl + sgn * 0.025, zfl + 0.9)), V3((hx, yl + sgn * 0.065, zfl + 0.9)), 0.012, black, sides=6))
    leaf.append(sbar(V3((hx, yl + sgn * 0.065, zfl + 0.85)), V3((hx, yl + sgn * 0.065, zfl + 1.15)), 0.014, black, sides=8))   # grab handle
    zr_ = zl1 + 0.003 + 0.015
    if vdoor_:   # 15 Dec (b3 work vehicles form): the leaf hangs from two flanged rollers running on the rail (hanger plates
      # bolted to its top), its straps bolted through, and a hasp at the shut edge drops over a staple on the body
      ny_ = V3((0, sgn, 0))
      for x_ in (-ls_ / 2 + 0.2, ls_ / 2 - 0.2):
        leaf.append(panel(V3((x_, yl + sgn * 0.0205, (zl1 - 0.09 + zr_ + 0.066) / 2)), (0.07, 0.012, zr_ + 0.066 - zl1 + 0.09), black, bevel=0.2))
        leaf.append(disc(V3((x_, yl, zr_ + 0.016 + 0.05)), 0.05, 0.026, black, sides=20)); leaf.append(sbar(V3((x_, yl - 0.02, zr_ + 0.066)), V3((x_, yl + sgn * 0.03, zr_ + 0.066)), 0.012, black, sides=8))
        leaf.append(bolt_(V3((x_, yl + sgn * 0.0265, zl1 - 0.05)), ny_, 0.011, 0.01))
      for z_ in (zl0 + 0.15, (zl0 + zl1) / 2, zl1 - 0.15):
        for k_ in range(6): leaf.append(bolt_(V3((-ls_ / 2 + 0.08 + k_ * (ls_ - 0.16) / 5, yl + sgn * 0.025, z_)), ny_, 0.011, 0.009))
      zh_ = zfl + 0.45
      leaf.append(panel(V3((-ls_ / 2 + 0.06, yl + sgn * 0.02, zh_)), (0.2, 0.01, 0.05), black, bevel=0.2))       # hasp
      panel(V3((-ls_ / 2 - 0.03, sgn * (Wb / 2 + 0.02), zh_)), (0.035, 0.04, 0.05), black, bevel=0.2)            # staple on the body
    sbar(V3((-ls_ / 2 - 0.1, yl, zr_)), V3((ls_ / 2 + trav + 0.06, yl, zr_)), 0.015, steel, sides=10)          # door rail
    for x_ in (-ls_ / 2 - 0.08, ls_ / 2 + trav + 0.04): panel(V3((x_, sgn * (Wb / 2 + 0.03), zr_)), (0.04, 0.06, 0.03), black, bevel=0.2)
    panel(V3((-ls_ / 2 - 0.004 - 0.02, sgn * (Wb / 2 + 0.03), zfl + 1.0)), (0.04, 0.06, 0.2), black, bevel=0.2)   # door stop at the shut edge
    nm_ = 'door_%s' % sd_
    mover(nm_, 0, kind='door', objs=leaf, pivot=(0.0, yl, zr_), axis=(0, 0, 1), open_deg=0, slide=(trav, 0, 0))
    feat(nm_, 'openable', V3((hx, yl + sgn * 0.07, zfl + 1.0)), hinge=[1, 0, 0], slide=[trav, 0, 0], node=nm_, does='slides back along its rail to load the van')
    USE.append(('load', 0.0, sgn * (Wb / 2 + 0.6), zfl))
  USE.append(('cargo', 0.0, 0.0, zfl + 0.01))
  if vbolt_:   # ends: corner and middle straps, a diagonal brace between the middle pair, all bolted through the planks
    for sd_ in (-1, 1):
      xs_ = sd_ * (Lb / 2 + 0.01); nx_ = V3((sd_, 0, 0))
      for y_ in (-Wb / 2 + 0.035, -0.55, 0.55, Wb / 2 - 0.035):
        panel(V3((xs_, y_, (zb0 + zs) / 2)), (0.02, 0.05, zs - zb0 - 0.02), black, bevel=0.1)
        for k_ in range(8): bolt_(V3((xs_ + sd_ * 0.01, y_, zb0 + 0.12 + k_ * (zs - zb0 - 0.24) / 7)), nx_)
      p0_, p1_ = V3((xs_, -0.55 * sd_, zb0 + 0.25)), V3((xs_, 0.55 * sd_, zs - 0.45)); t_ = (p1_ - p0_).normalized()
      _rod(p0_ + t_ * 0.03, p1_ - t_ * 0.03, nx_.cross(t_), 0.05, 0.018, 0.05, 0.018, black, seg=8, swell=0.0)
      for f_ in (0.25, 0.5, 0.75): bolt_(p0_.lerp(p1_, f_) + nx_ * 0.009, nx_, 0.012, 0.01)
  if _vw:   # 15 Dec (b3 work vehicles, VAN_WEAR=0: the old van): a van in daily goods traffic. All in the shader, baked
    # into the atlas (no triangles): oxide paint faded in patches and rubbed through to grey wood on plank edges and
    # corners, chips low on the body, dirt packed in the board joints, rain runs down the sides from the roof edge and
    # road spray up from the solebars; rust bleeding from the iron strapping down the boards; the black ironwork rusting
    # at edges and low down; the roof canvas lapped in strips and weathered in patches; the wheel tyres bright on the
    # tread where the rail wears them, dark with oxide on their faces and inner edge
    paint_wear('van_boards', chips_z=(zb0, zb0 + 0.6), chip_col=(0.2, 0.16, 0.115), streaks_z=(zs + 0.03, zb0 + 0.55), rub=0.35,
               rub_col=(0.2, 0.16, 0.115), recess=0.55, dust=(0.05, 0.04, 0.03), mottle=0.3, rough_var=0.25, streak_scale=16.0)
    paint_wear('van_boards', streaks_z=(zb0 - 0.05, zb0 + 0.5), dust=(0.15, 0.125, 0.095), streak_scale=30.0)
    xst_ = (-Lb / 2 + 0.03, -2.1, -1.4, Lb / 2 - 0.03)
    def bleed_(n, L):
      g, X, Y, Z = _geo(n, L); tot = None
      for x_ in xst_:
        s_ = _smooth(n, L, _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', X, x_)), 0.035, 0.14, 1.0, 0.0); tot = s_ if tot is None else _mth(n, L, 'MAXIMUM', tot, s_)
      side = _smooth(n, L, _mth(n, L, 'ABSOLUTE', Y), Wb / 2 - 0.05, Wb / 2 - 0.01, 0.0, 1.0)
      run = _wz_noise(n, L, _wz_vec(n, L, X, Y, Z, 1.0, 1.0, 0.05), 40.0, 0.45, 0.62, 2.0)
      return _mth(n, L, 'MULTIPLY', _mth(n, L, 'MULTIPLY', tot, side), run)
    _wear_zone('van_boards', bleed_, (0.15, 0.055, 0.022))
    paint_wear('black_iron', chips_z=(0.2, 1.2), chip_col=(0.16, 0.065, 0.03), rub=0.4, rub_col=(0.14, 0.06, 0.028), recess=0.5,
               dust=(0.13, 0.1, 0.07), mottle=0.2, rough_var=0.25)
    paint_wear('buffer_red', rub=0.35, rub_col=(0.06, 0.05, 0.045), recess=0.4, dust=(0.13, 0.1, 0.07), mottle=0.2)
    paint_wear('roof_canvas', seams=[(0, 0.9, -Lb / 2, zs - 0.2, zs + rise + 0.2, 0.005)], recess=0.3, dust=(0.16, 0.15, 0.13), mottle=0.35, rough_var=0.2)
    def oxide_(n, L):   # off the tread: the tyre faces, the flange and the inner edge
      g, X, Y, Z = _geo(n, L); ny = n.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], ny.inputs[0])
      dx = _mth(n, L, 'MINIMUM', _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', X, xr)), _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', X, xf)))
      r_ = _mth(n, L, 'SQRT', _mth(n, L, 'ADD', _mth(n, L, 'MULTIPLY', dx, dx), _mth(n, L, 'MULTIPLY', _mth(n, L, 'SUBTRACT', Z, R), _mth(n, L, 'SUBTRACT', Z, R))))
      tread = _mth(n, L, 'MULTIPLY', _smooth(n, L, r_, R - 0.03, R - 0.012, 0.0, 1.0), _smooth(n, L, _mth(n, L, 'ABSOLUTE', ny.outputs['Y']), 0.45, 0.65, 1.0, 0.0))
      return _mth(n, L, 'SUBTRACT', 1.0, tread)
    _wear_zone('wheel_steel', oxide_, (0.075, 0.062, 0.05), rough=0.7)
    def rustw_(n, L):
      g, X, Y, Z = _geo(n, L); return _mth(n, L, 'MULTIPLY', oxide_(n, L), _wz_noise(n, L, g.outputs['Position'], 30.0, 0.5, 0.7))
    _wear_zone('wheel_steel', rustw_, (0.13, 0.06, 0.03), rough=0.85)


def _rail_underframe(Lb, zb0, R, g2, xs_, black, steel, wood):
  """solebars (1 cm into the body floor), axleguards, axleboxes, leaf springs, brake blocks 4 mm off the treads on beams"""
  for sgn in (-1, 1): panel(V3((0, sgn * 0.95, zb0 + 0.01 - 0.15)), (Lb + 0.06, 0.08, 0.3), black, bevel=0.1)
  for xa in xs_:
    for sgn in (-1, 1):
      panel(V3((xa, sgn * 0.93, R)), (0.22, 0.05, 0.25), black, bevel=0.2)
      panel(V3((xa, sgn * 0.975, (R - 0.18 + zb0 - 0.28) / 2)), (0.42, 0.03, zb0 - 0.28 - R + 0.18), black, bevel=0.1)
      for k in range(4): panel(V3((xa, sgn * 0.93, R + 0.17 + k * 0.022)), (1.1 - k * 0.22, 0.07, 0.02), steel if k else black, bevel=0.2)
      panel(V3((xa - math.copysign(R + 0.035 + 0.004, xa), sgn * g2, R)), (0.07, 0.09, 0.3), wood, bevel=0.2)
    bx = xa - math.copysign(R + 0.035 + 0.004 + 0.035 + 0.03, xa); sbar(V3((bx, -g2, R)), V3((bx, g2, R)), 0.03, black, sides=10)


def carriage():
  """era IV four-wheeled compartment carriage (original design): varnished wooden body with an arched roof, three
  compartments with facing upholstered benches, a hinged door each side of every compartment (droplight window,
  opening outward, shutting onto a stop bead), fixed side windows, beading split at every shut line, footboards, roof
  oil lamps over each compartment, rail wheelsets, sprung buffers and drawhooks"""
  R = F.get('wheel_r', 0.48); wb = F.get('wheelbase_m', 4.2); g2 = F.get('gauge_m', 1.435) / 2 + 0.035
  Lb = L_ - 0.96; Wb = F.get('body_w', 2.5); zb0 = F.get('body_z', 1.05); tw = 0.04; zfl = zb0 + tw; zs = zb0 + 2.25; rise = 0.3
  teak = _mat('carriage_teak', None, 'rough_wood', 1.0, target=tuple(F.get('paint', (0.11, 0.05, 0.022))), contrast=0.3, rough=0.38, spec=0.5)   # varnished wood: a soft sheen, not a mirror (a clear coat ghosted the sky)
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  red = _mat('buffer_red', None, 'rusty_painted_metal', 1.5, target=(0.16, 0.012, 0.01), contrast=0.1, rough=0.45)
  steel = _mat('bright_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.4, 0.4, 0.4), contrast=0.2, rough=0.35, smooth=True)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.2, 0.08), contrast=0.4, rough=0.3)
  canvas = _mat('roof_canvas', None, 'brown_leather', 2.0, target=(0.12, 0.12, 0.112), contrast=0.4, rough=0.85)
  cloth = _mat('seat_cloth', None, 'brown_leather', 4.0, target=(0.08, 0.02, 0.02), contrast=0.3, rough=0.9)
  bwood = _mat('brake_block', None, 'rough_wood', 1.0, target=(0.08, 0.05, 0.03), contrast=0.6, rough=0.7)
  glass = clear_glass('carriage_glass', (0.6, 0.62, 0.6))
  xr, xf = _rail_wheelsets(R, wb, g2, steel, black)
  _rail_underframe(Lb, zb0, R, g2, (xr, xf), black, steel, bwood)
  _rail_ends(Lb, F.get('buffer_z', 0.95), red, black, steel)
  # body shell with an arched top
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (zb0 + zs + rise) / 2)); body = bpy.context.object
  body.scale = (Lb, Wb, zs + rise - zb0); bpy.ops.object.transform_apply(scale=True)
  Rr = (rise ** 2 + (Wb / 2) ** 2) / (2 * rise); zc = zs + rise - Rr
  bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Rr, depth=Lb + 0.2, location=(0, 0, zc), rotation=(0, math.pi / 2, 0)); _cut(body, bpy.context.object, 'INTERSECT')
  bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, (zfl + zs + rise) / 2)); inner = bpy.context.object
  inner.scale = (Lb - 2 * tw, Wb - 2 * tw, zs + rise - zfl); bpy.ops.object.transform_apply(scale=True)
  bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=Rr - tw, depth=Lb + 0.2, location=(0, 0, zc), rotation=(0, math.pi / 2, 0)); _cut(inner, bpy.context.object, 'INTERSECT')
  _cut(body, inner)
  nc = F.get('compartments', 3); cl = (Lb - 2 * tw) / nc; xks = [-(Lb - 2 * tw) / 2 + cl * (k + 0.5) for k in range(nc)]
  dw, d0, d1 = F.get('door_w', 0.66), zb0 + 0.06, zb0 + 2.0; wz0, wz1 = zfl + 0.95, zfl + 1.62
  holes = []
  for xk in xks:
    for s in (-1, 1):
      for w0, w1 in ((xk - 0.88, xk - 0.46), (xk + 0.46, xk + 0.88)): holes.append(((w0, s * Wb / 2 - 0.1, wz0), (w1, s * Wb / 2 + 0.1, wz1)))
  boxes_cut(body, holes)
  body.data.materials.append(M[teak])   # before the doors are cut from it: a copy with no material bakes black
  for (lo, hi) in holes: panel(V3(((lo[0] + hi[0]) / 2, math.copysign(Wb / 2 - tw / 2, lo[1] + 0.1), (lo[2] + hi[2]) / 2)), (hi[0] - lo[0] - 0.004, 0.006, hi[2] - lo[2] - 0.004), glass, bevel=0.05)
  doors = []
  for xk in xks:
    for s in (-1, 1):
      lo, hi = (xk - dw / 2, s * Wb / 2 - tw - 0.01 if s > 0 else -Wb / 2 - 0.01, d0), (xk + dw / 2, Wb / 2 + 0.01 if s > 0 else -Wb / 2 + tw + 0.01, d1)
      doors.append((xk, s, cut_panel(body, 'door_%d_%s' % (xks.index(xk) + 1, 'left' if s > 0 else 'right'), lo, hi)))
  pw_, gd, gw = 0.12, 0.004, 0.008; zw_ = zfl + 0.85; gr = []   # matchboarding below the waist on the sides, full height on the ends
  for s in (-1, 1):
    for k in range(1, int(Lb / pw_)):
      x_ = -Lb / 2 + k * pw_
      if not any(abs(x_ - xk) < dw / 2 + 0.02 for xk in xks): gr.append(((x_ - gw / 2, Wb / 2 - gd if s > 0 else -Wb / 2 - 0.01, zb0 - 0.01), (x_ + gw / 2, Wb / 2 + 0.01 if s > 0 else -Wb / 2 + gd, zw_ - 0.03)))
    for k in range(1, int(Wb / pw_)): y_ = -Wb / 2 + k * pw_; gr.append(((Lb / 2 - gd if s > 0 else -Lb / 2 - 0.01, y_ - gw / 2, zb0 - 0.01), (Lb / 2 + 0.01 if s > 0 else -Lb / 2 + gd, y_ + gw / 2, zs + rise + 0.01)))
  boxes_cut(body, gr)
  log_uv(body); parts.append(body)
  # roof canvas over the arch
  bm = bmesh.new(); hw = Wb / 2 + 0.06; a1 = math.asin(hw / (Rr + 0.008)); rows = []
  for x_ in (-Lb / 2 - 0.05, Lb / 2 + 0.05):
    rows.append([bm.verts.new(V3((x_, (Rr + 0.008) * math.sin(t_), zc + (Rr + 0.008) * math.cos(t_)))) for t_ in [-a1 + 2 * a1 * i / 40 for i in range(41)]])
  for i in range(40): bm.faces.new((rows[0][i], rows[0][i + 1], rows[1][i + 1], rows[1][i]))
  me = bpy.data.meshes.new('roof'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('roof', me); bpy.context.collection.objects.link(o)
  bpy.context.view_layer.objects.active = o; md = o.modifiers.new('w', 'SOLIDIFY'); md.thickness = 0.008; md.offset = 0.0
  bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.ops.object.modifier_apply(modifier='w'); me.uv_layers.new(); log_uv(o); finish(o, canvas)
  # doors: droplight window, beading, handle; hinged on the fore edge, opening outward onto the footboard side
  for xk, s, d_ in doors:
    sd_ = 'left' if s > 0 else 'right'; k_ = xks.index(xk) + 1; nm_ = d_.name
    box_cut(d_, (xk - 0.24, s * Wb / 2 - 0.1, wz0), (xk + 0.24, s * Wb / 2 + 0.1, wz1))
    boxes_cut(d_, [((xk - dw / 2 + j * pw_ - gw / 2, Wb / 2 - gd if s > 0 else -Wb / 2 - 0.01, d0 - 0.01), (xk - dw / 2 + j * pw_ + gw / 2, Wb / 2 + 0.01 if s > 0 else -Wb / 2 + gd, zw_ - 0.03)) for j in range(1, int(dw / pw_) + 1) if 0.03 < j * pw_ < dw - 0.03]); log_uv(d_)
    objs = [d_, panel(V3((xk, s * (Wb / 2 - tw / 2), (wz0 + wz1) / 2)), (0.476, 0.006, wz1 - wz0 - 0.004), glass, bevel=0.05)]
    objs.append(panel(V3((xk, s * (Wb / 2 + 0.006), zw_)), (dw - 0.04, 0.012, 0.05), black, bevel=0.3))           # waist beading on the door
    hx = xk + dw / 2 - 0.08; objs.append(sbar(V3((hx, s * (Wb / 2 + 0.003), zw_ + 0.12)), V3((hx, s * (Wb / 2 + 0.05), zw_ + 0.12)), 0.012, brass, sides=8))
    objs.append(sbar(V3((hx - 0.05, s * (Wb / 2 + 0.05), zw_ + 0.12)), V3((hx + 0.03, s * (Wb / 2 + 0.05), zw_ + 0.12)), 0.012, brass, sides=8))   # lever handle
    xh = xk - dw / 2; yh = s * Wb / 2
    for z_ in (d0 + 0.3, d1 - 0.3): objs.append(sbar(V3((xh, yh, z_ - 0.07)), V3((xh, yh, z_ + 0.07)), 0.012, brass, sides=8))   # hinge knuckles on the hinge line
    mover(nm_, 0, kind='door', objs=objs, pivot=(xh, yh, (d0 + d1) / 2), axis=(0, 0, 1), open_deg=s * 95.0)
    feat(nm_, 'openable', V3((hx, s * (Wb / 2 + 0.06), zw_ + 0.12)), hinge=[0, 0, 1], node=nm_, does='compartment door: opens outward onto the footboard')
    panel(V3((xk + dw / 2 + 0.004 - 0.009, s * (Wb / 2 - tw - 0.003 - 0.008), (d0 + d1) / 2)), (0.03, 0.016, d1 - d0 - 0.1), teak, bevel=0.2)   # stop bead inside the latch edge
    panel(V3((hx + 0.16, s * (Wb / 2 + 0.03), zw_ + 0.2)), (0.02, 0.06, 0.02), brass, bevel=0.3); sbar(V3((hx + 0.16, s * (Wb / 2 + 0.06), zw_ - 0.1)), V3((hx + 0.16, s * (Wb / 2 + 0.06), zw_ + 0.5)), 0.011, brass, sides=8)   # grab rail beside the door
    panel(V3((hx + 0.16, s * (Wb / 2 + 0.03), zw_ - 0.1)), (0.02, 0.06, 0.02), brass, bevel=0.3)
  # waist beading on the body, split at every door's shut line
  edges = sorted([-Lb / 2 + 0.01] + [x_ for xk in xks for x_ in (xk - dw / 2 - 0.012, xk + dw / 2 + 0.012)] + [Lb / 2 - 0.01])
  for s in (-1, 1):
    for a_, b_ in zip(edges[0::2], edges[1::2]):
      if b_ - a_ > 0.05: panel(V3(((a_ + b_) / 2, s * (Wb / 2 + 0.006), zw_)), (b_ - a_ - 0.02 if abs(b_) > Lb / 2 - 0.02 or abs(a_) > Lb / 2 - 0.02 else b_ - a_, 0.012, 0.05), black, bevel=0.3)
    for z_, yo in ((zb0 - 0.2, 0.12), (zb0 - 0.5, 0.24)): panel(V3((0, s * (Wb / 2 + yo - 0.05), z_)), (Lb - 0.6, 0.22, 0.04), bwood, bevel=0.2)   # footboards
    for x_ in (-Lb / 2 + 0.4, 0.0, Lb / 2 - 0.4):
      sbar(V3((x_, s * (Wb / 2 + 0.23), zb0 - 0.5)), V3((x_, s * 0.95, zb0 - 0.05)), 0.015, black, sides=6)   # footboard irons to the solebar
  # compartments: partitions, facing benches, roof lamps
  for k_ in range(1, nc): panel(V3((-(Lb - 2 * tw) / 2 + cl * k_, 0, (zfl + zs) / 2)), (0.03, Wb - 2 * tw - 0.004, zs - zfl - 0.004), teak, bevel=0.1)
  for xk in xks:
    for sd in (-1, 1):
      xw = xk + sd * (cl / 2 - 0.015 - 0.003); xs_ = xw - sd * 0.27
      panel(V3((xs_, 0, zfl + 0.22)), (0.5, Wb - 2 * tw - 0.01, 0.44), teak, bevel=0.1)                       # bench base
      panel(V3((xs_, 0, zfl + 0.48)), (0.5, Wb - 2 * tw - 0.02, 0.08), cloth, bevel=0.35)                     # cushion
      panel(V3((xw - sd * 0.06, 0, zfl + 0.85)), (0.1, Wb - 2 * tw - 0.02, 0.65), cloth, bevel=0.3)           # back
      USE.append(('passenger', xs_, -0.55, zfl + 0.54)); USE.append(('passenger', xs_, 0.55, zfl + 0.54))
    lp = V3((xk, 0, zs + rise + 0.008 + 0.004))
    sbar(lp, lp + V3((0, 0, 0.16)), 0.09, black, sides=16); sbar(lp + V3((0, 0, 0.16)), lp + V3((0, 0, 0.2)), 0.11, black, sides=16)   # lamp pot on the roof
    feat('lamp_%d' % (xks.index(xk) + 1), 'light', V3((xk, 0, zs + rise - tw - 0.02)), dir=V3((0, 0, -1)), colour=[1.0, 0.8, 0.55], lumens=60, source='oil', tags=['light'])
  USE.append(('board', xks[0], Wb / 2 + 0.7, 0.02)); USE.append(('board', xks[0], -Wb / 2 - 0.7, 0.02))


def roller():
  """era V steam road roller (original design): a horizontal boiler with the smokebox carried on a headstock over the
  front roll, the split front roll in a fork that steers about a vertical pin (chain-steered from the footplate), two
  wide straked driving rolls on a rear axle under the firebox, a single cylinder on the boiler driving a crankshaft
  with a flywheel, an open footplate with the water tank under it and a coal bunker, a canopy on four posts"""
  black = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  paint = _mat('roller_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.05, 0.03, 0.02))), contrast=0.1, rough=0.4, spec=0.5, smooth=True)   # painted boiler plate: no scan relief
  red = _mat('wheel_red', None, 'rusty_painted_metal', 1.5, target=(0.14, 0.015, 0.01), contrast=0.1, rough=0.5)
  iron = _mat('roll_iron', None, 'metal_plate', 3.0, metal=1.0, target=(0.2, 0.2, 0.2), contrast=0.4, rough=0.55)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.2, 0.08), contrast=0.4, rough=0.3)
  smoke = _mat('smokebox_black', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.6, rough=0.85)
  wood = _mat('cab_wood', None, 'rough_wood', 1.0, target=(0.09, 0.05, 0.025), contrast=0.6, rough=0.5)
  coal = _mat('coal', None, 'rock_boulder_dry', 2.0, target=(0.015, 0.015, 0.015), contrast=0.8, rough=0.7)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.45), contrast=0.05, rough=0.1, smooth=True)
  Rf, wf, xf = F.get('front_r', 0.6), F.get('front_w', 1.1), F.get('front_x', 1.75)
  Rr, wr, xr, yr = F.get('rear_r', 0.8), F.get('rear_w', 0.45), F.get('rear_x', -1.3), F.get('rear_y', 0.8)
  zra = Rr + 0.012; zb, rb = F.get('boiler_z', 1.86), 0.42; zcr = F.get('canopy_z', 3.0)
  # rear driving rolls: wide straked rims on spokes, each its own mover on a fixed axle
  for sgn in (-1, 1):
    n0_ = len(parts); c_ = V3((xr, sgn * yr, zra))
    rim = sbar(c_ - V3((0, wr / 2, 0)), c_ + V3((0, wr / 2, 0)), Rr, iron, sides=72)
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=Rr - 0.035, depth=wr + 0.2, location=c_, rotation=(math.pi / 2, 0, 0)); _cut(rim, bpy.context.object)
    for k in range(12):   # strakes across the tread
      a = 2 * math.pi * k / 12; d_ = V3((math.cos(a), 0, math.sin(a)))
      o = panel(c_ + d_ * (Rr + 0.006), (0.05, wr - 0.02, 0.012), iron, bevel=0.3); o.data.transform(Matrix.Translation(c_ + d_ * (Rr + 0.006)) @ Matrix.Rotation(-a + math.pi / 2, 4, 'Y') @ Matrix.Translation(-(c_ + d_ * (Rr + 0.006)))); o.data.update()
    for k in range(10):
      a = 2 * math.pi * (k + 0.5) / 10; d_ = V3((math.cos(a), 0, math.sin(a)))
      sbar(c_ + d_ * 0.12, c_ + d_ * (Rr - 0.04), 0.03, red, sides=8)
    sbar(c_ - V3((0, 0.12, 0)), c_ + V3((0, 0.12, 0)), 0.14, red, sides=20)
    mover('wheel_rear_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
  sbar(V3((xr, -yr - 0.18, zra)), V3((xr, yr + 0.18, zra)), 0.06, black, sides=16)   # rear axle
  # firebox over the rear axle, hornplates down to the axle, boiler, smokebox on its headstock, chimney
  xfb0, xfb1 = xr - 0.42, xr + 0.42
  panel(V3((xr, 0, (0.95 + zb + 0.34) / 2)), (xfb1 - xfb0, 0.9, zb + 0.34 - 0.95), paint, bevel=0.08)
  for sgn in (-1, 1): panel(V3((xr, sgn * 0.5, (Rr - 0.05 + 1.0) / 2)), (0.5, 0.03, 1.0 - Rr + 0.05), black, bevel=0.1)
  xsb = xf - 0.3
  sbar(V3((xfb1 - 0.02, 0, zb)), V3((xsb + 0.02, 0, zb)), rb, paint, sides=48)
  for x_ in (xfb1 + 0.6, xfb1 + 1.3): sbar(V3((x_ - 0.02, 0, zb)), V3((x_ + 0.02, 0, zb)), rb + 0.012, brass, sides=48)
  sbar(V3((xsb, 0, zb)), V3((xf + 0.25, 0, zb)), rb + 0.04, smoke, sides=48)
  zhs0 = F.get('crosshead_z', Rf * 2 + 0.01) + 0.09 + 0.005
  sbar(V3((xf, 0, zhs0)), V3((xf, 0, zb - rb - 0.04 + 0.02)), 0.2, black, sides=24)   # headstock under the smokebox
  sbar(V3((xf + 0.1, 0, zb + rb)), V3((xf + 0.1, 0, zb + rb + 0.85)), 0.15, smoke, sides=32); sbar(V3((xf + 0.1, 0, zb + rb + 0.85)), V3((xf + 0.1, 0, zb + rb + 0.93)), 0.2, smoke, sides=32)
  lp = V3((xf + 0.25 + 0.003 + 0.07, 0.3, zb)); panel(lp, (0.14, 0.16, 0.2), black, bevel=0.2); panel(lp + V3((0.072, 0, 0)), (0.006, 0.11, 0.11), lens, bevel=0.3)
  feat('lamp_front', 'light', lp + V3((0.078, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.85, 0.6], lumens=60, source='oil', tags=['light'])
  # front roll in its fork, steering about the headstock pin
  zch = F.get('crosshead_z', Rf * 2 + 0.01); n1_ = len(parts)
  panel(V3((xf, 0, zch + 0.045)), (0.22, wf + 0.24, 0.09), black, bevel=0.1)
  for sgn in (-1, 1): panel(V3((xf, sgn * (wf / 2 + 0.07), (Rf + zch) / 2)), (0.16, 0.06, zch - Rf + 0.1), black, bevel=0.1)
  sbar(V3((xf, -(wf / 2 + 0.11), Rf)), V3((xf, wf / 2 + 0.11, Rf)), 0.05, black, sides=16)
  carried = parts[n1_:]
  n0_ = len(parts)
  sbar(V3((xf, -wf / 2, Rf)), V3((xf, wf / 2, Rf)), Rf, iron, sides=72)   # one drum
  for sgn in (-1, 1): sbar(V3((xf, sgn * (wf / 2), Rf)), V3((xf, sgn * (wf / 2 + 0.03), Rf)), 0.12, red, sides=20)
  mover('wheel_front', n0_, steer=(0, 0, 1), steer_pivot=(xf, 0, 0), suspended=False, carries=carried)
  # cylinder, crankshaft, flywheel
  panel(V3((xf - 0.85, 0, zb + rb + 0.12)), (0.6, 0.38, 0.28), paint, bevel=0.15)
  zk = zb + rb + 0.24; xk = xfb1 + 0.4
  for y_ in (-0.3, 0.2): panel(V3((xk, y_, (zb + rb - 0.05 + zk) / 2)), (0.12, 0.06, zk - zb - rb + 0.05), black, bevel=0.1)
  sbar(V3((xk, -0.675, zk)), V3((xk, 0.26, zk)), 0.045, iron, sides=16)
  fc = V3((xk, -0.62, zk)); ring(fc, 0.42, 0.05, black, seg=64, rseg=8)
  sbar(fc - V3((0, 0.04, 0)), fc + V3((0, 0.04, 0)), 0.1, black, sides=20)
  for k in range(6):
    a = 2 * math.pi * k / 6; d_ = V3((math.cos(a), 0, math.sin(a))); sbar(fc + d_ * 0.09, fc + d_ * 0.38, 0.022, black, sides=8)
  # footplate, tank under it, bunker, canopy
  zfp = F.get('footplate_z', 0.7)
  panel(V3(((xfb0 + 0.03 + xr - Rr - 0.04) / 2, 0, zfp - 0.0175)), (xfb0 + 0.03 - (xr - Rr - 0.04) + 0.02, 1.1, 0.035), black, bevel=0.1)
  xbk = xr - Rr - 0.65; panel(V3(((xr - Rr - 0.03 + xbk) / 2, 0, zfp - 0.015)), (xr - Rr - 0.03 - xbk, 1.9, 0.035), black, bevel=0.1)
  panel(V3(((xr - Rr - 0.08 + xbk + 0.05) / 2, 0, (0.3 + zfp - 0.036) / 2)), (xr - Rr - 0.13 - xbk, 1.2, zfp - 0.036 - 0.3), paint, bevel=0.08)   # water tank
  bc = V3((xbk + 0.2, 0.62, zfp + 0.5)); open_vessel(bc, (0.32, 0.4, 0.5), paint, wall=0.012)
  panel(V3((bc.x, bc.y, zfp + 0.07)), (0.28, 0.36, 0.1), coal, bevel=0.4)
  feat('coal_bunker', 'holder', bc, r=0.17, depth=0.45, does='coal, shovelled into the firebox')
  for x_, y_, z0_ in ((xbk + 0.03, 0.9, zfp), (xbk + 0.03, -0.9, zfp)): sbar(V3((x_, y_, z0_)), V3((x_, y_, zcr)), 0.03, black, sides=10)
  for sgn in (-1, 1):
    pb = V3((xk + 0.5, sgn * 0.5, zb))
    panel(V3((pb.x, sgn * 0.465, zb)), (0.08, 0.09, 0.08), black, bevel=0.2)                                  # post bracket on the boiler side
    sbar(V3((pb.x, sgn * 0.5, zb)), V3((pb.x, sgn * 0.5, zcr)), 0.03, black, sides=10)
  panel(V3(((xbk + xk + 0.7) / 2, 0, zcr + 0.012)), (xk + 0.7 - xbk + 0.1, 2.0, 0.024), paint, bevel=0.2)   # canopy sheet painted like the body (a black slab read as a hole from above)
  # crew controls
  xbp = xfb0 - 0.003
  fd0 = V3((xbp, 0, zfp + 0.6))
  fd_ = panel(fd0 + V3((-0.02, 0, 0)), (0.04, 0.34, 0.28), black, bevel=0.2); fh_ = sbar(fd0 + V3((-0.04, 0.1, 0)), fd0 + V3((-0.12, 0.1, 0)), 0.014, iron, sides=8)
  panel(V3((xbp - 0.015, -0.17 - 0.03 - 0.003, fd0.z)), (0.03, 0.06, 0.36), black, bevel=0.2)
  panel(V3((xbp - 0.015, 0.17 + 0.003 + 0.025, fd0.z)), (0.03, 0.05, 0.36), black, bevel=0.2)
  mover('fire_door', 0, kind='door', objs=[fd_, fh_], pivot=(xbp - 0.043, -0.17, fd0.z), axis=(0, 0, 1), open_deg=95.0)
  feat('fire_door', 'openable', fd0 + V3((-0.05, 0.1, 0)), hinge=[0, 0, 1], node='fire_door', reach_from='driver', does='swings open to fire the box')
  rg = V3((xbp, 0.25, zb + 0.15)); sbar(rg, rg + V3((-0.1, 0, 0)), 0.022, iron, sides=8); sbar(rg + V3((-0.1, 0, 0)), rg + V3((-0.1, -0.3, -0.1)), 0.016, iron, sides=8)
  feat('regulator', 'control', rg + V3((-0.1, -0.28, -0.1)), reach_from='driver', does='opens steam to the cylinder')
  rv0 = V3((xbp - 0.35, 0.4, zfp + 0.01)); rv1 = rv0 + V3((0.1, 0, 0.8)); sbar(rv0, rv1, 0.018, iron, sides=8); sbar(rv1, rv1 + V3((0, 0, 0.07)), 0.026, wood, sides=10)
  feat('reverser', 'control', rv1 + V3((0, 0, 0.05)), reach_from='driver', does='forward and back')
  sw = V3((xbp - 0.3, -0.5, zfp + 0.85)); ring(sw, 0.2, 0.014, black, seg=32, rseg=6, axis='x')
  sbar(sw, sw + V3((0.12, 0, 0)), 0.02, black, sides=8); sbar(sw + V3((0.12, 0, 0)), V3((xbp + 0.02, -0.5, zfp + 0.3)), 0.02, black, sides=8)
  sbar(V3((xbp + 0.02, -0.545, zfp + 0.3)), V3((xf - 1.0, -0.545, zfp + 0.3)), 0.02, iron, sides=8)   # steering shaft along the side to the chain barrel
  sbar(V3((xf - 1.0, -0.6, zfp + 0.3)), V3((xf - 1.0, -0.48, zfp + 0.3)), 0.06, black, sides=16)
  sbar(V3((xf - 1.0, -0.5, zfp + 0.36)), V3((xf - 1.0, -0.3, zb - rb + 0.06)), 0.02, black, sides=8)   # barrel hanger to the boiler
  feat('steering_wheel', 'control', sw + V3((0, 0, 0.2)), reach_from='driver', does='chain steering: winds the front roll round')
  bk = V3((xbk + 0.25, -0.45, zfp + 0.9)); sbar(bk + V3((0, 0, -0.85)), bk, 0.025, black, sides=10); sbar(bk, bk + V3((0, 0.12, 0)), 0.012, black, sides=8)
  feat('hand_brake', 'control', bk + V3((0, 0.1, 0)), reach_from='driver', tags=['brake'], does='screw brake on the rear rolls')
  wh = V3((xr, 0.2, zb + 0.34)); sbar(wh, wh + V3((0, 0, 0.12)), 0.02, brass, sides=8); sbar(wh + V3((0, 0, 0.12)), wh + V3((0, 0, 0.3)), 0.045, brass, sides=16)
  feat('whistle', 'sound', wh + V3((0, 0, 0.25)), cue='ship_whistle', does='steam whistle on the firebox')
  USE.append(('driver', xbp - 0.5, 0.0, zfp + 0.95)); USE.append(('board', xbk + 0.3, -1.4, 0.02))


# ---------------------------------------------------------------------------------------------------------- lifeboat
def lifeboat():
  """era VII all-weather rescue lifeboat (original design, Turnwater's own; the opening storm): a 14 m deep-V planing
  hull with hard chines and spray rails, a flared bow and a flat transom, twin screws behind a protecting keel; a
  watertight wheelhouse with a raked screen (its closed volume and the weight low in the hull make the boat right itself
  from any capsize: vehicles/stability.py measures it), a tripod mast with radar, lights and a blue beacon; an open aft
  deck for survivors with a towing post, a foredeck locker and an engine hatch. Inside: four shock seats at the console
  (helm, navigator, radio, doctor), survivor benches. Working parts: the aft watertight door swings out on its hinges,
  the foredeck locker lid and the engine hatch lift."""
  L2, HB = 7.1, F.get('half_beam', 2.3)
  hullp = _mat('hull_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('paint', (0.012, 0.04, 0.045))), contrast=0.1, rough=0.3, spec=0.5, smooth=True)
  _hp, _lp = F.get('paint', (0.012, 0.04, 0.045)), F.get('paint_low', (0.12, 0.03, 0.02))
  _boot(M[hullp], F.get('boot_z', 0.95), tuple(0.03 * t / max(c, 1e-3) for t, c in zip(_lp, _hp)))   # antifouling below the boot line
  yel = _mat('house_yellow', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('house_paint', (0.62, 0.42, 0.03))), contrast=0.05, rough=0.25, spec=0.5, smooth=True)
  white = _mat('roof_white', None, 'rusty_painted_metal', 1.5, target=(0.6, 0.6, 0.57), contrast=0.08, rough=0.35, smooth=True)
  deckp = _mat('deck_grip', None, 'metal_plate', 2.0, target=(0.09, 0.095, 0.09), contrast=0.35, rough=0.8)
  steel = _mat('stainless', None, 'metal_plate', 3.0, metal=1.0, target=(0.55, 0.55, 0.55), contrast=0.1, rough=0.25, smooth=True)
  black = _mat('black_rubber', None, 'brown_leather', 6.0, target=(0.025, 0.025, 0.025), contrast=0.3, rough=0.7)
  bronze = _mat('prop_bronze', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.33, 0.14), contrast=0.1, rough=0.3, smooth=True)
  glass = clear_glass('wheelhouse_glass', (0.55, 0.6, 0.6))
  seatm = _mat('seat_vinyl', None, 'brown_leather', 4.0, target=(0.03, 0.035, 0.045), contrast=0.4, rough=0.5)
  grey = _mat('console_grey', None, 'metal_plate', 3.0, target=(0.1, 0.105, 0.11), contrast=0.2, rough=0.5)
  screen = _mat('screen_glass', None, 'metal_plate', 3.0, target=(0.01, 0.015, 0.02), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  lensb = _mat('beacon_lens', None, 'metal_plate', 3.0, target=(0.02, 0.06, 0.4), contrast=0.0, rough=0.08, smooth=True)
  orange = _mat('buoy_orange', None, 'rusty_painted_metal', 2.0, target=(0.6, 0.15, 0.02), contrast=0.05, rough=0.5)

  # ---- hull: one loft of hard-chine sections (straight V bottom, a small spray-chine step, flared topsides, cambered deck)
  def zk(x): return 0.32 + 1.25 * max(0.0, (x - 3.2) / (L2 - 3.2)) ** 2          # canoe-body keel line: the forefoot sweeps up
  def zsh(x): return 2.0 + 0.5 * max(0.0, x / L2) ** 1.7                           # sheer: rises to the bow
  def hbd(x):                                                                       # deck half-breadth
    if x < -1.0: return HB - 0.22 * ((-1.0 - x) / (L2 - 1.0)) ** 2
    s = min(1.0, (x + 1.0) / (L2 + 1.0)); return HB * max(0.0, 1.0 - s ** 2.2) ** 0.75   # a fine, sharp entry: the sections close to the stem
  def dead(x): return math.radians(18.0 + 22.0 * max(0.0, x / L2) ** 1.5)        # deadrise: 18 deg aft, a fine entry forward
  def chine(x): hc = 0.86 * hbd(x); return hc, zk(x) + hc * math.tan(dead(x))
  def deck_z(x, y): hd = hbd(x); return zsh(x) + 0.06 * (1.0 - min(1.0, (y / max(hd, 1e-3)) ** 2))
  def ring_(x):
    zb = zk(x); hc, zc = chine(x); hd = hbd(x); zd = zsh(x); st = []
    for k in range(1, 7): t = k / 6; st.append((x, 0.02 + (hc - 0.02) * t, zb + (zc - zb) * t))
    st.append((x, hc + 0.035, zc + 0.012))
    for k in range(1, 8): t = k / 7; st.append((x, hc + 0.035 + (hd - hc - 0.035) * t ** 1.5, zc + 0.012 + (zd - zc - 0.012) * t))
    top = [(x, hd * (1 - 2 * j / 10), deck_z(x, hd * (1 - 2 * j / 10))) for j in range(1, 10)]
    return st + top + [(x, -y_, z_) for (_, y_, z_) in st[::-1]]
  xs_ = [-L2 + 0.25 * k for k in range(int((L2 + 5.0) / 0.25) + 1)] + [5.0 + 0.1 * k for k in range(1, 21)] + [7.05, 7.08]
  hull = _loft([ring_(x) for x in xs_], hullp, 'hull')
  for (xc_, nm_) in ((4.3, 'fore'), (-5.3, 'aft')):   # wells under the hatches (rope locker forward, engine access aft)
    w_ = (0.62 if nm_ == 'fore' else 1.0) - 0.03   # 15 mm inside the coaming: flush walls were coplanar with its inner faces
    box_cut(hull, (xc_ - w_ / 2, -w_ / 2, deck_z(xc_, 0) - 0.55), (xc_ + w_ / 2, w_ / 2, deck_z(xc_, 0) + 0.5))
  # stem bar and keel (protects the screws when she takes the ground), spray rails along each chine
  bm = bmesh.new(); prof = [(-5.6, 0.0), (2.6, 0.0), (3.9, zk(3.9) + 0.06), (L2 - 0.02, zk(L2 - 0.02) + 0.04), (L2 - 0.02, zsh(L2) - 0.05), (L2 + 0.03, zsh(L2) - 0.05), (L2 + 0.03, zk(L2) - 0.01), (3.6, zk(3.6) - 0.02), (-5.6, 0.37)]
  vs_ = [bm.verts.new(V3((x_, -0.04, z_))) for x_, z_ in prof] + [bm.verts.new(V3((x_, 0.04, z_))) for x_, z_ in prof]; n_ = len(prof)   # a slim stem bar on the sharp bow
  bm.faces.new(vs_[:n_][::-1]); bm.faces.new(vs_[n_:])
  for i in range(n_): bm.faces.new((vs_[i], vs_[(i + 1) % n_], vs_[n_ + (i + 1) % n_], vs_[n_ + i]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('keel'); bm.to_mesh(me); bm.free()
  kl = bpy.data.objects.new('keel', me); bpy.context.collection.objects.link(kl); log_uv(kl); finish(kl, hullp)
  for sgn in (-1, 1):
    pts = []
    for x_ in [-L2 + 0.02 + 0.5 * k for k in range(27)]:
      hc, zc = chine(x_); pts.append(V3((x_, sgn * (hc + 0.03), zc + 0.0)))
    stube(pts, 0.03, hullp, seg=8, sub=2)
    # rubbing fender along the deck edge, black rubber D-section, from the transom round toward the bow
    fp = [V3((x_, sgn * (hbd(x_) + 0.035), zsh(x_) - 0.12)) for x_ in [-L2 + 0.05 + 0.5 * k for k in range(25)]]
    stube(fp, 0.07, black, seg=10, sub=2)
  # twin screws on shafts with P-brackets, rudders behind them
  for sgn in (-1, 1):
    yc, zc_, rp = sgn * 0.75, 0.28, 0.24; hz = zk(-5.9) + 0.75 * math.tan(dead(-5.9)) + 0.04
    sbar(V3((-5.75, yc, zc_)), V3((-3.4, yc, hz + 0.25)), 0.035, steel, sides=10)
    sbar(V3((-5.55, yc, zc_ + 0.02)), V3((-5.55, yc, hz + 0.1)), 0.03, bronze, sides=8)            # P-bracket strut
    sbar(V3((-6.0, yc, zc_)), V3((-5.75, yc, zc_)), 0.06, bronze, sides=16)                       # hub
    for k in range(4):
      a = 2 * math.pi * k / 4 + 0.4; d_ = V3((0, math.cos(a), math.sin(a)))
      b_ = panel(V3((-5.88, yc, zc_)) + d_ * (rp * 0.55), (0.1, 0.012, rp * 0.85), bronze, bevel=0.4)
      b_.data.transform(Matrix.Translation(V3((-5.88, yc, zc_))) @ Matrix.Rotation(a - math.pi / 2, 4, 'X') @ Matrix.Rotation(0.5, 4, 'Z') @ Matrix.Translation(-V3((-5.88, yc, zc_)))); b_.data.update()
    hr = zk(-6.55) + 0.75 * math.tan(dead(-6.55)) + 0.06
    panel(V3((-6.55, yc, (0.12 + hr) / 2)), (0.42, 0.04, hr - 0.12), hullp, bevel=0.3)
    sbar(V3((-6.45, yc, hr - 0.05)), V3((-6.45, yc, hr + 0.3)), 0.03, steel, sides=8)              # rudder stock

  # ---- wheelhouse: a closed, watertight house (rounded roof edges, raked screen), hollow, real glass in the windows
  xa, xf, zw0, zr = -3.3, 2.6, 1.98, 4.25; hw = HB - 0.55; rr, rb_ = 0.28, 0.04; RK = 0.55
  def wsec(x):
    pts = []
    for (cy, cz, r_, a0) in ((hw - rb_, zw0 + rb_, rb_, -90), (hw - rr, zr - rr, rr, 0), (-hw + rr, zr - rr, rr, 90), (-hw + rb_, zw0 + rb_, rb_, 180)):
      for k in range(7): a = math.radians(a0 + 90 * k / 6); pts.append((x, cy + r_ * math.cos(a), cz + r_ * math.sin(a)))
    return pts
  house = _loft([wsec(xa + (xf - xa) * k / 24) for k in range(25)], yel, 'wheelhouse')
  def rake(x, z): return -RK * max(0.0, z - zw0) / (zr - zw0) * min(1.0, max(0.0, (x - (xf - 0.9)) / 0.9)) ** 1.5
  for v in house.data.vertices: v.co.x += rake(v.co.x, v.co.z)
  md = house.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.03; md.offset = -1; bpy.context.view_layer.objects.active = house; bpy.ops.object.modifier_apply(modifier='sh')
  zg0, zg1 = 3.05, 3.92; holes = []
  # raked screen: real glass laid on the front, three panes behind it with two mullions of house skin between
  scols = [((xf + 1.0, -1.42 + 2.84 * k / 12), (-1, 0)) for k in range(13)]
  skin_sheet(house, scols, zg0 - 0.04, zg1 + 0.04, 5, 0.003, glass, 0.012, 'screen')
  for y0_, y1_ in ((-1.36, -0.5), (-0.43, 0.43), (0.5, 1.36)): holes.append(((xf - 1.0, y0_, zg0), (xf + 0.5, y1_, zg1)))
  for sgn in (-1, 1):   # side windows: three each side, glass set just inside the skin
    for x0_, x1_ in ((-2.7, -1.55), (-1.35, -0.2), (0.0, 1.15)):
      holes.append(((x0_, sgn * hw - 0.2, zg0), (x1_, sgn * hw + 0.2, zg1)))
      panel(V3(((x0_ + x1_) / 2, sgn * (hw - 0.033), (zg0 + zg1) / 2)), (x1_ - x0_ + 0.06, 0.008, zg1 - zg0 + 0.06), glass, bevel=0.05)   # 1 mm into the skin's inner face
  boxes_cut(house, holes)
  # aft watertight door: cut from the aft wall (a high sill above the deck), a stop flange inside all round its opening
  dlo, dhi = (xa - 0.1, -0.42, 2.34), (xa + 0.1, 0.42, 4.02)
  dr = cut_panel(house, 'aft_door', dlo, dhi); n0_ = len(parts)
  panel(V3((xa - 0.008, -0.25, 3.2)), (0.024, 0.05, 0.16), steel, bevel=0.3)                       # dog handle outside
  sbar(V3((xa - 0.03, -0.25, 3.12)), V3((xa - 0.03, -0.25, 3.28)), 0.012, steel, sides=8)
  mover('aft_door', n0_, kind='door', objs=[dr] + parts[n0_:], pivot=(xa, 0.42, 3.2), axis=(0, 0, 1), open_deg=-100)
  feat('aft_door', 'openable', V3((xa - 0.02, 0.0, 3.2)), hinge=[0, 0, 1], node='aft_door', does='watertight door: dogged shut at sea, the boat rights herself with it closed')
  # stop flange inside: bars 3 mm behind the door's inner face lapping 2 cm over the opening (the door shuts against
  # them), each held to the wall by a backing strip set into the skin outside the door's outline
  for (c_, s_, bk_) in (((xa + 0.043, 0.0, 2.345), (0.02, 0.92, 0.05), ((xa + 0.032, 0.0, 2.33), (0.016, 0.92, 0.024))),
                        ((xa + 0.043, 0.0, 4.01), (0.02, 0.92, 0.05), ((xa + 0.032, 0.0, 4.025), (0.016, 0.92, 0.024))),
                        ((xa + 0.043, 0.43, 3.18), (0.02, 0.06, 1.62), ((xa + 0.032, 0.447, 3.18), (0.016, 0.04, 1.62))),
                        ((xa + 0.043, -0.43, 3.18), (0.02, 0.06, 1.62), ((xa + 0.032, -0.447, 3.18), (0.016, 0.04, 1.62)))):
    panel(V3(c_), s_, steel, bevel=0.2); panel(V3(bk_[0]), bk_[1], steel, bevel=0.2)
  panel(V3((xa - 0.16, 0.0, (deck_z(xa - 0.16, 0) + 2.3) / 2 + 0.0)), (0.3, 1.0, 2.3 - deck_z(xa - 0.16, 0) + 0.02), deckp, bevel=0.1)   # step up to the sill
  panel(V3(((xa + xf) / 2 + 0.05, 0, zr + 0.015)), (xf - xa - 0.9, 2 * hw - 0.5, 0.04), white, bevel=0.3)   # roof panel, white (keeps the cabin cool)

  # ---- inside: console under the screen, four shock seats, survivor benches
  zfl = deck_z(0, 0)
  panel(V3((2.0, 0, (zfl + 2.98) / 2)), (0.5, 2.9, 2.98 - zfl), grey, bevel=0.05)
  rd = V3((1.74, -0.3, 2.95)); panel(rd, (0.03, 0.42, 0.3), screen, bevel=0.2)
  feat('radar_display', 'control', rd + V3((-0.02, 0, 0)), reach_from='drive', does='radar and chart plotter')
  vh = V3((1.74, -1.15, 2.9)); panel(vh, (0.04, 0.3, 0.14), screen, bevel=0.2)
  feat('radio', 'sound', vh + V3((-0.03, 0, 0)), cue='radio', reach_from='drive', does='VHF and the coastguard channel')
  wc = V3((1.68, -0.7, 2.82)); ring(wc, 0.22, 0.016, black, seg=32, rseg=6, axis='x'); sbar(wc, wc + V3((0.07, 0, 0)), 0.025, steel, sides=10)
  feat('helm_wheel', 'control', wc, reach_from='drive', tags=['helm'], does='hydraulic steering to both rudders')
  for k, yy in enumerate((-0.32, -0.18)):
    p_ = V3((1.9, yy, 2.98)); sbar(p_, p_ + V3((-0.12, 0, 0.18)), 0.012, steel, sides=8); disc(p_ + V3((-0.12, 0, 0.2)), 0.03, 0.04, black, sides=12)
  feat('throttles', 'control', V3((1.8, -0.25, 3.12)), reach_from='drive', does='twin throttles and gear, one to each engine')
  seats = {}
  for nm_, sx, sy in (('drive', 1.3, -0.7), ('passenger', 1.3, 0.7), ('passenger2', -0.1, -0.7), ('passenger3', -0.1, 0.7)):
    zs_ = deck_z(sx, sy); sbar(V3((sx, sy, zs_ - 0.02)), V3((sx, sy, zs_ + 0.42)), 0.05, steel, sides=12)
    panel(V3((sx, sy, zs_ + 0.5)), (0.5, 0.5, 0.12), seatm, bevel=0.3); panel(V3((sx - 0.27, sy, zs_ + 0.95)), (0.1, 0.5, 0.8), seatm, bevel=0.3)
    seats[nm_] = V3((sx, sy, zs_ + 0.56))
  USE.append(('drive', *seats['drive'])); USE.append(('passenger', *seats['passenger'])); USE.append(('passenger', *seats['passenger2'])); USE.append(('passenger', *seats['passenger3']))
  for sgn in (-1, 1):   # survivor benches along the sides aft
    zb_ = deck_z(-2.1, sgn * 1.4); panel(V3((-2.1, sgn * 1.42, zb_ + 0.22)), (1.5, 0.46, 0.44), seatm, bevel=0.1)
    USE.append(('passenger', -2.4, sgn * 1.42, zb_ + 0.47)); USE.append(('passenger', -1.8, sgn * 1.42, zb_ + 0.47))

  # ---- mast: tripod on the roof aft, radar scanner, masthead light, blue beacon, whip aerials; searchlight forward
  mb = V3((-1.9, 0, zr)); mt = V3((-1.9, 0, zr + 1.75))
  for a_ in (0, 2.1, 4.2):
    sbar(mb + V3((0.5 * math.cos(a_), 0.9 * math.sin(a_), 0.02)), mt, 0.04, white, sides=10)
  panel(mt + V3((0, 0, 0.05)), (0.3, 0.3, 0.08), white, bevel=0.2)
  panel(mt + V3((0, 0, 0.13)), (0.14, 1.6, 0.1), white, bevel=0.3)                                   # radar scanner bar
  ml = mt + V3((0.35, 0, -0.35)); panel(ml + V3((-0.2, 0, 0)), (0.4, 0.06, 0.06), white, bevel=0.2); panel(ml, (0.07, 0.09, 0.1), lensw, bevel=0.2)
  feat('masthead_light', 'light', ml + V3((0.04, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=500, source='led')
  bc = mt + V3((0, 0, 0.42)); sbar(mt + V3((0, 0, 0.15)), bc, 0.03, white, sides=8); disc(bc + V3((0, 0, 0.06)), 0.07, 0.12, lensb, sides=16)
  feat('blue_beacon', 'light', bc + V3((0, 0, 0.06)), dir=V3((0, 1, 0)), colour=[0.1, 0.3, 1.0], lumens=800, source='led', tags=['light', 'rescue'], does='flashing blue: a rescue craft on service')
  for sgn in (-1, 1): sbar(V3((-2.9, sgn * 0.9, zr + 0.02)), V3((-2.9, sgn * 0.9, zr + 2.6)), 0.012, white, sides=6)   # whip aerials
  sl = V3((1.7, 0.0, zr + 0.3)); sbar(V3((1.7, 0, zr)), sl - V3((0, 0, 0.1)), 0.05, white, sides=10)
  sbar(sl - V3((0.14, 0, 0)), sl + V3((0.14, 0, 0)), 0.12, white, sides=20); disc(sl + V3((0.145, 0, 0)), 0.11, 0.01, lensw, sides=20, axis='x')
  feat('searchlight', 'light', sl + V3((0.155, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.92], lumens=40000, source='led', does='turned from the helm to find people in the water')
  sr = V3((1.2, 0.0, zr + 0.12)); sbar(V3((1.2, 0, zr)), sr, 0.06, white, sides=12); disc(sr + V3((0, 0, 0.06)), 0.1, 0.1, black, sides=16)
  feat('siren', 'sound', sr + V3((0, 0, 0.08)), cue='siren', does='two-tone horn for traffic and the harbour')
  for sgn, ln, nm_ in ((1, lensr, 'port_light'), (-1, lensg, 'starboard_light')):   # sidelights on the house sides, forward
    p_ = V3((1.9, sgn * (hw + 0.02), 3.98)); panel(p_, (0.2, 0.05, 0.12), white, bevel=0.2); panel(p_ + V3((0.0, sgn * 0.03, 0)), (0.12, 0.012, 0.07), ln, bevel=0.2)
    feat(nm_, 'light', p_ + V3((0.0, sgn * 0.04, 0)), dir=V3((0.3, sgn, 0)).normalized(), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=150, source='led')
  stp = V3((-L2 - 0.02, 0, zsh(-L2) - 0.3)); panel(stp, (0.05, 0.14, 0.09), white, bevel=0.2); panel(stp + V3((-0.03, 0, 0)), (0.012, 0.09, 0.06), lensw, bevel=0.2)
  feat('stern_light', 'light', stp + V3((-0.04, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=150, source='led')

  # ---- deck: guard rails round the foredeck and side decks, towing post and bollards aft, hatches
  for sgn in (-1, 1):
    xs__ = [xa + 0.3 + 0.9 * k for k in range(int((5.9 - xa - 0.3) / 0.9) + 1)]
    top_ = []
    for x_ in xs__:
      y_ = sgn * (hbd(x_) - 0.1); z_ = deck_z(x_, y_); sbar(V3((x_, y_, z_ - 0.02)), V3((x_, y_, z_ + 0.85)), 0.02, steel, sides=8); top_.append(V3((x_, y_, z_ + 0.85)))
    stube(top_, 0.025, steel, seg=8, sub=2); stube([p_ - V3((0, 0, 0.42)) for p_ in top_], 0.016, steel, seg=8, sub=2)
    for x_ in (-6.6, -4.2):   # bollards on the aft deck
      y_ = sgn * (hbd(x_) - 0.3); z_ = deck_z(x_, y_); sbar(V3((x_, y_, z_ - 0.02)), V3((x_, y_, z_ + 0.28)), 0.08, steel, sides=16); disc(V3((x_, y_, z_ + 0.29)), 0.11, 0.03, steel, sides=16)
    bw_ = [V3((x_, sgn * (hbd(x_) - 0.05), deck_z(x_, sgn * (hbd(x_) - 0.05)))) for x_ in [-L2 + 0.1 + 0.4 * k for k in range(9)]]
    for p_ in bw_: sbar(p_ - V3((0, 0, 0.02)), p_ + V3((0, 0, 0.7)), 0.025, steel, sides=8)
    stube([p_ + V3((0, 0, 0.7)) for p_ in bw_], 0.03, steel, seg=8, sub=2)
  tp = V3((-6.4, 0, deck_z(-6.4, 0))); sbar(tp - V3((0, 0, 0.02)), tp + V3((0, 0, 0.75)), 0.12, steel, sides=20); sbar(tp + V3((0, -0.3, 0.55)), tp + V3((0, 0.3, 0.55)), 0.04, steel, sides=10)
  feat('towing_post', 'control', tp + V3((0, 0, 0.6)), does='tow line made fast here to bring a disabled boat home')
  for xc_, w_, nm_, od_ in ((4.3, 0.62, 'fore_hatch', -100), (-5.3, 1.0, 'engine_hatch', 100)):
    z0_ = deck_z(xc_, 0) - 0.05; zt_ = z0_ + 0.22; t_ = 0.04
    for (c_, s_) in (((xc_ - w_ / 2 - t_ / 2, 0, (z0_ + zt_) / 2), (t_, w_ + 2 * t_ - 0.006, zt_ - z0_)), ((xc_ + w_ / 2 + t_ / 2, 0, (z0_ + zt_) / 2), (t_, w_ + 2 * t_ - 0.006, zt_ - z0_)),
                     ((xc_, w_ / 2 + t_ / 2, (z0_ + zt_ - 0.006) / 2), (w_ + 0.02, t_, zt_ - 0.006 - z0_)), ((xc_, -w_ / 2 - t_ / 2, (z0_ + zt_ - 0.006) / 2), (w_ + 0.02, t_, zt_ - 0.006 - z0_))):   # side pieces run into the ends, tops 6 mm lower (no shared faces)
      panel(V3(c_), s_, hullp, bevel=0.1)
    n0_ = len(parts); lid = panel(V3((xc_, 0, zt_ + 0.003 + 0.02)), (w_ + 2 * t_, w_ + 2 * t_, 0.04), yel if nm_ == 'fore_hatch' else hullp, bevel=0.15)
    ex_ = (w_ / 2 + t_) * (1 if od_ < 0 else -1)
    panel(V3((xc_ - ex_ * 0.6, 0, zt_ + 0.06)), (0.06, 0.2, 0.03), steel, bevel=0.3)                  # handle at the free edge
    mover(nm_, n0_, kind='door', pivot=(xc_ - ex_, 0, zt_ + 0.003), axis=(0, 1, 0), open_deg=od_)
    feat(nm_, 'openable', V3((xc_, 0, zt_ + 0.03)), hinge=[0, 1, 0], node=nm_, does='rope and fender locker' if nm_ == 'fore_hatch' else 'engine room access (watertight, dogged)')
  # lifebuoy in its bracket on the aft rail of the house
  lb = V3((xa - 0.055, 1.05, 3.3)); ring(lb, 0.3, 0.05, orange, seg=32, rseg=10, axis='x'); panel(lb + V3((0.035, 0, 0.3)), (0.05, 0.12, 0.08), steel, bevel=0.2)
  feat('lifebuoy', 'openable', lb + V3((-0.05, 0, 0.3)), hinge=[1, 0, 0], does='thrown to a person in the water')
  USE.append(('board', -6.0, 1.0, deck_z(-6.0, 1.0))); USE.append(('door', xa - 0.4, 0.0, deck_z(xa - 0.4, 0)))


# -------------------------------------------------------------------------------------------------------- helicopter
def helicopter():
  """era VII light utility helicopter (original design, Turnwater's own): a rounded cabin pod with a wide curved
  windscreen, flat cabin sides, hinged pilot doors and sliding cabin doors on both sides, an engine and gearbox
  cowling on the roof under a four-blade main rotor, a tapered tail boom with a stabiliser, a swept fin and a two-blade
  tail rotor on its left side, skids on arched cross tubes. Inside: two pilot seats with cyclic, collective and pedals,
  an instrument panel, a rear bench for three. Working parts: both rotors spin (motion check sweeps every blade's
  whole disc), the pilot doors swing out on their front hinges, the cabin doors slide aft."""
  paint = _mat('heli_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.58, 0.58, 0.57))), contrast=0.0, rough=0.15, spec=1.0, smooth=True)
  stripe = _mat('heli_stripe', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('stripe', (0.03, 0.12, 0.13))), contrast=0.0, rough=0.15, spec=1.0, smooth=True)
  glass = clear_glass('heli_glass', (0.55, 0.6, 0.62))
  dark = _mat('dark_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.035), contrast=0.3, rough=0.5)
  blade = _mat('blade_grey', None, 'metal_plate', 3.0, target=(0.06, 0.065, 0.07), contrast=0.1, rough=0.35, smooth=True)
  steel = _mat('skid_alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.5), contrast=0.1, rough=0.3, smooth=True)
  seatm = _mat('seat_fabric', None, 'rough_linen', 2.0, target=(0.05, 0.05, 0.055), contrast=0.6, rough=0.8)
  floor_ = _mat('cabin_floor', None, 'rough_linen', 3.0, target=(0.06, 0.06, 0.06), contrast=0.5, rough=0.8)
  screen = _mat('screen_glass', None, 'metal_plate', 3.0, target=(0.01, 0.015, 0.02), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  W0 = 0.78; XN = 2.8
  def hw(x):
    if x > 1.2: return W0 * math.sqrt(max(0.0, 1.0 - ((x - 1.2) / (XN - 1.2)) ** 2))
    if x < -1.4: return W0 - 0.38 * min(1.0, (-1.4 - x) / 0.8) ** 1.3
    return W0
  def zb(x):
    if x > 1.4: return 0.5 + 0.5 * ((x - 1.4) / (XN - 1.4)) ** 2
    if x < -1.4: return 0.5 + 0.75 * min(1.0, (-1.4 - x) / 0.8) ** 1.5
    return 0.5
  def zt(x):
    if x > 0.8: return 2.15 - 0.95 * ((x - 0.8) / (XN - 0.8)) ** 1.6
    if x < -1.6: return 2.15 - 0.25 * min(1.0, (-1.6 - x) / 0.6)
    return 2.15
  def sec(x):
    w_, b_, t_ = max(hw(x), 0.02), zb(x), zt(x); h_ = t_ - b_; rt = min(0.32, 0.45 * w_, 0.45 * h_); rb = min(0.16, 0.45 * w_, 0.3 * h_); pts = []
    for (cy, cz, r_, a0) in ((w_ - rb, b_ + rb, rb, -90), (w_ - rt, t_ - rt, rt, 0), (-w_ + rt, t_ - rt, rt, 90), (-w_ + rb, b_ + rb, rb, 180)):
      for k in range(7): a = math.radians(a0 + 90 * k / 6); pts.append((x, cy + r_ * math.cos(a), cz + r_ * math.sin(a)))
    return pts
  xs_ = [-2.2 + 0.1 * k for k in range(9)] + [-1.4 + 0.2 * k for k in range(14)] + [1.4 + 0.1 * k for k in range(13)] + [2.7, 2.75, 2.78]
  body = _loft([sec(x) for x in xs_], paint, 'body')
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.025; md.offset = -1; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')
  holes = []
  # windscreen: real glass laid over the curved nose, one wide opening behind it
  skin_sheet(body, [((4.0, -0.66 + 1.32 * k / 12), (-1, 0)) for k in range(13)], 1.28, 2.07, 7, 0.003, glass, 0.01, 'windscreen')
  holes.append(((1.0, -0.6, 1.32), (3.2, 0.6, 2.03)))
  panel(V3((2.75, 0, 1.0)), (0.08, 0.5, 0.04), dark, bevel=0.3)   # chin trim under the screen
  # cabin door openings both sides (sliding leaves outside the skin cover them)
  for sgn in (-1, 1): holes.append(((-1.25, sgn * W0 - 0.2, 0.65), (0.35, sgn * W0 + 0.2, 1.95)))
  boxes_cut(body, holes)
  # pilot doors: cut from the flat side skin, a window in each, hinged on the front edge, swing out
  for sgn, sd in ((1, 'left'), (-1, 'right')):
    lo_ = (0.55, sgn * W0 - 0.3 if sgn > 0 else -W0 - 0.3, 0.68); hi_ = (1.15, W0 + 0.3 if sgn > 0 else -W0 + 0.3, 1.95)
    d_ = cut_panel(body, 'pilot_door_' + sd, lo_, hi_); n0_ = len(parts)
    box_cut(d_, (0.63, -2, 1.22), (1.07, 2, 1.86))
    panel(V3((0.85, sgn * (W0 - 0.013), 1.54)), (0.5, 0.008, 0.7), glass, bevel=0.05)
    panel(V3((0.66, sgn * (W0 + 0.012), 1.15)), (0.1, 0.02, 0.03), dark, bevel=0.3)        # handle
    mover('pilot_door_' + sd, n0_, kind='door', objs=[d_] + parts[n0_:], pivot=(1.15, sgn * W0, 1.3), axis=(0, 0, 1), open_deg=-sgn * 95)
    # stop bead inside the aft jamb: 3 mm behind the door's inner face, lapping 2.5 cm over it; held by a backing strip
    # set into the skin aft of the door's outline (the skin's inner face is the door's plane)
    yi_ = sgn * (W0 - 0.025 - 0.003 - 0.006); panel(V3((0.565, yi_, 1.25)), (0.05, 0.012, 0.95), dark, bevel=0.2)   # flat part of the side only (the skin turns in above 1.83 m)
    panel(V3((0.533, sgn * (W0 - 0.027), 1.25)), (0.022, 0.016, 0.95), dark, bevel=0.2)
    feat('pilot_door_' + sd, 'openable', V3((0.85, sgn * (W0 + 0.01), 1.3)), hinge=[0, 0, 1], node='pilot_door_' + sd, does='hinged at the front, swings out')
    # sliding cabin door: a leaf outside the skin lapping the opening, a window, a stop block at its shut edge, a top track
    yl = sgn * (W0 + 0.004 + 0.0125); n0_ = len(parts)
    lf = panel(V3((-0.45, yl, 1.3)), (1.68, 0.025, 1.36), paint, bevel=0.1)
    box_cut(lf, (-1.05, -2, 1.25), (0.15, 2, 1.85)); panel(V3((-0.45, yl, 1.55)), (1.26, 0.008, 0.66), glass, bevel=0.05)
    panel(V3((0.25, yl + sgn * 0.016, 1.15)), (0.12, 0.01, 0.03), dark, bevel=0.3)
    mover('cabin_door_' + sd, n0_, kind='door', pivot=(0.39, yl, 1.3), axis=(0, 0, 1), open_deg=0.0, slide=(-1.5, 0, 0))
    feat('cabin_door_' + sd, 'openable', V3((-0.45, yl + sgn * 0.015, 1.3)), hinge=[1, 0, 0], node='cabin_door_' + sd, does='slides aft on its track: the cabin opens wide for a stretcher')
    panel(V3((0.405, sgn * (W0 + 0.012), 1.3)), (0.026, 0.03, 0.2), dark, bevel=0.2)                # stop block at the shut edge
    panel(V3((-1.0, sgn * (W0 + 0.004), 2.0)), (2.8, 0.012, 0.022), dark, bevel=0.2)                # top track
  # stripe along the lower side (split at the door shut lines)
  for sgn in (-1, 1):
    for x0_, x1_ in ((-2.0, -1.33), (1.2, 2.2)):
      panel(V3(((x0_ + x1_) / 2, sgn * (hw((x0_ + x1_) / 2) + 0.001), 0.78)), (x1_ - x0_, 0.006, 0.08), stripe, bevel=0.2)
  # cabin: floor, seats, controls, panel
  panel(V3((0.0, 0, 0.6)), (2.6, 1.46, 0.03), floor_, bevel=0.1)
  seats = {}
  for nm_, sx, sy in (('pilot', 0.85, -0.38), ('copilot', 0.85, 0.38), ('passenger', -0.9, -0.45), ('passenger2', -0.9, 0.0), ('passenger3', -0.9, 0.45)):
    w_ = 0.44 if nm_.startswith('pass') else 0.48
    panel(V3((sx, sy, 0.78)), (0.46, w_ - 0.04, 0.34), dark, bevel=0.1); panel(V3((sx, sy, 0.98)), (0.48, w_, 0.08), seatm, bevel=0.3)
    panel(V3((sx - 0.28, sy, 1.35)), (0.08, w_, 0.7), seatm, bevel=0.3); seats[nm_] = V3((sx, sy, 1.03))
  USE.append(('pilot', *seats['pilot'])); USE.append(('copilot', *seats['copilot']))
  for k in ('passenger', 'passenger2', 'passenger3'): USE.append(('passenger', *seats[k]))
  ip = V3((1.62, 0, 1.25)); panel(ip, (0.08, 1.3, 0.36), dark, bevel=0.1); panel(ip + V3((0.05, 0, 0.2)), (0.24, 1.36, 0.05), dark, bevel=0.2)   # panel + glare shield
  for yy in (-0.38, 0.0, 0.38): panel(ip + V3((-0.045, yy, 0.02)), (0.012, 0.26, 0.2), screen, bevel=0.2)
  feat('instrument_panel', 'control', ip + V3((-0.05, -0.38, 0.02)), reach_from='pilot', does='flight and engine displays')
  feat('radio', 'sound', ip + V3((-0.05, 0.0, -0.12)), cue='radio', reach_from='pilot', does='intercom and air band radio')
  panel(V3((1.45, 0, 0.82)), (0.3, 0.3, 0.42), dark, bevel=0.2)                                     # centre pedestal
  for sgn, nm_ in ((-1, 'pilot'), (1, 'copilot')):
    y_ = sgn * 0.38; sbar(V3((1.22, y_, 0.6)), V3((1.26, y_, 1.25)), 0.016, dark, sides=8); disc(V3((1.26, y_, 1.27)), 0.025, 0.08, dark, axis='z', sides=10)
    for dy in (-0.09, 0.09): panel(V3((1.5, y_ + dy, 0.68)), (0.16, 0.08, 0.02), steel, bevel=0.3)
  feat('cyclic', 'control', V3((1.26, -0.38, 1.27)), reach_from='pilot', does='tilts the rotor disc: pitch and roll')
  feat('pedals', 'control', V3((1.5, -0.38, 0.69)), reach_from='pilot', does='tail rotor pitch: yaw')
  sbar(V3((0.95, -0.02, 0.85)), V3((0.6, -0.02, 1.0)), 0.018, dark, sides=8)
  feat('collective', 'control', V3((0.6, -0.02, 1.0)), reach_from='pilot', does='blade pitch: climb and descend, throttle twist grip')
  # roof: engine and gearbox cowling, intakes, exhausts, mast and hub
  cw = panel(V3((-0.75, 0, 2.3)), (2.3, 1.0, 0.5), paint, bevel=0.3)
  for sgn in (-1, 1):
    panel(V3((-0.2, sgn * 0.5, 2.33)), (0.5, 0.01, 0.16), dark, bevel=0.2)                          # intake grille
    sbar(V3((-1.7, sgn * 0.32, 2.35)), V3((-2.05, sgn * 0.4, 2.48)), 0.07, steel, sides=14)          # exhaust
  sbar(V3((0, 0, 2.5)), V3((0, 0, 2.74)), 0.07, steel, sides=16)                                      # mast
  # main rotor: hub and four blades, its own node; spins about the mast
  R = F.get('rotor_r', 5.4); n0_ = len(parts); hub = V3((0, 0, 2.74))
  disc(hub, 0.2, 0.12, steel, axis='z', sides=24); disc(hub + V3((0, 0, 0.09)), 0.1, 0.06, steel, axis='z', sides=16)
  for k in range(4):
    a = math.radians(45 + 90 * k); d_ = V3((math.cos(a), math.sin(a), 0))
    sbar(hub + d_ * 0.12, hub + d_ * 0.45, 0.045, steel, sides=10)                                    # grip
    b_ = panel(hub + V3(((0.4 + R) / 2, 0, 0.01)), (R - 0.4, 0.28, 0.035), blade, bevel=0.45)          # laid along +x, then turned to its azimuth
    b_.data.transform(Matrix.Translation(hub) @ Matrix.Rotation(a, 4, 'Z') @ Matrix.Translation(-hub)); b_.data.update()
  mr = mover('main_rotor', n0_, kind='rotor', pivot=tuple(hub), axis=(0, 0, 1)); mr['rpm'] = F.get('rotor_rpm', 400)
  feat('main_rotor', 'openable', hub + V3((0, 0, 0.12)), hinge=[0, 0, 1], node='main_rotor', does='four-blade main rotor: lift and control')
  # tail boom (tapered), stabiliser, fin, tail rotor, tail skid
  bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.14, radius2=0.3, depth=5.9, location=(-4.65, 0, 1.8), rotation=(0, math.radians(90), 0)); bm_ = bpy.context.object
  log_uv(bm_); finish(bm_, paint)
  for sgn in (-1, 1):
    panel(V3((-5.8, sgn * 0.62, 1.82)), (0.45, 1.0, 0.05), paint, bevel=0.4)
    tp_ = V3((-5.8, sgn * 1.12, 1.82)); panel(tp_, (0.3, 0.04, 0.2), paint, bevel=0.3)                 # end plate
    panel(tp_ + V3((0.1, sgn * 0.025, 0)), (0.06, 0.012, 0.05), lensr if sgn > 0 else lensg, bevel=0.2)
    feat('nav_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', tp_ + V3((0.1, sgn * 0.035, 0)), dir=V3((0.2, sgn, 0)).normalized(), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=100, source='led')
  bm = bmesh.new(); prof = [(-6.9, 1.7), (-7.3, 2.6), (-7.62, 2.62), (-7.5, 1.85), (-7.46, 1.25), (-7.22, 1.22), (-7.0, 1.6)]
  vs_ = [bm.verts.new(V3((x_, -0.04, z_))) for x_, z_ in prof] + [bm.verts.new(V3((x_, 0.04, z_))) for x_, z_ in prof]; n_ = len(prof)
  bm.faces.new(vs_[:n_][::-1]); bm.faces.new(vs_[n_:])
  for i in range(n_): bm.faces.new((vs_[i], vs_[(i + 1) % n_], vs_[n_ + (i + 1) % n_], vs_[n_ + i]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('fin'); bm.to_mesh(me); bm.free()
  fn = bpy.data.objects.new('fin', me); bpy.context.collection.objects.link(fn); log_uv(fn); finish(fn, paint)
  tl = V3((-7.63, 0, 2.3)); panel(tl, (0.03, 0.05, 0.08), lensw, bevel=0.2)
  feat('tail_light', 'light', tl + V3((-0.02, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=80, source='led')
  sbar(V3((-7.3, 0.0, 1.27)), V3((-7.62, 0.0, 1.12)), 0.025, steel, sides=8)                       # tail skid
  trc = V3((-7.3, 0.33, 2.15)); sbar(V3((-7.3, 0.03, 2.15)), V3((-7.3, 0.25, 2.15)), 0.07, paint, sides=16)   # tail gearbox
  n0_ = len(parts); sbar(V3((-7.3, 0.24, 2.15)), trc + V3((0, 0.03, 0)), 0.05, steel, sides=12)
  for k in range(2):
    a = math.radians(75 + 180 * k); d_ = V3((math.cos(a), 0, math.sin(a)))   # parked near upright (clear of the ground crew's heads)
    b_ = panel(trc + d_ * 0.47, (0.66, 0.02, 0.13), blade, bevel=0.45)
    b_.data.transform(Matrix.Translation(trc + d_ * 0.47) @ Matrix.Rotation(-a, 4, 'Y') @ Matrix.Translation(-(trc + d_ * 0.47))); b_.data.update()
  tr = mover('tail_rotor', n0_, kind='rotor', pivot=tuple(trc), axis=(0, 1, 0)); tr['rpm'] = F.get('tail_rpm', 2200)
  feat('tail_rotor', 'openable', trc + V3((0, 0.04, 0)), hinge=[0, 1, 0], node='tail_rotor', does='two-blade tail rotor: holds the heading against the main rotor torque')
  # lights: red beacon on the cowling, landing light under the nose
  bc = V3((-1.6, 0, 2.55)); disc(bc + V3((0, 0, 0.04)), 0.06, 0.08, lensr, axis='z', sides=16)
  feat('beacon', 'light', bc + V3((0, 0, 0.05)), dir=V3((0, 1, 0)), colour=[1.0, 0.05, 0.03], lumens=400, source='led', does='red anti-collision beacon, on while the rotors turn')
  ll = V3((2.3, 0, 0.72)); disc(ll, 0.08, 0.04, lensw, axis='x', sides=16)
  feat('landing_light', 'light', ll + V3((0.03, 0, 0)), dir=V3((1, 0, -0.3)).normalized(), colour=[1.0, 0.97, 0.92], lumens=6000, source='led')
  # skids on arched cross tubes
  for sgn in (-1, 1):
    stube([V3((-1.7, sgn * 1.15, 0.045)), V3((1.5, sgn * 1.15, 0.045)), V3((1.85, sgn * 1.15, 0.11)), V3((2.02, sgn * 1.15, 0.3))], 0.04, steel, seg=12, sub=4)
  for x_ in (0.9, -0.9):
    stube([V3((x_, -1.15, 0.06)), V3((x_, -1.02, 0.4)), V3((x_, -0.6, 0.53)), V3((x_, 0.6, 0.53)), V3((x_, 1.02, 0.4)), V3((x_, 1.15, 0.06))], 0.035, steel, seg=10, sub=4)
  for sgn in (-1, 1):   # boarding steps on the rear cross tube
    panel(V3((-0.9, sgn * 0.95, 0.42)), (0.2, 0.22, 0.02), dark, bevel=0.3)
  USE.append(('board', -0.45, 1.25, 0.05)); USE.append(('board', -0.45, -1.25, 0.05))


# ----------------------------------------------------------------------------------------------------------- balloon
def balloon():
  """era IV gas balloon (original design, Turnwater's own): a spherical envelope of varnished cotton gores filled with
  coal gas, held in a hemp net whose meshes run down past the equator into leading lines to a wooden load ring; the
  wicker basket hangs from the ring on eight ropes. A spring valve at the crown (pulled open from the basket by the valve
  line through the open neck) lets gas out to descend; sand ballast bags hang on the basket rim to climb; a trail rope
  and a grapnel for landing. Lift is measured from the built envelope (fit), so the gas, not the ground, holds it up."""
  RS = F.get('envelope_r', 7.5); ZC = F.get('envelope_z', 12.6); ZR = 3.2; ZB = 1.05
  silk = _mat('envelope_cotton', None, 'rough_linen', 0.5, target=tuple(F.get('envelope', (0.42, 0.3, 0.13))), contrast=0.6, rough=0.45, spec=0.5)   # varnished: a soft sheen
  hemp = _mat('hemp_cord', None, 'hessian_230', 0.3, target=(0.25, 0.19, 0.11), contrast=0.7, rough=0.8)
  M[hemp]['tw_texel'] = 0.3   # ~1 km of cord: plain, thin; at full density it took the atlas from the envelope
  wick = _mat('wicker', None, 'hessian_230', 0.25, target=(0.3, 0.2, 0.09), contrast=0.9, rough=0.75)
  ash = _mat('ash_wood', None, 'rough_wood', 1.0, target=(0.2, 0.13, 0.07), contrast=0.6, rough=0.6)
  sack = _mat('sand_sack', None, 'hessian_230', 0.5, target=(0.33, 0.27, 0.17), contrast=0.8, rough=0.85)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.3, 0.2, 0.08), contrast=0.3, rough=0.3)
  iron = _mat('black_iron', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.5, rough=0.6)
  # envelope: one closed surface (fabric has no thickness worth a voxel), gores marked by seams; a crown hole for the valve
  bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=RS, location=(0, 0, ZC)); env = bpy.context.object
  # the crown opening: the sphere's top fan of faces removed (a boolean cut of a closed sphere leaves a tube wall and a
  # floor inside it, which the valve flap ran into); the opening's edge is the first ring of vertices
  bm = bmesh.new(); bm.from_mesh(env.data); top_v = max(bm.verts, key=lambda v: v.co.z); bmesh.ops.delete(bm, geom=[top_v], context='VERTS')
  bm.to_mesh(env.data); bm.free(); env.data.update()
  log_uv(env); finish(env, silk)
  hv = RS * math.cos(math.radians(90 - 180 / 32)) * math.cos(math.pi / 48) - 0.005; zt_ = ZC + RS * math.sin(math.radians(90 - 180 / 32))   # the opening's inscribed radius and height
  # neck (appendix): an open fabric sleeve under the envelope that the valve line runs through
  zn = ZC - RS
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.45, depth=1.1, location=(0, 0, zn - 0.3)); nk = bpy.context.object
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.43, depth=1.4, location=(0, 0, zn - 0.3)); _cut(nk, bpy.context.object)
  log_uv(nk); finish(nk, silk)
  # valve: a brass seat ring at the crown, the flap (its own panel) hinged on one edge opening down into the envelope,
  # a cross-bar spider over it that the flap shuts against, springs; the valve line hangs from the flap to the basket
  def hring(c_, R_, r_, m_, seg=40, rseg=8):   # a ring lying flat (ring() stands in the x-z plane)
    o_ = ring(c_, R_, r_, m_, seg=seg, rseg=rseg); o_.data.transform(Matrix.Translation(c_) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-c_)); o_.data.update(); return o_
  hring(V3((0, 0, zt_ - 0.02)), hv + 0.02, 0.035, brass)
  hring(V3((0, 0, zt_ - 0.015)), hv + 0.12, 0.012, brass, rseg=6)
  for k in range(4):   # spider bars over the valve, their feet on the seat ring
    a = math.pi / 4 + k * math.pi / 2; d_ = V3((math.cos(a), math.sin(a), 0))
    sbar(V3((0, 0, zt_ + 0.06)), d_ * (hv + 0.02) + V3((0, 0, zt_ - 0.005)), 0.012, brass, sides=8)
  disc(V3((0, 0, zt_ + 0.06)), 0.05, 0.03, brass, axis='z', sides=12)
  # the flap sits inside, under the seat ring, lapping it by 5 cm: gas pressure and the springs hold it up against the
  # ring (3 mm shut gap); the line pulls it down and open
  zf_ = zt_ - 0.068; rf_ = hv + 0.04
  n0_ = len(parts); disc(V3((0, 0, zf_)), rf_, 0.02, ash, axis='z', sides=32)
  sbar(V3((0.0, 0, zf_ - 0.005)), V3((0.0, 0, zt_ - 0.6)), 0.006, hemp, sides=6)                   # valve line's top end on the flap
  mover('valve', n0_, kind='door', pivot=(-rf_, 0, zf_), axis=(0, 1, 0), open_deg=25)   # a clack valve: opens a hand's breadth, enough to vent
  sbar(V3((0, 0, zt_ - 0.62)), V3((0, 0, zn - 0.6)), 0.006, hemp, sides=6)                          # the line on down through the gas and the neck
  feat('valve', 'openable', V3((0, 0, zt_ + 0.01)), hinge=[0, 1, 0], node='valve', does='opened from the basket by the valve line: lets gas out to descend')
  # net: meridian cords over the upper hemisphere and down to 25 deg below the equator, rings of mesh between them; then
  # the leading lines run straight from the net's lower edge to the load ring
  NM = 16; lat_lo = math.radians(-25)
  def sp(lat, lon, off=0.03): return V3((math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat))) * (RS + off) + V3((0, 0, ZC))
  # a diamond-mesh net: two families of cords spiralling opposite ways, each crossing one mesh width per step of
  # latitude, from the girdle (25 deg below the equator) up to the crown ring
  NC = 32; lat_hi = math.radians(80); steps = 11; shift = steps * 2 * math.pi / NC
  for fam in (1, -1):
    for k in range(NC):
      lon0 = 2 * math.pi * k / NC
      pts = [sp(lat_lo + (lat_hi - lat_lo) * j / 40, lon0 + fam * shift * j / 40, 0.015 if fam > 0 else 0.03) for j in range(41)]
      stube(pts, 0.009, hemp, seg=5, sub=1)
  def hring2(z_, R_, r_, seg=96):
    o_ = ring(V3((0, 0, z_)), R_, r_, hemp, seg=seg, rseg=5); c_ = V3((0, 0, z_)); o_.data.transform(Matrix.Translation(c_) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-c_)); o_.data.update()
  hring2(ZC + math.sin(lat_lo) * (RS + 0.04), math.cos(lat_lo) * (RS + 0.04), 0.016)                  # girdle: the net's lower edge, where the leading lines take the load
  hring2(ZC + math.sin(math.radians(81)) * (RS + 0.04), math.cos(math.radians(81)) * (RS + 0.04), 0.014, seg=48)   # crown ring
  # load ring (bent ash, bound) and the leading lines to it
  lr = ring(V3((0, 0, ZR)), 0.5, 0.035, ash, seg=48, rseg=8); c_ = V3((0, 0, ZR)); lr.data.transform(Matrix.Translation(c_) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-c_)); lr.data.update()
  for k in range(NM):
    lon = 2 * math.pi * k / NM; p0 = sp(lat_lo, lon); p1 = V3((0.5 * math.cos(lon), 0.5 * math.sin(lon), ZR + 0.01))
    sbar(p0, p1, 0.012, hemp, sides=6)
  # basket: wicker walls and floor, ash rim and runners, rope loops; hung from the ring on eight ropes
  BX, BY = 1.3, 1.3
  open_vessel(V3((0, 0, ZB)), (BX, BY, ZB - 0.08), wick, wall=0.03)
  for sgn in (-1, 1):
    panel(V3((0, sgn * (BY / 2 - 0.25), 0.035)), (BX + 0.1, 0.09, 0.07), ash, bevel=0.3)           # runners under the floor (tops sunk 2 cm into its weave)
  for (c_, s_) in (((0, BY / 2 + 0.015, ZB + 0.02), (BX + 0.08, 0.06, 0.05)), ((0, -BY / 2 - 0.015, ZB + 0.02), (BX + 0.08, 0.06, 0.05)),
                   ((BX / 2 + 0.015, 0, ZB + 0.02), (0.06, BY - 0.04, 0.05)), ((-BX / 2 - 0.015, 0, ZB + 0.02), (0.06, BY - 0.04, 0.05))):
    panel(V3(c_), s_, ash, bevel=0.3)                                                               # padded rim
  for sx in (-1, 1):
    for sy in (-1, 1):
      for k_, (dx, dy) in enumerate(((0.12, 0.0), (0.0, 0.12))):
        p_ = V3((sx * (BX / 2 + 0.01 - dx), sy * (BY / 2 + 0.01 - dy), ZB + 0.04))
        q_ = V3((sx * 0.34, sy * 0.34, ZR - 0.02)); sbar(p_, q_, 0.012, hemp, sides=6)               # suspension ropes
  # inside: two standing aeronauts' places, barometer and compass on the rim, the trail rope coiled on the floor,
  # the valve line hanging to hand
  sbar(V3((0, 0, zn - 0.6)), V3((0.15, 0.0, ZB + 0.55)), 0.006, hemp, sides=6)
  feat('valve_line', 'control', V3((0.15, 0.0, ZB + 0.6)), reach_from='aeronaut', does='pull: the crown valve opens and the balloon sinks')
  bar_ = V3((0.0, BY / 2 - 0.02, ZB + 0.12)); panel(bar_, (0.14, 0.05, 0.2), ash, bevel=0.2); disc(bar_ + V3((0, -0.03, 0.02)), 0.05, 0.01, brass, axis='y', sides=16)
  feat('barometer', 'control', bar_ + V3((0, -0.04, 0.02)), reach_from='aeronaut', does='height from the air pressure')
  for k in range(5): ring(V3((-BX / 2 - 0.045 - 0.026 * k, 0.3, 0.75)), 0.2, 0.013, hemp, seg=24, rseg=5, axis='x')   # trail rope coiled and hung on the basket's side
  feat('trail_rope', 'control', V3((-BX / 2 - 0.07, 0.5, 0.75)), reach_from='aeronaut', does='paid out before landing: drags on the ground, slows and steadies the basket')
  # ballast: sand sacks hung on the rim outside, each on its own short cord
  for k, (x_, y_, nx, ny) in enumerate(((-0.3, BY / 2, 0, 1), (0.3, BY / 2, 0, 1), (-0.3, -BY / 2, 0, -1), (0.3, -BY / 2, 0, -1), (BX / 2, -0.3, 1, 0), (-BX / 2, 0.3, -1, 0))):
    top = V3((x_ + nx * 0.03, y_ + ny * 0.03, ZB + 0.02)); c_ = V3((x_ + nx * 0.13, y_ + ny * 0.13, ZB - 0.32))
    sbar(top, c_ + V3((0, 0, 0.16)), 0.008, hemp, sides=6)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.1, location=c_); sb_ = bpy.context.object; sb_.scale = (1.0, 1.0, 1.7); bpy.ops.object.transform_apply(scale=True); log_uv(sb_); finish(sb_, sack)
  feat('ballast', 'control', V3((-0.3, BY / 2 + 0.03, ZB + 0.02)), reach_from='aeronaut', does='a sack of sand emptied over the side: the balloon rises')
  # grapnel hung outside on the rim
  gp = V3((-BX / 2 - 0.06, -0.35, ZB - 0.35)); sbar(gp, gp + V3((0, 0, 0.35)), 0.015, iron, sides=8)
  for k in range(4):
    a = k * math.pi / 2; d_ = V3((math.cos(a), math.sin(a), 0)); sbar(gp, gp + d_ * 0.12 + V3((0, 0, 0.1)), 0.012, iron, sides=6)
  feat('grapnel', 'openable', gp + V3((0, 0, 0.2)), hinge=[0, 0, 1], does='thrown over at landing to bite the ground and hold the basket')
  USE.append(('aeronaut', -0.25, 0.3, 0.12)); USE.append(('aeronaut', 0.3, -0.3, 0.12)); USE.append(('board', BX / 2 + 0.3, 0.0, 0.0))


# ----------------------------------------------------------------------------------------------------------- speedboat
def speedboat():
  """era VII open sports runabout (original design): a 7.4 m deep-V planing hull with hard chines, spray strakes, a
  closed foredeck and an open self-draining cockpit behind a wrap-round screen; a helm console to starboard with wheel,
  throttle, gauges and a stereo, two bucket seats and a stern bench; a sterndrive leg through the transom with its own
  spinning propeller, a swim platform with a folding ladder; an engine hatch (sunpad) and an anchor locker lid that lift."""
  L2, HB = 3.7, F.get('half_beam', 1.25)
  hullp = _mat('hull_gelcoat', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('paint', (0.015, 0.025, 0.06))), contrast=0.05, rough=0.15, spec=1.0, smooth=True)
  _hp, _lp = F.get('paint', (0.015, 0.025, 0.06)), F.get('paint_low', (0.3, 0.3, 0.29))
  _boot(M[hullp], F.get('boot_z', 0.42), tuple(0.03 * t / max(c, 1e-3) for t, c in zip(_lp, _hp)))   # pale bottom below the boot line
  deckm = _mat('deck_gelcoat', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('deck_paint', (0.36, 0.36, 0.34))), contrast=0.05, rough=0.3, spec=0.5, smooth=True)
  floorm = _mat('deck_grip', None, 'metal_plate', 2.0, target=(0.16, 0.15, 0.13), contrast=0.35, rough=0.85)
  steel = _mat('stainless', None, 'metal_plate', 3.0, metal=1.0, target=(0.55, 0.55, 0.55), contrast=0.1, rough=0.25, smooth=True)
  black = _mat('black_rubber', None, 'brown_leather', 6.0, target=(0.025, 0.025, 0.025), contrast=0.3, rough=0.7)
  legm = _mat('drive_grey', None, 'metal_plate', 3.0, target=(0.05, 0.055, 0.06), contrast=0.1, rough=0.35, spec=0.5, smooth=True)
  bronze = _mat('prop_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.48), contrast=0.1, rough=0.2, smooth=True)
  glass = clear_glass('screen_glass', (0.5, 0.55, 0.55))
  seatm = _mat('seat_vinyl', None, 'brown_leather', 4.0, target=tuple(F.get('seat', (0.36, 0.33, 0.27))), contrast=0.3, rough=0.5)
  grey = _mat('console_grey', None, 'metal_plate', 3.0, target=(0.06, 0.065, 0.07), contrast=0.2, rough=0.5)
  screen = _mat('gauge_glass', None, 'metal_plate', 3.0, target=(0.01, 0.015, 0.02), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)

  # ---- hull: hard-chine deep-V loft (21 deg deadrise aft, finer forward), flared topsides, cambered foredeck
  def zk(x): return 0.18 + 0.85 * max(0.0, (x - 0.8) / (L2 - 0.8)) ** 2
  def zsh(x): return 1.22 + 0.2 * max(0.0, (x + 1.0) / (L2 + 1.0)) ** 1.6
  def hbd(x):
    if x < -0.5: return HB - 0.06 * ((-0.5 - x) / (L2 - 0.5)) ** 2
    s = min(1.0, (x + 0.5) / (L2 + 0.5)); return HB * max(0.0, 1.0 - s ** 2.2) ** 0.75
  def dead(x): return math.radians(21.0 + 19.0 * max(0.0, x / L2) ** 1.5)
  def chine(x): hc = 0.86 * hbd(x); return hc, zk(x) + hc * math.tan(dead(x))
  def deck_z(x, y): hd = hbd(x); return zsh(x) + 0.04 * (1.0 - min(1.0, (y / max(hd, 1e-3)) ** 2))
  def ring_(x):
    zb = zk(x); hc, zc = chine(x); hd = hbd(x); zd = zsh(x); st = []
    for k in range(1, 7): t = k / 6; st.append((x, 0.015 + (hc - 0.015) * t, zb + (zc - zb) * t))
    st.append((x, hc + 0.03, zc + 0.01))
    for k in range(1, 8): t = k / 7; st.append((x, hc + 0.03 + (hd - hc - 0.03) * t ** 1.5, zc + 0.01 + (zd - zc - 0.01) * t))
    top = [(x, hd * (1 - 2 * j / 10), deck_z(x, hd * (1 - 2 * j / 10))) for j in range(1, 10)]
    return st + top + [(x, -y_, z_) for (_, y_, z_) in st[::-1]]
  xs_ = [-L2 + 0.2 * k for k in range(int((L2 + 2.6) / 0.2) + 1)] + [2.6 + 0.08 * k for k in range(1, 14)] + [3.66, 3.68]
  hull = _loft([ring_(x) for x in xs_], hullp, 'hull')
  # deck moulding: a thin pale skin over the hull top (the deck is a separate moulding on real boats)
  # cockpit: a deep well (floor 0.6 m up, narrow where the V bottom is low) with side pockets under the gunwales,
  # and the engine bay aft under the sunpad
  XC0, XC1, ZFL = -2.45, 1.15, 0.62; xe0, xe1 = -3.42, -2.6
  for lo_, hi_ in (((XC0, -0.78, ZFL), (XC1, 0.78, 2.0)), ((XC0 + 0.1, -(HB - 0.17), 0.98), (XC1 - 0.12, HB - 0.17, 2.0)),
                   ((xe0 + 0.015, -0.685, 0.5), (xe1 - 0.015, 0.685, 2.0)), ((2.365, -0.235, 0.95), (2.835, 0.235, 2.0))):   # wells 15 mm inside the coamings
    box_cut(hull, lo_, hi_)   # one box per solve: overlapping boxes joined into one cutter emptied the hull (12 Dec)
  panel(V3(((XC0 + XC1) / 2, 0, ZFL + 0.012)), (XC1 - XC0 - 0.03, 1.53, 0.02), floorm, bevel=0.2)          # non-slip cockpit sole
  # spray strakes on the bottom, a rubbing strake at the sheer
  for sgn in (-1, 1):
    for f_ in (0.35, 0.65):
      pts = []
      for x_ in [-L2 + 0.05 + 0.4 * k for k in range(15)]:
        hc, zc = chine(x_); y_ = f_ * hc; pts.append(V3((x_, sgn * (y_ + 0.012), zk(x_) + y_ * math.tan(dead(x_)) + 0.004)))
      stube(pts, 0.018, hullp, seg=6, sub=2)
    fp = [V3((x_, sgn * (hbd(x_) + 0.025), zsh(x_) - 0.05)) for x_ in [-L2 + 0.03 + 0.35 * k for k in range(19)]]
    stube(fp, 0.035, steel, seg=8, sub=2)

  # ---- sterndrive: leg through the transom, skeg, propeller on its own node (spins)
  zt0 = zk(-L2) + 0.12; px, pz = -L2 - 0.55, 0.16
  panel(V3((-L2 - 0.08, 0, zt0 + 0.213)), (0.24, 0.36, 0.3), legm, bevel=0.3)                             # gimbal housing, bedded 4 cm into the transom
  bm = bmesh.new(); prof = [(-L2 - 0.18, zt0 + 0.3), (-L2 - 0.18, zt0 + 0.05), (px + 0.16, pz + 0.12), (px + 0.16, pz - 0.08), (px + 0.05, -0.08), (px + 0.3, -0.08), (-L2 - 0.05, zt0 + 0.0), (-L2 - 0.03, zt0 + 0.3)]
  vs_ = [bm.verts.new(V3((x_, -0.05, z_))) for x_, z_ in prof] + [bm.verts.new(V3((x_, 0.05, z_))) for x_, z_ in prof]; n_ = len(prof)
  bm.faces.new(vs_[:n_][::-1]); bm.faces.new(vs_[n_:])
  for i in range(n_): bm.faces.new((vs_[i], vs_[(i + 1) % n_], vs_[n_ + (i + 1) % n_], vs_[n_ + i]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('drive_leg'); bm.to_mesh(me); bm.free()
  lg = bpy.data.objects.new('drive_leg', me); bpy.context.collection.objects.link(lg); log_uv(lg); finish(lg, legm)
  sbar(V3((px + 0.17, 0, pz)), V3((px + 0.42, 0, pz)), 0.07, legm, sides=16)                              # torpedo (gear case)
  pc = V3((px, 0, pz)); n0_ = len(parts)
  sbar(pc + V3((-0.08, 0, 0)), pc + V3((0.12, 0, 0)), 0.05, bronze, sides=16)                             # prop hub, 2 cm clear of the case
  for k in range(3):
    a = 2 * math.pi * k / 3 + 1.35; d_ = V3((0, math.cos(a), math.sin(a)))   # parked with no blade down by the skeg
    b_ = panel(pc + d_ * 0.12, (0.08, 0.01, 0.15), bronze, bevel=0.4)
    b_.data.transform(Matrix.Translation(pc) @ Matrix.Rotation(a - math.pi / 2, 4, 'X') @ Matrix.Rotation(0.45, 4, 'Z') @ Matrix.Translation(-pc)); b_.data.update()
  pr = mover('propeller', n0_, kind='rotor', pivot=tuple(pc), axis=(1, 0, 0)); pr['rpm'] = F.get('prop_rpm', 2400)
  feat('propeller', 'openable', pc + V3((-0.09, 0, 0)), hinge=[1, 0, 0], node='propeller', does='three-blade stainless propeller on the sterndrive')
  # swim platform with a folding ladder
  zp = 0.62; panel(V3((-L2 - 0.27, 0, zp)), (0.5, 2.1, 0.06), floorm, bevel=0.2)
  for sgn in (-1, 1): panel(V3((-L2 - 0.05, sgn * 0.7, zp - 0.12)), (0.1, 0.12, 0.2), deckm, bevel=0.2)   # brackets to the transom
  for y_ in (0.62, 0.9): sbar(V3((-L2 - 0.46, y_, zp + 0.02)), V3((-L2 - 0.46, y_, zp - 0.75)), 0.012, steel, sides=8)
  for k in range(3): sbar(V3((-L2 - 0.46, 0.62, zp - 0.2 - 0.25 * k)), V3((-L2 - 0.46, 0.9, zp - 0.2 - 0.25 * k)), 0.015, steel, sides=8)
  feat('swim_ladder', 'control', V3((-L2 - 0.46, 0.76, zp - 0.2)), does='folding ladder: climb back aboard from the water')

  # ---- windscreen: one wrap-round toughened sheet (centre and two curved wings in one piece), raked aft 45 deg,
  # standing on the deck moulding ahead of the cockpit and round onto the gunwales; stainless rail along its top edge
  # (12 Dec: separate panes read as loose shards, the centre one lay almost flat)
  pl_ = [(XC1 - 0.45, -1.13), (XC1 - 0.1, -1.0), (XC1 + 0.12, -0.62), (XC1 + 0.2, 0.0), (XC1 + 0.12, 0.62), (XC1 - 0.1, 1.0), (XC1 - 0.45, 1.13)]
  RS, HS = 0.3, 0.36                                                                 # rake back, height
  bm = bmesh.new(); lo_, hi_ = [], []
  for (x_, y_) in pl_:
    z_ = deck_z(x_, y_) + 0.004; lo_.append(bm.verts.new(V3((x_, y_, z_)))); hi_.append(bm.verts.new(V3((x_ - RS, y_ * 0.97, z_ + HS))))
  for k in range(len(pl_) - 1): bm.faces.new((lo_[k], lo_[k + 1], hi_[k + 1], hi_[k]))
  hc_ = [V3(hv.co) for hv in hi_]
  me = bpy.data.meshes.new('windscreen'); bm.to_mesh(me); bm.free(); ws_ = bpy.data.objects.new('windscreen', me); bpy.context.collection.objects.link(ws_)
  md = ws_.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.01; md.offset = 0; bpy.context.view_layer.objects.active = ws_; bpy.ops.object.modifier_apply(modifier='t')
  log_uv(ws_); finish(ws_, glass)
  stube([hv + V3((0, 0, 0.012)) for hv in hc_], 0.013, steel, seg=8, sub=4)
  for k in (0, 6): sbar(V3((pl_[k][0], pl_[k][1], deck_z(*pl_[k]) - 0.01)), hc_[k] + V3((0, 0, 0.012)), 0.013, steel, sides=8)   # end posts
  sc = V3((XC1 + 0.05, 0, deck_z(XC1, 0) + HS / 2))
  feat('windscreen', 'openable', sc + V3((0.05, 0, 0)), hinge=[0, 1, 0], does='wrap-round screen: spray and wind off the helm')

  # ---- helm console (starboard), wheel, throttle, gauges, stereo; seats; stern bench
  cx, cy = 0.75, -0.5
  panel(V3((cx, cy - 0.01, (ZFL + 0.005 + 1.2) / 2)), (0.5, 0.5, 1.2 - ZFL - 0.005), deckm, bevel=0.08)   # stands in the sole, inside the well walls (flush bottom was coplanar with the well floor)
  dash = panel(V3((cx - 0.05, cy, 1.25)), (0.38, 0.6, 0.12), grey, pitch=-0.5, bevel=0.2)
  for k, yy in enumerate((-0.68, -0.5, -0.32)):
    disc(V3((cx - 0.13, yy, 1.32)), 0.045, 0.012, screen, axis='x', sides=20)
  feat('gauges', 'control', V3((cx - 0.15, -0.5, 1.32)), reach_from='drive', does='rev counter, speed and fuel')
  wc = V3((cx - 0.3, cy, 1.18)); ring(wc, 0.19, 0.014, black, seg=32, rseg=6, axis='x'); sbar(wc, wc + V3((0.06, 0, 0.03)), 0.022, steel, sides=10)
  for k in range(3):
    a = math.radians(90 + 120 * k); sbar(wc, wc + V3((0, 0.18 * math.cos(a), 0.18 * math.sin(a))), 0.008, steel, sides=6)
  feat('helm_wheel', 'control', wc, reach_from='drive', tags=['helm'], does='cable steering to the sterndrive')
  tq = V3((cx - 0.05, cy - 0.36, 1.12)); panel(tq, (0.18, 0.06, 0.1), grey, bevel=0.2); sbar(tq + V3((0, -0.04, 0.03)), tq + V3((-0.08, -0.05, 0.2)), 0.01, steel, sides=8); disc(tq + V3((-0.08, -0.05, 0.22)), 0.025, 0.04, black, sides=12)
  feat('throttle', 'control', tq + V3((-0.07, -0.05, 0.18)), reach_from='drive', does='single lever throttle and gear')
  st_ = V3((cx - 0.26, cy + 0.28, 0.95)); panel(st_, (0.03, 0.16, 0.06), screen, bevel=0.2)
  feat('stereo', 'sound', st_ + V3((-0.02, 0, 0)), cue='radio', reach_from='drive', does='marine stereo and two cockpit speakers')
  for sgn in (-1, 1):
    sp = V3((XC0 + 0.06, sgn * 0.9, 1.1)); disc(sp, 0.06, 0.01, black, axis='x', sides=20)
  hz = V3((cx - 0.24, cy - 0.2, 1.16)); disc(hz, 0.02, 0.01, black, axis='z', sides=12)
  feat('horn', 'sound', hz + V3((0, 0, 0.01)), cue='car_horn', reach_from='drive', does='electric horn button')
  cu_ = V3((cx - 0.26, cy - 0.32, 0.995)); sbar(cu_ - V3((0, 0, 0.06)), cu_, 0.04, black, sides=12)   # on the side ledge (top 15 mm proud: flush was coplanar)
  feat('cup_holder', 'control', cu_, reach_from='drive', does='cup holder on the console')
  seats = {}
  for nm_, sy in (('drive', cy), ('passenger', 0.5)):
    sx = 0.0; zs_ = ZFL + 0.02
    sbar(V3((sx, sy, zs_)), V3((sx, sy, zs_ + 0.38)), 0.05, steel, sides=12)
    panel(V3((sx, sy, zs_ + 0.45)), (0.5, 0.52, 0.12), seatm, bevel=0.3); panel(V3((sx - 0.28, sy, zs_ + 0.85)), (0.1, 0.52, 0.7), seatm, bevel=0.3)
    seats[nm_] = V3((sx, sy, zs_ + 0.51))
  USE.append(('drive', *seats['drive'])); USE.append(('passenger', *seats['passenger']))
  if True:   # glove box ahead of the passenger, opposite the console
    panel(V3((cx, 0.52, (ZFL + 0.005 + 0.95) / 2)), (0.5, 0.46, 0.95 - ZFL - 0.005), deckm, bevel=0.08)
  # stern bench across the cockpit (engine box behind it), backrest against the bay wall
  zb_ = ZFL + 0.02; panel(V3((XC0 + 0.3, 0, zb_ + 0.2)), (0.5, 1.5, 0.4), deckm, bevel=0.1); panel(V3((XC0 + 0.3, 0, zb_ + 0.45)), (0.5, 1.5, 0.1), seatm, bevel=0.3)
  panel(V3((XC0 + 0.07, 0, zb_ + 0.82)), (0.08, 1.5, 0.5), seatm, bevel=0.3)
  for yy in (-0.5, 0.0, 0.5): USE.append(('passenger', XC0 + 0.32, yy, zb_ + 0.51))

  # ---- engine hatch (sunpad over the engine bay), anchor locker lid on the foredeck
  for xc_, w_, l_, nm_, od_, mat_ in (((xe0 + xe1) / 2, 1.4, xe1 - xe0, 'engine_hatch', 90, seatm), (2.6, 0.5, 0.5, 'fore_hatch', -95, deckm)):
    z0_ = deck_z(xc_, 0) - 0.04; zt_ = z0_ + 0.1; t_ = 0.04
    for (c_, s_) in (((xc_ - l_ / 2 - t_ / 2, 0, (z0_ + zt_) / 2), (t_, w_ + 2 * t_ - 0.006, zt_ - z0_)), ((xc_ + l_ / 2 + t_ / 2, 0, (z0_ + zt_) / 2), (t_, w_ + 2 * t_ - 0.006, zt_ - z0_)),
                     ((xc_, w_ / 2 + t_ / 2, (z0_ + zt_ - 0.006) / 2), (l_ + 0.02, t_, zt_ - 0.006 - z0_)), ((xc_, -w_ / 2 - t_ / 2, (z0_ + zt_ - 0.006) / 2), (l_ + 0.02, t_, zt_ - 0.006 - z0_))):
      panel(V3(c_), s_, deckm, bevel=0.1)
    n0_ = len(parts); panel(V3((xc_, 0, zt_ + 0.003 + 0.03)), (l_ + 2 * t_, w_ + 2 * t_, 0.06), mat_, bevel=0.15)
    ex_ = (l_ / 2 + t_) * (1 if od_ < 0 else -1)
    panel(V3((xc_ - ex_ * 0.6, 0, zt_ + 0.075)), (0.05, 0.16, 0.025), steel, bevel=0.3)
    mover(nm_, n0_, kind='door', pivot=(xc_ - ex_, 0, zt_ + 0.003), axis=(0, 1, 0), open_deg=od_)
    feat(nm_, 'openable', V3((xc_, 0, zt_ + 0.06)), hinge=[0, 1, 0], node=nm_, does='engine bay under the sunpad' if nm_ == 'engine_hatch' else 'anchor and rope locker')
  if True:   # the engine in its bay (V8 block, exhaust risers)
    panel(V3(((xe0 + xe1) / 2, 0, 0.72)), (0.7, 0.62, 0.4), legm, bevel=0.15)

  # ---- deck hardware: bow rail, cleats, nav lights, all-round light pole, grab rails
  for sgn in (-1, 1):
    pts_ = []
    for x_ in (1.8, 2.5, 3.1):
      y_ = sgn * (hbd(x_) - 0.08); z_ = deck_z(x_, y_); sbar(V3((x_, y_, z_ - 0.02)), V3((x_, y_, z_ + 0.4)), 0.015, steel, sides=8); pts_.append(V3((x_, y_, z_ + 0.4)))
    pts_.append(V3((3.5, sgn * 0.06, deck_z(3.5, 0) + 0.4))); stube(pts_, 0.016, steel, seg=8, sub=2)
    for x_ in (-3.3, 1.6):   # cleats
      y_ = sgn * (hbd(x_) - 0.12); z_ = deck_z(x_, y_); sbar(V3((x_, y_, z_ - 0.01)), V3((x_, y_, z_ + 0.05)), 0.015, steel, sides=8); sbar(V3((x_ - 0.09, y_, z_ + 0.06)), V3((x_ + 0.09, y_, z_ + 0.06)), 0.013, steel, sides=8)
  for sgn, ln, nm_ in ((1, lensr, 'port_light'), (-1, lensg, 'starboard_light')):
    p_ = V3((3.25, sgn * (hbd(3.25) - 0.04), deck_z(3.25, hbd(3.25)) + 0.03)); panel(p_, (0.12, 0.04, 0.05), ln, bevel=0.2)
    feat(nm_, 'light', p_ + V3((0.0, sgn * 0.025, 0)), dir=V3((0.3, sgn, 0)).normalized(), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=80, source='led')
  ap = V3((-3.2, 0.95, deck_z(-3.2, 0.95))); sbar(ap - V3((0, 0, 0.01)), ap + V3((0, 0, 1.0)), 0.014, steel, sides=8); disc(ap + V3((0, 0, 1.04)), 0.035, 0.07, lensw, axis='z', sides=16)
  feat('allround_light', 'light', ap + V3((0, 0, 1.05)), dir=V3((0, 0, 1)), colour=[1.0, 0.95, 0.85], lumens=120, source='led', does='all-round white anchor and stern light')
  USE.append(('board', -L2 - 0.3, 0.0, zp + 0.03))


# ---------------------------------------------------------------------------------------------------------- propplane
def propplane():
  """era VII four-seat light aeroplane (original design, Turnwater's own): a high strut-braced wing over a boxy cabin,
  a sloping windscreen, a cowled flat engine and a two-blade metal propeller on a spinner, a swept fin and a low
  tailplane, a tricycle gear on spring-steel legs with a steerable nose wheel. Inside: two front seats with yokes,
  an instrument panel, a push-pull throttle, a radio, a rear bench seat for two. Working parts: the propeller spins
  (its blades sweep the whole disc), both cabin doors swing out on their front hinges, the wheels roll and the nose
  wheel steers."""
  paint = _mat('plane_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.6, 0.6, 0.58))), contrast=0.0, rough=0.2, spec=1.0, smooth=True)
  stripe = _mat('plane_stripe', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('stripe', (0.12, 0.025, 0.02))), contrast=0.0, rough=0.2, spec=1.0, smooth=True)
  glass = clear_glass('plane_glass', (0.55, 0.6, 0.62))
  dark = _mat('dark_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.035), contrast=0.3, rough=0.5)
  blade = _mat('prop_black', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.1, rough=0.4, smooth=True)
  tipm = _mat('prop_tip', None, 'rusty_painted_metal', 1.0, target=(0.6, 0.6, 0.58), contrast=0.0, rough=0.3, smooth=True)
  steel = _mat('gear_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.5), contrast=0.1, rough=0.3, smooth=True)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  seatm = _mat('seat_fabric', None, 'rough_linen', 2.0, target=tuple(F.get('seat', (0.12, 0.11, 0.1))), contrast=0.6, rough=0.8)
  floor_ = _mat('cabin_floor', None, 'rough_linen', 3.0, target=(0.06, 0.06, 0.06), contrast=0.5, rough=0.8)
  screen = _mat('screen_glass', None, 'metal_plate', 3.0, target=(0.01, 0.015, 0.02), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  W0, XF, XN, XT = 0.56, 1.6, 3.25, -4.6     # cabin half width, firewall-ish station where the screen starts, cowl front, tail post
  def hw(x):
    if x > XF: return W0 - (W0 - 0.36) * ((x - XF) / (XN - XF)) ** 1.4
    if x < -0.9: return W0 - (W0 - 0.07) * ((-0.9 - x) / (-0.9 - XT)) ** 0.9
    return W0
  def zb(x):
    if x > XF: return 0.78 + 0.2 * ((x - XF) / (XN - XF)) ** 1.5
    if x < -0.9: return 0.78 + 0.55 * ((-0.9 - x) / (-0.9 - XT)) ** 1.2
    return 0.78
  def zt(x):
    if x > XF: u = (x - XF) / (XN - XF); return 2.08 - 0.58 * min(1.0, u / 0.5) ** 1.2 - 0.12 * max(0.0, (u - 0.5) / 0.5) ** 1.5
    if x < -0.9: return 2.08 - 0.6 * min(1.0, (-0.9 - x) / 2.4) ** 1.3
    return 2.08
  def sec(x):
    w_, b_, t_ = max(hw(x), 0.02), zb(x), zt(x); h_ = t_ - b_; rt = min(0.16, 0.45 * w_, 0.45 * h_); rb = min(0.12, 0.45 * w_, 0.3 * h_); pts = []
    for (cy, cz, r_, a0) in ((w_ - rb, b_ + rb, rb, -90), (w_ - rt, t_ - rt, rt, 0), (-w_ + rt, t_ - rt, rt, 90), (-w_ + rb, b_ + rb, rb, 180)):
      for k in range(7): a = math.radians(a0 + 90 * k / 6); pts.append((x, cy + r_ * math.cos(a), cz + r_ * math.sin(a)))
    return pts
  xs_ = [XT + 0.15 * k for k in range(int((-0.9 - XT) / 0.15) + 1)] + [-0.9 + 0.2 * k for k in range(1, 13)] + [XF + 0.1 * k for k in range(1, 17)] + [XN]
  body = _loft([sec(x) for x in xs_], paint, 'body')
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.02; md.offset = -1; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')
  holes = []
  # windscreen: real glass over the sloping front of the cabin, one opening behind it
  skin_sheet(body, [((4.5, -0.44 + 0.88 * k / 10), (-1, 0)) for k in range(11)], 1.6, 2.03, 6, 0.003, glass, 0.01, 'windscreen')
  holes.append(((1.6, -0.42, 1.62), (2.6, 0.42, 2.01)))
  # rear side windows
  for sgn in (-1, 1):
    holes.append(((-0.75, sgn * W0 - 0.15, 1.32), (0.05, sgn * W0 + 0.15, 1.8)))
    panel(V3((-0.35, sgn * (W0 - 0.013), 1.56)), (0.86, 0.008, 0.54), glass, bevel=0.05)
  boxes_cut(body, holes)
  # cabin doors: cut from the flat side, a window in each, hinged on the front edge (under the wing strut), swing out
  for sgn, sd in ((1, 'left'), (-1, 'right')):
    lo_ = (0.25, sgn * W0 - 0.25 if sgn > 0 else -W0 - 0.25, 0.86); hi_ = (1.35, W0 + 0.25 if sgn > 0 else -W0 + 0.25, 1.86)
    d_ = cut_panel(body, 'cabin_door_' + sd, lo_, hi_); n0_ = len(parts)
    box_cut(d_, (0.35, -2, 1.3), (1.25, 2, 1.8))
    panel(V3((0.8, sgn * (W0 - 0.011), 1.55)), (0.96, 0.008, 0.56), glass, bevel=0.05)
    panel(V3((0.36, sgn * (W0 + 0.012), 1.2)), (0.1, 0.02, 0.03), dark, bevel=0.3)        # handle
    mover('cabin_door_' + sd, n0_, kind='door', objs=[d_] + parts[n0_:], pivot=(1.35, sgn * W0, 1.3), axis=(0, 0, 1), open_deg=-sgn * 70)
    yi_ = sgn * (W0 - 0.02 - 0.003 - 0.006); panel(V3((0.265, yi_, 1.33)), (0.05, 0.012, 0.86), dark, bevel=0.2)   # stop bead inside the aft jamb
    panel(V3((0.233, sgn * (W0 - 0.022), 1.33)), (0.022, 0.016, 0.86), dark, bevel=0.2)
    feat('cabin_door_' + sd, 'openable', V3((0.8, sgn * (W0 + 0.01), 1.3)), hinge=[0, 0, 1], node='cabin_door_' + sd, does='hinged at the front, swings out under the wing')
  # cheatline stripe (split at the door shut lines)
  for sgn in (-1, 1):
    for x0_, x1_ in ((XT + 0.4, 0.22), (1.38, 3.0)):   # short pieces that follow the taper (one long flat bar stood off the skin at its ends)
      nseg = max(1, int(math.ceil((x1_ - x0_) / 0.25)))
      for k in range(nseg):
        a_, b_ = x0_ + (x1_ - x0_) * k / nseg, x0_ + (x1_ - x0_) * (k + 1) / nseg; xm_ = (a_ + b_) / 2; zz_ = 1.12 if x0_ > 1 else 1.1
        if not (zb(xm_) + 0.12 < zz_ < zt(xm_) - 0.12): continue
        o_ = panel(V3((xm_, sgn * (hw(xm_) - 0.002), zz_)), (b_ - a_ + 0.004, 0.012, 0.07), stripe, bevel=0.2)
        ang_ = math.atan2(hw(b_) - hw(a_), b_ - a_) * sgn
        o_.data.transform(Matrix.Translation(V3((xm_, sgn * (hw(xm_) - 0.002), zz_))) @ Matrix.Rotation(ang_, 4, 'Z') @ Matrix.Translation(-V3((xm_, sgn * (hw(xm_) - 0.002), zz_)))); o_.data.update()
  # high wing on the cabin roof, two V struts a side, tips with nav lights
  span = F.get('span_m', 11.0); ch = F.get('chord_m', 1.5); xle = 1.55; zw = 2.065
  for sgn in (-1, 1): wing_panel(sgn * 0.015, sgn * span / 2, ch, 0.13, xle, zw, paint, dihedral=math.radians(1.7), tipround=0.06)
  for sgn in (-1, 1):
    ys_ = sgn * 2.4; zws_ = zw + 2.4 * math.tan(math.radians(1.7)) - 0.005
    stube([V3((1.42, sgn * (W0 + 0.01), 0.82)), V3((xle - 0.35, ys_, zws_))], 0.032, paint, seg=10, sub=2)   # one lift strut from the lower longeron just ahead of the door hinge (12 Dec: struts off the door side blocked it)
    tpy = sgn * (span / 2 - 0.02); ztp = zw + span / 2 * math.tan(math.radians(1.7)) + 0.03
    lp = V3((xle - 0.3, tpy + sgn * 0.012, ztp)); panel(lp, (0.14, 0.02, 0.05), lensr if sgn > 0 else lensg, bevel=0.4)
    feat('nav_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lp + V3((0, sgn * 0.011, 0)), dir=V3((0, sgn, 0)), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=40, source='led')
    fp = V3((xle - 0.45, sgn * 1.6, zw + 1.6 * math.tan(math.radians(1.7)) + 0.16)); disc(fp, 0.045, 0.012, steel, axis='z', sides=16)
    feat('fuel_filler_%s' % ('port' if sgn > 0 else 'starboard'), 'openable', fp + V3((0, 0, 0.007)), hinge=[0, 1, 0], does='wing tank fuel cap (reached from a step on the strut)')
  ll = V3((xle + 0.005, 1.2, zw + 0.06)); panel(ll, (0.02, 0.2, 0.06), lensw, bevel=0.4)
  feat('landing_light', 'light', ll + V3((0.012, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=12000, source='led')
  # tail: swept fin with a beacon on top, low tailplane through the tail cone
  hf = F.get('fin_h_m', 1.35); xf0 = XT + 1.55
  o = swept_wing(0.0, hf, 1.45, 0.75, 0.1, 0.0, math.radians(35), 0.0, paint, st=6, name='fin'); o.data.transform(Matrix.Translation(V3((xf0, 0, zt(XT + 0.9) - 0.03))) @ Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.update()
  for sgn in (-1, 1): swept_wing(sgn * 0.02, sgn * F.get('tail_span_m', 3.4) / 2, 0.85, 0.6, 0.09, XT + 0.95, math.radians(8), zb(XT + 0.6) + 0.12, paint, st=6, name='tailplane')
  fx_ = xf0 - hf * math.tan(math.radians(35)) - 0.25; bc = V3((fx_, 0, zt(XT + 0.9) - 0.03 + hf + 0.02)); disc(bc + V3((0, 0, 0.03)), 0.04, 0.06, lensr, axis='z', sides=16)
  feat('beacon', 'light', bc + V3((0, 0, 0.04)), dir=V3((0, 1, 0)), colour=[1.0, 0.05, 0.03], lumens=300, source='led', does='red anti-collision beacon, on while the engine runs')
  tl = V3((XT - 0.015, 0, (zb(XT) + zt(XT)) / 2)); panel(tl, (0.03, 0.05, 0.05), lensw, bevel=0.3)
  feat('tail_light', 'light', tl + V3((-0.015, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.95, 0.85], lumens=40, source='led')
  # the engine in the cowling (flat-four block, sump, accessory case): it holds the nose down on the nose wheel
  eb_ = panel(V3((XN - 0.55, 0, 1.2)), (0.7, 0.62, 0.36), steel, bevel=0.1); panel(V3((XN - 0.6, 0, 1.0)), (0.5, 0.3, 0.1), steel, bevel=0.2)
  # cowling details: air inlets, exhaust stub; spinner and two-blade propeller on their own node (spins)
  for sgn in (-1, 1): panel(V3((XN - 0.01, sgn * 0.2, 1.32)), (0.03, 0.16, 0.1), dark, bevel=0.3)
  sbar(V3((XN - 0.5, 0.2, zb(XN - 0.5) + 0.01)), V3((XN - 0.75, 0.22, zb(XN - 0.5) - 0.06)), 0.03, steel, sides=10)
  pc = V3((XN + 0.06, 0, 1.24)); n0_ = len(parts); R_ = F.get('prop_r', 0.94)
  bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.17, radius2=0.02, depth=0.32, location=tuple(pc + V3((0.16, 0, 0))), rotation=(0, math.radians(90), 0)); sp_ = bpy.context.object; log_uv(sp_); finish(sp_, paint)
  for k in range(2):
    a = math.radians(F.get('prop_park_deg', 30) + 180 * k); d_ = V3((0, math.cos(a), math.sin(a)))
    b_ = panel(pc + V3((0.08, 0.14 + (R_ - 0.19) / 2, 0)), (0.03, R_ - 0.19, 0.11), blade, bevel=0.4)       # laid along +y, then turned to its angle
    t_ = panel(pc + V3((0.08, R_ - 0.05, 0)), (0.034, 0.1, 0.115), tipm, bevel=0.4)                         # painted tip
    for o_ in (b_, t_): o_.data.transform(Matrix.Translation(pc) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-pc)); o_.data.update()
  pr = mover('propeller', n0_, kind='rotor', pivot=tuple(pc), axis=(1, 0, 0)); pr['rpm'] = F.get('prop_rpm', 2400)
  feat('propeller', 'openable', pc + V3((0.33, 0, 0)), hinge=[1, 0, 0], node='propeller', does='two-blade metal propeller: never swung by hand with the switches on')
  # landing gear: steerable nose wheel on an oleo leg under the cowl, spring-steel main legs from the cabin floor
  Rn, Rm = 0.19, 0.25; xng = XN - 0.45; xmg = F.get('main_x', -0.3); ymg = F.get('main_y', 1.2)
  def wheel(c_, R2, w_):
    ring(c_, R2 - w_ / 2, w_ / 2, rubber, seg=48, rseg=12); bar(c_ + V3((0, -w_ * 0.45, 0)), c_ + V3((0, w_ * 0.45, 0)), R2 * 0.55, steel, sides=24)
  n0_ = len(parts); wheel(V3((xng, 0, Rn)), Rn, 0.13); nw_ = parts[n0_:]
  cr_ = V3((xng, 0, 2 * Rn + 0.05)); n1_ = len(parts); bar(cr_ + V3((0, -0.13, 0)), cr_ + V3((0, 0.13, 0)), 0.025, steel, sides=10)
  for sy_ in (-1, 1): bar(V3((xng, sy_ * 0.11, Rn)), cr_ + V3((0, sy_ * 0.11, 0)), 0.018, steel, sides=10)
  bar(V3((xng, -0.11, Rn)), V3((xng, 0.11, Rn)), 0.02, steel, sides=10)
  mover('nose_wheel', n0_, steer=True, suspended=False, objs=nw_, carries=parts[n1_:])
  bar(cr_, V3((xng + 0.05, 0, zb(xng) + 0.08)), 0.04, steel, sides=12)
  for sgn in (-1, 1):
    c_ = V3((xmg, sgn * ymg, Rm)); n0_ = len(parts); wheel(c_, Rm, 0.15); mover('main_wheel_%s' % ('left' if sgn > 0 else 'right'), n0_, suspended=False)
    bar(c_, c_ + V3((0, -sgn * 0.15, 0)), 0.025, steel, sides=10)
    tube([c_ + V3((0, -sgn * 0.15, 0)), V3((xmg, sgn * 0.8, 0.55)), V3((xmg, sgn * (W0 - 0.05), zb(xmg) + 0.04))], 0.035, paint, taper=0.0, seg=10, wide=1.6, tall=0.6)
  # cabin: floor, front seats with yokes and belts, panel with radio, throttle, rear bench
  panel(V3((0.2, 0, 0.83)), (2.6, 1.06, 0.03), floor_, bevel=0.1)
  seats = {}
  for nm_, sx, sy in (('pilot', 0.75, -0.26), ('copilot', 0.75, 0.26), ('passenger', -0.35, -0.26), ('passenger2', -0.35, 0.26)):
    w_ = 0.44
    panel(V3((sx, sy, 0.935)), (0.44, w_ - 0.04, 0.18), dark, bevel=0.1); panel(V3((sx, sy, 1.06)), (0.46, w_, 0.08), seatm, bevel=0.3)
    panel(V3((sx - 0.27, sy, 1.38)), (0.09, w_, 0.62), seatm, pitch=-0.18, bevel=0.3)
    seats[nm_] = V3((sx, sy, 1.12))
    a_ = V3((sx - 0.26, sy + 0.2, 1.59)); b_ = V3((sx + 0.05, sy - 0.18, 1.11)); bar(a_, b_, 0.01, dark, sides=4)
    feat('seat_belt_%s' % nm_, 'control', (a_ + b_) / 2, reach_from='pilot' if nm_ == 'pilot' else 'copilot' if nm_ == 'copilot' else 'passenger', tags=['seat_belt'], does='lap and shoulder belt')
  USE.append(('pilot', *seats['pilot'])); USE.append(('copilot', *seats['copilot'])); USE.append(('passenger', *seats['passenger'])); USE.append(('passenger', *seats['passenger2']))
  ipx = 1.48; panel(V3((ipx, 0, 1.48)), (0.12, 1.0, 0.36), dark, bevel=0.2)                          # instrument panel under the glareshield
  for k, yy in enumerate((-0.38, -0.26, -0.14)): disc(V3((ipx - 0.065, yy, 1.52)), 0.045, 0.01, screen, axis='x', sides=20)
  feat('instruments', 'control', V3((ipx - 0.075, -0.26, 1.52)), reach_from='pilot', does='airspeed, attitude, altimeter, heading and engine gauges')
  rd = V3((ipx - 0.065, 0.02, 1.44)); panel(rd, (0.012, 0.16, 0.05), screen, bevel=0.2)
  feat('radio', 'sound', rd + V3((-0.01, 0, 0)), cue='radio', reach_from='pilot', tags=['music'], does='com radio and intercom to the headsets')
  for nm_, y_ in (('pilot', -0.26), ('copilot', 0.26)):
    yk = V3((ipx - 0.32, y_, 1.4)); bar(yk + V3((0.26, 0, 0)), yk, 0.016, dark, sides=8); panel(yk, (0.03, 0.26, 0.07), dark, bevel=0.4)
    feat('yoke_%s' % nm_, 'control', yk, reach_from=nm_, tags=['yoke'], does='pitch and roll')
  th_ = V3((ipx - 0.1, 0.0, 1.34)); bar(th_ + V3((0.06, 0, 0)), th_, 0.006, steel, sides=6); disc(th_ + V3((-0.01, 0, 0)), 0.02, 0.02, dark, axis='x', sides=12)
  feat('throttle', 'control', th_ + V3((-0.02, 0, 0)), reach_from='pilot', tags=['throttle'], does='push-pull throttle in the centre of the panel')
  cl = V3((0.2, 0, zt(0.2) - 0.035)); panel(cl, (0.12, 0.06, 0.02), lensw, bevel=0.4)
  feat('cabin_light', 'light', cl + V3((0, 0, -0.012)), dir=V3((0, 0, -1)), colour=[1.0, 0.95, 0.85], lumens=150, source='led', reach_from='pilot')
  for sgn in (-1, 1):   # step on each main leg for climbing in, tie-down rings under the wings
    panel(V3((xmg + 0.12, sgn * 0.78, 0.6)), (0.14, 0.1, 0.015), dark, bevel=0.2)
  USE.append(('board', 0.6, 1.6, 0.0)); USE.append(('door', 0.8, 1.0, 1.0)); USE.append(('cargo', -1.0, 0.0, 1.0))


# ------------------------------------------------------------------------------------------------------- submersible
def submersible():
  """era VII three-person deep submersible (original design, Turnwater's own): a forged steel pressure sphere for the
  pilot and two observers with a forward acrylic viewport, inside a free-flooding fairing (open underneath) over
  buoyancy-foam blocks; a short sail with the entry trunk and its hatch on top; two ducted stern thrusters and two
  vertical thrusters on outriggers (each propeller spins), a manipulator arm and a sample basket at the bow, lamps,
  a strobe and an antenna on the sail, landing skids. Working parts: the hatch lifts on its hinge, every thruster
  propeller spins. The sphere's wall is measured against its rated depth (vehicles/fit_vehicle.py)."""
  hullp = _mat('fairing_paint', None, 'rusty_painted_metal', 1.5, target=tuple(F.get('paint', (0.6, 0.3, 0.02))), contrast=0.05, rough=0.3, spec=0.5, smooth=True)
  white = _mat('sail_white', None, 'rusty_painted_metal', 1.5, target=(0.55, 0.55, 0.53), contrast=0.05, rough=0.35, smooth=True)
  steel = _mat('sphere_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.42, 0.42, 0.41), contrast=0.15, rough=0.35, smooth=True)
  foam = _mat('syntactic_foam', None, 'rough_linen', 3.0, target=(0.45, 0.42, 0.36), contrast=0.4, rough=0.85)
  dark = _mat('dark_trim', None, 'brown_leather', 6.0, target=(0.03, 0.03, 0.035), contrast=0.3, rough=0.5)
  alloy = _mat('frame_alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.5), contrast=0.1, rough=0.3, smooth=True)
  acryl = clear_glass('viewport_acrylic', (0.6, 0.65, 0.65))
  seatm = _mat('seat_fabric', None, 'rough_linen', 2.0, target=(0.05, 0.06, 0.08), contrast=0.6, rough=0.8)
  screen = _mat('screen_glass', None, 'metal_plate', 3.0, target=(0.01, 0.015, 0.02), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  blade = _mat('prop_black', None, 'metal_plate', 3.0, target=(0.03, 0.03, 0.03), contrast=0.1, rough=0.4, smooth=True)
  def hring(c_, R_, r_, m_, seg=40, rseg=8):   # a ring lying flat (ring() stands in the x-z plane)
    o_ = ring(c_, R_, r_, m_, seg=seg, rseg=rseg); o_.data.transform(Matrix.Translation(c_) @ Matrix.Rotation(math.pi / 2, 4, 'X') @ Matrix.Translation(-c_)); o_.data.update(); return o_
  L2, HW, ZC, HH = 3.5, 1.25, 1.65, 1.25
  SC, RI, TW = V3((1.15, 0, 1.6)), 1.0, F.get('sphere_wall_m', 0.06)          # sphere centre, inner radius, wall
  # ---- pressure sphere: two concentric shells (outer out, inner in) = one closed steel wall; viewport and trunk holes
  bm = bmesh.new()
  for r_, flip_ in ((RI + TW, False), (RI, True)):
    g_ = bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r_)
    if flip_: bmesh.ops.reverse_faces(bm, faces=list({f for v in g_['verts'] for f in v.link_faces}))
  bmesh.ops.translate(bm, verts=bm.verts, vec=SC)
  me = bpy.data.meshes.new('sphere'); bm.to_mesh(me); bm.free(); sph = bpy.data.objects.new('pressure_sphere', me); bpy.context.collection.objects.link(sph); log_uv(sph); finish(sph, steel)
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.21, depth=1.0, location=tuple(SC + V3((RI + 0.2, 0, -0.1))), rotation=(0, math.pi / 2, 0)); _cut(sph, bpy.context.object)   # viewport bore
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.3, depth=1.0, location=tuple(SC + V3((0, 0, RI + 0.2)))); _cut(sph, bpy.context.object)                     # hatch trunk bore
  # acrylic viewport: a frustum seated in the bore (5 mm into the steel all round), its outer face proud of the sphere
  vc = SC + V3((RI + TW / 2, 0, -0.1))
  bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.17, radius2=0.215, depth=TW + 0.04, location=tuple(vc + V3((0.01, 0, 0))), rotation=(0, math.pi / 2, 0)); vp_ = bpy.context.object; log_uv(vp_); finish(vp_, acryl)
  feat('viewport', 'control', vc + V3((-(TW / 2 + 0.02), 0, 0)), reach_from='pilot', does='forward acrylic viewport: the pilot lies or kneels at it to see the sea floor')
  feat('pressure_sphere', 'control', SC - V3((0, 0, RI + TW / 2)), does='forged steel crew sphere', tags=['pressure_hull'], to_centre=[0.0, 0.0, RI + TW / 2])   # on the wall (bottom); the fit measures from the centre
  # entry trunk: a steel tube from the sphere up through the fairing into the sail, hatch on top
  ZS0, ZS1 = ZC + HH - 0.05, ZC + HH + 0.55                                           # sail foot / top
  bm = bmesh.new(); rings_ = []
  for z_ in (SC.z + RI - 0.06, ZS1 - 0.02):
    rings_.append([bm.verts.new(V3((SC.x + 0.3 * math.cos(2 * math.pi * k / 32), 0.3 * math.sin(2 * math.pi * k / 32), z_))) for k in range(32)])
  for k in range(32): bm.faces.new((rings_[0][k], rings_[0][(k + 1) % 32], rings_[1][(k + 1) % 32], rings_[1][k]))
  me = bpy.data.meshes.new('trunk'); bm.to_mesh(me); bm.free(); tr_ = bpy.data.objects.new('trunk', me); bpy.context.collection.objects.link(tr_)
  md = tr_.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.03; md.offset = 1; bpy.context.view_layer.objects.active = tr_; bpy.ops.object.modifier_apply(modifier='t'); log_uv(tr_); finish(tr_, steel)
  # ---- fairing: free-flooding skin over the top and sides, open underneath (water fills it as she dives)
  def hw(x):
    u = abs(x) / L2; return HW * max(0.05, 1 - u ** (3.0 if x > 0 else 2.2)) ** 0.5
  def hh(x):
    u = abs(x) / L2; return HH * max(0.05, 1 - u ** (3.0 if x > 0 else 2.2)) ** 0.5
  secs = []
  for i in range(41):
    x = -L2 + 0.02 + (2 * L2 - 0.04) * i / 40; w_, h_ = hw(x), hh(x)
    secs.append([(x, w_ * math.copysign(abs(math.cos(a)) ** 0.6, math.cos(a)), ZC + h_ * math.copysign(abs(math.sin(a)) ** 0.6, math.sin(a))) for a in [math.radians(-55 + 290 * k / 28) for k in range(29)]])
  bm = bmesh.new(); rows = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in secs]
  for i in range(len(rows) - 1):
    for k in range(28): bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k + 1], rows[i][k + 1]))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('fairing'); bm.to_mesh(me); bm.free()
  fair = bpy.data.objects.new('fairing', me); bpy.context.collection.objects.link(fair)
  md = fair.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.03; md.offset = -1; bpy.context.view_layer.objects.active = fair; bpy.ops.object.modifier_apply(modifier='t')
  log_uv(fair); finish(fair, hullp)
  box_cut(fair, (SC.x + RI - 0.2, -0.32, SC.z - 0.42), (L2 + 0.5, 0.32, SC.z + 0.22))     # window in the nose ahead of the viewport
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.36, depth=1.2, location=(SC.x, 0, ZC + HH)); _cut(fair, bpy.context.object)   # trunk passes up through the top
  # buoyancy foam: blocks under the top skin, either side of the trunk and aft of the sphere (closed: they float her)
  for (c_, s_) in (((-1.2, 0, ZC + 0.4), (2.4, 1.5, 0.75)), ((-2.6, 0, ZC + 0.1), (0.6, 0.7, 0.6)), ((1.15, 0.78, ZC + 0.55), (0.7, 0.3, 0.45)), ((1.15, -0.78, ZC + 0.55), (0.7, 0.3, 0.45))):   # all inside the skin (12 Dec: bigger blocks poked through the top)
    panel(V3(c_), s_, foam, bevel=0.06)
  # ---- sail: a hollow casing round the trunk with a hatch on top, strobe, antenna
  sx0, sx1 = SC.x - 0.55, SC.x + 0.55
  bm = bmesh.new(); rs_ = []
  for z_ in (ZS0, ZS1):
    rs_.append([bm.verts.new(V3((SC.x + 0.55 * math.copysign(abs(math.cos(a)) ** 0.5, math.cos(a)), 0.42 * math.copysign(abs(math.sin(a)) ** 0.5, math.sin(a)), z_))) for a in [2 * math.pi * k / 32 for k in range(32)]])
  for k in range(32): bm.faces.new((rs_[0][k], rs_[0][(k + 1) % 32], rs_[1][(k + 1) % 32], rs_[1][k]))
  me = bpy.data.meshes.new('sail'); bm.to_mesh(me); bm.free(); sl_ = bpy.data.objects.new('sail', me); bpy.context.collection.objects.link(sl_)
  md = sl_.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.03; md.offset = -1; bpy.context.view_layer.objects.active = sl_; bpy.ops.object.modifier_apply(modifier='t'); log_uv(sl_); finish(sl_, white)
  deck_ = panel(V3((SC.x, 0, ZS1 - 0.02)), (1.06, 0.8, 0.03), white, bevel=0.1)   # top 5 mm under the casing rim (flush was coplanar)
  bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.33, depth=0.2, location=(SC.x, 0, ZS1)); _cut(deck_, bpy.context.object)
  hring(V3((SC.x, 0, ZS1 + 0.01)), 0.36, 0.025, steel, seg=40, rseg=8)                  # hatch coaming ring
  n0_ = len(parts); disc(V3((SC.x, 0, ZS1 + 0.058)), 0.39, 0.04, steel, axis='z', sides=40)   # 3 mm over the coaming
  panel(V3((SC.x, 0, ZS1 + 0.093)), (0.25, 0.04, 0.03), dark, bevel=0.3)                   # hand wheel bar
  mover('hatch', n0_, kind='door', pivot=(SC.x - 0.4, 0, ZS1 + 0.039), axis=(0, 1, 0), open_deg=-110)
  feat('hatch', 'openable', V3((SC.x, 0, ZS1 + 0.08)), hinge=[0, 1, 0], node='hatch', does='entry hatch: dogged shut from inside before she dives')
  stb = V3((sx1 - 0.12, 0.28, ZS1 + 0.0)); sbar(stb, stb + V3((0, 0, 0.25)), 0.02, alloy, sides=8); disc(stb + V3((0, 0, 0.29)), 0.04, 0.07, lensw, axis='z', sides=16)   # forward on the sail deck, clear of the hatch swing (aft)
  feat('strobe', 'light', stb + V3((0, 0, 0.3)), dir=V3((0, 0, 1)), colour=[1.0, 1.0, 1.0], lumens=2000, source='xenon', does='flashes on the surface so the ship finds her')
  sbar(V3((sx1 - 0.14, -0.24, ZS1)), V3((sx1 - 0.14, -0.24, ZS1 + 1.0)), 0.012, dark, sides=6)
  feat('antenna', 'sound', V3((sx1 - 0.14, -0.24, ZS1 + 0.9)), cue='radio', does='VHF radio and the recovery beacon on the surface')
  # ---- stern and vertical thrusters (ducts on struts, propellers spin)
  def thruster(nm_, c_, ax_):
    if ax_ == 'x': ring(c_, 0.24, 0.035, alloy, seg=40, rseg=8, axis='x')
    else: hring(c_, 0.24, 0.035, alloy, seg=40, rseg=8)
    av_ = V3((1, 0, 0)) if ax_ == 'x' else V3((0, 0, 1)); sbar(c_ - av_ * 0.2, c_ - av_ * 0.03, 0.06, dark, sides=16)          # motor pod behind the blades
    n0_ = len(parts)
    for k in range(3):
      a = 2 * math.pi * k / 3 + 0.5
      if ax_ == 'x': d_ = V3((0, math.cos(a), math.sin(a))); b_ = panel(c_ + V3((0, 0.12, 0)), (0.025, 0.12, 0.06), blade, bevel=0.4); R_ = Matrix.Rotation(a, 4, 'X')
      else: b_ = panel(c_ + V3((0.12, 0, 0)), (0.12, 0.06, 0.025), blade, bevel=0.4); R_ = Matrix.Rotation(a, 4, 'Z')
      b_.data.transform(Matrix.Translation(c_) @ R_ @ Matrix.Translation(-c_)); b_.data.update()
    sbar(c_ - av_ * 0.02, c_ + av_ * 0.06, 0.035, dark, sides=12)                                 # hub; the blades turn inside the duct ring
    m_ = mover(nm_, n0_, kind='rotor', pivot=tuple(c_), axis=tuple(av_)); m_['rpm'] = F.get('thruster_rpm', 1200)
    feat(nm_, 'openable', c_ + av_ * 0.12, hinge=list(av_), node=nm_, does='electric thruster')
  for sgn in (-1, 1):
    tc = V3((-L2 - 0.1, sgn * 0.62, ZC - 0.05)); thruster('stern_thruster_%s' % ('port' if sgn > 0 else 'starboard'), tc, 'x')
    sbar(tc + V3((0.2, -sgn * 0.27, 0)), V3((-L2 + 0.55, sgn * 0.3, ZC - 0.05)), 0.03, alloy, sides=8)
    vc_ = V3((-0.6, sgn * (HW + 0.36), ZC + 0.35)); thruster('lift_thruster_%s' % ('port' if sgn > 0 else 'starboard'), vc_, 'z')
    sbar(vc_ + V3((0, -sgn * 0.27, 0)), V3((-0.6, sgn * (hw(-0.6) - 0.05), ZC + 0.35)), 0.035, alloy, sides=8)
  # ---- skids, frame, battery pods and drop weights low (they keep her upright)
  for sgn in (-1, 1):
    sk = [V3((-2.6, sgn * 0.85, 0.06)), V3((1.9, sgn * 0.85, 0.06)), V3((2.35, sgn * 0.85, 0.28))]; stube(sk, 0.05, alloy, seg=10, sub=3)
    for x_ in (-2.2, -0.4, 1.4): sbar(V3((x_, sgn * 0.85, 0.06)), V3((x_, sgn * 0.8, ZC - HH * 0.6)), 0.035, alloy, sides=8)
    sbar(V3((-1.9, sgn * 0.55, 0.42)), V3((0.1, sgn * 0.55, 0.42)), 0.2, dark, sides=20)        # battery pod (oil-filled)
    panel(V3((0.55, sgn * 0.55, 0.3)), (0.4, 0.3, 0.2), dark, bevel=0.1)                       # drop weight
  feat('drop_weights', 'control', V3((0.55, 0.55, 0.42)), does='steel weights released from the sphere to rise in an emergency')
  # ---- bow: manipulator arm, sample basket, lamps
  sh = V3((2.35, -0.45, 0.75)); disc(sh, 0.09, 0.12, dark, axis='y', sides=16)
  el = sh + V3((0.45, 0, 0.12)); wr = el + V3((0.35, 0, -0.25))
  sbar(sh, el, 0.05, alloy, sides=12); disc(el, 0.06, 0.1, dark, axis='y', sides=16); sbar(el, wr, 0.04, alloy, sides=12)
  for s_ in (-1, 1): sbar(wr, wr + V3((0.12, s_ * 0.05, -0.06)), 0.015, dark, sides=8)
  feat('manipulator', 'control', wr, does='hydraulic arm: picks samples off the sea floor')
  bk_ = V3((2.55, 0.35, 0.5)); open_vessel(bk_ + V3((0, 0, 0.12)), (0.4, 0.4, 0.2), alloy, wall=0.01)
  feat('sample_basket', 'control', bk_ + V3((0, 0, -0.07)), does='basket for rocks and creatures brought up')
  for sgn in (-1, 1):
    lp = V3((hw(2.85) * 0 + 2.9, sgn * 0.5, ZC + 0.3)); sbar(lp + V3((-0.2, 0, 0)), lp, 0.07, dark, sides=16); disc(lp + V3((0.01, 0, 0)), 0.06, 0.02, lensw, axis='x', sides=16)
    feat('lamp_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lp + V3((0.025, 0, 0)), dir=V3((1, 0, -0.3)).normalized(), colour=[1.0, 0.97, 0.92], lumens=15000, source='led')
  # ---- inside the sphere: floor, pilot seat at the viewport, two observer seats, controls, life support
  zf_ = SC.z - 0.62; panel(V3((SC.x, 0, zf_)), (1.2, 1.2, 0.03), dark, bevel=0.1)
  seats = {}
  for nm_, sx_, sy_ in (('pilot', SC.x + 0.2, 0.0), ('observer', SC.x - 0.4, 0.38), ('observer2', SC.x - 0.4, -0.38)):
    panel(V3((sx_, sy_, zf_ + 0.12)), (0.42, 0.4, 0.22), seatm, bevel=0.3); seats[nm_] = V3((sx_, sy_, zf_ + 0.24))
  USE.append(('pilot', *seats['pilot'])); USE.append(('observer', *seats['observer'])); USE.append(('observer', *seats['observer2']))
  js = V3((SC.x + 0.5, -0.22, zf_ + 0.35)); sbar(js - V3((0, 0, 0.1)), js, 0.012, dark, sides=8); disc(js, 0.025, 0.04, dark, axis='z', sides=12)
  feat('joystick', 'control', js, reach_from='pilot', does='thrusters: ahead, turn, up and down')
  dp = V3((SC.x + 0.5, 0.3, SC.z + 0.05)); panel(dp, (0.03, 0.3, 0.2), screen, bevel=0.2)
  feat('sonar_display', 'control', dp + V3((-0.02, 0, 0)), reach_from='pilot', does='sonar, depth, heading, life support readings')
  ut = V3((SC.x - 0.1, 0.0, SC.z + 0.55)); panel(ut, (0.18, 0.12, 0.08), dark, bevel=0.2)
  feat('underwater_telephone', 'sound', ut + V3((0, 0, -0.045)), cue='intercom', reach_from='pilot', does='acoustic telephone to the ship above')
  co = V3((SC.x - 0.65, 0.0, SC.z - 0.05)); sbar(co - V3((0, 0, 0.18)), co + V3((0, 0, 0.18)), 0.1, alloy, sides=16)
  feat('co2_scrubber', 'control', co + V3((0.11, 0, 0)), reach_from='observer', does='fan through soda lime: takes the breathed-out CO2 from the sphere air')
  for sgn in (-1, 1): sbar(V3((SC.x - 0.3, sgn * 0.62, zf_ + 0.05)), V3((SC.x - 0.3, sgn * 0.62, zf_ + 0.6)), 0.07, alloy, sides=12)
  feat('oxygen_valve', 'control', V3((SC.x - 0.3, 0.55, zf_ + 0.6)), reach_from='observer', does='oxygen bled into the sphere air')
  USE.append(('board', SC.x, 0.0, ZS1 + 0.1))


# ---------------------------------------------------------------------------------------------------------- airliner
def airliner():
  """era VII short-haul twin-engine airliner (original design, Turnwater's own): a round 4 m pressurised fuselage, a low
  swept wing with blended winglets, two high-bypass turbofans on pylons under the wing (each fan spins inside its
  nacelle), a swept fin and tailplane, a twin-wheel tricycle gear. Inside: a two-seat flight deck with side-sticks,
  thrust levers and displays, a forward galley and a lavatory, 25 rows of triple seats either side of one aisle with
  belts, overhead bins, reading lights and cabin speakers. Working parts: the two passenger doors are plug doors (pushed
  out of their frames, then swung forward on their arms), the forward cargo door lifts, every wheel rolls, the nose
  wheels steer, the fans turn."""
  Rf = F.get('fuse_r', 1.98); xn, xt = 19.2, -19.2; zc = F.get('fuse_zc', 3.4)
  paint = _mat('jet_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('paint', (0.6, 0.6, 0.59))), contrast=0.0, rough=0.25, smooth=True, spec=1.0)
  belly = _mat('belly_grey', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('belly', (0.3, 0.31, 0.32))), contrast=0.0, rough=0.3, smooth=True, spec=1.0)
  stripe = _mat('stripe_paint', None, 'rusty_painted_metal', 1.0, target=tuple(F.get('stripe', (0.02, 0.09, 0.12))), contrast=0.0, rough=0.25, smooth=True, spec=1.0)
  glass = _mat('glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  alloy = _mat('alloy', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.05, rough=0.3, smooth=True)
  dark = _mat('intake_dark', None, 'metal_plate', 3.0, target=(0.02, 0.02, 0.02), contrast=0.2, rough=0.6)
  blade = _mat('fan_titanium', None, 'metal_plate', 3.0, metal=1.0, target=(0.35, 0.36, 0.37), contrast=0.05, rough=0.3, smooth=True)
  rubber = _mat('rubber', None, 'brown_leather', 6.0, target=(0.035, 0.033, 0.03))
  seatm = _mat('seat_fabric', None, 'rough_linen', 2.0, target=tuple(F.get('seat', (0.05, 0.07, 0.12))), contrast=0.6, rough=0.8)
  trim = _mat('cabin_trim', None, 'brown_leather', 6.0, target=(0.42, 0.41, 0.39), contrast=0.2, rough=0.6)
  floor_ = _mat('cabin_carpet', None, 'rough_linen', 3.0, target=(0.08, 0.08, 0.09), contrast=0.5, rough=0.85)
  lens = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.5, 0.5, 0.5), contrast=0.05, rough=0.1, smooth=True)
  red = _mat('red_lens', None, 'metal_plate', 3.0, target=(0.3, 0.01, 0.01), contrast=0.05, rough=0.1, smooth=True)
  green = _mat('green_lens', None, 'metal_plate', 3.0, target=(0.01, 0.25, 0.04), contrast=0.05, rough=0.1, smooth=True)
  x_nb, x_tb = xn - 6.0, -9.5
  NOSE_TOP_ = ((0.0, 0.0), (0.383, 0.53), (0.525, 0.93), (0.625, 1.58), (0.8, 2.12), (1.0, Rf + 0.55))   # crown drop (m) along the nose
  def _mono(P_, u):   # monotone cubic (Fritsch-Carlson) through P_, flat at the barrel
    for i in range(len(P_) - 1):
      if u <= P_[i + 1][0] or i == len(P_) - 2: break
    sl_ = [(P_[k + 1][1] - P_[k][1]) / (P_[k + 1][0] - P_[k][0]) for k in range(len(P_) - 1)]
    m_ = [0.0] + [0.0 if sl_[k - 1] * sl_[k] <= 0 else 2 / (1 / sl_[k - 1] + 1 / sl_[k]) for k in range(1, len(P_) - 1)] + [sl_[-1]]
    h_ = P_[i + 1][0] - P_[i][0]; t = min(1.0, max(0.0, (u - P_[i][0]) / h_))
    return (2 * t ** 3 - 3 * t ** 2 + 1) * P_[i][1] + (t ** 3 - 2 * t ** 2 + t) * h_ * m_[i] + (-2 * t ** 3 + 3 * t ** 2) * P_[i + 1][1] + (t ** 3 - t ** 2) * h_ * m_[i + 1]
  def sect(x):
    if x > x_nb:   # nose: the crown runs on over the flight deck, breaks down steeply at the windscreen, then the radome; the keel stays low
      u = (x - x_nb) / (xn - x_nb); r = Rf * max(0.004, (1 - u ** 2.0)) ** 0.5
      top = zc + Rf - _mono(NOSE_TOP_, u); bot = zc - Rf + (Rf - 0.55) * u ** 2.5; return r, max((top - bot) / 2, r), (top + bot) / 2   # round radome tip
    if x < x_tb: u = (x_tb - x) / (x_tb - xt); r = Rf * (1 - 0.85 * u ** 1.2); return r, r, zc + (Rf - r) * 0.85
    return Rf, Rf, zc
  secs = []
  for i in range(72):
    u = i / 71; x = xt + 0.03 + (xn - xt - 0.06) * (1 - math.cos(math.pi * u)) / 2; hw, hh, z0 = sect(x)
    secs.append([(x, hw * math.cos(2 * math.pi * k / 72), z0 + hh * math.sin(2 * math.pi * k / 72)) for k in range(72)])
  fus = _loft(secs, paint, 'fuselage')
  md = fus.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.05; md.offset = -1; bpy.context.view_layer.objects.active = fus; bpy.ops.object.modifier_apply(modifier='sh')
  zfl = zc - 0.65                                                                              # cabin floor (a third of the way up: hold beneath)
  def side_y(z_, x_=0.0): hw, hh, z0 = sect(x_); return hw * math.sqrt(max(0.0, 1 - ((z_ - z0) / hh) ** 2))
  # ---- passenger plug doors (port side, +y): cut from the skin; pushed out 12 cm, then swung forward on their arms
  DOORS_ = (('door_fwd', x_nb + 0.4), ('door_aft', x_tb + 0.9))
  for nm_, xd_ in DOORS_:
    lo_, hi_ = (xd_ - 0.43, Rf - 0.55, zfl + 0.02), (xd_ + 0.43, Rf + 0.3, zfl + 1.88)
    d_ = cut_panel(fus, nm_, lo_, hi_, gap=0.004); n0_ = len(parts)
    panel(V3((xd_ - 0.25, side_y(zfl + 1.0, xd_) + 0.012, zfl + 1.0)), (0.12, 0.02, 0.04), dark, bevel=0.3)   # handle
    ys_ = side_y(zfl + 0.95, xd_)
    mover(nm_, n0_, kind='door', objs=[d_] + parts[n0_:], pivot=(xd_ + 0.43, ys_, zfl + 0.95), axis=(0, 0, 1), open_deg=-170, plug=(0, 0.14, 0))
    # stops: strips down both sides of the frame inside the skin, following its curve in short pieces, 4 mm inside the
    # door's inner face and lapping its edge by 2 cm (the door seats on them under pressure)
    for xs_ in (xd_ - 0.42, xd_ + 0.42):
      for k_ in range(16):   # straight rods chord the curve (sag < 1 mm), so they stay clear of the curved door
        za_, zb_ = zfl + 0.1 + k_ * 1.7 / 16 + 0.002, zfl + 0.1 + (k_ + 1) * 1.7 / 16 - 0.002
        def yin_(z_, d_=d_, xs_=xs_):   # the door's own inner face, found by a ray from the cabin centre line, then 12 mm in
          Mi_ = d_.matrix_world.inverted(); ok_, hp_, _n, _i = d_.ray_cast(Mi_ @ V3((xs_, 0.0, z_)), (Mi_.to_3x3() @ V3((0, 1, 0))).normalized())
          return (d_.matrix_world @ hp_).y - 0.012 if ok_ else side_y(z_, xd_) - 0.07
        bar(V3((xs_, yin_(za_), za_)), V3((xs_, yin_(zb_), zb_)), 0.008, trim, sides=8)
    feat(nm_, 'openable', V3((xd_, side_y(zfl + 0.95, xd_) + 0.01, zfl + 0.95)), hinge=[0, 0, 1], node=nm_, does='plug door: pushed out of its frame, then swung forward against the fuselage')
  # forward cargo door (starboard, under the floor): hinged at its top edge, lifts out and up
  xc_ = 9.0; zc0, zc1 = zc - 1.75, zc - 1.05
  cd_ = cut_panel(fus, 'cargo_door', (xc_ - 0.9, -Rf - 0.3, zc0), (xc_ + 0.9, -Rf + 0.75, zc1), gap=0.004); n0_ = len(parts)
  yt_ = -side_y(zc1, xc_)
  mover('cargo_door', n0_, kind='door', objs=[cd_], pivot=(xc_, yt_ - 0.02, zc1 + 0.02), axis=(1, 0, 0), open_deg=-100)
  for x_ in (xc_ - 0.92, xc_ + 0.92):
    panel(V3((x_, -side_y((zc0 + zc1) / 2, xc_) + 0.07, (zc0 + zc1) / 2)), (0.03, 0.016, 0.7), trim, bevel=0.2)   # stop strips inside the frame
  feat('cargo_door', 'openable', V3((xc_, -side_y((zc0 + zc1) / 2, xc_) - 0.01, (zc0 + zc1) / 2)), hinge=[1, 0, 0], node='cargo_door', does='forward hold door: bags and cargo in containers')
  # windows: oval cabin windows each side (glass on the skin), flight deck windscreen and side windows
  zw_ = zfl + 1.15
  for sgn in (-1, 1):
    for k in range(26):
      xw = x_nb - 1.4 - 0.79 * k
      if xw < x_tb + 0.2: break
      if sgn > 0 and any(abs(xw - xd_) < 0.75 for _, xd_ in DOORS_): continue
      hw_, hh_, z0_ = sect(xw); ph_ = math.asin(max(-1.0, min(1.0, (zw_ - z0_) / hh_)))   # sit the pane on the skin's slope there
      bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.5, depth=0.012, location=(xw, sgn * (side_y(zw_, xw) + 0.002 * math.cos(ph_)), zw_ + 0.002 * math.sin(ph_)), rotation=(-sgn * (math.pi / 2 - ph_), 0, 0))
      w_ = bpy.context.object; w_.scale = (0.24, 0.34, 1.0); bpy.ops.object.transform_apply(scale=True, rotation=True); log_uv(w_); finish(w_, glass)
  def skin_patch(x0, x1, a0, a1, mat, lift=0.008):
    bm = bmesh.new(); nx_, na_ = 8, 10; rows = []
    for i in range(nx_ + 1):
      x = x0 + (x1 - x0) * i / nx_; hw, hh, z0 = sect(x); row = []
      for j in range(na_ + 1):
        a = math.radians(a0 + (a1 - a0) * j / na_); row.append(bm.verts.new(V3((x, (hw + lift) * math.cos(a), z0 + (hh + lift) * math.sin(a)))))
      rows.append(row)
    for i in range(nx_):
      for j in range(na_): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
    me = bpy.data.meshes.new('glass'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('glass', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.012; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    log_uv(o); return finish(o, mat)
  # windscreen on the crown's break (two front panes either side of a centre post), two side windows each side
  for a0, a1 in ((52, 88.5), (91.5, 128)): skin_patch(xn - 2.85, xn - 2.25, a0, a1, glass)
  for a0, a1 in ((24, 49), (131, 156)): skin_patch(xn - 3.4, xn - 2.92, a0, a1, glass)
  for a0, a1 in ((30, 50), (130, 150)): skin_patch(xn - 3.95, xn - 3.48, a0, a1, glass)
  # cheatline and belly (belly band split at the doors on the port side and the cargo door)
  for sgn in (-1, 1):
    zl_ = zc - 0.55; ys_ = sgn * (side_y(zl_) + 0.004)
    cuts_ = sorted([(xd_ - 0.47, xd_ + 0.47) for _, xd_ in DOORS_]) if sgn > 0 else []
    xa_ = x_tb + 0.3; segs_ = []
    for c0_, c1_ in cuts_: segs_.append((xa_, c0_)); xa_ = c1_
    segs_.append((xa_, x_nb - 0.5))
    for u0, u1 in [s_ for s_ in segs_ if s_[1] - s_[0] > 0.05]: panel(V3(((u0 + u1) / 2, ys_, zl_)), (u1 - u0, 0.012, 0.18), stripe, bevel=0.3)
  # ---- wing: low, swept, with blended winglets; nav, strobe and landing lights
  span = F.get('span_m', 34.0); c0, c1 = F.get('root_chord_m', 6.6), F.get('tip_chord_m', 1.6); xw0 = F.get('wing_x_m', 3.2); zw = zc - Rf * 0.7; sw = math.radians(F.get('sweep_deg', 25)); dh = math.radians(5.5)
  for sgn in (-1, 1):
    swept_wing(sgn * 1.5, sgn * span / 2, c0, c1, 0.13, xw0, sw, zw, paint, dihedral=dh, st=14)
    ytp = span / 2; xtp = xw0 - (ytp - 1.5) * math.tan(sw); ztp = zw + (ytp - 1.5) * math.tan(dh)
    o = swept_wing(0.0, 2.2, c1 * 0.95, 0.5, 0.09, 0.0, math.radians(40), 0.0, paint, st=4, name='winglet')
    o.data.transform(Matrix.Translation(V3((xtp - 0.05, sgn * (ytp - 0.03), ztp + 0.04))) @ Matrix.Diagonal((1, sgn, 1, 1)) @ Matrix.Rotation(math.pi / 2 * 0.92, 4, 'X'))
    if sgn < 0: o.data.flip_normals()
    o.data.update()
    lp = V3((xtp - c1 * 0.25, sgn * (ytp + 0.03), ztp + 0.05)); panel(lp, (0.3, 0.03, 0.1), red if sgn > 0 else green, bevel=0.4)
    feat('nav_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lp + V3((0, sgn * 0.016, 0)), dir=V3((0, sgn, 0)), colour=[1.0, 0.05, 0.03] if sgn > 0 else [0.05, 1.0, 0.2], lumens=60, source='led')
    lr = V3((xw0 - 2.6 * math.tan(sw) + 0.02, sgn * 4.1, zw + 2.6 * math.tan(dh) + 0.0)); panel(lr, (0.02, 0.3, 0.1), lens, bevel=0.4)
    feat('landing_light_%s' % ('port' if sgn > 0 else 'starboard'), 'light', lr + V3((0.012, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.97, 0.9], lumens=50000, source='led')
  # ---- engines: open nacelle, fan + spinner on their own node (spins), core and exhaust cone behind
  ye_ = F.get('engine_y_m', 5.9); Re_ = F.get('nacelle_r', 1.0)
  for sgn in (-1, 1):
    ye = sgn * ye_; zwl = zw + (ye_ - 1.5) * math.tan(dh); xle_ = xw0 - (ye_ - 1.5) * math.tan(sw); xe0 = xle_ + 2.2; xe1 = xe0 - 4.0; ze = zwl - Re_ - 0.25
    bm = bmesh.new(); rr_ = []
    for x_, r_ in ((xe0, Re_ * 0.97), (xe0 - 0.6, Re_), (xe0 - 2.6, Re_ * 0.96), (xe1, Re_ * 0.82)):
      rr_.append([bm.verts.new(V3((x_, ye + r_ * math.cos(2 * math.pi * k / 40), ze + r_ * math.sin(2 * math.pi * k / 40)))) for k in range(40)])
    for i in range(3):
      for k in range(40): bm.faces.new((rr_[i][k], rr_[i][(k + 1) % 40], rr_[i + 1][(k + 1) % 40], rr_[i + 1][k]))
    me = bpy.data.meshes.new('nacelle'); bm.to_mesh(me); bm.free(); nc_ = bpy.data.objects.new('nacelle', me); bpy.context.collection.objects.link(nc_)
    md = nc_.modifiers.new('t', 'SOLIDIFY'); md.thickness = 0.09; md.offset = -1; bpy.context.view_layer.objects.active = nc_; bpy.ops.object.modifier_apply(modifier='t'); log_uv(nc_); finish(nc_, paint)
    ring(V3((xe0 + 0.01, ye, ze)), Re_ * 0.93, 0.05, alloy, seg=48, rseg=8, axis='x')                # intake lip
    sbar(V3((xe0 - 1.0, ye, ze)), V3((xe1 - 0.9, ye, ze)), Re_ * 0.55, dark, sides=28)                # core behind the fan
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=Re_ * 0.4, radius2=0.05, depth=1.0, location=(xe1 - 1.35, ye, ze), rotation=(0, -math.radians(90), 0)); ec_ = bpy.context.object; log_uv(ec_); finish(ec_, alloy)
    fc = V3((xe0 - 0.7, ye, ze)); n0_ = len(parts)
    bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=Re_ * 0.3, radius2=0.03, depth=0.55, location=tuple(fc + V3((0.3, 0, 0))), rotation=(0, math.radians(90), 0)); sp_ = bpy.context.object; log_uv(sp_); finish(sp_, alloy)
    for k in range(18):
      # blade tips 2 cm inside the casing (the nacelle skin thickens outward from its 1.0 R inner face)
      rt_ = Re_ * 0.975; a = 2 * math.pi * k / 18; b_ = panel(fc + V3((0, (Re_ * 0.3 + rt_) / 2, 0)), (0.05, rt_ - Re_ * 0.3, 0.16), blade, bevel=0.3)
      b_.data.transform(Matrix.Translation(fc) @ Matrix.Rotation(a, 4, 'X') @ Matrix.Translation(-fc) @ Matrix.Translation(fc + V3((0, (Re_ * 0.3 + rt_) / 2, 0))) @ Matrix.Rotation(0.6, 4, 'Y') @ Matrix.Translation(-(fc + V3((0, (Re_ * 0.3 + rt_) / 2, 0))))); b_.data.update()
    fm_ = mover('fan_%s' % ('port' if sgn > 0 else 'starboard'), n0_, kind='rotor', pivot=tuple(fc), axis=(1, 0, 0)); fm_['rpm'] = F.get('fan_rpm', 4800)
    feat('fan_%s' % ('port' if sgn > 0 else 'starboard'), 'openable', fc + V3((0.6, 0, 0)), hinge=[1, 0, 0], node='fan_%s' % ('port' if sgn > 0 else 'starboard'), does='turbofan: the fan moves most of the air and the thrust')
    panel(V3((xe0 - 2.4, ye, (ze + Re_ + 0.03 + zwl + 0.25) / 2)), (2.8, 0.32, zwl + 0.25 - ze - Re_ - 0.03), paint, bevel=0.3)   # pylon into the wing, behind the fan, its foot in the casing skin
  # ---- tail: swept fin with beacon, tailplane; tail cone light
  hf = F.get('fin_h_m', 5.8); xf0 = xt + 7.0; _, hh_, z0_ = sect(xf0 - 1.2); zf0 = z0_ + hh_ * 0.75
  o = swept_wing(0.0, hf, 5.4, 1.9, 0.11, 0.0, math.radians(35), 0.0, paint, st=8, name='fin'); o.data.transform(Matrix.Translation(V3((xf0, 0, zf0))) @ Matrix.Rotation(math.pi / 2, 4, 'X')); o.data.update()
  for sgn in (-1, 1): swept_wing(sgn * 0.6, sgn * F.get('tail_span_m', 12.4) / 2, 3.6, 1.3, 0.1, xt + 6.6, math.radians(30), sect(xt + 5.5)[2] + 0.1, paint, dihedral=math.radians(5), st=8, name='tailplane')
  fx_ = xf0 - hf * math.tan(math.radians(35)) - 0.9; bc = V3((fx_, 0, zf0 + hf + 0.02)); disc(bc + V3((0, 0, 0.04)), 0.06, 0.08, red, axis='z', sides=16)
  feat('beacon_top', 'light', bc + V3((0, 0, 0.05)), dir=V3((0, 1, 0)), colour=[1.0, 0.05, 0.03], lumens=600, source='led', does='red anti-collision beacon')
  tl = V3((xt + 0.02, 0, sect(xt + 0.05)[2])); panel(tl, (0.03, 0.12, 0.1), lens, bevel=0.4)
  feat('tail_light', 'light', tl + V3((-0.016, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 1.0, 1.0], lumens=80, source='led')
  # ---- landing gear: twin nose wheels that steer about the leg, twin-wheel main legs under the wing roots
  Rn, Rm = 0.39, 0.58; xng = xn - 4.6; xmg = F.get('main_x', -1.4); ymg = F.get('main_y', 3.8)
  def wheel(c_, R_, w_):
    ring(c_, R_ - w_ / 2, w_ / 2, rubber, seg=48, rseg=12); bar(c_ + V3((0, -w_ * 0.45, 0)), c_ + V3((0, w_ * 0.45, 0)), R_ * 0.55, alloy, sides=24)
  leg_n = V3((xng, 0, 0)); n1_ = len(parts); bar(V3((xng, -0.405, Rn)), V3((xng, 0.405, Rn)), 0.047, alloy, sides=10)   # nose axle
  for sy_ in (-1, 1):
    n0_ = len(parts); wheel(V3((xng, sy_ * 0.28, Rn)), Rn, 0.24)
    mover('nose_wheel_%s' % ('left' if sy_ > 0 else 'right'), n0_, steer=(0, 0, 1), steer_pivot=(xng, 0, Rn), suspended=False, objs=parts[n0_:], carries=parts[n1_:n1_ + 1])
  bar(V3((xng, 0, Rn)), V3((xng + 0.15, 0, sect(xng)[2] - sect(xng)[1] + 0.12)), 0.09, alloy, sides=14)
  for sgn in (-1, 1):
    for sw_, wy_ in (('in', ymg - 0.45), ('out', ymg + 0.45)):
      c_ = V3((xmg, sgn * wy_, Rm)); n0_ = len(parts); wheel(c_, Rm, 0.38); mover('main_wheel_%s_%s' % ('left' if sgn > 0 else 'right', sw_), n0_, suspended=False)
    bar(V3((xmg, sgn * (ymg - 0.66), Rm)), V3((xmg, sgn * (ymg + 0.66), Rm)), 0.07, alloy, sides=12)            # axle
    bar(V3((xmg, sgn * ymg, Rm)), V3((xmg + 0.3, sgn * ymg, zw + (ymg - 1.5) * math.tan(dh) + 0.05)), 0.13, alloy, sides=16)   # leg into the wing
  # ---- flight deck: two seats, side-sticks, thrust levers, displays, radio
  zfd = zfl; xfd = xn - 3.75; panel(V3((xn - 2.8, 0, zc + 0.25)), (0.4, 1.6, 0.55), dark, bevel=0.2)
  for k, yy in enumerate((-0.58, -0.2, 0.2, 0.58)): panel(V3((xn - 3.02, yy, zc + 0.3)), (0.02, 0.34, 0.3), glass, bevel=0.2)
  feat('displays', 'control', V3((xn - 3.04, -0.2, zc + 0.3)), reach_from='pilot', does='flight, navigation and engine displays')
  seats = {}
  for nm_, y_ in (('pilot', -0.55), ('copilot', 0.55)):
    panel(V3((xfd, y_, zfd + 0.45)), (0.5, 0.5, 0.12), seatm, bevel=0.4); panel(V3((xfd - 0.28, y_, zfd + 0.9)), (0.1, 0.5, 0.75), seatm, pitch=-0.15, bevel=0.4)
    ss_ = V3((xfd + 0.25, y_ + (-0.38 if y_ < 0 else 0.38), zfd + 0.75)); bar(ss_ - V3((0, 0, 0.12)), ss_, 0.015, dark, sides=8)
    feat('sidestick_%s' % nm_, 'control', ss_, reach_from=nm_, tags=['yoke'], does='side-stick: pitch and roll through the flight computers')
    seats[nm_] = V3((xfd, y_, zfd + 0.51))
  tq = V3((xfd + 0.5, 0, zfd + 0.7)); panel(tq, (0.45, 0.3, 0.25), dark, bevel=0.3)
  for k in range(2): bar(tq + V3((0, -0.06 + 0.12 * k, 0.12)), tq + V3((0.06, -0.06 + 0.12 * k, 0.26)), 0.015, alloy, sides=8)
  feat('thrust_levers', 'control', tq + V3((0.04, 0, 0.24)), reach_from='pilot', tags=['throttle'], does='two thrust levers on the pedestal')
  feat('radio', 'sound', tq + V3((-0.15, 0, 0.13)), cue='radio', reach_from='pilot', does='radios and the cabin address system')
  panel(V3((xfd - 0.75, 0, zfd + 0.95)), (0.06, 2.3, 1.85), trim, bevel=0.1)                         # flight deck bulkhead (door opening cut below)
  # ---- cabin: floor, galley, lavatory, seat rows, overhead bins, lights, speakers
  panel(V3(((x_nb + 2.0 + x_tb - 1.5) / 2, 0, zfl)), (x_nb + 2.0 - (x_tb - 1.5), 3.4, 0.04), floor_, bevel=0.1)
  gx = x_nb - 0.6; panel(V3((gx, -0.95, zfl + 0.95)), (0.7, 1.0, 1.8), trim, bevel=0.05)
  feat('galley', 'openable', V3((gx - 0.36, -0.95, zfl + 1.0)), hinge=[0, 0, 1], does='ovens, coffee makers and trolleys')
  lv_ = V3((x_tb + 0.75, -0.95, zfl + 0.95)); panel(lv_, (1.0, 1.0, 1.8), trim, bevel=0.05)
  feat('lavatory', 'openable', lv_ + V3((0.51, 0, 0)), hinge=[0, 0, 1], does='toilet and basin')
  rows_ = []; xr0 = x_nb - 1.6
  for r_ in range(25):
    xr = xr0 - 0.79 * r_
    if any(abs(xr - xd_) < 0.7 for _, xd_ in DOORS_) or xr < x_tb + 1.6: continue
    rows_.append(xr)
  for xr in rows_:
    for sgn in (-1, 1):
      yc_ = sgn * 1.05; panel(V3((xr, yc_, zfl + 0.43)), (0.46, 1.42, 0.1), seatm, bevel=0.3); panel(V3((xr - 0.24, yc_, zfl + 0.82)), (0.08, 1.42, 0.68), seatm, pitch=-0.12, bevel=0.3)
      panel(V3((xr - 0.02, yc_, zfl + 0.2)), (0.3, 1.3, 0.36), alloy, bevel=0.1)                      # seat frame
  for k, xr in enumerate(rows_[:3] + rows_[-2:]):
    for sgn in (1, -1): USE.append(('passenger', xr, sgn * 1.05, zfl + 0.48))
  USE.append(('stand', rows_[0], 0.25, zfl + 0.02))                                                   # in the aisle at row one: bags into the bins
  xb_ = rows_[0] + 0.2; a_ = V3((xb_, 0.85, zfl + 0.5)); b_ = V3((xb_, 1.25, zfl + 0.5)); bar(a_, b_, 0.008, dark, sides=4)
  feat('seat_belt', 'control', (a_ + b_) / 2, reach_from='passenger', tags=['seat_belt'], does='lap belt at every seat')
  for sgn in (-1, 1):
    bl_ = (rows_[0] + 0.3 + rows_[-1] - 0.3) / 2; panel(V3((bl_, sgn * 1.17, zfl + 1.75)), (rows_[0] - rows_[-1] + 0.6, 0.42, 0.4), trim, bevel=0.1)
  feat('overhead_bins', 'openable', V3((rows_[0], 0.97, zfl + 1.55)), hinge=[1, 0, 0], reach_from='stand', does='bins over each row for cabin bags')
  rl = V3((rows_[0], 1.0, zfl + 1.545)); panel(rl, (0.1, 0.1, 0.02), lens, bevel=0.4)
  feat('reading_light', 'light', rl + V3((0, 0, -0.012)), dir=V3((0, 0, -1)), colour=[1.0, 0.95, 0.85], lumens=120, source='led', reach_from='passenger', tags=['light', 'reading_light'])
  sp = V3((rows_[4], 0.0, zc + Rf - 0.075)); panel(sp, (0.15, 0.15, 0.02), dark, bevel=0.4)
  feat('cabin_speaker', 'sound', sp + V3((0, 0, -0.012)), cue='cabin_chime', does='chimes and announcements')
  USE.append(('pilot', *seats['pilot'])); USE.append(('copilot', *seats['copilot']))
  xd1_ = DOORS_[0][1]; USE.append(('door', xd1_, side_y(zfl + 0.95, xd1_) - 0.4, zfl + 0.05)); USE.append(('board', xd1_, Rf + 0.8, zfl)); USE.append(('cargo', xc_, -Rf - 0.6, 0.0))


# ---------------------------------------------------------------------------------------------------------- steam tug
def steamtug():
  """era VI harbour and coastal steam tug (original design, Turnwater's own): a short, beamy riveted steel hull with a
  high sheered bow, a rounded counter stern, black topsides over a red bottom and a rope fender round the stem; a steel
  engine casing amidships carrying a varnished teak wheelhouse forward and one tall raked buff funnel with a black top,
  cowl ventilators and a ship's boat on davits; a pole foremast; the towing hook on its beam and two towing arches over
  the low after deck so the tow line can't foul anything as it sweeps across. Working parts: the towing hook swings
  across the stern, the wheelhouse door opens."""
  H = F.get('hull_m', [28.0, 7.6, 3.8]); L2, B2, D = H[0] / 2, H[1] / 2, H[2]
  # 15 Dec (b3 work vehicles form): each fit key on = the part built, off/absent = the old build
  tplate_, tfend_, trail_, tglaz_, tmast_ = (bool(F.get(k_, False)) for k_ in ('tug_plating', 'tug_fendering', 'tug_rails', 'tug_glazing', 'tug_mast'))
  hullp = _mat('hull_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('paint', (0.03, 0.03, 0.03))), contrast=0.2, rough=0.4)
  _hp, _lp = F.get('paint', (0.03, 0.03, 0.03)), F.get('paint_low', (0.2, 0.04, 0.03))
  _boot(M[hullp], F.get('boot_z', 2.9), tuple(0.03 * t / max(c, 1e-3) for t, c in zip(_lp, _hp)))
  housep = _mat('house_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('house_paint', (0.42, 0.38, 0.3))), contrast=0.2, rough=0.45)
  teak = _mat('wheelhouse_teak', None, 'rough_wood', 2.5, target=tuple(F.get('teak', (0.16, 0.09, 0.05))), contrast=0.4, rough=0.45)
  buff = _mat('funnel_buff', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('funnel_paint', (0.42, 0.31, 0.15))), contrast=0.15, rough=0.4)
  black = _mat('black_paint', None, 'metal_plate', 3.0, target=(0.025, 0.025, 0.025), contrast=0.2, rough=0.5)
  deckw = _mat('deck_planks', None, 'rough_wood', 2.2, target=tuple(F.get('deck_timber', (0.22, 0.18, 0.13))), contrast=0.45, rough=0.8)
  steel = _mat('bare_steel', None, 'metal_plate', 3.0, metal=1.0, target=(0.33, 0.33, 0.32), contrast=0.25, rough=0.5)
  brass = _mat('brass', None, 'metal_plate', 3.0, metal=1.0, target=(0.45, 0.33, 0.12), contrast=0.15, rough=0.3, smooth=True)
  rope = _mat('rope_fender', None, 'rough_linen', 3.0, target=(0.2, 0.16, 0.1), contrast=0.6, rough=0.9)
  white = _mat('boat_white', None, 'rusty_painted_metal', 2.0, target=(0.55, 0.55, 0.52), contrast=0.15, rough=0.4)
  dglass = _mat('window_glass', None, 'metal_plate', 3.0, target=(0.02, 0.025, 0.03), contrast=0.0, rough=0.05, smooth=True)
  lensw = _mat('lamp_lens', None, 'metal_plate', 3.0, target=(0.6, 0.6, 0.55), contrast=0.0, rough=0.08, smooth=True)
  lensr = _mat('port_lens', None, 'metal_plate', 3.0, target=(0.35, 0.01, 0.01), contrast=0.0, rough=0.08, smooth=True)
  lensg = _mat('stbd_lens', None, 'metal_plate', 3.0, target=(0.01, 0.3, 0.06), contrast=0.0, rough=0.08, smooth=True)
  bronze = _mat('prop_bronze', None, 'metal_plate', 3.0, metal=1.0, target=(0.5, 0.33, 0.14), contrast=0.1, rough=0.3, smooth=True)

  # ---- hull: one half-breadth function, sheer rising strongly to the bow and a little to the counter
  def ztop(x): return D + 1.0 * max(0.0, (x - 1.0) / (L2 - 1.0)) ** 2 + 0.35 * max(0.0, (-x - 4.0) / (L2 - 4.0)) ** 2
  def zbot(x):
    if x > 8.0: return 2.4 * ((x - 8.0) / (L2 - 8.0)) ** 2.2            # cutaway forefoot
    if x < -7.0: return 2.3 * ((-7.0 - x) / (L2 - 7.0)) ** 1.4           # the run lifts into the counter
    return 0.0
  def xstem(z): return L2 - 0.6 + 0.6 * min(1.0, z / (D + 1.0))           # slightly raked straight stem
  def hb(x, z):
    zb = zbot(x); r = 1.1; dz = z - zb
    y = B2 - r + math.sqrt(max(0.0, r * r - (r - dz) ** 2)) if dz < r else B2
    y *= 1.0 + 0.03 * min(1.0, max(0.0, (z - 2.0) / 2.0))                    # a little flare above the waterline
    if x > 2.0:
      s = min(1.0, max(0.0, (x - 2.0) / max(0.5, xstem(z) - 2.0))); y *= max(0.0, 1.0 - s ** (1.7 + 0.5 * min(1.0, z / D))) ** 0.6
    if x < -4.0:   # rounded counter: elliptic in plan at the deck, finer below the water
      s = min(1.0, (-4.0 - x) / (L2 - 4.0)); k_ = 0.55 + 0.45 * min(1.0, max(0.0, z / D))
      y *= max(0.0, 1.0 - s ** (2.0 * k_ + 0.6)) ** 0.5
    return max(0.0, y)
  def ring_at(x, z0, z1, nz=14, ny=9):
    zs = [z0 + (z1 - z0) * (k / (nz - 1)) ** 0.85 for k in range(nz)]
    st = [(x, max(0.004, hb(x, z)), z) for z in zs]; yt, yb = st[-1][1], st[0][1]
    top = [(x, yt * (1 - 2 * j / (ny - 1)), z1) for j in range(1, ny - 1)]
    po = [(x, -y_, z_) for (x_, y_, z_) in st[::-1]]
    bot = [(x, -yb * (1 - 2 * j / (ny - 1)), z0) for j in range(1, ny - 1)]
    return st + top + po + bot
  xs = []; x_ = -L2 + 0.05
  while x_ < L2 - 0.75:
    xs.append(x_); x_ += 0.25 if (x_ < -11.0 or x_ > 9.0) else 0.8
  xs += [L2 - 0.6, L2 - 0.4, L2 - 0.2, L2 - 0.05]
  secs = []
  for x_ in xs:
    z0 = zbot(x_); z1 = ztop(x_)
    if x_ > L2 - 0.6: z0 = max(z0, (x_ - (L2 - 0.6)) / 0.6 * (D + 1.0))
    secs.append(ring_at(x_, min(z0, z1 - 0.3), z1))
  hull = _loft(secs, hullp, 'hull')
  def edge(x): return hb(x, ztop(x))
  if tplate_:   # 15 Dec (b3 work vehicles form): the hull plated as built, not painted stripes. Four strakes a side of 4.8 m plates, each
    # plate's lower edge lapped 1 cm proud over the one below; the butts staggered half a plate strake by strake; every lap
    # and butt closed by a row of snap rivet heads. Bands and rivets sit on the lofted skin itself (nearest point and
    # normal on the hull mesh), so nothing floats where the loft's chords cut inside the curve.
    from mathutils.bvhtree import BVHTree
    bmh_ = bmesh.new(); bmh_.from_mesh(hull.data); bmh_.transform(hull.matrix_world); bmh_.normal_update(); bvh_ = BVHTree.FromBMesh(bmh_)
    bmB_, bmR_ = bmesh.new(), bmesh.new()
    def surf_(x, y, z):
      loc_, n_, i_, d_ = bvh_.find_nearest(V3((x, y, z)))
      if n_.y * (1 if y >= 0 else -1) < 0: n_ = -n_
      return loc_, n_.normalized()
    def band_(samp, along):   # a lap: flush on the along side, its other edge standing 1 cm proud
      rows_ = []
      for i_, (p_, n_) in enumerate(samp):
        t_ = (samp[min(i_ + 1, len(samp) - 1)][0] - samp[max(i_ - 1, 0)][0]).normalized(); b_ = t_.cross(n_).normalized()
        if b_.dot(along) < 0: b_ = -b_
        rows_.append([bmB_.verts.new(p_ + b_ * 0.03 - n_ * 0.003), bmB_.verts.new(p_ + b_ * 0.03 + n_ * 0.001), bmB_.verts.new(p_ - b_ * 0.03 + n_ * 0.011), bmB_.verts.new(p_ - b_ * 0.03 - n_ * 0.003)])
      for i_ in range(len(rows_) - 1):
        for k_ in range(4): bmB_.faces.new((rows_[i_][k_], rows_[i_][(k_ + 1) % 4], rows_[i_ + 1][(k_ + 1) % 4], rows_[i_ + 1][k_]))
      bmB_.faces.new(rows_[0][::-1]); bmB_.faces.new(rows_[-1])
    def rivet_(p_, n_, r_=0.016, h_=0.012, sg_=4):
      a_ = n_.cross(V3((0, 0, 1))); a_ = a_.normalized() if a_.length > 1e-4 else V3((1, 0, 0)); b_ = n_.cross(a_)
      cs_ = [(math.cos(2 * math.pi * k_ / sg_), math.sin(2 * math.pi * k_ / sg_)) for k_ in range(sg_)]
      r0_ = [bmR_.verts.new(p_ + (a_ * c_ + b_ * s_) * r_) for c_, s_ in cs_]; r1_ = [bmR_.verts.new(p_ + n_ * h_ * 0.6 + (a_ * c_ + b_ * s_) * r_ * 0.7) for c_, s_ in cs_]
      tp_ = bmR_.verts.new(p_ + n_ * h_)
      for k_ in range(sg_):
        j_ = (k_ + 1) % sg_; bmR_.faces.new((r0_[k_], r0_[j_], r1_[j_], r1_[k_])); bmR_.faces.new((r1_[k_], r1_[j_], tp_))
      bmR_.faces.new(r0_[::-1])
    zl_ = (1.0, 2.0, 3.0); ok_ = lambda x, z: zbot(x) + 0.15 < z < ztop(x) - 0.12 and hb(x, z) > 0.15 and x < xstem(z) - 0.3
    for sgn in (-1, 1):
      up_ = V3((0, 0, 1)); fw_ = V3((1, 0, 0))
      for z_ in zl_:   # the laps, each run along its seam
        run_ = []
        for i_ in range(int(2 * L2 / 0.2) + 1):
          x_ = -L2 + 0.1 + 0.2 * i_
          if ok_(x_, z_): run_.append(surf_(x_, sgn * hb(x_, z_), z_))
          elif len(run_) >= 3: break
          else: run_ = []
        if len(run_) < 3: continue
        band_(run_, up_)
        for p_, n_ in run_[1:-1]: rivet_(p_ + n_ * 0.004, n_)
      for i_, (za_, zb_) in enumerate(zip((0.15,) + zl_, zl_ + (99.0,))):   # the butts, staggered strake by strake
        for k_ in range(7):
          x_ = -L2 + 1.0 + 4.8 * k_ + 2.4 * (i_ % 2); z0_ = max(za_, zbot(x_) + 0.15) + 0.03; z1_ = min(zb_, ztop(x_) - 0.12) - 0.03
          if z1_ - z0_ < 0.25 or not (ok_(x_, z0_) and ok_(x_, z1_)): continue
          n_z = max(3, int((z1_ - z0_) / 0.1) + 1); run_ = [surf_(x_, sgn * hb(x_, z0_ + (z1_ - z0_) * j_ / (n_z - 1)), z0_ + (z1_ - z0_) * j_ / (n_z - 1)) for j_ in range(n_z)]
          band_(run_, fw_)
          for p_, n_ in run_[1:-1:2]: rivet_(p_ + n_ * 0.004, n_)
    for bm_, nm_ in ((bmB_, 'plate_laps'), (bmR_, 'rivets')):
      bmesh.ops.recalc_face_normals(bm_, faces=bm_.faces); me_ = bpy.data.meshes.new(nm_); bm_.to_mesh(me_); bm_.free()
      o_ = bpy.data.objects.new(nm_, me_); bpy.context.collection.objects.link(o_); log_uv(o_); finish(o_, hullp)
    bmh_.free()
  # planked deck laid over the steel deck, 4 cm thick, inside the bulwark
  dsecs = []
  for x_ in [-L2 + 0.6 + 0.4 * k for k in range(int((2 * L2 - 1.6) / 0.4))]:
    y_ = max(0.05, edge(x_) - 0.14); z_ = ztop(x_)
    dsecs.append([(x_, y_, z_ - 0.02), (x_, y_, z_ + 0.04), (x_, -y_, z_ + 0.04), (x_, -y_, z_ - 0.02)])
  _loft(dsecs, deckw, 'deck')
  # bulwark: a steel plate rising 1.0 m along the sheer, solid from the stem to the counter, with a capping rail
  bx = [-L2 + 0.25 + 0.3 * k for k in range(int((2 * L2 - 1.0) / 0.3))] + [xstem(D) - 0.35]
  for sgn in (-1, 1):
    bm = bmesh.new(); lo_ = [bm.verts.new(V3((x_, sgn * (edge(x_) - 0.004), ztop(x_) - 0.06))) for x_ in bx]; hi_ = [bm.verts.new(V3((x_, sgn * (edge(x_) - 0.004), ztop(x_) + 1.0))) for x_ in bx]
    for i in range(len(lo_) - 1): bm.faces.new((lo_[i], lo_[i + 1], hi_[i + 1], hi_[i]) if sgn > 0 else (hi_[i], hi_[i + 1], lo_[i + 1], lo_[i]))
    me = bpy.data.meshes.new('bulwark'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('bulwark', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.08; md.offset = 1.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh'); log_uv(o); finish(o, hullp)
    stube([V3((x_, sgn * (edge(x_) - 0.04), ztop(x_) + 1.04)) for x_ in bx[::2]], 0.06, teak, seg=8, sub=2)            # teak capping rail
    stube([V3((x_, sgn * (edge(x_) + 0.03), D - 0.35 + (ztop(x_) - D))) for x_ in bx[1:-1:2]], 0.07, black, seg=8, sub=2)   # rubbing strake
    for x_ in ((-10.5, -7.5, -4.5, -1.5, 1.5, 4.5) if tfend_ else (-8.0, -4.0, 0.0, 4.0)):   # rope fenders hung over the bulwark
      if tfend_:   # 15 Dec (b3 work vehicles form): six fenders a side, each a rounded rope bolster bound with two seizings,
        # hung clear of the rubbing strake it bears on (the old ones sat inside the strake)
        yf_ = sgn * (edge(x_) + 0.27); zf_ = ztop(x_) + 0.2; fb_ = V3((x_, yf_, zf_ - 0.5))
        _lathe(fb_, V3((0, 0, 1)), [(0.0, 0.03), (0.02, 0.1), (0.06, 0.145), (0.12, 0.16), (0.68, 0.16), (0.74, 0.145), (0.78, 0.1), (0.8, 0.03)], rope, seg=14)
        for d_ in (0.2, 0.6): _hoop(fb_ + V3((0, 0, d_)), V3((0, 0, 1)), 0.152, 0.172, -0.02, 0.02, rope, seg=10, bev=0.006)
        stube([V3((x_, yf_, zf_ + 0.3)), V3((x_, sgn * (edge(x_) + 0.06), ztop(x_) + 1.0)), V3((x_, sgn * (edge(x_) - 0.25), ztop(x_) + 1.0))], 0.02, rope, seg=6, sub=2)
        continue
      yf_ = sgn * (edge(x_) + 0.17); zf_ = ztop(x_) + 0.2; sbar(V3((x_, yf_, zf_ - 0.5)), V3((x_, yf_, zf_ + 0.3)), 0.16, rope, sides=14)
      stube([V3((x_, yf_, zf_ + 0.3)), V3((x_, sgn * (edge(x_) + 0.02), ztop(x_) + 1.0)), V3((x_, sgn * (edge(x_) - 0.25), ztop(x_) + 1.0))], 0.02, rope, seg=6, sub=2)
  # bow fender: a thick rope pudding down the stem
  stube([V3((xstem(z_) + 0.12, 0, z_)) for z_ in (D + 0.9, D + 0.3, D - 0.4, D - 1.1)], 0.22, rope, seg=12, sub=3)
  if tfend_:   # a rope pudding round the counter below the rubbing strake; closed fairleads on the capping rail at the bow
    # and the quarters for the lines; horn cleats on the bulwark's inner face by the bitts
    sp_ = []
    for sgn in (-1, 1):
      for k_ in range(11):
        x_ = -9.0 - (L2 - 9.0 - 0.3) * (k_ / 10 if sgn < 0 else 1 - k_ / 10); z_ = ztop(x_) - 0.75
        sp_.append(V3((x_, sgn * (hb(x_, z_) + 0.17), z_)))
      if sgn < 0: sp_.append(V3((-L2 - 0.12, 0.0, ztop(-L2 + 0.3) - 0.75)))
    stube(sp_, 0.18, rope, seg=12, sub=3)
    for (fx_, sgn) in ((10.5, -1), (10.5, 1), (-11.5, -1), (-11.5, 1)):
      fy_ = sgn * (edge(fx_) - 0.04); fz_ = ztop(fx_) + 1.1
      panel(V3((fx_, fy_, fz_ + 0.01)), (0.5, 0.16, 0.04), black, bevel=0.2)
      _hoop(V3((fx_, fy_, fz_ + 0.15)), V3((0, 1, 0)), 0.08, 0.13, -0.06, 0.06, black, seg=20, bev=0.01)
    for (cx_, sgn) in ((7.8, -1), (7.8, 1), (-7.0, -1), (-7.0, 1)):
      cy_ = sgn * (edge(cx_) - 0.1); cz_ = ztop(cx_) + 0.6   # the bulwark's inner face is 8.4 cm in from the hull edge
      panel(V3((cx_, cy_, cz_)), (0.24, 0.04, 0.14), black, bevel=0.2)
      for d_ in (-0.05, 0.05): sbar(V3((cx_ + d_, cy_ - sgn * 0.01, cz_)), V3((cx_ + d_, cy_ - sgn * 0.08, cz_)), 0.025, black, sides=8)
      sbar(V3((cx_ - 0.24, cy_ - sgn * 0.09, cz_)), V3((cx_ + 0.24, cy_ - sgn * 0.09, cz_)), 0.026, black, sides=8)
  # ---- engine casing amidships (steel, painted), wheelhouse forward on top, funnel, skylight, vents, boat
  cx0, cx1, chw, zc0 = -4.2, 3.2, 2.1, D + 0.04; zc1 = zc0 + 2.1
  panel(V3(((cx0 + cx1) / 2, 0, (zc0 + zc1) / 2)), (cx1 - cx0, 2 * chw, zc1 - zc0), housep, bevel=0.01)
  panel(V3(((cx0 + cx1) / 2, 0, zc1 + 0.05)), (cx1 - cx0 + 0.24, 2 * chw + 0.24, 0.1), housep, bevel=0.2)      # casing top overhang
  if trail_:   # 15 Dec (b3 work vehicles form): the boat deck railed round its sides and front (stanchions with ball
    # joints, a top rail and a middle rail), and an iron ladder up the casing's after face from the towing deck
    yR_ = chw + 0.06; zt_ = zc1 + 0.1; xa_, xf_ = cx0 + 0.1, cx1 + 0.05; g0_, g1_ = 0.85, 2.0   # port gangway: the wheelhouse door swings out across it
    for sgn in (-1, 1):
      xs_ = [xa_ + (xf_ - 0.15 - xa_) * k_ / 8 for k_ in range(9)]
      if sgn < 0: xs_ = [x_ for x_ in xs_ if not (g0_ - 0.3 < x_ < g1_ + 0.3)] + [g0_, g1_]
      for x_ in xs_:
        sbar(V3((x_, sgn * yR_, zt_ - 0.01)), V3((x_, sgn * yR_, zt_ + 1.0)), 0.018, steel, sides=8)
        _lathe(V3((x_, sgn * yR_, zt_ + 0.5)), V3((0, 0, 1)), [(-0.035, 0.0), (-0.02, 0.03), (0.02, 0.03), (0.035, 0.0)], steel, seg=8)
        panel(V3((x_, sgn * yR_, zt_ - 0.004)), (0.1, 0.1, 0.012), steel, bevel=0.2)   # pad sunk to the stanchion foot: at +0.005 its underside sat 1 mm under the funnel base (coplanar pair, 16 Dec)
    for y_ in (-yR_ + 0.6, 0.0, yR_ - 0.6):
      sbar(V3((xf_, y_, zt_ - 0.01)), V3((xf_, y_, zt_ + 1.0)), 0.018, steel, sides=8); panel(V3((xf_, y_, zt_ - 0.004)), (0.1, 0.1, 0.012), steel, bevel=0.2)
    for zr_, rr_ in ((zt_ + 1.0, 0.024), (zt_ + 0.5, 0.014)):
      stube([V3((xa_, -yR_, zr_)), V3((g0_, -yR_, zr_))], rr_, steel, seg=8, sub=1)
      stube([V3((g1_, -yR_, zr_)), V3((xf_ - 0.2, -yR_, zr_)), V3((xf_ - 0.03, -yR_ + 0.03, zr_)), V3((xf_, -yR_ + 0.2, zr_)), V3((xf_, yR_ - 0.2, zr_)), V3((xf_ - 0.03, yR_ - 0.03, zr_)), V3((xf_ - 0.2, yR_, zr_)), V3((xa_, yR_, zr_))], rr_, steel, seg=8, sub=3)
    lx_ = cx0 - 0.2; z0_ = D + 0.04
    for y_ in (-0.85, -0.45):
      sbar(V3((lx_, y_, z0_)), V3((lx_, y_, zt_ + 0.9)), 0.022, steel, sides=8)
      for zz_ in (z0_ + 0.6, zt_ - 0.3): sbar(V3((lx_, y_, zz_)), V3((cx0 + 0.01, y_, zz_)), 0.015, steel, sides=6)   # brackets to the face
    for k_ in range(int((zt_ - z0_) / 0.28)): zz_ = z0_ + 0.28 * (k_ + 1); sbar(V3((lx_, -0.85, zz_)), V3((lx_, -0.45, zz_)), 0.016, steel, sides=6)
  for sgn in (-1, 1):
    for x_ in (-3.2, -1.6, 0.6, 2.2): disc(V3((x_, sgn * (chw + 0.012), zc0 + 1.45)), 0.17, 0.04, brass, sides=20, axis='y'); disc(V3((x_, sgn * (chw + 0.03), zc0 + 1.45)), 0.13, 0.012, dglass, sides=20, axis='y')   # portholes
    panel(V3((-1.0 + sgn * 0.0, sgn * (chw + 0.012), zc0 + 0.95)), (0.75, 0.04, 1.8), teak, bevel=0.1)                     # casing doors (fixed)
  zw0 = zc1 + 0.1; zw1 = zw0 + 2.1; wx0, wx1, whw = 1.0, 3.0, 1.45
  wh_ = panel(V3(((wx0 + wx1) / 2, 0, (zw0 + zw1) / 2)), (wx1 - wx0, 2 * whw, zw1 - zw0), teak, bevel=0.02)
  panel(V3(((wx0 + wx1) / 2 + 0.05, 0, zw1 + 0.06)), (wx1 - wx0 + 0.5, 2 * whw + 0.4, 0.12), housep, bevel=0.2)   # roof with a lip
  if tglaz_:   # 15 Dec (b3 work vehicles form): a real wheelhouse. The teak box is hollowed to 6 cm walls on a 4 cm floor,
    # its windows cut through and glazed with clear glass in proud teak sashes under a drip moulding, the door opens on a
    # real doorway, and the wheel, telegraph and stool already inside now show through the glass, with a bench aft
    fy_ = [-whw + 0.3 + k * (2 * whw - 0.6) / 4 for k in range(5)]; zg_ = zw0 + 1.45; sw_ = ((1, wx0 + 0.55), (1, wx0 + 1.45), (-1, wx0 + 1.45))
    hs_ = [((wx1 - 0.2, y_ - 0.19, zg_ - 0.34), (wx1 + 0.2, y_ + 0.19, zg_ + 0.34)) for y_ in fy_]
    hs_ += [((x_ - 0.25, sgn * whw - 0.2, zg_ - 0.32), (x_ + 0.25, sgn * whw + 0.2, zg_ + 0.32)) for sgn, x_ in sw_]
    hs_.append(((wx0 + 0.12 + 0.05, -whw - 0.2, zw0 + 0.08), (wx0 + 0.12 + 0.61, -whw + 0.2, zw0 + 1.8)))                # doorway
    hs_.append(((wx0 + 0.06, -whw + 0.06, zw0 + 0.04), (wx1 - 0.06, whw - 0.06, zw1 + 0.05)))                         # the room
    boxes_cut(wh_, hs_)
    glz_ = clear_glass('wheelhouse_glass', tuple(F.get('glass_tint', (0.5, 0.55, 0.53))))
    for y_ in fy_:
      panel(V3((wx1 - 0.03, y_, zg_)), (0.01, 0.4, 0.7), glz_, bevel=0.05)
      for dz_ in (-1, 1): panel(V3((wx1 + 0.012, y_, zg_ + dz_ * 0.36)), (0.025, 0.46, 0.05), teak, bevel=0.15)
      for dy_ in (-1, 1): panel(V3((wx1 + 0.0095, y_ + dy_ * 0.21, zg_)), (0.023, 0.05, 0.76), teak, bevel=0.15)   # stiles a touch thinner than the rails: no coplanar faces where they cross
    for sgn, x_ in sw_:
      panel(V3((x_, sgn * (whw - 0.03), zg_)), (0.52, 0.01, 0.66), glz_, bevel=0.05)
      for dz_ in (-1, 1): panel(V3((x_, sgn * (whw + 0.012), zg_ + dz_ * 0.34)), (0.58, 0.025, 0.05), teak, bevel=0.15)
      for dx_ in (-1, 1): panel(V3((x_ + dx_ * 0.27, sgn * (whw + 0.0095), zg_)), (0.05, 0.023, 0.72), teak, bevel=0.15)
    panel(V3((wx1 + 0.03, 0, zg_ + 0.43)), (0.06, 2 * whw, 0.04), teak, bevel=0.2)                                    # drip moulding
    panel(V3((wx0 + 0.3, 0.25, zw0 + 0.29)), (0.45, 2 * whw - 0.62, 0.5), teak, bevel=0.1)                           # bench aft
  else:
    for k in range(5): panel(V3((wx1 + 0.012, -whw + 0.3 + k * (2 * whw - 0.6) / 4, zw0 + 1.45)), (0.04, 0.42, 0.75), dglass, bevel=0.1)   # front windows
    for (sgn, x_) in ((1, wx0 + 0.55), (1, wx0 + 1.45), (-1, wx0 + 1.45)): panel(V3((x_, sgn * (whw + 0.012), zw0 + 1.45)), (0.55, 0.04, 0.7), dglass, bevel=0.1)
  # wheelhouse door (port, aft end of the side), hinged on its aft edge
  n0 = len(parts); dpx = wx0 + 0.12; panel(V3((dpx + 0.33, -(whw + 0.03), zw0 + 0.95)), (0.66, 0.05, 1.8), teak, bevel=0.1)
  disc(V3((dpx + 0.55, -(whw + 0.07), zw0 + 1.0)), 0.03, 0.04, brass, sides=10, axis='y')
  mover('wheelhouse_door', n0, kind='door', pivot=(dpx, -(whw + 0.055), zw0 + 0.95), axis=(0, 0, 1), open_deg=-95.0)
  feat('wheelhouse_door', 'openable', V3((dpx + 0.33, -(whw + 0.06), zw0 + 1.0)), hinge=[0, 0, 1], node='wheelhouse_door', does='sliding-bolt teak door into the wheelhouse')
  for sgn, nm_, ln_, col_ in ((-1, 'port_light', lensr, [1.0, 0.05, 0.03]), (1, 'starboard_light', lensg, [0.05, 1.0, 0.3])):   # sidelights in boards on the wheelhouse sides
    sl = V3((wx1 - 0.35, sgn * (whw + 0.2), zw0 + 1.0)); panel(sl + V3((-0.2, 0, 0)), (0.8, 0.04, 0.45), black, bevel=0.1)
    panel(V3((wx1 - 0.35, sgn * (whw + 0.1), zw0 + 0.76)), (0.8, 0.18, 0.04), black, bevel=0.1)
    sbar(sl + V3((0, sgn * 0.02, -0.16)), sl + V3((0, sgn * 0.02, 0.16)), 0.1, brass, sides=12); disc(sl + V3((0.08, sgn * 0.02, 0)), 0.07, 0.04, ln_, sides=16, axis='x')
    feat(nm_, 'light', sl + V3((0.11, sgn * 0.02, 0)), dir=V3((1, 0, 0)), colour=col_, lumens=200, source='oil')
  # wheel, telegraph, voice pipe, helmsman's stool inside
  wl = V3((wx1 - 0.5, 0, zw0 + 1.1)); ring(wl, 0.42, 0.025, teak, seg=36, rseg=6, axis='x')
  for k in range(8):
    a_ = 2 * math.pi * k / 8; sbar(wl, wl + V3((0, 0.55 * math.cos(a_), 0.55 * math.sin(a_))), 0.018, teak, sides=6)
  sbar(wl + V3((0.04, 0, 0)), V3((wx1 - 0.15, 0, zw0 + 1.1)), 0.05, brass, sides=10); panel(V3((wx1 - 0.15, 0, zw0 + 0.6)), (0.2, 0.3, 1.1), teak, bevel=0.1)
  feat('ships_wheel', 'control', wl + V3((0, 0.42, 0)), reach_from='drive', tags=['helm'], does='spoked wheel to the steam steering gear')
  et = V3((wx1 - 0.85, 0.55, zw0)); sbar(et, et + V3((0, 0, 1.0)), 0.07, brass, sides=12); disc(et + V3((0, 0, 1.12)), 0.2, 0.12, brass, sides=24, axis='x')
  feat('engine_telegraph', 'control', et + V3((-0.08, 0, 1.12)), reach_from='drive', does='engine-room telegraph: full / half / slow ahead, stop, astern')
  st_ = V3((wx1 - 1.15, 0, zw0)); sbar(st_, st_ + V3((0, 0, 0.72)), 0.04, steel, sides=8); disc(st_ + V3((0, 0, 0.75)), 0.2, 0.06, teak, sides=16, axis='z')
  dr = st_ + V3((0, 0, 0.8))
  # funnel: tall, oval, raked, buff with a black top; steam pipe and whistle on its forward face
  fx_, fz0 = -0.9, zc1 + 0.1; fh_ = F.get('funnel_h', 5.2); rk_ = math.radians(F.get('rake_deg', 6.0)); fs = []
  for k in range(9):
    u = k / 8; z_ = fz0 + fh_ * u; c_ = fx_ - (z_ - fz0) * math.tan(rk_)
    fs.append([(c_ + 0.85 * math.cos(a), 0.68 * math.sin(a), z_) for a in [2 * math.pi * j / 28 for j in range(28)]])
  _loft(fs, buff, 'funnel')
  def fgrow(rg, k_, dz):
    mx = sum(p_[0] for p_ in rg) / len(rg); return [(mx + (x_ - mx) * k_, y_ * k_, z_ + dz) for (x_, y_, z_) in rg]
  _loft([fgrow(fs[7], 1.012, 0.0), fgrow(fs[8], 1.012, 0.02)], black, 'funnel_top')
  _loft([fgrow(fs[1], 1.06, -0.05), fgrow(fs[1], 1.06, 0.2)], black, 'funnel_collar')
  sp_ = fz0 + fh_ * 0.7; xp_ = fx_ - (sp_ - fz0) * math.tan(rk_) + 0.95
  sbar(V3((xp_, 0, fz0)), V3((xp_ - fh_ * 0.75 * math.tan(rk_), 0, fz0 + fh_ * 0.75)), 0.06, steel, sides=8)
  wh = V3((xp_ - fh_ * 0.75 * math.tan(rk_), 0, fz0 + fh_ * 0.75)); sbar(wh, wh + V3((0, 0, 0.45)), 0.09, brass, sides=12)
  feat('ship_whistle', 'sound', wh + V3((0, 0, 0.5)), cue='ship_whistle', does='steam whistle, pulled by a lanyard from the wheelhouse')
  for sgn in (-1, 1):   # cowl ventilators either side of the funnel
    vb = V3((-2.3, sgn * 1.25, zc1 + 0.1)); sbar(vb + V3((0, 0, -0.03)), vb + V3((0, 0, 1.6)), 0.16, housep, sides=14)   # foot 3 cm into the casing top: its base sat coplanar with the boat chock's underside (16 Dec)
    bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.38, radius2=0.18, depth=0.55, location=tuple(vb + V3((0.18, 0, 1.75))), rotation=(0, -math.radians(70), 0)); co_ = bpy.context.object; log_uv(co_); finish(co_, housep)
  panel(V3((-3.4, 0, zc1 + 0.35)), (1.2, 1.6, 0.5), teak, bevel=0.1)                                            # engine-room skylight
  # ship's boat on chocks on the casing top aft, with radial davits
  ls = []
  for k in range(11):
    u = k / 10; w_ = 0.72 * math.sin(math.pi * (0.06 + 0.88 * u)) ** 0.6; h_ = 0.62 * math.sin(math.pi * (0.04 + 0.92 * u)) ** 0.35
    c_ = V3((-1.8 - 2.6 * u, 1.3, zc1 + 0.95))   # gunwale line; the hull falls to the keel below it
    ls.append([tuple(c_ + V3((0, w_ * math.cos(a), h_ * min(0.0, math.sin(a))))) for a in [2 * math.pi * j / 16 for j in range(16)]])
  _loft(ls, white, 'ships_boat')
  for x_ in (-2.3, -3.9): panel(V3((x_, 1.3, zc1 + 0.22)), (0.15, 1.1, 0.24), teak, bevel=0.2)                   # chocks
  for x_ in (-1.5, -4.7):
    stube([V3((x_, chw - 0.1, zc1 + 0.1)), V3((x_, chw - 0.1, zc1 + 2.0)), V3((x_, 1.3, zc1 + 2.4))], 0.05, steel, seg=8, sub=4)
    sbar(V3((x_, 1.3, zc1 + 2.35)), V3((x_, 1.3, zc1 + 0.95)), 0.012, rope, sides=6)
  feat('lifeboat', 'openable', V3((-3.1, 1.3, zc1 + 0.9)), hinge=[1, 0, 0], does="clinker ship's boat, swung out on its davits")
  # pole foremast with stays, steaming light, bell on the forecastle
  mz0 = ztop(7.0) + 0.04; mt = V3((7.0, 0, mz0 + F.get('mast_h', 9.0)))
  sbar(V3((7.0, 0, mz0)), mt, 0.12, teak, sides=12)
  for sgn in (-1, 1): sbar(mt + V3((-0.05, 0, -0.6)), V3((6.0, sgn * (edge(6.0) - 0.1), ztop(6.0) + 0.95)), 0.012, steel, sides=6)
  sbar(mt + V3((0.05, 0, -0.6)), V3((xstem(D + 0.9) - 0.4, 0, ztop(L2 - 0.6) + 0.95)), 0.012, steel, sides=6)
  ml = mt + V3((0.18, 0, -2.4)); sbar(ml + V3((0, 0, -0.16)), ml + V3((0, 0, 0.16)), 0.1, brass, sides=12); disc(ml + V3((0.08, 0, 0)), 0.07, 0.04, lensw, sides=16, axis='x')
  sbar(ml + V3((-0.12, 0, 0)), ml + V3((-0.05, 0, 0)), 0.04, steel, sides=8)
  feat('masthead_light', 'light', ml + V3((0.11, 0, 0)), dir=V3((1, 0, 0)), colour=[1.0, 0.9, 0.7], lumens=300, source='oil')
  if tmast_:   # 15 Dec (b3 work vehicles form): a turned truck on the masthead, iron bands, a signal yard slung across on its
    # band with halyards down to the rail, a hood and backboard on the masthead lamp, a cleat at the mast's foot
    _lathe(mt + V3((0, 0, -0.02)), V3((0, 0, 1)), [(0.0, 0.11), (0.03, 0.17), (0.07, 0.17), (0.09, 0.12), (0.1, 0.0)], teak, seg=16)
    for zb_ in (mz0 + 0.5, mt.z - 0.75, mt.z - 3.0): _hoop(V3((7.0, 0, zb_)), V3((0, 0, 1)), 0.115, 0.135, -0.03, 0.03, black, seg=16, bev=0.005)
    zy_ = mt.z - 1.4; _hoop(V3((7.0, 0, zy_)), V3((0, 0, 1)), 0.115, 0.14, -0.05, 0.05, black, seg=16, bev=0.005)
    _rod(V3((7.16, -2.2, zy_)), V3((7.16, 0.0, zy_)), V3((1, 0, 0)), 0.04, 0.04, 0.085, 0.085, teak, seg=10, swell=0.0)
    _rod(V3((7.16, 2.2, zy_)), V3((7.16, 0.0, zy_)), V3((1, 0, 0)), 0.04, 0.04, 0.085, 0.085, teak, seg=10, swell=0.0)
    sbar(V3((7.0, 0, zy_)), V3((7.16, 0, zy_)), 0.03, black, sides=8)
    for sgn in (-1, 1): sbar(V3((7.16, sgn * 2.15, zy_ - 0.02)), V3((6.4, sgn * (edge(6.4) - 0.06), ztop(6.4) + 1.08)), 0.008, rope, sides=5)
    _lathe(ml + V3((0, 0, 0.15)), V3((0, 0, 1)), [(0.0, 0.14), (0.04, 0.12), (0.1, 0.05), (0.18, 0.04), (0.19, 0.0)], black, seg=14)
    panel(V3((7.0, -0.135, mz0 + 1.2)), (0.06, 0.04, 0.1), black, bevel=0.2); sbar(V3((7.0, -0.15, mz0 + 1.2)), V3((7.0, -0.19, mz0 + 1.2)), 0.02, black, sides=8)
    sbar(V3((6.86, -0.2, mz0 + 1.2)), V3((7.14, -0.2, mz0 + 1.2)), 0.02, black, sides=8)
  bl = V3((9.6, 0.0, ztop(9.6) + 1.3)); sbar(V3((9.6, -0.35, ztop(9.6) + 0.04)), V3((9.6, -0.35, bl.z + 0.4)), 0.04, steel, sides=8); sbar(V3((9.6, -0.35, bl.z + 0.4)), bl + V3((0, 0, 0.4)), 0.03, steel, sides=6)
  _loft([[tuple(bl + V3((r_ * math.cos(a), r_ * math.sin(a), z_))) for a in [2 * math.pi * j / 16 for j in range(16)]] for r_, z_ in ((0.05, 0.35), (0.12, 0.2), (0.17, 0.0))], brass, 'ship_bell')
  feat('ship_bell', 'sound', bl + V3((0, 0, 0.1)), cue='ship_bell', does='rung for anchor watch and in fog')
  # windlass and anchors forward
  wz_ = ztop(10.6) + 0.04; sbar(V3((10.6, -1.0, wz_ + 0.45)), V3((10.6, 1.0, wz_ + 0.45)), 0.28, black, sides=18); panel(V3((10.6, 0, wz_ + 0.2)), (0.8, 1.4, 0.4), black, bevel=0.1)
  feat('windlass', 'control', V3((10.6, 0, wz_ + 0.8)), does='hand-and-steam windlass for the anchors')
  for sgn in (-1, 1):
    ap = V3((12.0, sgn * (hb(12.0, D + 0.3) + 0.1), D + 0.3))
    sbar(ap + V3((0, 0, -0.05)), ap + V3((0, 0, -1.3)), 0.07, black, sides=10); panel(ap + V3((0, 0, -1.4)), (0.6, 0.2, 0.22), black, bevel=0.2)
    for s2 in (-1, 1): panel(ap + V3((s2 * 0.28, 0, -1.15)), (0.22, 0.18, 0.6), black, pitch=s2 * 0.35, bevel=0.2)
    feat('anchor' if sgn > 0 else 'anchor_port', 'control', ap + V3((0, sgn * 0.05, -0.7)), tags=['anchor'], does='stocked anchor stowed at the bow')
  # bitts fore and aft
  for (bx_, by_) in ((9.0, 1.8), (-9.0, 2.0), (-12.0, 1.0)):
    for sgn in (-1, 1):
      zb_ = ztop(bx_) + 0.04
      for dx_ in (-0.25, 0.25): sbar(V3((bx_ + dx_, sgn * by_, zb_ + 0.03)), V3((bx_ + dx_, sgn * by_, zb_ + 0.55)), 0.11, black, sides=12)
      panel(V3((bx_, sgn * by_, zb_ + 0.04)), (0.8, 0.3, 0.1), black, bevel=0.2)   # base plate let 1 cm into the deck
  # towing gear: the hook on a beam across the deck behind the casing, two arched towing bows over the after deck
  hz = D + 1.35; hx = -5.0
  for sgn in (-1, 1): sbar(V3((hx, sgn * 1.2, D + 0.04)), V3((hx, sgn * 1.2, hz + 0.25)), 0.12, black, sides=12)
  sbar(V3((hx, -1.3, hz + 0.25)), V3((hx, 1.3, hz + 0.25)), 0.11, black, sides=12)
  n0 = len(parts); sbar(V3((hx - 0.22, 0, hz + 0.25)), V3((hx - 0.95, 0, hz + 0.05)), 0.07, steel, sides=10)
  ring(V3((hx - 1.05, 0, hz - 0.08)), 0.16, 0.05, steel, seg=24, rseg=8, axis='y')
  mover('towing_hook', n0, kind='door', pivot=(hx - 0.22, 0, hz + 0.25), axis=(0, 0, 1), open_deg=70.0)
  feat('towing_hook', 'openable', V3((hx - 1.05, 0, hz - 0.08)), hinge=[0, 0, 1], node='towing_hook', does='quick-release towing hook: swings across the stern with the tow, tripped from the deck')
  for ax_ in (-7.6, -10.4):
    yb_ = edge(ax_) - 0.2; zb_ = ztop(ax_) + 0.04
    stube([V3((ax_, -yb_, zb_)), V3((ax_, -yb_ * 0.9, zb_ + 1.2)), V3((ax_, -yb_ * 0.55, zb_ + 1.75)), V3((ax_, 0, zb_ + 1.9)), V3((ax_, yb_ * 0.55, zb_ + 1.75)), V3((ax_, yb_ * 0.9, zb_ + 1.2)), V3((ax_, yb_, zb_))], 0.07, black, seg=10, sub=4)
  # stern light on a post at the counter
  stx = -L2 + 0.7; stl = V3((stx, 0, ztop(stx) + 1.25)); sbar(V3((stx, 0, ztop(stx) + 0.04)), stl + V3((0, 0, -0.15)), 0.04, steel, sides=8)
  sbar(stl + V3((0, 0, -0.15)), stl + V3((0, 0, 0.15)), 0.09, brass, sides=12); disc(stl + V3((-0.07, 0, 0)), 0.06, 0.04, lensw, sides=16, axis='x')
  feat('stern_light', 'light', stl + V3((-0.1, 0, 0)), dir=V3((-1, 0, 0)), colour=[1.0, 0.9, 0.7], lumens=200, source='oil')
  # keel, propeller (four blades) in its aperture, rudder hung on the sternpost
  pc = V3((-L2 + 2.6, 0, 1.2)); sbar(pc + V3((1.6, 0, 0)), pc + V3((-0.3, 0, 0)), 0.22, bronze, sides=16)
  for k in range(4):
    a = 2 * math.pi * k / 4 + 0.4; rows = []
    for r_, ch_, pt_ in ((0.2, 0.45, 0.8), (0.55, 0.7, 0.6), (0.9, 0.55, 0.45), (1.05, 0.22, 0.4)):
      ra_ = a + 0.2 * (r_ - 0.2); d_ = V3((0, math.cos(ra_), math.sin(ra_))); t_ = V3((0, -math.sin(ra_), math.cos(ra_)))
      cd = t_ * math.cos(pt_) + V3((1, 0, 0)) * math.sin(pt_); nd = V3((1, 0, 0)) * math.cos(pt_) - t_ * math.sin(pt_); c_ = pc + d_ * r_
      rows.append([tuple(c_ + cd * (ch_ / 2) * u_ + nd * 0.035 * w_) for u_, w_ in ((1, 1), (-1, 1), (-1, -1), (1, -1))])
    _loft(rows, bronze, 'blade')
  rx_ = -L2 + 1.25; rz0 = 0.12; rz1 = zbot(rx_) + 0.15
  _loft([[(rx_ + 0.12, 0.0, rz0), (rx_ + 0.12, 0.0, rz1), (rx_ + 0.12, 0.0, rz1), (rx_ + 0.12, 0.0, rz0)],
         [(rx_ - 0.2, 0.11, rz0), (rx_ - 0.2, 0.11, rz1), (rx_ - 0.2, -0.11, rz1), (rx_ - 0.2, -0.11, rz0)],
         [(rx_ - 0.9, 0.0, rz0), (rx_ - 0.9, 0.0, rz1), (rx_ - 0.9, 0.0, rz1), (rx_ - 0.9, 0.0, rz0)]], hullp, 'rudder')
  sk = []
  for k in range(7):
    x_ = -6.5 - (L2 - 6.5 - 1.1) * k / 6; sk.append([(x_, 0.14, 0.005), (x_, 0.14, zbot(x_) + 0.5), (x_, -0.14, zbot(x_) + 0.5), (x_, -0.14, 0.005)])
  _loft(sk, hullp, 'skeg')
  if _wz_on('TUG_WEAR'):   # 15 Dec (b3 work vehicles, TUG_WEAR=0: the old tug): a harbour tug that works every tide. All in
    # the shader, baked into the atlas (no triangles): rust runs down the black topsides from the bulwark and scuppers,
    # fender scrapes along the rubbing strake showing red lead and rust, plate butts every 2.4 m, rust at plate edges, a
    # dark weed-and-oil tidemark at the boot top; the casing rubbed and rust-streaked under its top, boots' scuffs low on
    # it; the buff funnel sooted from its black top down and heat-browned high up; the deck seams paid with pitch and the
    # planks scrubbed in patches; the teak silvered where its varnish is worn; the boat's white grimed under its gunwale
    bz_ = F.get('boot_z', 2.9); ft_ = fz0 + fh_
    paint_wear('hull_paint', streaks_z=(D + 2.0, D - 1.6), rub=0.3, rub_col=(0.15, 0.06, 0.03), recess=0.35, dust=(0.16, 0.065, 0.03),
               seams=[] if tplate_ else [(0, 2.4, 0.0, 0.3, D + 2.0, 0.005)], mottle=0.25, rough_var=0.3, streak_scale=5.0)
    def scrape_(n, L):
      g, X, Y, Z = _geo(n, L)
      band = _mth(n, L, 'MULTIPLY', _smooth(n, L, Z, D - 1.0, D - 0.7, 0.0, 1.0), _smooth(n, L, Z, D + 0.1, D + 0.35, 1.0, 0.0))
      return _mth(n, L, 'MULTIPLY', band, _wz_noise(n, L, _wz_vec(n, L, X, Y, Z, 0.25, 1.0, 9.0), 6.0, 0.55, 0.68, 4.0))
    _wear_zone('hull_paint', scrape_, (0.16, 0.055, 0.03), rough=0.75)
    def tide_(n, L):
      g, X, Y, Z = _geo(n, L)
      band = _mth(n, L, 'MULTIPLY', _smooth(n, L, Z, bz_ - 0.4, bz_ - 0.2, 0.0, 1.0), _smooth(n, L, Z, bz_ + 0.02, bz_ + 0.1, 1.0, 0.0))
      return _mth(n, L, 'MULTIPLY', band, _mth(n, L, 'ADD', 0.45, _mth(n, L, 'MULTIPLY', _wz_noise(n, L, _wz_vec(n, L, X, Y, Z, 0.5, 1.0, 6.0), 4.0, 0.4, 0.65), 0.5)))
    _wear_zone('hull_paint', tide_, (0.05, 0.052, 0.034), rough=0.8)
    paint_wear('house_paint', chips_z=(zc0, zc0 + 0.7), chip_col=(0.17, 0.06, 0.03), streaks_z=(zc1 + 0.12, zc0 + 0.5), rub=0.3,
               rub_col=(0.16, 0.07, 0.035), recess=0.45, dust=(0.1, 0.07, 0.045), mottle=0.2, rough_var=0.25, streak_scale=14.0)
    paint_wear('funnel_buff', streaks_z=(ft_, ft_ - 2.2), recess=0.3, dust=(0.03, 0.027, 0.024), mottle=0.3, rough_var=0.2, streak_scale=10.0)
    def heat_(n, L):
      g, X, Y, Z = _geo(n, L); return _mth(n, L, 'MULTIPLY', _smooth(n, L, Z, ft_ - 2.0, ft_ - 0.1, 0.0, 1.0), 0.75)
    _wear_zone('funnel_buff', heat_, (0.07, 0.05, 0.035))
    paint_wear('deck_planks', recess=0.5, dust=(0.1, 0.085, 0.065), seams=[(1, 0.15, 0.0, D - 0.2, D + 1.2, 0.006), (0, 6.0, 0.7, D - 0.2, D + 1.2, 0.004)],
               mottle=0.3, rough_var=0.25)
    paint_wear('black_paint', rub=0.3, rub_col=(0.13, 0.055, 0.03), recess=0.4, dust=(0.12, 0.06, 0.03))
    paint_wear('bare_steel', recess=0.5, dust=(0.12, 0.06, 0.03), mottle=0.3)
    paint_wear('wheelhouse_teak', rub=0.3, rub_col=(0.22, 0.18, 0.14), recess=0.35, dust=(0.1, 0.08, 0.06), mottle=0.2)
    paint_wear('boat_white', streaks_z=(zc1 + 1.4, zc1 + 0.5), recess=0.4, dust=(0.3, 0.25, 0.18), mottle=0.15, streak_scale=20.0)
  USE.append(('drive', dr.x, dr.y, dr.z)); USE.append(('stand', -6.5, 0.0, D + 0.06)); USE.append(('stand', 9.0, 0.0, ztop(9.0) + 0.06))
  USE.append(('board', 0.0, -(edge(0.0) - 0.4), D + 0.06))

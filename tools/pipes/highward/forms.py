# Highward pipeline, forms (run inside invent/craft.py after the vehicle part helpers: bar/panel/ring/tube/_loft/_cut/
# _mat/open_vessel/feat/log_uv/finish/parts/USE/FEAT/M/F/rnd). Highward is Veyra's peak era: future, but built from
# materials and engineering that exist (painted aluminium, stainless, laminated glass, cast stone, rubber), to real
# proportions, so every surface can be judged against real photos. Original designs only, no brands.
#   skytram     - Highward sky-tram gondola parked at its dock: rounded aluminium cabin with wrap-round glazing, sliding
#                 doors, benches, grab poles, info screens; roof hanger and carriage that couples to its lift hull and
#                 guide rope; lift-cell belly (hex cells of the lift mineral) under the floor
#   glassbridge - pedestrian bridge span between two cast-stone landings: two painted steel box girders, cross beams,
#                 laminated glass floor and balustrades, stainless handrail with a light line
#   paperglider - Ira's folded paper glider (prologue 0:06 and the title card), a dart folded from one sheet
# Frame: x along the length, z up, ground at z = 0. Glass parts use real clear glass (material flagged tw_clear: kept
# out of the bake by craft.py, exported with KHR transmission).
import bpy, bmesh, math, mathutils
from mathutils import Vector as V3, Matrix


def glass_mat(name='hw_glass', tint=(0.86, 0.93, 0.91), rough=0.02):
  """laminated soda-lime glass: clear, faint green edge tint (iron), IOR 1.52"""
  if name in M: return name
  m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (*tint, 1); b.inputs['Roughness'].default_value = rough; b.inputs['IOR'].default_value = 1.52
  b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['Metallic'].default_value = 0.0
  m['tw_clear'] = 1; M[name] = m; return name


def sheet_grid(pts_grid, mat, thick=0.012, name='sheet'):
  """a thin surface through a grid of points, solidified (glass panes on a curved skin)"""
  bm = bmesh.new(); rows = [[bm.verts.new(V3(p_)) for p_ in r_] for r_ in pts_grid]
  for i in range(len(rows) - 1):
    for j in range(len(rows[0]) - 1): bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][j + 1], rows[i][j + 1]))
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = thick; md.offset = 0.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def hex_prism(c, r, h, mat):
  bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r, depth=h, location=c); o = bpy.context.object
  md = o.modifiers.new('bv', 'BEVEL'); md.width = r * 0.08; md.segments = 2; bpy.ops.object.modifier_apply(modifier='bv')
  log_uv(o); return finish(o, mat)


# ------------------------------------------------------------------------------------------------------------ sky-tram
def skytram():
  """Highward sky-tram gondola (original design). Cabin 9.6 x 3.0 m, 2.3 m clear inside, 40 seated + standing. It hangs
  from a roof hanger whose carriage rolls on the guide rope; its weight is carried by the lift hull above (separate item)
  through the coupling on the carriage. Parked at the dock it rests on four rubber dock pads."""
  W2 = W_ / 2; zpad = 0.22; zs = zpad + 0.06; zr = zs + F.get('cabin_h', 3.0); xb, xn = -L_ / 2 + 0.05, L_ / 2 - 0.05
  zfl = zs + 0.32   # floor surface: belly cells + structure under it
  paint = _mat('hw_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.035, 0.06, 0.095))), contrast=0.15, rough=0.3, smooth=True)
  roofp = _mat('hw_roof', None, 'metal_plate_02', 2.0, metal=1.0, target=(0.42, 0.42, 0.43), contrast=0.25, rough=0.35)
  steel = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.1, rough=0.25, smooth=True)
  dark = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  floor = _mat('hw_floor', None, 'terrazzo_tiles', 1.2, target=(0.2, 0.19, 0.17), contrast=0.8, rough=0.55)
  cloth = _mat('hw_seat', None, 'rough_linen', 2.0, target=(0.06, 0.05, 0.045), contrast=0.6)
  cell = _mat('hw_liftcell', None, 'concrete_panels', 3.0, target=(0.32, 0.31, 0.29), contrast=0.5, rough=0.7)
  screen = _mat('hw_screen', None, 'rubber_tiles', 6.0, target=(0.01, 0.012, 0.014), contrast=0.0, rough=0.08, smooth=True)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat('hw_glass_tinted', (0.5, 0.58, 0.58), 0.02)   # cabins use solar-tinted laminated glass
  PY, PZ = 0.22, 0.3   # boxy superellipse section: flat sides, well rounded corners
  def hwid(x):   # plan: full width over the middle, ends drawn in to a rounded nose (both ends alike: it runs both ways)
    e = min(1.0, min(x - xb, xn - x) / 1.4); return W2 * (0.06 + 0.94 * math.sin(e * math.pi / 2) ** 0.5)
  def zt(x): e = min(1.0, min(x - xb, xn - x) / 1.2); return zr - 0.35 * (1 - e) ** 2
  def zbt(x): e = min(1.0, min(x - xb, xn - x) / 1.2); return zs + 0.25 * (1 - e) ** 2
  sq = lambda c_, p_: math.copysign(abs(c_) ** p_, c_)
  def side_y(x, z, lift=0.0):
    t_, b_ = zt(x), zbt(x); h2 = (t_ - b_) / 2; tt = max(-1.0, min(1.0, (z - (t_ + b_) / 2) / h2)); sn = abs(tt) ** (1 / PZ); cs = math.sqrt(max(0.0, 1 - sn * sn))
    return hwid(x) * cs ** PY + lift
  # window band: big panes between slim pillars, wrapping round both ends; double sliding door mid-length each side
  zw0, zw1 = zfl + 0.78, zr - 0.32; xd0, xd1 = -0.85, 0.85
  bays = [(-3.95, -2.35), (-2.25, -0.95), (0.95, 2.25), (2.35, 3.95)]; wins = [(x0, x1, sgn) for sgn in (-1, 1) for x0, x1 in bays]
  xe_f, xe_b = xn - 1.15, xb + 1.15; ye = W_ * 0.27
  # the skin is built as one open grid with the openings left out (booleans on the hollowed loft ate the whole body):
  # x stations include every opening edge; ring angles include the band/door heights exactly (z of a superellipse
  # section at angle a: zc + h * sign(sin a) |sin a|^PZ, so a = asin(|t|^(1/PZ)))
  xs = sorted(set([round(xb + 0.01 + (xn - xb - 0.02) * (1 - math.cos(math.pi * i / 63)) / 2, 4) for i in range(64)] +
                  [e for x0, x1 in bays for e in (x0, x1)] + [xd0, xd1, xe_f, xe_b]))
  zc_ = (zr + zs) / 2; h_ = (zr - zs) / 2
  ang = set(2 * math.pi * k / 64 for k in range(64))
  for z_ in (zw0, zw1, zfl + 0.02, zfl + 2.12):
    t = (z_ - zc_) / h_; a0 = math.asin(min(1.0, abs(t) ** (1 / PZ))) * (1 if t >= 0 else -1)
    ang |= {a0 % (2 * math.pi), (math.pi - a0) % (2 * math.pi)}
  ang = sorted(ang)
  def P(x, a):
    t_, b_ = zt(x), zbt(x); return V3((x, hwid(x) * sq(math.cos(a), PY), (t_ + b_) / 2 + (t_ - b_) / 2 * sq(math.sin(a), PZ)))
  def hole(c):
    x, y, z = c
    if abs(y) > W2 * 0.55:
      if zw0 < z < zw1 and any(x0 < x < x1 for x0, x1 in bays): return 'win'
      if xd0 < x < xd1 and zfl + 0.02 < z < zfl + 2.12: return 'door'
    if (x > xe_f or x < xe_b) and 0.07 < abs(y) < ye and zw0 < z < zw1: return 'win'   # nose glazing, a slim centre mullion
    return None
  bm = bmesh.new(); G = [[bm.verts.new(P(x, a)) for a in ang] for x in xs]; na = len(ang); glazing = []
  for i in range(len(xs) - 1):
    for k in range(na):
      q = (G[i][k], G[i + 1][k], G[i + 1][(k + 1) % na], G[i][(k + 1) % na]); h = hole(sum((v.co for v in q), V3()) / 4)
      if h is None: bm.faces.new(q)
      elif h == 'win': glazing.append([v.co.copy() for v in q])
  for row, sgn in ((G[0], -1), (G[-1], 1)): bm.faces.new(row if sgn > 0 else row[::-1])
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('cabin'); bm.to_mesh(me); bm.free(); body = bpy.data.objects.new('cabin', me); bpy.context.collection.objects.link(body)
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.045; md.offset = -1; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')
  me.uv_layers.new(); log_uv(body); finish(body, paint)
  # glazing: exactly the openings' own skin quads, set 3 cm in from the paint (the rubber gasket line), solidified
  gb = bmesh.new(); vmap = {}
  def gv(co):
    k_ = (round(co.x, 4), round(co.y, 4), round(co.z, 4))
    if k_ not in vmap:
      n_ = V3((0, co.y, (co.z - zc_) * 0.6)).normalized(); vmap[k_] = gb.verts.new(co - n_ * 0.03)
    return vmap[k_]
  for q in glazing: gb.faces.new([gv(c) for c in q])
  gme = bpy.data.meshes.new('glazing'); gb.to_mesh(gme); gb.free(); go = bpy.data.objects.new('glazing', gme); bpy.context.collection.objects.link(go)
  md = go.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.012; md.offset = 0.0; bpy.context.view_layer.objects.active = go; bpy.ops.object.modifier_apply(modifier='sh')
  gme.uv_layers.new(); log_uv(go); finish(go, gl)
  for sgn in (-1, 1):   # stainless belt-line and cant-rail trims along each side, and the panel seam under the floor line
    for z_, r_ in ((zw0 - 0.06, 0.016), (zw1 + 0.07, 0.012), (zfl - 0.05, 0.008)):
      xa_, xb2 = xb + 1.0, xn - 1.0; pts = [V3((xa_ + (xb2 - xa_) * q / 24, sgn * side_y(xa_ + (xb2 - xa_) * q / 24, z_, 0.004), z_)) for q in range(25)]
      tube(pts, r_, steel if z_ > zfl else dark, taper=0.0, seg=8, wide=1.0, tall=1.0)
  for x0, x1, sgn in wins:   # rubber gasket round each pane
    for (pa, pb) in (((x0, zw0), (x1, zw0)), ((x0, zw1), (x1, zw1))):
      bar(V3((pa[0], sgn * side_y(pa[0], pa[1], -0.03), pa[1])), V3((pb[0], sgn * side_y(pb[0], pb[1], -0.03), pb[1])), 0.014, dark, sides=6)
  # sliding doors: two glazed leaves per side in stainless frames, shown closed; slide apart along the skin
  for sgn in (-1, 1):
    for s_ in (-1, 1):
      xc = s_ * (xd1 - xd0) / 4; yy = sgn * (W2 - 0.035)
      panel(V3((xc, yy, zfl + 1.07)), (0.8, 0.03, 2.08), steel, bevel=0.2)
      sheet_grid([[(xc - 0.33, yy + sgn * 0.02, zfl + 0.35), (xc - 0.33, yy + sgn * 0.02, zfl + 1.95)], [(xc + 0.33, yy + sgn * 0.02, zfl + 0.35), (xc + 0.33, yy + sgn * 0.02, zfl + 1.95)]], gl, 0.012, 'door_glass')
      feat('door_%s_%s' % ('port' if sgn > 0 else 'starboard', 'fwd' if s_ > 0 else 'aft'), 'openable', V3((xc, yy, zfl + 1.0)), hinge=[1, 0, 0], slide=[s_ * 0.8, 0, 0], does='slides open along the cabin side at the dock')
    USE.append(('board', 0.0, sgn * (W2 + 0.4), zfl))
  # floor, belly cells, dock pads
  panel(V3((0, 0, zfl - 0.03)), (xn - xb - 1.0, W_ - 0.22, 0.06), floor, bevel=0.1)
  ncx = int((xn - xb - 2.2) / 0.62)
  for i in range(ncx):
    for j in range(4):
      x = xb + 1.1 + (i + 0.5) * (xn - xb - 2.2) / ncx; y = (-1.5 + j) * 0.62 + (0.31 if i % 2 else 0) * 0.5
      if abs(y) < W2 - 0.4: hex_prism(V3((x, y, zs + 0.02)), 0.31, 0.14, cell)
  for sx in (-1, 1):
    for sy in (-1, 1): panel(V3((sx * (L_ / 2 - 2.0), sy * (W2 - 0.55), zpad / 2 + 0.02)), (0.45, 0.35, zpad), dark, bevel=0.2)
  feat('lift_cells', 'control', V3((0, 0, zs + 0.02)), does='lift-mineral vacuum cells under the floor: trim lift and the failsafe that holds the cabin if the hull loses lift')
  # benches at both ends facing in, grab poles, ceiling rail, light lines, info screens, intercom
  for sx in (-1, 1):
    xb0 = sx * (L_ / 2 - 1.55)
    panel(V3((xb0, 0, zfl + 0.44)), (0.5, W_ - 0.7, 0.1), cloth, bevel=0.25)
    panel(V3((xb0 + sx * 0.28, 0, zfl + 0.82)), (0.08, W_ - 0.7, 0.62), cloth, yaw=0, pitch=sx * 0.12, bevel=0.25)
    panel(V3((xb0, 0, zfl + 0.2)), (0.45, W_ - 0.8, 0.38), dark, bevel=0.1)
    for k in range(4):
      USE.append(('sit', xb0, -0.9 + 0.6 * k, zfl + 0.5))
    scr = V3((sx * (L_ / 2 - 1.2), 0, zr - 0.55)); panel(scr, (0.04, 0.9, 0.32), screen, bevel=0.2)
    feat('info_screen_%s' % ('fwd' if sx > 0 else 'aft'), 'light', scr - V3((sx * 0.03, 0, 0)), dir=V3((-sx, 0, -0.2)), colour=[0.9, 0.95, 1.0], lumens=200, source='screen', tags=['screen'], does='route, the next island, the time and the city news')
  for x_ in (-1.9, 1.9):
    bar(V3((x_, 0, zfl)), V3((x_, 0, zr - 0.18)), 0.019, steel, sides=16)
    USE.append(('hold', x_, 0.0, zfl + 1.2))
  for sy in (-1, 1):
    bar(V3((-3.6, sy * 0.55, zr - 0.3)), V3((3.6, sy * 0.55, zr - 0.3)), 0.016, steel, sides=12)
    for x_ in (-3.6, -1.2, 1.2, 3.6): bar(V3((x_, sy * 0.55, zr - 0.3)), V3((x_, sy * 0.55, zr - 0.12)), 0.012, steel, sides=8)
    panel(V3((0, sy * 0.95, zr - 0.15)), (7.0, 0.08, 0.02), lens, bevel=0.4)
    feat('light_line_%s' % ('port' if sy > 0 else 'starboard'), 'light', V3((0, sy * 0.95, zr - 0.17)), dir=V3((0, 0, -1)), colour=[1.0, 0.95, 0.88], lumens=2400, source='led', tags=['light'])
  USE.append(('stand', 0.0, 0.0, zfl)); USE.append(('hold', 2.4, 0.55, zfl + 1.7)); USE.append(('look', 3.9, 0.0, zfl + 1.5))
  ap = V3((L_ / 2 - 1.0, W2 - 0.3, zfl + 1.2)); panel(ap, (0.3, 0.06, 0.45), screen, bevel=0.2); USE.append(('attendant', ap.x - 0.4, ap.y - 0.35, zfl + 1.0))
  feat('attendant_panel', 'control', ap, reach_from='attendant', does='doors, lights, dock release, talk to the line control')
  ic = V3((-(L_ / 2 - 1.55), -(W2 - 0.12), zfl + 1.0)); panel(ic, (0.16, 0.05, 0.22), steel, bevel=0.3)   # by the aft bench, within a seated reach
  feat('intercom', 'sound', ic, cue='intercom', reach_from='sit', tags=['intercom'], does='call the line control, emergency button')
  feat('emergency_brake', 'control', ic + V3((0, 0, -0.25)), reach_from='sit', tags=['brake'], does='carriage rope brake')
  spk = V3((0, 0, zr - 0.075)); panel(spk, (0.26, 0.26, 0.025), dark, bevel=0.3)   # ceiling speaker grille
  feat('announcements', 'sound', spk - V3((0, 0, 0.015)), cue='radio', tags=['music'], does='island names and quiet music between stops')
  # roof: cover panel, hanger (two swept tubes) to the carriage, sheaves, lift-hull coupling
  panel(V3((0, 0, zr - 0.02)), (L_ - 3.4, W_ - 0.9, 0.1), roofp, bevel=0.3)
  zc = F['bbox_m'][2] - 0.35
  for s_ in (-1, 1):
    tube([V3((s_ * 0.9, 0, zr)), V3((s_ * 0.55, 0, (zr + zc) / 2)), V3((s_ * 0.35, 0, zc - 0.2))], 0.11, roofp, taper=0.25, seg=16, wide=1.0, tall=1.4)
  panel(V3((0, 0, zc - 0.12)), (3.2, 0.42, 0.26), roofp, bevel=0.3)
  for x_ in (-1.2, -0.4, 0.4, 1.2):
    ring(V3((x_, 0, zc + 0.08)), 0.22, 0.05, dark, seg=40, rseg=8)
    bar(V3((x_, -0.2, zc + 0.08)), V3((x_, 0.2, zc + 0.08)), 0.045, steel, sides=12)
  for sy in (-1, 1): panel(V3((0, sy * 0.24, zc + 0.05)), (3.0, 0.04, 0.42), roofp, bevel=0.3)
  hex_prism(V3((0, 0, zc + 0.3)), 0.22, 0.12, steel)
  feat('hull_coupling', 'control', V3((0, 0, zc + 0.36)), does='couples the cabin to its lift hull; the line control can release it at the dock')
  for sx in (-1, 1):   # head and marker lamps at both noses
    for sy in (-1, 1):
      lp = V3((sx * (xn - 0.12), sy * 0.55, zw0 - 0.25)); panel(lp, (0.05, 0.22, 0.08), lens, bevel=0.4)
      feat('lamp_%s_%s' % ('fwd' if sx > 0 else 'aft', 'port' if sy > 0 else 'starboard'), 'light', lp + V3((sx * 0.03, 0, 0)), dir=V3((sx, 0, -0.1)), colour=[1.0, 0.97, 0.9], lumens=900, source='led', tags=['light', 'lamp'])


# --------------------------------------------------------------------------------------------------------- glass bridge
def glassbridge():
  """pedestrian bridge span (original design): two painted steel box girders under the deck edges, cross beams every
  2 m, laminated glass floor panels on rubber pads, glass balustrades in stainless shoes, stainless handrail with a
  light line under it, cast-stone landings at both ends. Span and girder depth come from the spec and are checked by
  fit_hw.py (deflection under the crowd load <= span/360, real steel)."""
  Wd = F.get('deck_w', W_); span = F['span_m']; W2 = Wd / 2; hg = F.get('girder_h', 0.9); bg = F.get('girder_b', 0.35); land = F.get('landing_m', 2.0); zd = F.get('deck_z', 1.6)
  steel = _mat('hw_bronze_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.06, 0.045, 0.03))), contrast=0.2, rough=0.4, smooth=True)
  stainless = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.1, rough=0.25, smooth=True)
  stone = _mat('hw_caststone', None, 'smooth_concrete_floor', 1.0, target=(0.26, 0.24, 0.21), contrast=0.9, rough=0.7)
  grip = _mat('hw_landing', None, 'anti_slip_concrete', 1.0, target=(0.22, 0.2, 0.18), contrast=0.9, rough=0.8)
  rubber = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat(); glf = glass_mat('hw_glass_floor', (0.8, 0.9, 0.88), 0.06)   # floor glass: fritted anti-slip top, a little hazier
  x0, x1 = -span / 2, span / 2
  for sx in (-1, 1):   # landings: cast-stone blocks the girders bear on, top flush with the deck
    xc = sx * (span / 2 + land / 2 - 0.3)
    panel(V3((xc, 0, zd / 2 - 0.05)), (land, Wd + 0.6, zd - 0.1), stone, bevel=0.03)
    panel(V3((xc, 0, zd - 0.05)), (land, Wd + 0.6, 0.1), grip, bevel=0.05)
    USE.append(('step', xc, 0.0, zd))
  zgt = zd - 0.09   # girder top under the glass pads
  for sy in (-1, 1):   # box girders: two webs + flanges, a faint camber (span/600) so it never reads as sagging
    yc = sy * (W2 - bg / 2); n = 25; prof = []
    for i in range(n + 1):
      t = i / n; x = x0 - 0.2 + (span + 0.4) * t; cam = span / 600 * math.sin(math.pi * t); prof.append((x, cam))
    for (xa, ca), (xb_, cb) in zip(prof[:-1], prof[1:]):
      pass
    secs = []
    for x, cam in prof:
      secs.append([(x, yc - bg / 2, zgt - hg + cam), (x, yc + bg / 2, zgt - hg + cam), (x, yc + bg / 2, zgt + cam), (x, yc - bg / 2, zgt + cam)])
    gd = _loft(secs, steel, 'girder')
    md = gd.modifiers.new('bv', 'BEVEL'); md.width = 0.012; md.segments = 2; md.limit_method = 'ANGLE'; bpy.context.view_layer.objects.active = gd; bpy.ops.object.modifier_apply(modifier='bv')
  nb = int(span / 2.0)
  for i in range(nb + 1):   # cross beams with bolted end plates
    x = x0 + span * i / nb; cam = span / 600 * math.sin(math.pi * i / nb)
    panel(V3((x, 0, zgt - 0.16 + cam)), (0.16, Wd - 2 * bg + 0.02, 0.3), steel, bevel=0.06)
    for sy in (-1, 1): panel(V3((x, sy * (W2 - bg - 0.012), zgt - 0.16 + cam)), (0.24, 0.02, 0.36), steel, bevel=0.1)
  for i in range(nb):   # glass floor panels 2 m x deck width, on rubber pads, 8 mm joints
    xa = x0 + span * i / nb + 0.004; xb_ = x0 + span * (i + 1) / nb - 0.004; cam = span / 600 * math.sin(math.pi * (i + 0.5) / nb)
    panel(V3(((xa + xb_) / 2, 0, zgt + 0.01 + cam)), (xb_ - xa, Wd - 0.1, 0.02), rubber, bevel=0.2)   # pad strip
    g = [[(xa, -W2 + 0.06, zd - 0.04 + cam), (xa, W2 - 0.06, zd - 0.04 + cam)], [(xb_, -W2 + 0.06, zd - 0.04 + cam), (xb_, W2 - 0.06, zd - 0.04 + cam)]]
    sheet_grid(g, glf, 0.066, 'floor_glass')
  for sy in (-1, 1):   # balustrade: glass fins in a stainless shoe, handrail on top, light line under it
    ys = sy * (W2 - 0.05)
    secs = [[(x, ys - 0.04, zd - 0.06), (x, ys + 0.04, zd - 0.06), (x, ys + 0.04, zd + 0.1), (x, ys - 0.04, zd + 0.1)] for x in (x0 - 0.2, x1 + 0.2)]
    _loft(secs, stainless, 'shoe')
    npn = int(span / 1.5)
    for i in range(npn):
      xa = x0 + span * i / npn + 0.006; xb_ = x0 + span * (i + 1) / npn - 0.006
      sheet_grid([[(xa, ys, zd + 0.08), (xa, ys, zd + 1.06)], [(xb_, ys, zd + 0.08), (xb_, ys, zd + 1.06)]], gl, 0.024, 'baluster_glass')
    bar(V3((x0 - 0.2, ys, zd + 1.1)), V3((x1 + 0.2, ys, zd + 1.1)), 0.028, stainless, sides=20)
    panel(V3((0, ys - sy * 0.03, zd + 1.06)), (span, 0.025, 0.012), lens, bevel=0.3)
    feat('handrail_light_%s' % ('north' if sy > 0 else 'south'), 'light', V3((0, ys - sy * 0.03, zd + 1.05)), dir=V3((0, -sy * 0.3, -1)), colour=[1.0, 0.92, 0.8], lumens=1800, source='led', tags=['light'])
    USE.append(('hold', 0.0, ys - sy * 0.15, zd + 1.0))
  USE.append(('walk', 0.0, 0.0, zd)); USE.append(('look', span * 0.25, 0.0, zd)); USE.append(('lean', -span * 0.2, W2 - 0.4, zd))
  feat('glass_floor', 'control', V3((0, 0, zd)), does='walk on laminated glass and see straight down', tags=['walk_surface'])


# -------------------------------------------------------------------------------------------------------- paper glider
def paperglider():
  """Ira's paper glider: a dart folded from one 210 x 297 mm sheet of pale blue-grey paper (the classic fold family is
  generic; the creases and proportions here are our own). Lies on its keel at rest, wings lifted in a shallow V."""
  paper = _mat('hw_paper', None, 'rough_linen', 6.0, target=tuple(F.get('paper', (0.36, 0.42, 0.48))), contrast=0.12, rough=0.75)
  Lp = L_; s = Lp / 0.26; t = 0.0004 * s   # 0.1 mm paper, drawn a little thicker so it bakes
  dih = math.radians(F.get('dihedral_deg', 12)); kh = 0.028 * s   # keel depth
  def wing(sy):
    # wing: from the nose (x=+Lp/2) to the trailing edge, root on the keel top, tip lifted by the dihedral
    root = [V3((Lp / 2, 0, kh)), V3((-Lp / 2, 0, kh))]
    span_ = 0.075 * s; tip = [V3((-Lp / 2 + 0.01 * s, sy * span_ * math.cos(dih), kh + span_ * math.sin(dih)))]
    mid = V3((-Lp / 2 + 0.06 * s, sy * span_ * 0.92 * math.cos(dih), kh + span_ * 0.92 * math.sin(dih)))
    pts = [root[0], mid, tip[0], root[1]]
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs if sy > 0 else vs[::-1])
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=6, use_grid_fill=True)
    for v in bm.verts:   # paper is never flat: a faint bow across the wing and a lifted trailing corner
      fy = abs(v.co.y) / span_; v.co.z += 0.004 * s * math.sin(math.pi * fy) + (0.003 * s * fy if v.co.x < -Lp / 2 + 0.04 * s else 0)
    me = bpy.data.meshes.new('wing'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('wing', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = t; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    me.uv_layers.new(); log_uv(o); finish(o, paper)
  wing(1); wing(-1)
  for sy in (-1, 1):   # keel: the folded body, two layers meeting at the bottom crease
    pts = [V3((Lp / 2, 0, kh)), V3((-Lp / 2, 0, kh)), V3((-Lp / 2 + 0.02 * s, sy * 0.002 * s, 0.002 * s)), V3((Lp / 2 - 0.08 * s, sy * 0.002 * s, kh * 0.55))]
    bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs if sy > 0 else vs[::-1])
    me = bpy.data.meshes.new('keel'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('keel', me); bpy.context.collection.objects.link(o)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = t; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    me.uv_layers.new(); log_uv(o); finish(o, paper)
  USE.append(('hold', 0.02 * s, 0.0, kh * 0.5)); USE.append(('throw', 0.02 * s, 0.0, kh * 0.5))
  feat('keel_grip', 'control', V3((0.02 * s, 0, kh * 0.5)), does='pinch the keel, throw level and it glides')


{'skytram': skytram, 'glassbridge': glassbridge, 'paperglider': paperglider}[F['form']]()

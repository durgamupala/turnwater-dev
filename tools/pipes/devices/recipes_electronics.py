# Electronics by era (exec'd by devices/make.py): mantel clock (IV), valve radio (V), smartphone, laptop and game
# console (VI). Front faces -y. Screens/dials carry original pictures (faces.py); the game drives emission, hands,
# pointer and knobs through the tw joints. Everything comes with what belongs with it (key, cord, charger, cable,
# case, controller), each a content node usable in its own way.

def to_front(bm, c=(0, 0, 0)):
  """a part built around +z (lathe) turned to face -y, centred at c"""
  for v in bm.verts: v.co = Vector((v.co.x + c[0], -v.co.z + c[1], v.co.y + c[2]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def xz_extrude(outline, y0, y1):
  """front outline (x, z) pushed back from y0 to y1 (cabinets, cases)"""
  bm = bm_extrude_outline(outline, y0, y1)
  for v in bm.verts: v.co = Vector((v.co.x, v.co.z, v.co.y))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm   # 18 Dec: without normal_update the swizzled prism came out inside-out (stale face normals): booleans cut nothing, normals exported inverted
def smooth_path(pts, n=6):
  """Catmull-Rom through the points (cables lie in smooth curves)"""
  P = [Vector(p) for p in pts]; out = []
  for i in range(len(P) - 1):
    p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
    for k in range(n):
      t = k / n; out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
  out.append(P[-1]); return out
def c_cable(nm, name, pts, r, mat, fits, ends=(), **kw):
  """a cable lying in a smooth curve (points in item coordinates, z = r where it lies on the surface), with its ends"""
  n = content(nm, name, 'part', ['plug_in', 'unplug', 'carry'], ROOT, (0, 0, 0), fits=fits, length_m=0, **kw)
  lo_ = min(Vector(p).z for p in pts); path = smooth_path(pts)
  for q in path: q.z = max(q.z, r if lo_ <= r + 1e-4 else q.z)   # spline overshoot must not push a lying cable into the surface
  L = sum((path[i + 1] - path[i]).length for i in range(len(path) - 1))
  mesh_obj(n.name + '_cord', bm_tube(path, r, 12), mat, parent=n)
  for k, (where, sx, sy, sz, m_) in enumerate(ends):   # connector boots: box along the cable direction at an end
    i0, i1 = (0, 1) if where == 0 else (-1, -2); d = (path[i0] - path[i1]).normalized(); c = path[i0] - d * (sy / 2 - 0.001)
    b = bm_box(sx, sy, sz, (0, 0, 0), bevel=min(sx, sz) * 0.25, seg=2); q = d.to_track_quat('Y', 'Z')
    for v in b.verts: v.co = q @ v.co + c
    zb = min(v.co.z for v in b.verts)
    if zb < 0: bmesh.ops.translate(b, verts=b.verts, vec=(0, 0, -zb))   # a plug lying on the table rests on it
    mesh_obj(n.name + '_end%d' % k, b, m_, parent=n)
  d_ = json.loads(n['tw']); d_['length_m'] = round(L, 2); n['tw'] = json.dumps(d_)
  for c_ in CONTENTS:
    if c_['id'] == nm: c_['length_m'] = round(L, 2)
  return n
def plastic(name, rgb, rough=0.5, spec=0.4): return mat_once(name, lambda: flat_mat(name + ' plastic', rgb, rough=rough, spec=spec))
def alu(name, rgb=(0.62, 0.63, 0.65), rough=0.35): return mat_once(name, lambda: flat_mat(name + ' anodised aluminium metal', rgb, rough=rough, metal=1.0, spec=0.5))
def dark_glass(): return mat_once('dglass', lambda: flat_mat('black glass', (0.012, 0.012, 0.013), rough=0.05, spec=0.5))
def rot_node(name, loc, use, axis, **kw):
  d = {'use': use, 'joint': 'rotate', 'axis': axis}; d.update(kw); return node(name, loc, d)

# ---------------------------------------------------------------- era IV: spring-driven mantel clock
def mantel_clock():
  # 8-day striking mantel clock: 300 x 120 x 235 mm tambour case (mahogany), 125 mm enamel dial behind a hinged brass
  # bezel with glass, blued steel spade hands, two winding arbors, plinth on brass feet. Comes with its winding key.
  wood = scan_mat('mahogany case french polish', 'lacquered_cherry_wood', '2k', rough_min=0.3, target=(0.32, 0.16, 0.09), spec=0.45)   # tambour clock cases were French-polished (shellac): 'polish' keeps the deep shine through low_spec
  brass = flat_mat('brass bezel metal', (0.66, 0.50, 0.24), rough=0.28, metal=1.0); blued = flat_mat('blued steel hands metal', (0.04, 0.05, 0.11), rough=0.25, metal=1.0)
  glass = flat_mat('bezel glass', (0.95, 0.96, 0.96), rough=0.02, spec=0.5, transmission=1.0)
  parts = []; fz = 0.010; pz = fz + 0.020; W_ = 0.290; D_ = 0.112
  for sx in (-1, 1):
    for sy in (-1, 1):
      b = bm_lathe([(0, 0), (0.011, 0), (0.013, 0.004), (0.011, fz), (0, fz)], 24); bmesh.ops.translate(b, verts=b.verts, vec=(sx * 0.13, sy * 0.045, 0)); parts.append(mesh_obj(ID + '_foot%d%d' % (sx + 1, sy + 1), b, brass))
  b = rrect_slab(0.32, 0.135, pz - fz + 0.0015, 0.006, 0.004, (0, 0, fz)); parts.append(mesh_obj(ID + '_plinth', b, wood, grain=0))
  xs = np.linspace(-W_ / 2, W_ / 2, 41); top = [(x, pz + 0.118 + 0.085 * math.exp(-(x / 0.075) ** 2) + 0.012 * (1 - (2 * x / W_) ** 2)) for x in xs]
  outl = [(-W_ / 2, pz), (W_ / 2, pz)] + top[::-1]
  cb = xz_extrude(outl, -D_ / 2, D_ / 2); parts.append(mesh_obj(ID + '_case', cb, wood, grain=0))
  dz = pz + 0.112; R = 0.0625; yF = -D_ / 2
  ring = to_front(bm_lathe([(R + 0.001, 0.0006), (R + 0.010, 0.0006), (R + 0.011, 0.004), (R + 0.007, 0.010), (R + 0.001, 0.009), (R - 0.001, 0.007), (R - 0.001, 0.0022)], 64))   # back lip stays clear of the dial rim so the first degrees of the swing don't rub it
  dial = to_front(bm_lathe([(0, 0), (R - 0.002, 0), (R - 0.002, 0.0015), (0, 0.0015)], 64), (0, yF, dz))
  do = mesh_obj(ID + '_dial', dial, face_mat('enamel dial', 'clock_dial', rough=0.25, spec=0.45), uv=False); map_uv(do, -R, R, dz - R, dz + R, (0, 2)); parts.append(do)
  bez = node('bezel', (-R - 0.011, yF - 0.0105, dz), {'use': 'open', 'joint': 'hinge', 'axis': [0, 0, 1], 'closed': 0, 'open_deg': -100})   # hinge pin on the bezel's FRONT plane: hinged at its back it swings into the case past 90 deg
  for v in ring.verts: v.co += Vector((R + 0.011, 0.0105, 0))
  br_ = mesh_obj(bez.name + '_ring', ring, brass, parent=bez)
  gl = to_front(bm_lathe([(0, 0.006), (R + 0.001, 0.006), (R + 0.001, 0.0075), (0, 0.0075)], 48), (R + 0.011, 0.0105, 0)); weld([br_, mesh_obj(bez.name + '_glass', gl, glass, parent=bez)])   # glass sits in the bezel's rebate
  def hand(nm, Lh, wd, yoff, deg, drive):
    n_ = rot_node(nm, (0, yF - yoff, dz), 'set' if nm == 'minute' else 'read', [0, 1, 0], drive=drive, deg_per_unit=30 if drive == 'clock_hour' else 6)
    o_ = [(-0.0012, -0.012), (0.0012, -0.012), (0.0011, Lh * 0.55), (wd, Lh * 0.68), (0.0008, Lh * 0.80), (0.0004, Lh), (-0.0004, Lh), (-0.0008, Lh * 0.80), (-wd, Lh * 0.68), (-0.0011, Lh * 0.55)]
    hb = bm_extrude_outline(o_, 0, 0.0007)
    for v in hb.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))
    mesh_obj(n_.name + '_hand', hb, blued, parent=n_); n_.rotation_euler = (0, math.radians(deg), 0); return n_
  hand('hour', 0.036, 0.0042, 0.0022, 305, 'clock_hour'); hand('minute', 0.052, 0.0032, 0.0032, 60, 'clock_minute')
  nut = to_front(bm_lathe([(0, 0), (0.0025, 0), (0.0025, 0.0014), (0, 0.0014)], 16), (0, yF - 0.0042, dz)); parts.append(mesh_obj(ID + '_nut', nut, brass))
  finish_static(parts); info['parts'] += ['case', 'plinth', 'feet', 'dial', 'bezel', 'hands']
  use_point('read', (0, -0.9, dz + 0.2), 'read', target=ID + '_dial', facing=[0, 1])
  use_point('open', (-R * 0.5, yF - 0.35, dz), 'open', target='bezel')
  for k, sx in enumerate((-1, 1)): use_point('wind%d' % k, (sx * R * 0.30, yF - 0.001, dz - R * 0.20), 'wind', arbor=['going', 'strike'][k], turns=8, key='key')
  use_point('set', (0, yF - 0.004, dz + 0.03), 'set', target=ID + '_minute')
  n = content('key', 'clock winding key', 'tool', ['hold', 'wind', 'insert'], ROOT, (0.20, -0.09, 0.0), (0, 0, 0.5), square_mm=3.5)
  kb = bm_lathe([(0, 0), (0.0045, 0), (0.0045, 0.032), (0, 0.032)], 20)
  for v in kb.verts: v.co = Vector((v.co.z, v.co.y, v.co.x + 0.0045))
  mesh_obj(n.name + '_barrel', kb, brass, parent=n)
  wb = bm_extrude_outline([(0.032, -0.004), (0.036, -0.012), (0.050, -0.013), (0.054, 0.0), (0.050, 0.013), (0.036, 0.012), (0.032, 0.004)], 0.0, 0.003)
  for v in wb.verts: v.co.z += 0.0015
  mesh_obj(n.name + '_bow', wb, brass, parent=n)
  KIND = globals()['KIND'] = 'device'
  era_meta(era='IV', type='clock', mass_kg=3.2, power='spring (8 day)', features=['chime', 'strike', 'dial'], sounds=['tick', 'hour_strike'], front=[0, -1])
R_['mantel_clock'] = mantel_clock

# ---------------------------------------------------------------- era V: tabletop valve radio
# screens (buildings thread 12 Dec): glass 1.2 mm thick and the lit display a 1.2 mm slab on it, so case front, glass
# front and display front are >= 1.2 mm apart: 0.3 mm layers fell into one mm bin of qa/coincident.py once the item
# was placed at room coordinates (46 pairs per departures board)
def _el_plate(nm, c, n, up, w, h, face, label='sticker label print paper', rough=0.6):
  """rating plate / service sticker: a 1.2 mm slab whose back lies on the surface at c (normal n, text upright along up),
  printed with a faces.py label; returned for the caller's static parts (realism pass 12 Dec: no device carried one)"""
  n, up = Vector(n).normalized(), Vector(up).normalized(); rt = up.cross(n)
  bm = rrect_slab(w, h, 0.0012, min(w, h) * 0.06, 0.0, (0, 0, 0))   # 1.2 mm: a 0.4 mm label's face binned with the surface under it once placed in a room
  o = mesh_obj(ID + '_' + nm, bm, face_mat(label + ' ' + nm, face, rough=rough, spec=0.3), uv=False)
  map_uv(o, -w / 2, w / 2, -h / 2, h / 2, (0, 1))
  for v in o.data.vertices: v.co = Vector(c) + rt * v.co.x + up * v.co.y + n * v.co.z
  return o
def valve_radio():
  # 1940s superhet table set: 400 x 200 x 275 mm walnut cabinet with rounded shoulders, cloth speaker grille behind
  # wooden frets, glass tuning scale lit from behind with a moving pointer, three bakelite knobs (on/volume, tuning,
  # waveband), mains cord and two-pin plug.
  wood = scan_mat('walnut cabinet lacquer', 'american_walnut_veneer', '2k', rough_min=0.35, spec=0.4, target=(0.36, 0.23, 0.14))   # the scan is raw grey veneer; 1940s sets were sprayed with nitro lacquer over walnut veneer: warm brown with a soft sheen, 'lacquer' keeps that shine through low_spec
  cloth = scan_mat('speaker cloth', 'hessian_230', '1k', rough_min=0.8, tint=(0.80, 0.68, 0.48), sat=0.6, spec=0.2)
  bake = flat_mat('phenolic knob', (0.055, 0.025, 0.012), rough=0.3, spec=0.5); red = flat_mat('pointer red', (0.45, 0.04, 0.03), rough=0.4)
  glass = flat_mat('scale glass', (0.95, 0.96, 0.96), rough=0.02, spec=0.5, transmission=1.0)
  W_, H_, D_ = 0.40, 0.275, 0.20; z0 = 0.006; parts = []
  outl = []
  for (cx, cz, r, a0) in ((W_ / 2 - 0.085, H_ - 0.085, 0.085, 0), (-W_ / 2 + 0.085, H_ - 0.085, 0.085, 90), (-W_ / 2 + 0.01, 0.01, 0.01, 180), (W_ / 2 - 0.01, 0.01, 0.01, 270)):
    for i in range(10): t = math.radians(a0 + 90 * i / 9); outl.append((cx + r * math.cos(t), z0 + cz + r * math.sin(t)))
  parts.append(uv_rot90(mesh_obj(ID + '_cabinet', xz_extrude(outl, -D_ / 2, D_ / 2), wood, grain=0)))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx + 1, sy + 1), bm_box(0.03, 0.03, z0, (sx * 0.16, sy * 0.07, z0 / 2), bevel=0.002), bake))
  yF = -D_ / 2
  parts.append(mesh_obj(ID + '_grille', bm_box(0.17, 0.004, 0.15, (-0.095, yF - 0.0005, z0 + 0.145)), cloth))   # frets: back face 1.5 mm behind the cloth's, 2 mm taller (coplanar faces render black)
  for k in range(4): parts.append(mesh_obj(ID + '_fret%d' % k, bm_box(0.010, 0.011, 0.152, (-0.17 + k * 0.05, yF - 0.0025, z0 + 0.145), bevel=0.002), wood, grain=2))
  for zz in (z0 + 0.068, z0 + 0.222): parts.append(mesh_obj(ID + '_frame%d' % int(zz * 1000), bm_box(0.18, 0.010, 0.010, (-0.095, yF - 0.003, zz), bevel=0.002), wood, grain=0))
  sx0, sx1, sz0, sz1 = 0.010, 0.185, z0 + 0.150, z0 + 0.215
  sc_ = bm_box(sx1 - sx0, 0.002, sz1 - sz0, ((sx0 + sx1) / 2, yF + 0.0002, (sz0 + sz1) / 2))   # back face 1.2 mm inside the cabinet, not on its front plane
  so = mesh_obj(ID + '_scale', sc_, face_mat('tuning scale', 'radio_scale', rough=0.3, spec=0.4, emit=0.0), uv=False); map_uv(so, sx0, sx1, sz0, sz1, (0, 2)); parts.append(so)
  parts.append(mesh_obj(ID + '_scaleglass', bm_box(sx1 - sx0 + 0.01, 0.0008, sz1 - sz0 + 0.01, ((sx0 + sx1) / 2, yF - 0.004, (sz0 + sz1) / 2)), glass))  # thin pane at y -0.0034
  parts.append(mesh_obj(ID + '_bezel', bm_box(sx1 - sx0 + 0.02, 0.006, 0.006, ((sx0 + sx1) / 2, yF - 0.004, sz1 + 0.008), bevel=0.002), mat_once('brassb', lambda: flat_mat('brass trim metal', (0.62, 0.47, 0.22), rough=0.3, metal=1.0))))
  pt = node('pointer', (sx0 + 0.04, yF - 0.002, (sz0 + sz1) / 2), {'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [-0.03, sx1 - sx0 - 0.05], 'drive': 'use_tune'})
  mesh_obj(pt.name + '_needle', bm_box(0.0018, 0.0008, sz1 - sz0 - 0.006, (0, 0, 0)), red, parent=pt)
  light = empty(ID + '_light_dial', ((sx0 + sx1) / 2, yF + 0.02, (sz0 + sz1) / 2), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 15, 'kelvin': 2200, 'emitter': ID + '_scale', 'emit_strength': 1.5})
  knobs = []
  for k, (x, use) in enumerate(((0.035, 'volume'), (0.098, 'tune'), (0.160, 'band'))):
    kn = rot_node('knob_' + use, (x, yF - 0.0005, z0 + 0.075), use, [0, -1, 0], range_deg=[0, 300] if use != 'band' else [0, 90], steps=3 if use == 'band' else None)
    kb = to_front(bm_lathe([(0, 0), (0.017, 0), (0.0175, 0.004), (0.016, 0.017), (0.012, 0.022), (0, 0.023)], 48, rfun=lambda t, z, r: r * (1 - 0.035 * (abs(math.sin(t * 12)) if z > 0.003 else 0))))
    mesh_obj(kn.name + '_cap', kb, bake, parent=kn); knobs.append(kn)
  # back: hardboard panel with vent holes over the valves, four screws, the label glued on it
  bp_ = _el_plate('back', (0, D_ / 2 + 0.0012, z0 + 0.1575), (0, 1, 0), (0, 0, 1), 0.37, 0.195, 'hardboard_back', 'hardboard back panel print', 0.75)
  for v in bp_.data.vertices: v.co.y = D_ / 2 + 0.0012 + (v.co.y - D_ / 2 - 0.0012) * 2.5   # 3 mm board on battens 1.2 mm off the cabinet (flush, its back binned with the two-sided cabinet back as coplanar); stops above the mains inlet
  parts.append(bp_)
  for sx_, sz_ in ((-0.172, z0 + 0.068), (0.172, z0 + 0.068), (-0.172, z0 + 0.247), (0.172, z0 + 0.247)):
    sc2 = bm_lathe([(0, 0), (0.0045, 0), (0.0045, 0.0008), (0.003, 0.0022), (0, 0.0024)], 16)
    for v in sc2.verts: v.co = Vector((sx_ + v.co.x, D_ / 2 + 0.0038 + v.co.z, sz_ + v.co.y))
    parts.append(mesh_obj(ID + '_bscrew%d' % len(parts), sc2, mat_once('rpin', lambda: flat_mat('screw brass metal', (0.62, 0.48, 0.25), rough=0.4, metal=1.0))))
  parts.append(_el_plate('label', (0.085, D_ / 2 + 0.0042, z0 + 0.105), (0, 1, 0), (0, 0, 1), 0.112, 0.070, 'plate_radio', 'aged card label print', 0.8))   # lower right of the board, clear of the holes
  finish_static(parts); info['parts'] += ['cabinet', 'grille', 'scale', 'pointer', 'knobs']
  use_point('switch', (0.035, yF - 0.024, z0 + 0.075), 'switch', target=ID + '_light_dial', press='turn past click', knob=ID + '_knob_volume')
  use_point('volume', (0.035, yF - 0.024, z0 + 0.075), 'volume', target=ID + '_knob_volume')
  use_point('tune', (0.098, yF - 0.024, z0 + 0.075), 'tune', target=ID + '_knob_tune', drives=ID + '_pointer', bands=['long', 'medium', 'short'])
  use_point('band', (0.160, yF - 0.024, z0 + 0.075), 'band', target=ID + '_knob_band')
  use_point('listen', (0, -1.2, 0.35), 'listen', source=ID + '_grille', facing=[0, 1])
  use_point('power', (0.15, D_ / 2 + 0.001, z0 + 0.03), 'power', port='mains_2pin')
  cm = mat_once('cordm', lambda: flat_mat('braided cord fabric', (0.09, 0.07, 0.05), rough=0.75, spec=0.2))
  c_cable('cord', 'mains cord with two-pin plug', [(0.15, D_ / 2, z0 + 0.03), (0.155, D_ / 2 + 0.03, 0.02), (0.17, D_ / 2 + 0.07, 0.0035), (0.24, D_ / 2 + 0.12, 0.0035), (0.30, D_ / 2 + 0.10, 0.0035), (0.33, D_ / 2 + 0.04, 0.0035)], 0.0035, cm, ['mains_2pin'], ends=[(1, 0.026, 0.034, 0.020, bake)], plugged_into='use_power')
  globals()['KIND'] = 'device'
  era_meta(era='V', type='radio', mass_kg=6.5, power_w=45, valves=5, features=['speaker', 'dial_lamp', 'tuning_scale'], sounds=['static', 'broadcast'], front=[0, -1])
R_['valve_radio'] = valve_radio

# ---------------------------------------------------------------- era VI: smartphone with charger, cable, case
def smartphone():
  # 6.1-inch class phone: 146.5 x 71.5 x 7.8 mm, aluminium frame, glass front with a lit picture, frosted glass back,
  # dual camera island, side keys, USB-C port and speaker holes. Lies face up, rocking on its camera island.
  W_, L_, H_ = 0.0715, 0.1465, 0.0078; parts = []; hz = 0.0012   # back sits on the camera island height
  frame = alu('phone frame', (0.50, 0.51, 0.53), 0.32); back = mat_once('pback', lambda: flat_mat('frosted back glass', (0.045, 0.075, 0.068), rough=0.42, spec=0.5))
  parts.append(mesh_obj(ID + '_frame', rrect_slab(W_, L_, H_ - 0.0016, 0.0095, 0.0011, (0, 0, hz + 0.0006)), frame))
  parts.append(mesh_obj(ID + '_back', rrect_slab(W_ - 0.0008, L_ - 0.0008, 0.0007, 0.009, 0.0003, (0, 0, hz)), back))
  sw, sl = 0.0662, 0.1415; zt = hz + H_; zb = zt - 0.0009
  # front glass = a border ring round the display, display flush in its hole: a picture laid ON the glass is a coplanar
  # pair (renders black, z-fights; world_rules surfaces gate)
  parts.append(mesh_obj(ID + '_front', bm_loft([rrect_ring(0, 0, W_ - 0.0006, L_ - 0.0006, 0.009, zb, 8), rrect_ring(0, 0, W_ - 0.0006, L_ - 0.0006, 0.009, zt, 8), rrect_ring(0, 0, sw, sl, 0.0078, zt, 8), rrect_ring(0, 0, sw, sl, 0.0078, zb, 8)], cyclic=True), dark_glass()))
  sb = bm_loft([rrect_ring(0, 0, sw, sl, 0.0078, zb, 8), rrect_ring(0, 0, sw, sl, 0.0078, zt, 8)])
  so = mesh_obj(ID + '_screen', sb, screen_mat('phone display', 'phone_screen'), uv=False); map_uv(so, -sw / 2, sw / 2, -sl / 2, sl / 2); parts.append(so)
  parts.append(mesh_obj(ID + '_earpiece', bm_box(0.010, 0.0012, 0.0002, (0, L_ / 2 - 0.0042, zt + 0.0001), bevel=0.0004), plastic('grille', (0.02, 0.02, 0.02))))
  parts.append(mesh_obj(ID + '_frontcam', bm_lathe([(0, 0), (0.0011, 0), (0.0011, 0.0002), (0, 0.0002)], 16), dark_glass())); parts[-1].location = (0.012, L_ / 2 - 0.0042, zt)
  isl = rrect_slab(0.031, 0.031, hz + 0.0003, 0.0075, 0.0004, (-0.0145, 0.0495, 0))
  parts.append(mesh_obj(ID + '_camisland', isl, back))
  for k, dy in enumerate((0.0075, -0.0075)):
    ln = bm_lathe([(0, -0.0003), (0.0055, -0.0003), (0.0055, 0.0), (0, 0.0)], 32); bmesh.ops.translate(ln, verts=ln.verts, vec=(-0.0145 - 0.0045, 0.0495 + dy, 0.0003)); parts.append(mesh_obj(ID + '_lens%d' % k, ln, dark_glass()))
  btn = []
  for nm, sx, y0, ln in (('power', 1, 0.022, 0.018), ('vol_up', -1, 0.030, 0.011), ('vol_down', -1, 0.015, 0.011)):
    b_ = node('key_' + nm, (sx * (W_ / 2 + 0.0001), y0, hz + H_ / 2), {'use': 'press', 'joint': 'slide', 'axis': [-sx, 0, 0], 'travel_m': 0.0004})
    mesh_obj(b_.name + '_cap', bm_box(0.0012, ln, 0.0032, (sx * 0.0004, 0, 0), bevel=0.0005), frame, parent=b_)
  parts.append(mesh_obj(ID + '_port', bm_box(0.0090, 0.0010, 0.0032, (0, -L_ / 2 + 0.0002, hz + H_ / 2), bevel=0.0012), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  hb = bmesh.new()
  for k in range(6): bm_merge(hb, bm_box(0.0011, 0.0010, 0.0011, (0.013 + k * 0.0022, -L_ / 2 + 0.0002, hz + H_ / 2), bevel=0.0003))
  parts.append(mesh_obj(ID + '_speaker', hb, plastic('port', (0.02, 0.02, 0.02), 0.6)))
  finish_static(parts); info['parts'] += ['frame', 'front', 'screen', 'back', 'cameras', 'keys', 'port', 'speaker']
  empty(ID + '_light_screen', (0, 0, zt + 0.01), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 4, 'kelvin': 6500, 'emitter': ID + '_screen', 'screen': True, 'aspect': '19.5:9', 'emit_strength': 1.2})
  use_point('switch', (W_ / 2 + 0.0012, 0.022, hz + H_ / 2), 'switch', target=ID + '_light_screen', press=ID + '_key_power')
  use_point('volume', (-W_ / 2 - 0.0012, 0.0225, hz + H_ / 2), 'volume', keys=[ID + '_key_vol_up', ID + '_key_vol_down'])
  use_point('touch', (0, 0, zt + 0.0005), 'touch', target=ID + '_screen', gestures=['tap', 'swipe', 'pinch', 'type'])
  use_point('watch', (0, -0.05, 0.35), 'watch', target=ID + '_screen', facing=[0, 0])
  use_point('call', (0, L_ / 2 - 0.0042, zt + 0.0005), 'call', earpiece=ID + '_earpiece', mic=ID + '_speaker')
  use_point('photo', (-0.0145, 0.0495, -0.0002), 'photo', lenses=2, front_camera=ID + '_frontcam')
  use_point('charge', (0, -L_ / 2 - 0.0002, hz + H_ / 2), 'charge', port='usb_c', battery_wh=12)
  # a phone face up rocks onto its camera island: tilt about the island's lower edge until the bottom end touches
  piv = 0.0495 - 0.0155; tilt = math.atan2(hz, piv + L_ / 2)
  place_all(Matrix.Translation((0, piv, 0)) @ Matrix.Rotation(tilt, 4, 'X') @ Matrix.Translation((0, -piv, 0)))
  pz = (hz + H_ / 2) - (piv + L_ / 2) * math.sin(tilt)   # port height after the tilt
  # what comes with it: charger, cable plugged into the phone, a case
  # 21 Dec factory review (batch4 MINOR): albedo 0.80 at rough 0.45 rendered as a flat paper-white cut-out. Matte off-white
  # (0.60 linear, rough 0.6), the two moulded shells meet at a 0.7 mm parting seam, cable plugged into the socket.
  wht = plastic('charger', (0.60, 0.60, 0.585), 0.6)
  n = content('charger', 'USB-C wall charger 20 W', 'tool', ['plug_in', 'charge'], ROOT, (0.075, -0.115, 0.0), (0, 0, 0.3), fits=['mains_euro'], port='usb_c', watts=20)
  mesh_obj(n.name + '_body', rrect_slab(0.030, 0.034, 0.0137, 0.004, 0.0025, (0, 0, 0)), wht, parent=n)
  mesh_obj(n.name + '_shell', rrect_slab(0.030, 0.034, 0.0136, 0.004, 0.0025, (0, 0, 0.0144)), wht, parent=n)
  mesh_obj(n.name + '_seam', rrect_slab(0.0288, 0.0328, 0.0016, 0.0035, 0.0, (0, 0, 0.0132)), plastic('charger seam', (0.16, 0.16, 0.155), 0.7), parent=n)
  for sx in (-1, 1):
    pb = bm_tube([Vector((sx * 0.0095, -0.017, 0.012)), Vector((sx * 0.0095, -0.036, 0.012))], 0.002, 12)
    mesh_obj(n.name + '_pin%d' % (sx + 1), pb, mat_once('pinm', lambda: flat_mat('nickel pins metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0)), parent=n)
  mesh_obj(n.name + '_socket', bm_box(0.009, 0.0008, 0.0032, (0, 0.0172, 0.014), bevel=0.0012), plastic('port', (0.02, 0.02, 0.02), 0.6), parent=n)
  # cable: from the charger's socket, looping on the table, into the phone's port
  M = Matrix.Translation((0.075, -0.115, 0)) @ Matrix.Rotation(0.3, 4, 'Z'); s0 = M @ Vector((0, 0.0175, 0.014))
  # 21 Dec review: both boots stopped ~1 cm short of their sockets (the boot is laid back from the end point by its
  # length): each end point is now the socket face, the first segment runs straight out of the socket for the boot
  r_ = 0.0018; pts = [s0, M @ Vector((0, 0.044, 0.014)), M @ Vector((0, 0.062, 0.007)), M @ Vector((0.0, 0.08, r_)), (0.06, -0.03, r_), (0.045, -0.10, r_), (0.022, -0.135, r_), (-0.004, -0.132, r_), (0, -L_ / 2 - 0.045, r_ + 0.001), (0, -L_ / 2 - 0.026, pz), (0, -L_ / 2 - 0.0012, pz)]
  c_cable('cable', 'USB-C cable 1 m', pts, r_, wht, ['usb_c'], ends=[(0, 0.0082, 0.022, 0.0042, wht), (1, 0.0082, 0.022, 0.0042, wht)], plugged_into=['charger', 'use_charge'])
  cs = content('case', 'protective phone case', 'tool', ['fit', 'remove', 'protect'], ROOT, (-0.095, -0.01, 0.0), (0, 0, 0.0), fits_item=ID)
  cw, cl, t_, r0 = W_ + 0.003, L_ + 0.003, 0.0012, 0.011; hx_, hy_ = 0.0145, 0.0495   # inside view: camera window mirrored
  rings = [rrect_ring(hx_, hy_, 0.034, 0.034, 0.0085, 0.0, 8), rrect_ring(0, 0, cw - 0.002, cl - 0.002, r0 - 0.001, 0.0, 8), rrect_ring(0, 0, cw, cl, r0, 0.001, 8),
           rrect_ring(0, 0, cw, cl, r0, H_ + 0.002, 8), rrect_ring(0, 0, cw - 0.003, cl - 0.003, r0 - 0.0015, H_ + 0.0022, 8), rrect_ring(0, 0, cw - 2 * t_, cl - 2 * t_, r0 - t_, H_ - 0.001, 8),
           rrect_ring(0, 0, cw - 2 * t_, cl - 2 * t_, r0 - t_, t_, 8), rrect_ring(hx_, hy_, 0.034, 0.034, 0.0085, t_, 8)]
  mesh_obj(cs.name + '_shell', bm_loft(rings, caps=False, cyclic=True), mat_once('casem', lambda: flat_mat('silicone case', (0.035, 0.035, 0.038), rough=0.7, spec=0.3)), parent=cs)
  globals()['KIND'] = 'device'
  era_meta(era='VI', type='phone', mass_kg=0.17, battery_wh=12, features=['screen', 'camera', 'speaker', 'microphone', 'vibrate'], front=[0, -1], rest='face_up')
R_['smartphone'] = smartphone

# ---------------------------------------------------------------- era VI: laptop with charger
def laptop():
  # 14-inch class laptop: 312 x 218 x 15.5 mm aluminium base, lid open at 110 deg with a lit 16:10 display, chiclet
  # keyboard with printed legends, glass touchpad, webcam, USB-C charging. Comes with its 65 W charger and cable.
  W_, D_, H_ = 0.312, 0.218, 0.0155; parts = []; body = alu('laptop shell bead blasted', (0.55, 0.56, 0.58), 0.5)   # pod 16 Dec top_check: tops lost colour to sky glare at rough 0.38
  parts.append(mesh_obj(ID + '_base', rrect_slab(W_, D_, H_, 0.009, 0.003, (0, 0, 0.0015)), body))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx + 1, sy + 1), bm_box(0.05, 0.008, 0.0015, (sx * 0.1, sy * 0.09, 0.00075), bevel=0.0006), plastic('rubber', (0.03, 0.03, 0.03), 0.8)))
  zt = 0.0015 + H_; kw, kh = 0.0185, 0.0172; KW = 14.5 * kw; KH = 6 * kh; ky1 = D_ / 2 - 0.018; ky0 = ky1 - KH; kx0 = -KW / 2
  well = bm_box(KW + 0.004, KH + 0.004, 0.0014, (0, (ky0 + ky1) / 2, zt + 0.0005)); parts.append(mesh_obj(ID + '_kbwell', well, plastic('kbwell', (0.02, 0.02, 0.022), 0.7)))   # top 1.2 mm above the deck: thinner layers binned with the deck once placed in a room
  keys = bmesh.new(); nkeys = 0
  def key(u0, u1, row):   # u in key units across, row 0 = top (function row) .. 5 = space row
    nonlocal nkeys; x0, x1 = kx0 + u0 * kw + 0.001, kx0 + u1 * kw - 0.001; yc = ky1 - (row + 0.5) * kh; nkeys += 1   # 16 Dec review ('sparse black blocks'): 2 mm gaps like real chiclet keys
    bm_merge(keys, bm_box(x1 - x0, kh - 0.002 - (0.003 if row == 0 else 0), 0.0012, ((x0 + x1) / 2, yc, zt + 0.0018), bevel=0.0007))
  for k in range(14): key(0.15 + k * 1.016, 0.15 + (k + 1) * 1.016, 0)
  for r, n_ in enumerate((12, 12, 11, 10)):
    first = 1.0 + r * 0.5 + 0.3 - 0.5; key(0.1, first, r + 1)
    for k in range(n_): key(first + k, first + k + 1, r + 1)
    key(first + n_, 14.4, r + 1)
  for u0, u1 in ((0.1, 1.3), (1.3, 2.5), (2.5, 3.7), (3.7, 9.6), (9.6, 10.8), (10.8, 12.0), (12.0, 13.2), (13.2, 14.4)): key(u0, u1, 5)
  ko = mesh_obj(ID + '_keys', keys, face_mat('keycaps', 'keycaps', rough=0.55, spec=0.3), uv=False); map_uv(ko, kx0, kx0 + KW, ky0, ky1); parts.append(ko)
  tp = bm_loft([rrect_ring(0, -0.062, 0.118, 0.074, 0.006, zt - 0.0002, 8), rrect_ring(0, -0.062, 0.118, 0.074, 0.006, zt + 0.0012, 8)])
  parts.append(mesh_obj(ID + '_touchpad', tp, mat_once('tpad', lambda: flat_mat('touchpad glass', (0.38, 0.39, 0.40), rough=0.3, spec=0.45))))
  for sx in (-1, 1):
    g = bmesh.new()
    for i in range(6):
      for j in range(14): bm_merge(g, bm_box(0.0009, 0.0009, 0.0002, (sx * (KW / 2 + 0.006 + i * 0.0018), ky0 + 0.006 + j * 0.0068, zt)))
    parts.append(mesh_obj(ID + '_speaker%d' % (sx + 1), g, plastic('port', (0.02, 0.02, 0.02), 0.6)))
  parts.append(mesh_obj(ID + '_port', bm_box(0.0012, 0.0090, 0.0032, (-W_ / 2 + 0.0002, 0.03, 0.0015 + H_ / 2), bevel=0.0012), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  # lid on its hinge (built closed over the base, opened 110 deg about x at the back edge)
  # hinge axis through the lid's mid-plane, 6.2 mm up: the closed display clears the keys (raised 1.4 mm with the well) and no corner dips into the base
  hy = D_ / 2 - 0.006; lz = 0.0062; lid = node('lid', (0, hy, zt + lz), {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed': 0, 'open_deg': -112, 'state': 'open'})
  ld = 0.212; lsh = mesh_obj(lid.name + '_shell', rrect_slab(W_, ld, 0.0058, 0.009, 0.002, (0, -ld / 2 + 0.002, -0.0029)), body, parent=lid)
  # 16 Dec owner redo: a real hinge barrel along the lid's back edge (one moulded piece with the lid shell) and darker end caps
  hb = bm_tube([Vector((-W_ / 2 + 0.032, 0, 0)), Vector((W_ / 2 - 0.032, 0, 0))], 0.0031, 32)
  weld([lsh, mesh_obj(lid.name + '_hinge', hb, body, parent=lid)]).name = lid.name + '_shell'
  for sx in (-1, 1): mesh_obj(lid.name + '_hingecap%d' % (sx + 1), bm_tube([Vector((sx * (W_ / 2 - 0.032), 0, 0)), Vector((sx * (W_ / 2 - 0.0305), 0, 0))], 0.0028, 32), alu('hinge cap', (0.22, 0.22, 0.23), 0.35), parent=lid)
  mesh_obj(lid.name + '_bezel', rrect_slab(W_ - 0.002, ld - 0.002, 0.0003, 0.008, 0.0, (0, -ld / 2 + 0.002, -0.0031)), dark_glass(), parent=lid)
  sw, sl = 0.296, 0.185; scy = -ld / 2 + 0.002 + 0.004
  sb = bm_loft([rrect_ring(0, scy, sw, sl, 0.002, -0.00312, 6), rrect_ring(0, scy, sw, sl, 0.002, -0.00314, 6)])
  so = mesh_obj(lid.name + '_display', sb, screen_mat('laptop display', 'laptop_screen'), uv=False, parent=lid); map_uv(so, -sw / 2, sw / 2, scy + sl / 2, scy - sl / 2)
  cam_ = bm_lathe([(0, 0), (0.0012, 0), (0.0012, 0.0001), (0, 0.0001)], 16); bmesh.ops.translate(cam_, verts=cam_.verts, vec=(0, -ld + 0.002 + 0.005, -0.0033)); mesh_obj(lid.name + '_webcam', cam_, plastic('port', (0.02, 0.02, 0.02), 0.6), parent=lid)
  lid.rotation_euler = (math.radians(-112), 0, 0)
  finish_static(parts); info['parts'] += ['base', 'keys', 'touchpad', 'lid', 'display', 'webcam', 'speakers']
  empty(ID + '_light_screen', (0, hy + 0.0, zt + 0.12), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 60, 'kelvin': 6500, 'emitter': ID + '_lid_display', 'screen': True, 'aspect': '16:10', 'emit_strength': 1.2})
  use_point('switch', (kx0 + 13.9 * kw, ky1 - 0.5 * kh, zt + 0.0032), 'switch', target=ID + '_light_screen', press='power key')
  use_point('type', (0, (ky0 + ky1) / 2, zt + 0.002), 'type', target=ID + '_keys', keys=nkeys, layout='qwerty')
  use_point('touch', (0, -0.062, zt + 0.0004), 'touch', target=ID + '_touchpad', gestures=['point', 'click', 'scroll'])
  use_point('watch', (0, -0.55, 0.42), 'watch', target=ID + '_lid_display', facing=[0, 1])
  use_point('open', (0, -D_ / 2 - 0.05, zt + 0.05), 'open', target='lid')
  use_point('charge', (-W_ / 2 - 0.0002, 0.03, 0.0015 + H_ / 2), 'charge', port='usb_c', battery_wh=60)
  wht = plastic('charger65', (0.78, 0.78, 0.76), 0.45)
  n = content('charger', 'USB-C laptop charger 65 W', 'tool', ['plug_in', 'charge'], ROOT, (-0.26, -0.06, 0.0), (0, 0, 0.2), fits=['mains_euro'], port='usb_c', watts=65)
  mesh_obj(n.name + '_body', rrect_slab(0.056, 0.056, 0.028, 0.008, 0.004, (0, 0, 0)), wht, parent=n)
  for sx in (-1, 1): mesh_obj(n.name + '_pin%d' % (sx + 1), bm_tube([Vector((sx * 0.0095, -0.028, 0.012)), Vector((sx * 0.0095, -0.047, 0.012))], 0.002, 12), mat_once('pinm', lambda: flat_mat('nickel pins metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0)), parent=n)
  M = Matrix.Translation((-0.26, -0.06, 0)) @ Matrix.Rotation(0.2, 4, 'Z'); r_ = 0.0022
  pts = [M @ Vector((0, 0.028, 0.014)), M @ Vector((0, 0.05, r_)), M @ Vector((0.02, 0.09, r_)), (-0.20, 0.06, r_), (-W_ / 2 - 0.025, 0.035, r_ + 0.002), (-W_ / 2 - 0.012, 0.03, 0.0015 + H_ / 2)]
  c_cable('cable', 'USB-C charging cable 2 m', pts, r_, wht, ['usb_c'], ends=[(0, 0.0085, 0.022, 0.0045, wht), (1, 0.0085, 0.022, 0.0045, wht)], plugged_into=['charger', 'use_charge'])
  globals()['KIND'] = 'device'
  era_meta(era='VI', type='laptop', mass_kg=1.4, battery_wh=60, features=['screen', 'keyboard', 'touchpad', 'camera', 'speaker', 'microphone'], front=[0, -1])
R_['laptop'] = laptop

# ---------------------------------------------------------------- era VI: game console with controller
def _controller(nm, loc, yaw):
  # original twin-stick controller: 150 x 100 x 55 mm, body + two grips lofted, two sticks, cross pad, four face
  # buttons (plain caps, no symbols), two shoulder buttons. Lies on its grips and front edge.
  n = content(nm, 'wireless game controller', 'tool', ['hold', 'press', 'steer', 'vibrate', 'charge'], ROOT, loc, (0, 0, yaw), port='usb_c', battery_wh=3.7)
  blk = plastic('ctrl', (0.03, 0.03, 0.032), 0.55); rub = plastic('ctrlrub', (0.05, 0.05, 0.052), 0.8); grey = plastic('ctrlbtn', (0.11, 0.11, 0.115), 0.4)
  cparts = [mesh_obj(n.name + '_body', rrect_slab(0.106, 0.060, 0.032, 0.022, 0.010, (0, 0.012, 0.0)), blk, parent=n)]
  for sx in (-1, 1):
    rr = []
    for i in range(8):
      t = i / 7; c = Vector((sx * (0.040 + 0.020 * t), 0.010 - 0.060 * t, 0.020 - 0.006 * t)); a = 0.020 - 0.004 * t; bb = 0.017 - 0.002 * t
      if i == 7: a, bb = 0.012, 0.010
      rr.append(sec_ring(c, Vector((1, 0, 0)), Vector((0, 0.35, 1)).normalized(), a, bb, 2.2, 24))
    gm = bm_loft(rr)
    zmin = min(v.co.z for v in gm.verts)
    for v in gm.verts: v.co.z -= zmin   # grip ends rest on the surface
    cparts.append(mesh_obj(n.name + '_grip%d' % (sx + 1), gm, blk, parent=n))
  weld(cparts)   # one moulded shell
  for k, sx in enumerate((-1, 1)):
    st = node(nm + '_stick%d' % k, (sx * 0.021, -0.004, 0.032), {'use': 'steer', 'joint': 'tilt', 'range_deg': 24, 'click': True}, parent=n)
    mesh_obj(st.name + '_post', bm_lathe([(0, 0), (0.0055, 0), (0.0055, 0.008), (0, 0.008)], 20), blk, parent=st)
    mesh_obj(st.name + '_cap', bm_lathe([(0, 0.0105), (0.0095, 0.008), (0.0098, 0.0115), (0.0085, 0.0125), (0, 0.0115)], 32), rub, parent=st)
  mesh_obj(n.name + '_touchpad', bm_box(0.036, 0.020, 0.0012, (0, 0.024, 0.0326), bevel=0.0006), mat_once('ctrlpad', lambda: flat_mat('controller touch pad plastic', (0.06, 0.06, 0.065), rough=0.3, spec=0.45)), parent=n)
  dp = bm_box(0.020, 0.0065, 0.003, (-0.036, 0.024, 0.0335), bevel=0.001); bm_merge(dp, bm_box(0.0065, 0.020, 0.003, (-0.036, 0.024, 0.0335), bevel=0.001))
  mesh_obj(n.name + '_dpad', dp, grey, parent=n)
  for k, (dx, dy) in enumerate(((0, 0.0085), (0.0085, 0), (0, -0.0085), (-0.0085, 0))):
    b_ = node(nm + '_btn%d' % k, (0.036 + dx, 0.024 + dy, 0.0335), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.0015}, parent=n)
    mesh_obj(b_.name + '_cap', bm_lathe([(0, 0), (0.0042, 0), (0.0042, 0.0022), (0, 0.0026)], 20), plastic('ctrlbtn%d' % k, [(0.10, 0.22, 0.14), (0.30, 0.09, 0.08), (0.10, 0.14, 0.28), (0.30, 0.25, 0.07)][k], 0.35), parent=b_)   # 16 Dec review: muted colour caps (plain, no symbols)
  for sx in (-1, 1): mesh_obj(n.name + '_shoulder%d' % (sx + 1), bm_box(0.026, 0.010, 0.008, (sx * 0.038, 0.040, 0.026), bevel=0.003), grey, parent=n)
  mesh_obj(n.name + '_lightbar', bm_box(0.022, 0.0015, 0.002, (0, 0.0420, 0.022), bevel=0.0005), mat_once('ctrllight', lambda: flat_mat('controller light', (0.6, 0.7, 0.9), rough=0.3, emit=((0.6, 0.7, 0.9), 2.0))), parent=n)
  c_use(n, 'press', (0.036, 0.024, 0.037)); c_use(n, 'steer', (-0.021, -0.004, 0.045)); return n

def game_console():
  # original home console: 300 x 240 x 64 mm, matte charcoal body with a pale ceramic-grey top plate, a light line in
  # the front groove, touch power key, two front USB ports, rear vents. Comes with a controller, display cable, power cord.
  W_, D_, H_ = 0.300, 0.240, 0.056; parts = []; blk = plastic('console', (0.028, 0.028, 0.030), 0.55)
  # 16 Dec owner redo ('near greyscale', no vents/seams/buttons): two-tone (warm pale-grey satin top shell over the matte
  # charcoal core), a real parting seam (upper and lower shells 1.2 mm apart over a recessed core), side intake grilles,
  # rear exhaust slots, raised power + eject keys with a status LED, ports with their tongues.
  top = mat_once('ctop', lambda: flat_mat('console top shell satin plastic', (0.62, 0.62, 0.60), rough=0.45, spec=0.4))
  zs = 0.004 + H_ * 0.46   # parting seam height
  shell = mat_once('cshell', lambda: flat_mat('console shell satin plastic', (0.08, 0.08, 0.081), rough=0.5, spec=0.4))   # 16 Dec: shells = top gave low contrast (z -1.7); mid-grey shells keep top/side luma near real consoles
  parts.append(mesh_obj(ID + '_lowershell', rrect_slab(W_, D_, zs - 0.0006 - 0.004, 0.012, 0.003, (0, 0, 0.004)), shell))   # pod 16 Dec: pale top over black sides failed top_check (luma 0.89 vs 0.21): shells match the top, black shows only in the seams
  parts.append(mesh_obj(ID + '_body', rrect_slab(W_, D_, 0.004 + H_ - zs - 0.0006, 0.012, 0.003, (0, 0, zs + 0.0006)), shell))
  parts.append(mesh_obj(ID + '_seam', rrect_slab(W_ - 0.0024, D_ - 0.0024, 0.006, 0.011, 0.0, (0, 0, zs - 0.003)), plastic('seam', (0.012, 0.012, 0.013), 0.7)))
  # 16 Dec review ('plain'): the top is two panels like real consoles: matte pale front panel + a glossy charcoal rear
  # strip over the exhaust, split by a 1.5 mm groove (the dark top seam shows through it)
  parts.append(mesh_obj(ID + '_top', rrect_slab(W_ - 0.008, 0.150, 0.008, 0.010, 0.003, (0, -0.023, 0.004 + H_)), top))
  parts.append(mesh_obj(ID + '_topgloss', rrect_slab(W_ - 0.008, 0.0625, 0.0072, 0.010, 0.002, (0, 0.08475, 0.004 + H_)), mat_once('cgloss', lambda: flat_mat('console gloss strip plastic', (0.035, 0.035, 0.038), rough=0.22, spec=0.5))))
  fr = bmesh.new()   # front fascia: three fine moulded ribs across the lower shell (catch light, break the plain face)
  for k in range(3): bm_merge(fr, bm_box(W_ - 0.030, 0.0012, 0.0011, (0, -D_ / 2 - 0.0005, 0.009 + k * 0.0045), bevel=0.0004))
  parts.append(mesh_obj(ID + '_frontribs', fr, shell))
  parts.append(mesh_obj(ID + '_topseam', rrect_slab(W_ - 0.0105, D_ - 0.0285, 0.0016, 0.009, 0.0, (0, 0.009, 0.004 + H_ - 0.0004)), plastic('seam', (0.012, 0.012, 0.013), 0.7)))
  gr = bmesh.new()   # side intake grilles: 22 slots each side, set into the upper shell
  for sx in (-1, 1):
    for k in range(22): bm_merge(gr, bm_box(0.0014, 0.0032, 0.016, (sx * (W_ / 2 - 0.0002), -0.077 + k * 0.0072, zs + 0.0006 + 0.012), bevel=0.0005))
  parts.append(mesh_obj(ID + '_grille', gr, plastic('port', (0.02, 0.02, 0.02), 0.6)))
  parts.append(mesh_obj(ID + '_ejectkey', bm_box(0.014, 0.0016, 0.005, (0.104, -D_ / 2 - 0.0006, 0.004 + H_ * 0.62), bevel=0.0012), plastic('ckey', (0.06, 0.06, 0.065), 0.35)))
  parts.append(mesh_obj(ID + '_statusled', bm_box(0.0022, 0.0010, 0.0022, (0.136, -D_ / 2 - 0.0003, 0.004 + H_ * 0.62)), mat_once('cled', lambda: flat_mat('status led white plastic', (0.9, 0.9, 0.95), rough=0.3, spec=0.5, emit=((0.9, 0.95, 1.0), 2.0)))))
  for k in range(2): parts.append(mesh_obj(ID + '_usbtongue%d' % k, bm_box(0.0058, 0.0014, 0.0010, (-0.122 + k * 0.016, -D_ / 2 - 0.0004, 0.004 + H_ * 0.40)), plastic('tongue white', (0.35, 0.35, 0.36), 0.5)))
  # recessed rubber plinth (not four corner feet): a lit gap under the body read as floating (paste contact 5%)
  parts.append(mesh_obj(ID + '_plinth', bm_box(W_ - 0.008, D_ - 0.008, 0.004, (0, 0, 0.002), bevel=0.001), plastic('rubber', (0.03, 0.03, 0.03), 0.8)))
  lt = mat_once('conlight', lambda: flat_mat('console light line', (0.75, 0.82, 0.95), rough=0.3, emit=((0.75, 0.82, 0.95), 3.0)))
  parts.append(mesh_obj(ID + '_lightline', bm_box(0.20, 0.0012, 0.0025, (0, -D_ / 2 - 0.0002, 0.004 + H_ * 0.62)), lt))
  parts.append(mesh_obj(ID + '_powerkey', bm_box(0.014, 0.0016, 0.005, (0.122, -D_ / 2 - 0.0006, 0.004 + H_ * 0.62), bevel=0.0012), plastic('ckey', (0.06, 0.06, 0.065), 0.35)))
  for k in range(2): parts.append(mesh_obj(ID + '_usb%d' % k, bm_box(0.0090, 0.0010, 0.0032, (-0.122 + k * 0.016, -D_ / 2 - 0.0002, 0.004 + H_ * 0.40), bevel=0.0012), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  vb = bmesh.new()
  for k in range(30): bm_merge(vb, bm_box(0.0035, 0.0012, 0.018, (-0.10 + k * 0.007, D_ / 2 + 0.0002, zs + 0.0006 + 0.013), bevel=0.0008))
  parts.append(mesh_obj(ID + '_vents', vb, plastic('port', (0.02, 0.02, 0.02), 0.6)))
  for k, (x, nm) in enumerate(((0.10, 'video'), (0.125, 'mains'))): parts.append(mesh_obj(ID + '_rear_' + nm, bm_box(0.014, 0.0010, 0.007, (x, D_ / 2 + 0.0002, 0.004 + H_ * 0.35), bevel=0.001), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  finish_static(parts); info['parts'] += ['body', 'top', 'lightline', 'ports', 'vents']
  empty(ID + '_light_line', (0, -D_ / 2 - 0.01, 0.04), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 3, 'kelvin': 7000, 'emitter': ID + '_lightline', 'emit_strength': 3.0})
  use_point('switch', (0.122, -D_ / 2 - 0.002, 0.004 + H_ * 0.62), 'switch', target=ID + '_light_line', press='touch key')
  use_point('play', (0, -0.9, 0.5), 'play', controller='controller', needs_display=True, output='video')
  use_point('watch', (0, -1.6, 1.0), 'watch', via='display cable to a television', target=ID + '_rear_video')
  use_point('video_out', (0.10, D_ / 2 + 0.001, 0.004 + H_ * 0.35), 'video_out', port='video')
  use_point('power', (0.125, D_ / 2 + 0.001, 0.004 + H_ * 0.35), 'power', port='mains_fig8')
  use_point('charge', (-0.122, -D_ / 2 - 0.001, 0.004 + H_ * 0.40), 'charge', port='usb_c', charges='controller')
  _controller('controller', (0.02, -0.22, 0.0), 0.12)
  cm = mat_once('ccord', lambda: flat_mat('cable jacket', (0.02, 0.02, 0.022), rough=0.6, spec=0.3)); r_ = 0.0028
  c_cable('display_cable', 'display cable 2 m', [(0.10, D_ / 2 + 0.010, 0.004 + H_ * 0.35), (0.10, D_ / 2 + 0.04, r_ + 0.004), (0.06, D_ / 2 + 0.09, r_), (-0.02, D_ / 2 + 0.10, r_), (-0.08, D_ / 2 + 0.07, r_)], r_, cm, ['video'], ends=[(0, 0.016, 0.026, 0.009, cm), (1, 0.016, 0.026, 0.009, cm)], plugged_into=['use_video_out'])
  c_cable('power_cord', 'mains power cord', [(0.125, D_ / 2 + 0.010, 0.004 + H_ * 0.35), (0.13, D_ / 2 + 0.04, r_ + 0.004), (0.17, D_ / 2 + 0.08, r_), (0.22, D_ / 2 + 0.06, r_), (0.24, D_ / 2 + 0.01, r_)], r_, cm, ['mains_fig8', 'mains_euro'], ends=[(0, 0.016, 0.026, 0.009, cm), (1, 0.030, 0.040, 0.016, cm)], plugged_into=['use_power'])
  globals()['KIND'] = 'device'
  era_meta(era='VI', type='console', mass_kg=3.9, power_w=200, features=['controller', 'light', 'usb', 'video_out'], front=[0, -1])
R_['game_console'] = game_console

# ---------------------------------------------------------------- era V: desk telephone
def _coil_path(pts, R=0.0055, pitch=0.0052, per_turn=12):
  """helix of radius R wound along a smooth path (a telephone's coiled cord)"""
  base = smooth_path(pts, 10); L = [0.0]
  for i in range(1, len(base)): L.append(L[-1] + (base[i] - base[i - 1]).length)
  n_s = max(2, int(L[-1] / pitch * per_turn)); out = []; j = 0; prev_n = None
  for s_i in range(n_s + 1):
    s = L[-1] * s_i / n_s
    while j < len(base) - 2 and L[j + 1] < s: j += 1
    f = (s - L[j]) / max(1e-9, L[j + 1] - L[j]); p = base[j].lerp(base[j + 1], f); t = (base[j + 1] - base[j]).normalized()
    if prev_n is None: prev_n = t.orthogonal().normalized()
    n = (prev_n - t * prev_n.dot(t)).normalized(); b = t.cross(n); prev_n = n
    a = 2 * math.pi * s / pitch; out.append(p + (n * math.cos(a) + b * math.sin(a)) * R)
  return out
def desk_telephone():
  # 16 Dec rethink (owner: 'matte wedge box'): 1940s-50s style desk set, original shape. Glossy black moulded plastic
  # (phenolic, 'bakelite') body in two tiers: a flared square plinth with louvred bell grilles, a stepped upper block whose
  # top slopes to the front and carries a large nickel finger wheel (ten holes over a printed number ring, chrome finger
  # stop, centre card), a cradle pedestal at the back with two forks, a chunky moulded handset (deep round ear and mouth
  # cups) lifted on the forks, a real coiled handset cord and a cloth line cord to a wall plug. Rings (bell inside).
  # 21 Dec factory review (batch4 BLOCK): flat_mat's 256 px micro map (per-texel white-noise height, bump 1.0) showed as
  # blocky pixel dents on the glossy body at close-up. Moulded phenolic is smooth: 1024 px map, no per-texel noise term
  # (micro_images' 'mid' octave only, via a soft bump), gloss kept. Gate: qa/micro_res.py (glossy normal maps >= 1024).
  def _bakelite():
    rgba, r_, n_ = micro_images((0.016, 0.015, 0.014), 0.16, n=1024, seed=SEED + 41, amp=0.02, ramp=0.10, bump=0.10)
    m = image_mat('gloss black bakelite plastic', rgba, r_, spec=0.5, nrm=n_); m['tile'] = 0.3; return m
  blk = mat_once('bakel', _bakelite)
  nick = mat_once('nickel', lambda: flat_mat('nickel plated finger wheel metal', (0.70, 0.69, 0.65), rough=0.22, metal=1.0))
  chrome = flat_mat('finger stop chrome metal', (0.8, 0.8, 0.8), rough=0.15, metal=1.0)
  W_, D_, parts = 0.212, 0.212, []
  ZF, ZB, Y0, Y1 = 0.066, 0.102, -0.086, 0.086   # upper block top: z 66 mm at the front edge, 102 mm at the back
  def ztop(y): return ZF + (ZB - ZF) * (y - Y0) / (Y1 - Y0)
  def ring_s(w, d, r, off):   # rounded ring following the sloped top, 'off' below it
    rr = rrect_ring(0, 0, w, d, r, 0, 8)
    for v in rr: v.z = ztop(v.y) - off
    return rr
  rings = [rrect_ring(0, 0, W_ - 0.004, D_ - 0.004, 0.026, 0.0, 8), rrect_ring(0, 0, W_ + 0.004, D_ + 0.004, 0.03, 0.005, 8),
           rrect_ring(0, 0, W_ + 0.004, D_ + 0.004, 0.03, 0.034, 8), rrect_ring(0, 0, W_ - 0.002, D_ - 0.002, 0.027, 0.041, 8),
           rrect_ring(0, 0, W_ - 0.016, D_ - 0.016, 0.022, 0.045, 8), rrect_ring(0, 0, 0.180, 0.172, 0.018, 0.0455, 8),
           ring_s(0.180, 0.172, 0.018, 0.010), ring_s(0.176, 0.168, 0.016, 0.0035), ring_s(0.168, 0.160, 0.012, 0.0008), ring_s(0.162, 0.154, 0.009, 0.0)]
  parts.append(mesh_obj(ID + '_body', bm_loft(rings), blk))
  # louvred bell grilles on the plinth front, left and right: four raised ribs each, 1.5 mm proud
  for sx in (-1, 1):
    for k in range(4):
      parts.append(mesh_obj(ID + '_louvre%d%d' % (sx + 1, k), bm_box(0.046, 0.004, 0.0032, (sx * 0.058, -D_ / 2 - 0.0035, 0.011 + k * 0.0062), bevel=0.0012, seg=2), blk))
  # cradle pedestal at the back of the upper block, forks on top
  PY = 0.052; pz0 = ztop(PY - 0.028) - 0.004
  ped = rrect_slab(0.150, 0.056, 0.124 - pz0, 0.014, 0.006, (0, PY, pz0)); parts.append(mesh_obj(ID + '_pedestal', ped, blk))
  for sx in (-1, 1):   # each fork: a short post with front and back ears; the handset grip rests on the post between them
    f = bm_box(0.018, 0.024, 0.016, (sx * 0.064, PY, 0.130), bevel=0.004, seg=3)
    for ey in (-1, 1): bm_merge(f, bm_box(0.018, 0.005, 0.020, (sx * 0.064, PY + ey * 0.0215, 0.144), bevel=0.0022, seg=2))
    parts.append(mesh_obj(ID + '_fork%d' % (sx + 1), f, blk))
  # dial on the sloped top, parallel to it
  ang = math.atan2(ZB - ZF, Y1 - Y0); dcy = -0.030; dc = Vector((0, dcy, ztop(dcy))); nrm = Vector((0, -math.sin(ang), math.cos(ang)))
  q = nrm.to_track_quat('Z', 'Y')
  def on_face(b, lift=0.0):
    for v in b.verts: v.co = q @ v.co + dc + nrm * lift
    return b
  bez = on_face(bm_lathe([(0.0505, 0), (0.0525, 0.0005), (0.0525, 0.003), (0.0505, 0.004), (0.0485, 0.004), (0.0485, 0.0015), (0.0505, 0)], 72))
  parts.append(mesh_obj(ID + '_dialrim', bez, nick))
  ring = on_face(bm_lathe([(0, 0), (0.0475, 0), (0.0475, 0.0025), (0, 0.0025)], 64), 0.0)
  rn = mesh_obj(ID + '_numbers', ring, face_mat('number ring', 'dial_numbers', rough=0.3), uv=False); parts.append(rn)
  uvr = rn.data.uv_layers.new()
  for l in rn.data.loops:
    co = q.inverted() @ (rn.data.vertices[l.vertex_index].co - dc); uvr.data[l.index].uv = (co.x / 0.092 + 0.5, co.y / 0.092 + 0.5)
  wh = node('dial', tuple(dc + nrm * 0.0045), {'use': 'dial', 'joint': 'rotate', 'axis': list(nrm), 'range_deg': [0, 300], 'returns': True})
  circ = lambda r, cx=0.0, cy=0.0, n=48: [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]
  holes = [circ(0.0185, n=48)] + [circ(0.0078, 0.0322 * math.cos(math.radians(60 - k * 30)), 0.0322 * math.sin(math.radians(60 - k * 30)), 24) for k in range(10)]
  wb = bm_extrude_outline(circ(0.0465, n=96), 0.0030, 0.0052, holes)
  bmesh.ops.bevel(wb, geom=[e for e in wb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and e.verts[0].co.z > 0.005], offset=0.0006, segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  for v in wb.verts: v.co = q @ v.co + dc - wh.location
  mesh_obj(wh.name + '_wheel', wb, nick, parent=wh)
  cc = on_face(bm_lathe([(0, 0), (0.0172, 0), (0.0172, 0.006), (0, 0.006)], 40), 0.0025)
  co_ = mesh_obj(ID + '_card', cc, face_mat('dial card', 'phone_dial_card', rough=0.4), uv=False); parts.append(co_)
  uvc = co_.data.uv_layers.new()
  for l in co_.data.loops:
    p_ = q.inverted() @ (co_.data.vertices[l.vertex_index].co - dc); uvc.data[l.index].uv = (p_.x / 0.035 + 0.5, p_.y / 0.035 + 0.5)
  # finger stop: chrome hook from a post outside the wheel rim, tip 1 mm over the wheel's front
  stp = bm_box(0.020, 0.004, 0.002, (0.040, 0, 0.0078)); bm_merge(stp, bm_box(0.004, 0.004, 0.009, (0.0525, 0, 0.0045)))
  bmesh.ops.rotate(stp, verts=stp.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(-60), 3, 'Z'))
  st = on_face(stp); parts.append(mesh_obj(ID + '_fingerstop', st, chrome))
  # chunky handset on the forks: arched grip, deep round cups (ear left, mouth right) facing down
  HZ = 0.138 + 0.0145   # grip centre where it rests on the fork posts (post top 0.138)
  hs = node('handset', (0, PY, HZ), {'use': 'lift', 'joint': 'detach', 'hook': ID + '_fork0'})
  rows = []
  for j in range(31):
    t = j / 30; x = -0.098 + 0.196 * t; z = 0.007 * math.sin(math.pi * t) * (1 if 0.2 < t < 0.8 else 0.6)
    rows.append(sec_ring((x, 0, z), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0175 if 0.18 < t < 0.82 else 0.020, 0.0145, 2.6, 24))
  hparts = [mesh_obj(hs.name + '_grip', bm_loft(rows), blk, parent=hs)]
  for k, sx in enumerate((-1, 1)):
    cup = bm_lathe([(0, 0.0), (0.024, 0.0), (0.0285, 0.003), (0.0305, 0.012), (0.029, 0.024), (0.024, 0.031), (0.012, 0.0345), (0, 0.035)], 48)
    for v in cup.verts: v.co = Vector((v.co.x + sx * 0.104, v.co.y, -v.co.z + 0.016))
    hparts.append(mesh_obj(hs.name + ('_earcup' if sx < 0 else '_mouthcup'), cup, blk, parent=hs))
  weld(hparts).name = hs.name + '_shell'
  for k, sx in enumerate((-1, 1)):   # perforated caps: earpiece and mouthpiece discs under the cups, 1.2 mm off
    cap = bm_lathe([(0, 0), (0.022, 0), (0.022, 0.0015), (0, 0.0022)], 40)
    for v in cap.verts: v.co = Vector((v.co.x + sx * 0.104, v.co.y, -v.co.z + 0.016 - 0.0012))
    mesh_obj(hs.name + ('_earcap' if sx < 0 else '_mouthcap'), cap, mat_once('capgrey', lambda: flat_mat('dark bakelite cap plastic', (0.03, 0.028, 0.026), rough=0.35, spec=0.5)), parent=hs)
  finish_static(parts); info['parts'] += ['body', 'cradle', 'dial', 'handset']
  # coiled handset cord: from under the mouth cup, coils hanging and lying on the table, into the plinth's right side
  n = content('coil', 'coiled handset cord', 'part', ['plug_in', 'unplug', 'carry'], ROOT, (0, 0, 0), fits=['handset_jack'], length_m=0, plugged_into=['handset', 'body'])
  rr_ = 0.0021; Rc = 0.0055; zl = Rc + rr_ + 0.0004
  path = [Vector((0.104, PY + 0.012, HZ - 0.045)), Vector((0.140, PY + 0.010, 0.095)), Vector((0.155, 0.0, 0.050)), Vector((0.152, -0.060, zl)),
          Vector((0.128, -0.118, zl)), Vector((0.150, -0.140, zl)), Vector((0.170, -0.100, zl)), Vector((0.140, -0.035, zl)), Vector((W_ / 2 + 0.012, -0.010, 0.020))]
  cp = _coil_path(path, Rc)
  for p_ in cp: p_.z = max(p_.z, rr_)
  mesh_obj(n.name + '_cord', bm_tube(cp, rr_, 8), mat_once('coilm', lambda: flat_mat('coiled cord gloss black plastic', (0.02, 0.019, 0.018), rough=0.3, spec=0.5)), parent=n)
  Lc = sum((cp[i + 1] - cp[i]).length for i in range(len(cp) - 1)); d_ = json.loads(n['tw']); d_['length_m'] = round(Lc, 2); n['tw'] = json.dumps(d_)
  for c_ in CONTENTS:
    if c_['id'] == 'coil': c_['length_m'] = round(Lc, 2)
  wc = mat_once('wcord', lambda: flat_mat('cloth line cord', (0.09, 0.075, 0.055), rough=0.8, spec=0.2))
  c_cable('line', 'line cord with wall plug', [(0.0, D_ / 2, 0.012), (0.0, D_ / 2 + 0.05, 0.003), (-0.09, D_ / 2 + 0.09, 0.003), (-0.18, D_ / 2 + 0.06, 0.003)], 0.0028, wc, ['phone_line'], ends=[(1, 0.022, 0.03, 0.014, blk)], plugged_into=['use_line'])
  use_point('lift', (0, PY, HZ + 0.02), 'lift', target='handset', hook_switch=True)
  use_point('dial', tuple(dc + nrm * 0.006), 'dial', target=ID + '_dial', digits=10)
  use_point('listen', (-0.104, PY, HZ - 0.02), 'listen', source=ID + '_handset_shell', at='left cup', facing=None)
  use_point('call', (0.104, PY, HZ - 0.02), 'call', earpiece=ID + '_handset_shell', mic=ID + '_handset_shell', ear_at=[-0.104, PY, HZ - 0.02], mic_at=[0.104, PY, HZ - 0.02])
  use_point('line', (0.0, D_ / 2 + 0.001, 0.012), 'power', port='phone_line')
  globals()['KIND'] = 'device'
  era_meta(era='V', type='telephone', mass_kg=2.4, features=['bell', 'dial', 'hook_switch'], sounds=['ring', 'dial_tone', 'dial_click'], front=[0, -1])
R_['desk_telephone'] = desk_telephone

# ---------------------------------------------------------------- era VI: interchangeable-lens camera
def camera():
  # mirrorless camera, original design: 130 x 78 x 48 mm body with a deep right grip, viewfinder hump, two top dials,
  # shutter button, 24-70 class zoom lens (ribbed zoom + focus rings), tilting rear screen showing live view; comes
  # with lens cap, neck strap, battery charger.
  blk = flat_mat('camera body textured rubber', (0.022, 0.022, 0.024), rough=0.6, spec=0.35); mg = alu('camera top', (0.06, 0.06, 0.065), 0.4)
  W_, H_, D_ = 0.130, 0.078, 0.042; parts = []
  parts.append(mesh_obj(ID + '_body', rrect_slab(W_, D_, H_, 0.006, 0.004, (0, 0, 0)), blk))
  grip = rrect_slab(0.032, 0.026, H_ - 0.006, 0.010, 0.008, (W_ / 2 - 0.018, -D_ / 2 - 0.006, 0)); parts.append(mesh_obj(ID + '_grip', grip, blk))
  hump = rrect_slab(0.046, 0.036, 0.013, 0.008, 0.005, (-0.005, 0.002, H_ - 0.004)); parts.append(mesh_obj(ID + '_hump', hump, mg))
  for k, x in enumerate((-0.045, 0.034)):
    dl = node('dial%d' % k, (x, 0.004, H_), {'use': 'turn', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [0, 330], 'steps': 12})
    mesh_obj(dl.name + '_knob', bm_lathe([(0, 0), (0.011, 0), (0.0112, 0.007), (0.010, 0.0085), (0, 0.0085)], 40, rfun=lambda t, z, r: r * (1 - 0.04 * abs(math.sin(t * 20)))), mg, parent=dl)
  # shutter sits in a chrome collar so its 0.8 mm press goes down inside the collar, not into the top plate
  cl_ = bm_lathe([(0.0059, 0), (0.0075, 0), (0.0075, 0.0016), (0.0059, 0.0018)], 32); bmesh.ops.translate(cl_, verts=cl_.verts, vec=(W_ / 2 - 0.018, -0.010, H_ - 0.0002))
  parts.append(mesh_obj(ID + '_shutter_collar', cl_, mat_once('chr', lambda: flat_mat('chrome trim metal', (0.7, 0.7, 0.72), rough=0.18, metal=1.0))))
  sh = node('shutter', (W_ / 2 - 0.018, -0.010, H_ + 0.0012), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.0008, 'half_press': 'focus'})
  mesh_obj(sh.name + '_cap', bm_lathe([(0, 0), (0.0055, 0), (0.0055, 0.003), (0, 0.0035)], 24), chrome_m := mat_once('chr', lambda: flat_mat('chrome trim metal', (0.7, 0.7, 0.72), rough=0.18, metal=1.0)), parent=sh)
  # lens out of the front (-y), centred on the mount
  lz = 0.040; lx = -0.012
  # fixed barrel with a 0.5 mm-clear groove where the zoom ring turns; the ribbed ring is its own part on the zoom node
  lens = bm_lathe([(0.0, 0.0), (0.030, 0.0), (0.032, 0.006), (0.032, 0.012), (0.0305, 0.012), (0.0305, 0.050), (0.033, 0.050), (0.033, 0.060), (0.035, 0.064), (0.036, 0.082), (0.034, 0.086), (0.0, 0.086)], 64)
  lo = mesh_obj(ID + '_lens', to_front(lens, (lx, -D_ / 2, lz)), blk); parts.append(lo)
  glass_ = to_front(bm_lathe([(0, 0.0855), (0.028, 0.0855), (0.028, 0.0858), (0, 0.0862)], 48), (lx, -D_ / 2, lz)); parts.append(mesh_obj(ID + '_frontglass', glass_, mat_once('lensglass', lambda: flat_mat('coated lens glass', (0.01, 0.012, 0.02), rough=0.02, spec=0.5))))
  zr = node('zoom', (lx, -D_ / 2 - 0.03, lz), {'use': 'zoom', 'joint': 'rotate', 'axis': [0, -1, 0], 'range_deg': [0, 75], 'focal_mm': [24, 70]})
  zb = to_front(bm_lathe([(0.0310, 0.0125), (0.0330, 0.0125), (0.0330, 0.0495), (0.0310, 0.0495)], 64, rfun=lambda t, z, r: r * (1 - 0.012 * abs(math.sin(t * 60))) if r > 0.032 else r), (lx, -D_ / 2, lz))
  for v in zb.verts: v.co -= zr.location
  mesh_obj(zr.name + '_ring', zb, blk, parent=zr)
  # rear screen (+y face), lit live view
  sb = bm_loft([rrect_ring(0, 0, 0.075, 0.050, 0.002, 0, 6), rrect_ring(0, 0, 0.075, 0.050, 0.002, 0.0012, 6)])   # front 1.7 mm off the body back
  for v in sb.verts: v.co = Vector((v.co.x - 0.012, D_ / 2 + 0.0005 + v.co.z, v.co.y + 0.036))
  so = mesh_obj(ID + '_screen', sb, screen_mat('camera screen', 'camera_view'), uv=False); map_uv(so, 0.0255, -0.0495, 0.011, 0.061, (0, 2)); parts.append(so)
  parts.append(mesh_obj(ID + '_eyecup', bm_box(0.022, 0.012, 0.016, (-0.005, D_ / 2 + 0.008, H_ + 0.004), bevel=0.004), blk))
  for k, sx in enumerate((-1, 1)): parts.append(mesh_obj(ID + '_lug%d' % k, bm_box(0.004, 0.010, 0.008, (sx * (W_ / 2 + 0.002), 0, H_ - 0.012), bevel=0.0015), chrome_m))
  parts.append(mesh_obj(ID + '_port', bm_box(0.0012, 0.009, 0.0032, (-W_ / 2 - 0.0002, 0.006, 0.030), bevel=0.0012), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  finish_static(parts); info['parts'] += ['body', 'grip', 'dials', 'shutter', 'lens', 'screen']
  empty(ID + '_light_screen', (-0.012, D_ / 2 + 0.01, 0.036), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 1, 'kelvin': 6500, 'emitter': ID + '_screen', 'screen': True, 'aspect': '3:2', 'emit_strength': 1.2})
  use_point('switch', (0.034, 0.004, H_ + 0.009), 'switch', target=ID + '_light_screen', press='power collar')
  use_point('shoot', (W_ / 2 - 0.018, -0.010, H_ + 0.0047), 'shoot', target=ID + '_shutter', lens=ID + '_lens')
  use_point('photo', (lx, -D_ / 2 - 0.0865, lz), 'photo', lenses=1)
  use_point('zoom', (lx, -D_ / 2 - 0.035, lz + 0.035), 'zoom', target=ID + '_zoom')
  use_point('watch', (-0.012, 0.35, 0.05), 'watch', target=ID + '_screen', facing=[0, -1])
  use_point('charge', (-W_ / 2 - 0.0002, 0.006, 0.030), 'charge', port='usb_c', battery_wh=16)
  n = content('lens_cap', 'lens cap', 'tool', ['fit', 'remove'], ROOT, (0.105, -0.05, 0.0), fits_item=ID + '_lens')
  mesh_obj(n.name + '_cap', bm_lathe([(0, 0), (0.0355, 0), (0.0365, 0.006), (0.0355, 0.009), (0, 0.0085)], 48), blk, parent=n)
  sm = mat_once('strap', lambda: flat_mat('woven nylon strap', (0.04, 0.04, 0.045), rough=0.85, spec=0.2))
  c_cable('strap', 'neck strap', [(-W_ / 2 - 0.004, 0, H_ - 0.012), (-W_ / 2 - 0.03, 0.02, 0.004), (-0.11, 0.09, 0.004), (0.0, 0.13, 0.004), (0.11, 0.09, 0.004), (W_ / 2 + 0.03, 0.02, 0.004), (W_ / 2 + 0.004, 0, H_ - 0.012)], 0.004, sm, ['strap_lug'], plugged_into=[ID + '_lug0', ID + '_lug1'])
  wht = plastic('ccharger', (0.03, 0.03, 0.032), 0.5)
  n = content('charger', 'USB-C charger', 'tool', ['plug_in', 'charge'], ROOT, (-0.13, -0.07, 0.0), (0, 0, 0.4), fits=['mains_euro'], port='usb_c', watts=18)
  mesh_obj(n.name + '_body', rrect_slab(0.030, 0.034, 0.026, 0.004, 0.003, (0, 0, 0)), wht, parent=n)
  globals()['KIND'] = 'device'
  era_meta(era='VI', type='camera', mass_kg=0.85, features=['lens', 'viewfinder', 'screen', 'shutter'], sounds=['shutter'], front=[0, -1])
R_['camera'] = camera

def flashlight():
  # rechargeable LED torch (era VI): hard-anodised aluminium, 160 mm. 16 Dec owner redo: diamond-knurled grip sleeve and
  # tail cap band, cooling fins behind the head, a crenellated bezel standing 2.5 mm proud of a recessed clear lens with
  # the smooth reflector and a yellow LED die behind it; no loose charging cable (stray cord) on the table, the wrist
  # lanyard stays tied to the tail. Rubber tail switch, USB-C port under a rubber flap. Lies on its side along x (head +x).
  global KIND; parts = []; zc = 0.0175
  body = alu('torch body', (0.24, 0.24, 0.25), 0.62); rub = plastic('torch rubber', (0.02, 0.02, 0.02), 0.8)   # 16 Dec review: knurl did not read on near-black: dark titanium-grey anodise
  bright = mat_once('torchedge', lambda: flat_mat('machined bare aluminium edge metal', (0.62, 0.62, 0.63), rough=0.25, metal=1.0))
  prof = [(0.0, 0.0), (0.0158, 0.0), (0.0168, 0.003), (0.0168, 0.024), (0.0138, 0.027), (0.0135, 0.03), (0.0135, 0.112), (0.0142, 0.116), (0.0172, 0.126), (0.0172, 0.150), (0.0150, 0.150), (0.0150, 0.1535), (0.0, 0.1535)]
  def to_x(bm):   # lathe around z -> lathe around x at height zc
    for v in bm.verts: v.co = Vector((v.co.z, v.co.y, -v.co.x + zc))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
  parts.append(mesh_obj(ID + '_body', to_x(bm_lathe(prof, 64)), body))
  def knurl(r_in, r_out, x0, x1, n=40, d=0.0008, rows=90):
    pitch = 2 * math.pi * r_out / n
    def rf(t, z, r):
      if r < r_out - 1e-6: return r
      a = n * t / 2 + math.pi * z / pitch; b = n * t / 2 - math.pi * z / pitch
      g = min(abs(math.sin(a)), abs(math.sin(b)))
      return r - d * max(0.0, 1.0 - g / 0.35)
    pr = [(r_in, x0), (r_out - 0.0004, x0)] + [(r_out, x0 + 0.0006 + (x1 - x0 - 0.0012) * i / rows) for i in range(rows + 1)] + [(r_out - 0.0004, x1), (r_in, x1)]
    return to_x(bm_lathe(pr, n * 4, rfun=rf))
  parts.append(mesh_obj(ID + '_knurl', knurl(0.01355, 0.0145, 0.036, 0.104), body))       # grip sleeve over the tube
  parts.append(mesh_obj(ID + '_tailknurl', knurl(0.0169, 0.0177, 0.006, 0.020, n=48, rows=24), body))
  for k in range(3):   # cooling rings between the grip and the head (the port flap needs the head top clear)
    x0 = 0.1062 + k * 0.0026; parts.append(mesh_obj(ID + '_fin%d' % k, to_x(bm_lathe([(0.01355, x0), (0.0151, x0 + 0.0004), (0.0151, x0 + 0.0012), (0.01355, x0 + 0.0016)], 64)), body))
  # crenellated bezel: ring 150..156.5 mm, four shallow notches in its front lip, bright machined front edge
  def cren(t, z, r):
    if z > 0.1555 and r > 0.0158: return r
    return r
  bz = bm_lathe([(0.0150, 0.1500), (0.0174, 0.1500), (0.0176, 0.1540), (0.0176, 0.1585), (0.0168, 0.1600), (0.0156, 0.1600), (0.0150, 0.1580)], 64)
  for v in bz.verts:   # notches: drop the front lip 1.2 mm in four 30-degree arcs
    t = math.atan2(v.co.y, v.co.x) % (math.pi / 2)
    if v.co.z > 0.1595 and abs(t - math.pi / 4) < math.radians(15): v.co.z -= 0.0012
  parts.append(mesh_obj(ID + '_bezel', to_x(bz), body))
  parts.append(mesh_obj(ID + '_bezeledge', to_x(bm_lathe([(0.0156, 0.1601), (0.0168, 0.1601), (0.0168, 0.1604), (0.0156, 0.1604)], 64)), bright))
  refl = flat_mat('torch reflector metal', (0.85, 0.85, 0.86), rough=0.06, metal=1.0)
  parts.append(mesh_obj(ID + '_reflector', to_x(bm_lathe([(0.0030, 0.1365), (0.0146, 0.1550), (0.0001, 0.1550), (0.0001, 0.1365)], 48)), refl))
  parts.append(mesh_obj(ID + '_led', bm_box(0.0006, 0.0034, 0.0034, (0.1371, 0, zc), bevel=0.0003), mat_once('ledp', lambda: flat_mat('led phosphor yellow plastic', (0.78, 0.62, 0.12), rough=0.4, spec=0.5))))
  lens = flat_mat('torch led lens glass', (0.95, 0.96, 0.96), rough=0.02, spec=0.5, transmission=1.0, emit=((1.0, 0.97, 0.92), 0.0))
  parts.append(mesh_obj(ID + '_lens', to_x(bm_lathe([(0.0, 0.1556), (0.01495, 0.1556), (0.01495, 0.1574), (0.0, 0.1574)], 48)), lens))
  parts.append(mesh_obj(ID + '_tailbutton', to_x(bm_lathe([(0.0, -0.0025), (0.0065, -0.0025), (0.0072, 0.0004), (0.0, 0.0004)], 32)), rub))
  parts.append(mesh_obj(ID + '_port', bm_box(0.009, 0.0035, 0.0008, (0.14, 0, zc + 0.0172 - 0.0003), bevel=0.0003), plastic('torch port', (0.01, 0.01, 0.01), 0.6)))
  fl = node('flap', (0.131, 0, zc + 0.0172 + 0.0012), {'use': 'open', 'joint': 'hinge', 'axis': [0, 1, 0], 'closed': 0, 'open_deg': -110})
  mesh_obj(fl.name + '_rubber', bm_box(0.018, 0.009, 0.0012, (0.009, 0, -0.0006), bevel=0.0004), rub, parent=fl)
  finish_static(parts); info['parts'] += ['body', 'knurled grip', 'bezel', 'reflector', 'lens', 'tail switch', 'port flap']
  empty(ID + '_light_beam', (0.165, 0, zc), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 400, 'kelvin': 5700, 'emitter': ID + '_lens', 'emit_strength': 6.0, 'beam_deg': 18, 'dir': [1, 0, 0], 'modes': ['high', 'low', 'strobe']})
  use_point('hold', (0.07, 0, zc), 'hold', grip_axis=[1, 0, 0], grip='power')
  use_point('switch', (-0.0026, 0, zc), 'switch', target=ID + '_light_beam', press='tail click: on, half-press cycles modes')
  use_point('aim', (0.16, 0, zc), 'aim', target=ID + '_lens')
  use_point('charge', (0.14, 0, zc + 0.0172), 'charge', port='usb_c', battery_wh=11, under='rubber flap', cover='flap', port_dir=[0, 0, 1])
  use_point('flap', (0.145, 0, zc + 0.0192), 'open', target='flap')
  # charging cable wound flat in a neat 2.5-turn spiral beside the torch (owner: no stray cord), plugs at both ends
  wht = plastic('torch cable', (0.04, 0.04, 0.042), 0.55); r_ = 0.0017
  # 16 Dec review: the flat spiral read as a loose ring: wind it as a tight stacked hank (4 turns, 11 mm radius) tucked
  # behind the torch's tail, as a cable comes out of the box
  sp = [(-0.035 + 0.011 * math.cos(a), 0.034 + 0.011 * math.sin(a), r_ + 2.05 * r_ * a / (2 * math.pi)) for a in [i * 0.4 for i in range(int(4 * 2 * math.pi / 0.4))]]
  c_cable('cable', 'USB-C charging cable 0.5 m', sp, r_, wht, ['usb_c'], ends=[(0, 0.0082, 0.022, 0.0042, wht), (1, 0.0082, 0.022, 0.0042, wht)])
  n = content('lanyard', 'wrist lanyard', 'part', ['wear', 'hang'], ROOT, (0, 0, 0))
  lp = [Vector((-0.003, 0.0, 0.0015)), Vector((-0.02, 0.012, 0.0015)), Vector((-0.045, 0.016, 0.0015)), Vector((-0.055, 0.0, 0.0015)), Vector((-0.045, -0.016, 0.0015)), Vector((-0.02, -0.012, 0.0015)), Vector((-0.003, 0.0, 0.0015))]   # short wrist loop (was a big floppy ring)
  mesh_obj(n.name + '_cord', bm_tube(smooth_path(lp), 0.0015, 10), plastic('lanyard', (0.05, 0.05, 0.055), 0.8), parent=n)
  KIND = 'device'; era_meta(era='VI', type='flashlight', mass_kg=0.16, stable_margin_m=0.005, battery_wh=11, features=['light', 'modes', 'usb_c'], front=[0, -1], rest='side')
R_['flashlight'] = flashlight

def _flat_hand(n_, Lh, wd, z, mat, tail=0.006):
  o_ = [(-0.0006, -tail), (0.0006, -tail), (0.0006, Lh * 0.6), (wd, Lh * 0.72), (0.0003, Lh), (-0.0003, Lh), (-wd, Lh * 0.72), (-0.0006, Lh * 0.6)]
  mesh_obj(n_.name + '_hand', bm_extrude_outline(o_, z, z + 0.0004), mat, parent=n_)

def pocket_watch():
  # open-face pocket watch (era IV/V): 50 mm gilt-brass case, enamel dial with small seconds, blued spade hands under
  # a domed crystal, pendant + crown (wind and set) and bow; lies face up with its albert chain and T-bar beside it.
  global KIND; parts = []; R = 0.025; zt = 0.0105
  gilt = flat_mat('gilt brass case metal', (0.80, 0.62, 0.32), rough=0.22, metal=1.0); blued = flat_mat('blued steel hands metal', (0.04, 0.05, 0.12), rough=0.25, metal=1.0)
  glass = flat_mat('watch crystal', (0.95, 0.96, 0.96), rough=0.02, spec=0.5, transmission=1.0)
  parts.append(mesh_obj(ID + '_case', bm_lathe([(0.0, 0.0), (0.018, 0.0), (0.0235, 0.0018), (R, 0.0055), (R - 0.0006, 0.0095), (R - 0.0022, zt + 0.0012), (R - 0.0032, zt + 0.0012), (R - 0.0032, zt), (0.0, zt)], 64), gilt))
  dl = mesh_obj(ID + '_dial', bm_lathe([(0.0, zt), (R - 0.0031, zt), (R - 0.0031, zt + 0.0003), (0.0, zt + 0.0003)], 64), face_mat('watch enamel dial', 'watch_dial', rough=0.2, spec=0.45), uv=False)
  map_uv(dl, -(R - 0.0031), R - 0.0031, -(R - 0.0031), R - 0.0031); parts.append(dl)
  parts.append(mesh_obj(ID + '_crystal', bm_lathe([(0.0, zt + 0.0042), (0.012, zt + 0.0036), (R - 0.0031, zt + 0.0016), (R - 0.0031, zt + 0.0024), (0.012, zt + 0.0044), (0.0, zt + 0.005)], 64), glass))
  # pendant on +y (12 o'clock)
  parts.append(mesh_obj(ID + '_pendant', bm_tube([Vector((0, R - 0.001, 0.0058)), Vector((0, R + 0.0055, 0.0058))], 0.0026, 20), gilt))
  for nm, Lh, wd, deg, dz in (('hour', 0.0125, 0.0016, -305, 0.0004), ('minute', 0.0185, 0.0012, -60, 0.0010)):
    n_ = rot_node(nm, (0, 0, zt + 0.0003), 'read' if nm == 'hour' else 'set', [0, 0, 1], drive='clock_' + nm, deg_per_unit=30 if nm == 'hour' else 6)
    _flat_hand(n_, Lh, wd, dz, blued); n_.rotation_euler = (0, 0, math.radians(deg))
  sn = rot_node('seconds', (0, -0.45 * (R - 0.0031), zt + 0.0003), 'read', [0, 0, 1], drive='clock_second', deg_per_unit=6); _flat_hand(sn, 0.0045, 0.0003, 0.0004, blued, tail=0.0012)
  cr = rot_node('crown', (0, R + 0.0058, 0.0058), 'set', [0, 1, 0], range_deg=[0, 360], winds=True)
  crb = bm_lathe([(0.0, 0.0), (0.0034, 0.0), (0.0036, 0.0015), (0.0034, 0.0042), (0.0, 0.0042)], 24)
  for v in crb.verts: v.co = Vector((v.co.x, v.co.z, v.co.y))
  bmesh.ops.recalc_face_normals(crb, faces=crb.faces[:]); mesh_obj(cr.name + '_knurl', crb, gilt, parent=cr)
  # bow: wire loop through the pendant, lying down onto the table
  bp = [Vector((-0.0045, R + 0.0035, 0.0058)), Vector((-0.010, R + 0.010, 0.0035)), Vector((-0.008, R + 0.019, 0.0014)), Vector((0.0, R + 0.022, 0.0012)), Vector((0.008, R + 0.019, 0.0014)), Vector((0.010, R + 0.010, 0.0035)), Vector((0.0045, R + 0.0035, 0.0058))]
  parts.append(mesh_obj(ID + '_bow', bm_tube(smooth_path(bp), 0.0012, 10), gilt))
  finish_static(parts); info['parts'] += ['case', 'dial', 'crystal', 'hands', 'pendant', 'crown', 'bow']
  use_point('hold', (0, 0, 0.006), 'hold', grip_axis=[0, 0, 1], grip='palm', grip_across=[1, 0, 0], grip_max_mm=75)
  use_point('read', (0, -0.05, 0.35), 'read', target=ID + '_dial', facing=[0, 0, -1])
  use_point('wind', (0, R + 0.009, 0.0058), 'set', target='crown', how='turn the crown to wind; pull it out to set the hands')
  # albert chain: oval links along a lazy curve to a T-bar
  n = content('chain', 'albert watch chain with T-bar', 'part', ['wear', 'attach', 'carry'], ROOT, (0, 0, 0))
  cp = smooth_path([Vector((0.0, R + 0.022, 0.0011)), Vector((0.02, 0.07, 0.0011)), Vector((0.06, 0.075, 0.0011)), Vector((0.09, 0.05, 0.0011))], 8)
  L = sum((cp[i + 1] - cp[i]).length for i in range(len(cp) - 1)); nl = int(L / 0.0045); k = 0; acc = 0.0
  for i in range(len(cp) - 1):
    seg = cp[i + 1] - cp[i]; sl = seg.length
    while acc <= sl and k < nl:
      p = cp[i] + seg * (acc / sl); d = seg.normalized(); side = Vector((-d.y, d.x, 0)); up = Vector((0, 0, 1))
      ring_ = [p + d * 0.0026 * math.cos(2 * math.pi * j / 10) + (side if k % 2 else up) * 0.0017 * math.sin(2 * math.pi * j / 10) for j in range(11)]
      if k % 2 == 0: ring_ = [q + up * 0.0006 for q in ring_]
      mesh_obj(n.name + '_link%d' % k, bm_tube(ring_, 0.00055, 6), gilt, parent=n); k += 1; acc += 0.0045
    acc -= sl
  e = cp[-1]; mesh_obj(n.name + '_tbar', bm_tube([e + Vector((-0.012, 0.008, 0.0)), e + Vector((0.012, -0.008, 0.0))], 0.0013, 12), gilt, parent=n)
  KIND = 'device'; era_meta(era='IV', type='watch', mass_kg=0.11, power='mainspring (36 h)', features=['dial', 'small_seconds', 'crown'], sounds=['tick'], front=[0, -1], rest='face_up')
R_['pocket_watch'] = pocket_watch

def pocket_compass():
  # brass pocket compass (era IV/V): 56 mm bowl, printed card on a jewelled pivot (turns freely to north) under glass,
  # hinged brass lid standing open, ring for a cord; with its leather pouch. Lies flat.
  global KIND; parts = []; R = 0.028; H = 0.016
  brass = flat_mat('compass brass metal', (0.58, 0.44, 0.22), rough=0.4, metal=1.0); glass = flat_mat('compass glass', (0.95, 0.96, 0.96), rough=0.02, spec=0.5, transmission=1.0)
  parts.append(mesh_obj(ID + '_bowl', bm_lathe([(0.0, 0.0), (R - 0.003, 0.0), (R, 0.003), (R, H), (R - 0.0016, H + 0.0008), (R - 0.0022, H + 0.0008), (R - 0.0022, 0.003), (0.0, 0.003)], 64), brass))
  parts.append(mesh_obj(ID + '_glass', bm_lathe([(0.0, H - 0.0012), (R - 0.0021, H - 0.0012), (R - 0.0021, H - 0.0002), (0.0, H - 0.0002)], 64), glass))
  parts.append(mesh_obj(ID + '_pivot', bm_lathe([(0.0, 0.003), (0.0012, 0.003), (0.0004, H - 0.0051), (0.0, H - 0.0049)], 12), brass))
  cd = rot_node('card', (0, 0, H - 0.0045), 'read', [0, 0, 1], range_deg=[0, 360], points_to='north', damping=0.6)
  cb = bm_lathe([(0.0, -0.0004), (R - 0.004, -0.0004), (R - 0.004, 0.0), (0.0, 0.0)], 64); co = mesh_obj(cd.name + '_print', cb, face_mat('compass card', 'compass_card', rough=0.5, spec=0.35), parent=cd, uv=False)
  map_uv(co, -(R - 0.004), R - 0.004, -(R - 0.004), R - 0.004)
  parts.append(mesh_obj(ID + '_knuckle', bm_tube([Vector((-0.006, R + 0.0035, H + 0.0011)), Vector((0.006, R + 0.0035, H + 0.0011))], 0.0016, 12), brass))
  parts.append(mesh_obj(ID + '_strap', bm_box(0.010, 0.006, 0.0028, (0, R + 0.0012, H - 0.0006), bevel=0.0008), brass))
  lid = node('lid', (0, R + 0.0035, H + 0.0011), {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed': 0, 'open_deg': -100})
  lb = bm_lathe([(0.0, -0.0002), (R + 0.0008, -0.0002), (R + 0.0008, 0.0008), (R - 0.001, 0.0022), (0.0, 0.0024)], 64)
  bmesh.ops.translate(lb, verts=lb.verts, vec=(0, -(R + 0.0035) - 0.0005, 0.0))
  mesh_obj(lid.name + '_cover', lb, brass, parent=lid); lid.rotation_euler = (math.radians(-100), 0, 0)
  # cord ring at the front
  rg = [Vector((0.0045 * math.cos(2 * math.pi * j / 16), -R - 0.004 + 0.0045 * math.sin(2 * math.pi * j / 16), 0.0012)) for j in range(17)]
  parts.append(mesh_obj(ID + '_ring', bm_tube(rg, 0.0011, 8), brass))
  finish_static(parts); info['parts'] += ['bowl', 'glass', 'card', 'pivot', 'lid', 'ring']
  use_point('hold', (0, 0.006, 0.0015), 'hold', grip_axis=[0, 0, 1], grip='palm', grip_across=[1, 0, 0], grip_max_mm=75)
  use_point('read', (0, -0.05, 0.35), 'read', target='card', facing=[0, 0, -1])
  use_point('open', (0, -R, H + 0.03), 'open', target='lid')
  n = content('pouch', 'leather compass pouch', 'tool', ['carry', 'wear', 'store'], ROOT, (0.075, -0.01, 0.0))
  pb = rrect_slab(0.074, 0.07, 0.014, 0.02, 0.006, (0, 0, 0))
  mesh_obj(n.name + '_leather', pb, mat_once('pouchm', lambda: scan_mat('pouch leather', 'brown_leather', '1k', rough_min=0.5, spec=0.3)), parent=n)
  KIND = 'device'; era_meta(era='IV', type='compass', mass_kg=0.09, features=['card', 'lid', 'needle'], front=[0, -1], rest='flat')
R_['pocket_compass'] = pocket_compass

def _tape_measure_v1():
  # 5 m pocket tape measure (era VI): rounded ABS case 68 x 68 x 36 mm with rubber over-moulding, steel blade 19 mm wide
  # (yellow, printed mm/cm) out of the mouth with its sliding end hook, thumb lock, belt clip; with a carpenter's pencil.
  # Lies on its side (clip up).
  global KIND; parts = []; S = 0.068; T = 0.036
  body = plastic('tape case yellow moulded white_ok', (0.62, 0.50, 0.06), 0.45); rub = plastic('tape rubber', (0.04, 0.04, 0.045), 0.8)
  steel = _metal('tape hook', (0.62, 0.62, 0.63), 0.35)
  parts.append(mesh_obj(ID + '_case', rrect_slab(S, S, T, 0.016, 0.004, (0, 0, 0.0)), body))
  # rubber over-moulding as a belt round the case wall (like most real tapes); the faces stay case colour
  parts.append(mesh_obj(ID + '_grip', rrect_slab(S + 0.003, S + 0.003, T * 0.46, 0.0175, 0.003, (0, 0, T * 0.27)), rub))
  for k_, (sx_, sy_) in enumerate(((0.017, 0.015), (0.017, -0.019))):   # case screws through the over-moulded side, clear of clip and lock
    parts.append(mesh_obj(ID + '_screw%d' % k_, bm_box(0.004, 0.004, 0.0008, (sx_, sy_, T + 0.0012), bevel=0.0012, seg=3), steel))
  parts.append(mesh_obj(ID + '_clip', rrect_slab(0.018, 0.05, 0.0025, 0.004, 0.001, (-0.012, 0.0, T + 0.0011)), steel))
  # blade: flat strip leaving the mouth at the front-bottom (+x side), lying on the table, slightly cupped
  bl = node('blade', (S / 2, 0, 0.0), {'use': 'pull', 'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [0, 0.3], 'length_m': 5.0, 'locked_by': ID + '_lock'})
  BL = 0.11   # 11 cm pulled out: the printed scale is what tells a tape measure (4 cm read as a yellow box)
  bb = bm_box(BL, 0.019, 0.0004, (BL / 2, 0, 0.0012))
  bo = mesh_obj(bl.name + '_strip', bb, face_mat('tape blade yellow lacquer printed', 'tape_scale', rough=0.35, spec=0.4), parent=bl, uv=False); map_uv(bo, 0.0, 0.16, -0.0095, 0.0095)   # 160 mm of scale per image width
  mesh_obj(bl.name + '_hook', bm_box(0.0012, 0.021, 0.008, (BL + 0.0006, 0, 0.004), bevel=0.0003), steel, parent=bl)
  lk = node('lock', (0.0, 0.0, 0.0), {'use': 'lock', 'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [0, 0.004]})   # thumb slide on top: forward 4 mm locks the blade
  mesh_obj(lk.name + '_button', rrect_slab(0.014, 0.008, 0.004, 0.003, 0.001, (S / 2 - 0.02, 0, T + 0.0013)), rub, parent=lk)
  finish_static(parts); info['parts'] += ['case', 'grip', 'clip', 'blade', 'hook', 'lock']
  use_point('hold', (0, 0, T / 2), 'hold', grip_axis=[0, 0, 1], grip='palm', grip_across=[1, 0, 0], grip_max_mm=75)
  use_point('read', (0.02, -0.25, 0.3), 'read', target=ID + '_blade_strip', facing=[0, 0, -1])
  use_point('pull', (S / 2 + BL + 0.0006, 0, 0.004), 'pull_out', target='blade')
  use_point('lock', (S / 2 - 0.02, 0, T + 0.0055), 'lock', target='lock')
  n = content('pencil', "carpenter's pencil, flat", 'tool', ['hold', 'mark', 'sharpen'], ROOT, (0.0, -0.065, 0.0), (0, 0, 0.15))
  mesh_obj(n.name + '_wood', rrect_slab(0.165, 0.012, 0.0065, 0.002, 0.0008, (-0.005, 0, 0)), plastic('pencil red lacquer', (0.26, 0.035, 0.022), 0.4), parent=n)
  # knife-sharpened end: bare cedar taper and the flat graphite lead
  ce = bm_box(0.012, 0.0115, 0.006, (0.0835, 0, 0.0032), bevel=0.0012); mesh_obj(n.name + '_cedar', ce, mat_once('pcedar', lambda: flat_mat('pencil cedar wood', (0.42, 0.27, 0.16), rough=0.7, spec=0.2)), parent=n)
  mesh_obj(n.name + '_lead', bm_box(0.006, 0.0045, 0.0018, (0.0925, 0, 0.0032), bevel=0.0004), mat_once('plead', lambda: flat_mat('graphite pencil core', (0.05, 0.05, 0.055), rough=0.35, spec=0.5)), parent=n)
  KIND = 'tool'; era_meta(era='VI', type='tape_measure', mass_kg=0.32, features=['blade', 'lock', 'clip'], front=[0, -1], rest='side')
def _tape_blade_mat(BL, n=2048, rows=512):
  """TAPE_REAL: one image for the whole blade strip (UVs laid by _tape_real, all inside 0..1, so the weathering bake
  works in place). Rows 0-0.74: the printed face over the BL of blade showing (crop of faces.py tape_scale); rows
  0.80-1.0: the plain lacquered back. Lacquer rubbed through to grey steel on the first 2 cm behind the hook and in
  scattered drag scratches, a grimy film along both edges where fingers pinch it, print slightly worn."""
  im = bpy.data.images.load(face_file('tape_scale')); w0, h0 = im.size; px = np.empty(w0 * h0 * 4, np.float32); im.pixels.foreach_get(px)
  sc_ = px.reshape(h0, w0, 4)[::-1, :, :3]   # top row first
  ncol = max(2, int(w0 * BL / 0.16)); xs = np.linspace(0, ncol - 1, n).astype(int); ys = np.linspace(0, h0 - 1, int(rows * 0.74)).astype(int)
  top = sc_[ys][:, xs]   # face print, x along u
  g = np.random.default_rng(SEED + 53); u = np.linspace(0, 1, n)[None, :]
  lac = np.array((0.80, 0.62, 0.09), np.float32)   # sRGB lacquer yellow as the print has it
  back = np.ones((rows - top.shape[0], n, 3), np.float32) * lac * 0.97
  img = np.concatenate([top, back], 0); H = img.shape[0]; v = np.linspace(0, 1, H)[:, None]
  vf = np.clip(v / 0.74, 0, 1); edge = np.exp(-np.minimum(vf, 1 - vf) / 0.06) * (v < 0.74) + np.exp(-np.minimum(np.abs(v - 0.80), np.abs(1 - v)) / 0.03) * (v >= 0.80)
  sc = np.zeros((H, n), np.float32)   # drag scratches along the blade
  for _ in range(40):
    r0 = g.integers(0, H); x0 = g.integers(0, n); L_ = g.integers(n // 20, n // 4); sc[r0:r0 + 2, x0:x0 + L_] = g.uniform(0.4, 1.0)
  wear = np.clip((u - 0.80) / 0.12, 0, 1) ** 1.5 * (0.55 + 0.45 * _k1_smooth(g, n, 9)[:H, :])   # u = 1 is the hook end
  wear = np.clip(np.maximum(wear, 0.8 * sc), 0, 1)
  steel = np.array((0.52, 0.52, 0.51), np.float32)
  img = img * (1 - wear[..., None]) + steel * wear[..., None]
  grime = np.clip(0.35 * edge + 0.10 * _k1_smooth(g, n, 6)[:H, :], 0, 0.6)
  img = img * (1 - grime[..., None] * np.array((0.55, 0.6, 0.7), np.float32))
  rough = np.clip(0.32 + 0.25 * grime + 0.1 * wear, 0.25, 0.8).astype(np.float32)
  h = -0.6 * sc + 0.15 * _k1_smooth(g, n, 40)[:H, :]
  m = image_mat('tape blade yellow lacquer printed', np.dstack([np.clip(img, 0, 1), np.ones((H, n), np.float32)]).astype(np.float32), rough, spec=0.45, nrm=height_to_normal(h, 1.5).astype(np.float32))
  m['tile'] = 1.0; return m

def _case_abs_mat(name, lin, n=1024, tile=0.06):
  """moulded ABS: fine spark-eroded stipple (the mould's texture), faint flow swirl, finger-polished patches"""
  g = np.random.default_rng(SEED + len(name) + 3); st = g.normal(0, 1, (n, n)).astype(np.float32); st = (st + np.roll(st, 1, 0) + np.roll(st, 1, 1)) / 3
  sw = _k1_smooth(g, n, 6); pol = np.clip(_k1_smooth(g, n, 4) * 1.4 - 0.4, 0, 1)
  col = np.array(lin, np.float32)[None, None, :] * (1 + 0.04 * st[..., None] + 0.05 * sw[..., None]) * (1 - 0.08 * pol[..., None])
  rough = np.clip(0.62 + 0.06 * st - 0.22 * pol, 0.3, 0.85).astype(np.float32)
  m = image_mat(name, np.dstack([_k1_srgb(col), np.ones((n, n), np.float32)]).astype(np.float32), rough, spec=0.4, nrm=height_to_normal(0.5 * st, 1.0).astype(np.float32))
  m['tile'] = tile; return m

def _tape_real():
  # TAPE_REAL (15 Dec, checked-photo re-score): the real target is a rigid cased steel tape, and the old build lost its
  # printed blade to the weathering bake (a flat 0.4 mm box with planar UVs on both faces: the re-layout collapsed it and
  # the bake left it a flat 18 % grey, read black beside the case). Now: a cupped steel blade (19 mm, 0.3 mm, 1.2 mm
  # crown, concave face up, as a tape lies) with its own UV layout, the print on its face, lacquer rubbed through
  # behind the riveted L-hook; a muted safety-yellow ABS case with moulded stipple, a round rubber face pad over the
  # spring hub, a rubber bumper over the mouth, spring-steel belt clip, thumb lock; a plain cedar carpenter's pencil.
  global KIND; parts = []; S = 0.068; T = 0.036
  body = mat_once('tape_case_abs', lambda: _case_abs_mat('tape case abs plastic', (0.40, 0.25, 0.012)))
  rub = mat_once('tape_rub', lambda: _case_abs_mat('tape rubber overmould', (0.028, 0.028, 0.030), tile=0.04))
  steel = _metal('tape hook', (0.58, 0.58, 0.58), 0.32)
  parts.append(mesh_obj(ID + '_case', rrect_slab(S, S, T, 0.019, 0.005, (0, 0, 0.0)), body))
  pad = bm_lathe([(0, 0), (0.0235, 0), (0.0245, 0.0006), (0.0240, 0.0016), (0.0, 0.0016)], 48)   # round over-moulded face pad
  bmesh.ops.translate(pad, verts=pad.verts, vec=(-0.002, -0.001, T)); parts.append(mesh_obj(ID + '_grip', pad, rub))
  hub = bm_lathe([(0, 0), (0.0055, 0), (0.0055, 0.0005), (0.0035, 0.0011), (0, 0.0012)], 24); bmesh.ops.translate(hub, verts=hub.verts, vec=(-0.002, -0.001, T + 0.0016))
  parts.append(mesh_obj(ID + '_hub', hub, steel))
  parts.append(mesh_obj(ID + '_mouthguard', bm_box(0.004, 0.034, 0.012, (S / 2 + 0.002, 0, 0.0115), bevel=0.0013, seg=3), rub))   # mouth guard above the blade slot (not '_bumper': the planted-fault case tape_mouth_blocked adds a part by that name, and a clash renamed it out of the check)
  for k_, (sx_, sy_) in enumerate(((0.026, -0.026), (-0.012, -0.028))):   # clear of the lock's 4 mm slide
    parts.append(mesh_obj(ID + '_screw%d' % k_, bm_box(0.004, 0.004, 0.0008, (sx_, sy_, T + 0.0004), bevel=0.0012, seg=3), steel))
  parts.append(mesh_obj(ID + '_clip', rrect_slab(0.016, 0.046, 0.0022, 0.004, 0.0009, (-0.026, 0.0, T + 0.0003)), steel))
  bl = node('blade', (S / 2, 0, 0.0), {'use': 'pull', 'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [0, 0.3], 'length_m': 5.0, 'locked_by': ID + '_lock'})
  BL = 0.12; W2 = 0.0095; cup = 0.0012; tb = 0.0003; nx, ny = 48, 12
  def zc(y): return 0.0003 + cup * (y / W2) ** 2   # concave face up: the edges stand 1.2 mm off the table, the middle lies on it
  bb = bmesh.new(); uvl = bb.loops.layers.uv.verify(); top = []; bot = []
  for i in range(nx + 1):
    x = BL * i / nx; top.append([bb.verts.new((x, -W2 + 2 * W2 * j / ny, zc(-W2 + 2 * W2 * j / ny) + tb)) for j in range(ny + 1)])
    bot.append([bb.verts.new((x, -W2 + 2 * W2 * j / ny, zc(-W2 + 2 * W2 * j / ny))) for j in range(ny + 1)])
  def quad(vs, uvs):
    f = bb.faces.new(vs)
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
  for i in range(nx):
    u0, u1 = i / nx, (i + 1) / nx
    for j in range(ny):
      v0, v1 = 0.74 * j / ny, 0.74 * (j + 1) / ny
      quad((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)))
      b0, b1 = 0.82 + 0.16 * j / ny, 0.82 + 0.16 * (j + 1) / ny
      quad((bot[i][j], bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j]), ((u0, b0), (u0, b1), (u1, b1), (u1, b0)))
    quad((top[i][0], bot[i][0], bot[i + 1][0], top[i + 1][0]), ((u0, 0.76), (u0, 0.77), (u1, 0.77), (u1, 0.76)))
    quad((top[i][ny], top[i + 1][ny], bot[i + 1][ny], bot[i][ny]), ((u0, 0.78), (u1, 0.78), (u1, 0.79), (u0, 0.79)))
  for i, (uu, rev) in ((0, (0.0, True)), (nx, (1.0, False))):
    for j in range(ny):
      vs = (top[i][j], top[i][j + 1], bot[i][j + 1], bot[i][j]); vs = vs[::-1] if rev else vs
      quad(vs, ((min(uu, 0.999), 0.80), (min(uu, 0.999), 0.805), (max(uu, 0.001), 0.805), (max(uu, 0.001), 0.80)))
  bmesh.ops.recalc_face_normals(bb, faces=bb.faces[:])
  mesh_obj(bl.name + '_strip', bb, mat_once('tape_blade', lambda: _tape_blade_mat(BL)), parent=bl, uv=False)
  hk = bm_box(0.0009, 0.021, 0.0075, (BL + 0.00045, 0, 0.0040), bevel=0.0003)   # L-hook: turned-up end ...
  mesh_obj(bl.name + '_hook', hk, steel, parent=bl)
  tab = bmesh.new(); tv = []   # ... and its tab, following the blade's crown, riveted on the face
  for i in range(7):
    x = BL - 0.013 + 0.013 * i / 6; tv.append([tab.verts.new((x, y, zc(y) + tb + dz)) for y in np.linspace(-0.0065, 0.0065, 7) for dz in (0.00002,)])
  tv2 = [[tab.verts.new((v.co.x, v.co.y, v.co.z + 0.0005)) for v in row] for row in tv]
  for i in range(6):
    for j in range(6):
      tab.faces.new((tv2[i][j], tv2[i + 1][j], tv2[i + 1][j + 1], tv2[i][j + 1])); tab.faces.new((tv[i][j], tv[i][j + 1], tv[i + 1][j + 1], tv[i + 1][j]))
  for i in range(6): tab.faces.new((tv[i][0], tv[i + 1][0], tv2[i + 1][0], tv2[i][0])); tab.faces.new((tv[i][6], tv2[i][6], tv2[i + 1][6], tv[i + 1][6]))
  for j in range(6): tab.faces.new((tv[0][j], tv2[0][j], tv2[0][j + 1], tv[0][j + 1])); tab.faces.new((tv[6][j], tv[6][j + 1], tv2[6][j + 1], tv2[6][j]))
  bmesh.ops.recalc_face_normals(tab, faces=tab.faces[:]); mesh_obj(bl.name + '_tab', tab, steel, parent=bl)
  for k_, y_ in enumerate((-0.0035, 0.0035)):
    rv = bm_lathe([(0, 0), (0.0013, 0), (0.0011, 0.0004), (0, 0.0005)], 12); bmesh.ops.translate(rv, verts=rv.verts, vec=(BL - 0.0065, y_, zc(y_) + tb + 0.00052))
    mesh_obj(bl.name + '_rivet%d' % k_, rv, steel, parent=bl)
  lk = node('lock', (0.0, 0.0, 0.0), {'use': 'lock', 'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [0, 0.004]})
  mesh_obj(lk.name + '_button', rrect_slab(0.014, 0.008, 0.004, 0.003, 0.001, (S / 2 - 0.009, 0.019, T + 0.0003)), rub, parent=lk)
  finish_static(parts); info['parts'] += ['case', 'face pad', 'hub', 'mouth guard', 'clip', 'blade', 'hook', 'lock']
  use_point('hold', (0, 0, T / 2), 'hold', grip_axis=[0, 0, 1], grip='palm', grip_across=[1, 0, 0], grip_max_mm=75)
  use_point('read', (0.02, -0.25, 0.3), 'read', target=ID + '_blade_strip', facing=[0, 0, -1])
  use_point('pull', (S / 2 + BL + 0.0009, 0, 0.004), 'pull_out', target='blade')
  use_point('lock', (S / 2 - 0.009, 0.019, T + 0.0045), 'lock', target='lock')
  n = content('pencil', "carpenter's pencil, flat", 'tool', ['hold', 'mark', 'sharpen'], ROOT, (0.0, -0.065, 0.0), (0, 0, 0.15))
  mesh_obj(n.name + '_wood', rrect_slab(0.165, 0.012, 0.0065, 0.002, 0.0008, (-0.005, 0, 0)), mat_once('pcedarv', lambda: flat_mat('pencil cedar varnished wood', (0.36, 0.22, 0.12), rough=0.38, spec=0.5)), parent=n)   # plain cedar: a red pencil pulled the saw shot off its photos (14 Dec)
  ce = bm_box(0.012, 0.0115, 0.006, (0.0835, 0, 0.0032), bevel=0.0012); mesh_obj(n.name + '_cedar', ce, mat_once('pcedar', lambda: flat_mat('pencil cedar wood', (0.42, 0.27, 0.16), rough=0.7, spec=0.2)), parent=n)
  mesh_obj(n.name + '_lead', bm_box(0.006, 0.0045, 0.0018, (0.0925, 0, 0.0032), bevel=0.0004), mat_once('plead', lambda: flat_mat('graphite pencil core', (0.05, 0.05, 0.055), rough=0.35, spec=0.5)), parent=n)
  KIND = 'tool'; era_meta(era='VI', type='tape_measure', mass_kg=0.32, features=['blade', 'lock', 'clip'], front=[0, -1], rest='side')

def tape_measure():
  # TAPE_REAL=0 builds the earlier tape exactly
  return _tape_real() if os.environ.get('TAPE_REAL', '0') != '0' else _tape_measure_v1()
R_['tape_measure'] = tape_measure

# ---------------------------------------------------------------- era VI: cordless drill-driver with battery, charger, bits
def cordless_drill():
  # 18 V class cordless drill-driver: motor housing along +x over a pistol grip, slide-on battery pack it stands on,
  # 13 mm keyless chuck (turn the sleeve by hand to open/close the jaws), variable-speed trigger that also lights the
  # LED work light in the foot. Comes with its charger and a case of drill bits. Original two-tone design, no marks.
  global KIND; parts = []; Z = Vector((0, 0, 1))
  shell = plastic('drill shell', (0.07, 0.15, 0.19), 0.5); dark = plastic('drill grip overmould', (0.035, 0.035, 0.038), 0.75)
  # battery pack (slides off toward the front along +x)
  bt = node('battery', (0, 0, 0), {'use': 'pull_out', 'joint': 'slide', 'axis': [1, 0, 0], 'range_m': [0, 0.07], 'volts': 18, 'wh': 36})
  mesh_obj(bt.name + '_pack', rrect_slab(0.085, 0.078, 0.052, 0.010, 0.004, (0.005, 0, 0.0)), dark, parent=bt)
  mesh_obj(bt.name + '_band', rrect_slab(0.0855, 0.0785, 0.010, 0.010, 0.0, (0.005, 0, 0.030)), shell, parent=bt)
  # foot: the handle's base, sits 0.5 mm above the pack; LED in its front
  parts.append(mesh_obj(ID + '_foot', rrect_slab(0.092, 0.072, 0.014, 0.012, 0.004, (0.002, 0, 0.0525)), shell))
  led = flat_mat('drill led lens', (0.92, 0.92, 0.90), rough=0.05, spec=0.5, emit=((1.0, 0.97, 0.92), 0.0))
  ld = bm_lathe([(0, 0), (0.004, 0), (0.004, 0.003), (0, 0.003)], 20)
  for v in ld.verts: v.co = Vector((0.046 + v.co.z, v.co.y, 0.0595 + v.co.x))
  parts.append(mesh_obj(ID + '_led', ld, led))
  # pistol grip: oval section, leaning back 14 deg, overmoulded
  rows = []; g0, g1 = Vector((-0.002, 0, 0.064)), Vector((0.022, 0, 0.170))
  for j in range(21):
    t = j / 20; c = g0 + (g1 - g0) * t; a_ = 0.019 * (1 + 0.06 * math.sin(math.pi * t)); b_ = 0.0165 * (1 + 0.05 * math.sin(math.pi * t))
    rows.append(sec_ring(c, Vector((1, 0, 0)), Vector((0, 1, 0)), a_, b_, 2.2, 22))
  parts.append(mesh_obj(ID + '_grip', bm_loft(rows), dark))
  # motor housing along x, gearbox nose toward the chuck
  hr = []
  for j in range(25):
    t = j / 24; x = -0.070 + 0.160 * t; r_ = (0.026 - 0.003 * t) * (1 - 0.35 * max(0.0, (0.08 - t) / 0.08)) * (1 + 0.04 * math.exp(-((t - 0.45) / 0.08) ** 2))
    hr.append(sec_ring(Vector((x, 0, 0.192)), Vector((0, 1, 0)), Z, r_, r_ * 1.12, 2.2, 28))
  parts.append(mesh_obj(ID + '_housing', bm_loft(hr), shell))
  for k in range(5):   # cooling slots on the motor end
    parts.append(mesh_obj(ID + '_vent%d' % k, bm_box(0.022, 0.0016, 0.004, (-0.040, 0, 0.180 + k * 0.006), bevel=0.0006), dark))
  finish_static(parts); info['parts'] += ['housing', 'grip', 'foot', 'battery', 'chuck', 'trigger', 'work light']
  # chuck: its own turning part, 2 mm clear of the nose
  # torque collar: ribbed ring between the gearbox nose and the chuck (fixed here; its 1-20 settings are on the ring)
  tc = bm_lathe([(0.0, 0.0), (0.0235, 0.0), (0.0245, 0.003), (0.0245, 0.013), (0.021, 0.016), (0.0, 0.016)], 48, rfun=lambda t, z, r: r * (1 - 0.04 * (abs(math.sin(t * 24)) ** 4)) if r > 0.024 else r)
  for v in tc.verts: v.co = Vector((0.089 + v.co.z, v.co.y, 0.192 + v.co.x))
  parts.append(mesh_obj(ID + '_collar', tc, dark))
  ck = node('chuck', (0.107, 0, 0.192), {'use': 'turn', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 720], 'opens_mm': [0, 13]})
  cb = bm_lathe([(0.0, 0.0), (0.0165, 0.0), (0.018, 0.003), (0.018, 0.036), (0.0165, 0.041), (0.0125, 0.050), (0.0085, 0.054), (0.0, 0.054)], 40, rfun=lambda t, z, r: r * (1 - 0.05 * (abs(math.sin(t * 20)) ** 3)) if 0.006 < z < 0.034 and r > 0.0175 else r)
  for v in cb.verts: v.co = Vector((v.co.z, v.co.y, v.co.x))   # lathe axis z -> x, local to the chuck node
  mesh_obj(ck.name + '_sleeve', cb, dark, parent=ck)
  jw_ = mat_once('chjaw', lambda: flat_mat('chuck jaw steel metal', (0.6, 0.6, 0.62), rough=0.3, metal=1.0))
  for k in range(3):   # jaw tips just showing at the nose
    a = 2 * math.pi * k / 3; jb = bm_box(0.008, 0.003, 0.003, (0.0565, 0.0045 * math.cos(a), 0.0045 * math.sin(a)), bevel=0.0007)
    mesh_obj(ck.name + '_jaw%d' % k, jb, jw_, parent=ck)
  # trigger: slides 1.8 mm into its 2 mm gap in front of the grip
  tg = node('trigger', (0.041, 0, 0.150), {'use': 'press', 'joint': 'slide', 'axis': [-1, 0, 0], 'travel_m': 0.0018, 'variable_speed': True})
  mesh_obj(tg.name + '_finger', rrect_slab(0.011, 0.011, 0.024, 0.004, 0.0015, (0.0, 0, -0.012)), shell, parent=tg)
  empty(ID + '_light_work', (0.05, 0, 0.0595), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 60, 'kelvin': 5000, 'emitter': ID + '_led', 'emit_strength': 4.0, 'beam_deg': 60, 'dir': [1, 0, 0.3]})
  use_point('hold', (0.010, 0, 0.115), 'hold', grip_axis=list((g1 - g0).normalized()), grip='power', grip_across=[1, 0, 0])
  use_point('switch', (0.047, 0, 0.150), 'switch', target=ID + '_light_work', press='trigger: motor and work light')
  use_point('chuck', (0.130, 0, 0.210), 'turn', target='chuck')
  use_point('battery', (0.050, 0, 0.026), 'pull_out', target='battery')
  # charger: a low cradle the pack slides onto, with its mains lead
  n = content('charger', 'battery charger', 'tool', ['plug_in', 'charge'], ROOT, (0.0, -0.17, 0.0), (0, 0, 0.0), fits=['mains_euro'], port='drill_pack', watts=65)
  mesh_obj(n.name + '_body', rrect_slab(0.12, 0.10, 0.045, 0.014, 0.005, (0, 0, 0)), dark, parent=n)
  mesh_obj(n.name + '_rail', rrect_slab(0.08, 0.06, 0.006, 0.006, 0.002, (0, 0, 0.045)), shell, parent=n)
  ch_ = mat_once('chled', lambda: flat_mat('charger lamp', (0.2, 0.8, 0.3), rough=0.3, emit=((0.2, 0.8, 0.3), 1.5)))
  mesh_obj(n.name + '_lamp', bm_box(0.008, 0.002, 0.004, (0.03, -0.0505, 0.032), bevel=0.0005), ch_, parent=n)
  # bit case: hinged box of twist bits and driver bits
  n2 = content('bits', 'case of drill and driver bits', 'tool', ['open', 'fit'], ROOT, (0.20, -0.06, 0.0), (0, 0, 0.3), fits_item=ID + '_chuck')
  mesh_obj(n2.name + '_case', rrect_slab(0.13, 0.06, 0.022, 0.008, 0.003, (0, 0, 0)), shell, parent=n2)
  steel_ = mat_once('bitsteel', lambda: flat_mat('drill bit steel metal', (0.55, 0.55, 0.57), rough=0.3, metal=1.0))
  for k in range(6):
    b_ = bm_lathe([(0, 0), (0.0015 + 0.0004 * k, 0), (0.0015 + 0.0004 * k, 0.05 + 0.006 * k), (0, 0.052 + 0.006 * k)], 10)
    for v in b_.verts: v.co = Vector((v.co.z - 0.05, v.co.y, v.co.x + 0.0245))
    o_ = mesh_obj(n2.name + '_bit%d' % k, b_, steel_, parent=n2); o_.location = (0, -0.022 + 0.009 * k, 0)
  KIND = 'tool'; era_meta(era='VI', type='drill', mass_kg=1.6, power_w=400, features=['trigger', 'chuck', 'work_light', 'battery'], sounds=['motor_whine', 'chuck_ratchet'], front=[1, 0], rest='upright')
R_['cordless_drill'] = cordless_drill

# ---------------------------------------------------------------- era IV: pinwheel reckoner (mechanical calculator)
def pinwheel_reckoner():
  # desk pinwheel calculating machine (era IV, clockwork age): japanned iron case 220 x 130 x 95 mm on four feet; nine
  # setting levers rise through curved slots in the top and swing forward 0-9 (3.3 deg per digit) to set a number into
  # the pinwheels inside; a crank on the right turns the pinwheel shaft once per add (forward) or subtract (back); a
  # 12-wheel result register reads through windows along the front; a sliding carriage shifts the register for
  # long multiplication. Original design, no maker's plate.
  global KIND; parts = []; zA = 0.056; X0, X1 = -0.11, 0.11; Y0 = 0.065; Zt = 0.097
  jap = mat_once('japan', lambda: flat_mat('black japanned iron lacquer', (0.025, 0.022, 0.02), rough=0.3, spec=0.5))
  brass = mat_once('rbrass', lambda: flat_mat('reckoner brass metal', (0.62, 0.48, 0.24), rough=0.3, metal=1.0))
  steel_ = mat_once('rsteel', lambda: flat_mat('reckoner bright steel metal', (0.62, 0.62, 0.64), rough=0.25, metal=1.0))
  for sx in (-1, 1):
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_foot%d%d' % (sx + 1, sy + 1), bm_lathe([(0, 0), (0.008, 0), (0.0095, 0.004), (0.008, 0.0125), (0, 0.0125)], 20), brass)); parts[-1].location = (sx * 0.095, sy * 0.052, 0)
  body = mesh_obj(ID + '_case', rrect_slab(X1 - X0, 2 * Y0, Zt - 0.012, 0.010, 0.008, (0, 0, 0.012)), jap)
  # nine curved slots, one per lever: a 4 mm sector from -9 to +40 deg about the pinwheel shaft
  lx = [-0.072 + 0.018 * k for k in range(9)]; cuts = []
  for x in lx:
    poly = [(0.0, 0.0)] + [(0.075 * -math.sin(math.radians(a)), 0.075 * math.cos(math.radians(a))) for a in range(-9, 41, 7)]   # -9 .. 40 deg (no repeated end point: triangle_fill drops a degenerate outline)
    c_ = bm_extrude_outline(poly, x - 0.002, x + 0.002)
    for v in c_.verts: v.co = Vector((v.co.z, v.co.x, zA + v.co.y))
    bmesh.ops.recalc_face_normals(c_, faces=c_.faces[:]); cuts.append(c_)
  # FAST solver: the exact one left these fan-shaped sectors uncut (only scored the top face, 12 Dec); check with a ray
  for k_, c_ in enumerate(cuts):
    me_ = bpy.data.meshes.new('rkcut'); c_.to_mesh(me_); c_.free(); co_ = bpy.data.objects.new('rkcut', me_); sc.collection.objects.link(co_)
    m_ = body.modifiers.new('rk%d' % k_, 'BOOLEAN'); m_.object = co_; m_.operation = 'DIFFERENCE'; m_.solver = 'FAST'
    _k1_evaluated(body); bpy.data.objects.remove(co_)
  parts.append(body)
  # result register window strip along the front, and a brass scale of digits 0-9 beside each slot
  reg = bm_box(0.19, 0.0012, 0.022, (0.0, -Y0 - 0.0002, 0.040))
  ro = mesh_obj(ID + '_register', reg, face_mat('result register', 'reckoner_register', rough=0.35, spec=0.4), uv=False); map_uv(ro, -0.095, 0.095, 0.029, 0.051, (0, 2)); parts.append(ro)
  for x in lx: parts.append(mesh_obj(ID + '_scale%d' % int((x + 0.1) * 1000), bm_box(0.004, 0.024, 0.0006, (x + 0.0055, -0.020, Zt + 0.0002), bevel=0.0002), brass))
  finish_static(parts); info['parts'] += ['case', 'setting levers', 'crank', 'pinwheels', 'result register', 'carriage']
  # setting levers: thin steel plates on the shaft, knob above the top; each its own turning part
  for k, x in enumerate(lx):
    lv = node('lever%d' % k, (x, 0, zA), {'use': 'set', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 30], 'steps': 10, 'digit': 8 - k})
    mesh_obj(lv.name + '_arm', bm_box(0.0018, 0.003, 0.040, (0, 0, 0.034)), steel_, parent=lv)
    mesh_obj(lv.name + '_knob', _k1_cyl((-0.003, 0, 0.058), (0.003, 0, 0.058), 0.0038, 16), jap, parent=lv)
  # crank on the right end: arm and wooden handle, turning about the shaft
  cr = node('crank', (X1 + 0.004, 0, zA), {'use': 'turn', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 360], 'per_turn': 'add one setting'})
  mesh_obj(cr.name + '_hub', _k1_cyl((0, 0, 0), (0.008, 0, 0), 0.009, 24), steel_, parent=cr)
  mesh_obj(cr.name + '_arm', bm_box(0.005, 0.010, 0.050, (0.0065, 0, 0.022), bevel=0.0015), steel_, parent=cr)
  mesh_obj(cr.name + '_handle', _k1_cyl((0.009, 0, 0.044), (0.036, 0, 0.044), 0.0065, 20), mat_once('rwood', lambda: flat_mat('turned boxwood handle', (0.30, 0.19, 0.09), rough=0.45, spec=0.4)), parent=cr)
  # carriage shift knob on the left end (slides the register one place per notch)
  ca = node('carriage', (X0 - 0.002, -0.045, 0.040), {'use': 'shift', 'joint': 'slide', 'axis': [-1, 0, 0], 'range_m': [0, 0.008], 'places': 8})
  mesh_obj(ca.name + '_knob', _k1_cyl((0, 0, 0), (-0.012, 0, 0), 0.007, 20), brass, parent=ca)
  for k, x in enumerate(lx): use_point('set%d' % k, (x, -0.012, Zt + 0.012), 'set', target='lever%d' % k)
  use_point('crank', (X1 + 0.03, 0, zA + 0.044), 'turn', target='crank')
  use_point('shift', (X0 - 0.012, -0.045, 0.040), 'shift', target='carriage')
  use_point('read', (0.0, -0.45, 0.25), 'read', target=ID + '_register', facing=[0, 1])
  # a pad of ruled paper and a pencil for writing down each result
  n = content('pad', 'pad of ruled reckoning paper', 'part', ['write', 'tear_off'], ROOT, (0.235, -0.03, 0.0), (0, 0, 0.12))
  mesh_obj(n.name + '_paper', bm_box(0.10, 0.15, 0.008, (0, 0, 0.004), bevel=0.001), mat_once('rpad', lambda: flat_mat('ruled paper pad', (0.62, 0.60, 0.54), rough=0.85, spec=0.2)), parent=n)
  n2 = content('pencil', 'cedar pencil', 'tool', ['hold', 'write'], ROOT, (0.235, 0.09, 0.0), (0, 0, 0.05))
  mesh_obj(n2.name + '_body', _k1_cyl((-0.085, 0, 0.0038), (0.075, 0, 0.0038), 0.0038, 6), mat_once('rpen', lambda: flat_mat('pencil paint', (0.12, 0.20, 0.10), rough=0.5, spec=0.35)), parent=n2)
  mesh_obj(n2.name + '_tip', bm_lathe([(0, 0), (0.0038, 0), (0.0007, 0.016), (0, 0.017)], 12), mat_once('rpent', lambda: flat_mat('sharpened cedar', (0.30, 0.20, 0.12), rough=0.7, spec=0.25)), parent=n2)
  for v in n2.children[-1].data.vertices: v.co = Vector((0.075 + v.co.z, v.co.y, 0.0038 + v.co.x))
  KIND = 'household'; era_meta(era='IV', type='calculator', mass_kg=4.2, features=['setting_levers', 'crank', 'result_register', 'carriage'], sounds=['crank_click', 'bell_on_overflow'], front=[0, -1], rest='flat')
R_['pinwheel_reckoner'] = pinwheel_reckoner

# ======================================================================== lamp bulb in its carton
def light_bulb():
  # era V clear 60 W lamp, bayonet cap (B22): blown glass envelope 60 mm across, 112 mm tall overall; inside, the glass
  # stem, two lead-in wires and the coiled tungsten filament on its support; brass cap 22 mm with two side pins and two
  # solder contacts on a black glass base. Stands cap-down in its printed card carton (70 x 70 x 120 mm, open top),
  # ready to lift out. The filament is the emitter the game lights when it is fitted and switched on.
  global KIND; parts = []; Z = Vector((0, 0, 1)); Wc = 0.070; Hc = 0.120; t = 0.0008; fl = 0.0015
  # carton: one hollow cup (outer walls, rim, inner walls, floor) lofted from rounded-square rings
  rings = [rrect_ring(0, 0, Wc, Wc, 0.002, 0.0, 6), rrect_ring(0, 0, Wc, Wc, 0.002, Hc, 6), rrect_ring(0, 0, Wc - 2 * t, Wc - 2 * t, 0.0015, Hc, 6), rrect_ring(0, 0, Wc - 2 * t, Wc - 2 * t, 0.0015, fl, 6)]
  cb = bm_loft(rings); co = mesh_obj(ID + '_carton', cb, face_mat('printed lamp carton card', 'bulb_carton', rough=0.75, spec=0.25), smooth=False, uv=False)
  me = co.data; uvl = me.uv_layers.active or me.uv_layers.new()
  for p_ in me.polygons:   # each side shows the printed panel; rim/inside get the plain card at the panel's middle
    n_ = p_.normal; c_ = p_.center
    inside = abs(n_.z) > 0.5 or (n_.x * c_.x < 0 if abs(n_.x) > abs(n_.y) else n_.y * c_.y < 0)   # faces looking toward the middle = inner walls
    for li in p_.loop_indices:
      v_ = me.vertices[me.loops[li].vertex_index].co
      if inside:   # plain cream strip left of the drawing (u 0.01-0.07, v 0.45-0.85): one point UV was a zero-area smear (glb_audit uvstretch)
        a_ = (v_.x if abs(n_.y) >= abs(n_.x) else v_.y) if abs(n_.z) <= 0.5 else v_.x; b_ = v_.z / Hc if abs(n_.z) <= 0.5 else (v_.y + Wc / 2) / Wc
        uvl.data[li].uv = (0.01 + 0.06 * (a_ + Wc / 2) / Wc, 0.45 + 0.4 * b_)
      elif abs(n_.x) > abs(n_.y): uvl.data[li].uv = ((v_.y * math.copysign(1, n_.x) + Wc / 2) / Wc, v_.z / Hc)
      else: uvl.data[li].uv = ((-v_.x * math.copysign(1, n_.y) + Wc / 2) / Wc, v_.z / Hc)
  parts.append(co)
  # the bulb: a sliding node (lift it out of the carton)
  b = node('lamp', (0, 0, fl), {'use': 'pull_out', 'joint': 'slide', 'axis': [0, 0, 1], 'range_m': [0, 0.135], 'watts': 60, 'volts': 230, 'cap': 'B22'})
  brass = flat_mat('lamp cap brass metal', (0.62, 0.48, 0.24), rough=0.35, metal=1.0)
  glass = flat_mat('clear lamp glass', (0.96, 0.96, 0.95), rough=0.03, spec=0.5, transmission=1.0)
  # black glass base with two solder contacts
  mesh_obj(b.name + '_base', bm_lathe([(0, 0.0004), (0.0060, 0.0004), (0.0085, 0.0030), (0.0103, 0.0042), (0, 0.0042)], 24), flat_mat('lamp base black glass', (0.03, 0.03, 0.03), rough=0.25, spec=0.5), parent=b)
  for sx in (-1, 1):
    mesh_obj(b.name + '_contact%d' % (sx + 1), _el_dot(sx * 0.0035), flat_mat('solder tin metal', (0.62, 0.62, 0.60), rough=0.4, metal=1.0), parent=b)
  # brass cap shell (hollow, 0.3 mm) crimped onto the glass neck; two bayonet pins
  capp = [(0.0103, 0.0040), (0.0110, 0.0046), (0.0110, 0.0270), (0.0104, 0.0285), (0.0101, 0.0285), (0.0107, 0.0270), (0.0107, 0.0046), (0.0100, 0.0042)]
  mesh_obj(b.name + '_cap', _el_ring(capp, 32), brass, parent=b)
  for sx in (-1, 1):
    mesh_obj(b.name + '_pin%d' % (sx + 1), _k1_rod([Vector((sx * 0.0106, 0, 0.0120)), Vector((sx * 0.0134, 0, 0.0120))], [0.0012, 0.0012], 10), brass, parent=b)
  # glass envelope: a 0.6 mm shell from the neck (inside the cap) up round the bulb
  outer = [(0.0099, 0.0060), (0.0099, 0.0300), (0.0130, 0.0420), (0.0230, 0.0560), (0.0290, 0.0720), (0.0300, 0.0820), (0.0280, 0.0950), (0.0220, 0.1040), (0.0120, 0.1090), (0.0001, 0.1100)]
  inner = [(max(0.0001, r - 0.0006), z + (0.0006 if r < 0.0005 else 0.0)) for r, z in outer][::-1]
  inner[0] = (0.0001, 0.1094)
  mesh_obj(b.name + '_glass', _el_ring(outer + inner, 40), glass, parent=b)
  # stem (glass flare), lead-in wires, filament coil between them
  mesh_obj(b.name + '_stem', bm_lathe([(0, 0.0150), (0.0080, 0.0150), (0.0060, 0.0260), (0.0030, 0.0420), (0.0025, 0.0560), (0, 0.0590)], 20), glass, parent=b)
  wire = flat_mat('lead-in nickel wire metal', (0.55, 0.53, 0.50), rough=0.35, metal=1.0)
  for sx in (-1, 1):
    mesh_obj(b.name + '_lead%d' % (sx + 1), _k1_rod([Vector((sx * 0.0012, 0, 0.0450)), Vector((sx * 0.0040, 0, 0.0600)), Vector((sx * 0.0085, 0, 0.0780))], [0.00035] * 3, 8), wire, parent=b)
  mesh_obj(b.name + '_support', _k1_rod([Vector((0, 0, 0.0580)), Vector((0, 0, 0.0800))], [0.00025, 0.00025], 6), wire, parent=b)
  hel = [Vector((-0.0085 + 0.017 * k / 160, 0.0009 * math.cos(k * 0.75), 0.0780 + 0.0009 * math.sin(k * 0.75) + 0.0010 * math.sin(math.pi * k / 160))) for k in range(161)]
  mesh_obj(b.name + '_filament', _k1_rod(hel, [0.00012] * len(hel), 6), flat_mat('tungsten filament metal', (0.30, 0.29, 0.28), rough=0.4, metal=1.0, emit=((1.0, 0.62, 0.28), 0.0)), parent=b)
  finish_static(parts); info['parts'] += ['printed carton', 'glass envelope', 'stem', 'lead-in wires', 'filament', 'brass bayonet cap', 'pins', 'contacts']
  use_point('hold', (Wc / 2 - 0.004, 0, Hc / 2), 'hold', grip_axis=[0, 0, 1], grip='palm', grip_across=[1, 0, 0], grip_max_mm=75)
  use_point('lift_out', (0, 0, Hc - 0.004), 'pull_out', target='lamp')   # not 'bulb': node lookup by suffix matched the root light_bulb
  use_point('light', (0, 0, fl + 0.078), 'switch', target=ID + '_light_filament', press='fitted in a lamp holder and switched on')
  empty(ID + '_light_filament', (0, 0, fl + 0.078), ROOT, {'use': 'light', 'on_by': 'use_light', 'lumen': 700, 'kelvin': 2700, 'emitter': b.name + '_filament', 'emit_strength': 40.0})
  KIND = 'device'; era_meta(era='V', type='light_bulb', mass_kg=0.07, rest='table', note='first electric light in homes; fits any B22 holder')
R_['light_bulb'] = light_bulb

def _el_dot(x):
  bm = bm_lathe([(0, 0), (0.0018, 0.0001), (0.0019, 0.0005), (0, 0.0007)], 12)
  bmesh.ops.translate(bm, verts=bm.verts, vec=(x, 0, -0.0002)); return bm
def _el_ring(prof, k):
  """closed solid of revolution from a closed (r, z) outline (shells: cap, glass envelope)"""
  rings = [[Vector((r * math.cos(2 * math.pi * i / k), r * math.sin(2 * math.pi * i / k), z)) for i in range(k)] for r, z in prof]
  return bm_loft(rings, caps=False, cyclic=True)

# ======================================================================== smart speaker (era VII)
def smart_speaker():
  # voice-assistant speaker, original design: a 100 mm round column 140 mm tall wrapped in charcoal knit fabric over
  # the speaker cone; a matte top cap with an LED light ring that glows when it listens, four press keys (volume up and
  # down, microphone mute, action); rubber foot ring; USB-C power in at the back low down. Comes with its cable and a
  # small wall adapter. The game plays music and voice through it (sound source = the fabric sleeve).
  global KIND; parts = []; R = 0.050; Ht = 0.136
  knit = scan_mat('speaker knit fabric', 'jersey_melange', '1k', rough_min=0.85, sat=0.3, target=(0.10, 0.10, 0.105), spec=0.2)   # target 0.05 baked to 0.004 mean (glb_audit dark): the scan's dark threads sink below 0.01
  capm = plastic('speaker top matte', (0.035, 0.036, 0.038), 0.55); rub = plastic('foot rubber', (0.02, 0.02, 0.02), 0.8)
  body = bm_lathe([(0, 0.004), (R - 0.004, 0.004), (R - 0.0005, 0.0075), (R, 0.012), (R, 0.122), (R - 0.0015, 0.1285), (R - 0.004, 0.1305), (0, 0.1305)], 64)
  parts.append(mesh_obj(ID + '_fabric', body, knit))
  parts.append(mesh_obj(ID + '_top', bm_lathe([(0, 0.1300), (R - 0.0045, 0.1300), (R - 0.0042, 0.1340), (R - 0.0060, Ht), (0, Ht)], 64), capm))
  parts.append(mesh_obj(ID + '_foot', bm_lathe([(0, 0.0), (R - 0.006, 0.0), (R - 0.004, 0.0025), (R - 0.004, 0.0045), (0, 0.0045)], 48), rub))
  ringm = mat_once('ledring', lambda: flat_mat('led light ring diffuser plastic', (0.82, 0.84, 0.86), rough=0.4, spec=0.4, emit=((0.35, 0.62, 1.0), 0.0)))
  rg = bm_lathe([(R - 0.0130, Ht - 0.0010), (R - 0.0095, Ht - 0.0010), (R - 0.0095, Ht + 0.0015), (R - 0.0130, Ht + 0.0015)], 64)
  parts.append(mesh_obj(ID + '_ring', rg, ringm))
  parts = [weld(parts)]
  # keys: four round caps on the top, each its own pressing part
  keym = plastic('key soft touch', (0.06, 0.06, 0.065), 0.5)
  for k, (nm, x, y) in enumerate((('vol_up', 0.017, 0.0), ('vol_down', -0.017, 0.0), ('mute', 0.0, 0.017), ('action', 0.0, -0.017))):
    b_ = node('key_' + nm, (x, y, Ht + 0.0004), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.0004})
    mesh_obj(b_.name + '_cap', bm_lathe([(0, 0), (0.0052, 0), (0.0052, 0.0011), (0.0040, 0.0019), (0, 0.0019)], 32), keym, parent=b_)
  # power port at the back, low: a dark socket face set 1.5 mm into a small boss
  parts.append(mesh_obj(ID + '_port', bm_box(0.0090, 0.0030, 0.0034, (0, R - 0.0003, 0.020), bevel=0.0010), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  finish_static(parts); info['parts'] += ['knit fabric sleeve', 'top cap', 'LED light ring', 'keys', 'foot ring', 'USB-C port']
  empty(ID + '_light_ring', (0, 0, Ht + 0.01), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 6, 'kelvin': 7500, 'emitter': ID + '_fabric', 'emit_strength': 2.0, 'emitter_material': 'led light ring diffuser plastic'})
  use_point('switch', (0.0, -0.017, Ht + 0.0024), 'switch', target=ID + '_light_ring', press=ID + '_key_action')
  use_point('volume', (0.017, 0.0, Ht + 0.0024), 'volume', keys=[ID + '_key_vol_up', ID + '_key_vol_down'])
  use_point('listen', (0, -1.0, 0.4), 'listen', source=ID + '_fabric', facing=None)
  use_point('power', (0, R + 0.0002, 0.020), 'power', port='usb_c', port_dir=[0, 1, 0])
  cm = plastic('cable sleeve', (0.03, 0.03, 0.032), 0.6)
  c_cable('cable', 'USB-C power cable 1.5 m', [(0, R + 0.012, 0.020), (0.0, R + 0.04, 0.003), (0.04, R + 0.09, 0.003), (0.12, R + 0.10, 0.003), (0.17, R + 0.05, 0.003), (0.16, R - 0.01, 0.003)], 0.0018, cm, ['usb_c'],
          ends=((0, 0.0085, 0.022, 0.0045, cm), (1, 0.0085, 0.022, 0.0045, cm)), port='usb_c')
  n = content('adapter', 'USB-C wall adapter 15 W', 'tool', ['plug_in', 'power'], ROOT, (0.13, -0.09, 0.0), (0, 0, 0.5), fits=['mains_euro'], port='usb_c', watts=15)
  mesh_obj(n.name + '_body', rrect_slab(0.040, 0.040, 0.028, 0.008, 0.003, (0, 0, 0)), plastic('adapter white', (0.78, 0.78, 0.76), 0.45), parent=n)
  for sx in (-1, 1): mesh_obj(n.name + '_pin%d' % (sx + 1), _k1_rod([Vector((sx * 0.0095, 0, 0.0280)), Vector((sx * 0.0095, 0, 0.0470))], [0.002, 0.002], 10), flat_mat('pin nickel metal', (0.6, 0.6, 0.6), rough=0.3, metal=1.0), parent=n)
  KIND = 'device'; era_meta(era='VII', type='smart_speaker', mass_kg=0.8, power_w=15, features=['speaker', 'microphones', 'light_ring', 'voice_assistant'], sounds=['music', 'voice', 'chime'], rest='table')
R_['smart_speaker'] = smart_speaker

# ======================================================================== all-in-one desktop computer (era VI)
def _el_stand_up(bm, y0):
  """a part built lying face-up (x across, y = height, z = thickness toward the viewer) stood up: y -> z, z -> -y, then
  pushed to y0 (the screen stands in the plane y = y0, its front toward -y)"""
  for v in bm.verts: v.co = Vector((v.co.x, y0 - v.co.z, v.co.y))
  return bm
def desktop_computer():
  # 24-inch all-in-one desktop, original design: a 541 x 336 mm screen body 14 mm deep holding the computer, on an
  # aluminium column and foot; the screen tilts -5..20 deg on its hinge; lit 16:9 display (desktop picture), power key
  # under the bottom-right edge, mains socket at the back. Comes with a wired keyboard, a mouse and the mains lead.
  global KIND; parts = []; body = alu('desktop body', (0.60, 0.61, 0.63), 0.36)
  # foot + column (fixed); the column ends in a round hinge knuckle on the tilt axis
  parts.append(mesh_obj(ID + '_foot', rrect_slab(0.22, 0.17, 0.008, 0.02, 0.003, (0, 0.045, 0)), body))
  hz, hy = 0.25, 0.058
  parts.append(mesh_obj(ID + '_column', rrect_slab(0.06, 0.018, hz - 0.006, 0.004, 0.0, (0, hy + 0.003, 0.0075)), body))
  kn = bm_loft([sec_ring((x, hy, hz), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0072, 0.0072, 2.0, 24) for x in (-0.03, 0.03)])
  parts.append(mesh_obj(ID + '_knuckle', kn, body))
  parts = [weld(parts)]
  # the screen: its own tilting part about x through the knuckle
  sc_ = node('panel',   # not 'screen': node lookup by suffix would find the '_light_screen' empty
                (0, hy, hz), {'use': 'tilt', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [-20, 5], 'min_travel_deg': 15})   # negative = top back
  Ws, Hs, z_lo, back = 0.541, 0.336, -0.115, 0.019   # back 19 mm in front of the axis: tipped 5 deg forward the bottom edge still clears the column (9.5 mm jammed it at 3 deg)
  ch = rrect_slab(Ws, Hs, 0.014, 0.010, 0.003, (0, 0, 0)); bmesh.ops.translate(ch, verts=ch.verts, vec=(0, z_lo + Hs / 2, 0))
  mesh_obj(sc_.name + '_body', _el_stand_up(ch, -back), body, parent=sc_)
  mesh_obj(sc_.name + '_arm', bm_box(0.05, back - 0.0095 + 0.001, 0.024, (0, -(back + 0.0095) / 2 - 0.0005, 0), bevel=0.002), body, parent=sc_)   # hinge arm: screen back to 9.5 mm from the axis (knuckle 7.2)
  # front: black glass panel, display flush inside its border (laptop pattern: display 0.02 mm proud of the glass)
  yF = -back - 0.014
  gl = rrect_slab(Ws - 0.002, Hs - 0.002, 0.0012, 0.009, 0.0, (0, z_lo + Hs / 2, 0)); mesh_obj(sc_.name + '_glass', _el_stand_up(gl, yF), dark_glass(), parent=sc_)
  dw, dh = 0.527, 0.2965; dzc = z_lo + Hs / 2 + 0.010
  db = bm_loft([rrect_ring(0, dzc, dw, dh, 0.002, 0.0012, 6), rrect_ring(0, dzc, dw, dh, 0.002, 0.0024, 6)])
  do = mesh_obj(sc_.name + '_display', _el_stand_up(db, yF), screen_mat('desktop display', 'laptop_screen'), uv=False, parent=sc_)
  map_uv(do, -dw / 2, dw / 2, dzc - dh / 2, dzc + dh / 2, (0, 2))   # standing: v up the screen
  # power key under the bottom edge, right; it presses up
  pk = node('key_power', (0.23, -back - 0.007, z_lo - 0.0002), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, 1], 'travel_m': 0.0005}, parent=sc_)
  mesh_obj(pk.name + '_cap', bm_lathe([(0, -0.0016), (0.0038, -0.0016), (0.0038, 0.0), (0, 0.0)], 24), plastic('key grey', (0.30, 0.30, 0.31), 0.45), parent=pk)
  # mains socket on the back of the column foot end, low (fixed)
  parts.append(mesh_obj(ID + '_port', bm_box(0.018, 0.0030, 0.010, (0, hy + 0.0118, 0.045), bevel=0.0015), plastic('port', (0.02, 0.02, 0.02), 0.6)))
  parts.append(_el_plate('sticker', (0, hy + 0.012, 0.15), (0, 1, 0), (0, 0, 1), 0.040, 0.060, 'plate_desktop'))   # back of the column
  finish_static(parts); info['parts'] += ['foot', 'column', 'hinge', 'screen body', 'display', 'power key', 'mains socket']
  empty(ID + '_light_screen', (0, hy - 0.1, hz + 0.05), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 250, 'kelvin': 6500, 'emitter': ID + '_panel_display', 'screen': True, 'aspect': '16:9', 'emit_strength': 1.2})
  use_point('switch', (0.23, hy - back - 0.007, hz + z_lo - 0.0025), 'switch', target=ID + '_light_screen', press=ID + '_key_power')
  use_point('watch', (0, -0.65, 0.40), 'watch', target=ID + '_panel_display', facing=[0, 1])
  use_point('tilt', (0, -0.05, hz + 0.2), 'turn', target='panel')
  use_point('power', (0, hy + 0.0135, 0.045), 'power', port='mains_fig8', port_dir=[0, 1, 0])
  cm = plastic('lead', (0.03, 0.03, 0.032), 0.6); r_ = 0.003
  c_cable('lead', 'mains lead 1.8 m', [(0, hy + 0.030, 0.045), (0.01, hy + 0.06, r_), (0.08, hy + 0.10, r_), (0.20, hy + 0.11, r_), (0.27, hy + 0.06, r_)], r_, cm, ['mains_fig8'],
          ends=((0, 0.018, 0.030, 0.011, cm), (1, 0.022, 0.040, 0.016, cm)), port='mains_fig8')
  # keyboard: low aluminium plate with chiclet keys and printed legends
  kb = content('keyboard', 'wired keyboard', 'tool', ['type', 'carry'], ROOT, (-0.02, -0.21, 0.0), (0, 0, 0.0))
  kw, kh = 0.0182, 0.0170; KW, KH = 14.5 * kw, 6 * kh; ky1 = KH / 2; ky0 = -KH / 2; kx0 = -KW / 2
  mesh_obj(kb.name + '_plate', rrect_slab(KW + 0.016, KH + 0.016, 0.006, 0.006, 0.0015, (0, 0, 0)), body, parent=kb)
  keys = bmesh.new(); nk = [0]
  def key(u0, u1, row):
    x0, x1 = kx0 + u0 * kw + 0.0015, kx0 + u1 * kw - 0.0015; yc = ky1 - (row + 0.5) * kh; nk[0] += 1
    bm_merge(keys, bm_box(x1 - x0, kh - 0.003 - (0.004 if row == 0 else 0), 0.0016, ((x0 + x1) / 2, yc, 0.0060 + 0.0006), bevel=0.0007))
  for k in range(14): key(0.15 + k * 1.016, 0.15 + (k + 1) * 1.016, 0)
  for r, n_ in enumerate((12, 12, 11, 10)):
    first = 1.0 + r * 0.5 + 0.3 - 0.5; key(0.1, first, r + 1)
    for k in range(n_): key(first + k, first + k + 1, r + 1)
    key(first + n_, 14.4, r + 1)
  for u0, u1 in ((0.1, 1.3), (1.3, 2.5), (2.5, 3.7), (3.7, 9.6), (9.6, 10.8), (10.8, 12.0), (12.0, 13.2), (13.2, 14.4)): key(u0, u1, 5)
  ko = mesh_obj(kb.name + '_keys', keys, face_mat('keycaps', 'keycaps', rough=0.55, spec=0.3), uv=False, parent=kb); map_uv(ko, kx0, kx0 + KW, ky0, ky1)
  # mouse: a smooth low dome, two buttons under one shell, a wheel in the split
  ms = content('mouse', 'wired mouse', 'tool', ['point', 'click', 'carry'], ROOT, (0.25, -0.20, 0.0), (0, 0, -0.15))
  rows = []
  for j in range(13):
    t = j / 12; y = -0.058 + 0.116 * t; w_ = 0.031 * math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.5 + 0.002; h_ = 0.034 * math.sin(math.pi * (0.05 + 0.9 * t)) ** 0.7 * (0.85 + 0.15 * t)
    rows.append([Vector((w_ * math.cos(a), y, h_ * math.sin(a))) for a in np.linspace(0, math.pi, 16)])   # arc; the ring closes across the flat underside
  mb = bm_loft(rows, caps=True)
  mesh_obj(ms.name + '_shell', mb, plastic('mouse white', (0.75, 0.75, 0.74), 0.4), parent=ms)
  mesh_obj(ms.name + '_wheel', bm_loft([sec_ring((x, 0.024, 0.0335), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0045, 0.0045, 2.0, 16) for x in (-0.0018, 0.0018)]), plastic('wheel grey', (0.25, 0.25, 0.26), 0.6), parent=ms)
  use_point('type', (-0.02, -0.21, 0.010), 'type', target=kb.name + '_keys', keys=nk[0], layout='qwerty')
  KIND = 'device'; era_meta(era='VI', type='computer', mass_kg=6.0, power_w=120, features=['screen', 'keyboard', 'mouse', 'speaker', 'camera', 'microphone'], sounds=['startup', 'clicks'], front=[0, -1], rest='table')
R_['desktop_computer'] = desktop_computer

# ======================================================================== bedside patient monitor on a roll stand (era VI)
def patient_monitor():
  # hospital ward vital-signs monitor, original design: a 12-inch monitor (320 x 240 x 120 mm) with a carry handle, on a
  # 1.1 m pole with a five-spoke caster base (600 mm across) and a wire basket for the accessories; the screen shows ECG,
  # pleth, respiration, blood pressure and temperature. Comes with a blood-pressure cuff on its hose and a finger clip.
  global KIND; parts = []; met = alu('stand grey', (0.55, 0.56, 0.58), 0.4)
  shell = plastic('monitor shell', (0.70, 0.71, 0.70), 0.45); rub = plastic('caster rubber', (0.03, 0.03, 0.03), 0.7)
  Y, Z = Vector((0, 1, 0)), Vector((0, 0, 1))
  # base: hub + five spokes, a caster fork and wheel under each spoke end
  zr = 0.070
  parts.append(mesh_obj(ID + '_hub', bm_lathe([(0, zr - 0.02), (0.045, zr - 0.02), (0.045, zr + 0.025), (0, zr + 0.03)], 32), met))
  for k in range(5):
    a = 2 * math.pi * k / 5 + math.pi / 2; d = Vector((math.cos(a), math.sin(a), 0)); e = d * 0.29
    parts.append(mesh_obj(ID + '_spoke%d' % k, _k1_rod([d * 0.03 + Vector((0, 0, zr)), e + Vector((0, 0, zr - 0.006))], [0.016, 0.011], 12), met))
    parts.append(mesh_obj(ID + '_fork%d' % k, bm_box(0.018, 0.034, 0.036, (e.x, e.y, zr - 0.024), bevel=0.003), rub))
    parts.append(mesh_obj(ID + '_wheel%d' % k, bm_loft([sec_ring(Vector((e.x, e.y, 0.025)) + d.cross(Z) * s_, d, Z, 0.025, 0.025, 2.0, 24) for s_ in (-0.009, 0.009)]), rub))
  # pole and the basket ring clamp
  parts.append(mesh_obj(ID + '_pole', _k1_rod([Vector((0, 0, zr)), Vector((0, 0, 1.08))], [0.019, 0.019], 20), met))
  # wire basket on the pole's front at 0.85 m: a cup lofted from rounded-rectangle rings (rim, inner, floor)
  bz, by = 0.85, -0.13
  bk = bm_loft([rrect_ring(0, by, 0.24, 0.20, 0.03, bz, 6), rrect_ring(0, by, 0.25, 0.21, 0.03, bz + 0.09, 6), rrect_ring(0, by, 0.242, 0.202, 0.03, bz + 0.09, 6), rrect_ring(0, by, 0.232, 0.192, 0.03, bz + 0.004, 6)])
  parts.append(mesh_obj(ID + '_basket', bk, plastic('basket pale grey', (0.35, 0.36, 0.38), 0.5)))
  parts.append(mesh_obj(ID + '_arm', bm_box(0.04, 0.036, 0.03, (0, -0.018, bz + 0.05), bevel=0.003), met))   # pole to the basket's back rim
  # monitor: mount block on the pole top, the body standing above it facing -y
  mz = 1.08; Wm, Hm, Dm = 0.32, 0.24, 0.12
  parts.append(mesh_obj(ID + '_mount', bm_box(0.08, 0.06, 0.04, (0, 0, mz + 0.012), bevel=0.004), met))
  bd = rrect_slab(Wm, Hm, Dm, 0.02, 0.008, (0, 0, 0)); bmesh.ops.translate(bd, verts=bd.verts, vec=(0, Hm / 2, 0))
  parts.append(mesh_obj(ID + '_body', _el_stand_up(bd, Dm / 2 + 0.0), shell))
  for v in parts[-1].data.vertices: v.co.z += mz + 0.03
  yF = -Dm / 2
  gl = rrect_slab(0.29, 0.19, 0.0012, 0.008, 0.0, (0, 0.135, 0)); g_ = mesh_obj(ID + '_glass', _el_stand_up(gl, yF), dark_glass())
  for v in g_.data.vertices: v.co.z += mz + 0.03
  parts.append(g_)
  dw, dh = 0.261, 0.163; dzc = 0.135 + 0.006
  db = bm_loft([rrect_ring(0, dzc, dw, dh, 0.002, 0.0012, 6), rrect_ring(0, dzc, dw, dh, 0.002, 0.0024, 6)])
  do = mesh_obj(ID + '_display', _el_stand_up(db, yF), screen_mat('vitals display', 'vitals_screen'), uv=False)
  for v in do.data.vertices: v.co.z += mz + 0.03
  map_uv(do, -dw / 2, dw / 2, mz + 0.03 + dzc - dh / 2, mz + 0.03 + dzc + dh / 2, (0, 2))   # kept out of the weld: it is the light's emitter
  # carry handle across the top
  hb = _k1_rod([Vector((-0.11, -0.01, mz + 0.03 + Hm - 0.01)), Vector((-0.10, -0.01, mz + 0.03 + Hm + 0.035)), Vector((0.10, -0.01, mz + 0.03 + Hm + 0.035)), Vector((0.11, -0.01, mz + 0.03 + Hm - 0.01))], [0.011, 0.011, 0.011, 0.011], 14)
  parts.append(mesh_obj(ID + '_handle', hb, shell))
  parts = [weld(parts), do]
  # power key: bottom right of the glass, its own pressing part
  pk = node('key_power', (0.125, yF - 0.0012, mz + 0.03 + 0.035), {'use': 'press', 'joint': 'slide', 'axis': [0, 1, 0], 'travel_m': 0.0005})
  mesh_obj(pk.name + '_cap', bm_loft([sec_ring((0, -0.0016 * t, 0), Y, Z, 0.006, 0.006, 2.0, 24) for t in (0, 1)]), plastic('key white', (0.80, 0.80, 0.78), 0.45), parent=pk)
  parts.append(_el_plate('label', (0.085, Dm / 2, mz + 0.03 + 0.12), (0, 1, 0), (0, 0, 1), 0.095, 0.065, 'plate_monitor'))   # back of the monitor
  finish_static(parts); info['parts'] += ['caster base', 'pole', 'basket', 'monitor', 'display', 'handle', 'power key']
  empty(ID + '_light_screen', (0, yF - 0.05, mz + 0.17), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 40, 'kelvin': 6500, 'emitter': ID + '_display', 'screen': True, 'aspect': '16:10', 'emit_strength': 1.2})
  use_point('switch', (0.125, yF - 0.0028, mz + 0.03 + 0.035), 'switch', target=ID + '_light_screen', press=ID + '_key_power', by='other hand')   # it stands on its base: the handle is for wheeling/carrying
  use_point('watch', (0, -0.9, 1.35), 'watch', target=ID + '_display', facing=[0, 1])
  use_point('hold', (0, -0.01, mz + 0.03 + Hm + 0.035), 'hold', grip_axis=[1, 0, 0], grip='carry')   # carried by the handle, worked at the screen
  # accessories in the basket: the cuff rolled on its hose, the finger clip on its lead
  fz = bz + 0.004
  n = content('cuff', 'blood pressure cuff, adult, with hose', 'medical', ['wrap', 'measure'], ROOT, (-0.05, by, fz))
  mesh_obj(n.name + '_roll', _k1_cyl((-0.05, 0, 0.028), (0.05, 0, 0.028), 0.028, 24), plastic('cuff navy nylon', (0.05, 0.08, 0.16), 0.7), parent=n)
  mesh_obj(n.name + '_hose', _k1_rod([Vector((0.05, 0, 0.012)), Vector((0.08, 0.03, 0.008)), Vector((0.06, 0.06, 0.008)), Vector((0.0, 0.065, 0.008))], [0.004] * 4, 10), plastic('hose grey', (0.45, 0.46, 0.48), 0.5), parent=n)
  n = content('finger_clip', 'pulse oximeter finger clip on its lead', 'medical', ['clip_on', 'measure'], ROOT, (0.07, by - 0.04, fz))
  mesh_obj(n.name + '_clip', rrect_slab(0.050, 0.026, 0.022, 0.009, 0.006, (0, 0, 0)), plastic('clip grey', (0.40, 0.42, 0.45), 0.5), parent=n)
  mesh_obj(n.name + '_lead', _k1_rod([Vector((-0.025, 0, 0.006)), Vector((-0.05, 0.03, 0.004)), Vector((-0.02, 0.07, 0.004)), Vector((0.04, 0.07, 0.004))], [0.0025] * 4, 8), plastic('lead grey', (0.45, 0.46, 0.48), 0.5), parent=n)
  KIND = 'device'; era_meta(era='VI', type='patient_monitor', mass_kg=14.0, power_w=60, battery_wh=90, features=['screen', 'alarms', 'ecg', 'spo2', 'nibp', 'temp'], sounds=['beep', 'alarm'], front=[0, -1], rest='floor')
R_['patient_monitor'] = patient_monitor

# ======================================================================== airport departures board on the wall (era VI)
def departures_board():
  # flight information board, original design: one powder-coated steel case 2.52 x 0.92 x 0.09 m hung flat on the wall,
  # a lit 'Departures' header over two 55-inch landscape screens behind one sheet of black glass; the picture lists the
  # next flights (time, destination, flight, gate, remarks). Root = top-centre hanging rail on the wall (y = 0), all of
  # it below. The flight information system switches it on with the terminal; people stand back and read it.
  global KIND; parts = []
  case = mat_once('dbcase', lambda: flat_mat('case graphite powder coat paint', (0.10, 0.105, 0.11), rough=0.55, spec=0.4))
  W, H, D, top = 2.52, 0.92, 0.09, -0.001
  cs = rrect_slab(W, H, D, 0.012, 0.004, (0, 0, 0)); bmesh.ops.translate(cs, verts=cs.verts, vec=(0, top - H / 2, 0))
  parts.append(mesh_obj(ID + '_case', _el_stand_up(cs, 0.0), case))
  yF = -D
  gl = rrect_slab(W - 0.06, H - 0.06, 0.0012, 0.006, 0.0, (0, top - H / 2, 0)); parts.append(mesh_obj(ID + '_glass', _el_stand_up(gl, yF), dark_glass()))
  # one display mesh: the header strip and the two screens (black mullion between them is the glass)
  z0, z1 = top - 0.03, top - H + 0.03          # picture area, 2.46 x 0.86 m
  db = bmesh.new()
  for cx, cz, w_, h_ in ((0, z0 - 0.08, 2.46, 0.16), (-0.625, z0 - 0.18 - 0.34 - 0.0, 1.21, 0.68), (0.625, z0 - 0.18 - 0.34, 1.21, 0.68)):
    bm_merge(db, bm_loft([rrect_ring(cx, cz, w_ - 0.004, h_ - 0.004, 0.002, 0.0012, 6), rrect_ring(cx, cz, w_ - 0.004, h_ - 0.004, 0.002, 0.0024, 6)]))
  do = mesh_obj(ID + '_display', _el_stand_up(db, yF), screen_mat('board display', 'departures_board'), uv=False)
  map_uv(do, -1.23, 1.23, z1, z0, (0, 2))
  # service vents along the bottom edge
  for k in range(8):
    parts.append(mesh_obj(ID + '_vent%d' % k, bm_box(0.20, 0.03, 0.003, (-1.05 + k * 0.3, -D / 2, top - H - 0.0005), bevel=0.0), plastic('vent black', (0.02, 0.02, 0.02), 0.7)))
  parts = [weld(parts), do]
  finish_static(parts); info['parts'] += ['case', 'glass', 'header + 2 screens', 'vents']
  empty(ID + '_light_screen', (0, yF - 0.1, top - H / 2), ROOT, {'use': 'light', 'on_by': 'flight_info_system', 'lumen': 1400, 'kelvin': 6500, 'emitter': ID + '_display', 'screen': True, 'aspect': '2.86:1', 'emit_strength': 2.0})
  use_point('watch', (0, -3.2, -1.0), 'watch', target=ID + '_display', facing=[0, 1], read=['time', 'destination', 'flight', 'gate', 'remarks'], read_m=12)
  KIND = 'device'; era_meta(era='VI', type='flight_board', mass_kg=78.0, power_w=420, features=['screen', 'flight_list', 'clock', 'status_colours'], sounds=[], front=[0, -1],
                            mount='wall', hang_h=2.45, wall_plane_y=0.0, data_from='flight_info_system', hung_on='wall cleat behind the top edge')
R_['departures_board'] = departures_board

# ======================================================================== launch control operator console (era VII)
def _el_keyboard(nm, name, at, body, legend_mat):
  """flat wired keyboard as a content: plate + 87 chiclet keys with printed legends (keycaps face); returns (node, keys mesh name, key count)"""
  kb = content(nm, name, 'tool', ['type', 'carry'], ROOT, at)
  kw, kh = 0.0182, 0.0170; KW, KH = 14.5 * kw, 6 * kh; ky1 = KH / 2; ky0 = -KH / 2; kx0 = -KW / 2
  mesh_obj(kb.name + '_plate', rrect_slab(KW + 0.016, KH + 0.016, 0.006, 0.006, 0.0015, (0, 0, 0)), body, parent=kb)
  keys = bmesh.new(); nk = [0]
  def key(u0, u1, row):
    x0, x1 = kx0 + u0 * kw + 0.0015, kx0 + u1 * kw - 0.0015; yc = ky1 - (row + 0.5) * kh; nk[0] += 1
    bm_merge(keys, bm_box(x1 - x0, kh - 0.003 - (0.004 if row == 0 else 0), 0.0016, ((x0 + x1) / 2, yc, 0.0060 + 0.0006), bevel=0.0007))
  for k in range(14): key(0.15 + k * 1.016, 0.15 + (k + 1) * 1.016, 0)
  for r, n_ in enumerate((12, 12, 11, 10)):
    first = 1.0 + r * 0.5 + 0.3 - 0.5; key(0.1, first, r + 1)
    for k in range(n_): key(first + k, first + k + 1, r + 1)
    key(first + n_, 14.4, r + 1)
  for u0, u1 in ((0.1, 1.3), (1.3, 2.5), (2.5, 3.7), (3.7, 9.6), (9.6, 10.8), (10.8, 12.0), (12.0, 13.2), (13.2, 14.4)): key(u0, u1, 5)
  ko = mesh_obj(kb.name + '_keys', keys, legend_mat, uv=False, parent=kb); map_uv(ko, kx0, kx0 + KW, ky0, ky1)
  return kb, kb.name + '_keys', nk[0]
def launch_console():
  # launch control operator console, original design: a 1.8 m steel desk with a closed equipment cabinet under the
  # back (knee room in front), a riser along the back carrying three 24-inch screens (ascent plan, count + go/no-go
  # poll, vehicle telemetry), and a key panel: lit GO / HOLD / comms keys, power key, and the ABORT key under a
  # flip-up red guard. Comes with the keyboard, a trackball, the comms headset and the countdown procedures binder.
  global KIND; parts = []
  steel = mat_once('lcsteel', lambda: flat_mat('console grey powder coat paint', (0.19, 0.20, 0.215), rough=0.5, spec=0.4))
  top_m = mat_once('lctop', lambda: flat_mat('worktop dark laminate plastic', (0.06, 0.065, 0.07), rough=0.45, spec=0.4))
  body = plastic('peripheral black', (0.04, 0.04, 0.045), 0.5)
  Wd, zt = 1.8, 0.73
  parts.append(mesh_obj(ID + '_cabinet', rrect_slab(Wd - 0.02, 0.50, 0.705, 0.008, 0.003, (0, 0.20, 0.0)), steel))     # under the back: y -0.05..0.45
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.06, 0.46, 0.06, (0, 0.20, 0.025), bevel=0.0), body))           # dark kick plinth, inside the cabinet outline
  parts.append(mesh_obj(ID + '_top', rrect_slab(Wd, 0.90, 0.03, 0.02, 0.006, (0, 0.0, zt - 0.03)), top_m))             # worktop y -0.45..0.45
  parts.append(mesh_obj(ID + '_riser', bm_box(Wd - 0.01, 0.20, 0.11, (0, 0.35, zt + 0.05), bevel=0.006), steel))      # z 0.725..0.835
  # three screens on stems on the riser, standing in the plane y = 0.36 (front 0.33)
  Ws, Hs, zb, yB, Dd = 0.56, 0.33, 0.87, 0.365, 0.03; yF = yB - Dd
  scr = plastic('screen bezel black', (0.03, 0.03, 0.035), 0.4); db = bmesh.new()
  for cx in (-0.58, 0.0, 0.58):
    bd = rrect_slab(Ws, Hs, Dd, 0.008, 0.003, (cx, zb + Hs / 2, 0)); parts.append(mesh_obj(ID + '_scr%d' % len(parts), _el_stand_up(bd, yB), scr))
    gl = rrect_slab(Ws - 0.002, Hs - 0.002, 0.0012, 0.007, 0.0, (cx, zb + Hs / 2, 0)); parts.append(mesh_obj(ID + '_gl%d' % len(parts), _el_stand_up(gl, yF), dark_glass()))
    parts.append(mesh_obj(ID + '_stem%d' % len(parts), bm_box(0.06, 0.025, zb - (zt + 0.105) + 0.02, (cx, yB + 0.010, (zb + zt + 0.105) / 2), bevel=0.003), steel))
    bm_merge(db, bm_loft([rrect_ring(cx, zb + Hs / 2 + 0.004, Ws - 0.02, Hs - 0.03, 0.002, 0.0012, 6), rrect_ring(cx, zb + Hs / 2 + 0.004, Ws - 0.02, Hs - 0.03, 0.002, 0.0024, 6)]))
  do = mesh_obj(ID + '_display', _el_stand_up(db, yF), screen_mat('console display', 'console_screens'), uv=False)
  dz0 = zb + Hs / 2 + 0.004 - (Hs - 0.03) / 2; map_uv(do, -0.86, 0.86, dz0, dz0 + Hs - 0.03, (0, 2))
  # key panel on the worktop in front of the riser: top at 0.755
  kz = zt + 0.025; ky = 0.17
  parts.append(mesh_obj(ID + '_keypanel', bm_box(0.92, 0.12, 0.03, (0, ky, zt + 0.01), bevel=0.003), steel))
  parts = [weld(parts), do]
  keys = [('go', -0.38, (0.15, 0.75, 0.25)), ('hold', -0.29, (0.95, 0.62, 0.10)), ('comms1', -0.20, (0.20, 0.45, 0.85)), ('comms2', -0.11, (0.20, 0.45, 0.85)), ('ack', -0.02, (0.85, 0.85, 0.82)), ('reset', 0.07, (0.85, 0.85, 0.82))]
  for nm, x, rgb in keys:
    k_ = node('key_' + nm, (x, ky - 0.01, kz), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.003, 'lit': True})
    mesh_obj(k_.name + '_cap', bm_box(0.045, 0.045, 0.012, (0, 0, 0.006), bevel=0.002), plastic('key ' + nm + ' lamp cap', rgb, 0.35), parent=k_)
  kp = node('key_power', (0.40, ky - 0.01, kz), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.002})
  mesh_obj(kp.name + '_cap', bm_lathe([(0, 0), (0.012, 0), (0.012, 0.008), (0, 0.008)], 24), plastic('power key black', (0.03, 0.03, 0.03), 0.5), parent=kp)
  ka = node('key_abort', (0.24, ky - 0.01, kz), {'use': 'press', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.004, 'guarded_by': 'guard'})
  mesh_obj(ka.name + '_cap', bm_lathe([(0, 0), (0.019, 0), (0.019, 0.014), (0.016, 0.018), (0, 0.018)], 32), plastic('abort red', (0.70, 0.06, 0.05), 0.35), parent=ka)
  # flip-up guard over the abort key: lid, sides and front, hinged on a pin along the lid's back edge; the back stays open
  # (a back wall hanging under the pin swings forward into the key as it lifts: use_check caught it at 26-60 deg)
  gw, gd, gh, t_ = 0.07, 0.07, 0.032, 0.003; hy = ky - 0.01 + gd / 2; hz = kz + gh
  gd_ = node('guard', (0.24, hy, hz), {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed': 0, 'open_deg': -105})
  gm = plastic('guard red', (0.55, 0.05, 0.04), 0.3); gb = bmesh.new()
  bm_merge(gb, bm_box(gw, gd, t_, (0, -gd / 2, -t_ / 2), bevel=0.0008))                                 # lid
  for sx in (-1, 1): bm_merge(gb, bm_box(t_, gd, gh - t_ - 0.001, (sx * (gw - t_) / 2, -gd / 2, -(gh + t_ + 0.001) / 2), bevel=0.0006))   # sides, 1 mm off the panel
  bm_merge(gb, bm_box(gw - 2 * t_, t_, gh - t_ - 0.001, (0, -gd + t_ / 2, -(gh + t_ + 0.001) / 2), bevel=0.0006))   # front
  mesh_obj(gd_.name + '_cover', gb, gm, parent=gd_)
  parts.append(_el_plate('tag', ((Wd - 0.02) / 2, 0.30, 0.60), (1, 0, 0), (0, 0, 1), 0.095, 0.040, 'plate_console', 'asset tag aluminium print', 0.45))   # right side of the cabinet
  finish_static(parts); info['parts'] += ['cabinet', 'worktop', 'riser', '3 screens', 'key panel', 'go/hold/comms keys', 'power key', 'abort key', 'abort guard']
  empty(ID + '_light_screen', (0, yF - 0.2, zb + 0.2), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 600, 'kelvin': 6500, 'emitter': ID + '_display', 'screen': True, 'aspect': '3 x 16:9', 'emit_strength': 1.2})
  use_point('switch', (0.40, ky - 0.01, kz + 0.0085), 'switch', target=ID + '_light_screen', press=ID + '_key_power')
  use_point('watch', (0, -0.55, 1.20), 'watch', target=ID + '_display', facing=[0, 1])
  use_point('open', (0.24, ky - 0.06, kz + 0.03), 'open', target='guard')
  use_point('abort', (0.24, ky - 0.01, kz + 0.019), 'press', target=ID + '_key_abort', needs_open='guard')
  # the operator's things on the worktop
  kb, kn, nk = _el_keyboard('keyboard', 'wired keyboard', (-0.15, -0.22, zt), body, face_mat('keycaps', 'keycaps', rough=0.55, spec=0.3))
  use_point('type', (-0.15, -0.22, zt + 0.010), 'type', target=kn, keys=nk, layout='qwerty')
  tb = content('trackball', 'trackball', 'tool', ['point', 'click'], ROOT, (0.22, -0.22, zt))
  mesh_obj(tb.name + '_base', rrect_slab(0.12, 0.10, 0.03, 0.03, 0.008, (0, 0, 0)), body, parent=tb)
  mesh_obj(tb.name + '_ball', bm_lathe([(0, 0.012), (0.016, 0.016), (0.022, 0.034), (0.016, 0.052), (0, 0.056)], 24), plastic('ball blue', (0.12, 0.25, 0.55), 0.25), parent=tb)
  hs = content('headset', 'comms headset with boom microphone', 'comms', ['wear', 'listen', 'talk'], ROOT, (0.62, -0.16, zt))
  hm = plastic('headset black', (0.035, 0.035, 0.04), 0.5)
  for sx in (-1, 1): mesh_obj(hs.name + '_cup%d' % (sx + 1), bm_lathe([(0, 0), (0.042, 0), (0.045, 0.012), (0.042, 0.030), (0, 0.030)], 24), hm, parent=hs).location = (sx * 0.075, 0, 0)
  mesh_obj(hs.name + '_band', _k1_rod([Vector((-0.075, 0.035, 0.016)), Vector((-0.06, 0.09, 0.016)), Vector((0, 0.11, 0.016)), Vector((0.06, 0.09, 0.016)), Vector((0.075, 0.035, 0.016))], [0.009] * 5, 10), hm, parent=hs)
  mesh_obj(hs.name + '_boom', _k1_rod([Vector((-0.11, 0.0, 0.016)), Vector((-0.17, -0.05, 0.010)), Vector((-0.18, -0.12, 0.010))], [0.003, 0.003, 0.005], 8), hm, parent=hs)
  use_point('listen', (0.62, -0.5, 0.9), 'listen', source=hs.name + '_cup0', facing=None)
  bd_ = content('binder', 'countdown procedures binder', 'tool', ['open', 'read'], ROOT, (-0.65, -0.18, zt), (0, 0, 0.12))
  mesh_obj(bd_.name + '_cover', bm_box(0.25, 0.31, 0.045, (0, 0, 0.0225), bevel=0.003), plastic('binder blue', (0.08, 0.16, 0.38), 0.55), parent=bd_)
  KIND = 'device'; era_meta(era='VII', type='control_console', mass_kg=165.0, power_w=650, features=['screens', 'count_clock', 'go_no_go_poll', 'abort_key', 'intercom'], sounds=['key_click', 'alarm', 'comms_chatter'],
                            front=[0, -1], rest='floor', seat='office_chair in front (knee room 0.4 m)')
R_['launch_console'] = launch_console

# ======================================================================== wall light switch, bakelite tumbler (era V)
def light_switch():
  # 16 Dec owner redo: surface-mounted rotary switch of early mains wiring (era V). A turned hardwood pattress block
  # screwed to the wall, the round bakelite switch base on it held by two brass screws through its flange, a domed
  # cover with a big winged turn knob (quarter turns: on/off), and the cloth-covered twin flex running down the wall in
  # porcelain cleats. Root = top of the pattress on the wall plane y = 0, all of it below.
  global KIND; parts = []
  bk = plastic('switch bakelite brown', (0.075, 0.035, 0.018), 0.3); zc = -0.055
  wood = scan_mat('pattress block oiled hardwood', 'ash_veneer', '2k', rough_min=0.45, target=(0.30, 0.18, 0.10), spec=0.3)
  def lathe_y(prof, y0, n=48, cz=None):   # lathe about the wall normal: profile (r, depth out of the wall)
    b = bm_lathe(prof, n)
    for v in b.verts: v.co = Vector((v.co.x, y0 - v.co.z, (zc if cz is None else cz) + v.co.y))
    return b
  parts.append(mesh_obj(ID + '_pattress', lathe_y([(0, 0), (0.055, 0), (0.055, 0.010), (0.052, 0.013), (0, 0.013)], 0.0, 64), wood))
  T = 0.013   # base sits on the pattress front
  parts.append(mesh_obj(ID + '_base', lathe_y([(0, T), (0.045, T), (0.045, T + 0.006), (0.043, T + 0.0075), (0, T + 0.0075)], 0.0, 64), bk))
  parts.append(mesh_obj(ID + '_cover', lathe_y([(0, T + 0.0073), (0.031, T + 0.0073), (0.031, T + 0.016), (0.027, T + 0.024), (0.017, T + 0.028), (0, T + 0.028)], 0.0, 64), bk))
  br = mat_once('swbrass', lambda: flat_mat('screw brass metal', (0.72, 0.55, 0.28), rough=0.35, metal=1.0))
  for sx in (-1, 1):   # flange screws, slotted heads
    s_ = bm_lathe([(0, 0), (0.0036, 0), (0.0036, 0.0008), (0.0022, 0.0019), (0, 0.0021)], 20)
    bm_merge(s_, bm_box(0.0050, 0.0007, 0.0008, (0, 0, 0.0021)))
    for v in s_.verts: v.co = Vector((sx * 0.038 + v.co.x, -(T + 0.0075) - v.co.z, zc + v.co.y))
    parts.append(mesh_obj(ID + '_screw%d' % (sx + 1), s_, br))
  # wire run: cloth twin flex from the switch's lower edge down the wall, held by two porcelain cleats
  por = mat_once('porc', lambda: flat_mat('white porcelain cleat glaze', (0.80, 0.79, 0.75), rough=0.25, spec=0.5))
  cl = mat_once('swcloth', lambda: flat_mat('braided cloth wire flex', (0.16, 0.10, 0.055), rough=0.85, spec=0.2))
  for k, zz in enumerate((zc - 0.13, zc - 0.26)):
    parts.append(mesh_obj(ID + '_cleat%d' % k, bm_box(0.022, 0.010, 0.016, (0, -0.005, zz), bevel=0.003, seg=2), por))
  for sx in (-1, 1):
    pts = [Vector((sx * 0.0045, -0.006, zc - 0.050)), Vector((sx * 0.0045, -0.0035, zc - 0.07))] + [Vector((sx * 0.0045, -0.0035 if k % 2 else -0.0040, zc - 0.07 - 0.02 * (k + 1))) for k in range(11)]
    parts.append(mesh_obj(ID + '_wire%d' % (sx + 1), bm_tube(smooth_path(pts), 0.0028, 12), cl))
  keep_ = [p_ for p_ in parts if '_wire' in p_.name or '_cleat' in p_.name or '_pattress' in p_.name]
  parts = [weld([p_ for p_ in parts if p_ not in keep_])] + keep_
  # big winged turn knob on the cover top: quarter turns about the wall normal
  kn = node('knob', (0, -(T + 0.0293), zc), {'use': 'turn', 'joint': 'rotate', 'axis': [0, -1, 0], 'range_deg': [0, 90], 'min_travel_deg': 60, 'states': {'0': 'off', '90': 'on'}})
  boss = bm_lathe([(0, 0), (0.012, 0), (0.0125, 0.004), (0.011, 0.006), (0, 0.006)], 32)
  wing = bm_box(0.054, 0.010, 0.016, (0, 0, 0.012), bevel=0.0035, seg=3)
  bm_merge(boss, wing)
  for v in boss.verts: v.co = Vector((v.co.x, -v.co.z, v.co.y))   # out of the wall (-y), wing along x
  mesh_obj(kn.name + '_wing', boss, bk, parent=kn)
  finish_static(parts); info['parts'] += ['pattress', 'base', 'cover', 'brass screws', 'turn knob', 'wire run', 'cleats']
  use_point('flip', (0, -0.070, zc), 'turn', target='knob')
  KIND = 'device'; era_meta(era='V', type='light_switch', mass_kg=0.2, volts=230, amps=5, controls='room_light', front=[0, -1], mount='wall', hang_h=1.38, wall_plane_y=0.0, features=['on_off'], sounds=['click'])
R_['light_switch'] = light_switch

# ======================================================================== satellite dish on a roof stand (era VII)
def satellite_dish():
  # 80 cm satellite TV dish, original design, on a non-penetrating flat-roof stand: a 1 m square steel frame on
  # rubber pads weighed down by four concrete blocks, four struts to a 1 m mast, an azimuth sleeve turning on the
  # mast top, an elevation pivot, the pressed-steel dish (f/D 0.62) with its feed arm and the LNB at the focus.
  # Comes with the coax cable coil and the receiver, still in its carton.
  global KIND; parts = []
  gal = mat_once('sdgal', lambda: flat_mat('galvanised steel metal', (0.62, 0.63, 0.63), rough=0.5, metal=1.0))
  wh = mat_once('sdpaint', lambda: flat_mat('dish white paint', (0.78, 0.78, 0.76), rough=0.5, spec=0.4))
  pad = plastic('pad rubber', (0.04, 0.04, 0.04), 0.8)
  con = mat_once('sdcon', lambda: flat_mat('ballast concrete', (0.25, 0.245, 0.23), rough=0.9, spec=0.3))
  F, zf = 1.0, 0.03
  for sx in (-1, 1):
    parts.append(mesh_obj(ID + '_rail_x%d' % (sx + 1), bm_box(F, 0.05, 0.04, (0, sx * (F / 2 - 0.025), zf + 0.02), bevel=0.002), gal))
    parts.append(mesh_obj(ID + '_rail_y%d' % (sx + 1), bm_box(0.05, F - 0.1, 0.04, (sx * (F / 2 - 0.025), 0, zf + 0.02), bevel=0.002), gal))
    for sy in (-1, 1): parts.append(mesh_obj(ID + '_pad%d%d' % (sx + 1, sy + 1), bm_box(0.09, 0.09, zf + 0.001, (sx * (F / 2 - 0.03), sy * (F / 2 - 0.03), zf / 2), bevel=0.003), pad))
  parts.append(mesh_obj(ID + '_cross', bm_box(F - 0.1, 0.05, 0.04, (0, 0, zf + 0.02), bevel=0.002), gal))
  parts.append(mesh_obj(ID + '_mast', _k1_cyl((0, 0, zf + 0.03), (0, 0, 1.02), 0.030, 28), gal))
  for k in range(4):
    a = math.pi / 4 + k * math.pi / 2; c = Vector((math.cos(a), math.sin(a), 0)) * (F / 2 - 0.04) * math.sqrt(2) * 0.92
    parts.append(mesh_obj(ID + '_strut%d' % k, _k1_rod([c + Vector((0, 0, zf + 0.035)), Vector((0.02 * math.cos(a), 0.02 * math.sin(a), 0.50))], [0.012, 0.012], 10), gal))
  # four ballast blocks across the frame sides (they rest on the rails)
  bl = bmesh.new()   # one mesh of its own (welded into the steel, the wear bake gave the concrete the steel's texels: albedo 0.46)
  for k, (x, y, rz) in enumerate(((0.28, F / 2 - 0.025, 0), (-0.28, F / 2 - 0.025, 0), (0.28, -F / 2 + 0.025, 0), (-0.28, -F / 2 + 0.025, 0))):
    bm_merge(bl, bm_box(0.40, 0.20, 0.05, (x, y * 0.92, zf + 0.04 + 0.025), bevel=0.004))
  parts = [weld(parts), mesh_obj(ID + '_ballast', bl, con)]
  # azimuth: a sleeve round the mast top, turning on it (8 mm clear), carrying the elevation bracket
  az = node('azimuth', (0, 0, 0.95), {'use': 'turn', 'joint': 'rotate', 'axis': [0, 0, 1], 'range_deg': [-180, 180], 'min_travel_deg': 90})
  sl = bm_lathe([(0.036, 0.0), (0.043, 0.0), (0.043, 0.13), (0.036, 0.13)], 32)
  mesh_obj(az.name + '_sleeve', sl, gal, parent=az)
  mesh_obj(az.name + '_cap', bm_lathe([(0, 0.13), (0.043, 0.13), (0.043, 0.138), (0, 0.142)], 32), gal, parent=az)
  mesh_obj(az.name + '_bracket', bm_box(0.12, 0.05, 0.07, (0, -0.064, 0.15), bevel=0.003), gal, parent=az)
  # elevation pivot in front of the bracket; the dish hangs 70 mm in front of it, tipped 35 deg up
  zp, yp = 0.15, -0.105
  el = node('elevation', (0, yp, zp), {'use': 'turn', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [-25, 25], 'min_travel_deg': 30, 'at_deg': 35}, parent=az)
  mesh_obj(el.name + '_pin', _k1_cyl((-0.07, 0, 0), (0.07, 0, 0), 0.012, 16), gal, parent=el)
  mesh_obj(el.name + '_clamp', bm_box(0.10, 0.06, 0.05, (0, -0.040, 0), bevel=0.003), gal, parent=el)
  f, Rd, d0 = 0.50, 0.40, -0.070
  prof = [(r_, (r_ * r_) / (4 * f)) for r_ in np.linspace(0, Rd, 21)]
  prof = [(0, 0)] + prof[1:] + [(Rd + 0.006, Rd * Rd / (4 * f) - 0.004)] + [(r_, (r_ * r_) / (4 * f) - 0.004) for r_ in np.linspace(Rd - 0.004, 0, 20)][:-1] + [(0, -0.004)]
  ds = bm_lathe(prof[::-1], 64)
  for v in ds.verts: v.co = Vector((v.co.x, d0 - v.co.z, v.co.y))   # lathe axis z -> -y: concave face toward -y
  mesh_obj(el.name + '_dish', ds, wh, parent=el)
  # feed arm from the dish's lower rim to the focus, LNB at the focus looking back into the dish
  fy = d0 - f; zr = -Rd + 0.02
  mesh_obj(el.name + '_arm', _k1_rod([Vector((0, d0 - zr * zr / (4 * f) - 0.01, zr)), Vector((0, d0 - 0.25, -0.17)), Vector((0, fy - 0.07, -0.035))], [0.011, 0.010, 0.010], 10), gal, parent=el)
  lnb = bm_lathe([(0, 0), (0.022, 0), (0.022, 0.05), (0.030, 0.06), (0.030, 0.075), (0, 0.075)], 24)
  for v in lnb.verts: v.co = Vector((v.co.x, fy - 0.075 + v.co.z, v.co.y))
  mesh_obj(el.name + '_lnb', lnb, plastic('lnb grey', (0.30, 0.31, 0.32), 0.45), parent=el)
  mesh_obj(el.name + '_feed', _k1_cyl((0, fy - 0.075, -0.022), (0, fy - 0.070, -0.040), 0.006, 12), gal, parent=el)
  el.rotation_euler = (math.radians(-35), 0, 0)
  finish_static(parts); info['parts'] += ['roof frame', 'rubber pads', 'ballast', 'struts', 'mast', 'azimuth sleeve', 'elevation pivot', 'dish', 'feed arm', 'LNB']
  use_point('pan', (0, -0.3, 1.0), 'turn', target='azimuth')
  use_point('tilt', (0, -0.4, 1.0), 'turn', target='elevation')
  use_point('aim', (0, -1.2, 1.6), 'aim', target=ID + '_elevation_dish', facing=None, signal='satellite', band='Ku')
  # coax cable coiled on the roof beside the frame; the receiver still boxed
  cm = plastic('coax black', (0.03, 0.03, 0.03), 0.6); r_ = 0.0035
  pts = [(0.62 + 0.11 * math.cos(t), -0.15 + 0.11 * math.sin(t), r_ + 0.0072 * (t / (2 * math.pi))) for t in np.linspace(0, 4 * math.pi * 0.98, 40)]
  c_cable('coax', 'coax cable 20 m with F plugs', [(p[0], p[1], r_ if p[2] < r_ + 0.004 else p[2]) for p in pts][:20] + [(0.62 + 0.11, 0.05, r_), (0.62, 0.2, r_)], r_, cm, ['f_connector'],
          ends=((1, 0.012, 0.030, 0.012, gal),), port='f_connector')
  n = content('receiver', 'satellite receiver with remote, in its carton', 'tool', ['unpack', 'plug_in', 'watch'], ROOT, (0.80, 0.40, 0.0), (0, 0, 0.3))   # clear of the frame's corner pad (bottoms shared the roof plane)
  mesh_obj(n.name + '_carton', bm_box(0.30, 0.22, 0.08, (0, 0, 0.04), bevel=0.004), mat_once('sdbox', lambda: flat_mat('carton kraft card', (0.46, 0.34, 0.21), rough=0.85, spec=0.3)), parent=n)
  KIND = 'device'; era_meta(era='VII', type='satellite_dish', mass_kg=95.0, dish_m=0.8, band='Ku', features=['azimuth', 'elevation', 'lnb', 'ballast_mount'], sounds=['clamp_ratchet'], front=[0, -1], rest='roof')
R_['satellite_dish'] = satellite_dish

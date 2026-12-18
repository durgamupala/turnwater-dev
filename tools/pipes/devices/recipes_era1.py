# Era I tools (exec'd by devices/make.py): first-release priority (catalog 'tools', P1). Stone, wood, bone, sinew and
# pitch only, as the first people of Veyra had them. Each lies at rest on the ground the way it is put down. The hand
# axe and fire stones stay with props/assemble.py (asset thread).
# Helpers here are prefixed _e1_: every recipes_*.py file runs in ONE namespace, so a same-named helper in another file
# silently replaces this one (recipes_tools._wood took over _wood here once).

def _e1_flint(name='flint'):
  if name == 'grey flint': return mat_once(name, lambda: scan_mat(name + ' knapped', 'rock_boulder_dry', '1k', rough_min=0.38, sat=0.25, target=(0.20, 0.195, 0.19), spec=0.22))   # sickle teeth: 18 Dec checked refs show dark grey flint insets (pale tiles read as plastic)
  return mat_once(name, lambda: scan_mat(name + ' knapped', 'rock_boulder_dry', '1k', rough_min=0.38, sat=0.45, target=(0.30, 0.27, 0.235), spec=0.18))   # fresh flint: waxy grey-brown (spec 0.4 exported as factor 0.8: wet film, glb_audit)
def _e1_bark(): return mat_once('twigbark', lambda: flat_mat('thin branch bark', (0.10, 0.08, 0.06), rough=0.8, spec=0.25))   # trunk bark scans at real tile size read as stripes on a 2 cm branch
def _e1_wood(): return mat_once('shaftwood', lambda: scan_mat('stripped ash wood', 'ash_veneer', '1k', rough_min=0.55, sat=0.85, tint=(0.74, 0.63, 0.50), spec=0.12))   # dev3b: bow stave read white, tops lost colour to sky sheen
def _e1_sinew(): return mat_once('sinew', lambda: flat_mat('dried sinew binding', (0.20, 0.13, 0.06), rough=0.45, spec=0.4))
def _e1_pitch(): return mat_once('pitch', lambda: flat_mat('birch tar pitch', (0.018, 0.015, 0.012), rough=0.35, spec=0.45))
def _e1_char(): return mat_once('char', lambda: flat_mat('charred wood', (0.025, 0.02, 0.018), rough=0.8, spec=0.2))
def _e1_bone(): return mat_once('bone', lambda: flat_mat('polished bone', (0.40, 0.34, 0.24), rough=0.5, spec=0.15))

def shaft(name, L, r0, r1, mat, z=None, bend=0.01, seg=16, tip=None, x0=0.0, parent=None):
  """a wooden shaft along +x: radius r0 at x0 to r1 at x0+L, a gentle natural bend, lying with its underside on z=0.
  tip=(len, end_r) tapers the last len metres to end_r (sharpened)."""
  rows = []; n = max(12, int(L / 0.04)); ph = rnd.uniform(0, 6.28)
  for j in range(n + 1):
    t = j / n; x = x0 + L * t; r = r0 + (r1 - r0) * t
    if tip and x > x0 + L - tip[0]: s = (x - (x0 + L - tip[0])) / tip[0]; r = r * (1 - s) + tip[1] * s
    r *= 1 + 0.03 * math.sin(t * 23 + ph)
    c = Vector((x, bend * L * math.sin(math.pi * t + ph * 0.1), (z if z is not None else r0)))
    rows.append(sec_ring(c, Vector((0, 1, 0)), Vector((0, 0, 1)), max(r, 0.0006), max(r, 0.0006), 2.0, seg))
  return mesh_obj(ID + '_' + name, bm_loft(rows), mat, grain=0, parent=parent)
def lashing(name, x0, x1, r, z, turns, mat, parent=None, cy=0.0):
  """sinew/thong wound around a joint: one helix tube"""
  pts = []; N = turns * 16
  for k in range(N + 1):
    t = k / N; a = 2 * math.pi * turns * t; pts.append(Vector((x0 + (x1 - x0) * t, cy + math.cos(a) * r, z + math.sin(a) * r)))
  return mesh_obj(ID + '_' + name, bm_tube(pts, 0.0011, 6), mat, parent=parent)
def knapped(name, L, W, T, mat, at=(0, 0, 0), base=0.15, scars=34, parent=None, tip_cut=0.0):
  """bifacial flint point along +x from at: leaf outline, lenticular section (sharp rim), flake scars struck from the
  rim on both faces (sphere dents meet in ridges, as conchoidal fracture does)"""
  NU, NV = 36, 14; bm = bmesh.new(); top = []; bot = []
  def hw(u): return W / 2 * max(0.0, math.sin(math.pi * (base + (1 - base - tip_cut) * u))) ** 0.8
  for i in range(NU + 1):
    u = i / NU; rt, rb = [], []
    for j in range(NV + 1):
      v = -1 + 2 * j / NV; x, y = L * u, v * hw(u); th = T / 2 * (1 - v * v) * max(0.0, math.sin(math.pi * (base + (1 - base - tip_cut) * u))) ** 0.6
      rt.append(Vector((x, y, th))); rb.append(Vector((x, y, -th)))
    top.append(rt); bot.append(rb)
  for sgn, G in ((1, top), (-1, bot)):   # flake scars
    for k in range(scars):
      u = rnd.uniform(0.05, 0.95); side = rnd.choice((-1, 1)); e = Vector((L * u, side * hw(u), 0)); Rs = L * rnd.uniform(0.10, 0.2)
      cen = e + Vector((0, -side * Rs * rnd.uniform(0.25, 0.5), sgn * (Rs + T * rnd.uniform(0.02, 0.1))))
      for row in G:
        for p in row:
          d = p - cen
          if d.length < Rs and d.z * sgn < 0: q = cen + d.normalized() * Rs; p.z = q.z if abs(q.z) < abs(p.z) else p.z
  V = [[bm.verts.new(p + Vector(at)) for p in r_] for r_ in top]; B = [[bm.verts.new(p + Vector(at)) for p in r_] for r_ in bot]
  for i in range(NU):
    for j in range(NV):
      bm.faces.new((V[i][j], V[i][j + 1], V[i + 1][j + 1], V[i + 1][j])); bm.faces.new((B[i][j], B[i + 1][j], B[i + 1][j + 1], B[i][j + 1]))
  for j in range(NV): bm.faces.new((V[0][j], B[0][j], B[0][j + 1], V[0][j + 1]))   # hafted base
  if tip_cut:   # blunt working end (end-scrapers): close it like the base
    for j in range(NV): bm.faces.new((V[NU][j], V[NU][j + 1], B[NU][j + 1], B[NU][j]))
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  o = mesh_obj(ID + '_' + name, bm, mat, parent=parent)
  for p in o.data.polygons: p.use_smooth = False
  return o

def hunting_spear():
  # hafted flint-tipped spear: 1.9 m ash shaft (26 mm at the grip, tapering both ways), 100 mm leaf point set in a
  # split fore-end with birch-tar pitch and a sinew lashing. Lies on the ground along x, point toward +x.
  global KIND; L = 1.9; r = 0.013; parts = []
  parts.append(shaft('shaft', L, 0.0115, 0.0105, _e1_wood(), z=r, bend=0.004))
  for v in parts[-1].data.vertices:   # swell to 26 mm around the grip (60 % from the tip)
    t = v.co.x / L; g = math.exp(-((t - 0.42) / 0.22) ** 2) * 0.0018; d = Vector((0, v.co.y - 0, v.co.z - r))
    if d.length > 1e-6: v.co = Vector((v.co.x, v.co.y + d.normalized().y * g, v.co.z + d.normalized().z * g))
  Lp, Wp, Tp = 0.100, 0.034, 0.0085
  parts.append(knapped('point', Lp, Wp, Tp, _e1_flint(), at=(L - 0.028, 0, r), base=0.12))
  parts.append(mesh_obj(ID + '_pitch', bm_loft([sec_ring((L - 0.045 + k * 0.006, 0, r), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0118 - 0.0008 * k + 0.0004 * math.sin(k * 2), 0.0112 - 0.0008 * k, 2.0, 16) for k in range(7)]), _e1_pitch()))
  parts.append(lashing('lashing', L - 0.050, L - 0.012, 0.0122, r, 9, _e1_sinew()))
  finish_static(parts); info['parts'] += ['shaft', 'point', 'pitch', 'lashing']
  tip = L - 0.028 + Lp
  tool_point('hold', (L * 0.42, 0, r), 'hold', grip_axis=[1, 0, 0], grip='overhand')
  tool_point('thrust', (tip, 0, r), 'thrust', tip=[tip, 0, r], dir=[1, 0, 0], max_mm=8)
  tool_point('throw', (L * 0.5, 0, r), 'throw', tip=[tip, 0, r], butt=[0, 0, r], balance=[0.35, 0.6])
  tool_point('cut', (L - 0.028 + Lp * 0.5, Wp / 2, r), 'cut', edge=[[L - 0.028 + Lp * 0.35, Wp * 0.43, r], [L - 0.028 + Lp * 0.75, Wp * 0.30, r]], blade_normal=[0, 0, 1], cut_dir=[0, 1, 0])
  KIND = 'tool'; era_meta(era='I', type='spear', stable_margin_m=0.005, mass_kg=1.1, front=[0, -1], rest='ground', note='hunting and defence tool, no gore')
R_['hunting_spear'] = hunting_spear

def digging_stick():
  # fire-hardened digging stick: 1.1 m hardwood, 38 mm thick, a chisel point charred hard in the fire; bark left on
  # the upper end where the hands do not wear it.
  global KIND; L = 1.1; r = 0.019; parts = []
  parts.append(shaft('stick', L - 0.13, r, r * 0.92, _e1_wood(), z=r, bend=0.012))
  parts.append(shaft('tip', 0.13, r * 0.92, r * 0.9, _e1_char(), z=r, bend=0.0, x0=L - 0.13 - 0.002, tip=(0.12, 0.0025)))
  for v in parts[-1].data.vertices:   # chisel: flatten the point top and bottom
    s = max(0.0, (v.co.x - (L - 0.13)) / 0.13); v.co.z = r + (v.co.z - r) * (1 - 0.55 * s)
  parts.append(shaft('bark', 0.30, r * 1.06, r * 1.02, _e1_bark(), z=r, bend=0.0, x0=0.0))
  finish_static(parts); info['parts'] += ['stick', 'charred tip', 'bark']
  tool_point('hold', (0.45, 0, r), 'hold', grip_axis=[1, 0, 0], grip='two hands')
  tool_point('dig', (L - 0.003, 0, r), 'dig', tip=[L - 0.0025, 0, r], dir=[1, 0, 0], max_mm=16)
  KIND = 'tool'; era_meta(era='I', type='digging_stick', stable_margin_m=0.005, mass_kg=0.9, front=[0, -1], rest='ground')
R_['digging_stick'] = digging_stick

def bow_drill():
  # friction fire kit: hearth board (split cedar, 300 x 70 x 18 mm) with two burned sockets and a cut notch, spindle
  # (220 mm, 22 mm), bow (curved branch 600 mm with bark) strung with a rawhide thong, palm-sized bearing stone with a
  # worn socket, and a tinder nest of dry grass and shredded bark.
  global KIND; parts = []
  board = mat_once('board', lambda: scan_mat('split cedar board', 'japanese_cedar_planks', '1k', rough_min=0.6, sat=0.5, tint=(0.85, 0.80, 0.75), spec=0.25))
  parts.append(mesh_obj(ID + '_board', bm_box(0.30, 0.07, 0.018, (0, 0, 0.009), bevel=0.003, seg=2), board, grain=0))
  for k, x in enumerate((-0.07, 0.02)):   # burned sockets (charred cups) and the notch below the used one
    s = bm_lathe([(0, 0.0128), (0.011, 0.0175), (0.0125, 0.0182), (0, 0.0182)], 24); bmesh.ops.translate(s, verts=s.verts, vec=(x, 0.012, 0)); parts.append(mesh_obj(ID + '_socket%d' % k, s, _e1_char()))
  parts.append(mesh_obj(ID + '_notch', bm_box(0.010, 0.024, 0.0006, (0.02, 0.026, 0.0182)), _e1_char()))
  sp = node('spindle', (0.0, -0.10, 0.011), {'use': 'spin', 'joint': 'spin', 'axis': [1, 0, 0], 'driven_by': 'use_hold'})
  b_ = bm_lathe([(0, -0.11), (0.006, -0.105), (0.011, -0.085), (0.011, 0.085), (0.006, 0.105), (0, 0.11)], 20)
  for v in b_.verts: v.co = Vector((v.co.z, v.co.y, v.co.x))
  mesh_obj(sp.name + '_rod', b_, _e1_wood(), parent=sp)
  # bow: a gently curved branch, thong tied end to end
  bw = node('bow', (0, 0.12, 0), {'use': 'hold', 'joint': 'none'})
  rows = []; Lb = 0.6; rb = 0.011
  for j in range(25):
    t = j / 24; x = -Lb / 2 + Lb * t; y = 0.06 * math.sin(math.pi * t); rows.append(sec_ring((x, y, rb * (1 - 0.25 * t)), Vector((0, 1, 0)), Vector((0, 0, 1)), rb * (1 - 0.25 * t), rb * (1 - 0.25 * t), 2.0, 14))
  mesh_obj(bw.name + '_stave', bm_loft(rows), _e1_bark(), parent=bw)
  thong = mat_once('thong', lambda: flat_mat('rawhide thong', (0.36, 0.26, 0.17), rough=0.7, spec=0.3))
  mesh_obj(bw.name + '_thong', bm_tube([Vector((-Lb / 2 + 0.01, 0.004, 0.0105)), Vector((0, -0.004, 0.0025)), Vector((Lb / 2 - 0.01, 0.004, 0.0085))], 0.0022, 8), thong, parent=bw)
  st = node('bearing', (0.20, -0.07, 0), {'use': 'hold', 'joint': 'none', 'note': 'presses the spindle top'})
  bb = bmesh.new(); bmesh.ops.create_icosphere(bb, subdivisions=4, radius=0.5)
  for v in bb.verts: c = v.co.copy(); c *= 1 + 0.06 * noise.noise(c * 3 + Vector((SEED, 0, 0))); v.co = Vector((c.x * 0.075, c.y * 0.055, (c.z + 0.5) * 0.032))
  mesh_obj(st.name + '_stone', bb, mat_once('bstone', lambda: scan_mat('bearing stone', 'rock_boulder_dry', '1k', rough_min=0.55, sat=0.5, target=(0.33, 0.31, 0.28), spec=0.3)), parent=st)
  finish_static(parts); info['parts'] += ['board', 'sockets', 'notch', 'spindle', 'bow', 'bearing']
  use_point('hold', (0, 0.12 + 0.06, rb), 'hold', grip_axis=[1, 0, 0], grip='bow')
  use_point('spin', (0, -0.10, 0.011), 'spin', target='spindle', bow='bow')
  use_point('light', (0.02, 0.012, 0.0182), 'light', ember_at=ID + '_notch', tinder='tinder')
  n = content('tinder', 'tinder nest (dry grass, shredded bark)', 'tool', ['hold', 'blow', 'light'], ROOT, (-0.22, -0.05, 0.0), burns_s=40)
  grass = mat_once('grass', lambda: flat_mat('dry grass', (0.22, 0.17, 0.09), rough=0.85, spec=0.2)); g = bmesh.new()
  for k in range(70):
    a0 = rnd.uniform(0, 6.28); r0 = rnd.uniform(0.02, 0.045); pts = []
    for s_ in range(6):
      a = a0 + s_ * 0.35; rr = r0 + 0.004 * math.sin(s_ + k); pts.append(Vector((math.cos(a) * rr, math.sin(a) * rr, 0.0012 + 0.006 * s_ / 5 * rnd.uniform(0.5, 1.0) + (0.004 if k > 35 else 0))))
    bm_merge(g, bm_tube(pts, 0.0011, 4))
  mesh_obj(n.name + '_nest', g, grass, parent=n)
  KIND = 'tool'; era_meta(era='I', type='fire_drill', mass_kg=0.9, front=[0, -1], rest='ground')
R_['bow_drill'] = bow_drill

def hide_scraper():
  # hafted end-scraper for working hides: a thick flint flake with a steep rounded working edge set in a 140 mm wooden
  # handle with pitch and sinew; with it a polished bone awl for piercing the hide to sew.
  global KIND; parts = []; r = 0.014; Lh = 0.14
  parts.append(shaft('handle', Lh, r, r * 0.95, _e1_wood(), z=r, bend=0.0))
  fl = knapped('flake', 0.055, 0.032, 0.012, _e1_flint(), at=(Lh - 0.022, 0, r), base=0.35, scars=12, tip_cut=0.3)   # steep, blunt, convex working end
  parts.append(fl)
  parts.append(mesh_obj(ID + '_pitch', bm_loft([sec_ring((Lh - 0.028 + k * 0.005, 0, r), Vector((0, 1, 0)), Vector((0, 0, 1)), 0.0148 - 0.001 * k, 0.0145 - 0.001 * k, 2.0, 16) for k in range(6)]), _e1_pitch()))
  parts.append(lashing('lashing', Lh - 0.034, Lh - 0.006, 0.0152, r, 7, _e1_sinew()))
  finish_static(parts); info['parts'] += ['handle', 'flake', 'pitch', 'lashing']
  tool_point('hold', (0.05, 0, r), 'hold', grip_axis=[1, 0, 0], grip='power')
  tool_point('scrape', (Lh - 0.022 + 0.055, 0, r), 'scrape', edge_angle_deg=70)
  n = content('awl', 'bone awl', 'tool', ['hold', 'pierce', 'sew'], ROOT, (0.03, -0.06, 0.0), (0, 0, 0.25))
  a = bm_lathe([(0, 0.0), (0.0055, 0.004), (0.0065, 0.03), (0.0045, 0.07), (0.0012, 0.105), (0, 0.11)], 16)
  for v in a.verts: v.co = Vector((v.co.z, v.co.y, v.co.x + 0.0062))
  mesh_obj(n.name + '_bone', a, _e1_bone(), parent=n)
  c_use(n, 'pierce', (0.11, 0, 0.0062), tip=[0.11, 0, 0.0062])
  KIND = 'tool'; era_meta(era='I', type='scraper', mass_kg=0.15, front=[0, -1], rest='ground')
R_['hide_scraper'] = hide_scraper

def throwing_stick():
  # hunting throwing stick: a naturally bent hardwood limb shaved flat, 620 mm along the bend, 45 x 14 mm lens section,
  # bend about 130 deg; thrown spinning at small game. Lies flat.
  global KIND; parts = []; R = 0.70; a0, a1 = math.radians(-25), math.radians(25); rows = []
  for j in range(41):
    t = j / 40; a = a0 + (a1 - a0) * t; c = Vector((R * math.sin(a), R * (1 - math.cos(a)), 0.0072)); tan = Vector((math.cos(a), math.sin(a), 0)); nrm = Vector((-math.sin(a), math.cos(a), 0))
    w = 0.0225 * (1 - 0.35 * abs(2 * t - 1) ** 2); th = 0.0072 * (1 - 0.3 * abs(2 * t - 1) ** 2)
    if t < 0.03 or t > 0.97: w *= 0.6; th *= 0.7
    rows.append(sec_ring(c, nrm, Vector((0, 0, 1)), w, th, 2.0, 20))
  parts.append(mesh_obj(ID + '_stick', bm_loft(rows), _e1_wood(), grain=0))
  finish_static(parts); info['parts'] += ['stick']
  e0 = Vector((R * math.sin(a0), R * (1 - math.cos(a0)), 0.0072)); e1 = Vector((R * math.sin(a1), R * (1 - math.cos(a1)), 0.0072))
  ah = a0 + (a1 - a0) * 0.1; tool_point('hold', (R * math.sin(ah), R * (1 - math.cos(ah)), 0.0072), 'hold', grip_axis=[math.cos(ah), math.sin(ah), 0], grip='throw')   # on the arc, 10 % in from one end
  tool_point('throw', (0, 0.01, 0.0072), 'throw', tip=list(e1), butt=list(e0), balance=[0.35, 0.65], spin=True)
  KIND = 'tool'; era_meta(era='I', type='throwing_stick', stable_margin_m=0.005, mass_kg=0.35, front=[0, -1], rest='ground')
R_['throwing_stick'] = throwing_stick

def hunting_bow():
  # self bow (era II): 1.55 m ash stave, D section, 32 mm at the grip tapering to 12 mm nocks, sinew string, unstrung
  # wrap at the grip; three reed arrows with small flint heads and split-feather fletching lie beside it.
  global KIND; parts = []; L = 1.55; rows = []
  for j in range(61):
    t = j / 60; x = -L / 2 + L * t; s = abs(2 * t - 1); y = 0.07 * (1 - (2 * t - 1) ** 2)   # braced curve
    w = 0.016 * (1 - 0.62 * s ** 1.3) if s > 0.08 else 0.016; th = 0.0105 * (1 - 0.45 * s) if s > 0.08 else 0.0135
    rows.append(sec_ring((x, y, w), Vector((0, 1, 0)), Vector((0, 0, 1)), th, w, 2.4, 18))
  parts.append(mesh_obj(ID + '_stave', bm_loft(rows), _e1_wood(), grain=0))
  parts.append(lashing('grip', -0.05, 0.05, 0.0175, 0.016, 14, mat_once('gripwrap', lambda: flat_mat('rawhide grip wrap', (0.30, 0.21, 0.13), rough=0.7, spec=0.3)), cy=0.07))
  sw = 0.0015; tipz = 0.016 * 0.38
  parts.append(mesh_obj(ID + '_string', bm_tube([Vector((-L / 2 + 0.03, 0.002, tipz)), Vector((L / 2 - 0.03, 0.002, tipz))], sw, 6), _e1_sinew()))
  finish_static(parts); info['parts'] += ['stave', 'grip wrap', 'string']
  use_point('hold', (0, 0.07, 0.016), 'hold', grip_axis=[1, 0, 0], grip='bow hand')
  use_point('draw', (0, 0.002, tipz), 'draw', target=ID + '_string', draw_m=0.65, draw_weight_kg=20)
  use_point('shoot', (0, 0.07, 0.03), 'shoot', arrows='arrow')
  for k in range(3):
    y0 = -0.06 - k * 0.03; n = content('arrow%d' % k, 'reed arrow with flint head', 'tool', ['nock', 'shoot', 'retrieve'], ROOT, (-0.36 + k * 0.03, y0, 0.0035), (0, 0, 0.03 * (k - 1)))
    ra = 0.0042
    mesh_obj(n.name + '_shaft', bm_tube([Vector((0, 0, ra)), Vector((0.76, 0, ra))], ra, 10), mat_once('reed', lambda: flat_mat('reed shaft', (0.26, 0.20, 0.11), rough=0.6, spec=0.15)), parent=n)
    knapped('arrowhead%d' % k, 0.028, 0.014, 0.004, _e1_flint(), at=(0.755, 0, ra), base=0.1, scars=8, parent=n)
    for v_ in range(3):   # fletching: three split-feather vanes
      # cock vane up: the arrow lies on two vanes, not one stabbed into the ground
      a = 2 * math.pi * v_ / 3 + math.pi / 2; nrm = Vector((0, math.cos(a), math.sin(a)))
      vb = bm_extrude_outline([(0.03, 0.0), (0.14, 0.0), (0.13, 0.011), (0.05, 0.009)], -0.0003, 0.0003)
      for vv in vb.verts: p_ = vv.co.copy(); vv.co = Vector((p_.x, 0, ra)) + nrm * (ra + p_.y) + Vector((0, -nrm.z, nrm.y)) * p_.z
      bmesh.ops.recalc_face_normals(vb, faces=vb.faces[:])
      mesh_obj(n.name + '_vane%d' % v_, vb, mat_once('feather', lambda: flat_mat('split feather', (0.12, 0.10, 0.08), rough=0.7, spec=0.3)), parent=n)
  KIND = 'tool'; era_meta(era='II', type='bow', stable_margin_m=0.005, mass_kg=0.6, front=[0, -1], rest='ground', note='hunting tool, no gore')
R_['hunting_bow'] = hunting_bow

def flint_sickle():
  # harvest sickle (era II, first farmers), 18 Dec RETHINK on checked refs (MET 09.180.1605, Cycladic/Gaziantep
  # reconstructions): a flat wooden board cut to a deep crescent, a straight grip with a hooked knob at its top, and a
  # row of flint teeth set in black bitumen along the concave INNER edge. Cut by pulling the crescent toward you.
  # Lies flat on its side (board face down).
  global KIND; parts = []; S = 1.25; T_ = 0.017
  C = Vector((0.155 * S, 0.12 * S, 0)); rin = 0.11 * S
  def dr(a): return Vector((math.cos(math.radians(a)), math.sin(math.radians(a)), 0))
  def w(a): return (0.0015 + 0.0355 * max(0.0, (385 - a) / 220) ** 0.8) * S   # 18 Dec sheet: real tips run out to a fine claw point
  def ri(a): return rin * (1 - 0.10 * max(0.0, (a - 330) / 55) ** 1.6)   # and hook inward at the end
  K = Vector((0.042 * S, 0.207 * S, 0)); rk = 0.024 * S
  out = [(0.004 * S, 0.08 * S), (0.0, 0.19 * S)]
  for k in range(1, 12):   # hooked knob at the grip top, curling over toward the crescent
    t = math.radians(180 - 250 * k / 11); out.append((K.x + rk * math.cos(t), K.y + rk * math.sin(t)))
  out += [(K.x + 0.004 * S, K.y - 0.012 * S), (0.047 * S, 0.172 * S)]   # the hook's lip turns back down toward the grip
  for k in range(45):      # inner (concave) edge, grip to tip
    a = 165 + 220 * k / 44; q = C + dr(a) * ri(a); out.append((q.x, q.y))
  for k in range(44, -1, -1):   # outer edge back from the tip
    a = 200 + 185 * k / 44; q = C + dr(a) * (ri(a) + w(a)); out.append((q.x, q.y))
  bb = bm_extrude_outline(out, 0.0, T_); bb.normal_update(); bmesh.ops.recalc_face_normals(bb, faces=bb.faces[:])
  ed = [e for e in bb.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and len(e.link_faces) == 2 and e.calc_face_angle(0.0) > 0.6]
  bmesh.ops.bevel(bb, geom=ed, offset=0.0035, segments=3, affect='EDGES', profile=0.5, clamp_overlap=True)
  hw_ = mat_once('sicklehaft', lambda: scan_mat('aged ash haft', 'ash_veneer', '1k', rough_min=0.55, sat=0.5, tint=(0.52, 0.42, 0.33), spec=0.12))
  parts.append(mesh_obj(ID + '_haft', bb, hw_))
  # bitumen bed along the inner edge, flint teeth standing out of it toward the crescent's centre
  # 18 Dec sheet: on the real ones a WIDE crumbly grey-black bitumen band wraps the inner edge and the teeth barely
  # show out of it (ours read as a row of black tiles)
  tr = []
  for j_, a in enumerate(np.linspace(196, 356, 64)):
    ry = 0.0105 + 0.0012 * math.sin(j_ * 1.7) + 0.0008 * math.sin(j_ * 4.3); tr.append(sec_ring(C + dr(a) * (ri(a) + 0.0035), dr(a), Vector((0, 0, 1)), ry, T_ / 2 + 0.0011, 2.6, 16))
  tr = [[v + Vector((0, 0, T_ / 2)) for v in ring] for ring in tr]
  bit = mat_once('bitumen', lambda: flat_mat('aged bitumen pitch crust', (0.042, 0.040, 0.037), rough=0.78, spec=0.3, bump=3.0))
  parts.append(mesh_obj(ID + '_tar', bm_loft(tr), bit))
  edges = []
  for k in range(15):   # small teeth, a serrated row standing a few mm out of the bitumen
    a = 202 + 10.5 * k; q = C + dr(a) * (ri(a) - 0.0045); tg = Vector((-math.sin(math.radians(a)), math.cos(math.radians(a)), 0))
    o = knapped('blade%d' % k, 0.026, 0.016, 0.0040, _e1_flint('grey flint'), at=(0, 0, 0), base=0.3, scars=7, tip_cut=0.25)
    M = Matrix.Translation(q + Vector((0, 0, T_ / 2)) - tg * 0.013) @ Matrix.Rotation(math.atan2(tg.y, tg.x) + math.radians(5 * ((-1) ** k)), 4, 'Z')
    o.data.transform(M); parts.append(o); edges.append(C + dr(a) * (ri(a) - 0.0122) + Vector((0, 0, T_ / 2)))
  parts = [weld(parts)]   # teeth set in bitumen in the board: one rigid solid
  finish_static(parts); info['parts'] += ['haft', 'blades', 'tar']
  tool_point('hold', (0.022 * S, 0.12 * S, T_ / 2), 'hold', grip_axis=[0, 1, 0], grip='power')
  m0, m1 = edges[6], edges[8]; mid = (m0 + m1) / 2; cdir = (C + Vector((0, 0, T_ / 2)) - mid).normalized()
  tool_point('cut', tuple(edges[7]), 'cut', edge=[list(m0), list(m1)], blade_normal=[0, 0, 1], cut_dir=list(cdir), pull_stroke=True)
  tool_point('reap', tuple(edges[7]), 'reap', crop='grain stalks')
  KIND = 'tool'; era_meta(era='II', type='sickle', stable_margin_m=0.005, mass_kg=0.35, front=[0, -1], rest='ground')
R_['flint_sickle'] = flint_sickle

# What belongs IN or WITH a household item (owner 11 Dec: fridge stocked with drinkable water, milk, juice and food;
# every thing usable in its own real way). exec'd by make.py inside its namespace (uses its helpers and ROOT/ID).
# Each content is its own node  ID_c_<name>  tw {"content": true, "kind": drink|food|tool|ingredient, "uses": [...]}
# with its own moving parts (cap: joint twist, lid: hinge/lift/peel) and use points  <node>_use_<verb>.
# Root tw gets  contents: [{id, name, kind, uses, node, ...}]  which qa/use_gate.py checks against item_requirements.
# Packaging prints come from labels.py (original, no brands); the shapes and sizes are the common real ones.
CONTENTS = []; _MC = {}
LABELS = os.environ.get('LABELS', os.path.join(CACHE, 'labels'))
def _label_file(nm):
  p = os.path.join(LABELS, nm + '.png')
  if not os.path.exists(p):
    import subprocess
    subprocess.run([os.environ.get('PY3', 'python3'), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'labels.py'), LABELS], check=False)
  return p
def mat_once(key, fn):
  if key not in _MC: _MC[key] = fn()
  return _MC[key]
def label_mat(name, nm, rough=0.45, spec=0.4):
  m, nt, bs = _img_mat(name); m['tile'] = 1.0; im = bpy.data.images.load(_label_file(nm)); im.pack()
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs['Base Color'])
  bs.inputs['Roughness'].default_value = rough; bs.inputs['Specular IOR Level'].default_value = spec; return m
def cyl_uv(bm, z0, z1, u_scale=1.0):
  """wrap label: u = angle around z, v = height between z0 and z1 (seam-safe per face)"""
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    us = [(math.atan2(l.vert.co.y, l.vert.co.x) / (2 * math.pi)) % 1.0 for l in f.loops]
    if max(us) - min(us) > 0.5: us = [u + 1 if u < 0.5 else u for u in us]
    for l, u in zip(f.loops, us): l[uvl].uv = (u * u_scale, min(1.0, max(0.0, (l.vert.co.z - z0) / (z1 - z0))))
def planar_uv(bm, sx, sy, ox=0.0, oy=0.0):
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / sx + ox, l.vert.co.y / sy + oy)
def content(nm, name, kind, uses, parent, loc, rot=(0, 0, 0), **kw):
  node = empty(ID + '_c_' + nm, loc, parent, None); node.rotation_euler = rot
  d = dict(content=True, id=nm, name=name, kind=kind, uses=uses); d.update(kw); node['tw'] = json.dumps(d)
  CONTENTS.append(dict(id=nm, name=name, kind=kind, uses=uses, node=node.name, **kw)); return node
def c_use(node, verb, loc, **kw):
  d = {'use': verb, 'content': node.name}; d.update(kw); return empty(node.name + '_use_' + verb, loc, node, d)

# ---- materials (shared)
def m_pet(): return flat_mat('bottle clear plastic glass', (0.92, 0.96, 0.98), rough=0.05, spec=0.5, transmission=1.0)
def m_water(): return flat_mat('drinking water glass', (0.95, 0.98, 1.0), rough=0.02, spec=0.5, transmission=1.0)
def m_cap(rgb): return flat_mat('cap plastic %.2f' % rgb[0], rgb, rough=0.4, spec=0.4)
def m_ceramic(): return flat_mat('ceramic glaze', (0.90, 0.89, 0.86), rough=0.22, spec=0.5)

# ---- drinks
def c_bottle(nm, parent, loc, litres=1.0):
  """PET still-water bottle: clear body with grip waist, wrap label, ribbed screw cap (twist off), water inside."""
  s = (litres / 1.0) ** (1 / 3); R = 0.04 * s; H = 0.27 * s
  n = content(nm, 'still water bottle %.1f L' % litres, 'drink', ['open', 'pour', 'drink'], parent, loc, liquid='water', volume_l=litres, close='screw cap')
  prof = [(0, 0.003), (R * 0.6, 0.0), (R * 0.93, 0.004), (R, 0.014), (R, 0.06 * s), (R * 0.93, 0.075 * s), (R, 0.09 * s), (R, 0.17 * s), (R * 0.9, 0.2 * s), (R * 0.6, 0.235 * s), (0.0145, H - 0.016), (0.0145, H)]
  mesh_obj(n.name + '_body', bm_lathe(prof, 48), mat_once('pet', m_pet), parent=n)
  wl = [(0, 0.004), (R * 0.9, 0.004)] + [(r_ * 0.95, z_) for r_, z_ in prof[3:8]] + [(R * 0.94, 0.175 * s), (0, 0.175 * s)]
  wl = [(r_, z_) for r_, z_ in wl if z_ <= 0.175 * s]; wl = wl[:2] + [p for p in wl[2:] if p[1] > 0.004]
  mesh_obj(n.name + '_water', bm_lathe(wl, 40), mat_once('water', m_water), parent=n)
  lb = bm_lathe([(R + 0.0006, 0.095 * s), (R + 0.0006, 0.165 * s)], 64); cyl_uv(lb, 0.095 * s, 0.165 * s)
  mesh_obj(n.name + '_label', lb, mat_once('water_label', lambda: label_mat('water label print', 'water_label')), parent=n, uv=False)
  cap = empty(n.name + '_cap', (0, 0, H - 0.012), n, {'use': 'open', 'joint': 'twist', 'axis': [0, 0, 1], 'open_deg': 720, 'detach': True, 'thread_mm': 3})
  mesh_obj(cap.name + '_shell', bm_lathe([(0, 0.016), (0.0147, 0.016), (0.0147, 0.0), (0.0155, 0), (0.0158, 0.003), (0.0158, 0.016), (0.0148, 0.0185), (0, 0.0185)], 40, rfun=lambda t, z, r: r * (1 + 0.025 * (math.cos(t * 40) > 0)) if 0.003 < z < 0.016 else r), mat_once('capb', lambda: m_cap((0.08, 0.25, 0.62))), parent=cap)
  c_use(n, 'pour', (0, 0, H)); c_use(n, 'drink', (0, 0, H)); c_use(n, 'hold', (0, 0, 0.13 * s), grip='one_hand'); return n

def c_carton(nm, label, liquid, name, parent, loc, rot=(0, 0, 0), cap_rgb=(0.9, 0.9, 0.9)):
  """1 L gable-top carton: printed board panels, sealed fin, screw cap on the front slope."""
  a = 0.07; Hb = 0.195; Hg = 0.03; h = a / 2; fw = 2048 / 2112; m = mat_once(label, lambda: label_mat(label + ' board print', label, rough=0.5, spec=0.35))
  n = content(nm, name, 'drink', ['open', 'pour', 'drink'], parent, loc, rot, liquid=liquid, volume_l=1.0, close='screw cap')
  bm = bmesh.new(); uvl = bm.loops.layers.uv.verify(); C = [(-h, -h), (h, -h), (h, h), (-h, h)]
  def face(vs, uvs):
    f = bm.faces.new([bm.verts.new(v) for v in vs])
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
  for p in range(4):
    (x0, y0_), (x1, y1_) = C[p], C[(p + 1) % 4]
    face([(x0, y0_, 0), (x1, y1_, 0), (x1, y1_, Hb), (x0, y0_, Hb)], [(p / 4 * fw, 0.0), ((p + 1) / 4 * fw, 0.0), ((p + 1) / 4 * fw, 0.875), (p / 4 * fw, 0.875)])
  face([(-h, h, 0), (h, h, 0), (h, -h, 0), (-h, -h, 0)], [(0.98, 0.0), (0.99, 0.0), (0.99, 0.01), (0.98, 0.01)])
  face([(-h, -h, Hb), (h, -h, Hb), (h, 0, Hb + Hg), (-h, 0, Hb + Hg)], [(0.02, 0.885), (0.45, 0.885), (0.45, 0.99), (0.02, 0.99)])
  face([(h, h, Hb), (-h, h, Hb), (-h, 0, Hb + Hg), (h, 0, Hb + Hg)], [(0.5, 0.885), (0.93, 0.885), (0.93, 0.99), (0.5, 0.99)])
  face([(h, -h, Hb), (h, h, Hb), (h, 0, Hb + Hg)], [(0.3, 0.9), (0.4, 0.9), (0.35, 0.99)])
  face([(-h, h, Hb), (-h, -h, Hb), (-h, 0, Hb + Hg)], [(0.3, 0.9), (0.4, 0.9), (0.35, 0.99)])
  fin = bm_box(a - 0.002, 0.004, 0.012, (0, 0, Hb + Hg + 0.006)); uv2 = fin.loops.layers.uv.verify()
  for f in fin.faces:
    for l in f.loops: l[uv2].uv = (0.2 + l.vert.co.x * 0.5, 0.95)
  bm_merge(bm, fin)
  for e in bm.edges: e.smooth = False
  mesh_obj(n.name + '_board', bm, m, parent=n, uv=False, smooth=False)
  th = math.atan2(Hg, h)
  cap = empty(n.name + '_cap', (0.012, -h / 2, Hb + Hg / 2), n, {'use': 'open', 'joint': 'twist', 'axis': [0, 0, 1], 'open_deg': 540, 'detach': True})
  cap.rotation_euler = (th, 0, 0)
  mesh_obj(cap.name + '_shell', bm_lathe([(0, 0), (0.014, 0), (0.0142, 0.012), (0.013, 0.014), (0, 0.014)], 32, rfun=lambda t, z, r: r * (1 + 0.02 * (math.cos(t * 30) > 0)) if 0.002 < z < 0.011 else r), mat_once('capc%.2f' % cap_rgb[0], lambda: m_cap(cap_rgb)), parent=cap)
  c_use(n, 'pour', (0.012, -h / 2, Hb + Hg)); c_use(n, 'drink', (0.012, -h / 2, Hb + Hg)); c_use(n, 'hold', (0, 0, 0.1), grip='one_hand'); return n

# ---- food
def egg_bm(L=0.057, W=0.044, seg=24, rows=14):
  prof = []
  for i in range(rows + 1):
    t = math.pi * i / rows; z = L / 2 * (1 - math.cos(t)); r = W / 2 * math.sin(t) * (1 - 0.09 * math.cos(t))
    prof.append((r if 0 < i < rows else 0.0, z))
  return bm_lathe(prof, seg)
def c_eggs(nm, parent, loc, rot=(0, 0, 0)):
  """six eggs in a moulded-pulp box; the lid hinges open at the back edge"""
  n = content(nm, 'box of six eggs', 'food', ['open', 'crack', 'cook', 'eat'], parent, loc, rot, count=6, keep='cold')
  pulp = mat_once('pulp', lambda: label_mat('egg box moulded pulp', 'egg_box', rough=0.85, spec=0.2))
  Lx, Ly, Hz = 0.16, 0.105, 0.04
  tray = bmesh.new()
  for (sx, sy, sz, c_) in ((Lx, Ly, 0.004, (0, 0, 0.002)), (Lx, 0.004, Hz, (0, -Ly / 2, Hz / 2)), (Lx, 0.004, Hz, (0, Ly / 2, Hz / 2)), (0.004, Ly, Hz, (-Lx / 2, 0, Hz / 2)), (0.004, Ly, Hz, (Lx / 2, 0, Hz / 2))):
    bm_merge(tray, bm_box(sx, sy, sz, c_, bevel=0.0015))
  for i in range(3):
    for j in range(2):
      cup = bm_lathe([(0.0, 0.004), (0.016, 0.006), (0.021, 0.02), (0.0225, 0.03)], 20); bmesh.ops.translate(cup, verts=cup.verts, vec=((i - 1) * 0.05, (j - 0.5) * 0.05, 0)); bm_merge(tray, cup)
  planar_uv(tray, 0.6, 0.3); mesh_obj(n.name + '_tray', tray, pulp, parent=n, uv=False)
  shell = mat_once('eggshell', lambda: flat_mat('egg shell', (0.70, 0.50, 0.34), rough=0.55, spec=0.35))
  for i in range(3):
    for j in range(2):
      e = egg_bm(); mesh_obj(n.name + '_egg%d' % (i * 2 + j), e, shell, parent=n).location = ((i - 1) * 0.05 + rnd.uniform(-0.002, 0.002), (j - 0.5) * 0.05, 0.012)
  lid = empty(n.name + '_lid', (0, Ly / 2, Hz), n, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'open_deg': 115})
  lb = bm_box(Lx + 0.004, Ly + 0.004, 0.028, (0, -Ly / 2, 0.014), bevel=0.01, seg=3)
  bmesh.ops.delete(lb, geom=[f for f in lb.faces if f.calc_center_median().z < 0.002 and abs(f.normal.z) > 0.9], context='FACES')
  planar_uv(lb, Lx * 1.6, Ly * 2.2, 0.5, 0.5); mesh_obj(lid.name + '_shell', lb, pulp, parent=lid, uv=False)
  lid.rotation_euler = (math.radians(-100), 0, 0)   # shown open: you can see the eggs (game closes it)
  return n
def c_cheese(nm, parent, loc, rot=(0, 0, 0)):
  """wedge cut from a hard cheese wheel: pale paste, waxed rind on the curved back"""
  n = content(nm, 'wedge of hard cheese', 'food', ['cut', 'slice', 'eat'], parent, loc, rot, keep='cold')
  paste = mat_once('cheese', lambda: flat_mat('cheese paste', (0.93, 0.80, 0.46), rough=0.6, spec=0.3)); rind = mat_once('rind', lambda: flat_mat('cheese rind wax', (0.80, 0.55, 0.12), rough=0.45, spec=0.4))
  R, H, ang = 0.11, 0.06, math.radians(38); bm = bmesh.new(); seg = 10
  bot = [bm.verts.new((0, 0, 0))] + [bm.verts.new((R * math.cos(ang * k / seg - ang / 2), R * math.sin(ang * k / seg - ang / 2), 0)) for k in range(seg + 1)]
  top = [bm.verts.new((v.co.x, v.co.y, H)) for v in bot]
  bm.faces.new(bot[::-1]); bm.faces.new(top)
  for k in range(len(bot)):
    k2 = (k + 1) % len(bot); f = bm.faces.new((bot[k], bot[k2], top[k2], top[k])); f.material_index = 1 if 0 < k < len(bot) - 1 else 0
  for v in bm.verts:   # slightly slumped, hand-cut
    v.co.z += 0.002 * noise.noise(Vector((v.co.x * 40, v.co.y * 40, 3)))
  mesh_obj(n.name + '_wedge', bm, paste, parent=n, mats=[paste, rind], smooth=False)
  c_use(n, 'cut', (R * 0.5, 0, H)); return n
def c_butter(nm, parent, loc, rot=(0, 0, 0)):
  """block of butter in a ceramic dish with a lift-off cover"""
  n = content(nm, 'block of butter in a covered dish', 'food', ['open', 'spread', 'eat'], parent, loc, rot, keep='cold')
  cer = mat_once('ceramic', m_ceramic); but = mat_once('butter', lambda: flat_mat('butter food', (0.40, 0.26, 0.05), rough=0.5, spec=0.35))
  mesh_obj(n.name + '_dish', bm_box(0.13, 0.082, 0.012, (0, 0, 0.006), bevel=0.005, seg=3), cer, parent=n)
  b = bm_box(0.085, 0.052, 0.03, (0, 0, 0.027), bevel=0.003, seg=2)
  for v in b.verts:
    if v.co.z > 0.04 and v.co.x > 0.015: v.co.z -= 0.006 * (v.co.x - 0.015) / 0.028   # knife-scraped end
  mesh_obj(n.name + '_block', b, but, parent=n)
  cov = empty(n.name + '_cover', (0, 0, 0.012), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'lift_m': 0.08})
  cb = bm_box(0.115, 0.072, 0.045, (0, 0, 0.0225), bevel=0.012, seg=4); bmesh.ops.delete(cb, geom=[f for f in cb.faces if f.calc_center_median().z < 0.002], context='FACES')
  mesh_obj(cov.name + '_shell', cb, cer, parent=cov)
  mesh_obj(cov.name + '_knob', bm_lathe([(0, 0.045), (0.012, 0.045), (0.013, 0.053), (0, 0.057)], 20), cer, parent=cov)
  cov.location.z += 0.06; cov.location.x += 0.07   # shown set aside: the butter is visible
  return n
def c_yoghurt(nm, parent, loc, rot=(0, 0, 0)):
  """500 g pot: printed wrap, foil lid you peel back with its tab"""
  n = content(nm, 'pot of natural yoghurt', 'food', ['peel', 'open', 'eat'], parent, loc, rot, keep='cold')
  pot = mat_once('potw', lambda: flat_mat('pot white plastic', (0.95, 0.94, 0.92), rough=0.35, spec=0.45))
  mesh_obj(n.name + '_pot', bm_lathe([(0, 0.0), (0.038, 0.0), (0.039, 0.004), (0.046, 0.085), (0.049, 0.087), (0.049, 0.089), (0.0, 0.089)], 48), pot, parent=n)
  wr = bm_lathe([(0.0396, 0.01), (0.0458, 0.082)], 64); cyl_uv(wr, 0.01, 0.082)
  mesh_obj(n.name + '_wrap', wr, mat_once('ywrap', lambda: label_mat('yoghurt wrap print', 'yoghurt_wrap')), parent=n, uv=False)
  lid = empty(n.name + '_lid', (-0.048, 0, 0.0893), n, {'use': 'open', 'joint': 'peel', 'axis': [0, 1, 0], 'open_deg': 150})
  lb = bm_lathe([(0, 0), (0.0495, 0)], 48); bmesh.ops.translate(lb, verts=lb.verts, vec=(0.048, 0, 0)); planar_uv(lb, 0.1, 0.1, 0.02, 0.5)
  tab = bm_box(0.014, 0.016, 0.0004, (-0.006, 0, 0)); planar_uv(tab, 0.1, 0.1, 0.5, 0.5); bm_merge(lb, tab)
  mesh_obj(lid.name + '_foil', lb, mat_once('foil', lambda: label_mat('lid foil print', 'foil_lid', rough=0.4, spec=0.5)), parent=lid, uv=False, smooth=False)
  return n
def c_fruit(nm, kind_, parent, loc):
  """apple (cut, eat) or orange (peel, eat): lumpy lathe, stalk/calyx"""
  if kind_ == 'apple':
    n = content(nm, 'apple', 'food', ['wash', 'cut', 'eat'], parent, loc, (0, 0, rnd.uniform(0, 6.28)))
    R = rnd.uniform(0.036, 0.040); ph = rnd.uniform(0, 6.28)
    prof = [(0, 0.008), (R * 0.45, 0.004), (R * 0.8, 0.012), (R * 0.98, 0.03), (R, 0.045), (R * 0.9, 0.062), (R * 0.55, 0.072), (R * 0.2, 0.07), (0, 0.062)]
    sk = mat_once('apple', lambda: flat_mat('apple skin', (0.55, 0.10, 0.07), rough=0.38, spec=0.45))
    mesh_obj(n.name + '_fruit', bm_lathe(prof, 32, rfun=lambda t, z, r: r * (1 + 0.04 * math.sin(5 * t + ph) * min(1, z / 0.03))), sk, parent=n)
    mesh_obj(n.name + '_stalk', bm_taper_leg((0, 0, 0.06), (0.003, 0, 0.082), 0.003, 0.002, round_=True, seg=6), mat_once('stalk', lambda: flat_mat('stalk', (0.25, 0.17, 0.08), rough=0.7)), parent=n)
  else:
    n = content(nm, 'orange', 'food', ['peel', 'eat'], parent, loc, (0, 0, rnd.uniform(0, 6.28)))
    R = rnd.uniform(0.036, 0.039); prof = [(R * math.sin(math.pi * i / 12), R * 0.95 * (1 - math.cos(math.pi * i / 12))) for i in range(13)]; prof[0] = (0, prof[0][1]); prof[-1] = (0, prof[-1][1])
    sk = mat_once('orange', lambda: flat_mat('orange peel', (0.86, 0.40, 0.05), rough=0.55, spec=0.4))
    bm = bm_lathe(prof, 32)
    for v in bm.verts: v.co *= 1 + 0.004 * noise.noise(v.co * 900)   # pitted peel
    mesh_obj(n.name + '_fruit', bm, sk, parent=n)
  return n

# ---- tools and the like
def c_pan(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'frying pan', 'tool', ['hold', 'cook'], parent, loc, rot, diameter_m=0.26)
  coat = mat_once('pan', lambda: flat_mat('pan coating', (0.045, 0.045, 0.05), rough=0.5, spec=0.4))
  mesh_obj(n.name + '_pan', bm_lathe([(0, 0.0), (0.1, 0.0), (0.12, 0.004), (0.13, 0.045), (0.127, 0.046), (0.117, 0.008), (0.1, 0.004), (0, 0.004)], 64), coat, parent=n)
  mesh_obj(n.name + '_handle', bm_taper_leg((0.125, 0, 0.035), (0.31, 0, 0.06), 0.028, 0.022, bevel=0.006), mat_once('bak', lambda: flat_mat('handle black plastic', (0.03, 0.03, 0.03), rough=0.55)), parent=n)
  c_use(n, 'hold', (0.26, 0, 0.055), grip='one_hand'); return n
def c_kettle(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'stovetop kettle', 'tool', ['hold', 'fill', 'boil', 'pour'], parent, loc, rot, volume_l=1.8)
  st = mat_once('kettle', lambda: brushed_mat('kettle brushed steel metal'))
  mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.095, 0), (0.1, 0.01), (0.1, 0.09), (0.085, 0.13), (0.05, 0.15), (0, 0.15)], 48), st, parent=n)
  mesh_obj(n.name + '_spout', bm_tube([Vector((0.085, 0, 0.04)), Vector((0.12, 0, 0.09)), Vector((0.15, 0, 0.14))], 0.011, 16), st, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((-0.06, 0, 0.14)), Vector((-0.04, 0, 0.2)), Vector((0.04, 0, 0.2)), Vector((0.06, 0, 0.14))], 0.009, 12), mat_once('bak', lambda: flat_mat('handle black plastic', (0.03, 0.03, 0.03), rough=0.55)), parent=n)
  lid = empty(n.name + '_lid', (0, 0, 0.15), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'lift_m': 0.05})
  mesh_obj(lid.name + '_knob', bm_lathe([(0, 0), (0.05, 0), (0.05, 0.004), (0.012, 0.006), (0.012, 0.02), (0, 0.022)], 32), st, parent=lid)
  c_use(n, 'hold', (0, 0, 0.2), grip='one_hand'); c_use(n, 'pour', (0.15, 0, 0.14)); return n
def c_soap(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'bar of soap on a dish', 'tool', ['hold', 'wash'], parent, loc, rot)
  mesh_obj(n.name + '_dish', bm_lathe([(0, 0), (0.05, 0), (0.06, 0.012), (0.057, 0.013), (0.045, 0.004), (0, 0.004)], 40), mat_once('ceramic', m_ceramic), parent=n)
  s = bm_box(0.085, 0.052, 0.024, (0, 0, 0.016), bevel=0.01, seg=4)
  mesh_obj(n.name + '_bar', s, mat_once('soap', lambda: flat_mat('soap', (0.90, 0.85, 0.72), rough=0.45, spec=0.4)), parent=n); return n
def c_sponge(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'washing-up sponge', 'tool', ['hold', 'scrub', 'wash'], parent, loc, rot)
  s = bm_box(0.1, 0.065, 0.022, (0, 0, 0.011), bevel=0.004, seg=2)
  for v in s.verts: v.co.z += 0.0015 * noise.noise(v.co * 300)
  mesh_obj(n.name + '_foam', s, mat_once('sponge', lambda: flat_mat('sponge foam', (0.92, 0.75, 0.18), rough=0.9, spec=0.2)), parent=n)
  mesh_obj(n.name + '_scour', bm_box(0.1, 0.065, 0.007, (0, 0, 0.0255), bevel=0.002), mat_once('scour', lambda: flat_mat('scourer', (0.10, 0.38, 0.16), rough=0.95, spec=0.2)), parent=n); return n
def c_remote(nm, parent, loc, target, rot=(0, 0, 0)):
  n = content(nm, 'remote control', 'tool', ['hold', 'switch'], parent, loc, rot, target=target, batteries='2 x AAA')
  blk = mat_once('remote', lambda: flat_mat('remote plastic', (0.03, 0.03, 0.035), rough=0.45, spec=0.4))
  mesh_obj(n.name + '_case', bm_box(0.045, 0.17, 0.018, (0, 0, 0.009), bevel=0.006, seg=3), blk, parent=n)
  btn = mat_once('rbtn', lambda: flat_mat('rubber keys', (0.12, 0.12, 0.13), rough=0.7, spec=0.2)); bb = bmesh.new()
  for i in range(3):
    for j in range(4): bm_merge(bb, bm_box(0.009, 0.007, 0.002, ((i - 1) * 0.012, -0.01 + j * 0.012, 0.019), bevel=0.001))
  mesh_obj(n.name + '_keys', bb, btn, parent=n)
  mesh_obj(n.name + '_power', bm_lathe([(0, 0.018), (0.005, 0.018), (0.005, 0.0205), (0, 0.0205)], 16), mat_once('rpow', lambda: flat_mat('power key red', (0.55, 0.05, 0.04), rough=0.6)), parent=n).location = (0, 0.065, 0)
  c_use(n, 'switch', (0, 0.065, 0.021), target=target, press='button'); return n
# drinks in cups (owner 11 Dec: things come with what belongs in them): (colour sRGB-ish display values, roughness)
DRINKS = {'black coffee': ((0.07, 0.035, 0.018), 0.04), 'white coffee': ((0.46, 0.30, 0.18), 0.18), 'tea': ((0.34, 0.15, 0.05), 0.03),
          'espresso': ((0.50, 0.30, 0.15), 0.32)}
def _crema_img(n=256):
  """espresso crema seen from above: hazel foam, darker 'tiger' ring where it meets the cup, fine bubbles (made here)"""
  g = np.random.default_rng(SEED + 31); yy, xx = (np.mgrid[0:n, 0:n].astype(np.float32) + 0.5) / n * 2 - 1; rr = np.sqrt(xx * xx + yy * yy)
  a = np.arctan2(yy, xx); tig = 0.5 + 0.5 * np.sin(a * 23 + 4 * np.sin(a * 5) + rr * 9)
  base = np.array((0.62, 0.38, 0.19), np.float32); rim = np.array((0.30, 0.15, 0.06), np.float32)
  k = np.clip((rr - 0.55) / 0.4, 0, 1)[..., None] * (0.75 + 0.25 * tig[..., None])
  col = base * (1 - k) + rim * k; col *= (1 + 0.06 * g.normal(0, 1, (n, n)).astype(np.float32))[..., None]
  bub = g.random((n, n)) > 0.985; col[bub] *= 1.25
  return np.dstack([np.clip(col, 0, 1), np.ones((n, n), np.float32)])
def c_cup(nm, parent, loc, rot=(0, 0, 0), espresso=False, liquid=None, level=0.8):
  """mug or espresso cup; with liquid (DRINKS key) it holds that drink to level x height (a mug of tea filled to 80 %
  has its surface ~2 cm under the rim; an espresso is a 25-30 ml shot under a crema)"""
  r, h = (0.03, 0.055) if espresso else (0.042, 0.095)
  vol = round(math.pi * r * r * h * 1000 * 0.8, 2)
  if liquid:
    nmn = ('cup of ' if espresso else 'mug of ') + liquid
    n = content(nm, nmn, 'drink', ['hold', 'open', 'pour', 'drink'], parent, loc, rot, liquid=liquid, volume_l=vol, fill=level, close='none (open cup)', hot=True)
  else: n = content(nm, 'espresso cup' if espresso else 'mug', 'tool', ['hold', 'drink'], parent, loc, rot, volume_l=vol)
  cer = mat_once('ceramic', m_ceramic)
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (r * 0.8, 0), (r, h * 0.2), (r * 1.03, h), (r * 0.94, h), (r * 0.9, h * 0.2), (0, h * 0.12)], 40), cer, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((r * 0.98, 0, h * 0.75)), Vector((r + 0.022, 0, h * 0.7)), Vector((r + 0.022, 0, h * 0.35)), Vector((r * 0.98, 0, h * 0.3))], 0.005 if espresso else 0.007, 12), cer, parent=n)
  if liquid:   # the drink: follows the glaze inside (0.4 mm off it) from the well up to its level, flat top
    zl = h * level; rl = r * 0.9 + (r * 0.04) * (zl - h * 0.2) / (h * 0.8) - 0.0004
    rgb, ro = DRINKS[liquid]
    if liquid == 'espresso':
      top = bm_lathe([(0, h * 0.12 + 0.0004), (r * 0.9 - 0.0004, h * 0.2 + 0.0002), (rl, zl), (0, zl)], 40); planar_uv(top, 2 * rl, 2 * rl, 0.5, 0.5)
      mesh_obj(n.name + '_espresso', top, mat_once('crema', lambda: image_mat('espresso crema foam', _crema_img(), 0.32, spec=0.45)), parent=n, uv=False)
    else:
      mesh_obj(n.name + '_' + liquid.replace(' ', '_'), bm_lathe([(0, h * 0.12 + 0.0004), (r * 0.9 - 0.0004, h * 0.2 + 0.0002), (rl, zl), (0, zl)], 40),
               mat_once('drink_' + liquid, lambda: flat_mat(liquid + ' drink liquid', rgb, rough=ro, spec=0.5, micro=False)), parent=n)
    c_use(n, 'drink', (r * 0.9, 0, h)); c_use(n, 'hold', (r + 0.022, 0, h * 0.5), grip='one_hand')
  return n
def c_bean_jar(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'jar of coffee beans', 'ingredient', ['open', 'grind', 'brew'], parent, loc, rot, mass_kg=0.25)
  glass = mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0))
  mesh_obj(n.name + '_jar', bm_lathe([(0, 0), (0.045, 0), (0.047, 0.006), (0.047, 0.12), (0.04, 0.13), (0.04, 0.14), (0.037, 0.14), (0.037, 0.13), (0.044, 0.12), (0.044, 0.008), (0, 0.008)], 40), glass, parent=n)   # glass wall 3 mm: the beans sit INSIDE a hollow jar (world_rules)
  bean = mat_once('bean', lambda: flat_mat('roasted coffee bean', (0.16, 0.08, 0.04), rough=0.4, spec=0.45)); bb = bmesh.new()
  for k in range(220):   # beans fill the jar to ~70 %
    a_ = rnd.uniform(0, 6.28); rr = 0.036 * math.sqrt(rnd.random()); z = 0.015 + rnd.random() * 0.08
    e = egg_bm(0.011, 0.008, 8, 5)
    M_ = Euler((rnd.uniform(0, 3), rnd.uniform(0, 3), 0)).to_matrix()
    for v in e.verts: v.co = M_ @ (v.co - Vector((0, 0, 0.0055)))
    bmesh.ops.translate(e, verts=e.verts, vec=(rr * math.cos(a_), rr * math.sin(a_), z)); bm_merge(bb, e)
  mesh_obj(n.name + '_beans', bb, bean, parent=n)
  lid = empty(n.name + '_lid', (0, 0, 0.128), n, {'use': 'open', 'joint': 'twist', 'axis': [0, 0, 1], 'open_deg': 360, 'detach': True})
  mesh_obj(lid.name + '_cap', bm_lathe([(0, 0.016), (0.043, 0.016), (0.043, 0.0), (0.044, 0.0)], 40), mat_once('capk', lambda: m_cap((0.12, 0.10, 0.09))), parent=lid)
  return n
def c_plate(nm, parent, loc):
  n = content(nm, 'dinner plate', 'tool', ['hold', 'place', 'eat'], parent, loc)
  mesh_obj(n.name + '_plate', bm_lathe([(0, 0.0), (0.08, 0.0), (0.085, 0.006), (0.1, 0.008), (0.135, 0.02), (0.133, 0.022), (0.098, 0.011), (0.08, 0.009), (0, 0.009)], 64), mat_once('ceramic', m_ceramic), parent=n); return n
def c_glass(nm, parent, loc):
  n = content(nm, 'glass of water', 'drink', ['open', 'pour', 'drink'], parent, loc, liquid='water', volume_l=0.25, close='none (open glass)')
  mesh_obj(n.name + '_glass', bm_lathe([(0, 0.004), (0.03, 0.0), (0.032, 0.002), (0.036, 0.11)], 40), mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0)), parent=n)
  mesh_obj(n.name + '_water', bm_lathe([(0, 0.0045), (0.0315, 0.0045), (0.0343, 0.08), (0, 0.08)], 40), mat_once('water', m_water), parent=n)
  c_use(n, 'drink', (0, 0, 0.11)); return n
def c_cutlery(nm, parent, loc, rot=(0, 0, 0)):
  n = content(nm, 'knife and fork', 'tool', ['hold', 'cut', 'eat'], parent, loc, rot)
  st = mat_once('cutlery', lambda: flat_mat('cutlery steel metal', (0.8, 0.8, 0.8), rough=0.25, metal=1.0))
  mesh_obj(n.name + '_knife', bm_box(0.016, 0.21, 0.003, (0.0, 0, 0.0015), bevel=0.001), st, parent=n).location = (0.155, 0, 0)
  f = bm_box(0.02, 0.19, 0.003, (0, 0, 0.0015), bevel=0.001); mesh_obj(n.name + '_fork', f, st, parent=n).location = (-0.155, 0, 0); return n
def c_berries(nm, parent, loc, R=0.08, z0=0.0, zfun=None):
  """wild berries heaped in an era I bowl (gathered, eaten raw or stewed)"""
  n = content(nm, 'wild berries', 'food', ['wash', 'eat', 'cook'], parent, loc)
  mt = mat_once('berry', lambda: flat_mat('berry skin waxy bloom', (0.16, 0.03, 0.10), rough=0.5, spec=0.45)); bb = bmesh.new()
  for k in range(110):
    a_ = rnd.uniform(0, 6.28); rr = R * math.sqrt(rnd.random()); z = (zfun(rr) if zfun else z0) + (0.0 if k < 45 else 0.011 * rnd.randint(1, max(1, int(2.5 * (1 - (rr / R) ** 2)))))   # first layer rests on the wall, the rest heap up in the middle
    s = bm_lathe([(0, 0), (0.005, 0.0015), (0.0065, 0.0065), (0.005, 0.011), (0, 0.0125)], 10); bmesh.ops.translate(s, verts=s.verts, vec=(rr * math.cos(a_), rr * math.sin(a_), z)); bm_merge(bb, s)
  mesh_obj(n.name + '_berries', bb, mt, parent=n); return n

# ---- more contents (beds, bath, desk, shelves)
def c_books(nm, parent, loc, width, rot=(0, 0, 0), lean=0.0):
  """a row of hardback books (cloth covers, paper block visible at the top edge), varied heights"""
  n = content(nm, 'row of books', 'tool', ['hold', 'read'], parent, loc, rot, count=0)
  pal = [(0.20, 0.04, 0.035), (0.04, 0.08, 0.17), (0.06, 0.13, 0.07), (0.30, 0.23, 0.13), (0.10, 0.10, 0.11), (0.35, 0.10, 0.04), (0.55, 0.50, 0.38)]   # linear albedo: cloth covers are dark/mid (glb_audit 12 Dec)
  mats = [mat_once('book%d' % i, lambda c=c: flat_mat('book cloth cover %d' % i if False else 'book cloth %.2f%s' % (c[0], ' linen' if c[0] > 0.5 else ''), c, rough=0.6, spec=0.35)) for i, c in enumerate(pal)]
  x = -width / 2; k = 0
  while x < width / 2 - 0.02:
    t = rnd.uniform(0.018, 0.045); h = rnd.uniform(0.17, 0.26); d = rnd.uniform(0.13, 0.17)
    if x + t > width / 2: break
    mesh_obj(n.name + '_b%d' % k, bm_box(t - 0.001, d, h, (x + t / 2, 0, h / 2), bevel=0.0015), mats[rnd.randrange(len(mats))], parent=n); x += t; k += 1
  d_ = json.loads(n['tw']); d_['count'] = k; n['tw'] = json.dumps(d_); CONTENTS[-1]['count'] = k
  return n
def c_pillow(nm, parent, loc, w=0.66, d=0.44, rot=(0, 0, 0)):
  # 13 Dec: plump pillow (was a bevelled box that read as a slab): domed top, flattened underside that it rests on,
  # thin seamed edge, sides drawn in where it is thickest, corners pulled out into ears, soft surface rumple
  n = content(nm, 'pillow', 'tool', ['rest', 'hold'], parent, loc, rot)
  NX, NY = 28, 20; c = bmesh.new(); grids = []
  for sgn in (1, -1):
    g_ = []
    for j in range(NY + 1):
      v_ = -1 + 2 * j / NY; row = []
      for i in range(NX + 1):
        u_ = -1 + 2 * i / NX
        h = 0.068 * ((1 - abs(u_) ** 2.4) * (1 - abs(v_) ** 2.4)) ** 0.5
        h *= 1.0 if sgn > 0 else 0.32
        h += (0.003 * noise.noise(Vector((u_ * 2.5, v_ * 2.5, 0.7 if sgn > 0 else 3.1)))) * min(1.0, h / 0.02)
        pull = 1 - 0.07 * (1 - abs(v_) ** 2) * abs(u_) ** 3; pullv = 1 - 0.09 * (1 - abs(u_) ** 2) * abs(v_) ** 3
        row.append(c.verts.new((u_ * w / 2 * pull, v_ * d / 2 * pullv, sgn * max(0.0, h))))
      g_.append(row)
    grids.append(g_)
  for k, g_ in enumerate(grids):
    for j in range(NY):
      for i in range(NX):
        q = (g_[j][i], g_[j][i + 1], g_[j + 1][i + 1], g_[j + 1][i])
        c.faces.new(q if k == 0 else q[::-1])
  bmesh.ops.remove_doubles(c, verts=c.verts[:], dist=1e-5); c.normal_update()
  zmin = min(v.co.z for v in c.verts)
  for v in c.verts: v.co.z -= zmin
  mesh_obj(n.name + '_pad', c, mat_once('pillowcase', lambda: scan_mat('pillowcase cotton', 'stretch_poplin', '1k', rough_min=0.75, sat=0.3, target=(0.88, 0.88, 0.86))), parent=n); return n
def c_bottle_wash(nm, name, parent, loc, rgb, rot=(0, 0, 0)):
  n = content(nm, name, 'tool', ['open', 'pour', 'wash'], parent, loc, rot, volume_l=0.4)
  mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.03, 0), (0.032, 0.01), (0.032, 0.15), (0.022, 0.175), (0.012, 0.18), (0, 0.18)], 32, lambda t, z, r: r * (0.65 if abs(math.sin(t)) > 0.7 else 1)), mat_once('wb%.2f' % rgb[0], lambda: flat_mat('bottle plastic %.2f' % rgb[0], rgb, rough=0.3, spec=0.5)), parent=n)
  cap = empty(n.name + '_cap', (0, 0, 0.18), n, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'open_deg': 120})
  mesh_obj(cap.name + '_flip', bm_lathe([(0, 0), (0.014, 0), (0.014, 0.02), (0, 0.021)], 24), mat_once('capw', lambda: m_cap((0.92, 0.92, 0.9))), parent=cap); return n

# ---- food in jars (owner 11 Dec rule; Wavecairn job 25: "food in jars"): grains are drawn here as baked textures
# (no scan of dry goods exists), so the fill reads as packed grains through the glass and on top, not a flat colour.
GRAINS = {   # long/short half-axes mm, colour sRGB, colour jitter, gap colour, roughness, tile m, material name
  'rice':     dict(a=3.1, b=1.05, rgb=(0.93, 0.91, 0.84), jit=0.03, gap=(0.50, 0.48, 0.42), rough=0.5, tile=0.05, name='white rice grains', title='white rice'),
  'lentils':  dict(a=2.3, b=2.1, rgb=(0.86, 0.40, 0.16), jit=0.07, gap=(0.32, 0.12, 0.04), rough=0.6, tile=0.05, name='split red lentils', title='red lentils'),
  'almonds':  dict(a=11.5, b=6.8, rgb=(0.52, 0.30, 0.15), jit=0.10, gap=(0.13, 0.06, 0.03), rough=0.55, tile=0.12, name='whole almonds skin', title='almonds', ridges=True),
  'barley':   dict(a=4.2, b=1.7, rgb=(0.68, 0.54, 0.31), jit=0.09, gap=(0.30, 0.22, 0.12), rough=0.7, tile=0.06, name='hulled barley grains', title='barley'),
  'oats':     dict(a=4.5, b=3.6, rgb=(0.74, 0.62, 0.44), jit=0.08, gap=(0.30, 0.24, 0.16), rough=0.7, tile=0.06, name='rolled oat flakes', title='rolled oats', flat=True),
}
def _grain_images(kind, n=512):
  """tileable packed-grain texture: each grain an ellipse with a domed height (z-buffered, wraps at the edges), colour
  shaded by its dome, dark gaps where grains meet; returns (rgba, rough, normal)"""
  G = GRAINS[kind]; g = np.random.default_rng(SEED + sum(map(ord, kind))); ppm = n / (G['tile'] * 1000.0)   # pixels per mm
  a, b = G['a'] * ppm, G['b'] * ppm; H = np.zeros((n, n), np.float32) - 1; C = np.zeros((n, n, 3), np.float32) + np.array(G['gap'], np.float32)
  cnt = int(2.6 * n * n / (math.pi * a * b)); R = int(math.ceil(a)) + 1; oy, ox = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float32)
  for k in range(cnt):
    cy, cx = g.uniform(0, n, 2); th = g.uniform(0, math.pi); s_ = g.uniform(0.85, 1.12); c_, sn = math.cos(th), math.sin(th)
    fy, fx = oy - (cy % 1), ox - (cx % 1); u = (fx * c_ + fy * sn) / (a * s_); v = (-fx * sn + fy * c_) / (b * s_)
    if kind == 'almonds': v = v / np.clip(1.0 - 0.28 * u, 0.4, 2)   # teardrop: narrower toward the tip
    d = u * u + v * v; m = d < 1
    if not m.any(): continue
    dome = np.sqrt(np.clip(1 - d, 0, 1)) * (0.35 if G.get('flat') else 1.0) + g.uniform(0, 0.6)
    iy = (int(cy) + oy[m].astype(int)) % n; ix = (int(cx) + ox[m].astype(int)) % n; hz = dome[m]
    w = hz > H[iy, ix]; iy, ix, hz = iy[w], ix[w], hz[w]
    H[iy, ix] = hz; col = np.array(G['rgb'], np.float32) * (1 + g.normal(0, G['jit'], 3)).astype(np.float32)
    shade = 0.72 + 0.28 * np.clip(np.sqrt(np.clip(1 - d[m][w], 0, 1)), 0, 1)
    if G.get('ridges'): shade = shade * (0.86 + 0.14 * np.sin(v[m][w] * 9 + u[m][w] * 2))   # fine lengthwise furrows of almond skin
    C[iy, ix] = col[None, :] * shade[:, None]
  gap = H < 0; H[gap] = 0
  rough = np.full((n, n), G['rough'], np.float32); rough[gap] = 0.9
  return np.dstack([np.clip(C, 0, 1), np.ones((n, n), np.float32)]), rough, height_to_normal(H, 2.0).astype(np.float32)
def grain_mat(kind):
  def mk():
    rgba, ro, nr = _grain_images(kind); m = image_mat(GRAINS[kind]['name'], rgba, ro, spec=0.35, nrm=nr); m['tile'] = GRAINS[kind]['tile']; return m
  return mat_once('grain_' + kind, mk)
def c_store_jar(nm, kind, parent, loc, rot=(0, 0, 0), fill=0.7, r=0.05, h=0.16):
  """Turnwater pantry jar (original): thick-based straight glass cylinder with a soft shoulder and a short neck, a
  turned beech push-fit lid with a grey silicone seal, filled to `fill` of its inside height with a dry food whose top
  settles in a low irregular mound (loose grains pour to a ~25 deg slope and are levelled by the scoop)"""
  G = GRAINS[kind]; T = 0.003; zf = 0.007; zin = h - 0.012
  n = content(nm, 'jar of ' + G['title'], 'ingredient', ['open', 'pour', 'cook'], parent, loc, rot, fill=fill, mass_kg=round(math.pi * (r - T) ** 2 * (zin - zf) * fill * 800, 2))
  glass = mat_once('jar', lambda: flat_mat('jar glass', (0.92, 0.95, 0.94), rough=0.04, spec=0.5, transmission=1.0))
  prof = [(0, 0), (r - 0.004, 0), (r, 0.004), (r, h - 0.022), (r - 0.004, h - 0.012), (r - 0.006, h - 0.010), (r - 0.006, h),
          (r - 0.006 - T, h), (r - 0.006 - T, h - 0.011), (r - T, h - 0.024), (r - T, zf + 0.002), (r - T - 0.002, zf), (0, zf)]
  mesh_obj(n.name + '_jar', bm_lathe(prof, 48), glass, parent=n)
  zt = zf + (zin - zf) * fill; ri = r - T - 0.0005
  rng_ = random.Random(SEED + sum(map(ord, nm)))
  ph = [rng_.uniform(0, 6.28) for _ in range(3)]; mound = min(0.012, ri * 0.22)
  def top_z(rr, t): return zt + mound * (1 - (rr / ri) ** 2) * (0.7 + 0.3 * math.sin(t * 2 + ph[0])) + 0.0015 * math.sin(t * 5 + ph[1])
  bm = bmesh.new(); seg = 48; rows = []
  for rr, z in ((0.0, zf + 0.0004), (ri - 0.0015, zf + 0.0004), (ri, zf + 0.002)):
    rows.append([bm.verts.new((math.cos(2 * math.pi * k / seg) * rr, math.sin(2 * math.pi * k / seg) * rr, z)) for k in range(seg)])
  rows.append([bm.verts.new((math.cos(2 * math.pi * k / seg) * ri, math.sin(2 * math.pi * k / seg) * ri, top_z(ri, 2 * math.pi * k / seg))) for k in range(seg)])
  for f_ in (0.75, 0.5, 0.25, 0.0):
    rows.append([bm.verts.new((math.cos(2 * math.pi * k / seg) * ri * f_, math.sin(2 * math.pi * k / seg) * ri * f_, top_z(ri * f_, 2 * math.pi * k / seg))) for k in range(seg)])
  for j in range(len(rows) - 1):
    for k in range(seg):
      a_, b_ = rows[j], rows[j + 1]; q = (a_[k], a_[(k + 1) % seg], b_[(k + 1) % seg], b_[k])
      if j == 0: q = q[::-1]
      bm.faces.new(q) if len(set(q)) == 4 else None
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  mesh_obj(n.name + '_' + kind, bm, grain_mat(kind), parent=n)
  lid = empty(n.name + '_lid', (0, 0, h), n, {'use': 'open', 'joint': 'lift', 'axis': [0, 0, 1], 'travel_m': 0.03, 'detach': True, 'seal': 'silicone ring'})
  beech = mat_once('lid_beech', lambda: scan_mat('jar lid turned beech', 'fine_grained_wood', '1k', rough_min=0.5, sat=0.8, target=(0.56, 0.42, 0.28)))
  mesh_obj(lid.name + '_wood', bm_lathe([(0, 0.016), (r - 0.002, 0.016), (r + 0.001, 0.013), (r + 0.001, 0.004), (r - 0.001, 0.0), (r - 0.006, 0.0),
                                          (r - 0.006, -0.0005), (0, -0.0005)], 48), beech, parent=lid)
  mesh_obj(lid.name + '_seal', bm_lathe([(r - 0.0062 - T, -0.009), (r - 0.0058 - T, -0.009), (r - 0.0058 - T, -0.0005), (r - 0.0062 - T, -0.0005)], 48),
           mat_once('seal', lambda: flat_mat('silicone seal ring', (0.26, 0.27, 0.26), rough=0.6, spec=0.3)), parent=lid)
  c_use(n, 'pour', (0, 0, h)); c_use(n, 'hold', (0, 0, h * 0.5), grip='one_hand')
  return n

# ---- era I water skin (Wavecairn job 25: "water in skins"; catalog food_drink I: water in skins and bowls)
def c_water_skin(nm, parent, loc, rot=(0, 0, 0), litres=4.0):
  """goatskin water skin (original): a whole hide sewn into a bag, full and heavy so it slumps where it lies; the neck
  gathered, bound with sinew and stopped with a whittled wooden plug; the two hind legs tied off into a carrying
  thong that runs over the belly to the neck binding. Hair side in, grain side out, dark and oiled from handling."""
  n = content(nm, 'goatskin water skin', 'drink', ['hold', 'carry', 'open', 'pour', 'drink'], parent, loc, rot, liquid='water', volume_l=litres, close='wooden plug')
  s = (litres / 4.0) ** (1 / 3); L_, W_, H_ = 0.44 * s, 0.27 * s, 0.17 * s
  hide = mat_once('skin_hide', lambda: scan_mat('goatskin bag oiled hide', 'brown_leather', '2k', rough_min=0.45, sat=0.6, mottle=0.22, target=(0.29, 0.20, 0.12)))
  sinew = mat_once('sinew', lambda: flat_mat('sinew cord dried', (0.55, 0.45, 0.31), rough=0.7, spec=0.3))
  bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=40, radius=0.5)
  rng_ = random.Random(SEED + 77)
  for v in bm.verts:
    c = v.co.copy(); x = c.x
    neck = 1 - 0.62 * max(0.0, (x - 0.28) / 0.22) ** 1.4                       # gathers to the neck at +x
    c.y *= neck * (1 + 0.28 * max(0.0, -x - 0.05)); c.z *= neck * (1 - 0.18 * max(0.0, x))   # pear: full end wide, neck end low
    if c.z > 0: c.z *= 0.86 + 0.14 * (1 - abs(c.y) * 2)                         # full of water: the top slumps, the sides bulge
    c *= 1 + 0.045 * noise.noise(c * 4 + Vector((SEED, 0, 0))) + 0.015 * noise.noise(c * 13 + Vector((0, SEED, 0)))
    fold = 1 - abs(noise.noise(Vector((c.x * 3, c.y * 10, c.z * 10)) + Vector((SEED, 3, 3))))   # soft creases across the bag
    c *= 1 + 0.025 * fold ** 3
    v.co = Vector((c.x * L_, c.y * W_, c.z * H_))
  zmin = min(v.co.z for v in bm.verts)
  for v in bm.verts:   # heavy with water: it spreads where it rests, a flat contact patch, not a ball on a point
    v.co.z -= zmin
    if v.co.z < 0.022 * s: v.co.z = v.co.z * 0.25
  mesh_obj(n.name + '_body', bm, hide, parent=n)
  nx = L_ * 0.5 - 0.012; zc = H_ * 0.36; rn = W_ * 0.085
  neck = bm_tube([Vector((nx - 0.03 + 0.07 * i / 6, 0, zc + 0.016 * i / 6)) for i in range(7)], rn, 18)
  for v in neck.verts: v.co += 0.0012 * Vector((0, noise.noise(v.co * 160), noise.noise(v.co * 160 + Vector((5, 5, 5)))))   # puckered where it is gathered
  mesh_obj(n.name + '_neck', neck, hide, parent=n)
  tip = Vector((nx + 0.04, 0, zc + 0.0107))
  for k_, dx in enumerate((0.012, 0.019, 0.026)):   # three turns of sinew binding
    rr = rn * 1.06; mesh_obj(n.name + '_bind%d' % k_, bm_tube([Vector((nx - 0.03 + dx + 0.07 * 0, math.cos(a) * rr, zc + 0.016 * (dx + 0.0) / 0.07 + math.sin(a) * rr)) for a in [2 * math.pi * i / 20 for i in range(21)]], 0.0024, 6), sinew, parent=n)
  plug = empty(n.name + '_plug', tip, n, {'use': 'open', 'joint': 'lift', 'axis': [1, 0, 0.23], 'travel_m': 0.05, 'detach': True})
  pb = bm_lathe([(0, -0.022), (rn * 0.55, -0.022), (rn * 0.8, 0.0), (rn * 1.05, 0.004), (rn * 1.05, 0.012), (rn * 0.7, 0.02), (0, 0.022)], 14,
                lambda t, z, r: r * (1 + 0.06 * math.sin(t * 5 + 1)))   # whittled: faceted, not turned
  bmesh.ops.rotate(pb, verts=pb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(math.radians(90 - 13), 3, 'Y'))
  mesh_obj(plug.name + '_wood', pb, mat_once('plug_wood', lambda: scan_mat('plug whittled wood', 'fine_grained_wood', '1k', rough_min=0.6, sat=0.6, target=(0.42, 0.31, 0.20))), parent=plug)
  legs = []
  for sy in (-1, 1):   # tied-off hind legs at the full end, splayed a little
    p0 = Vector((-L_ * 0.40, sy * W_ * 0.30, H_ * 0.42)); legs.append(p0 + Vector((-0.045, sy * 0.03, 0.01)))
    mesh_obj(n.name + '_leg%d' % (sy > 0), bm_tube([p0 + Vector((-0.045 * i / 5, sy * 0.03 * i / 5, 0.01 * i / 5)) for i in range(6)], 0.016 * s, 12), hide, parent=n)
  # carrying thong: from one tied leg, arching over the belly 3 mm above the hide, to the neck binding
  bpy.context.view_layer.update(); body = next(o for o in bpy.data.objects if o.name == n.name + '_body'); bv = [body.matrix_local @ v.co for v in body.data.vertices]
  def surf_z(x, y):
    near = [v.z for v in bv if abs(v.x - x) < 0.02 and abs(v.y - y) < 0.02]; return max(near) if near else H_
  pts = []
  for i in range(13):
    t = i / 12; p = legs[1].lerp(Vector((nx - 0.005, 0, zc)), t); p.y = legs[1].y * (1 - t) + W_ * 0.12 * math.sin(math.pi * t)
    pts.append(Vector((p.x, p.y, max(p.z, surf_z(p.x, p.y) + 0.0055))))
  mesh_obj(n.name + '_thong', bm_tube(pts, 0.003, 6), mat_once('thong', lambda: scan_mat('rawhide thong', 'brown_leather', '1k', rough_min=0.6, sat=0.5, target=(0.40, 0.30, 0.19))), parent=n)
  c_use(n, 'pour', tip + Vector((0.03, 0, 0))); c_use(n, 'drink', tip + Vector((0.03, 0, 0.01))); c_use(n, 'hold', Vector((0, 0, H_ * 0.9)), grip='two_hands', full_mass_kg=round(litres + 0.6, 1))
  return n

# ---- glazed crockery (15 Dec, cupboard -> dresser rebuild: real dresser photos are full of glazed ware). Reusable by any
# recipe or room: plates, bowls, jugs and cups turned on one lathe that carries its own UVs (u around, v along the
# profile with the RIM at v = 0.5: outside 0..0.5, inside 0.5..1), so one glaze image per STYLE serves every shape.
# Glaze is never one flat value: low-frequency tone drift, iron specks, a thinner paler line where the glaze breaks over
# the rim, deeper colour where it pools in the well, and per style a hand decoration (sponged band, painted lines, slip
# bands, treacle runs). A chip is a real notch in the rim whose faces show the unglazed body (material 1, 'biscuit').
WARE = {   # base colour LINEAR; deco side 'in' = on the inside/top near the rim (plates), 'out' = outside near the rim
  'sponged_blue': dict(base=(0.80, 0.75, 0.61), deco='sponge', dcol=(0.035, 0.075, 0.30), side='in', rough=0.14),
  'banded_blue':  dict(base=(0.82, 0.78, 0.66), deco='lines', dcol=(0.04, 0.09, 0.33), side='out', rough=0.14),
  'sprig_green':  dict(base=(0.79, 0.74, 0.60), deco='sponge', dcol=(0.07, 0.20, 0.08), side='out', rough=0.15),
  'yellow_slip':  dict(base=(0.58, 0.38, 0.13), deco='slip', dcol=(0.80, 0.75, 0.60), side='out', rough=0.2),
  'treacle':      dict(base=(0.13, 0.055, 0.02), deco='runs', dcol=(0.42, 0.20, 0.06), side='out', rough=0.12),
}
def _srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - 0.055)
def _ware_images(style, n=512):
  S = WARE[style]; g = np.random.default_rng(sum(map(ord, style)) * 7 + 3)
  v, u = np.mgrid[0:n, 0:n].astype(np.float32); v = (v + 0.5) / n; u = (u + 0.5) / n   # row 0 = v 0 (flipped for Blender below)
  def wn(k, ku=None):   # smooth noise, wraps in u
    ku = ku or k; c = g.normal(0, 1, (k + 1, ku)).astype(np.float32); y, x = v * k, u * ku; y0, x0 = np.minimum(y.astype(int), k - 1), x.astype(int)
    ty, tx = y - y0, x - x0; ty, tx = ty * ty * (3 - 2 * ty), tx * tx * (3 - 2 * tx)
    return (c[y0, x0 % ku] * (1 - tx) + c[y0, (x0 + 1) % ku] * tx) * (1 - ty) + (c[y0 + 1, x0 % ku] * (1 - tx) + c[y0 + 1, (x0 + 1) % ku] * tx) * ty
  base = np.array(S['base'], np.float32); col = np.ones((n, n, 3), np.float32) * base
  lo_, mid = wn(5, 8), wn(24, 40)
  col *= (1 + 0.045 * lo_ + 0.02 * mid)[..., None]; col *= (1 + 0.02 * np.dstack([lo_, -0.3 * lo_, -lo_]))   # tone + a little warm/cool drift
  pool = np.clip((v - 0.86) / 0.14, 0, 1) ** 1.5 + np.clip((0.1 - v) / 0.1, 0, 1) ** 1.5   # wells and the underside centre: glaze pools deeper
  col *= (1 - 0.10 * pool)[..., None] * np.array((0.97, 0.99, 1.0), np.float32) ** pool[..., None]
  dsd = np.array(S['dcol'], np.float32); side_in = S['side'] == 'in'
  if S['deco'] == 'sponge':   # sponged border: overlapping soft dabs in a band, uneven cover, blurred edges
    v0, v1 = (0.505, 0.60) if side_in else (0.39, 0.495); m = np.zeros((n, n), np.float32)
    for _ in range(int(n * 0.9)):   # stamped in a local window (wrapping in u)
      cu, cv = g.random(), g.uniform(v0, v1); rr = g.uniform(2.0, 5.5); ci, cj = int(cv * n), int(cu * n); w_ = int(rr * 3) + 1
      ii = np.clip(np.arange(ci - w_, ci + w_ + 1), 0, n - 1); jj = np.arange(cj - w_, cj + w_ + 1) % n
      di = (ii[:, None] + 0.5 - cv * n); dj = (np.arange(-w_, w_ + 1)[None, :] + cj + 0.5 - cu * n)
      blob = np.exp(-((dj / rr) ** 2 + (di / (rr * 1.4)) ** 2)) * g.uniform(0.5, 1.0)
      m[np.ix_(ii, jj)] = np.maximum(m[np.ix_(ii, jj)], blob)
    m *= np.clip(0.55 + 0.6 * wn(60, 120), 0, 1)
    m = np.clip(m * 1.4, 0, 1) * np.clip((v - v0 + 0.01) / 0.02, 0, 1) * np.clip((v1 + 0.01 - v) / 0.02, 0, 1)
    col = col * (1 - m[..., None]) + dsd * (0.8 + 0.4 * wn(30, 50)[..., None]) * m[..., None]
  elif S['deco'] == 'lines':   # banded ware: a broad and a thin hand-painted line each side of the rim (both show: on a plate
    # standing on a rack the face shows, on a hanging cup the outside), a little uneven in width and depth
    for vc, w in ((0.468, 0.011), (0.438, 0.0045), (0.532, 0.011), (0.562, 0.0045)):
      vc_ = vc + 0.002 * wn(3, 6); m = np.clip(1 - np.abs(v - vc_) / (w * (1 + 0.25 * wn(8, 20))), 0, 1) ** 0.6 * np.clip(0.8 + 0.3 * wn(40, 90), 0, 1)
      col = col * (1 - m[..., None]) + dsd * m[..., None]
  elif S['deco'] == 'slip':   # yellow ware: a broad white slip band between two thin brown lines, outside
    for a, b, c_ in ((0.33, 0.37, dsd), (0.325, 0.329, np.array((0.12, 0.05, 0.02), np.float32)), (0.373, 0.377, np.array((0.12, 0.05, 0.02), np.float32))):
      m = np.clip(np.minimum((v - a) / 0.002, (b - v) / 0.002), 0, 1) * np.clip(0.85 + 0.2 * wn(30, 60), 0, 1)
      col = col * (1 - m[..., None]) + c_ * m[..., None]
  elif S['deco'] == 'runs':   # treacle glaze: thin amber where it ran off the rim, streaks running down the outside
    reach = 0.05 + 0.18 * np.clip(0.5 + 0.5 * wn(1, 34), 0, 1) ** 2   # per-u run length below the rim
    run = np.clip(1 - (0.5 - v) / reach, 0, 1) * (v < 0.5) * np.clip(0.5 + 0.8 * wn(2, 140), 0, 1)
    col = col * (1 - 0.7 * run[..., None]) + dsd * 0.7 * run[..., None]
  brk = np.exp(-((v - 0.5) / 0.006) ** 2)   # the rim: glaze thins over the edge and the body tone shows through
  bcol = np.array((0.62, 0.50, 0.34), np.float32) if np.mean(base) > 0.3 else dsd * 1.2
  col = col * (1 - 0.35 * brk[..., None]) + bcol * 0.35 * brk[..., None]
  for _ in range(170):   # iron specks fired out through the glaze
    i, j = g.integers(0, n, 2); col[i, j] *= (0.35, 0.28, 0.22); col[i, (j + 1) % n] = col[i, (j + 1) % n] * 0.75
  rgba = np.dstack([_srgb(col).astype(np.float32), np.ones((n, n), np.float32)])[::-1]
  r = np.clip(S['rough'] * (1 + 0.35 * mid + 0.2 * lo_), 0.06, 0.4).astype(np.float32)[::-1]
  h_ = (mid * 0.25 + wn(90, 160) * 0.08)[::-1]
  return rgba, r, height_to_normal(h_, 0.6).astype(np.float32)
def m_ware(style):
  def mk():
    a, r, nm_ = _ware_images(style); return image_mat('%s glaze china' % style.replace('_', ' '), a, r, spec=0.5, nrm=nm_)
  return mat_once('ware_' + style, mk)
def m_biscuit(): return mat_once('ware_biscuit', lambda: flat_mat('chipped biscuit clay body', (0.50, 0.43, 0.33), rough=0.75, spec=0.5))
def ware_lathe(prof, rim_i, seg=72, rfun=None, chip=None):
  """lathe with UVs (rim at v 0.5); prof [(r, z)] from the outside centre to the rim (index rim_i) and back down the
  inside; r 0 ends become poles. chip = (angle, half width rad, depth m): a notch in the rim, its faces material 1."""
  arc = [0.0]
  for i in range(1, len(prof)): arc.append(arc[-1] + math.dist(prof[i], prof[i - 1]))
  vs = [0.5 * arc[i] / arc[rim_i] if i <= rim_i else 0.5 + 0.5 * (arc[i] - arc[rim_i]) / max(1e-9, arc[-1] - arc[rim_i]) for i in range(len(prof))]
  def cf(t):
    if not chip: return 0.0
    d = abs((t - chip[0] + math.pi) % (2 * math.pi) - math.pi); return max(0.0, 1 - (d / chip[1]) ** 2)
  bm = bmesh.new(); rows = []
  for i, (r, z) in enumerate(prof):
    if r < 1e-6: rows.append(bm.verts.new((0, 0, z))); continue
    row = []
    for k in range(seg):
      t = 2 * math.pi * k / seg; rr = rfun(t, z, r) if rfun else r; zz = z
      if chip and abs(i - rim_i) <= 1: zz -= chip[2] * cf(t) * (1.0 if i == rim_i else 0.55); rr -= chip[2] * 0.25 * cf(t) * (1 if i < rim_i else -1) * (i != rim_i)
      row.append(bm.verts.new((math.cos(t) * rr, math.sin(t) * rr, zz)))
    rows.append(row)
  uvl = bm.loops.layers.uv.verify()
  for i in range(len(prof) - 1):
    a, b = rows[i], rows[i + 1]
    for k in range(seg):
      k1 = (k + 1) % seg
      if isinstance(a, list) and isinstance(b, list): vv = (a[k], a[k1], b[k1], b[k]); uv = ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))
      elif isinstance(a, list): vv = (a[k], a[k1], b); uv = ((k, i), (k + 1, i), (k + 0.5, i + 1))
      elif isinstance(b, list): vv = (a, b[k1], b[k]); uv = ((k + 0.5, i), (k + 1, i + 1), (k, i + 1))
      else: continue
      f = bm.faces.new(vv)
      for l, (kk, ii) in zip(f.loops, uv): l[uvl].uv = (kk / seg, vs[ii])
      if chip and min(abs(i - rim_i), abs(i + 1 - rim_i)) <= 1 and i >= rim_i - 1 and i + 1 <= rim_i + 1 and cf(2 * math.pi * (k + 0.5) / seg) > 0.3: f.material_index = 1
  return bm
def _ware_obj(name, prof, rim_i, style, parent, seg=72, rfun=None, chip=None):
  return mesh_obj(name, ware_lathe(prof, rim_i, seg, rfun, chip), m_ware(style), parent=parent, uv=False, mats=[m_ware(style), m_biscuit()])
def _tube_uv(bm, u0=0.06, v0=0.2):   # handles: a small patch of plain glaze (outside, below any decoration band)
  uvl = bm.loops.layers.uv.verify()
  for f in bm.faces:
    for l in f.loops: l[uvl].uv = (u0 + 0.6 * l.vert.co.x + 0.3 * l.vert.co.y, v0 + 0.6 * l.vert.co.z)
  return bm
def ware_plate(R=0.128):
  P = [(0, 0.0035), (0.44 * R, 0.0032), (0.48 * R, 0.0), (0.52 * R, 0.0), (0.56 * R, 0.0035), (0.72 * R, 0.0075), (0.9 * R, 0.0165), (R, 0.0215),
       (0.993 * R, 0.0243), (0.97 * R, 0.0238), (0.86 * R, 0.0195), (0.74 * R, 0.0125), (0.62 * R, 0.0085), (0.3 * R, 0.0073), (0, 0.0073)]
  return P, 8
def ware_bowl(R=0.1, H=0.075):
  P = [(0, 0.004), (0.42 * R, 0.004), (0.45 * R, 0.0), (0.5 * R, 0.0), (0.55 * R, 0.006 * H / 0.075), (0.75 * R, 0.022 * H / 0.075), (0.92 * R, 0.048 * H / 0.075),
       (R, 0.07 * H / 0.075), (0.985 * R, H), (0.94 * R, 0.07 * H / 0.075), (0.855 * R, 0.048 * H / 0.075), (0.68 * R, 0.025 * H / 0.075), (0.44 * R, 0.011), (0, 0.009)]
  return P, 8
def ware_cup(r=0.04, h=0.072):
  P = [(0, 0.004), (0.46 * r, 0.004), (0.5 * r, 0.0), (0.6 * r, 0.0), (0.66 * r, 0.006), (0.86 * r, 0.02), (0.98 * r, 0.045), (r, 0.068), (0.985 * r, h),
       (0.93 * r, 0.068), (0.9 * r, 0.045), (0.75 * r, 0.019), (0.46 * r, 0.0085), (0, 0.0078)]
  return P, 8
def c_ware_plate(nm, parent, loc, style='sponged_blue', R=0.128, chip=None, name='dinner plate'):
  n = content(nm, name, 'tool', ['hold', 'place', 'eat'], parent, loc, glaze=style)
  P, ri = ware_plate(R); _ware_obj(n.name + '_plate', P, ri, style, n, 64, chip=chip); return n
def c_ware_bowl(nm, parent, loc, style='yellow_slip', R=0.1, H=0.075, chip=None, name='bowl', count=1):
  n = content(nm, name if count == 1 else 'stack of %d %ss' % (count, name), 'tool', ['hold', 'place', 'eat'], parent, loc, glaze=style, count=count)
  P, ri = ware_bowl(R, H); dz = nest_dz(P, ri)
  for k in range(count): _ware_obj(n.name + '_bowl%d' % k, P, ri, style, n, 56, chip=chip if k == count - 1 else None).location = (0, 0, k * dz)
  return n
def nest_dz(P, ri, gap=0.0012):
  """height one copy of a lathe shape sits above another when nested (its outside on the lower one's inside)"""
  out_, in_ = P[:ri + 1], P[ri:][::-1]
  def at(seq, r):
    for (r0, z0), (r1, z1) in zip(seq, seq[1:]):
      if min(r0, r1) - 1e-9 <= r <= max(r0, r1) + 1e-9 and abs(r1 - r0) > 1e-9: return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return None
  rmax = max(r for r, _ in P); best = 0.0
  for k in range(1, 200):
    r = rmax * k / 200; zo, zi = at(out_, r), at(in_, r)
    if zo is not None and zi is not None: best = max(best, zi - zo + gap)
  return best
def c_ware_cup(nm, parent, loc, rot=(0, 0, 0), style='banded_blue', r=0.04, h=0.072, chip=None, hangs=False):
  """tea cup with a loop handle on +x. Returns (node, handle): handle = bar centre x, bar z span, tube radius (to hang it)."""
  kw = dict(hangs=True) if hangs else {}
  n = content(nm, 'cup', 'tool', ['hold', 'drink'], parent, loc, rot, glaze=style, volume_l=round(math.pi * (0.9 * r) ** 2 * h * 0.8 * 1000, 2), **kw)
  P, ri = ware_cup(r, h); _ware_obj(n.name + '_cup', P, ri, style, n, 48, chip=chip)
  def ro(z):   # outside radius at height z
    for (r0, z0), (r1, z1) in zip(P[:ri + 1], P[1:ri + 1]):
      if z0 <= z <= z1 and z1 > z0: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return r
  tr, hx = 0.0045, r + 0.019
  pts = [Vector((ro(0.058) - 0.002, 0, 0.058)), Vector((r + 0.011, 0, 0.0615)), Vector((hx - 0.002, 0, 0.056)), Vector((hx, 0, 0.049)), Vector((hx, 0, 0.032)),
         Vector((hx - 0.002, 0, 0.025)), Vector((r + 0.009, 0, 0.0195)), Vector((ro(0.022) - 0.002, 0, 0.022))]
  mesh_obj(n.name + '_handle', _tube_uv(bm_tube(pts, tr, 12)), m_ware(style), parent=n, uv=False)
  c_use(n, 'drink', (0.9 * r, 0, h)); c_use(n, 'hold', (hx, 0, 0.04), grip='one_hand')
  return n, dict(x=hx, z0=0.032, z1=0.049, r=tr)
def c_ware_jug(nm, parent, loc, rot=(0, 0, 0), style='treacle', H=0.2, chip=None, name='jug', liquid=None):
  """baluster jug: full belly, short neck, flared lip pulled into a spout on +x, strap handle opposite (-x)."""
  s = H / 0.2
  P = [(0, 0.005 * s), (0.04 * s, 0.005 * s), (0.044 * s, 0.0), (0.05 * s, 0.0), (0.056 * s, 0.008 * s), (0.072 * s, 0.045 * s), (0.077 * s, 0.085 * s), (0.07 * s, 0.13 * s),
       (0.056 * s, 0.163 * s), (0.055 * s, 0.18 * s), (0.064 * s, H), (0.059 * s, H - 0.001 * s), (0.05 * s, 0.18 * s), (0.051 * s, 0.163 * s), (0.065 * s, 0.13 * s), (0.071 * s, 0.085 * s),
       (0.066 * s, 0.045 * s), (0.05 * s, 0.012 * s), (0, 0.011 * s)]
  def spout(t, z, r):
    a = max(0.0, (z - 0.15 * s) / (0.05 * s)) ** 2; d = abs((t + math.pi) % (2 * math.pi) - math.pi)
    return r * (1 + 0.32 * a * max(0, 1 - d / 0.55) ** 1.5 - 0.07 * a * min(1, d / 0.55) * (d < 1.4))
  vol = 0.0 if not liquid else round(math.pi * (0.068 * s) ** 2 * 0.15 * s * 1000, 2)
  if liquid: n = content(nm, '%s of %s' % (name, liquid), 'drink', ['hold', 'open', 'pour', 'drink'], parent, loc, rot, liquid=liquid, volume_l=vol, close='none (open jug)', glaze=style)
  else: n = content(nm, name, 'tool', ['hold', 'pour'], parent, loc, rot, glaze=style)
  _ware_obj(n.name + '_jug', P, 10, style, n, 56, rfun=spout, chip=chip)
  hp = [Vector((-0.053 * s, 0, 0.163 * s)), Vector((-0.095 * s, 0, 0.17 * s)), Vector((-0.112 * s, 0, 0.14 * s)), Vector((-0.106 * s, 0, 0.09 * s)), Vector((-0.085 * s, 0, 0.055 * s)), Vector((-0.07 * s, 0, 0.048 * s))]
  hb = bm_tube(hp, 0.0085 * s, 12)
  for v in hb.verts: v.co.y *= 1.6   # a strap, wider than deep
  mesh_obj(n.name + '_handle', _tube_uv(hb, 0.5, 0.15), m_ware(style), parent=n, uv=False)
  c_use(n, 'pour', (0.09 * s, 0, H)); c_use(n, 'hold', (-0.11 * s, 0, 0.12 * s), grip='one_hand')
  return n

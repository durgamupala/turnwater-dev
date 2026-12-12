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
  cer = mat_once('ceramic', m_ceramic); but = mat_once('butter', lambda: flat_mat('butter', (0.96, 0.86, 0.52), rough=0.5, spec=0.35))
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
def c_cup(nm, parent, loc, rot=(0, 0, 0), espresso=False, liquid=None):
  r, h = (0.03, 0.055) if espresso else (0.042, 0.095)
  n = content(nm, 'espresso cup' if espresso else 'mug', 'tool', ['hold', 'drink'] + (['pour'] if liquid else []), parent, loc, rot, volume_l=round(math.pi * r * r * h * 1000 * 0.8, 2))
  cer = mat_once('ceramic', m_ceramic)
  mesh_obj(n.name + '_cup', bm_lathe([(0, 0), (r * 0.8, 0), (r, h * 0.2), (r * 1.03, h), (r * 0.94, h), (r * 0.9, h * 0.2), (0, h * 0.12)], 40), cer, parent=n)
  mesh_obj(n.name + '_handle', bm_tube([Vector((r * 0.98, 0, h * 0.75)), Vector((r + 0.022, 0, h * 0.7)), Vector((r + 0.022, 0, h * 0.35)), Vector((r * 0.98, 0, h * 0.3))], 0.005 if espresso else 0.007, 12), cer, parent=n)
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
  mt = mat_once('berry', lambda: flat_mat('berry skin', (0.16, 0.03, 0.10), rough=0.35, spec=0.45)); bb = bmesh.new()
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
  n = content(nm, 'pillow', 'tool', ['rest', 'hold'], parent, loc, rot)
  c = bm_box(w, d, 0.15, (0, 0, 0.075), bevel=0.06, seg=5)
  for v in c.verts:
    v.co.z = 0.075 + (v.co.z - 0.075) * (1 - 0.6 * (abs(v.co.x) / (w / 2)) ** 3) * (1 - 0.5 * (abs(v.co.y) / (d / 2)) ** 3); v.co.z += 0.004 * noise.noise(v.co * 20)
  zmin = min(v.co.z for v in c.verts)
  for v in c.verts: v.co.z -= zmin
  mesh_obj(n.name + '_pad', c, mat_once('pillowcase', lambda: scan_mat('pillowcase cotton', 'stretch_poplin', '1k', rough_min=0.75, sat=0.3, target=(0.88, 0.88, 0.86))), parent=n); return n
def c_bottle_wash(nm, name, parent, loc, rgb, rot=(0, 0, 0)):
  n = content(nm, name, 'tool', ['open', 'pour', 'wash'], parent, loc, rot, volume_l=0.4)
  mesh_obj(n.name + '_body', bm_lathe([(0, 0), (0.03, 0), (0.032, 0.01), (0.032, 0.15), (0.022, 0.175), (0.012, 0.18), (0, 0.18)], 32, lambda t, z, r: r * (0.65 if abs(math.sin(t)) > 0.7 else 1)), mat_once('wb%.2f' % rgb[0], lambda: flat_mat('bottle plastic %.2f' % rgb[0], rgb, rough=0.3, spec=0.5)), parent=n)
  cap = empty(n.name + '_cap', (0, 0, 0.18), n, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'open_deg': 120})
  mesh_obj(cap.name + '_flip', bm_lathe([(0, 0), (0.014, 0), (0.014, 0.02), (0, 0.021)], 24), mat_once('capw', lambda: m_cap((0.92, 0.92, 0.9))), parent=cap); return n

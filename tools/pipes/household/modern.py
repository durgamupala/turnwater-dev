# Modern kitchen and living-room appliances for the later eras (VI Jetfall on), one original product family drawn
# for Turnwater: soft slab forms with 4-12 mm radii, 3 mm shadow gaps between panels, a warm oat enamel or graphite
# body, brushed bronze for everything a hand touches (knob collars, handles, levers), and graphite glass for controls.
# No real maker's shape, name or mark is copied. exec'd by make.py in its namespace (helpers, ROOT, ID, USES, META,
# content(), c_*()); each recipe is a function in MODERN_RECIPES. Coordinates: z up, floor or worktop at z=0, the
# front faces -y, metres.
#   stove          60 cm freestanding electric range: glass-ceramic top with coil glow under each zone, tilted
#                  graphite control fascia (4 zone knobs, clock, oven knob), drop-down glass door, enamel cavity
#                  with runners, two racks, grill element, fan cover and lamp, storage drawer with a baking tray
#   tv             55-inch class flat screen on a central pedestal: 6 mm bezel, tapered back housing, chin with IR
#                  window and status light, power key underneath, original picture baked into the screen emitter
#   coffee_machine pump espresso machine with an arched cup bay: bayonet portafilter (walnut grip), gauge with a
#                  turning needle, two shot buttons, steam wand on a ball joint, steam knob, removable drip tray,
#                  clear water tank at the back with a hinged lid, cups on the warmer, beans and a tamper beside it
#   toaster        two-slot toaster: lever on a slide, browning dial, cancel key, element glow, crumb tray, bread
#   kettle         1.7 l cordless jug kettle on a power base: hollow body with water, level window, hinged lid with
#                  a push button, rocker switch and light ring at the handle foot
import bmesh as _bm

OAT = (0.50, 0.44, 0.35); GRAPHITE = (0.030, 0.031, 0.034); BRONZE = (0.70, 0.53, 0.38)
def _enamel(name, rgb, rough):
  # fired enamel is even: tone drift under 1 %, a faint orange peel, slightly glossier where hands go (micro_images,
  # turned down from its default so the panel doesn't read as plaster)
  rgba, r_, n_ = micro_images(rgb, rough, n=512, seed=SEED + sum(map(ord, name)), amp=0.008, ramp=0.06, bump=0.25)
  m = image_mat(name, rgba, r_, spec=0.5, nrm=n_); m['tile'] = 0.3; return m
def mo_enamel(name='body oat enamel', rgb=OAT, rough=0.26): return mat_once('mo_' + name, lambda: _enamel(name, rgb, rough))
def mo_graphite(name='graphite powder coat', rough=0.45): return mat_once('mo_' + name, lambda: flat_mat(name, GRAPHITE, rough=rough, spec=0.4))
def mo_bronze(name='brushed bronze metal'): return mat_once('mo_' + name, lambda: brushed_mat(name, base=BRONZE))
def mo_chrome(): return mat_once('mo_chrome', lambda: flat_mat('chrome metal', (0.86, 0.86, 0.87), rough=0.07, metal=1.0, micro=False))
def mo_steel(): return mat_once('mo_steel', lambda: brushed_mat('brushed steel metal', base=(0.70, 0.70, 0.69)))
def mo_glass(name='clear glass', tint=(0.92, 0.95, 0.94), rough=0.03, tr=1.0):
  return mat_once('mo_' + name, lambda: flat_mat(name, tint, rough=rough, spec=0.5, transmission=tr))
def mo_rubber(): return mat_once('mo_rubber', lambda: flat_mat('rubber foot', (0.02, 0.02, 0.02), rough=0.8, spec=0.2))

# ---------------------------------------------------------------- shape helpers
def mo_round_poly(pts, r, n=6):
  """2D polygon with its corners rounded: r is one radius or one per corner (0 = sharp). Works for concave corners."""
  P = [Vector(p) for p in pts]; R = r if isinstance(r, (list, tuple)) else [r] * len(P); out = []
  for i, p in enumerate(P):
    a, b = P[i - 1], P[(i + 1) % len(P)]; rr = R[i]
    if rr <= 0: out.append(p.copy()); continue
    pa, pb = (a - p).normalized(), (b - p).normalized(); ang = math.acos(max(-1, min(1, pa.dot(pb))))
    t = min(rr / math.tan(ang / 2), (a - p).length * 0.49, (b - p).length * 0.49); rr = t * math.tan(ang / 2)
    c = p + (pa + pb).normalized() * (rr / math.sin(ang / 2)); p1, p2 = p + pa * t, p + pb * t
    a1, a2 = math.atan2(p1.y - c.y, p1.x - c.x), math.atan2(p2.y - c.y, p2.x - c.x); d = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
    for k in range(n + 1): out.append(c + Vector((math.cos(a1 + d * k / n), math.sin(a1 + d * k / n))) * rr)
  return [(v.x, v.y) for v in out]
def mo_prism(prof, a0, a1, axis='x', bevel=0.0, seg=3):
  """prism: 2D profile extruded along axis from a0 to a1, the profile's outline edges bevelled (soft slab look).
  axis 'x': profile is (y, z); 'y': profile is (x, z); 'z': profile is (x, y)."""
  bm = bmesh.new()
  def P(u, v, w): return (w, u, v) if axis == 'x' else ((u, w, v) if axis == 'y' else (u, v, w))
  v0 = [bm.verts.new(P(u, v, a0)) for u, v in prof]; v1 = [bm.verts.new(P(u, v, a1)) for u, v in prof]; n = len(prof)
  for i in range(n): bm.faces.new((v0[i], v0[(i + 1) % n], v1[(i + 1) % n], v1[i]))
  f0 = bm.faces.new(v0[::-1]); f1 = bm.faces.new(v1)
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
  if bevel > 0:
    ed = list({e for f in (f0, f1) for e in f.edges})
    bmesh.ops.bevel(bm, geom=ed + list({v for e in ed for v in e.verts}), offset=bevel, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)
  bm.normal_update(); return bm
def mo_rbox(sx, sy, sz, c=(0, 0, 0), r=0.01, bevel=0.0, axis='y', n=6):
  """box whose four edges around `axis` are rounded with radius r (and the other edges bevelled), e.g. a panel seen
  from the front with soft corners (axis 'y')."""
  if axis == 'y':
    prof = mo_round_poly([(-sx / 2, -sz / 2), (sx / 2, -sz / 2), (sx / 2, sz / 2), (-sx / 2, sz / 2)], r, n); bm = mo_prism(prof, -sy / 2, sy / 2, 'y', bevel)
  elif axis == 'z':
    prof = mo_round_poly([(-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)], r, n); bm = mo_prism(prof, -sz / 2, sz / 2, 'z', bevel)
  else:
    prof = mo_round_poly([(-sy / 2, -sz / 2), (sy / 2, -sz / 2), (sy / 2, sz / 2), (-sy / 2, sz / 2)], r, n); bm = mo_prism(prof, -sx / 2, sx / 2, 'x', bevel)
  bmesh.ops.translate(bm, verts=bm.verts, vec=c); return bm
def mo_open_box(sx, sy, sz, wall, c=(0, 0, 0), r=0.004, open_side='+z'):
  """hollow box open on one side (a tray, a tank, a drawer box): outer skin, inner skin, rim. open_side '+z' or '-y'."""
  bm = bmesh.new(); hx, hy, hz = sx / 2, sy / 2, sz / 2
  def shell(dx, dy, dz, inv):
    b = bm_box(2 * dx, 2 * dy, 2 * dz, (0, 0, 0)); b.normal_update()
    for f in [f for f in b.faces if (f.normal.z > 0.9 if open_side == '+z' else f.normal.y < -0.9)]: b.faces.remove(f)
    if inv: bmesh.ops.reverse_faces(b, faces=b.faces[:])
    return b
  if open_side == '+z': o_, i_ = shell(hx, hy, hz, False), shell(hx - wall, hy - wall, hz - wall / 2, True); bmesh.ops.translate(i_, verts=i_.verts, vec=(0, 0, wall / 2))
  else: o_, i_ = shell(hx, hy, hz, False), shell(hx - wall, hy - wall / 2, hz - wall, True); bmesh.ops.translate(i_, verts=i_.verts, vec=(0, -wall / 2, 0))
  bm_merge(bm, o_); bm_merge(bm, i_)
  # rim: bridge the outer and inner open edges
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6); bm.normal_update()
  bnd = [e for e in bm.edges if e.is_boundary]
  if bnd: bmesh.ops.bridge_loops(bm, edges=bnd)
  if r > 0:
    vert = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6 and abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6]
    if open_side != '+z': vert = [e for e in bm.edges if abs(e.verts[0].co.x - e.verts[1].co.x) < 1e-6 and abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6]
    bmesh.ops.bevel(bm, geom=vert, offset=min(r, wall * 0.45), segments=2, profile=0.5, affect='EDGES', clamp_overlap=True)
  bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(c)); bm.normal_update(); return bm
def mo_boolean(o, cutters, uv_tile=None):
  """cut solids out of a mesh object (exact boolean, the cut faces take the cutter's material), then re-project UVs."""
  for bmc, mc in cutters:
    me = bpy.data.meshes.new('cut'); bmc.to_mesh(me); bmc.free(); co = bpy.data.objects.new('cut', me); sc.collection.objects.link(co); me.materials.append(mc)
    md = o.modifiers.new('b', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
    if hasattr(md, 'material_mode'): md.material_mode = 'TRANSFER'
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.modifier_apply(modifier=md.name); bpy.data.objects.remove(co)
  b = bmesh.new(); b.from_mesh(o.data); b.normal_update(); uv_project(b, uv_tile or (o.active_material.get('tile', 1.0) if o.active_material else 1.0)); b.to_mesh(o.data); b.free()
  for p in o.data.polygons: p.use_smooth = True
  return o
def mo_flat_shade(o, deg=35):
  """sharp panel edges, smooth curves (auto smooth by angle, kept by the glTF exporter as split normals)"""
  b = bmesh.new(); b.from_mesh(o.data); b.normal_update()
  for e in b.edges:
    if len(e.link_faces) == 2 and e.link_faces[0].normal.angle(e.link_faces[1].normal, 0) > math.radians(deg): e.smooth = False
  b.to_mesh(o.data); b.free()
  for p in o.data.polygons: p.use_smooth = True
  return o
def mo_face_uv(o, fn):
  """UVs from a function of the vertex position for faces fn picks (decals: dials, prints, screens)"""
  me = o.data; uvl = me.uv_layers.active or me.uv_layers.new()
  for p in me.polygons:
    for li in p.loop_indices:
      v = o.matrix_basis @ me.vertices[me.loops[li].vertex_index].co; r_ = fn(v, p.normal)
      if r_ is not None: uvl.data[li].uv = r_
def mo_knurl(r, h, flutes=36, depth=0.0006, seg=None, top_r=None, inner=0.0):
  """fluted (knurled) collar: a short cylinder whose radius dips at each flute, axis z, from z=0 to h; inner > 0
  makes it a ring (a bezel) with that bore"""
  seg = seg or flutes * 4
  if inner > 0:
    return bm_lathe([(inner, 0), (r, 0), (r, h * 0.12), (r, h * 0.88), (top_r or r * 0.96, h), (inner, h), (inner, 0)], seg,
                    rfun=lambda t, z, rr: rr - (depth * (0.5 - 0.5 * math.cos(flutes * t)) if 0.05 * h < z < 0.95 * h and rr > inner + 1e-6 else 0))
  return bm_lathe([(0, 0), (r, 0), (r, h * 0.12), (r, h * 0.88), (top_r or r * 0.96, h), (0, h)], seg, rfun=lambda t, z, rr: rr - (depth * (0.5 - 0.5 * math.cos(flutes * t)) if 0.05 * h < z < 0.95 * h and rr > 0 else 0))
def mo_axis(bm, fwd):
  """turn a z-axis part so its axis points along fwd (unit vector)"""
  q = Vector((0, 0, 1)).rotation_difference(Vector(fwd)); bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=q.to_matrix()); return bm

# ---------------------------------------------------------------- baked prints (numpy, linear RGB)
def _srgb(a): a = np.clip(a, 0, 1); return np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055)
def _rgba(col): return np.dstack([_srgb(col).astype(np.float32), np.ones(col.shape[:2], np.float32)])
SEG7 = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcfgd'}
def draw_digits(img, text, x0, y0, h, col, w=None, th=None):
  """seven-segment digits (original, drawn here) into img (H,W,3) at pixel x0,y0 (top-left), digit height h"""
  w = w or int(h * 0.55); th = th or max(2, int(h * 0.12)); x = x0
  for ch in text:
    if ch == ':':
      for yy in (y0 + h * 0.3, y0 + h * 0.7): img[int(yy) - th // 2:int(yy) + th // 2 + 1, x + th // 2:x + th + th // 2] = col
      x += th * 3; continue
    s = SEG7.get(ch, ''); hh = h // 2
    seg = {'a': (x + th, y0, w - 2 * th, th), 'g': (x + th, y0 + hh - th // 2, w - 2 * th, th), 'd': (x + th, y0 + h - th, w - 2 * th, th),
           'f': (x, y0 + th, th, hh - th), 'b': (x + w - th, y0 + th, th, hh - th), 'e': (x, y0 + hh + th // 2, th, hh - th), 'c': (x + w - th, y0 + hh + th // 2, th, hh - th)}
    for k in s:
      sx, sy, sw, sh = seg[k]; img[sy:sy + sh, sx:sx + sw] = col
    x += w + th * 2
def screen_picture(W=1024, H=576, seed=7):
  """original picture for a screen (linear RGB): dusk over a strait with two islands, a low sun and its path on the
  water, a small sail; drawn from noise here, nothing taken from anywhere"""
  g = np.random.default_rng(seed); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); u, v = xx / W, yy / H
  hz = 0.58; sky = np.zeros((H, W, 3), np.float32); t = np.clip(v / hz, 0, 1)[..., None]
  top, mid, low = np.array([0.05, 0.09, 0.22]), np.array([0.45, 0.32, 0.42]), np.array([1.0, 0.55, 0.22])
  sky = np.where(t < 0.6, top + (mid - top) * (t / 0.6), mid + (low - mid) * ((t - 0.6) / 0.4))
  sx_, sy_ = 0.63, hz - 0.07; d = np.hypot((u - sx_) * W / H, v - sy_)
  sky += (np.exp(-(d / 0.035) ** 2) * 3.0 + np.exp(-(d / 0.18) ** 2) * 0.45)[..., None] * np.array([1.0, 0.75, 0.45])
  for k in range(5):   # long thin clouds lit from below
    cy = 0.12 + 0.08 * k + g.uniform(-0.02, 0.02); cl = np.exp(-((v - cy - 0.01 * np.sin(u * 9 + k)) / 0.012) ** 2) * np.clip(np.sin(u * 3.1 + k * 1.7) * 0.8 + 0.3, 0, 1)
    sky = sky * (1 - 0.5 * cl[..., None]) + cl[..., None] * np.array([1.0, 0.6, 0.45]) * (0.35 + 0.1 * k)
  def ridge(x, base, amp, f, ph): return base - amp * (0.55 * np.sin(x * f + ph) + 0.3 * np.sin(x * f * 2.3 + ph * 1.7) + 0.15 * np.sin(x * f * 5.1)) ** 2
  img = sky.copy()
  for (x0, x1, amp, col) in ((0.0, 0.42, 0.16, (0.06, 0.05, 0.08)), (0.72, 1.0, 0.09, (0.09, 0.07, 0.11))):
    m = (u > x0) & (u < x1); rx = np.clip((u - x0) / (x1 - x0), 0, 1); top_ = hz - amp * np.sin(np.pi * rx) ** 0.8 * (0.8 + 0.2 * np.sin(rx * 23)); land = m & (v > top_) & (v <= hz)
    img[land] = np.array(col) * (1 + 0.3 * (v[land] - hz) / amp)[:, None]
  sea = v > hz; dv = (v - hz) / (1 - hz); refl = sky[(np.clip(2 * hz - v, 0, hz - 1e-3) * H).astype(int), xx.astype(int)]
  ripple = 0.6 + 0.4 * np.sin(yy * (0.9 + dv * 1.5) * 3.0 + np.sin(xx * 0.05) * 2.0)
  img[sea] = (refl[sea] * 0.55 * ripple[sea][:, None] + np.array([0.02, 0.04, 0.07]) * (1 + dv[sea, None]))
  path = sea & (np.abs(u - sx_) < 0.015 + 0.12 * dv) & (np.sin(yy * 1.3 + xx * 0.11) > 0.2 - 0.6 * dv)
  img[path] += np.array([1.0, 0.65, 0.35]) * 0.9 * (1 - dv[path, None])
  # a small sail (two triangles) on the water, left of the sun path
  bx, by = 0.48, hz + 0.05
  sail = (np.abs(u - bx) * W < (by - v) * H * 0.38) & (v < by) & (v > by - 0.06) & (u > bx - 0.001)
  hull = (np.abs(u - bx) < 0.016) & (v > by) & (v < by + 0.008); img[sail | hull] = np.array([0.03, 0.025, 0.04])
  vig = 1 - 0.25 * (((u - 0.5) * 1.6) ** 2 + ((v - 0.5) * 1.4) ** 2); return np.clip(img * vig[..., None], 0, 1).astype(np.float32)

# ================================================================ stove
def r_stove():
  Wd, Dp, Ht = 0.60, 0.60, 0.90; y0 = -Dp / 2; parts = []
  oat = mo_enamel(); gph = mo_graphite(); brz = mo_bronze(); steel = mo_steel()
  cav = mat_once('mo_cav', lambda: flat_mat('cavity enamel speckled', (0.022, 0.025, 0.033), rough=0.28, spec=0.5))
  wire = mat_once('mo_wire', lambda: flat_mat('rack chrome wire metal', (0.78, 0.78, 0.79), rough=0.18, metal=1.0, micro=False))
  zp, zd0, zd1, zo0, zo1, zf0, zf1 = 0.095, 0.10, 0.185, 0.19, 0.775, 0.78, 0.886   # plinth, drawer, oven door, fascia
  # carcass: two oat side panels (rolled front edge), a dark back, a top tray under the glass, the cavity
  for sx in (-1, 1):
    parts.append(mo_flat_shade(mesh_obj(ID + '_side%d' % sx, mo_rbox(0.016, Dp - 0.012, Ht - 0.012, (sx * (Wd / 2 - 0.008), 0.006, (Ht - 0.012) / 2), r=0.006, axis='z', bevel=0.003), oat)))
  parts.append(mesh_obj(ID + '_back', bm_box(Wd - 0.034, 0.012, Ht - 0.02, (0, Dp / 2 - 0.006, (Ht - 0.02) / 2 + 0.004), bevel=0.002), gph))
  parts.append(mesh_obj(ID + '_toptray', bm_box(Wd - 0.032, Dp - 0.03, 0.01, (0, 0.012, Ht - 0.017)), gph))
  # cavity: an enamel liner open to the front, set 2.5 cm behind the door, with its front frame
  cw, ch_, cd = Wd - 0.10, zo1 - zo0 - 0.11, Dp - 0.13; cz0 = zo0 + 0.05; cy0 = y0 + 0.035
  ln = mo_open_box(cw, cd, ch_, 0.006, open_side='-y'); bmesh.ops.translate(ln, verts=ln.verts, vec=(0, cy0 + cd / 2, cz0 + ch_ / 2)); parts.append(mesh_obj(ID + '_cavity', ln, cav))
  fr = bmesh.new()
  for (xa, xb, za, zb) in ((-Wd / 2 + 0.016, Wd / 2 - 0.016, zd1 + 0.004, cz0), (-Wd / 2 + 0.016, Wd / 2 - 0.016, cz0 + ch_, zo1), (-Wd / 2 + 0.016, -cw / 2, cz0, cz0 + ch_), (cw / 2, Wd / 2 - 0.016, cz0, cz0 + ch_)):
    bm_merge(fr, bm_box(xb - xa, 0.012, zb - za, ((xa + xb) / 2, cy0 + 0.006 - 0.012, (za + zb) / 2)))
  parts.append(mesh_obj(ID + '_frontframe', fr, gph))
  # side runners (wire ladders) and the rear fan cover, grill element under the roof, lamp
  rb = bmesh.new()
  for sx in (-1, 1):
    x = sx * (cw / 2 - 0.009)
    for k in range(4): z = cz0 + 0.07 + k * 0.085; rb = bm_merge(rb, bm_tube([Vector((x, cy0 + 0.03, z)), Vector((x, cy0 + cd - 0.04, z))], 0.0025, 8))
    for y in (cy0 + 0.03, cy0 + cd - 0.04): rb = bm_merge(rb, bm_tube([Vector((x, y, cz0 + 0.06)), Vector((x, y, cz0 + 0.07 + 3 * 0.085 + 0.01))], 0.0025, 8))
  parts.append(mesh_obj(ID + '_runners', rb, wire))
  n_ = 512; yy, xx = (np.mgrid[0:n_, 0:n_] + 0.5) / n_ * 2 - 1; r_ = np.hypot(xx, yy); a_ = np.arctan2(yy, xx); col = np.full((n_, n_, 3), 0.03, np.float32)
  slots = (np.abs(((r_ * 9) % 1) - 0.5) < 0.18) & (np.abs(np.sin(a_ * 14 + r_ * 6)) > 0.35) & (r_ > 0.16) & (r_ < 0.92); col[slots] = 0.004
  col[(r_ > 0.94) | ((r_ < 0.14) & (r_ > 0.1))] = 0.045
  fanm = image_mat('fan cover enamel', _rgba(col), 0.32, spec=0.45, nrm=height_to_normal(-slots.astype(np.float32) * 0.5, 2.0).astype(np.float32))
  fc = bm_lathe([(0, 0.0), (0.105, 0.0), (0.11, 0.004), (0.11, 0.012), (0, 0.012)], 48); mo_axis(fc, (0, -1, 0)); uvl = fc.loops.layers.uv.verify()
  for f in fc.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.22 + 0.5, l.vert.co.z / 0.22 + 0.5)
  parts.append(mesh_obj(ID + '_fancover', fc, fanm, uv=False)); parts[-1].location = (0, cy0 + cd - 0.006, cz0 + ch_ * 0.52)
  zg = cz0 + ch_ - 0.025; yfr, ybk, ywl = cy0 + 0.05, cy0 + cd - 0.07, cy0 + cd - 0.006; xs = [-cw / 2 + 0.05 + k * (cw - 0.1) / 7 for k in range(8)]
  gp = [Vector((xs[0], ywl, zg))]
  for k, x in enumerate(xs): gp += [Vector((x, ybk if k % 2 == 0 else yfr, zg)), Vector((x, yfr if k % 2 == 0 else ybk, zg))]
  gp.append(Vector((xs[-1], ywl, zg)))
  gmat = mat_once('mo_grill', lambda: flat_mat('grill element emissive', (0.08, 0.08, 0.085), rough=0.4, spec=0.4, emit=((1.0, 0.2, 0.03), 0.0)))
  parts.append(mesh_obj(ID + '_grill', bm_tube(gp, 0.0045, 10), gmat))
  lampm = mat_once('mo_lamp', lambda: flat_mat('oven lamp emissive', (0.85, 0.82, 0.74), rough=0.35, emit=((1.0, 0.82, 0.6), 0.0), micro=False))
  lb = bm_lathe([(0, 0), (0.022, 0), (0.024, 0.006), (0.016, 0.014), (0, 0.016)], 24); mo_axis(lb, (1, 0, 0)); parts.append(mesh_obj(ID + '_ovenlamp', lb, lampm))
  parts[-1].location = (-cw / 2 + 0.006, cy0 + cd - 0.05, cz0 + ch_ - 0.06)
  # glass-ceramic top: 5 mm glass with a ground edge, printed zone rings, sitting in a thin steel trim
  gw, gd, gt = Wd - 0.008, Dp - 0.012, 0.005; ztop = Ht - 0.012
  zones = [(-0.135, -0.11, 0.095), (0.135, -0.13, 0.075), (-0.135, 0.13, 0.075), (0.135, 0.11, 0.105)]   # x, y, radius (m): front-left large, back-right largest
  N = 1024; yy, xx = (np.mgrid[0:N, 0:N] + 0.5) / N; X, Y = (xx - 0.5) * gw, (0.5 - yy) * gd   # image row 0 = back (+y)
  col = np.full((N, N, 3), 0.018, np.float32)   # glass-ceramic reads near black, not a black bake
  for zx, zy, zr in zones:
    d = np.hypot(X - zx, Y - zy); dash = (np.sin(np.arctan2(Y - zy, X - zx) * (zr * 420)) > -0.2)
    col[(np.abs(d - zr) < 0.0008) & dash] = 0.09; col[np.abs(d - zr * 0.55) < 0.0005] = 0.04
  for k, (zx, zy, zr) in enumerate(zones):   # a small zone map at the front centre: four dots, the one for each knob
    cxp, cyp = -0.03 + (0.018 if zx > 0 else 0) + 0.0, -gd / 2 + 0.03 + (0.016 if zy > 0 else 0); col[np.hypot(X - cxp, Y - cyp) < 0.0035] = 0.12
  sm = np.kron(np.clip(np.random.default_rng(SEED).normal(0, 1, (32, 32)), -2, 2), np.ones((N // 32, N // 32))); rr_ = np.clip(0.05 + 0.04 * np.abs(sm) * (np.random.default_rng(3).random((N, N)) > 0.3), 0.03, 0.2).astype(np.float32)
  glass = image_mat('cooktop glass ceramic', _rgba(col), rr_, spec=0.5)
  tb = mo_rbox(gw, gd, gt, (0, 0, ztop + gt / 2), r=0.004, axis='z', bevel=0.0018); uvl = tb.loops.layers.uv.verify()
  for f in tb.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / gw + 0.5, l.vert.co.y / gd + 0.5)
  parts.append(mesh_obj(ID + '_glass', tb, glass, uv=False))
  trim = bmesh.new()
  for (sx_, sy_, cx_, cy_) in ((Wd, 0.004, 0, -Dp / 2 + 0.002), (Wd, 0.004, 0, Dp / 2 - 0.006)): bm_merge(trim, bm_box(sx_, sy_, 0.008, (cx_, cy_, ztop + 0.002), bevel=0.0012))
  parts.append(mesh_obj(ID + '_trim', trim, steel))
  # zone heaters: a disc a hair above the glass carrying the printed ring; its emission is a glowing coil spiral
  M = 256; yy, xx = (np.mgrid[0:M, 0:M] + 0.5) / M * 2 - 1; rr, aa = np.hypot(xx, yy), np.arctan2(yy, xx)
  coil = np.clip(1 - np.abs(((rr * 7 - aa / (2 * math.pi)) % 1) - 0.5) / 0.16, 0, 1) * (rr < 0.93) * (rr > 0.1)
  em_img = _rgba(coil[..., None] * np.array([1.0, 0.16, 0.02], np.float32)[None, None, :] * (0.7 + 0.3 * (1 - rr))[..., None])
  for k, (zx, zy, zr) in enumerate(zones):
    m, nt, bs = _img_mat('zone%d glass emissive' % k); m['tile'] = 1.0
    base = np.full((M, M, 3), 0.018, np.float32); base[(np.abs(rr - 0.96) < 0.008) & (np.sin(aa * zr * 420) > -0.2)] = 0.09
    for nm_, arr, slot in (('_d', _rgba(base), 'Base Color'), ('_e', em_img, 'Emission Color')):
      im = bpy.data.images.new('zone%d%s' % (k, nm_), M, M, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).ravel().astype(np.float32)); im.pack()
      t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs[slot])
    bs.inputs['Roughness'].default_value = 0.07; bs.inputs['Specular IOR Level'].default_value = 0.5; bs.inputs['Emission Strength'].default_value = 0.0
    zb_ = bm_lathe([(0, ztop + gt + 0.0003), (zr / 0.96, ztop + gt + 0.0003), (zr / 0.96, ztop + gt + 0.0006), (0, ztop + gt + 0.0006)], 64)
    uvl = zb_.loops.layers.uv.verify()
    for f in zb_.faces:
      for l in f.loops: l[uvl].uv = (l.vert.co.x * 0.96 / zr * 0.5 + 0.5, l.vert.co.y * 0.96 / zr * 0.5 + 0.5)
    o = mesh_obj(ID + '_zone%d' % k, zb_, m, uv=False); o.location = (zx, zy, 0); parts.append(o)
    use_point('cook%d' % k, (zx, zy, ztop + gt), 'cook', zone=k, radius_m=zr, max_w=2300 if zr > 0.09 else 1400, emitter=ID + '_zone%d' % k)
  # control fascia: graphite glass tilted back 12 deg, printed zone glyphs over each knob, a clock window
  dd = 0.042; tilt = math.radians(12); fy0 = y0 - dd - 0.003; fh = zf1 - zf0; fprof = [(fy0, zf0), (fy0 + 0.05, zf0), (fy0 + 0.05, zf1), (fy0 + fh * math.tan(tilt), zf1)]
  fb = mo_prism(mo_round_poly(fprof, [0.002, 0, 0, 0.006], 3), -Wd / 2 + 0.002, Wd / 2 - 0.002, 'x', bevel=0.002, seg=2)
  F = 1024; FH = 192; fc_ = np.full((FH, F, 3), 0.012, np.float32); knx = [-0.235, -0.168, -0.101, -0.034]; kox = 0.212; kz = zf0 + fh * 0.5
  def px_(x): return int((x + Wd / 2) / Wd * F)
  for k, x in enumerate(knx):   # four-dot map above each zone knob, its zone's dot filled
    zx, zy, _ = zones[k]
    for dxk in (-1, 1):
      for dyk in (-1, 1):
        cxp, cyp = px_(x) + dxk * 7, int(FH * 0.12) + (-dyk) * 7; on = (dxk == (1 if zx > 0 else -1)) and (dyk == (1 if zy > 0 else -1))
        yy_, xx_ = np.mgrid[0:FH, 0:F]; fc_[np.hypot(xx_ - cxp, yy_ - cyp) < (3.6 if on else 2.2)] = 0.5 if on else 0.18
  for x in knx + [kox]:   # fine tick ring around each knob
    yy_, xx_ = np.mgrid[0:FH, 0:F]; d_ = np.hypot(xx_ - px_(x), (yy_ - FH * 0.5)); ang = np.arctan2(yy_ - FH * 0.5, xx_ - px_(x))
    fc_[(np.abs(d_ - 36) < 1.3) & (np.sin(ang * 24) > 0.6) & (ang > -2.6) & (ang < 2.6 - (0 if x == kox else 0))] = 0.22
  fasc = image_mat('control fascia glass', _rgba(fc_), 0.08, spec=0.5); o = mesh_obj(ID + '_fascia', fb, fasc)
  def fuv(v, n):
    if n.y < -0.5: return ((v.x + Wd / 2) / Wd, 1 - (v.z - zf0) / fh)
    return ((v.x + Wd / 2 + (v.y - fy0)) / Wd, 1 - (v.z - zf0 + (v.y - fy0)) / fh)   # 13 Dec glb_audit uvstretch: edges were one UV point (zero area); same scale as the front, the black margin
  mo_face_uv(o, fuv); parts.append(o)
  fn = Vector((0, -math.cos(tilt), math.sin(tilt)))   # fascia outward normal
  def on_fascia(x, z, out=0.0): return Vector((x, fy0 + (z - zf0) * math.tan(tilt), z)) + fn * out
  # clock: an emissive window with drawn seven-segment digits (warm white), always lit
  D = np.zeros((64, 192, 3), np.float32); draw_digits(D, '7:45', 34, 12, 40, np.array([1.0, 0.78, 0.5], np.float32))
  dm, nt, bs = _img_mat('clock display glass'); dm['tile'] = 1.0; im = bpy.data.images.new('clock_e', 192, 64, alpha=True); im.pixels.foreach_set(np.ascontiguousarray(_rgba(D)[::-1]).ravel()); im.pack()
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 2.0
  bs.inputs['Base Color'].default_value = (0.01, 0.01, 0.012, 1); bs.inputs['Roughness'].default_value = 0.1
  cbm = mo_rbox(0.072, 0.0012, 0.026, (0, 0, 0), r=0.003, axis='y'); q = Vector((0, -1, 0)).rotation_difference(fn); bmesh.ops.rotate(cbm, verts=cbm.verts, cent=(0, 0, 0), matrix=q.to_matrix())
  uvl = cbm.loops.layers.uv.verify(); qi = q.inverted()
  for f in cbm.faces:
    for l in f.loops: lv = qi @ l.vert.co; l[uvl].uv = (lv.x / 0.072 + 0.5, lv.z / 0.026 + 0.5)
  o = mesh_obj(ID + '_clock', cbm, dm, uv=False); o.location = on_fascia(0.10, kz, 0.0005); parts.append(o)
  # knobs: knurled bronze collar, graphite cap, a bronze pointer line; each a rotate node targeting its zone
  kcap = mat_once('mo_kcap', lambda: flat_mat('knob cap graphite', GRAPHITE, rough=0.35, spec=0.45))
  for k, x in enumerate(knx + [kox]):
    r0 = 0.019 if k < 4 else 0.023; c = on_fascia(x, kz)
    tgt = ID + '_zone%d' % k if k < 4 else ID + '_light_oven'
    kn = empty(ID + '_knob%d' % k, c, ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': list(fn), 'range_deg': [0, 300 if k < 4 else 330], 'target': tgt,
                                               **({'settings': ['off', 1, 2, 3, 4, 5, 6, 7, 8, 9]} if k < 4 else {'programs': ['off', 'light', 'fan', 'fan grill', 'top and bottom', 'grill', 'defrost'], 'temp_c': [50, 250]})})
    kb = mo_knurl(r0, 0.010, flutes=40); mo_axis(kb, fn); mesh_obj(ID + '_knob%d_collar' % k, kb, brz, parent=kn)
    cp = bm_lathe([(0, 0.0095), (r0 * 0.93, 0.0095), (r0 * 0.93, 0.024), (r0 * 0.85, 0.028), (0, 0.029)], 48); mo_axis(cp, fn); mesh_obj(ID + '_knob%d_cap' % k, cp, kcap, parent=kn)
    pl = bm_box(0.0024, r0 * 0.9, 0.0016, (0, r0 * 0.4, 0.0292)); mo_axis(pl, fn); mesh_obj(ID + '_knob%d_mark' % k, pl, brz, parent=kn)
    use_point('knob%d' % k, c + fn * 0.045, 'switch', target=ID + '_knob%d' % k, press='turn')
  # plinth: recessed graphite kick strip and four levelling feet under the sides
  parts.append(mesh_obj(ID + '_plinth', bm_box(Wd - 0.034, 0.012, zp - 0.012, (0, y0 + 0.045, (zp - 0.012) / 2 + 0.012)), gph))
  for sx in (-1, 1):
    for sy in (-1, 1):
      ft = bm_lathe([(0, 0), (0.016, 0), (0.016, 0.004), (0.009, 0.007), (0.009, 0.014), (0, 0.014)], 20); bmesh.ops.translate(ft, verts=ft.verts, vec=(sx * (Wd / 2 - 0.03), sy * (Dp / 2 - 0.05), 0.0))
      parts.append(mesh_obj(ID + '_foot%d%d' % (sx, sy), ft, gph))
  for o in parts:
    if o.name.startswith(ID + '_side'):   # sides stand on the feet line, not on the floor (2 mm toe gap)
      for v in o.data.vertices: v.co.z = max(v.co.z, 0.012)
  parts.append(mesh_obj(ID + '_base', bm_box(Wd - 0.034, Dp - 0.10, 0.008, (0, 0.03, 0.016)), gph))
  finish_static(parts)
  # oven door: hinge on its outer bottom edge, the door lies forward (inner side up) when open
  dd = 0.042; hz = zo0; dh = zo1 - zo0; dwid = Wd - 0.006
  dr = empty(ID + '_door_oven', (0, y0 - dd - 0.003, hz), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': 88, 'mass_kg': 8, 'soft_close': True})
  wx0, wx1, wz0, wz1 = -dwid / 2 + 0.07, dwid / 2 - 0.07, 0.075, dh - 0.11   # window in door coordinates
  frit = mat_once('mo_frit', lambda: flat_mat('door glass graphite print', (0.012, 0.012, 0.014), rough=0.05, spec=0.5, micro=False))
  win = mat_once('mo_win', lambda: flat_mat('door window tinted glass', (0.35, 0.33, 0.30), rough=0.03, spec=0.5, transmission=1.0))
  fr = bmesh.new()
  for (xa, xb, za, zb) in ((-dwid / 2, dwid / 2, 0.0, wz0), (-dwid / 2, dwid / 2, wz1, dh), (-dwid / 2, wx0, wz0, wz1), (wx1, dwid / 2, wz0, wz1)):
    bm_merge(fr, bm_box(xb - xa, 0.006, zb - za, ((xa + xb) / 2, 0.003, (za + zb) / 2)))
  bmesh.ops.remove_doubles(fr, verts=fr.verts[:], dist=1e-6); mesh_obj(ID + '_door_outer', fr, frit, parent=dr)
  mesh_obj(ID + '_door_window', bm_box(wx1 - wx0, 0.006, wz1 - wz0, ((wx0 + wx1) / 2, 0.003, (wz0 + wz1) / 2)), win, parent=dr)
  ib = bmesh.new()   # steel carrier behind the glass (a frame), inner clear pane, dark seal
  for (xa, xb, za, zb) in ((-dwid / 2 + 0.004, dwid / 2 - 0.004, 0.004, wz0 - 0.01), (-dwid / 2 + 0.004, dwid / 2 - 0.004, wz1 + 0.01, dh - 0.004), (-dwid / 2 + 0.004, wx0 - 0.01, wz0 - 0.01, wz1 + 0.01), (wx1 + 0.01, dwid / 2 - 0.004, wz0 - 0.01, wz1 + 0.01)):
    bm_merge(ib, bm_box(xb - xa, dd - 0.010, zb - za, ((xa + xb) / 2, 0.006 + (dd - 0.010) / 2, (za + zb) / 2)))
  mesh_obj(ID + '_door_carrier', ib, gph, parent=dr)
  mesh_obj(ID + '_door_inner', bm_box(wx1 - wx0 + 0.028, 0.005, wz1 - wz0 + 0.028, ((wx0 + wx1) / 2, dd - 0.0075, (wz0 + wz1) / 2)), mo_glass('inner door glass', (0.85, 0.86, 0.84)), parent=dr)
  hl = 0.40; hy = -0.042; hzc = dh - 0.045
  mesh_obj(ID + '_door_handle', bm_tube([Vector((x, hy, hzc)) for x in np.linspace(-hl / 2, hl / 2, 12)], 0.0095, 24), brz, parent=dr)
  for sx in (-1, 1): mesh_obj(ID + '_door_post%d' % sx, bm_taper_leg((sx * (hl / 2 - 0.03), hy + 0.006, hzc), (sx * (hl / 2 - 0.03), 0.0, hzc), 0.011, 0.014, round_=True, seg=16), brz, parent=dr)
  for j, lvl in enumerate((1, 2)):
    zr_ = cz0 + 0.07 + lvl * 0.085 + 0.0025 + 0.0028; n = content('rack%d' % j, 'oven rack', 'tool', ['hold', 'slide'], ROOT, (0, cy0 + cd / 2 - 0.005, zr_), support='wire')
    rw, rd = cw / 2 - 0.010, cd / 2 - 0.035; ring = [Vector((x, y, 0)) for x, y in mo_round_poly([(-rw, -rd), (rw, -rd), (rw, rd), (-rw, rd)], 0.012, 3)]
    rk = bm_tube(ring + [ring[0]], 0.0028, 8, caps=False)
    for x in np.linspace(-rw + 0.02, rw - 0.02, 18): bm_merge(rk, bm_tube([Vector((x, -rd, 0.0026)), Vector((x, rd, 0.0026))], 0.0018, 6))
    bm_merge(rk, bm_tube([Vector((-rw, -rd + 0.03, 0.0035)), Vector((rw, -rd + 0.03, 0.0035))], 0.0022, 6))
    mesh_obj(n.name + '_wire', rk, wire, parent=n); c_use(n, 'hold', (0, -rd, 0.01), grip='two_hands')
  empty(ID + '_light_oven', (-cw / 2 + 0.02, cy0 + cd - 0.05, cz0 + ch_ - 0.06), ROOT, {'use': 'light', 'on_by': 'use_knob4', 'lumen': 300, 'kelvin': 2800, 'emitter': ID + '_ovenlamp'})
  empty(ID + '_heat_grill', (0, cy0 + cd / 2, zg), ROOT, {'use': 'light', 'on_by': 'use_knob4', 'program': 'grill', 'emitter': ID + '_grill', 'emit_strength': 3.0})
  use_point('open_oven', (0, y0 - 0.6, 0.75), 'open', target='door_oven', reach=0.7, look_at=[0, cy0 + cd * 0.6, cz0 + 0.12])
  use_point('bake', (0, cy0 + cd / 2, cz0 + 0.1), 'cook', program_by='use_knob4', temp_c=[50, 250], volume_l=round(cw * cd * ch_ * 1000))
  # storage drawer: a finger-pull front over an open steel box, slides 36 cm, holds a baking tray
  dr2 = empty(ID + '_drawer', (0, 0, 0), ROOT, {'use': 'open', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.36})
  fz0, fz1 = zd0 + 0.002, zd1 - 0.002; pull = 0.018
  mesh_obj(ID + '_drawer_front', mo_rbox(Wd - 0.006, 0.02, fz1 - fz0 - pull, (0, y0 - dd - 0.003 + 0.01, fz0 + (fz1 - fz0 - pull) / 2), r=0.003, axis='y', bevel=0.002), gph, parent=dr2)
  mesh_obj(ID + '_drawer_lip', mo_rbox(Wd - 0.006, 0.006, pull - 0.004, (0, y0 - dd - 0.003 + 0.017, fz1 - pull / 2), r=0.002, axis='y'), gph, parent=dr2)
  mesh_obj(ID + '_drawer_pullshadow', bm_box(Wd - 0.03, 0.014, pull - 0.004, (0, y0 - dd - 0.003 + 0.007, fz1 - pull / 2)), brz, parent=dr2)
  bxw, bxd, bxh = Wd - 0.07, Dp - 0.16, (zd1 - zd0) - 0.025; byc = y0 - dd + 0.02 + bxd / 2 + 0.002
  bx = mo_open_box(bxw, bxd, bxh, 0.004); bmesh.ops.translate(bx, verts=bx.verts, vec=(0, byc, zd0 + 0.006 + bxh / 2)); mesh_obj(ID + '_drawer_box', bx, gph, parent=dr2)
  n = content('tray', 'baking tray', 'tool', ['hold', 'bake', 'cook'], dr2, (0, byc, zd0 + 0.010))
  mesh_obj(n.name + '_tray', mo_open_box(bxw - 0.03, bxd - 0.05, 0.02, 0.0012, r=0.008), mat_once('mo_traym', lambda: flat_mat('baking tray enamel', (0.02, 0.022, 0.03), rough=0.3, spec=0.5)), parent=n).location = (0, 0, 0.01)
  ob = byc - 0.36
  use_point('open_drawer', (0, ob - 0.3, 0.55), 'open', target='drawer', reach=0.7, look_at=[0, ob, zd0 + 0.02])
  (z0x, z0y, _), (z3x, z3y, _) = zones[0][:3], zones[3][:3]
  c_pan('pan', ROOT, (z0x - 0.04, z0y, ztop + gt + 0.0006), (0, 0, math.radians(200))); c_kettle('kettle', ROOT, (z3x, z3y, ztop + gt + 0.0006), (0, 0, math.radians(-140)))
  META.update(era='VI', type='stove', mass_kg=52, power_w=9200, front=[0, -1], design='Turnwater home line: oat enamel, graphite glass, brushed bronze')

# ================================================================ television
def r_tv():
  Wp, Hp = 1.218, 0.685; bz = 0.006; W_, H_ = Wp + 2 * bz, Hp + 2 * bz + 0.008; th = 0.0085; parts = []
  gph = mo_graphite('bezel anodised graphite', 0.38); back = mo_graphite('back housing graphite', 0.55); champ = mo_bronze('stand brushed champagne metal')
  z0 = 0.075; zc = z0 + H_ / 2   # panel bottom edge 7.5 cm above the worktop: the stand shows under it
  pic = screen_picture(); m, nt, bs = _img_mat('screen glass emissive'); m['tile'] = 1.0
  _sp = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'assets', 'screen_dawn.jpg')
  if os.environ.get('TV_PICTURE', 'photo') == 'photo' and os.path.exists(_sp):   # 16 Dec (owner: "add screen content"): a real photo on screen (CC0 Poly Haven kiara_1_dawn, 16:9 crop); the drawn dusk read as an illustration
    im = bpy.data.images.load(_sp); im.pack()
  else:
    im = bpy.data.images.new('screen_picture', pic.shape[1], pic.shape[0], alpha=True); im.pixels.foreach_set(np.ascontiguousarray(_rgba(pic)[::-1]).ravel()); im.pack()
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = 0.0
  bs.inputs['Base Color'].default_value = (0.006, 0.0065, 0.007, 1); bs.inputs['Roughness'].default_value = 0.14; bs.inputs['Specular IOR Level'].default_value = 0.45
  # panel: one slab with 2 mm radius corners, screen face inset 0.4 mm, chin strip below
  parts.append(mo_flat_shade(mesh_obj(ID + '_panel', mo_rbox(W_, th, H_, (0, 0, zc), r=0.004, axis='y', bevel=0.0015), gph)))
  sb = bm_box(Wp, 0.0008, Hp, (0, -th / 2 - 0.0004, zc + 0.004)); uvl = sb.loops.layers.uv.verify()
  for f in sb.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / Wp + 0.5, (l.vert.co.z - (zc + 0.004)) / Hp + 0.5)
  parts.append(mesh_obj(ID + '_screen', sb, m, uv=False))
  irm = mat_once('mo_ir', lambda: flat_mat('ir window smoked glass', (0.02, 0.012, 0.012), rough=0.08, spec=0.5, micro=False))
  parts.append(mesh_obj(ID + '_irwin', mo_rbox(0.03, 0.0008, 0.0035, (0.0, -th / 2 - 0.0004, z0 + bz * 0.5 + 0.001), r=0.0015, axis='y'), irm))
  led = mat_once('mo_led', lambda: flat_mat('status light lens', (0.3, 0.05, 0.02), rough=0.2, emit=((1.0, 0.25, 0.06), 0.4), micro=False))
  parts.append(mesh_obj(ID + '_status', bm_lathe([(0, 0), (0.0012, 0), (0.0012, 0.0008), (0, 0.0008)], 12), led)); parts[-1].rotation_euler = (math.radians(90), 0, 0); parts[-1].location = (0.022, -th / 2 - 0.0002, z0 + bz * 0.5 + 0.001)
  # back housing: a wedge that swells from the thin edge to 46 mm over the lower 60 % (electronics, speakers)
  hp = mo_round_poly([(th / 2 - 0.001, z0 + 0.03), (th / 2 + 0.046, z0 + 0.03), (th / 2 + 0.046, z0 + H_ * 0.40), (th / 2 - 0.001, z0 + H_ * 0.64)], [0.006, 0.012, 0.03, 0.004], 6)
  parts.append(mesh_obj(ID + '_housing', mo_prism(hp, -W_ * 0.42, W_ * 0.42, 'x', bevel=0.014, seg=5), back))
  vb = bmesh.new()   # vent slots across the top of the housing, a port bay on the right
  for k in range(26): x = -0.36 + k * 0.0288; bm_merge(vb, bm_box(0.014, 0.0035, 0.06, (x, th / 2 + 0.043, z0 + H_ * 0.33), bevel=0.0008))
  parts.append(mesh_obj(ID + '_vents', vb, mo_rubber()))
  parts.append(mesh_obj(ID + '_portbay', bm_box(0.11, 0.003, 0.08, (W_ * 0.34, th / 2 + 0.0475, z0 + H_ * 0.2), bevel=0.001), mo_rubber()))
  # stand: a stadium plate (8 mm, champagne) with a tilted spine up into the housing
  plate = mo_round_poly([(-0.25, -0.115), (0.25, -0.115), (0.25, 0.115), (-0.25, 0.115)], 0.115, 12)
  parts.append(mesh_obj(ID + '_stand_plate', mo_prism(plate, 0.002, 0.010, 'z', bevel=0.0025, seg=3), champ))
  parts.append(mesh_obj(ID + '_stand_pads', mo_prism(mo_round_poly([(-0.24, -0.105), (0.24, -0.105), (0.24, 0.105), (-0.24, 0.105)], 0.105, 10), 0.0, 0.0021, 'z'), mo_rubber()))
  sp = mo_round_poly([(0.016, 0.009), (0.056, 0.009), (0.048, z0 + 0.042), (0.020, z0 + 0.042)], [0.008, 0.008, 0.0, 0.0], 4)
  parts.append(mesh_obj(ID + '_stand_spine', mo_prism(sp, -0.07, 0.07, 'x', bevel=0.004), champ))
  if os.environ.get('TV_CABLES', '1') == '1':   # 16 Dec (owner review: "add cables"): power lead + HDMI lead from the port bay, down the back onto the top and off behind
    def cr3(P, n=6):
      out = []
      for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for k in range(n):
          t = k / n; out.append(Vector([0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3)]))
      return out + [Vector(P[-1])]
    yb = th / 2 + 0.0475 + 0.0015   # port bay back face
    for k, (x, r, plug) in enumerate(((W_ * 0.34 - 0.03, 0.0033, (0.016, 0.012, 0.022)), (W_ * 0.34 + 0.03, 0.0036, (0.022, 0.018, 0.009)))):
      zp = z0 + H_ * 0.2
      pl = mo_rbox(plug[0], plug[1], plug[2], (x, yb + plug[1] / 2, zp), r=0.002, axis='y', bevel=0.0008); parts.append(mesh_obj(ID + '_cable%d_plug' % k, pl, mo_rubber()))
      y1 = yb + plug[1]
      P = [(x, y1, zp), (x, y1 + 0.025, zp - 0.01), (x + 0.01 * k, y1 + 0.045, zp * 0.45), (x + 0.02 + 0.03 * k, y1 + 0.06, r + 0.0005), (x + 0.08 + 0.05 * k, y1 + 0.08, r), (x + 0.11 + 0.08 * k, y1 + 0.12, r)]
      parts.append(mesh_obj(ID + '_cable%d' % k, bm_tube([Vector((q.x, q.y, max(q.z, r))) for q in cr3(P)], r, 12), mo_rubber()))   # spline overshoot dipped 6 mm under the worktop
  finish_static(parts)
  use_point('switch', (0.0, -0.002, z0 - 0.006), 'switch', target=ID + '_light_screen', press='button', where='under the chin')
  empty(ID + '_light_screen', (0, -0.06, zc), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 380, 'kelvin': 6500, 'emitter': ID + '_screen', 'screen': True, 'aspect': '16:9', 'emit_strength': 3.0, 'resolution': [3840, 2160]})
  use_point('watch', (0, -2.6, 1.15), 'watch', facing=[0, 1], best_dist_m=[2.0, 3.4])
  c_remote('remote', ROOT, (0.40, -0.17, 0.0), ID + '_light_screen', (0, 0, math.radians(14)))
  META.update(era='VI', type='tv', mass_kg=16, power_w=105, front=[0, -1], design='Turnwater home line: graphite panel on a champagne pedestal')

# ================================================================ espresso machine
def r_coffee_machine():
  W_, D_, H_ = 0.235, 0.30, 0.355; yf = -D_ / 2; parts = []
  oat = mo_enamel(); gph = mo_graphite()
  # 21 Dec factory review (batch4 BLOCK): bronze group/collar and mirror chrome (rough 0.07) reflected the brown ground
  # and read as orange plastic at close-up: every metal a hand touches is brushed stainless, the bright parts satin chrome
  brz = mo_steel(); chrome = mat_once('mo_satin_chrome', lambda: flat_mat('satin chrome metal', (0.72, 0.72, 0.73), rough=0.26, metal=1.0, micro=False))
  walnut = mat_once('mo_walnut', lambda: scan_mat('grip walnut', 'walnut_veneer', '1k', rough_min=0.45, spec=0.3, target=(0.20, 0.12, 0.07)))
  zb, zh, yb = 0.032, 0.205, yf + 0.125   # base top, head underside, back wall of the cup bay
  prof = [(yf, 0.0), (D_ / 2, 0.0), (D_ / 2, H_), (yf, H_), (yf, zh), (yb, zh), (yb, zb), (yf, zb)]
  body = mo_prism(mo_round_poly(prof, [0.004, 0.006, 0.02, 0.048, 0.008, 0.026, 0.02, 0.004], 8), -W_ / 2, W_ / 2, 'x', bevel=0.012, seg=5)
  parts.append(mo_flat_shade(mesh_obj(ID + '_body', body, oat), 40))
  # graphite glass control panel on the head front: gauge in a bronze bezel, two shot keys
  pz0, pz1 = zh + 0.035, H_ - 0.055; py = yf + 0.0005
  G = 512; yy, xx = (np.mgrid[0:G, 0:G] + 0.5) / G * 2 - 1; rr, aa = np.hypot(xx, yy), np.arctan2(-yy, xx)
  dial = np.full((G, G, 3), 0.70, np.float32) * np.array([1.0, 0.98, 0.94])   # warm white dial, ticks every bar 0-16
  a0, a1 = math.radians(225), math.radians(-45)
  for b in range(17):
    ang = a0 + (a1 - a0) * b / 16; L = 0.16 if b % 4 == 0 else 0.09; px, py_ = np.cos(ang), np.sin(ang)
    seg_ = (np.abs(xx * py_ - (-yy) * px) < (0.018 if b % 4 == 0 else 0.010)) & (rr > 0.78 - L) & (rr < 0.80) & ((xx * px + (-yy) * py_) > 0)
    dial[seg_] = 0.03
  band = (rr > 0.62) & (rr < 0.70) & (aa < a0 - (a0 - a1) * 8 / 16) & (aa > a0 - (a0 - a1) * 11 / 16); dial[band] = np.array([0.55, 0.33, 0.15])   # brewing band 8-11 bar, bronze
  dial[rr > 0.92] = 0.02
  dm = image_mat('gauge dial print', _rgba(dial), 0.35, spec=0.4)
  gz, gx = (pz0 + pz1) / 2, 0.0; gr = 0.026
  parts.append(mesh_obj(ID + '_panel', mo_rbox(0.17, 0.004, pz1 - pz0, (0, yf - 0.0005, (pz0 + pz1) / 2), r=0.012, axis='y', bevel=0.0012),
               mat_once('mo_panelg', lambda: flat_mat('control panel graphite glass', GRAPHITE, rough=0.07, spec=0.5, micro=False))))
  bz_ = mo_knurl(gr + 0.004, 0.009, flutes=60, depth=0.0003, inner=gr - 0.0005); mo_axis(bz_, (0, -1, 0)); o = mesh_obj(ID + '_gauge_bezel', bz_, brz); o.location = (gx, yf - 0.002, gz); parts.append(o)
  df = bm_lathe([(0, 0), (gr, 0), (gr, 0.001), (0, 0.001)], 48); mo_axis(df, (0, -1, 0)); uvl = df.loops.layers.uv.verify()
  for f in df.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / (2 * gr) + 0.5, l.vert.co.z / (2 * gr) + 0.5)
  o = mesh_obj(ID + '_gauge_dial', df, dm, uv=False); o.location = (gx, yf - 0.0035, gz); parts.append(o)
  gl = bm_lathe([(0, 0.0), (gr + 0.001, 0.0), (gr + 0.001, 0.002), (gr * 0.6, 0.0035), (0, 0.004)], 48); mo_axis(gl, (0, -1, 0)); o = mesh_obj(ID + '_gauge_glass', gl, mo_glass('gauge cover glass')); o.location = (gx, yf - 0.0096, gz); parts.append(o)
  nd = empty(ID + '_gauge_needle', (gx, yf - 0.0058, gz), ROOT, {'use': 'show', 'joint': 'rotate', 'axis': [0, 1, 0], 'range_deg': [0, 270], 'reads': 'bar', 'range': [0, 16], 'driven_by': 'use_brew'})
  nb = bmesh.new(); bm_merge(nb, bm_box(0.0016, 0.0008, gr * 0.78, (0, 0, gr * 0.3))); bm_merge(nb, bm_lathe([(0, 0), (0.0035, 0), (0.0035, 0.0012), (0, 0.0012)], 16))
  nbo = mesh_obj(ID + '_gauge_needle_arm', nb, mat_once('mo_needle', lambda: flat_mat('needle red', (0.5, 0.06, 0.03), rough=0.4, micro=False)), parent=nd); nbo.rotation_euler = (0, math.radians(135), 0)
  keym = mat_once('mo_key', lambda: flat_mat('key graphite', (0.05, 0.05, 0.055), rough=0.4, spec=0.4))
  ringm = mat_once('mo_ring', lambda: flat_mat('key light ring emissive', (0.5, 0.45, 0.4), rough=0.3, emit=((1.0, 0.72, 0.42), 0.0), micro=False))
  for k, x in enumerate((-0.058, 0.058)):
    rg = bm_lathe([(0.0075, 0), (0.0095, 0), (0.0095, 0.0012), (0.0075, 0.0012)], 32); mo_axis(rg, (0, -1, 0)); o = mesh_obj(ID + '_key%d_ring' % k, rg, ringm); o.location = (x, yf - 0.0025, gz); parts.append(o)
    kb = bm_lathe([(0, 0), (0.007, 0), (0.007, 0.003), (0.0055, 0.0045), (0, 0.0047)], 32); mo_axis(kb, (0, -1, 0)); o = mesh_obj(ID + '_key%d' % k, kb, keym); o.location = (x, yf - 0.0025, gz); parts.append(o)
  # power: a bronze toggle on the left side near the back, its light is the left key's ring
  tg = bm_lathe([(0, 0), (0.0045, 0), (0.0035, 0.016), (0.0042, 0.018), (0, 0.019)], 16); mo_axis(tg, (-0.94, 0, 0.34)); o = mesh_obj(ID + '_power', tg, brz); o.location = (-W_ / 2 + 0.001, D_ / 2 - 0.06, 0.06); parts.append(o)
  # group head: bronze collar, chrome bell, shower holder; portafilter locks under it
  gy = yf + 0.062; ghz = zh
  gh = bmesh.new(); bm_merge(gh, bm_lathe([(0, ghz + 0.002), (0.041, ghz + 0.002), (0.041, ghz - 0.006), (0, ghz - 0.006)], 64))
  parts.append(mesh_obj(ID + '_group_collar', gh, brz)); parts[-1].location = (0, gy, 0)
  parts.append(mesh_obj(ID + '_group_bell', bm_lathe([(0, ghz - 0.006), (0.037, ghz - 0.006), (0.036, ghz - 0.024), (0.034, ghz - 0.03), (0, ghz - 0.03)], 64), chrome)); parts[-1].location = (0, gy, 0)
  pf = empty(ID + '_portafilter', (0, gy, ghz - 0.03), ROOT, {'use': 'hold', 'joint': 'twist', 'axis': [0, 0, 1], 'range_deg': [-40, 0], 'locks': 'bayonet', 'dose_g': 18})
  mesh_obj(ID + '_pf_basket', bm_lathe([(0, -0.03), (0.026, -0.03), (0.033, -0.004), (0.0345, -0.002), (0.0345, 0), (0, 0)], 48), chrome, parent=pf)
  ears = bmesh.new()
  for s in (-1, 1): bm_merge(ears, bm_box(0.012, 0.006, 0.004, (s * 0.038, 0, -0.003), bevel=0.0012))
  mesh_obj(ID + '_pf_ears', ears, chrome, parent=pf)
  sp = bmesh.new(); bm_merge(sp, bm_lathe([(0, -0.03), (0.010, -0.03), (0.008, -0.040), (0, -0.040)], 24))
  for s in (-1, 1): bm_merge(sp, bm_taper_leg((s * 0.004, 0, -0.038), (s * 0.016, 0, -0.050), 0.007, 0.006, round_=True, seg=12))
  mesh_obj(ID + '_pf_spout', sp, chrome, parent=pf)
  arm = [Vector((0, -0.030, -0.012)), Vector((0, -0.055, -0.016)), Vector((0, -0.075, -0.020))]
  mesh_obj(ID + '_pf_arm', bm_tube(arm, 0.0075, 20), chrome, parent=pf)
  mesh_obj(ID + '_pf_ferrule', bm_tube([Vector((0, -0.074, -0.020)), Vector((0, -0.088, -0.022))], 0.0115, 28), brz, parent=pf)
  grip = bm_lathe([(0, 0), (0.0125, 0), (0.0145, 0.03), (0.0150, 0.07), (0.0130, 0.092), (0.0085, 0.098), (0, 0.099)], 32)
  ga = (Vector((0, -0.19, -0.034)) - Vector((0, -0.088, -0.022))).normalized(); mo_axis(grip, ga); bmesh.ops.translate(grip, verts=grip.verts, vec=(0, -0.088, -0.022))
  mesh_obj(ID + '_pf_grip', grip, walnut, parent=pf, grain=None)
  # steam wand on a ball joint at the right of the bay, knob on the right side of the head
  sw = empty(ID + '_steam_wand', (W_ / 2 - 0.028, yf + 0.03, zh - 0.004), ROOT, {'use': 'steam', 'joint': 'swivel', 'axis': [0, 0, 1], 'range_deg': [-30, 60], 'on_by': 'use_steam_knob'})
  mesh_obj(ID + '_wand_ball', bm_lathe([(0, 0.0), (0.006, -0.002), (0.0095, -0.009), (0.006, -0.016), (0, -0.017)], 24), chrome, parent=sw)
  wp = [Vector((0, 0, -0.015)), Vector((0.004, -0.006, -0.05)), Vector((0.010, -0.014, -0.10)), Vector((0.013, -0.017, -0.125)), Vector((0.011, -0.026, -0.138))]
  mesh_obj(ID + '_wand_tube', bm_tube(wp, 0.0042, 14), chrome, parent=sw)
  mesh_obj(ID + '_wand_tip', bm_tube([wp[-1], wp[-1] + (wp[-1] - wp[-2]).normalized() * 0.008], 0.0048, 14), chrome, parent=sw)
  sk = empty(ID + '_steam_knob', (W_ / 2 + 0.0005, yf + 0.06, H_ - 0.085), ROOT, {'use': 'switch', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 180], 'target': ID + '_light_steam'})
  kb = mo_knurl(0.016, 0.014, flutes=30); mo_axis(kb, (1, 0, 0)); mesh_obj(ID + '_steam_knob_cap', kb, brz, parent=sk)
  # drip tray: a removable steel tray with a slotted chrome grille, slides out of the bay
  dt = empty(ID + '_drip_tray', (0, 0, 0), ROOT, {'use': 'empty', 'joint': 'slide', 'axis': [0, -1, 0], 'travel_m': 0.14, 'removable': True})
  tw_, td_ = W_ - 0.03, 0.122; tyc = yf + td_ / 2 - 0.004; zt = zb + 0.0005
  mesh_obj(ID + '_tray_box', mo_open_box(tw_, td_, 0.018, 0.0015, r=0.006), mat_once('mo_trayg', lambda: flat_mat('drip tray graphite', (0.035, 0.036, 0.04), rough=0.4, spec=0.45)), parent=dt).location = (0, tyc, zt + 0.009)
  grl = bmesh.new()
  for k in range(17): grl = bm_merge(grl, mo_rbox(0.0042, td_ - 0.02, 0.003, (-tw_ / 2 + 0.012 + k * (tw_ - 0.024) / 16, tyc, zt + 0.0195), r=0.0015, axis='y'))
  for y_ in (tyc - td_ / 2 + 0.008, tyc + td_ / 2 - 0.008): grl = bm_merge(grl, bm_box(tw_ - 0.012, 0.004, 0.003, (0, y_, zt + 0.0195), bevel=0.001))
  mesh_obj(ID + '_tray_grille', grl, chrome, parent=dt)
  # clear water tank behind the body, hinged lid, water inside
  tkw, tkd, tkh = 0.17, 0.10, 0.26; tyc2 = D_ / 2 + tkd / 2 + 0.002
  tank = mo_open_box(tkw, tkd, tkh, 0.0028, r=0.012); bmesh.ops.translate(tank, verts=tank.verts, vec=(0, tyc2, 0.040 + tkh / 2))
  parts.append(mesh_obj(ID + '_tank', tank, mo_glass('water tank clear plastic', (0.86, 0.9, 0.92), rough=0.04)))
  wt = mo_rbox(tkw - 0.0065, tkd - 0.0065, tkh * 0.62, (0, tyc2, 0.040 + 0.0035 + tkh * 0.31), r=0.009, axis='z')
  tn = content('tank_water', 'water in the tank', 'ingredient', ['fill', 'brew', 'pour'], ROOT, (0, 0, 0), liquid='water', volume_l=round((tkw - 0.0065) * (tkd - 0.0065) * tkh * 0.62 * 1000, 2), fill=0.62)
  mesh_obj(ID + '_tank_water', wt, mat_once('mo_water', lambda: flat_mat('tank water glass', (0.92, 0.97, 1.0), rough=0.02, spec=0.5, transmission=1.0)), parent=tn)
  parts.append(mesh_obj(ID + '_tank_seat', bm_box(tkw + 0.01, tkd + 0.012, 0.040, (0, tyc2 + 0.002, 0.020), bevel=0.004), oat))
  finish_static(parts)
  lid = empty(ID + '_tank_lid', (0, D_ / 2 + tkd + 0.004, 0.040 + tkh + 0.0015), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [1, 0, 0], 'closed_deg': 0, 'open_deg': -100})
  mesh_obj(ID + '_tank_lid_slab', mo_rbox(tkw + 0.004, tkd + 0.004, 0.006, (0, -tkd / 2 - 0.0015, 0.003), r=0.013, axis='z', bevel=0.0015), gph, parent=lid)
  # cup warmer: a bronze rail around the top, two cups resting on it
  ry = [Vector((x, y, H_ + 0.008)) for x, y in mo_round_poly([(-W_ / 2 + 0.022, yf + 0.03), (W_ / 2 - 0.022, yf + 0.03), (W_ / 2 - 0.022, D_ / 2 - 0.02), (-W_ / 2 + 0.022, D_ / 2 - 0.02)], 0.03, 6)]
  rail = bm_tube(ry + [ry[0]], 0.0028, 10, caps=False)
  for p in (ry[3], ry[10], ry[17], ry[24]): bm_merge(rail, bm_tube([p - Vector((0, 0, 0.0085)), p], 0.0024, 10))
  rob = mesh_obj(ID + '_rail', rail, brz); rob.parent = ROOT
  # use points
  use_point('switch', (-W_ / 2 - 0.012, D_ / 2 - 0.06, 0.065), 'switch', target=ID + '_light_ready', press='toggle')
  empty(ID + '_light_ready', (-0.058, yf - 0.01, gz), ROOT, {'use': 'light', 'on_by': 'use_switch', 'lumen': 3, 'kelvin': 2600, 'emitter': ID + '_key0_ring', 'emit_strength': 4.0})
  empty(ID + '_light_steam', (0.058, yf - 0.01, gz), ROOT, {'use': 'light', 'on_by': 'use_steam_knob', 'lumen': 3, 'kelvin': 2600, 'emitter': ID + '_key1_ring', 'emit_strength': 4.0})
  use_point('brew', (-0.058, yf - 0.012, gz), 'switch', target=ID + '_light_ready', press='button', shots=[1, 2])
  use_point('pour', (0, gy, ghz - 0.08), 'pour', liquid='espresso', ml=[30, 60], cup_on=[0, gy, zt + 0.021])
  use_point('steam_knob', (W_ / 2 + 0.02, yf + 0.06, H_ - 0.085), 'switch', target=ID + '_light_steam', press='turn')
  use_point('steam', (W_ / 2 - 0.015, yf - 0.02, zh - 0.15), 'steam', target=ID + '_steam_wand', liquid='milk')
  use_point('fill', (0, tyc2, 0.040 + tkh + 0.05), 'fill', target=ID + '_tank_lid', volume_l=round((tkw - 0.006) * (tkd - 0.006) * (tkh - 0.003) * 1000, 2))
  use_point('open_tank', (0, tyc2, 0.040 + tkh + 0.55), 'open', target='tank_lid', reach=0.5, look='down', look_at=[0, tyc2, 0.05])
  use_point('hold', (0, gy - 0.16, ghz - 0.06), 'hold', target=ID + '_portafilter', grip='one_hand')
  c_cup('cup', ROOT, (0, gy, zt + 0.021), (0, 0, math.radians(-60)), espresso=True, liquid='espresso', level=0.62)   # a shot just pulled under the spouts
  c_cup('cup_warm', ROOT, (-0.045, 0.02, H_), (0, 0, math.radians(30)), espresso=True); c_cup('cup_warm2', ROOT, (0.05, 0.05, H_), (0, 0, math.radians(150)), espresso=True)
  c_bean_jar('beans', ROOT, (W_ / 2 + 0.085, -0.03, 0.0))
  n = content('tamper', 'coffee tamper', 'tool', ['hold', 'tamp'], ROOT, (-W_ / 2 - 0.07, yf + 0.04, 0.0), diameter_m=0.058)
  mesh_obj(n.name + '_base', bm_lathe([(0, 0), (0.029, 0), (0.029, 0.012), (0.012, 0.016), (0.012, 0.02), (0, 0.02)], 48), chrome, parent=n)
  mesh_obj(n.name + '_knob', bm_lathe([(0, 0.02), (0.011, 0.02), (0.016, 0.05), (0.019, 0.075), (0.012, 0.088), (0, 0.09)], 32), walnut, parent=n)
  c_use(n, 'hold', (0, 0, 0.07), grip='one_hand')
  META.update(era='VI', type='coffee_machine', mass_kg=12, power_w=1450, front=[0, -1], design='Turnwater home line: arched cup bay, oat enamel, bronze, walnut')

# ================================================================ toaster
def r_toaster():
  W_, D_, H_ = 0.30, 0.175, 0.19; parts = []
  oat = mo_enamel(); brz = mo_bronze(); gph = mo_graphite()
  dark = mat_once('mo_slot', lambda: flat_mat('slot liner dark oxide steel', (0.05, 0.05, 0.052), rough=0.45, spec=0.4))
  prof = mo_round_poly([(-D_ / 2, 0.0), (D_ / 2, 0.0), (D_ / 2, H_), (-D_ / 2, H_)], [0.012, 0.012, 0.055, 0.055], 10)
  body = mesh_obj(ID + '_body', mo_prism(prof, -W_ / 2 + 0.004, W_ / 2 - 0.004, 'x', bevel=0.014, seg=5), oat)
  sl, sw_, sd = 0.245, 0.034, 0.15; sy = (-0.042, 0.042)
  cut = [(mo_rbox(sl, sw_, sd + 0.05, (0, y, H_ - sd / 2 + 0.03), r=0.008, axis='z'), dark) for y in sy]
  mo_boolean(body, cut, uv_tile=0.3); mo_flat_shade(body, 40); parts.append(body)
  # slot interior: guard wires each side and the element glow strip, a carriage at the bottom
  em = mat_once('mo_elem', lambda: flat_mat('toaster element emissive', (0.10, 0.06, 0.05), rough=0.5, spec=0.3, emit=((1.0, 0.22, 0.04), 0.0)))
  wire = mat_once('mo_wire', lambda: flat_mat('rack chrome wire metal', (0.78, 0.78, 0.79), rough=0.18, metal=1.0, micro=False))
  eb = bmesh.new(); gw = bmesh.new()
  for y in sy:
    for s in (-1, 1):
      yy_ = y + s * (sw_ / 2 - 0.0015); bm_merge(eb, bm_box(sl - 0.03, 0.0015, sd - 0.045, (0, yy_, H_ - sd / 2 - 0.012)))
      for k in range(5): x = -sl / 2 + 0.03 + k * (sl - 0.06) / 4; bm_merge(gw, bm_tube([Vector((x, y + s * (sw_ / 2 - 0.006), H_ - sd + 0.03)), Vector((x, y + s * (sw_ / 2 - 0.006), H_ - 0.025))], 0.0013, 6))
  parts.append(mesh_obj(ID + '_elements', eb, em)); parts.append(mesh_obj(ID + '_guards', gw, wire))
  # lever channel on the right end, browning dial and cancel key below it on the end face
  parts.append(mesh_obj(ID + '_channel', mo_rbox(0.004, 0.016, 0.115, (W_ / 2 + 0.0005, -0.0, 0.10), r=0.006, axis='x'), gph))
  dial = empty(ID + '_dial', (W_ / 2 + 0.002, -0.048, 0.055), ROOT, {'use': 'set', 'joint': 'rotate', 'axis': [1, 0, 0], 'range_deg': [0, 270], 'settings': [1, 2, 3, 4, 5, 6]})
  kb = mo_knurl(0.014, 0.012, flutes=28); mo_axis(kb, (1, 0, 0)); mesh_obj(ID + '_dial_cap', kb, brz, parent=dial)
  ringm = mat_once('mo_ring', lambda: flat_mat('key light ring emissive', (0.5, 0.45, 0.4), rough=0.3, emit=((1.0, 0.72, 0.42), 0.0), micro=False))
  ck = bm_lathe([(0, 0), (0.0075, 0), (0.0075, 0.003), (0.006, 0.0045), (0, 0.0047)], 32); mo_axis(ck, (1, 0, 0)); o = mesh_obj(ID + '_cancel', ck, mat_once('mo_key', lambda: flat_mat('key graphite', (0.05, 0.05, 0.055), rough=0.4, spec=0.4))); o.location = (W_ / 2 - 0.004, 0.048, 0.055); parts.append(o)
  rg = bm_lathe([(0.0085, 0), (0.0105, 0), (0.0105, 0.0012), (0.0085, 0.0012)], 32); mo_axis(rg, (1, 0, 0)); o = mesh_obj(ID + '_cancel_ring', rg, ringm); o.location = (W_ / 2 - 0.004, 0.048, 0.055); parts.append(o)
  ft = bmesh.new()
  for sx in (-1, 1):
    for sy_ in (-1, 1): bm_merge(ft, mo_rbox(0.03, 0.014, 0.004, (sx * (W_ / 2 - 0.04), sy_ * (D_ / 2 - 0.025), 0.002), r=0.006, axis='z'))
  parts.append(mesh_obj(ID + '_feet', ft, mo_rubber()))
  for v in body.data.vertices: v.co.z += 0.004
  for o in parts:
    if o.name in (ID + '_elements', ID + '_guards', ID + '_channel'):
      for v in o.data.vertices: v.co.z += 0.004
  finish_static(parts)
  lv = empty(ID + '_lever', (W_ / 2 + 0.004, 0.0, 0.004 + 0.152), ROOT, {'use': 'toast', 'joint': 'slide', 'axis': [0, 0, -1], 'travel_m': 0.045, 'holds_down': True, 'target': ID + '_light_toast', 'carries': 'bread carriage'})
  lp = mo_round_poly([(0, -0.009), (0.028, -0.007), (0.032, 0.0), (0.028, 0.007), (0, 0.009)], [0, 0.004, 0.006, 0.004, 0], 4)
  mesh_obj(ID + '_lever_paddle', mo_prism(lp, -0.011, 0.011, 'y', bevel=0.003), brz, parent=lv)
  mesh_obj(ID + '_lever_stem', bm_box(0.006, 0.006, 0.012, (-0.002, 0, 0.0), bevel=0.001), gph, parent=lv)
  empty(ID + '_light_toast', (0, 0, H_ - sd / 2), ROOT, {'use': 'light', 'on_by': 'use_toast', 'emitter': ID + '_elements', 'emit_strength': 4.0, 'lumen': 40, 'kelvin': 1600})
  empty(ID + '_light_cancel', (W_ / 2, 0.048, 0.059), ROOT, {'use': 'light', 'on_by': 'use_toast', 'emitter': ID + '_cancel_ring', 'emit_strength': 4.0, 'lumen': 1, 'kelvin': 2600})
  use_point('toast', (W_ / 2 + 0.03, 0.0, 0.004 + 0.16), 'cook', target=ID + '_lever', press='push down', time_s=[60, 240])
  use_point('switch', (W_ / 2 + 0.012, 0.048, 0.059), 'switch', target=ID + '_light_cancel', press='button', does='cancel: lever and bread pop up')
  ct = empty(ID + '_crumb_tray', (0, 0, 0), ROOT, {'use': 'empty', 'joint': 'slide', 'axis': [-1, 0, 0], 'travel_m': 0.2})
  mesh_obj(ID + '_crumb_tray_tab', mo_rbox(0.004, 0.06, 0.012, (-W_ / 2 + 0.002, 0.0, 0.004 + 0.012), r=0.004, axis='x'), gph, parent=ct)
  # bread carriage rides on the lever: up, the slices show 2.8 cm above the slots; pushed down they drop inside
  crumb = mat_once('mo_bread', lambda: flat_mat('white bread crumb', (0.66, 0.55, 0.38), rough=0.85, spec=0.2, bump=3.0))
  crust = mat_once('mo_crust', lambda: flat_mat('bread crust baked', (0.45, 0.24, 0.10), rough=0.7, spec=0.3))
  bh = 0.124; zc_top = 0.004 + H_ + 0.028 - bh; lz = 0.004 + 0.152   # carriage top (world z), lever node z
  cb = bmesh.new()
  for y in sy: bm_merge(cb, bm_box(sl - 0.03, sw_ - 0.014, 0.004, (-(W_ / 2 + 0.004), y, zc_top - 0.002 - lz)))
  bm_merge(cb, bm_box(0.03, 0.006, 0.006, (-0.016, 0, zc_top - 0.002 - lz)))
  mesh_obj(ID + '_carriage', cb, wire, parent=lv)
  sl_p = mo_round_poly([(-0.058, 0.0), (0.058, 0.0), (0.061, 0.097), (0.041, bh), (-0.041, bh), (-0.061, 0.097)], [0.004, 0.004, 0.02, 0.03, 0.03, 0.02], 6)
  for k, y in enumerate(sy):
    n = content('bread%d' % k, 'slice of bread', 'food', ['eat', 'spread', 'toast'], lv, (-(W_ / 2 + 0.004), y, zc_top - lz))
    b_ = mo_prism(sl_p, -0.006, 0.006, 'y', bevel=0.003, seg=2); b_.normal_update()
    for f in b_.faces: f.material_index = 0 if abs(f.normal.y) > 0.7 else 1   # crumb on the cut faces, crust round the edge
    mesh_obj(n.name + '_slice', b_, crumb, parent=n, mats=[crumb, crust])
    c_use(n, 'eat', (0, 0, bh))
  META.update(era='VI', type='toaster', mass_kg=2.4, power_w=900, front=[0, -1], design='Turnwater home line: oat enamel, bronze lever')

# ================================================================ kettle
def r_kettle():
  parts = []; oat = mo_enamel(); brz = mo_bronze(); gph = mo_graphite()
  # 15 Dec: real kettle photos (eye-checked refs) are gloss white plastic, brushed steel or gloss black jugs; the matte oat
  # enamel (shared with the owner-final stove, never change mo_enamel) read as plaster. KETTLE_FINISH=oat keeps the old look
  fin = os.environ.get('KETTLE_FINISH', 'white')   # 3-view on eye-checked refs: oat -4.5 rank 0, white -3.6 rank 0.17 (close framing: PASS), steel -5.2, black -5.3
  if fin == 'white': oat = mat_once('mo_kettle_white', lambda: flat_mat('kettle body gloss white plastic', (0.70, 0.70, 0.685), rough=0.12, spec=0.5, bump=0.3))   # 16 Dec review: grime + strong micro grain read as plaster   # 16 Dec review: micro grain + weather read as plaster
  if fin == 'black': oat = mat_once('mo_kettle_black', lambda: flat_mat('kettle body gloss black plastic', (0.035, 0.035, 0.037), rough=0.14, spec=0.5))
  if fin == 'steel': oat = mat_once('mo_kettle_steel', lambda: brushed_mat('kettle body brushed stainless steel', base=(0.70, 0.70, 0.69)))
  if fin != 'oat': gph = mat_once('mo_kettle_handle', lambda: flat_mat('kettle handle gloss black plastic', (0.03, 0.03, 0.032), rough=0.22, spec=0.5)); brz = gph if fin != 'black' else brz
  zb = 0.024   # power base height
  bp = bm_lathe([(0, 0), (0.092, 0), (0.095, 0.004), (0.095, 0.016), (0.088, zb), (0.03, zb), (0.03, zb + 0.004), (0, zb + 0.004)], 64)
  parts.append(mesh_obj(ID + '_base', bp, gph))
  # 16 Dec review: the cord was a stiff straight rod with no plug. Now it leaves the base, lies on the worktop in a slack
  # S-curve (every point at z = radius) and ends in a moulded plug
  cr = 0.0028; cord = [Vector(c) for c in ((0.088, 0.035, 0.007), (0.110, 0.070, cr), (0.135, 0.120, cr), (0.118, 0.180, cr), (0.128, 0.250, cr), (0.120, 0.320, cr))]   # slack lead back toward the wall socket; room_env FRAME_SKIP keeps it out of the framing (a plug in view cost -0.8 realness)
  if os.environ.get('KETTLE_PLUG', '1') == '0': cord = [Vector((0.09, 0.03, 0.006)), Vector((0.14, 0.05, 0.003)), Vector((0.22, 0.12, 0.003))]   # ablation: the old straight lead
  def _crd(P, n=8):   # Catmull-Rom through the lead's points (straight segments read as a kinked rod)
    out = []
    for i in range(len(P) - 1):
      p0, p1, p2, p3 = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
      for k in range(n):
        t = k / n; out.append(Vector([0.5 * (2 * p1[j] + (-p0[j] + p2[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (-p0[j] + 3 * p1[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in range(3)]))
    return out + [Vector(P[-1])]
  cord = [Vector((q.x, q.y, max(q.z, cr))) for q in _crd(cord)]
  cm = bm_tube(cord, cr, 12)
  for v in cm.verts: v.co.z = max(v.co.z, 0.0002)   # spline overshoot never dips under the worktop
  parts.append(mesh_obj(ID + '_cord', cm, mo_rubber()))
  if os.environ.get('KETTLE_PLUG', '1') == '1':
    pa = math.atan2(0.99, -0.11); cp, sp_ = math.cos(pa), math.sin(pa); P0 = (0.120 + 0.021 * cp, 0.320 + 0.021 * sp_)
    pl = mo_rbox(0.042, 0.026, 0.018, (0, 0, 0), r=0.005, axis='z', bevel=0.002); bmesh.ops.rotate(pl, verts=pl.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(pa, 3, 'Z'))
    o = mesh_obj(ID + '_cord_plug', pl, gph); o.location = (P0[0], P0[1], 0.009); parts.append(o)
    for k in (-1, 1):   # the two pins
      pn = mo_rbox(0.012, 0.0024, 0.0045, (0, 0, 0), r=0.0006, axis='y', bevel=0.0004); bmesh.ops.rotate(pn, verts=pn.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(pa, 3, 'Z'))
      o = mesh_obj(ID + '_plug_pin', pn, mat_once('mo_pin', lambda: flat_mat('plug pin brass metal', (0.70, 0.55, 0.30), rough=0.3, metal=1.0, micro=False)))
      o.location = (P0[0] + 0.027 * cp - 0.006 * k * sp_, P0[1] + 0.027 * sp_ + 0.006 * k * cp, 0.0095); parts.append(o)
  H = 0.215; outer = [(0, zb + 0.002), (0.080, zb + 0.002), (0.0855, zb + 0.006), (0.0855, zb + 0.026), (0.083, zb + 0.06), (0.073, zb + 0.15), (0.066, zb + H - 0.006), (0.064, zb + H)]
  inner = [(0.060, zb + H), (0.0625, zb + H - 0.006), (0.0695, zb + 0.15), (0.0795, zb + 0.06), (0.0820, zb + 0.026), (0.0820, zb + 0.012), (0, zb + 0.012)]
  body = mesh_obj(ID + '_body', bm_lathe(outer + inner, 72), oat); parts.append(mo_flat_shade(body, 40))
  parts.append(mesh_obj(ID + '_band', bm_lathe([(0.0858, zb + 0.004), (0.0862, zb + 0.004), (0.0862, zb + 0.022), (0.0858, zb + 0.022)], 72), brz))
  wl = bm_lathe([(0, zb + 0.013), (0.0812, zb + 0.013), (0.0812, zb + 0.026), (0.0787, zb + 0.06), (0.0770, zb + 0.0756), (0, zb + 0.0756)], 72)   # 1.2 l: the level the window shows
  wn = content('water', 'water for boiling', 'ingredient', ['fill', 'boil', 'pour'], ROOT, (0, 0, 0), liquid='water', volume_l=1.2)
  mesh_obj(ID + '_water', wl, mat_once('mo_water', lambda: flat_mat('tank water glass', (0.92, 0.97, 1.0), rough=0.02, spec=0.5, transmission=1.0)), parent=wn)
  # level window facing the viewer, on the handle side: a tinted lens with printed marks, the water line behind it
  Wn = np.zeros((256, 64, 3), np.float32) + np.array([0.10, 0.12, 0.13]); Wn[int(256 * 0.676):] = np.array([0.22, 0.42, 0.55])   # water line = the water inside (1.2 l, zb + 0.0756)
  Wn[int(256 * 0.676) - 2:int(256 * 0.676) + 1] = np.array([0.55, 0.70, 0.78])   # meniscus
  # 16 Dec review: marks must read: white MAX / MIN bars and litre ticks every 0.25 l
  for k, f in enumerate((0.10, 0.22, 0.34, 0.46, 0.58, 0.70, 0.82)): Wn[int(256 * f) - 2:int(256 * f) + 2, 6:(40 if k in (0, 6) else 28 if k % 2 == 0 else 20)] = 0.85
  if os.environ.get('KETTLE_WINDOW', 'old') == 'old':   # 16 Dec: the pale-water, white-bar window cost 1.3 realness on 3-view (-3.9 -> -5.1); old tint kept
    Wn = np.zeros((256, 64, 3), np.float32) + np.array([0.06, 0.08, 0.09]); Wn[int(256 * 0.676):] = np.array([0.10, 0.20, 0.27])
    for k, f in enumerate((0.25, 0.42, 0.6, 0.78)): Wn[int(256 * f) - 1:int(256 * f) + 1, 4:28 if k % 2 == 0 else 18] = 0.6
  wm = image_mat('level window tinted glass', _rgba(Wn), 0.06, spec=0.5)
  wa = math.radians(35); wb = mo_rbox(0.016, 0.003, 0.11, (0, 0, 0), r=0.007, axis='y', bevel=0.001); uvl = wb.loops.layers.uv.verify()
  for f in wb.faces:
    for l in f.loops: l[uvl].uv = (l.vert.co.x / 0.016 + 0.5, l.vert.co.z / 0.11 + 0.5)
  r_at = lambda z: 0.083 + (0.073 - 0.083) * (z - (zb + 0.06)) / 0.09
  zc = zb + 0.095; tilt = math.atan2(0.083 - 0.073, 0.09)
  bmesh.ops.rotate(wb, verts=wb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(-tilt, 3, 'X')); bmesh.ops.rotate(wb, verts=wb.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(wa, 3, 'Z'))
  o = mesh_obj(ID + '_window', wb, wm, uv=False); o.location = (math.sin(-wa) * -(r_at(zc) + 0.0002), -math.cos(wa) * (r_at(zc) + 0.0002), zc); parts.append(o)
  # spout (21 Dec factory review, batch4 BLOCK: the capped tube read as a flat white card at close-up): a tapered HOLLOW
  # tube, 1.8 mm wall, rising out of the shoulder at 33 deg off vertical; its root sits inside the body wall, the open
  # mouth shows the wall thickness and the filter mesh 6 mm inside. Gate: qa/spout_hollow.py (mouth ring has an inner wall)
  sd = Vector((-0.55, 0, 0.83)).normalized(); s0 = Vector((-0.050, 0, zb + H - 0.058)); SL = 0.066; WT = 0.0018
  ro = [(0.0, 0.021), (0.45, 0.0175), (0.8, 0.0135), (1.0, 0.0122)]   # outer radius along the spout (t, r)
  prof = [(r, t * SL) for t, r in ro] + [(r - WT, t * SL) for t, r in ro[::-1]] + [(ro[0][1], 0.0)]
  spm = bm_lathe(prof, 32); mo_axis(spm, sd)
  for v in spm.verts:   # a slightly pinched lip: the mouth a touch wider across than front-to-back
    t = max(0.0, v.co.dot(sd) / SL - 0.5) * 2; v.co.y *= 1 + 0.12 * t
  bmesh.ops.translate(spm, verts=spm.verts, vec=s0); bmesh.ops.recalc_face_normals(spm, faces=spm.faces)
  parts.append(mesh_obj(ID + '_spout', spm, oat))
  rin = ro[-1][1] - WT - 0.0003; fc = s0 + sd * (SL - 0.006)
  parts.append(mesh_obj(ID + '_filter', bm_lathe([(0, 0), (rin, 0), (rin, 0.001), (0, 0.001)], 24), mat_once('mo_mesh', lambda: flat_mat('filter mesh steel', (0.4, 0.4, 0.41), rough=0.5, metal=1.0, micro=False))))
  parts[-1].rotation_euler = (0, -math.atan2(0.55, 0.83), 0); parts[-1].location = tuple(fc)
  # handle: a graphite loop on the +x side, rocker switch at its foot, push button on top for the lid
  hp = [Vector((0.062, 0, zb + H - 0.022)), Vector((0.10, 0, zb + H - 0.018)), Vector((0.123, 0, zb + H - 0.045)), Vector((0.125, 0, zb + 0.09)), Vector((0.115, 0, zb + 0.05)), Vector((0.082, 0, zb + 0.04))]
  hb = bm_tube(_crd(hp, 6), 0.0125, 20)   # 21 Dec review: through the 6 points as a smooth sweep (the polyline kinked)
  for v in hb.verts: v.co.y *= 1.35
  parts.append(mesh_obj(ID + '_handle', hb, gph))
  rk = mo_rbox(0.016, 0.022, 0.011, (0.093, 0, zb + 0.042), r=0.004, axis='z', bevel=0.0015); parts.append(mesh_obj(ID + '_rocker', rk, brz))
  ringm = mat_once('mo_kring', lambda: flat_mat('base light ring emissive', (0.45, 0.42, 0.40), rough=0.3, emit=((1.0, 0.70, 0.40), 0.0), micro=False))
  parts.append(mesh_obj(ID + '_light_ring', bm_lathe([(0.0885, zb - 0.002), (0.0905, zb - 0.002), (0.0905, zb - 0.0005), (0.0885, zb - 0.0005)], 64), ringm))
  # 15 Dec: the button floated above the handle (bm_tube smooths the path below its control points): seat it on the tube's real top
  hm = parts[-3].data; top = max((v.co for v in hm.vertices if abs(v.co.x - 0.098) < 0.012), key=lambda c: c.z)
  pb = bm_lathe([(0, -0.002), (0.0065, -0.002), (0.0065, 0.004), (0, 0.0048)], 24); o = mesh_obj(ID + '_lid_button', pb, brz); o.location = (top.x, 0, top.z - 0.0015); parts.append(o)
  finish_static(parts)
  lid = empty(ID + '_lid', (0.0655, 0, zb + H + 0.0005), ROOT, {'use': 'open', 'joint': 'hinge', 'axis': [0, 1, 0], 'closed_deg': 0, 'open_deg': 80, 'opened_by': 'use_lid_button'})
  ld = bm_lathe([(0, 0.0), (0.0632, 0.0), (0.0628, 0.004), (0.0495, 0.012), (0.02, 0.016), (0, 0.0165)] if os.environ.get('KETTLE_SEAM', '1') == '1' else [(0, 0.0), (0.0645, 0.0), (0.064, 0.004), (0.050, 0.012), (0.02, 0.016), (0, 0.0165)], 64); bmesh.ops.translate(ld, verts=ld.verts, vec=(-0.0655, 0, 0))
  mesh_obj(ID + '_lid_dome', ld, oat, parent=lid)
  # 16 Dec review: a visible lid seam: the dome stops 2 mm short of the rim, a dark gasket ring shows between them
  if os.environ.get('KETTLE_SEAM', '1') == '1': mesh_obj(ID + '_lid_gasket', bm_lathe([(0.0628, 0.0), (0.0641, 0.0), (0.0641, 0.0008), (0.0628, 0.0008)], 64), mo_rubber(), parent=lid).location = (-0.0655, 0, 0)
  mesh_obj(ID + '_lid_seal', bm_lathe([(0.0545, -0.008), (0.0595, -0.008), (0.0595, 0.0), (0.0545, 0.0)], 64), mo_rubber(), parent=lid).location = (-0.0655, 0, 0)
  use_point('switch', (0.093, 0, zb + 0.06), 'switch', target=ID + '_light_kettle', press='rocker')
  empty(ID + '_light_kettle', (0, 0, zb), ROOT, {'use': 'light', 'on_by': 'use_switch', 'emitter': ID + '_light_ring', 'emit_strength': 4.0, 'lumen': 2, 'kelvin': 2400, 'boils_s': 150})
  use_point('hold', (0.124, 0, zb + 0.13), 'hold', grip='one_hand', lifts_off_base=True, full_mass_kg=2.9)
  use_point('pour', tuple(s0 + sd * SL), 'pour', liquid='hot water', ml=1700, tilt_deg=55)
  use_point('fill', (0, 0, zb + H + 0.05), 'fill', target=ID + '_lid', volume_l=1.7, max_mark_l=1.7, min_mark_l=0.5)
  use_point('open_lid', (0.0, -0.06, zb + H + 0.42), 'open', target='lid', reach=0.5, look='down', look_at=[0, 0, zb + 0.02])
  META.update(era='VI', type='kettle', mass_kg=1.2, power_w=2200, front=[0, -1], volume_l=1.7, design='Turnwater home line: oat enamel, bronze band, graphite handle')

MODERN_RECIPES = {'stove': r_stove, 'tv': r_tv, 'coffee_machine': r_coffee_machine, 'toaster': r_toaster, 'kettle': r_kettle}

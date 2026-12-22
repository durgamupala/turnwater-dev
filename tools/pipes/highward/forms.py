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
import bpy, bmesh, math, mathutils, os
from mathutils import Vector as V3, Matrix



def _keep_tint(m, target):
  """Kept (tw_keep) materials skip the atlas bake, so craft's colour target never reaches them. Multiply the scan's
  albedo by target / scan mean (linear) with a Mix node: the glTF exporter writes it as baseColorFactor."""
  nt = m.node_tree; bs = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
  if bs is None or not bs.inputs['Base Color'].is_linked: return
  src = bs.inputs['Base Color'].links[0].from_socket
  img = next((n.image for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB'), None)
  if img is None: return
  import numpy as _np
  px = _np.empty(len(img.pixels), _np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)[::7]
  px = (px[px[:, 3] > 0.5] if (px[:, 3] > 0.5).any() else px)[:, :3]   # leaf cards: judge the leaves, not the cut-out texels
  if not img.is_float: px = _np.where(px <= 0.04045, px / 12.92, ((px + 0.055) / 1.055) ** 2.4)   # byte images hold sRGB values
  mean = _np.maximum(px.mean(0), 1e-3)
  f = [min(1.0, t / c) for t, c in zip(target, mean)]
  mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
  mx.inputs[7].default_value = (*f, 1.0); nt.links.new(src, mx.inputs[6]); nt.links.new(mx.outputs[2], bs.inputs['Base Color'])
  m['tw_keep_tint'] = [round(x, 3) for x in f]

def _keep_recolour(m, target, detail=1.0):
  """19 Dec (glass bridge judged by its materials): _keep_tint can only darken, so a pale paint can't come from a dark
  scan. This repaints a kept scan's albedo image itself: each texel = target x (its luminance / the scan's mean)^detail
  (linear), so the scan's own scratches, orange peel and grime stay and only its colour changes. Works on a copy."""
  nt = m.node_tree; tn = next((n for n in nt.nodes if n.type == 'TEX_IMAGE' and n.image and n.image.colorspace_settings.name == 'sRGB'), None)
  if tn is None: return
  import numpy as _np
  img = tn.image; W_, H_ = img.size; px = _np.empty(W_ * H_ * 4, _np.float32); img.pixels.foreach_get(px); px = px.reshape(-1, 4)
  rgb = px[:, :3] if img.is_float else _np.where(px[:, :3] <= 0.04045, px[:, :3] / 12.92, ((px[:, :3] + 0.055) / 1.055) ** 2.4)
  lum = rgb @ _np.array([0.2126, 0.7152, 0.0722], _np.float32); rel = _np.clip(lum / max(float(lum.mean()), 1e-4), 0, 4) ** detail
  out = _np.clip(rel[:, None] * _np.array(target, _np.float32)[None, :], 0, 1)
  out = _np.where(out <= 0.0031308, out * 12.92, 1.055 * out ** (1 / 2.4) - 0.055)
  ni = bpy.data.images.new(img.name.rsplit('.', 1)[0] + '_rc', W_, H_, alpha=False); ni.colorspace_settings.name = 'sRGB'
  ni.pixels.foreach_set(_np.concatenate([out, _np.ones((len(out), 1), _np.float32)], 1).ravel()); ni.pack()
  tn.image = ni; m['tw_keep_recolour'] = [round(x, 3) for x in target]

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


def revolve(c, prof, mat, n=64, name='rev'):
  """closed surface of revolution about the z axis through c: prof = closed list of (r, dz) (duct rings, spinners)"""
  bm = bmesh.new(); m_ = len(prof)
  rows = [[bm.verts.new(V3((c.x + r_ * math.cos(2 * math.pi * i / n), c.y + r_ * math.sin(2 * math.pi * i / n), c.z + z_))) for r_, z_ in prof] for i in range(n)]
  for i in range(n):
    for k in range(m_): bm.faces.new((rows[i][k], rows[i][(k + 1) % m_], rows[(i + 1) % n][(k + 1) % m_], rows[(i + 1) % n][k]))
  # profile points on the axis (r = 0: discs, tips) give n coincident verts and zero-area quads; recalc_face_normals
  # then flipped whole discs (island paving baked black, 12 Dec): weld the axis, drop degenerate faces first
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  for p_ in me.polygons: p_.use_smooth = True
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def duct_profile(R, chord=0.36, t=0.3, lip=0.06, steps=14):
  """a real fan duct section: straight inner wall a fan-tip gap off the blades, rounded bell-mouth inlet on top,
  NACA-00xx thickness tapering to a thin trailing edge below"""
  def th(s): return 5 * t * chord * (0.2969 * math.sqrt(s) - 0.126 * s - 0.3516 * s * s + 0.2843 * s ** 3 - 0.1036 * s ** 4)
  ss = [(i / steps) ** 2 for i in range(steps + 1)]
  def rin(s): return R + 0.015 + lip * (1 - s) ** 6
  outer = [(rin(s) + 2 * th(s), chord / 2 - chord * s) for s in ss]
  inner = [(rin(s), chord / 2 - chord * s) for s in ss[::-1]][1:-1]
  return outer + inner


def plant(glb, pos, height, yaw=0.0, lod=0, var=None, tint=None):
  """a real scanned plant from our own scatter set (assets/scatter_bl: Poly Haven scans, alpha leaf cards fixed): LOD0
  only, scaled to height, its scan materials kept out of the atlas bake (tw_keep)"""
  import os as _os
  f_ = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)) if '__file__' in globals() else '', glb)
  for root_ in (_os.environ.get('SCATTER_BL', ''), _os.path.join(_os.environ.get('SRC', '/nonexistent'), 'assets', 'scatter_bl'), '/workspace/src/assets/scatter_bl', _os.path.join(_os.getcwd(), 'assets', 'scatter_bl'), '/home/user/turnwater-dev/assets/scatter_bl'):
    if root_ and _os.path.exists(_os.path.join(root_, glb)): f_ = _os.path.join(root_, glb); break
  if not _os.path.exists(f_): print('PLANT_MISSING', glb); return []
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f_); new_ = [o for o in set(bpy.data.objects) - b0]
  import re as _re
  ms_ = [o for o in new_ if o.type == 'MESH' and ('_LOD' not in o.name or _re.search(r'_LOD0(\.\d+)?$', o.name))]   # second imports get .001 names
  # 14 Dec: a scatter glb holds several variants (shrub_03 v0-v3): joined they stacked 4 shrubs in one spot, and on the
  # 194 m island ~100 such clumps were 500k of 785k tris, so lod.py's decimation to the budget shredded the keel plates
  # into sawtooth bands. var= keeps one variant, lod= takes that LOD (callers that pass neither are unchanged).
  if var is not None or lod:
    vs_ = sorted(set(_re.sub(r'_LOD\d+(\.\d+)?$', '', o.name) for o in new_ if o.type == 'MESH' and '_LOD' in o.name))
    if vs_:
      v_ = vs_[(var or 0) % len(vs_)]; pick_ = [o for o in new_ if o.type == 'MESH' and _re.sub(r'_LOD\d+(\.\d+)?$', '', o.name) == v_ and _re.search(r'_LOD%d(\.\d+)?$' % lod, o.name)]
      ms_ = pick_ or [o for o in ms_ if _re.sub(r'_LOD\d+(\.\d+)?$', '', o.name) == v_] or ms_
  for o in new_:
    if o not in ms_: bpy.data.objects.remove(o)
  bpy.ops.object.select_all(action='DESELECT')
  for o in ms_: o.select_set(True)
  bpy.context.view_layer.objects.active = ms_[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
  if len(ms_) > 1: bpy.ops.object.join()
  o = bpy.context.view_layer.objects.active; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  zs_ = [v.co.z for v in o.data.vertices]; k_ = height / max(1e-3, max(zs_) - min(zs_)); o.rotation_mode = 'XYZ'
  o.scale = (k_, k_, k_); o.rotation_euler = (0, 0, yaw); o.location = V3(pos) - V3((0, 0, min(zs_) * k_)); bpy.context.view_layer.update()
  bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  for m_ in o.data.materials:
    if m_ is not None:
      m_['tw_keep'] = 1
      if tint and m_.use_nodes and not m_.get('tw_keep_tint'): _keep_tint(m_, tint)   # 15 Dec (Duet review): shrub_01's scan ran 59% too-bright texels in glb_audit
  parts.append(o); return [o]


def hex_prism(c, r, h, mat):
  bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=r, depth=h, location=c); o = bpy.context.object
  md = o.modifiers.new('bv', 'BEVEL'); md.width = r * 0.08; md.segments = 2; bpy.ops.object.modifier_apply(modifier='bv')
  log_uv(o); return finish(o, mat)


# ------------------------------------------------------------------------------------------------------------ sky-tram
# ------------------------------------------------------------------------------------- Duet b3 form pass (16 Dec)
# Sky skiff (-5.2) and sky tram (-5.5) had only surface wear; the RR studio shot showed what still read as graphics:
# wobbly hand-made bars and trims on engineered steel, proud seam strings, box seats, lamps as grey bricks, bare wheels.
# Each construction change has its own env flag, on unless set to 0; HW_FORM=0 turns them all off (= the old build).
def _hf(name):
  return os.environ.get('HW_FORM', '1') != '0' and os.environ.get(name, '1') != '0'


def _tbar(p0, p1, r, mat, sides=None):
  """a true machined/drawn bar (no hand-made jitter, no 16x subdivision): smooth sides, flat ends"""
  d = p1 - p0; L_ = max(1e-4, d.length); n_ = sides or (12 if r < 0.03 else 20)
  bpy.ops.mesh.primitive_cylinder_add(vertices=n_, radius=r, depth=L_, location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
  for p_ in o.data.polygons: p_.use_smooth = len(p_.vertices) == 4
  grain_uv(o, 'bar'); return finish(o, mat)


def _pipe(pts, r0, mat, taper=0.0, seg=10, wide=1.0, tall=1.0):
  """a true bent tube / rolled section along a polyline (trims, rails, skid tubes): no wobble or jitter, no twist"""
  bm = bmesh.new(); rows = []; n = len(pts); prev = None
  for i, p in enumerate(pts):
    t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
    if prev is None or tall != wide:
      a_ = t.cross(V3((0, 0, 1))); a_ = a_.normalized() if a_.length > 1e-6 else V3((0, 1, 0))
    else:
      a_ = prev - t * prev.dot(t); a_ = a_.normalized() if a_.length > 1e-6 else V3((0, 1, 0))
    b_ = t.cross(a_); prev = a_; r = r0 * (1 - taper * i / max(1, n - 1))
    rows.append([bm.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) * wide + b_ * math.sin(2 * math.pi * k / seg) * tall) * r) for k in range(seg)])
  for i in range(n - 1):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[i + 1][(k + 1) % seg], rows[i + 1][k])).smooth = True
  bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('pipe'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('pipe', me); bpy.context.collection.objects.link(o)
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def _true_steel(on):
  """swap craft's hand-made bar/tube for the true ones while an engineered form is built (restored after)"""
  g_ = globals()
  if on: g_['_hw_hand'] = (g_['bar'], g_['tube']); g_['bar'] = _tbar; g_['tube'] = _pipe
  elif '_hw_hand' in g_: g_['bar'], g_['tube'] = g_.pop('_hw_hand')


def _lamp(c, d, R, body, refl, lens_m, depth=0.06, seg=24, bezel=None):
  """a real lamp: body shell, a polished reflector bowl inside it, an emitter, a clear domed lens in a bezel ring.
  c = lens centre, d = the way it shines"""
  d = V3(d).normalized(); bz = bezel or body
  turned(c, d, [(R + 0.01, -depth), (R + 0.012, -depth * 0.4), (R + 0.012, -0.004)], body, seg=seg, cap1=False)          # body shell
  turned(c, d, [(R + 0.012, -0.004), (R + 0.014, 0.003), (R + 0.006, 0.008), (R - 0.002, 0.006), (R - 0.002, 0.0)], bz, seg=seg, cap0=False, cap1=False)   # bezel ring
  turned(c, d, [(R - 0.002, -0.002), (R * 0.75, -depth * 0.35), (R * 0.35, -depth * 0.7), (R * 0.2, -depth * 0.75)], refl, seg=seg, cap0=False)   # reflector bowl
  turned(c - d * depth * 0.55, d, [(R * 0.12, -0.01), (R * 0.12, 0.012), (0.0, 0.016)], 'hw_lens', seg=12)   # emitter
  return turned(c, d, [(0.0, 0.0), (R - 0.002, 0.0), (R - 0.002, 0.003), (R * 0.6, 0.008), (0.0, 0.011)], lens_m, seg=seg)   # domed lens


def _bolts(pts, nrm, r, mat, h=0.006):
  """hex bolt heads standing on a face (normal nrm) at each point"""
  for p in pts: _tbar(V3(p), V3(p) + V3(nrm) * h, r, mat, sides=6)


def skytram():
  """Highward sky-tram gondola (original design). Cabin 9.6 x 3.0 m, 2.3 m clear inside, 40 seated + standing. It hangs
  from a roof hanger whose carriage rolls on the guide rope; its weight is carried by the lift hull above (separate item)
  through the coupling on the carriage. Parked at the dock it rests on four rubber dock pads."""
  W2 = W_ / 2; zpad = 0.22; zs = zpad + 0.06; zr = zs + F.get('cabin_h', 3.0); xb, xn = -L_ / 2 + 0.05, L_ / 2 - 0.05
  _true_steel(_hf('HW_TRAM_TRUE')); TGAP_ = _hf('HW_TRAM_GAPS'); TGL_ = _hf('HW_TRAM_GLASS'); TLAMP_ = _hf('HW_TRAM_LAMPS') and 'turned' in globals(); TGEAR_ = _hf('HW_TRAM_GEAR') and 'turned' in globals()
  zfl = zs + 0.32   # floor surface: belly cells + structure under it
  paint = _mat('hw_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.035, 0.06, 0.095))), contrast=0.15, rough=0.3, smooth=True)
  silver = _mat('hw_silver_paint', None, 'metal_plate_02', 2.0, target=tuple(F.get('paint_upper', (0.4, 0.41, 0.42))), contrast=0.12, rough=0.3, smooth=True)   # metallic-look paint, dielectric
  roofp = _mat('hw_roof', None, 'blue_metal_plate', 1.5, target=tuple(F.get('roof', (0.32, 0.32, 0.31))), contrast=0.15, rough=0.55, smooth=True)   # painted, not bare metal: a metal roof mirrored the sky (tops 5x sides, hw9a); rusty_painted_metal at contrast 0.5 read as blotchy concrete (13 Dec)
  carr = _mat('hw_carriage', None, 'blue_metal_plate', 1.5, target=(0.16, 0.17, 0.18), contrast=0.15, rough=0.4, smooth=True)   # carriage + hanger: dark grey painted steel, like real tram carriages
  steel = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.1, rough=0.25, smooth=True)
  # 22 Dec (factory round 2, review batch2 D5): the door kick panels were stainless at roughness 0.25 and mirrored the
  # ground as a smeared brown-grey blur. Door leaves are satin anodised aluminium (roughness 0.5, mid grey, light brushing)
  anod = _mat('hw_anodised', None, 'metal_plate_02', 6.0, metal=1.0, target=tuple(F.get('door_trim', (0.36, 0.36, 0.37))), contrast=0.06, rough=float(F.get('door_trim_rough', 0.5)), smooth=True)
  rope_m = _mat('hw_rope', None, 'metal_plate_02', 8.0, metal=1.0, target=(0.22, 0.22, 0.22), contrast=0.2, rough=0.55, smooth=True)   # greased wire rope: dark, dull
  dark = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  floor = _mat('hw_floor', None, 'terrazzo_tiles', 1.2, target=(0.2, 0.19, 0.17), contrast=0.8, rough=0.55)
  cloth = _mat('hw_seat', None, 'rough_linen', 2.0, target=(0.06, 0.05, 0.045), contrast=0.6)
  cell = _mat('hw_liftcell', None, 'concrete_panels', 3.0, target=(0.32, 0.31, 0.29), contrast=0.5, rough=0.7)
  screen = _mat('hw_screen', None, 'rubber_tiles', 6.0, target=(0.01, 0.012, 0.014), contrast=0.0, rough=0.08, smooth=True)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat('hw_glass_tinted', tuple(F.get('glass_tint', (0.72, 0.78, 0.78))), 0.02)   # cabins use solar-tinted laminated glass (15 Dec: pale tint showed the warm interior as amber windows; real cabin windows read dark grey with sky reflections)
  PY, PZ = 0.22, 0.3   # boxy superellipse section: flat sides, well rounded corners
  def hwid(x):   # plan: full width over the middle, ends drawn in to a rounded nose (both ends alike: it runs both ways)
    e = min(1.0, min(x - xb, xn - x) / 1.4); return W2 * (0.03 + 0.97 * math.sin(e * math.pi / 2) ** 0.5)
  def zt(x): e = min(1.0, min(x - xb, xn - x) / 1.2); return zr - 0.35 * (1 - e) ** 2
  def zbt(x): e = min(1.0, min(x - xb, xn - x) / 1.2); return zs + 0.25 * (1 - e) ** 2
  sq = lambda c_, p_: math.copysign(abs(c_) ** p_, c_)
  # window band: big panes between slim pillars, wrapping round both ends; double sliding door mid-length each side
  # (19 Dec p100 eye check: real cabins glaze most of the side: fit.win_sill / win_head move the band's edges)
  zw0, zw1 = zfl + F.get('win_sill', 0.78), zr - F.get('win_head', 0.32); xd0, xd1 = -0.85, 0.85
  TB_ = F.get('belly_taper', 0.0)   # 19 Dec: real cabins sit on a floor pan that narrows under the floor line (the doors above it stay plumb)
  def tpr(z): return 1.0 - TB_ * max(0.0, min(1.0, (zfl - z) / max(0.05, zfl - zs)))
  def side_y(x, z, lift=0.0):
    t_, b_ = zt(x), zbt(x); h2 = (t_ - b_) / 2; tt = max(-1.0, min(1.0, (z - (t_ + b_) / 2) / h2)); sn = abs(tt) ** (1 / PZ); cs = math.sqrt(max(0.0, 1 - sn * sn))
    return hwid(x) * cs ** PY * tpr(z) + lift
  # 19 Dec (hw20a top FIX: the silver roof shoulders went white in sun, top sat 0.03 x the sides): fit.roof_cap paints the
  # skin above the window band in the roof colour, a painted cap as on many real cabins
  CAP_ = bool(F.get('roof_cap'))
  def _liv(z_): return 2 if (CAP_ and z_ > zw1 + 0.08) else (1 if z_ > zw0 - 0.06 else 0)
  bays = [(-3.95, -2.35), (-2.25, -0.95), (0.95, 2.25), (2.35, 3.95)]; wins = [(x0, x1, sgn) for sgn in (-1, 1) for x0, x1 in bays]
  xe_f, xe_b = xn - 1.15, xb + 1.15; ye = W_ * 0.27
  # the skin is built as one open grid with the openings left out (booleans on the hollowed loft ate the whole body):
  # x stations include every opening edge; ring angles include the band/door heights exactly (z of a superellipse
  # section at angle a: zc + h * sign(sin a) |sin a|^PZ, so a = asin(|t|^(1/PZ)))
  xs = sorted(set([round(xb + 0.01 + (xn - xb - 0.02) * (1 - math.cos(math.pi * i / 63)) / 2, 4) for i in range(64)] +
                  [e for x0, x1 in bays for e in (x0, x1)] + [xd0, xd1, xe_f, xe_b] +
                  ([round(xj_ + d_, 4) for xj_ in (-3.95, -2.3, -0.98, 0.98, 2.3, 3.95) for d_ in (-0.007, -0.003, 0.003, 0.007)] if TGAP_ else [])))
  GRV_ = set(round(xj_ + d_, 4) for xj_ in (-3.95, -2.3, -0.98, 0.98, 2.3, 3.95) for d_ in (-0.003, 0.003)) if TGAP_ else set()
  zc_ = (zr + zs) / 2; h_ = (zr - zs) / 2
  ang = set(2 * math.pi * k / 64 for k in range(64))
  for z_ in (zw0, zw1, zfl + 0.02, zfl + 2.12):
    t = (z_ - zc_) / h_; a0 = math.asin(min(1.0, abs(t) ** (1 / PZ))) * (1 if t >= 0 else -1)
    ang |= {a0 % (2 * math.pi), (math.pi - a0) % (2 * math.pi)}
  ang = sorted(ang)
  def P(x, a):
    t_, b_ = zt(x), zbt(x); y_ = hwid(x) * sq(math.cos(a), PY); z_ = (t_ + b_) / 2 + (t_ - b_) / 2 * sq(math.sin(a), PZ); y_ *= tpr(z_)
    if round(x, 4) in GRV_ and zs + 0.24 < z_ < zw0 - 0.1: y_ -= math.copysign(0.004, y_)   # 16 Dec (HW_TRAM_GAPS): panel joint, a groove 6 mm wide, 4 mm deep
    return V3((x, y_, z_))
  def hole(c, am=None):
    x, y, z = c
    if am is not None: z = zc_ + h_ * sq(math.sin(am), PZ)   # band test by ring angle, not height: where the roof draws down at the ends the window edge follows the ring rows instead of stepping across them (13 Dec)
    if abs(y) > W2 * 0.55:
      if zw0 < z < zw1 and any(x0 < x < x1 for x0, x1 in bays): return 'win'
      if xd0 < x < xd1 and zfl + 0.02 < z < zfl + 2.12: return 'door'
    if (x > xe_f or x < xe_b) and 0.07 < abs(y) < ye and zw0 < z < zw1: return 'win'   # nose glazing, a slim centre mullion
    return None
  bm = bmesh.new(); G = [[bm.verts.new(P(x, a)) for a in ang] for x in xs]; na = len(ang); glazing = []
  for i in range(len(xs) - 1):
    for k in range(na):
      q = (G[i][k], G[i + 1][k], G[i + 1][(k + 1) % na], G[i][(k + 1) % na]); a2 = ang[(k + 1) % na] + (2 * math.pi if k + 1 == na else 0); h = hole(sum((v.co for v in q), V3()) / 4, (ang[k] + a2) / 2)
      if h is None:
        f_ = bm.faces.new(q); f_.material_index = _liv(sum(v.co.z for v in q) / 4)   # two-tone livery: silver window band + roof sides above the belt line
      elif h == 'win': glazing.append([v.co.copy() for v in q])
  # ends: each ring closed onto a vertical spine on the centre line, one spine point per ring height, bowed out 6 cm at
  # mid-height (a rounded nose in profile). 15 Dec: the old fan met ONE nose point at mid-height, so the red lower-body
  # triangles ran up to 1.8 m and the weathered shot showed a red tongue licking up the silver nose; now every cap face
  # spans one ring band and takes its livery from its own height.
  for row, sgn in ((G[0], -1), (G[-1], 1)):
    xc0 = row[0].co.x; zlo, zhi = min(v.co.z for v in row), max(v.co.z for v in row); zm_, hh_ = (zlo + zhi) / 2, max(1e-3, (zhi - zlo) / 2); sp_ = {}
    def spine(v):
      if abs(v.co.y) < 1e-5: return v
      k_ = round(v.co.z, 4)
      if k_ not in sp_: t_ = max(-1.0, min(1.0, (v.co.z - zm_) / hh_)); sp_[k_] = bm.verts.new(V3((xc0 + sgn * 0.06 * math.sqrt(max(0.0, 1 - t_ * t_)), 0, v.co.z)))
      return sp_[k_]
    for k in range(na):
      a_, b_ = row[k], row[(k + 1) % na]; q_ = []
      for v_ in (a_, b_, spine(b_), spine(a_)):
        if v_ not in q_: q_.append(v_)
      if len(q_) < 3: continue
      try: f_ = bm.faces.new(q_ if sgn > 0 else q_[::-1])
      except ValueError: continue
      f_.material_index = _liv(sum(v_.co.z for v_ in q_) / len(q_))
  bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('cabin'); bm.to_mesh(me); bm.free(); body = bpy.data.objects.new('cabin', me); bpy.context.collection.objects.link(body)
  md = body.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.045; md.offset = -1; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='sh')
  me.uv_layers.new(); log_uv(body); finish(body, paint); body.data.materials.append(M[silver])
  if CAP_: body.data.materials.append(M[roofp])
  # glazing: exactly the openings' own skin quads, set 3 cm in from the paint (the rubber gasket line), solidified
  gb = bmesh.new(); vmap = {}
  def gv(co):
    k_ = (round(co.x, 4), round(co.y, 4), round(co.z, 4))
    if k_ not in vmap:
      n_ = V3((0, co.y, (co.z - zc_) * 0.6)).normalized(); vmap[k_] = gb.verts.new(co - n_ * 0.03)
    return vmap[k_]
  for q in glazing: gb.faces.new([gv(c) for c in q])
  for e_ in [e_ for e_ in gb.edges if len(e_.link_faces) == 1]:   # rubber gasket round the nose panes: hides the stepped hole edge where the ends draw in (13 Dec)
    a_, b_ = e_.verts[0].co, e_.verts[1].co
    if min(abs(a_.x), abs(b_.x)) > min(abs(xe_f), abs(xe_b)) - 0.01: bar(a_.copy(), b_.copy(), 0.022, dark, sides=6)
  gme = bpy.data.meshes.new('glazing'); gb.to_mesh(gme); gb.free(); go = bpy.data.objects.new('glazing', gme); bpy.context.collection.objects.link(go)
  md = go.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.012; md.offset = 0.0; bpy.context.view_layer.objects.active = go; bpy.ops.object.modifier_apply(modifier='sh')
  gme.uv_layers.new(); log_uv(go); finish(go, gl)
  for sgn in (-1, 1):   # stainless belt-line and cant-rail trims along each side, and the panel seam under the floor line
    for z_, r_ in ((zw0 - 0.06, 0.016), (zw1 + 0.07, 0.012), (zfl - 0.05, 0.008)):
      # the belt line stops at the door jambs (12 Dec door tests: run straight across, it was a steel bar 0.72 m up
      # across both doorways, and the shut leaves sat on it)
      runs = [(xb + 1.0, xd0 - 0.03), (xd1 + 0.03, xn - 1.0)] if zfl + 0.02 < z_ < zfl + 2.12 else [(xb + 1.0, xn - 1.0)]
      for xa_, xb2 in runs:
        pts = [V3((xa_ + (xb2 - xa_) * q / 24, sgn * side_y(xa_ + (xb2 - xa_) * q / 24, z_, 0.004), z_)) for q in range(25)]
        tube(pts, r_, steel if z_ > zfl else dark, taper=0.0, seg=8, wide=1.0, tall=1.0)
    # 15 Dec: rubber rub strip round the lower body (dock contact line) and pressed panel joints in the lower body, so the
    # red skirt is a built panel skin, not one smooth moulding
    zrb_ = zs + 0.2
    pts = [V3((x_, sgn * side_y(x_, zrb_, 0.006), zrb_)) for x_ in [xb + 0.45 + (xn - xb - 0.9) * q / 40 for q in range(41)]]
    tube(pts, 0.022, dark, taper=0.0, seg=10, wide=1.0, tall=1.6)
    for xj_ in (-3.95, -2.3, -0.95 - 0.03, 0.95 + 0.03, 2.3, 3.95):
      if xd0 - 0.05 < xj_ < xd1 + 0.05 or TGAP_: continue
      zz_ = [zs + 0.26 + (zw0 - 0.1 - zs - 0.26) * q / 5 for q in range(6)]
      tube([V3((xj_, sgn * side_y(xj_, z_, 0.002), z_)) for z_ in zz_], 0.006, dark, taper=0.0, seg=6, wide=1.0, tall=1.0)
  for x0, x1, sgn in wins:   # rubber gasket round each pane
    for (pa, pb) in (((x0, zw0), (x1, zw0)), ((x0, zw1), (x1, zw1))):
      bar(V3((pa[0], sgn * side_y(pa[0], pa[1], -0.03), pa[1])), V3((pb[0], sgn * side_y(pb[0], pb[1], -0.03), pb[1])), 0.014, dark, sides=6)
    if TGL_:   # 16 Dec: the gasket runs round the pane's ends too (the panes' ends were bare cut edges at the pillars)
      for xq_ in (x0, x1):
        tube([V3((xq_, sgn * side_y(xq_, z_, -0.03), z_)) for z_ in [zw0 + (zw1 - zw0) * q / 8 for q in range(9)]], 0.014, dark, taper=0.0, seg=6, wide=1.0, tall=1.0)
  if TGAP_:   # rubber seal round each door portal in the skin, behind the leaves
    for sgn in (-1, 1):
      for xq_ in (xd0 - 0.012, xd1 + 0.012):
        tube([V3((xq_, sgn * side_y(xq_, z_, 0.004), z_)) for z_ in [zfl + 0.02 + 2.1 * q / 10 for q in range(11)]], 0.012, dark, taper=0.0, seg=6, wide=1.0, tall=1.0)
      tube([V3((x_, sgn * side_y(x_, zfl + 2.132, 0.004), zfl + 2.132)) for x_ in [xd0 - 0.012 + (xd1 - xd0 + 0.024) * q / 8 for q in range(9)]], 0.012, dark, taper=0.0, seg=6, wide=1.0, tall=1.0)
  # sliding doors: a bi-parting pair per side, hung OUTSIDE the skin from a top rail and sliding along it (exterior
  # sliding doors, as on real cabins). Door tests 12 Dec (door_frames + highward/walk.py): the old leaves were solid
  # steel slabs with glass stuck on, floated 4 cm under their rail with nothing holding them, left a 5 cm slot between
  # them and sat on the belt-line trim. Now each leaf is a stainless frame with a tinted glass light and a kick panel,
  # meets its partner seal to seal (6 mm), laps the jambs, stands clear of the trims, and hangs from two rollers that
  # ride the rail (3 mm off it) on hanger plates outboard of it; rail brackets come from the skin side under the rollers'
  # path and rubber end stops stop the leaves at full open.
  yo_ = max(side_y(xq_ / 10.0, zfl + 0.03 + 2.08 * zq_ / 8.0) for xq_ in range(int((xd0 - 0.9) * 10), int((xd1 + 0.9) * 10) + 1) for zq_ in range(9))
  e0_, e1_, sl_ = 0.003, (xd1 - xd0) / 2 + 0.03, (xd1 - xd0) / 2 + 0.04   # leaf meeting edge, jamb edge (3 cm lap), travel
  zlt = zfl + 2.11; zrl = zlt + 0.045; rr_ = 0.016; rq_ = 0.025   # leaf top, rail centre, rail and roller radius
  for sgn in (-1, 1):
    yy = sgn * (yo_ + 0.042)   # leaf mid-plane: inner face 6 mm off the trims (which stand 20 mm proud of the skin)
    for s_ in (-1, 1):
      nm_ = 'door_%s_%s' % ('port' if sgn > 0 else 'starboard', 'fwd' if s_ > 0 else 'aft'); n0_ = len(parts)
      def lx(a, b): return V3((s_ * (a + b) / 2, yy, 0))   # leaf-local x run from a to b (out from the centre line)
      panel(lx(e0_ + 0.01, e0_ + 0.07) + V3((0, 0, zfl + 1.07)), (0.06, 0.032, 2.08), anod, bevel=0.2)   # meeting stile
      panel(lx(e1_ - 0.06, e1_) + V3((0, 0, zfl + 1.07)), (0.06, 0.032, 2.08), anod, bevel=0.2)            # jamb stile
      panel(lx(e0_ + 0.07, e1_ - 0.06) + V3((0, 0, zfl + 0.215)), (e1_ - e0_ - 0.13, 0.032, 0.37), paint, bevel=0.2)   # kick panel, in the body red (22 Dec: any metal here mirrored the ground)
      panel(lx(e0_ + 0.07, e1_ - 0.06) + V3((0, 0, zlt - 0.07)), (e1_ - e0_ - 0.13, 0.032, 0.14), anod, bevel=0.2)    # top rail
      panel(lx(e0_, e0_ + 0.012) + V3((0, 0, zfl + 1.07)), (0.012, 0.024, 2.06), dark, bevel=0.4)          # rubber nosing
      ga_, gb_ = s_ * (e0_ + 0.06), s_ * (e1_ - 0.05)
      sheet_grid([[(ga_, yy, zfl + 0.39), (ga_, yy, zlt - 0.13)], [(gb_, yy, zfl + 0.39), (gb_, yy, zlt - 0.13)]], gl, 0.012, 'door_glass')
      for hx_ in (0.15, e1_ - 0.16):   # hangers: plate outboard of the rail, roller on top of it
        hc_ = V3((s_ * hx_, yy, 0))
        panel(hc_ + V3((0, sgn * 0.03, zlt + 0.045)), (0.05, 0.01, 0.11), steel, bevel=0.2)
        zq_ = zrl + rr_ + rq_ + 0.003
        bar(hc_ + V3((0, -sgn * 0.008, zq_)), hc_ + V3((0, sgn * 0.008, zq_)), rq_, dark, sides=16)       # roller
        bar(hc_ + V3((0, 0, zq_)), hc_ + V3((0, sgn * 0.03, zq_)), 0.006, steel, sides=8)                   # axle
      feat(nm_, 'openable', V3((s_ * (e0_ + e1_) / 2, yy, zfl + 1.0)), hinge=[1, 0, 0], slide=[s_ * sl_, 0, 0], does='slides open along the cabin side at the dock')
      mover(nm_, n0_, kind='door', pivot=(0.0, yy, zrl), axis=(0, 0, 1), open_deg=0, slide=(s_ * sl_, 0, 0))   # pivot on the rail: the track line
    xr_ = e1_ - 0.16 + sl_ + rq_ + 0.012   # end stops just past the far roller at full open
    bar(V3((-xr_ - 0.04, yy, zrl)), V3((xr_ + 0.04, yy, zrl)), rr_, steel, sides=12)   # top rail the leaves hang from
    for xq_ in (-1.0, 1.0):
      for xs_ in (0.95, xr_ - 0.05):   # rail brackets from the skin, under the rollers' path, clear of the leaf top
        yk_ = side_y(xq_ * xs_, zrl) - 0.01   # 1 cm into the skin, out to the rail's centre
        panel(V3((xq_ * xs_, sgn * (yk_ + abs(yy)) / 2, zrl)), (0.04, abs(yy) - yk_, 0.024), steel, bevel=0.2)
      panel(V3((xq_ * (xr_ + 0.02), yy + sgn * 0.01, zrl + 0.03)), (0.04, 0.05, 0.06), dark, bevel=0.3)   # rubber end stop
    USE.append(('board', 0.0, sgn * (W2 + 0.4), zfl))
  # floor, belly cells, dock pads
  # floor plate follows the plan inside the skin (15 Dec: a straight 8.5 x 2.78 m slab poked its corners out through the
  # drawn-in noses, a grey ledge under each end in every view)
  fx_ = [xb + 0.4 + (xn - xb - 0.8) * q / 40 for q in range(41)]
  sheet_grid([[(x_, -max(0.05, side_y(x_, zfl - 0.03) - 0.07), zfl - 0.03), (x_, max(0.05, side_y(x_, zfl - 0.03) - 0.07), zfl - 0.03)] for x_ in fx_], floor, 0.06, 'floor')
  ncx = int((xn - xb - 2.2) / 0.62)
  for i in range(ncx):
    for j in range(4):
      x = xb + 1.1 + (i + 0.5) * (xn - xb - 2.2) / ncx; y = (-1.5 + j) * 0.62 + (0.31 if i % 2 else 0) * 0.5
      if abs(y) < W2 - 0.4 and abs(y) + 0.31 < side_y(x, zs + 0.03) - 0.06: hex_prism(V3((x, y, zs + 0.1)), 0.31, 0.14, cell)   # 22 Dec: with belly_taper the outer cells poked through the narrowed floor pan (pale blocks under the skirt, c_base_b)   # inside the skin, under the floor (11 Dec: hung below the belly they read as loose lumps from below)
  # dock skids: two painted steel runners the length of the flat belly, rubber shoes under them, let 3 cm into the skin
  # (15 Dec: four rubber blocks hung 4 cm under the belly with nothing holding them and read as loose lumps from below)
  for sy in (-1, 1):
    yk_ = sy * (W2 - 0.55)
    panel(V3((0, yk_, (0.08 + zs + 0.03) / 2)), (L_ - 3.0, 0.05, zs + 0.03 - 0.08), carr, bevel=0.2)
    for xq_ in (-1, 1): panel(V3((xq_ * (L_ / 2 - 2.0), yk_, 0.05)), (0.8, 0.14, 0.06), dark, bevel=0.3)   # rubber dock shoes where the pads were
    for xq_ in (-1, 1): panel(V3((xq_ * (L_ / 2 - 1.5), yk_, (0.08 + zs + 0.03) / 2)), (0.04, 0.2, zs + 0.03 - 0.08), carr, bevel=0.2)   # end plates
  feat('lift_cells', 'control', V3((0, 0, zs + 0.1)), does='lift-mineral vacuum cells under the floor: trim lift and the failsafe that holds the cabin if the hull loses lift')
  if _hf('HW_TRAM_UNDER'):   # 16 Dec: the belly as built: louvred drain grilles each side of the centre line, jacking pads
    # on the skids, an earthing brush at the dock end (thin plates only: cross_check weighs every part)
    for xq_ in (-2.6, 2.6):
      for sy in (-1, 1):
        g_ = V3((xq_, sy * 0.55, zs - 0.004)); panel(g_, (0.4, 0.22, 0.006), dark, bevel=0.3)
        for k_ in range(5): panel(g_ + V3((-0.16 + 0.08 * k_, 0, -0.006)), (0.02, 0.2, 0.008), steel, pitch=0.5, bevel=0.2)
    for sy in (-1, 1):
      for xq_ in (-1.0, 1.0): panel(V3((xq_ * (L_ / 2 - 2.6), sy * (W2 - 0.55), 0.07)), (0.3, 0.16, 0.012), steel, bevel=0.3)
    bar(V3((L_ / 2 - 2.0, 0, zs - 0.004)), V3((L_ / 2 - 2.0, 0, 0.1)), 0.012, steel, sides=12)
    panel(V3((L_ / 2 - 2.0, 0, 0.095)), (0.06, 0.14, 0.02), dark, bevel=0.3)
  # benches at both ends facing in, grab poles, ceiling rail, light lines, info screens, intercom
  for sx in (-1, 1):
    xb0 = sx * (L_ / 2 - 1.55)
    if TGL_:   # 16 Dec: four upholstered places, each its own cushion and back with a seam between, on a stainless frame
      wq_ = (W_ - 0.7) / 4
      for k_ in range(4):
        yq_ = -(W_ - 0.7) / 2 + wq_ * (k_ + 0.5)
        panel(V3((xb0, yq_, zfl + 0.44)), (0.5, wq_ - 0.014, 0.1), cloth, bevel=0.4)
        panel(V3((xb0 + sx * 0.28, yq_, zfl + 0.82)), (0.08, wq_ - 0.014, 0.62), cloth, yaw=0, pitch=sx * 0.12, bevel=0.4)
      for yq_ in (-(W_ - 0.7) / 2 - 0.03, (W_ - 0.7) / 2 + 0.03):   # end arm rests
        bar(V3((xb0 - sx * 0.22, yq_, zfl + 0.39)), V3((xb0 - sx * 0.22, yq_, zfl + 0.66)), 0.014, steel, sides=12)
        bar(V3((xb0 - sx * 0.24, yq_, zfl + 0.66)), V3((xb0 + sx * 0.26, yq_, zfl + 0.66)), 0.016, steel, sides=12)
    else:
      panel(V3((xb0, 0, zfl + 0.44)), (0.5, W_ - 0.7, 0.1), cloth, bevel=0.25)
      panel(V3((xb0 + sx * 0.28, 0, zfl + 0.82)), (0.08, W_ - 0.7, 0.62), cloth, yaw=0, pitch=sx * 0.12, bevel=0.25)
    panel(V3((xb0, 0, zfl + 0.2)), (0.45, W_ - 0.8, 0.38), dark, bevel=0.1)
    for k in range(4):
      USE.append(('sit', xb0, -0.9 + 0.6 * k, zfl + 0.5))
    scr = V3((sx * (L_ / 2 - 1.2), 0, zr - 0.55)); panel(scr, (0.04, 0.9, 0.32), screen, bevel=0.2)
    for yq_ in (-0.3, 0.3): bar(V3((scr.x, yq_, zr - 0.39 - 0.005)), V3((scr.x, yq_, zr - 0.035)), 0.01, steel, sides=10)   # 22 Dec: hanger rods to the roof (the screen hung in the air)
    feat('info_screen_%s' % ('fwd' if sx > 0 else 'aft'), 'light', scr - V3((sx * 0.03, 0, 0)), dir=V3((-sx, 0, -0.2)), colour=[0.9, 0.95, 1.0], lumens=200, source='screen', tags=['screen'], does='route, the next island, the time and the city news')
  for x_ in (-1.9, 1.9):
    bar(V3((x_, 0, zfl)), V3((x_, 0, zr - 0.12)), 0.019, steel, sides=16)   # floor to the ceiling lining (15 Dec: stopped 6 cm short of it, under nothing)
    USE.append(('hold', x_, 0.0, zfl + 1.2))
  for sy in (-1, 1):
    bar(V3((-3.6, sy * 0.55, zr - 0.3)), V3((3.6, sy * 0.55, zr - 0.3)), 0.016, steel, sides=12)
    for x_ in (-3.6, -1.2, 1.2, 3.6): bar(V3((x_, sy * 0.55, zr - 0.3)), V3((x_, sy * 0.55, zr - 0.12)), 0.012, steel, sides=8)
    panel(V3((0, sy * 0.95, zr - 0.13)), (7.0, 0.08, 0.02), lens, bevel=0.4)   # set into the lining
    if TGL_:   # 16 Dec: hand straps hanging from the ceiling rail (looped webbing, a moulded grip)
      for x_ in (-3.0, -2.4, -1.5, -0.6, 0.6, 1.5, 2.4, 3.0):
        panel(V3((x_, sy * 0.55, zr - 0.38)), (0.03, 0.004, 0.14), dark, bevel=0.2)
        turned(V3((x_, sy * 0.55, zr - 0.5)), V3((0, 1, 0)), [(0.05 + 0.009 * math.cos(2 * math.pi * k / 6), 0.009 * math.sin(2 * math.pi * k / 6)) for k in range(6)], dark, seg=16, closed=True) if 'turned' in globals() else None
    feat('light_line_%s' % ('port' if sy > 0 else 'starboard'), 'light', V3((0, sy * 0.95, zr - 0.17)), dir=V3((0, 0, -1)), colour=[1.0, 0.95, 0.88], lumens=2400, source='led', tags=['light'])
  USE.append(('stand', 0.0, 0.0, zfl)); USE.append(('hold', 2.4, 0.55, zfl + 1.7)); USE.append(('look', 3.9, 0.0, zfl + 1.5))
  ap = V3((L_ / 2 - 1.0, W2 - 0.3, zfl + 1.2)); panel(ap, (0.3, 0.06, 0.45), screen, bevel=0.2); USE.append(('attendant', ap.x - 0.4, ap.y - 0.35, zfl + 1.0))
  # 22 Dec (qa/grounded: the panel hung in the air 0.3 m off the wall): it is carried by a floor-to-roof stanchion behind
  # it, the pole's top let into the roof skin where the shoulder curves down over it
  zq_ = zr
  while side_y(ap.x, zq_) - 0.045 < ap.y + 0.075 and zq_ > zfl + 1.6: zq_ -= 0.005
  bar(V3((ap.x, ap.y + 0.049, zfl)), V3((ap.x, ap.y + 0.049, zq_ + 0.01)), 0.019, steel, sides=16)
  feat('attendant_panel', 'control', ap, reach_from='attendant', does='doors, lights, dock release, talk to the line control')
  # 15 Dec: each lining panel sits inside the skin at its own x (one width for all, taken mid-length, poked the end
  # panels out through the drawn-in noses as pale patches on the red band)
  ymin_ = lambda xa_, xb_, za_, zb_: min(side_y(x_, z_) for x_ in (xa_, (xa_ + xb_) / 2, xb_) for z_ in (za_, (za_ + zb_) / 2, zb_))
  zd0_, zd1_ = zfl + 0.1, zw0 - 0.04
  DADO = []
  for xa_, xb2 in ((-3.95, -2.42), (-2.38, xd0 - 0.12), (xd1 + 0.12, 2.38), (2.42, 3.95)):
    n_ = max(1, int(round((xb2 - xa_) / 0.4)))
    for k_ in range(n_):   # tiles about 0.4 m long, each 5 cm inside the skin's narrowest point over its own span
      x0_ = xa_ + (xb2 - xa_) * k_ / n_; x1_ = xa_ + (xb2 - xa_) * (k_ + 1) / n_
      DADO.append((x0_, x1_, ymin_(x0_, x1_, zd0_, zd1_) - 0.045 - 0.005))
  dado_y = lambda x_: next(t_[2] for t_ in DADO if t_[0] <= x_ <= t_[1])
  if TGL_:   # 16 Dec: a stainless grab rail along each window sill and padded lean bolsters on the middle bays, on stand-offs
    for sgn in (-1, 1):
      for xa_, xb2 in ((-3.9, -2.42), (-2.38, xd0 - 0.17), (xd1 + 0.17, 2.38), (2.42, 3.9)):
        yr_ = min(dado_y(xa_ + 0.01), dado_y(xb2 - 0.01)) - 0.06; zg_ = zd1_ - 0.06
        bar(V3((xa_, sgn * yr_, zg_)), V3((xb2, sgn * yr_, zg_)), 0.014, steel, sides=12)
        for xq_ in (xa_ + 0.08, xb2 - 0.08): bar(V3((xq_, sgn * yr_, zg_)), V3((xq_, sgn * (dado_y(xq_) - 0.003), zg_)), 0.009, steel, sides=8)
        if abs(xa_) < 3:
          zl_ = zfl + 0.74; yl_ = yr_ - 0.03
          xm_ = (xa_ + xb2) / 2   # a short pad (0.6 m) mid-bay: leaning room for two, and a gap either side
          panel(V3((xm_, sgn * yl_, zl_)), (0.6, 0.07, 0.11), cloth, bevel=0.45)
          # 22 Dec (qa/grounded: the bolsters and their stand-offs hung in the window band, above the dado they were
          # meant to reach): raked struts from under each pad down to the dado lining
          for xq_ in (xm_ - 0.22, xm_ + 0.22): bar(V3((xq_, sgn * yl_, zl_ - 0.05)), V3((xq_, sgn * (dado_y(xq_) - 0.004), zd1_ - 0.03)), 0.012, steel, sides=12)
  ic = V3((-(L_ / 2 - 1.55), -(dado_y(-(L_ / 2 - 1.55)) - 0.003 - 0.025), zfl + 0.62)); panel(ic, (0.16, 0.05, 0.22), steel, bevel=0.3)   # on the dado lining by the aft bench, within a seated reach (15 Dec: hung in the window band, 5 cm off any wall)
  feat('intercom', 'sound', ic, cue='intercom', reach_from='sit', tags=['intercom'], does='call the line control, emergency button')
  feat('emergency_brake', 'control', ic + V3((0, 0, -0.25)), reach_from='sit', tags=['brake'], does='carriage rope brake')
  spk = V3((0, 0, zr - 0.13)); panel(spk, (0.26, 0.26, 0.025), dark, bevel=0.3)   # ceiling speaker grille, on the lining
  # interior linings (15 Dec): every view through the glass was black. Real cabins are lined in pale panels, so the
  # ceiling catches skylight and the far windows read through the cabin. Ceiling lining under the roof, dado panels
  # under the windows between the door and the end benches.
  lining = _mat('hw_lining', None, 'smooth_concrete_floor', 2.0, target=(0.52, 0.51, 0.48), contrast=0.08, rough=0.6, smooth=True)
  pw_ = (L_ - 3.3) / 12
  for i_ in range(12):   # 6 mm lining panels on 1 cm joints, two across and twelve along (weighed one by one, as parts)
    xa_ = -(L_ - 3.3) / 2 + pw_ * i_; yl_ = ymin_(xa_, xa_ + pw_, zr - 0.12, zr - 0.11) - 0.07
    for sy in (-1, 1):
      panel(V3((xa_ + pw_ / 2, sy * (yl_ + 0.005) / 2, zr - 0.115)), (pw_ - 0.01, yl_ - 0.005, 0.006), lining, bevel=0.2)
  for sgn in (-1, 1):
    for x0_, x1_, yd_ in DADO:
      panel(V3(((x0_ + x1_) / 2, sgn * yd_, (zd0_ + zd1_) / 2)), (x1_ - x0_ - 0.006, 0.006, zd1_ - zd0_), lining, bevel=0.2)
  feat('announcements', 'sound', spk - V3((0, 0, 0.015)), cue='radio', tags=['music'], does='island names and quiet music between stops')
  # roof: cover panel, equipment fairing, walkways inside a guard rail, hanger portal down to the carriage
  panel(V3((0, 0, zr - 0.02)), (L_ - 3.4, W_ - 0.9, 0.1), roofp, bevel=0.3)
  # equipment fairing round the hanger foot (radio, brake accumulators). 23 Dec review (c_top: 'a soft red mattress'): the
  # 15 cm bevel was a cushion. Pressed-steel housing: 2 cm broken edges, three bolted access hatches split by raised seam
  # straps over the top and down the sides, a fastener row along each seam, a louvre grille in each side hatch
  panel(V3((0, 0, zr + 0.15)), (3.4, 1.7, 0.34), roofp, bevel=0.06)
  for xs_ in (-0.57, 0.57):
    panel(V3((xs_, 0, zr + 0.322)), (0.05, 1.66, 0.008), carr, bevel=0.3)   # seam strap across the top
    for sy in (-1, 1):
      panel(V3((xs_, sy * 0.852, zr + 0.16)), (0.05, 0.008, 0.3), carr, bevel=0.3)   # and down each side
      _bolts([V3((xs_ + dx_, sy * 0.856, zr + 0.04 + 0.06 * k_)) for dx_ in (-0.016, 0.016) for k_ in range(5)][::2], V3((0, sy, 0)), 0.006, steel, h=0.004)
    _bolts([V3((xs_, -0.75 + 0.15 * k_, zr + 0.326)) for k_ in range(11)], V3((0, 0, 1)), 0.006, steel, h=0.004)
  for sy in (-1, 1):
    for xs_ in (-1.15, 1.15):
      for k_ in range(6): panel(V3((xs_, sy * 0.851, zr + 0.08 + 0.032 * k_)), (0.5, 0.006, 0.012), dark, bevel=0.3)   # louvre slats (side hatches)
  for sy in (-1, 1):   # roof walkway grating strips with toe rails, for line staff
    # 22 Dec (round 2): the walkway was a stainless plate at roughness 0.25, a sky mirror on the roof (c_mid); now a
    # painted bar grating: a thin base tray and cross bars on it, dull grey
    panel(V3((sy * 2.5, 0, zr + 0.036)), (1.0, 0.6, 0.012), carr, bevel=0.2)   # on the flat cover panel (it ran past the roof's draw-down)
    for k_ in range(10): panel(V3((sy * 2.5 - 0.45 + 0.1 * k_, 0, zr + 0.052)), (0.03, 0.54, 0.02), carr, bevel=0.2)
    for yq in (-0.285, 0.285): bar(V3((sy * 2.0, yq, zr + 0.054)), V3((sy * 3.0, yq, zr + 0.054)), 0.012, steel, sides=8)   # toe rails ON the tray edge (22 Dec qa/grounded: they hung 6 mm over it)
  # roof guard rail (15 Dec): real cabin roofs carry a waist-high rail round the staff area; it also gives the long flat
  # roof the fine line work every cabin photo shows against the sky. Posts stand on the roof cover panel.
  zrt_, yr_, xr2_ = zr + 0.03, (W_ - 0.9) / 2 - 0.06, (L_ - 3.4) / 2 - 0.06
  rail_pts = [(-xr2_, -yr_), (xr2_, -yr_), (xr2_, yr_), (-xr2_, yr_)]
  for k_ in range(4):
    (xa_, ya_), (xb_, yb_) = rail_pts[k_], rail_pts[(k_ + 1) % 4]
    n_ = max(1, int(round(math.hypot(xb_ - xa_, yb_ - ya_) / 0.95)))
    for q_ in range(n_): bar(V3((xa_ + (xb_ - xa_) * q_ / n_, ya_ + (yb_ - ya_) * q_ / n_, zrt_)), V3((xa_ + (xb_ - xa_) * q_ / n_, ya_ + (yb_ - ya_) * q_ / n_, zrt_ + 0.5)), 0.011, steel, sides=8)
    for zq_ in (0.27, 0.5): bar(V3((xa_, ya_, zrt_ + zq_)), V3((xb_, yb_, zrt_ + zq_)), 0.014 if zq_ > 0.4 else 0.01, steel, sides=8)
  if F.get('roof_kit'):   # 15 Dec: a beacon on the fairing (solid HVAC boxes were weighed as 300 kg of steel and broke the lift hull's margin: cross_check)
    bc_ = V3((1.2, 0.55, zr + 0.32)); bar(bc_, bc_ + V3((0, 0, 0.1)), 0.06, lens, sides=12)   # beacon on the fairing
  # hanger + carriage. 15 Dec (step 1): the old hanger was two thin round tubes and the carriage a 3 m beam on four big
  # wheels, so at photo distance it read as a toy. Real reversible-tram carriages are long open frames running on rows
  # of small grooved wheels (balancers on balancers, so every wheel carries the same load) and hang from a heavy
  # box-section portal. Original layout here: a two-leg portal with a cross tie and a yoke head, a 4.2 m beam, two
  # bogies each carrying two rockers of two wheels (8 wheels on the rope), rain cover, haul-rope grip box, coupling on
  # top. The top (coupling) and the wheels' lowest point (on the rope) stay where they were, so photo.hang_drop holds.
  zc = F['bbox_m'][2] - 0.8
  zf_ = zr + 0.32; zh_ = zc - 0.22   # leg feet on the fairing top, yoke head under the beam
  for s_ in (-1, 1):
    a_, b_ = V3((s_ * 0.95, 0, zf_)), V3((s_ * 0.3, 0, zh_)); d_ = b_ - a_
    panel((a_ + b_) / 2, (0.16, 0.26, d_.length + 0.05), carr, pitch=math.atan2(d_.x, d_.z), bevel=0.15)   # box-section leg
    panel(a_ + V3((0, 0, 0.012)), (0.42, 0.5, 0.025), carr, bevel=0.3)   # foot plate on the fairing
    for xq_ in (-0.15, 0.15):
      for yq_ in (-0.19, 0.19): bar(a_ + V3((s_ * 0 + xq_, yq_, 0.02)), a_ + V3((xq_, yq_, 0.06)), 0.018, steel, sides=6)   # foot bolts
  zt_ = zf_ + (zh_ - zf_) * 0.42; xt_ = 0.95 + (0.3 - 0.95) * 0.42
  panel(V3((0, 0, zt_)), (2 * xt_ - 0.05, 0.22, 0.16), carr, bevel=0.2)   # cross tie between the legs
  panel(V3((0, 0, zh_ + 0.02)), (0.95, 0.42, 0.28), carr, bevel=0.25)   # yoke head
  bar(V3((0, -0.3, zh_ + 0.06)), V3((0, 0.3, zh_ + 0.06)), 0.06, steel, sides=16)   # suspension pin (the cabin swings on it)
  for sy in (-1, 1): bar(V3((0, sy * 0.3, zh_ + 0.06)), V3((0, sy * 0.33, zh_ + 0.06)), 0.09, steel, sides=6)   # pin nuts
  panel(V3((0, 0, zc + 0.02)), (4.2, 0.36, 0.22), carr, bevel=0.25)   # carriage beam
  Rw_, rw_ = 0.15, 0.04; zw_ = zc + 0.28 + Rw_ + rw_   # wheel centres: lowest point on the rope's top
  for bx in (-1.2, 1.2):
    bar(V3((bx, -0.33, zc + 0.16)), V3((bx, 0.33, zc + 0.16)), 0.05, steel, sides=12)   # bogie pin through the beam
    for sy in (-1, 1):
      sheet_grid([[(bx - 0.98, sy * 0.3, zc + 0.36), (bx - 0.98, sy * 0.3, zc + 0.5)], [(bx, sy * 0.3, zc + 0.08), (bx, sy * 0.3, zc + 0.5)], [(bx + 0.98, sy * 0.3, zc + 0.36), (bx + 0.98, sy * 0.3, zc + 0.5)]], carr, 0.03, 'bogie_plate')
    for rx in (bx - 0.5, bx + 0.5):   # rockers: pin on the bogie, two wheels each
      yp_ = 0.33 if _hf('HW_TRAM_TRUE') else 0.315   # 16 Dec: the true pin stands 15 mm proud (flush, its flat end z-fought the plate)
      bar(V3((rx, -yp_, zw_ - 0.02)), V3((rx, yp_, zw_ - 0.02)), 0.035, steel, sides=12)   # rocker pin
      for sy in (-1, 1):
        sheet_grid([[(rx - 0.34, sy * 0.22, zw_ - 0.07), (rx - 0.34, sy * 0.22, zw_ + 0.06)], [(rx, sy * 0.22, zw_ - 0.1), (rx, sy * 0.22, zw_ + 0.1)], [(rx + 0.34, sy * 0.22, zw_ - 0.07), (rx + 0.34, sy * 0.22, zw_ + 0.06)]], carr, 0.025, 'rocker_plate')
      for x_ in (rx - 0.25, rx + 0.25):
        ring(V3((x_, 0, zw_)), Rw_, rw_, dark, seg=40, rseg=8)   # rubber-lined groove
        if TGEAR_:   # 16 Dec: a turned wheel, not a solid disc: flanged rim holding the liner, five spokes, a hub with its
          # bearing cap, a true axle and castle nuts (the jittered 24-sided slab read as a toy wheel)
          c_ = V3((x_, 0, zw_))
          for sy in (-1, 1): turned(c_ + V3((0, sy * 0.026, 0)), V3((0, sy, 0)), [(Rw_ - 0.045, -0.006), (Rw_ + 0.03, -0.006), (Rw_ + 0.034, -0.002), (Rw_ + 0.034, 0.003), (Rw_ + 0.028, 0.006), (Rw_ - 0.045, 0.006)], steel, seg=40, cap0=False, cap1=False)   # rim flanges
          turned(c_, V3((0, 1, 0)), [(Rw_ - 0.05, -0.024), (Rw_ - 0.04, -0.03), (Rw_ - 0.04, 0.03), (Rw_ - 0.05, 0.024)], steel, seg=40, cap0=False, cap1=False)   # rim band
          turned(c_, V3((0, 1, 0)), [(0.03, -0.055), (0.055, -0.045), (0.055, 0.045), (0.03, 0.055)], steel, seg=20)   # hub
          for q_ in range(5):
            a_ = 2 * math.pi * q_ / 5 + 0.3 * (1 if x_ > rx else -1); d_ = V3((math.cos(a_), 0, math.sin(a_)))
            panel(c_ + d_ * ((0.05 + Rw_ - 0.045) / 2), (0.028, 0.018, Rw_ - 0.045 - 0.05 + 0.01), steel, pitch=-a_ + math.pi / 2, bevel=0.3)
          bar(V3((x_, -0.21, zw_)), V3((x_, 0.21, zw_)), 0.025, steel, sides=16)   # axle
          for sy in (-1, 1):
            turned(V3((x_, sy * 0.21, zw_)), V3((0, sy, 0)), [(0.04, 0.0), (0.04, 0.03), (0.03, 0.04), (0.012, 0.042)], steel, seg=6)   # castle nut
            bar(V3((x_, sy * 0.216, zw_ - 0.05)), V3((x_, sy * 0.216, zw_ + 0.05)), 0.003, steel, sides=6)   # split pin
        else:
          bar(V3((x_, -0.03, zw_)), V3((x_, 0.03, zw_)), Rw_ - 0.01, steel, sides=24)   # wheel web
          bar(V3((x_, -0.21, zw_)), V3((x_, 0.21, zw_)), 0.025, steel, sides=12)   # axle
          for sy in (-1, 1): bar(V3((x_, sy * 0.21, zw_)), V3((x_, sy * 0.25, zw_)), 0.04, steel, sides=6)   # axle nuts
  panel(V3((0, 0, zc + 0.78)), (4.5, 0.66, 0.03), carr, bevel=0.3)   # rain cover over the wheels
  if TGEAR_:   # 16 Dec: what a carriage carries besides wheels. Rain cover with turned-down edges; bolt rows on the bogie
    # plates; a track-rope brake (two shoes either side of the rope, a spring pack and its release cylinder) mid-beam;
    # swing dampers from the beam to the yoke head; the haul-rope grip's jaws and lever under its box
    for sy in (-1, 1): panel(V3((0, sy * 0.335, zc + 0.75)), (4.5, 0.012, 0.07), carr, bevel=0.3)
    for bx in (-1.2, 1.2):
      for sy in (-1, 1):
        _bolts([V3((bx + dx_, sy * 0.316, zc + 0.44)) for dx_ in (-0.7, -0.35, 0.35, 0.7)] + [V3((bx + dx_, sy * 0.316, zc + 0.16)) for dx_ in (-0.12, 0.12)], V3((0, sy, 0)), 0.013, steel, h=0.01)
    zrp_ = zw_ - Rw_ - rw_ - 0.025   # the track rope's centre line
    for sy in (-1, 1):
      panel(V3((0, sy * 0.05, zrp_)), (0.42, 0.03, 0.07), dark, bevel=0.3)                        # brake shoe
      panel(V3((0, sy * 0.1, zrp_ - 0.02)), (0.5, 0.07, 0.04), carr, bevel=0.2)                    # shoe carrier
      panel(V3((0, sy * 0.1, (zrp_ - 0.04 + zc + 0.13) / 2)), (0.12, 0.05, zrp_ - 0.04 - zc - 0.13), carr, bevel=0.2)   # carrier post from the beam
    bar(V3((-0.62, 0.2, zc + 0.17)), V3((-0.26, 0.2, zc + 0.17)), 0.045, steel, sides=16)            # spring pack beside the beam top
    bar(V3((0.26, 0.2, zc + 0.17)), V3((0.6, 0.2, zc + 0.17)), 0.035, carr, sides=16)                # release cylinder
    bar(V3((-0.26, 0.2, zc + 0.17)), V3((0.26, 0.2, zc + 0.17)), 0.014, steel, sides=12)             # pull rod to the shoe carriers
    for sx_ in (-1, 1):
      for sy in (-1, 1):
        a_, b_ = V3((sx_ * 1.5, sy * 0.16, zc - 0.08)), V3((sx_ * 0.495, sy * 0.16, zh_ + (zf_ - zh_) * 0.3))   # beam underside to the hanger leg
        m_ = a_ + (b_ - a_) * 0.55; bar(a_, m_, 0.032, carr, sides=16); bar(m_, b_, 0.014, steel, sides=12)   # damper body and rod
        for e_ in (a_, b_): turned(e_, V3((0, 1, 0)), [(0.022, -0.02), (0.03, -0.02), (0.03, 0.02), (0.022, 0.02)], steel, seg=12)   # eyes
    bar(V3((0.12, 0.3, zw_ - Rw_ - rw_ - 0.025 - 0.14)), V3((0.36, 0.3, zc - 0.06)), 0.018, steel, sides=12)   # grip lever, hanging from under the grip box
  for x_ in (-2.1, -0.3, 0.3, 2.1):
    for sy in (-1, 1): bar(V3((x_, sy * 0.3, zc + 0.5)), V3((x_, sy * 0.3, zc + 0.765)), 0.015, steel, sides=6)   # cover posts on the bogie plate tops
  # 23 Dec review (c_top): the haul rope ran 0.24 m below the track rope, so from above the two read at different angles
  # and the haul rope crossed the hanger legs' outline. Now it runs in the track rope's own plane (same height, 0.42 m
  # outboard) and the grip box rises on the beam's side to clamp it there (shortened to 0.4 m: clear of the bogie plates)
  zg_ = zw_ - Rw_ - rw_ - 0.025
  panel(V3((0, 0.26, zg_ - 0.03)), (0.4, 0.18, 0.26), carr, bevel=0.3)   # haul-rope grip box on the side of the beam
  # 22 Dec (factory round 2, review batch2 D8 'the carriage sheaves are empty: nothing holds the cabin'): the ropes are
  # part of the item. Track rope (full-locked coil, 50 mm) under the wheel grooves, its top on the liners' lowest point,
  # through the brake shoes; haul rope (36 mm, stranded) beside the beam, clamped by the grip jaws on the grip box's
  # outer face. Both run the cabin's length (the scene extends them) with served (taped) ends. fit 'ropes': false = off.
  if F.get('ropes', True):
    zrp_ = zw_ - Rw_ - rw_ - 0.025; rtr_ = 0.0245; xr0_ = L_ / 2 - 0.03
    bar(V3((-xr0_, 0, zrp_)), V3((xr0_, 0, zrp_)), rtr_, rope_m, sides=20)   # track rope
    yh_, zh2_, rh_ = 0.42, zrp_, 0.018   # 23 Dec: in the track rope's plane (was zc + 0.02, 0.24 m under it)
    bar(V3((-xr0_, yh_, zh2_)), V3((xr0_, yh_, zh2_)), rh_, rope_m, sides=14)   # haul rope
    for sx_ in (-1, 1):
      for (yy_, zz_, rr2_) in ((0, zrp_, rtr_), (yh_, zh2_, rh_)):   # served ends: black tape over the last 8 cm
        bar(V3((sx_ * (xr0_ - 0.08), yy_, zz_)), V3((sx_ * (xr0_ + 0.005), yy_, zz_)), rr2_ + 0.003, dark, sides=16)
    for zq_, hq_ in ((zh2_ + rh_ + 0.001 + 0.02, 0.04), (zh2_ - rh_ - 0.001 - 0.02, 0.04)):   # grip jaws above and below the haul rope
      panel(V3((0, (0.35 + yh_ + 0.05) / 2, zq_)), (0.34, yh_ + 0.05 - 0.35, hq_), steel, bevel=0.3)
    for xq_ in (-0.13, 0.13): bar(V3((xq_, yh_ + 0.03, zh2_ - rh_ - 0.06)), V3((xq_, yh_ + 0.03, zh2_ + rh_ + 0.06)), 0.012, steel, sides=8)   # jaw clamp bolts, outboard of the rope
    # gate (recipe assertion, 22 Dec): every wheel's liner sits on the track rope (within 2 mm) and the rope runs past
    # every wheel; the haul rope passes between the grip jaws, clear of the pin nuts and bolts
    wx_ = [bx + d1 + d2 for bx in (-1.2, 1.2) for d1 in (-0.5, 0.5) for d2 in (-0.25, 0.25)]
    gap_ = (zw_ - Rw_ - rw_) - (zrp_ + rtr_)
    if abs(zh2_ - zrp_) > 1e-6: raise SystemExit('TRAM_ROPE FAIL haul rope %.3f m off the track rope plane' % (zh2_ - zrp_))
    if not (0.0 <= gap_ <= 0.002 and max(abs(x_) for x_ in wx_) + Rw_ < xr0_ - 0.1 and yh_ - rh_ > 0.33 + 0.045):
      raise SystemExit('TRAM_ROPE FAIL gap %.4f wheels to %.2f rope to %.2f' % (gap_, max(abs(x_) for x_ in wx_), xr0_))
    print('TRAM_ROPE PASS liner-rope gap %.1f mm, rope %.2f m, %d wheels on it' % (gap_ * 1000, 2 * xr0_, len(wx_)))
  hex_prism(V3((0, 0, zc + 0.8)), 0.22, 0.1, carr)   # 22 Dec: painted (stainless read as a sky mirror on top)
  feat('hull_coupling', 'control', V3((0, 0, zc + 0.8)), does='couples the cabin to its lift hull; the line control can release it at the dock')
  if TLAMP_: lglass_ = glass_mat('hw_glass_lamp', (0.9, 0.91, 0.9), 0.01)
  for sx in (-1, 1):   # head and marker lamps at both noses
    for sy in (-1, 1):
      lp = V3((sx * (xn - 0.12), sy * 0.55, zw0 - 0.25))
      if TLAMP_:   # 16 Dec: round lamps set into the nose skin, each in a dark bezel, reflector and clear lens behind
        zq_ = lp.z; xq_ = sx * (xn - 0.02)
        while abs(xq_) > 3.0 and side_y(xq_, zq_) < 0.44: xq_ -= sx * 0.005
        d_ = V3((sx, 0, -0.08)).normalized(); lp = V3((xq_ + sx * 0.02, sy * 0.42, zq_))
        _lamp(lp, d_, 0.065, dark, steel, lglass_, depth=0.09, seg=24)
      else: panel(lp, (0.05, 0.22, 0.08), lens, bevel=0.4)
      feat('lamp_%s_%s' % ('fwd' if sx > 0 else 'aft', 'port' if sy > 0 else 'starboard'), 'light', lp + V3((sx * 0.03, 0, 0)), dir=V3((sx, 0, -0.1)), colour=[1.0, 0.97, 0.9], lumens=900, source='led', tags=['light', 'lamp'])
  # 15 Dec (Duet b3, honest re-check -5.5 vs bar -4): a cabin in daily service, not a showroom render. Each part has its
  # own setting in fit: wear_trim (parts), wear_paint (shader wear, baked into the atlas by vehicles/bakedetail.py, no
  # triangles) and grime (craft's dust pass, low down and in blotches).
  if F.get('wear_trim', False):   # a stainless rain deflector over each doorway (water off the roof clears the door
    # gap), above the rollers' path (4 cm clear of them) so the leaves slide under it; it stops at the window bays
    zdf_ = zfl + 2.29
    for sgn in (-1, 1):
      yk_ = side_y(0.0, zdf_) - 0.01; yo2_ = yo_ + 0.1
      panel(V3((0, sgn * (yk_ + yo2_ - 0.006) / 2, zdf_)), (xd1 - xd0 + 0.16, yo2_ - 0.006 - yk_, 0.006), steel, pitch=0, bevel=0.2)   # ends 6 mm inside the lip's outer face (flush ends welded into a coplanar pair in lod, 19 Dec)
      panel(V3((0, sgn * (yo2_ - 0.004), zdf_ - 0.02)), (xd1 - xd0 + 0.16, 0.008, 0.04), steel, bevel=0.2)   # turned-down lip
  if F.get('wear_paint', False):
    dust_ = (0.2, 0.18, 0.15)
    # 22 Dec (round 2, review D4 'red panels look like rusty old paint'): a well-kept peak-era city livery. No rain
    # tracks on the red (they read as rust runs), a few chips only along the rub strip, light dust in corners
    paint_wear(paint, chips_z=(zs + 0.05, zs + 0.2), chip_col=(0.3, 0.3, 0.29), rub=0.08, rub_col=(0.2, 0.2, 0.21), recess=0.25, dust=dust_, mottle=0.04, rough_var=0.12)   # rain run from the window sills, chips by the rub strip
    paint_wear(silver, streaks_z=(zw1 + 0.25, zw0 + 0.1), rub=0.2, rub_col=(0.26, 0.26, 0.27), recess=0.4, dust=dust_, mottle=0.1, rough_var=0.3)   # rain run down the pillars from the cant rail
    paint_wear(roofp, recess=0.6, dust=dust_, mottle=0.2, rough_var=0.4, seams=[(0, 1.2, 0.0, zr - 0.06, zr + 1.0, 0.005)])   # roof panel joints, dust lying on the roof
    paint_wear(carr, rub=0.2, rub_col=(0.3, 0.3, 0.3), recess=0.4, dust=(0.06, 0.055, 0.05), mottle=0.04, rough_var=0.12)   # 22 Dec: mottle 0.15 read as pale blotches on the rain cover (c_top)   # carriage: worn to bare steel on edges, grease in the corners
  _true_steel(False)


# --------------------------------------------------------------------------------------------------------- glass bridge
def glassbridge():
  """pedestrian bridge span (original design): two painted steel box girders under the deck edges, cross beams every
  2 m, laminated glass floor panels on rubber pads, glass balustrades in stainless shoes, stainless handrail with a
  light line under it, cast-stone landings at both ends. Span and girder depth come from the spec and are checked by
  fit_hw.py (deflection under the crowd load <= span/360, real steel)."""
  Wd = F.get('deck_w', W_); span = F['span_m']; W2 = Wd / 2; hg = F.get('girder_h', 0.9); bg = F.get('girder_b', 0.35); land = F.get('landing_m', 2.0); zd = F.get('deck_z', 1.6)
  steel = _mat('hw_bronze_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.06, 0.045, 0.03))), contrast=0.2, rough=0.4, smooth=True)
  stainless = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.55, 0.55, 0.56), contrast=0.1, rough=0.25, smooth=True)
  stone = _mat('hw_caststone', None, 'smooth_concrete_floor', 1.0, target=(0.3, 0.25, 0.19), contrast=0.9, rough=0.7)   # warm sandstone-tone cast stone (grey read sat 0.03 < real 0.05, hw9a)
  grip = _mat('hw_landing', None, 'anti_slip_concrete', 1.0, target=(0.26, 0.21, 0.16), contrast=0.9, rough=0.8)
  rubber = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat(); glf = glass_mat('hw_glass_floor', (0.8, 0.9, 0.88), 0.06)   # floor glass: fritted anti-slip top, a little hazier
  x0, x1 = -span / 2, span / 2
  ps_ = F.get('paint_scan')
  if ps_:   # 19 Dec: the bridge is judged by its materials: painted steel keeps a real tiled scan (sharp in a close-up), repainted to the spec paint
    steel = _mat('hw_paint_scan', None, ps_['tex'], ps_.get('scale', 1.0), target=tuple(F.get('paint', (0.06, 0.045, 0.03))), contrast=ps_.get('contrast', 0.6), rough=0.4)
    mo_ = bpy.data.materials.get(steel) if isinstance(steel, str) else steel; mo_['tw_keep'] = 1; _keep_recolour(mo_, tuple(F.get('paint', (0.06, 0.045, 0.03))), ps_.get('detail', 1.0))
  if F.get('suspension'): return _glass_suspension(span, Wd, zd, land, steel, stainless, stone, grip, rubber, lens, gl, glf)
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
    panel(V3((x, 0, zgt - 0.165 + cam)), (0.16, Wd - 2 * bg + 0.02, 0.3), steel, bevel=0.06)   # top 5 mm under the landing top (flush = coplanar, renders black)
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


def _glass_suspension(span, Wd, zd, land, steel, stainless, stone, grip, rubber, lens, gl, glf):
  """19 Dec: the real cousin of a long glass footbridge is a GLASS SUSPENSION BRIDGE (Zhangjiajie, Shanchuan,
  Nizhuhe), not a short box-girder beam: two portal towers, two main cables hanging in a parabola, vertical hangers
  every few metres to outriggers on the cross beams, a shallow steel deck frame with laminated glass floor panels,
  glass balustrades. The cables run back over the towers to gravity anchor blocks in the landings. physics.py checks
  cable and hanger stress, tower legs, the anchor blocks against sliding, the deck bay between hangers and the
  first vertical frequency. Everything is read from the spec fit block (sag_m, hanger_m, cable_r, tower_r ...)."""
  W2 = Wd / 2; x0, x1 = -span / 2, span / 2
  f_ = F.get('sag_m', span / 11.0); s_ = F.get('hanger_m', 3.0); rc = F.get('cable_r', 0.06); rt = F.get('tower_r', 0.3)
  yc = W2 + F.get('cable_out_m', 0.3)   # cable plane, just outside the deck edge
  zc0 = zd + F.get('cable_low_m', 1.7)  # cable low point at midspan, above the handrail
  zt = zc0 + f_                         # cable saddle on the tower top
  back = F.get('backstay_m', 7.0); za = F.get('anchor_z', 0.6)
  hg = F.get('edge_h', 0.45); bg = F.get('edge_b', 0.25); zgt = zd - 0.09
  white = steel
  # 19 Dec: real glass suspension bridges read white: wrapped light-grey cables, white posts and rails (pod sheet hw19b)
  cablem = _mat('hw_cable', None, 'metal_plate_02', 3.0, target=tuple(F.get('cable_paint', (0.5, 0.5, 0.49))), contrast=0.1, rough=0.45, smooth=True)
  cs_ = F.get('cable_scan')
  if cs_:   # wrapped main cables are painted too: same kept, repainted scan as the steel
    cablem = _mat('hw_cable_paint_scan', None, cs_['tex'], cs_.get('scale', 1.0), target=tuple(F.get('cable_paint', (0.5, 0.5, 0.49))), contrast=cs_.get('contrast', 0.6), rough=0.45)
    mo_ = bpy.data.materials.get(cablem) if isinstance(cablem, str) else cablem; mo_['tw_keep'] = 1; _keep_recolour(mo_, tuple(F.get('cable_paint', (0.5, 0.5, 0.49))), cs_.get('detail', 1.0))
  # landings: one stone block per end from the tower base back past the anchor, top 5 mm under the deck top
  for sx in (-1, 1):
    xa, xb_ = sx * (span / 2 - 0.6), sx * (span / 2 + land)
    xc = (xa + xb_) / 2; Ll = abs(xb_ - xa)
    panel(V3((xc, 0, zd / 2 - 0.05)), (Ll, Wd + 2 * (yc - W2) + 2 * rt + 1.2, zd - 0.1), stone, bevel=0.03)
    panel(V3((xc, 0, zd - 0.05)), (Ll - 0.2, Wd + 0.4, 0.1), grip, bevel=0.05)
    USE.append(('step', sx * (span / 2 + 1.5), 0.0, zd))
    # gravity anchor block for each backstay, rising out of the landing
    for sy in (-1, 1):
      ax = sx * (span / 2 + back)
      ab = F.get('anchor_m', [2.4, 1.6, 1.4])
      panel(V3((ax + sx * 0.4, sy * yc, zd + ab[2] / 2 - 0.12)), (ab[0], ab[1], ab[2]), stone, bevel=0.04)
  # portal towers: two tube legs either side of the deck, a cross head at the top and a strut under the saddles
  for sx in (-1, 1):
    xt = sx * span / 2
    for sy in (-1, 1):
      steel_tube(V3((xt, sy * yc, zd - 0.2)), V3((xt, sy * yc, zt + 0.5)), rt, white, sides=40)   # 40 sides: 20 showed facets in a material close-up
      panel(V3((xt, sy * yc, zd - 0.04)), (rt * 3.2, rt * 3.2, 0.12), stainless, bevel=0.1)   # base plate bolted down on the landing, 2 cm proud
      panel(V3((xt, sy * yc, zt + 0.18)), (rt * 2.6, rt * 1.6, 0.36), stainless, bevel=0.15)   # cable saddle
    panel(V3((xt, 0, zt + 0.75)), (rt * 1.6, 2 * yc + 2 * rt, 0.5), white, bevel=0.1)   # cross head
    panel(V3((xt, 0, zt - 1.6)), (rt * 1.2, 2 * yc - 2 * rt + 0.02, 0.36), white, bevel=0.1)   # lower strut, clear of the walkway (zt - 1.6 well above head height)
  # main cables (parabola) + backstays, as one polyline each side; hangers every s_ to the cross-beam outriggers
  nb = max(2, int(round(span / s_))); s_ = span / nb
  def zc(x): return zc0 + 4 * f_ * (x / span) ** 2
  for sy in (-1, 1):
    pts = [V3((-(span / 2 + back), sy * yc, zd + 1.0))]
    pts += [V3((x0 + span * i / 40, sy * yc, zc(x0 + span * i / 40))) for i in range(41)]
    pts += [V3((span / 2 + back, sy * yc, zd + 1.0))]
    tube(pts, rc, cablem, taper=0.0, seg=16, wide=1.0, tall=1.0)
    for i in range(1, nb):
      x = x0 + s_ * i
      steel_tube(V3((x, sy * yc, zgt - 0.12)), V3((x, sy * yc, zc(x) - rc * 0.5)), F.get('hanger_r', 0.018), stainless, sides=8)
      panel(V3((x, sy * yc, zc(x) - rc - 0.04)), (0.09, 0.09, 0.1), stainless, bevel=0.2)   # cable clamp
  if F.get('wind_cables'):   # wind cables: one each side under the deck, bowed out in plan (widest at the landings),
    # tied to every second cross beam; they hold the deck against sway (the lateral mode)
    wo = F.get('wind_out_m', 3.0); zw = zgt - 0.75
    def yw(x): return yc + 0.25 + wo * (2 * x / span) ** 2
    for sy in (-1, 1):
      pts = [V3((x0 + span * i / 40, sy * yw(x0 + span * i / 40), zw)) for i in range(41)]
      pts = [V3((x0 - 0.9, sy * yw(x0), zw))] + pts + [V3((x1 + 0.9, sy * yw(x1), zw))]
      tube(pts, F.get('wind_r', 0.03), cablem, taper=0.0, seg=8, wide=1.0, tall=1.0)
      for i in range(2, nb - 1, 2):
        x = x0 + s_ * i
        steel_tube(V3((x, sy * (yc + 0.08), zgt - 0.2)), V3((x, sy * (yw(x) - 0.02), zw)), 0.012, stainless, sides=6)
      for sx in (-1, 1):   # anchor block on the landing for each wind cable end
        panel(V3((sx * (span / 2 + 0.2), sy * yw(sx * span / 2), zd / 2 - 0.05)), (2.2, 1.2, zd - 0.1), stone, bevel=0.03)
  # deck frame: two white edge girders, cross beams at every hanger with outriggers to the cable planes
  tg = F.get('edge_t', 0.02)
  for sy in (-1, 1):   # edge girders: rolled channels, web on the outer face, flanges pointing in (open side hidden under the deck)
    yo = sy * W2; yi = sy * (W2 - bg); yw = sy * (W2 - tg); zb = zgt - hg
    prof = [(yo, zb), (yi, zb), (yi, zb + tg), (yw, zb + tg), (yw, zgt - tg), (yi, zgt - tg), (yi, zgt), (yo, zgt)]
    _loft([[(x, y_, z_) for y_, z_ in prof] for x in (x0 - 0.5, x1 + 0.5)], white, 'edge_girder')
  for i in range(nb + 1):
    x = x0 + s_ * i
    panel(V3((x, 0, zgt - 0.2)), (0.18, 2 * yc + 0.2, 0.26), white, bevel=0.06)   # cross beam out to the hanger anchors
  for i in range(nb):   # glass floor panels per bay, on rubber pads, 8 mm joints
    xa = x0 + s_ * i + 0.004; xb_ = x0 + s_ * (i + 1) - 0.004
    panel(V3(((xa + xb_) / 2, 0, zgt + 0.01)), (xb_ - xa, Wd - 0.1, 0.02), rubber, bevel=0.2)
    sheet_grid([[(xa, -W2 + 0.06, zd - 0.04), (xa, W2 - 0.06, zd - 0.04)], [(xb_, -W2 + 0.06, zd - 0.04), (xb_, W2 - 0.06, zd - 0.04)]], glf, 0.066, 'floor_glass')
  for sy in (-1, 1):   # balustrade: glass in a stainless shoe, handrail, light line
    ys = sy * (W2 - 0.05)
    secs = [[(x, ys - 0.04, zd - 0.06), (x, ys + 0.04, zd - 0.06), (x, ys + 0.04, zd + 0.1), (x, ys - 0.04, zd + 0.1)] for x in (x0 - 0.5, x1 + 0.5)]
    _loft(secs, stainless, 'shoe')
    npn = int(span / 1.5)
    for i in range(npn):
      xa = x0 + span * i / npn + 0.006; xb_ = x0 + span * (i + 1) / npn - 0.006
      sheet_grid([[(xa, ys, zd + 0.08), (xa, ys, zd + 1.06)], [(xb_, ys, zd + 0.08), (xb_, ys, zd + 1.06)]], gl, 0.024, 'baluster_glass')
    bar(V3((x0 - 0.5, ys, zd + 1.1)), V3((x1 + 0.5, ys, zd + 1.1)), F.get('rail_r', 0.028), white if F.get('posts') else stainless, sides=20)
    if F.get('posts'):   # white steel posts at every panel joint, outboard of the glass (the glass clamps to them)
      for i in range(npn + 1):
        xp_ = x0 + span * i / npn
        panel(V3((xp_, ys + sy * 0.045, zd + 0.57)), (0.06, 0.03, 1.02), white, bevel=0.2)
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
  # the folds: a dart's sheet is mostly folded under its nose (the two corner folds and the wing folds stack there),
  # which is what puts its balance ahead of the wing. They are DRAWN as stacked triangular layers under each wing root
  # until the drawn paper is the whole A4 sheet, so physics.py weighs the paper where it is (12 Dec review: the
  # balance used to assume the hidden paper sat at the nose, so it could not fail)
  bpy.context.view_layer.update()
  drawn = sum(sum(pg.area for pg in o.data.polygons) for o in parts if o.type == 'MESH') / 2
  a_ = 0.62 * Lp; w_ = 0.345 * 0.6 * a_ * 0.85; per_ = a_ * w_ / 2   # triangle under the wing: nose, root at a_, apex at 0.6 a_
  n_ = max(0, int(round((0.210 * 0.297 * s * s - drawn) / (2 * per_))))
  for sy in (-1, 1):
    for k in range(n_):
      z_ = kh - 0.0015 * s - k * 1.3 * t; y0_ = sy * 0.003 * s
      pts = [V3((Lp / 2 - 0.004 * s - k * 0.002 * s, y0_, z_)), V3((Lp / 2 - a_, y0_, z_)), V3((Lp / 2 - 0.6 * a_, y0_ + sy * w_ * (1 - 0.04 * k), z_))]
      bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs if sy > 0 else vs[::-1])
      me = bpy.data.meshes.new('fold'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('fold', me); bpy.context.collection.objects.link(o)
      md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = t; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
      me.uv_layers.new(); log_uv(o); finish(o, paper)
  USE.append(('hold', 0.02 * s, 0.0, kh * 0.5)); USE.append(('throw', 0.02 * s, 0.0, kh * 0.5))
  feat('keel_grip', 'control', V3((0.02 * s, 0, kh * 0.5)), does='pinch the keel, throw level and it glides')
  if F.get('wear_paint', False):   # 15 Dec: a sheet that has been folded and thrown a few times: faint fibre mottle, the
    # sheen uneven where fingers pressed the folds, edges a shade greyer from handling, grime only in the fold creases.
    # Kept light on purpose: the clean glider already passes; this only breaks the CG evenness
    pc_ = tuple(F.get('paper', (0.36, 0.42, 0.48))); hand_ = tuple(0.82 * c_ for c_ in pc_)
    paint_wear(paper, rub=0.25, rub_col=hand_, recess=0.25, dust=tuple(0.7 * c_ for c_ in pc_), mottle=0.06, rough_var=0.12)
  # at rest a dart lies on its tail crease, tipped over onto one wing tip, nose crease down: three contacts (left
  # on the crease alone it touches the table at a point and rolls over)
  bpy.context.view_layer.update(); W_ = lambda: [o.matrix_world @ v.co for o in parts for v in o.data.vertices]
  P_ = W_(); tail = min(P_, key=lambda q: q.z); piv = V3((tail.x, 0, tail.z))
  th = min(math.atan2(q.z - piv.z, q.y) for q in P_ if q.y > 0.02 * s)   # smallest roll that lands a +y point
  Mr = Matrix.Translation(piv) @ Matrix.Rotation(-th, 4, 'X') @ Matrix.Translation(-piv)
  for o in parts: o.matrix_world = Mr @ o.matrix_world
  feat_xf(Mr); bpy.context.view_layer.update(); P_ = W_()
  ph = min(math.atan2(q.z - piv.z, q.x - piv.x) for q in P_ if q.x - piv.x > 0.3 * Lp)   # then nose down about the trailing contacts
  Mq = Matrix.Translation(piv) @ Matrix.Rotation(ph, 4, 'Y') @ Matrix.Translation(-piv)
  for o in parts: o.matrix_world = Mq @ o.matrix_world
  feat_xf(Mq)


# ------------------------------------------------------------------------------------------------------------ lift hull
def lifthull():
  """the sky-tram's lift hull (original design): an elongated ellipsoid of lift-mineral vacuum cells (pale ceramic skin
  panels) on ring frames and longitudinal girders, four tail fins, four ducted trim fans on pylons, a keel hardpoint with
  the cabin coupling, nav lights. Parked it rests on two landing legs. Lift = ISA air density x hull volume (physics.py)."""
  HL, HW, HH = F['hull_m']; a, b, c = HL / 2, HW / 2, HH / 2; zc = F.get('ground_clear', 2.4) + c
  skin = _mat('hw_cellskin', None, 'smooth_concrete_floor', 0.05, target=tuple(F.get('skin', (0.26, 0.25, 0.235))), contrast=0.12, rough=0.5, smooth=True)   # cell skin: a smooth sealed ceramic, faint mottling only (panel scans banded at hull scale)
  frame = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  dark = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  paint = _mat('hw_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.012, 0.028, 0.055))), contrast=0.15, rough=0.3, smooth=True)
  lensr = _mat('hw_lens_red', None, 'metal_plate_02', 3.0, target=(0.35, 0.01, 0.01), contrast=0.05, rough=0.15, smooth=True)
  lensg = _mat('hw_lens_green', None, 'metal_plate_02', 3.0, target=(0.01, 0.3, 0.05), contrast=0.05, rough=0.15, smooth=True)
  def rad(x):   # hull section radius scale along x: blunt nose, long tail (real hulls are not symmetric)
    t = x / a; return math.sqrt(max(0.0, 1 - t * t)) * (1 - 0.12 * max(0.0, -t) ** 2)
  def pt(x, ang, lift=0.0):
    r_ = rad(x); return V3((x, (b * r_ + lift) * math.cos(ang), zc + (c * r_ + lift) * math.sin(ang)))
  NX, NA = 64, 48; secs = []
  for i in range(1, NX):
    x = -a + 2 * a * (1 - math.cos(math.pi * i / NX)) / 2; secs.append([pt(x, 2 * math.pi * k / NA) for k in range(NA)])
  hull = _loft(secs, skin, 'hull')
  # one continuous wrap UV (u along the hull in metres, v round it): per-face box projection on a 56 m envelope packed
  # into hundreds of islands and baked as pale bands
  uvl = hull.data.uv_layers['src']
  for poly in hull.data.polygons:
    us = []
    for li in poly.loop_indices:
      co = hull.data.vertices[hull.data.loops[li].vertex_index].co; ang = math.atan2((co.z - zc) / c, co.y / b); us.append([co.x, ang])
    a0 = us[0][1]
    for q in us:
      while q[1] - a0 > math.pi: q[1] -= 2 * math.pi
      while q[1] - a0 < -math.pi: q[1] += 2 * math.pi
    for li, q in zip(poly.loop_indices, us): uvl.data[li].uv = (q[0] * 0.5, q[1] * (b + c) / 2 * 0.5)
  # frames are inside the cells (real rigid hulls); outside only the cell seams show: thin sealed joints along the hull
  for k in range(16):
    ang = 2 * math.pi * (k + 0.5) / 16; pts = [pt(-a * 0.97 + 1.94 * a * q / 48, ang, 0.01) for q in range(49)]
    tube(pts, 0.025, frame, taper=0.0, seg=6, wide=1.0, tall=1.0)
  for k, ang in enumerate((0, math.pi / 2, math.pi, 3 * math.pi / 2)):   # tail fins: thick aerofoil plates
    x0, x1 = -a * 0.95, -a * 0.55; r0, r1 = rad(x0), rad(x1); span = 0.22 * HW
    d_ = V3((0, math.cos(ang), math.sin(ang)))
    root0 = V3((x0, 0, zc)) + d_ * (b * r0 * 0.9); root1 = V3((x1, 0, zc)) + d_ * (b * r1 * 0.9)
    tip0 = root0 + d_ * span; tip1 = V3((x1 - 2.5, 0, zc)) + d_ * (b * r1 + span * 0.85)
    bm = bmesh.new(); th = 0.15; n_ = V3((0, -math.sin(ang), math.cos(ang))) * th
    vs = [bm.verts.new(p + n_) for p in (root0, root1, tip1, tip0)] + [bm.verts.new(p - n_) for p in (root0, root1, tip1, tip0)]
    for f_ in ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)): bm.faces.new([vs[q] for q in f_])
    bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('fin'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('fin', me); bpy.context.collection.objects.link(o); me.uv_layers.new(); log_uv(o); finish(o, skin)
  for sx in (1, -1):   # ducted trim fans on pylons, both sides, fore and aft
    for sy in (1, -1):
      x = sx * a * 0.42; r_ = rad(x); ang = sy * math.radians(-20); base = pt(x, math.pi / 2 - sy * math.radians(110), 0)
      c_ = V3((x, sy * (b * r_ + 2.2), zc - c * r_ * 0.35))
      bar(base, c_ - V3((0, sy * 1.2, 0)), 0.18, frame, sides=12)
      ring(c_, 1.25, 0.16, paint, seg=48, rseg=10, axis='x')
      bar(c_ - V3((0.5, 0, 0)), c_ + V3((0.3, 0, 0)), 0.22, dark, sides=16)
      for q in range(5):
        aa = 2 * math.pi * q / 5; bar(c_ + V3((0.05, math.cos(aa) * 0.2, math.sin(aa) * 0.2)), c_ + V3((-0.05, math.cos(aa) * 1.08, math.sin(aa) * 1.08)), 0.07, dark, sides=6)   # blades
      feat('trim_fan_%s_%s' % ('fwd' if sx > 0 else 'aft', 'port' if sy > 0 else 'starboard'), 'control', c_ + V3((0.32, 0, 0)), does='ducted trim fan: holds position against wind, steers, pitch trim')
  # keel: hardpoint fairing, coupling, winch cable stub; landing legs with pads
  kz = zc - c
  panel(V3((0, 0, kz + 0.25)), (6.0, 1.4, 0.7), paint, bevel=0.3)
  hex_prism(V3((0, 0, kz - 0.25)), 0.35, 0.4, frame)
  feat('cabin_coupling', 'control', V3((0, 0, kz - 0.45)), does='takes the sky-tram cabin; releases at the dock on line-control command')
  for sx in (1, -1):
    top_ = V3((sx * a * 0.3, 0, zc - c * rad(sx * a * 0.3) + 0.2))
    for sy in (1, -1): bar(top_, V3((sx * a * 0.3 + sx * 0.8, sy * 1.6, 0.25)), 0.09, frame, sides=10)
    for sy in (1, -1): panel(V3((sx * a * 0.3 + sx * 0.8, sy * 1.6, 0.12)), (0.7, 0.7, 0.24), dark, bevel=0.3)
  for sy, m_ in ((1, lensr), (-1, lensg)):   # nav lights: red port, green starboard (sailing convention)
    p_ = pt(a * 0.1, sy * 0.0 + (0 if sy > 0 else math.pi), 0.08); panel(p_, (0.3, 0.12, 0.2), m_, bevel=0.4)
    feat('nav_light_%s' % ('port' if sy > 0 else 'starboard'), 'light', p_, dir=V3((0, sy, 0)), colour=[1, 0, 0] if sy > 0 else [0, 1, 0], lumens=600, source='led', tags=['light'])
  if F.get('wear_paint', False):   # 15 Dec: a hull that lives outdoors at Highward: rain runs down the flanks from the
    # equator in long tracks (streak_scale 4: metres long, a hand wide), soot and dust lie in the cell seams and round the
    # fins' roots, the sealed ceramic varies panel to panel (mottle) and in sheen; the keel paint is chipped round the
    # hardpoint and pads where ground crews work
    paint_wear(skin, streaks_z=(zc + c * 0.25, zc - c * 0.95), streak_scale=4.0, recess=0.5, dust=(0.16, 0.15, 0.14), mottle=0.18, rough_var=0.3)
    paint_wear(paint, chips_z=(kz - 0.6, kz + 1.4), chip_col=(0.3, 0.3, 0.29), rub=0.35, rub_col=(0.22, 0.22, 0.22), recess=0.5, dust=(0.2, 0.18, 0.15), mottle=0.12, rough_var=0.3)
  USE.append(('couple', 0.0, 0.0, kz - 0.45)); USE.append(('inspect', 0.0, b + 1.0, 0.0))


# ------------------------------------------------------------------------------------------------------------- sky-skiff
def skyskiff():
  """Highward sky-skiff (original design): a two-seat open tandem hull like a small boat, four ducted electric fans on
  outrigger beams, low windscreen of real glass, landing skids. Lift is plain fan thrust (no lift mineral): hover power and
  endurance from momentum theory at Highward's altitude are checked in physics.py."""
  Ls, Ws, Hs = F['hull_m']; zs = F.get('skid_h', 0.32); R = F.get('duct_r', 0.75)
  paint = _mat('hw_paint_skiff', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.56, 0.56, 0.54))), contrast=0.15, rough=0.35, smooth=True)   # white composite like real eVTOLs (dark red read luma 0.05 vs real 0.15, hw9c)
  ductp = _mat('hw_paint_duct', None, 'blue_metal_plate', 1.5, target=tuple(F.get('duct', (0.3, 0.035, 0.022))), contrast=0.15, rough=0.35, smooth=True)
  carbon = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  steel = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  seat = _mat('hw_seat_leather', None, 'brown_leather', 3.0, target=(0.07, 0.045, 0.03), contrast=0.7, rough=0.55)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat('hw_glass_tinted', (0.56, 0.575, 0.58), 0.02)   # near-neutral smoke: the old cyan tint read green on the field shot
  xb, xn = -Ls / 2, Ls / 2; zk = zs + 0.08
  def hw_(x):   # plan: square-ish transom aft, full beam amidships, fine bow forward
    t = (x - xb) / Ls
    if t <= 0.45: w_ = Ws / 2 * (0.78 + 0.22 * math.sin(math.pi / 2 * t / 0.45))
    else: w_ = Ws / 2 * max(0.03, 1 - ((t - 0.45) / 0.55) ** 2) ** 0.55
    if HULL_ and x - xb < 0.55: w_ *= 0.7 + 0.3 * math.sin(math.pi / 2 * (x - xb) / 0.55)   # 16 Dec: the stern draws in to a narrower transom (a full-width slab end read as a box)
    return w_
  def zt_(x): t = (x - xb) / Ls; return zk + Hs * (0.92 - 0.25 * max(0.0, t - 0.75) / 0.25)
  HULL_ = _hf('HW_SKIFF_HULL'); GAPS_ = _hf('HW_SKIFF_GAPS'); _true_steel(_hf('HW_SKIFF_TRUE'))
  def sec2(x):
    """16 Dec (HW_SKIFF_HULL): a built boat section, not a U-tube: crowned deck, rounded gunwale, flared topsides, a
    crisp chine and a vee bottom whose deadrise runs 10 deg at the transom to 24 deg at the bow, round keel. Returns the
    port half as (y, z, s) from the deck centre to the keel, s = 0 at the gunwale, 0.5 at the keel (old a / pi)"""
    hw = hw_(x); top = zt_(x); t = (x - xb) / Ls; ed = top - 0.025; dead = math.radians(10 + 14 * t * t)
    hc = 0.9 * hw; zch = min(zk + hc * math.tan(dead), zk + 0.45 * (ed - zk))
    def fil(a, p, b, r, n):   # n points on the arc that rounds corner p between a and b
      u = (p - a).normalized(); v = (b - p).normalized(); th = math.acos(max(-1.0, min(1.0, -u.dot(v))))
      r = min(r, 0.45 * min((p - a).length, (b - p).length) * math.tan(th / 2)); d_ = r / max(1e-6, math.tan(th / 2))
      t1, t2 = p - u * d_, p + v * d_; cc = t1 + V3((-u.y, u.x)) * r * (1 if u.x * v.y - u.y * v.x > 0 else -1)
      a1, a2 = math.atan2(t1.y - cc.y, t1.x - cc.x), math.atan2(t2.y - cc.y, t2.x - cc.x)
      while a2 - a1 > math.pi: a2 -= 2 * math.pi
      while a1 - a2 > math.pi: a2 += 2 * math.pi
      return [cc + V3((math.cos(a1 + (a2 - a1) * q / (n - 1)), math.sin(a1 + (a2 - a1) * q / (n - 1)))) * r for q in range(n)]
    D, G, C, K = V3((0, top)), V3((-hw, ed)), V3((-hc, zch)), V3((0, zk))
    gf = fil(D, G, C, min(0.06, hw * 0.3), 6); cf = fil(G, C, K, min(0.03, hw * 0.1), 4); kf = fil(C, K, V3((hc, zch)), min(0.05, hw * 0.2), 5)
    deck = [D + (gf[0] - D) * q / 6 for q in range(6)]   # a straight-crowned deck, 25 mm down to the gunwale
    g_ = min(0.2, 0.004 / max(1e-3, (cf[0] - gf[-1]).length))   # longitudinal joint: 8 mm band at a quarter of the topsides
    side = [gf[-1] + (cf[0] - gf[-1]) * f_ for f_ in (0.12, 0.25 - g_, 0.25 - g_ / 3, 0.25 + g_ / 3, 0.25 + g_, 0.45, 0.65, 0.85)]
    bot = [cf[-1] + (kf[0] - cf[-1]) * q / 5 for q in range(1, 5)]
    pts = deck + gf + side + cf + bot + kf[:3]; pts[-1] = V3((0, pts[-1].y))
    i0 = len(deck) + 3; L = [0.0]
    for q in range(i0 + 1, len(pts)): L.append(L[-1] + (pts[q] - pts[q - 1]).length)
    return [(p.x, p.y, (0.5 * (L[q - i0] / max(L[-1], 1e-6)) if q >= i0 else -1)) for q, p in enumerate(pts)]
  def nrm2(h, q):   # outward normal of the port half at point q (y, z)
    a_, b_ = h[max(0, q - 1)], h[min(len(h) - 1, q + 1)]; t_ = V3((b_[0] - a_[0], b_[1] - a_[1])).normalized(); return V3((t_.y, -t_.x))
  def ring2(x, inset=0.0, lgap=None):
    h = sec2(x); pts = []
    for q, (y, z, s_) in enumerate(h):
      n_ = nrm2(h, q); d_ = inset + (0.004 if lgap and lgap[0] <= q <= lgap[1] else 0.0); pts.append((y - n_.x * d_, z - n_.y * d_))
    full = pts[:-1] + [(-y, z) for y, z in pts[::-1][:-1]]   # port from the deck centre to the keel, then starboard back up
    return [(x, y, z) for y, z in full]
  secs = []
  if HULL_:
    xs_ = [xb + 0.02 + (Ls - 0.04) * (1 - math.cos(math.pi * i / 47)) / 2 for i in range(48)]; ins_ = {}
    if GAPS_:   # 16 Dec (HW_SKIFF_GAPS): the two hull joints are real grooves 5 mm wide, 4 mm deep, not strings stuck on
      for xj_ in (-1.55, 1.45):
        xs_ = [x_ for x_ in xs_ if abs(x_ - xj_) > 0.03] + [xj_ - 0.006, xj_ + 0.006, xj_ - 0.0025, xj_ + 0.0025]
        ins_[round(xj_ - 0.0025, 4)] = ins_[round(xj_ + 0.0025, 4)] = 0.004
    lg_ = (6 + 6 + 2, 6 + 6 + 3) if GAPS_ else None   # longitudinal joint: one band of the topsides, set in
    rl_ = {}; x0_, rf_ = xb + 0.02, 0.08   # 16 Dec: an 8 cm radius rolled all round the transom edge (a sawn-off end read as a slab)
    xs_ = [x_ for x_ in xs_ if x_ >= x0_ + rf_]
    for k_ in range(7):
      th_ = math.radians(80 * (1 - k_ / 6)); x_ = round(x0_ + rf_ * (1 - math.sin(th_)), 4); xs_.append(x_); rl_[x_] = rf_ * (1 - math.cos(th_))
    for x_ in sorted(xs_):
      r_ = ring2(x_, ins_.get(round(x_, 4), 0.0), lg_); d_ = rl_.get(round(x_, 4), 0.0)
      if d_ > 0:   # drawn in towards the section's middle (a normal offset this deep would fold the 3 cm chine round)
        y0_ = max(abs(p_[1]) for p_ in r_); zlo_ = min(p_[2] for p_ in r_); zhi_ = max(p_[2] for p_ in r_); zm_ = (zlo_ + zhi_) / 2
        r_ = [(p_[0], p_[1] * (1 - d_ / y0_), zm_ + (p_[2] - zm_) * (1 - 2 * d_ / (zhi_ - zlo_))) for p_ in r_]
      secs.append(r_)
  else:
    for i in range(40):
      x = xb + 0.02 + (Ls - 0.04) * i / 39; hw = hw_(x); top = zt_(x); ring_ = []
      for k in range(24):
        a = math.pi * k / 23   # U section: keel round the bottom up to the sheer on both sides
        ring_.append((x, -hw * math.cos(a), top - (top - zk) * math.sin(a) ** 0.55))
      secs.append(ring_)
  hull = _loft(secs, paint, 'skiff_hull')
  if HULL_:
    for p_ in hull.data.polygons: p_.use_smooth = True
  def hp_(x, a, off):   # point on the hull skin at station x, section angle a (0 = port sheer, pi/2 = keel), off proud of it
    if HULL_:   # on the built section: s = a / pi along the skin from the port gunwale (0) to the keel (0.5)
      s_ = a / math.pi; sg = -1 if s_ <= 0.5 else 1; s_ = s_ if s_ <= 0.5 else 1 - s_; h = sec2(x); q = next((q for q in range(len(h)) if h[q][2] >= s_), len(h) - 1)
      q0 = max(q - 1, next(i for i in range(len(h)) if h[i][2] >= 0)); w_ = 0.0 if h[q][2] <= h[q0][2] else (s_ - h[q0][2]) / (h[q][2] - h[q0][2])
      y = h[q0][0] + (h[q][0] - h[q0][0]) * w_; z = h[q0][1] + (h[q][1] - h[q0][1]) * w_; n_ = nrm2(h, q)
      return V3((x, -sg * y, z)) + V3((0, -sg * n_.x, n_.y)) * off
    hw = hw_(x); top = zt_(x); y = -hw * math.cos(a); z = top - (top - zk) * math.sin(a) ** 0.55
    n_ = V3((0, y, (z - (top + zk) / 2) * 0.4)).normalized(); return V3((x, y, z)) + n_ * off
  # open cockpit: cut a tub into the deck
  bpy.ops.mesh.primitive_cube_add(size=1, location=(-0.1, 0, zt_(0) - 0.25)); cu = bpy.context.object; cu.scale = (2.6, Ws * 0.62, 0.9)
  md = cu.modifiers.new('bv', 'BEVEL'); md.width = 0.25; md.segments = 4; bpy.context.view_layer.objects.active = cu; bpy.ops.object.transform_apply(scale=True); bpy.ops.object.modifier_apply(modifier='bv'); _cut(hull, cu)
  zf = zk + 0.12; panel(V3((-0.1, 0, zf)), (2.5, Ws * 0.55, 0.04), carbon, bevel=0.2)
  if _hf('HW_SKIFF_COCKPIT'):   # 16 Dec: a padded coaming round the cockpit opening (the cut edge was a bare knife edge)
    xc0, xc1, yc_, rc_ = -1.4, 1.2, Ws * 0.31, 0.25; cp_ = []
    for cx_, cy_, a0_ in ((xc1 - rc_, yc_ - rc_, 0.0), (xc0 + rc_, yc_ - rc_, 0.5), (xc0 + rc_, -yc_ + rc_, 1.0), (xc1 - rc_, -yc_ + rc_, 1.5)):
      for q_ in range(6):
        a_ = math.pi * (a0_ + 0.5 * q_ / 5); x_ = cx_ + rc_ * math.cos(a_); y_ = cy_ + rc_ * math.sin(a_)
        cp_.append(V3((x_, y_, zt_(x_) - 0.025 * abs(y_) / max(hw_(x_), 1e-3) + 0.012)))
    tube(cp_ + [cp_[0]], 0.022, seat, taper=0.0, seg=10, wide=1.0, tall=0.8)
  def bucket(x_):   # 16 Dec (HW_SKIFF_COCKPIT): a moulded bucket seat with side bolsters and a headrest on a carbon shell
    pan = [[(x_ - 0.25 + 0.46 * i / 5, -0.23 + 0.46 * j / 6, zf + 0.245 + 0.06 * abs(-1 + 2 * j / 6) ** 4 + 0.015 * (i / 5)) for j in range(7)] for i in range(6)]
    sheet_grid(pan, seat, 0.05, 'seat_pan')
    bk = []
    for i in range(8):
      h_ = i / 7; z_ = zf + 0.27 + 0.62 * h_; w_ = 0.23 * (1 - 0.35 * max(0.0, h_ - 0.75) / 0.25)
      bk.append([(x_ - 0.27 - 0.2 * 0.62 * h_ + 0.07 * abs(-1 + 2 * j / 6) ** 3, -w_ + 2 * w_ * j / 6, z_) for j in range(7)])
    sheet_grid(bk, seat, 0.06, 'seat_back')
    sheet_grid([[(p_[0] - 0.04, p_[1] * 1.04, p_[2]) for p_ in r_] for r_ in bk[:-1]], carbon, 0.008, 'seat_shell')
  for nm_, x_ in (('pilot', 0.55), ('passenger', -0.55)):   # tandem seats, belts, the pilot's side stick
    if _hf('HW_SKIFF_COCKPIT'): bucket(x_)
    else: panel(V3((x_, 0, zf + 0.22)), (0.5, 0.46, 0.1), seat, bevel=0.3); panel(V3((x_ - 0.3, 0, zf + 0.55)), (0.1, 0.46, 0.6), seat, pitch=-0.2, bevel=0.3)
    USE.append(('sit' if nm_ == 'pilot' else 'sit_aft', x_, 0.0, zf + 0.3))
    for sy in (-1, 1): bar(V3((x_ - 0.3, sy * 0.2, zf + 0.8)), V3((x_ + 0.05, -sy * 0.12, zf + 0.3)), 0.012, carbon, sides=4)
    feat('seat_belt_%s' % nm_, 'control', V3((x_ - 0.1, 0, zf + 0.5)), reach_from='sit' if nm_ == 'pilot' else 'sit_aft', tags=['seat_belt'], does='four-point harness')
  st = V3((0.95, 0.22, zf + 0.45)); bar(V3((0.95, 0.22, zf + 0.15)), st, 0.018, carbon, sides=8)
  feat('stick', 'control', st, reach_from='sit', tags=['stick'], does='side stick: climb, descend, turn; let go and it holds its place')
  dp = V3((1.25, 0, zt_(1.25) - 0.05)); panel(dp, (0.12, 0.6, 0.2), carbon, pitch=0.5, bevel=0.3)
  if _hf('HW_SKIFF_COCKPIT'):   # the display's own glass in a bezel, and a glare hood over it
    panel(dp + V3((-0.062, 0, 0.0)), (0.004, 0.5, 0.15), 'hw_lens', pitch=0.5, bevel=0.2)
    sheet_grid([[(1.06 + 0.26 * i / 4, -0.33 + 0.66 * j / 8, zt_(1.25) + 0.08 + 0.05 * (1 - abs(-1 + 2 * j / 8) ** 2) + 0.03 * i / 4) for j in range(9)] for i in range(5)], carbon, 0.008, 'glare_hood')
  feat('flight_display', 'light', dp + V3((-0.07, 0, 0)), dir=V3((-1, 0, 0.3)), colour=[0.9, 0.95, 1.0], lumens=150, source='screen', tags=['screen'], does='height, charge, route home')
  # windscreen: real glass on two struts
  # curved in plan (ends sweep back 0.22 m) and raked 35 deg: a flat upright sheet read as a green board (hw10b review)
  g = [[(1.35 - 0.22 * (-0.5 + 0.1 * i) ** 2 / 0.25 - 0.055 * j, (-0.5 + 0.1 * i) * (1 - 0.06 * j / 6), zt_(1.35) + 0.02 + 0.06 * j) for j in range(7)] for i in range(11)]
  sheet_grid(g, gl, 0.01, 'screen_glass')
  # outrigger beams + four ducted fans (duct ring, hub motor, five blades, stator)
  DUCT_ = _hf('HW_SKIFF_DUCT'); dpr_ = duct_profile(R, chord=0.32, t=0.17); rout_ = max(r_ for r_, z_ in dpr_ if abs(z_ - 0.02) < 0.03)   # outer wall at the beam's height
  if DUCT_: accent = _mat('hw_paint_accent', None, 'blue_metal_plate', 1.5, target=tuple(F.get('accent', (0.05, 0.07, 0.1))), contrast=0.15, rough=0.4, smooth=True)
  for sx in (1, -1):
    xf = sx * Ls * 0.36
    if DUCT_:   # 16 Dec: the beam ran on through the duct wall and under the blades to the far side; it now ends at the
      # duct's outer wall in a clamp collar on a saddle pad, and the motor hangs on its stator vanes as on real ducted fans
      ye_ = Ws / 2 + R + 0.2 - rout_ - 0.005
      bar(V3((xf, -ye_, zt_(xf) - 0.12)), V3((xf, ye_, zt_(xf) - 0.12)), 0.06, carbon, sides=16)
    else: bar(V3((xf, -Ws / 2 - R - 0.25, zt_(xf) - 0.12)), V3((xf, Ws / 2 + R + 0.25, zt_(xf) - 0.12)), 0.06, carbon, sides=12)
    for sy in (1, -1):
      c_ = V3((xf, sy * (Ws / 2 + R + 0.2), zt_(xf) - 0.12))
      do_ = revolve(c_ - V3((0, 0, 0.02)), dpr_, ductp, n=72, name='duct')   # duct: airfoil ring, bell-mouth inlet; thin crisp shroud (hw10b review: t 0.3 read as a soft torus)
      revolve(c_ + V3((0, 0, 0.04)), [(0.0, 0.11), (0.06, 0.1), (0.1, 0.07), (0.12, 0.03), (0.12, -0.02), (0.0, -0.02)], carbon, n=32, name='spinner')
      revolve(c_ - V3((0, 0, 0.12)), [(0.0, 0.1), (0.1, 0.1), (0.1, -0.06), (0.06, -0.12), (0.0, -0.13)], carbon, n=32, name='motor')
      nb_ = 7 if DUCT_ else 5
      for q in range(nb_):   # twisted blades: wide steep root, narrow flat tip (16 Dec: seven slim blades to the duct wall, not five paddles)
        aa = 2 * math.pi * q / nb_ + 0.3; er = V3((math.cos(aa), math.sin(aa), 0)); et = V3((-math.sin(aa), math.cos(aa), 0)); g_ = []
        for k in range(8):
          if DUCT_: r_ = 0.12 + (R + 0.004 - 0.12) * k / 7; ch = 0.11 - 0.05 * k / 7; pt = math.radians(40 - 24 * k / 7)
          else: r_ = 0.12 + (R - 0.13) * k / 7; ch = 0.15 - 0.07 * k / 7; pt = math.radians(38 - 22 * k / 7)
          g_.append([c_ + V3((0, 0, 0.03)) + er * r_ + (et * math.cos(pt) + V3((0, 0, math.sin(pt)))) * (ch * u_) for u_ in (-0.5, -0.15, 0.2, 0.5)])
        sheet_grid(g_, carbon, 0.01 if DUCT_ else 0.012, 'blade')
      if DUCT_:
        # leading-edge erosion strip over the bell mouth (dark), a stiffening band round the outside with its screws,
        # the beam's clamp collar on a saddle pad, and a wire inlet guard (eight spokes, two rings) on the lip
        cd_ = c_ - V3((0, 0, 0.02))   # the erosion strip is the lip's own top faces in dark (no extra triangles)
        do_.data.materials.append(M[carbon])
        for p_ in do_.data.polygons:
          if p_.center.z - cd_.z > 0.32 / 2 - 0.032: p_.material_index = 1
        zb_ = -0.04; rb_ = max(r_ for r_, z_ in dpr_ if abs(z_ - zb_) < 0.03) + 0.002
        revolve(cd_, [(rb_, zb_ - 0.03), (rb_ + 0.006, zb_ - 0.027), (rb_ + 0.006, zb_ + 0.027), (rb_, zb_ + 0.03)], accent, n=72, name='duct_band')
        for q in range(16):
          a_ = 2 * math.pi * (q + 0.5) / 16; d_ = V3((math.cos(a_), math.sin(a_), 0)); _tbar(cd_ + d_ * (rb_ + 0.004) + V3((0, 0, zb_)), cd_ + d_ * (rb_ + 0.011) + V3((0, 0, zb_)), 0.006, steel, sides=6)
        yw_ = -sy * (rout_ - 0.01); cc_ = V3((xf, c_.y + yw_, c_.z))
        bar(cc_ + V3((0, -sy * 0.0, 0)), cc_ + V3((0, -sy * 0.09, 0)), 0.075, carbon, sides=20)   # clamp collar
        panel(cc_ + V3((0, sy * 0.005, 0)), (0.2, 0.025, 0.2), carbon, bevel=0.3)                 # saddle pad on the duct
        _bolts([cc_ + V3((dx_, -sy * 0.015, dz_)) for dx_ in (-0.08, 0.08) for dz_ in (-0.08, 0.08)], V3((0, -sy, 0)), 0.009, steel)
        rg_ = dpr_[0][0]; zg_ = dpr_[0][1] - 0.02 + 0.008   # the guard's rim rests on the lip's crest
        zg0_ = zg_ + 0.022; zr_ = lambda r_: zg0_ + (zg_ - zg0_) * (r_ - 0.1) / (rg_ - 0.1)
        for q in range(8):
          a_ = 2 * math.pi * q / 8 + 0.2; d_ = V3((math.cos(a_), math.sin(a_), 0)); _tbar(c_ + d_ * 0.1 + V3((0, 0, zg0_)), c_ + d_ * rg_ + V3((0, 0, zg_)), 0.004, steel, sides=6)
        for rr_ in (0.42, rg_):
          turned(c_ + V3((0, 0, zr_(rr_))), V3((0, 0, 1)), [(rr_ + 0.005 * math.cos(2 * math.pi * k / 5), 0.005 * math.sin(2 * math.pi * k / 5)) for k in range(5)], steel, seg=48, closed=True)
      for q in range(3):   # stator vanes behind the fan carry the motor
        aa = 2 * math.pi * q / 3; er = V3((math.cos(aa), math.sin(aa), 0))
        g_ = [[c_ + er * (0.1 + (R + 0.02 - 0.1) * k / 3) + V3((0, 0, z_)) for z_ in (-0.16, -0.06)] for k in range(4)]
        sheet_grid(g_, steel, 0.014, 'stator')
      feat('fan_%s_%s' % ('fwd' if sx > 0 else 'aft', 'port' if sy > 0 else 'starboard'), 'control', c_ + V3((0, 0, 0.06)), does='ducted electric fan: lift and control')
  for sy in (1, -1):   # rubbing strake along the sheer: a real edge where deck meets side
    if HULL_: tube([hp_(x_, 0.12 if sy < 0 else math.pi - 0.12, 0.012) for x_ in [xb + 0.05 + (Ls - 0.35) * k / 23 for k in range(24)]], 0.028, carbon, taper=0.0, seg=10, wide=1.0, tall=1.6)   # on the built gunwale
    else: tube([V3((x_, sy * (hw_(x_) + 0.01), zt_(x_) - 0.05)) for x_ in [xb + 0.05 + (Ls - 0.35) * k / 15 for k in range(16)]], 0.028, carbon, taper=0.0, seg=8, wide=1.0, tall=1.6)
  # hw10b review (asset thread): one even white with no seams, hatches, stripes or small parts read as CG. Real composite
  # prototypes show panel joints, a cheat line, access hatches with fasteners, nav lights, an antenna and a pitot probe.
  seam = _mat('hw_seam', None, 'rubber_tiles', 4.0, target=(0.1, 0.1, 0.105), contrast=0.2, rough=0.6)
  accent = _mat('hw_paint_accent', None, 'blue_metal_plate', 1.5, target=tuple(F.get('accent', (0.05, 0.07, 0.1))), contrast=0.15, rough=0.4, smooth=True)
  if not (HULL_ and GAPS_):   # (HW_SKIFF_GAPS: the joints are grooves in the skin itself)
    for x_ in (-1.55, 1.45):   # panel joints round the hull
      tube([hp_(x_, math.pi * (0.04 + 0.92 * k / 20), 0.005) for k in range(21)], 0.005, seam, taper=0.0, seg=6, wide=1.0, tall=1.0)
    for a_ in (0.3, math.pi - 0.3):   # longitudinal joint below the strake
      tube([hp_(xb + 0.15 + (Ls - 0.6) * k / 15, a_, 0.005) for k in range(16)], 0.005, seam, taper=0.0, seg=6, wide=1.0, tall=1.0)
  for a_ in (0.62, math.pi - 0.62):   # cheat line: a dark stripe along each side (a painted stripe, 2 mm proud, on the gaps pass)
    if GAPS_: tube([hp_(xb + 0.1 + (Ls - 0.5) * k / 23, a_, 0.0025) for k in range(24)], 0.03, accent, taper=0.0, seg=8, wide=0.08, tall=1.0)
    else: tube([hp_(xb + 0.1 + (Ls - 0.5) * k / 15, a_, 0.006) for k in range(16)], 0.03, accent, taper=0.0, seg=8, wide=0.25, tall=1.0)
  for sy in (1, -1):   # battery access hatch, four fasteners
    if GAPS_:   # 16 Dec: a flush hatch in a 5 mm dark shut line (it stood 12 mm proud, a tile stuck on)
      a_ = 0.45 if sy < 0 else math.pi - 0.45; hc = hp_(-1.1, a_, 0.0); nn_ = (hp_(-1.1, a_, 0.01) - hc) * 100
      for k_, (w_, d_, m_) in enumerate(((0.41, 0.0012, seam), (0.4, 0.0026, paint))):
        g_ = [[hp_(-1.1 + w_ / 2 * (-1 + 2 * i / 4), (a_ + (-1 + 2 * j / 4) * 0.12 * w_ / 0.4), d_) for j in range(5)] for i in range(5)]
        sheet_grid([[tuple(p_) for p_ in r_] for r_ in g_], m_, 0.0016, 'hatch')
      for dx, da in ((-0.17, -0.07), (0.17, -0.07), (-0.17, 0.07), (0.17, 0.07)):
        p_ = hp_(-1.1 + dx, a_ + da * 1.25, 0.0036); _tbar(p_, p_ + nn_ * 0.003, 0.008, steel, sides=12)
    else:
      hc = hp_(-1.1, 0.45 if sy < 0 else math.pi - 0.45, 0.006); panel(hc, (0.4, 0.012, 0.2), paint, bevel=0.3)
      for dx, dz in ((-0.17, -0.07), (0.17, -0.07), (-0.17, 0.07), (0.17, 0.07)): panel(hc + V3((dx, sy * 0.008, dz)), (0.014, 0.008, 0.014), steel, bevel=0.4)
  red = _mat('hw_lens_red', None, 'metal_plate_02', 3.0, target=(0.45, 0.02, 0.02), contrast=0.05, rough=0.15, smooth=True)
  grn = _mat('hw_lens_green', None, 'metal_plate_02', 3.0, target=(0.02, 0.35, 0.08), contrast=0.05, rough=0.15, smooth=True)
  xf0 = Ls * 0.36
  LAMPS_ = _hf('HW_SKIFF_LAMPS') and 'turned' in globals()
  if LAMPS_: lglass = glass_mat('hw_glass_lamp', (0.9, 0.91, 0.9), 0.01)
  for sy, m_, nm_ in ((1, red, 'port'), (-1, grn, 'starboard')):   # nav lights on the forward beam tips: red port, green starboard
    np_ = V3((xf0, sy * (Ws / 2 + R + 0.29), zt_(xf0) - 0.12))
    if LAMPS_:   # 16 Dec: on the duct's outer wall now the beam stops at the duct: a lamp body, reflector and coloured dome
      np_ = V3((xf0, sy * (Ws / 2 + R + 0.2 + rout_ + 0.03), zt_(xf0) - 0.12))
      panel(np_ - V3((0, sy * 0.022, 0)), (0.07, 0.02, 0.05), accent, bevel=0.4); _lamp(np_ + V3((0, sy * 0.012, 0)), V3((0, sy, 0)), 0.02, carbon, steel, m_, depth=0.03, seg=16)
    else: panel(np_, (0.07, 0.05, 0.05), m_, bevel=0.45)
    feat('nav_light_%s' % nm_, 'light', np_ + V3((0, sy * 0.03, 0)), dir=V3((0, sy, 0)), colour=[1, 0.1, 0.1] if sy > 0 else [0.1, 1, 0.3], lumens=40, source='led', tags=['light'])
  sp = V3((xb + 0.06, 0, zt_(xb + 0.06) - 0.15))
  if LAMPS_: _lamp(V3((xb + 0.02 - 0.008, 0, sp.z)), V3((-1, 0, 0)), 0.025, carbon, steel, lglass, depth=0.03, seg=16)   # strobe set in the transom
  else: panel(sp, (0.04, 0.08, 0.04), lens, bevel=0.45)
  feat('strobe', 'light', sp + V3((-0.03, 0, 0)), dir=V3((-1, 0, 0)), colour=[1, 1, 1], lumens=200, source='led', tags=['light'])
  bar(V3((xb + 0.45, 0, zt_(xb + 0.45) - 0.02)), V3((xb + 0.38, 0, zt_(xb + 0.45) + 0.4)), 0.005, carbon, sides=6)   # whip antenna
  bar(V3((xn - 0.12, 0, zt_(xn - 0.12) - 0.18)), V3((xn + 0.2, 0, zt_(xn - 0.12) - 0.18)), 0.007, steel, sides=8)   # pitot probe
  SKIDS_ = _hf('HW_SKIFF_SKIDS') and HULL_
  for sy in (1, -1):   # skids on struts
    if SKIDS_:   # 16 Dec: a bent skid tube (upturned toe, capped), rubber wear shoes where it meets the pad
      sk_ = [V3((xb + 0.5 + (xn - 1.3 - xb) * q / 10, sy * 0.57, 0.035)) for q in range(11)] + [V3((xn - 0.62, sy * 0.555, 0.05)), V3((xn - 0.52, sy * 0.53, 0.1)), V3((xn - 0.44, sy * 0.51, 0.17))]
      tube(sk_, 0.035, steel, taper=0.0, seg=16, wide=1.0, tall=1.0)
      for x_ in (-0.9, 0.9): turned(V3((x_ - 0.14, sy * 0.57, 0.035)), V3((1, 0, 0)), [(0.039, 0.0), (0.041, 0.01), (0.041, 0.27), (0.039, 0.28)], carbon, seg=16)
      turned(V3((xb + 0.5 - 0.004, sy * 0.57, 0.035)), V3((-1, 0, 0)), [(0.036, 0.0), (0.03, 0.012), (0.0005, 0.016)], carbon, seg=16, cap1=False)   # end plug
    else:
      tube([V3((xb + 0.5 + (xn - 1.3 - xb) * q / 6, sy * 0.57, 0.035)) for q in range(7)] + [V3((xn - 0.55, sy * 0.53, 0.08)), V3((xn - 0.4, sy * 0.5, 0.18))], 0.035, steel, taper=0.0, seg=10, wide=1.0, tall=1.0)   # flat skids: the whole run rests on the pad
      for x_ in (-0.9, 0.9): bar(V3((x_, sy * 0.58, 0.05)), V3((x_, sy * 0.35, zk + 0.05)), 0.03, steel, sides=8)
  if SKIDS_:   # bent cross tubes skid to skid under the belly (one piece each, as on light helicopters), saddle clamps
    for x_ in (-0.9, 0.9):
      hb_ = sorted([(-y_, z_) for y_, z_, s_ in sec2(x_) if s_ >= 0.3])   # the bottom, port half, keel outwards (|y|, z)
      def zb_(yy):
        yy = abs(yy)
        for (y0_, z0_), (y1_, z1_) in zip(hb_, hb_[1:]):
          if y0_ <= yy <= y1_: return z0_ + (z1_ - z0_) * (yy - y0_) / max(1e-6, y1_ - y0_)
        return hb_[-1][1]
      ar_ = [V3((x_, -0.57, 0.035)), V3((x_, -0.566, 0.14)), V3((x_, -0.54, 0.25))] + [V3((x_, y_, zb_(y_) - 0.03)) for y_ in (-0.46, -0.36, -0.24, -0.12, 0.0, 0.12, 0.24, 0.36, 0.46)] + [V3((x_, 0.54, 0.25)), V3((x_, 0.566, 0.14)), V3((x_, 0.57, 0.035))]
      tube(ar_, 0.028, steel, taper=0.0, seg=12, wide=1.0, tall=1.0)
      for yq_ in (-0.32, 0.32):
        zq_ = zb_(yq_); panel(V3((x_, yq_, zq_ - 0.03)), (0.09, 0.1, 0.06), carbon, bevel=0.3)
        _bolts([V3((x_ + dx_, yq_, zq_ - 0.06)) for dx_ in (-0.03, 0.03)], V3((0, 0, -1)), 0.007, steel)
  for sy in (1, -1):
    lp = V3((xn - 0.25, sy * 0.25, zt_(xn - 0.25) - 0.08))
    if LAMPS_ and HULL_:   # 16 Dec: set into the bow's topsides, shining forward and down: body, reflector, clear lens
      a_ = 0.18 if sy < 0 else math.pi - 0.18; p0_ = hp_(xn - 0.42, a_, 0.0); n0_ = (hp_(xn - 0.42, a_, 0.01) - p0_) * 100
      d_ = (n0_ * 0.5 + V3((1, 0, -0.25)).normalized()).normalized(); lp = p0_ + d_ * 0.006
      _lamp(lp, d_, 0.04, carbon, steel, lglass, depth=0.05, seg=20)
    else: panel(lp, (0.06, 0.16, 0.06), lens, bevel=0.4)
    feat('landing_light_%s' % ('port' if sy > 0 else 'starboard'), 'light', lp + V3((0.04, 0, 0)), dir=V3((1, 0, -0.3)), colour=[1, 0.97, 0.9], lumens=1500, source='led', tags=['light', 'lamp'])
  feat('chime', 'sound', V3((1.25, 0, zt_(1.25) - 0.05)), cue='cabin_chime', reach_from='sit', tags=['horn'], does='a two-tone chime other fliers hear')
  hold = V3((-1.05, 0, zf + 0.05)); open_vessel(hold + V3((0, 0, 0.3)), (0.22, 0.3, 0.3), carbon, wall=0.008)
  feat('locker', 'holder', hold + V3((0, 0, 0.3)), r=0.18, depth=0.28, reach_from='sit_aft', does='small locker behind the passenger seat')
  # locker lid (door tests 12 Dec: the locker was an open box, so anything in it flew out the first time the skiff banked).
  # A carbon lid lies 4 mm over the rim, lapping it by 5 mm all round, on a piano hinge along its aft edge; it lifts 100 deg
  # and leans back against nothing, clear of the seat back. A finger pull on the front edge.
  lt0 = hold.z + 0.3 + 0.004; lx0, lx1 = hold.x - 0.115, hold.x + 0.115; n0_ = len(parts)
  panel(V3((hold.x, 0, lt0 + 0.006)), (lx1 - lx0, 0.31, 0.012), carbon, bevel=0.3)
  bar(V3((lx0, -0.14, lt0 + 0.012)), V3((lx0, 0.14, lt0 + 0.012)), 0.005, steel, sides=6)   # piano hinge barrel
  panel(V3((lx1 - 0.012, 0, lt0 + 0.016)), (0.02, 0.09, 0.008), steel, bevel=0.3)   # finger pull
  mover('locker_lid', n0_, kind='door', pivot=(lx0, 0.0, lt0 + 0.012), axis=(0, -1, 0), open_deg=100.0)
  feat('locker_lid', 'openable', V3((hold.x, 0, lt0 + 0.012)), hinge=[0, 1, 0], reach_from='sit_aft', does='lid of the locker: lifts on its aft hinge, keeps things in when the skiff banks')
  # 15 Dec (Duet b3, honest re-check -5.2 vs bar -4): a flown prototype, not a clean render. Settings in fit: wear_trim,
  # wear_paint (vehicles/bakedetail.py, baked into the atlas, no triangles), grime (craft's dust pass).
  if _hf('HW_SKIFF_UNDER') and HULL_:   # 16 Dec: the belly as built: a keel rub strip, a drain plug at the transom,
    # tie-down rings at the beam roots
    tube([hp_(xb + 0.2 + (Ls - 0.75) * k / 23, math.pi / 2, 0.004) for k in range(24)], 0.014, carbon, taper=0.0, seg=8, wide=2.0, tall=0.7)
    dpz_ = hp_(xb + 0.15, math.pi / 2, 0.0); turned(dpz_, V3((0, 0, -1)), [(0.022, 0.0), (0.022, 0.008), (0.012, 0.012), (0.0005, 0.013)], steel, seg=12, cap1=False)
    for sx in (1, -1):
      for sy in (1, -1):
        xr_ = sx * Ls * 0.36; p_ = hp_(xr_ + 0.12 * sx, 0.5 if sy < 0 else math.pi - 0.5, 0.0)
        turned(p_ + V3((0, sy * 0.03, -0.01)), V3((1, 0, 0)), [(0.03 + 0.007 * math.cos(2 * math.pi * k / 6), 0.007 * math.sin(2 * math.pi * k / 6)) for k in range(6)], steel, seg=20, closed=True)
  if F.get('wear_trim', False) or _hf('HW_SKIFF_SCREEN'):   # black rubber frame round the windscreen's top and sides (a bare glass edge read as
    # a floating sheet); it sits on the glass's own edge rows
    gs_ = [[(1.35 - 0.22 * (-0.5 + 0.1 * i) ** 2 / 0.25 - 0.055 * j, (-0.5 + 0.1 * i) * (1 - 0.06 * j / 6), zt_(1.35) + 0.02 + 0.06 * j) for j in range(7)] for i in range(11)]
    edge_ = [V3(gs_[0][j]) for j in range(1, 7)] + [V3(gs_[i][6]) for i in range(1, 10)] + [V3(gs_[10][j]) for j in range(6, 0, -1)]
    tube(edge_, 0.011, carbon, taper=0.0, seg=8, wide=1.0, tall=1.0)
  if F.get('wear_paint', False):
    paint_wear(paint, chips_z=(zk - 0.05, zk + 0.25), chip_col=(0.24, 0.24, 0.24), streaks_z=(zt_(0) - 0.02, zk + 0.2),
               rub=0.35, rub_col=(0.3, 0.3, 0.29), recess=0.5, dust=(0.22, 0.2, 0.17), mottle=0.15, rough_var=0.35)   # chips by the skids, rain run down from the sheer, rubbed strake and hatch edges
    paint_wear(ductp, rub=0.5, rub_col=(0.22, 0.2, 0.19), recess=0.4, dust=(0.22, 0.2, 0.17), mottle=0.12, rough_var=0.3)   # duct lips eroded by the intake air
  USE.append(('board', 0.0, Ws / 2 + 0.3, 0.0)); USE.append(('drive', 0.55, 0.0, zf + 0.3))
  _true_steel(False)


# ------------------------------------------------------------------------------------------------------- mooring mast
def steel_tube(p0, p1, r, mat, sides=12):
  """a true (unjittered) steel tube between two points: rolled sections are straight"""
  d = p1 - p0; bpy.ops.mesh.primitive_cylinder_add(vertices=sides, radius=r, depth=d.length, location=(p0 + p1) / 2)
  o = bpy.context.object; o.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); bpy.ops.object.transform_apply(rotation=True)
  o.data.uv_layers.new(); log_uv(o); return finish(o, mat)


def mooringmast():
  """Highward mooring mast (original design, real type: the lattice masts airships ride at). Four galvanised steel tube
  legs tapering from a wide base to a small head platform, girts and X-bracing on every face, concrete foot pads. A
  caged ladder with rest landings inside, a railed head platform with the mooring cup on a turntable, a winch for the
  nose line, a red obstruction light and a windsock. Tower strength and sway under the moored hull's wind pull are
  checked in physics.py."""
  H = F['mast_h']; b0 = F['base_w']; b1 = F['top_w']; rl = F['leg_d'] / 2; zp = H - 2.2   # head platform level
  # owner's gap sheet 12 Dec: the mast read spotless white (bare galvanised metal mirrors a bright sky in the field shot)
  # with no bolts or wear, on pale pasted-looking feet. Real masts are painted steel that weathers: a scanned rusty
  # painted metal, dark grey, rough, chalked and rust-spotted; feet in dirty, darker cast concrete
  galv = _mat('hw_mast_paint', None, 'rusty_painted_metal', 2.0, target=tuple(F.get('steel', (0.075, 0.075, 0.07))), contrast=0.9, rough=0.6)
  conc = _mat('hw_footing', None, 'smooth_concrete_floor', 1.0, target=(0.1, 0.095, 0.085), contrast=1.0, rough=0.85)
  grate = _mat('hw_grating', None, 'anti_slip_concrete', 2.0, target=(0.2, 0.2, 0.2), contrast=0.6, rough=0.6)
  paint = _mat('hw_aviation_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.5, 0.08, 0.03))), contrast=0.15, rough=0.35, smooth=True)
  lens = _mat('hw_lens_red', None, 'metal_plate_02', 3.0, target=(0.5, 0.04, 0.03), contrast=0.05, rough=0.15, smooth=True)
  cloth = _mat('hw_windsock', None, 'rough_linen', 3.0, target=(0.55, 0.16, 0.03), contrast=0.4, rough=0.8)
  def half(z): return b0 / 2 + (b1 / 2 - b0 / 2) * min(1.0, z / zp)   # leg line: straight taper to the head platform
  C = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
  for sx, sy in C:   # foot pads, then the legs
    panel(V3((sx * half(0), sy * half(0), 0.3)), (1.3, 1.3, 0.6), conc, bevel=0.04)
    # holding down: a base plate on 5 mm of grout and the anchor bolts (spec fit.anchor, checked in physics.py) with
    # nut and washer at each corner; the bored pile they are cast into is below ground and not drawn
    fx_, fy_ = sx * half(0), sy * half(0); bo_ = 0.22
    panel(V3((fx_, fy_, 0.6 + 0.018)), (0.62, 0.62, 0.035), galv, bevel=0.1)
    for qx_, qy_ in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
      bp_ = V3((fx_ + qx_ * bo_, fy_ + qy_ * bo_, 0.0))
      bar(bp_ + V3((0, 0, 0.636)), bp_ + V3((0, 0, 0.642)), 0.045, galv, sides=16)    # washer
      bar(bp_ + V3((0, 0, 0.642)), bp_ + V3((0, 0, 0.672)), 0.032, galv, sides=6)     # nut
      bar(bp_ + V3((0, 0, 0.672)), bp_ + V3((0, 0, 0.70)), F.get('anchor', {}).get('bolt_d_mm', 30) / 2000, galv, sides=10)   # bolt end
    steel_tube(V3((sx * half(0), sy * half(0), 0.55)), V3((sx * half(zp), sy * half(zp), zp)), rl, galv, sides=16)
  nP = int(F.get('panels', 8)); zs = [0.6 + (zp - 0.6) * k / nP for k in range(nP + 1)]
  # bolted joints: a gusset plate on the outer face of each leg at every panel point (sunk 8 mm into the tube, never
  # flush) with four hex bolt heads standing proud of it, as real lattice masts are site-bolted
  for sx, sy in C:
    o_ = V3((sx, sy, 0)).normalized(); t_ = V3((-sy, sx, 0)).normalized()
    for z in zs[1:]:
      c_ = V3((sx * half(z), sy * half(z), z)) + o_ * (rl - 0.002)
      panel(c_, (0.012, 0.3, 0.34), galv, yaw=math.atan2(sy, sx), bevel=0.2)
      for du, dv in ((-0.09, -0.11), (0.09, -0.11), (-0.09, 0.11), (0.09, 0.11)):
        q_ = c_ + t_ * du + V3((0, 0, dv)); bar(q_ + o_ * 0.004, q_ + o_ * 0.026, 0.016, galv, sides=6)
  for k, z in enumerate(zs):   # girts at every panel point, X-bracing on each face between them
    for i in range(4):
      (ax, ay), (bx, by) = C[i], C[(i + 1) % 4]
      steel_tube(V3((ax * half(z), ay * half(z), z)), V3((bx * half(z), by * half(z), z)), rl * 0.42, galv)
      if k < nP:
        z2 = zs[k + 1]
        steel_tube(V3((ax * half(z), ay * half(z), z)), V3((bx * half(z2), by * half(z2), z2)), rl * 0.32, galv)
        steel_tube(V3((bx * half(z), by * half(z), z)), V3((ax * half(z2), ay * half(z2), z2)), rl * 0.32, galv)
  # caged ladder up the inside (rails, rungs every 0.3 m, hoops from 2.3 m, straps), rest landings every third of the way.
  # Door tests 12 Dec: the ladder ran up the middle into the solid head grating and the turntable drum, with no hatch,
  # so nobody could climb out on top. Now it runs up beside the turntable (fit ladder_y, with the head square widened to
  # fit_top_w to make room) and comes up through a hinged hatch in the grating; its rails stop under the hatch and a pair
  # of fixed grab handles stands beside the opening (a ladder-up post, as on real roof hatches)
  lx = 0.0; ly0 = F.get('ladder_y', -0.2); zl1 = zp
  for sy in (-1, 1): steel_tube(V3((lx, ly0 + sy * 0.22, 0.6)), V3((lx, ly0 + sy * 0.22, zl1 - 0.06)), 0.025, galv, sides=8)
  z = 0.9
  while z < zl1: steel_tube(V3((lx, ly0 - 0.22, z)), V3((lx, ly0 + 0.22, z)), 0.012, galv, sides=6); z += 0.3
  # cage (walk test 12 Dec: it was a half hoop 0.36 m deep from the rungs, too tight for a climber's body, who met the
  # back straps under the hatch): hoops 0.8 m across centred 0.4 m behind the rungs, the usual cage, joined to the rails
  z = 2.3; cr_ = 0.4; cx_ = lx - cr_; a0_ = math.asin(0.22 / cr_)
  arc_ = [a0_ + (2 * math.pi - 2 * a0_) * q / 12 for q in range(13)]
  while z < zl1:
    pts = [V3((lx, ly0 + 0.22, z))] + [V3((cx_ + cr_ * math.cos(a_), ly0 + cr_ * math.sin(a_), z)) for a_ in arc_] + [V3((lx, ly0 - 0.22, z))]
    for q in range(len(pts) - 1): steel_tube(pts[q], pts[q + 1], 0.01, galv, sides=5)
    z += 1.0
  for a_ in [math.pi * k / 3 for k in range(1, 6)]:   # five vertical straps round the back
    c_ = V3((cx_ + cr_ * math.cos(a_), ly0 + cr_ * math.sin(a_), 0)); steel_tube(c_ + V3((0, 0, 2.3)), c_ + V3((0, 0, zl1 - 0.06)), 0.01, galv, sides=5)
  for zr_ in (zp / 3, 2 * zp / 3):   # rest landings: a grated platform with a rail where the ladder is offset
    panel(V3((0.55, ly0, zr_)), (0.9, 1.1, 0.05), grate, bevel=0.1)
    for q in (0, 1): steel_tube(V3((1.0, ly0 - 0.55, zr_ + 0.5 + q * 0.6)), V3((1.0, ly0 + 0.55, zr_ + 0.5 + q * 0.6)), 0.02, galv, sides=8)
    USE.append(('rest', 0.55, ly0, zr_ + 0.03))
  # head platform: grating with the hatch opening, posts, top + knee rails, toe boards
  pw = b1 + 1.6; hx0, hx1, hy0, hy1 = lx - 2 * 0.4 - 0.05, lx + 0.12, ly0 - 0.38, ly0 + 0.38   # hatch opening over the climber's cage
  for cx_, cy_, sx_, sy_ in (((-pw / 2 + hx0) / 2, 0.0, hx0 + pw / 2, pw), ((hx1 + pw / 2) / 2, 0.0, pw / 2 - hx1, pw),
                             ((hx0 + hx1) / 2, (-pw / 2 + hy0) / 2, hx1 - hx0, hy0 + pw / 2), ((hx0 + hx1) / 2, (hy1 + pw / 2) / 2, hx1 - hx0, pw / 2 - hy1)):
    panel(V3((cx_, cy_, zp)), (sx_, sy_, 0.08), grate, bevel=0.1)
  for (ax_, ay_), (bx_, by_) in (((hx0, hy0), (hx1, hy0)), ((hx1, hy0), (hx1, hy1)), ((hx1, hy1), (hx0, hy1)), ((hx0, hy1), (hx0, hy0))):
    steel_tube(V3((ax_, ay_, zp)), V3((bx_, by_, zp)), 0.035, galv, sides=8)   # galvanised frame round the opening
  # hatch lid: a grating plate in a galvanised frame lying 5 mm above the deck, lapping the opening by 3 cm, hinged on
  # its outer edge (knuckles on a short stub above the deck) so it swings up 95 deg and stands clear of the opening
  ov_ = 0.03; lz0, lz1 = zp + 0.04 + 0.005, zp + 0.04 + 0.035; hgy, hgz = hy0 - ov_ - 0.03, lz1 + 0.006
  for q_ in (-1, 1):   # hinge cheeks on the deck either side of each knuckle, outboard of the lid's swing
    for e_ in (-1, 1): panel(V3(((hx0 + hx1) / 2 + q_ * 0.3 + e_ * 0.05, hgy - 0.02, zp + 0.07)), (0.025, 0.03, 0.06), galv, bevel=0.1)
  n0_ = len(parts)
  panel(V3(((hx0 + hx1) / 2 - 0.005, (hy0 + hy1) / 2, (lz0 + lz1) / 2)), (hx1 - hx0 + 2 * ov_ - 0.01, hy1 - hy0 + 2 * ov_, lz1 - lz0), grate, bevel=0.1)
  for (ax_, ay_), (bx_, by_) in (((hx0 - ov_, hy0 - ov_), (hx1 + ov_ - 0.01, hy0 - ov_)), ((hx1 + ov_ - 0.01, hy0 - ov_), (hx1 + ov_ - 0.01, hy1 + ov_)),
                                 ((hx1 + ov_ - 0.01, hy1 + ov_), (hx0 - ov_, hy1 + ov_)), ((hx0 - ov_, hy1 + ov_), (hx0 - ov_, hy0 - ov_))):
    steel_tube(V3((ax_, ay_, (lz0 + lz1) / 2)), V3((bx_, by_, (lz0 + lz1) / 2)), 0.014, galv, sides=6)
  for q_ in (-1, 1):   # knuckles and the hinge leaves that carry the lid out to them
    kx_ = (hx0 + hx1) / 2 + q_ * 0.3
    steel_tube(V3((kx_ - 0.03, hgy, hgz)), V3((kx_ + 0.03, hgy, hgz)), 0.011, galv, sides=8)
    panel(V3((kx_, (hgy + hy0 - ov_) / 2 + 0.004, hgz - 0.008)), (0.055, hy0 - ov_ - hgy + 0.008, 0.006), galv, bevel=0.1)
  steel_tube(V3((hx0 + 0.05, hy1 + ov_ - 0.06, lz1)), V3((hx1 - 0.05, hy1 + ov_ - 0.06, lz1)), 0.01, paint, sides=6)   # lifting bar, painted
  mover('head_hatch', n0_, kind='door', pivot=(0.0, hgy, hgz), axis=(1, 0, 0), open_deg=95.0)
  feat('head_hatch', 'openable', V3(((hx0 + hx1) / 2, (hy0 + hy1) / 2, lz1)), hinge=[1, 0, 0], does='hatch the caged ladder comes up through; lifts on its outer hinge and stays up')
  for q_ in (-1, 1):   # grab posts either side of the step-off, each topped with a gooseneck to hold (no bar to duck under)
    gp_ = V3((hx1 + 0.07, ly0 + q_ * 0.32, zp + 0.04))
    steel_tube(gp_, gp_ + V3((0, 0, 1.06)), 0.022, paint, sides=8); steel_tube(gp_ + V3((0, 0, 1.06)), gp_ + V3((0, q_ * 0.12, 1.06)), 0.022, paint, sides=8)
    steel_tube(gp_ + V3((0, q_ * 0.12, 1.06)), gp_ + V3((0, q_ * 0.12, 0.86)), 0.022, paint, sides=8)
  # guard rail round the two open sides of the hatchway (behind the climber and towards the turntable), so nobody walks
  # into it while the lid is up; the lid itself guards the hinge side when open, and the step-off is between the posts
  gr_ = [V3((-0.27, hy1 + 0.08, zp + 0.04)), V3((hx0 - 0.09, hy1 + 0.08, zp + 0.04)), V3((hx0 - 0.09, hy0 - 0.06, zp + 0.04))]
  for c_ in gr_: steel_tube(c_, c_ + V3((0, 0, 1.1)), 0.022, galv, sides=8)
  for q_ in range(2):
    for zz, rr in ((1.1, 0.024), (0.55, 0.018)): steel_tube(gr_[q_] + V3((0, 0, zz)), gr_[q_ + 1] + V3((0, 0, zz)), rr, paint if zz > 1 else galv, sides=10)
  USE.append(('climb_out', (hx0 + hx1) / 2, (hy0 + hy1) / 2, zp + 0.04))
  for i in range(4):
    (ax, ay), (bx, by) = C[i], C[(i + 1) % 4]; pa, pb = V3((ax * pw / 2, ay * pw / 2, zp)), V3((bx * pw / 2, by * pw / 2, zp))
    for zz, rr in ((1.1, 0.024), (0.55, 0.018)): steel_tube(pa + V3((0, 0, zz)), pb + V3((0, 0, zz)), rr, paint if zz > 1 else galv, sides=10)
    for q in range(4): pq = pa.lerp(pb, q / 3); steel_tube(pq + V3((0, 0, 0.04)), pq + V3((0, 0, 1.1)), 0.022, galv, sides=8)
    m_ = (pa + pb) / 2; dd = pb - pa; panel(m_ + V3((0, 0, 0.1)), (abs(dd.x) + 0.02 if abs(dd.x) > 0.1 else 0.01, abs(dd.y) + 0.02 if abs(dd.y) > 0.1 else 0.01, 0.15), galv, bevel=0.1)
  # mooring head: turntable drum, swivel arm, the cup the hull's nose cone locks into (painted, worn by the nose)
  revolve(V3((0, 0, zp + 0.04)), [(0.0, 0.0), (0.55, 0.0), (0.55, 0.35), (0.48, 0.42), (0.0, 0.42)], galv, n=48, name='turntable')   # 0.55 m (was 0.7) to clear the hatch
  steel_tube(V3((0, 0, zp + 0.42)), V3((0, 0, zp + 1.7)), 0.22, paint, sides=24)
  hd = V3((0.0, 0, zp + 1.95))
  revolve(hd, [(0.12, -0.3), (0.3, -0.25), (0.62, 0.05), (0.66, 0.12), (0.58, 0.12), (0.26, -0.16), (0.1, -0.2)], paint, n=48, name='mooring_cup')
  feat('mooring_head', 'control', hd + V3((0, 0, 0.1)), tags=['cabin_coupling', 'coupling'], does='the hull nose cone locks into the cup; the head turns so the hull weathervanes into the wind')
  USE.append(('couple', hd.x, hd.y, hd.z + 0.1))
  w0 = V3((-0.9, 0.7, zp + 0.04)); panel(w0 + V3((0, 0, 0.25)), (0.7, 0.5, 0.5), paint, bevel=0.1)   # winch for the nose line
  revolve(w0 + V3((0, 0, 0.55)), [(0.0, -0.18), (0.22, -0.18), (0.22, 0.18), (0.0, 0.18)], galv, n=24, name='winch_drum')
  feat('winch', 'control', w0 + V3((0.12, 0, 0.55)), reach_from='operate', tags=['winch'], does='hauls the nose line in to bring the hull down to the cup')
  USE.append(('operate', w0.x - 0.1, w0.y - 0.55, zp + 0.04))   # walk test 12 Dec: was inside the turntable drum
  lt = V3((0, 0, zp + 2.35)); steel_tube(V3((0, 0, zp + 2.07)), lt, 0.03, galv, sides=8)   # red obstruction light on top
  revolve(lt, [(0.0, 0.0), (0.09, 0.0), (0.09, 0.12), (0.05, 0.18), (0.0, 0.19)], lens, n=24, name='obstruction_light')
  feat('obstruction_light', 'light', lt + V3((0, 0, 0.1)), dir=V3((0, 0, 1)), colour=[1.0, 0.1, 0.05], lumens=400, source='led', tags=['light'], does='steady red light so fliers see the mast at night')
  ws = V3((pw / 2 - 0.1, -pw / 2 + 0.1, zp)); steel_tube(ws, ws + V3((0, 0, 2.4)), 0.025, galv, sides=8)   # windsock on a short pole
  g_ = [[ws + V3((0.06 + 0.9 * u, 0.0, 2.25)) + V3((0, (0.16 - 0.08 * u) * math.cos(a_), (0.16 - 0.08 * u) * math.sin(a_) - 0.12 * u * u)) for a_ in [2 * math.pi * q / 12 for q in range(13)]] for u in [k / 5 for k in range(6)]]
  sheet_grid(g_, cloth, 0.006, 'windsock')
  feat('windsock', 'control', ws + V3((0.5, 0, 2.25)), tags=['wind_indicator'], does='shows the wind the hull will swing to')
  USE.append(('climb', lx, ly0 + 0.5, 0.6)); USE.append(('stand', 0.6, 0.6, zp + 0.04)); USE.append(('look', -0.6, -0.6, zp + 0.04))


# ---------------------------------------------------------------------------------------------------------- sky plaza
def skyplaza():
  """Highward pocket plaza (original design): a small public deck held up only by a keel of lift-mineral vacuum cells
  hanging under it. Vacuum lift is about 1 kg per cubic metre at Highward's height: a keel the deck's width would hang
  ~380 m (a pencil in the sky, 13 Dec), so the keel is twice the deck's width and ~60 m deep, a clad cell roof round
  the deck (physics.py checks lift against the deck, fittings and a crowd). Paved deck
  with a fascia, glass balustrade and stainless handrail round the rim, a dock gate for the sky-tram, benches, planters,
  lamp posts and a wayfinding screen."""
  R = F['deck_r']; D = F['keel_d']; Td = F.get('deck_t', 0.6); zd = D + Td   # deck top: the keel tip stands on the ground
  skin = _mat('hw_cellskin', None, 'smooth_concrete_floor', 0.05, target=tuple(F.get('skin', (0.26, 0.25, 0.235))), contrast=0.12, rough=0.5, smooth=True)
  frame = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  pave = _mat('hw_floor', None, 'terrazzo_tiles', 1.2, target=(0.3, 0.29, 0.27), contrast=0.8, rough=0.55)
  fascia = _mat('hw_caststone', None, 'smooth_concrete_floor', 1.0, target=(0.3, 0.29, 0.27), contrast=0.9, rough=0.7)
  wood = _mat('hw_bench_wood', None, 'rough_wood', 1.0, target=(0.12, 0.08, 0.05), contrast=0.8, rough=0.6)
  soil = _mat('hw_soil', None, 'brown_mud_02', 1.0, target=(0.07, 0.055, 0.04), contrast=0.8, rough=0.9)
  screen = _mat('hw_screen', None, 'rubber_tiles', 6.0, target=(0.01, 0.012, 0.014), contrast=0.0, rough=0.08, smooth=True)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat(); N = 24
  # keel: a paraboloid of cells, r(z) = R_k sqrt(z / D), seam ribs and ring joints outside, a rounded tip
  Rk = R * F.get('keel_r_share', 0.96); prof = [(0.0, 0.0)] + [(Rk * math.sqrt(z_ / D), z_) for z_ in [D * (k / 40) ** 2 for k in range(1, 41)]] + [(0.0, D)]
  revolve(V3((0, 0, 0)), prof, skin, n=48, name='keel')
  for k in range(12):
    a_ = 2 * math.pi * k / 12; pts = [V3((Rk * math.sqrt(z_ / D) * math.cos(a_), Rk * math.sqrt(z_ / D) * math.sin(a_), z_)) * 1.0 for z_ in [D * (q / 30) ** 2 for q in range(1, 31)]]
    tube([p_ + V3((math.cos(a_), math.sin(a_), 0)) * 0.042 for p_ in pts], 0.06, frame, taper=0.0, seg=6, wide=1.0, tall=1.0)
  # deck: slab with cast-stone fascia, paving on top, dock gate on +x
  rim = [V3((R * math.cos(2 * math.pi * k / N), R * math.sin(2 * math.pi * k / N), 0)) for k in range(N)]
  revolve(V3((0, 0, D)), [(0.0, 0.0), (R * 0.97, 0.0), (R, 0.08), (R, Td - 0.05), (0.0, Td - 0.05)], fascia, n=N, name='deck')
  if Rk > R:   # 13 Dec: keel wider than the deck (a deck-wide one hangs ~380 m): its top outside the deck is a clad cell roof, a parapet at its edge
    revolve(V3((0, 0, D - 0.3)), [(R + 0.05, 0.0), (Rk + 0.1, 0.0), (Rk + 0.1, 0.34), (R + 0.05, 0.34)], skin, n=48, name='keel_roof')
    revolve(V3((0, 0, D + 0.04)), [(Rk - 0.25, 0.0), (Rk + 0.05, 0.0), (Rk + 0.05, 0.45), (Rk - 0.25, 0.45)], fascia, n=48, name='roof_parapet')
    # the roof carries a solar array (light, ~12 kg/m2 with frames: spec extra_kg; a green roof would need ~150 m more keel):
    # panels 1.0 x 1.7 m in rings on low aluminium rails, 0.2 m apart, a service gap at the deck and the parapet
    cell = _mat('hw_solar_cell', None, 'metal_plate_02', 6.0, target=(0.018, 0.025, 0.045), contrast=0.15, rough=0.12, smooth=True)
    alu = _mat('hw_solar_frame', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.55, 0.56, 0.57), contrast=0.1, rough=0.35, smooth=True)
    r_ = R + 1.4; npn_ = 0
    while r_ + 1.0 < Rk - 1.2:
      n_ = int(2 * math.pi * r_ / 1.9)
      for k in range(n_):
        a_ = 2 * math.pi * (k + 0.5 * (npn_ % 2)) / n_; c_ = V3((math.cos(a_), math.sin(a_), 0)) * (r_ + 0.5)
        panel(c_ + V3((0, 0, D + 0.04 + 0.08)), (1.0, 1.7, 0.04), cell, yaw=a_, bevel=0.05)
        panel(c_ + V3((0, 0, D + 0.04 + 0.035)), (0.06, 1.6, 0.05), alu, yaw=a_, bevel=0.2)   # rail under each panel
      r_ += 1.2; npn_ += 1
  revolve(V3((0, 0, zd - 0.05)), [(0.0, 0.0), (R - 0.15, 0.0), (R - 0.15, 0.05), (0.0, 0.05)], pave, n=N, name='paving')
  # dock gate (door tests 12 Dec): the gate was two posts standing 12 cm outside a balustrade that ran on unbroken
  # behind them, with no leaf; there was no way through, and taking the pane away would have left an open edge 380 m up.
  # Now the gate sits in the middle of one straight balustrade bay (no corner to cross), the panes stop at two gate posts
  # and a pair of self-closing glass gate leaves in stainless frames swings in onto the deck (rest shut; the line
  # control opens them when a cabin is coupled). The handrail and its light line stop at the posts.
  gw = F.get('gate_w', 1.8); gate_a = math.radians(F.get('gate_a_deg', 180.0 / N))
  hh_ = gw / 2 + 0.05   # gate post centres from the gate centre, along the bay
  for k in range(N):   # balustrade: glass panes between rim posts, a stainless handrail with a light line
    p0, p1 = rim[k] * ((R - 0.12) / R), rim[(k + 1) % N] * ((R - 0.12) / R); mid = (p0 + p1) / 2
    runs = [(p0, p1)]
    if abs((math.atan2(mid.y, mid.x) - gate_a + math.pi) % (2 * math.pi) - math.pi) < math.pi / N * 0.5:
      t_ = (p1 - p0).normalized(); runs = [(p0, mid - t_ * (hh_ + 0.05)), (mid + t_ * (hh_ + 0.05), p1)]
      gc_, gt_ = mid, t_
    for q0, q1 in runs:
      sheet_grid([[q0 + V3((0, 0, zd + 0.06)), q0 + V3((0, 0, zd + 1.04))], [q1 + V3((0, 0, zd + 0.06)), q1 + V3((0, 0, zd + 1.04))]], gl, 0.02, 'balustrade')
      bar(q0 + V3((0, 0, zd + 1.1)), q1 + V3((0, 0, zd + 1.1)), 0.028, frame, sides=16)
    steel_tube(p0 + V3((0, 0, zd)), p0 + V3((0, 0, zd + 1.1)), 0.03, frame, sides=10)
  n_in = -V3((gc_.x, gc_.y, 0)).normalized()   # into the deck
  for sy in (-1, 1):   # gate posts (to the handrail), a leaf hung on each, swinging in 90 deg
    gp = gc_ + gt_ * (sy * hh_); steel_tube(gp + V3((0, 0, zd)), gp + V3((0, 0, zd + 1.15)), 0.045, frame, sides=12)
    ax_ = gc_ + gt_ * (sy * (hh_ - 0.045 - 0.006 - 0.02)); tip_ = gc_ + gt_ * (sy * 0.025); n0_ = len(parts)   # hinge stile axis; meeting stile
    for c_, top_ in ((ax_, 1.1), (tip_, 1.1)): steel_tube(c_ + V3((0, 0, zd + 0.06)), c_ + V3((0, 0, zd + top_)), 0.02, frame, sides=10)
    for z_ in (0.045, 1.08): steel_tube(ax_ + V3((0, 0, zd + z_)), tip_ + V3((0, 0, zd + z_)), 0.02, frame, sides=10)   # bottom rail low: it meets the floor stop (13 Dec)
    for z_ in (0.25, 0.95): steel_tube(ax_ + V3((0, 0, zd + z_ - 0.05)), ax_ + V3((0, 0, zd + z_ + 0.05)), 0.024, frame, sides=12)   # hinge knuckles
    ga_, gb_ = ax_ - gt_ * (sy * 0.012), tip_ + gt_ * (sy * 0.012)
    sheet_grid([[ga_ + V3((0, 0, zd + 0.11)), ga_ + V3((0, 0, zd + 1.07))], [gb_ + V3((0, 0, zd + 0.11)), gb_ + V3((0, 0, zd + 1.07))]], gl, 0.012, 'gate_glass')
    rot_ = 90.0 if (V3((0, 0, 1)).cross(-gt_ * sy)).dot(n_in) > 0 else -90.0   # the sign that swings the leaf in
    mover('dock_gate_%s' % ('a' if sy > 0 else 'b'), n0_, kind='door', pivot=tuple(ax_ + V3((0, 0, zd))), axis=(0, 0, 1), open_deg=rot_)
  # gate stop: a steel block on the deck at the meeting stiles, sky side, that both leaves shut against (door frame tests
  # 12 Dec: pushed past shut, the leaves swung on out over the drop with nothing to meet; a gate at an edge stops at shut)
  # 13 Dec walk test: a 13 cm block in the gateway was a sill nobody could walk over upright; real floor stops are low humps
  gs_ = gc_ - n_in * 0.04; panel(V3((gs_.x, gs_.y, zd + 0.018)), (0.03, 0.16, 0.042), frame, yaw=math.atan2(gt_.y, gt_.x) - math.pi / 2, bevel=0.3)
  panel(gc_ + n_in * 0.38 + V3((0, 0, zd - 0.02)), (0.5, gw, 0.03), lens, yaw=gate_a, bevel=0.2)
  feat('dock_gate', 'openable', gc_ + gt_ * hh_ + V3((0, 0, zd + 0.6)), hinge=[0, 0, 1], does='gate to the sky-tram dock: swings in when a cabin is coupled, closes itself')
  bo_ = gc_ + n_in * 0.48; USE.append(('board', bo_.x, bo_.y, zd))
  # benches and planters on a ring, lamp posts between them, a wayfinding screen by the gate
  for k in range(4):
    a_ = math.pi / 4 + k * math.pi / 2; c_ = V3((R * 0.55 * math.cos(a_), R * 0.55 * math.sin(a_), zd)); t_ = V3((-math.sin(a_), math.cos(a_), 0))
    panel(c_ + V3((0, 0, 0.45)), (2.2, 2.2, 0.9), fascia, yaw=a_, bevel=0.03); panel(c_ + V3((0, 0, 0.86)), (2.0, 2.0, 0.06), soil, yaw=a_, bevel=0.05)   # planter
    for q_, (sh_, hh_) in enumerate((('shrub_0%d_bl.glb' % (1 + k % 4), 1.9), ('shrub_0%d_bl.glb' % (1 + (k + 2) % 4), 1.4), ('fern_02_bl.glb', 0.7))):   # planted: real scanned shrubs
      plant(sh_, c_ + V3((0.45 * math.cos(a_ + 2.1 * q_), 0.45 * math.sin(a_ + 2.1 * q_), 0.88)), hh_, yaw=a_ * 3 + q_)
    for sg in (-1, 1):   # a bench each side of the planter, slatted hardwood on steel
      b_ = c_ + t_ * sg * 2.0
      for q in range(4): panel(b_ + V3((0, 0, 0.44)) + V3((math.cos(a_), math.sin(a_), 0)) * (-0.2 + 0.133 * q), (0.11, 1.8, 0.04), wood, yaw=a_, bevel=0.2)   # four slats
      for e_ in (-0.75, 0.75): panel(b_ + V3((0, 0, 0.21)) + t_ * e_, (0.45, 0.06, 0.42), frame, yaw=a_, bevel=0.2)
      USE.append(('sit', b_.x, b_.y, zd + 0.46))
    a2_ = a_ + math.pi / 4; lp = V3((R * 0.8 * math.cos(a2_), R * 0.8 * math.sin(a2_), zd)); ri_ = V3((-math.cos(a2_), -math.sin(a2_), 0))   # head on a short arm over the deck
    steel_tube(lp, lp + V3((0, 0, 3.6)), 0.055, frame, sides=12); steel_tube(lp + V3((0, 0, 3.55)), lp + ri_ * 0.6 + V3((0, 0, 3.62)), 0.03, frame, sides=8)
    hp_ = lp + ri_ * 0.75; panel(hp_ + V3((0, 0, 3.62)), (0.5, 0.2, 0.08), frame, yaw=a2_, bevel=0.2); panel(hp_ + V3((0, 0, 3.56)), (0.42, 0.14, 0.04), lens, yaw=a2_, bevel=0.2)
    feat('lamp_%d' % k, 'light', hp_ + V3((0, 0, 3.5)), dir=V3((0, 0, -1)), colour=[1.0, 0.92, 0.8], lumens=3000, source='led', tags=['light', 'lamp'])
  ws = gc_ + n_in * 1.48 - gt_ * (gw / 2 + 1.2) + V3((0, 0, zd)); steel_tube(ws, ws + V3((0, 0, 1.2)), 0.05, frame, sides=12)   # by the gate, facing the deck
  panel(ws + V3((0, 0, 1.55)), (0.08, 0.9, 0.7), frame, yaw=gate_a, bevel=0.1); panel(ws + n_in * 0.05 + V3((0, 0, 1.55)), (0.03, 0.82, 0.62), screen, yaw=gate_a, bevel=0.1)
  feat('wayfinding', 'light', ws + n_in * 0.08 + V3((0, 0, 1.55)), dir=n_in, colour=[0.9, 0.95, 1.0], lumens=200, source='screen', tags=['screen'], does='next cabin, routes, the time')
  USE.append(('walk', 0.0, 0.0, zd)); USE.append(('look', -R + 0.8, 0.0, zd)); USE.append(('hold', -R + 0.4, 0.0, zd + 1.0))


# ------------------------------------------------------------------------------------------------------ sky-tram dock
def skydock():
  """Highward sky-tram dock platform (original design; real types: cable-car station platforms and metro platform
  screen doors). A cast-stone platform with a tactile edge strip, a glass screen-door line along the dock edge whose
  sliding leaves line up with the cabin's doors, a steel header with door lights, a glass canopy on steel columns,
  a bench and a departures screen. Door widths, canopy headroom and the edge gap are checked in physics.py."""
  Lp, Wp, zp = F['plat_l'], F['plat_w'], F['plat_z']; ye = -Wp / 2   # dock edge on -y
  stone = _mat('hw_caststone', None, 'smooth_concrete_floor', 1.0, target=(0.17, 0.165, 0.15), contrast=0.9, rough=0.75)   # weathered concrete plinth: 0.28 read chalk-white in sun and lit the ground band under it (paste contact -8%, hw9b)
  pave = _mat('hw_floor', None, 'terrazzo_tiles', 1.2, target=tuple(F.get('floor', (0.21, 0.185, 0.15))), contrast=0.8, rough=0.6)   # platform floor as dark as its plinth sides: tops read x0.69 brighter than sides vs real x0.20 (hw10c); warmer: tops lost colour vs the control (sat x0.72 vs x1.00) and object luma 0.15 < 0.16 (hw14a)
  tact = _mat('hw_tactile', None, 'anti_slip_concrete', 1.0, target=(0.45, 0.33, 0.05), contrast=0.7, rough=0.7)
  steel = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  paint = _mat('hw_dock_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.05, 0.05, 0.055))), contrast=0.15, rough=0.4, smooth=True)
  wood = _mat('hw_bench_wood', None, 'rough_wood', 1.0, target=(0.12, 0.08, 0.05), contrast=0.8, rough=0.6)
  screen = _mat('hw_screen', None, 'rubber_tiles', 6.0, target=(0.01, 0.012, 0.014), contrast=0.0, rough=0.08, smooth=True)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat('hw_glass_screen', (0.9, 0.92, 0.92), 0.02)
  kick = _mat('hw_kick_panel', None, 'blue_metal_plate', 1.5, target=tuple(F.get('kick', (0.42, 0.41, 0.37))), contrast=0.15, rough=0.45, smooth=True)   # painted steel base band   # platform screens: low-iron glass, near neutral (default tint read green through stacked panes, hw10e)
  panel(V3((0, 0, zp / 2 - 0.03)), (Lp, Wp, zp - 0.06), stone, bevel=0.02); tg0_ = 0.008 if F.get('tile_m') else 0.0
  if tg0_: pave = _mat('hw_grout', None, 'smooth_concrete_floor', 1.0, target=(0.09, 0.088, 0.083), contrast=0.6, rough=0.8)   # tiled: the slab top is the grout bed, 8 mm down
  panel(V3((0, 0, zp - 0.03 - tg0_ / 2)), (Lp, Wp, 0.06 - tg0_), pave, bevel=0.05)
  if F.get('tile_m'):   # 14 Dec: real platforms are laid in large tiles with visible joints (a plain slab read as a render): the slab top drops 8 mm as dark grout and tiles sit in it 6 mm apart (lod welds at 3.6 mm)
    tile = _mat('hw_floor_tile', None, 'terrazzo_tiles', 2.0, target=tuple(F.get('floor', (0.21, 0.185, 0.15))), contrast=0.8, rough=0.45)
    tm_, tg_ = F["tile_m"], 0.006; nx_ = int(round(Lp / tm_)) | 1   # odd count: a tile, not a joint, at x 0 (physics measures the platform top there)
    yr_ = [(ye + 0.02, ye + 0.44)] + [(ye + 1.06 + tm_ * k, min(Wp / 2 - 0.02, ye + 1.06 + tm_ * (k + 1))) for k in range(int((Wp - 1.07) / tm_ + 0.999))]
    for y0_, y1_ in yr_:
      if y1_ - y0_ < 0.1: continue
      for i_ in range(nx_):
        x0_ = -Lp / 2 + Lp * i_ / nx_
        bpy.ops.mesh.primitive_cube_add(size=1, location=V3((x0_ + Lp / nx_ / 2, (y0_ + y1_) / 2, zp - 0.004))); o_ = bpy.context.object   # square-cut (a bevel on a big flat face shades as a pillow: craft smooths by angle)
        o_.scale = (Lp / nx_ - tg_, y1_ - y0_ - tg_, 0.008); bpy.ops.object.transform_apply(scale=True); log_uv(o_); finish(o_, tile)
  panel(V3((0, ye + 0.75, zp + 0.003 - tg0_ / 2 - (0.001 if tg0_ else 0))), (Lp - 0.2, 0.6, 0.012 + tg0_ - (0.002 if tg0_ else 0)), tact, bevel=0.2)   # tiled: stands on the grout bed   # tactile warning strip behind the screen line
  # screen-door line 0.35 m in from the edge: fixed glass panes, two door pairs at the cabin's door positions
  ys = ye + 0.35; hdr = zp + 2.2; dw = F.get('door_w', 1.7)
  # berths (13 Dec): real station platforms are long rows of door units (a 12 m one-door stop matched no real photo set:
  # rank 0). doors_x are the doors of ONE cabin (cross_check ties them to the built tram); berths_x repeats that cabin
  # stop along the platform
  berths = F.get('berths_x', [0.0]); doors = [b + d for b in berths for d in F.get('doors_x', [-2.6, 2.6])]
  # walk test 12 Dec: the line stopped 10 cm short of each platform end, so a person could walk round its end onto the
  # 35 cm strip at the dock edge with the doors shut. It now runs to end posts flush with the platform ends.
  xs = [-Lp / 2 + 0.08] + [e for d in doors for e in (d - dw / 2 - 0.08, d + dw / 2 + 0.08)] + [Lp / 2 - 0.08]
  for e_ in (-1, 1): panel(V3((e_ * (Lp / 2 - 0.04), ys, (zp + hdr) / 2)), (0.08, 0.12, hdr - zp), steel, bevel=0.15)   # end posts
  for i in range(0, len(xs), 2):
    x0, x1 = xs[i], xs[i + 1]; n_ = max(1, int((x1 - x0) / 1.4 + 0.5))
    for k in range(n_):
      gm_ = 0.035 if F.get('mullions') else 0.01   # 14 Dec: real screen-door lines are framed units (steel mullion between fixed panes)
      a_, b_ = x0 + (x1 - x0) * k / n_ + (gm_ if k else 0.01), x0 + (x1 - x0) * (k + 1) / n_ - (gm_ if k < n_ - 1 else 0.01)
      if F.get('mullions') and k: panel(V3((x0 + (x1 - x0) * k / n_, ys, (zp + hdr) / 2)), (0.05, 0.1, hdr - zp), steel, bevel=0.15)   # mullion, 1 cm clear of each pane edge
      sheet_grid([[V3((a_, ys, zp + 0.05)), V3((a_, ys, hdr - 0.02))], [V3((b_, ys, zp + 0.05)), V3((b_, ys, hdr - 0.02))]], gl, 0.02, 'screen_pane')
      if F.get('kick_h'): panel(V3(((a_ + b_) / 2, ys + 0.03, zp + 0.06 + F['kick_h'] / 2)), (b_ - a_ - 0.01, 0.03, F['kick_h']), kick, bevel=0.2)   # solid base band on the platform side of the fixed pane
  # door leaves stowed open behind the fixed panes, posts either side, a light over each door. Door tests 12 Dec: the
  # leaves were loose glass sheets 5 cm under the header with nothing to hang from and a 2 cm slot between them. Now
  # each is a frameless glass leaf on a stainless top bar that hangs from a rail under the header by two rollers (3 mm
  # off it) on plates on the platform side; rail brackets drop from the header on the track side; the pair meets seal to
  # seal (6 mm), laps the posts and stops on a rubber end stop when stowed.
  yl = ys + 0.09; zlt = hdr - 0.1; zrl = zlt + 0.03; rr_ = 0.012; rq_ = 0.02   # leaf plane, leaf top, rail centre, radii
  e0_, e1_, sl_ = 0.003, dw / 2 + 0.02, dw / 2 + 0.117   # meeting edge, outer edge (behind the post) and travel when shut
  for d in doors:
    for sg in (-1, 1):
      panel(V3((d + sg * (dw / 2 + 0.04), ys, (zp + hdr) / 2)), (0.08, 0.12, hdr - zp), steel, bevel=0.15)
      n0_ = len(parts)   # leaf: its own node, stowed open, slides shut over the opening (motion_check at 60 fps)
      def lx(a): return d + sg * (a + sl_)   # leaf-local run out from the door centre, built stowed (open)
      sheet_grid([[V3((lx(e0_ + 0.01), yl, zp + 0.06)), V3((lx(e0_ + 0.01), yl, zlt - 0.04))], [V3((lx(e1_), yl, zp + 0.06)), V3((lx(e1_), yl, zlt - 0.04))]], gl, 0.02, 'door_leaf')
      panel(V3(((lx(e0_ + 0.006) + lx(e1_)) / 2, yl, zlt - 0.03)), (e1_ - e0_ - 0.006, 0.036, 0.06), steel, bevel=0.2)   # top bar (faces 8 mm off the glass: lod welds at up to 4 mm, 2 mm folded them coplanar on the 36 m dock)
      panel(V3((lx(e0_ + 0.006), yl, (zp + 0.06 + zlt) / 2)), (0.012, 0.036, zlt - zp - 0.06), steel, bevel=0.3)   # seal edge
      for hx_ in (0.15, e1_ - 0.15):
        hc_ = V3((lx(hx_), yl, 0)); zq_ = zrl + rr_ + rq_ + 0.003
        panel(hc_ + V3((0, 0.025, zlt + 0.04)), (0.04, 0.01, 0.1), steel, bevel=0.2)   # hanger plate (platform side)
        bar(hc_ + V3((0, -0.007, zq_)), hc_ + V3((0, 0.007, zq_)), rq_, steel, sides=16)   # roller
        bar(hc_ + V3((0, 0, zq_)), hc_ + V3((0, 0.025, zq_)), 0.009, steel, sides=8)       # axle (r 9 mm: lod welds at size x 1e-4 = 3.6 mm on the 36 m dock and folded the 5 mm axle flat)
      mover('screen_door_%d_%s' % (doors.index(d), 'r' if sg > 0 else 'l'), n0_, kind='door', pivot=(d, yl, zrl), axis=(0, 0, 1), open_deg=0, rest='open', slide=(-sg * sl_, 0, 0))
      xe_ = d + sg * (sl_ + e1_ - 0.15 + rq_ + 0.012)   # rubber end stop just past the outer roller when stowed
      panel(V3((xe_ + sg * 0.02, yl + 0.008, zrl + 0.025)), (0.04, 0.04, 0.05), paint, bevel=0.3)
    ext_ = sl_ + e1_ - 0.15 + rq_ + 0.052   # the rail runs out to the end stops
    bar(V3((d - ext_, yl, zrl)), V3((d + ext_, yl, zrl)), rr_, steel, sides=12)   # rail under the header
    for xb_ in (d - 1.3, d - 0.5, d + 0.5, d + 1.3):   # brackets from the header down to the rail's track side
      panel(V3((xb_, yl - 0.02, (zrl + hdr) / 2 + 0.004)), (0.04, 0.016, hdr - zrl + 0.008), steel, bevel=0.2)
    panel(V3((d, ys + 0.075, hdr + 0.1)), (0.6, 0.02, 0.06), lens, bevel=0.3)   # 5 mm proud of the header face (flush = coplanar)
    feat('door_light_%d' % doors.index(d), 'light', V3((d, ys + 0.09, hdr + 0.1)), dir=V3((0, 1, -0.3)), colour=[0.4, 1.0, 0.5], lumens=120, source='led', tags=['light'], does='green when the cabin is coupled and the doors may open')
    feat('screen_door_%d' % doors.index(d), 'openable', V3((d + dw / 2 + 0.6, ys + 0.09, zp + 1.0)), hinge='slide', does='slides open with the cabin door')
    USE.append(('board', d, ys - 0.2, zp))
  panel(V3((0, ys, hdr + 0.14)), (Lp, 0.16, 0.28), paint, bevel=0.1)   # header, end to end
  if F.get('band'):   # coloured line band along the platform face of the header (real lines colour-code their screen doors)
    bnd_ = _mat('hw_line_band', None, 'blue_metal_plate', 1.5, target=tuple(F['band']), contrast=0.1, rough=0.4, smooth=True)
    panel(V3((0, ys + 0.08, hdr + 0.21)), (Lp - 0.1, 0.024, 0.09), bnd_, bevel=0.2)   # faces 12 mm either side of the header face, above the door lights
  # canopy: steel columns at the back, cantilevered glass roof over the platform
  zc = zp + F.get('canopy_h', 3.1); yb = Wp / 2 - 0.4
  nc_ = max(4, int(round((Lp - 2.0) / 5.0)) + 1); xc_ = [-Lp / 2 + 1.0 + (Lp - 2.0) * k / (nc_ - 1) for k in range(nc_)]   # a column every ~5 m
  for x_ in xc_:
    steel_tube(V3((x_, yb, zp)), V3((x_, yb, zc)), 0.09, paint, sides=16)
    steel_tube(V3((x_, yb, zc)), V3((x_, ye + 0.2, zc + 0.15)), 0.06, paint, sides=12)
  bx_ = [-Lp / 2 + 0.2] + [(xc_[k] + xc_[k + 1]) / 2 for k in range(nc_ - 1)] + [Lp / 2 - 0.2]   # glass in bays, seams between columns
  for k in range(len(bx_) - 1):
    a_, b2_ = bx_[k] + (0.01 if k else 0), bx_[k + 1] - (0.01 if k < len(bx_) - 2 else 0)
    sheet_grid([[V3((a_, yb + 0.2, zc + 0.08)), V3((a_, ye + 0.15, zc + 0.23))], [V3((b2_, yb + 0.2, zc + 0.08)), V3((b2_, ye + 0.15, zc + 0.23))]], gl, 0.024, 'canopy_glass')
  for k in range(len(bx_) - 2): panel(V3((bx_[k + 1], (yb + 0.2 + ye + 0.15) / 2, zc + 0.155 + 0.03)), (0.05, yb + 0.05 - ye, 0.03), paint, bevel=0.2)   # glazing bar over each seam
  # bench and a departures screen at the back
  for i_, bb_ in enumerate(berths):   # every berth: a bench and a departures screen at the back
    b_ = V3((bb_ - 1.2, yb - 0.35, zp))
    for q in range(4): panel(b_ + V3((0, -0.2 + 0.133 * q, 0.44)), (2.0, 0.11, 0.04), wood, bevel=0.2)
    for e_ in (-0.8, 0.8): panel(b_ + V3((e_, 0, 0.21)), (0.06, 0.45, 0.42), steel, bevel=0.2)
    USE.append(('sit', b_.x, b_.y, zp + 0.46))
    ds = V3((bb_ + 2.0, yb - 0.1, zp)); steel_tube(ds, ds + V3((0, 0, 1.3)), 0.05, paint, sides=12)
    panel(ds + V3((0, 0, 1.65)), (1.0, 0.08, 0.7), paint, bevel=0.1); panel(ds + V3((0, -0.05, 1.65)), (0.92, 0.03, 0.62), screen, bevel=0.1)
    feat('departures' + ('_%d' % i_ if i_ else ''), 'light', ds + V3((0, -0.08, 1.65)), dir=V3((0, -1, 0)), colour=[0.9, 0.95, 1.0], lumens=200, source='screen', tags=['screen'], does='next cabins, times, platform')
  USE.append(('walk', 0.0, 0.3, zp)); USE.append(('wait', 0.5, 0.6, zp)); USE.append(('look', 0.0, ys - 0.0 + 0.5, zp))


# ----------------------------------------------------------------------------------------------------- escape glider
def hangglider():
  """Highward escape glider (original design; real type: a flex-wing hang glider): aluminium keel, leading edges and
  crossbar, kingpost with top wires, a triangular control frame, a billowed sail and a prone harness. Highward keeps
  them in racks at plaza edges for the fall. Stall speed, wing loading and glide ratio are checked in physics.py."""
  b = F['span_m']; c0 = F['root_chord_m']; nose = math.radians(F.get('nose_deg', 125)); zk = F.get('keel_z', 1.75)
  alu = _mat('hw_alu', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.35, smooth=True)
  sail = _mat('hw_sail', None, 'rough_linen', 2.0, target=tuple(F.get('sail', (0.5, 0.42, 0.08))), contrast=0.25, rough=0.7)
  dark = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  harn = _mat('hw_harness', None, 'rough_linen', 3.0, target=(0.05, 0.06, 0.07), contrast=0.5, rough=0.8)
  xn = c0 * 0.5; half = nose / 2; le = b / 2 / math.sin(half)   # nose forward (+x); leading edges swept back
  tips = [V3((xn - le * math.cos(half), sy * b / 2, zk + 0.25)) for sy in (-1, 1)]
  steel_tube(V3((xn, 0, zk)), V3((xn - c0, 0, zk)), 0.025, alu, sides=10)   # keel
  for t_ in tips: steel_tube(V3((xn, 0, zk)), t_, 0.028, alu, sides=10)
  xc = xn - le * math.cos(half) * 0.48; steel_tube(V3((xc, -b * 0.24, zk + 0.06)), V3((xc, b * 0.24, zk + 0.06)), 0.03, alu, sides=10)   # crossbar
  xa = xn - 0.55 * c0   # hang point / control-frame apex near the centre of mass
  kp = V3((xa, 0, zk + 1.1)); steel_tube(V3((xa, 0, zk)), kp, 0.02, alu, sides=8)
  for t_ in tips + [V3((xn, 0, zk)), V3((xn - c0, 0, zk))]: steel_tube(kp, t_, 0.003, dark, sides=4)   # top wires
  # control frame: two downtubes to a base bar, wires to nose and tail
  bb = [V3((xa + 0.3, sy * 0.7, zk - 1.45)) for sy in (-1, 1)]; ap = V3((xa, 0, zk))
  for p_ in bb: steel_tube(ap, p_, 0.02, alu, sides=8)
  steel_tube(bb[0], bb[1], 0.022, alu, sides=8); panel((bb[0] + bb[1]) / 2, (0.08, 0.5, 0.05), dark, bevel=0.3)
  for p_ in bb:
    for t_ in tips + [V3((xn, 0, zk)), V3((xn - c0, 0, zk))]: steel_tube(p_, t_, 0.002, dark, sides=4)
  feat('control_bar', 'control', (bb[0] + bb[1]) / 2, reach_from='fly', tags=['control', 'stick'], does='push out to slow and climb, pull in to speed up, shift to turn')
  # sail: from the leading edges back to a trailing edge with billow, a little sag between battens
  # real sails are panelled: a white leading-edge pocket (mylar insert) round the front, the coloured body behind it, a
  # pale trailing-edge hem; one flat colour over the whole wing read as a toy (CPU pre-check saturation z +2.5)
  le_c = _mat('hw_sail_le', None, 'rough_linen', 2.0, target=tuple(F.get('sail_le', (0.62, 0.62, 0.6))), contrast=0.2, rough=0.6)
  # 14 Dec (field shot read as a flat board): real flex wings billow (cloth sags 0.2-0.3 m between the tubes), wash out
  # at the tips (trailing edge rises) and the trailing edge scallops between battens; the LE pocket is a narrow band
  vs_ = [0.0, 0.09] + [0.09 + (0.955 - 0.09) * k / 6 for k in range(1, 7)] + [1.0]   # chord stations: LE pocket | body | hem
  bil_ = F.get('billow_m', 0.28); wo_ = F.get('washout_m', 0.3)
  def srow(u, v):
    y_ = -b / 2 + b * u; ay = abs(y_) / (b / 2); sc_ = 0.07 * c0 * abs(math.sin(8 * math.pi * u)) * (1 - 0.5 * ay)   # scallop
    xl = xn - (le * math.cos(half)) * ay; xt = xn - c0 - (0.2 * c0) * ay ** 1.5 + sc_ * v ** 3; zl = zk + 0.25 * ay + 0.02
    return V3((xl + (xt - xl) * v, y_, zl - bil_ * math.sin(math.pi * min(1.0, v * 1.15)) * (1 - ay ** 2) * min(1.0, 5 * ay) + wo_ * ay * v ** 1.5 - 0.05 * v))
  us_ = [i / 32 for i in range(33)]
  for (v0_, v1_), m_, nm_ in (((0, 1), le_c, 'sail_le'), ((1, 7), sail, 'sail'), ((7, 8), le_c, 'sail_hem')):   # strips share edges, never overlap
    sheet_grid([[srow(u, vs_[j]) for j in range(v0_, v1_ + 1)] for u in us_], m_, 0.004, nm_)
  for i in (2, 4, 6, 8, 10, 12, 14):   # top-surface battens: shaped tubes in sleeves, a darker line each
    u = i / 16
    for v0b_ in (0.1, 0.3, 0.5, 0.7): steel_tube(srow(u, v0b_) + V3((0, 0, 0.008)), srow(u, v0b_ + 0.2) + V3((0, 0, 0.008)), 0.006, dark, sides=4)   # follows the billowed sail in four pieces
  # prone harness hanging from the hang point
  hp = V3((xa - 0.05, 0, zk - 0.95)); steel_tube(V3((xa, 0, zk)), hp, 0.008, dark, sides=4)
  g2_ = [[hp - V3((0.1, 0, 0.18)) + V3((-0.85 + 1.7 * u, 0.21 * (0.6 + 0.4 * math.sin(math.pi * u)) * math.cos(a_), 0.13 * (0.6 + 0.4 * math.sin(math.pi * u)) * math.sin(a_))) for a_ in [2 * math.pi * q / 12 for q in range(13)]] for u in [k / 8 for k in range(9)]]
  sheet_grid(g2_, harn, 0.004, 'harness')   # a fabric pod, not a solid block (weighed as equipment)
  feat('harness_belt', 'control', hp - V3((0.1, 0, 0.05)), reach_from='fly', tags=['seat_belt'], does='leg and chest straps; carabiner to the hang loop')
  feat('reserve_chute', 'control', hp - V3((-0.55, 0, 0.2)), reach_from='fly', tags=['handle'], does='throw handle for the reserve parachute')
  USE.append(('fly', hp.x - 0.1, 0.0, hp.z)); USE.append(('carry', xc, 0.0, zk - 0.2)); USE.append(('hold', bb[0].x, 0.0, bb[0].z))
  for p_ in bb: panel(p_ - V3((0, 0, 0.07)), (0.12, 0.12, 0.06), dark, bevel=0.3)   # base bar wheels-off pads: it stands on its base bar and nose
  # at rest a flex wing sits on its base bar with the nose down on the ground (left level it would tip back onto its
  # keel): pitch everything about the base-bar pads until the nose touches
  pv = V3((bb[0].x, 0, bb[0].z - 0.1)); nz = V3((xn, 0, zk)) - pv; ph = math.atan2(nz.z + 0.008, nz.x)   # nose tubes (r 25-28 mm) just touch
  Mp = mathutils.Matrix.Translation(pv) @ mathutils.Matrix.Rotation(ph, 4, 'Y') @ mathutils.Matrix.Translation(-pv)
  bpy.context.view_layer.update()
  for o in parts: o.matrix_world = Mp @ o.matrix_world
  feat_xf(Mp)


# ------------------------------------------------------------------------------------------------------------- lift cell
def liftcell():
  """one lift-mineral vacuum cell (original design): the hexagonal module every Highward hull, keel and plaza is packed
  with, shown as a spare in its steel ground-handling cradle. The cell wall is the invented lift mineral (sealed pale
  ceramic look) and carries itself: no frame inside, a stainless evacuation valve boss on top, a stamped ID plate. The
  cradle is real: two steel channel rails, cross bearers, rubber saddle pads and two ratchet webbing straps that hold the
  cell down, because a vacuum cell is lighter than the air it displaces. physics.py checks the cell floats (lift >= its
  own mass + 5 %) and that the cradle outweighs its pull with a 1.5 margin, so a parked spare never drifts off."""
  R = F['cell_r']; h = F['cell_h']; zc = F.get('cradle_h', 0.155)   # R: across corners / 2 (hexagon side)
  skin = _mat('hw_cellskin', None, 'smooth_concrete_floor', 0.4, target=tuple(F.get('skin', (0.26, 0.25, 0.235))), contrast=0.12, rough=0.5, smooth=True)
  steel = _mat('hw_cradle_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.18, 0.14, 0.03))), contrast=0.25, rough=0.45, smooth=True)
  frame = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  dark = _mat('hw_trim', None, 'rubber_tiles', 4.0, target=(0.03, 0.03, 0.032), contrast=0.3, rough=0.6)
  web = _mat('hw_webbing', None, 'rough_linen', 3.0, target=(0.4, 0.22, 0.03), contrast=0.4, rough=0.8)
  # the cell: a hexagonal prism with softened edges (a 6-sided revolve: corners on +-x), standing on its end
  e_ = 0.04
  revolve(V3((0, 0, zc)), [(0.0, 0.0), (R - e_, 0.0), (R, e_), (R, h - e_), (R - e_, h), (0.0, h)], skin, n=6, name='cell')
  zt = zc + h
  bar(V3((0, 0, zt - 0.005)), V3((0, 0, zt + 0.035)), 0.05, frame, sides=16)    # evacuation valve boss
  bar(V3((0, 0, zt + 0.035)), V3((0, 0, zt + 0.05)), 0.022, dark, sides=12)     # sealed cap
  feat('valve_port', 'control', V3((0, 0, zt + 0.05)), does='evacuation valve: the cell is pumped down and sealed here; open it and the cell fills and stops lifting')
  ap_ = R * math.sqrt(3) / 2   # apothem: the flat faces on +-y
  panel(V3((0, -ap_ - 0.002, zc + 1.2)), (0.24, 0.006, 0.08), frame, bevel=0.3)   # stamped ID plate, 2 mm proud of the face
  # cradle: two channel rails along x, cross bearers, rubber saddle pads under the cell's end face
  Lr = 2 * R + 0.3
  for sy in (-1, 1):
    y_ = sy * 0.62
    panel(V3((0, y_, 0.05)), (Lr, 0.1, 0.1), steel, bevel=0.1)   # rail
  for sx in (-1, 1):
    panel(V3((sx * (Lr / 2 - 0.08), 0, 0.12)), (0.1, 1.44, 0.04), steel, bevel=0.1)   # cross bearer on the rails
    for sy in (-1, 1): panel(V3((sx * 0.55, sy * 0.62, 0.1 + (zc - 0.1) / 2 + 0.0025)), (0.22, 0.12, zc - 0.1 - 0.005 + 0.01), dark, bevel=0.2)   # saddle pad
  # ratchet straps: up from a rail anchor, over the top across the flats, down to the other rail
  for sx in (-0.45, 0.45):
    t_ = 0.004; w_ = 0.05; yo = ap_ + 0.004
    pts = [(sx, -0.62, 0.1), (sx, -yo, zc + 0.3), (sx, -yo, zt + 0.004), (sx, yo, zt + 0.004), (sx, yo, zc + 0.3), (sx, 0.62, 0.1)]
    # one continuous closed strap (a single body from rail to rail: it is cradle, not cell): width along x, thickness
    # along the local normal, the normal averaged at each bend so the strap wraps the corners
    P_ = [V3(q) for q in pts]; N_ = []
    for k in range(len(P_)):
      ns = [((P_[j + 1] - P_[j]).cross(V3((1, 0, 0)))).normalized() for j in (k - 1, k) if 0 <= j < len(P_) - 1]
      N_.append((sum(ns, V3((0, 0, 0))) / len(ns)).normalized())
    bm = bmesh.new(); rows = []
    for p_, n_ in zip(P_, N_):
      rows.append([bm.verts.new(p_ + V3((dx_ * w_ / 2, 0, 0)) + n_ * dn_ * t_ / 2) for dx_, dn_ in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for k in range(len(rows) - 1):
      for q in range(4): bm.faces.new((rows[k][q], rows[k][(q + 1) % 4], rows[k + 1][(q + 1) % 4], rows[k + 1][q]))
    bm.faces.new(rows[0][::-1]); bm.faces.new(rows[-1]); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new('strap'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('strap', me); bpy.context.collection.objects.link(o); me.uv_layers.new(); log_uv(o); finish(o, web)
    panel(V3((sx, -yo - 0.02, zc + 0.6)), (0.07, 0.03, 0.12), frame, bevel=0.3)   # ratchet buckle
    feat('tie_down_%s' % ('fwd' if sx > 0 else 'aft'), 'control', V3((sx, -yo - 0.035, zc + 0.6)), tags=['tie_down'], does='ratchet strap: holds the cell down in its cradle; release both and the cell rises')
  if F.get('frame'):
    # 14 Dec: a box frame round the cradle, as tank containers are carried (the bare cell on two rails read as a fridge on
    # a pallet: realness -5.9 vs tank-container photos). Corner castings, four posts, top and bottom side/end members,
    # every member 5 mm clear of the castings and rails (never flush). It is cradle steel: weighed with the cradle.
    cx_, cy_, cs_, mw_ = Lr / 2 + 0.055 + 0.08, ap_ + 0.16, 0.16, 0.1; zt2 = zt + F.get('frame_over', 0.12)
    cast = [(sx_ * cx_, sy_ * cy_, z_) for sx_ in (-1, 1) for sy_ in (-1, 1) for z_ in (cs_ / 2, zt2 - cs_ / 2)]
    for c_ in cast: panel(V3(c_), (cs_, cs_, cs_), steel, bevel=0.15)   # corner casting
    for sx_ in (-1, 1):
      for sy_ in (-1, 1): panel(V3((sx_ * cx_, sy_ * cy_, zt2 / 2)), (mw_, mw_, zt2 - 2 * cs_ - 0.01), steel, bevel=0.1)   # post
    for z_ in (cs_ / 2, zt2 - cs_ / 2):
      for sy_ in (-1, 1): panel(V3((0, sy_ * cy_, z_)), (2 * cx_ - cs_ - 0.01, mw_, mw_ * 1.2), steel, bevel=0.1)   # side member
      for sx_ in (-1, 1): panel(V3((sx_ * cx_, 0, z_)), (mw_, 2 * cy_ - cs_ - 0.01, mw_ * 1.2), steel, bevel=0.1)   # end member
  USE.append(('inspect', 0.0, -ap_ - 0.8, 0.0)); USE.append(('release', 0.45, -ap_ - 0.4, 0.0))


# ----------------------------------------------------------------------------------------------------------- rope tower
def ropetower():
  """sky-tram rope tower (original design; real type: a tubular aerial-tramway tower). One tapered steel tube column on
  a concrete pad with holding-down bolts, a box crossarm on top carrying a rocking saddle for each of the two track
  ropes (rope stubs run out both ways), a grated maintenance ring with handrails round the head, a caged ladder up the
  column coming through the ring, an obstruction light. In Highward the lift hulls carry the cabins and the ropes only
  guide them: but the ropes are sized to CATCH a cabin if its hull's cells fail (physics.py), which is the Unmaking."""
  H = F['tower_h']; D0, D1 = F['col_d0'], F['col_d1']; yr = F['rope_y']; dr = F['rope_d_mm'] / 1000.0
  conc = _mat('hw_concrete', None, 'smooth_concrete_floor', 1.0, target=(0.3, 0.29, 0.27), contrast=0.7, rough=0.8)
  paint = _mat('hw_tower_paint', None, 'blue_metal_plate', 1.5, target=tuple(F.get('paint', (0.32, 0.33, 0.33))), contrast=0.2, rough=0.4, smooth=True)
  galv = _mat('hw_galvanised', None, 'metal_plate_02', 3.0, metal=1.0, target=(0.42, 0.43, 0.44), contrast=0.35, rough=0.45)
  rope = _mat('hw_rope', None, 'metal_plate_02', 3.0, metal=1.0, target=(0.3, 0.31, 0.32), contrast=0.4, rough=0.5)
  grate = _mat('hw_grating', None, 'anti_slip_concrete', 2.0, target=(0.2, 0.2, 0.2), contrast=0.6, rough=0.6)
  lens = _mat('hw_lens_red', None, 'metal_plate_02', 3.0, target=(0.5, 0.04, 0.03), contrast=0.05, rough=0.15, smooth=True)
  zf = 0.8
  panel(V3((0, 0, zf / 2)), (F['pad_w'], F['pad_w'], zf), conc, bevel=0.03)   # pad, top 0.8 m above grade
  zt = H - 1.0   # column top / crossarm underside
  if F.get('lattice'):
    # 13 Dec: real aerial-tramway towers (Sandia, Palm Springs, Tianmen) are LATTICE steel: four tapered legs, X-braced
    # faces, struts at each panel. D0/D1 are then the face widths at the pad and the head; legs on the corners.
    ld, lt_, np_ = F['leg_d'], F['leg_t'], F.get('panels', 8); bd = F.get('brace_d', 0.09)
    def cw(z): return D0 + (D1 - D0) * (z - zf) / (zt - zf)
    zs = [zf + 0.05 + (zt - zf - 0.05) * q / np_ for q in range(np_ + 1)]
    cor = [(1, 1), (-1, 1), (-1, -1), (1, -1)]
    def P(c, z): return V3((c[0] * cw(z) / 2, c[1] * cw(z) / 2, z))
    for c in cor:
      steel_tube(P(c, zf + 0.05), P(c, zt), ld / 2, galv, sides=12)
      bp_ = P(c, zf); panel(bp_ + V3((0, 0, 0.025)), (ld + 0.5, ld + 0.5, 0.05), galv, bevel=0.05)   # leg base plate
      for k in range(F.get('anchor', {}).get('bolts', 16) // 4):   # holding-down bolts round each leg's plate
        o_ = V3(((1 if k in (0, 3) else -1) * (ld / 2 + 0.15), (1 if k < 2 else -1) * (ld / 2 + 0.15), 0))
        bar(bp_ + o_ + V3((0, 0, 0.045)), bp_ + o_ + V3((0, 0, 0.056)), 0.045, galv, sides=16)
        bar(bp_ + o_ + V3((0, 0, 0.056)), bp_ + o_ + V3((0, 0, 0.096)), 0.036, galv, sides=6)
        bar(bp_ + o_ + V3((0, 0, 0.096)), bp_ + o_ + V3((0, 0, 0.125)), F.get('anchor', {}).get('bolt_d_mm', 36) / 2000, galv, sides=10)
    for f_ in range(4):
      c0, c1 = cor[f_], cor[(f_ + 1) % 4]
      for q in range(np_):
        za, zb = zs[q], zs[q + 1]
        steel_tube(P(c0, za), P(c1, za), bd / 2, galv, sides=8)   # strut
        steel_tube(P(c0, za), P(c1, zb), bd / 2.4, galv, sides=8)   # X bracing (the two diagonals cross 1 cm apart, never through)
        n_ = (P(c0, za) + P(c1, za)) / 2; n_.z = 0; n_ = n_.normalized() * 0.01 if n_.length else V3((0, 0, 0))
        steel_tube(P(c1, za) + n_, P(c0, zb) + n_, bd / 2.4, galv, sides=8)
      steel_tube(P(c0, zt), P(c1, zt), bd / 2, galv, sides=8)
    panel(V3((0, 0, zt - 0.06)), (D1 + 0.1, D1 + 0.1, 0.12), galv, bevel=0.1)   # head plate the crossarm bolts to
  else:
    bpr = D0 / 2 + 0.25; revolve(V3((0, 0, zf - 0.005)), [(0.0, 0.0), (bpr, 0.0), (bpr, 0.05), (0.0, 0.05)], galv, n=48, name='baseplate')
    for k in range(F.get('anchor', {}).get('bolts', 12)):   # holding-down bolts round the base plate: washer, nut, bolt end
      a_ = 2 * math.pi * (k + 0.5) / F.get('anchor', {}).get('bolts', 12); bp_ = V3((math.cos(a_) * (bpr - 0.1), math.sin(a_) * (bpr - 0.1), 0))
      bar(bp_ + V3((0, 0, zf + 0.04)), bp_ + V3((0, 0, zf + 0.051)), 0.05, galv, sides=16)   # washer seated 5 mm into the plate (never flush)
      bar(bp_ + V3((0, 0, zf + 0.051)), bp_ + V3((0, 0, zf + 0.091)), 0.04, galv, sides=6)
      bar(bp_ + V3((0, 0, zf + 0.091)), bp_ + V3((0, 0, zf + 0.12)), F.get('anchor', {}).get('bolt_d_mm', 36) / 2000, galv, sides=10)
    revolve(V3((0, 0, zf + 0.04)), [(0.0, 0.0), (D0 / 2, 0.0), (D1 / 2, zt - zf - 0.04), (0.0, zt - zf - 0.04)], paint, n=48, name='column')
    for z_ in [zf + 0.04 + (zt - zf) * q / 6 for q in range(1, 6)]:   # bolted splice flanges every sixth
      r_ = D0 / 2 + (D1 / 2 - D0 / 2) * (z_ - zf) / (zt - zf); revolve(V3((0, 0, z_ - 0.02)), [(r_ - 0.01, 0.0), (r_ + 0.06, 0.0), (r_ + 0.06, 0.04), (r_ - 0.01, 0.04)], paint, n=48, name='flange')
  # crossarm: a box beam across y carrying a saddle at each rope line
  wa = 2 * yr + 1.2
  panel(V3((0, 0, zt + 0.35)), (0.7, wa, 0.7), paint, bevel=0.05)
  zs_ = zt + 0.7 + 0.25   # rope centre over the saddle
  for sy in (-1, 1):
    y_ = sy * yr
    panel(V3((0, y_, zt + 0.7 + 0.06)), (0.5, 0.36, 0.12), galv, bevel=0.1)   # saddle pedestal
    pts = [V3((x_, y_, zs_ - dr / 2 - 0.03 - 0.06 * (x_ / 1.2) ** 2)) for x_ in [-1.2 + 2.4 * q / 16 for q in range(17)]]
    tube(pts, 0.05, galv, taper=0.0, seg=8, wide=1.0, tall=1.0)   # the saddle shoe: a curved steel shoe the rope lies in
    for sx in (-1, 1):   # rope stub out each way, sloping down in its catenary
      rp = [V3((sx * (0.0 + 6.0 * q / 12), y_, zs_ - 0.06 * (6.0 * q / 12 / 1.2) ** 2 * (1 if 6.0 * q / 12 <= 1.2 else 0) - (0.06 + 0.11 * (6.0 * q / 12 - 1.2)) * (0 if 6.0 * q / 12 <= 1.2 else 1))) for q in range(13)]
      tube(rp, dr / 2, rope, taper=0.0, seg=10, wide=1.0, tall=1.0)
    feat('saddle_%s' % ('port' if sy > 0 else 'starboard'), 'control', V3((0, y_, zs_)), tags=['saddle'], does='carries the track rope over the tower; the cabin carriage rolls over it')
  # maintenance ring round the head, 1.1 m rails, a toe board; ladder comes up through an opening on -x
  zr = zt - 0.05; Ro = (D1 * 0.71 + F['leg_d'] / 2 + 1.0) if F.get('lattice') else D1 / 2 + 1.1; hx0, hx1 = -Ro + 0.05, -D1 / 2 - 0.05; hy = 0.36
  for k in range(16):
    a0_, a1_ = 2 * math.pi * k / 16, 2 * math.pi * (k + 1) / 16
    rin_ = (D1 * 0.71 + F['leg_d'] / 2 + 0.03) if F.get('lattice') else (D1 / 2 + 0.03)   # lattice head: clear the corner legs
    pts_ = [rin_ * V3((math.cos(a0_), math.sin(a0_), 0)), Ro * V3((math.cos(a0_), math.sin(a0_), 0)), Ro * V3((math.cos(a1_), math.sin(a1_), 0)), rin_ * V3((math.cos(a1_), math.sin(a1_), 0))]
    if abs(math.atan2(math.sin((a0_ + a1_) / 2), math.cos((a0_ + a1_) / 2))) > math.pi - 0.2: continue   # the ladder opening at -x
    sheet_grid([[pts_[0] + V3((0, 0, zr)), pts_[3] + V3((0, 0, zr))], [pts_[1] + V3((0, 0, zr)), pts_[2] + V3((0, 0, zr))]], grate, 0.05, 'ring_grating')
  for k in range(16):   # posts + top and knee rails all round (the ladder cage closes the opening's sides)
    a_ = 2 * math.pi * k / 16; p_ = V3((math.cos(a_), math.sin(a_), 0)) * (Ro - 0.04)
    steel_tube(p_ + V3((0, 0, zr)), p_ + V3((0, 0, zr + 1.12)), 0.024, galv, sides=8)
  for zq in (0.55, 1.1):
    ring_ = [V3((math.cos(2 * math.pi * k / 48), math.sin(2 * math.pi * k / 48), 0)) * (Ro - 0.04) + V3((0, 0, zr + zq)) for k in range(49)]
    for q in range(48): steel_tube(ring_[q], ring_[q + 1], 0.022, galv, sides=8)
  USE.append(('stand', Ro - 0.5, 0.0, zr + 0.03)); USE.append(('inspect', Ro - 0.5, yr * 0.5, zr + 0.03))
  # ladder up the -x face: rails, rungs every 0.3 m, cage hoops from 2.3 m, through the opening to rail height
  lx = -(D0 / 2) - 0.25
  def lxz(z): return -(D0 / 2 + (D1 / 2 - D0 / 2) * (z - zf) / (zt - zf)) - F.get('ladder_off', 0.25)
  for sy in (-1, 1): steel_tube(V3((lxz(zf + 0.1), sy * 0.22, zf + 0.1)), V3((lxz(zr + 1.1), sy * 0.22, zr + 1.1)), 0.025, galv, sides=8)
  if F.get('lattice'):   # standoff brackets from the ladder rails to the face struts at every panel point
    for z_ in zs[1:-1]:
      for sy in (-1, 1): steel_tube(V3((lxz(z_) + 0.02, sy * 0.22, z_)), V3((lxz(z_) + F.get('ladder_off', 0.25) + 0.03, sy * 0.22, z_)), 0.02, galv, sides=6)
  z = zf + 0.3
  while z < zr: steel_tube(V3((lxz(z), -0.22, z)), V3((lxz(z), 0.22, z)), 0.012, galv, sides=6); z += 0.3
  for z in [zf + 2.3 + 1.0 * q for q in range(int((zr + 1.1 - zf - 2.3) / 1.0) + 1)]:
    cx_ = lxz(z) - 0.4; arc_ = [math.asin(0.22 / 0.4) + (2 * math.pi - 2 * math.asin(0.22 / 0.4)) * q / 12 for q in range(13)]
    pts = [V3((lxz(z), 0.22, z))] + [V3((cx_ - 0.4 * math.cos(a_) * -1, 0.4 * math.sin(a_), z)) for a_ in arc_] + [V3((lxz(z), -0.22, z))]
    for q in range(len(pts) - 1): steel_tube(pts[q], pts[q + 1], 0.01, galv, sides=5)
  feat('ladder', 'control', V3((lxz(zf + 1.5), 0, zf + 1.5)), tags=['ladder'], does='caged ladder up to the maintenance ring')
  USE.append(('climb', lxz(zf + 1.0) - 0.4, 0.0, zf))
  # obstruction light on a short mast over the crossarm
  steel_tube(V3((0, 0, zt + 0.7)), V3((0, 0, H - 0.1)), 0.03, galv, sides=8); panel(V3((0, 0, H - 0.06)), (0.12, 0.12, 0.12), lens, bevel=0.4)
  feat('obstruction_light', 'light', V3((0, 0, H - 0.06)), dir=V3((0, 0, 1)), colour=[1, 0, 0], lumens=300, source='led', tags=['light'])


# ------------------------------------------------------------------------------------------------------ district island
def _keel_wear(name, P):
  """15 Dec (duet b3-highward-island): weathering for the island keel's painted cell cladding, in the shader (world
  position, baked into the atlas like vehicles/bakedetail.py paint_wear; no triangles). Wavecairn's honest re-check
  scored the island at -9.2 against real steel tanks: a pale, evenly tiled shell with no history. Real large painted
  tanks and silos carry it in a few readable layers, each behind its own flag (on by default, 0 = the old build):
    HW_KEEL_FADE    one coat of paint, not a checkerboard: large soft mottle, sun-chalked south faces, and a few whole
                    panels touched up (fresher) or faded (older) on the panel grid itself (scale breakup at bay size)
    HW_KEEL_STREAKS rain staining down the walls: dirt tracks under every plate row, rust bleed under ring girders,
                    galleries, hatches and tier steps, soil runoff from the green roof's rim and dark overflow stains
                    under each roof scupper; washed-clean pale bands between; more on the windward side
    HW_KEEL_GROWTH  damp algae film on the overhanging bowl and in the lower keel, a green film on the shaded north
                    faces, moss on ledges (girder and gallery tops)
  P: Dt, D, HB (plate row m), ring (girder spacing m), gal (gallery heights), tiers (step heights), NS (scuppers), NB."""
  fade = os.environ.get('HW_KEEL_FADE', '1') == '1'; streaks = os.environ.get('HW_KEEL_STREAKS', '1') == '1'; growth = os.environ.get('HW_KEEL_GROWTH', '1') == '1'
  if not (fade or streaks or growth): return name
  Dt, D, HB = P['Dt'], P['D'], P['HB']
  def c_(n, L, uv, base_):
    g = n.new('ShaderNodeNewGeometry'); sp = n.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], sp.inputs[0]); X, Y, Z = sp.outputs['X'], sp.outputs['Y'], sp.outputs['Z']
    sn = n.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Normal'], sn.inputs[0]); NX, NY, NZ = sn.outputs['X'], sn.outputs['Y'], sn.outputs['Z']
    def vec(a, b, c):
      cm = n.new('ShaderNodeCombineXYZ')
      for k_, x_ in enumerate((a, b, c)):
        if isinstance(x_, (int, float)): cm.inputs[k_].default_value = x_
        else: L.new(x_, cm.inputs[k_])
      return cm.outputs[0]
    def noise(v_, sc, det=2.0, rough=0.5):
      t = n.new('ShaderNodeTexNoise'); L.new(v_, t.inputs['Vector']); t.inputs['Scale'].default_value = sc; t.inputs['Detail'].default_value = det; t.inputs['Roughness'].default_value = rough; return t.outputs['Fac']
    def M_(op, a, b=None): return _mth(n, L, op, a, b)
    def S_(x, a, b, lo=0.0, hi=1.0):   # smoothstep from lo at a to hi at b (Blender's smoothstep needs a < b: swapped here)
      return _smooth(n, L, x, a, b, lo, hi) if a < b else _smooth(n, L, x, b, a, hi, lo)
    def streak(sc, zk, seed, lo=0.53, hi=0.66):   # vertical tracks: noise squashed along z (long), offset per layer
      return S_(noise(vec(M_('ADD', X, seed), M_('ADD', Y, seed * 0.7), M_('MULTIPLY', Z, zk)), sc, 2.0, 0.55), lo, hi)
    def below(z0, Ln):   # 1 just under a source line at z0, fading to 0 at Ln below, 0 above it
      f_ = S_(Z, z0 - Ln, z0 - 0.05)
      return M_('MULTIPLY', M_('POWER', f_, 1.7), M_('LESS_THAN', Z, z0 + 0.4))
    def below_periodic(z0, per, Ln, zmax):   # the same under every line z0 + k per (plate rows, girders) up to zmax
      q = M_('FRACT', M_('DIVIDE', M_('SUBTRACT', Z, z0), per)); dd = M_('MULTIPLY', M_('SUBTRACT', 1.0, q), per)
      f_ = M_('POWER', S_(dd, 0.0, Ln, 1.0, 0.0), 1.5)
      return M_('MULTIPLY', f_, M_('MULTIPLY', M_('GREATER_THAN', Z, z0), M_('LESS_THAN', Z, zmax)))
    wall = M_('MULTIPLY', S_(NZ, -0.6, -0.15), S_(NZ, 0.55, 0.85, 1.0, 0.0))   # streaks run on walls, not on overhangs or tops
    c = base_
    if fade:
      c = _mixc(n, L, c, S_(noise(g.outputs['Position'], 0.018, 3.0), 0.35, 0.7), (0.9, 0.9, 0.9), 'MULTIPLY')       # big soft patches of older paint
      c = _mixc(n, L, c, M_('MULTIPLY', S_(noise(g.outputs['Position'], 0.11, 4.0), 0.4, 0.7), 0.6), (0.94, 0.94, 0.93), 'MULTIPLY')
      c = _mixc(n, L, c, S_(NY, -0.15, -0.8), (1.06, 1.04, 1.0), 'MULTIPLY')   # south faces sun-chalked, a touch paler and warmer
      th = n.new('ShaderNodeMath'); th.operation = 'ARCTAN2'; L.new(Y, th.inputs[0]); L.new(X, th.inputs[1])
      bay = M_('FLOOR', M_('MULTIPLY', th.outputs[0], P['NB'] / (2 * math.pi))); row = M_('FLOOR', M_('DIVIDE', M_('SUBTRACT', Z, Dt), HB))
      wn = n.new('ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'; L.new(vec(bay, row, 0.37), wn.inputs['Vector']); h_ = wn.outputs['Value']
      on_drum = M_('GREATER_THAN', Z, Dt + 0.5)
      c = _mixc(n, L, c, M_('MULTIPLY', M_('GREATER_THAN', h_, 0.94), on_drum), (1.1, 1.1, 1.12), 'MULTIPLY')   # touched-up panels, fresher and a hair cooler
      c = _mixc(n, L, c, M_('MULTIPLY', M_('MULTIPLY', M_('GREATER_THAN', h_, 0.885), M_('LESS_THAN', h_, 0.94)), on_drum), (0.88, 0.86, 0.82), 'MULTIPLY')   # older, yellowed panels
    if streaks:
      th2 = n.new('ShaderNodeMath'); th2.operation = 'ARCTAN2'; L.new(Y, th2.inputs[0]); L.new(X, th2.inputs[1])
      wind = S_(NX, 0.5, -0.8, 0.55, 1.0)   # weather comes from -x: the windward half streaks harder
      wind = M_('MULTIPLY', wind, S_(noise(g.outputs['Position'], 0.012, 2.0), 0.3, 0.7, 0.5, 1.0))
      fine = streak(1.3, 0.05, 0.0); broad = streak(0.28, 0.06, 31.0, 0.5, 0.68); rustt = streak(2.1, 0.07, 57.0, 0.56, 0.7)
      rows = M_('MULTIPLY', below_periodic(Dt, HB, 9.0, D - 1.0), 0.45)
      rings = below_periodic(Dt, P['ring'], 26.0, D - 1.0)
      for t_ in P['tiers']: rings = M_('MAXIMUM', rings, below(t_ + 0.4, 30.0))
      gal = None
      for zg in P['gal']: gal = below(zg + 0.05, 24.0) if gal is None else M_('MAXIMUM', gal, below(zg + 0.05, 24.0))
      rim = below(D, 55.0)
      dirt = M_('MAXIMUM', M_('MULTIPLY', rows, M_('MAXIMUM', fine, M_('MULTIPLY', broad, 0.6))), M_('MULTIPLY', M_('MAXIMUM', rings, gal), M_('MAXIMUM', fine, M_('MULTIPLY', broad, 0.7))))
      dirt = M_('MINIMUM', M_('MULTIPLY', M_('MULTIPLY', dirt, wall), wind), 1.0)
      c = _mixc(n, L, c, M_('MULTIPLY', dirt, 0.62), (0.1, 0.095, 0.085), 'MIX')
      rust = M_('MULTIPLY', M_('MULTIPLY', M_('MAXIMUM', rings, gal), rustt), wall)
      c = _mixc(n, L, c, M_('MULTIPLY', rust, 0.5), (0.16, 0.075, 0.032), 'MIX')
      soil = M_('MULTIPLY', M_('MULTIPLY', rim, M_('MAXIMUM', broad, M_('MULTIPLY', fine, 0.6))), wall)
      c = _mixc(n, L, c, M_('MULTIPLY', soil, 0.55), (0.075, 0.062, 0.04), 'MIX')
      if P['NS'] > 0:
        sq = M_('ABSOLUTE', M_('SUBTRACT', M_('FRACT', M_('MULTIPLY', th2.outputs[0], P['NS'] / (2 * math.pi))), 0.5))   # 0 right under a scupper
        sw = M_('MULTIPLY', S_(sq, 0.03, 0.1, 1.0, 0.0), S_(noise(vec(X, Y, M_('MULTIPLY', Z, 0.08)), 0.7, 3.0), 0.3, 0.55, 0.4, 1.0))   # a stain ~4 m wide, ragged edges
        over = M_('MULTIPLY', M_('MULTIPLY', sw, below(D, 130.0)), wall)
        c = _mixc(n, L, c, M_('MULTIPLY', over, 0.75), (0.05, 0.055, 0.035), 'MIX')   # scupper overflow: soil and algae carried down
      tracks = M_('MULTIPLY', M_('MULTIPLY', M_('MULTIPLY', streak(0.12, 0.025, 13.0, 0.47, 0.68), M_('GREATER_THAN', Z, Dt * 0.8)), wall), wind)   # full-height rain tracks ~5-10 m wide: what reads from a kilometre off
      c = _mixc(n, L, c, M_('MULTIPLY', tracks, 0.4), (0.12, 0.115, 0.105), 'MIX')
      wash = M_('MULTIPLY', M_('MULTIPLY', streak(0.5, 0.05, 83.0, 0.6, 0.72), M_('GREATER_THAN', Z, Dt)), wall)
      c = _mixc(n, L, c, M_('MULTIPLY', wash, 0.35), (1.12, 1.12, 1.1), 'MULTIPLY')   # rain-washed paler tracks
    if growth:
      blot = S_(noise(g.outputs['Position'], 0.045, 6.0, 0.6), 0.42, 0.64)
      down = S_(NZ, -0.2, -0.75)
      low = S_(Z, Dt * 1.1, Dt * 0.4)   # the lower keel stays damp longest (cloud deck below)
      damp = M_('MINIMUM', M_('MULTIPLY', M_('ADD', M_('MULTIPLY', down, 0.7), M_('MULTIPLY', low, 0.4)), M_('ADD', 0.35, M_('MULTIPLY', blot, 0.65))), 1.0)
      c = _mixc(n, L, c, M_('MULTIPLY', damp, 0.5), (0.06, 0.068, 0.05), 'MIX')
      north = M_('MULTIPLY', S_(NY, 0.2, 0.85), S_(noise(vec(X, Y, M_('MULTIPLY', Z, 0.3)), 0.07, 4.0), 0.45, 0.62))
      c = _mixc(n, L, c, M_('MULTIPLY', M_('MULTIPLY', north, wall), 0.35), (0.11, 0.13, 0.075), 'MIX')   # green film on the shaded side
      ledge = M_('MULTIPLY', M_('MULTIPLY', S_(NZ, 0.6, 0.9), S_(noise(g.outputs['Position'], 0.35, 4.0), 0.4, 0.6)), M_('LESS_THAN', Z, D + 0.5))
      c = _mixc(n, L, c, M_('MULTIPLY', ledge, 0.7), (0.05, 0.07, 0.03), 'MIX')   # moss in the dust on girder and gallery tops
    return c
  _detail(name, None, colour=c_)
  M[name]['tw_wear'] = ','.join(k_ for k_, v_ in (('fade', fade), ('streaks', streaks), ('growth', growth)) if v_)
  return name


def districtisland():
  """Highward district island (original design): the deck a block of towers stands on, held up only by lift-mineral
  vacuum cells in a keel hanging under it. Real physics sets its shape: at Highward's height vacuum lifts about 0.93 kg
  per cubic metre, so every square metre of deck needs a column of cells under it, and a tower (~1,500 t with its design
  load, weighed from the built model by towers/tower_physics.py) needs over a million cubic metres. The keel is a drum
  twice the deck's width (13 Dec: a deck-wide keel hangs ~1 km, a pencil in the sky; every m2 of deck needs ~270 m of
  cells, so width is the only way to make it shallow), a broad bowl 200-380 m deep with a clad cell roof round the deck, hanging
  down toward the cloud deck. Deck: a deep truss deck behind a cast-stone fascia, paved streets, a raised pad with
  tie-down anchor plates where each tower stands, street trees in planters, benches, lamp posts, a glass balustrade with
  a stainless handrail round the edge."""
  def _pl(v_): return {'var': v_, 'lod': int(F.get('plant_lod', 0)), 'tint': F.get('plant_tint')} if F.get('plant_one') else {}   # one scan variant per plant, optional lighter LOD (see plant())
  R = F['deck_r']; D = F['keel_d']; Dt = F['tip_d']; Td = F.get('deck_t', 3.0); zd = D + Td
  skin = _mat('hw_cellskin', None, 'smooth_concrete_floor', 0.05, target=tuple(F.get('skin', (0.26, 0.25, 0.235))), contrast=0.12, rough=0.5, smooth=True)
  frame = _mat('hw_stainless', None, 'metal_plate_02', 4.0, metal=1.0, target=(0.5, 0.5, 0.51), contrast=0.1, rough=0.3, smooth=True)
  truss = _mat('hw_truss_paint', None, 'rusty_painted_metal', 2.0, target=(0.1, 0.1, 0.1), contrast=0.6, rough=0.6)
  pave = _mat('hw_floor', None, 'terrazzo_tiles', 1.2, target=(0.3, 0.29, 0.27), contrast=0.8, rough=0.55)
  road = _mat('hw_street', None, 'anti_slip_concrete', 1.0, target=(0.14, 0.135, 0.13), contrast=0.8, rough=0.8)
  fascia = _mat('hw_caststone', None, 'smooth_concrete_floor', 1.0, target=(0.24, 0.23, 0.21), contrast=0.9, rough=0.7)
  wood = _mat('hw_bench_wood', None, 'rough_wood', 1.0, target=(0.12, 0.08, 0.05), contrast=0.8, rough=0.6)
  soil = _mat('hw_soil', None, 'brown_mud_02', 1.0, target=(0.07, 0.055, 0.04), contrast=0.8, rough=0.9)
  lens = _mat('hw_lens', None, 'metal_plate_02', 3.0, target=(0.6, 0.6, 0.58), contrast=0.05, rough=0.15, smooth=True)
  gl = glass_mat(); N = 48
  # keel (12 Dec owner looks: "a plain shiny silo", then "tall pale columns, vary them"): its outline comes from
  # hw_rules.keel_r, the same rule the lift physics integrates (tip para/cone/bowl, stepped tiers, lobes round the drum),
  # so a keel can only look different by being a different, weighed envelope. Dark structural backing shell; the skin as
  # flat clad panels, one per cell bay, three batch tones with open joints, optional colour bands (keel_bands: tone per
  # panel row, repeating); frame ribs over the joints, ring girders (keel_ring_m), two service galleries with grating and
  # rails under the deck, hatches, red obstruction lights on the ribs and the tip lamp (the item's lowest point).
  import sys as _sys, os as _os
  _sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'highward')); import hw_rules as _hr
  Rk = R * F.get('keel_r_share', 0.95); nl_ = int(F.get('keel_lobes', 0)); NB = max(32, 4 * nl_) if nl_ else 32; HB = float(F.get('keel_panel_m', 20.0))
  def kr(z_, a_=0.0): return _hr.keel_r(F, Rk, z_, a_)
  # 15 Dec (duet b3-highward-island, HW_KEEL_SEAMS): the backing shell seen through the 12 cm open joints was near
  # black (0.07), so from afar every bay and row drew a black wire grid over the keel; a real clad shell's joints read
  # as shadowed seams in the same paint. Backing painted in the skin's colour, darker (the joint is in shade anyway).
  bk_ = tuple(c_ * 0.45 for c_ in F.get('skin', (0.26, 0.25, 0.235))) if os.environ.get('HW_KEEL_SEAMS', '1') == '1' else (0.07, 0.07, 0.07)
  back = _mat('hw_keel_back', None, 'rusty_painted_metal', 2.0, target=bk_, contrast=0.5, rough=0.7)
  kframe = _mat('hw_keel_frame', None, 'metal_plate_02', 4.0, metal=1.0, target=tuple(F.get('keel_frame', (0.5, 0.5, 0.51))), contrast=0.1, rough=0.35, smooth=True)
  if F.get('keel_frame_paint'):   # 14 Dec: bare-metal ribs mirrored the sky as bright stripes over the cladding; real big tanks are painted all over
    kframe = _mat('hw_keel_frame_paint', None, 'blue_metal_plate', 2.0, target=tuple(F['keel_frame_paint']), contrast=0.15, rough=0.55, smooth=True)
  # heights: tip rows, tier steps (just under/over each step), panel rows on the drum
  tz_ = sorted({Dt + zf * (D - Dt) for zf, _ in (F.get('keel_tiers') or []) if zf > 0})
  zs = [Dt * (k / 8) ** 2 for k in range(2, 9)]
  for z_ in [Dt + HB * k for k in range(1, int((D - Dt) / HB) + 1)] + tz_:
    zs.append(z_)
  if zs[-1] < D - 1.0: zs.append(D - 1.0)
  zs = sorted(set(round(z_, 3) for z_ in zs))
  NA = NB * 2
  def loft(rows, mat, name, off=0.0):   # closed surface through rings of (z, offset): r = kr(z, a) + off
    bm = bmesh.new(); vv = []
    for z_, o_ in rows:
      vv.append([bm.verts.new(V3(((kr(z_, 2 * math.pi * i / NA) + o_) * math.cos(2 * math.pi * i / NA), (kr(z_, 2 * math.pi * i / NA) + o_) * math.sin(2 * math.pi * i / NA), z_))) for i in range(NA)])
    for j in range(len(vv) - 1):
      for i in range(NA): bm.faces.new((vv[j][i], vv[j][(i + 1) % NA], vv[j + 1][(i + 1) % NA], vv[j + 1][i]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.dissolve_degenerate(bm, dist=1e-6, edges=bm.edges)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
    me.uv_layers.new(); log_uv(o); return finish(o, mat)
  # backing shell 0.25 m inside the skin; a step gets two rows (just under and over) so its ledge is a real shelf
  brow = [(0.3, -0.25)]
  # 15 Dec (duet b3-audit-fixes): a CONE tip is straight along every meridian, so its 29 tip rows were collinear; lod.py's
  # collapse decimation removed them for free and the tip strips came out as tip-to-shoulder slivers whose UVs collapsed
  # (glb_audit uvcollapse 0.87% on hw_district_island_tiered, the dark backing smeared with a street texel). The same
  # cone needs only its two end rows (identical surface); para and bowl tips are curved and keep theirs.
  tip_rows = [Dt] if F.get('keel_tip', 'para') == 'cone' and os.environ.get('HW_CONE_TIP_ROWS', '1') == '1' else [Dt * (k / 30) ** 2 for k in range(2, 31)]
  for z_ in tip_rows + [z2_ for t_ in tz_ for z2_ in (t_ - 0.01, t_ + 0.01)] + [D - 0.01]:
    brow.append((z_, -0.25))
  brow.sort(); loft(brow, back, 'keel')
  # cap the backing top and bottom (the deck slab covers the top; the tip lamp the bottom)
  sk = F.get('skin', (0.26, 0.25, 0.235)); tones = F.get('keel_tones', [1.0, 0.9, 1.1]); bands = F.get('keel_bands') or [1.0]
  if os.environ.get('HW_KEEL_FADE', '1') == '1' and not F.get('keel_tone_keep'): tones = [1.0 + (t_ - 1.0) * 0.25 for t_ in tones]   # 20 Dec: specs with keel_tone_keep keep their full panel-to-panel spread (asset-thread eye check: 'plain beige hull, flat untextured panels')   # 15 Dec: one coat of paint; the three batch tones read as a checkerboard. Breakup comes from _keel_wear (panels touched up or faded on the panel grid, soft mottle) instead
  skins = {}
  def skin_mat(q, b_):
    k_ = (q, round(b_, 3))
    if k_ not in skins:
      skins[k_] = _mat('hw_cellskin%s%s' % ('' if q == 0 else str(q), '' if b_ == 1.0 else '_b%03d' % int(b_ * 100)), None, 'smooth_concrete_floor', 0.05, target=tuple(c_ * tones[q] * b_ for c_ in sk), contrast=0.12, rough=F.get('keel_rough', 0.5), smooth=True)
      M[skins[k_]]['tw_texel'] = 0.1
      ks_ = F.get('keel_scan')
      if ks_:   # 19 Dec (island judged by its materials): a 0.1 m/texel bake is blank at storey distance (crops showed flat grey
        # panels). The keel skin keeps a REAL tiled scan instead (kept out of the atlas, tinted to the paint colour via
        # baseColorFactor), so it stays sharp at any distance, as a game trim texture would
        mk_ = _mat(skins[k_] + '_scan', None, ks_['tex'], ks_.get('scale', 1.0), target=tuple(c_ * tones[q] * b_ for c_ in sk), contrast=ks_.get('contrast', 0.6), rough=F.get('keel_rough', 0.5))
        mo_ = bpy.data.materials.get(mk_) if isinstance(mk_, str) else mk_; mo_['tw_keep'] = 1
        if ks_.get('recolour'): _keep_recolour(mo_, tuple(c_ * tones[q] * b_ for c_ in sk), ks_.get('detail', 1.0))   # 20 Dec: _keep_tint's Mix node never reached the glb (no baseColorFactor: every panel tone came out the same); repaint the image per tone instead
        else: _keep_tint(mo_, tuple(c_ * tones[q] * b_ for c_ in sk))
        skins[k_] = mk_
    return skins[k_]
  for m_ in [back, kframe]: M[m_]['tw_texel'] = 0.1   # seen from far off: a tenth of the deck's texel density (craft.py)
  bms = {}; gap = 0.06
  for j in range(len(zs) - 1):
    z0, z1 = zs[j] + gap, zs[j + 1] - gap
    if z1 - z0 < 0.5: continue
    b_ = bands[(len(zs) - 2 - j) % len(bands)] if zs[j] >= Dt else 1.0   # bands counted down from the deck
    for i in range(NB):
      key_ = (rnd.randrange(len(tones)), b_); bm = bms.setdefault(key_, bmesh.new())
      a0 = 2 * math.pi * i / NB; a1 = 2 * math.pi * (i + 1) / NB; ring_ = []
      ns_ = int(F.get('keel_strips', 1))   # 14 Dec: one flat plate per bay faceted the drum into bright/dark stripes (each facet mirrored a different patch of sky); real tank shells are rolled plates: the bay bends across ns_ facets
      nv_ = max(1, int(math.ceil((z1 - z0) / F['keel_rows_m']))) if F.get('keel_rows_m') else 1   # rows too: vertex-colour weathering is sampled per corner, so 20 m plates came out as sawtooth bands
      for zz in [z0 + (z1 - z0) * r_ / nv_ for r_ in range(nv_ + 1)]:
        pts_ = []
        for t_ in range(ns_ + 1):
          da0 = gap / max(kr(zz, a0) + 0.02, 0.5); a_ = (a0 + da0) + ((a1 - da0) - (a0 + da0)) * t_ / ns_
          pts_.append(V3(((kr(zz, a_) + 0.02) * math.cos(a_), (kr(zz, a_) + 0.02) * math.sin(a_), zz)))
        ring_.append(pts_)
      vs = [[bm.verts.new(p_) for p_ in r_] for r_ in ring_]
      for r_ in range(len(vs) - 1):
        for t_ in range(ns_): bm.faces.new((vs[r_][t_], vs[r_][t_ + 1], vs[r_ + 1][t_ + 1], vs[r_ + 1][t_]))   # the bay's plate (ns_ 1, no rows: one flat plate)
  for n_, (key_, bm) in enumerate(sorted(bms.items())):
    # isolated quads wound outward (ccw then up): no recalc, it guesses for open faces
    me = bpy.data.meshes.new('keel_panels%d' % n_); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('keel_panels%d' % n_, me); bpy.context.collection.objects.link(o)
    for p_ in me.polygons: p_.use_smooth = False   # clad panels are flat plates (smooth shading read as crumpled foil)
    md = o.modifiers.new('sh', 'SOLIDIFY'); md.thickness = 0.08; md.offset = 1.0; bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='sh')
    me.uv_layers.new(); log_uv(o); finish(o, skin_mat(*key_))
  for k in range(NB):   # frame ribs over the vertical joints
    a_ = 2 * math.pi * k / NB; c_ = V3((math.cos(a_), math.sin(a_), 0))
    rz_ = sorted(set([Dt * (q / 20) ** 2 for q in range(2, 21)] + [z2_ for t_ in tz_ for z2_ in (t_ - 0.3, t_ + 0.3)] + [D - 0.5]))
    pts = [c_ * (kr(z_, a_) + 0.16) + V3((0, 0, z_)) for z_ in rz_]
    tube(pts, 0.2, kframe, taper=0.0, seg=6, wide=1.0, tall=1.0)
    if k % 4 == 0:
      lp_ = c_ * (kr(D - 3.0, a_) + 0.45) + V3((0, 0, D - 3.0)); panel(lp_, (0.2, 0.2, 0.3), lens, yaw=a_, bevel=0.2)
      feat('obstruction_light_%d' % k, 'light', lp_ + c_ * 0.12, dir=c_, colour=[1.0, 0.1, 0.05], lumens=2000, source='led', tags=['light', 'warning'])
  def band_ring(z_, o0, o1, th, mat, name):   # a flat ring following the keel outline at z_, from r+o0 to r+o1
    g_ = [[V3(((kr(z_, a_) + o_) * math.cos(a_), (kr(z_, a_) + o_) * math.sin(a_), z_)) for o_ in (o0, o1)] for a_ in [2 * math.pi * i / NA for i in range(NA + 1)]]
    return sheet_grid(g_, mat, th, name)
  rm_ = float(F.get('keel_ring_m', 60.0))
  for zr in [Dt + rm_ * k for k in range(int((D - Dt) / rm_) + 1)]:
    if any(abs(zr - t_) < 1.0 for t_ in tz_): continue
    band_ring(zr, 0.02, 0.32, 0.7, kframe, 'keel_ring')
  for t_ in tz_: band_ring(t_ + 0.36, 0.02, 0.32, 0.7, kframe, 'keel_ring')   # a girder at every step
  tip_ = V3((0, 0, 0.0)); panel(tip_ + V3((0, 0, 0.25)), (0.5, 0.5, 0.5), lens, bevel=0.3)   # the lamp housing IS the tip's lowest point (z 0: the item frame stands on it)
  feat('obstruction_light_tip', 'light', tip_, dir=V3((0, 0, -1)), colour=[1.0, 0.1, 0.05], lumens=4000, source='led', tags=['light', 'warning'])
  # service galleries round the drum (inspection of the cell bays): steel grating on brackets, posts, two rails
  grate = _mat('hw_grating', None, 'metal_plate_02', 3.0, target=(0.2, 0.2, 0.2), contrast=0.6, rough=0.55)
  for zg in (D - 6.0, D - 46.0):
    band_ring(zg + 0.025, 0.36, 1.3, 0.05, grate, 'gallery')
    for k in range(NA):
      a_ = 2 * math.pi * (k + 0.5) / NA; c_ = V3((math.cos(a_), math.sin(a_), 0)); r_ = kr(zg, a_)
      bar(c_ * (r_ + 0.34) + V3((0, 0, zg - 0.6)), c_ * (r_ + 1.2) + V3((0, 0, zg - 0.02)), 0.04, truss, sides=6)
      steel_tube(c_ * (r_ + 1.25) + V3((0, 0, zg + 0.05)), c_ * (r_ + 1.25) + V3((0, 0, zg + 1.1)), 0.025, frame, sides=8)
    for zh in (0.55, 1.1):
      for k in range(NA):
        a0_, a1_ = 2 * math.pi * (k + 0.5) / NA, 2 * math.pi * (k + 1.5) / NA
        bar(V3(((kr(zg, a0_) + 1.25) * math.cos(a0_), (kr(zg, a0_) + 1.25) * math.sin(a0_), zg + zh)), V3(((kr(zg, a1_) + 1.25) * math.cos(a1_), (kr(zg, a1_) + 1.25) * math.sin(a1_), zg + zh)), 0.022, frame, sides=8)
    for k in range(0, NB, 8):   # hatches into the cell bays
      a_ = 2 * math.pi * (k + 0.5) / NB; c_ = V3((math.cos(a_), math.sin(a_), 0))
      panel(c_ * (kr(zg, a_) + 0.12) + V3((0, 0, zg + 1.0)), (0.12, 0.9, 1.9), truss, yaw=a_, bevel=0.2)
  USE.append(('walk', kr(D - 6.0) + 0.8, 0.0, D - 6.0 + 0.05))
  NS_ = int(F.get('roof_scuppers', 24)) if Rk > R else 0
  if os.environ.get('HW_KEEL_KIT', '1') == '1':
    # 15 Dec (duet b3-highward-island): things of a known size on the drum, so 200 m of cladding reads at its real scale
    # (real tanks: riser pipes, caged ladders, overflow spouts): roof scuppers through the parapet (their overflow stains
    # are drawn by _keel_wear under the same bearings), four cable risers on stand-off clamps from the roof to the tip
    # bowl, two caged ladders between the galleries beside the hatches
    for k in range(NS_):
      a_ = 2 * math.pi * (k + 0.5) / NS_; c_ = V3((math.cos(a_), math.sin(a_), 0))
      panel(c_ * (kr(D - 0.01, a_) + 0.2) + V3((0, 0, D + 0.12)), (0.9, 0.42, 0.22), kframe, yaw=a_, bevel=0.15)   # spout, its lip 0.65 m out
    for k in range(4):
      a_ = 2 * math.pi * (8 * k + 4) / NB + 0.75 / max(kr(D - 10.0), 1.0); c_ = V3((math.cos(a_), math.sin(a_), 0))
      zz_ = [D - 0.3 - 8.0 * q for q in range(int((D - 0.3 - Dt) / 8.0) + 1)]
      tube([c_ * (kr(z_, a_) + 0.62) + V3((0, 0, z_)) for z_ in zz_], 0.16, kframe, taper=0.0, seg=8, wide=1.0, tall=1.0)
      for z_ in zz_[1::2]: panel(c_ * (kr(z_, a_) + 0.35) + V3((0, 0, z_)), (0.55, 0.12, 0.3), kframe, yaw=a_, bevel=0.1)   # stand-off clamps every 16 m
    def kladder(a_, z0, z1):
      c_ = V3((math.cos(a_), math.sin(a_), 0)); t_ = V3((-math.sin(a_), math.cos(a_), 0)); r0 = lambda z_: kr(z_, a_) + 0.6
      for sy in (-0.24, 0.24):
        zz_ = [z0 + (z1 - z0) * q / 8 for q in range(9)]
        for q in range(8): steel_tube(c_ * r0(zz_[q]) + t_ * sy + V3((0, 0, zz_[q])), c_ * r0(zz_[q + 1]) + t_ * sy + V3((0, 0, zz_[q + 1])), 0.03, kframe, sides=6)
      z_ = z0 + 0.3
      while z_ < z1: steel_tube(c_ * r0(z_) - t_ * 0.24 + V3((0, 0, z_)), c_ * r0(z_) + t_ * 0.24 + V3((0, 0, z_)), 0.016, kframe, sides=5); z_ += 0.3
      for z_ in [z0 + 2.3 + 1.2 * q for q in range(int((z1 - z0 - 2.3) / 1.2) + 1)]:   # cage hoops
        pts_ = [c_ * r0(z_) + t_ * 0.24 * math.cos(b_) + c_ * 0.42 * math.sin(b_) + V3((0, 0, z_)) for b_ in [math.pi * q / 6 for q in range(7)]]
        for q in range(6): steel_tube(pts_[q], pts_[q + 1], 0.012, kframe, sides=5)
      for b_ in (math.pi / 2 - 0.9, math.pi / 2, math.pi / 2 + 0.9):   # cage uprights
        o_ = t_ * 0.24 * math.cos(b_) + c_ * 0.42 * math.sin(b_)
        steel_tube(c_ * r0(z0 + 2.3) + o_ + V3((0, 0, z0 + 2.3)), c_ * r0(z1) + o_ + V3((0, 0, z1)), 0.012, kframe, sides=5)
    fine_ = float(globals().get('it', {}).get('tris', 480000)) >= 400000   # lobed/tiered (240k) already decimate their keel to fit: no ladder rungs or tufts there
    for k in ((0, NB // 2) if fine_ else ()):
      a_ = 2 * math.pi * (k + 0.5) / NB + 1.6 / max(kr(D - 26.0), 1.0); kladder(a_, D - 46.0 + 0.05, D - 6.0 + 1.1)
      feat('keel_ladder_%d' % k, 'control', V3((math.cos(a_), math.sin(a_), 0)) * (kr(D - 40.0, a_) + 0.6) + V3((0, 0, D - 40.0)), tags=['ladder'], does='caged ladder between the two keel galleries')
  # truss deck: fascia ring outside, a visible chord + diagonal lattice under its lip, deck slab, paving on top
  revolve(V3((0, 0, D)), [(0.0, 0.0), (R - 0.4, 0.0), (R - 0.4, 0.4), (R, 0.6), (R, Td - 0.05), (0.0, Td - 0.05)], fascia, n=N, name='deck')
  if Rk > R:
    # 13 Dec: WIDE keel (keel_r_share > 1). Cells give ~0.93 kg per m3, so every m2 of deck needs ~270 m of cells under
    # it whatever its width: a keel the width of the deck is a km-deep pencil. A keel wider than the deck spreads the
    # same volume into a broad, shallow bowl; its top outside the deck is a cell roof: clad roof slab with a parapet.
    bm = bmesh.new(); ri_, ro_ = [], []
    for i in range(NA):
      a_ = 2 * math.pi * i / NA; c_ = V3((math.cos(a_), math.sin(a_), 0)); rr_ = kr(D - 0.01, a_) + 0.15
      ri_.append((bm.verts.new(c_ * (R - 0.3) + V3((0, 0, D + 0.05))), bm.verts.new(c_ * (R - 0.3) + V3((0, 0, D - 0.35)))))
      ro_.append((bm.verts.new(c_ * rr_ + V3((0, 0, D + 0.05))), bm.verts.new(c_ * rr_ + V3((0, 0, D - 0.35)))))
    for i in range(NA):
      j = (i + 1) % NA
      bm.faces.new((ri_[i][0], ro_[i][0], ro_[j][0], ri_[j][0])); bm.faces.new((ri_[j][1], ro_[j][1], ro_[i][1], ri_[i][1]))
      bm.faces.new((ro_[i][0], ro_[i][1], ro_[j][1], ro_[j][0])); bm.faces.new((ri_[j][0], ri_[j][1], ri_[i][1], ri_[i][0]))
    me = bpy.data.meshes.new('keel_roof'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('keel_roof', me); bpy.context.collection.objects.link(o)
    me.uv_layers.new(); log_uv(o); finish(o, skin_mat(1, 1.0))
    # roof garden (13 Dec, the roof read as a blank drum top): an extensive green roof, sedum/grass on a thin light
    # substrate (green_t, weighed at roof_density saturated by physics.py: the keel is sized to carry it), a gravel
    # maintenance ring path, shrub clumps (real scans). Nothing deep-rooted: no trees on an 8 cm roof.
    gt_ = F.get('green_t', 0.08); zg0_ = D + 0.05
    green = _mat('hw_green_roof', None, 'leafy_grass', 1.0, target=(0.09, 0.12, 0.045), contrast=0.9, rough=0.85)
    (bpy.data.materials.get(green) if isinstance(green, str) else green)['tw_keep'] = 1   # kept out of the atlas bake: its name is how physics.py finds and weighs the substrate
    gravel = _mat('hw_roof_gravel', None, 'river_small_rocks', 1.0, target=(0.22, 0.21, 0.19), contrast=0.9, rough=0.8)
    def ring_slab(rin, rout, z0, z1, mat, name):   # rin/rout: functions of bearing
      bm = bmesh.new(); a0, b0 = [], []
      for i in range(NA):
        a_ = 2 * math.pi * i / NA; c_ = V3((math.cos(a_), math.sin(a_), 0))
        a0.append((bm.verts.new(c_ * rin(a_) + V3((0, 0, z1))), bm.verts.new(c_ * rin(a_) + V3((0, 0, z0)))))
        b0.append((bm.verts.new(c_ * rout(a_) + V3((0, 0, z1))), bm.verts.new(c_ * rout(a_) + V3((0, 0, z0)))))
      for i in range(NA):
        j = (i + 1) % NA
        bm.faces.new((a0[i][0], b0[i][0], b0[j][0], a0[j][0])); bm.faces.new((a0[j][1], b0[j][1], b0[i][1], a0[i][1]))
        bm.faces.new((b0[i][0], b0[i][1], b0[j][1], b0[j][0])); bm.faces.new((a0[j][0], a0[j][1], a0[i][1], a0[i][0]))
      me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
      me.uv_layers.new(); log_uv(o); return finish(o, mat)
    def rpath(a_): return (R + kr(D - 0.01, a_)) / 2
    def sector_slab(rin, rout, a0, a1, z0, z1, mat, name, n=8):   # closed slab between two bearings
      bm = bmesh.new(); A, B = [], []
      for i in range(n + 1):
        a_ = a0 + (a1 - a0) * i / n; c_ = V3((math.cos(a_), math.sin(a_), 0))
        A.append((bm.verts.new(c_ * rin(a_) + V3((0, 0, z1))), bm.verts.new(c_ * rin(a_) + V3((0, 0, z0)))))
        B.append((bm.verts.new(c_ * rout(a_) + V3((0, 0, z1))), bm.verts.new(c_ * rout(a_) + V3((0, 0, z0)))))
      for i in range(n):
        j = i + 1
        bm.faces.new((A[i][0], B[i][0], B[j][0], A[j][0])); bm.faces.new((A[j][1], B[j][1], B[i][1], A[i][1]))
        bm.faces.new((B[i][0], B[i][1], B[j][1], B[j][0])); bm.faces.new((A[j][0], A[j][1], A[i][1], A[i][0]))
      bm.faces.new((A[0][0], A[0][1], B[0][1], B[0][0])); bm.faces.new((B[n][0], B[n][1], A[n][1], A[n][0]))
      me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
      me.uv_layers.new(); log_uv(o); return finish(o, mat)
    # planting varies (13 Dec: one lawn read as a golf green): sedum mats in three real-scan mixes by sector, inner and
    # outer bands offset, radial gravel paths between sectors (all names carry 'green_roof': physics weighs every mix)
    mixes = [green]
    for nm_, tx_, tg_ in (('hw_green_roof_sedum', 'mossy_rock', (0.095, 0.1, 0.045)), ('hw_green_roof_meadow', 'lichen_rock', (0.065, 0.085, 0.035))):   # close tones, green scans only: kept (tw_keep) materials skip the bake, so _keep_tint multiplies the scan to the target (exported as glTF baseColorFactor) (a tan sparse_grass/forest_ground split read as a board game)
      m_ = _mat(nm_, None, tx_, 1.0, target=tg_, contrast=0.9, rough=0.85); mo_ = bpy.data.materials.get(m_) if isinstance(m_, str) else m_
      mo_['tw_keep'] = 1; _keep_tint(mo_, tg_); mixes.append(m_)
    ring_slab(lambda a_: rpath(a_) - 1.5, lambda a_: rpath(a_) + 1.5, zg0_, zg0_ + gt_ - 0.02, gravel, 'roof_path')
    ns_ = int(F.get('roof_sectors', 12))
    edge_ = os.environ.get('HW_ROOF_EDGE', '1') == '1'; em_ = 2.4 if edge_ else 0.6   # 15 Dec: planting stops short of the parapet (a real green roof keeps a gravel drainage margin there)
    for band_, (ri_f, ro_f, off_) in enumerate(((lambda a_: R + 0.3, lambda a_: rpath(a_) - 1.5, 0.0), (lambda a_: rpath(a_) + 1.5, lambda a_: kr(D - 0.01, a_) - em_, 0.5))):
      nsb_ = ns_ + 5 * band_   # the bands split differently: no spokes lining up
      for k in range(nsb_):
        a0_ = 2 * math.pi * (k + off_) / nsb_; a1_ = 2 * math.pi * (k + 1 + off_) / nsb_; rm_ = (ri_f(a0_) + ro_f(a0_)) / 2; g_ = 1.2 / rm_
        sector_slab(ri_f, ro_f, a0_ + g_, a1_ - g_, zg0_, zg0_ + gt_, mixes[(k + band_) % 3], 'green_roof')
        sector_slab(ri_f, ro_f, a1_ - g_, a1_ + g_, zg0_, zg0_ + gt_ - 0.025, gravel, 'roof_path', n=1)   # radial path, 5 mm under the ring path (the ring's chords overlap its ends by mm: equal tops were coplanar faces)
    import random as _rnd
    rg_ = _rnd.Random(F.get('seed', 7))
    for k in range(F.get('roof_clumps', 16)):   # shrub clumps either side of the path
      a_ = 2 * math.pi * (k + rg_.uniform(-0.3, 0.3)) / F.get('roof_clumps', 16); side_ = 1 if k % 2 else -1
      rr2_ = rpath(a_) + side_ * rg_.uniform(5.0, 0.4 * (kr(D - 0.01, a_) - R) - 3.0)
      for q_ in range(2):
        pp_ = V3((math.cos(a_), math.sin(a_), 0)) * rr2_ + V3((rg_.uniform(-2, 2), rg_.uniform(-2, 2), zg0_ + gt_ - 0.03))
        plant('shrub_0%d_bl.glb' % (1 + (k + q_) % 4), pp_, rg_.uniform(0.7, 1.3), yaw=rg_.uniform(0, 6.28), **_pl(k + q_))
    USE.append(('walk', rpath(0.0), 0.0, zg0_ + gt_ - 0.02))
    if edge_:
      # roof edge (15 Dec, duet b3-highward-island): the substrate's cut edge shows as a dark soil lip where the mat ends,
      # then a gravel drainage margin to the parapet with self-seeded grass tufts thinning out toward the stone; the scuppers
      # (HW_KEEL_KIT) drain it
      ring_slab(lambda a_: kr(D - 0.01, a_) - em_, lambda a_: kr(D - 0.01, a_) - em_ + 0.25, zg0_, zg0_ + gt_ - 0.015, soil, 'roof_soil_lip')
      ring_slab(lambda a_: kr(D - 0.01, a_) - em_ + 0.25, lambda a_: kr(D - 0.01, a_) - 0.3, zg0_, zg0_ + gt_ - 0.03, gravel, 'roof_path')
      for k in range(int(F.get('roof_edge_tufts', 40)) if float(globals().get('it', {}).get('tris', 480000)) >= 400000 else 0):
        a_ = 2 * math.pi * (k + rg_.uniform(-0.4, 0.4)) / F.get('roof_edge_tufts', 40); u_ = rg_.random() ** 1.8   # most tufts near the planting, few at the parapet
        pp_ = V3((math.cos(a_), math.sin(a_), 0)) * (kr(D - 0.01, a_) - em_ + 0.3 + u_ * (em_ - 0.9)) + V3((0, 0, zg0_ + gt_ - 0.04))
        plant('grass_medium_01_bl.glb', pp_, rg_.uniform(0.25, 0.55) * (1.0 - 0.4 * u_), yaw=rg_.uniform(0, 6.28), var=k, lod=1, tint=F.get('plant_tint'))   # one grass-tuft variant each (~30-110 tris)
    for i in range(NA):   # parapet at the roof's edge (fascia stone), bolted to the cell frame
      a0_, a1_ = 2 * math.pi * i / NA, 2 * math.pi * (i + 1) / NA
      p0 = V3((math.cos(a0_), math.sin(a0_), 0)) * (kr(D - 0.01, a0_) - 0.05) + V3((0, 0, D + 0.32)); p1 = V3((math.cos(a1_), math.sin(a1_), 0)) * (kr(D - 0.01, a1_) - 0.05) + V3((0, 0, D + 0.32))
      bar(p0, p1, 0.25, fascia, sides=6)
  for k in range(N if Rk <= R else 0):
    a0, a1 = 2 * math.pi * k / N, 2 * math.pi * (k + 1) / N
    p0 = V3(((R - 0.5) * math.cos(a0), (R - 0.5) * math.sin(a0), D - 0.25)); p1 = V3(((R - 0.5) * math.cos(a1), (R - 0.5) * math.sin(a1), D - 0.25))
    bar(p0, p1, 0.12, truss, sides=8); bar(p0, (p0 + p1) / 2 + V3((0, 0, 0.24)), 0.06, truss, sides=6)
  revolve(V3((0, 0, zd - 0.05)), [(0.0, 0.0), (R - 0.15, 0.0), (R - 0.15, 0.05), (0.0, 0.05)], pave, n=N, name='paving')
  # streets: a ring road and a cross street, sunk 2 mm proud of the paving
  revolve(V3((0, 0, zd)), [(R * 0.72, -0.005), (R * 0.82, -0.005), (R * 0.82, 0.02), (R * 0.72, 0.02)], road, n=N, name='ring_street')   # set 5 mm into the paving (no shared face planes)
  panel(V3((0, 0, zd + 0.011)), (2 * R * 0.72 - 0.3, 7.0, 0.028), road, bevel=0.05)   # cross street stops short of the ring street
  # tower pads: raised 0.25 m, anchor plates with bolts on a 3 m grid round the edge (tower ties into the deck truss)
  for i, t in enumerate(F['towers']):
    cx, cy, w_, d_ = t['x'], t['y'], t['w'], t['d']
    panel(V3((cx, cy, zd + 0.125)), (w_ + 2.0, d_ + 2.0, 0.25), fascia, bevel=0.05)
    n_tie = 0
    for e_ in range(4):
      L_ = (w_ if e_ % 2 == 0 else d_); nn = max(2, int(L_ / 3.0))
      for q in range(nn + 1):
        u_ = -L_ / 2 + L_ * q / nn
        x_, y_ = ((cx + u_, cy + (-1 if e_ == 0 else 1) * (d_ / 2 + 0.5)) if e_ % 2 == 0 else (cx + (-1 if e_ == 1 else 1) * (w_ / 2 + 0.5), cy + u_))
        panel(V3((x_, y_, zd + 0.26)), (0.4, 0.4, 0.03), truss, bevel=0.1); n_tie += 1
        for bx in (-0.13, 0.13):
          for by in (-0.13, 0.13): steel_tube(V3((x_ + bx, y_ + by, zd + 0.27)), V3((x_ + bx, y_ + by, zd + 0.33)), 0.018, frame, sides=6)
    feat('tower_pad_%d' % i, 'mount', V3((cx, cy, zd + 0.25)), tags=['mount', 'tower', t['id']], does='%s stands here, tied into the deck truss by %d anchor plates' % (t['id'], n_tie))
    # landscaped base (12 Dec owner look: towers stood on bare deck): a pale granite apron round the pad, raised planting
    # beds with seat-height stone kerbs on the outer side and both ends (real scanned shrubs, a tree at each end), the
    # street side left open for the entrances
    oy = 1 if cy >= 0 else -1
    granite = _mat('hw_granite', None, 'terrazzo_tiles', 0.8, target=(0.42, 0.41, 0.39), contrast=0.6, rough=0.6)
    panel(V3((cx, cy + oy * 0.5, zd + 0.008)), (w_ + 7.0, d_ + 5.0, 0.03), granite, bevel=0.05)
    beds = [(V3((cx, cy + oy * (d_ / 2 + 2.6), 0)), (w_ - 2.0, 1.6))] + [(V3((cx + sx * (w_ / 2 + 2.3), cy + oy * 1.5, 0)), (1.8, d_ - 4.0)) for sx in (-1, 1)]
    for bi, (bc, (bw, bd)) in enumerate(beds):
      panel(bc + V3((0, 0, zd + 0.225)), (bw, bd, 0.45), fascia, bevel=0.03)
      panel(bc + V3((0, 0, zd + 0.415)), (bw - 0.3, bd - 0.3, 0.06), soil, bevel=0.05)   # soil 5 mm under the kerb
      ln = max(bw, bd); nn = max(2, int(ln / 1.6)); ax = V3((1, 0, 0)) if bw >= bd else V3((0, 1, 0))
      for q in range(nn):
        pp = bc + ax * (-ln / 2 + 0.8 + (ln - 1.6) * q / max(nn - 1, 1)) + V3((0, 0, zd + 0.445))
        tr_ = bi > 0 and q in (0, nn - 1)   # a tree at each end of the end beds
        plant('tree_small_02_bl.glb' if tr_ else 'shrub_0%d_bl.glb' % (1 + (q + bi + i) % 4), pp, (3.8 if tr_ else 1.1) * rnd.uniform(0.9, 1.1), yaw=rnd.uniform(0, 6.28), **_pl(q + bi + i))
      st_ = V3((bc.x, bc.y - oy * (bd / 2 - 0.12), 0)) if bi == 0 else V3((bc.x - math.copysign(bw / 2 - 0.12, bc.x - cx), bc.y, 0))
      USE.append(('sit', st_.x, st_.y, zd + 0.45))   # on the kerb, facing the tower
  # street trees in planters, benches, lamp posts on the ring street's inner side
  NT = F.get('trees', 8)
  for k in range(NT):
    a_ = 2 * math.pi * (k + 0.5) / NT; c_ = V3((R * 0.66 * math.cos(a_), R * 0.66 * math.sin(a_), zd)); t_ = V3((-math.sin(a_), math.cos(a_), 0))
    panel(c_ + V3((0, 0, 0.4)), (2.4, 2.4, 0.8), fascia, yaw=a_, bevel=0.03); panel(c_ + V3((0, 0, 0.765)), (2.2, 2.2, 0.06), soil, yaw=a_, bevel=0.05)   # soil 5 mm under the planter rim
    plant('tree_small_02_bl.glb' if k % 2 == 0 else 'shrub_0%d_bl.glb' % (1 + k % 4), c_ + V3((0, 0, 0.795)), 4.0 if k % 2 == 0 else 2.6, yaw=a_ * 3, **_pl(k))   # street trees: real scanned small tree / shrub (the item's top stays the spec size: lod.py scales the whole build to it)
    b_ = c_ + t_ * 2.4
    for q in range(4): panel(b_ + V3((0, 0, 0.44)) + V3((math.cos(a_), math.sin(a_), 0)) * (-0.2 + 0.133 * q), (0.11, 1.8, 0.04), wood, yaw=a_, bevel=0.2)
    for e_ in (-0.75, 0.75): panel(b_ + V3((0, 0, 0.21)) + t_ * e_, (0.45, 0.06, 0.42), frame, yaw=a_, bevel=0.2)
    USE.append(('sit', b_.x, b_.y, zd + 0.46))
    lp = c_ - t_ * 3.0; ri_ = V3((math.cos(a_), math.sin(a_), 0))
    steel_tube(lp, lp + V3((0, 0, 5.0)), 0.07, frame, sides=12); steel_tube(lp + V3((0, 0, 4.95)), lp + ri_ * 0.8 + V3((0, 0, 5.02)), 0.035, frame, sides=8)
    hp_ = lp + ri_ * 0.95; panel(hp_ + V3((0, 0, 5.02)), (0.5, 0.2, 0.08), frame, yaw=a_, bevel=0.2); panel(hp_ + V3((0, 0, 4.96)), (0.42, 0.14, 0.04), lens, yaw=a_, bevel=0.2)
    feat('lamp_%d' % k, 'light', hp_ + V3((0, 0, 4.9)), dir=V3((0, 0, -1)), colour=[1.0, 0.92, 0.8], lumens=6000, source='led', tags=['light', 'lamp'])
  # edge balustrade: glass panes between posts, stainless handrail (no gap anywhere: the edge is ~2 km up)
  rim = [V3(((R - 0.12) * math.cos(2 * math.pi * k / (2 * N)), (R - 0.12) * math.sin(2 * math.pi * k / (2 * N)), 0)) for k in range(2 * N)]
  for k in range(2 * N):
    p0, p1 = rim[k], rim[(k + 1) % (2 * N)]
    sheet_grid([[p0 + V3((0, 0, zd + 0.06)), p0 + V3((0, 0, zd + 1.04))], [p1 + V3((0, 0, zd + 0.06)), p1 + V3((0, 0, zd + 1.04))]], gl, 0.02, 'balustrade')
    bar(p0 + V3((0, 0, zd + 1.1)), p1 + V3((0, 0, zd + 1.1)), 0.028, frame, sides=12)
    steel_tube(p0 + V3((0, 0, zd)), p0 + V3((0, 0, zd + 1.1)), 0.03, frame, sides=10)
  USE.append(('walk', 0.0, R * 0.77, zd)); USE.append(('look', -R + 0.8, 0.0, zd)); USE.append(('hold', -R + 0.4, 0.0, zd + 1.0))
  wp_ = dict(Dt=Dt, D=D, HB=HB, ring=float(F.get('keel_ring_m', 60.0)), gal=[D - 6.0, D - 46.0], tiers=list(tz_), NS=NS_, NB=NB)
  for m_ in sorted(set(list(skins.values()) + [kframe, back, grate])): _keel_wear(m_, wp_)


{'skytram': skytram, 'glassbridge': glassbridge, 'paperglider': paperglider, 'lifthull': lifthull, 'skyskiff': skyskiff, 'mooringmast': mooringmast, 'skyplaza': skyplaza, 'skydock': skydock, 'hangglider': hangglider, 'liftcell': liftcell, 'ropetower': ropetower, 'districtisland': districtisland}[F['form']]()

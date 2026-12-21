# Tools and electronics, every era (hand tools, workshop tools, clocks, radios, phones, computers, consoles, cameras,
# robots), built from parts with REAL scanned materials and measured proportions, like household/make.py. Each item
# is USABLE in its own real way (owner 11 Dec): tools have a grip, a striking face / cutting edge the checks measure;
# devices have screens that show content, buttons that press, knobs/hands that turn, ports their cables fit, and come
# with what belongs with them (charger, cable, key, nails, whetstone, controller). No brands anywhere.
#   blender -b -P make.py -- RECIPE ID OUT_DIR [SEED] [CACHE]          (or /tmp/bpyenv/bin/python make.py -- ...)
# SHARED CODE: the material/geometry helpers, contents.py and the LOD/export tail come from household/make.py (one
# library for every pipeline: a fix there reaches this pipeline too). Recipes live in devices/recipes_*.py.
# Node layout: as household/make.py (root tw kind 'tool' or 'device'), plus
#   rotate node ID_<part>  tw {"use":"turn"|"tune"|"volume"|"set","joint":"rotate","axis":[..],"range_deg":[a,b] | "drive":"clock_hour"}
#   slide node  ID_<part>  tw {"joint":"slide","axis":[..],"range_m":[a,b],"drive":"<use point>"} (radio pointer)
#   tool points use_<name> tw {"use":"hold","grip_axis":[..]} / {"use":"strike","normal":[..]} / {"use":"chop"|"cut","edge":[[..],[..]],"blade_normal":[..]}
#   ports       use_charge tw {"use":"charge","port":"usb_c"} ; cable contents tw {"fits":["usb_c", ...]}
import os, sys
os.environ.setdefault('DEOVERLAP', '0')   # household's coplanar push (2 mm) distorts small devices (76 faces on a 75 mm switch); devices offset parts >= 1.2 mm themselves
HERE = os.path.dirname(os.path.abspath(__file__)); HH = os.path.join(HERE, '..', 'household', 'make.py')
_src = open(HH).read()
# the head ends where household's recipe chain starts: 'if RECIPE in MODERN_RECIPES:' since the modern family (12 Dec),
# 'if RECIPE == 'log_stool':' before it
_mk = next(m for m in ("\nif RECIPE in MODERN_RECIPES:", "\nif RECIPE == 'log_stool':") if m in _src)
_head, _rest = _src.split(_mk, 1)
_tail = _rest.split('# ---------------------------------------------------------------- bevel weld, LODs, export', 1)[1]
for a_, b_ in (("kind='household'", "kind=KIND"), ("made_by='household/make.py'", "made_by='devices/make.py'")):
  assert a_ in _tail, 'household/make.py export tail changed: ' + a_; _tail = _tail.replace(a_, b_)
# household wears its items inside make (household/weather.py); devices wear after make in run.sh/smoke.sh
# (common/weathering.py with devices.json 'weather' presets), so the tail skips household's pass
import re as _re
_tail = _re.sub(r"\nsys\.path\.insert\(0, os\.path\.dirname\(os\.path\.abspath\(__file__\)\)\); import weather as _weather\ninfo\['weather'\] = [^\n]*", "\ninfo['weather'] = 'devices: run.sh'", _tail)
# 21 Dec factory review (desk telephone, phone glass): gloss finishes drop the per-texel white-noise height (blocky pixel
# dents at close-up), as household/make.py micro_images does from 21 Dec; patched here when the household copy predates it
_old_mi = "height_to_normal(mid * 0.15 + fine * 0.05, bump)"
if _old_mi in _head: _head = _head.replace(_old_mi, "height_to_normal(mid * 0.15 + fine * (0.05 if rough >= 0.3 else 0.0), bump)")
__file__ = HH   # the head execs household/contents.py relative to its own file
exec(compile(_head, HH, 'exec'))
__file__ = os.path.join(HERE, 'make.py'); KIND = 'device'

# ---------------------------------------------------------------- device helpers
FACES = os.environ.get('FACES', os.path.join(CACHE, 'dev_faces'))
def face_file(nm):
  p = os.path.join(FACES, nm + '.png')
  # (re)draw when missing or older than faces.py: a stale cached label survived a faces.py change (extinguisher)
  if not os.path.exists(p) or os.path.getmtime(p) < os.path.getmtime(os.path.join(HERE, 'faces.py')):
    import subprocess; subprocess.run([os.environ.get('PY3', 'python3'), os.path.join(HERE, 'faces.py'), FACES], check=False)
  return p
def face_mat(name, nm, rough=0.4, spec=0.4, emit=0.0, metal=0.0):
  """printed/enamel face or a screen picture: image base colour; emit > 0 also feeds the image to emission (screens,
  lit dials). The game drives Emission Strength (switch on/off)."""
  m, nt, bs = _img_mat(name); m['tile'] = 1.0; im = bpy.data.images.load(face_file(nm)); im.pack()
  t = nt.nodes.new('ShaderNodeTexImage'); t.image = im; nt.links.new(t.outputs[0], bs.inputs['Base Color'])
  if emit: nt.links.new(t.outputs[0], bs.inputs['Emission Color']); bs.inputs['Emission Strength'].default_value = emit
  bs.inputs['Roughness'].default_value = rough; bs.inputs['Specular IOR Level'].default_value = spec; bs.inputs['Metallic'].default_value = metal
  return m
def screen_mat(name, nm, on=1.0):
  # a lit screen under glass: picture in emission, near-black base, glossy (glass)
  m = face_mat(name, nm, rough=0.06, spec=0.5, emit=on); bs = m.node_tree.nodes['Principled BSDF']
  bs.inputs['Base Color'].links and m.node_tree.links.remove(bs.inputs['Base Color'].links[0]); bs.inputs['Base Color'].default_value = (0.004, 0.004, 0.005, 1)
  m['screen'] = 1; return m
def map_uv(o, x0, x1, y0, y1, ax=(0, 1)):
  """planar UV over a rectangle in object space (faces, screens, legends): u from x0..x1 on axis ax[0], v on ax[1]"""
  me = o.data; uvl = me.uv_layers.active or me.uv_layers.new()
  for l in me.loops:
    co = me.vertices[l.vertex_index].co; uvl.data[l.index].uv = ((co[ax[0]] - x0) / (x1 - x0), (co[ax[1]] - y0) / (y1 - y0))
def sec_ring(c, n, b, a, bb, p=2.0, k=24, rot=0.0):
  """superellipse ring around centre c in the plane of unit vectors n, b; half sizes a (along n), bb (along b)"""
  out = []
  for i in range(k):
    t = 2 * math.pi * i / k + rot; ct, st = math.cos(t), math.sin(t)
    out.append(Vector(c) + Vector(n) * (a * math.copysign(abs(ct) ** (2 / p), ct)) + Vector(b) * (bb * math.copysign(abs(st) ** (2 / p), st)))
  return out
def bm_loft(rings, caps=True, cyclic=False):
  """skin rings (lists of Vectors, same length) in order; caps close both ends; cyclic joins last to first (shells)"""
  bm = bmesh.new(); R_ = [[bm.verts.new(v) for v in r] for r in rings]; k = len(rings[0])
  for j in range(len(R_) - (0 if cyclic else 1)):
    a, b = R_[j], R_[(j + 1) % len(R_)]
    for i in range(k): bm.faces.new((a[i], a[(i + 1) % k], b[(i + 1) % k], b[i]))
  if caps and not cyclic: bm.faces.new(R_[0][::-1]); bm.faces.new(R_[-1])
  bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-7); return bm
def rrect_ring(cx, cy, w, d, r, z, n=8):
  """rounded rectangle outline (w along x, d along y, corner radius r) at height z, 4*n points, same order every time"""
  r = min(r, w / 2 - 1e-5, d / 2 - 1e-5); pts = []
  for q, (sx, sy, a0) in enumerate(((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))):
    for i in range(n):
      t = math.radians(a0 + 90 * i / (n - 1)); pts.append(Vector((cx + sx * (w / 2 - r) + r * math.cos(t), cy + sy * (d / 2 - r) + r * math.sin(t), z)))
  return pts
def rrect_slab(w, d, h, r, e=0.0, c=(0, 0, 0), n=8, steps=4):
  """slab with rounded corners in plan (r) and rounded top/bottom edges (e): phones, laptops, consoles, cases"""
  rings = []
  zs = [(0, 0), (h, 0)]
  if e > 0: zs = [(e - e * math.cos(math.pi / 2 * i / steps), e * (1 - math.sin(math.pi / 2 * i / steps))) for i in range(steps + 1)] + [(h - e + e * math.sin(math.pi / 2 * i / steps), e * (1 - math.cos(math.pi / 2 * i / steps))) for i in range(1, steps + 1)]
  for z, ins in zs: rings.append(rrect_ring(c[0], c[1], w - 2 * ins, d - 2 * ins, max(0.0005, r - ins), c[2] + z, n))
  return bm_loft(rings)
def bm_extrude_outline(outline, z0, z1, holes=()):
  """flat part from a 2D outline (x, y) with optional holes, extruded from z0 to z1 (saw blades, handles, plates)"""
  bm = bmesh.new(); edges = []
  for poly in [outline] + list(holes):
    vs = [bm.verts.new((x, y, z0)) for x, y in poly]
    edges += [bm.edges.new((vs[i], vs[(i + 1) % len(vs)])) for i in range(len(vs))]
  bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=edges)
  f0 = [f for f in bm.faces]
  for f in f0:
    if f.normal.z > 0: f.normal_flip()
  ex = bmesh.ops.extrude_face_region(bm, geom=f0); vv = [v for v in ex['geom'] if isinstance(v, bmesh.types.BMVert)]
  bmesh.ops.translate(bm, verts=vv, vec=(0, 0, z1 - z0)); bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:]); return bm
def uv_rot90(o):
  """turn a part's UVs a quarter turn (scans whose grain runs along U: veneers)"""
  uvl = o.data.uv_layers.active
  for d in uvl.data: d.uv = (d.uv[1], -d.uv[0])
  return o
GRAIN_U = ('ash_veneer',)   # 14 Dec: scans whose grain runs along image U; household uv_project puts grain on V, so a
_scan_mat_hh, _mesh_obj_hh = scan_mat, mesh_obj   # grain axis gave ring grain across every ash haft/handle (sickle, adze, plane)
def scan_mat(name, asset, *a, **k):
  m = _scan_mat_hh(name, asset, *a, **k)
  if asset in GRAIN_U: m['grain_u'] = 1
  return m
def mesh_obj(name, bm, mat, parent=None, smooth=True, uv=True, grain=None, mats=None):
  o = _mesh_obj_hh(name, bm, mat, parent=parent, smooth=smooth, uv=uv, grain=grain, mats=mats)
  if uv and grain is not None and mat is not None and mat.get('grain_u'): uv_rot90(o)
  return o
def node(name, loc, tw, parent=None):
  return empty(ID + '_' + name, loc, parent or ROOT, tw)
def tool_point(name, loc, use, **kw):
  return use_point(name, loc, use, **kw)
def place_all(fn):
  """apply a rigid transform to every mesh vertex and empty made so far (lay a saw so heel and toe both touch)"""
  bpy.context.view_layer.update()
  for o in list(sc.objects):
    if o == ROOT: continue
    if o.parent in (None, ROOT):
      M = o.matrix_world.copy(); o.matrix_world = fn @ M
def weld(objs):
  """one rigid solid from parts that are fixed into each other (a saw blade in its handle kerf, flint blades in a
  haft groove, a crystal in its bezel rebate): the real object is their union, so the shared world-rules solids
  test (no solid inside another) sees one body. Materials are kept per face. Returns the first object."""
  objs = [o for o in objs if o is not None]; base = objs[0]; bpy.context.view_layer.update()
  bm = bmesh.new(); bm.from_mesh(base.data); inv = base.matrix_world.inverted()
  for o in objs[1:]:
    me = o.data.copy(); me.transform(inv @ o.matrix_world); off = len(base.data.materials)
    for m in me.materials: base.data.materials.append(m)
    for p_ in me.polygons: p_.material_index += off
    bm.from_mesh(me); bpy.data.meshes.remove(me); bpy.data.objects.remove(o)
  bm.to_mesh(base.data); bm.free(); return base
def era_meta(**kw): META.update(kw)

R_ = {}
for f_ in sorted(os.listdir(HERE)):
  if f_.startswith('recipes_') and f_.endswith('.py'): exec(compile(open(os.path.join(HERE, f_)).read(), os.path.join(HERE, f_), 'exec'))
if RECIPE not in R_: raise SystemExit('unknown recipe ' + RECIPE + ' (have: ' + ', '.join(sorted(R_)) + ')')
R_[RECIPE]()
KIND = META.pop('kind', KIND)

def _uv_uncollapse():
  """13 Dec glb_audit 'uvcollapse': faces with real 3D area whose UVs are a point or a line (printed slabs projected
  from the top leave their thin side walls as a line; boolean walls take the cutter's empty UVs). Re-project each such
  face in place: box projection at the mesh+material's median texel density, centred on the spot it sampled, so its
  colour stays the same and the smear goes."""
  import statistics as _st
  for o_ in [o for o in bpy.data.objects if o.type == 'MESH' and o.data.uv_layers]:
    bm_ = bmesh.new(); bm_.from_mesh(o_.data); uvl = bm_.loops.layers.uv.active; bm_.normal_update(); dens = {}; info_ = []
    for f in bm_.faces:
      A = f.calc_area(); uv = [l[uvl].uv.copy() for l in f.loops]; co = [l.vert.co for l in f.loops]
      ua = sum(abs((uv[i] - uv[0]).cross(uv[i + 1] - uv[0])) for i in range(1, len(uv) - 1)) / 2
      # worst fan triangle (export triangulates: a quad can be fine as a whole with one half collapsed)
      tr = [(abs((uv[i] - uv[0]).cross(uv[i + 1] - uv[0])) / 2, ((co[i] - co[0]).cross(co[i + 1] - co[0])).length / 2) for i in range(1, len(uv) - 1)]
      tw = min((u_ / a_ for u_, a_ in tr if a_ > 1e-11), default=(ua / A if A > 0 else 0))
      info_.append((f, A, min(ua, tw * A)))
      if A > 1e-10 and ua > 0: dens.setdefault(f.material_index, []).append((ua / A) ** 0.5)
    allu = [l[uvl].uv for f in bm_.faces for l in f.loops]; inside = bool(allu) and min(min(u.x, u.y) for u in allu) >= -0.01 and max(max(u.x, u.y) for u in allu) <= 1.01
    n_fix = 0
    for f, A, ua in info_:
      d = _st.median(dens[f.material_index]) if dens.get(f.material_index) else 1.0   # all-collapsed mesh: 1 UV unit per metre
      if A < 1e-10 or ua >= 1e-4 * d * d * A: continue
      a = max(range(3), key=lambda i: abs(f.normal[i])); ax = [i for i in range(3) if i != a]
      cu = sum((l[uvl].uv for l in f.loops), Vector((0, 0))) / len(f.loops); cp = f.calc_center_median()
      nu = [(cu.x + (l.vert.co[ax[0]] - cp[ax[0]]) * d, cu.y + (l.vert.co[ax[1]] - cp[ax[1]]) * d) for l in f.loops]
      if inside:   # a part mapped inside 0..1 stays inside (UVs past 0..1 make the wear bake re-lay it out at low res: radio scale lost its print)
        du = max(0.0, -min(u for u, _ in nu)) - max(0.0, max(u for u, _ in nu) - 1.0); dv = max(0.0, -min(v for _, v in nu)) - max(0.0, max(v for _, v in nu) - 1.0)
        nu = [(u + du, v + dv) for u, v in nu]
      for l, q in zip(f.loops, nu): l[uvl].uv = q
      n_fix += 1
    if n_fix: bm_.to_mesh(o_.data); print('UV_UNCOLLAPSE', o_.name, n_fix)
    bm_.free()
def _glass_sharp(deg=35.0):
  """flat glass / screen panes are smooth-shaded boxes: vertex normals average across their 1 mm edges and the flat
  pane renders as a lens (13 Dec: radio dial glass showed a swirled oval of reflections). Mark edges sharper than
  `deg` on glass-like parts so flat faces shade flat; curved glass (domes, bulbs) keeps its smooth facets."""
  import re as _r
  pat = _r.compile(r'glass|screen|display|lens|crystal', _r.I)
  for o_ in [o for o in bpy.data.objects if o.type == 'MESH']:
    if not any(m and (pat.search(m.name) or (m.use_nodes and m.node_tree.nodes.get('Principled BSDF') and m.node_tree.nodes['Principled BSDF'].inputs['Transmission Weight'].default_value > 0.5)) for m in o_.data.materials): continue
    bm_ = bmesh.new(); bm_.from_mesh(o_.data); n_ = 0
    for e in bm_.edges:
      if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > math.radians(deg): e.smooth = False; n_ += 1
    if n_: bm_.to_mesh(o_.data); print('GLASS_SHARP', o_.name, n_)
    bm_.free()
def _outward_all():
  """18 Dec: closed parts came out INSIDE-OUT on 17 of 40 devices (bmesh recalc_face_normals after moving/mirroring
  verts reads stale face normals: xz_extrude cases, frame-mapped irons, wedges, caps). Inverted normals export as
  wrong shading in single-sided engines and make exact booleans cut nothing. Per closed shell: negative signed volume
  -> reverse its faces."""
  for o_ in [o for o in bpy.data.objects if o.type == 'MESH']:
    bm_ = bmesh.new(); bm_.from_mesh(o_.data); bm_.faces.ensure_lookup_table(); seen = set(); flip = []
    for f0 in bm_.faces:
      if f0.index in seen: continue
      isl = []; st = [f0]; seen.add(f0.index)
      while st:
        f = st.pop(); isl.append(f)
        for e in f.edges:
          for g in e.link_faces:
            if g.index not in seen: seen.add(g.index); st.append(g)
      if not all(e.is_manifold for f in isl for e in f.edges): continue
      v = 0.0
      for f in isl:
        vs = [x.co for x in f.verts]
        for i in range(1, len(vs) - 1): v += vs[0].dot(vs[i].cross(vs[i + 1])) / 6.0
      if v < 0: flip += isl
    if flip: bmesh.ops.reverse_faces(bm_, faces=flip, flip_multires=False); bm_.to_mesh(o_.data); print('OUTWARD', o_.name, len(flip))
    bm_.free()
_outward_all(); _uv_uncollapse(); _glass_sharp()
_tail = _tail.replace('bpy.ops.export_scene.gltf(', '_outward_all(); _uv_uncollapse(); bpy.ops.export_scene.gltf(', 1)   # again after LOD decimation
exec(compile(_tail, HH, 'exec'))

# Baked-detail helpers (shared, 15 Dec, Duet b3: motor car, hatchback, coach). exec'd by forms.py before forms_late.py.
# Why: fine detail (pleat creases, tread, cell cores, panel wear, grime in recesses) built as geometry blew the triangle
# budgets and was flattened again by LOD decimation. Built instead in the material from each part's own metre UVs
# ('src', which craft rewires every TexCoord UV output to at bake), the atlas bake carries it into the tangent normal
# and albedo maps: it costs no triangles. turned(): lathe parts with metre UVs (u round the turn, v along the profile).
# _detail(): add a Bump (chained on the scan normal) and a colour mix to a material. Keep this file identical across
# branches that add it (it merges clean as an identical add).
def _frame_of(axis):
  ax = V3(axis).normalized(); a_ = ax.cross(V3((0, 0, 1)))
  if a_.length < 1e-4: a_ = ax.cross(V3((0, 1, 0)))
  a_.normalize(); return ax, a_, ax.cross(a_).normalized()


def turned(c, axis, prof, mat, seg=32, closed=False, cap0=True, cap1=True, v0=0.0):
  """a lathe-turned part (lamp body, bezel, hub, rim, tyre): profile prof = [(r, s), ...], r from the axis, s along it
  from c; revolved seg times. closed: the profile is a loop (rim, tyre section). UVs in metres: u round the turn at
  the profile's mean radius, v along the profile (v0 = the v of its first point), so shader patterns follow the turn"""
  ax, e1, e2 = _frame_of(axis); bm = bmesh.new(); uvl = bm.loops.layers.uv.new('src'); rows = []
  for i in range(seg):
    a = 2 * math.pi * i / seg; d_ = e1 * math.cos(a) + e2 * math.sin(a)
    rows.append([bm.verts.new(c + ax * s + d_ * max(r, 0.0)) for r, s in prof])
  P = list(prof) + ([prof[0]] if closed else []); arc = [v0]
  for k in range(1, len(P)): arc.append(arc[-1] + math.hypot(P[k][0] - P[k - 1][0], P[k][1] - P[k - 1][1]))
  rm = max(1e-3, sum(r for r, s in prof) / len(prof)); circ = 2 * math.pi * rm; n = len(prof); m = n if closed else n - 1
  for i in range(seg):
    for j in range(m):
      j1 = (j + 1) % n; q = (rows[i][j], rows[(i + 1) % seg][j], rows[(i + 1) % seg][j1], rows[i][j1])
      f = bm.faces.new(q)
      uvs = ((i / seg * circ, arc[j]), ((i + 1) / seg * circ, arc[j]), ((i + 1) / seg * circ, arc[j + 1]), (i / seg * circ, arc[j + 1]))
      for l_, uv_ in zip(f.loops, uvs): l_[uvl].uv = uv_
  if not closed:
    for cap, j in ((cap0, 0), (cap1, n - 1)):
      if cap and prof[j][0] > 1e-4:
        f = bm.faces.new([rows[i][j] for i in range(seg)])
        for l_ in f.loops: co_ = l_.vert.co - c; l_[uvl].uv = (co_.dot(e1), co_.dot(e2))
  bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bm.normal_update(); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # normal_update first (LESSONS 'Inside-out closed shells')
  me = bpy.data.meshes.new('turned'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('turned', me); bpy.context.collection.objects.link(o)
  for p_ in me.polygons: p_.use_smooth = True
  return finish(o, mat)


# BUMP_SCALE_FIX (16 Dec, Duet b3, on by default, 0 = the old builds byte for byte): Blender's Bump node MULTIPLIES
# Height by Distance. Every height() here is written in metres (a 3 mm tread groove, a 0.4 mm paint chip), so the old
# Distance of 0.002-0.004 shrank them 250-500 times, to a few micrometres: the baked normal map came out flat (bake
# test: a 1 mm sine at Distance 0.002 moved the normal by one 8-bit step; at 1.0 it gave the true slope). With the fix
# Distance is 1.0 and heights are true metres; 'dist' is kept only for the old build. Gate: qa/lint_pipes.py E5,
# vehicles/tests/test_bump_scale.py.
_BUMP_SCALE_FIX = os.environ.get('BUMP_SCALE_FIX', '1') != '0'


def _detail(name, height, strength=1.0, dist=0.004, colour=None):
  """add shader detail to material name: height(nodes, links, uv) -> height socket in METRES (0 = surface), bumped
  into the normal (on top of the scan normal); colour(nodes, links, uv, base_socket) -> new base colour socket.
  dist: the old Bump Distance, used only with BUMP_SCALE_FIX=0 (with the fix the Distance is 1.0: heights are metres)"""
  m = M[name]; nt = m.node_tree; n, L = nt.nodes, nt.links; b = n['Principled BSDF']; uv = n.new('ShaderNodeTexCoord').outputs['UV']
  if height is not None:
    bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength; bp.inputs['Distance'].default_value = 1.0 if _BUMP_SCALE_FIX else dist
    print('BUMP_DETAIL', name, 'distance', bp.inputs['Distance'].default_value, flush=True)
    old = [l_.from_socket for l_ in b.inputs['Normal'].links]
    if old: L.new(old[0], bp.inputs['Normal'])
    L.new(height(n, L, uv), bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
  if colour is not None:
    old = [l_.from_socket for l_ in b.inputs['Base Color'].links]
    if old: L.new(colour(n, L, uv, old[0]), b.inputs['Base Color'])
  return name


def _mth(n, L, op, a, b=None, c=None):
  """one Math node: a, b, c are sockets or numbers"""
  m_ = n.new('ShaderNodeMath'); m_.operation = op
  for k, x in enumerate((a, b, c)):
    if x is None: continue
    if isinstance(x, (int, float)): m_.inputs[k].default_value = x
    else: L.new(x, m_.inputs[k])
  return m_.outputs[0]


def _uvxy(n, L, uv):
  s = n.new('ShaderNodeSeparateXYZ'); L.new(uv, s.inputs[0]); return s.outputs['X'], s.outputs['Y']


def _smooth(n, L, x, a, b, lo=0.0, hi=1.0):
  mr = n.new('ShaderNodeMapRange'); mr.interpolation_type = 'SMOOTHSTEP'; L.new(x, mr.inputs['Value'])
  mr.inputs['From Min'].default_value = a; mr.inputs['From Max'].default_value = b; mr.inputs['To Min'].default_value = lo; mr.inputs['To Max'].default_value = hi
  return mr.outputs[0]


def _mixc(n, L, base, fac, col, blend='MULTIPLY'):
  mx = n.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = blend; L.new(fac, mx.inputs['Factor']); L.new(base, mx.inputs[6])
  mx.inputs[7].default_value = (*col, 1); return mx.outputs[2]


def loop_tube(pts, r, mat, seg=6):
  """a closed cord through pts (a piped welt, a bead): no caps, true round section"""
  bm = bmesh.new(); rows = []; n_ = len(pts)
  for i, p in enumerate(pts):
    t = (pts[(i + 1) % n_] - pts[i - 1]).normalized(); a_ = t.cross(V3((0, 0, 1)))
    if a_.length < 1e-4: a_ = t.cross(V3((0, 1, 0)))
    a_.normalize(); b_ = t.cross(a_)
    rows.append([bm.verts.new(p + (a_ * math.cos(2 * math.pi * k / seg) + b_ * math.sin(2 * math.pi * k / seg)) * r) for k in range(seg)])
  for i in range(n_):
    for k in range(seg): bm.faces.new((rows[i][k], rows[i][(k + 1) % seg], rows[(i + 1) % n_][(k + 1) % seg], rows[(i + 1) % n_][k]))
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  me = bpy.data.meshes.new('cord'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('cord', me); bpy.context.collection.objects.link(o)
  for p_ in me.polygons: p_.use_smooth = True
  me.uv_layers.new(); log_uv(o); return finish(o, mat)


def _box(c, size, mat):
  """a plain axis-aligned box, no bevel (paint lines, strips: 12 triangles)"""
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = V3((c[0] + v.co.x * size[0], c[1] + v.co.y * size[1], c[2] + v.co.z * size[2]))
  me = bpy.data.meshes.new('box'); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('box', me); bpy.context.collection.objects.link(o)
  log_uv(o); return finish(o, mat)


def rivet(p, n, r, mat):
  """a snap-head rivet or bolt head sitting on a face at p, normal n"""
  return turned(V3(p) - V3(n).normalized() * 0.001, n, [(r, 0.0), (r * 0.8, r * 0.45), (0.0, r * 0.7)], mat, seg=6, cap0=False, cap1=False)


def _geo(n, L):
  g = n.new('ShaderNodeNewGeometry'); s = n.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], s.inputs[0])
  return g, s.outputs['X'], s.outputs['Y'], s.outputs['Z']


def paint_wear(name, chips_z=(0.0, 0.0), chip_col=(0.45, 0.44, 0.42), streaks_z=(0.0, 0.0), rub=0.0, rub_col=(0.3, 0.25, 0.2), recess=0.0, dust=(0.17, 0.14, 0.1), seams=(), mottle=0.0, rough_var=0.0, streak_scale=45.0):
  """wear on a used vehicle's paint, in the shader (baked into albedo and normal; craft's own grime pass still adds road
  dust low down and in blotches on top). World position, so it follows the body, not the UV islands:
  chips_z (z0, z1): stone chips (small pale flecks of primer, sunk a hair) thickest at z0, gone by z1 (sills, nose, valance)
  streaks_z (z0, z1): dirt in thin vertical tracks, full at z0 and fading out by z1, none outside the range: (low, high)
  for road spray up a sill, (high, low) for rain run down from a cornice or window
  rub: paint rubbed thin on convex edges (Pointiness) in patches, showing rub_col (primer, undercoat, bare wood)
  recess: dust packed into concave corners and mouldings (Pointiness below 0.5), coloured dust
  seams: [(axis, period, offset, z0, z1, width)]: panel joints, a dark sunk line every period m along world axis (0 x,
  1 y) between heights z0 and z1 (roof canvas laps, board joints), dirt caught in it
  mottle: material breakup, the finish darker in soft patches (up to mottle x 40 %) at two sizes (weathered, resprayed and
  polished areas of one panel never match); rough_var: roughness varies by up to +-rough_var x its value in patches
  (dull and polished areas), so the sheen breaks up as it does on a used finish; streak_scale: tracks per metre across
  (45: car-sized, ~2 cm wide, ~0.5 m long; a 57 m lift hull wants ~4: tracks ~25 cm wide, metres long)"""
  def mask(n, L, z, z0, z1): return _smooth(n, L, z, min(z0, z1), max(z0, z1), 1.0 if z0 < z1 else 0.0, 0.0 if z0 < z1 else 1.0)
  def chipf(n, L):
    g, X, Y, Z = _geo(n, L); vo = n.new('ShaderNodeTexVoronoi'); L.new(g.outputs['Position'], vo.inputs['Vector']); vo.inputs['Scale'].default_value = 55.0
    sp = n.new('ShaderNodeSeparateColor'); L.new(vo.outputs['Color'], sp.inputs[0])
    dot = _mth(n, L, 'MULTIPLY', _smooth(n, L, vo.outputs['Distance'], 0.05, 0.11, 1.0, 0.0), _mth(n, L, 'GREATER_THAN', sp.outputs[0], 0.72))
    return _mth(n, L, 'MULTIPLY', dot, mask(n, L, Z, chips_z[0], chips_z[1]))
  def streakf(n, L):
    g, X, Y, Z = _geo(n, L); cx = n.new('ShaderNodeCombineXYZ'); L.new(_mth(n, L, 'MULTIPLY', X, 1.0), cx.inputs[0]); L.new(Y, cx.inputs[1]); L.new(_mth(n, L, 'MULTIPLY', Z, 0.04), cx.inputs[2])
    nz = n.new('ShaderNodeTexNoise'); L.new(cx.outputs[0], nz.inputs['Vector']); nz.inputs['Scale'].default_value = float(streak_scale); nz.inputs['Detail'].default_value = 2.0
    tr = _smooth(n, L, nz.outputs['Fac'], 0.56, 0.68, 0.0, 1.0)
    lo, hi = min(streaks_z), max(streaks_z); band = _mth(n, L, 'MULTIPLY', _smooth(n, L, Z, lo - 0.02, lo, 0.0, 1.0), _smooth(n, L, Z, hi, hi + 0.02, 1.0, 0.0))
    return _mth(n, L, 'MULTIPLY', tr, _mth(n, L, 'MULTIPLY', mask(n, L, Z, streaks_z[0], streaks_z[1]), band))
  def rubf(n, L):
    g, X, Y, Z = _geo(n, L); nz = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], nz.inputs['Vector']); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 5.0
    edge = _smooth(n, L, g.outputs['Pointiness'], 0.53, 0.6, 0.0, 1.0)
    return _mth(n, L, 'MULTIPLY', _mth(n, L, 'MULTIPLY', edge, _smooth(n, L, nz.outputs['Fac'], 0.48, 0.62, 0.0, 1.0)), rub)
  def recf(n, L):
    g, X, Y, Z = _geo(n, L); return _mth(n, L, 'MULTIPLY', _smooth(n, L, g.outputs['Pointiness'], 0.42, 0.49, 1.0, 0.0), recess)
  def seamf(n, L):
    g, X, Y, Z = _geo(n, L); tot = None
    for ax, per, off, z0, z1, wd in seams:
      q = _mth(n, L, 'FRACT', _mth(n, L, 'DIVIDE', _mth(n, L, 'SUBTRACT', (X, Y)[ax], off), per))
      d = _mth(n, L, 'MULTIPLY', _mth(n, L, 'ABSOLUTE', _mth(n, L, 'SUBTRACT', q, 0.5)), per)   # distance from the cell centre
      ln = _smooth(n, L, d, per / 2 - wd, per / 2 - wd * 0.3, 0.0, 1.0)
      inz = _mth(n, L, 'MULTIPLY', _mth(n, L, 'GREATER_THAN', Z, z0), _mth(n, L, 'LESS_THAN', Z, z1))
      s_ = _mth(n, L, 'MULTIPLY', ln, inz); tot = s_ if tot is None else _mth(n, L, 'MAXIMUM', tot, s_)
    return tot
  def mottf(n, L, sc):
    g, X, Y, Z = _geo(n, L); nz = n.new('ShaderNodeTexNoise'); L.new(g.outputs['Position'], nz.inputs['Vector']); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = 4.0
    return _smooth(n, L, nz.outputs['Fac'], 0.42, 0.68, 0.0, 1.0)
  def h_(n, L, uv):
    h = _mth(n, L, 'MULTIPLY', chipf(n, L), -0.0004) if chips_z[0] != chips_z[1] else _mth(n, L, 'MULTIPLY', 0.0, 0.0)
    if rub > 0: h = _mth(n, L, 'ADD', h, _mth(n, L, 'MULTIPLY', rubf(n, L), -0.0002))
    if seams: h = _mth(n, L, 'ADD', h, _mth(n, L, 'MULTIPLY', seamf(n, L), -0.0008))
    return h
  def c_(n, L, uv, base_):
    c = base_
    if mottle > 0:
      c = _mixc(n, L, c, _mth(n, L, 'MULTIPLY', mottf(n, L, 1.3), mottle), (0.6, 0.6, 0.6), 'MULTIPLY')
      c = _mixc(n, L, c, _mth(n, L, 'MULTIPLY', mottf(n, L, 7.0), mottle * 0.5), (0.6, 0.6, 0.6), 'MULTIPLY')
    if chips_z[0] != chips_z[1]: c = _mixc(n, L, c, chipf(n, L), chip_col, 'MIX')
    if streaks_z[0] != streaks_z[1]: c = _mixc(n, L, c, _mth(n, L, 'MULTIPLY', streakf(n, L), 0.5), dust, 'MIX')
    if rub > 0: c = _mixc(n, L, c, rubf(n, L), rub_col, 'MIX')
    if recess > 0: c = _mixc(n, L, c, recf(n, L), dust, 'MIX')
    if seams: c = _mixc(n, L, c, _mth(n, L, 'MULTIPLY', seamf(n, L), 0.8), (0.02, 0.018, 0.015), 'MIX')
    return c
  _detail(name, h_, strength=1.0, dist=0.002, colour=c_)
  if rough_var > 0:
    nt = M[name].node_tree; n, L = nt.nodes, nt.links; b = n['Principled BSDF']; ri = b.inputs['Roughness']
    if not ri.links:
      r0 = ri.default_value; f_ = _mth(n, L, 'SUBTRACT', mottf(n, L, 2.5), 0.5)
      L.new(_mth(n, L, 'MAXIMUM', _mth(n, L, 'MULTIPLY_ADD', f_, 2 * rough_var * r0, r0), 0.02), ri)
  return name

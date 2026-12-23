# Battlefield props mesh kit (town round, 22-23 Dec): shared-vertex mesh accumulator with per-corner UV (into the shared
# 512 atlas, atlas.py cells.json) and per-corner COLOR_0 (linear multiplier: tone, mud, moss, soot), Blender export
# with ONE material per piece, pivot empties, root glTF extras 'tw'. Blender frame: Z up, metres.
import json, math, os, random
from mathutils import Vector, Matrix

class Atlas:
  def __init__(self, cells_json):
    J = json.load(open(cells_json)); self.cells = J['cells']; self.dir = os.path.dirname(cells_json)
  def uv(self, cell, lu, lv):
    """local (lu, lv) in [0,1] of a cell (lv up) -> Blender uv (v up); clamped into the cell"""
    x0, y0, x1, y1 = self.cells[cell]['uv']; lu = min(1.0, max(0.0, lu)); lv = min(1.0, max(0.0, lv))
    return (x0 + lu * (x1 - x0), 1.0 - (y1 - lv * (y1 - y0)))
  def size(self, cell):
    s = self.cells[cell]['size_m']; return tuple(s) if s else (1.0, 1.0)

# ---- deterministic noise (periodic in x when per > 0, so tiling pieces match across the seam)
def _h(i, j, s):
  n = (i * 374761393 + j * 668265263 + s * 2147483647) & 0xffffffff
  n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff
  return ((n ^ (n >> 16)) & 0xffff) / 65535.0

def vn(x, y, sp=0.3, s=0, per=0.0):
  """value noise in [0,1], lattice spacing sp; per > 0: periodic in x with that period (rounded to whole cells)"""
  gx, gy = x / sp, y / sp; i, j = math.floor(gx), math.floor(gy); fx, fy = gx - i, gy - j
  fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
  n = max(1, round(per / sp)) if per > 0 else 0
  w = (lambda k: k % n) if n else (lambda k: k)
  a, b, c, d = _h(w(i), j, s), _h(w(i + 1), j, s), _h(w(i), j + 1, s), _h(w(i + 1), j + 1, s)
  return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy

def fbm(x, y, sp=0.3, s=0, per=0.0, o=3):
  t, a, tot = 0.0, 1.0, 0.0
  for k in range(o): t += a * vn(x, y, sp / 2 ** k, s + 17 * k, per); tot += a; a *= 0.5
  return t / tot

def sstep(a, b, x):
  t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def lerp3(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def mul3(a, b): return tuple(a[i] * b[i] for i in range(3))
def clamp3(c): return tuple(min(1.0, max(0.0, x)) for x in c)

class MB:
  """one mesh: shared vertices (smooth shading across a stone), faces carry per-corner uv + colour"""
  def __init__(self, name):
    self.name, self.V, self.F, self.sharp = name, [], [], []
  def v(self, p): self.V.append(tuple(p)); return len(self.V) - 1
  def f(self, idx, uvs, cols, flat=False):
    if len(set(idx)) < 3: return
    self.F.append((tuple(idx), [tuple(u) for u in uvs], [tuple(c) for c in cols], flat))
  def tris(self): return sum(len(f[0]) - 2 for f in self.F)
  def add(self, other, M=None):
    b = len(self.V)
    for p in other.V: self.V.append(tuple(M @ Vector(p)) if M else p)
    for idx, uv, c, fl in other.F: self.F.append((tuple(i + b for i in idx), uv, c, fl))

def box_faces(mb, AT, cell, c8, col, rnd, skip=(), scale=1.0, colfn=None):
  """closed block from 8 corners (0-3 bottom CCW from above, 4-7 top); each face its own verts (flat), a window of a
  tile cell at world scale. colfn(p, n) -> colour overrides col."""
  F = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
  c = [Vector(p) for p in c8]; ctr = sum(c, Vector()) / 8
  for fi, f in enumerate(F):
    if fi in skip: continue
    P = [c[k] for k in f]; n = (P[1] - P[0]).cross(P[2] - P[0])
    if n.length < 1e-12: n = (P[2] - P[0]).cross(P[3] - P[0])
    if n.length < 1e-12: continue
    n = n.normalized()
    if n.dot(sum(P, Vector()) / 4 - ctr) < 0: P = P[::-1]; n = -n
    face_uv(mb, AT, cell, P, n, col, rnd, scale, colfn)

def face_uv(mb, AT, cell, P, n, col, rnd, scale=1.0, colfn=None, along=None):
  """flat polygon P (outward normal n): its own verts, a random window of a tile cell at world scale (u along 'along'
  or the longest edge)"""
  e1 = None
  if along is not None:
    e1 = Vector(along); e1 = e1 - n * e1.dot(n)
    e1 = e1.normalized() if e1.length > 0.2 else None
  if e1 is None:
    e = max(((P[(k + 1) % len(P)] - P[k]) for k in range(len(P))), key=lambda x: x.length); e1 = e.normalized()
  e2 = n.cross(e1).normalized()
  q = [((p - P[0]).dot(e1), (p - P[0]).dot(e2)) for p in P]
  mu, mv = min(a for a, _ in q), min(b for _, b in q); q = [(a - mu, b - mv) for a, b in q]
  su, sv = AT.size(cell); su, sv = su * scale, sv * scale
  fu, fv = max(a for a, _ in q), max(b for _, b in q)
  k = max(1.0, fu / su, fv / sv)
  ou = rnd.uniform(0, max(0.0, 1 - fu / su / k)); ov = rnd.uniform(0, max(0.0, 1 - fv / sv / k))
  idx = [mb.v(p) for p in P]
  mb.f(idx, [AT.uv(cell, ou + a / su / k, ov + b / sv / k) for a, b in q], [colfn(p, n) if colfn else col for p in P], flat=True)

def prism(mb, AT, cell, poly, x0, x1, col, rnd, caps=True, colfn=None, along=None):
  """polygon [(y, z)] (CCW seen from +X) extruded along X from x0 to x1; sides flat, uv per face"""
  A = [Vector((x0, y, z)) for y, z in poly]; B = [Vector((x1, y, z)) for y, z in poly]; n_ = len(poly)
  for i in range(n_):
    j = (i + 1) % n_; P = [A[i], A[j], B[j], B[i]]
    n = (P[1] - P[0]).cross(P[3] - P[0])
    if n.length < 1e-12: continue
    n = n.normalized(); ctr = Vector(((x0 + x1) / 2, sum(y for y, _ in poly) / n_, sum(z for _, z in poly) / n_))
    if n.dot((P[0] + P[2]) / 2 - ctr) < 0: P = P[::-1]; n = -n
    face_uv(mb, AT, cell, P, n, col, rnd, colfn=colfn, along=along or (1, 0, 0))
  if caps:
    face_uv(mb, AT, cell, A[::-1], Vector((-1, 0, 0)), col, rnd, colfn=colfn)
    face_uv(mb, AT, cell, B, Vector((1, 0, 0)), col, rnd, colfn=colfn)

def tube(mb, AT, cell, pts, r, n=6, col=(1, 1, 1), caps=True, colfn=None, uscale=1.0, smooth=True, rfn=None):
  """polyline tube (shared verts along it, smooth), uv: u around (cell width = 2 pi r), v along the length"""
  pts = [Vector(p) for p in pts]; rings = []; L = 0.0; acc = [0.0]
  for i in range(1, len(pts)): L += (pts[i] - pts[i - 1]).length; acc.append(L)
  su, sv = AT.size(cell)
  for i, p in enumerate(pts):
    d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    a = d.cross(up).normalized(); b = d.cross(a).normalized(); rr = rfn(i, len(pts)) if rfn else r
    rings.append([p + (a * math.cos(2 * math.pi * k / n) + b * math.sin(2 * math.pi * k / n)) * rr for k in range(n + 1)])
  ou = random.random() * 0.3
  idx = [[mb.v(q) for q in ring] for ring in rings]
  circ = 2 * math.pi * r
  for i in range(len(pts) - 1):
    for k in range(n):
      q = [idx[i][k], idx[i][k + 1], idx[i + 1][k + 1], idx[i + 1][k]]
      uv = [(k / n, acc[i]), ((k + 1) / n, acc[i]), ((k + 1) / n, acc[i + 1]), (k / n, acc[i + 1])]
      # wood/rope: v along the length maps to the cell's u (grain along u)
      sL = max(1.0, L * uscale / su); o_ = ou * (1 - min(1.0, L * uscale / su))
      uvs = [AT.uv(cell, o_ + l * uscale / su / sL, uu * min(1.0, circ / sv)) for uu, l in uv]
      cs = [colfn(Vector(mb.V[x]), None) if colfn else col for x in q]
      mb.f(q, uvs, cs, flat=not smooth)
  if caps:
    for i, rev in ((0, True), (len(pts) - 1, False)):
      ring = rings[i][:n]; cidx = [mb.v(q) for q in ring]
      if rev: cidx = cidx[::-1]
      uvs = [AT.uv(cell, 0.5 + 0.4 * math.cos(2 * math.pi * k / n), 0.5 + 0.4 * math.sin(2 * math.pi * k / n)) for k in range(n)]
      if rev: uvs = uvs[::-1]
      mb.f(cidx, uvs, [colfn(Vector(mb.V[x]), None) if colfn else col for x in cidx], flat=True)

# ---- Blender
def to_blender(mb, mat, parent=None, sharp_deg=40.0, loc=(0, 0, 0)):
  import bpy
  me = bpy.data.meshes.new(mb.name)
  me.from_pydata([tuple(Vector(v) - Vector(loc)) for v in mb.V], [], [f[0] for f in mb.F])
  uvl = me.uv_layers.new(name='UVMap'); col = me.color_attributes.new('Col', 'FLOAT_COLOR', 'CORNER')
  for poly_, f in zip(me.polygons, mb.F):
    for k, l in enumerate(poly_.loop_indices):
      uvl.data[l].uv = f[1][k]; c = f[2][k]; col.data[l].color = (c[0], c[1], c[2], 1.0)
    poly_.use_smooth = not f[3]
  me.color_attributes.active_color = col
  try: me.color_attributes.render_color_index = me.color_attributes.active_color_index
  except Exception: pass
  me.materials.append(mat); me.validate(clean_customdata=False); me.update()
  try: me.set_sharp_from_angle(angle=math.radians(sharp_deg))
  except Exception: pass
  o = bpy.data.objects.new(mb.name, me); bpy.context.scene.collection.objects.link(o)
  if parent: o.parent = parent
  o.location = loc
  return o

def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), size=0.2):
  import bpy
  e = bpy.data.objects.new(name, None); e.empty_display_size = size; bpy.context.scene.collection.objects.link(e)
  if parent: e.parent = parent
  e.location = loc; e.rotation_euler = rot; return e

def atlas_material(AT, name='battlefield_atlas', rough=0.88):
  import bpy
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; N = nt.nodes
  bsdf = N['Principled BSDF']
  td = N.new('ShaderNodeTexImage'); td.image = bpy.data.images.load(os.path.join(AT.dir, 'bf_atlas_d.png'))
  tn = N.new('ShaderNodeTexImage'); tn.image = bpy.data.images.load(os.path.join(AT.dir, 'bf_atlas_n.png')); tn.image.colorspace_settings.name = 'Non-Color'
  nm = N.new('ShaderNodeNormalMap'); nt.links.new(tn.outputs[0], nm.inputs['Color']); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
  ca = N.new('ShaderNodeVertexColor'); ca.layer_name = 'Col'
  mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
  nt.links.new(td.outputs[0], mx.inputs[6]); nt.links.new(ca.outputs[0], mx.inputs[7]); nt.links.new(mx.outputs[2], bsdf.inputs['Base Color'])
  bsdf.inputs['Roughness'].default_value = rough; bsdf.inputs['Metallic'].default_value = 0.0
  bsdf.inputs['Specular IOR Level'].default_value = 0.15
  m.use_backface_culling = True
  return m

CREDITS = [{'asset': a, 'use': u, 'source': 'Poly Haven', 'url': 'https://polyhaven.com/a/' + a, 'licence': 'CC0 1.0', 'author_credit': 'Poly Haven (CC0, credit kept by choice)'}
           for a, u in (('rock_face_03', 'stone cell of the shared atlas (graded warm, lichen baked)'), ('weathered_planks', 'wood cell'), ('rough_linen', 'canvas weave'))]

def export(root, path):
  import bpy, json as _j
  try: tw = _j.loads(root.get('tw', '{}'))
  except Exception: tw = {}
  tw['credits'] = CREDITS; tw['scans_note'] = 'texture scans only (CC0); all geometry modelled here, no scanned meshes'; root['tw'] = _j.dumps(tw)
  bpy.ops.object.select_all(action='DESELECT'); root.select_set(True)
  for o in root.children_recursive: o.select_set(True)
  bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_extras=True, export_yup=True,
                            export_apply=False, export_vertex_color='ACTIVE', export_image_format='AUTO')

def tris_of(root):
  return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in [root] + list(root.children_recursive) if o.type == 'MESH')

def quad_grid(mb, AT, cell, P, n, col, rnd, step=0.8, colfn=None):
  """planar quad P[0..3] (P0->P1 = u, P0->P3 = v) cut into tiles <= step m, each a window of the cell at world scale
  (a 64 px flat cell stretched over metres reads as a UV collapse to glb_audit)"""
  P = [Vector(p) for p in P]; nu = max(1, math.ceil((P[1] - P[0]).length / step)); nv = max(1, math.ceil((P[3] - P[0]).length / step))
  def at(i, j):
    a = P[0].lerp(P[1], i / nu); b = P[3].lerp(P[2], i / nu); return a.lerp(b, j / nv)
  for i in range(nu):
    for j in range(nv):
      face_uv(mb, AT, cell, [at(i, j), at(i + 1, j), at(i + 1, j + 1), at(i, j + 1)], n, col, rnd, colfn=colfn, along=P[1] - P[0])

def rblock(mb, AT, cell, c, size, R=None, col=(1, 1, 1), rnd=None, bevel=0.025, jitter=0.012, colfn=None, skip_bottom=False, scale=1.0):
  """rough field-stone block: a box with every edge chamfered (bmesh bevel), corners jittered, each face a window of
  the cell at world scale (flat facets: the chamfers catch light like rounded arrises). size = (x, y, z) before R."""
  import bmesh
  rnd = rnd or random.Random(1); R = R or Matrix.Identity(3); c = Vector(c)
  bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
  for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
  b = min(bevel, 0.3 * min(size))
  bmesh.ops.bevel(bm, geom=list(bm.edges), offset=b, segments=1, affect='EDGES', profile=0.5)
  for v in bm.verts:
    v.co += Vector((rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter), rnd.uniform(-jitter, jitter) if v.co.z > -size[2] / 2 + 1e-4 + b * 0.5 else 0.0))
  bm.normal_update()
  for f in bm.faces:
    P = [c + R @ v.co for v in f.verts]; n = (R @ f.normal).normalized()
    if skip_bottom and n.z < -0.95: continue
    face_uv(mb, AT, cell, P, n, col, rnd, scale=scale, colfn=colfn)
  bm.free()

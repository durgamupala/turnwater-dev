# 400-years-later longhouse kit: log walls with crossed corner ends, a stone footing, a thick thatched roof with a
# ridge bundle, ragged eaves and crossed gable horns, a framed door with a lintel and a small porch. Three variants.
# Materials are named wood / thatch / stone / dark / rope: the game swaps in the Poly Haven PBR sets by name, so the
# glb carries geometry and UVs only (box-projected in metres: 1 UV unit = 1 m).
#   /tmp/bpyenv/bin/python tools/art/longhouse.py public/models/longhouse.glb
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
OUT = [a for a in sys.argv if a.endswith('.glb')][0]
bpy.ops.wm.read_factory_settings(use_empty=True)
MATS = {}
for n, rgb in [('wood', (0.5, 0.4, 0.3)), ('thatch', (0.6, 0.5, 0.3)), ('stone', (0.5, 0.5, 0.48)), ('dark', (0.06, 0.05, 0.04)), ('rope', (0.45, 0.38, 0.25))]:
  m = bpy.data.materials.new(n); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1); MATS[n] = m
ORDER = ['wood', 'thatch', 'stone', 'dark', 'rope']
MI = {n: i for i, n in enumerate(ORDER)}

def cyl(bm, a, b, r, mat, segs=10, jit=0.18):
  a, b = Vector(a), Vector(b); d = b - a; L = d.length
  m = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
  res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r * 0.9, depth=L, matrix=m)
  for v in res['verts']:
    v.co += Vector((noise.noise(v.co * 3.1) * r * jit, noise.noise(v.co * 3.1 + Vector((7, 0, 0))) * r * jit, noise.noise(v.co * 3.1 + Vector((0, 9, 0))) * r * jit))
  for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = MI[mat]

def box(bm, c, s, mat, rot=None, jit=0.0):
  m = Matrix.Translation(c) @ (rot or Matrix.Identity(4)) @ Matrix.Diagonal((*s, 1))
  res = bmesh.ops.create_cube(bm, size=1, matrix=m)
  for v in res['verts']:
    if jit: v.co += Vector((noise.noise(v.co * 2.3), noise.noise(v.co * 2.3 + Vector((3, 0, 0))), noise.noise(v.co * 2.3 + Vector((0, 5, 0))))) * jit
  for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = MI[mat]
  return res

def stone(bm, c, r):
  res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r, matrix=Matrix.Translation(c))
  for v in res['verts']:
    v.co = Vector(c) + (v.co - Vector(c)) * Vector((1.3, 1.0, 0.6)) * (1 + 0.35 * noise.noise(v.co * 4.0))
  for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = MI['stone']

def longhouse(name, seed, L, W, x0):
  random.seed(seed); bm = bmesh.new()
  H = 2.3; R = 0.17  # wall height, log radius
  # stone footing all round
  per = 2 * (L + W); n = int(per / 0.5)
  for i in range(n):
    t = i / n * per
    if t < L: p = (-W / 2, -L / 2 + t)
    elif t < L + W: p = (-W / 2 + (t - L), L / 2)
    elif t < 2 * L + W: p = (W / 2, L / 2 - (t - L - W))
    else: p = (W / 2 - (t - 2 * L - W), -L / 2)
    stone(bm, (p[0] + random.uniform(-0.06, 0.06), p[1] + random.uniform(-0.06, 0.06), 0.08), random.uniform(0.2, 0.28))
  # log walls: long sides run the full length plus crossed ends; gable ends interleave half a log up
  door_w, door_h = 1.1, 1.85
  nl = int(H / (2 * R * 0.92))
  for k in range(nl):
    z = 0.3 + k * 2 * R * 0.92
    for sx in (-1, 1):  # long walls
      ov = 0.35 + random.uniform(-0.05, 0.08)
      cyl(bm, (sx * W / 2, -L / 2 - ov, z), (sx * W / 2, L / 2 + ov, z), R * random.uniform(0.92, 1.05), 'wood')
    for sy in (-1, 1):  # end walls (front has a door gap)
      zz = z + R * 0.92; ov = 0.35 + random.uniform(-0.05, 0.08)
      if sy == 1 and zz < door_h + 0.3:
        cyl(bm, (-W / 2 - ov, sy * L / 2, zz), (-door_w / 2 - 0.12, sy * L / 2, zz), R, 'wood')
        cyl(bm, (door_w / 2 + 0.12, sy * L / 2, zz), (W / 2 + ov, sy * L / 2, zz), R, 'wood')
      else:
        cyl(bm, (-W / 2 - ov, sy * L / 2, zz), (W / 2 + ov, sy * L / 2, zz), R, 'wood')
  top = 0.3 + nl * 2 * R * 0.92
  # gable triangles: vertical planks
  rise = W * 0.62
  for sy in (-1, 1):
    m = int(W / 0.26)
    for i in range(m):
      x = -W / 2 + (i + 0.5) * W / m; h = rise * (1 - abs(x) / (W / 2)) + 0.05
      box(bm, (x, sy * (L / 2 + 0.02), top + h / 2), (W / m * 0.96, 0.07, h), 'wood', jit=0.004)
  # door: frame posts, lintel, dark opening, plank door ajar
  for sx in (-1, 1): cyl(bm, (sx * (door_w / 2 + 0.08), L / 2 + 0.12, 0.2), (sx * (door_w / 2 + 0.08), L / 2 + 0.12, door_h + 0.35), 0.11, 'wood', 8)
  cyl(bm, (-door_w / 2 - 0.4, L / 2 + 0.12, door_h + 0.35), (door_w / 2 + 0.4, L / 2 + 0.12, door_h + 0.35), 0.13, 'wood', 8)
  box(bm, (0, L / 2 - 0.05, 0.25 + door_h / 2), (door_w, 0.05, door_h), 'dark')
  box(bm, (door_w * 0.32, L / 2 + 0.35, 0.25 + door_h / 2), (0.08, door_w * 0.95, door_h), 'wood', Matrix.Rotation(0.5, 4, 'Z'), 0.004)
  # porch: two posts and a short roof over the door
  for sx in (-1, 1): cyl(bm, (sx * 1.05, L / 2 + 1.5, 0), (sx * 1.05, L / 2 + 1.5, door_h + 0.55), 0.1, 'wood', 8)
  cyl(bm, (-1.3, L / 2 + 1.5, door_h + 0.6), (1.3, L / 2 + 1.5, door_h + 0.6), 0.1, 'wood', 8)
  box(bm, (0, L / 2 + 0.85, door_h + 0.85), (2.9, 1.7, 0.16), 'thatch', Matrix.Rotation(-0.32, 4, 'X'), 0.02)
  # roof: two thick thatch slabs with overhang, a sagging ridge bundle, ragged eaves
  T = 0.34
  for sx in (-1, 1):
    eave = Vector((sx * (W / 2 + 0.55), 0, top - 0.3)); ridge = Vector((0, 0, top + rise + 0.05)); d = ridge - eave
    nrm = Vector((sx * abs(d.z), 0, abs(d.x))).normalized()  # outward/up normal of this roof side
    ctr = (eave + ridge) / 2 + nrm * (T / 2)
    rot = Matrix.Rotation(-math.atan2(d.z, d.x), 4, 'Y')
    res = box(bm, ctr, (d.length + 0.25, L + 1.4, T), 'thatch', rot)
  bmesh.ops.subdivide_edges(bm, edges=[e for e in {e for v in res['verts'] for e in v.link_edges}], cuts=6, use_grid_fill=True)
  for v in bm.verts:
    if v.link_faces and v.link_faces[0].material_index == MI['thatch']:
      low = v.co.z < top + 0.25
      v.co.z += -0.06 * (1 + math.cos(v.co.y * 2.1)) + 0.04 * noise.noise(v.co * 1.7)
      if low: v.co.z -= random.uniform(0.0, 0.12); v.co.x += math.copysign(random.uniform(0, 0.08), v.co.x)
  cyl(bm, (0, -L / 2 - 0.75, top + rise + 0.1), (0, L / 2 + 0.75, top + rise + 0.1), 0.3, 'thatch', 12, 0.3)
  for y in [(-L / 2 - 0.4) + i * (L + 0.8) / 6 for i in range(7)]:
    cyl(bm, (-0.36, y, top + rise + 0.05), (0.36, y, top + rise + 0.05), 0.05, 'rope', 6)  # ridge ties
  # crossed gable horns
  for sy in (-1, 1):
    for sx in (-1, 1):
      a = Vector((sx * 0.9, sy * (L / 2 + 0.72), top + rise - 0.55)); b = Vector((-sx * 0.45, sy * (L / 2 + 0.72), top + rise + 0.75))
      cyl(bm, a, b, 0.09, 'wood', 7)
  # smoke hole hood
  box(bm, (0, -L * 0.15, top + rise + 0.45), (0.7, 0.8, 0.22), 'thatch', None, 0.03)
  me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  for n in ORDER: o.data.materials.append(MATS[n])
  for p in me.polygons: p.use_smooth = MI['wood'] == p.material_index or MI['stone'] == p.material_index or MI['rope'] == p.material_index
  # metre UVs by box projection along each face's dominant axis (thatch runs down the slope)
  uv = me.uv_layers.new(name='UV')
  for p in me.polygons:
    n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
    for li in p.loop_indices:
      v = me.vertices[me.loops[li].vertex_index].co
      if p.material_index == MI['thatch']: u = (v.y * 0.6, (v.x if ax == 2 else v.z) * 0.6)
      elif ax == 0: u = (v.y * 0.5, v.z * 0.5)
      elif ax == 1: u = (v.x * 0.5, v.z * 0.5)
      else: u = (v.x * 0.5, v.y * 0.5)
      uv.data[li].uv = u
  o.location.x = x0
  return o

longhouse('longhouse_a', 1, 8.0, 4.4, 0)
longhouse('longhouse_b', 2, 10.0, 4.8, 0)
longhouse('longhouse_c', 3, 6.5, 4.0, 0)
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True)
print('wrote', OUT)

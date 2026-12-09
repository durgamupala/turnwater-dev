# Turnwater lifeboat (original design, no real maker's boat copied): an enclosed rescue boat built from lofted hull
# sections in Blender, painted with physically based materials, exported as glb for the game.
#   /tmp/bpyenv/bin/python tools/art/lifeboat.py public/models/lifeboat.glb
import bpy, bmesh, math, sys
from mathutils import Vector

OUT = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, rgb, rough, metal=0.0, coat=0.0, emit=None, alpha=1.0):
  m = bpy.data.materials.new(name); m.use_nodes = True
  p = m.node_tree.nodes['Principled BSDF']
  p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough; p.inputs['Metallic'].default_value = metal
  p.inputs['Coat Weight'].default_value = coat
  if emit: p.inputs['Emission Color'].default_value = (*emit, 1); p.inputs['Emission Strength'].default_value = 4.0
  if alpha < 1: p.inputs['Alpha'].default_value = alpha; m.blend_method = 'BLEND'
  return m

PAINT = mat('hull_paint', (0.83, 0.26, 0.04), 0.32, coat=0.6)          # rescue orange
WHITE = mat('canopy_white', (0.86, 0.86, 0.83), 0.38, coat=0.4)
BELOW = mat('antifoul', (0.12, 0.13, 0.14), 0.7)
FENDER = mat('fender_rubber', (0.05, 0.05, 0.055), 0.85)
GLASS = mat('window_glass', (0.02, 0.03, 0.04), 0.05, metal=0.2)
STEEL = mat('steel', (0.6, 0.6, 0.62), 0.35, metal=1.0)
LAMP = mat('lamp', (1.0, 0.75, 0.4), 0.2, emit=(1.0, 0.66, 0.3))

# ---- hull: stations along the length (x, metres), each a half section (y, z) mirrored
L, B, D = 7.6, 2.5, 1.45
def section(t):
  # t 0 = stern, 1 = bow. Beam narrows to the bow, deck sheer rises at the bow, keel deadrise sharper forward.
  half = B / 2 * (1.0 - 0.95 * max(0.0, t - 0.55) ** 1.7 / 0.45 ** 1.7) * (0.9 + 0.1 * math.sin(math.pi * min(1, t * 1.6)))
  half = max(half, 0.04)
  sheer = D + 0.25 * t ** 2.2
  dead = 0.25 + 0.55 * t ** 2
  pts = []
  n = 10
  for i in range(n + 1):
    a = i / n                                                     # 0 keel .. 1 gunwale
    y = half * math.sin(a * math.pi / 2) ** 0.7
    z = dead * (1 - a) ** 2 * 0.6 + (sheer) * a ** 1.15 - (dead * 0.6)
    pts.append((y, z))
  return pts

bm = bmesh.new()
rows = []
S = 24
for s in range(S + 1):
  t = s / S
  x = -L / 2 + L * t
  sec = section(t)
  row = [bm.verts.new((x, -y, z)) for y, z in reversed(sec[1:])] + [bm.verts.new((x, y, z)) for y, z in sec]
  rows.append(row)
for a, b in zip(rows, rows[1:]):
  for i in range(len(a) - 1):
    bm.faces.new((a[i], a[i + 1], b[i + 1], b[i]))
# transom (stern plate) and the deck that closes the hull at the gunwale
bm.faces.new(list(reversed(rows[0])))
top = [r[-1] for r in rows] + [r[0] for r in reversed(rows)]
deck = bm.faces.new(top)
hull_me = bpy.data.meshes.new('hull'); bm.to_mesh(hull_me); bm.free()
hull = bpy.data.objects.new('hull', hull_me); bpy.context.collection.objects.link(hull)
hull.data.materials.append(PAINT); hull.data.materials.append(BELOW)
# below the waterline: antifoul
hull.data.materials.append(WHITE)
for f in hull.data.polygons:
  c = f.center
  f.material_index = 2 if len(f.vertices) > 4 else (1 if c.z < 0.15 else 0)
sub = hull.modifiers.new('sub', 'SUBSURF'); sub.levels = 1
sol = hull.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.04

# ---- deck and enclosed canopy (two rounded shells), windows, fender, rails, lamp mast
def rounded_box(name, size, loc, r, m, seg=4):
  bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
  o = bpy.context.object; o.name = name; o.scale = size
  bpy.ops.object.transform_apply(scale=True)
  bv = o.modifiers.new('bev', 'BEVEL'); bv.width = r; bv.segments = seg
  o.data.materials.append(m)
  return o

canopy = rounded_box('canopy', (4.6, 2.05, 0.95), (-0.55, 0, D + 0.5), 0.38, WHITE, 6)
cab = rounded_box('helm', (1.35, 1.25, 0.6), (-1.6, 0, D + 1.2), 0.25, WHITE, 5)
for side in (-1, 1):
  for i in range(5):
    w = rounded_box('win', (0.42, 0.04, 0.26), (-2.3 + i * 0.85, side * 1.03, D + 0.62), 0.08, GLASS, 3)
  rounded_box('helmwin', (0.9, 0.04, 0.22), (-1.6, side * 0.63, D + 1.3), 0.06, GLASS, 3)
rounded_box('helmfront', (0.04, 0.9, 0.22), (-0.93, 0, D + 1.3), 0.06, GLASS, 3)
# fender: a ring of rubber along the gunwale
curve = bpy.data.curves.new('fender', 'CURVE'); curve.dimensions = '3D'; curve.bevel_depth = 0.09; curve.bevel_resolution = 4
sp = curve.splines.new('POLY')
pts = []
for s in range(S + 1):
  t = s / S; sec = section(t); y, z = sec[-1]; pts.append((-L / 2 + L * t, y * 1.02, z - 0.12))
for s in range(S, -1, -1):
  t = s / S; sec = section(t); y, z = sec[-1]; pts.append((-L / 2 + L * t, -y * 1.02, z - 0.12))
sp.points.add(len(pts) - 1)
for p, q in zip(sp.points, pts): p.co = (*q, 1)
sp.use_cyclic_u = True
fo = bpy.data.objects.new('fender', curve); bpy.context.collection.objects.link(fo); fo.data.materials.append(FENDER)
# lamp mast with a lit lantern
bpy.ops.mesh.primitive_cylinder_add(radius=0.035, depth=1.3, location=(-1.6, 0, D + 2.15)); m = bpy.context.object; m.data.materials.append(STEEL)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.11, location=(-1.6, 0, D + 2.85)); lmp = bpy.context.object; lmp.name = 'lamp'; lmp.data.materials.append(LAMP)
# grab line loops along the side (rope)
for side in (-1, 1):
  c2 = bpy.data.curves.new('grab', 'CURVE'); c2.dimensions = '3D'; c2.bevel_depth = 0.02
  s2 = c2.splines.new('BEZIER'); s2.bezier_points.add(8)
  for i, bp in enumerate(s2.bezier_points):
    x = -2.9 + i * 0.7; t = (x + L / 2) / L; y, z = section(t)[-1]
    bp.co = (x, side * (y + 0.06), z - 0.32 - 0.12 * (i % 2)); bp.handle_left_type = bp.handle_right_type = 'AUTO'
  g = bpy.data.objects.new('grab', c2); bpy.context.collection.objects.link(g); g.data.materials.append(FENDER)

# ---- one object, game axes (glTF Y up handled by exporter), shade smooth, apply modifiers
for o in list(bpy.context.scene.objects):
  o.select_set(True)
bpy.context.view_layer.objects.active = hull
bpy.ops.object.convert(target='MESH')
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(40))
bpy.ops.object.join()
boat = bpy.context.object; boat.name = 'lifeboat'
print('tris', sum(len(p.vertices) - 2 for p in boat.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_apply=True, export_yup=True)

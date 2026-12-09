# Year 0 camp kit: a hide hut on a pole frame (sagging hides between poles, ragged hem, door flap, smoke hole),
# a hearth (stone ring, leaning logs, char bed) and a drying rack. Vertex colours carry the patchwork of hides.
#   /tmp/bpyenv/bin/python tools/art/camp.py public/models/camp.glb
import bpy, bmesh, math, random, sys
from mathutils import Vector, Matrix, noise
OUT = [a for a in sys.argv if a.endswith('.glb')][0]
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, rgb, rough):
  m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; p = nt.nodes['Principled BSDF']
  p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough
  # multiply by vertex colour so glTF exports COLOR_0 as a factor
  vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Col'
  mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1
  mix.inputs['A'].default_value = (*rgb, 1); nt.links.new(vc.outputs['Color'], mix.inputs['B']); nt.links.new(mix.outputs['Result'], p.inputs['Base Color'])
  return m
HIDE = mat('hide', (0.42, 0.31, 0.21), 0.92)
POLE = mat('pole', (0.22, 0.16, 0.11), 0.9)
STONE = mat('stone', (0.36, 0.35, 0.33), 0.88)
CHAR = mat('char', (0.05, 0.04, 0.035), 0.95)

def finish(bm, name, mats, x0):
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  for m in mats: o.data.materials.append(m)
  for p in o.data.polygons: p.use_smooth = True
  o.location.x = x0
  # vertex colours: low-frequency patches (different hides), darker near the ground and the smoke hole
  col = me.color_attributes.new('Col', 'BYTE_COLOR', 'CORNER')
  for poly in me.polygons:
    for li in poly.loop_indices:
      v = me.vertices[me.loops[li].vertex_index].co
      n = noise.noise(v * 1.3 + Vector((x0, 0, 0)))
      patch = 0.78 + 0.32 * noise.cell(v * 0.9)
      k = (0.85 + 0.25 * n) * patch * (0.7 + 0.3 * min(1, v.z / 0.6))
      if poly.material_index == 0 and v.z > 2.6: k *= 0.6  # soot round the smoke hole
      col.data[li].color = (k, k * 0.98, k * 0.95, 1)
  return o

def log(bm, a, b, r, mi, segs=7):
  a, b = Vector(a), Vector(b); d = b - a; L = d.length
  m = Matrix.Translation((a + b) / 2) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
  res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segs, radius1=r, radius2=r * 0.85, depth=L, matrix=m)
  for v in res['verts']:
    v.co += Vector((noise.noise(v.co * 4) * r * 0.25, noise.noise(v.co * 4 + Vector((5, 0, 0))) * r * 0.25, 0))
  for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = mi

def hut(name, seed, R, H, x0):
  random.seed(seed); bm = bmesh.new()
  poles = 11; apex = Vector((0, 0, H))
  angles = [i / poles * 6.283 + random.uniform(-0.12, 0.12) for i in range(poles)]
  for a in angles:  # poles cross at the top and stick out
    foot = Vector((math.cos(a) * R, math.sin(a) * R, -0.1)); top = apex + (apex - foot).normalized() * 0.9 + Vector((random.uniform(-.1, .1), random.uniform(-.1, .1), 0))
    log(bm, foot, top, 0.05, 1, 6)
  # hide cover: rings x sectors, sag inwards between poles, ragged hem, door opening
  rings, sect = 14, 66; door = random.uniform(0, 6.28); grid = []
  for j in range(rings + 1):
    u = j / rings; row = []
    for i in range(sect):
      a = i / sect * 6.283
      # distance to nearest pole angle -> sag
      dp = min(abs(((a - p) + math.pi) % 6.283 - math.pi) for p in angles)
      sag = (dp / (math.pi / poles)) ** 2 * 0.09 * math.sin(u * math.pi) * R
      r = R * (1 - u * 0.86) - sag + noise.noise(Vector((a * 2, u * 6, seed))) * 0.03
      z = u * H * 0.86 + (noise.noise(Vector((a * 5, seed, 0))) * 0.09 if j == 0 else 0)
      row.append(bm.verts.new((math.cos(a) * r, math.sin(a) * r, z + 0.02)))
    grid.append(row)
  for j in range(rings):
    for i in range(sect):
      a = (i + 0.5) / sect * 6.283
      dd = abs(((a - door) + math.pi) % 6.283 - math.pi)
      if dd < 0.32 and j < 6: continue  # the door
      f = bm.faces.new((grid[j][i], grid[j][(i + 1) % sect], grid[j + 1][(i + 1) % sect], grid[j + 1][i])); f.material_index = 0
  # door flap pinned back
  for k in range(4):
    a0 = door + 0.32 + k * 0.05
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  return finish(bm, name, [HIDE, POLE], x0)

def hearth(name, x0):
  random.seed(7); bm = bmesh.new()
  for i in range(10):
    a = i / 10 * 6.283; r = 0.62
    res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=random.uniform(0.11, 0.17), matrix=Matrix.Translation((math.cos(a) * r, math.sin(a) * r, 0.05)))
    for v in res['verts']: v.co.z *= 0.7; v.co += v.co.normalized() * 0 + Vector((noise.noise(v.co * 7) * 0.03,) * 3)
    for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = 2
  for i in range(6):  # logs leaning in a cone
    a = i / 6 * 6.283 + 0.3
    log(bm, (math.cos(a) * 0.48, math.sin(a) * 0.48, 0.02), (math.cos(a) * 0.06, math.sin(a) * 0.06, 0.52), 0.05, 1, 6)
  res = bmesh.ops.create_circle(bm, cap_ends=True, segments=16, radius=0.5)
  for f in {f for v in res['verts'] for f in v.link_faces}: f.material_index = 3
  for v in res['verts']: v.co.z = 0.015
  bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
  return finish(bm, name, [HIDE, POLE, STONE, CHAR], x0)

def rack(name, x0):
  random.seed(9); bm = bmesh.new()
  for sx in (-1.3, 1.3):
    log(bm, (sx - 0.35, 0, 0), (sx + 0.06, 0, 1.75), 0.04, 1, 6); log(bm, (sx + 0.35, 0, 0), (sx - 0.06, 0, 1.75), 0.04, 1, 6)
  log(bm, (-1.6, 0, 1.68), (1.6, 0, 1.7), 0.035, 1, 6)
  for i in range(5):  # strips of hide drying over the bar
    x = -1.0 + i * 0.5 + random.uniform(-0.1, 0.1); w = random.uniform(0.18, 0.3); L = random.uniform(0.5, 0.9)
    vs = []
    for j in range(6):
      u = j / 5; y = math.sin(u * math.pi) * 0.03; z = 1.7 - abs(u - 0.5) * 2 * L
      side = -1 if u < 0.5 else 1
      vs.append((bm.verts.new((x - w / 2, side * 0.04 * abs(u - 0.5) * 2 + y, z)), bm.verts.new((x + w / 2, side * 0.04 * abs(u - 0.5) * 2 + y, z))))
    for j in range(5):
      f = bm.faces.new((vs[j][0], vs[j][1], vs[j + 1][1], vs[j + 1][0])); f.material_index = 0
  return finish(bm, name, [HIDE, POLE], x0)

objs = [hut('hut_a', 1, 2.5, 3.6, 0), hut('hut_b', 2, 2.0, 3.0, 7), hearth('hearth', 12), rack('rack', 16)]
for o in objs: o.select_set(True)
print('tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True)

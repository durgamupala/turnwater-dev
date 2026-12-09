# Conifers for Year 0: a tapering trunk and tiers of drooping branches, each branch a bent strip with ragged needles
# (displaced by noise), so the silhouette is organic, not a cone. Three variants in one glb.
#   /tmp/bpyenv/bin/python tools/art/trees.py public/models/trees.glb
import bpy, bmesh, math, random, sys
from mathutils import Vector, noise
OUT = [a for a in sys.argv if a.endswith('.glb')][0]
bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, rgb, rough):
  m = bpy.data.materials.new(name); m.use_nodes = True; p = m.node_tree.nodes['Principled BSDF']
  p.inputs['Base Color'].default_value = (*rgb, 1); p.inputs['Roughness'].default_value = rough; return m
BARK = mat('bark', (0.16, 0.11, 0.075), 0.95)
NEEDLE = mat('needles', (0.05, 0.085, 0.04), 0.85)

def tree(name, seed, height, spread, x0):
  random.seed(seed)
  bm = bmesh.new()
  # trunk
  bmesh.ops.create_cone(bm, cap_ends=True, segments=7, radius1=height * 0.022, radius2=height * 0.004, depth=height, matrix=__import__('mathutils').Matrix.Translation((0, 0, height / 2)))
  for f in bm.faces: f.material_index = 0
  tiers = int(height * 1.6)
  for t in range(tiers):
    z = height * (0.16 + 0.82 * t / tiers)
    k = 1 - (z / height)
    nbr = 5 + int(k * 4)
    for b in range(nbr):
      a = b / nbr * 6.283 + random.uniform(-0.3, 0.3) + t * 0.7
      L = spread * (0.15 + 0.85 * k ** 0.9) * random.uniform(0.75, 1.1)
      seg = 4; w0 = L * 0.28
      prev = None
      for i in range(seg + 1):
        u = i / seg
        droop = -(u ** 1.6) * L * 0.45
        c = Vector((math.cos(a) * L * u, math.sin(a) * L * u, z + droop))
        side = Vector((-math.sin(a), math.cos(a), 0)) * w0 * (1 - u * 0.75)
        n = noise.noise(c * 1.7 + Vector((seed, 0, 0))) * 0.12 * L
        v1 = bm.verts.new(c + side + Vector((0, 0, n))); v2 = bm.verts.new(c - side + Vector((0, 0, -n)))
        if prev:
          f = bm.faces.new((prev[0], prev[1], v2, v1)); f.material_index = 1
        prev = (v1, v2)
  me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
  o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
  o.data.materials.append(BARK); o.data.materials.append(NEEDLE); o.location.x = x0
  for p in o.data.polygons: p.use_smooth = True
  return o

objs = [tree('fir_a', 1, 9.0, 2.4, 0), tree('fir_b', 2, 12.0, 2.8, 6), tree('fir_c', 3, 6.5, 2.0, 12)]
for o in objs: o.select_set(True)
print('tris', sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_yup=True)

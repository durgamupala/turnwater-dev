# D-body skin under the tunic skirt -> leggings hide material, so a gap in wide-leg poses never shows pink skin
import bpy, sys, os
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[:2]
Z0 = float(os.environ.get('UH_Z0', '0.5')); Z1 = float(os.environ.get('UH_Z1', '1.12'))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
for o in [o for o in bpy.data.objects if o.name.startswith(('Icosphere', 'Cube'))]: bpy.data.objects.remove(o)
leg = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('hide_leggings'))
lm = leg.data.materials[0]
db = next(o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('dress_body'))
me = db.data; me.materials.append(lm); mi = len(me.materials) - 1
hand = {g.index for g in db.vertex_groups if any(t in g.name for t in ('hand', 'thumb', 'index', 'middle', 'ring', 'pinky', 'lowerarm'))}
M = db.matrix_world; n = 0
for p in me.polygons:
  z = (M @ p.center).z
  if not (Z0 < z < Z1): continue
  if any(sum(g.weight for g in me.vertices[v].groups if g.group in hand) > 0.3 for v in p.vertices): continue
  p.material_index = mi; n += 1
# the legging material's UVs: D body UVs differ, so use a plain colour from the legging base colour instead of its texture
mat2 = bpy.data.materials.new('under_hide'); mat2.use_nodes = True
b = mat2.node_tree.nodes.get('Principled BSDF'); rgb = [float(x) / 255 for x in os.environ.get('UH_RGB', '62,50,40').split(',')]
b.inputs['Base Color'].default_value = (rgb[0] ** 2.2, rgb[1] ** 2.2, rgb[2] ** 2.2, 1); b.inputs['Roughness'].default_value = 0.85
me.materials[mi] = mat2
print('UNDERHIDE faces', n)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_animations=False, export_skins=True)

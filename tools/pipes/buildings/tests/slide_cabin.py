# Synthetic cabin with a sliding door for qa/usable.py (12 Dec): clean PASS; MUT=post -> leaf hits a post mid-run (FIX);
# MUT=short -> travel 0.3 m leaves no way in (FIX).  /tmp/blender -b -P slide_cabin.py -- out.glb clean|post|short
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; OUT, MUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
def box(n, x0, y0, z0, x1, y1, z1, par=None):
  bpy.ops.mesh.primitive_cube_add(size=1, location=((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)); o = bpy.context.object
  o.scale = (x1-x0, y1-y0, z1-z0); bpy.ops.object.transform_apply(scale=True); o.name = n
  if par: o.parent = par; o.matrix_parent_inverse = par.matrix_world.inverted()
  return o
root = bpy.data.objects.new('cabin', None); bpy.context.scene.collection.objects.link(root); root['tw'] = json.dumps({'kind': 'vehicle'})
T = 0.1; W, D, H = 4, 3, 2.4
box('floor', 0, 0, -0.1, W, D, 0); box('roof', 0, 0, H, W, D, H + 0.1)
box('wall_back', 0, D - T, 0, W, D, H); box('wall_l', 0, 0, 0, T, D, H); box('wall_r', W - T, 0, 0, W, D, H)
box('wall_front_a', 0, 0, 0, 1.5, T, H); box('wall_front_b', 2.5, 0, 0, W, T, H); box('wall_front_top', 1.5, 0, 2.05, 2.5, T, H)
dn = bpy.data.objects.new('door', None); bpy.context.scene.collection.objects.link(dn); dn.location = (1.5, -0.03, 0)
dn['tw'] = json.dumps({'use': 'door', 'slide_axis': [1, 0, 0], 'travel_m': 1.0}); bpy.context.view_layer.update()
box('door_leaf', 1.45, -0.055, 0.01, 2.55, -0.005, 2.04, dn)   # runs outside the front wall, overlapping it 5 cm each side
if MUT == 'post': box('wall_post_bad', 3.2, -0.1, 0, 3.3, 0, H)   # a post in the leaf's path outside the wall
if MUT == 'short': dn['tw'] = json.dumps({'use': 'door', 'slide_axis': [1, 0, 0], 'travel_m': 0.3})
u = bpy.data.objects.new('use_seat', None); bpy.context.scene.collection.objects.link(u); u.location = (2, 1.5, 0.4); u['tw'] = json.dumps({'use': 'seat'})
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_extras=True)

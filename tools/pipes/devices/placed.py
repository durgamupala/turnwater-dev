# Placed copies (buildings thread 12 Dec): qa/coincident.py bins faces by whole millimetres, so layers 0.3 mm apart pass at the
# origin and fail once furnish.py puts the item at room coordinates. This writes 4 copies at awkward offsets and
# rotations (0/180 deg) into one glb for coincident.py.   blender -b -P placed.py -- ITEM.glb OUT.glb
import bpy, sys, math
a = sys.argv[sys.argv.index('--') + 1:]; G, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
for k, (x, y, z, r) in enumerate(((3.217, 8.575, 2.95, 0), (7.431, 12.389, 2.95, 180), (13.903 - 0.004, 4.4471, 0.0, 180), (9.66, 6.02, 0.74, 0))):
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=G)
  e = bpy.data.objects.new('slot%d' % k, None); bpy.context.scene.collection.objects.link(e); e.location = (x, y, z); e.rotation_euler = (0, 0, math.radians(r))
  for o in set(bpy.data.objects) - before - {e}:
    if o.parent is None: o.parent = e
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')

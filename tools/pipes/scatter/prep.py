# Ground cover pipeline, Blender step: join, decimate to a budget (LOD0) + 30% (LOD1), base at z=0, export glb.
#   python prep.py -- IN.gltf OUT.glb TRIS NAME
import bpy, sys, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, TRIS, NAME = a[0], a[1], int(a[2]), a[3]; SPLIT = (a[4] != '0') if len(a) > 4 else True
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
# Poly Haven ships several variants side by side (grass clumps, stones): keep each as its own variant node set
ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
bpy.ops.object.select_all(action='DESELECT')
for o in ms: o.select_set(True)
bpy.context.view_layer.objects.active = ms[0]
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in list(bpy.context.scene.objects):
  if o.type != 'MESH': bpy.data.objects.remove(o)
parts = list(ms)
if not SPLIT and len(parts) > 1:
  bpy.ops.object.select_all(action='DESELECT')
  for o in parts: o.select_set(True)
  bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts = [bpy.context.view_layer.objects.active]
if len(parts) == 1 and SPLIT:
  bpy.ops.object.select_all(action='DESELECT'); parts[0].select_set(True); bpy.context.view_layer.objects.active = parts[0]
  bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.separate(type='LOOSE'); bpy.ops.object.mode_set(mode='OBJECT')
  parts = [o for o in bpy.context.scene.objects if o.type == 'MESH']
  if len(parts) > 12 or len(parts) < 2:      # grass blades etc.: loose parts are not variants, keep whole
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); parts = [bpy.context.view_layer.objects.active]
total = sum(len(p.data.polygons) for p in parts); out = []; sizes = []
for k, ob in enumerate(parts):
  vs = [v.co for v in ob.data.vertices]
  if len(vs) < 8: bpy.data.objects.remove(ob); continue
  mn = mathutils.Vector([min(v[i] for v in vs) for i in range(3)]); mx = mathutils.Vector([max(v[i] for v in vs) for i in range(3)])
  ob.data.transform(mathutils.Matrix.Translation(-mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z)))); ob.location = (0, 0, 0)
  budget = max(60, int(TRIS / max(1, min(len(parts), 4))))
  for j, frac in enumerate((1.0, 0.3)):
    o = ob.copy(); o.data = ob.data.copy(); bpy.context.collection.objects.link(o); o.name = '%s_v%d_LOD%d' % (NAME, len(sizes), j)
    n = sum(len(p.vertices) - 2 for p in o.data.polygons); want = max(40, int(budget * frac))
    if n > want:
      d = o.modifiers.new('d', 'DECIMATE'); d.ratio = want / n; d.use_collapse_triangulate = True
      bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='d')
    o.location.x = len(sizes) * 0.0
  sizes.append([round(x, 2) for x in (mx - mn)]); bpy.data.objects.remove(ob)
lods = sizes
bpy.ops.object.select_all(action='DESELECT')
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB')
print('PREP', NAME, 'variants', len(sizes), 'sizes', sizes[:4])

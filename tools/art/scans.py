# Tidewright: Poly Haven CC0 photo-scans made game-ready. Import the 1k glTF, join, decimate to a triangle budget
# (the scan's normal map keeps the detail), centre on the base, export glb.
#   /tmp/bpyenv/bin/python tools/art/scans.py -- IN.gltf OUT.glb TRIS [NAME]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
IN, OUT, TRIS = a[0], a[1], int(a[2]); NAME = a[3] if len(a) > 3 else 'scan'
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
for o in meshes:
  o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
by_mat = {}
for o in meshes:
  m = o.data.materials[0].name if o.data.materials else ''
  by_mat.setdefault(m, []).append(o)
total = sum(len(o.data.polygons) for o in meshes)
for o in meshes:
  n = len(o.data.polygons)
  share = max(1, int(TRIS * n / max(1, total)))
  if n > share:
    d = o.modifiers.new('dec', 'DECIMATE'); d.ratio = share / n; d.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='dec')
# base at y=0 (Blender z), centred in x/y
import mathutils
mn = mathutils.Vector((1e9,) * 3); mx = -mn
for o in meshes:
  for v in o.data.vertices:
    p = o.matrix_world @ v.co; mn = mathutils.Vector(map(min, mn, p)); mx = mathutils.Vector(map(max, mx, p))
off = mathutils.Vector(((mn.x + mx.x) / 2, (mn.y + mx.y) / 2, mn.z))
for o in meshes:
  o.data.transform(mathutils.Matrix.Translation(-off)); o.location = (0, 0, 0)
for o in bpy.context.scene.objects:
  if o.type != 'MESH': o.select_set(False)
bpy.ops.object.select_all(action='DESELECT')
for o in meshes: o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
meshes[0].name = NAME
print('TRIS', sum(len(p.vertices) - 2 for p in meshes[0].data.polygons), 'SIZE', [round(x, 2) for x in (mx - mn)])
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=88)
print('EXPORTED')

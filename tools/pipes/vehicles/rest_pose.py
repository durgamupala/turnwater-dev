# Field-shot pose for a travois: built as used (crossing held up at ~1 m where the puller stands), but photographed with
# nobody pulling it the raised crossing hangs in the air and the whole frame reads as floating (vehicles14, 11 Dec).
# A travois at rest lies with its crossing down on the ground: rotate about the dragging tail ends until the highest
# point (the crossing) meets the ground plane. Only the photo uses this copy; fit/physics keep the used pose.
#   blender -b -P rest_pose.py -- IN_bl.glb OUT_bl.glb
import bpy, sys, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0])
obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
vs = [o.matrix_world @ v.co for o in obs for v in o.data.vertices]
lo = min(v.z for v in vs); xmin = min(v.x for v in vs); xmax = max(v.x for v in vs)
hi = max(vs, key=lambda v: v.z)
end = xmin if abs(hi.x - xmax) < abs(hi.x - xmin) else xmax          # tail = the end away from the crossing
tail = [v for v in vs if abs(v.x - end) < 0.15 * (xmax - xmin)]; pivot = mathutils.Vector((end, 0, min(v.z for v in tail)))
# angle that brings the crossing's lowest underside to the ground: rotate about the y axis through the pivot
top = [v for v in vs if abs(v.x - hi.x) < 0.1 * (xmax - xmin)]; under = min(top, key=lambda v: v.z)
ang = math.atan2(under.z - pivot.z, abs(under.x - pivot.x)) * (1 if under.x > pivot.x else -1)
R = mathutils.Matrix.Translation(pivot) @ mathutils.Matrix.Rotation(ang, 4, 'Y') @ mathutils.Matrix.Translation(-pivot)
roots = [o for o in bpy.context.scene.objects if o.parent is None]
for o in roots: o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
lo2 = min((o.matrix_world @ v.co).z for o in obs for v in o.data.vertices)
for o in roots: o.location.z -= lo2 - lo
print('REST_POSE angle deg', round(math.degrees(ang), 1))
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_image_format='WEBP')

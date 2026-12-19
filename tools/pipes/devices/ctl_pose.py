# Pose a real-scan control like our item lies (19 Dec: the Poly Haven pliers scan STANDS on its grips while ours lies
# flat, so top_check compared its steel nose with our whole flat tool, and paste/photo framed different things).
#   $BL ctl_pose.py -- IN.gltf OUT.glb "rx ry rz"   (degrees, XYZ Euler, applied about the scan's own centre)
# Then the scan is dropped so its lowest point sits on z = 0 and centred in x/y, as our items are built.
import bpy, sys, math
from mathutils import Euler, Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; src, dst = a[0], a[1]; rx, ry, rz = (float(x) for x in a[2].split())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
R = Euler((math.radians(rx), math.radians(ry), math.radians(rz)), 'XYZ').to_matrix().to_4x4()
roots = [o for o in bpy.context.scene.objects if o.parent is None]
for o in roots: o.matrix_world = R @ o.matrix_world
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in bpy.context.scene.objects if o.type == 'MESH' for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
T = Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
for o in roots: o.matrix_world = T @ o.matrix_world
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB')
print('CTL_POSE', src, dst, rx, ry, rz, 'size', [round(hi[i] - lo[i], 3) for i in range(3)])

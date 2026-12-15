# Front + side orthographic renders of a real scan with the pixel->world mapping, for 3D body keypoints
# (scan/kp_lm.py reads MediaPipe Pose landmarks on them; hybrid/fit_scan.py KP=... turns them into joint targets).
#   blender -b -P kp_shot.py -- SCAN.glb OUT_DIR        -> OUT/front.png, OUT/side.png, OUT/kp_cam.json
# Scan faces -Y and stands on z=0 (scan/to_glb.py). Front camera looks +Y; side camera looks -X (sees the right side).
import bpy, sys, os, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCAN, OUT = A[0], A[1]; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SCAN)
ms = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in ms for i, v in enumerate(o.data.vertices) if i % 7 == 0]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2; H = hi.z - lo.z; S = max(H, hi.x - lo.x, hi.y - lo.y) * 1.12
RX, RY = 640, 960
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = S; cam.data.clip_start = 0.01; cam.data.clip_end = 20
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (0.75, 0.75, 0.75)
li = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); li.data.energy = 3; sc.collection.objects.link(li)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.device = 'CPU'
sc.render.resolution_x = RX; sc.render.resolution_y = RY
meta = {'S': S, 'RX': RX, 'RY': RY, 'c': list(c)}
# front: camera at -Y looking +Y; image right = +X, image up = +Z
cam.location = (c.x, lo.y - 3.0, c.z); cam.rotation_euler = (math.pi / 2, 0, 0); li.rotation_euler = (math.radians(50), 0, math.radians(20))
sc.render.filepath = os.path.join(OUT, 'front.png'); bpy.ops.render.render(write_still=True)
# side: camera at -X looking +X; image right = -Y, image up = +Z
cam.location = (lo.x - 3.0, c.y, c.z); cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2); li.rotation_euler = (math.radians(50), 0, math.radians(-70))
sc.render.filepath = os.path.join(OUT, 'side.png'); bpy.ops.render.render(write_still=True)
json.dump(meta, open(os.path.join(OUT, 'kp_cam.json'), 'w'))
print('KP_SHOT', OUT)

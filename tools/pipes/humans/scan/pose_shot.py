# Front render of a real scan for the pose gate (scan/pose_gate.py): the HSRD pose metadata is not reliable (humans3c,
# 12 Dec: "Finger Spread" and "None" bodies were kneeling with one arm raised; a "Relaxed standing" one had a hand on her
# chin), so the pose is read from the scan itself.
#   blender -b -P pose_shot.py -- SCAN.glb OUT.png        (scan faces -Y, stands on z=0, as scan/to_glb.py writes it)
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SCAN, OUT = A[0], A[1]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SCAN)
ms = [o for o in sc.objects if o.type == 'MESH']
pts = [o.matrix_world @ v.co for o in ms for i, v in enumerate(o.data.vertices) if i % 7 == 0]
lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2; H = hi.z - lo.z; S = max(H, hi.x - lo.x) * 1.12
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = S; cam.data.clip_start = 0.01; cam.data.clip_end = 20
cam.location = (c.x, lo.y - 3.0, c.z); cam.rotation_euler = (math.pi / 2, 0, 0)
sc.world = sc.world or bpy.data.worlds.new('w'); sc.world.color = (0.75, 0.75, 0.75)
li = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); li.data.energy = 3; li.rotation_euler = (math.radians(50), 0, math.radians(20)); sc.collection.objects.link(li)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 8; sc.cycles.device = 'CPU'
if os.environ.get('GPU'):
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
sc.render.resolution_x = 512; sc.render.resolution_y = 768; sc.render.film_transparent = False
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True)
print('POSE_SHOT', OUT, 'H=%.2f' % H)

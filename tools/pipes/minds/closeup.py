# Close-up sheet of one minds build: Cycles crops at its joints, so small parts (pegs, lashings, wires, hinges) can be
# checked by eye at the distance a player walks up to them. Not a gate: the whole-object shots on the pod are judged;
# this is for finding what they are too far away to show.
#   python-with-bpy closeup.py BUILD.glb design.json OUT.png [N=6] [SPP=32]
import sys, json, math, os
import bpy, mathutils
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
glb, dj, out = A[0], A[1], A[2]; N = int(A[3]) if len(A) > 3 else 6; SPP = int(A[4]) if len(A) > 4 else 32
D = json.load(open(dj))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = SPP; sc.cycles.device = 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 480, 360; sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.65, 0.8, 1)
w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sun.data.energy = 3.5; sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(50), 0, math.radians(35))
bpy.ops.mesh.primitive_plane_add(size=40); gr = bpy.context.object
gm = bpy.data.materials.new('ground'); gm.use_nodes = True; gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.12, 0.1, 0.08, 1); gr.data.materials.append(gm)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35; cam.data.clip_start = 0.005
# joints, spread out: farthest-point picks from the joint positions
J = [j for j in D.get('joints', []) if j.get('at')]
pts = np.array([j['at'] for j in J], float)
pick = [int(np.argmax(pts[:, 2]))] if len(pts) else []
while len(pick) < min(N, len(pts)):
  dmin = np.min(np.linalg.norm(pts[:, None] - pts[pick][None], axis=2), axis=1); pick.append(int(np.argmax(dmin)))
tiles = []
for k, i in enumerate(pick):
  p = mathutils.Vector(pts[i]); d = 0.22
  # the camera must see the joint: try 12 angles from the spread start and keep the first whose sight line to the joint
  # is not blocked before it (a camera inside a beam rendered a black crop) and whose eye is not inside a part
  dg = bpy.context.evaluated_depsgraph_get(); eye = None
  for t in range(12):
    a = math.radians(30 + 75 * k + 30 * t); e = p + mathutils.Vector((d * math.cos(a), d * math.sin(a), 0.12))
    v = p - e; L = v.length; hit = sc.ray_cast(dg, e, v.normalized(), distance=L * 0.85)[0]
    if not hit:
      up = [sc.ray_cast(dg, e, mathutils.Vector(u), distance=5)[0:3] for u in ((0, 0, 1), (1, 0, 0), (0, 1, 0))]
      inside = any(h and n.dot(mathutils.Vector(u)) > 0 for (h, loc, n), u in zip(up, ((0, 0, 1), (1, 0, 0), (0, 1, 0))))
      if not inside: eye = e; break
  if eye is None: eye = p + mathutils.Vector((d * math.cos(math.radians(30 + 75 * k)), d * math.sin(math.radians(30 + 75 * k)), 0.12)); print('CLOSEUP blocked view', J[i]['id'])
  cam.location = eye; cam.rotation_euler = (p - eye).to_track_quat('-Z', 'Y').to_euler()
  f = '/tmp/_closeup_%d.png' % k; sc.render.filepath = f; bpy.ops.render.render(write_still=True); tiles.append((f, J[i]['id']))
from PIL import Image, ImageDraw
W, H = 480, 360; cols = min(3, max(1, len(tiles))); rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (W * cols, H * rows), (20, 20, 20)); dr = ImageDraw.Draw(sheet)
for k, (f, name) in enumerate(tiles):
  x, y = W * (k % cols), H * (k // cols); sheet.paste(Image.open(f).convert('RGB'), (x, y)); dr.text((x + 6, y + 6), name, fill=(255, 255, 0))
sheet.save(out); print('CLOSEUP', out, len(tiles))

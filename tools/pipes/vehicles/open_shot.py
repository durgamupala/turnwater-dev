# Render a vehicle with every opening panel (tw_hinge nodes from fit_vehicle.py) swung open by FRACTION of its range,
# exactly as the game would turn them: checks the glb contract (node origin on the hinge, axis, open_deg).
#   blender -b -P open_shot.py -- MODEL_bl.glb OUT_PREFIX FRACTION   -> OUT_PREFIX_0.png (front 3/4), _1.png (rear 3/4)
import bpy, sys, json, math, mathutils
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT, FR = a[0], a[1], float(a[2])
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
for o in list(sc.objects):
  if o.type == 'MESH' and '_LOD' in o.name and o.name.rsplit('_LOD', 1)[1][:1] != '0': bpy.data.objects.remove(o)
n = 0
for o in sc.objects:
  h = o.get('tw_hinge')
  if not h: continue
  h = json.loads(h)
  if h.get('open_deg') is None: continue   # wheels and steered parts (kind wheel/steer) are not opening panels
  if h.get('slide_gltf'):   # sliding leaf (highward PR 62): translate along slide instead of turning
    sg = mathutils.Vector(h['slide_gltf']); o.location += mathutils.Vector((sg.x, -sg.z, sg.y)) * FR; n += 1; continue
  ax = mathutils.Vector(h['axis_gltf'])   # node-local axis in glTF frame; Blender importer converts back
  axb = mathutils.Vector((ax.x, -ax.z, ax.y))
  o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = mathutils.Quaternion(axb, math.radians(h['open_deg'] * FR)) @ o.rotation_quaternion; n += 1
print('OPENED', n)
ms = [o for o in sc.objects if o.type == 'MESH']
bpy.context.view_layer.update()
V = [o.matrix_world @ mathutils.Vector(b) for o in ms for b in o.bound_box]
lo = mathutils.Vector([min(v[k] for v in V) for k in range(3)]); hi = mathutils.Vector([max(v[k] for v in V) for k in range(3)]); c = (lo + hi) / 2
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.render.resolution_x, sc.render.resolution_y = 1200, 760
import os as _os; sys.path.insert(0, _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), '..', 'qa'))
from cycles_gpu import use_gpu; use_gpu(sc)   # pods: Cycles on the GPU for real, logs CYCLES_DEVICE (12 Dec)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.6, 0.68, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.8
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(45), 0, math.radians(40))); bpy.context.object.data.energy = 3.5
bpy.ops.mesh.primitive_plane_add(size=40, location=(c.x, c.y, lo.z))
sc.view_settings.view_transform = 'AgX'
DIST = max(hi - lo) * 1.15
for i, (az, el) in enumerate(((-40, 18), (200, 22), (70, 12))):   # front 3/4 starboard, rear 3/4, port side
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 35
  d = mathutils.Vector((math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
  cam.location = c + d * DIST; cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
  sc.render.filepath = OUT + '_%d.png' % i; bpy.ops.render.render(write_still=True)

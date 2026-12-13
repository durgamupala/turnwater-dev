# Blockout from a built model (13 Dec, owner: try several ways for cars and people, keep what reads most real).
# Renders a crafted glb in the same studio framing as blockout.py, so concept.py can paint a photo over it:
#   MODE=clay : plain clay, shape only (image-to-3D path: the image model invents the surface)
#   MODE=tex  : our own baked materials (hybrid path: low denoise keeps our design, the photo model adds real-world look)
#   blender -b -P blk_glb.py -- MODEL.glb OUT.png [clay|tex]
import bpy, sys, math, mathutils, os
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]; MODE = a[2] if len(a) > 2 else 'clay'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
except Exception as _e: print('CYCLES_DEVICE_ERR', repr(_e)[:80])
sc.cycles.samples = 64; sc.cycles.use_denoising = True; sc.render.resolution_x = sc.render.resolution_y = 1024; sc.view_settings.view_transform = 'AgX'
bpy.ops.import_scene.gltf(filepath=SRC)
ms = [o for o in sc.objects if o.type == 'MESH']
if MODE == 'clay':
  clay = bpy.data.materials.new('clay'); clay.use_nodes = True; b = clay.node_tree.nodes['Principled BSDF']
  b.inputs['Base Color'].default_value = (0.16, 0.11, 0.07, 1); b.inputs['Roughness'].default_value = 0.8
  for o in ms: o.data.materials.clear(); o.data.materials.append(clay)
X = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = mathutils.Vector([min(p[k] for p in X) for k in range(3)]); hi = mathutils.Vector([max(p[k] for p in X) for k in range(3)])
c = (lo + hi) / 2; ext = hi - lo; size = max(ext.x, ext.y, ext.z)
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.75, 0.75, 0.76, 1)
bpy.ops.mesh.primitive_plane_add(size=max(50, size * 8), location=(c.x, c.y, lo.z)); g = bpy.context.object; gm = bpy.data.materials.new('bg'); gm.use_nodes = True
gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.7, 0.7, 0.71, 1); g.data.materials.append(gm)
for off, e in (((1, -1, 1.5), 110), ((-1, -0.5, 1.0), 45)):
  l = bpy.data.objects.new('l', bpy.data.lights.new('l', 'AREA')); l.data.energy = e * (size / 2) ** 2; l.data.size = size; l.location = c + mathutils.Vector(off) * size
  l.rotation_euler = (c - l.location).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(l)
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 50
dist = size / (2 * math.tan(math.radians(39.6) / 2)) / 0.9   # fill the frame: image-to-3D needs the object large
az = math.radians(35); cam.location = c + mathutils.Vector((math.sin(az) * dist * 0.9, -math.cos(az) * dist * 0.9, dist * 0.3))
cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('BLOCKOUT_DONE glb', MODE)

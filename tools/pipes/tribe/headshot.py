# Front head+shoulders photo of a rigged person at rest (for heads.py --crops when the pod lost the concept photo).
#   blender -b -P headshot.py -- PERSON_bl.glb OUT.png [RES]
# Same framing heads.py's crop_head gives (head + neck + top of shoulders, ~1.75 neck heights), plain light grey.
import bpy, sys, os, math
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = A[0], A[1]; RES = int(A[2]) if len(A) > 2 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
bpy.ops.import_scene.gltf(filepath=SRC)
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
for pb in arm.pose.bones: pb.matrix_basis.identity()
bpy.context.view_layer.update()
pts = []
dg = bpy.context.evaluated_depsgraph_get()
for o in [o for o in bpy.data.objects if o.type == 'MESH']:
  e = o.evaluated_get(dg); m = e.to_mesh(); pts += [e.matrix_world @ v.co for v in m.vertices]; e.to_mesh_clear()
top = max(p.z for p in pts); H = top - min(p.z for p in pts)
hb = arm.matrix_world @ arm.pose.bones['Head'].head
fw = Vector((0, 0, 0))
for sd in ('_l', '_r'): fw += (arm.matrix_world @ arm.pose.bones['ball' + sd].head) - (arm.matrix_world @ arm.pose.bones['foot' + sd].head)
fw.z = 0; fw.normalize()
side = (top - hb.z) * 2.6 + 0.06   # crown to under the chin + neck + shoulder tops
tgt = Vector((hb.x, hb.y, top - side * 0.47))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.78, 0.78, 0.8, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
bpy.ops.object.light_add(type='AREA', location=tgt + fw * 1.2 + Vector((0.5, 0, 0.6))); L = bpy.context.object; L.data.energy = 55; L.data.size = 1.2
L.rotation_euler = (tgt - L.location).to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = side; cam.location = tgt + fw * 2.0
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
sc.render.engine = 'CYCLES'; sc.cycles.samples = 64; sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = sc.render.resolution_y = RES
sc.render.filepath = OUT; bpy.ops.render.render(write_still=True); print('HEADSHOT', OUT, round(side, 3))

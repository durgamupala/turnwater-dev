# Keep only the named object(s) of a multi-object scan set (Poly Haven ships several plants side by side in one file,
# 1 m apart: joined, a dandelion "plant" became a 4.2 m row; split by loose parts, a single leaf + stalk).
#   blender -b -P pick.py -- IN.gltf OUT.glb SUBSTRING[,SUBSTRING]
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]; IN, OUT, KEEP = a[0], a[1], a[2].split(',')
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
keep = [o for o in bpy.context.scene.objects if o.type == 'MESH' and any(k in o.name for k in KEEP)]
for o in list(bpy.context.scene.objects):
  if o not in keep: bpy.data.objects.remove(o, do_unlink=True)
for o in keep: o.matrix_world = o.matrix_world.copy(); o.location.x = o.location.y = 0; o.select_set(True)
# PICK_CLUSTER="n,r" (13 Dec): a tussock is a dense mound of hundreds of blades; one Poly Haven grass clump is a thin
# 15-40 cm tuft (pre-check: detail low, a planted-looking sparse tuft). n turned/offset copies of every kept clump within r m.
import os, random, math
if os.environ.get('PICK_CLUSTER'):
  n_, r_ = os.environ['PICK_CLUSTER'].split(','); n_, r_ = int(n_), float(r_); rr = random.Random(5)
  for o in list(keep):
    for k in range(n_ - 1):
      c = o.copy(); c.data = o.data; bpy.context.scene.collection.objects.link(c); a_ = rr.uniform(0, 2 * math.pi); d_ = r_ * math.sqrt(rr.random())
      c.location = (d_ * math.cos(a_), d_ * math.sin(a_), 0); c.rotation_euler = (0, 0, rr.uniform(0, 2 * math.pi)); s_ = rr.uniform(0.8, 1.15); c.scale = (s_, s_, s_)
      c.select_set(True); keep.append(c)
  bpy.context.view_layer.objects.active = keep[0]; bpy.ops.object.make_single_user(object=True, obdata=True); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); bpy.ops.object.join()
  keep = [bpy.context.view_layer.objects.active]
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_extras=True)   # keeps material tw_solid (bark on a leaf atlas)
print('PICK', [o.name for o in keep])

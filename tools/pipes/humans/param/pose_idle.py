# Static idle-pose copy of a rigged body (+ its hair) for the field shot / photo bar: every armature plays Idle_Loop
# at mid-clip, every skinned mesh is frozen as posed, materials kept (12 Dec: the B field shot used mh_rig's untextured
# idle_posed.glb, so the photo bar judged flat pink skin with no underclothes or hair).
#   blender -b -P pose_idle.py -- BODY_bl.glb MOTION.glb OUT.glb [HAIR_bl.glb ...]
import bpy, sys
A = sys.argv[sys.argv.index('--') + 1:]; BODY, MOT, OUT = A[:3]; EXTRA = A[3:]
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for f in [BODY] + EXTRA: bpy.ops.import_scene.gltf(filepath=f)
mine = [o for o in bpy.data.objects]
b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=MOT)
for o in [o for o in bpy.data.objects if o not in b0]: bpy.data.objects.remove(o, do_unlink=True)
idle = next(a for a in bpy.data.actions if a.name.startswith('Idle_Loop'))
for o in [o for o in mine if o.type == 'ARMATURE']:
  o.animation_data_create(); o.animation_data.action = idle
  if hasattr(idle, 'slots') and len(idle.slots): o.animation_data.action_slot = idle.slots[0]
sc.frame_set(int(sum(idle.frame_range) / 2)); dg = bpy.context.evaluated_depsgraph_get(); out = []
for o in [o for o in mine if o.type == 'MESH' and len(o.data.vertices) >= 200]:
  me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); t = bpy.data.objects.new(o.name + '_posed', me); sc.collection.objects.link(t)
  t.matrix_world = o.matrix_world.copy(); out.append(t)
for o in bpy.data.objects: o.select_set(o in out)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_skins=False, export_animations=False, export_image_format='JPEG', export_jpeg_quality=92)
print('POSE_IDLE', OUT, len(out), 'meshes')

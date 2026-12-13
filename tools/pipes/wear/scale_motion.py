# Bake a body type's tw.pelvis_scale into a copy of its clip set (pelvis translation track x scale), so every gate
# (world_rules, sleeve_pit, make.py) plays the clips as the game does for that body. Shared gates don't read
# pelvis_scale themselves (12 Dec).
#   blender -b -P scale_motion.py -- body.glb motion.glb out.glb   -> prints PELVIS_SCALE s (writes out only if s != 1)
import bpy, sys, json
a = sys.argv[sys.argv.index('--') + 1:]; body, motion, out = a[0], a[1], a[2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=body)
s = 1.0
for o in bpy.context.scene.objects:
  if o.type == 'ARMATURE' and o.get('tw'):
    try: s = float(json.loads(o['tw']).get('pelvis_scale', 1.0))
    except Exception: pass
print('PELVIS_SCALE', s, flush=True)
if abs(s - 1.0) > 1e-4:
  bpy.ops.wm.read_factory_settings(use_empty=True)
  bpy.ops.import_scene.gltf(filepath=motion)
  for act in bpy.data.actions:
    for fc in act.fcurves:
      if fc.data_path == 'pose.bones["pelvis"].location':
        for kp in fc.keyframe_points: kp.co[1] *= s; kp.handle_left[1] *= s; kp.handle_right[1] *= s
  for o in bpy.context.scene.objects:
    if o.type == 'ARMATURE' and o.animation_data is None: o.animation_data_create()
  bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_animations=True, export_animation_mode='ACTIONS', export_extras=True)
  print('SCALED_MOTION', out, flush=True)

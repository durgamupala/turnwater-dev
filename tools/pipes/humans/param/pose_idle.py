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
import os
CLIP = os.environ.get('POSE_CLIP', 'Idle_Loop'); FRAC = float(os.environ.get('POSE_FRAC', '0.5'))   # 13 Dec: mocap idle reads less stiff
idle = next(a for a in bpy.data.actions if a.name.startswith(CLIP))
for o in [o for o in mine if o.type == 'ARMATURE']:
  o.animation_data_create(); o.animation_data.action = idle
  if hasattr(idle, 'slots') and len(idle.slots): o.animation_data.action_slot = idle.slots[0]
f0, f1 = idle.frame_range; sc.frame_set(int(f0 + (f1 - f0) * FRAC))
if os.environ.get('POSE_WEIGHT'):   # Duet 15 Dec, people realism A/B: weight on one leg, feet planted (param/weight_shift.py)
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import weight_shift
  # heading is read off the pelvis below: take it from the clip's pelvis, before the hip drop tips it (a tipped pelvis
  # turned the figure ~70 deg to profile in the field shot)
  PELV0 = {o.name: (o.pose.bones.get('pelvis') or o.pose.bones[0]).matrix.copy() for o in mine if o.type == 'ARMATURE'}
  for o in [o for o in mine if o.type == 'ARMATURE']: print('POSE_WEIGHT', weight_shift.apply(o, sc))
dg = bpy.context.evaluated_depsgraph_get(); out = []
for o in [o for o in mine if o.type == 'MESH' and len(o.data.vertices) >= 200]:
  me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); t = bpy.data.objects.new(o.name + '_posed', me); sc.collection.objects.link(t)
  t.matrix_world = o.matrix_world.copy(); out.append(t)
# mocap clips carry the performer's heading (CMU 18_08 faces away): turn the posed copy back so the pelvis faces as at rest
import math
from mathutils import Matrix, Vector
am = next((o for o in mine if o.type == 'ARMATURE'), None)
if am is not None and os.environ.get('POSE_FACE', '1') == '1':
  pb = am.pose.bones.get('pelvis') or am.pose.bones[0]; bb = am.data.bones[pb.name]
  def yaw(M):
    f = (am.matrix_world.to_3x3() @ M.to_3x3()) @ Vector((0, 1, 0)); f.z = 0
    return math.atan2(f.y, f.x)
  dy = yaw(bb.matrix_local) - yaw(globals().get('PELV0', {}).get(am.name, pb.matrix))
  piv = am.matrix_world @ pb.head; piv.z = 0
  R = Matrix.Translation(piv) @ Matrix.Rotation(dy, 4, 'Z') @ Matrix.Translation(-piv)
  for t in out: t.matrix_world = R @ t.matrix_world
  print('POSE_FACE turned %.0f deg' % math.degrees(dy))
for o in bpy.data.objects: o.select_set(o in out)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_skins=False, export_animations=False, export_image_format='JPEG', export_jpeg_quality=92)
print('POSE_IDLE', OUT, len(out), 'meshes')

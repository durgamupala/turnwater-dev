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
import os, json, math
from mathutils import Matrix, Vector
CLIP = os.environ.get('POSE_CLIP', 'Idle_Loop'); FRAC = float(os.environ.get('POSE_FRAC', '0.5'))   # 13 Dec: mocap idle reads less stiff
# POSE_SCAN=fit.json (16 Dec): the scanned person's own fitted stance (hybrid/fit_scan.py 'scan_pose') instead of a
# clip frame: a real person's spine, neck and head carriage (owner: mocap idles read paralysed/hunched/hollow-backed)
# POSE_HAND_RELAX=1 (with POSE_SCAN): the scan pose keys no fingers; key a relaxed gathered hand, pads resting on the hip
PS = os.environ.get('POSE_SCAN')
if PS:
  from mathutils import Quaternion
  sp = json.load(open(PS))['scan_pose']
  for o in [o for o in mine if o.type == 'ARMATURE']:
    for pb in o.pose.bones:
      if pb.name in sp: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(sp[pb.name])
  bpy.context.view_layer.update()
  # head carriage measured against the real person (MediaPipe ear->nose pitch on side renders, scan vs figure):
  # HEAD_PITCH_DEG tips the head down (+) about the body's side axis, NECK_SHARE of it in neck_01
  hp = float(os.environ.get('HEAD_PITCH_DEG', '0'))
  if hp:
    for o in [o for o in mine if o.type == 'ARMATURE']:
      side = (o.pose.bones['clavicle_l'].head - o.pose.bones['clavicle_r'].head).normalized() if 'clavicle_l' in o.pose.bones else Vector((1, 0, 0))
      for bn, share in (('neck_01', float(os.environ.get('NECK_SHARE', '0.4'))), ('Head', 1 - float(os.environ.get('NECK_SHARE', '0.4')))):
        pb = o.pose.bones.get(bn)
        if pb is None: continue
        piv = pb.head.copy(); M = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(hp * share), 4, side) @ Matrix.Translation(-piv)
        pb.matrix = M @ pb.matrix; bpy.context.view_layer.update()
  # feet flat: the scan's sandals made the fitted feet point (left heel 7 cm up); each foot keeps its rest pitch/roll
  # in armature space and only the posed heading
  for o in [o for o in mine if o.type == 'ARMATURE']:
    for fn in ('foot_l', 'foot_r'):
      pb = o.pose.bones.get(fn)
      if pb is None: continue
      Mr = pb.bone.matrix_local.copy(); Mp = pb.matrix.copy()
      def hd(M): v = M.to_3x3() @ Vector((0, 1, 0)); return math.atan2(v.y, v.x)
      Rz = Matrix.Rotation(hd(Mp) - hd(Mr), 4, 'Z')
      M = Rz @ Mr; M.translation = Mp.translation; pb.matrix = M; bpy.context.view_layer.update()
  sc.frame_set(0)
  if os.environ.get('POSE_HAND_RELAX'):   # Duet 16 Dec: relaxed, gathered fingers resting on the hip (param/hand_contact.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hand_contact
    srf = [m for m in mine if m.type == 'MESH' and len(m.data.vertices) >= 200 and not any(k in m.name.lower() for k in ('hair', 'sandal', 'shoe', 'eye'))]
    for o in [o for o in mine if o.type == 'ARMATURE']: print('POSE_HAND_RELAX', hand_contact.apply(o, srf, sc), flush=True)
else:
  idle = next(a for a in bpy.data.actions if a.name.startswith(CLIP))
  for o in [o for o in mine if o.type == 'ARMATURE']:
    o.animation_data_create(); o.animation_data.action = idle
    if hasattr(idle, 'slots') and len(idle.slots): o.animation_data.action_slot = idle.slots[0]
  f0, f1 = idle.frame_range; sc.frame_set(int(f0 + (f1 - f0) * FRAC))
  # POSE_FINGERS_REST=1 (20 Dec, scan-first dressed Ama): mocap finger keys bent the scan's real hand into claw-like
  # fingers; the scan's own rest hand is a natural relaxed hand, so fingers go back to rest
  # POSE_ARM_OUT_DEG: swing each arm out from the side (hands passed into the tunic skirt at the hips)
  if os.environ.get('POSE_FINGERS_REST') or os.environ.get('POSE_ARM_OUT_DEG'):
    from mathutils import Matrix as _M
    import math as _m
    for o in [o for o in mine if o.type == 'ARMATURE']:
      bpy.context.view_layer.update(); o.animation_data.action = None   # pose props keep this frame; no curve overrides our edits
      if os.environ.get('POSE_FINGERS_REST'):
        for pb in o.pose.bones:
          if any(k in pb.name for k in ('thumb', 'index', 'middle', 'ring', 'pinky')):
            pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
            # POSE_FINGERS_CURL deg (21 Dec band man, D hands): rest D fingers are straight and splayed (claw-like read);
            # a gentle relaxed curl about the bone's local X (sign from POSE_FINGERS_CURL), more on the middle segment
            cu = float(os.environ.get('POSE_FINGERS_CURL', '0'))
            if cu:
              seg = 1.0 if '01' in pb.name else (1.4 if '02' in pb.name else 1.1)
              if 'thumb' in pb.name: seg *= 0.35
              pb.rotation_quaternion = _M.Rotation(_m.radians(cu * seg), 4, 'X').to_quaternion()
      ao = float(os.environ.get('POSE_ARM_OUT_DEG', '0'))
      if ao:
        bpy.context.view_layer.update()
        fwd = (o.matrix_world.inverted().to_3x3() @ __import__('mathutils').Vector((0, -1, 0))).normalized()
        for bn, sg in (('upperarm_l', 1), ('upperarm_r', -1)):
          pb = o.pose.bones.get(bn)
          if pb is None: continue
          side_x = 1 if pb.head.x > 0 else -1
          piv = pb.head.copy(); M = _M.Translation(piv) @ _M.Rotation(_m.radians(ao) * side_x, 4, fwd) @ _M.Translation(-piv)
          pb.matrix = M @ pb.matrix; bpy.context.view_layer.update()
      hl = float(os.environ.get('HEAD_LIFT_DEG', '0'))   # band man 21 Dec: scan head carried chin-down, chin sank into the collar
      if hl:
        bpy.context.view_layer.update()
        side = (o.pose.bones['clavicle_l'].head - o.pose.bones['clavicle_r'].head).normalized()
        for bn, share in (('neck_01', 0.4), ('Head', 0.6)):
          pb = o.pose.bones.get(bn)
          if pb is None: continue
          piv = pb.head.copy(); M = _M.Translation(piv) @ _M.Rotation(_m.radians(-hl * share), 4, side) @ _M.Translation(-piv)
          pb.matrix = M @ pb.matrix; bpy.context.view_layer.update()
      # band man 21 Dec (reviewer: head sunk into the collar, face turned up/aside): yaw/roll the head straight and lift it
      # HEAD_UP_CM along world up (scan neck verts blend neck_01 -> Head, so the neck lengthens instead of tearing)
      hy = float(os.environ.get('HEAD_YAW_DEG', '0')); hr = float(os.environ.get('HEAD_ROLL_DEG', '0')); hu = float(os.environ.get('HEAD_UP_CM', '0'))
      if hy or hr or hu:
        bpy.context.view_layer.update(); _V = __import__('mathutils').Vector
        up = (o.matrix_world.inverted().to_3x3() @ _V((0, 0, 1))).normalized(); fw = (o.matrix_world.inverted().to_3x3() @ _V((0, -1, 0))).normalized()
        pb = o.pose.bones.get('Head')
        if pb is not None:
          piv = pb.head.copy(); M = _M.Translation(piv) @ _M.Rotation(_m.radians(hy), 4, up) @ _M.Rotation(_m.radians(hr), 4, fw) @ _M.Translation(-piv)
          sc_ = 1.0 / max(1e-6, o.matrix_world.to_scale()[2])
          pb.matrix = _M.Translation(up * hu / 100 * sc_) @ M @ pb.matrix; bpy.context.view_layer.update()
      cd_ = float(os.environ.get('CLAV_DOWN_DEG', '0'))   # band man: shoulders rode up round the jaw (no neck at 6 m)
      if cd_:
        bpy.context.view_layer.update(); _V = __import__('mathutils').Vector
        fw = (o.matrix_world.inverted().to_3x3() @ _V((0, -1, 0))).normalized()
        for bn in ('clavicle_l', 'clavicle_r'):
          pb = o.pose.bones.get(bn)
          if pb is None: continue
          sx = 1 if (o.matrix_world @ pb.head).x > 0 else -1
          piv = pb.head.copy(); M = _M.Translation(piv) @ _M.Rotation(_m.radians(cd_) * -sx, 4, fw) @ _M.Translation(-piv)
          pb.matrix = M @ pb.matrix; bpy.context.view_layer.update()
    print('POSE_FINGERS/ARM', os.environ.get('POSE_FINGERS_REST'), os.environ.get('POSE_ARM_OUT_DEG'), flush=True)
  if os.environ.get('POSE_WEIGHT'):   # Duet 15 Dec, people realism A/B: weight on one leg, feet planted (param/weight_shift.py)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import weight_shift
    # heading is read off the pelvis below: take it from the clip's pelvis, before the hip drop tips it
    PELV0 = {o.name: (o.pose.bones.get('pelvis') or o.pose.bones[0]).matrix.copy() for o in mine if o.type == 'ARMATURE'}
    for o in [o for o in mine if o.type == 'ARMATURE']: print('POSE_WEIGHT', weight_shift.apply(o, sc))
bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); out = []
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
# lean: the fitted rotations were solved on the parametric rig, whose bone lengths differ a little from this
# figure's; turn the posed copy about the feet so feet->neck leans as the scanned person did (feet stay planted)
if PS and am is not None and 'scan_joints' in json.load(open(PS)):
  sj = json.load(open(PS))['scan_joints']; W_ = am.matrix_world
  def j(n): return W_ @ am.pose.bones[n].head
  fm = (j('foot_l') + j('foot_r')) / 2; a_ = (j('neck_01') - fm).normalized()
  b_ = ((Vector(sj['neck_01']) - (Vector(sj['foot_l']) + Vector(sj['foot_r'])) / 2)).normalized()
  # out copies were already turned by POSE_FACE: compare in the copies' frame by turning a_ the same way
  if 'R' in dir(): a_ = (R.to_3x3() @ a_).normalized(); fm = R @ fm
  # keep only the tilt (no yaw): compare in the vertical planes
  q = a_.rotation_difference(b_); ax, an = q.to_axis_angle()
  ax.z = 0
  if ax.length > 1e-6 and an > 1e-3:
    T_ = Matrix.Translation(fm) @ Matrix.Rotation(an * ax.length, 4, ax.normalized()) @ Matrix.Translation(-fm)
    for t in out: t.matrix_world = T_ @ t.matrix_world
    print('POSE_SCAN lean fix %.1f deg' % math.degrees(an))
if PS:   # stand on the floor
  zmin = min((t.matrix_world @ v.co).z for t in out for v in t.data.vertices)
  for t in out: t.matrix_world = Matrix.Translation((0, 0, -zmin)) @ t.matrix_world
for o in bpy.data.objects: o.select_set(o in out)
bpy.ops.export_scene.gltf(filepath=OUT, use_selection=True, export_format='GLB', export_skins=False, export_animations=False, export_image_format='JPEG', export_jpeg_quality=92)
print('POSE_IDLE', OUT, len(out), 'meshes')

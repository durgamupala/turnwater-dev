# Ground contact for shared clips: a clip made for other proportions (or lifted so the deepest body never sinks)
# leaves the other bodies hovering (11 Dec, walker: crouch 72 mm, kneel 70 mm, idle 14 mm above the floor; the owner's
# Duet-chat pipeline fixed the same by holding feet/rolls on the ground). Per clip and body: the lowest skin point at
# 60 fps over the clip = clearance. Bodies differ by up to 6 cm on one clip (crouch: walker 72 mm, elder 9 mm), so ONE
# shared clip cannot sit right on all: the result is a per-body, per-clip pelvis height offset (OFFSETS.json,
# {body: {clip: dz_m}}) the game adds to the root, so every body's lowest point just touches the floor. Airborne clips
# (clearance > AIR, e.g. NinjaJump_Idle_Loop at 0.46 m) get no offset. APPLY=1 also moves the clip itself down by the
# smallest clearance (never lower than the deepest body).
#   blender -b -P ground.py -- MOTION.glb OUT.glb OFFSETS.json BODY1_bl.glb [BODY2_bl.glb ...]
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix
A = sys.argv[sys.argv.index('--') + 1:]; MOT, OUT, OFFS, BODIES = A[0], A[1], A[2], A[3:]
AIR = float(os.environ.get('AIR', '0.15')); APPLY = os.environ.get('APPLY') == '1'
GAP = float(os.environ.get('GAP', '0.002')); MIN = float(os.environ.get('MIN', '0.004'))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(p):
  b = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b]
mo = imp(MOT); marm = [o for o in mo if o.type == 'ARMATURE'][0]
for o in [o for o in mo if o != marm]: bpy.data.objects.remove(o, do_unlink=True)
marm.animation_data_create()
for tr in list(marm.animation_data.nla_tracks): marm.animation_data.nla_tracks.remove(tr)
acts = [a for a in bpy.data.actions]
rigs = []
for bp in BODIES:
  ob = imp(bp); arm = [o for o in ob if o.type == 'ARMATURE'][0]
  ms = [o for o in ob if o.type == 'MESH']; body = max(ms, key=lambda o: len(o.data.vertices))
  for o in [o for o in ms if o != body]: bpy.data.objects.remove(o, do_unlink=True)
  arm.animation_data_create(); rigs.append((os.path.basename(bp), arm, body))
def use(o, a):
  o.animation_data.action = a
  if len(a.slots): o.animation_data.action_slot = a.slots[0]
def lowest(body):
  dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); m = e.to_mesh()
  n = len(m.vertices); p = np.empty(n * 3); m.vertices.foreach_get('co', p); e.to_mesh_clear()
  return float((np.array(body.matrix_world) @ np.c_[p.reshape(-1, 3), np.ones(n)].T)[2].min())
rep = {}
for ac in acts:
  f0, f1 = map(int, ac.frame_range); per = {}
  for nm, arm, body in rigs:
    use(arm, ac); z = []
    for k in range(2 * (f1 - f0) + 1):
      t = f0 + k / 2; sc.frame_set(int(math.floor(t)), subframe=t - math.floor(t)); z.append(lowest(body))
    per[nm] = min(z)
  drop = min(per.values()) - GAP
  r = {'clearance_mm': {k: round(v * 1000, 1) for k, v in per.items()}, 'moved_down_mm': 0.0,
       'offset_m': {k: (0.0 if v > AIR else round(GAP - v, 4)) for k, v in per.items()}}
  if APPLY and MIN < drop < AIR:
    use(marm, ac); pb = marm.pose.bones['pelvis']; pb.rotation_mode = 'QUATERNION'
    keys = {}
    for f in range(f0, f1 + 1):
      sc.frame_set(f); M = marm.matrix_world @ pb.matrix; M.translation.z -= drop; keys[f] = M
    for f in range(f0, f1 + 1):
      sc.frame_set(f); pb.matrix = marm.matrix_world.inverted() @ keys[f]; bpy.context.view_layer.update()
      pb.keyframe_insert('location', frame=f, group='pelvis')
    r['moved_down_mm'] = round(drop * 1000, 1)
  rep[ac.name] = r; print('GROUND', ac.name, json.dumps(r), flush=True)
for _, arm, _ in rigs: arm.animation_data.action = None
marm.animation_data.action = None
for pb in marm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
for a in acts:
  tr = marm.animation_data.nla_tracks.new(); tr.name = a.name; tr.strips.new(a.name, int(a.frame_range[0]), a); tr.mute = True
for o in bpy.data.objects: o.select_set(o == marm)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_animations=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True)
J = os.path.splitext(MOT)[0] + '.json'; old = json.load(open(J)) if os.path.exists(J) else {}
for k, v in rep.items(): old.setdefault(k, {})['ground'] = v
json.dump(old, open(os.path.splitext(OUT)[0] + '.json', 'w'), indent=1)
off = {}
for k, v in rep.items():
  for b, dz in v['offset_m'].items(): off.setdefault(b.replace('_base_bl.glb', '').replace('_bl.glb', ''), {})[k] = dz
json.dump({'_note': 'add dz (m) to the root/pelvis height of this body while this clip plays: lowest skin point then touches the floor (qa/ground.py)', 'offsets': off}, open(OFFS, 'w'), indent=1)
print('GROUND_DONE', len(rep), 'clips; moved', sum(1 for v in rep.values() if v['moved_down_mm'] > 0))

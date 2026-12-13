# Nature pipeline, ground-bird step (Blender, CPU): a standing bird mesh (photo-grounded image-to-3D, wings folded)
# -> anatomy -> skeleton -> weights -> clips from bird locomotion studies -> gates -> glb.
#   blender -b -P bird_rig.py -- SPECIES.json ID MESH OUT_DIR
# How (and why):
#  * orient: a standing fowl's highest point is its head; the body's forward direction is from the trunk's centre
#    toward the head (turned to -Y); feet = the two thin columns under the trunk
#  * skeleton: pelvis/trunk, tail, neck chain (4) + head, per leg thigh (inside the body), shank, tarsus, toes, per
#    wing humerus/forearm/hand along the folded wing on the flank
#  * weights: voxel-proxy heat (same as quad_rig), legs and wings kept to their own side
#  * clips: walk = alternating legs, duty ~0.6 (Gatesy & Biewener 1991), with the HEAD-BOB real ground birds do: the
#    head holds still in space during most of the step, then thrusts forward (Frost 1978); peck (neck down to the
#    ground and back, 3-4 Hz pecks), idle (look, ruffle), flap (wing beat on the spot, ~4-6 Hz for fowl size), run
#    (duty ~0.4); speeds by Froude number on hip height like the quadrupeds
#  * gates: reach of the planted foot, head-hold (head speed during the hold < 20% of body speed), stretch, ground
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SPEC, ID, MESH, OUT = A[:4]
S = next(a for a in json.load(open(SPEC))['animals'] if a['id'] == ID); os.makedirs(OUT, exist_ok=True); FPS = 30; issues = []; notes = {}
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = FPS
bpy.ops.import_scene.gltf(filepath=MESH)
ms = [o for o in sc.objects if o.type == 'MESH']
for o in sc.objects: o.select_set(o in ms)
bpy.context.view_layer.objects.active = ms[0]; bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
if len(ms) > 1: bpy.ops.object.join()
body = bpy.context.view_layer.objects.active; body.name = ID + '_mesh'
for o in list(sc.objects):
  if o != body: bpy.data.objects.remove(o, do_unlink=True)
def V():
  v = np.zeros(len(body.data.vertices) * 3, np.float32); body.data.vertices.foreach_get('co', v); return v.reshape(-1, 3)
def tf(M): body.data.transform(M); body.data.update()
P = V(); tf(Matrix.Translation((0, 0, -float(P[:, 2].min())))); P = V(); H = float(P[:, 2].max())
if S.get('scale_to_height_m'): tf(Matrix.Scale(S['scale_to_height_m'] / H, 4)); P = V(); H = float(P[:, 2].max())
trunk = P[(P[:, 2] > 0.35 * H) & (P[:, 2] < 0.75 * H)]; tc = trunk.mean(0); head = P[P[:, 2] > 0.9 * H].mean(0)
fwd = np.array([head[0] - tc[0], head[1] - tc[1]]); fwd /= np.linalg.norm(fwd) + 1e-9
tf(Matrix.Translation((-float(tc[0]), -float(tc[1]), 0))); tf(Matrix.Rotation(math.atan2(fwd[0], -fwd[1]) * -1 + 0, 4, 'Z')); P = V()
# check: head must now be at -Y
hd = P[P[:, 2] > 0.9 * H].mean(0)
if hd[1] > 0: tf(Matrix.Rotation(math.pi, 4, 'Z')); P = V(); hd = P[P[:, 2] > 0.9 * H].mean(0)
notes['height_m'] = round(H, 3); TR = P[(P[:, 2] > 0.35 * H) & (P[:, 2] < 0.75 * H)]
# ---- roughness per region: feathers keep the dry floor, eyes and the keratin beak keep their gloss (qa/gloss_regions.py)
_HP = P[(P[:, 2] > 0.85 * H) & (P[:, 1] < hd[1] + 0.12 * H)]   # head, not an arching tail as high as the head (rooster)
_ty = float(_HP[:, 1].min()); _HL = float(np.clip(np.percentile(_HP[:, 1], 95) - _ty, 0.08 * H, 0.35 * H))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import gloss_regions
_GF = float(os.environ['GLOSS_FLOOR']) if os.environ.get('GLOSS_FLOOR') else None
try: notes['gloss'] = gloss_regions.apply(body, {'tip_y': _ty, 'length': _HL, 'xc': float(np.median(_HP[:, 0])), 'zmin': 0.78 * H}, 'bird', _GF)
except Exception as e:
  issues.append('gloss regions failed, whole-texture floor used: %r' % e); gloss_regions.floor_all(body, _GF or gloss_regions.CFG['kinds']['bird']['floor'])
ty0, ty1 = float(TR[:, 1].min()), float(TR[:, 1].max()); tz = float(np.median(TR[:, 2])); hw = float(np.abs(TR[:, 0]).max())
low = P[P[:, 2] < 0.12 * H]
feet = {'L': low[low[:, 0] > 0][:, :2].mean(0) if (low[:, 0] > 0).any() else np.array([0.3 * hw, 0.0]), 'R': low[low[:, 0] < 0][:, :2].mean(0) if (low[:, 0] < 0).any() else np.array([-0.3 * hw, 0.0])}
arm = bpy.data.armatures.new(ID + '_rig'); rig = bpy.data.objects.new(ID + '_rig', arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); E = arm.edit_bones
def bone(n, h, t, par=None, conn=False, deform=True):
  b = E.new(n); b.head = Vector(h); b.tail = Vector(t); b.use_deform = deform
  if par: b.parent = E[par]; b.use_connect = conn
  return b
yc = (ty0 + ty1) / 2
bone('root', (0, yc, 0), (0, yc - 0.2 * H, 0), deform=False)
bone('trunk', (0, ty1 - 0.1 * (ty1 - ty0), tz), (0, ty0 + 0.15 * (ty1 - ty0), tz + 0.05 * H), 'root')
bone('tail', (0, ty1 - 0.1 * (ty1 - ty0), tz), (0, float(P[:, 1].max()), tz + 0.1 * H), 'trunk')
nb = Vector((0, ty0 + 0.15 * (ty1 - ty0), tz + 0.05 * H)); hb = Vector((float(hd[0]), float(hd[1]) + 0.04 * H, float(hd[2]) - 0.04 * H)); prev = 'trunk'
for i in range(4):
  a_ = nb + (hb - nb) * (i / 4); b_ = nb + (hb - nb) * ((i + 1) / 4); bone('neck_%d' % i, a_, b_, prev, i > 0); prev = 'neck_%d' % i
bone('head', hb, Vector((0, float(P[:, 1].min()), float(hd[2]) - 0.02 * H)), prev, True)
legs = {}
for s_, f in feet.items():
  sd = 1 if s_ == 'L' else -1; hip = Vector((sd * 0.45 * hw, yc, tz - 0.05 * H)); knee = Vector((sd * 0.5 * hw, yc - 0.12 * H, 0.42 * H))
  ank = Vector((float(f[0]), float(f[1]) + 0.04 * H, 0.08 * H)); toe = Vector((float(f[0]), float(f[1]) - 0.1 * H, 0.0))
  bone('thigh_' + s_, hip, knee, 'trunk'); bone('shank_' + s_, knee, ank + Vector((0, 0.06 * H, 0.12 * H)), 'thigh_' + s_, True)
  bone('tarsus_' + s_, ank + Vector((0, 0.06 * H, 0.12 * H)), ank, 'shank_' + s_, True); bone('toes_' + s_, ank, toe, 'tarsus_' + s_, True)
  _mid = ank + Vector((0, 0.06 * H, 0.12 * H))   # 13 Dec: length = the real 3-bone chain (knee->ank straight cut the tarsus kink: stride limit 48-57%)
  legs[s_] = {'ank': ank.copy(), 'len': (hip - knee).length + (knee - _mid).length + (_mid - ank).length, 'hip': hip.copy()}
  sh = Vector((sd * 0.9 * hw, ty0 + 0.25 * (ty1 - ty0), tz + 0.15 * H)); el = Vector((sd * 0.95 * hw, yc + 0.05 * (ty1 - ty0), tz + 0.05 * H)); wr = Vector((sd * 0.9 * hw, ty1, tz + 0.08 * H))
  bone('wing1_' + s_, sh, el, 'trunk'); bone('wing2_' + s_, el, wr, 'wing1_' + s_, True)
for b in E: b.roll = 0
bpy.ops.object.mode_set(mode='OBJECT')
# weights: voxel proxy + heat at ~2 m, nearest-face transfer (same recipe as quad_rig)
prox = body.copy(); prox.data = body.data.copy(); sc.collection.objects.link(prox)
rm = prox.modifiers.new('r', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = H / 90
bpy.context.view_layer.objects.active = prox; bpy.ops.object.select_all(action='DESELECT'); prox.select_set(True); bpy.ops.object.modifier_apply(modifier='r')
k2 = 2.0 / H; prox.scale = rig.scale = (k2, k2, k2)
bpy.ops.object.select_all(action='DESELECT'); prox.select_set(True); rig.select_set(True); bpy.context.view_layer.objects.active = rig; bpy.ops.object.parent_set(type='ARMATURE_AUTO')
prox.parent = None; prox.scale = rig.scale = (1, 1, 1); prox.matrix_world = Matrix.Identity(4); rig.matrix_world = Matrix.Identity(4)
for m_ in list(prox.modifiers): prox.modifiers.remove(m_)
for b in arm.bones:
  if b.use_deform: body.vertex_groups.new(name=b.name)
dt = body.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = prox; dt.use_vert_data = True; dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'; bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dt'); bpy.data.objects.remove(prox, do_unlink=True)
BV = V(); gn = [g.name for g in body.vertex_groups]; W = np.zeros((len(BV), len(gn)), np.float32)
for v in body.data.vertices:
  for g in v.groups: W[v.index, g.group] = g.weight
for j, n in enumerate(gn):
  if n[-2:] in ('_L', '_R'): sd = 1 if n[-1] == 'L' else -1; W[sd * BV[:, 0] < -0.1 * hw, j] = 0
for s_, L in legs.items():   # feet ride their toe bone only (shared with the tarsus, they sank 4 cm on a 55 cm bird)
  a2 = np.array(L['ank'][:]); near = (BV[:, 2] < 1.1 * a2[2]) & (np.linalg.norm(BV[:, :2] - a2[:2], axis=1) < 0.25 * H)
  W[near] = 0; W[near, gn.index('toes_' + s_)] = 1
empty = W.sum(1) < 1e-4; W[empty, gn.index('trunk')] = 1; notes['unweighted'] = round(float(empty.mean()), 4)
if empty.mean() > 0.05: issues.append('%.0f%% unweighted after transfer' % (100 * empty.mean()))
o4 = np.argsort(-W, 1)[:, 4:]; np.put_along_axis(W, o4, 0, 1); W /= W.sum(1, keepdims=True)
for g in body.vertex_groups: g.remove(list(range(len(BV))))
for j, g in enumerate(body.vertex_groups):
  for i in np.where(W[:, j] > 1e-4)[0]: g.add([int(i)], float(W[i, j]), 'REPLACE')
body.parent = rig; md = body.modifiers.new('arm', 'ARMATURE'); md.object = rig
# clips
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE'); PB = rig.pose.bones
tg = {}
for s_, L in legs.items():
  t = bpy.data.objects.new('ik_' + s_, None); sc.collection.objects.link(t); t.location = L['ank']
  c = PB['tarsus_' + s_].constraints.new('IK'); c.target = t; c.chain_count = 3; tg[s_] = t
  # toes stay flat on the ground (planted), as in quad_rig: a plain child of the tarsus dug in as it tilted
  t.rotation_mode = 'QUATERNION'; t.rotation_quaternion = (rig.matrix_world @ arm.bones['toes_' + s_].matrix_local).to_quaternion()
  cr = PB['toes_' + s_].constraints.new('COPY_ROTATION'); cr.target = t; cr.target_space = 'WORLD'; cr.owner_space = 'WORLD'
for pb in PB: pb.rotation_mode = 'XYZ'
HH = float(np.mean([L['hip'].z for L in legs.values()])); LEG = float(np.mean([L['len'] for L in legs.values()]))
clips = {}; bakes = {}
# balance (13 Dec p63: rooster and mallard 'would topple' in idle): image-to-3D birds often stand with the feet behind
# the body's centre of mass. A standing bird keeps its COM over its feet, so every clip shifts the body (root) until
# the volume centroid sits above the midpoint of the two feet; the planted feet (IK targets) stay where they are.
_me = body.data; _me.calc_loop_triangles(); _P = np.array([v.co[:] for v in _me.vertices]); _T = np.array([t.vertices[:] for t in _me.loop_triangles])
_a, _b, _c = _P[_T[:, 0]], _P[_T[:, 1]], _P[_T[:, 2]]; _vol = np.einsum('ij,ij->i', _a, np.cross(_b, _c)) / 6.0
COM = (((_a + _b + _c) / 4.0) * _vol[:, None]).sum(0) / _vol.sum() if abs(_vol.sum()) > 1e-9 else _P.mean(0)
FM = np.mean([np.array(L['ank'][:]) for L in legs.values()], axis=0)
# the rig's ankle points can sit well off the real toes (p63 rooster: toes 4-16 cm ahead of 'ank'): use the ground-contact
# verts (lowest 2% of height) when there are enough of them; this is the footprint world_rules tests the COM against
_gz = _P[:, 2].min(); _gc = _P[_P[:, 2] < _gz + 0.02 * H]
if len(_gc) >= 8: FM = np.array([(_gc[:, 0].min() + _gc[:, 0].max()) / 2, (_gc[:, 1].min() + _gc[:, 1].max()) / 2, _gz]); notes['balance_from'] = 'ground_verts'
_RB = arm.bones['root'].matrix_local.to_3x3().inverted()
BAL = Vector((float(FM[0] - COM[0]), float(FM[1] - COM[1]), 0.0)); notes['balance_shift_m'] = [round(BAL.x, 3), round(BAL.y, 3)]
if BAL.length > 0.25 * H: issues.append('body centre %.2f m off the feet: mesh stands badly' % BAL.length); BAL = BAL * (0.25 * H / BAL.length)
CROUCH = [0.0]   # birds run crouched (hip lowered): that is where their stride comes from
def keyall(f):
  for t in tg.values(): t.keyframe_insert('location', frame=f); t.keyframe_insert('rotation_quaternion', frame=f)
  for pb in PB: pb.keyframe_insert('rotation_euler', frame=f); pb.keyframe_insert('location', frame=f)
def reset():
  for s_, t in tg.items(): t.location = legs[s_]['ank']
  for pb in PB: pb.rotation_euler = (0, 0, 0); pb.location = (0, 0, 0)
  PB['root'].location = _RB @ (BAL + Vector((0, 0, -CROUCH[0])))
# toe verts are partly weighted to the body, so the rest-pose estimate is only a start: measure the POSED stance (as
# world_rules does: volume COM vs contact verts within 3 cm of the lowest) and correct BAL a few times
def _posed():
  reset(); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); e = body.evaluated_get(dg); m = e.to_mesh()
  Q = np.array([(body.matrix_world @ v.co)[:] for v in m.vertices]); e.to_mesh_clear()
  a, b, c = Q[_T[:, 0]], Q[_T[:, 1]], Q[_T[:, 2]]; v6 = np.einsum('ij,ij->i', a, np.cross(b, c))
  # same centre as world_rules: solid centroid for a closed mesh, AREA centroid for an open shell (p63 rooster: open
  # image-to-3D shell with a big tail sheet -> area centroid 7 cm behind the solid one; we balanced the wrong point)
  if abs(v6.sum()) / (np.abs(v6).sum() + 1e-12) > 0.5: com = ((a + b + c) * v6[:, None]).sum(0) / (4 * v6.sum())
  else: ar = np.linalg.norm(np.cross(b - a, c - a), axis=1); com = ((a + b + c) / 3 * ar[:, None]).sum(0) / ar.sum()
  g = Q[Q[:, 2] < Q[:, 2].min() + 0.03][:, :2]; return np.array([(g[:, 0].min() + g[:, 0].max()) / 2, (g[:, 1].min() + g[:, 1].max()) / 2]) - com[:2]
for _i in range(4):
  _r = _posed()
  if np.linalg.norm(_r) < 0.005: break
  BAL = BAL + Vector((float(_r[0]), float(_r[1]), 0.0))
  if BAL.length > 0.25 * H: BAL = BAL * (0.25 * H / BAL.length); break
notes['balance_shift_m'] = [round(BAL.x, 3), round(BAL.y, 3)]; notes['balance_residual_m'] = round(float(np.linalg.norm(_posed())), 3)
def gait(name, Fr, duty, bob=True):
  v = math.sqrt(Fr * 9.81 * HH); lam_r = 2.3 * Fr ** 0.3 * HH; T = lam_r / v; nF = max(8, int(round(T * FPS))); T = nF / FPS
  CROUCH[0] = 0.12 * LEG * min(1.0, Fr)   # running birds lower the hip ~10-15% of leg length
  hh_ = HH - CROUCH[0] - legs['L']['ank'].z; smax = 2 * math.sqrt(max(1e-9, (0.95 * LEG) ** 2 - hh_ ** 2))   # what the legs can sweep
  # 13 Dec (quad_rig lesson): a planted foot sweeps only duty x stride (the body's travel while it is down); sweeping the whole
  # stride made stance feet move 1/duty faster than speed_mps (skating). Running birds shorten stance (aerial phase) when
  # the legs can't sweep duty x stride.
  if duty * lam_r > smax and name == 'run': duty = max(0.3, smax / lam_r)
  st = min(duty * lam_r, smax); speed = st / (duty * T); lam = speed * T   # lam = real stride now
  act = bpy.data.actions.new(name); rig.animation_data_create(); rig.animation_data.action = act
  for t in tg.values(): t.animation_data_create(); t.animation_data.action = bpy.data.actions.new(name + '_ik_' + t.name)
  for f in range(nF + 1):
    u = f / nF; reset()
    for s_, ph0 in (('L', 0.0), ('R', 0.5)):
      ph = (u - ph0) % 1; a0 = legs[s_]['ank']
      if ph < duty: y = -st / 2 + st * ph / duty; z = a0.z
      else: q = (ph - duty) / (1 - duty); y = st / 2 - st * q; z = a0.z + 0.25 * LEG * math.sin(math.pi * q)
      tg[s_].location = (a0.x, a0.y + y, z)
    PB['trunk'].rotation_euler = (0, 0.06 * math.sin(2 * math.pi * u), 0)   # waddle roll
    if bob:   # head-bob: during each half step the head holds still in space (moves back relative to the body at body speed), then thrusts
      hp = (2 * u) % 1; hold = 0.65
      off = -(-lam / 4 + (lam / 2) * hp / hold) if hp < hold else -(lam / 4 - (lam / 2) * (hp - hold) / (1 - hold))
      PB['neck_3'].location = (0, -off * 0.5, 0); PB['head'].location = (0, -off * 0.5, 0)
    keyall(f)
  clips[name] = {'frames': nF + 1, 'seconds': round(T, 3), 'speed_mps': round(speed, 3), 'speed_real_mps': round(v, 3), 'stride_m': round(lam, 4), 'stride_real_m': round(lam_r, 4), 'stance_sweep_m': round(st, 4), 'duty': round(duty, 3), 'loop': True, 'head_bob': bob, 'root_motion': 'in place; move the bird at speed_mps'}; bakes[name] = act
  if lam < 0.6 * lam_r: issues.append('%s: legs reach only %.0f%% of the real stride' % (name, 100 * lam / lam_r))
def still(name, secs, fn):
  CROUCH[0] = 0.0
  nF = int(secs * FPS); act = bpy.data.actions.new(name); rig.animation_data.action = act
  for t in tg.values(): t.animation_data.action = bpy.data.actions.new(name + '_ik_' + t.name)
  for f in range(nF + 1): reset(); fn(f / nF, f / FPS); keyall(f)
  clips[name] = {'frames': nF + 1, 'seconds': secs, 'speed_mps': 0, 'loop': True}; bakes[name] = act
gait('walk', 0.2, 0.62); gait('run', 1.0, 0.4, bob=False)
def peck(u, t):
  k = max(0.0, math.sin(2 * math.pi * 3.5 * t)) ** 3 if (t % 2.0) < 1.2 else 0.0
  for i in range(4): PB['neck_%d' % i].rotation_euler = (-0.35 * k, 0, 0)
  PB['head'].rotation_euler = (-0.3 * k, 0, 0)
still('peck', 4.0, peck)
still('idle', 4.0, lambda u, t: [setattr(PB['head'], 'rotation_euler', (0, 0, 0.5 * math.sin(2 * math.pi * u) * (1 if (t % 1.3) > 0.4 else 0))), setattr(PB['tail'], 'rotation_euler', (0.05 * math.sin(2 * math.pi * 2 * u), 0, 0))])
fb = S.get('flap_hz', 5.0)
still('flap', 2.0, lambda u, t: [setattr(PB['wing1_' + s_], 'rotation_euler', (0, sd * (0.9 + 0.7 * math.sin(2 * math.pi * fb * t)), 0)) for s_, sd in (('L', -1), ('R', 1))])
# gates (while IK exists), then bake
ed = np.array([e.vertices[:] for e in body.data.edges]); r0 = V(); rl = np.linalg.norm(r0[ed[:, 0]] - r0[ed[:, 1]], axis=1); okE = rl > 1e-3 * H
for n, a_ in bakes.items():
  rig.animation_data.action = a_
  for s_, t in tg.items(): t.animation_data.action = bpy.data.actions[n + '_ik_' + t.name]
  st, err, zmin, headv = [], [], [], []; prevh = None
  for f in range(0, clips[n]['frames'], max(1, clips[n]['frames'] // 12)):
    sc.frame_set(f)
    for s_, L in legs.items(): err.append(((rig.matrix_world @ PB['tarsus_' + s_].tail) - tg[s_].matrix_world.translation).length / LEG)
    ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); pe = np.array([v.co[:] for v in m.vertices]); ev.to_mesh_clear()
    st.append(float(np.percentile(np.linalg.norm(pe[ed[:, 0]] - pe[ed[:, 1]], axis=1)[okE] / rl[okE], 98))); zmin.append(float(pe[:, 2].min()))
  clips[n]['gate'] = {'reach_err_max': round(max(err), 3), 'stretch_p98': round(max(st), 2), 'ground_min_m': round(min(zmin), 4)}
  if max(err) > 0.08: issues.append('%s: a planted foot misses its mark by %.0f%% of leg' % (n, 100 * max(err)))
  if max(st) > 2.4: issues.append('%s: skin stretch p98 %.2f > 2.4' % (n, max(st)))
  if min(zmin) < -0.04 * H: issues.append('%s: sinks into the ground (%.3f m)' % (n, min(zmin)))
  rig.select_set(True); bpy.ops.nla.bake(frame_start=0, frame_end=clips[n]['frames'] - 1, only_selected=False, visual_keying=True, clear_constraints=False, use_current_action=True, bake_types={'POSE'})
for pb in PB:
  for c in list(pb.constraints): pb.constraints.remove(c)
for t in list(tg.values()): bpy.data.objects.remove(t, do_unlink=True)
for a_ in list(bpy.data.actions):
  if '_ik_' in a_.name: bpy.data.actions.remove(a_)
for n, a_ in bakes.items():
  tr = rig.animation_data.nla_tracks.new(); tr.name = n; tr.strips.new(n, 0, a_); tr.mute = True
rig.animation_data.action = None; bpy.ops.object.mode_set(mode='OBJECT')
tw = {'kind': 'animal', 'type': S['type'], 'name': S['name'], 'species': ID, 'uses': [{'use': u, 'at': [0, round(yc, 3), round(0.5 * H, 3)]} for u in S['uses']], 'contents': S.get('yields', []),
      'yields': [y['id'] for y in S.get('yields', [])], 'behaviour': S.get('behaviour'), 'clips': clips, 'features': ['clips:' + n for n in clips] + ['skinned', 'head_bob'],
      'physics': {'mass_kg': S.get('mass_kg'), 'collider': {'shape': 'capsule', 'axis': 'z', 'r': round(hw, 3), 'h': round(H, 3)}}, 'source': S['src']}
root = bpy.data.objects.new(ID, None); sc.collection.objects.link(root); rig.parent = root; root['tw'] = json.dumps(tw)
st_ = body.copy(); st_.data = body.data.copy(); sc.collection.objects.link(st_); st_.parent = None; st_.matrix_world = Matrix.Identity(4); st_.name = ID + '_LOD0'
for m_ in list(st_.modifiers): st_.modifiers.remove(m_)
st_.vertex_groups.clear(); bpy.ops.object.select_all(action='DESELECT'); st_.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_static_bl.glb'), use_selection=True, export_format='GLB'); bpy.data.objects.remove(st_, do_unlink=True)
bpy.ops.object.select_all(action='DESELECT')
for o in (root, rig, body): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_bl.glb'), use_selection=True, export_format='GLB', export_extras=True, export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_skins=True, export_def_bones=True, export_force_sampling=True)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa'))
try:
  import low_spec; low_spec.fix(os.path.join(OUT, ID + '_bl.glb'))
except Exception as ex: issues.append('low_spec failed: %s' % ex)
fit = {'verdict': 'PASS' if not issues else 'FIX', 'issues': issues, 'notes': notes}
json.dump({'fit': fit, 'function': {'how': 'animal'}, 'tw': tw}, open(os.path.join(OUT, 'fit.json'), 'w'), indent=1)
print('BIRD', ID, fit['verdict'], json.dumps({k: dict(v.get('gate', {}), speed=v['speed_mps']) for k, v in clips.items()}), issues)

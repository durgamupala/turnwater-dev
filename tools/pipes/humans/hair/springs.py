# Spring hair: swings groom.py's hair bone chains (hair_cK_J) through game clips and bakes them (owner 13 Dec: "keep
# working on hair air movement"). Same solver the game runs live from the hair armature's extras (tw_springs):
# VRM-style verlet per bone tail (inertia x (1 - drag) + pull back to the animated rest direction (stiffness) + gravity
# + wind), bone length kept, capsule colliders on head/neck/chest/upper arms; loops are simulated twice and the second
# pass kept, so a looping clip's hair loops too.
#   blender -b -P springs.py -- BODY_bl.glb HAIR_bl.glb MOTION.glb OUT_DIR [--clips A,B] [--wind M_S] [--fps 60]
#           [--render CLIP[,CLIP2]] [--res 480x600] [--samples 24] [--view back|side|front] [--frame head|body] [--lens MM]
# Out: OUT/<hair id>_hair_motion.glb (hair armature + one action per clip: body tracks + baked hair tracks),
#      OUT/springs.json (per clip: tip swing p95, max speed, collider hits, stretch), OUT/frames_<CLIP>/####.png (render)
# Gates (springs.json): tips move (swing p95 >= 10 mm walking, 15 mm jog/sprint: hair that doesn't move reads as a helmet), no
# runaway (tip speed p99 <= 6 m/s), tips never end inside a collider after the solve.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
A = sys.argv[sys.argv.index('--') + 1:]; BODY, HAIR, MOT, OUT = A[:4]
def opt(k, d): return A[A.index(k) + 1] if k in A else d
WIND = float(opt('--wind', '0')); FPS = int(opt('--fps', '60')); RENDER = [c for c in opt('--render', '').split(',') if c]
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(f):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); return [o for o in bpy.data.objects if o not in b0]
bo = imp(BODY); barm = [o for o in bo if o.type == 'ARMATURE'][0]
for o in [o for o in bo if o.type == 'MESH' and len(o.data.vertices) < 200]: bpy.data.objects.remove(o, do_unlink=True)
ho = imp(HAIR); harm = [o for o in ho if o.type == 'ARMATURE'][0]
cfg = json.loads(harm.get('tw_springs') or harm.data.get('tw_springs'))
hid = os.path.basename(HAIR).replace('_hair_bl.glb', '')
acts0 = set(bpy.data.actions); mo = imp(MOT)
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
CLIPS = [c for c in opt('--clips', 'Idle_Loop,Walk_Loop,Jog_Fwd_Loop,Sprint_Loop,Idle_No_Loop,Dance_Loop,Jump_Start,Jump_Land,Roll').split(',') if c]
ACT = {}
for a in bpy.data.actions:
  if a in acts0: continue
  for c in set(CLIPS + RENDER):
    if a.name.startswith(c) and c not in ACT: ACT[c] = a
Aw = np.array(barm.matrix_world); hAw = np.array(harm.matrix_world)
def M4(m): return np.array(m, float)
REST = {b.name: M4(b.matrix_local) for b in harm.data.bones}
CH = cfg['chains']; NJ = len(CH[0]); LEN = {b: harm.data.bones[b].length * float(np.linalg.norm(hAw[:3, 0])) for ch in CH for b in ch}
HITR = cfg.get('hit_radius', [0.012] * NJ)
COL = []
for c in cfg['colliders']:   # rest world -> armature space of that bone's rest
  inv = np.linalg.inv(hAw); COL.append((c['bone'], (inv @ np.r_[c['head'], 1])[:3], (inv @ np.r_[c['tail'], 1])[:3], c['r']))
STIFF, DRAG, GRAV = cfg['stiffness'], cfg['drag'], cfg['gravity']
def assign(o, act):
  o.animation_data_create(); o.animation_data.action = act
  if hasattr(act, 'slots') and len(act.slots): o.animation_data.action_slot = act.slots[0]
def posed(name):   # world matrix of a body bone now
  return Aw @ M4(barm.pose.bones[name].matrix)
def colliders():
  out = []
  for bn, h, t, r in COL:
    W = posed(bn) @ np.linalg.inv(REST[bn]); out.append(((W @ np.r_[h, 1])[:3], (W @ np.r_[t, 1])[:3], r))
  return out
def rot_between(a, b):
  a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); v = np.cross(a, b); c = float(a @ b)
  if c < -0.9999: return -np.eye(3)
  K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K / (1 + c)
class State:
  def __init__(s):
    s.cur = None; s.prev = None
def step(st, dt, t, record=None):
  Wh = posed('Head'); cols = colliders(); gdir = np.array([0, 0, -1.0])
  init = st.cur is None
  if init: st.cur = np.zeros((len(CH), NJ, 3)); st.prev = np.zeros((len(CH), NJ, 3))
  hits = 0; out = {}
  for c, ch in enumerate(CH):
    Wp = Wh; Rp = REST['Head']
    for j, bn in enumerate(ch):
      U = Wp @ np.linalg.inv(Rp) @ REST[bn]; h = U[:3, 3]; L = LEN[bn]; rest_tail = (U @ np.r_[0, harm.data.bones[bn].length, 0, 1])[:3]
      if init: st.cur[c, j] = rest_tail; st.prev[c, j] = rest_tail
      cur, prev = st.cur[c, j], st.prev[c, j]
      wind = np.zeros(3)
      if WIND > 0:   # gusting breeze from the front-left, each chain its own flutter
        g = 0.65 + 0.35 * math.sin(t * 2 * math.pi / 2.7) + 0.15 * math.sin(t * 11.3 + c * 1.7)
        wind = WIND * g * np.array([0.35, 1.0, 0.1]) / 1.06 * cfg.get('wind_gain', 1.0)
      nxt = cur + (cur - prev) * (1 - DRAG) + (rest_tail - h) / max(L, 1e-6) * STIFF * dt + (gdir * GRAV + wind * 0.12) * dt
      nxt = h + (nxt - h) / max(np.linalg.norm(nxt - h), 1e-9) * L
      for a, b, r in cols:
        ab = b - a; q = a + ab * np.clip((nxt - a) @ ab / max(ab @ ab, 1e-12), 0, 1); v = nxt - q; d = np.linalg.norm(v); R = r + HITR[j]
        if d < R: nxt = q + v / max(d, 1e-9) * R; hits += 1
      nxt = h + (nxt - h) / max(np.linalg.norm(nxt - h), 1e-9) * L
      st.prev[c, j] = cur.copy(); st.cur[c, j] = nxt
      Rm = rot_between(rest_tail - h, nxt - h); W = U.copy(); W[:3, :3] = Rm @ U[:3, :3]
      if record is not None: out[bn] = np.linalg.inv(U) @ W
      Wp = W; Rp = REST[bn]
  if record is not None: record.append(out)
  return hits
def tip_inside():
  cols = colliders(); n = 0
  for c in range(len(CH)):
    for j in range(NJ):
      for a, b, r in cols:
        ab = b - a; q = a + ab * np.clip((ST.cur[c, j] - a) @ ab / max(ab @ ab, 1e-12), 0, 1)
        if np.linalg.norm(ST.cur[c, j] - q) < r - 0.002: n += 1
  return n
REP = {'id': hid, 'fps': FPS, 'wind_m_s': WIND, 'stiffness': STIFF, 'drag': DRAG, 'gravity': GRAV, 'clips': {}}
baked = {}
for clip in CLIPS:
  if clip not in ACT: continue
  act = ACT[clip]; assign(barm, act); f0, f1 = [int(round(x)) for x in act.frame_range]; fr_clip = sc.render.fps / sc.render.fps_base
  sub = max(1, int(round(FPS / fr_clip))); dt = 1.0 / (fr_clip * sub); loop = clip.endswith('_Loop'); passes = 2 if loop else 1
  ST = State(); rec = []; hits = 0; tips = []; t = 0.0
  if not loop:   # settle on the first frame
    sc.frame_set(f0)
    for _ in range(40): step(ST, dt, t)
  for p in range(passes):
    for f in range(f0, f1 + (0 if loop else 1)):
      for k in range(sub):
        sc.frame_set(f, subframe=k / sub); last = (p == passes - 1) and k == 0
        hits += step(ST, dt, t, rec if last else None); t += dt
        if last:
          Wh = posed('Head'); tips.append([(np.linalg.inv(Wh) @ np.r_[ST.cur[c, -1], 1])[:3] for c in range(len(CH))])
  tips = np.array(tips); sw = np.linalg.norm(tips - tips.mean(0), axis=2); spd = np.linalg.norm(np.diff(tips, axis=0), axis=2) * fr_clip if len(tips) > 1 else np.zeros(1)
  REP['clips'][clip] = {'frames': len(rec), 'tip_swing_p95_mm': round(float(np.percentile(sw, 95)) * 1000, 1), 'tip_speed_p99_m_s': round(float(np.percentile(spd, 99)), 2),
                        'collider_pushes': hits, 'tips_inside_at_end': tip_inside()}
  baked[clip] = (act, f0, rec); print('SPRINGS', clip, json.dumps(REP['clips'][clip]))
# ---- bake: per clip a copy of the body action + hair bone quaternion keys, on the hair armature
harm.animation_data_create(); out_acts = []
for clip, (act, f0, rec) in baked.items():
  na = act.copy(); na.name = clip; assign(harm, na)
  for i, keys in enumerate(rec):
    for bn, Mb in keys.items():
      pb = harm.pose.bones[bn]; pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Matrix(Mb.tolist()).to_quaternion()
      pb.keyframe_insert('rotation_quaternion', frame=f0 + i)
  harm.animation_data.action = None; out_acts.append(na)
  tr = harm.animation_data.nla_tracks.new(); tr.name = clip; tr.strips.new(clip, int(na.frame_range[0]), na); tr.mute = True
g = REP['clips']; moving = [c for c in g if c in ('Walk_Loop', 'Jog_Fwd_Loop', 'Sprint_Loop')]
REP['gates'] = {'moves': all(g[c]['tip_swing_p95_mm'] >= (10 if c.startswith('Walk') else 15) for c in moving) if moving else None,   # real walking hair: ~1-2 cm at the tips
                'stable': all(v['tip_speed_p99_m_s'] <= 6 for v in g.values()), 'clear': all(v['tips_inside_at_end'] == 0 for v in g.values())}
REP['verdict'] = 'PASS' if all(v is not False for v in REP['gates'].values()) else 'FIX'
json.dump(REP, open(os.path.join(OUT, 'springs.json'), 'w'), indent=1)
print('SPRINGS_DONE', REP['verdict'], REP['gates'])
for o in bpy.data.objects: o.select_set(o == harm or (o.parent == harm and o.type == 'MESH'))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, hid + '_hair_motion.glb'), export_format='GLB', use_selection=True, export_animations=True,
                          export_animation_mode='NLA_TRACKS', export_extras=True)
# ---- review render: body + baked hair, camera follows the pelvis
if RENDER:
  for tr in harm.animation_data.nla_tracks: tr.mute = True
  res = [int(x) for x in opt('--res', '480x600').split('x')]; view = opt('--view', 'back')
  sc.world = bpy.data.worlds.new('w'); sc.world.color = (0.75, 0.8, 0.85)
  li = bpy.data.objects.new('s', bpy.data.lights.new('s', 'SUN')); li.data.energy = 5; li.rotation_euler = (math.radians(50), 0, math.radians(-30)); sc.collection.objects.link(li)
  fill = bpy.data.objects.new('f', bpy.data.lights.new('f', 'SUN')); fill.data.energy = 1.2; fill.rotation_euler = (math.radians(60), 0, math.radians(150)); sc.collection.objects.link(fill)
  cam = bpy.data.objects.new('c', bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = float(opt('--lens', '105'))
  sc.render.engine = 'CYCLES'; sc.cycles.samples = int(opt('--samples', '24')); sc.cycles.use_denoising = True
  sc.render.resolution_x, sc.render.resolution_y = res; sc.view_settings.view_transform = 'AgX'
  OFF = {'back': Vector((1.3, 2.2, 0.12)), 'side': Vector((2.5, -0.3, 0.1)), 'front': Vector((1.0, -2.4, 0.1))}[view]
  for clip in RENDER:
    act, f0, rec = baked[clip]; na = bpy.data.actions[clip]; assign(barm, act); assign(harm, na)
    fd = os.path.join(OUT, 'frames_' + clip); os.makedirs(fd, exist_ok=True)
    for i in range(len(rec)):
      sc.frame_set(f0 + i); pel = Matrix(posed('pelvis').tolist()).translation; hd = Matrix(posed('Head').tolist()).translation
      body_ = opt('--frame', 'head') == 'body'; tgt = Vector((pel.x, pel.y, (pel.z + 0.05) if body_ else hd.z - 0.06)); cam.location = tgt + OFF * (2.6 if body_ else 1.0); cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
      sc.render.filepath = os.path.join(fd, '%04d.png' % i); bpy.ops.render.render(write_still=True)
    print('SPRINGS_RENDER', clip, len(rec), fd)

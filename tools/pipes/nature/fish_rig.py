# Nature pipeline, fish step (Blender, CPU): a fish mesh (photo-grounded image-to-3D, side view) -> spine chain ->
# skin weights -> swimming clips from fish biomechanics -> gates -> glb.
#   blender -b -P fish_rig.py -- SPECIES.json ID MESH OUT_DIR
# How (and why):
#  * orient: longest axis = body, laid along Y, back up; the head is the thicker end (the tail stalk/peduncle is the
#    narrowest section of a fish), turned to -Y
#  * skeleton: a spine chain of 8 joints from the gill line to the tail fork (the head is one rigid bone: fish
#    don't bend their skull), pectoral fins as two small bones
#  * weights: each vertex follows the spine joint at its position along the body, blended between neighbours
#    (a fish body bends as one continuous beam; no limbs to separate, so no heat solve is needed)
#  * swim: carangiform travelling wave (trout, carp, bass: the back third of the body does most of the bending):
#    lateral amplitude grows from ~0 at the head to ~0.2 body lengths at the tail tip; wavelength ~1 body length;
#    tail-beat frequency from the Strouhal number (St = f A / U ~ 0.3 in cruising fish), cruising speed ~2 body
#    lengths per second (literature range 1-3 BL/s); burst at 2.5x; idle = slow fin sculling with a small wave
#  * gates: stretch p98 <= 2.4, Strouhal 0.2-0.4, the head yaws less than the tail (wave runs the right way)
import bpy, sys, os, json, math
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
P = V(); c = P.mean(0); tf(Matrix.Translation(Vector(-c))); P = V()
w, U = np.linalg.eigh(np.cov(P.T)); ax = U[:, np.argmax(w)]
q = Vector(ax).rotation_difference(Vector((0, 1, 0))); tf(q.to_matrix().to_4x4()); P = V()
# up: a fish is taller (dorsal-ventral) than wide: the larger of the two remaining spreads goes to Z
if np.ptp(P[:, 0]) > np.ptp(P[:, 2]): tf(Matrix.Rotation(math.pi / 2, 4, 'Y')); P = V()
NB = 30; y0, y1 = P[:, 1].min(), P[:, 1].max(); e = np.linspace(y0, y1, NB + 1)
hgt = np.array([np.ptp(P[(P[:, 1] >= e[i]) & (P[:, 1] <= e[i + 1]), 2]) if ((P[:, 1] >= e[i]) & (P[:, 1] <= e[i + 1])).sum() > 2 else 0 for i in range(NB)])
# peduncle (narrowest section in the back 40% of the body, before the fin widens again) marks the tail end
sl = hgt[:NB // 2].mean() > hgt[NB // 2:].mean()
if not sl: tf(Matrix.Rotation(math.pi, 4, 'Z')); P = V(); hgt = hgt[::-1]
# dorsal up: the dorsal fin side has the larger extent above the centre line
mid = P[:, 2].mean()
if (P[:, 2].max() - mid) < (mid - P[:, 2].min()): tf(Matrix.Rotation(math.pi, 4, 'Y')); P = V()
L = float(np.ptp(P[:, 1]))
if S.get('scale_to_total_m'): tf(Matrix.Scale(S['scale_to_total_m'] / L, 4)); P = V(); L = float(np.ptp(P[:, 1]))
tf(Matrix.Translation((0, -float(P[:, 1].min()) - L / 2, -float(P[:, 2].mean())))); P = V(); yH, yT = float(P[:, 1].min()), float(P[:, 1].max())
notes.update({'length_m': round(L, 3), 'height_m': round(float(np.ptp(P[:, 2])), 3)})
# ---- roughness per region: a fish is wet all over (lower floor) and its eyes keep a near-mirror cornea (qa/gloss_regions.py)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'qa')); import gloss_regions
_GF = float(os.environ['GLOSS_FLOOR']) if os.environ.get('GLOSS_FLOOR') else None
try: notes['gloss'] = gloss_regions.apply(body, {'tip_y': yH, 'length': 0.22 * L, 'xc': 0.0}, 'fish', _GF)
except Exception as e:
  issues.append('gloss regions failed, whole-texture floor used: %r' % e); gloss_regions.floor_all(body, _GF or gloss_regions.CFG['kinds']['fish']['floor'])
# ---- skeleton: head (rigid, 22% of length), spine_0..7 to the tail fork
arm = bpy.data.armatures.new(ID + '_rig'); rig = bpy.data.objects.new(ID + '_rig', arm); sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); E = arm.edit_bones
def zc(y): s = P[np.abs(P[:, 1] - y) < L / NB]; return float((s[:, 2].min() + s[:, 2].max()) / 2) if len(s) else 0.0
yh = yH + 0.22 * L; ys = np.linspace(yh, yT, 9)
b = E.new('root'); b.head = (0, 0, 0); b.tail = (0, -0.2 * L, 0); b.use_deform = False
b = E.new('head'); b.head = (0, yh, zc(yh)); b.tail = (0, yH, zc(yH + 0.05 * L)); b.parent = E['root']
prev = 'root'; chain = []
for i in range(8):
  b = E.new('spine_%d' % i); b.head = (0, ys[i], zc(ys[i])); b.tail = (0, ys[i + 1], zc(ys[i + 1])); b.parent = E[prev]; b.use_connect = i > 0; prev = 'spine_%d' % i; chain.append(prev)
E['head'].parent = E['spine_0']; E['head'].use_connect = False
for sd, nm in ((1, 'fin_L'), (-1, 'fin_R')):
  yp = yH + 0.27 * L; s = P[np.abs(P[:, 1] - yp) < L / NB]; x = float(np.abs(s[:, 0]).max()) if len(s) else 0.05 * L
  b = E.new(nm); b.head = (sd * 0.6 * x, yp, zc(yp) - 0.15 * notes['height_m']); b.tail = (sd * 1.3 * x, yp + 0.08 * L, zc(yp) - 0.25 * notes['height_m']); b.parent = E['spine_0']
for b in E: b.roll = 0
bpy.ops.object.mode_set(mode='OBJECT')
# ---- weights along the body (blend between the two nearest spine joints; head rigid; fins by proximity)
groups = {n: body.vertex_groups.new(name=n) for n in ['head'] + chain + ['fin_L', 'fin_R']}
yj = list(ys)
for v in body.data.vertices:
  y = v.co.y
  if y < yh: groups['head'].add([v.index], 1.0, 'REPLACE'); continue
  k = int(np.clip(np.searchsorted(yj, y) - 1, 0, 7)); t = float(np.clip((y - yj[k]) / (yj[k + 1] - yj[k]), 0, 1))
  groups[chain[k]].add([v.index], 1 - 0.5 * t, 'REPLACE')
  if k < 7: groups[chain[k + 1]].add([v.index], 0.5 * t, 'REPLACE')
for sd, nm in ((1, 'fin_L'), (-1, 'fin_R')):
  hb = arm.bones[nm]; hd = Vector(hb.head_local)
  for v in body.data.vertices:
    if sd * v.co.x > 0.7 * abs(hd.x) and (v.co - hd).length < 0.1 * L: groups[nm].add([v.index], 1.0, 'REPLACE')
body.parent = rig; md = body.modifiers.new('arm', 'ARMATURE'); md.object = rig
# ---- swim clips: travelling wave on the spine joints
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='POSE'); PB = rig.pose.bones
for pb in PB: pb.rotation_mode = 'XYZ'
clips = {}; bakes = {}
def amp(s): return 0.01 + 0.09 * s ** 2.2       # lateral amplitude (body lengths): tail tip ~0.1 L each side = 0.2 L peak to peak (Bainbridge 1958)
def swim(name, bl_s, amp_k, secs):
  U = bl_s * L; Ap = 2 * amp(1.0) * amp_k * L; f = 0.3 * U / Ap; cyc = max(1, round(secs * f)); nF = max(8, int(round(FPS * cyc / f)))
  act = bpy.data.actions.new(name); rig.animation_data_create(); rig.animation_data.action = act; lam = 1.0
  for fr in range(nF + 1):
    t = fr / FPS; prev_ang = 0.0
    for i, n in enumerate(chain):
      s0, s1 = i / 8, (i + 1) / 8
      # bone angle = change of the wave's slope across the bone (lateral offset y(s,t) = A(s) sin(2 pi (s/lam - f t)))
      yb = lambda s: amp(s) * amp_k * math.sin(2 * math.pi * (s / lam - f * t))
      ang = math.atan2(yb(s1) - yb(s0), 1 / 8) - prev_ang; prev_ang += ang
      PB[n].rotation_euler = (0, 0, ang); PB[n].keyframe_insert('rotation_euler', frame=fr)
    PB['head'].rotation_euler = (0, 0, -0.5 * prev_ang * 0.1); PB['head'].keyframe_insert('rotation_euler', frame=fr)
    for sd, nm in ((1, 'fin_L'), (-1, 'fin_R')): PB[nm].rotation_euler = (0.25 * math.sin(2 * math.pi * 0.7 * f * t), 0, 0); PB[nm].keyframe_insert('rotation_euler', frame=fr)
  clips[name] = {'frames': nF + 1, 'seconds': round(nF / FPS, 3), 'speed_mps': round(U, 3), 'tail_beat_hz': round(f, 2), 'strouhal': round(f * Ap / max(U, 1e-6), 3), 'loop': True}
  bakes[name] = act
swim('swim', S.get('cruise_bl_s', 2.0), 1.0, 2.0); swim('burst', S.get('cruise_bl_s', 2.0) * 2.5, 1.3, 1.0); swim('idle', 0.3, 0.35, 3.0)
# ---- gates: stretch, Strouhal, wave direction (tail moves more than head)
ed = np.array([e_.vertices[:] for e_ in body.data.edges]); r0 = V(); rl = np.linalg.norm(r0[ed[:, 0]] - r0[ed[:, 1]], axis=1); okE = rl > 1e-3 * L
for n, a_ in bakes.items():
  rig.animation_data.action = a_; st = []; head_x = []; tail_x = []
  for fr in range(0, clips[n]['frames'], max(1, clips[n]['frames'] // 10)):
    sc.frame_set(fr); ev = body.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = ev.to_mesh(); pe = np.array([v.co[:] for v in m.vertices]); ev.to_mesh_clear()
    st.append(float(np.percentile(np.linalg.norm(pe[ed[:, 0]] - pe[ed[:, 1]], axis=1)[okE] / rl[okE], 98)))
    head_x.append(float(pe[r0[:, 1] < yH + 0.1 * L, 0].mean())); tail_x.append(float(pe[r0[:, 1] > yT - 0.05 * L, 0].mean()))
  clips[n]['gate'] = {'stretch_p98': round(max(st), 2), 'head_sway_bl': round(float(np.ptp(head_x)) / L, 3), 'tail_sway_bl': round(float(np.ptp(tail_x)) / L, 3)}
  if max(st) > 2.4: issues.append('%s: skin stretch p98 %.2f > 2.4' % (n, max(st)))
  if n != 'idle' and not 0.2 <= clips[n]['strouhal'] <= 0.4: issues.append('%s: Strouhal %.2f outside the 0.2-0.4 band real fish swim in' % (n, clips[n]['strouhal']))
  if clips[n]['gate']['tail_sway_bl'] < 2 * clips[n]['gate']['head_sway_bl']: issues.append('%s: the head sways as much as the tail (wave not carangiform)' % n)
for n, a_ in bakes.items():
  tr = rig.animation_data.nla_tracks.new(); tr.name = n; tr.strips.new(n, 0, a_); tr.mute = True
rig.animation_data.action = None; bpy.ops.object.mode_set(mode='OBJECT')
tw = {'kind': 'animal', 'type': S['type'], 'name': S['name'], 'species': ID, 'uses': [{'use': u, 'at': [0, 0, 0]} for u in S['uses']], 'contents': S.get('yields', []),
      'yields': [y['id'] for y in S.get('yields', [])], 'behaviour': S.get('behaviour'), 'clips': clips, 'features': ['clips:' + n for n in clips] + ['skinned'],
      'physics': {'mass_kg': S.get('mass_kg'), 'medium': 'water', 'neutral_buoyancy': True, 'collider': {'shape': 'capsule', 'axis': 'y', 'r': round(notes['height_m'] / 2, 3), 'length': round(L, 3)}}, 'source': S['src']}
tw['held_by'] = 'swim'; tw['held_by_checked'] = 'fish: neutral buoyancy (swim bladder), clips swim mid-water; the game keeps it in water'   # world_rules: no ground rest/solids (13 Dec p60: every fish 'sank' into the ground)
root = bpy.data.objects.new(ID, None); sc.collection.objects.link(root); rig.parent = root; root['tw'] = json.dumps(tw)
st = body.copy(); st.data = body.data.copy(); sc.collection.objects.link(st); st.parent = None; st.matrix_world = Matrix.Identity(4); st.name = ID + '_LOD0'
for m_ in list(st.modifiers): st.modifiers.remove(m_)
st.vertex_groups.clear(); bpy.ops.object.select_all(action='DESELECT'); st.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, ID + '_static_bl.glb'), use_selection=True, export_format='GLB'); bpy.data.objects.remove(st, do_unlink=True)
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
print('FISH', ID, fit['verdict'], json.dumps({k: {'speed': v['speed_mps'], 'hz': v['tail_beat_hz'], 'St': v['strouhal'], **v['gate']} for k, v in clips.items()}), issues)

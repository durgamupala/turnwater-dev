# People pipeline, rig step (Blender, CPU): a generated full-body person mesh (image-to-3D, standing in a T-pose)
# -> fitted to the game's shared 65-joint skeleton (Quaternius CC0, same joints as public/models/people/*.glb), skinned,
# deformation-tested on the game's own motion clips, LOD0/1, exported for the game.
#   blender -b -P rig.py -- RAW.glb SKELETON.glb MOTION.glb OUT_DIR ID HEIGHT_M TRIS
# How (and why):
#  * fit: the mesh is put on the ground at true height; landmarks are measured on it (shoulder/arm line, fingertip
#    reach, foot columns), the skeleton is moved to them. Bones keep their rest DIRECTION (only heads move and
#    lengths change), so the rotation-only motion clips the game plays stay valid.
#  * weights: generated meshes are many loose, non-manifold shells, where bone-heat weighting fails. A watertight
#    voxel proxy is weighted with heat, then the weights are copied to the real mesh by nearest surface.
#  * gates (rig.json): weight coverage, cross-side leaks (left-leg skin following the right leg), and edge stretch /
#    collapse on real game motion (walk, sprint, sit, crouch, throw), plus a contact sheet of the poses.
import bpy, bmesh, sys, os, json, math
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]
RAW, SKEL, MOTION, OUT, ID = A[:5]; H = float(A[5]); TRIS = int(A[6]) if len(A) > 6 else 30000
os.makedirs(OUT, exist_ok=True)
rep = {'id': ID, 'height': H}
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def imp(p):
  before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in before]

# ---- skeleton (reference body is 1.68 m, faces -Y, T-pose, arms along +-X)
sk = imp(SKEL); arm = [o for o in sk if o.type == 'ARMATURE'][0]
for o in sk:
  if o.type != 'ARMATURE': bpy.data.objects.remove(o, do_unlink=True)
arm.name = 'Walker'

# ---- person mesh: join, apply transforms, stand on ground facing -Y at true height
pm = [o for o in imp(RAW) if o.type == 'MESH']
for o in bpy.data.objects: o.select_set(o in pm)
bpy.context.view_layer.objects.active = pm[0]
if len(pm) > 1: bpy.ops.object.join()
body = bpy.context.view_layer.objects.active; body.name = ID
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.data.objects if o.type == 'EMPTY']: bpy.data.objects.remove(o, do_unlink=True)
def V(): return np.array([v.co[:] for v in body.data.vertices])
v = V()
# T-pose check: the widest axis in the horizontal plane is the arm line. Put it on X.
ex = v.max(0) - v.min(0)
if ex[1] > ex[0]: body.data.transform(__import__('mathutils').Matrix.Rotation(math.pi / 2, 4, 'Z')); v = V()
lo, hi = v.min(0), v.max(0)
s = H / (hi[2] - lo[2]); c = (lo + hi) / 2
body.data.transform(__import__('mathutils').Matrix.Diagonal((s, s, s, 1)) @ __import__('mathutils').Matrix.Translation((-c[0], -c[1], -lo[2])))
v = V()
# facing: toes stick out in front of the ankles. Front = side where the lowest 3% of height reaches further.
foot = v[v[:, 2] < 0.03 * H]; shin = v[(v[:, 2] > 0.08 * H) & (v[:, 2] < 0.2 * H)]
if len(foot) and len(shin) and (foot[:, 1].mean() - shin[:, 1].mean()) > 0:
  body.data.transform(__import__('mathutils').Matrix.Rotation(math.pi, 4, 'Z')); v = V()
# centre the torso column on x=0,y=0 (hands/arms can be asymmetric)
tor = v[(v[:, 2] > 0.6 * H) & (v[:, 2] < 0.75 * H) & (np.abs(v[:, 0]) < 0.12 * H)]
off = np.array([np.median(tor[:, 0]), np.median(tor[:, 1]), 0]) if len(tor) else np.zeros(3)
body.data.transform(__import__('mathutils').Matrix.Translation((-off[0], -off[1], 0))); v = V()

# ---- landmarks
reach = np.abs(v[(v[:, 2] > 0.7 * H) & (v[:, 2] < 0.95 * H)][:, 0]).max()       # fingertip half-span
armv = v[np.abs(v[:, 0]) > 0.6 * reach]
arm_z = float(np.median(armv[:, 2])) if len(armv) > 20 else 0.844 * H
arm_y = float(np.median(armv[:, 1])) if len(armv) > 20 else 0.0
legs = v[v[:, 2] < 0.12 * H]
foot_x = float(np.median(np.abs(legs[:, 0]))) if len(legs) else 0.066 * H
REF_H, REF_REACH, REF_ARMZ, REF_FOOTX = 1.621 + 0.06, 0.853, 1.418, 0.111
k = H / REF_H
rep['landmarks'] = {'reach': round(float(reach), 3), 'arm_z': round(arm_z, 3), 'foot_x': round(foot_x, 3), 'k': round(k, 3)}
# gate the pose before fitting: a person not in a T-pose (arms down, A-pose) can't be fitted to this rest pose
rep['tpose_ok'] = bool(reach > 0.38 * H and abs(arm_z / H - REF_ARMZ / REF_H) < 0.08)

SIDE = lambda n: 1 if n.endswith('_l') else (-1 if n.endswith('_r') else 0)
ARMB = ('clavicle', 'upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')
LEGB = ('thigh', 'calf', 'foot', 'ball')
def mp(p, name):
  x, y, z = p
  if name.startswith(ARMB):
    sx = abs(x); shoulder = 0.152
    sx2 = shoulder * k + (sx - shoulder) * (reach - shoulder * k) / (REF_REACH - shoulder)
    return Vector((math.copysign(sx2, x) if x else 0, arm_y + (y - 0.055) * k, arm_z + (z - REF_ARMZ) * k))
  if name.startswith(LEGB):
    return Vector((math.copysign(abs(x) * foot_x / REF_FOOTX, x) if x else 0, y * k, z * k))
  return Vector((x * k, y * k, z * k))

bpy.context.view_layer.objects.active = arm
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
old = {b.name: (b.head.copy(), b.tail.copy(), b.roll) for b in eb}
for b in eb: b.use_connect = False
for b in eb:
  h0, t0, r = old[b.name]
  h1 = mp(h0, b.name); th = mp(t0, b.name)
  L = (th - h1).length if (th - h1).length > 1e-4 else (t0 - h0).length * k
  b.head = h1; b.tail = h1 + (t0 - h0).normalized() * L; b.roll = r
bpy.ops.object.mode_set(mode='OBJECT')

# ---- weights: voxel proxy -> heat -> transfer
def tri_count(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
if tri_count(body) > TRIS:
  m = body.modifiers.new('dec', 'DECIMATE'); m.ratio = TRIS / tri_count(body)
  bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dec')
proxy = body.copy(); proxy.data = body.data.copy(); proxy.name = 'proxy'; sc.collection.objects.link(proxy)
rm = proxy.modifiers.new('vox', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.006 * H; rm.use_smooth_shade = True
bpy.context.view_layer.objects.active = proxy; bpy.ops.object.modifier_apply(modifier='vox')
# keep only the largest watertight shell (eyes, inner layers and floating bits make the heat solve fail)
bm = bmesh.new(); bm.from_mesh(proxy.data); bm.verts.ensure_lookup_table()
seen = set(); best = []
for v0 in bm.verts:
  if v0.index in seen: continue
  comp = []; st = [v0]; seen.add(v0.index)
  while st:
    x = st.pop(); comp.append(x)
    for e in x.link_edges:
      o_ = e.other_vert(x)
      if o_.index not in seen: seen.add(o_.index); st.append(o_)
  if len(comp) > len(best): best = comp
keep = set(x.index for x in best)
bmesh.ops.delete(bm, geom=[x for x in bm.verts if x.index not in keep], context='VERTS')
bm.to_mesh(proxy.data); bm.free()
rep['proxy_shell_share'] = round(len(keep) / max(1, len(seen)), 3)
for o in bpy.data.objects: o.select_set(o in (proxy, arm))
bpy.context.view_layer.objects.active = arm
# root and the *_leaf end joints carry no skin (they sit outside the body, which makes heat weighting fail)
NODEF = [b for b in arm.data.bones if b.name == 'root' or 'leaf' in b.name]
for b in NODEF: b.use_deform = False
# bone heat is unreliable at human scale in metres (its solver tolerances): weight at x10, then scale back
arm.scale = proxy.scale = (10, 10, 10); bpy.context.view_layer.update()
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
proxy.parent = None; arm.scale = proxy.scale = (1, 1, 1); bpy.context.view_layer.update()
for b in NODEF: b.use_deform = True
print('PROXY groups', len(proxy.vertex_groups), len(proxy.data.vertices))
pw = np.zeros(len(proxy.data.vertices))
for vv in proxy.data.vertices: pw[vv.index] = sum(g.weight for g in vv.groups)
rep['proxy_unweighted'] = round(float((pw < 1e-3).mean()), 4)
if rep['proxy_unweighted'] > 0.2:      # heat failed (Blender says "Bone Heat Weighting: failed"): fall back to envelopes
  for g in list(proxy.vertex_groups): proxy.vertex_groups.remove(g)
  bpy.ops.object.parent_set(type='ARMATURE_ENVELOPE'); rep['weights'] = 'envelope'
else: rep['weights'] = 'heat'
for b in arm.data.bones: body.vertex_groups.new(name=b.name)
dt = body.modifiers.new('dt', 'DATA_TRANSFER'); dt.object = proxy; dt.use_vert_data = True
dt.data_types_verts = {'VGROUP_WEIGHTS'}; dt.vert_mapping = 'POLYINTERP_NEAREST'
dt.layers_vgroup_select_src = 'ALL'; dt.layers_vgroup_select_dst = 'NAME'
bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dt')
bpy.data.objects.remove(proxy, do_unlink=True)
for o in bpy.data.objects: o.select_set(o == body)
bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
body.parent = arm; mod = body.modifiers.new('Armature', 'ARMATURE'); mod.object = arm

# ---- gates: coverage + cross-side leaks
gn = {g.index: g.name for g in body.vertex_groups}
v = V(); wsum = np.zeros(len(v)); leak = []
for vv in body.data.vertices:
  wsum[vv.index] = sum(g.weight for g in vv.groups)
  x = vv.co.x
  if abs(x) > 0.05 * H:
    side = 1 if x > 0 else -1
    bad = sum(g.weight for g in vv.groups if SIDE(gn[g.group]) == -side)
    leak.append(bad)
rep['unweighted'] = round(float((wsum < 0.5).mean()), 4)
rep['cross_side_leak'] = round(float(np.mean(np.array(leak) > 0.2)) if leak else 0.0, 4)

# ---- deformation on the game's own clips
mo = imp(MOTION); marm = [o for o in mo if o.type == 'ARMATURE']
acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
TEST = ['Walk_Loop', 'Sprint_Loop', 'Sitting_Idle_Loop', 'Crouch_Idle_Loop', 'OverhandThrow', 'Idle_Loop']
edges = np.array([e.vertices[:] for e in body.data.edges])
rest = V(); L0 = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1) + 1e-6
arm.animation_data_create(); per = {}; frames = []
dg = bpy.context.evaluated_depsgraph_get()
for nm in TEST:
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm)), None)
  if not a: continue
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  f0, f1 = map(int, a.frame_range)
  worst = []; moved = 0
  for f in np.linspace(f0, f1, 5).astype(int):
    sc.frame_set(int(f)); dg.update()
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    p = np.array([vv.co[:] for vv in me.vertices]); ev.to_mesh_clear()
    moved = max(moved, float(np.linalg.norm(p - rest, axis=1).mean()))
    r = np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1) / L0
    worst.append((float(np.percentile(r, 99.5)), float(np.percentile(r, 0.5))))
  per[nm] = {'stretch_p995': round(max(w[0] for w in worst), 3), 'squash_p005': round(min(w[1] for w in worst), 3), 'moved': round(moved, 3)}
  frames.append((nm, int((f0 + f1) / 2)))
rep['motion'] = per
st = [p['stretch_p995'] for p in per.values()] or [9]; sq = [p['squash_p005'] for p in per.values()] or [0]
G = {'tpose': rep['tpose_ok'], 'coverage': rep['unweighted'] <= 0.01, 'leak': rep['cross_side_leak'] <= 0.02,
     'moved': all(p['moved'] > 0.02 * H for p in per.values()), 'stretch': max(st) <= 2.2, 'collapse': min(sq) >= 0.3, 'clips': len(per) >= 4}
rep['gates'] = G; rep['verdict'] = 'PASS' if all(G.values()) else 'FIX'

# ---- contact sheet: rest + each test pose, front three-quarter, grey studio
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 85; d = 3.0 * H
cam.location = (d * 0.45, -d * 0.89, 0.55 * H); cam.rotation_euler = (math.radians(86), 0, math.radians(27))
sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 3; sun.rotation_euler = (math.radians(45), 0, math.radians(30))
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.5, 0.5, 0.5, 1)
sc.render.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.device = 'GPU' if os.environ.get('GPU') else 'CPU'
sc.render.resolution_x, sc.render.resolution_y = 360, 560
sc.view_settings.view_transform = 'AgX'
shots = []
arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
sc.render.filepath = OUT + '/pose_rest.png'; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
for nm, f in frames:
  arm.animation_data.action = acts.get(nm) or next(x for n, x in acts.items() if n.startswith(nm))
  if hasattr(arm.animation_data.action, 'slots'): arm.animation_data.action_slot = arm.animation_data.action.slots[0]
  sc.frame_set(f); sc.render.filepath = OUT + '/pose_%s.png' % nm; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
try:
  from PIL import Image
  ims = [Image.open(p) for p in shots]; sheet = Image.new('RGB', (360 * len(ims), 560))
  for i, im in enumerate(ims): sheet.paste(im.convert('RGB'), (360 * i, 0))
  sheet.save(OUT + '/rig_sheet.jpg', quality=88)
except Exception as e: rep['sheet_error'] = repr(e)[:200]

# ---- export: no actions (the game shares motion.glb), skinned mesh + skeleton
arm.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
for o in bpy.data.objects: o.select_set(o in (arm, body))
bpy.ops.export_scene.gltf(filepath=OUT + '/%s_bl.glb' % ID, use_selection=True, export_format='GLB', export_animations=False,
                          export_skins=True, export_yup=True)
json.dump(rep, open(OUT + '/rig.json', 'w'), indent=1)
print('RIG', ID, rep['verdict'], json.dumps(rep['gates']))

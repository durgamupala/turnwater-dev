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
#  * gates (rig.json), thresholds set against the artist-made Quaternius body through the same check (stretch 2.16,
#    collapse 0.45; A-pose bodies baked to T squash the armpit on arms-down clips, hence collapse >= 0.2; stretch <= 2.4 = reference + 10%): weight coverage, cross-side leaks (left-leg skin following the right leg), and edge stretch /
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
pm = [o for o in imp(RAW) if o.type == 'MESH' and len(o.data.vertices) > 200]     # not stray joint-display shapes
for o in bpy.data.objects: o.select_set(o in pm)
bpy.context.view_layer.objects.active = pm[0]
if len(pm) > 1: bpy.ops.object.join()
body = bpy.context.view_layer.objects.active; body.name = ID
bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM'); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
for o in [o for o in bpy.data.objects if o.type in ('EMPTY', 'ARMATURE') and o != arm]: bpy.data.objects.remove(o, do_unlink=True)
for md in list(body.modifiers): body.modifiers.remove(md)
body.vertex_groups.clear()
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

# ---- landmarks. Image models give A-poses (arms 30-50 deg down) far more often than T-poses, so the arm angle is
# measured per side: the skeleton is bent to the mesh's pose for weighting, then mesh + skeleton are posed back to
# the game's T rest (same bone directions and rolls as the shared motion clips expect).
REF_H, REF_ARMZ, REF_FOOTX = 1.621 + 0.06, 1.418, 0.111
REF_S, REF_TIP = Vector((0.152, 0.054, 1.418)), Vector((0.853, 0.047, 1.416))
k = H / REF_H
REF_HIPZ, REF_ANKZ = 0.944, 0.071
ANK = {}
for sd in (1, -1):
  col = v[(np.abs(v[:, 2] - REF_ANKZ * 1.6 * k) < 0.025 * k) & (sd * v[:, 0] > 0.01)]
  ANK[sd] = float(np.median(np.abs(col[:, 0]))) if len(col) > 20 else REF_FOOTX * k
foot_x = (ANK[1] + ANK[-1]) / 2
upper = v[(v[:, 2] > 0.35 * H) & (v[:, 2] < 0.95 * H)]
SH, ANG, FAC = {}, {}, {}
for sd in (1, -1):
  S = Vector((sd * REF_S.x * k, REF_S.y * k, REF_S.z * k)); SH[sd] = S
  t = upper[np.argmax(sd * upper[:, 0])]
  dx, dz = abs(t[0] - S.x), S.z - t[2]
  ANG[sd] = math.atan2(dz, dx); FAC[sd] = math.hypot(dx, dz) / ((REF_TIP - REF_S).length * k)
rep['landmarks'] = {'arm_angle_deg': [round(math.degrees(ANG[1]), 1), round(math.degrees(ANG[-1]), 1)],
                    'arm_len_factor': [round(FAC[1], 3), round(FAC[-1], 3)], 'foot_x': round(foot_x, 3), 'k': round(k, 3)}
rep['pose_ok'] = bool(all(-0.2 < ANG[sd] < math.radians(65) for sd in (1, -1)) and all(0.75 < FAC[sd] < 1.3 for sd in (1, -1)))
rep['tpose_ok'] = rep['pose_ok']

SIDE = lambda n: 1 if n.endswith('_l') else (-1 if n.endswith('_r') else 0)
ARMB = ('clavicle', 'upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')
LEGB = ('thigh', 'calf', 'foot', 'ball')
from mathutils import Matrix, Quaternion
def Rs(sd): return Matrix.Rotation(sd * ANG[sd], 3, 'Y')
def mp(p, name, bent=False):
  x, y, z = p
  if name.startswith(ARMB):
    sd = 1 if x > 0 else -1; S = SH[sd]
    if name.startswith('clavicle'): return Vector((x * k, y * k, z * k))
    q = Vector((sd * (abs(S.x) + (abs(x) - REF_S.x) * k * FAC[sd]), y * k, S.z + (z - REF_S.z) * k))
    return S + Rs(sd) @ (q - S) if bent else q
  if name.startswith(LEGB):
    # hip joint stays at the reference body's width; down the leg the column moves linearly to the measured ankle
    sd = 1 if x > 0 else -1; zz = z * k; f = np.clip((REF_HIPZ * k - zz) / ((REF_HIPZ - REF_ANKZ) * k), 0, 1.2)
    return Vector((sd * (REF_FOOTX * k + f * (ANK[sd] - REF_FOOTX * k)), y * k, zz))
  return Vector((x * k, y * k, z * k))

bpy.context.view_layer.objects.active = arm
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode='EDIT')
eb = arm.data.edit_bones
old = {b.name: (b.head.copy(), b.tail.copy(), b.roll) for b in eb}
bpy.ops.object.mode_set(mode='OBJECT')
def place(bent):
  bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT')
  for b in arm.data.edit_bones: b.use_connect = False
  for b in arm.data.edit_bones:
    if b.name not in old: continue
    h0, t0, r = old[b.name]
    h1 = mp(h0, b.name); th = mp(t0, b.name)
    L = (th - h1).length if (th - h1).length > 1e-4 else (t0 - h0).length * k
    d = (t0 - h0).normalized()
    if bent and b.name.startswith(ARMB) and not b.name.startswith('clavicle'):
      sd = 1 if h0.x > 0 else -1; h1 = mp(h0, b.name, True); d = Rs(sd) @ d
    b.head = h1; b.tail = h1 + d * L; b.roll = r
  for b in arm.data.edit_bones:        # skirt bones share their thigh's pivot and rest frame (see SKIRT below)
    if b.name.startswith('skirt_'):
      sd_ = b.name[-1] if b.name[-1] in 'lr' else 'l'
      th_ = arm.data.edit_bones['thigh_' + sd_]; b.head = th_.head.copy(); b.tail = th_.tail.copy(); b.roll = th_.roll
      if b.name[-1] == 'c': d_ = b.tail - b.head; b.head.x = 0.0; b.tail = b.head + d_
  bpy.ops.object.mode_set(mode='OBJECT')
place(True)        # skeleton in the mesh's own pose for weighting

# ---- weights: voxel proxy -> heat -> transfer
def tri_count(o): return sum(len(p.vertices) - 2 for p in o.data.polygons)
# decimate first, on the seam-split mesh (collapsing after merging seams scrambled the texture, 10 Dec)
if tri_count(body) > TRIS:
  m = body.modifiers.new('dec', 'DECIMATE'); m.ratio = TRIS / tri_count(body)
  bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='dec')
# close small holes the image-to-3D surface leaves (torn-looking spots where the background shows through, which read
# as white patches on a light backdrop). Loops up to 48 edges; bigger openings (sleeves, hems) are real.
_bm = bmesh.new(); _bm.from_mesh(body.data)
bmesh.ops.remove_doubles(_bm, verts=_bm.verts, dist=1e-5)     # UV seams are split vertices, not holes
nb0 = sum(1 for e in _bm.edges if e.is_boundary)
r_ = bmesh.ops.holes_fill(_bm, edges=[e for e in _bm.edges if e.is_boundary], sides=48)
tri_ = bmesh.ops.triangulate(_bm, faces=r_['faces'])['faces']
uvl_ = _bm.loops.layers.uv.active; newf = set(tri_)
if uvl_:                       # patches take the texture of the skin around them (no UV = a stray texel colour)
  for f in tri_:
    for l in f.loops:
      src = next((x for x in l.vert.link_loops if x.face not in newf), None)
      if src: l[uvl_].uv = src[uvl_].uv
    if f.loops[0].vert.link_loops: f.material_index = next((x.face.material_index for x in f.loops[0].vert.link_loops if x.face not in newf), 0)
_bm.to_mesh(body.data); _bm.free()
rep['holes_filled'] = len(r_['faces']); rep['boundary_edges_before'] = nb0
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
# skirts and tunic hems: a one-piece garment bridging the legs tears when each leg pulls its side (the first run's
# stretch came 80% from thigh/pelvis skin). Garment points away from the leg columns follow the pelvis instead, fading
# in with distance from the thigh axis (how games rig dresses without cloth simulation).
def seg_d(P, a, b):
  ab = b - a; tt_ = np.clip(((P - a) @ ab) / (ab @ ab), 0, 1); return np.linalg.norm(P - (a + tt_[:, None] * ab), axis=1)
B = arm.data.bones; P = V()
knee_z = B['calf_l'].head_local.z; ank_z = B['foot_l'].head_local.z + 0.06 * k; hip_z = B['thigh_l'].head_local.z + 0.04 * k
band = (P[:, 2] > ank_z) & (P[:, 2] < hip_z)          # long robes reach the calves too
d = np.min([seg_d(P, np.array(B[n].head_local), np.array(B[n].tail_local)) for n in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r')], axis=0)
zt = np.clip((P[:, 2] - knee_z) / max(1e-3, hip_z - knee_z), 0, 1)
r0 = (0.07 + 0.03 * zt) * k * np.where(P[:, 2] < knee_z, 0.8, 1.0)   # thigh radius thicker toward the hip; calves thinner
t = np.clip((d - r0 - 0.015 * k) / (0.06 * k), 0, 1) * band
# the "curtain" image models hang between the legs (back of a tunic, inner hem) belongs to neither leg
hipx = abs(B['thigh_l'].head_local.x)
t = np.where(band & (np.abs(P[:, 0]) < 0.45 * hipx) & (P[:, 2] < B['thigh_l'].head_local.z - 0.05 * k), 1.0, t)
# (tried 10 Dec: making the lap of a tunic ride on the thigh fixes poke-through but tears the cloth beside it, stretch
# 2.2 -> 3.2. Long garments can't be both on one shared skeleton without cloth bones: the concept stage asks for
# hip/mid-thigh garments over leggings instead, and the poke gate rejects bodies that still clip.)
# ease the garment into the body at the top of the band: a hard edge at hip height (full garment weights below, body
# weights above) tore the belly front in sprint/sit (10 Dec: 90% of hem-gate failures sat at z = 0.58 H, front midline)
# (tried 10 Dec: fade 0.05-0.2 k cut ama's hem stretch 3.4 -> 3.0 but doubled poke 2% -> 4-6%; off by default)
TF = float(os.environ.get('TOP_FADE', '0'))
if TF > 0: t = t * np.clip((hip_z - P[:, 2]) / (TF * k), 0, 1)
REST_D = d.copy(); R0 = r0
COLLIDE = os.environ.get('COLLIDE', '1') == '1'; CFADE = np.clip((hip_z + float(os.environ.get('COLLIDE_TOP', '0.15')) * k - P[:, 2]) / (0.13 * k), 0, 1) * (P[:, 2] > ank_z); CBAND = CFADE > 0; COLR = float(os.environ.get('COLLIDE_R', '0.95')); CHIP = float(os.environ.get('COLLIDE_HIP', '0.3')); CHMIN = float(os.environ.get('COLLIDE_HIP_MIN', '0.8')); CSOFT = os.environ.get('COLLIDE_SOFT', '0') == '1'; CSKIN = float(os.environ.get('COLLIDE_SKIN', '1.0'))   # bare skin/leggings: share of their rest gap kept
# hem height: the lowest cloth hanging free of the legs (off the leg axis by > 1.3x the leg radius, between or beside
# the thighs). Below about mid-thigh a hem must bridge two legs that swing apart: no weighting of a fused mesh keeps it
# both whole and outside the legs (10 Dec, build thread: walker hem 0.40 H, every skirt-weight variant failed poke or
# garment stretch). The concept stage must give hip-length garments; this records it and the gate rejects long hems.
free = band & (P[:, 2] > knee_z) & (d > 1.3 * r0) & (np.abs(P[:, 0]) < 1.6 * abs(B['thigh_l'].head_local.x))
rep['hem_z'] = round(float(np.percentile(P[free, 2], 2)) / H, 3) if free.sum() > 50 else None
rep['thigh_head_z'] = round(B['thigh_l'].head_local.z / H, 3); rep['knee_z'] = round(knee_z / H, 3)
print('HEM', rep['hem_z'], 'thigh', rep['thigh_head_z'], 'knee', rep['knee_z'])
# garment blend strength (run.sh searches it per body: strong = no tearing between legs, weak = less poke-through)
GB = float(os.environ.get('GARMENT_BLEND', '1.0')); t = t * GB; rep['garment_blend'] = GB
# smooth weights over the garment band (Laplacian on the mesh graph) instead of hard per-leg ownership
NB = len(body.vertex_groups); W = np.zeros((len(P), NB))
for vv in body.data.vertices:
  for g in vv.groups: W[vv.index, g.group] = g.weight
armcols = [g.index for g in body.vertex_groups if g.name.startswith(ARMB)]
sel = (t > 0) & (W[:, armcols].sum(1) < 0.05); nsk = int(sel.sum())
E = np.array([e.vertices[:] for e in body.data.edges])
deg = np.bincount(E.ravel(), minlength=len(P)).astype(float)[:, None] + 1e-9
W0 = W.copy()
for it in range(25):
  acc = np.zeros_like(W); np.add.at(acc, E[:, 0], W[E[:, 1]]); np.add.at(acc, E[:, 1], W[E[:, 0]])
  W[sel] = 0.5 * W[sel] + 0.5 * (acc[sel] / deg[sel])
# garment close to a leg keeps the leg's own weights (else it lags and pokes through the skin); far out it is smoothed
W = W0 + t[:, None] * (W - W0)
W[sel] /= W[sel].sum(1, keepdims=True) + 1e-9
# SKIRT BONES (10 Dec, people3: body stretch 1.4-1.7 but hems tore/poked on sprint, crouch and throw: garment p98 up to
# 4.5, poke 12%). Pelvis-smoothed weights can't follow a lifted thigh. Games use helper joints that turn by a share of
# the thigh's rotation (a driver, no cloth sim): front panels follow the thigh most, back least. Each side gets
# skirt_{front,outer,back}_{l,r} on the thigh's pivot and rest frame, so the driver is just
# local_rot(skirt) = slerp(identity, local_rot(thigh), factor); the game applies the same rule (extras tw.drivers).
SKF = {'front': float(os.environ.get('SKIRT_FRONT', '1.0')), 'outer': float(os.environ.get('SKIRT_OUTER', '0.9')), 'back': float(os.environ.get('SKIRT_BACK', '0.6'))}
if os.environ.get('SKIRT_BONES', '1') == '1' and nsk:
  bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='EDIT'); eb_ = arm.data.edit_bones
  SKB = [('skirt_%s_%s' % (sec, sd), ['thigh_' + sd], f_) for sd in 'lr' for sec, f_ in SKF.items()]
  # front centre panel: follows whichever thigh is turned further (a lifted knee pushes the front of a tunic out; the
  # l/r split left the crotch front half-way and the thigh went through it: people3 throw poke 10%)
  SKB.append(('skirt_front_c', ['thigh_l', 'thigh_r'], float(os.environ.get('SKIRT_CENTRE', '1.0'))))
  for nm_, srcs, f_ in SKB:
    nb_ = eb_.new(nm_); th_ = eb_[srcs[0]]
    nb_.head = th_.head.copy(); nb_.tail = th_.tail.copy(); nb_.roll = th_.roll; nb_.parent = eb_['pelvis']; nb_.use_connect = False
    if len(srcs) > 1: d_ = nb_.tail - nb_.head; nb_.head.x = 0.0; nb_.tail = nb_.head + d_
  bpy.ops.object.mode_set(mode='OBJECT')
  for nm_, srcs, f_ in SKB: body.vertex_groups.new(name=nm_)
  arm['tw'] = json.dumps({'drivers': [{'bone': nm_, 'sources': srcs, 'factor': f_, 'pick': 'largest_angle' if len(srcs) > 1 else 'only',
     'curve': [float(x) for x in os.environ.get('SKIRT_CURVE', '0.35,15,60').split(',')], 'rule': 'q = rotation of source relative to pelvis (pose vs rest); a = angle(q) in degrees; c = f0 + (1-f0)*smoothstep(a0, a1, a) with curve [f0, a0, a1]; bone rotates about its head by slerp(identity, q, factor*c), relative to pelvis'} for nm_, srcs, f_ in SKB]})
  # sector shares by direction around the hip (body faces -Y): front = -Y, outer = +-X, back = +Y; between the legs both sides
  gi = {g.name: g.index for g in body.vertex_groups}; Wn = np.zeros((len(P), len(body.vertex_groups))); Wn[:, :W.shape[1]] = W0
  wc = np.clip(1 - np.abs(P[:, 0]) / (0.55 * hipx), 0, 1)          # front centre share
  for sd, sx in (('l', 1), ('r', -1)):
    hp = np.array(B['thigh_' + sd].head_local)
    dx = (P[:, 0] - hp[0]) * sx; dy = P[:, 1] - hp[1]; nrm = np.hypot(dx, dy) + 1e-6
    sh = {'front': np.clip(-dy / nrm, 0, 1), 'outer': np.clip(dx / nrm, 0, 1), 'back': np.clip(dy / nrm, 0, 1)}
    tot = sum(sh.values()) + 1e-6
    side = np.clip(0.5 + sx * P[:, 0] / (0.9 * hipx), 0, 1)      # 1 on this side, 0.5 on the midline
    for sec in SKF: Wn[:, gi['skirt_%s_%s' % (sec, sd)]] = side * sh[sec] / tot * ((1 - wc) if sec == 'front' else 1)
    Wn[:, gi['skirt_front_c']] += side * sh['front'] / tot * wc
  # garment amount t moves weight from the heat weights (leg skin) to the skirt bones
  # skirt helpers only carry cloth above the knee (below it, what sits off the leg axis is calf muscle or boots)
  ts = t * np.clip((P[:, 2] - knee_z) / (0.08 * k), 0, 1)
  # ... and fade in below the hip: at the top of the band the skirt joints pivot about the thigh heads (front centre at
  # x = 0) while the belly above follows the spine, so even idle sway tore the front midline at z ~ 0.58 H (10 Dec,
  # build thread: SKDBG GSTR, every clip incl. Idle). Near the pivot a turned thigh barely moves cloth anyway.
  STF = float(os.environ.get('SKIRT_TOP_FADE', '0.12'))
  if STF > 0: ts = ts * np.clip((hip_z - P[:, 2]) / (STF * k), 0, 1) ** 1.5
  Wfin = (1 - ts[:, None]) * Wn; Wsk = Wn.copy(); Wsk[:, :W.shape[1]] = 0
  Wfin[:, W.shape[1]:] = 0; Wfin += ts[:, None] * Wsk
  Wfin[sel] /= Wfin[sel].sum(1, keepdims=True) + 1e-9
  W = np.where(sel[:, None], Wfin, np.pad(W0, ((0, 0), (0, Wn.shape[1] - W0.shape[1]))))
  # sector shares and the leg/skirt split change fast near the thigh: smooth over the garment (non-garment fixed)
  for it in range(int(os.environ.get('SKIRT_SMOOTH', '50'))):
    acc = np.zeros_like(W); np.add.at(acc, E[:, 0], W[E[:, 1]]); np.add.at(acc, E[:, 1], W[E[:, 0]])
    W[sel] = 0.5 * W[sel] + 0.5 * (acc[sel] / deg[sel])
  rep['skirt_bones'] = SKF
for gidx in range(W.shape[1]):
  col = W[:, gidx]; vg = body.vertex_groups[gidx]
  ids = np.nonzero(sel & (col > 1e-3))[0]; zero = np.nonzero(sel & (col <= 1e-3))[0]
  for i in ids: vg.add([int(i)], float(col[i]), 'REPLACE')
  if len(zero): vg.remove([int(i) for i in zero])
SKIRT = sel.copy()
for o in bpy.data.objects: o.select_set(o == body)
bpy.context.view_layer.objects.active = body; bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL', limit=4)
rep['skirt_verts'] = nsk
for o in bpy.data.objects: o.select_set(o == body)
bpy.context.view_layer.objects.active = body; bpy.ops.object.vertex_group_normalize_all(lock_active=False)
body.parent = arm; mod = body.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
# pose the arms up to the game's T rest, bake that into the mesh, then reset the skeleton rest to T
bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode='POSE')
for sd, nm in ((1, 'upperarm_l'), (-1, 'upperarm_r')):
  pb = arm.pose.bones[nm]; M = arm.data.bones[nm].matrix_local.to_3x3()
  pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (M.inverted() @ Rs(sd).inverted() @ M).to_quaternion()
  bpy.context.view_layer.update()
bpy.ops.object.mode_set(mode='OBJECT')
bpy.context.view_layer.objects.active = body; bpy.ops.object.modifier_apply(modifier='Armature')
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
place(False)
mod = body.modifiers.new('Armature', 'ARMATURE'); mod.object = arm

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
# bind check (humans thread 11 Dec: on MakeHuman bodies a forward-hanging forearm left the hand mesh 20 cm off the
# wrist bone, yet every stretch gate passed because they measure against the bind mesh): the hand verts' centroid in
# the T rest must sit on the hand bone, and no single finger joint may own the whole hand
HB = {}
for sd, sfx in ((1, '_l'), (-1, '_r')):
  hb = arm.data.bones.get('hand' + sfx)
  if hb is None: continue
  hv, own = [], {}
  for vv in body.data.vertices:
    if not len(vv.groups): continue
    g = max(vv.groups, key=lambda g: g.weight); n_ = gn[g.group]
    if n_.endswith(sfx) and n_.startswith(('hand', 'index', 'middle', 'ring', 'pinky', 'thumb')): hv.append(vv.co.copy()); own[n_] = own.get(n_, 0) + 1
  if len(hv) < 20: HB[sfx] = {'verts': len(hv)}; continue
  cen = sum(hv, Vector()) / len(hv); a_, b_ = hb.head_local, hb.tail_local + (hb.tail_local - hb.head_local) * 1.5   # the hand runs on past its bone into the fingers
  t_ = max(0.0, min(1.0, (cen - a_).dot(b_ - a_) / max((b_ - a_).length_squared, 1e-9))); d_ = (cen - (a_ + (b_ - a_) * t_)).length
  HB[sfx] = {'verts': len(hv), 'centroid_to_bone_m': round(d_, 3), 'top_owner_share': round(max(own.values()) / len(hv), 2), 'top_owner': max(own, key=own.get)}
rep['hand_bind'] = HB

# ---- deformation on the game's own clips
mo = imp(MOTION); marm = [o for o in mo if o.type == 'ARMATURE']
acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
# factor curve (tw.drivers 'curve'): a panel follows its thigh only a little while the leg swings near the body (walk,
# idle: less tearing between panels) and fully once the knee comes up (throw, crouch: the thigh would go through it)
SKC = [float(x) for x in os.environ.get('SKIRT_CURVE', '0.35,15,60').split(',')]
def curve(a_deg):
  a_deg = min(a_deg, 360 - a_deg); f0, a0, a1 = SKC; u = min(1.0, max(0.0, (a_deg - a0) / max(1e-3, a1 - a0))); return f0 + (1 - f0) * u * u * (3 - 2 * u)
def collide(p, segs):
  """push garment/leg points out of the posed leg capsules (see the motion check); returns p and the p95 push"""
  push95 = 0.0
  # leg capsule collision (10 Dec, build thread): no weighting of a fused mid-thigh tunic keeps a sprinting thigh
  # out of the cloth, so garment points are pushed out of the posed leg capsules to the leg radius, the cheap
  # cloth collision games run in the vertex shader. The game does the same (extras tw.collide + _COLLIDE radius).
  # Stretch and poke below are measured AFTER the push: what the player sees.
  best = np.full(len(p), np.inf); cp = np.zeros_like(p); scl = np.ones(len(p)); draw = np.zeros(len(p))
  for si_, (a_, b_) in enumerate(segs):
    ab = b_ - a_; tt_ = np.clip(((p - a_) @ ab) / (ab @ ab), 0, 1); q = a_ + tt_[:, None] * ab
    dd = np.linalg.norm(p - q, axis=1)
    # near the hip socket the capsule narrows to CHIP_MIN of the radius (a full-radius thigh head shoved the lap out in a crouch)
    sc_ = (CHMIN + (1 - CHMIN) * np.clip(tt_ / max(1e-6, CHIP), 0, 1)) if si_ < 2 else np.ones(len(p))
    de = dd / sc_; w_ = de < best; best[w_] = de[w_]; cp[w_] = q[w_]; scl[w_] = sc_[w_]; draw[w_] = dd[w_]
  rc = COLR * np.minimum(REST_D, R0) * np.where(SKIRT, 1.0, CSKIN); inn = CBAND & (best < rc)   # skin and tight cloth keep their own rest gap: no seam at the garment edge
  if inn.any():
    dirv = (p[inn] - cp[inn]) / (draw[inn][:, None] + 1e-9)
    R_ = rc[inn] * scl[inn]
    # (optional, off: tried 10 Dec, left deep points inside = poke 11%) soft push: inside points keep their order (d -> R*(2/3 + x^3/3), x = d/R, smooth at d = R) instead of all
    # landing on one shell, which pinched the lap of a crouch into a seam (garment stretch 3.3)
    nd_ = R_ * (2 / 3 + (draw[inn] / R_) ** 3 / 3) if CSOFT else R_
    tgt_ = cp[inn] + dirv * nd_[:, None]; p[inn] = p[inn] + (tgt_ - p[inn]) * CFADE[inn][:, None]   # fades out over the hip: no seam with the belly
    push95 = (float(np.percentile(nd_ - draw[inn], 95)))
  return p, push95

def drive_skirt():
  # the game's rule (armature extras tw.drivers), applied here so the gates and the sheet see what the game will show
  if 'SKB' not in globals() or 'skirt_front_c' not in arm.pose.bones: return
  pel = arm.pose.bones['pelvis']; Pd = pel.matrix @ pel.bone.matrix_local.inverted(); Pi = Pd.inverted()
  rel = {}
  for s_ in ('thigh_l', 'thigh_r'):
    th_ = arm.pose.bones[s_]; rel[s_] = (Pi @ th_.matrix @ th_.bone.matrix_local.inverted()).to_quaternion()
  for nm_, srcs, f_ in SKB:
    q = max((rel[x] for x in srcs), key=lambda qq: qq.angle)
    Q = Quaternion().slerp(q, f_ * curve(math.degrees(q.angle))); pb_ = arm.pose.bones[nm_]; hd = pb_.bone.head_local
    pb_.matrix = Pd @ Matrix.Translation(hd) @ Q.to_matrix().to_4x4() @ Matrix.Translation(-hd) @ pb_.bone.matrix_local
  bpy.context.view_layer.update()
TEST = ['Walk_Loop', 'Sprint_Loop', 'Sitting_Idle_Loop', 'Crouch_Idle_Loop', 'OverhandThrow', 'Idle_Loop']
edges = np.array([e.vertices[:] for e in body.data.edges])
rest = V(); L0 = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1) + 1e-6
arm.animation_data_create(); per = {}; frames = []; BLAME = {}
dg = bpy.context.evaluated_depsgraph_get()
for nm in TEST:
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm)), None)
  if not a: continue
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  f0, f1 = map(int, a.frame_range)
  worst = []; moved = 0; poke = 0.0; PUSH = []
  for f in np.linspace(f0, f1, 5).astype(int):
    sc.frame_set(int(f)); dg.update(); drive_skirt(); dg.update()
    if os.environ.get('SKDBG') and 'skirt_front_l' in arm.pose.bones:
      a1 = arm.pose.bones['thigh_l'].matrix_channel.to_quaternion(); a2 = arm.pose.bones['skirt_front_l'].matrix_channel.to_quaternion(); a3 = arm.pose.bones['skirt_back_l'].matrix_channel.to_quaternion()
      print('SKDBG', nm, f, round(math.degrees(a1.angle), 1), round(math.degrees(a2.angle), 1), round(math.degrees(a3.angle), 1))
    ev = body.evaluated_get(dg); me = ev.to_mesh()
    p = np.array([vv.co[:] for vv in me.vertices]); ev.to_mesh_clear()
    moved = max(moved, float(np.linalg.norm(p - rest, axis=1).mean()))
    # poke-through: garment points that end up inside a leg (posed leg bones), though they were outside at rest
    segs = [(np.array(arm.matrix_world @ arm.pose.bones[n].head), np.array(arm.matrix_world @ arm.pose.bones[n].tail)) for n in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r')]
    dp = np.min([seg_d(p, a_, b_) for a_, b_ in segs], axis=0)
    gm = SKIRT & (REST_D > R0)
    if COLLIDE:
      p, pu_ = collide(p, segs)
      if pu_: PUSH.append(pu_)
      dp = np.min([seg_d(p, a_, b_) for a_, b_ in segs], axis=0)
    poke = max(poke, float(((dp < 0.75 * R0) & gm).sum() / max(1, gm.sum())))
    if os.environ.get('SKDBG') and nm == 'OverhandThrow':
      pk = np.nonzero((dp < 0.75 * R0) & gm)[0]
      if len(pk): print('POKE', f, len(pk), 'z rest pct', np.round(np.percentile(rest[pk, 2] / H, [5, 50, 95]), 3), 'x', np.round(np.percentile(rest[pk, 0], [5, 50, 95]), 3), 'y', np.round(np.percentile(rest[pk, 1], [5, 50, 95]), 3), 'knee', round(knee_z / H, 3))
    rr = np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1) / L0
    # sub-millimetre edges (near-duplicate points left by decimation at seams) are invisible but their ratios explode
    # (10 Dec: a 0.01 mm edge read as 1000x stretch): measure edges >= 1 mm only
    ok_ = L0 >= 0.001
    sk = SKIRT[edges[:, 0]] & SKIRT[edges[:, 1]] & ok_; r = rr[~sk & ok_]
    worst.append((float(np.percentile(r, 99.5)), float(np.percentile(r, 0.5)), float(np.percentile(rr[sk], 98)) if sk.any() else 1.0))
    if os.environ.get('SKDBG') and nm == 'Idle_Loop':
      ii = np.argsort(-np.where(sk, rr, 0))[:5]
      for e_ in ii:
        a_, b_ = edges[e_]; ga = {gn[g.group]: round(g.weight, 2) for g in body.data.vertices[int(a_)].groups}; gb_ = {gn[g.group]: round(g.weight, 2) for g in body.data.vertices[int(b_)].groups}
        print('SKE', round(float(rr[e_]), 2), round(float(L0[e_]), 5), np.round(rest[a_], 3), ga, gb_)
    if os.environ.get('SKDBG') and sk.any():
      gbad = edges[sk][rr[sk] > 3.0][:, 0]
      if len(gbad) > 20:
        tg = ts[gbad] if 'ts' in globals() else t[gbad]
        print('GSTR', nm, f, len(gbad), 'z/H', np.round(np.percentile(rest[gbad, 2] / H, [10, 50, 90]), 3), 'x', np.round(np.percentile(rest[gbad, 0], [10, 50, 90]), 3), 'y', np.round(np.percentile(rest[gbad, 1], [10, 50, 90]), 3), 'ts', np.round(np.percentile(tg, [10, 50, 90]), 2), 'restD/R0', np.round(np.percentile(REST_D[gbad] / R0[gbad], [10, 50, 90]), 2))
    bad = edges[~sk & ok_][r > 2.0][:, 0]
    if os.environ.get('PUSHDBG') and nm == 'Crouch_Idle_Loop':
      bb_ = edges[ok_][rr[ok_] > 2.5][:, 0]
      if len(bb_) > 10: print('PDBG', f, len(bb_), 'z/H', np.round(np.percentile(rest[bb_, 2] / H, [10, 50, 90]), 3), 'x', np.round(np.percentile(rest[bb_, 0], [10, 50, 90]), 3), 'y', np.round(np.percentile(rest[bb_, 1], [10, 50, 90]), 3), 'band', round(float(CBAND[bb_].mean()), 2), 'skirt', round(float(SKIRT[bb_].mean()), 2))
    for vi in bad[:4000]:
      gs = body.data.vertices[int(vi)].groups
      if len(gs): g = max(gs, key=lambda g: g.weight); BLAME[gn[g.group]] = BLAME.get(gn[g.group], 0) + 1
  per[nm] = {'stretch_p995': round(max(w[0] for w in worst), 3), 'squash_p005': round(min(w[1] for w in worst), 3), 'garment_stretch_p98': round(max(w[2] for w in worst), 3), 'poke': round(poke, 4), 'moved': round(moved, 3), 'push_p95_m': round(max(PUSH), 4) if PUSH else 0.0}
  frames.append((nm, int((f0 + f1) / 2)))
rep['motion'] = per; rep['stretch_by_bone'] = dict(sorted(BLAME.items(), key=lambda x: -x[1])[:8])
st = [p['stretch_p995'] for p in per.values()] or [9]; sq = [p['squash_p005'] for p in per.values()] or [0]
G = {'pose': rep['pose_ok'], 'coverage': rep['unweighted'] <= 0.01, 'leak': rep['cross_side_leak'] <= 0.02,
     'moved': all(p['moved'] > 0.02 * H for p in per.values()), 'stretch': max(st) <= 2.4, 'poke': max(p['poke'] for p in per.values()) <= 0.02, 'garment': max(p['garment_stretch_p98'] for p in per.values()) <= 3.0, 'collapse': min(sq) >= 0.2, 'clips': len(per) >= 4,
     'hand_bind': all(h.get('centroid_to_bone_m', 1) <= float(os.environ.get('HAND_BIND_M', '0.06')) * k and h.get('top_owner_share', 1) <= 0.85 for h in rep.get('hand_bind', {}).values()) if rep.get('hand_bind') else False,
     'hem': COLLIDE or rep.get('hem_z') is None or rep['hem_z'] >= rep['thigh_head_z'] - float(os.environ.get('HEM_DROP', '0.06'))}   # with leg collision the motion gates measure the result itself (people8: knee-length walker c3 passed every motion gate)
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
sc.view_settings.view_transform = 'AgX'; sc.render.film_transparent = True
sc.render.image_settings.color_mode = 'RGBA'
shots = []
def holes(path):
  # background showing through INSIDE the silhouette = transparent pixels not reachable from the image border
  im = bpy.data.images.load(path); a = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[..., 3] > 0.5; bpy.data.images.remove(im)
  out = np.zeros_like(a); out[0, :] = ~a[0, :]; out[-1, :] = ~a[-1, :]; out[:, 0] = ~a[:, 0]; out[:, -1] = ~a[:, -1]
  for _ in range(2000):
    n = out.copy(); n[1:] |= out[:-1]; n[:-1] |= out[1:]; n[:, 1:] |= out[:, :-1]; n[:, :-1] |= out[:, 1:]; n &= ~a
    if (n == out).all(): break
    out = n
  hole = ~a & ~out; return float(hole.sum() / max(1, a.sum()))
arm.animation_data.action = None
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
sc.render.filepath = OUT + '/pose_rest.png'; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
hs = [holes(sc.render.filepath)]
cam0 = cam.matrix_world.copy()
for ang in (180,):               # back view too (side views enclose arm-torso gaps: false holes)
  cam.matrix_world = Matrix.Rotation(math.radians(ang), 4, 'Z') @ cam0
  sc.render.filepath = OUT + '/hole_%d.png' % ang; bpy.ops.render.render(write_still=True); hs.append(holes(sc.render.filepath))
cam.matrix_world = cam0
rep['see_through_share'] = round(max(hs), 5); rep["gates"]["see_through"] = rep["see_through_share"] <= 0.003
rep['verdict'] = 'PASS' if all(rep['gates'].values()) else 'FIX'
for nm, f in frames:
  arm.animation_data.action = acts.get(nm) or next(x for n, x in acts.items() if n.startswith(nm))
  if hasattr(arm.animation_data.action, 'slots'): arm.animation_data.action_slot = arm.animation_data.action.slots[0]
  sc.frame_set(f); drive_skirt(); sc.render.filepath = OUT + '/pose_%s.png' % nm
  if COLLIDE:   # render what the game shows: the posed mesh after the leg collision
    dg_ = bpy.context.evaluated_depsgraph_get(); ev_ = body.evaluated_get(dg_); me_ = bpy.data.meshes.new_from_object(ev_)
    segs_ = [(np.array(arm.matrix_world @ arm.pose.bones[n].head), np.array(arm.matrix_world @ arm.pose.bones[n].tail)) for n in ('thigh_l', 'thigh_r', 'calf_l', 'calf_r')]
    pp_ = np.array([vv.co[:] for vv in me_.vertices]); pp_, _ = collide(pp_, segs_); me_.vertices.foreach_set('co', pp_.ravel().astype(np.float32)); me_.update()
    tmp_ = bpy.data.objects.new('posed', me_); sc.collection.objects.link(tmp_); tmp_.matrix_world = body.matrix_world.copy(); body.hide_render = True
    bpy.ops.render.render(write_still=True); body.hide_render = False
    if nm.startswith('Idle'):   # the idle pose as a static mesh: the photo bar shoots it outdoors like a real person (prop_shot field)
      for o_ in bpy.data.objects: o_.select_set(o_ == tmp_)
      bpy.ops.export_scene.gltf(filepath=OUT + '/idle_posed.glb', use_selection=True, export_format='GLB', export_skins=False, export_animations=False)
    bpy.data.objects.remove(tmp_); bpy.data.meshes.remove(me_)
  else: bpy.ops.render.render(write_still=True)
  shots.append(sc.render.filepath)
try:
  from PIL import Image
  ims = [Image.open(p).convert('RGBA') for p in shots]; sheet = Image.new('RGB', (360 * len(ims), 560), (128, 128, 128))
  for i, im in enumerate(ims): sheet.paste(im, (360 * i, 0), im)
  sheet.save(OUT + '/rig_sheet.jpg', quality=88)
except Exception as e: rep['sheet_error'] = repr(e)[:200]

# ---- export: no actions (the game shares motion.glb), skinned mesh + skeleton
arm.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
if COLLIDE:   # per-vertex collision radius for the game's vertex shader (0 = skin, not pushed)
  at_ = body.data.attributes.new('_COLLIDE', 'FLOAT', 'POINT')
  at_.data.foreach_set('value', np.where(CBAND, COLR * np.minimum(REST_D, R0) * np.where(SKIRT, 1.0, CSKIN) * CFADE, 0.0).astype(np.float32))
  tw_ = json.loads(arm.get('tw', '{}')); tw_['collide'] = {'bones': ['thigh_l', 'thigh_r', 'calf_l', 'calf_r'], 'attribute': '_COLLIDE', 'note': 'radius already includes a fade over the hip; push = (target - p) * min(1, r / r_full) is approximated by the faded radius',
    'hip_taper': [CHIP, CHMIN], 'rule': 'after skinning, for a vertex with radius r > 0: on each posed head-tail bone segment take the nearest point q (parameter t); thigh radius scale s = m + (1-m)*clamp(t/h) with hip_taper [h, m], else s = 1; use the bone with the least |p-q|/s; if |p-q| < r*s, p = q + (p-q)/|p-q| * r*s'}
  arm['tw'] = json.dumps(tw_)
for o in bpy.data.objects: o.select_set(o in (arm, body))
bpy.ops.export_scene.gltf(filepath=OUT + '/%s_bl.glb' % ID, use_selection=True, export_format='GLB', export_animations=False,
                          export_skins=True, export_yup=True, export_extras=True, export_attributes=True)
json.dump(rep, open(OUT + '/rig.json', 'w'), indent=1)
print('RIG', ID, rep['verdict'], json.dumps(rep['gates']))

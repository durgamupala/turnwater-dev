# Rig for MakeHuman-topology bodies (approach B, and D which keeps MakeHuman topology), instead of people/rig.py.
#   blender -b -P mh_rig.py -- BODY.glb BODY_mhw.npz BODY.json SKELETON.glb MOTION.glb OUT_DIR ID [DISPLACED.glb]
# Why (11 Dec, found posing a hug): rig.py is built for image-to-3D meshes. On MakeHuman bodies it (1) assumed the
# shoulder at the Quaternius height (0.844 H; MakeHuman's measured joint is 0.795 H) and "baked" the arms 9 cm up,
# (2) only knows side-plane arm bends, so the A-pose forearm (hanging forward) left the hand mesh 20 cm in front of
# the wrist bone, (3) heat weights put whole hands on thumb_03 / smeared fingers. MakeHuman ships artist weights and
# joint positions for a "game_engine" rig with the SAME joint names as the game skeleton (CC0, MPFB2 data). So:
#  * mh_body.py already posed the mesh to T with those weights (arms straight out, palms down, like the game rest);
#  * bones go to MakeHuman's joints but keep the game skeleton's rest directions and rolls (the shared rotation-only
#    clips stay valid, same rule as rig.py); lengths come from MakeHuman's head->tail;
#  * weights are MakeHuman's (head->Head, Root->pelvis), max 4 per vertex;
#  * DISPLACED.glb (approach D: same topology, scan shape): joints move by the weight-averaged displacement of the
#    vertices each bone drives, the mesh becomes the displaced one, weights stay.
#  * gates = rig.py's numbers on the same clips (stretch p99.5 <= 2.4 with edges >= 1 mm, squash p0.5 >= 0.2,
#    coverage, cross-side leak), plus a contact sheet. rig.json + OUT/ID_bl.glb (+ idle_posed.glb for the photo bar).
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix, kdtree
A = sys.argv[sys.argv.index('--') + 1:]
BODY, MHW, MJ, SKEL, MOTION, OUT, ID = A[:7]; DISP = A[7] if len(A) > 7 else None
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def imp(p):
  b0 = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p); return [o for o in bpy.data.objects if o not in b0]
sk = imp(SKEL); arm = [o for o in sk if o.type == 'ARMATURE'][0]
for o in sk:
  if o != arm: bpy.data.objects.remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
arm.name = 'Walker'
bo = imp(BODY); body = max([o for o in bo if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
for o in bo:
  if o != body: bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects: o.select_set(o == body)
bpy.context.view_layer.objects.active = body; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
P = np.array([v.co[:] for v in body.data.vertices]); H = float(P[:, 2].max())
# ---- MakeHuman data in game space (OBJ Y-up facing +Z -> Z-up facing -Y), matched to the glb by bbox (to_glb
# only turns the axes; this also absorbs any re-centring)
Z = np.load(MHW); BN = [str(x) for x in Z['bones']]; Wm = Z['w'].astype(np.float32)
cv = lambda q: np.stack([q[..., 0], -q[..., 2], q[..., 1]], -1)
Q = cv(Z['pos'].astype(np.float64)); c0 = (Q.min(0) + Q.max(0)) / 2; c1 = (P.min(0) + P.max(0)) / 2; s_ = np.ptp(P, 0) / np.ptp(Q, 0)
to_g = lambda q: (cv(np.asarray(q, float)) - c0) * s_ + c1
Q = (Q - c0) * s_ + c1
kd = kdtree.KDTree(len(Q))
for i, q in enumerate(Q): kd.insert(q, i)
kd.balance()
match = np.array([kd.find(p)[1] for p in P]); md = np.linalg.norm(Q[match] - P, axis=1)
rep = {'id': ID, 'H': round(H, 3), 'match_p99_m': round(float(np.percentile(md, 99)), 5)}
jm = json.load(open(MJ)); JH = {k: to_g(v) for k, v in jm['mh_joints_objspace_m'].items()}; JT = {k: to_g(v) for k, v in jm['mh_tails_objspace_m'].items()}
W = Wm[match]   # per glb vertex, MakeHuman weights
if DISP:   # approach D: same topology, displaced shape -> joints follow the vertices they drive
  do = imp(DISP); dm = max([o for o in do if o.type == 'MESH'], key=lambda o: len(o.data.vertices))
  for o in bpy.data.objects: o.select_set(o == dm)
  bpy.context.view_layer.objects.active = dm; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
  Pd = np.array([v.co[:] for v in dm.data.vertices])
  if len(Pd) != len(P): raise SystemExit('DISPLACED mesh vertex count differs: %d vs %d' % (len(Pd), len(P)))
  dlt = Pd - P
  # glTF splits vertices at UV seams; the fit offset them along their own (split) normals, which opens cracks that
  # render as dark lines down the legs (humans2 D). Every copy of a position takes the copies' mean offset.
  key = np.round(P / 1e-5).astype(np.int64); _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
  cnt = np.bincount(inv); avg = np.stack([np.bincount(inv, dlt[:, c]) / cnt for c in range(3)], 1)
  rep['seam_crack_mm'] = round(float(np.abs(dlt - avg[inv]).max() * 1000), 2); dlt = avg[inv]
  # spikes: an offset far from its neighbours' mean (old fit_scan undid blended rotations with solve() and threw a
  # wrist vertex 6 cm out) takes the neighbours' mean; welded copies share neighbours through the position key
  ed = np.array([e.vertices[:] for e in body.data.edges]); ea, eb = inv[ed[:, 0]], inv[ed[:, 1]]; nu = len(cnt)
  du = avg.copy(); SPK = float(os.environ.get('SPIKE_M', '0.015')); rep['spikes_fixed'] = 0
  for _ in range(3):
    nb = np.zeros((nu, 3)); nc = np.zeros(nu)
    for a, b in ((ea, eb), (eb, ea)): np.add.at(nb, a, du[b]); np.add.at(nc, a, 1)
    nb /= np.maximum(nc, 1)[:, None]; bad = (np.linalg.norm(du - nb, axis=1) > SPK) & (nc > 0)
    if not bad.any(): break
    rep['spikes_fixed'] += int(bad.sum()); du[bad] = nb[bad]
  dlt = du[inv]; Pd = P + dlt
  for j, bn in enumerate(BN):
    w = W[:, j]
    if w.sum() > 1e-3:
      off = (w[:, None] * dlt).sum(0) / w.sum(); JH[bn] = JH[bn] + off; JT[bn] = JT[bn] + off
  body.data.vertices.foreach_set('co', Pd.ravel().astype(np.float32)); body.data.update(); P = Pd
  body.data.materials.clear()   # the hybrid's baked scan colour (same UVs: same topology)
  for m in dm.data.materials: body.data.materials.append(m)
  if len(dm.data.polygons) == len(body.data.polygons):   # same topology: take the hybrid's per-face materials (eyes)
    mi = np.zeros(len(dm.data.polygons), np.int32); dm.data.polygons.foreach_get('material_index', mi); body.data.polygons.foreach_set('material_index', mi)
  for o in do: bpy.data.objects.remove(o, do_unlink=True)
  H = float(P[:, 2].max()); rep['H'] = round(H, 3)
MAPN = {'head': 'Head', 'Root': 'root'}
gname = lambda bn: MAPN.get(bn, bn)
# ---- bones: MakeHuman joint heads, game rest directions + rolls
bpy.context.view_layer.objects.active = arm
for o in bpy.data.objects: o.select_set(o == arm)
bpy.ops.object.mode_set(mode='EDIT'); eb = arm.data.edit_bones
old = {b.name: (b.head.copy(), b.tail.copy(), b.roll, b.parent.name if b.parent else None) for b in eb}
for b in eb: b.use_connect = False
newh = {}
for bn in BN:
  g = gname(bn)
  if g in old and g != 'root': newh[g] = (Vector(JH[bn]), float(np.linalg.norm(JT[bn] - JH[bn])))
PSC = round(float(newh['pelvis'][0].z / old['pelvis'][0].z), 4) if 'pelvis' in newh and old['pelvis'][0].z > 0.1 else 1.0   # clips carry adult pelvis metres: the game scales pelvis translation by this (child bodies floated 23 cm)
moved = 0
for b in eb:   # parents first is not needed: unconnected bones, absolute heads
  h0, t0, r, par = old[b.name]
  if b.name in newh: h1, L = newh[b.name]
  elif par in newh:   # leaf / extra bones: keep the offset from the parent's tail, scaled to the new parent length
    ph0, pt0, _, _ = old[par]; ph1, pL = newh[par]; pd = (pt0 - ph0).normalized(); k = pL / max((pt0 - ph0).length, 1e-6)
    h1 = ph1 + pd * pL + (h0 - pt0) * k; L = (t0 - h0).length * k
  else: continue
  d = (t0 - h0).normalized(); b.head = h1; b.tail = h1 + d * max(L, 0.01); b.roll = r; moved += 1
bpy.ops.object.mode_set(mode='OBJECT')
rep['bones_placed'] = moved
# ---- weights
for g in list(body.vertex_groups): body.vertex_groups.remove(g)
for b in arm.data.bones: body.vertex_groups.new(name=b.name)
Wg = W.copy(); Wg[:, BN.index('Root')] = 0 if 'Root' in BN else 0
if 'Root' in BN: Wg[:, BN.index('pelvis')] += W[:, BN.index('Root')]
top = np.argsort(-Wg, 1)[:, :4]; tw = np.take_along_axis(Wg, top, 1); ts = tw.sum(1, keepdims=True)
tw = np.where(ts > 0, tw / np.maximum(ts, 1e-9), 0)
unw = 0
for vi in range(len(P)):
  if ts[vi, 0] <= 0: unw += 1; continue
  for j, w in zip(top[vi], tw[vi]):
    if w > 1e-4: body.vertex_groups[gname(BN[j])].add([vi], float(w), 'REPLACE')
rep['unweighted'] = round(unw / len(P), 4)
body.parent = arm; mod = body.modifiers.new('Armature', 'ARMATURE'); mod.object = arm
# ---- gates
gn = {g.index: g.name for g in body.vertex_groups}; SIDE = lambda n: 1 if n.endswith('_l') else (-1 if n.endswith('_r') else 0)
leak = []
for vv in body.data.vertices:
  if abs(vv.co.x) > 0.05 * H:
    sd = 1 if vv.co.x > 0 else -1; leak.append(sum(g.weight for g in vv.groups if SIDE(gn[g.group]) == -sd))
rep['cross_side_leak'] = round(float(np.mean(np.array(leak) > 0.2)), 4)
mo = imp(MOTION); acts = {a.name: a for a in bpy.data.actions}
for o in mo: bpy.data.objects.remove(o, do_unlink=True)
TEST = ['Walk_Loop', 'Sprint_Loop', 'Sitting_Idle_Loop', 'Crouch_Idle_Loop', 'OverhandThrow', 'Idle_Loop'] + [x for x in os.environ.get('EXTRA_CLIPS', '').split(',') if x]
edges = np.array([e.vertices[:] for e in body.data.edges]); rest = np.array([v.co[:] for v in body.data.vertices])
L0 = np.linalg.norm(rest[edges[:, 0]] - rest[edges[:, 1]], axis=1) + 1e-6; ok_ = L0 >= 0.001
arm.animation_data_create(); per = {}; frames = []; BLAME = {}; dg = bpy.context.evaluated_depsgraph_get()
def use(a):
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
for nm in TEST:
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm)), None)
  if not a: continue
  use(a); f0, f1 = map(int, a.frame_range); worst = []
  for f in np.linspace(f0, f1, 5).astype(int):
    sc.frame_set(int(f)); dg.update(); ev = body.evaluated_get(dg); me = ev.to_mesh()
    p = np.array([vv.co[:] for vv in me.vertices]); ev.to_mesh_clear()
    rr = (np.linalg.norm(p[edges[:, 0]] - p[edges[:, 1]], axis=1) / L0)[ok_]
    worst.append((float(np.percentile(rr, 99.5)), float(np.percentile(rr, 0.5))))
    for vi in edges[ok_][rr > 2.0][:, 0][:4000]:
      gs = body.data.vertices[int(vi)].groups
      if len(gs): g = max(gs, key=lambda g: g.weight); BLAME[gn[g.group]] = BLAME.get(gn[g.group], 0) + 1
  per[nm] = {'stretch_p995': round(max(w[0] for w in worst), 3), 'squash_p005': round(min(w[1] for w in worst), 3)}
  frames.append((nm, int((f0 + f1) / 2), a))
rep['motion'] = per; rep['stretch_by_bone'] = dict(sorted(BLAME.items(), key=lambda x: -x[1])[:8])
st = [p['stretch_p995'] for p in per.values()] or [9]; sq = [p['squash_p005'] for p in per.values()] or [0]
G = {'match': rep['match_p99_m'] < 0.002, 'coverage': rep['unweighted'] <= 0.01, 'leak': rep['cross_side_leak'] <= 0.02,
     'stretch': max(st) <= 2.4, 'collapse': min(sq) >= 0.2, 'clips': len(per) >= 6}
rep['gates'] = G; rep['verdict'] = 'PASS' if all(G.values()) else 'FIX'
# ---- contact sheet (rest + test poses) and the idle pose as a static mesh for the photo bar
if os.environ.get('SHEET', '1') == '1':
  sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.device = 'CPU'
  if os.environ.get('GPU'): sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'qa')); from cycles_gpu import use_gpu; use_gpu(sc)
  sc.render.resolution_x, sc.render.resolution_y = 360, 560; sc.render.film_transparent = True
  cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_start = 0.01
  cam.data.lens = 85; d = 3.0 * H; cam.location = (d * 0.45, -d * 0.89, 0.55 * H); cam.rotation_euler = (math.radians(86), 0, math.radians(27))
  sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
  sun.data.energy = 3; sun.rotation_euler = (math.radians(45), 0, math.radians(30))
  w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0.35, 0.35, 0.35)
  shots = []
  arm.animation_data.action = None
  for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
  sc.render.filepath = OUT + '/pose_rest.png'; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
  for nm, f, a in frames:
    use(a); sc.frame_set(f); sc.render.filepath = OUT + '/pose_%s.png' % nm; bpy.ops.render.render(write_still=True); shots.append(sc.render.filepath)
  try:
    from PIL import Image
    ims = [Image.open(p).convert('RGBA') for p in shots]; sheet = Image.new('RGB', (360 * len(ims), 560), (128, 128, 128))
    for i, im in enumerate(ims): sheet.paste(im, (360 * i, 0), im)
    sheet.save(OUT + '/rig_sheet.jpg', quality=88)
  except Exception as e: rep['sheet_error'] = repr(e)[:200]
idle = next((a for n, a in acts.items() if n.startswith('Idle_Loop')), None)
if idle:
  use(idle); sc.frame_set(int(sum(idle.frame_range) / 2)); dg = bpy.context.evaluated_depsgraph_get()
  me_ = bpy.data.meshes.new_from_object(body.evaluated_get(dg)); tmp = bpy.data.objects.new('posed', me_); sc.collection.objects.link(tmp)
  tmp.matrix_world = body.matrix_world.copy()
  for o in bpy.data.objects: o.select_set(o == tmp)
  bpy.ops.export_scene.gltf(filepath=OUT + '/idle_posed.glb', use_selection=True, export_format='GLB', export_skins=False, export_animations=False)
  bpy.data.objects.remove(tmp); bpy.data.meshes.remove(me_)
# ---- export like rig.py: no actions, skinned mesh + skeleton
arm.animation_data.action = None
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.matrix_basis = Matrix.Identity(4)
arm['tw'] = json.dumps({'pelvis_scale': PSC, 'rig': 'makehuman_game_engine_weights', 'note': 'MakeHuman CC0 joints + artist weights on the game skeleton directions'})
for o in bpy.data.objects: o.select_set(o in (arm, body))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import eyes; eyes.apply(body); eyes.tuck(body)   # eye UVs/material on the rigged mesh (B UVs win here)
bpy.ops.export_scene.gltf(filepath=OUT + '/%s_bl.glb' % ID, use_selection=True, export_format='GLB', export_animations=False,
                          export_skins=True, export_yup=True, export_extras=True)
json.dump(rep, open(OUT + '/rig.json', 'w'), indent=1)
print('MHRIG', ID, rep['verdict'], json.dumps(G), json.dumps(per))

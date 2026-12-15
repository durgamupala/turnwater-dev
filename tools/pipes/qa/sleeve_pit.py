# Sleeve-into-armpit check (Wavecairn job 44, 12 Dec): how far a worn upper garment's sleeve and underarm cloth goes
# INTO the body around the armpit, frame by frame, over the moves where it showed (throw, jumps, roll).
#   blender -b -P sleeve_pit.py -- WORN.glb MOTION.glb OUT.json [--clips A,B,..] [--fps 30]
# WORN.glb = make.py's <id>_worn_bl.glb (body + garment on one skeleton); MOTION.glb = the game's shared clips.
# Why a check of its own: make.py's clip gate excuses cloth "pinched" up to ease + layer gaps + 5 mm (24 mm for a
# layer-2 sweatshirt) inside ANOTHER body part and cloth over skin it calls folded. Under the arm both excuses fire
# on cloth that is plainly visible going into the torso or the arm (Walker's sweatshirt and tunic in OverhandThrow,
# Jump_*, Roll). Here nothing is excused except what no camera can see and what the body itself does:
#   * a garment point counts when it is inside the posed body (nearest-face sign AND 2 of 3 ray parities agree)
#     by more than SP_MM (3 mm), and
#   * the body skin at that spot can be seen from at least 2 of 12 cameras around the person (cloth swallowed in a
#     closed fold no one sees is not counted), and
#   * the skin the point was cut from is not itself inside the body in that frame (the body rig's own fold: reported
#     as body_fold for the people pipeline, not blamed on the garment).
# Zone: garment points within 16 cm (x height/1.76) of a shoulder joint at rest and below the shoulder top: the
# underarm, the armhole seam and the top of the sleeve. Each such point is "sleeve" (arm weight share >= 0.5) or
# "side" (torso cloth). Per clip: share of zone points visibly inside in the worst frame, the worst depth, p95 depth.
# Skin on skin: where the cloth's own skin spot touches (within SP_TOUCH, 3 mm) or is inside the body part the cloth
# went into (the arm pressed flat to the side), the layer between has nowhere to go; it is reported as touch, and only
# its depth is held to SP_DEPTH. A cloth knot or an over-wide underarm sits where the skins are apart, and counts.
# Cloth inside a LEG (knees pulled to the chest in a roll) is not the armpit: reported as leg_contact, not counted.
# FAIL when any clip has share > SP_SHARE (0.5%), or worst visible depth or worst touch depth > SP_DEPTH (10 mm).
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
import bmesh
A = sys.argv[sys.argv.index('--') + 1:]
WORN, MOTION, OUT = A[:3]
CLIPS = 'OverhandThrow,Jump_Start,Jump_Loop,Jump_Land,Roll'.split(','); FPS = 30.0
i = 3
while i < len(A):
  if A[i] == '--clips': CLIPS = A[i + 1].split(','); i += 2; continue
  if A[i] == '--fps': FPS = float(A[i + 1]); i += 2; continue
  i += 1
MM = float(os.environ.get('SP_MM', 3)) / 1000; SHARE = float(os.environ.get('SP_SHARE', 0.005)); DEPTH = float(os.environ.get('SP_DEPTH', 10)) / 1000
TOUCH = float(os.environ.get('SP_TOUCH', 3)) / 1000
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
bpy.ops.import_scene.gltf(filepath=WORN)
arm = next(o for o in sc.objects if o.type == 'ARMATURE')
meshes = [o for o in sc.objects if o.type == 'MESH']
def is_garment(o):
  t = o.get('tw')
  if not t: return False
  try: t = json.loads(t) if isinstance(t, str) else dict(t)
  except Exception: return False
  return bool(t.get('part')) and not t.get('fur')
gar = [o for o in meshes if is_garment(o)]
body = max([o for o in meshes if o not in gar and not o.get('tw')], key=lambda o: len(o.data.vertices))   # not a trim/sewn strip (wear sewn details can outnumber the body's verts, 13 Dec)
b4 = set(sc.objects); bpy.ops.import_scene.gltf(filepath=MOTION)
for o in [o for o in sc.objects if o not in b4]: bpy.data.objects.remove(o, do_unlink=True)
acts = {a.name: a for a in bpy.data.actions}
arm.animation_data_create()
def rest():
  arm.animation_data.action = None
  for pb in arm.pose.bones: pb.location = (0, 0, 0); pb.rotation_quaternion = (1, 0, 0, 0); pb.scale = (1, 1, 1)
  dg.update()
rest()
# watertight body: glTF splits the skin at UV seams; merge them so ray parity works (same as make.py's GATE)
me = body.data.copy(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.to_mesh(me); bm.free()
G = bpy.data.objects.new('gate', me); sc.collection.objects.link(G); G.matrix_world = body.matrix_world.copy()
for vg in body.vertex_groups: G.vertex_groups.new(name=vg.name)
G.parent = arm; G.matrix_parent_inverse = arm.matrix_world.inverted(); m_ = G.modifiers.new('arm', 'ARMATURE'); m_.object = arm
dg.update()
def posed(o):
  e = o.evaluated_get(dg); m = e.to_mesh(); P = np.array([o.matrix_world @ v.co for v in m.vertices]); e.to_mesh_clear(); return P
FS = [tuple(p.vertices) for p in G.data.polygons]
def part_of(names):
  out = []
  for n in names:
    n = n or ''
    if n.startswith(('upperarm', 'lowerarm', 'hand', 'thumb', 'index', 'middle', 'ring', 'pinky')): out.append('arm' + n[-2:])
    elif n.startswith(('thigh', 'calf', 'foot', 'ball')): out.append('leg' + n[-2:])
    else: out.append('torso')
  return out
gidx = {vg.index: vg.name for vg in G.vertex_groups}
gtop = [gidx.get(max(v.groups, key=lambda g: g.weight).group) if len(v.groups) else None for v in G.data.vertices]
gpart = np.array(part_of(gtop)); fpart = gpart[[f_[0] for f_ in FS]]
# rest geometry
PV0 = posed(G); H = float(PV0[:, 2].max() - PV0[:, 2].min()); k = H / 1.76
sh = {s: np.array(arm.matrix_world @ arm.pose.bones['upperarm' + s].head) for s in ('_l', '_r')}
kd = KDTree(len(PV0))
for j, x in enumerate(PV0): kd.insert(Vector(x), j)
kd.balance()
GP = []
for g in gar:
  P0 = posed(g); names = {vg.index: vg.name for vg in g.vertex_groups}
  aw = np.array([sum(x.weight for x in v.groups if (names.get(x.group) or '').startswith(('upperarm', 'lowerarm', 'hand'))) / max(1e-6, sum(x.weight for x in v.groups)) for v in g.data.vertices])
  zone = np.zeros(len(P0), bool)
  for s, c in sh.items():
    zone |= (np.linalg.norm(P0 - c, axis=1) < 0.16 * k) & (P0[:, 2] < c[2] + 0.03 * k)
  src = np.array([kd.find(Vector(x))[1] for x in P0])
  GP.append({'o': g, 'zone': np.nonzero(zone)[0], 'sleeve': aw >= 0.5, 'src': src, 'aw': aw})
  print('SP garment', g.name, 'points', len(P0), 'zone', int(zone.sum()), 'sleeve in zone', int((aw[zone] >= 0.5).sum()), flush=True)
PAR = [Vector((0.3, -1, 0.2)).normalized(), Vector((-0.7, 0.4, 0.6)).normalized(), Vector((0.5, 0.6, -0.6)).normalized()]
CAMS = [Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) for e in (math.radians(-10), math.radians(25)) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]
def parity(bt, x, d):
  o = x + d * 0.001; n = 0
  for _ in range(16):
    loc, nrm, fi, dist = bt.ray_cast(o, d, 3.0)
    if loc is None: break
    n += 1; o = loc + d * 1e-4
  return n % 2 == 1
def inside(bt, x): return sum(parity(bt, x, d) for d in PAR) >= 2
def play(nm):
  a = next((x for n, x in acts.items() if n == nm or n.startswith(nm + '_')), None)
  if not a: return None
  arm.animation_data.action = a
  if hasattr(a, 'slots') and len(a.slots): arm.animation_data.action_slot = a.slots[0]
  return a
rep = {'worn': os.path.basename(WORN), 'clips': {}, 'rule': 'zone = garment within 16 cm of a shoulder joint, below the shoulder top; a point counts if inside the posed body > %g mm (sign + 2/3 parity), body skin there seen from >= 2 of 12 cameras, its own skin not folded into the body' % (MM * 1000)}
fps_scene = sc.render.fps / sc.render.fps_base
DUMP = [] if os.environ.get('SP_DUMP') else None   # SP_DUMP=file.json: every counted point (clip, frame, part, index, depth, distance to its own skin, arm share)
for nm in CLIPS:
  if nm == 'rest': rest(); frames = [None]   # bind pose: nothing may be inside here
  else:
    a = play(nm)
    if not a: print('SP no clip', nm); continue
    f0, f1 = a.frame_range; st = fps_scene / FPS; frames = list(np.arange(f0, f1 + 1e-6, st))
  worst_share = 0.0; worst_d = 0.0; deps = []; fold = 0; leg = 0; touch = 0; tdep = 0.0; wf = None; by = {}
  for f in frames:
    if f is not None: sc.frame_set(int(f), subframe=float(f - int(f)))
    dg.update()
    PV = posed(G); VV = [Vector(x) for x in PV]; bt = BVHTree.FromPolygons(VV, FS)
    PB = {}   # one tree per body part, built when needed: is the cloth's own skin touching the part it went into?
    for gp in GP:
      P = posed(gp['o']); bad = 0; nz = len(gp['zone'])
      for i_ in gp['zone']:
        x = Vector(P[i_]); loc, n, fi, d = bt.find_nearest(x)
        if fi is None: continue
        sd = (x - loc).dot(n)
        if sd >= -MM or not inside(bt, x): continue
        if gpart[FS[fi][0]].startswith('leg'): leg += 1; continue   # knees to the chest (Roll, Crouch) is not the armpit: counted apart
        # the body's own fold: the skin this point was cut from is inside the body now
        sv = int(gp['src'][i_]); sl, sn, sf, _ = bt.find_nearest(Vector(PV[sv]))
        if sf is not None and inside(bt, Vector(PV[sv]) + sn * 0.0005): fold += 1; continue
        # skin on skin (the arm pressed flat to the side): a layer between two touching body parts has nowhere to go;
        # it is reported as touch and only its depth is held to SP_DEPTH, it does not count toward the share
        tp = gpart[FS[fi][0]]
        if tp not in PB: PB[tp] = BVHTree.FromPolygons(VV, [f_ for f_, fp in zip(FS, fpart) if fp == tp])
        tl = PB[tp].find_nearest(Vector(PV[sv]), TOUCH)
        if tl[2] is not None or inside(PB[tp], Vector(PV[sv])):
          touch += 1; tdep = max(tdep, -sd); continue
        o_ = loc + n * 0.002; seen = 0
        for cv in CAMS:
          if bt.ray_cast(o_, cv, 4.0)[0] is None: seen += 1
          if seen >= 2: break
        if seen < 2: continue
        bad += 1; deps.append(-sd)
        if DUMP is not None: DUMP.append((nm, float(f) if f is not None else -1, gp['o'].name, int(i_), float(-sd), float(np.linalg.norm(P[i_] - PV[sv])), float(gp['aw'][i_])))
        key = ('sleeve' if gp['sleeve'][i_] else 'side') + '>' + gpart[FS[fi][0]]
        by[key] = by.get(key, 0) + 1
        if -sd > worst_d: worst_d = -sd; wf = (round(float(f), 1) if f is not None else 'rest', [round(c, 3) for c in P[i_]], key)
      worst_share = max(worst_share, bad / max(1, nz))
  r = {'share_max': round(worst_share, 4), 'depth_max_mm': round(worst_d * 1000, 1), 'depth_p95_mm': round(float(np.percentile(deps, 95)) * 1000, 1) if deps else 0.0,
       'point_frames': len(deps), 'body_fold': fold, 'leg_contact': leg, 'touch': touch, 'touch_depth_mm': round(tdep * 1000, 1), 'frames': len(frames), 'worst': wf, 'by': dict(sorted(by.items(), key=lambda x: -x[1])[:6])}
  r['verdict'] = 'PASS' if r['share_max'] <= SHARE and max(worst_d, tdep) <= DEPTH else 'FAIL'
  rep['clips'][nm] = r; print('SP', nm, json.dumps(r), flush=True)
rep['verdict'] = 'PASS' if rep['clips'] and all(v['verdict'] == 'PASS' for v in rep['clips'].values()) else 'FAIL'
rep['share_max'] = max([v['share_max'] for v in rep['clips'].values()] or [0]); rep['depth_max_mm'] = max([v['depth_max_mm'] for v in rep['clips'].values()] or [0])
rep['touch_depth_mm'] = max([v['touch_depth_mm'] for v in rep['clips'].values()] or [0])
json.dump(rep, open(OUT, 'w'), indent=1)
if DUMP is not None: json.dump(DUMP, open(os.environ['SP_DUMP'], 'w'))
print('SLEEVE_PIT', rep['verdict'], 'share_max', rep['share_max'], 'depth_max_mm', rep['depth_max_mm'], 'touch_depth_mm', rep['touch_depth_mm'], flush=True)

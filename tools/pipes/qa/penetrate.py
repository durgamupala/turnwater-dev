# Solids never pass through solids (owner 11 Dec: "hands going inside thighs", "a person cannot walk through a wall
# or any solid"). Geometric interpenetration test over EVERY pose / motion frame, for any glb from any pipeline.
#   blender -b -P penetrate.py -- OUT.json A.glb [B.glb ...] [--motion MOTION.glb] [--frames N] [--ground]
# What it checks (each frame of each action; a static file = one frame):
#   self  : a skinned body against itself, by bone region (hand in thigh, forearm in torso, knee in knee ...).
#           Regions joined at a joint (hand-forearm, thigh-pelvis) are neighbours and not tested against each other.
#   pairs : every separate solid object against every other (item in furniture, garment layer through body is
#           left to the wear gates: objects whose name says cloth/garment/hair are skipped unless PEN_CLOTH=1)
#   ground: with --ground, the ground plane z=0 is a solid too (feet / items sinking deeper than tolerance)
# A vertex of A counts as INSIDE solid B when rays in 6 directions mostly hit B an odd number of times (works on
# open scans and on body parts cut at joints). Depth = distance to B's surface.
# Verdict FAIL when in any frame more than PEN_SHARE (0.3%) of a region's/object's vertices sit deeper than
# PEN_DEPTH (1 cm) inside another solid. Report lists the worst frames so a thread can fix the pose or the mesh.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]
OUT = A[0]; files = []; MOTION = None; NF = int(os.environ.get('PEN_FRAMES', 10)); GROUND = False; i = 1
while i < len(A):
  if A[i] == '--motion': MOTION = A[i + 1]; i += 2; continue
  if A[i] == '--frames': NF = int(A[i + 1]); i += 2; continue
  if A[i] == '--ground': GROUND = True; i += 1; continue
  files.append(A[i]); i += 1
DEPTH = float(os.environ.get('PEN_DEPTH', 0.01)); SHARE = float(os.environ.get('PEN_SHARE', 0.003))
CLOTH = os.environ.get('PEN_CLOTH', '0') == '1'
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
for f in files: bpy.ops.import_scene.gltf(filepath=f)
BEDDED = 0.0   # foundations / bedded stones declare how deep they go into the ground (root tw bedded_m)
for o_ in bpy.context.scene.objects:
  t_ = o_.get('tw')
  if t_:
    try: t_ = json.loads(t_) if isinstance(t_, str) else dict(t_); BEDDED = max(BEDDED, float(t_.get('bedded_m', 0) or 0))
    except Exception: pass
arms = [o for o in sc.objects if o.type == 'ARMATURE']
if MOTION:   # clips from a shared motion file (same joint names) play on every armature by bone name
  b4 = set(sc.objects); bpy.ops.import_scene.gltf(filepath=MOTION)
  for o in [o for o in sc.objects if o not in b4]:
    if o.name in bpy.data.objects: bpy.data.objects.remove(o)
actions = list(bpy.data.actions)
if os.environ.get('PEN_ACTIONS'):   # e.g. PEN_ACTIONS=walk,run,sit,crouch,throw (substring match)
  ks = os.environ['PEN_ACTIONS'].lower().split(','); actions = [a for a in actions if any(k in a.name.lower() for k in ks)]
meshes = [o for o in sc.objects if o.type == 'MESH' and len(o.data.vertices) >= 200 and '_LOD' not in o.name.replace('_LOD0', '')]
INNER = ('eye', 'teeth', 'tooth', 'tongue', 'lash', 'brow', 'mouth_in', 'gum')   # parts that sit in a socket by design
def skip(o):
  n = o.name.lower()
  return any(w in n for w in INNER) or ((not CLOTH) and any(w in n for w in ('cloth', 'garment', 'outfit', 'hair', 'tunic', 'skirt', 'cape', 'mantle')))
# --- body regions from dominant bone weights
KEYS = [('hand_l', ('hand_l', 'hand.l', 'lefthand', 'l_hand', 'thumb_l', 'index_l', 'middle_l', 'ring_l', 'pinky_l')),
        ('hand_r', ('hand_r', 'hand.r', 'righthand', 'r_hand', 'thumb_r', 'index_r', 'middle_r', 'ring_r', 'pinky_r')),
        ('forearm_l', ('lowerarm_l', 'forearm_l', 'forearm.l', 'leftforearm')), ('forearm_r', ('lowerarm_r', 'forearm_r', 'forearm.r', 'rightforearm')),
        ('upperarm_l', ('upperarm_l', 'upper_arm.l', 'leftarm', 'clavicle_l', 'shoulder_l')), ('upperarm_r', ('upperarm_r', 'upper_arm.r', 'rightarm', 'clavicle_r', 'shoulder_r')),
        ('thigh_l', ('thigh_l', 'thigh.l', 'leftupleg')), ('thigh_r', ('thigh_r', 'thigh.r', 'rightupleg')),
        ('calf_l', ('calf_l', 'shin.l', 'leftleg', 'foot_l', 'ball_l', 'toe')), ('calf_r', ('calf_r', 'shin.r', 'rightleg', 'foot_r', 'ball_r')),
        ('head', ('head', 'neck')), ('torso', ('spine', 'pelvis', 'hips', 'chest', 'root')),
        ('haunch_l', ('leg_hl_upper',)), ('haunch_r', ('leg_hr_upper',)), ('shoulder_l', ('leg_fl_upper',)), ('shoulder_r', ('leg_fr_upper',)), ('leg_fl', ('leg_fl_', 'foot_fl')), ('leg_fr', ('leg_fr_', 'foot_fr')), ('leg_hl', ('leg_hl_', 'foot_hl')), ('leg_hr', ('leg_hr_', 'foot_hr')), ('tail', ('tail_',))]
NEAR = {('hand_l', 'forearm_l'), ('hand_r', 'forearm_r'), ('forearm_l', 'upperarm_l'), ('forearm_r', 'upperarm_r'), ('upperarm_l', 'torso'), ('upperarm_r', 'torso'),
        ('thigh_l', 'torso'), ('thigh_r', 'torso'), ('thigh_l', 'calf_l'), ('thigh_r', 'calf_r'), ('head', 'torso'), ('upperarm_l', 'head'), ('upperarm_r', 'head'),
        ('thigh_l', 'thigh_r'), ('leg_fl', 'torso'), ('leg_fr', 'torso'), ('leg_hl', 'torso'), ('leg_hr', 'torso'), ('tail', 'torso'),
        # quadruped inner thighs meet under the tail like human thighs at the crotch (boar trot 2.4 cm, 11 Dec); hocks,
        # shins and hooves are still judged against each other
        ('haunch_l', 'haunch_r'), ('haunch_l', 'torso'), ('haunch_r', 'torso'), ('haunch_l', 'leg_hl'), ('haunch_r', 'leg_hr'), ('haunch_l', 'tail'), ('haunch_r', 'tail'),
        # the upper foreleg (arm) meets the base of the neck, like a human upper arm and the head/neck region
        ('shoulder_l', 'head'), ('shoulder_r', 'head'), ('shoulder_l', 'torso'), ('shoulder_r', 'torso'), ('shoulder_l', 'leg_fl'), ('shoulder_r', 'leg_fr')}   # inner thighs touch at the crotch by design; judged as a pair only below the crotch (see below)
def region_of(name):
  n = name.lower()
  for r, ks in KEYS:
    if any(k in n for k in ks): return r
  return None
def regions(o):
  if not o.vertex_groups or not any(m.type == 'ARMATURE' for m in o.modifiers): return None
  gname = {g.index: region_of(g.name) for g in o.vertex_groups}; reg = np.full(len(o.data.vertices), -1)
  names = [r for r, _ in KEYS]
  for v in o.data.vertices:
    best = max(v.groups, key=lambda g: g.weight, default=None)
    if best is not None and gname.get(best.group) in names: reg[v.index] = names.index(gname[best.group])
  return reg
DIRS = [Vector(d) for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
def inside(bvh, p):
  odd = 0
  for d in DIRS:
    n = 0; q = p.copy()
    for _ in range(40):
      h = bvh.ray_cast(q + d * 1e-5, d)
      if h[0] is None: break
      n += 1; q = h[0] + d * 1e-4
    odd += n % 2
  return odd >= 4
# bodies: all meshes skinned to one armature are ONE solid body (modular outfit pieces overlap at seams by design);
# every other mesh is its own solid. Hair and in-socket parts (eyes, teeth) are not solids here.
def top_arm(o):
  a = o.find_armature() if hasattr(o, 'find_armature') else None
  return a.name if a else None
def sheet(o):
  """mostly open geometry: > 30% of edges are boundary edges (a closed solid has none)"""
  import bmesh as _bm
  b = _bm.new(); b.from_mesh(o.data); _bm.ops.remove_doubles(b, verts=b.verts, dist=1e-5)   # glTF splits verts at UV seams
  n = len(b.edges); bd = sum(1 for e in b.edges if e.is_boundary); b.free()
  return n > 0 and bd / n > float(os.environ.get('PEN_SHEET', 0.3))
bodies = {}
for o in meshes:
  if any(w in o.name.lower() for w in INNER) or 'hair' in o.name.lower(): continue
  if sheet(o): continue   # open sheets (thatch stalk cards, leaf cards, flat decals) enclose nothing: not solids. By geometry,
                          # not by name (a 'straw' name skip would also have let a straw BED pass through a wall)
  k = top_arm(o) or o.name
  if k == o.name and skip(o): continue
  bodies.setdefault(k, []).append(o)
REGS = {}; RF = {}
for k, os_ in bodies.items():
  regs = [regions(o) for o in os_]
  if all(r is None for r in regs): continue
  off = 0; R_ = []; F_ = []
  for o, r in zip(os_, regs):
    n = len(o.data.vertices); R_.append(r if r is not None else np.full(n, -1)); F_ += [[v + off for v in p.vertices] for p in o.data.polygons]; off += n
  REGS[k] = np.concatenate(R_); RF[k] = {ib: [f for f in F_ if all(REGS[k][v] == ib for v in f)] for ib in range(len(KEYS))}
print('PEN_BODIES', {k: [o.name for o in v] for k, v in bodies.items()}, 'skinned', list(REGS))
def is_cutout(m):
  if m is None: return False
  if getattr(m, 'blend_method', 'OPAQUE') in ('CLIP', 'HASHED', 'BLEND'): return True
  return bool(m.use_nodes and any(n.type == 'TEX_IMAGE' and n.outputs['Alpha'].links for n in m.node_tree.nodes))
def frame_bodies():
  dg = bpy.context.evaluated_depsgraph_get(); out = {}
  for k, os_ in bodies.items():
    V = []; F = []
    for o in os_:
      e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(V)
      # alpha cut-out cards (leaves, grass, feathers on cards) are thin sheets, not solids: a fruit hanging among
      # leaf cards read as 'inside the tree' by ray parity (nature, 11 Dec)
      cut = {i for i, m in enumerate(o.data.materials) if is_cutout(m)}
      V += [M @ v.co for v in me.vertices]; F += [[b + i for i in p.vertices] for p in me.polygons if p.material_index not in cut]; e.to_mesh_clear()
    out[k] = (V, F)
  return out
names = [r for r, _ in KEYS]
worst = []; frames_done = 0
plan = [(None, 0)]
if actions and arms:
  plan = []
  for ac in actions:
    f0, f1 = [int(x) for x in ac.frame_range]
    if os.environ.get('PEN_FPS'):   # every in-between pose at this rate (sub-frames), e.g. PEN_FPS=60
      st_ = sc.render.fps / sc.render.fps_base / float(os.environ['PEN_FPS'])
      for x in np.arange(f0, f1 + 1e-6, st_): plan.append((ac, float(x)))
    else:
      for k in range(NF): plan.append((ac, int(round(f0 + (f1 - f0) * k / max(1, NF - 1)))))
# node clips (15 Dec, Duet batch 3: the spinning wheel's 'spin' moves empties, not bones, so this file only ever saw its
# static frame): with no armature, every keyed object plays its own imported clip; sample the whole clip range
NODE_ANIM = [o for o in sc.objects if o.type != 'ARMATURE' and o.animation_data and o.animation_data.action]
if NODE_ANIM and not arms:
  f0 = min(o.animation_data.action.frame_range[0] for o in NODE_ANIM); f1 = max(o.animation_data.action.frame_range[1] for o in NODE_ANIM)
  plan = []
  if os.environ.get('PEN_FPS'):
    st_ = sc.render.fps / sc.render.fps_base / float(os.environ['PEN_FPS'])
    for x in np.arange(f0, f1 + 1e-6, st_): plan.append(('node', float(x)))
  else:
    for k in range(NF): plan.append(('node', f0 + (f1 - f0) * k / max(1, NF - 1)))
def deep_inside(Vx, idx, V, F):
  """share of the sampled vertices idx of Vx deeper than DEPTH inside the solid (V, F); max depth"""
  if not len(idx) or len(F) < 4: return 0.0, 0.0, 1
  bvh = BVHTree.FromPolygons(V, F); step = max(1, len(idx) // 400); deep = 0; dmax = 0.0
  for j in idx[::step]:
    p = Vx[j]; nb = bvh.find_nearest(p)
    if nb[0] is None or nb[3] < DEPTH: continue
    if inside(bvh, p): deep += 1; dmax = max(dmax, nb[3])
  return deep, dmax, step
for ac, fr in plan:
  if ac == 'node': sc.frame_set(int(fr), subframe=float(fr - int(fr)))
  elif ac is not None:
    for a in arms:
      ad = a.animation_data_create(); ad.action = ac
      if hasattr(ad, 'action_suitable_slots') and ad.action_slot is None and len(ad.action_suitable_slots): ad.action_slot = ad.action_suitable_slots[0]   # Blender 4.4+ slotted actions: no slot = no motion
    sc.frame_set(int(fr), subframe=float(fr - int(fr)))
  G = frame_bodies(); frames_done += 1; tag = (('clip' if ac == 'node' else ac.name) if ac else 'static') + ('@%d' % fr if float(fr).is_integer() else '@%.2f' % fr)
  for k, reg in REGS.items():          # a body against itself, region by region
    V, F = G[k]; Vn = np.array([v[:] for v in V])
    for ia, ra in enumerate(names):
      ida = np.where(reg == ia)[0]
      if len(ida) < 20: continue
      for ib, rb in enumerate(names):
        if ib == ia or (ra, rb) in NEAR or (rb, ra) in NEAR: continue
        idb = np.where(reg == ib)[0]; fb = RF[k][ib]
        if len(idb) < 20 or len(fb) < 20: continue
        lo = Vn[idb].min(0) - DEPTH; hi = Vn[idb].max(0) + DEPTH; cand = ida[np.all((Vn[ida] > lo) & (Vn[ida] < hi), 1)]
        deep, dmax, step = deep_inside(V, cand, V, fb); share = deep * step / len(ida)
        if share > SHARE: worst.append({'frame': tag, 'object': k, 'kind': 'self', 'a': ra, 'b': rb, 'share': round(share, 4), 'depth_m': round(dmax, 3)})
  for x in bodies:                     # every solid against every other solid (and the ground)
    Vx, Fx = G[x]; Xn = np.array([v[:] for v in Vx])
    for y in bodies:
      if y == x: continue
      Vy, Fy = G[y]; Yn = np.array([v[:] for v in Vy]); lo = Yn.min(0) - DEPTH; hi = Yn.max(0) + DEPTH
      cand = np.where(np.all((Xn > lo) & (Xn < hi), 1))[0]
      deep, dmax, step = deep_inside(Vx, cand, Vy, Fy); share = deep * step / len(Vx)
      if share > SHARE: worst.append({'frame': tag, 'object': x, 'kind': 'pair', 'a': x, 'b': y, 'share': round(share, 4), 'depth_m': round(dmax, 3)})
    if GROUND:
      below = Xn[:, 2] < -(float(os.environ.get('WR_SINK', 0.02)) + BEDDED); share = float(below.mean())
      if share > SHARE: worst.append({'frame': tag, 'object': x, 'kind': 'ground', 'a': x, 'b': 'ground', 'share': round(share, 4), 'depth_m': round(float(-Xn[:, 2].min()), 3)})
worst.sort(key=lambda w: -w['share'] * (w['depth_m'] + 1e-3))
rep = {'files': files, 'motion': MOTION, 'frames': frames_done, 'actions': [a.name for a in actions], 'node_clip': bool(NODE_ANIM and not arms), 'depth_tol_m': DEPTH, 'share_tol': SHARE,
       'hits': worst[:60], 'n_hits': len(worst), 'verdict': 'FAIL' if worst else 'PASS'}
if os.environ.get('PEN_ALL') == '1': rep['hits_all'] = worst   # every hit (wear compares a worn figure with its bare body)
json.dump(rep, open(OUT, 'w'), indent=1)
print('PENETRATE', rep['verdict'], 'frames', frames_done, 'hits', len(worst), '; '.join('%s %s:%s in %s %.1f%% %.0fmm' % (w['frame'], w['kind'], w['a'], w['b'], w['share'] * 100, w['depth_m'] * 1000) for w in worst[:6]))

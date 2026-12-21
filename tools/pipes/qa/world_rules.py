# Real-world rules suite (owner 11 Dec 17:30: "a person cannot walk through a wall or any solid, and many actual
# world scenarios"). One shared runner every pipeline (and later the game world) must pass. Rules:
#   solids   : nothing passes through anything, in any pose or motion frame (qa/penetrate.py, ground included)
#   rest     : a placed thing rests ON its support: lowest point within WR_FLOAT (1 cm) above the ground and not
#              sunk deeper than WR_SINK (2 cm; bedded stones/posts declare "bedded" in extras or WR_SINK)
#   stable   : under gravity it stays put: its centre of mass lies over its contact footprint, with a tip angle of
#              at least WR_TIP (4 deg) (a pot that would topple, a chair on two legs, a figure leaning off its feet fail)
#   enclose  : buildings: walls stop a walker (no gap a 0.3 m body fits through except doorways), doors must open
#              before anyone passes, a 1.75 m person can walk in (qa/usable.py)
#   contain  : containers hold their liquid/contents when upright (qa/use_props.py container/bag)
#   grounded : resting parts touch the ground as a viewer stands the glb, nothing floats, no dish on a point (qa/grounded.py)
#   planted  : whatever says it is planted (extras planted_m, socketed stones/posts) really is: deep enough to stand,
#              packed, upright, light enough for its era to raise, strong enough not to snap raising it (qa/planted.py)
# Runs in Blender:  blender -b -P world_rules.py -- OUT.json FILE.glb KIND [--motion M.glb]
#   KIND = item | container | figure | building | wall   (figure: solids over all motion frames, rest+stable in an idle
#   clip; wall: hung on a wall plane, judged by 'hang' instead of floor rest/stable)
# Game files that are meshopt-packed are unpacked first with qa/unpack.mjs (UNPACK env = node command prefix).
import bpy, sys, os, json, math, subprocess, tempfile
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
A = sys.argv[sys.argv.index('--') + 1:]; OUT, G, KIND = A[0], A[1], A[2]
MOTION = A[A.index('--motion') + 1] if '--motion' in A else None
FLOAT = float(os.environ.get('WR_FLOAT', 0.01)); SINK = float(os.environ.get('WR_SINK', 0.02)); TIP = float(os.environ.get('WR_TIP', 4.0))
BL = os.environ.get('BLENDER_CMD', sys.executable if 'blender' in os.path.basename(sys.executable).lower() else 'blender')
rep = {'file': G, 'kind': KIND, 'rules': {}}
def plain(g):
  """Blender can't read EXT_meshopt_compression: unpack to a temp copy when needed"""
  import struct
  with open(g, 'rb') as f_: f_.read(12); jl = struct.unpack('<I', f_.read(4))[0]; f_.read(4); b = f_.read(jl)   # whole JSON chunk
  if b'EXT_meshopt_compression' not in b and b'KHR_mesh_quantization' not in b: return g
  o = os.path.join(tempfile.mkdtemp(), os.path.basename(g)); import shutil; nd = shutil.which('node') or '/opt/node22/bin/node'
  cmd = os.environ.get('UNPACK', nd + ' unpack.mjs').split() + [os.path.abspath(g), o]
  subprocess.run(cmd, check=True, cwd=os.environ.get('UNPACK_CWD', '/tmp/gt'), capture_output=True); return o
G = os.path.abspath(plain(G)); MOTION = os.path.abspath(plain(MOTION)) if MOTION else None
def run(script, args):
  r = subprocess.run([BL, '-b', '-P', os.path.join(HERE, script), '--'] + args, capture_output=True, text=True, timeout=3600)
  return ('\n'.join(l for l in r.stdout.splitlines() if l.split(' ')[0].isupper() and len(l.split(' ')[0]) > 3) + '\n' + r.stderr[-800:])[-2000:]
# --- solids (separate process: it poses armatures)
pj = OUT + '.penetrate.json'
log = run('penetrate.py', [pj, G] + ([] if KIND == 'wall' else ['--ground']) + (['--motion', MOTION] if MOTION else []))
try: pr = json.load(open(pj)); rep['rules']['solids'] = {'verdict': pr['verdict'], 'frames': pr['frames'], 'worst': pr['hits'][:5]}
except Exception as e: rep['rules']['solids'] = {'verdict': 'ERROR', 'log': log[-400:]}
# --- rest + stable (rest pose, LOD0 only)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=G); sc = bpy.context.scene
for o in sc.objects:
  if o.type == 'ARMATURE' and o.animation_data: o.animation_data.action = None
POSE = 'rest'
if KIND == 'figure':   # nobody stands in the bind (T) pose: judge rest + stable in an idle clip (people thread 11 Dec)
  if MOTION:
    b4 = set(sc.objects); bpy.ops.import_scene.gltf(filepath=MOTION)
    for o in [o for o in sc.objects if o not in b4]: bpy.data.objects.remove(o)
  idle = sorted([a for a in bpy.data.actions if 'idle' in a.name.lower()], key=lambda a: (a.name.lower() != 'idle_loop', 'loop' not in a.name.lower(), len(a.name)))
  if idle:
    for o in sc.objects:
      if o.type == 'ARMATURE':
        ad = o.animation_data_create(); ad.action = idle[0]
        if hasattr(ad, 'action_suitable_slots') and ad.action_slot is None and len(ad.action_suitable_slots): ad.action_slot = ad.action_suitable_slots[0]
    sc.frame_set(int(idle[0].frame_range[0])); POSE = idle[0].name
  else: sc.frame_set(0)
else: sc.frame_set(0)
dg = bpy.context.evaluated_depsgraph_get(); rep['pose'] = POSE
def lod0(o):
  while o:
    if '_LOD' in o.name: return o.name.rsplit('_LOD', 1)[1][:1] == '0'
    o = o.parent
  return True
V = []; T = []; extras = {}; OBJ_SPAN = []   # (first vert, end vert, end tri, declared mass)
CUT_ONLY = []   # all-cut-out meshes; judged only when nothing else is left (12 Dec nature: a grass tuft, willow or
                # periwinkle scan has ONE alpha atlas for leaves AND stems, so skipping it left no mesh -> crash)
for _pass in (0, 1):
 if _pass == 1 and (V or not CUT_ONLY): break
 for o in (sc.objects if _pass == 0 else CUT_ONLY):
   if o.get('tw'):
     _b = extras.get('bedded_m', 0); extras.update(json.loads(o['tw']) if isinstance(o['tw'], str) else dict(o['tw']))
     extras['bedded_m'] = max(float(_b or 0), float(extras.get('bedded_m') or 0))   # 12 Dec buildings: a furnished house's items (bedded_m 0) overwrote the building's 0.26 m foundations -> 'sunk 250 mm'
   if o.type != 'MESH' or not lod0(o) or len(o.data.vertices) < 8: continue
   if KIND == 'figure' and len(o.data.vertices) < 200: continue   # rigged glbs carry a stray Icosphere helper
   def cutout_(m):   # alpha-cut cards/shells (fur shells, leaf cards) have no volume: kept out of the centre of mass
     if m is None: return False
     # the glTF importer marks EVERY material HASHED (skin too): only an alpha texture actually wired in counts
     # (12 Dec: and only into the BSDF's Alpha: craft.py's sheen map feeds a texture alpha into Specular IOR Level, which
     # made every item with a sheen map read as all cut-out cards, leaving no mesh to judge)
     return bool(m.use_nodes and any(n.type == 'BSDF_PRINCIPLED' and n.inputs['Alpha'].is_linked for n in m.node_tree.nodes))
   if _pass == 0 and o.material_slots and all(cutout_(ms.material) for ms in o.material_slots): CUT_ONLY.append(o); continue   # a worn fur cap's 10 fur shells moved a figure's COM 5 deg
   e = o.evaluated_get(dg); me = e.to_mesh(); M = o.matrix_world; b = len(V)
   V += [(M @ v.co)[:] for v in me.vertices]; me.calc_loop_triangles(); T += [[b + i for i in t.vertices] for t in me.loop_triangles]; e.to_mesh_clear()
   try: tw_o = json.loads(o['tw']) if isinstance(o.get('tw'), str) else dict(o.get('tw') or {})
   except Exception: tw_o = {}
   OBJ_SPAN.append((b, len(V), len(T), tw_o.get('mass_kg')))
V = np.array(V, np.float64); T = np.array(T)
zmin = float(V[:, 2].min()); sink_ok = SINK + (float(extras.get('bedded_m', 0)) if isinstance(extras, dict) else 0)
if sink_ok > SINK and rep['rules'].get('solids', {}).get('verdict') == 'FAIL':   # a declared bedded/planted foot is meant to be in the ground
  hs_ = [h for h in pr.get('hits', []) if not (h.get('kind') == 'ground' and h.get('depth_m', 1) <= sink_ok + 0.005)]
  rep['rules']['solids'] = {'verdict': 'FAIL' if hs_ else 'PASS', 'frames': pr['frames'], 'worst': hs_[:5], 'bedded_m': round(sink_ok - SINK, 3)}
iss = []
if zmin > FLOAT: iss.append('floats %.0f mm above the ground' % (zmin * 1000))
if zmin < -sink_ok: iss.append('sunk %.0f mm into the ground' % (-zmin * 1000))
rep['rules']['rest'] = {'lowest_m': round(zmin, 4), 'issues': iss, 'verdict': 'FAIL' if iss else 'PASS'}
# centre of mass: solid (signed tetra) centroid, falling back to the area centroid for open shells
a_, b_, c_ = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]; vol6 = np.einsum('ij,ij->i', a_, np.cross(b_, c_))
if abs(vol6.sum()) > 1e-9 and abs(vol6.sum()) / (np.abs(vol6).sum() + 1e-12) > 0.5: com = ((a_ + b_ + c_) * vol6[:, None]).sum(0) / (4 * vol6.sum())
else:
  ar = np.linalg.norm(np.cross(b_ - a_, c_ - a_), axis=1); com = ((a_ + b_ + c_) / 3 * ar[:, None]).sum(0) / ar.sum()
# objects that declare their real mass (tw.mass_kg: a loaded pack is ~5 kg, not 20 L of flesh) weigh that much; the rest
# weigh 1000 kg/m3 of their closed volume (a backpack box counted as flesh tipped a figure over backwards)
if any(m_ is not None for _, _, _, m_ in OBJ_SPAN):
  t0 = 0; acc = np.zeros(3); mt = 0.0
  for v0, v1, t1, m_ in OBJ_SPAN:
    a2, b2, c2 = V[T[t0:t1, 0]], V[T[t0:t1, 1]], V[T[t0:t1, 2]]; v6 = np.einsum('ij,ij->i', a2, np.cross(b2, c2)); t0 = t1
    vol = v6.sum() / 6.0
    if abs(vol) < 1e-9: continue
    c_ = ((a2 + b2 + c2) * v6[:, None]).sum(0) / (4 * v6.sum()); m2 = float(m_) if m_ is not None else abs(vol) * 1000.0
    acc += c_ * m2; mt += m2
  if mt > 0: com = acc / mt
foot = V[V[:, 2] < max(zmin, 0.0) + (0.03 if KIND == 'figure' else 0.01)][:, :2]   # figures: feet/hooves 1-2 cm apart in height (nature); bedded parts below ground don't shrink the contact to a point (buildings)
def hull(P):
  P = sorted(set(map(tuple, np.round(P, 4))))
  if len(P) < 3: return P
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in P:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(P):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]
H = hull(foot); iss = []
if len(H) >= 3:
  # signed distance of the COM ground point to the footprint (positive = inside); tip angle = atan(margin / height)
  c2 = com[:2]; dmin = 1e9; inside = True
  for i in range(len(H)):
    p, q = np.array(H[i]), np.array(H[(i + 1) % len(H)]); e_ = q - p; n_ = np.array([e_[1], -e_[0]]) / (np.linalg.norm(e_) + 1e-12)
    d = float((c2 - p) @ -n_); dmin = min(dmin, d)
    if d < 0: inside = False
  tip = math.degrees(math.atan2(max(dmin, 0), max(com[2] - zmin, 1e-4)))
  if float(extras.get('planted_m', 0) or 0) >= 0.3: pass   # a post set >= 0.3 m into the ground is held by the ground, not by its footprint
  elif not inside: iss.append('centre of mass lies outside its footprint: it would topple')
  elif tip < TIP: iss.append('tips over at %.1f deg (< %.0f): balanced on an edge' % (tip, TIP))
  rep['rules']['stable'] = {'com': [round(x, 3) for x in com], 'tip_deg': round(tip, 1), 'footprint_pts': len(H), 'issues': iss, 'verdict': 'FAIL' if iss else 'PASS'}
else:
  rep['rules']['stable'] = {'com': [round(x, 3) for x in com], 'issues': ['touches the ground at a point or line only'], 'verdict': 'FAIL' if KIND != 'figure' else 'NOTE'}
# settle (owner 12 Dec: things must sit on the ground the way people now do, not look pasted): how far the thing sinks
# into soil/litter before it bears on enough of its underside (qa/settle.py); FAIL = balanced on a point or edge
if KIND in ('item', 'container') and not (isinstance(extras, dict) and (extras.get('rooted') or float(extras.get('planted_m', 0) or 0) >= 0.3)):   # roots/posts hold those
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from settle import settle as _settle
  rep['rules']['settle'] = _settle(V, com, cap=float(os.environ.get('SETTLE_MAX', '0.02')) + (float(extras.get('bedded_m', 0) or 0) if isinstance(extras, dict) else 0))
# stack (owner 12 Dec: stacked wood/rock showed gaps): every loose piece rests on the ground or another piece, carried,
# not merged (qa/stack.py). Joined + decimated finals weld pieces together, so WR_STACK_SRC may name the pre-join glb.
if KIND in ('item', 'container') and (os.environ.get('WR_STACK_SRC') or (isinstance(extras, dict) and extras.get('stack'))):   # loose piles only (tw.stack or a pre-join source): built things (furniture, bikes, buildings) have designed joints and overlaps
  try:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import stack as _stack
    src_ = os.environ.get('WR_STACK_SRC')
    if src_ and os.path.exists(src_):
      b4_ = set(sc.objects); bpy.ops.import_scene.gltf(filepath=plain(src_)); objs_ = [o for o in sc.objects if o not in b4_]
    else: objs_ = list(sc.objects)
    objs_ = [o for o in objs_ if o.type == 'MESH' and lod0(o) and len(o.data.vertices) >= 8]
    rep['rules']['stack'] = _stack.check(objs_)
  except Exception as e: rep['rules']['stack'] = {'verdict': 'ERROR', 'issues': [repr(e)[:120]]}
# held aloft (highward thread 11 Dec): a thing that floats by a checked physical cause (tw.held_by: 'buoyancy' =
# vacuum-cell or gas lift that its pipeline's physics gate proved carries it with margin) is not judged as resting on
# the ground: rest/stable become NOTE. Anything else that floats still FAILS.
HB = extras.get('held_by') if isinstance(extras, dict) else None
if HB == 'swim' and extras.get('held_by_checked') and rep['rules'].get('solids', {}).get('verdict') == 'FAIL':   # fish (nature 13 Dec): they swim mid-water, the ground is not under them
  hs_ = [h for h in pr.get('hits', []) if h.get('kind') != 'ground']
  rep['rules']['solids'] = {'verdict': 'FAIL' if hs_ else 'PASS', 'frames': pr['frames'], 'worst': hs_[:5], 'ground_ignored': 'swims'}
if HB in ('buoyancy', 'water', 'swim') and extras.get('held_by_checked'):   # 'water': a boat whose fit proved it floats upright (vehicles/stability.py); the game floats it at tw.draft_m
  for k_ in [k for k in ('rest', 'stable', 'settle') if k in rep['rules']]:
    if rep['rules'][k_]['verdict'] == 'FAIL': rep['rules'][k_]['verdict'] = 'NOTE'; rep['rules'][k_]['issues'] = ['held aloft by %s (%s)' % (HB, extras.get('held_by_checked'))] + rep['rules'][k_]['issues']
# rooted plants (extras tw.rooted): roots, not the footprint, carry the moment (a 16 m oak 'touches the ground at a
# point' and its crown overhangs the trunk); still fail an absurd lean: COM more than 25% of the height off the base
if isinstance(extras, dict) and extras.get('rooted'):
  # distance of the COM outside the base hull (a patch of several plants has a wide base; one trunk a point)
  hh = max(float(V[:, 2].max() - zmin), 1e-3)
  if len(H) >= 3: off = max(0.0, -dmin)
  else: off = float(np.linalg.norm(com[:2] - foot.mean(0))) if len(foot) else 0.0
  rep['rules']['stable'] = {'rooted': True, 'com': [round(x, 3) for x in com], 'com_outside_base_m': round(off, 3), 'issues': ['leans: centre of mass %.2f m outside the base (> 25%% of the height)' % off] if off > 0.25 * hh else [],
                            'verdict': 'FAIL' if off > 0.25 * hh else 'PASS'}
# wall-hung things (household 11 Dec: pictures, mirrors; root = hook at the origin, tw mount='wall', wall_plane_y):
# no floor rest/stability; instead nothing behind the wall, the back bears on the wall over >= 60% of the width and
# height, and everything hangs below the hook
if KIND == 'wall':
  wy = float(extras.get('wall_plane_y', 0.0)) if isinstance(extras, dict) else 0.0; iss = []
  side = 1.0 if (V[:, 1] - wy).mean() < 0 else -1.0                   # the item sits on the -y side unless built the other way
  behind = float((side * (V[:, 1] - wy)).max())
  if behind > 0.001: iss.append('%.0f mm behind the wall plane' % (behind * 1000))
  back = V[side * (V[:, 1] - wy) > -0.005]
  wx = float(V[:, 0].max() - V[:, 0].min()); hz = float(V[:, 2].max() - V[:, 2].min())
  if len(back) < 3: iss.append('the back never touches the wall')
  else:
    fx = float(back[:, 0].max() - back[:, 0].min()) / max(wx, 1e-4); fz = float(back[:, 2].max() - back[:, 2].min()) / max(hz, 1e-4)
    if min(fx, fz) < 0.6: iss.append('back bears on the wall over only %.0f%% x %.0f%% of its width x height' % (fx * 100, fz * 100))
  if float(V[:, 2].max()) > 0.001: iss.append('reaches %.0f mm above its hook' % (float(V[:, 2].max()) * 1000))
  rep['rules'].pop('rest', None); rep['rules'].pop('stable', None)
  rep['rules']['hang'] = {'behind_wall_mm': round(behind * 1000, 1), 'issues': iss, 'verdict': 'FAIL' if iss else 'PASS'}
# planted (stones thread 12 Dec): 'stable' and 'settle' trust a planted_m >= 0.3 claim; check the claim and the socket
def _tw_(o):
  try: v = o.get('tw'); return json.loads(v) if isinstance(v, str) else (dict(v) if v else {})
  except Exception: return {}
if (isinstance(extras, dict) and float(extras.get('planted_m', 0) or 0) > 0) or any(_tw_(o).get('socketed') or _tw_(o).get('part') == 'standing_stone' for o in sc.objects):
  plj = OUT + '.planted.json'; log = run('planted.py', [plj, G])
  try: p_ = json.load(open(plj)); rep['rules']['planted'] = {'verdict': p_['verdict'], 'issues': p_.get('issues', [])[:8], 'stones': len(p_.get('stones', [])), 'gaps_m': p_.get('gaps_m')}
  except Exception: rep['rules']['planted'] = {'verdict': 'ERROR', 'log': log[-400:]}
# grounded (camp review 21 Dec): what rests at grade must still touch the ground when the glb is stood on its lowest
# point, nothing hangs in the air unsupported, a broad base has no gap all round (qa/grounded.py)
if KIND in ('item', 'container'):
  gj = OUT + '.grounded.json'; log = run('grounded.py', [G, gj])
  try: g_ = json.load(open(gj)); rep['rules']['grounded'] = {'verdict': g_['verdict'], 'issues': g_.get('issues', [])[:8], 'loose': g_.get('loose')}
  except Exception: rep['rules']['grounded'] = {'verdict': 'ERROR', 'log': log[-400:]}
# coincident faces (buildings 11 Dec: black squares at every frame corner): visible coplanar same-facing overlaps
# render black in Cycles and z-fight in the game (qa/coincident.py)
cj = OUT + '.coincident.json'; log = run('coincident.py', [G, cj])
try: c_ = json.load(open(cj)); rep['rules']['surfaces'] = {'verdict': 'PASS' if c_.get('verdict') == 'PASS' else 'FAIL', 'overlaps': c_.get('pairs'), 'worst': c_.get('by_objects', [])[:5], 'issues': ['%d coplanar overlapping face pairs (render black / z-fight)' % c_.get('pairs', 0)] if c_.get('verdict') != 'PASS' else []}
except Exception: rep['rules']['surfaces'] = {'verdict': 'ERROR', 'log': log[-400:]}
# --- buildings and containers reuse their own gates
multi = any(isinstance(json.loads(o['tw']) if isinstance(o.get('tw'), str) else o.get('tw'), dict) and 'storeys' in (json.loads(o['tw']) if isinstance(o['tw'], str) else o['tw']) for o in sc.objects if o.get('tw'))
if KIND == 'building' and multi:   # plan-built houses (buildings/house.py): building_gate walks every storey with every door open, climbs stairs, swings every leaf
  bj = OUT + '.building_gate.json'; log = run('building_gate.py', [G, bj])
  try:
    b = json.load(open(bj)); g = b.get('gates', {}); keys = ('enclosure', 'doors_swing_clear', 'reach_every_room', 'headroom', 'stairs')
    rep['rules']['enclose'] = {'verdict': 'PASS' if all(g.get(k) for k in keys) else 'FAIL', 'detail': {k: g.get(k) for k in keys}, 'via': 'building_gate.py'}
  except Exception: rep['rules']['enclose'] = {'verdict': 'ERROR', 'log': log[-400:]}
elif KIND == 'building':
  uj = OUT + '.usable.json'; log = run('usable.py', [G, uj])
  try: u = json.load(open(uj)); rep['rules']['enclose'] = {'verdict': u.get('verdict', '?'), 'detail': {k: v for k, v in u.items() if k != 'verdict'}}
  except Exception: rep['rules']['enclose'] = {'verdict': 'ERROR', 'log': log[-400:]}
if KIND == 'container':
  cj = OUT + '.contain.json'; log = run('use_props.py', [G, OUT + '.use_bl.glb', os.environ.get('WR_CONTAIN_USE', 'container'), '1000', cj])   # bag: sealed skins hold what is in them, not what is poured in from above
  try: u = json.load(open(cj)); rep['rules']['contain'] = {'verdict': u.get('verdict', '?'), 'holds_l': u.get('holds_l'), 'held_share': u.get('held_share')}
  except Exception: rep['rules']['contain'] = {'verdict': 'ERROR', 'log': log[-400:]}
vs = [r['verdict'] for r in rep['rules'].values()]
rep['verdict'] = 'FAIL' if 'FAIL' in vs or 'ERROR' in vs else 'PASS'
json.dump(rep, open(OUT, 'w'), indent=1)
print('WORLD_RULES', rep['verdict'], KIND, os.path.basename(G), '; '.join('%s %s%s' % (k, r['verdict'], (' (' + '; '.join(r.get('issues', [])) + ')') if r.get('issues') else '') for k, r in rep['rules'].items()))

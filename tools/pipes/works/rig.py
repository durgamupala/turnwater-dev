# Works rig (Blender): drives a works model's moving parts together the way the real machine does and writes the
# motion into the glb as named clips. fit_works.py cut the parts into nodes and swept each one alone against the fixed
# frame; here the parts move coupled (the lantern turns with the pit wheel, the load rises as the drum winds, the
# crosshead follows the crank through the rod) and every step is checked part against frame AND part against part.
#   blender -b -P rig.py -- IN_BL.glb OUT_BL.glb REPORT.json      (OUT may be IN; the glb is patched, not re-exported)
# Clips per form: works/rig.json. Couplings: tw.movers[].couple / rope, tw.links (see forms.py link()).
# Gates (any failure -> verdict FIX, listed in REPORT and in root tw.rig.issues):
#   jam       a part hits the frame or another part (new contacts beyond rest ones; bearings, ropes given way)
#   rod       a rigid link's length changes (> 2 mm): the coupling law or the pins are wrong
#   range     a part goes past its range_deg / travel / path
#   rpm       a driven part turns outside its rpm_work
#   loop      a looping clip does not end where it starts (every part a whole number of turns)
#   gear      ratio != cogs/staves, pitches differ > 15 %, or the pitch circles do not meet at the mesh
#   pivot     a turning part has no axle or pin on its axis, or nothing carries it
#   sheave    a sheave's rope point is not on its rim; lever: the rod eye's sideways miss > 15 mm
#   budget    past RIG_MAX_STEPS a looping clip is checked over its first part only: every turning part must make a
#             whole turn in it; a one-way clip is checked to its end (up to 8x the budget, else this fails)
#   cord      a bow drill: the spindle's rim must move with the bow (thong wrapped once, no slip): |r theta - s| <= 2 mm
#   twist     a pump drill: each cord's free length = its rest length + r x (turns unwound), from the spindle's measured
#             angle (<= 2 mm); the bar hangs on the cords at that length
#   track     a fire plough: the shaft's tip stays in its groove (sideways within the groove, on its floor, inside its ends)
#   momentum  a pump drill: at the bottom of the stroke the turning parts (sum of 1/2 I w^2, I from the built meshes)
#             carry 1.5 x the energy that winds the bar back up (bar weight x stroke + cord drag x turns)
#   palm      a hand drill: the spindle's rim moves with each palm as they rub it (no slip, both ways): |r theta - s| <= 2 mm,
#             from the spindle's measured angle; the palms stay within their run on the stalk (top to a hand's width
#             above the board)
#   socket    a hand drill: the spindle's foot stays in its socket (sideways within the socket's clearance, on its floor)
# A hand drill's clip is written from its 'palms' block (passes, pass_s, slide_m, reset_s): the palms rub back and forth
# while they slide down the stalk, then jump back to the top while it stands still. Two palm nodes (palm_left,
# palm_right: hand targets for the people who use it) are added and animated with them.
# Hand machines also write a morph on a 'wind' part (the pump drill's wound cord): weight 1 = unwound, sunk into the
# spindle, following the turns left on it.
# RIG_MUTATE (tests only): gear_sense | crank_phase | range | cord_slip | flywheel_still | off_groove | tip_wander  -- break one
# coupling on purpose; the gates must catch it.
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector as V3, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import rig_math as RM
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST, REP = a[0], a[1], a[2]
MUT = os.environ.get('RIG_MUTATE', ''); STEP_M = float(os.environ.get('SWEEP_STEP_M', 0.02)); MAX_STEPS = int(os.environ.get('RIG_MAX_STEPS', 2500))
CLIPS_ONLY = os.environ.get('RIG_CLIPS', '')   # comma list: check only these clips (tests)
SPEC = json.load(open(os.environ.get('RIG_JSON') or os.path.join(HERE, 'rig.json')))

j, binc = RM.glb_read(SRC)
root_i = j['scenes'][j.get('scene', 0)]['nodes'][0]; root = j['nodes'][root_i]; rx = root.setdefault('extras', {})
def jl(v): return json.loads(v) if isinstance(v, str) else v
tw = jl(rx.get('tw', '{}')); form = jl(rx.get('works', '{}')).get('form', '')
report = {'form': form, 'clips': [], 'issues': [], 'gates': {}, 'couplings': []}
def done(write):
  if write:
    tw['rig'] = {'clips': [{k: c[k] for k in ('name', 'duration_s', 'loop', 'reverse_of') if k in c} for c in report['clips']], 'couplings': report['couplings'],
                 'verdict': report['verdict'], 'issues': report['issues'][:12]}
    rx['tw'] = json.dumps(tw) if isinstance(rx.get('tw'), str) else tw
    RM.glb_write(DST, j, binc)
  json.dump(report, open(REP, 'w'), indent=1); print('RIG', form, report['verdict'], report['issues'][:6]); sys.exit(0)
MV = {m['name']: m for m in tw.get('movers', [])}; LK = {l['name']: l for l in tw.get('links', [])}
if not MV: report['verdict'] = 'OK'; report['note'] = 'no moving parts'; done(False)
fs = SPEC['forms'].get(form)
if not fs: report['verdict'] = 'FIX'; report['issues'].append('no clips in rig.json for form %s' % form); done(False)

# ---------------------------------------------------------------- nodes: rest world matrices (glTF space)
def node_local(n):
  if 'matrix' in n: m = n['matrix']; return Matrix([m[0:4], m[4:8], m[8:12], m[12:16]]).transposed()
  t = n.get('translation', [0, 0, 0]); r = n.get('rotation', [0, 0, 0, 1]); s = n.get('scale', [1, 1, 1])
  return Matrix.Translation(t) @ Quaternion((r[3], r[0], r[1], r[2])).to_matrix().to_4x4() @ Matrix.Diagonal((s[0], s[1], s[2], 1.0))
parent = {c: i for i, n in enumerate(j['nodes']) for c in n.get('children', [])}
W0 = {}
def world0(i):
  if i not in W0: W0[i] = (world0(parent[i]) if i in parent else Matrix()) @ node_local(j['nodes'][i])
  return W0[i]
for i in range(len(j['nodes'])): world0(i)
ntw = {i: jl(n.get('extras', {}).get('tw')) for i, n in enumerate(j['nodes']) if n.get('extras', {}).get('tw') and i != root_i}
mnodes = {m: [i for i, t in ntw.items() if t.get('mover') == m] for m in MV}
lnodes = {l: [i for i, t in ntw.items() if t.get('link') == l] for l in LK}
def lod0(ix):   # the node checked: LOD0, or the only one
  ix = sorted(ix, key=lambda i: j['nodes'][i]['name']); return next((i for i in ix if 'LOD0' in j['nodes'][i]['name']), ix[0] if ix else None)
moved = {i for v in list(mnodes.values()) + list(lnodes.values()) for i in v}
statics = [i for i, n in enumerate(j['nodes']) if 'mesh' in n and i not in moved]
static_i = lod0(statics)

# ---------------------------------------------------------------- Blender: the same meshes, for contact checks
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); Ci = C.inverted()   # glTF -> Blender
def obj_of(i): return bpy.data.objects.get(j['nodes'][i]['name'])
class Body:
  """a mesh at rest in glTF world space (numpy), posed by a glTF world motion matrix"""
  def __init__(s, i):
    o = obj_of(i); s.i = i; me = o.data; s.name = j['nodes'][i]['name']
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    M = np.array(Ci @ o.matrix_world); s.v = co @ M[:3, :3].T + M[:3, 3]   # rest, glTF world
    s.polys = [tuple(p.vertices) for p in me.polygons]
    s.cen = np.array([[sum(s.v[k][d] for k in p) / len(p) for d in range(3)] for p in s.polys]) if s.polys else np.zeros((0, 3))
    lo, hi = s.v.min(0), s.v.max(0); s.probes = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
  def at(s, M):
    A = np.array(M); return s.v @ A[:3, :3].T + A[:3, 3]
  def bvh(s, M=None):
    v = s.v if M is None else s.at(M); return BVHTree.FromPolygons(v.tolist(), s.polys)
STATIC = Body(static_i); SB = STATIC.bvh()
BOD = {m: Body(lod0(mnodes[m])) for m in MV if mnodes[m]}
for m in MV:
  if m not in BOD: report['issues'].append('mover %s: no node in the model' % m)
RIGID = {l: Body(lod0(lnodes[l])) for l, d in LK.items() if d['kind'] == 'rigid' and lnodes[l]}

# ---------------------------------------------------------------- couplings
V = lambda x: V3(x)
def line_dist(p, c, ax):
  d = p - c; u = ax.normalized(); return (d - u * d.dot(u)).length
def depth(m):
  p = MV[m].get('parent'); return 0 if not p or p not in MV else 1 + depth(p)
def rank(m, seen=()):   # parents and drivers before the parts they carry or drive (a chain crank -> beam -> rod)
  if m in seen: return 0
  ups = [MV[m].get('parent'), (MV[m].get('couple') or {}).get('to')]
  return max([0] + [1 + rank(u, seen + (m,)) for u in ups if u and u in MV])
order = sorted(MV, key=rank)
sense = {}; issues = report['issues']; gates = report['gates']
def gate(name, ok, msg=None):
  g = gates.setdefault(name, {'ok': True, 'fails': []})
  if not ok: g['ok'] = False; g['fails'].append(msg); issues.append('%s: %s' % (name, msg))

def rope_r(m): return MV[m]['rope']['r']
def rope_sense_of(m):
  r = MV[m]['rope']; return RM.rope_sense(tuple(MV[m]['axis_gltf']), tuple(MV[m]['pivot_gltf']), tuple(r['leave_at']), tuple(r['toward_at']))
for m in order:
  if MV[m].get('palms'): report['couplings'].append({'part': m, 'from': 'palms', 'kind': 'palm', 'r': MV[m]['palms']['r']})
  cp = MV[m].get('couple')
  if not cp: continue
  d = cp['to']; dm = MV[d]; mm = MV[m]
  if cp['kind'] == 'gear':
    rd = dm.get('gear_r') or dm.get('brake_r'); rf = mm.get('lantern_r'); nd, nf = dm.get('cogs'), mm.get('staves')
    if nd and nf: gate('gear', abs(cp['ratio'] - nd / nf) <= 0.01 * nd / nf, '%s: ratio %.3f but %d cogs / %d staves' % (m, cp['ratio'], nd, nf))
    pd, pf = 2 * math.pi * rd / nd, 2 * math.pi * rf / nf
    gate('gear', abs(pd / pf - 1) <= 0.15, '%s: cog pitch %.3f m vs stave pitch %.3f m' % (m, pd, pf))
    # the mesh point, from the built parts: driver vertices on its pitch circle nearest follower vertices on its own
    ad, cd, af, cf = V(dm['axis_gltf']), V(dm['pivot_gltf']), V(mm['axis_gltf']), V(mm['pivot_gltf'])
    bd, bf = BOD[d], BOD[m]; tol = 0.6 * max(pd, pf)
    vd = [V3(p) for p in bd.v if abs(line_dist(V3(p), cd, ad) - rd) < tol]; vf = [V3(p) for p in bf.v if abs(line_dist(V3(p), cf, af) - rf) < tol]
    if not vd or not vf: gate('gear', False, '%s: no cogs on a %.2f m circle or no staves on a %.2f m one' % (m, rd, rf)); sense[m] = 1; continue
    kd = KDTree(len(vf))
    for k, p in enumerate(vf): kd.insert(p, k)
    kd.balance(); best = min(((kd.find(p)[2], p, kd.find(p)[0]) for p in vd), key=lambda x: x[0]); M_ = (best[1] + best[2]) / 2
    ed, ef = abs(line_dist(M_, cd, ad) - rd), abs(line_dist(M_, cf, af) - rf)
    gate('gear', best[0] < 0.5 * max(pd, pf) and ed < 0.5 * pd and ef < 0.5 * pf, '%s: pitch circles miss at the mesh (gap %.3f m, off %.3f/%.3f m)' % (m, best[0], ed, ef))
    sense[m] = RM.gear_sense(tuple(ad), tuple(cd), tuple(af), tuple(cf), tuple(M_))
    if MUT == 'gear_sense': sense[m] = -sense[m]
    report['couplings'].append({'part': m, 'from': d, 'kind': 'gear', 'ratio': round(cp['ratio'], 4), 'sense': sense[m], 'mesh_gltf': [round(x, 3) for x in M_]})
  elif cp['kind'] == 'sheave':
    at, to_ = V(cp['at']), V(cp['toward_at'])
    gate('sheave', abs(line_dist(at, V(mm['pivot_gltf']), V(mm['axis_gltf'])) - cp['r']) < 0.02, '%s: rope point off the rim' % m)
    sv = RM.surface_velocity(tuple(mm['axis_gltf']), tuple(mm['pivot_gltf']), tuple(at)); sense[m] = 1 if RM.dot(sv, tuple(to_ - at)) > 0 else -1
    report['couplings'].append({'part': m, 'from': d, 'kind': 'sheave', 'r': cp['r'], 'sense': sense[m]})
  elif cp['kind'] == 'rope':
    report['couplings'].append({'part': m, 'from': d, 'kind': 'rope', 'drum_r': rope_r(d), 'pays_out_sense': rope_sense_of(d), 'sign': cp['sign']})
  elif cp['kind'] == 'slider_crank':
    report['couplings'].append({'part': m, 'from': d, 'kind': 'slider_crank', 'pin_gltf': cp['pin_at']})
  elif cp['kind'] == 'lever':
    report['couplings'].append({'part': m, 'from': d, 'kind': 'lever', 'at_gltf': cp['at']})
  elif cp['kind'] == 'rocker':   # a beam rocked by a crank through a rigid coupler (four-bar crank-rocker)
    gate('rocker', abs(abs(RM.dot(RM.unit(tuple(mm['axis_gltf'])), RM.unit(tuple(dm['axis_gltf'])))) - 1) < 1e-3, '%s: rocker and crank axes not parallel' % m)
    report['couplings'].append({'part': m, 'from': d, 'kind': 'rocker', 'pin_gltf': cp['pin_at'], 'at_gltf': cp['at']})
  elif cp['kind'] == 'belt':   # a flat belt between two pulleys: speed ratio = driver pulley r / follower pulley r; open belt turns both the same way, crossed opposite
    gate('belt', abs(abs(RM.dot(RM.unit(tuple(mm['axis_gltf'])), RM.unit(tuple(dm['axis_gltf'])))) - 1) < 1e-3, '%s: belt pulleys not on parallel shafts' % m)
    gate('belt', abs(cp['ratio'] - cp['r_from'] / cp['r_to']) <= 0.01 * cp['ratio'], '%s: belt ratio %.3f but pulleys %.3f / %.3f m' % (m, cp['ratio'], cp['r_from'], cp['r_to']))
    sense[m] = (1 if RM.dot(tuple(mm['axis_gltf']), tuple(dm['axis_gltf'])) > 0 else -1) * (-1 if cp.get('crossed') else 1)
    if MUT == 'belt_crossed': sense[m] = -sense[m]
    report['couplings'].append({'part': m, 'from': d, 'kind': 'belt', 'ratio': round(cp['ratio'], 4), 'sense': sense[m]})
  elif cp['kind'] == 'cord':   # a spindle turned by a thong wrapped on it: its rim moves with the driver
    sv = RM.surface_velocity(tuple(mm['axis_gltf']), tuple(mm['pivot_gltf']), tuple(cp['at'])); sense[m] = 1 if RM.dot(sv, tuple(RM.unit(dm['axis_gltf']))) > 0 else -1
    report['couplings'].append({'part': m, 'from': d, 'kind': 'cord', 'r': cp['r'], 'sense': sense[m]})
  elif cp['kind'] == 'twist':
    report['couplings'].append({'part': m, 'from': d, 'kind': 'twist', 'r': cp['r'], 'wound_rad': cp['wound_rad'], 'cords': cp['links']})

# path of a slide: legs (Blender metres) -> glTF; a rope-driven slide continues along its rope leg for travel_m
def polyline(m):
  mm = MV[m]; legs = [V3(RM.to_gl(p)) for p in mm.get('path', [])] or [V(mm['axis_gltf']).normalized() * mm.get('travel_m', 0.5)]
  cp = mm.get('couple') or {}
  if cp.get('kind') == 'rope':
    k = cp.get('after_leg', 0); legs = legs[:k] + [legs[min(k, len(legs) - 1)].normalized() * mm['travel_m']]
  return legs
PL = {m: polyline(m) for m in MV if MV[m]['motion'] == 'slide'}
if MUT == 'off_groove':
  for m in PL:
    if MV[m].get('groove'): PL[m] = [Matrix.Rotation(math.radians(10), 3, V3((0, 1, 0))) @ q_ for q_ in PL[m]]
def along(m, s):
  legs = PL[m]; off = V3(); left = s
  if s <= 0: return legs[0].normalized() * s
  for k, q in enumerate(legs):
    if left <= q.length or k == len(legs) - 1: return off + q.normalized() * left
    off = off + q; left -= q.length
def hand_len(m):
  cp = MV[m].get('couple') or {}; return sum(q.length for q in PL[m][:cp.get('after_leg', 0)]) if cp.get('kind') == 'rope' else 0.0

def resolve(qd):
  """driver values (deg for rotates, m for slides) -> every mover's value"""
  q = dict(qd)
  for m in order:
    if MV[m].get('palms'):   # a hand drill: the palms roll the spindle, its rim moving with them (q['palms_s']: m)
      q[m] = math.degrees(q.get('palms_s', 0.0) / MV[m]['palms']['r']); continue
    cp = MV[m].get('couple')
    if not cp: q.setdefault(m, 0.0); continue
    d = cp['to']; dm = MV[d]; th = math.radians(q.get(d, 0.0))
    if cp['kind'] == 'gear': q[m] = sense[m] * cp['ratio'] * q.get(d, 0.0)
    elif cp['kind'] == 'sheave': q[m] = math.degrees(sense[m] * rope_sense_of(d) * rope_r(d) * th / cp['r'])
    elif cp['kind'] == 'rope': q[m] = q.get(m, 0.0) + cp['sign'] * rope_sense_of(d) * rope_r(d) * th
    elif cp['kind'] == 'slider_crank':
      ph = th + (math.pi if MUT == 'crank_phase' else 0.0)
      q[m] = RM.slider_crank(tuple(dm['axis_gltf']), tuple(dm['pivot_gltf']), tuple(cp['pin_at']), tuple(MV[m]['pivot_gltf']), tuple(MV[m]['axis_gltf']), ph) \
             - (RM.slider_crank(tuple(dm['axis_gltf']), tuple(dm['pivot_gltf']), tuple(cp['pin_at']), tuple(MV[m]['pivot_gltf']), tuple(MV[m]['axis_gltf']), math.pi) if MUT == 'crank_phase' else 0.0)
    elif cp['kind'] == 'rocker':
      sg_ = 1.0 if RM.dot(tuple(MV[m]['axis_gltf']), tuple(dm['axis_gltf'])) > 0 else -1.0
      q[m] = sg_ * math.degrees(RM.rocker(tuple(dm['axis_gltf']), tuple(dm['pivot_gltf']), tuple(cp['pin_at']), tuple(MV[m]['pivot_gltf']), tuple(cp['at']), th + (math.pi / 2 if MUT == 'crank_phase' else 0.0)))
    elif cp['kind'] == 'lever': q[m] = RM.lever(tuple(dm['axis_gltf']), tuple(dm['pivot_gltf']), tuple(cp['at']), tuple(MV[m]['axis_gltf']), th)[0]
    elif cp['kind'] == 'belt': q[m] = sense[m] * cp['ratio'] * q.get(d, 0.0)
    elif cp['kind'] == 'cord': q[m] = math.degrees(sense[m] * q.get(d, 0.0) / cp['r']) * (0.6 if MUT == 'cord_slip' else 1.0)
    elif cp['kind'] == 'twist': q[m] = twist_drop(m, th)
  if MUT == 'flywheel_still':   # the flywheel loose on its spindle: it stays where it is while the spindle turns
    for m in MV:
      if MV[m].get('flywheel') and MV[m].get('parent') in q: q[m] = -q[MV[m]['parent']]
  return q

def twist_len(m, th):
  """a pump drill cord's free length with the spindle at th (rad): rest length + r x the turns unwound off it"""
  cp = MV[m]['couple']; T = cp['wound_rad']; lk = LK[cp['links'][0]]
  return (V(lk['b']['pos_gltf']) - V(lk['a']['pos_gltf'])).length + cp['r'] * (T - abs(T - th))
def twist_drop(m, th):
  """how far the bar hangs down its axis when its cords (bar end a, spindle end b turning with the spindle) are twist_len"""
  cp = MV[m]['couple']; dm = MV[cp['to']]; lk = LK[cp['links'][0]]; u = V(MV[m]['axis_gltf']).normalized()
  c = V(dm['pivot_gltf']); R = Matrix.Rotation(th, 3, V(dm['axis_gltf']).normalized()); b = c + R @ (V(lk['b']['pos_gltf']) - c)
  d = V(lk['a']['pos_gltf']) - b; du = d.dot(u); L = twist_len(m, th)
  return -du + math.sqrt(max(0.0, du * du - d.length_squared + L * L))

def palm_point(m, h):
  """a hand drill's palm height on its axis: h 0 = the top of the run, 1 = its foot"""
  pa = MV[m]['palms']; return V(pa['top']) + (V(pa['low']) - V(pa['top'])) * h
def palm_frame(m):
  """(axis, left, toward): the spindle's axis, the user's left (palm_left's side of the stalk), and from the user
  toward the stalk (horizontal)"""
  pa = MV[m]['palms']; u = V(MV[m]['axis_gltf']).normalized(); f = V(pa['top']) - V(pa['face']); f = (f - u * f.dot(u)).normalized()
  return u, u.cross(f).normalized(), f
def palm_world(m, side, q):
  """where a palm's centre is (glTF world) for the drivers q: on the stalk's side, slid along its tangent with the rim"""
  u, left, _ = palm_frame(m); e = left if side == 'left' else -left; r = MV[m]['palms']['r']
  return palm_point(m, q.get('palms_h', 0.0)) + e * r + u.cross(e) * q.get('palms_s', 0.0)

def motions(q):
  """glTF world motion of every mover (rest world -> posed world), parents first"""
  Mw = {}
  for m in order:
    mm = MV[m]
    if mm['motion'] == 'rotate':
      p = V(mm['pivot_gltf']); own = Matrix.Translation(p) @ Matrix.Rotation(math.radians(q.get(m, 0.0)), 4, V(mm['axis_gltf']).normalized()) @ Matrix.Translation(-p)
      if MUT == 'tip_wander' and mm.get('palms'):   # the hands drift toward the body as they slide down: the stalk leans about the palms and its foot skates
        ph = palm_point(m, q.get('palms_h', 0.0)); side = palm_frame(m)[1]
        own = Matrix.Translation(ph) @ Matrix.Rotation(math.radians(6.0 * max(0.0, min(1.0, q.get('palms_h', 0.0)))), 4, side) @ Matrix.Translation(-ph) @ own
    else:
      cp = mm.get('couple') or {}
      off = V(mm['axis_gltf']).normalized() * q.get(m, 0.0) if cp.get('kind') in ('lever', 'slider_crank') else along(m, q.get(m, 0.0))
      own = Matrix.Translation(off)
    pm = mm.get('parent'); Mw[m] = (Mw[pm] @ own) if pm in Mw else own
  return Mw
def link_world(l, Mw):
  """posed world matrix of a rope / rigid link node (rest world W0 of its node), its length now and at rest"""
  lk = LK[l]; a0 = V(lk['a']['pos_gltf']); b0 = V(lk['b']['pos_gltf'])
  at = (Mw[lk['a']['mover']] @ a0) if lk['a']['mover'] in Mw else a0; bt = (Mw[lk['b']['mover']] @ b0) if lk['b']['mover'] in Mw else b0
  return at, bt, (b0 - a0).length, (bt - at).length
def link_node_world(i, l, Mw):
  at, bt, L0, L = link_world(l, Mw); a0 = V(LK[l]['a']['pos_gltf']); d0 = V(LK[l]['b']['pos_gltf']) - a0
  Rq = Quaternion(RM.quat_between(tuple(d0), tuple(bt - at))).to_matrix().to_4x4()
  W = W0[i]; e = W.to_3x3().inverted() @ d0.normalized(); k = L / max(L0, 1e-9) if LK[l]['kind'] == 'rope' else 1.0
  ax = max(range(3), key=lambda c: abs(e[c])); S = Matrix.Diagonal([k if c == ax else 1.0 for c in range(3)] + [1.0])
  return Matrix.Translation(at) @ Rq @ Matrix.Translation(-a0) @ W @ S

# ---------------------------------------------------------------- pivots: an axle on the axis, and something carrying it
for m, mm in MV.items():
  if mm['motion'] != 'rotate' or not mm.get('journal_r') or m not in BOD: continue
  c, ax, jr = V(mm['pivot_gltf']), V(mm['axis_gltf']).normalized(), mm['journal_r']
  def near(b, r):
    d = b.v - np.array(c); u = np.array(ax); rad = np.linalg.norm(d - np.outer(d @ u, u), axis=1); return int((rad <= r).sum())
  pb = BOD.get(mm.get('parent'))   # an axle turning with the part, or a fixed pin it turns on (a sheave on its pin)
  own = near(BOD[m], 1.6 * jr) + near(STATIC, 1.6 * jr) + (near(pb, 1.6 * jr) if pb else 0)
  carry = near(STATIC, 3 * jr + 0.03) + (near(pb, 3 * jr + 0.03) if pb else 0)
  gate('pivot', own > 0, '%s: no axle or pin within %.3f m of its axis' % (m, 1.6 * jr)); gate('pivot', carry > 0, '%s: nothing carries its axle' % m)

# ---------------------------------------------------------------- clips
def clip_keys(c):
  if c.get('reverse_of'):
    src = next(x for x in fs['clips'] if x['name'] == c['reverse_of']); k, dur, ease = clip_keys(src)
    return {m: [[dur - t, v] for t, v in reversed(kk)] for m, kk in k.items()}, dur, src.get('ease', False)
  keys = {}
  if c.get('palms'):   # a hand drill: passes of the palms back and forth while they run down the stalk, then back up
    pc = c['palms']; n = int(pc['passes']); ps = float(pc['pass_s']); S = float(pc['slide_m']); T = n * ps
    keys['palms_s'] = [[k * ps, S if k % 2 else 0.0] for k in range(n + 1)] + [[T + float(pc['reset_s']), 0.0]]
    keys['palms_h'] = [[0.0, 0.0], [T, 1.0], [T + float(pc['reset_s']), 0.0]]
  for m, kk in c.get('keys', {}).items():
    out = []
    for t, v in kk:
      if isinstance(v, str) and v.startswith('rope:'): v = math.degrees(float(v[5:]) / (rope_sense_of(m) * rope_r(m)))   # metres paid out -> drum degrees
      if isinstance(v, str) and v.startswith('travel:'):   # whole travels of the part on this drum's rope (+: paid out)
        f_ = next(x for x in MV if (MV[x].get('couple') or {}).get('to') == m and MV[x]['couple']['kind'] == 'rope')
        v = math.degrees(float(v[7:]) * PL[f_][-1].length / (rope_sense_of(m) * rope_r(m)))
      if isinstance(v, str) and v.startswith('twist:'):   # a pump drill spindle: K x the turns wound on its cords
        f_ = next(x for x in MV if (MV[x].get('couple') or {}).get('to') == m and MV[x]['couple']['kind'] == 'twist')
        v = math.degrees(float(v[6:]) * MV[f_]['couple']['wound_rad'])
      if isinstance(v, str) and v.startswith('stroke:'): v = float(v[7:]) * sum(q_.length for q_ in PL[m])   # K x a slide's whole path
      out.append([float(t), float(v)])
    keys[m] = out
  return keys, max(kk[-1][0] for kk in keys.values()), c.get('ease', False)
def drivers_at(keys, ease, t):
  return {m: RM.track(kk, t, ease is True or (isinstance(ease, list) and m in ease)) for m, kk in keys.items()}

def bear_ok_faces(m, Mw, cen_world):
  """mask of faces (positions given) lying within the mover's bearing radius of its posed axis"""
  mm = MV[m]
  if mm['motion'] != 'rotate' or not mm.get('journal_r'): return np.zeros(len(cen_world), bool)
  M = Mw.get(m, Matrix()); c = np.array(M @ V(mm['pivot_gltf'])); u = np.array((M.to_3x3() @ V(mm['axis_gltf'])).normalized())
  d = cen_world - c; rad = np.linalg.norm(d - np.outer(d @ u, u), axis=1); return rad <= 1.6 * mm['journal_r']
def in_regs(P, regs):
  ok = np.zeros(len(P), bool)
  for r in regs:
    if 'cyl' in r:
      a0, a1 = np.array(r['cyl'][0]), np.array(r['cyl'][1]); ax = a1 - a0; L = np.linalg.norm(ax); u = ax / max(L, 1e-9); d = P - a0; t = d @ u
      ok |= (t >= -1e-4) & (t <= L + 1e-4) & (np.linalg.norm(d - np.outer(t, u), axis=1) <= r['r'])
    else:
      lo, hi = np.array(r['box'][0]), np.array(r['box'][1]); ok |= np.all((P >= lo) & (P <= hi), axis=1)
  return ok
FLEX = {m: set(np.nonzero(in_regs(STATIC.cen, MV[m]['flex_gltf']))[0].tolist()) if MV[m].get('flex_gltf') else set() for m in MV}
bodies = [('m', m) for m in BOD] + [('l', l) for l in RIGID]
def body_M(kind, n, Mw):
  if kind == 'm': return Mw[n]
  return link_node_world(RIGID[n].i, n, Mw) @ W0[RIGID[n].i].inverted()
def ends_of(l): return {LK[l]['a']['mover'], LK[l]['b']['mover']} - {None}
def relatives(m1, m2):   # a mover and the part it rides on move as one where they touch (spindle in the body's floor)
  return MV.get(m1, {}).get('parent') == m2 or MV.get(m2, {}).get('parent') == m1

def coupled(m1, m2):
  return (MV[m1].get('couple') or {}).get('to') == m2 or (MV[m2].get('couple') or {}).get('to') == m1
_JM = {}
def joint_mask(n, other):
  """faces of body n (at rest) inside the flex regions of n or the part it is coupled with"""
  if (n, other) not in _JM:
    regs = (MV[n].get('flex_gltf') or []) + (MV[other].get('flex_gltf') or [])
    _JM[(n, other)] = in_regs(BOD[n].cen, regs) if regs and len(BOD[n].cen) else np.zeros(len(BOD[n].cen), bool)
  return _JM[(n, other)]

def contacts(Mw, trees, at_rest=False):
  """{(body, 'static'|body2): set of face keys} beyond the bearings and ropes"""
  out = {}
  BM = {kn: body_M(kn[0], kn[1], Mw) for kn in trees}
  def still(A, B=None):   # no motion relative to each other: nothing new can touch (and touching faces only flicker)
    if at_rest: return False
    R_ = A if B is None else B.inverted() @ A; return max(abs(R_[r][c] - (1.0 if r == c else 0.0)) for r in range(4) for c in range(4)) < 2e-5   # mathutils is float32: a part riding on another carries ~1e-6 noise
  for (k1, n1), (T1, cw1) in trees.items():
    if still(BM[(k1, n1)]): continue
    pairs = T1.overlap(SB)
    if pairs:
      js = {jj for _, jj in pairs}
      if k1 == 'm':
        js -= FLEX[n1]; mask = bear_ok_faces(n1, Mw, STATIC.cen)
        near = {}
        for ii, jj in pairs:
          if jj in js: near.setdefault(jj, []).append(bool(bear_ok_faces(n1, Mw, cw1[ii:ii + 1])[0]))
        js = {jj for jj in js if not mask[jj] and not all(near.get(jj, [False]))}
      out[(n1, 'static')] = js
  keys = list(trees)
  for x in range(len(keys)):
    for y in range(x + 1, len(keys)):
      (k1, n1), (k2, n2) = keys[x], keys[y]
      if k1 == 'l' and n2 in ends_of(n1) or k2 == 'l' and n1 in ends_of(n2): continue   # a rod's own pins
      if still(BM[keys[x]], BM[keys[y]]): continue
      (T1, cw1), (T2, cw2) = trees[keys[x]], trees[keys[y]]; pairs = T1.overlap(T2)
      if not pairs: continue
      ms = [n for k, n in ((k1, n1), (k2, n2)) if k == 'm']
      bm1 = np.zeros(len(cw1), bool); bm2 = np.zeros(len(cw2), bool)
      for n in ms: bm1 |= bear_ok_faces(n, Mw, cw1); bm2 |= bear_ok_faces(n, Mw, cw2)   # journals in their bearings
      if k1 == 'm' and k2 == 'm' and coupled(n1, n2):   # the joint where one part drives the other is flex in both (forms says so)
        bm1 = bm1 | joint_mask(n1, n2); bm2 = bm2 | joint_mask(n2, n1)
      out[(n1, n2)] = {(ii, jj) for ii, jj in pairs if not bm1[ii] and not bm2[jj]}
  return out
def trees_at(Mw):
  t = {}
  for k, n in bodies:
    b = BOD[n] if k == 'm' else RIGID[n]; M = body_M(k, n, Mw); A = np.array(M)
    t[(k, n)] = (b.bvh(M), (b.cen @ A[:3, :3].T + A[:3, 3]) if len(b.cen) else b.cen)
  return t

def check_clip(c, keys, dur, ease):
  rest = contacts(motions(resolve({})), trees_at(motions(resolve({}))), at_rest=True)
  # steps: the fastest point of any moving body moves <= STEP_M between checks
  def probes(Mw): return [np.array(body_M(k, n, Mw)) for k, n in bodies]
  def path_len(ts):
    out = 0.0; prev = None
    for t in ts:
      Mw = motions(resolve(drivers_at(keys, ease, t))); P = []
      for (k, n), A in zip(bodies, probes(Mw)):
        b = BOD[n] if k == 'm' else RIGID[n]; P += [A[:3, :3] @ p + A[:3, 3] for p in b.probes]
      if prev is not None: out = max(out, max(np.linalg.norm(p - q) for p, q in zip(P, prev)))
      prev = P
    return out
  n0 = 400; big = path_len([dur * k / n0 for k in range(n0 + 1)])   # the largest move between coarse samples
  n_f = int(min(60000, max(n0, n0 * big / (STEP_M / 4)))); ts = [dur * k / n_f for k in range(n_f + 1)]
  prev = None; acc = 0.0; steps = []; total = 0.0
  for t in ts:
    Mw = motions(resolve(drivers_at(keys, ease, t))); P = []
    for (k, n), A in zip(bodies, probes(Mw)):
      b = BOD[n] if k == 'm' else RIGID[n]; P += [A[:3, :3] @ p + A[:3, 3] for p in b.probes]
    if prev is not None:
      d = max(np.linalg.norm(p - q) for p, q in zip(P, prev)); acc += d; total += d
      if acc >= STEP_M: steps.append(t); acc = 0.0
    prev = P
  if not steps or steps[-1] < dur: steps.append(dur)
  window = dur
  # a looping clip repeats: past the budget its first part is checked (the budget gate wants every turning part a whole
  # turn in it; cogs and staves are all alike, so each meshing phase recurs every tooth). A one-way clip goes to its end.
  if len(steps) > (MAX_STEPS if c.get('loop') else 8 * MAX_STEPS): steps = steps[:MAX_STEPS if c.get('loop') else 8 * MAX_STEPS]; window = steps[-1]
  jams = []; rodmax = {}; qrange = {}; hand = {}; prev_a = {}; unw = {}
  for t in steps:
    q = resolve(drivers_at(keys, ease, t)); Mw = motions(q)
    hand_step(Mw, hand, prev_a, unw, q)
    for m, v in q.items():
      if m not in MV: continue   # the palms' drivers are not parts
      lo_, hi_ = qrange.get(m, (v, v)); qrange[m] = (min(lo_, v), max(hi_, v))
    for l in LK:
      if LK[l]['kind'] == 'rigid':
        _, _, L0, L = link_world(l, Mw); rodmax[l] = max(rodmax.get(l, 0.0), abs(L - L0))
    tr = trees_at(Mw); cs = contacts(Mw, tr)
    for key, s in cs.items():
      r_ = rest.get(key, set())
      if key[1] == 'static': new = s - r_
      else:   # part against part: a pair counts when neither face touched the other part at rest
        ra, rb = {i for i, _ in r_}, {jj for _, jj in r_}; new = {(i, jj) for i, jj in s if i not in ra and jj not in rb}
      nf = len({i for i, _ in new}) + len({jj for _, jj in new}) if key[1] != 'static' else len(new)
      if nf > 2:
        jams.append('%.2f s: %s hits %s (%d faces)' % (t, key[0], key[1], nf))
        if os.environ.get('RIG_DEBUG') and len(jams) < 6 and key[1] == 'static': print('JAM', t, key, [[round(x, 3) for x in STATIC.cen[f]] for f in list(new)[:6]])
        if os.environ.get('RIG_DEBUG') and len(jams) < 6 and key[1] != 'static':
          c1 = next(v[1] for kk, v in tr.items() if kk[1] == key[0]); c2 = next(v[1] for kk, v in tr.items() if kk[1] == key[1])
          print('JAM', t, key, [([round(x, 3) for x in c1[ii]], [round(x, 3) for x in c2[jj]]) for ii, jj in list(new)[:5]])
  return steps, window, total, jams, rodmax, qrange, hand

def turned_now(m, Mw):
  """signed angle (rad, -pi..pi) a rotate mover's posed matrix has turned about its own axis"""
  mm = MV[m]; a = V(mm['axis_gltf']).normalized(); e = a.cross(V3((1, 0, 0)))
  e = (e if e.length > 0.1 else a.cross(V3((0, 1, 0)))).normalized(); d = Mw[m].to_3x3() @ e
  return math.atan2(e.cross(d).dot(a), e.dot(d))
def hand_step(Mw, hand, prev_a, unw, q=None):
  """cord / twist / track: measured from the posed parts at one step (worst case kept in hand)"""
  def ang(m):   # unwrapped through the clip's steps
    a_ = turned_now(m, Mw)
    if m in prev_a: unw[m] += (a_ - prev_a[m] + math.pi) % (2 * math.pi) - math.pi
    else: unw[m] = a_
    prev_a[m] = a_; return unw[m]
  for m, mm in MV.items():
    cp = mm.get('couple') or {}
    if cp.get('kind') == 'cord':
      dm = MV[cp['to']]; u = V(dm['axis_gltf']).normalized(); s_ = (Mw[cp['to']] @ V(dm['pivot_gltf']) - V(dm['pivot_gltf'])).dot(u)
      hand['cord_slip_m'] = max(hand.get('cord_slip_m', 0.0), abs(sense[m] * cp['r'] * ang(m) - s_))
    if cp.get('kind') == 'twist':
      th = ang(cp['to']); L = twist_len(m, th)
      for l in cp['links']:
        _, _, _, Ln = link_world(l, Mw); hand['twist_off_m'] = max(hand.get('twist_off_m', 0.0), abs(Ln - L))
    if mm.get('palms') and q is not None:
      pa = mm['palms']; hand['palm_slip_m'] = max(hand.get('palm_slip_m', 0.0), abs(pa['r'] * ang(m) - q.get('palms_s', 0.0)))
      h = q.get('palms_h', 0.0); hand['palm_out_m'] = max(hand.get('palm_out_m', 0.0), max(-h, h - 1.0) * (V(pa['top']) - V(pa['low'])).length)
      hand['palm_run_m'] = (V(pa['top']) - V(pa['low'])).length
    if mm.get('socket'):
      sk = mm['socket']; u = (Mw[m].to_3x3() @ V(mm['axis_gltf'])).normalized(); u0 = V(mm['axis_gltf']).normalized()
      d = Mw[m] @ V(mm['tip']) - V(sk['c']); al = d.dot(u0); side = (d - u0 * al).length
      hand['socket_side_m'] = max(hand.get('socket_side_m', 0.0), side - (sk['r'] - mm['tip_r']))
      hand['socket_floor_m'] = max(hand.get('socket_floor_m', 0.0), abs(al))
    if mm.get('groove'):
      g = mm['groove']; a_, b_ = V(g['a']), V(g['b']); Lg = (b_ - a_).length; u = (b_ - a_).normalized(); up = V3((0, 1, 0))
      d = Mw[m] @ V(mm['tip']) - a_; s_ = d.dot(u); h = d.dot(up); side = (d - u * s_ - up * h).length; r = mm['tip_r']
      hand['track_side_m'] = max(hand.get('track_side_m', 0.0), side - (g['w'] / 2 - r))
      hand['track_floor_m'] = max(hand.get('track_floor_m', 0.0), abs(h - r))
      hand['track_end_m'] = max(hand.get('track_end_m', 0.0), r - s_, s_ - (Lg - r))

def omega(m, q0, q1, dt):
  """|w| (rad/s) of mover m between two resolved poses dt apart, from its posed matrices"""
  R0 = motions(q0)[m].to_quaternion(); R1 = motions(q1)[m].to_quaternion(); a_ = R0.rotation_difference(R1).angle % (2 * math.pi)
  return min(a_, 2 * math.pi - a_) / dt   # q and -q are the same turn
def momentum_check(c, keys, ease, dur, rc):
  for m, mm in MV.items():
    mo = mm.get('momentum')
    if not mo: continue
    lift = mo['lift']; n = 400; ts = [dur * k / n for k in range(n + 1)]; qs = [resolve(drivers_at(keys, ease, t)) for t in ts]
    k_ = max(range(len(ts)), key=lambda k: qs[k].get(lift, 0.0)); drop = qs[k_].get(lift, 0.0)
    if drop < 1e-4: continue
    t = min(max(ts[k_], 1e-3), dur - 1e-3); dt = 1e-3; qa, qb = resolve(drivers_at(keys, ease, t - dt / 2)), resolve(drivers_at(keys, ease, t + dt / 2))
    ke = {x: 0.5 * MV[x].get('I_kgm2', 0.0) * omega(x, qa, qb, dt) ** 2 for x in MV if MV[x]['motion'] == 'rotate'}
    T = (MV[lift].get('couple') or {}).get('wound_rad', 0.0); need = MV[lift].get('kg', 0.0) * 9.80665 * drop + mo.get('drag_nm', 0.0) * T
    rc['momentum'] = {'at_s': round(t, 3), 'drop_m': round(drop, 4), 'energy_j': round(sum(ke.values()), 3), 'by_part_j': {x: round(v, 4) for x, v in ke.items() if v > 0},
                      'to_rewind_j': round(need, 3)}
    gate('momentum', sum(ke.values()) >= 1.5 * need, '%s: the turning parts carry %.2f J at the bottom of the stroke, %.2f J winds %s back up (want 1.5 x)'
         % (c['name'], sum(ke.values()), need, lift))

def rates(keys, ease, dur, m):
  """peak and mean (over moving time) |deg/s| of mover m through the clip"""
  n = max(200, int(dur * 100)); vals = [resolve(drivers_at(keys, ease, dur * k / n)).get(m, 0.0) for k in range(n + 1)]
  sp = [abs(b - a) * n / dur for a, b in zip(vals, vals[1:])]; mv_ = [x for x in sp if x > 1e-6]
  return max(sp) if sp else 0.0, (sum(mv_) / len(mv_)) if mv_ else 0.0

ANIMS = []
for c in fs['clips']:
  keys, dur, ease = clip_keys(c)
  if MUT == 'range':
    for m, kk in keys.items():   # every key three times as far (a swing out and back would keep its end at 0)
      for p_ in kk: p_[1] *= 3.0
  loop = c.get('loop', False); rc = {'name': c['name'], 'duration_s': round(dur, 3), 'loop': loop}
  if c.get('reverse_of'): rc['reverse_of'] = c['reverse_of']
  q0 = resolve(drivers_at(keys, ease, 0.0)); q1 = resolve(drivers_at(keys, ease, dur))
  if loop:
    for m in MV:
      d_ = q1.get(m, 0) - q0.get(m, 0)
      ok = (abs(d_ / 360 - round(d_ / 360)) < 1e-4) if MV[m]['motion'] == 'rotate' else abs(d_) < 1e-4
      gate('loop', ok, '%s: %s ends %.3f %s from where it starts' % (c['name'], m, d_, 'deg' if MV[m]['motion'] == 'rotate' else 'm'))
  for m, mm in MV.items():
    if mm.get('rpm_work'):
      pk, mean = rates(keys, ease, dur, m)
      if mean > 0: gate('rpm', mm['rpm_work'][0] * 0.9 <= mean / 6 and pk / 6 <= mm['rpm_work'][1] * 1.1,
                        '%s: %s turns at %.1f rpm (peak %.1f), works at %s' % (c['name'], m, mean / 6, pk / 6, mm['rpm_work']))
      rc.setdefault('rpm', {})[m] = round(mean / 6, 2)
  if CLIPS_ONLY and c['name'] not in CLIPS_ONLY.split(','): report['clips'].append(rc); ANIMS.append((c, keys, dur, ease)); continue
  steps, window, total, jams, rodmax, qrange, hand = check_clip(c, keys, dur, ease)
  rc.update({'checked_steps': len(steps), 'checked_s': round(window, 3), 'step_m': STEP_M, 'jams': jams[:8]})
  if hand: rc['hand'] = {k: round(v, 5) for k, v in hand.items()}
  if 'cord_slip_m' in hand: gate('cord', hand['cord_slip_m'] <= 0.002, '%s: the thong slips %.1f mm on the spindle' % (c['name'], hand['cord_slip_m'] * 1000))
  if 'twist_off_m' in hand: gate('twist', hand['twist_off_m'] <= 0.002, '%s: a cord is %.1f mm off its wound length' % (c['name'], hand['twist_off_m'] * 1000))
  if 'track_side_m' in hand:
    gate('track', hand['track_side_m'] <= 0.001 and hand['track_floor_m'] <= 0.002 and hand['track_end_m'] <= 0.001,
         '%s: the tip leaves its groove (%.1f mm sideways, %.1f mm off the floor, %.1f mm past an end)'
         % (c['name'], 1000 * max(0, hand['track_side_m']), 1000 * hand['track_floor_m'], 1000 * max(0, hand['track_end_m'])))
  if 'palm_slip_m' in hand:
    gate('palm', hand['palm_slip_m'] <= 0.002 and hand['palm_out_m'] <= 0.001,
         '%s: the palms slip %.1f mm on the stalk or run %.1f mm past their run' % (c['name'], hand['palm_slip_m'] * 1000, hand['palm_out_m'] * 1000))
  if 'socket_side_m' in hand:
    gate('socket', hand['socket_side_m'] <= 0.001 and hand['socket_floor_m'] <= 0.002,
         '%s: the spindle\'s foot leaves its socket (%.1f mm sideways past its clearance, %.1f mm off the floor)'
         % (c['name'], 1000 * max(0, hand['socket_side_m']), 1000 * hand['socket_floor_m']))
  momentum_check(c, keys, ease, dur, rc)
  if window < dur - 1e-6: rc['note'] = 'checked the first %.1f s of %.1f s (step budget)' % (window, dur)
  if window < dur - 1e-6:
    for m, (lo_, hi_) in qrange.items():
      if MV[m]['motion'] == 'rotate' and hi_ - lo_ > 1e-3:
        gate('budget', loop and hi_ - lo_ >= 359.9, '%s: only %.0f deg of %s checked in the step budget' % (c['name'], hi_ - lo_, m))
    if not loop: gate('budget', False, '%s: one-way clip checked only to %.1f s of %.1f s' % (c['name'], window, dur))
  for j_ in jams[:3]: gate('jam', False, '%s: %s' % (c['name'], j_))
  gates.setdefault('jam', {'ok': True, 'fails': []})
  for l, dl in rodmax.items():
    rc.setdefault('rod_length_change_m', {})[l] = round(dl, 5); gate('rod', dl <= 0.002, '%s: %s length changes %.1f mm' % (c['name'], l, dl * 1000))
  for m, (lo_, hi_) in qrange.items():
    mm = MV[m]; rc.setdefault('range', {})[m] = [round(lo_, 4), round(hi_, 4)]
    if mm['motion'] == 'rotate' and mm.get('range_deg'):
      r0, r1 = mm['range_deg']; gate('range', r0 - 0.5 <= lo_ and hi_ <= r1 + 0.5, '%s: %s turns %.1f..%.1f deg, range %s' % (c['name'], m, lo_, hi_, mm['range_deg']))
    elif mm['motion'] == 'slide':
      cp = mm.get('couple') or {}
      if cp.get('kind') in ('lever', 'slider_crank'):
        offs = [V3(RM.to_gl(p)) for p in mm.get('path', [])]; pts = [V3()]
        for o_ in offs: pts.append(pts[-1] + o_)
        u = V(mm['axis_gltf']).normalized(); ss = [p.dot(u) for p in pts] or [0.0, mm.get('travel_m', 0)]
        gate('range', min(ss) - 1e-3 <= lo_ and hi_ <= max(ss) + 1e-3, '%s: %s travels %.3f..%.3f m, its path %.3f..%.3f m' % (c['name'], m, lo_, hi_, min(ss), max(ss)))
        if cp['kind'] == 'lever':
          dm = MV[cp['to']]; miss = max(RM.lever(tuple(dm['axis_gltf']), tuple(dm['pivot_gltf']), tuple(cp['at']), tuple(mm['axis_gltf']), math.radians(a_))[1]
                                         for a_ in (qrange.get(cp['to'], (0, 0))))
          rc['lever_miss_m'] = round(miss, 4); gate('lever', miss <= 0.015, '%s: the rod eye swings %.1f mm sideways' % (c['name'], miss * 1000))
      else:
        tot = sum(q_.length for q_ in PL[m]); gate('range', -1e-3 <= lo_ and hi_ <= tot + 1e-3, '%s: %s travels %.3f..%.3f m of %.3f' % (c['name'], m, lo_, hi_, tot))
  report['clips'].append(rc); ANIMS.append((c, keys, dur, ease))

# ---------------------------------------------------------------- write clips (node TRS, link stretch, leather morphs)
def morph_fold(l):
  """two morph targets on the leather node(s): the fold at half and at full close (glTF morphs blend linearly, so two
  targets keep the fold's arc within ~1 mm); weight track follows the board"""
  lk = LK[l]; bm = MV[lk['b']['mover']]; th_max = math.radians((bm.get('range_deg') or [0, lk.get('open_deg', 10)])[1])
  hinge = V(bm['pivot_gltf']); ax = V(bm['axis_gltf']).normalized(); made = {}
  for i in lnodes[l]:
    n = j['nodes'][i]; mi = n.get('mesh')
    if mi is None or mi in made: continue
    W = W0[i]; Wi = W.inverted(); mesh = j['meshes'][mi]
    for pr in mesh['primitives']:
      P = [V3(p) for p in RM.accessor_floats(j, binc, pr['attributes']['POSITION'])]; Pw = [W @ p for p in P]
      cen = sum(Pw, V3()) / len(Pw); ref = (cen - hinge - ax * (cen - hinge).dot(ax)).normalized()
      side = ax.cross(ref)
      def phi(p):
        d = p - hinge; return math.atan2(d.dot(side), d.dot(ref)), (d - ax * d.dot(ax)).length
      pr_ = [phi(p) for p in Pw]; bins = {}
      for f_, r_ in pr_: b_ = int(r_ / 0.03); lo_, hi_ = bins.get(b_, (f_, f_)); bins[b_] = (min(lo_, f_), max(hi_, f_))
      glo = (min(f for f, _ in pr_), max(f for f, _ in pr_))
      tg = []
      for th in (th_max / 2, th_max):
        dl = []
        for p, (f_, r_) in zip(Pw, pr_):
          lo_, hi_ = bins[int(r_ / 0.03)]
          if hi_ - lo_ < 0.2 * (glo[1] - glo[0]): lo_, hi_ = glo
          w = max(0.0, min(1.0, (hi_ - f_) / max(hi_ - lo_, 1e-9)))   # 1 at the top board (smallest angle), 0 on the bottom
          q_ = Matrix.Translation(hinge) @ Matrix.Rotation(th * w, 4, ax) @ Matrix.Translation(-hinge)
          dl.append(tuple((Wi @ (q_ @ p)) - (Wi @ p)))
        tg.append({'POSITION': RM.add_accessor(j, binc, dl, 'VEC3', minmax=True)})
      pr['targets'] = tg
    mesh['weights'] = [0.0, 0.0]; mesh.setdefault('extras', {})['targetNames'] = ['fold_half', 'fold_shut']; made[mi] = True
  return math.degrees(th_max)
FOLD = {l: morph_fold(l) for l, d in LK.items() if d['kind'] == 'fold'}
def morph_wind(m):
  """one morph target on a wound cord's node(s): every vertex sunk radially to wind.sink_r inside the spindle (unwound)"""
  mm = MV[m]; c = V(mm['pivot_gltf']); u = V(mm['axis_gltf']).normalized(); sr = mm['wind']['sink_r']; made = set()
  for i in mnodes[m]:
    mi = j['nodes'][i].get('mesh')
    if mi is None or mi in made: continue
    W = W0[i]; Wi = W.inverted(); mesh = j['meshes'][mi]
    for pr in mesh['primitives']:
      dl = []
      for p in RM.accessor_floats(j, binc, pr['attributes']['POSITION']):
        p = V3(p); d = W @ p - c; al = d.dot(u); rad = d - u * al
        new = c + u * al + (rad.normalized() * sr if rad.length > 1e-9 else rad); dl.append(tuple(Wi @ new - p))
      pr['targets'] = [{'POSITION': RM.add_accessor(j, binc, dl, 'VEC3', minmax=True)}]
    mesh['weights'] = [0.0]; mesh.setdefault('extras', {})['targetNames'] = ['unwound']; made.add(mi)
  cp = MV[mm['wind']['of']]['couple']; return cp['to'], cp['wound_rad']
WIND = {m: morph_wind(m) for m in MV if MV[m].get('wind')}

# hand targets: a node for each palm of a hand drill (no mesh), animated with the palms, for the people who use it
def palm_quat(m):
  """palm node rotation (glTF xyzw, local to the root): the people skeleton's hand-bone axes for this grip (both hands
  X = -left, Y = toward the stalk from the user = fingers, Z = up the spindle = thumbs)"""
  u, left, f = palm_frame(m); R = Matrix((tuple(-left), tuple(f), tuple(u))).transposed()   # columns X, Y, Z
  q = (W0[root_i].to_3x3().inverted() @ R).to_quaternion(); return [q.x, q.y, q.z, q.w]
PALMN = {}; PALMQ = {}
for m in MV:
  if not MV[m].get('palms'): continue
  for side in ('left', 'right'):
    p_ = W0[root_i].inverted() @ palm_world(m, side, {}); j['nodes'].append({'name': 'palm_' + side, 'translation': list(p_), 'rotation': palm_quat(m),
        'extras': {'tw': json.dumps({'palm': side, 'of': m, 'joint': 'hand_' + side[0], 'wrist_m': [0.015 if side == 'right' else -0.015, -0.044, 0.0],
                                     'note': 'centre of the %s palm on the stalk: a hand target. Axes are the people skeleton\'s hand bone (people/assets/skeleton.glb: '
                                             'Y along the fingers, Z toward the thumb, X = palm normal on the left hand, back of the hand on the right): fingers point away '
                                             'from the user, thumbs up, palms flat on the stalk; the hand joint (wrist) sits at wrist_m in this frame (palm centre ~4.4 cm '
                                             'from the wrist toward the middle finger, palm skin ~1.5 cm off the bone)' % side})}})
    PALMN[len(j['nodes']) - 1] = (m, side); PALMQ[len(j['nodes']) - 1] = j['nodes'][-1]['rotation']; root.setdefault('children', []).append(len(j['nodes']) - 1)

def local_of(i, Wt):
  """node local matrix from posed worlds (Wt: node -> world now)"""
  p = parent.get(i); Wp = Wt.get(p, W0.get(p, Matrix())) if p is not None else Matrix(); return Wp.inverted() @ Wt[i]
for c, keys, dur, ease in ANIMS:
  peak = 0.0; n = max(2, int(dur * 200)); prevq = resolve(drivers_at(keys, ease, 0.0))
  for k in range(1, n + 1):
    q = resolve(drivers_at(keys, ease, dur * k / n)); peak = max(peak, max((abs(q[m] - prevq.get(m, 0)) * n / dur for m in q if m in MV and MV[m]['motion'] == 'rotate'), default=0.0)); prevq = q
  fps = max(30.0, peak / 20.0); N = max(2, int(math.ceil(dur * fps))); times = [dur * k / N for k in range(N + 1)]
  rows = {}; wrows = {}
  for t in times:
    q = resolve(drivers_at(keys, ease, t)); Mw = motions(q); Wt = {}
    for m in MV:
      for i in mnodes[m]: Wt[i] = Mw[m] @ W0[i]
    for l, d in LK.items():
      for i in lnodes[l]: Wt[i] = link_node_world(i, l, Mw) if d['kind'] in ('rope', 'rigid') else W0[i]
    for i in Wt:
      loc, rot, sca = local_of(i, Wt).decompose(); r_ = rows.setdefault(i, ([], [], []))
      if r_[1] and sum(x * y for x, y in zip(r_[1][-1], (rot.x, rot.y, rot.z, rot.w))) < 0: rot = -rot
      r_[0].append(tuple(loc)); r_[1].append((rot.x, rot.y, rot.z, rot.w)); r_[2].append(tuple(sca))
    for l, th_max in FOLD.items():
      th = q.get(LK[l]['b']['mover'], 0.0); h = th_max / 2; th = max(0.0, min(th_max, th))
      w = (th / h, 0.0) if th <= h else ((th_max - th) / h, (th - h) / h)
      for i in lnodes[l]: wrows.setdefault(i, []).append(w)
    for i, (m, side) in PALMN.items():
      r_ = rows.setdefault(i, ([], [], [])); r_[0].append(tuple(W0[root_i].inverted() @ palm_world(m, side, q))); r_[1].append(tuple(PALMQ[i])); r_[2].append((1.0, 1.0, 1.0))
    for m, (sp, T) in WIND.items():   # turns left on the spindle: wound at 0 and 2T, straight at T
      th = math.radians(q.get(sp, 0.0)); w = max(0.0, min(1.0, 1.0 - abs(T - th) / T))
      for i in mnodes[m]: wrows.setdefault(i, []).append((w,))
  ch = []
  for i, (T, R_, S) in rows.items():
    ch += [(i, 'translation', T), (i, 'rotation', R_)]
    if any(abs(x - 1) > 1e-6 for s in S for x in s): ch.append((i, 'scale', S))
  for i, w in wrows.items(): ch.append((i, 'weights', w))
  RM.add_animation(j, binc, c['name'], times, ch)

report['verdict'] = 'OK' if not issues else 'FIX'
done(True)

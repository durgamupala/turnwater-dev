# Wheel fit tests (12 Dec, planted-fault tests): how each wheel sits on the vehicle at rest, which the drive check
# (motion_check.py) can't see. That check lets a wheel keep touching for the whole drive anything it touched at rest, so a
# tyre built into its arch, its frame or the cart bed passed for good; and it rolls each wheel about whatever axis the
# wheel was built on, so a wheel set out of true rolled "clean". exec'd by motion_check.py inside invent/craft.py with
# every part still its own object, after the drive check and the door frame tests; folds its verdict into the same
# raw_N.motion.json gate. The rules:
#   rest    at rest a wheel touches nothing but its axle hardware: every point where the wheel and another part cross
#           lies within WHEEL_HUB (share of the wheel's radius) of its axle line (hub, axle, fork ends, a brake drum).
#           A tyre or rim into an arch, a frame tube, a bed or a strut is a fault. Same between two wheels.
#   ground  every wheel stands on the ground: its lowest point within WHEEL_GROUND_TOL of the vehicle's lowest point
#           (a spec lists wheels that are meant to be off the ground in wheels_off_ground, a spare carried on the back)
#   true    every two axles are parallel within AXLE_DEG (toe, camber or a wobble on a hand-made wheel), and two wheels
#           on one axle (centres apart mostly along it) are on one line: each centre within AXLE_LINE_M of the other's
#           axle line (a bent axle, a wheel set forward of its partner). Wheels are compared with each other, not with
#           the world, so a bicycle leaning on its stand is still true.
#   range   steered wheels really steer and sprung wheels really ride: STEER (spec steer_deg) at least STEER_MIN deg
#           and BUMP (spec bump_m) at least BUMP_MIN m, or the drive check sweeps a range too small to find a fault
# Writes 'wheels' into OUT[:-4] + '.motion.json' and prints WHEELS <verdict>.
import json as _wj
import numpy as _wn
from mathutils.bvhtree import BVHTree as _WB
W_HUB = float(os.environ.get('WHEEL_HUB', '0.45'))
W_GROUND = float(os.environ.get('WHEEL_GROUND_TOL', '0.006'))
W_AXLE_DEG = float(os.environ.get('AXLE_DEG', '2.5'))
W_LINE = float(os.environ.get('AXLE_LINE_M', '0.02'))
W_STEER_MIN = float(os.environ.get('STEER_MIN', '20'))
W_BUMP_MIN = float(os.environ.get('BUMP_MIN', '0.02'))


def _wfaces(objs):
  V = []; P = []
  for o in objs:
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.transform(o.matrix_world)
    bmesh.ops.triangulate(bm_, faces=bm_.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    b = len(V); V += [v.co[:] for v in bm_.verts]; P += [[b + v.index for v in f.verts] for f in bm_.faces]; bm_.free()
  return _wn.array(V, dtype=float).reshape(-1, 3), _wn.array(P, dtype=int).reshape(-1, 3)


def _wseg(p, q, T):   # where segment p-q passes through triangle T (Moller-Trumbore), or None
  e1 = T[1] - T[0]; e2 = T[2] - T[0]; d = q - p; h = _wn.cross(d, e2); a = e1 @ h
  if abs(a) < 1e-12: return None
  f = 1.0 / a; s_ = p - T[0]; u = f * (s_ @ h)
  if u < -1e-9 or u > 1 + 1e-9: return None
  q_ = _wn.cross(s_, e1); v = f * (d @ q_)
  if v < -1e-9 or u + v > 1 + 1e-9: return None
  t = f * (e2 @ q_)
  return p + t * d if -1e-9 <= t <= 1 + 1e-9 else None


def _wcross(A, B):
  """points where triangles A and B cross (edges of each through the other); coplanar contact: A's centre (cautious)"""
  X = [x for T, U in ((A, B), (B, A)) for i in range(3) for x in [_wseg(T[i], T[(i + 1) % 3], U)] if x is not None]
  return _wn.array(X) if X else A.mean(0, keepdims=True)


def _wrun():
  bpy.context.view_layer.update()
  wheels = [m for m in MOVERS if m['kind'] == 'wheel']
  mov_ids = {id(o) for m in MOVERS for o in m['objs']}
  stat = [o for o in parts if id(o) not in mov_ids and o.type == 'MESH' and len(o.data.polygons)]
  allV = _wn.array([(o.matrix_world @ v.co)[:] for o in parts if o.type == 'MESH' for v in o.data.vertices]); ground = float(allV[:, 2].min())
  off_ok = set(F.get('wheels_off_ground', []))
  faults = []; info = {}; WG = {}
  for m in wheels:   # centre, radius and axle line from the wheel's own geometry: its tyre (the widest part) alone
    V, P = _wfaces(m['objs']); WG[m['name']] = (V, P)
    # a five-spoke alloy, a hub well or a brake drum break the symmetry of the whole wheel (a fit to every vertex put a
    # car's axles 2-3 cm off and 3-19 deg askew); the tyre ring is a full turn, so its own mean and flattest direction are exact
    Vs = [_wn.array([(o.matrix_world @ v.co)[:] for v in o.data.vertices]) for o in m['objs'] if o.type == 'MESH' and len(o.data.vertices)]
    Tt = max(Vs, key=lambda X: float(_wn.linalg.norm(X.max(0) - X.min(0))))
    c = Tt.mean(0); _E = _wn.linalg.eigh(_wn.cov((Tt - c).T))[1]
    def _rnd(k):   # the axis the rim is round about (a roll wider than ~1.4 x its radius has its least spread across, not along, the axle)
      a_ = _E[:, k]; d_ = Tt - c; r_ = _wn.linalg.norm(d_ - _wn.outer(d_ @ a_, a_), axis=1); o_ = r_[r_ > 0.7 * r_.max()]
      return float(o_.std() / max(1e-9, o_.mean()))
    _k = min(range(3), key=_rnd); _k = _k if _rnd(0) > 0.05 and _rnd(_k) < 0.5 * _rnd(0) else 0   # least-spread axis unless the rim is clearly not round about it
    ax = _E[:, _k]
    d = V - c; R = float(_wn.linalg.norm(d - _wn.outer(d @ ax, ax), axis=1).max())
    ax = ax / _wn.linalg.norm(ax)
    info[m['name']] = {'centre': [round(float(x), 4) for x in c], 'axle': [round(float(x), 4) for x in ax], 'R': round(R, 4),
                       'bottom_m': round(float(V[:, 2].min() - ground), 4), 'steered': bool(m.get('steer_axis')), 'sprung': bool(m.get('suspended', True)), '_c': c, '_ax': ax}
  # rest: contact only on the axle line
  ST = {o.name: _wfaces([o]) for o in stat}
  for m in wheels:
    nm = m['name']; V, P = WG[nm]; c = info[nm]['_c']; ax = info[nm]['_ax']; R = info[nm]['R']
    t_ = _WB.FromPolygons([tuple(v) for v in V], P.tolist()); lo, hi = V.min(0) - 0.01, V.max(0) + 0.01
    own_ = {o.name for o in (m.get('carries') or []) if o.get('tw_tyre_seat')}   # its own tyre's loaded shell (tyre_seat, forms_late) wraps the tread by design
    others = {k_: v_ for k_, v_ in ST.items() if k_ not in own_}; others.update({'wheel:' + w['name']: WG[w['name']] for w in wheels if w is not m})
    for n, (Vo, Po) in others.items():
      if not len(Po) or (Vo.min(0) > hi).any() or (Vo.max(0) < lo).any(): continue
      ov = t_.overlap(_WB.FromPolygons([tuple(v) for v in Vo], Po.tolist()))
      if not ov: continue
      worst = (-1.0, None)
      for a, b in ov[:600]:
        X = _wcross(V[P[a]], Vo[Po[b]]); d = X - c; r = _wn.linalg.norm(d - _wn.outer(d @ ax, ax), axis=1); i = int(_wn.argmax(r))
        if r[i] > worst[0]: worst = (float(r[i]), X[i])
      if worst[0] > W_HUB * R:
        faults.append({'wheel': nm, 'rule': 'rest', 'hits': n, 'issue': '%s sunk into %s at rest (they cross %.3f m from the axle; a hub reaches %.3f)' % (nm, n, worst[0], W_HUB * R),
                       'at': [round(float(x), 3) for x in worst[1]]})
  # ground: every wheel stands on it
  for m in wheels:
    nm = m['name']; b_ = info[nm]['bottom_m']
    if nm not in off_ok and b_ > W_GROUND:
      faults.append({'wheel': nm, 'rule': 'ground', 'hits': 'ground', 'issue': '%s floats %.3f m off the ground' % (nm, b_), 'at': info[nm]['centre']})
  # true: axles parallel, wheels on one axle on one line
  for i, m in enumerate(wheels):
    for m2 in wheels[i + 1:]:
      a1, a2 = info[m['name']]['_ax'], info[m2['name']]['_ax']; ang = float(_wn.degrees(_wn.arccos(min(1.0, abs(a1 @ a2)))))
      if ang > W_AXLE_DEG:
        faults.append({'wheel': m['name'], 'rule': 'true', 'hits': 'wheel:' + m2['name'], 'issue': 'axles of %s and %s %.1f deg out of parallel (toe, camber or a wobble; %.1f allowed)' % (m['name'], m2['name'], ang, W_AXLE_DEG), 'at': info[m['name']]['centre']})
      d = info[m2['name']]['_c'] - info[m['name']]['_c']; L_ = float(_wn.linalg.norm(d))
      if L_ > 1e-6 and abs(d @ a1) > 0.8 * L_:   # one axle: the pair sits across the vehicle
        off = max(float(_wn.linalg.norm(d - (d @ a1) * a1)), float(_wn.linalg.norm(-d - (-d @ a2) * a2)))
        if off > W_LINE:
          faults.append({'wheel': m['name'], 'rule': 'true', 'hits': 'wheel:' + m2['name'], 'issue': '%s and %s are not on one axle line (%.3f m apart; %.3f allowed)' % (m['name'], m2['name'], off, W_LINE), 'at': info[m['name']]['centre']})
  # range: steering and suspension sweeps big enough to mean something
  if any(info[n]['steered'] for n in info) and STEER < W_STEER_MIN:
    faults.append({'wheel': '-', 'rule': 'range', 'hits': 'steer', 'issue': 'steered wheels swept only %.1f deg lock to lock each way (at least %.0f): the drive check cannot see a lock fault' % (STEER, W_STEER_MIN), 'at': None})
  if any(info[n]['sprung'] for n in info) and BUMP < W_BUMP_MIN:
    faults.append({'wheel': '-', 'rule': 'range', 'hits': 'bump', 'issue': 'sprung wheels ride only %.3f m of bump (at least %.3f): the drive check cannot see a travel fault' % (BUMP, W_BUMP_MIN), 'at': None})
  for v in info.values(): del v['_c'], v['_ax']
  rep = {'hub_share': W_HUB, 'ground_tol_m': W_GROUND, 'axle_deg': W_AXLE_DEG, 'axle_line_m': W_LINE, 'steer_deg': STEER, 'bump_m': BUMP,
         'wheels': info, 'faults': faults, 'issues': [x['issue'] for x in faults], 'verdict': 'FAIL' if faults else 'PASS'}
  mp = OUT[:-4] + '.motion.json'; mo = {'faults': [], 'issues': [], 'verdict': 'PASS'}
  if os.path.exists(mp):
    with open(mp) as f_: mo = _wj.load(f_)
  mo['wheels'] = rep
  mo['issues'] = [i for i in mo.get('issues', []) if not i.startswith('wheels: ')] + ['wheels: ' + i for i in rep['issues']]
  mo['verdict'] = 'FAIL' if (mo.get('faults') or mo.get('door_frames', {}).get('faults') or faults) else 'PASS'
  with open(mp, 'w') as f_: _wj.dump(mo, f_, indent=1)
  print('WHEELS', rep['verdict'], len(wheels), 'wheels', '; '.join(rep['issues'][:6]))
if [m for m in MOVERS if m['kind'] == 'wheel']: _wrun()

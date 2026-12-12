import os
# Vehicle motion check at 60 fps (owner via coordinator 11 Dec 22:10: "check vehicle motion at every in-between frame").
# exec'd inside invent/craft.py after the form is built and BEFORE the parts are joined and baked, so each moving group
# is still its own set of objects. Forms declare movers with mover(name, objs, centre, axis, kind, steer_axis, R):
#   wheel: rolls about its axle at DRIVE_KMH for 1 s; a steered wheel also sweeps lock to lock (STEER_DEG) and every
#          wheel rides the suspension through +/- BUMP_M, all sampled at 60 fps (no key-only checks: LESSONS 60 fps).
#          A raked steering head (motorcycle) turns the wheel about its own axis line (steer_pivot, steer_axis) and the
#          suspension moves the wheel along bump_dir (the fork line)
#   steer: parts that steer with a wheel but do not roll (fork, handlebar, mudguard); suspended ones ride its bump too
#   rotor: a rotor or propeller spins one full turn about its shaft (pivot, axis): every blade sweeps its whole disc
# At every frame each mover is tested against every other part: a pair that was not touching in the rest pose and
# overlaps now (tyre into a wheel arch, spokes into a fork, a crank arm into a chain stay) is a motion fault.
#   door: (doors, tailgates, bonnets, hatches) swings about its hinge (pivot, axis) from shut to open_deg and back
#          over the same second; it must clear the body, wheels and every other part at every frame, and must not
#          touch the body when shut (the shut gap must be real, or the panel is welded on)
# Writes OUT[:-4] + '.motion.json' and prints MOTION <verdict>.
import json as _mj, math as _mm
from mathutils.bvhtree import BVHTree as _MB
from mathutils import Matrix as _MX, Vector as _MV
FPS = 60; KMH = float(os.environ.get('DRIVE_KMH', '30')); STEER = float(F.get('steer_deg', os.environ.get('STEER_DEG', '34'))); BUMP = float(F.get('bump_m', os.environ.get('BUMP_M', '0.05')))
def _bvh(objs):
  V = []; P = []
  for o in objs:
    # triangulated by ear clipping: BVHTree.FromPolygons fans an n-gon, and a concave boolean cap (a panel's cut face)
    # fanned across empty space reads as an overlap that isn't there
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.transform(o.matrix_world); bmesh.ops.triangulate(bm_, faces=bm_.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    b = len(V); V += [v.co.copy() for v in bm_.verts]; P += [[b + v.index for v in f.verts] for f in bm_.faces]; bm_.free()
  if not P: return None
  t = _MB.FromPolygons(V, P); _VP[id(t)] = (V, P); return t
_VP = {}
def _at(t, ov):   # where the first overlapping face of t is (for the report)
  V, P = _VP[id(t)]; p = P[ov[0][0]]; c = sum((V[i] for i in p), _MV()) / len(p); return [round(c.x, 3), round(c.y, 3), round(c.z, 3)]
def _wpose(m, roll=0.0, st=0.0, bz=0.0):
  """pose of a wheel or a steered part: roll about its own axle (wheels only), ride the suspension by bz along
  bump_dir (default up), then steer by st about the steering axis through steer_pivot (default: a car's kingpin through
  the wheel's centre). For a car this is the same pose as before (vertical kingpin, vertical bump commute)"""
  M_ = _MX.Identity(4)
  if roll and m['kind'] == 'wheel':
    c = _MV(m['centre']); M_ = _MX.Translation(c) @ _MX.Rotation(roll, 4, _MV(m['axis']).normalized()) @ _MX.Translation(-c)
  if bz and m.get('suspended', True): M_ = _MX.Translation(_MV(m.get('bump_dir') or (0, 0, 1)).normalized() * bz) @ M_
  if st and m.get('steer_axis'):
    p_ = _MV(m.get('steer_pivot') or m['centre'])
    M_ = _MX.Translation(p_) @ _MX.Rotation(st, 4, _MV(m['steer_axis']).normalized()) @ _MX.Translation(-p_) @ M_
  return M_
def _phase(m): return m.get('phase', sum(map(ord, m['name'])) % 7)   # a wheel and the parts riding with it share one
def _mrun():
  bpy.context.view_layer.update()
  # a wheel's carried parts (a castering fork, a stub axle) steer and ride with it but don't roll (mover carries=)
  def _all(m): return m['objs'] + m.get('carries', [])
  mov_objs = {id(o) for m in MOVERS for o in _all(m)}
  # rigid surroundings: each non-moving part on its own (an attachment touching at rest is allowed to keep touching)
  stat = [o for o in parts if id(o) not in mov_objs and o.type == 'MESH' and len(o.data.polygons)]
  sb = {o.name: _bvh([o]) for o in stat}
  import numpy as _mn
  for m in MOVERS:   # centre and axle from the posed geometry (forms lean/pitch the whole build after making the wheels)
    if m['kind'] in ('door', 'rotor'): continue   # doors and rotors carry their own hinge / shaft (pivot, axis) from the form
    X = _mn.array([(o.matrix_world @ v.co)[:] for o in m['objs'] for v in o.data.vertices]); m['centre'] = list((X.min(0) + X.max(0)) / 2)
    w_, V_ = _mn.linalg.eigh(_mn.cov((X - X.mean(0)).T))
    def _round(k, X=X):   # the spin axis is the one the rim is round about (the least-spread direction is wrong for a roll wider than ~1.4 x its radius)
      a_ = V_[:, k]; d_ = X - X.mean(0); r_ = _mn.linalg.norm(d_ - _mn.outer(d_ @ a_, a_), axis=1); o_ = r_[r_ > 0.7 * r_.max()]
      return float(o_.std() / max(1e-9, o_.mean()))
    _k = min(range(3), key=_round); _k = _k if _round(0) > 0.05 and _round(_k) < 0.5 * _round(0) else 0   # keep the least-spread axis unless it is clearly not round about it
    m['axis'] = list(V_[:, _k]); m['R'] = float(max(X.max(0) - X.min(0)) / 2)
  base = {m['name']: [mw.copy() for mw in (o.matrix_world for o in _all(m))] for m in MOVERS}
  rest_touch = {}; rest_tris = {}
  for m in MOVERS:
    t_ = _bvh(_all(m)); rest_touch[m['name']] = {n for n, b in sb.items() if b is not None and t_.overlap(b)}
    if m['kind'] == 'rotor':   # a rotor sweeps a whole disc: it may touch its mount only round the shaft (within the hub
      # radius); a blade face touching anything farther out, at rest or while turning, is a strike (12 Dec: a prop hub
      # touching the gear case exempted the whole body; then a prop set into its cowl touched one big cap face at rest)
      Vr_, _ = _VP[id(t_)]; p_ = _MV(m['pivot']); a_ = _MV(m['axis']).normalized()
      def _rr(v_, p_=p_, a_=a_): d_ = v_ - p_; return (d_ - a_ * d_.dot(a_)).length
      m['_hub_r'] = float(os.environ.get('ROTOR_HUB_FRAC', '0.22')) * max(_rr(v_) for v_ in Vr_)
      for n in list(rest_touch[m['name']]): rest_tris[(m['name'], n)] = True; rest_touch[m['name']].discard(n)
    for m2 in MOVERS:
      if m2 is not m and t_.overlap(_bvh(_all(m2))): rest_touch[m['name']].add('mover:' + m2['name'])
  faults = []; frames = FPS   # one second of driving
  for m in MOVERS:   # a shut panel touching what it was cut from has no gap: it could never open
    if m['kind'] == 'door':
      for n in sorted(rest_touch[m['name']]):
        if not n.startswith('mover:') and n == 'body':
          t0_ = _bvh(m['objs']); ov0 = t0_.overlap(sb[n]); faults.append({'frame': 0, 'mover': m['name'], 'hits': n + ' (shut: no gap)', 'at': _at(t0_, ov0) if ov0 else None})
          if os.environ.get('MOTION_DEBUG'):
            for a_, b_ in ov0[:4]:
              Va, Pa = _VP[id(t0_)]; Vb, Pb = _VP[id(sb[n])]
              print('MOTION_DEBUG', m['name'], [tuple(round(x, 3) for x in Va[i]) for i in Pa[a_]], '|', [tuple(round(x, 3) for x in Vb[i]) for i in Pb[b_]])
  for f in range(frames + 1):
    u = f / frames; poses = {}
    for m in MOVERS:
      M_ = _MX.Identity(4); Mc = _MX.Identity(4)   # Mc: the carried parts' pose (steer and bump, no roll)
      if m['kind'] == 'door':
        p_ = _MV(m['pivot']); ang = _mm.radians(m['open_deg']) * _mm.sin(_mm.pi * u)   # shut -> open -> shut
        M_ = _MX.Translation(p_) @ _MX.Rotation(ang, 4, _MV(m['axis']).normalized()) @ _MX.Translation(-p_)
        if m.get('slide'): M_ = _MX.Translation(_MV(m['slide']) * _mm.sin(_mm.pi * u))   # sliding leaf: shut -> open -> shut along its track
        if m.get('plug'):   # plug door: straight out of its opening for the first quarter of the travel, then swings on its carried-out hinge
          s_ = _mm.sin(_mm.pi * u); pl_ = _MV(m['plug'])
          M_ = _MX.Translation(pl_ * (s_ / 0.25)) if s_ <= 0.25 else _MX.Translation(pl_) @ _MX.Translation(p_) @ _MX.Rotation(_mm.radians(m['open_deg']) * (s_ - 0.25) / 0.75, 4, _MV(m['axis']).normalized()) @ _MX.Translation(-p_)
      if m['kind'] == 'rotor':   # one full turn over the second (6 deg a frame): every blade sweeps the whole disc
        p_ = _MV(m['pivot']); M_ = _MX.Translation(p_) @ _MX.Rotation(2 * _mm.pi * u, 4, _MV(m['axis']).normalized()) @ _MX.Translation(-p_)
      if m['kind'] in ('wheel', 'steer'):
        ang = (KMH / 3.6) / max(m.get('R', 0.3), 0.05) * u   # rolled angle after u seconds (wheels only)
        st = _mm.radians(STEER) * _mm.sin(2 * _mm.pi * u) if m.get('steer_axis') else 0.0   # lock to lock and back
        bz = BUMP * _mm.sin(2 * _mm.pi * u * 2 + _phase(m)) if BUMP else 0.0
        M_ = _wpose(m, ang, st, bz); Mc = _wpose(m, 0.0, st, bz)
      for o, mw0 in zip(m['objs'], base[m['name']]): o.matrix_world = M_ @ mw0
      for o, mw0 in zip(m.get('carries', []), base[m['name']][len(m['objs']):]): o.matrix_world = Mc @ mw0
      poses[m['name']] = M_
    bpy.context.view_layer.update()
    mb = {m['name']: _bvh(_all(m)) for m in MOVERS}
    for m in MOVERS:
      t_ = mb[m['name']]
      for n, b in sb.items():
        if b is None or n in rest_touch[m['name']]: continue
        ov = t_.overlap(b)
        if ov and m['kind'] == 'rotor':   # contact near the shaft is the mount; blade-face contact farther out is a strike
          Vt_, Pt_ = _VP[id(t_)]; p_ = _MV(m['pivot']) if not poses.get(m['name']) else poses[m['name']] @ _MV(m['pivot']); a_ = _MV(m['axis']).normalized()
          def _fr(i_):
            c_ = sum((Vt_[j_] for j_ in Pt_[i_]), _MV()) / len(Pt_[i_]); d_ = c_ - p_; return (d_ - a_ * d_.dot(a_)).length
          ov = [pr for pr in ov if _fr(pr[0]) > m['_hub_r']]
        if ov: faults.append({'frame': f, 'mover': m['name'], 'hits': n, 'faces': len(ov), 'at': _at(t_, ov)})
      for m2 in MOVERS:
        if m2 is m or 'mover:' + m2['name'] in rest_touch[m['name']]: continue
        if t_.overlap(mb[m2['name']]): faults.append({'frame': f, 'mover': m['name'], 'hits': 'mover:' + m2['name']})
  for m in MOVERS:   # back to the rest pose for the bake
    for o, mw0 in zip(_all(m), base[m['name']]): o.matrix_world = mw0
  bpy.context.view_layer.update()
  worst = {}
  for x in faults: worst.setdefault((x['mover'], x['hits']), []).append(x['frame'])
  def _bb(n):
    o = bpy.data.objects.get(n)
    if o is None: return None
    X = [o.matrix_world @ v.co for v in o.data.vertices]; return [[round(min(q[k] for q in X), 3) for k in range(3)], [round(max(q[k] for q in X), 3) for k in range(3)], o.active_material.name if o.active_material else None]
  doors = [{'name': m['name'], 'pivot': [round(x, 4) for x in m['pivot']], 'axis': [round(x, 4) for x in m['axis']], 'open_deg': m['open_deg'], 'slide': m.get('slide'), 'plug': m.get('plug')} for m in MOVERS if m['kind'] == 'door']
  rep = {'doors': doors, 'fps': FPS, 'frames': frames + 1, 'drive_kmh': KMH, 'steer_deg': STEER, 'bump_m': BUMP, 'movers': [m['name'] for m in MOVERS],
         'faults': [{'mover': a, 'hits': b, 'hit_part': _bb(b), 'frames': fr[:6], 'n_frames': len(fr), 'at': next((x.get('at') for x in faults if x['mover'] == a and x['hits'] == b), None)} for (a, b), fr in sorted(worst.items(), key=lambda kv: -len(kv[1]))][:20]}
  rep['issues'] = ['%s hits %s in %d of %d frames (first at frame %d)' % (x['mover'], x['hits'], x['n_frames'], frames + 1, x['frames'][0]) for x in rep['faults']]
  rep['verdict'] = 'FAIL' if rep['faults'] else 'PASS'
  _mj.dump(rep, open(OUT[:-4] + '.motion.json', 'w'), indent=1); print('MOTION', rep['verdict'], len(MOVERS), 'movers', '; '.join(rep['issues'][:4]))
if os.path.exists(OUT[:-4] + '.motion.json'): os.remove(OUT[:-4] + '.motion.json')   # a report left from an earlier run must not be folded into this one
if MOVERS: _mrun()
# opening panels: every frame and in-between, alone / together / with the wheels at full lock and bump, shut gap, ground
if os.environ.get('DOOR_FRAMES', '1') == '1': exec(open(os.path.join(os.path.dirname(VEH), 'door_frames.py')).read())
# wheels as they sit at rest: on the ground, true, touching only their axle hardware, real steering and bump ranges
exec(open(os.path.join(os.path.dirname(VEH), 'wheel_fit.py')).read())
# seats: a seated adult fits at every seat point (wheels or not: boats, gliders, the jet's cabin)
exec(open(os.path.join(os.path.dirname(VEH), 'seats.py')).read())

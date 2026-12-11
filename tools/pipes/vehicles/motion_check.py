# Vehicle motion check at 60 fps (owner via coordinator 11 Dec 22:10: "check vehicle motion at every in-between frame").
# exec'd inside invent/craft.py after the form is built and BEFORE the parts are joined and baked, so each moving group
# is still its own set of objects. Forms declare movers with mover(name, objs, centre, axis, kind, steer_axis, R):
#   wheel: rolls about its axle at DRIVE_KMH for 1 s; a steered wheel also sweeps lock to lock (STEER_DEG) and every
#          wheel rides the suspension through +/- BUMP_M, all sampled at 60 fps (no key-only checks: LESSONS 60 fps)
# At every frame each mover is tested against every other part: a pair that was not touching in the rest pose and
# overlaps now (tyre into a wheel arch, spokes into a fork, a crank arm into a chain stay) is a motion fault.
# Writes OUT[:-4] + '.motion.json' and prints MOTION <verdict>.
import json as _mj, math as _mm
from mathutils.bvhtree import BVHTree as _MB
from mathutils import Matrix as _MX, Vector as _MV
FPS = 60; KMH = float(os.environ.get('DRIVE_KMH', '30')); STEER = float(F.get('steer_deg', os.environ.get('STEER_DEG', '34'))); BUMP = float(F.get('bump_m', os.environ.get('BUMP_M', '0.05')))
def _bvh(objs):
  V = []; P = []
  for o in objs:
    b = len(V); mw = o.matrix_world; V += [mw @ v.co for v in o.data.vertices]; P += [[b + i for i in p.vertices] for p in o.data.polygons]
  return _MB.FromPolygons(V, P) if P else None
def _mrun():
  bpy.context.view_layer.update()
  mov_objs = {id(o) for m in MOVERS for o in m['objs']}
  # rigid surroundings: each non-moving part on its own (an attachment touching at rest is allowed to keep touching)
  stat = [o for o in parts if id(o) not in mov_objs and o.type == 'MESH' and len(o.data.polygons)]
  sb = {o.name: _bvh([o]) for o in stat}
  import numpy as _mn
  for m in MOVERS:   # centre and axle from the posed geometry (forms lean/pitch the whole build after making the wheels)
    X = _mn.array([(o.matrix_world @ v.co)[:] for o in m['objs'] for v in o.data.vertices]); m['centre'] = list((X.min(0) + X.max(0)) / 2)
    w_, V_ = _mn.linalg.eigh(_mn.cov((X - X.mean(0)).T)); m['axis'] = list(V_[:, 0]); m['R'] = float(max(X.max(0) - X.min(0)) / 2)
  base = {m['name']: [mw.copy() for mw in (o.matrix_world for o in m['objs'])] for m in MOVERS}
  rest_touch = {}
  for m in MOVERS:
    t_ = _bvh(m['objs']); rest_touch[m['name']] = {n for n, b in sb.items() if b is not None and t_.overlap(b)}
    for m2 in MOVERS:
      if m2 is not m and t_.overlap(_bvh(m2['objs'])): rest_touch[m['name']].add('mover:' + m2['name'])
  faults = []; frames = FPS   # one second of driving
  for f in range(frames + 1):
    u = f / frames; poses = {}
    for m in MOVERS:
      c = _MV(m['centre']); ax = _MV(m['axis']).normalized(); M_ = _MX.Identity(4)
      if m['kind'] == 'wheel':
        ang = (KMH / 3.6) / max(m.get('R', 0.3), 0.05) * u   # rolled angle after u seconds
        M_ = _MX.Translation(c) @ _MX.Rotation(ang, 4, ax) @ _MX.Translation(-c)
        if m.get('steer_axis'):
          st = _mm.radians(STEER) * _mm.sin(2 * _mm.pi * u)   # lock to lock and back
          M_ = _MX.Translation(c) @ _MX.Rotation(st, 4, _MV(m['steer_axis']).normalized()) @ _MX.Translation(-c) @ M_
        if BUMP and m.get('suspended', True): M_ = _MX.Translation((0, 0, BUMP * _mm.sin(2 * _mm.pi * u * 2 + sum(map(ord, m['name'])) % 7))) @ M_
      for o, mw0 in zip(m['objs'], base[m['name']]): o.matrix_world = M_ @ mw0
      poses[m['name']] = M_
    bpy.context.view_layer.update()
    mb = {m['name']: _bvh(m['objs']) for m in MOVERS}
    for m in MOVERS:
      t_ = mb[m['name']]
      for n, b in sb.items():
        if b is None or n in rest_touch[m['name']]: continue
        ov = t_.overlap(b)
        if ov: faults.append({'frame': f, 'mover': m['name'], 'hits': n, 'faces': len(ov)})
      for m2 in MOVERS:
        if m2 is m or 'mover:' + m2['name'] in rest_touch[m['name']]: continue
        if t_.overlap(mb[m2['name']]): faults.append({'frame': f, 'mover': m['name'], 'hits': 'mover:' + m2['name']})
  for m in MOVERS:   # back to the rest pose for the bake
    for o, mw0 in zip(m['objs'], base[m['name']]): o.matrix_world = mw0
  bpy.context.view_layer.update()
  worst = {}
  for x in faults: worst.setdefault((x['mover'], x['hits']), []).append(x['frame'])
  def _bb(n):
    o = bpy.data.objects.get(n)
    if o is None: return None
    X = [o.matrix_world @ v.co for v in o.data.vertices]; return [[round(min(q[k] for q in X), 3) for k in range(3)], [round(max(q[k] for q in X), 3) for k in range(3)], o.active_material.name if o.active_material else None]
  rep = {'fps': FPS, 'frames': frames + 1, 'drive_kmh': KMH, 'steer_deg': STEER, 'bump_m': BUMP, 'movers': [m['name'] for m in MOVERS],
         'faults': [{'mover': a, 'hits': b, 'hit_part': _bb(b), 'frames': fr[:6], 'n_frames': len(fr)} for (a, b), fr in sorted(worst.items(), key=lambda kv: -len(kv[1]))][:20]}
  rep['issues'] = ['%s hits %s in %d of %d frames (first at frame %d)' % (x['mover'], x['hits'], x['n_frames'], frames + 1, x['frames'][0]) for x in rep['faults']]
  rep['verdict'] = 'FAIL' if rep['faults'] else 'PASS'
  _mj.dump(rep, open(OUT[:-4] + '.motion.json', 'w'), indent=1); print('MOTION', rep['verdict'], len(MOVERS), 'movers', '; '.join(rep['issues'][:4]))
if MOVERS: _mrun()

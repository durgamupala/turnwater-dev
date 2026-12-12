# Seat tests (12 Dec, planted-fault tests): a person put on a seat point (forms.py USE: drive, sit, pilot, ride ...) must
# fit there. Nothing checked this: a seat raised into the roof, a shelf over a bench or a seat point written into the
# cushion passed every gate, and the game would seat a person through solid parts. exec'd by motion_check.py inside
# invent/craft.py (every part still its own object, panels shut as built) for every vehicle with seat points, wheels or
# not; folds its verdict into the same raw_N.motion.json gate. For each seat point:
#   inside  the point is in free space, not inside a part (the first surface straight up or straight down is entered
#           from outside: its face looks at the point). A point up to SEAT_SINK under a seat's top surface is a body
#           pressed into a cushion, a saddle or a curved thwart: it is lifted onto that surface and judged from there
#   seat    there is something to sit on within SEAT_DROP below the point (cushion, saddle, thwart, floor)
#   head    from that surface up there is SEAT_HEAD of clear height for a seated adult's back and head, or open sky
# Writes 'seats' into OUT[:-4] + '.motion.json' and prints SEATS <verdict>.
import json as _sj
from mathutils import Vector as _SV
from mathutils.bvhtree import BVHTree as _SB
SEAT_KINDS = set(F.get('seat_kinds', ['drive', 'sit', 'sit_front', 'sit_aft', 'pilot', 'copilot', 'passenger', 'ride']))
SEAT_DROP = float(os.environ.get('SEAT_DROP', '0.8'))   # the seat point may sit this far above what it rests on (a pilot's point is at the shoulder)
SEAT_HEAD = float(os.environ.get('SEAT_HEAD', F.get('seat_head_m', 0.9)))  # cushion to the first thing overhead: real cars give 0.9-1.0 m (0.78 let a cramped cabin pass; owner via coordinator 12 Dec)
SEAT_SINK = float(os.environ.get('SEAT_SINK', '0.03'))  # how far a seat point may sit into the top of what it sits on


def _srun():
  bpy.context.view_layer.update()
  ms = [o for o in parts if o.type == 'MESH' and len(o.data.polygons)]
  V = []; P = []; owner = []
  for o in ms:
    b = len(V); V += [o.matrix_world @ v.co for v in o.data.vertices]
    for q in o.data.polygons: P.append([b + i for i in q.vertices]); owner.append(o.name)
  T = _SB.FromPolygons(V, P); up = _SV((0, 0, 1)); dn = _SV((0, 0, -1))
  faults = []; info = []
  for k, u in enumerate(USE):
    if u[0] not in SEAT_KINDS: continue
    p = _SV(u[1:4]); nm = '%s@%d' % (u[0], k); bad = []
    hu = T.ray_cast(p, up, 5.0); hd = T.ray_cast(p, dn, 5.0)
    if hu[0] is not None and hu[1].dot(up) > 0.2 and hu[3] <= SEAT_SINK:   # pressed into the seat's top: sit on it
      p = hu[0] + up * 0.002; hu = T.ray_cast(p, up, 5.0); hd = T.ray_cast(p, dn, 5.0)
    inside = [(owner[h[2]], h[3]) for h, d in ((hu, up), (hd, dn)) if h[0] is not None and h[1].dot(d) > 0.2]   # leaving a part: we were in it
    if inside: bad.append(('inside', '%s seat point is inside %s (%.3f m from its surface)' % (u[0], inside[0][0], min(x[1] for x in inside))))
    seat_z = hd[0].z if hd[0] is not None and not inside else None
    if not inside and (hd[0] is None or p.z - hd[0].z > SEAT_DROP): bad.append(('seat', '%s seat point has nothing to sit on within %.2f m below' % (u[0], SEAT_DROP)))
    head = None
    if seat_z is not None and hu[0] is not None:
      head = hu[0].z - seat_z
      if head < SEAT_HEAD: bad.append(('head', '%s seat has %.2f m from the seat to %s overhead (a seated adult needs %.2f)' % (u[0], head, owner[hu[2]], SEAT_HEAD)))
    info.append({'seat': nm, 'pos': [round(x, 3) for x in p], 'seat_z': round(seat_z, 3) if seat_z is not None else None, 'headroom_m': round(head, 3) if head is not None else 'open', 'ok': not bad})
    for rule, msg in bad: faults.append({'seat': nm, 'rule': rule, 'issue': msg, 'at': [round(x, 3) for x in p]})
  rep = {'seat_kinds': sorted(SEAT_KINDS), 'seat_drop_m': SEAT_DROP, 'seat_head_m': SEAT_HEAD, 'seats': info, 'faults': faults, 'issues': [x['issue'] for x in faults], 'verdict': 'FAIL' if faults else 'PASS'}
  mp = OUT[:-4] + '.motion.json'; mo = {'faults': [], 'issues': [], 'verdict': 'PASS'}
  if os.path.exists(mp):
    with open(mp) as f_: mo = _sj.load(f_)
  mo['seats'] = rep
  mo['issues'] = [i for i in mo.get('issues', []) if not i.startswith('seats: ')] + ['seats: ' + i for i in rep['issues']]
  mo['verdict'] = 'FAIL' if (mo.get('faults') or any(mo.get(s_, {}).get('faults') for s_ in ('door_frames', 'wheels')) or faults) else 'PASS'
  with open(mp, 'w') as f_: _sj.dump(mo, f_, indent=1)
  print('SEATS', rep['verdict'], len(info), 'seats', '; '.join(rep['issues'][:6]))
# vehicles (and assemblies); Highward's buildings run motion_check.py for their doors and opt in with a spec seat_kinds
if [u for u in USE if u[0] in SEAT_KINDS] and (F.get('forms') != 'highward' or 'seat_kinds' in F): _srun()

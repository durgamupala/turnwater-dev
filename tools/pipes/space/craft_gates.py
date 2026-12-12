#!/usr/bin/env python3
"""Measured gates for space craft, from the BUILT assembly (invent/assembly.py record: per-part mass + bounds), never
from the numbers the designer reported (duet space-gate-faults 12 Dec: lander tip slope, rover rollover and the
station's fit in its launcher were claimed but never checked).
   python3 craft_gates.py SPEC.json ASSEMBLY.json [--json OUT]        exit 1 on FAIL

  tip       lander: the slope it can stand on before the centre of mass leaves the footprint >= 27 deg
            (a 15 deg landing slope + 12 deg margin, the design rule in lander.py)
  rollover  rover: static rollover slope >= 30 deg (sideways or fore-aft, the smaller; crewed rovers are driven on
            slopes up to ~20-25 deg, and the margin covers bumps and turning)
  stand     launch vehicles: tip angle on the pad >= 4 deg (as qa/world_rules 'stable')
  fits      station: every module's widest ring fits inside the launcher it rides up on (launcher spec diameter,
            less 0.2 m of fairing wall and clearance)
Footprint = convex hull of the ground-touching surface points of each part touching the ground (z < 3 cm); a part
with no surface sample down there counts by the centre of its bottom face (wheels touch under their axle)."""
import json, math, os, re, sys


def hull(pts):
  pts = sorted(set(pts))
  if len(pts) < 3: return pts
  def cr(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
  lo, up = [], []
  for p in pts:
    while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 0: lo.pop()
    lo.append(p)
  for p in reversed(pts):
    while len(up) >= 2 and cr(up[-2], up[-1], p) <= 0: up.pop()
    up.append(p)
  return lo[:-1] + up[:-1]


def edge_dists(h, c):
  """signed distance from c to each hull edge (positive inside, counter-clockwise hull) and the edge directions"""
  out = []
  for i in range(len(h)):
    a, b = h[i], h[(i + 1) % len(h)]; ex, ey = b[0] - a[0], b[1] - a[1]; L = math.hypot(ex, ey) or 1e-9
    out.append(((ex * (c[1] - a[1]) - ey * (c[0] - a[0])) / L, (ex / L, ey / L)))
  return out


def measure(asm, payload_kg=0.0, seats=()):
  P = [p for p in asm['parts'] if p.get('bbox_rel')]
  # crew (fit.payload_kg) sit on the seats: their mass rides 0.45 m above the seat pans and raises the centre of mass
  st_ = [p for p in P if p['id'] in seats]
  if payload_kg and st_:
    for p in st_:
      lo, hi = p['bbox_rel']; c = [(lo[k] + hi[k]) / 2 for k in range(2)] + [hi[2] + 0.45]
      P = P + [{'id': 'crew_on_' + p['id'], 'mass_kg': payload_kg / len(st_), 'bbox_rel': [[c[0], c[1], c[2]], [c[0], c[1], c[2]]]}]
  M = sum(p['mass_kg'] for p in P)
  cg = [sum(p['mass_kg'] * (p['bbox_rel'][0][k] + p['bbox_rel'][1][k]) / 2 for p in P) / M for k in range(3)]
  z0 = min(p['bbox_rel'][0][2] for p in P); pts = []
  for p in P:
    lo, hi = p['bbox_rel']
    if lo[2] - z0 > 0.03: continue
    s = [(q[0], q[1]) for q in (p.get('samples_rel') or []) if q[2] - z0 < 0.03]
    pts += s or [((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)]
  h = hull(pts); hz = cg[2] - z0
  if len(h) < 3: return {'cg': cg, 'footprint': h, 'tip_deg': 0.0, 'dirs': []}
  ed = edge_dists(h, cg)
  tips = [(math.degrees(math.atan2(max(d, 0.0), hz)), dr) for d, dr in ed]
  return {'cg': [round(x, 3) for x in cg], 'cg_height_m': round(hz, 3), 'footprint': [[round(x, 3) for x in q] for q in h],
          'tip_deg': round(min(t for t, _ in tips), 1), 'tips': tips, 'mass_kg': round(M, 1)}


def run(spec_p, asm_p):
  S = json.load(open(spec_p)); A = json.load(open(asm_p)); typ = S['fit'].get('item_type'); res = {}
  def g(k, ok, val, want): res[k] = {'verdict': 'PASS' if ok else 'FAIL', 'value': val, 'want': want}
  if typ in ('spacecraft_lander', 'vehicle_rover', 'spacecraft_crewed'):
    seats = [p['id'] for p in S['fit']['assembly']['parts'] if re.fullmatch(r'seat\d*', p['id'])]
    m = measure(A, S['fit'].get('payload_kg', 0.0) if typ == 'vehicle_rover' else 0.0, seats)
    if typ == 'spacecraft_lander': g('tip', m['tip_deg'] >= 27, m['tip_deg'], '>= 27 deg (15 deg slope + 12 deg margin)')
    elif typ == 'vehicle_rover': g('rollover', m['tip_deg'] >= 30, m['tip_deg'], '>= 30 deg static rollover, any direction')
    else: g('stand', m['tip_deg'] >= 4, m['tip_deg'], '>= 4 deg on the pad')
    res['_measured'] = {k: v for k, v in m.items() if k != 'tips'}
  if typ == 'space_station':
    lp = os.path.join(os.path.dirname(os.path.abspath(spec_p)), S['fit']['assembly']['theory'].get('launcher', 'era7_crew_launcher') + '.json')
    Dl = json.load(open(lp))['fit']['assembly']['theory']['numbers']['diameter_m']
    mods = [p for p in S['fit']['assembly']['parts'] if p['shape'] == 'lathe' and p['id'].startswith('module')]
    wid = max(2 * max(x for x, _ in p['profile']) for p in mods) if mods else 0.0
    g('fits', 0 < wid <= Dl - 0.2, round(wid, 2), '<= %.2f m (launcher %.2f m less fairing wall)' % (Dl - 0.2, Dl))
  ok = all(v['verdict'] == 'PASS' for k, v in res.items() if not k.startswith('_'))
  return {'item': S['id'], 'type': typ, 'gates': res, 'verdict': 'PASS' if ok else 'FAIL'}


if __name__ == '__main__':
  a = sys.argv[1:]; r = run(a[0], a[1])
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)
  print('CRAFT_GATES', r['item'], r['verdict'], ' '.join('%s=%s(%s)' % (k, v['verdict'], v['value']) for k, v in r['gates'].items() if not k.startswith('_')))
  sys.exit(0 if r['verdict'] == 'PASS' else 1)

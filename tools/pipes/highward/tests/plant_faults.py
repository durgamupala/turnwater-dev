#!/usr/bin/env python3
"""Planted-fault tests for highward/physics.py (the real-physics + lift-mineral gate).

Each case takes a built item (its LOD glb from a local or pod run), plants ONE physical fault in the spec only
(thinner girders, fewer vacuum cells, a smaller sail...), re-runs vehicles/fit_vehicle.py (which execs physics.py) and
checks the gate names THAT fault. The unchanged spec must PASS first (a control), so a case can't pass because the
item was already failing.
  python3 plant_faults.py RUN_ROOT [case ...]      RUN_ROOT/<id>/item.json + RUN_ROOT/<id>/c5/<id>_lod_bl.glb
  env BL = blender command (default 'blender'; any wrapper that takes -b -P script -- args)
Exit 1 if any planted fault goes uncaught or a control fails."""
import json, os, subprocess, sys, tempfile, copy, shlex
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FIT = os.path.join(H, '..', 'vehicles', 'fit_vehicle.py')
BL = shlex.split(os.environ.get('BL', 'blender'))
# (case, item id, {fit key: new value or ('x', factor)}, words the issue must contain (any))
CASES = [
  ('bridge_shallow_girder', 'hw_glass_bridge', {'girder_h': 0.45}, ['deflection']),
  ('bridge_thin_plate', 'hw_glass_bridge', {'girder_t': 0.006}, ['deflection', 'stress', 'frequency']),
  ('hull_few_cells', 'hw_lift_hull', {'cell_share': 0.5}, ['lift']),
  ('hull_overloaded', 'hw_lift_hull', {'carries_kg': ('x', 3.0)}, ['lift']),
  ('skiff_small_battery', 'hw_sky_skiff', {'battery_kg': ('x', 0.3)}, ['hover endurance']),
  ('skiff_small_fans', 'hw_sky_skiff', {'duct_r': ('x', 0.55)}, ['disk loading']),
  ('mast_thin_legs', 'hw_mooring_mast', {'leg_t': ('x', 0.15)}, ['leg stress', 'buckling', 'sway']),
  ('mast_storm', 'hw_mooring_mast', {'gust_ms': 70.0}, ['leg stress', 'sway', 'overturning']),
  ('plaza_small_keel', 'hw_sky_plaza', {'keel_d': 200.0}, ['lift']),
  ('glider_small_sail', 'hw_escape_glider', {'sail_m2': 8.0}, ['stall']),
  ('tram_underrated', 'hw_skytram_cabin', {'payload_kg': 2000.0}, ['payload']),
]
def fit(root, iid, item):
  d = os.path.join(root, iid, 'c5'); glb = os.path.join(d, iid + '_lod_bl.glb'); out = tempfile.mkdtemp(prefix='pf_')
  ij = os.path.join(out, 'item.json'); json.dump(item, open(ij, 'w'))
  env = dict(os.environ); uj = os.path.join(root, iid, 'raw_5.use.json')
  if os.path.exists(uj): env['USE_JSON'] = uj
  r = subprocess.run(BL + ['-b', '-P', FIT, '--', glb, ij, out], capture_output=True, text=True, env=env, timeout=1800)
  line = next((l for l in r.stdout.splitlines()[::-1] if l.startswith('HW_PHYSICS ')), None)
  if not line: return None, ['no HW_PHYSICS line: ' + (r.stdout + r.stderr)[-300:]]
  s = line[len('HW_PHYSICS '):]; iss = s.rsplit(' issues ', 1)[1] if ' issues ' in s else '[]'
  try: return 'ok', eval(iss, {}, {})
  except Exception: return 'ok', [iss]
def main():
  root = sys.argv[1]; want = set(sys.argv[2:]); bad = 0; ctl = {}; rows = []
  for name, iid, mut, words in CASES:
    if want and name not in want: continue
    if not os.path.exists(os.path.join(root, iid, 'c5', iid + '_lod_bl.glb')): rows.append((name, 'SKIP', 'no build')); continue
    item = json.load(open(os.path.join(root, iid, 'item.json')))
    if iid not in ctl: ctl[iid] = fit(root, iid, item)[1]
    if ctl[iid]: rows.append((name, 'CONTROL_FAIL', '; '.join(ctl[iid]))); bad += 1; continue
    it2 = copy.deepcopy(item)
    for k, v in mut.items(): it2['fit'][k] = it2['fit'][k] * v[1] if isinstance(v, tuple) else v
    st, iss = fit(root, iid, it2); hit = [i for i in iss if any(w in i for w in words)]
    if hit: rows.append((name, 'CAUGHT', hit[0]))
    else: rows.append((name, 'MISSED', '; '.join(iss) or 'no issue')); bad += 1
  for r in rows: print('PLANT %-24s %-12s %s' % r)
  print('PLANT_FAULTS %s %d cases, %d bad' % ('PASS' if not bad else 'FAIL', len(rows), bad)); sys.exit(1 if bad else 0)
if __name__ == '__main__': main()

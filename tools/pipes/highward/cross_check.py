# Highward rules that join two items (no Blender): each item's physics is judged alone inside fit_vehicle, so nothing
# there sees that the lift hull is sized for the cabin that is actually built, or that the dock's platform and screen
# doors meet the cabin's floor and doors. Run after the fits:
#   python3 cross_check.py RESULTS_DIR        (reads RESULTS_DIR/props/<id>/c*/fit/fit.json, best PASS candidate first)
#   python3 cross_check.py --fit ID=fit.json ...   (explicit files)
# Prints CROSS PASS|FIX and the issues; exit 0 either way (a gate, like world_rules: run.sh reports it).
import json, os, sys, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hw_rules

SPECS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'specs')
TRAM, HULL, DOCK, TOWER = 'hw_skytram_cabin', 'hw_lift_hull', 'hw_sky_dock', 'hw_rope_tower'

def spec(id_):
  with open(os.path.join(SPECS, id_ + '.json')) as f_: return json.load(f_)

def check(fits, specs=None):
  """fits: {id: fit.json dict}; specs: {id: spec dict} (default: specs/). Returns (issues, numbers)."""
  sp = lambda i: (specs or {}).get(i) or spec(i)
  out = []; nums = {}
  t = fits.get(TRAM); h = fits.get(HULL); d = fits.get(DOCK)
  if t and h:
    tf, hf = t['function'], h['function']; tS, hS = sp(TRAM), sp(HULL)
    gross = tf.get('gross_lift_kg', tf['gross_kg']);   # lifted at the heavier of built and spec mass (physics.py)
    carries = hS['fit'].get('carries_kg', 0.0)
    nums.update(tram_gross_kg=gross, hull_carries_kg=carries, hull_cells_m3=round(hf['hull_volume_m3'] * hf['cell_share']), tram_needs_m3=tf['hull_volume_needed_m3'])
    # lift mineral: the hull is sized for the cabin that is built (measured mass + payload), at the same height
    if carries < gross - 0.5: out.append('lift hull carries %.0f kg but the sky-tram weighs %.0f kg with its payload' % (carries, gross))
    ht, hh = hw_rules.altitude_m(tS['fit'], tS['engine']), hw_rules.altitude_m(hS['fit'], hS['engine'])
    if ht != hh: out.append('sky-tram is judged at %s m but its lift hull at %s m' % (ht, hh))
    if hf['hull_volume_m3'] * hf['cell_share'] < tf['hull_volume_needed_m3']:
      out.append('the sky-tram needs %.0f m3 of vacuum cells, its hull has %.0f m3' % (tf['hull_volume_needed_m3'], hf['hull_volume_m3'] * hf['cell_share']))
  if t and d:
    tf = t['function']; dF = sp(DOCK)['fit']; zf = tf.get('floor_z_m'); df_ = d.get('function', {})
    zp = df_.get('platform_top_z_m') or dF['plat_z']
    nums.update(tram_floor_z_m=zf, dock_platform_z_m=zp)
    # level boarding: the dock's platform top (measured on the dock) at the floor the tram actually has, the cabin's
    # underside at the dock's track bed (z 0). Nothing here is a typed claim (12 Dec review: the dock spec used to say
    # where the cabin floor was and how wide the gap was, and the dock's own check read those numbers back)
    if zf is None or abs(zf - zp) > 0.05: out.append('dock platform at %.2f m, sky-tram floor at %s m: not level boarding (<= 0.05 m)' % (zp, zf))
    # edge gap: the cabin rides its guided line (dock spec track_y, the rope/guide-rail line in the dock frame); its widest
    # point at boarding height (door leaves on their outside track) against the measured platform edge
    ey, ty, hw_ = df_.get('edge_y_m'), dF.get('track_y'), tf.get('board_half_w_m')
    if None in (ey, ty, hw_): out.append('edge gap not measurable (dock edge %s, track line %s, cabin half-width %s)' % (ey, ty, hw_))
    else:
      gap = abs(ey - ty) - hw_; nums.update(edge_gap_m=round(gap, 3))
      if gap > 0.10: out.append('platform-to-cabin edge gap %.3f m > 0.10 m' % gap)
      if gap < 0.03: out.append('platform-to-cabin edge gap %.3f m < 0.03 m: a swinging cabin would strike the edge' % gap)
    # screen doors face the cabin doors: a cabin door leaf inside each screen door's opening (feature positions are
    # in the spec frame, corner at the origin)
    tx = [f['pos_m'][0] - t['fit']['bbox_spec'][0] / 2 for f in t.get('features', []) if f['name'].startswith('door_')]
    nums['tram_door_leaves_x_m'] = sorted(set(round(x, 2) for x in tx)); half = dF.get('door_w', 1.2) / 2
    for dx in dF.get('doors_x', []):
      if not tx or min(abs(dx - x) for x in tx) > half: out.append('dock screen door at x %.2f m faces no cabin door (cabin door leaves at %s)' % (dx, nums['tram_door_leaves_x_m']))
    # and every cabin doorway has a screen door (leaves pair up round the doorway centre)
    for cx in sorted(set(round(x, 1) for x in tx)):
      if not any(abs(cx - dx) <= half for dx in dF.get('doors_x', [])): out.append('cabin door leaf at x %.2f m has no screen door' % cx)
  if t:
    # the rope towers' track ropes are sized to catch the cabin as built (cabin + payload) if its lift hull fails
    tw_ = sp(TOWER)['fit']; gross = t['function'].get('gross_lift_kg', t['function']['gross_kg']); nums['tower_catch_kg'] = tw_.get('catch_kg')
    if tw_.get('catch_kg', 0) < gross - 0.5: out.append('rope tower ropes sized to catch %.0f kg but the sky-tram weighs %.0f kg with its payload' % (tw_.get('catch_kg', 0), gross))
  return out, nums

def best_fit(R, id_):
  c = sorted(glob.glob(os.path.join(R, 'props', id_, 'c*', 'fit', 'fit.json')))
  js = [json.load(open(p)) for p in c]; ok = [j for j in js if j['fit']['verdict'] == 'PASS']
  return (ok or js or [None])[0]

if __name__ == '__main__':
  a = sys.argv[1:]; fits = {}
  if a and a[0] == '--fit':
    for kv in a[1:]: k, v = kv.split('=', 1); fits[k] = json.load(open(v))
  else:
    for id_ in (TRAM, HULL, DOCK):
      f_ = best_fit(a[0], id_)
      if f_: fits[id_] = f_
  iss, nums = check(fits)
  print('CROSS', 'PASS' if not iss else 'FIX', json.dumps(nums), iss)

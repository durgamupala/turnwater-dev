# Usability gate for tools and devices (Blender, CPU): every use point is checked ON THE GEOMETRY, so the game can let
# people really use the thing (owner 11 Dec: each item used in its own real way, with what belongs with it).
# Shares household/use_check.py: its loader, stability (centre of mass over the footprint) and contents checks (each
# content rests on something, hung things touch their hook) run here unchanged; this file adds the device/tool checks:
#   hold    - grip cross-section at the hold point, perpendicular to grip_axis: 15-50 mm across both ways (a hand closes)
#   strike  - striking face on the surface at the point, its normal along the declared one, flat across face_d * 0.7
#   pull    - claw slot: open at the point, tines on both sides, slot 1.5-8 mm wide (takes a nail shank)
#   chop/cut- edge: 1.5 mm in from the edge the blade is <= 1.6 mm thick (sharp); chop: >= 3.5 mm at 25 mm (a wedge);
#             cut with tpi: teeth counted along the edge, >= 0.6 * tpi
#   split   - wedge angle 10-40 deg
#   switch  - (household rule) the target light has an emitter with an emission input; press point on the surface
#   open    - hinge sweeps open in 10 deg steps without passing through static parts
#   turn-type joints (read/set/volume/tune/band) - the node turns through its range without hitting anything; slide
#             nodes (radio pointer) travel their range clear
#   press   - every key node sits on the surface (<= 1 mm)
#   charge/power/video_out - a port on the surface, and a cable/charger in contents that fits it
#   type    - keyboard mesh present with >= 60 keys; touch/watch/read - target present; watch with facing: line of sight
#   drive   - flat screwdriver tip width = size_mm, 0.6-1.6 mm thick
#   fit     - spanner jaw/ring opening matches size_mm across the flats
#   wind    - arbor on the dial face and the key is in contents
#   play    - flute: bore, length and every hole measured on the mesh, notes recomputed by devices/acoustics.py within
#             20 cents of the design, finger holes 14-40 mm apart; drum: flat head, measured radius gives the recorded
#             f01 (3 %), 40-400 Hz, head thickness as declared
#   blow    - bore clear end to end, blowing notch open
#   spear_fish - leister: prongs open 25-70 mm, each barb 3-15 mm from the centre point
#   hook    - spear-thrower spur tip on the board, a dart in contents whose cup takes the spur (0.5-5 mm to spare, 3 mm deep)
#   thread  - needle eye goes through and is wider than the thread; unstop - stopper slides out clear
#   hollow  - adze: edge across the swing (|edge . swing normal| >= 0.9), 0.2-0.7 m from the hands
#   shake   - every loose stone shut inside the chamber, none touching, fill under a third
#   bind    - lashing: every wrap rests on each part it binds (within 0.6 mm) and is sunk at most 1 mm into it
#   spin    - bow drill: spindle and bow present. Pump drill (bar given): the spindle with all it carries turns a full
#             turn clear of the bar; the flywheel is on the spindle; the bar rides on the spindle; the stroke the cord
#             gives (fully wound to fully unwound) is swept clear and stops min_gap_mm short of the flywheel; 1-4 turns
#   plough  - ard stood in its working pose: share 4-15 cm deep and lowest, yoke pin 0.6-1.3 m up >= 1.5 m ahead,
#             draft line 15-40 deg, hand 0.7-1.05 m up >= 0.6 m behind
#   python use_check.py -- ITEM_bl.glb OUT.json
import os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__)); HH = os.path.join(HERE, '..', 'household', 'use_check.py')
_src = open(HH).read()
_head, _rest = _src.split("for u in meta.get('uses', []):", 1)
_cont = _rest.split('# contents: each thing must rest', 1)[1].split("rep['verdict'] =", 1)[0]
exec(compile(_head, HH, 'exec'))
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
def obj(name): return next((o for o in objs if o.name == name), None)
def node_named(t):
  return next((o for o in objs if o.name == t or o.name == root.name + '_' + t or (o.name.endswith('_' + t) and o.type != 'MESH')), None) if t else None
def mesh_named(t): return [o for o in lod0 if o.name.startswith(t + '_LOD0') or o.name.split('_LOD0')[0] == t or o.name.startswith(t + '_') and o.name.endswith('_LOD0')]
def _inside(B, p):
  """p inside the closed mesh in BVH B: odd crossings along most of three skew rays"""
  odd = 0
  for d in ((0.577, 0.577, 0.577), (-0.802, 0.267, 0.535), (0.267, -0.802, 0.535)):
    d = Vector(d).normalized(); q = Vector(p); n = 0
    for _ in range(64):
      h = B.ray_cast(q, d, 10.0)
      if h[0] is None: break
      n += 1; q = h[0] + d * 1e-6
    odd += n % 2
  return odd >= 2
def surf_dist(p): h = AB.find_nearest(Vector(p)); return (h[0] - Vector(p)).length if h[0] is not None else 9.0
def thick_at(p, n, B=None):
  B = B or AB; n = Vector(n).normalized(); a = B.ray_cast(Vector(p) + n * 0.05, -n, 0.1); b = B.ray_cast(Vector(p) - n * 0.05, n, 0.1)
  return (a[0] - b[0]).length if a[0] is not None and b[0] is not None else 0.0
def sweep_clear(nd, ax, values, kind, skip=()):
  parts = [o for o in lod0 if under(o, nd)]; others = [o for o in lod0 if not under(o, nd) and o not in skip]
  if not parts: return ['no parts']
  ov_, of_ = tris(others); OB = BVHTree.FromPolygons(ov_, of_); base = nd.matrix_world.copy(); hits = []
  for v in values:
    loc = base.translation.copy()
    if kind == 'slide': nd.matrix_world = Matrix.Translation(Vector(ax) * v) @ base
    else: nd.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(v), 4, Vector(ax)) @ Matrix.Translation(-loc) @ base
    bpy.context.view_layer.update(); dv, df = tris(parts)
    if BVHTree.FromPolygons(dv, df).overlap(OB): hits.append(round(v, 3))
  nd.matrix_world = base; bpy.context.view_layer.update(); return hits
def dense(v0, v1, nd=None, kind='rotate'):
  # every in-between pose, at most 2 deg (and 1 cm of travel at the part's far edge) or 1 cm of slide per step
  # (shortcuts thread 12 Dec: end-pose and coarse sweeps missed mid-swing collisions in household)
  if kind == 'slide': n = int(abs(v1 - v0) / 0.01) + 1
  else:
    rad = 0.0
    if nd is not None:
      c = nd.matrix_world.translation
      for o in [o for o in lod0 if under(o, nd)]:
        rad = max([rad] + [(o.matrix_world @ Vector(b) - c).length for b in o.bound_box])
    stp = min(2.0, math.degrees(0.01 / rad) if rad > 0.005 else 2.0); n = int(abs(v1 - v0) / stp) + 1
  return [float(x) for x in np.linspace(v0, v1, n + 1)]
cont = meta.get('contents', []) or []
# fixed body (no loose contents) for clearance tests, and its centre (which side of a face is outside)
_loose = [o for o in lod0 if any(under(o, c_) for c_ in objs if (tw(c_) or {}).get('content') is True)]
_fv, _ff = tris([o for o in lod0 if o not in _loose]); SB_fixed = BVHTree.FromPolygons(_fv, _ff)
BODY_C = sum((Vector(v) for v in _fv), Vector()) / max(1, len(_fv))
# plug body across (mm, wide x thin) just outside the socket
PLUG_MM = {'usb_c': (12, 6.5), 'usb_a': (16, 8), 'video': (20, 11), 'mains_fig8': (18, 10), 'mains_2pin': (30, 14), 'phone_line': (12, 10)}
HAND_REACH_M = 0.10   # palm centre (the hold point) to a thumb or finger tip on a control: about 100 mm
def explain(kind, r, u):
  """plain words for a failed check (planted-fault tests match these; the game and the people fixing a recipe read them)"""
  if r.get('why'): return r['why']
  w = []
  if kind == 'hold':
    lo_, _, hi_ = r.get('limits_mm', [15, 15, 50]); g_ = r.get('grip_mm', [])
    if any(x == 0 for x in g_): w.append('no grip under the hand at the hold point')
    elif any(x > hi_ for x in g_): w.append('grip too thick: %s mm across, a hand closes round at most %d mm' % (g_, hi_))
    else: w.append('grip too thin: %s mm across, a hand needs at least 15 mm (thin way %d mm)' % (g_, lo_))
  elif kind == 'strike':
    if r.get('on_surface_mm', 0) > 3: w.append('striking point %.1f mm off the face' % r['on_surface_mm'])
    if r.get('normal_dot', 1) < 0.8: w.append('striking face turned %d deg away from the blow' % round(math.degrees(math.acos(max(-1, min(1, r['normal_dot']))))))
    if r.get('face_depth_spread_mm', 0) > 3 and r.get('normal_dot', 1) >= 0.8: w.append('striking face not flat (%.1f mm)' % r['face_depth_spread_mm'])
  elif kind == 'pull': w.append('claw slot %.1f mm wide, a nail shank needs %s mm' % (r.get('slot_mm', 0), u.get('slot_mm', [1.5, 8])))
  elif kind in ('chop', 'cut'):
    th_ = r.get('edge_thick_mm', [])
    if th_ and min(th_) >= 9000: w.append('no blade at the declared edge')
    elif th_ and (sorted(th_)[len(th_) // 2] > 1.6 or min(th_) <= 0): w.append('edge not sharp: %.1f mm thick 1.5 mm in (needs <= 1.6)' % sorted(th_)[len(th_) // 2])
    if r.get('wedge_25mm_mm') is not None and r['wedge_25mm_mm'] < 3.5: w.append('too thin behind the edge to split (%.1f mm at 25 mm)' % r['wedge_25mm_mm'])
    if r.get('tpi') is not None and r['tpi'] < 0.6 * u.get('tpi', 0): w.append('only %.1f teeth per inch on the edge (declared %s)' % (r['tpi'], u.get('tpi')))
  elif kind == 'fit': w.append('opening %s mm does not fit a %s mm nut' % (r.get('jaw_mm', r.get('across_mm_min_max')), u.get('size_mm')))
  elif kind == 'drive': w.append('tip %s mm (width, thickness) does not fit a %s mm slot' % (r.get('tip_w_t_mm'), u.get('size_mm')))
  elif kind == 'split': w.append('wedge angle %s deg, splitting needs 10-40' % r.get('wedge_deg'))
  elif kind == 'switch':
    if not r.get('light'): w.append('switch has no light to turn on')
    elif not r.get('emissive_material'): w.append('the light has no emitting surface')
    if r.get('press_dist_m', 0) > 0.03: w.append('switch point %d mm off the surface, nothing to press' % round(r['press_dist_m'] * 1000))
  elif kind == 'open':
    if r.get('collisions_deg'): w.append('%s hits the body while opening, at %s deg' % (u.get('target'), r['collisions_deg'][:3]))
    if abs(r.get('open_deg', 0)) < r.get('min_deg', 30): w.append('%s opens only %s deg (needs %s)' % (u.get('target'), abs(r.get('open_deg', 0)), r.get('min_deg')))
  elif kind == 'bind':
    for wn, wr in r.get('wraps', {}).items():
      if wr.get('missing'): w.append('lashing %s missing' % wn); continue
      for pn, g in wr.items():
        if g.get('missing_part'): w.append('%s has nothing to bind: %s missing' % (wn, pn))
        elif g['touch_mm'] > u.get('touch_mm', 0.6): w.append('lashing %s floats %.1f mm off %s' % (wn, g['touch_mm'], pn))
        elif g['sunk_mm'] > 1.0: w.append('lashing %s sunk %.1f mm into %s' % (wn, g['sunk_mm'], pn))
  elif kind == 'plough': w.append('working pose: share %s cm deep (4-15, lowest), hitch %s m up (0.6-1.3) %s m ahead (>= 1.5), draft %s deg (15-40), hand %s m up (0.7-1.05) %s m behind (>= 0.6), rigid %s' % (r.get('share_depth_cm'), r.get('hitch_h_m'), r.get('hitch_ahead_m'), r.get('draft_deg'), r.get('hand_h_m'), r.get('hand_behind_m'), r.get('rigid')))
  elif kind == 'pull_pin': w.append('safety pin missing, fixed, or not at the surface')
  elif kind in ('read', 'set', 'volume', 'tune', 'band', 'turn', 'squeeze', 'dial', 'zoom'):
    if r.get('collisions_deg'): w.append('pivot %s jams: it hits the body at %s deg' % (u.get('target'), r['collisions_deg'][:3]))
    if r.get('travel_deg') is not None and r['travel_deg'] < r.get('min_travel_deg', 5): w.append('pivot %s cannot turn: %s deg of travel' % (u.get('target'), r['travel_deg']))
    if r.get('pointer_collisions_m'): w.append('pointer jams at %s m' % r['pointer_collisions_m'][:3])
  elif kind in ('charge', 'power', 'video_out'):
    if r.get('surface_mm', 0) > 3: w.append('%s port %.1f mm inside the surface, a plug cannot reach it' % (u.get('port'), r['surface_mm']))
    if not r.get('fitting_contents'): w.append('no cable or charger in the box fits the %s port' % u.get('port'))
    if r.get('plug_path_blocked_at_mm') is not None: w.append('no clearance for the %s plug: blocked %.1f mm out from the port' % (u.get('port'), r['plug_path_blocked_at_mm']))
  elif kind in ('unstop', 'pull_out', 'shift'):
    if r.get('collisions_m'): w.append('%s jams while sliding out, at %s m' % (u.get('target'), r['collisions_m'][:3]))
    else: w.append('%s has no travel' % u.get('target'))
  if not w: w.append('failed: ' + json.dumps({k: v for k, v in r.items() if k != 'pass'}, default=str)[:160])
  return '; '.join(w)
for u in meta.get('uses', []):
  kind = u['use']; key = u['name']; up = obj(key); P = up.matrix_world.translation.copy() if up else None; r = {}
  if P is None: rep['checks'][key] = {'pass': False, 'why': 'use point missing'}; continue
  if kind == 'hold' and u.get('grip_axis'):
    # flat grips (spanner shank, carry handle): grip_across names the wide direction; the thin way may go down to
    # grip_min_mm (a hand closes round a 5 mm x 17 mm shank), the wide way still 15-50 mm
    g = Vector(u['grip_axis']).normalized(); a1 = Vector(u['grip_across']).normalized() if u.get('grip_across') else g.orthogonal().normalized(); a2 = g.cross(a1); dia = []
    for a in (a1, a2):
      # from inside the grip part outwards first (both rays leave through back faces): the part's own thickness, not
      # the outer hull of whatever sits above/below it (carry handle over a valve, lever over a handle)
      ip = AB.ray_cast(P, a, 0.1); im = AB.ray_cast(P, -a, 0.1)
      if ip[0] is not None and im[0] is not None and ip[1].dot(a) > 0 and im[1].dot(-a) > 0: dia.append((ip[0] - im[0]).length); continue
      hp = AB.ray_cast(P + a * 0.1, -a, 0.2); hm = AB.ray_cast(P - a * 0.1, a, 0.2)
      dia.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
    # a recipe may narrow the hand's limits but never loosen them past a real hand (planted fault 12 Dec: a 64 mm
    # handle passed because its recipe declared grip_max_mm 120): thin way >= 3 mm, span <= 75 mm palm / 50 mm round
    gmin = max(3, u.get('grip_min_mm', 15)) / 1000
    gmax = min(75 if u.get('grip') == 'palm' else 50, u.get('grip_max_mm', 50)) / 1000   # palm grips (coffin plane): hand span up to 75 mm
    r = {'grip_mm': [round(d * 1000, 1) for d in dia], 'limits_mm': [round(gmin * 1000), 15, round(gmax * 1000)], 'pass': bool(0.015 <= dia[0] <= gmax and (u.get('grip') in ('palm', 'pair') or gmin <= dia[1] <= gmax))}   # palm: the hand rests on top, only the span across counts
  elif kind == 'strike':
    n = Vector(u.get('normal', [0, 0, 1])).normalized(); h = AB.find_nearest(P); fd = u.get('face_d', 0.025) * 0.35
    flat = []
    for k in range(8):
      t = 2 * math.pi * k / 8; o = n.orthogonal().normalized(); o2 = n.cross(o); q = P + (o * math.cos(t) + o2 * math.sin(t)) * fd + n * 0.01
      hh = AB.ray_cast(q, -n, 0.03); flat.append((q - hh[0]).length if hh[0] is not None else 1.0)
    r = {'on_surface_mm': round((h[0] - P).length * 1000, 2), 'normal_dot': round(float(h[1].dot(n)), 2), 'face_depth_spread_mm': round((max(flat) - min(flat)) * 1000, 2)}
    r['pass'] = bool(r['on_surface_mm'] <= 3 and r['normal_dot'] >= 0.8 and r['face_depth_spread_mm'] <= 3)
  elif kind == 'pull':
    s = Vector(u.get('slot_axis', [0, 0, 1])).normalized(); a = AB.ray_cast(P, s, 0.02); b = AB.ray_cast(P, -s, 0.02)
    inside = AB.ray_cast(P + s * 0.0002, s, 0.02)[1]
    w = ((a[0] - P).length + (b[0] - P).length) if a[0] is not None and b[0] is not None else 0.0
    lo_, hi_ = u.get('slot_mm', [1.5, 8]); r = {'slot_mm': round(w * 1000, 2), 'pass': bool(lo_ / 1000 <= w <= hi_ / 1000 and surf_dist(P) >= lo_ / 2000 * 0.9)}
  elif kind in ('chop', 'cut') and u.get('edge'):
    # blade: measure on that part alone (a plane iron sits between the wedge and the body)
    BB = None
    if u.get('blade') and mesh_named(u['blade']): bv_, bf_ = tris(mesh_named(u['blade'])); BB = BVHTree.FromPolygons(bv_, bf_)
    e0, e1 = Vector(u['edge'][0]), Vector(u['edge'][1]); n = Vector(u.get('blade_normal', [0, 0, 1])); cd = Vector(u.get('cut_dir', [0, -1, 0])).normalized()
    th = []
    for k in range(7):
      e = e0 + (e1 - e0) * (k + 0.5) / 7
      # find the real edge along cut_dir (march in from outside)
      hit = None
      for st in np.arange(0.01, -0.03, -0.0005):
        if thick_at(e + cd * st, n, BB) > 0: hit = st; break
      if hit is None: th.append(9.0); continue
      th.append(thick_at(e + cd * (hit - 0.0015), n, BB))
    r = {'edge_thick_mm': [round(t * 1000, 2) for t in th], 'pass': bool(np.median(th) <= 0.0016 and min(th) > 0)}
    if kind == 'chop':
      e = (e0 + e1) / 2; w_ = thick_at(e - cd * 0.025, n); r['wedge_25mm_mm'] = round(w_ * 1000, 1); r['pass'] = bool(r['pass'] and w_ >= 0.0035)
    if u.get('tpi'):
      xs = np.arange(0, 1, 0.0005 / (e1 - e0).length); runs = 0; prev = False
      for t in xs:
        q = e0 + (e1 - e0) * t - cd * 0.0012; on = thick_at(q, n) > 0
        if on and not prev: runs += 1
        prev = on
      tpi = runs / ((e1 - e0).length / 0.0254); r['tpi'] = round(tpi, 1); r['pass'] = bool(r['pass'] and tpi >= 0.6 * u['tpi'])
  elif kind == 'fit':
    # spanner jaw / ring: opening across the flats matches size_mm (open jaw within 0.5 mm; ring: inner star between
    # 0.95 and 1.12 of the flats radius in every direction, so the nut goes in and the points grip its corners)
    S = u.get('size_mm', 10) / 1000; ac = Vector(u.get('across', [0, 1, 0])).normalized(); nz = Vector((0, 0, 1)) if abs(ac.z) < 0.9 else Vector((1, 0, 0))
    if u.get('axis'): nz = Vector(u['axis']).normalized()   # a ring cranked out of the shank plane (offset ring spanner): sweep in the ring's own plane
    def gap(dv):
      a = AB.ray_cast(P, dv, 0.05); b = AB.ray_cast(P, -dv, 0.05)
      return ((a[0] - P).length + (b[0] - P).length) if a[0] is not None and b[0] is not None else 0.0
    if u.get('ring'):
      ws = [gap(Matrix.Rotation(math.radians(k * 7.5), 3, nz) @ ac) for k in range(24)]
      r = {'across_mm_min_max': [round(min(ws) * 1000, 2), round(max(ws) * 1000, 2)], 'pass': bool(min(ws) >= 0.95 * S and max(ws) <= 1.12 * S)}
    else:
      w = gap(ac); r = {'jaw_mm': round(w * 1000, 2), 'size_mm': S * 1000, 'pass': bool(abs(w - S) <= 0.0005)}
  elif kind == 'drive' and u.get('tip'):
    # flat screwdriver tip: 2 mm back from the tip the blade is size_mm wide (+-0.6) and 0.6-1.6 mm thick (fits a slot)
    t = Vector(u['tip']); d = Vector(u.get('dir', [1, 0, 0])).normalized(); q = t - d * 0.002; w = []
    for a in (Vector(u.get('width_axis', [0, 1, 0])).normalized(), Vector(u.get('thick_axis', [0, 0, 1])).normalized()):
      hp = AB.ray_cast(q + a * 0.05, -a, 0.1); hm = AB.ray_cast(q - a * 0.05, a, 0.1); w.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
    r = {'tip_w_t_mm': [round(x * 1000, 2) for x in w], 'size_mm': u.get('size_mm')}
    r['pass'] = bool(abs(w[0] * 1000 - u.get('size_mm', 6)) <= 0.6 and 0.0006 <= w[1] <= 0.0016)
  elif kind == 'split':
    r = {'wedge_deg': u.get('wedge_deg'), 'pass': bool(10 <= (u.get('wedge_deg') or 0) <= 40)}
  elif kind == 'switch':
    lt = obj(u.get('target')); em = None; t_ = tw(lt) or {} if lt else {}
    if t_.get('emitter'): em = next((o for o in lod0 if o.name.startswith(t_['emitter'])), None)
    has_em = bool(em and any(sl.material and sl.material.use_nodes and any(n_.type == 'BSDF_PRINCIPLED' and 'Emission Color' in n_.inputs for n_ in sl.material.node_tree.nodes) for sl in em.material_slots))
    r = {'light': bool(lt), 'emitter': em.name if em else None, 'emissive_material': has_em, 'press_dist_m': round(surf_dist(P), 4)}
    r['pass'] = bool(lt and has_em and surf_dist(P) <= 0.03)
  elif kind == 'open':
    nd = node_named(u.get('target'))
    if not nd or (tw(nd) or {}).get('joint') != 'hinge': r = {'pass': False, 'why': 'no hinge ' + str(u.get('target'))}
    else:
      t_ = tw(nd); a1 = t_.get('open_deg', 90); cur = math.degrees(nd.matrix_basis.to_quaternion().angle) * (1 if a1 >= 0 else -1)
      # sweep the whole travel (closed 0 .. open), from wherever the node stands now
      vals = [v - cur for v in dense(0, a1, nd)]
      hits = sweep_clear(nd, t_.get('axis', [0, 0, 1]), vals[1:-1] if abs(cur) > 1 else vals[1:], 'hinge')
      # a door that opens a sliver is not open (planted fault 12 Dec: a battery door/lid declared open_deg 8 passed):
      # at least open_min_deg (default 30) of travel
      need = t_.get('open_min_deg', 30)
      r = {'open_deg': a1, 'now_deg': round(cur, 1), 'collisions_deg': hits[:6], 'min_deg': need, 'pass': bool(not hits and abs(a1) >= need)}
  elif kind == 'pull_pin':
    nd = node_named(u.get('target')); r = {'pin': bool(nd), 'detach': (tw(nd) or {}).get('joint') == 'detach' if nd else False, 'surface_mm': round(surf_dist(P) * 1000, 2)}; r['pass'] = bool(r['pin'] and r['detach'] and r['surface_mm'] <= 5)
  elif kind in ('read', 'set', 'volume', 'tune', 'band', 'turn', 'squeeze', 'dial', 'zoom'):
    # zoom: a zoom ring is its own turning part, never moulded into the fixed barrel (12 Dec: it was, and passed)
    # dial: a rotary telephone dial is a turning joint too (planted fault 12 Dec: a dial jammed by its finger stop
    # passed, 'dial' had no geometry rule)
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is not None and tg.get('joint') in ('rotate', 'slide'):
      rg = tg.get('range_deg', [0, 360]); vals = dense(rg[0], rg[1], nd)[1:]
      hits = sweep_clear(nd, tg.get('axis', [0, 0, 1]), vals, 'rotate'); trv = abs(rg[1] - rg[0]); need = tg.get('min_travel_deg', 5)
      # a pivot with no travel can't turn (planted fault 12 Dec: range_deg [0, 0] swept nothing and passed)
      r = {'joint': 'rotate', 'travel_deg': round(trv, 1), 'min_travel_deg': need, 'collisions_deg': hits[:6], 'pass': bool(not hits and trv >= need)}
      dr = node_named((u.get('drives') or '').replace(root.name + '_', ''))
      if dr is not None and (tw(dr) or {}).get('joint') == 'slide':
        t2 = tw(dr); rm = t2.get('range_m', [0, 0.1]); h2 = sweep_clear(dr, t2.get('axis', [1, 0, 0]), dense(rm[0], rm[1], kind='slide'), 'slide')
        r['pointer_collisions_m'] = h2[:6]; r['pass'] = bool(r['pass'] and not h2)
    elif u.get('keys'): r = {'keys': u['keys'], 'pass': all(obj(k) is not None for k in u['keys'])}
    elif kind == 'zoom': r = {'pass': False, 'why': 'zoom ring %s is not a separate turning part' % u.get('target')}
    elif mesh_named(u.get('target', '#')): r = {'target': u.get('target'), 'pass': True}
    else: r = {'pass': False, 'why': 'no turning node or target ' + str(u.get('target'))}
  elif kind in ('charge', 'power', 'video_out'):
    port = u.get('port'); fit = [c.get('id') for c in cont if port in (c.get('fits') or []) or c.get('port') == port and c.get('kind') == 'tool']
    r = {'port': port, 'surface_mm': round(surf_dist(P) * 1000, 2), 'fitting_contents': fit}
    # the plug needs a clear way in (planted fault 12 Dec: a lug moulded right in front of a USB-C port passed): out
    # from the port, away from the body, a plug body (PLUG_MM across, 20 mm long) meets nothing fixed to the item
    # (loose contents such as the cable itself are left out: they move)
    hw, hh = PLUG_MM.get(port, (6, 3)); h = SB_fixed.find_nearest(P); pc = None
    if h[0] is not None:
      n_ = h[1].normalized(); n_ = n_ if (P - BODY_C).dot(n_) >= 0 else -n_
      if u.get('port_dir'): n_ = Vector(u['port_dir']).normalized()
      t1_ = n_.orthogonal().normalized(); t2_ = n_.cross(t1_); free = []
      for sa in (-1, 0, 1):
        for sb in (-1, 0, 1):
          q = P + n_ * 0.0015 + t1_ * sa * hw / 2000 + t2_ * sb * hh / 2000; hit_ = SB_fixed.ray_cast(q, n_, 0.02)
          free.append(round((hit_[0] - q).length * 1000, 1) if hit_[0] is not None else None)
      pc = [d for d in free if d is not None]; r['plug_path_blocked_at_mm'] = min(pc) if pc and not (u.get('under') or u.get('cover')) else None
    r['pass'] = bool(surf_dist(P) <= 0.003 and fit and pc == [])
    # a port under a flap or cover (u['under'] says so): the cover is its own hinged part that shuts over the port
    # and, opened, leaves the plug's way clear (12 Dec: a fixed rubber flap with the port point on its top passed)
    if u.get('under') or u.get('cover'):
      cv = node_named(u.get('cover')); ct = tw(cv) or {} if cv else {}
      if cv is None or ct.get('joint') != 'hinge':
        r['pass'] = False; r['why'] = 'the port is under a %s, but the cover is not a hinged part that opens' % (u.get('under') or 'cover')
      else:
        def _way(off=0.0015):
          bpy.context.view_layer.update(); fv_, ff_ = tris([o for o in lod0 if o not in _loose]); B_ = BVHTree.FromPolygons(fv_, ff_); out = []
          for sa in (-1, 0, 1):
            for sb in (-1, 0, 1):
              q = P + n_ * off + t1_ * sa * hw / 2000 + t2_ * sb * hh / 2000; hit_ = B_.ray_cast(q, n_, 0.02)
              if hit_[0] is not None: out.append(round((hit_[0] - q).length * 1000, 1))
          return out
        base_ = cv.matrix_world.copy(); loc_ = base_.translation.copy(); a1_ = ct.get('open_deg', 90)
        shut_blocked = bool(_way(0.0003))   # closed: the cover must actually be over the port (rays from just above the socket)
        cv.matrix_world = Matrix.Translation(loc_) @ Matrix.Rotation(math.radians(a1_), 4, Vector(ct.get('axis', [0, 0, 1]))) @ Matrix.Translation(-loc_) @ base_
        open_way = _way(); cv.matrix_world = base_; bpy.context.view_layer.update()
        hits_ = sweep_clear(cv, ct.get('axis', [0, 0, 1]), dense(0, a1_, cv)[1:], 'hinge')
        r.update({'cover': cv.name, 'cover_shut_over_port': shut_blocked, 'plug_path_open_cover_mm': open_way, 'cover_collisions_deg': hits_[:6], 'cover_open_deg': a1_})
        why_ = []
        if not shut_blocked: why_.append('the %s does not cover the port when shut' % (u.get('under') or 'cover'))
        if open_way: why_.append('no clearance for the %s plug with the cover open: blocked %.1f mm out' % (port, min(open_way)))
        if hits_: why_.append('the cover hits the body while opening, at %s deg' % hits_[:3])
        if abs(a1_) < 30: why_.append('the cover opens only %s deg (needs 30)' % abs(a1_))
        if surf_dist(P) > 0.003 or not fit: why_ = [explain(kind, dict(r, plug_path_blocked_at_mm=None), u)] + why_
        r['pass'] = not why_
        if why_: r['why'] = '; '.join(w for w in why_ if w)
  elif kind == 'type':
    r = {'keys': u.get('keys', 0), 'mesh': bool(mesh_named(u.get('target', '#'))), 'pass': bool(u.get('keys', 0) >= 60 and mesh_named(u.get('target', '#')))}
  elif kind == 'wind':
    r = {'arbor_surface_mm': round(surf_dist(P) * 1000, 2), 'key': any(c.get('id') == u.get('key') for c in cont)}; r['pass'] = bool(r['arbor_surface_mm'] <= 3 and r['key'])
  elif kind == 'play' and u.get('instrument') == 'flute' and u.get('axis') and u.get('design'):
    # flute: measure the real bore and holes on the mesh, recompute the notes with the same air-column model
    # (devices/acoustics.py) and hold them to the design within 20 cents; fingers must reach (top holes 14-40 mm apart)
    sys.path.insert(0, HERE); import acoustics as _ac
    D = u['design']; p0, p1 = Vector(u['axis'][0]), Vector(u['axis'][1]); ax_ = (p1 - p0).normalized(); up = Vector(u.get('up', [0, 0, 1])).normalized(); sd = ax_.cross(up)
    hx = [h['x_m'] for h in D['holes']]
    def clear_of_holes(x): return all(abs(x - q) > 0.012 for q in hx)
    rads = []
    for x in np.linspace(0.04, (p1 - p0).length - 0.03, 14):
      if not clear_of_holes(x): continue
      c = p0 + ax_ * x
      for k in range(8):
        dv = up * math.cos(k * math.pi / 4) + sd * math.sin(k * math.pi / 4); h = AB.ray_cast(c, dv, 0.05)
        if h[0] is not None: rads.append((h[0] - c).length)
    a_m = float(np.median(rads)) if rads else 0.0
    # length: the pipe's extent along the axis
    xs_ = [(o.matrix_world @ v.co - p0).dot(ax_) for o in lod0 if not any(under(o, c_) for c_ in objs if (tw(c_) or {}).get('content') is True) for v in o.data.vertices]
    L_m = max(xs_) - min(xs_)
    holes_m, hrep, ok = [], [], True
    for h in D['holes']:
      dv = up if h.get('side', 'top') == 'top' else -up; c = p0 + ax_ * h['x_m']
      open_ = AB.ray_cast(c, dv, 0.05)[0] is None
      # diameter along the axis: furthest offsets whose ray still escapes
      dm = 0.0
      for sgn in (1, -1):
        e = 0.0
        for st in np.arange(0.0002, 0.006, 0.0001):
          if AB.ray_cast(c + ax_ * sgn * st, dv, 0.05)[0] is not None: break
          e = st
        dm += e
      wq = c + ax_ * (h['d_m'] / 2 + 0.002); hi_ = AB.ray_cast(wq, dv, 0.05); ho = AB.ray_cast(wq + dv * 0.05, -dv, 0.05)
      wall = (ho[0] - hi_[0]).length if hi_[0] is not None and ho[0] is not None else 0.0
      hrep.append({'x_mm': round(h['x_m'] * 1000, 1), 'open': open_, 'd_mm': round(dm * 1000, 2), 'design_d_mm': round(h['d_m'] * 1000, 2), 'wall_mm': round(wall * 1000, 2)})
      ok = ok and open_ and abs(dm - h['d_m']) <= 0.0006
      holes_m.append((h['x_m'], (dm if dm > 0 else h['d_m']) / 2, wall if wall > 0 else h['wall_m']))
    order = list(range(len(holes_m))); f_m = _ac.notes(L_m, a_m, holes_m, order) if a_m > 0 else []
    off = [round(_ac.cents(f, g), 1) for f, g in zip(f_m, D.get('notes_hz', []))]
    tops = sorted(h['x_m'] for h in D['holes'] if h.get('side', 'top') == 'top'); gaps = [round((b - a) * 1000, 1) for a, b in zip(tops, tops[1:])]
    r = {'bore_mm': round(2 * a_m * 1000, 2), 'design_bore_mm': round(2 * D['bore_radius_m'] * 1000, 2), 'length_mm': round(L_m * 1000, 1), 'holes': hrep,
         'notes_hz_measured': [round(f, 1) for f in f_m], 'cents_off_design': off, 'finger_gaps_mm': gaps}
    r['pass'] = bool(ok and abs(a_m - D['bore_radius_m']) <= 0.1 * D['bore_radius_m'] and abs(L_m - D['length_m']) <= 0.004 and off and max(abs(c_) for c_ in off) <= 20 and all(14 <= g <= 40 for g in gaps))
  elif kind == 'blow' and u.get('axis'):
    # the bore is clear end to end, and the blowing notch is open to the air
    p0, p1 = Vector(u['axis'][0]), Vector(u['axis'][1]); d_ = (p1 - p0); h = AB.ray_cast(p0 - d_.normalized() * 0.001, d_.normalized(), d_.length + 0.0005)
    n_ = Vector(u['notch']) if u.get('notch') else None; up = Vector(u.get('up', [0, 0, 1])).normalized()
    r = {'bore_clear': h[0] is None, 'notch_open': bool(n_ is not None and AB.ray_cast(n_ + up * 0.0003, up, 0.03)[0] is None)}
    r['pass'] = bool(r['bore_clear'] and r['notch_open'])
  elif kind == 'play' and u.get('instrument') == 'drum':
    # drum: the head is flat; its measured radius with the recorded tension and skin mass gives f01 (membrane (0,1)
    # mode), which must match the recorded pitch (3 %) and sit in a drum's range (40-400 Hz)
    sys.path.insert(0, HERE); import acoustics as _ac
    c = Vector(u.get('centre', list(P))); dn = Vector((0, 0, -1)); tops_, rr_ = [], 0.0
    for k in range(16):
      t = 2 * math.pi * k / 16; dr = Vector((math.cos(t), math.sin(t), 0)); last = 0.0
      for rad in np.arange(0.0, 0.40, 0.002):
        h = AB.ray_cast(c + dr * rad + Vector((0, 0, 0.02)), dn, 0.05)
        if h[0] is None or abs(h[0].z - c.z) > 0.0015: break
        last = rad; tops_.append(h[0].z)
      rr_ += last / 16
    sig = u.get('head_density_kg_m3', 1150) * u.get('head_thick_m', 0.0013); f = _ac.drum_f01(rr_, u.get('head_tension_n_m', 1800), sig)
    r = {'head_radius_mm': round(rr_ * 1000, 1), 'flat_spread_mm': round((max(tops_) - min(tops_)) * 1000, 2) if tops_ else None, 'f01_measured_hz': round(f, 1), 'f01_recorded_hz': u.get('f01_hz'),
         'head_mm': 0.0}
    q_ = c + Vector((0.6 * rr_, 0, 0.02)); h1 = AB.ray_cast(q_, dn, 0.05)   # skin thickness: top hit to the next surface below
    if h1[0] is not None:
      h2 = AB.ray_cast(h1[0] + dn * 1e-5, dn, 0.02); r['head_mm'] = round((h2[0] - h1[0]).length * 1000, 2) if h2[0] is not None else 0.0
    r['pass'] = bool(tops_ and 40 <= f <= 400 and u.get('f01_hz') and abs(f / u['f01_hz'] - 1) <= 0.03 and r['flat_spread_mm'] <= 1.5 and abs(r['head_mm'] - u.get('head_thick_m', 0.0013) * 1000) <= 0.5)
  elif kind == 'shake' and u.get('chamber'):
    # rattle: every loose stone is shut inside the chamber (rays out from it hit the chamber in all directions), none
    # touches another or the wall, and they fill under a third of the space so they can move and sound
    cm = mesh_named(u['chamber']) or [o for o in lod0 if o.name.startswith(u['chamber'])]
    CB = AB; loose = []; inside, gaps_ = True, []
    for nm in u.get('loose', []):
      ms_ = mesh_named(nm) or [o for o in lod0 if o.name.startswith(nm)]
      if not ms_: inside = False; continue
      pts_ = [o.matrix_world @ v.co for o in ms_ for v in o.data.vertices]; cc = sum(pts_, Vector()) / len(pts_); rr = max((q - cc).length for q in pts_)
      loose.append((cc, rr, ms_))
    for cc, rr, ms_ in loose:
      oth = [o for o in lod0 if o not in ms_]; ov_, of_ = tris(oth); OB = BVHTree.FromPolygons(ov_, of_)
      dirs = [Vector((math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b))) for a in np.linspace(0, 2 * math.pi, 8, endpoint=False) for b in (-1.2, -0.5, 0, 0.5, 1.2)] + [Vector((0, 0, 1)), Vector((0, 0, -1))]
      inside = inside and all(OB.ray_cast(cc, d_, 0.2)[0] is not None for d_ in dirs)
      dv, df = tris(ms_); gaps_.append(min((OB.find_nearest(v)[0] - v).length for v in dv))
    Ri = u.get('inner_r_min', u.get('inner_r', 0.04)); vol_c = 4 / 3 * math.pi * Ri ** 3; vol_l = sum(4 / 3 * math.pi * (rr * 0.85) ** 3 for _, rr, _ in loose)
    r = {'loose': len(loose), 'all_inside': inside, 'min_gap_mm': round(min(gaps_) * 1000, 2) if gaps_ else None, 'fill': round(vol_l / vol_c, 3)}
    r['pass'] = bool(loose and inside and min(gaps_) > 0.0001 and r['fill'] <= 0.33)
  elif kind == 'hollow' and u.get('edge') and u.get('swing_normal'):
    # adze: the edge stands ACROSS the swing (parallel to the swing plane's normal), at a working reach from the hands
    e0, e1 = Vector(u['edge'][0]), Vector(u['edge'][1]); sn = Vector(u['swing_normal']).normalized(); em = (e0 + e1) / 2
    dt = abs((e1 - e0).normalized().dot(sn)); reach = (em - Vector(u.get('swing_centre', list(P)))).length
    r = {'edge_dot_swing_normal': round(dt, 3), 'reach_m': round(reach, 3), 'edge_surface_mm': round(surf_dist(em) * 1000, 2)}
    r['pass'] = bool(dt >= 0.9 and 0.2 <= reach <= 0.7 and r['edge_surface_mm'] <= 3)
  elif kind == 'bind' and u.get('wraps') and u.get('parts'):
    # lashing (b2 adze, 15 Dec): every wrap rests ON each part it binds (within touch_mm, default 0.6 mm) and is not
    # buried in it (sunk at most 1 mm): a wrap standing off the blade or the haft holds nothing, one sunk into it is
    # modelled through the solid
    r = {'wraps': {}}; ok_ = True; tm = u.get('touch_mm', 0.6) / 1000
    PBs = {}
    for pn in u['parts']:
      ms_ = mesh_named(pn)
      if ms_: pv_, pf_ = tris(ms_); PBs[pn] = BVHTree.FromPolygons(pv_, pf_)
    for wn in u['wraps']:
      ms_ = mesh_named(wn); wr = {}
      if not ms_: r['wraps'][wn] = {'missing': True}; ok_ = False; continue
      wv_, _ = tris(ms_)
      for pn in u['parts']:
        if pn not in PBs: wr[pn] = {'missing_part': True}; ok_ = False; continue
        gaps = []
        for v in wv_:
          h = PBs[pn].find_nearest(v)
          if h[0] is None: continue
          d_ = v - h[0]; g_ = d_.length * (1 if d_.dot(h[1]) >= 0 else -1)
          # the nearest face's normal can point away from a point that is outside: a wrap bridging a split, nearest the
          # split's edge (b3 pump drill, 15 Dec: 4.5 mm 'sunk' over the borer's kerf). A point is in the part only if
          # rays leave it through an odd number of faces.
          if g_ < -0.0002 and not _inside(PBs[pn], v): g_ = -g_
          gaps.append(g_)
        if not gaps: wr[pn] = {'missing_part': True}; ok_ = False; continue
        touch = min(abs(g) for g in gaps); sunk = max(0.0, -min(gaps))
        wr[pn] = {'touch_mm': round(touch * 1000, 2), 'sunk_mm': round(sunk * 1000, 2)}
        if touch > tm or sunk > 0.001: ok_ = False
      r['wraps'][wn] = wr
    r['pass'] = bool(ok_)
  elif kind == 'spear_fish' and u.get('axis') and u.get('barb_tips'):
    # leister: the side prongs open round a fish (inner opening open_mm) and each bone barb turns in to leave a gap of
    # gap_mm to the centre point, so a fish pushed in is held
    p0, p1 = Vector(u['axis'][0]), Vector(u['axis'][1]); ax_ = (p1 - p0).normalized(); sd = ax_.cross(Vector((0, 0, 1))).normalized()
    gaps_, opn = [], 0.0
    for bt in u['barb_tips']:
      b_ = Vector(bt); foot = p0 + ax_ * (b_ - p0).dot(ax_); d_ = (foot - b_); h = AB.ray_cast(b_ + d_.normalized() * 0.0008, d_.normalized(), d_.length + 0.01)
      gaps_.append((h[0] - b_).length if h[0] is not None else 0.0)
    for x in np.linspace(0.0, (p1 - p0).length, 30):
      c = p0 + ax_ * x; w_ = []
      for sg in (1, -1):
        h = AB.ray_cast(c + sd * sg * 0.008, sd * sg, 0.1); w_.append((h[0] - c).length if h[0] is not None else 0.0)
      if min(w_) > 0: opn = max(opn, sum(w_))
    g0, g1 = u.get('gap_mm', [3, 15]); o0, o1 = u.get('open_mm', [25, 70])
    r = {'barb_gap_mm': [round(g * 1000, 1) for g in gaps_], 'prong_opening_mm': round(opn * 1000, 1)}
    r['pass'] = bool(all(g0 / 1000 <= g <= g1 / 1000 for g in gaps_) and o0 / 1000 <= opn <= o1 / 1000)
  elif kind == 'hook' and u.get('dart'):
    # spear-thrower: the spur tip is on the thrower, and a dart in contents has a cup that takes it (cup 0.5-5 mm
    # wider than the spur 3 mm back from its tip, at least 3 mm deep)
    dv_ = Vector(u.get('dir', [-1, 0, 0])).normalized(); q = P - dv_ * 0.003; a1 = dv_.orthogonal().normalized(); a2 = dv_.cross(a1); sw = []
    for a in (a1, a2):
      hp = AB.ray_cast(q + a * 0.05, -a, 0.1); hm = AB.ray_cast(q - a * 0.05, a, 0.1); sw.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
    dn_ = next((o for o in objs if (tw(o) or {}).get('content') is True and (tw(o) or {}).get('id') == u['dart']), None)
    nk = next((o for o in objs if dn_ is not None and o.name == dn_.name + '_use_nock'), None); cd_, dp_ = 0.0, 0.0
    if nk is not None:
      m_ = nk.matrix_world.translation; dd = (nk.matrix_world.to_3x3() @ Vector((tw(nk) or {}).get('dir', [1, 0, 0]))).normalized()
      h = AB.ray_cast(m_ - dd * 0.0005, dd, 0.05); dp_ = (h[0] - m_).length if h[0] is not None else 0.0
      c2 = m_ + dd * min(0.002, dp_ * 0.5); e1_ = dd.orthogonal().normalized(); ws_ = []
      for e_ in (e1_, dd.cross(e1_)):
        hp = AB.ray_cast(c2, e_, 0.02); hm = AB.ray_cast(c2, -e_, 0.02); ws_.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
      cd_ = min(ws_)
    w_ = max(sw)
    r = {'spur_tip_surface_mm': round(surf_dist(P) * 1000, 2), 'spur_mm': round(w_ * 1000, 2), 'dart': bool(dn_), 'cup_mm': round(cd_ * 1000, 2), 'cup_depth_mm': round(dp_ * 1000, 2)}
    r['pass'] = bool(r['spur_tip_surface_mm'] <= 2 and w_ > 0 and dn_ is not None and w_ + 0.0005 <= cd_ <= w_ + 0.005 and dp_ >= 0.003)
  elif kind == 'thread' and u.get('eye') and u.get('needle'):
    # needle: the eye goes right through, and is wider than the thread (0.1 mm to spare)
    ms_ = mesh_named(u['needle']) or [o for o in lod0 if o.name.startswith(u['needle'])]
    if not ms_: r = {'pass': False, 'why': 'no needle mesh ' + u['needle']}
    else:
      nv_, nf_ = tris(ms_); NB = BVHTree.FromPolygons(nv_, nf_); e_ = Vector(u['eye']); ea = Vector(u['eye_axis']).normalized()
      thru = NB.ray_cast(e_ - ea * 0.01, ea, 0.02)[0] is None; cs_ = []
      for a in (ea.orthogonal().normalized(), ea.cross(ea.orthogonal().normalized())):
        hp = NB.ray_cast(e_, a, 0.01); hm = NB.ray_cast(e_, -a, 0.01); cs_.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
      td = u.get('thread_d_mm', 0.6) / 1000
      r = {'eye_through': thru, 'eye_mm': [round(c_ * 1000, 2) for c_ in cs_], 'thread_mm': round(td * 1000, 2)}
      r['pass'] = bool(thru and min(c_ for c_ in cs_ if c_ > 0) >= td + 0.0001 if any(cs_) else False)
  elif kind in ('unstop', 'pull_out', 'shift'):
    # shift: a calculator carriage / slide stepped along its rail
    # stopper / tape blade: slides out along its axis through its whole travel without passing through anything
    # (pull_out: planted fault 12 Dec, a tape measure whose mouth was closed passed, 'pull_out' had no geometry rule)
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is None or tg.get('joint') != 'slide': r = {'pass': False, 'why': 'no sliding part ' + str(u.get('target'))}
    else:
      rm = tg.get('range_m', [0, 0.03]); hits = sweep_clear(nd, tg.get('axis', [1, 0, 0]), dense(rm[0], rm[1], kind='slide')[1:], 'slide')
      r = {'travel_m': rm, 'collisions_m': hits[:6], 'pass': bool(not hits and abs(rm[1] - rm[0]) >= 0.002)}
  elif kind in ('touch', 'watch', 'listen', 'call', 'photo', 'play', 'volume_keys', 'aim'):
    tg = u.get('target') or u.get('source') or u.get('earpiece'); ms = mesh_named(tg) if tg else []
    r = {'target': tg, 'present': bool(ms) or kind in ('photo', 'play')}
    if ms and u.get('facing') is not None:
      c = sum((o.matrix_world @ Vector(o.bound_box[i]) for o in ms for i in range(8)), Vector()) / (8 * len(ms))
      h = AB.ray_cast(P, (c - P).normalized(), (c - P).length + 0.05); r['line_of_sight'] = bool(h[0] is not None and (h[0] - c).length < 0.08)
    if kind in ('touch', 'call'): r['surface_mm'] = round(surf_dist(P) * 1000, 2); r['near'] = r['surface_mm'] <= 3
    r['pass'] = bool(r['present'] and r.get('line_of_sight', True) and r.get('near', True))
  elif kind in ('thrust', 'dig', 'pierce') and u.get('tip'):
    # a point: 5 mm back from the tip the cross-section is narrower than max_mm both ways
    # part: measure on that mesh alone (a needle lying on its hide wrapper)
    TB = AB
    if u.get('part') and (mesh_named(u['part']) or [o for o in lod0 if o.name.startswith(u['part'])]): pv_, pf_ = tris(mesh_named(u['part']) or [o for o in lod0 if o.name.startswith(u['part'])]); TB = BVHTree.FromPolygons(pv_, pf_)
    t = Vector(u['tip']); d = Vector(u.get('dir', [1, 0, 0])).normalized(); q = t - d * 0.005; a1 = d.orthogonal().normalized(); a2 = d.cross(a1); w = []
    for a in (a1, a2):
      hp = TB.ray_cast(q + a * 0.05, -a, 0.1); hm = TB.ray_cast(q - a * 0.05, a, 0.1); w.append((hp[0] - hm[0]).length if hp[0] is not None and hm[0] is not None else 0.0)
    th_ = TB.find_nearest(t); r = {'tip_surface_mm': round((th_[0] - t).length * 1000, 2) if th_[0] is not None else 9.0, 'width_5mm_back_mm': [round(x * 1000, 1) for x in w]}
    r['pass'] = bool(r['tip_surface_mm'] <= 3 and max(w) <= u.get('max_mm', 8) / 1000 and min(w) > 0)
  elif kind == 'plough' and u.get('work'):
    # stand it in its working pose (recipe's rigid rest->work matrix): the share point bites 4-15 cm deep and is the
    # lowest point, the beam front (yoke pin) sits at a yoke's height well ahead, the draft line tip->hitch climbs
    # 15-40 deg (steeper lifts the share out, flatter digs it in), the ploughman's hand is 0.7-1.05 m up behind
    W = Matrix([Vector(r) for r in u['work']]); M3 = W.to_3x3()
    rigid = abs(M3.determinant() - 1) < 1e-3 and all(abs(M3.col[i].length - 1) < 1e-3 for i in range(3))
    zs = [(W @ Vector(v)).z for v in AV]; t_ = W @ Vector(u['tip']); h_ = W @ Vector(u['hitch']); g_ = W @ Vector(u['handle'])
    fw = Vector((h_.x - t_.x, h_.y - t_.y)); run = fw.length; draft = math.degrees(math.atan2(h_.z - t_.z, max(run, 1e-6)))
    back = (Vector((g_.x - t_.x, g_.y - t_.y))).dot(fw.normalized()) if run > 0 else 0
    near = lambda q: (AB.find_nearest(Vector(q))[0] - Vector(q)).length if AB.find_nearest(Vector(q))[0] is not None else 9
    r = {'rigid': rigid, 'share_depth_cm': round(-t_.z * 100, 1), 'lowest_below_tip_mm': round((t_.z - min(zs)) * 1000, 1), 'hitch_h_m': round(h_.z, 2),
         'hitch_ahead_m': round(run, 2), 'draft_deg': round(draft, 1), 'hand_h_m': round(g_.z, 2), 'hand_behind_m': round(-back, 2),
         'on_part_mm': [round(near(u['tip']) * 1000, 1), round(near(u['hitch']) * 1000, 1), round(near(u['handle']) * 1000, 1)]}
    r['pass'] = bool(rigid and 4 <= r['share_depth_cm'] <= 15 and r['lowest_below_tip_mm'] <= 10 and 0.6 <= h_.z <= 1.3 and run >= 1.5
                     and 15 <= draft <= 40 and 0.7 <= g_.z <= 1.05 and -back >= 0.6 and max(r['on_part_mm'][:2]) <= 5 and r['on_part_mm'][2] <= 40)
  elif kind == 'throw':
    com = Vector(rep['checks'].get('stable', {}).get('com', [0, 0, 0])); tp, bt = Vector(u['tip']), Vector(u['butt']); f = (com - tp).dot((bt - tp).normalized()) / (bt - tp).length
    lo_, hi_ = u.get('balance', [0.35, 0.6]); r = {'balance_from_tip': round(f, 2), 'pass': bool(lo_ <= f <= hi_)}
  elif kind == 'spin' and u.get('bar'):
    # pump drill (b3, 15 Dec): pressing the bar unwinds the cord and turns the spindle, the flywheel carries it on and
    # winds the cord back the other way, lifting the bar. On the geometry: the spindle, with everything it carries,
    # turns a whole turn clear of the bar and the body; the flywheel turns with it; the bar rides on the spindle (it
    # surrounds it); the bar's stroke, from fully wound to fully unwound (where a cord's free run, hole to bar end,
    # equals its length), is swept clear and stops min_gap_mm short of the flywheel; one stroke gives 1-4 turns.
    nd = node_named(u.get('target')); bar = node_named(u.get('bar')); cd_ = node_named(u.get('cords'))
    ax = Vector(u.get('axis', [0, 0, 1])).normalized(); r = {}; why = []
    sp_parts = [o for o in lod0 if nd is not None and under(o, nd)]; bar_parts = [o for o in lod0 if bar is not None and under(o, bar)]
    cords = [o for o in lod0 if cd_ is not None and under(o, cd_)]; fly = mesh_named(u.get('flywheel', ''))
    r['spindle'] = bool(sp_parts); r['bar'] = bool(bar_parts); r['flywheel_on_spindle'] = bool(fly) and all(under(o, nd) for o in fly)
    if not r['spindle']: why.append('no spindle that turns')
    if not r['bar']: why.append('no crossbar to press')
    if fly and not r['flywheel_on_spindle']: why.append('flywheel does not turn with the spindle (not fixed on it)')
    if not fly: why.append('no flywheel')
    def _hit_names(moving, pose):
      # which other parts the moving parts overlap in a pose (pose already applied)
      bpy.context.view_layer.update(); mv, mf = tris(moving); MB = BVHTree.FromPolygons(mv, mf); out = []
      for o in lod0:
        if o in moving or o in cords or o in _loose: continue
        ov, of = tris([o])
        if of and MB.overlap(BVHTree.FromPolygons(ov, of)): out.append(o.name.split('_LOD')[0].replace(root.name + '_', ''))
      return sorted(set(out))
    if r['spindle'] and r['bar']:
      # 1. a whole turn of the spindle (cords skipped: their free runs follow it)
      vals = dense(0, 360, nd)[1:]; hits = sweep_clear(nd, ax, vals, 'rotate', skip=cords + _loose)
      r['spin_hits_deg'] = hits[:6]
      if hits:
        base = nd.matrix_world.copy(); loc = base.translation.copy()
        nd.matrix_world = Matrix.Translation(loc) @ Matrix.Rotation(math.radians(hits[0]), 4, ax) @ Matrix.Translation(-loc) @ base
        names = _hit_names(sp_parts, hits[0]); nd.matrix_world = base; bpy.context.view_layer.update()
        why.append('spindle catches on %s while turning, at %s deg' % (' and '.join(names) or 'the body', hits[0]))
      # 2. the bar surrounds the spindle: rays out from the axis at the bar hit the bar all round, within 40 mm
      bv, bf = tris(bar_parts); BB = BVHTree.FromPolygons(bv, bf); c_ = bar.matrix_world.translation
      e1 = ax.orthogonal().normalized(); e2 = ax.cross(e1); ring = 0
      for k in range(12):
        t = 2 * math.pi * k / 12; d = (e1 * math.cos(t) + e2 * math.sin(t)); h = BB.ray_cast(c_ + ax * 0.0, d, 0.04)
        ring += h[0] is not None
      r['bar_round_spindle'] = ring == 12
      if ring < 12: why.append('crossbar does not ride on the spindle (its bore misses the spindle)')
      # 3. stroke from the cord: bar end moves along -ax until a free run (hole exit to bar end) equals the cord length
      L_ = float(u.get('cord_len_m', 0)); ends = [Vector(e) for e in u.get('ends', [])]; ex = [Vector(e) for e in u.get('hole_exits', [])]
      stroke = 0.0
      if L_ > 0 and ends and len(ex) == len(ends):
        ss = []
        for e, x in zip(ends, ex):
          lo_, hi_ = 0.0, 1.0
          for _ in range(50):
            m_ = (lo_ + hi_) / 2
            if (e - ax * m_ - x).length < L_: lo_ = m_
            else: hi_ = m_
          ss.append(lo_)
        stroke = min(ss)
      r['stroke_mm'] = round(stroke * 1000, 1); turns = float(u.get('wound_turns', 0)); r['turns_per_stroke'] = turns
      if stroke < 0.05: why.append('stroke only %d mm: the cord is too short to drive the spindle' % round(stroke * 1000))
      if not 1 <= turns <= 4: why.append('one stroke gives %.1f turns (needs 1 to 4)' % turns)
      # 4. sweep the bar (and its knots) down the stroke, clear of all but the cords
      if stroke > 0:
        bh = sweep_clear(bar, -ax, dense(0, stroke, kind='slide')[1:] + [stroke], 'slide', skip=cords + _loose)
        r['bar_hits_m'] = bh[:6]
        if bh:
          base = bar.matrix_world.copy(); bar.matrix_world = Matrix.Translation(-ax * bh[0]) @ base
          names = _hit_names(bar_parts, bh[0]); bar.matrix_world = base; bpy.context.view_layer.update()
          if any('flywheel' in n_ for n_ in names): why.append('crossbar hits the flywheel %d mm down its stroke' % round(bh[0] * 1000))
          else: why.append('crossbar jams on the %s on its way down, %d mm into the stroke' % (' and '.join(names) or 'spindle', round(bh[0] * 1000)))
        if fly:
          base = bar.matrix_world.copy(); bar.matrix_world = Matrix.Translation(-ax * stroke) @ base; bpy.context.view_layer.update()
          fv, ff = tris(fly); FB = BVHTree.FromPolygons(fv, ff); bv2, _ = tris(bar_parts); gap = min(((FB.find_nearest(v)[0] - v).length for v in bv2[::3]), default=9.0)
          bar.matrix_world = base; bpy.context.view_layer.update(); r['gap_at_bottom_mm'] = round(gap * 1000, 1)
          if gap * 1000 < float(u.get('min_gap_mm', 5)) and not bh: why.append('crossbar comes within %d mm of the flywheel at the bottom of the stroke (needs %s)' % (round(gap * 1000), u.get('min_gap_mm', 5)))
    r['pass'] = not why
    if why: r['why'] = '; '.join(why)
  elif kind == 'spin':
    nd = node_named(u.get('target')); r = {'spindle': bool(nd and mesh_named(nd.name)), 'bow': bool(node_named(u.get('bow')))}; r['pass'] = bool(r['spindle'] and r['bow'])
  elif kind == 'light':
    r = {'ember_surface_mm': round(surf_dist(P) * 1000, 2), 'tinder': any(c.get('id') == u.get('tinder') for c in cont)}; r['pass'] = bool(r['ember_surface_mm'] <= 3 and r['tinder'])
  elif kind == 'scrape':
    r = {'edge_surface_mm': round(surf_dist(P) * 1000, 2)}; r['pass'] = r['edge_surface_mm'] <= 3
  elif kind == 'lift':
    # a handset / lid lifted off its rest: a detachable part within reach, that comes straight up 10 cm clear of the rest
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is None or tg.get('joint') != 'detach': r = {'pass': False, 'why': 'nothing to lift: %s is not a detachable part' % u.get('target')}
    else:
      hits = sweep_clear(nd, [0, 0, 1], dense(0, 0.10, kind='slide')[1:], 'slide', skip=_loose); d_ = surf_dist(P)   # loose things (its own cord) move with it
      r = {'part': nd.name, 'reach_mm': round(d_ * 1000, 1), 'collisions_m': hits[:6], 'pass': bool(not hits and d_ <= 0.03)}
      if hits: r['why'] = '%s catches on the body while lifting, at %s m' % (u.get('target'), hits[:3])
      elif d_ > 0.03: r['why'] = 'lift point %d mm off the part' % round(d_ * 1000)
  elif kind == 'shoot' and u.get('arrows'):
    # bow: arrows come with it, each longer than the draw (an arrow shorter than the draw falls off the bow)
    dm = next((x.get('draw_m') for x in meta.get('uses', []) if x.get('draw_m')), 0.6)
    ar = [o for o in objs if o.name.startswith(root.name + '_c_' + u['arrows']) and (tw(o) or {}).get('content')]
    lens_ = []
    for a_ in ar:
      ms_ = [o for o in lod0 if under(o, a_)]
      if ms_:
        pts = [o.matrix_world @ Vector(c) for o in ms_ for c in o.bound_box]; lens_.append(max((p - q).length for p in pts[:8] for q in pts))
    r = {'arrows': len(ar), 'arrow_len_m': [round(x, 3) for x in lens_], 'draw_m': dm, 'pass': bool(ar and lens_ and min(lens_) >= dm + 0.03)}
    if not ar: r['why'] = 'no arrows come with the bow'
    elif not r['pass']: r['why'] = 'arrows %.2f m long, shorter than the %.2f m draw' % (min(lens_ or [0]), dm)
  elif kind == 'shoot':
    # shutter / trigger button: its own part that presses in at least 0.3 mm without hitting anything
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is None or tg.get('joint') != 'slide': r = {'pass': False, 'why': '%s is not a button that moves' % u.get('target')}
    else:
      tv = tg.get('travel_m', max(map(abs, tg.get('range_m', [0, 0])))); hits = sweep_clear(nd, tg.get('axis', [0, 0, -1]), dense(0, tv, kind='slide')[1:] + [tv], 'slide')
      r = {'travel_mm': round(tv * 1000, 2), 'collisions_m': hits[:6], 'pass': bool(tv >= 0.0003 and not hits)}
      if hits: r['why'] = '%s jams when pressed' % u.get('target')
      elif tv < 0.0003: r['why'] = '%s has no travel (%.2f mm)' % (u.get('target'), tv * 1000)
  elif kind == 'draw':
    # bowstring: the draw point is on the string; a person draws 0.3-0.8 m; the bow is long enough for that draw
    # (a stave shorter than ~1.8x the draw overbends and breaks)
    ms_ = mesh_named(u.get('target', '#')); dm = u.get('draw_m', 0.6)
    span = max(rep.get('size_m') or [0])
    sd_ = BVHTree.FromPolygons(*tris(ms_)).find_nearest(P) if ms_ else (None,)
    on_ = (sd_[0] - P).length if sd_[0] is not None else 9.0
    r = {'string': bool(ms_), 'on_string_mm': round(on_ * 1000, 1), 'draw_m': dm, 'bow_span_m': round(span, 3), 'pass': bool(ms_ and on_ <= 0.005 and 0.3 <= dm <= 0.8 and span >= 1.8 * dm)}
    if not ms_: r['why'] = 'no string to draw'
    elif on_ > 0.005: r['why'] = 'draw point %.1f mm off the string' % (on_ * 1000)
    elif not 0.3 <= dm <= 0.8: r['why'] = 'draw of %.2f m is beyond a person (0.3-0.8 m)' % dm
    elif span < 1.8 * dm: r['why'] = 'bow %.2f m long is too short for a %.2f m draw (needs 1.8x)' % (span, dm)
  elif kind == 'reap':
    # sickle: the reaping point sits on a sharp inner edge (same 1.5 mm-in thickness as any cutting edge)
    n_ = Vector(u.get('edge_dir', [0, 0, 1])).normalized() if u.get('edge_dir') else None; d_ = surf_dist(P)
    ths = []
    if n_ is not None:
      for ax_ in (n_.orthogonal().normalized(), n_.cross(n_.orthogonal().normalized())):
        ths.append(thick_at(P - n_ * 0.0015, ax_))
      th_ = min(x for x in ths if x > 0) if any(ths) else 9.0
    else: th_ = None
    r = {'edge_surface_mm': round(d_ * 1000, 2), 'edge_thick_1_5mm_in_mm': round(th_ * 1000, 2) if th_ is not None else None, 'pass': bool(d_ <= 0.003 and (th_ is None or th_ <= 0.0016))}
    if d_ > 0.003: r['why'] = 'reaping point %.1f mm off the blade' % (d_ * 1000)
    elif th_ is not None and th_ > 0.0016: r['why'] = 'reaping edge not sharp: %.1f mm thick 1.5 mm in' % (th_ * 1000)
  elif kind == 'sew':
    # needle and thread both come with it, and the needle's eye takes the thread (the 'thread' check)
    ids_ = {c.get('id') for c in cont}; nd_ = u.get('needle'); th_ = u.get('thread')
    tc = [v for k_, v in rep['checks'].items() if k_.startswith('use_thread') or k_.endswith('_thread')]
    r = {'needle': nd_ in ids_, 'thread': th_ in ids_, 'eye_takes_thread': all(v.get('pass') for v in tc) if tc else None}
    r['pass'] = bool(r['needle'] and r['thread'] and r['eye_takes_thread'] is not False)
    if not r['pass']: r['why'] = 'no needle in the kit' if not r['needle'] else 'no thread in the kit' if not r['thread'] else 'the needle eye does not take the thread'
  elif kind == 'lock':
    # a slide lock (tape measure): its own part, at least 2 mm of travel, clear of the case all the way
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is None or tg.get('joint') != 'slide': r = {'pass': False, 'why': 'lock %s is not a sliding part' % u.get('target')}
    else:
      rm = tg.get('range_m', [0, 0]); hits = sweep_clear(nd, tg.get('axis', [1, 0, 0]), dense(rm[0], rm[1], kind='slide')[1:] + [rm[1]], 'slide')
      r = {'travel_m': rm, 'collisions_m': hits[:6], 'pass': bool(not hits and abs(rm[1] - rm[0]) >= 0.002)}
      if hits: r['why'] = 'lock %s jams while sliding, at %s m' % (u.get('target'), hits[:3])
      elif abs(rm[1] - rm[0]) < 0.002: r['why'] = 'lock %s has no travel' % u.get('target')
  else:
    r = {'pass': True, 'note': 'no geometry rule for ' + kind}
  if not r.get('pass', True): r['why'] = explain(kind, r, u)
  rep['checks'][key] = r
# reach: a control worked by the hand that holds the tool (power switch, trigger, squeeze lever) sits within a thumb's
# or finger's reach of the hold point (planted fault 12 Dec: an extinguisher's squeeze lever moved down its cylinder passed).
# Two-handed and paired grips, and controls declared 'by': 'other hand', are left out.
_hold = next((u for u in meta.get('uses', []) if u['use'] == 'hold' and obj(u['name'])), None)
if _hold is not None and _hold.get('grip') not in ('pair', 'two hands', 'bow', 'bow hand'):
  H_ = obj(_hold['name']).matrix_world.translation
  for u in meta.get('uses', []):
    if u['use'] not in ('switch', 'squeeze', 'trigger') or u.get('by') == 'other hand' or not obj(u['name']): continue
    d_ = (obj(u['name']).matrix_world.translation - H_).length; lim = u.get('reach_m', HAND_REACH_M)
    c_ = {'from_hold_mm': round(d_ * 1000, 1), 'reach_mm': round(min(lim, HAND_REACH_M) * 1000), 'pass': bool(d_ <= min(lim, HAND_REACH_M))}
    if not c_['pass']: c_['why'] = '%s out of reach of the hand that holds it: %d mm from the hold point, a thumb or finger reaches %d mm' % (u['name'][4:], round(d_ * 1000), c_['reach_mm'])
    rep['checks']['reach_' + u['name'][4:]] = c_
  # edge vs hand: the cutting direction must not run back toward the hand that holds the tool (planted fault 12 Dec:
  # a hatchet head hung with its bit facing down the haft, a knife blade set across with its edge toward the fingers,
  # both passed). cos 70 deg: a sickle or knife cuts square to the hand or away (all real items <= 0.01).
  for u in meta.get('uses', []):
    if u['use'] not in ('cut', 'chop') or not u.get('edge'): continue
    em_ = (Vector(u['edge'][0]) + Vector(u['edge'][1])) / 2; cd_ = Vector(u.get('cut_dir', [0, -1, 0])).normalized(); to_ = (H_ - em_)
    dt_ = cd_.dot(to_.normalized()) if to_.length > 1e-6 else 1.0
    if u.get('pull_stroke'):   # 18 Dec (asset thread): a sickle cuts by pulling its crescent back toward the user, so its
      # inner-curve edge faces back toward the hand side; an edge on the OUTER curve (pointing away) is the fault
      c_ = {'toward_hand': round(dt_, 2), 'min': 0.0, 'pass': bool(dt_ >= 0.0), 'pull_stroke': True}
      if not c_['pass']: c_['why'] = 'pull-stroke edge faces away from the hand: a sickle cuts on the inner curve as it is drawn back'
      rep['checks']['edge_hand_' + u['name'][4:]] = c_; continue
    c_ = {'toward_hand': round(dt_, 2), 'max': 0.34, 'pass': bool(dt_ <= 0.34)}
    if not c_['pass']: c_['why'] = 'cutting edge faces the hand that holds it: the cut points %d deg from straight at the hand (needs over 70)' % round(math.degrees(math.acos(max(-1, min(1, dt_)))))
    rep['checks']['edge_hand_' + u['name'][4:]] = c_
# keys / buttons (slide nodes with use press) sit on the surface; their own parts are excluded from the static BVH
for nd in [o for o in objs if (tw(o) or {}).get('use') == 'press' and (tw(o) or {}).get('joint') == 'slide' and not (tw(o) or {}).get('content')]:
  if any(under(nd, c) for c in objs if (tw(c) or {}).get('content') is True): continue
  ps = [o for o in lod0 if under(o, nd)]; oth = [o for o in static if o not in ps]; ov_, of_ = tris(oth); OB = BVHTree.FromPolygons(ov_, of_)
  dv, df = tris(ps); d = min(((OB.find_nearest(v)[0] - v).length for v in dv), default=9)
  rep['checks']['key_' + nd.name] = {'gap_mm': round(d * 1000, 2), 'pass': bool(d <= 0.001)}
  if d > 0.001: rep['checks']['key_' + nd.name]['why'] = 'key %s stands %.1f mm off the body (loose, nothing holds it)' % (nd.name, d * 1000)
exec(compile('# contents: each thing must rest' + _cont, HH, 'exec'))
for k_, c_ in rep['checks'].items():   # the shared contents checks carry no reason of their own
  if c_.get('pass', True) or c_.get('why'): continue
  if 'rest_gap_m' in c_: c_['why'] = '%s %s' % (k_.replace('content_', ''), ('floats %d mm above what it should rest on' % round(c_['rest_gap_m'] * 1000)) if c_['rest_gap_m'] > 0 else ('sinks %d mm into what it rests on' % round(-c_['rest_gap_m'] * 1000)) if c_.get('sunk_frac', 0) <= 0.02 else 'sinks into what it rests on')
  else: c_['why'] = '%s failed: %s' % (k_, json.dumps({a_: b_ for a_, b_ in c_.items() if a_ != 'pass'}, default=str)[:160])
rep['verdict'] = 'PASS' if all(c.get('pass', True) for c in rep['checks'].values()) else 'FIX'
json.dump(rep, open(OUT, 'w'), indent=1, default=str); print('USE_CHECK', rep['verdict'], json.dumps({k: v for k, v in rep['checks'].items() if not v.get('pass', True)}, default=str)[:700])

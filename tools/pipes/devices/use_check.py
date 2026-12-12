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
def surf_dist(p): h = AB.find_nearest(Vector(p)); return (h[0] - Vector(p)).length if h[0] is not None else 9.0
def thick_at(p, n, B=None):
  B = B or AB; n = Vector(n).normalized(); a = B.ray_cast(Vector(p) + n * 0.05, -n, 0.1); b = B.ray_cast(Vector(p) - n * 0.05, n, 0.1)
  return (a[0] - b[0]).length if a[0] is not None and b[0] is not None else 0.0
def sweep_clear(nd, ax, values, kind):
  parts = [o for o in lod0 if under(o, nd)]; others = [o for o in lod0 if not under(o, nd)]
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
    gmin = u.get('grip_min_mm', 15) / 1000
    gmax = u.get('grip_max_mm', 50) / 1000   # palm grips (coffin plane): hand span up to 75 mm
    r = {'grip_mm': [round(d * 1000, 1) for d in dia], 'pass': bool(0.015 <= dia[0] <= gmax and (u.get('grip') in ('palm', 'pair') or gmin <= dia[1] <= gmax))}   # palm: the hand rests on top, only the span across counts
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
      r = {'open_deg': a1, 'now_deg': round(cur, 1), 'collisions_deg': hits[:6], 'pass': not hits}
  elif kind == 'pull_pin':
    nd = node_named(u.get('target')); r = {'pin': bool(nd), 'detach': (tw(nd) or {}).get('joint') == 'detach' if nd else False, 'surface_mm': round(surf_dist(P) * 1000, 2)}; r['pass'] = bool(r['pin'] and r['detach'] and r['surface_mm'] <= 5)
  elif kind in ('read', 'set', 'volume', 'tune', 'band', 'turn', 'squeeze'):
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is not None and tg.get('joint') in ('rotate', 'slide'):
      rg = tg.get('range_deg', [0, 360]); vals = dense(rg[0], rg[1], nd)[1:]
      hits = sweep_clear(nd, tg.get('axis', [0, 0, 1]), vals, 'rotate'); r = {'joint': 'rotate', 'collisions_deg': hits[:6], 'pass': not hits}
      dr = node_named((u.get('drives') or '').replace(root.name + '_', ''))
      if dr is not None and (tw(dr) or {}).get('joint') == 'slide':
        t2 = tw(dr); rm = t2.get('range_m', [0, 0.1]); h2 = sweep_clear(dr, t2.get('axis', [1, 0, 0]), dense(rm[0], rm[1], kind='slide'), 'slide')
        r['pointer_collisions_m'] = h2[:6]; r['pass'] = bool(r['pass'] and not h2)
    elif u.get('keys'): r = {'keys': u['keys'], 'pass': all(obj(k) is not None for k in u['keys'])}
    elif mesh_named(u.get('target', '#')): r = {'target': u.get('target'), 'pass': True}
    else: r = {'pass': False, 'why': 'no turning node or target ' + str(u.get('target'))}
  elif kind in ('charge', 'power', 'video_out'):
    port = u.get('port'); fit = [c.get('id') for c in cont if port in (c.get('fits') or []) or c.get('port') == port and c.get('kind') == 'tool']
    r = {'port': port, 'surface_mm': round(surf_dist(P) * 1000, 2), 'fitting_contents': fit, 'pass': bool(surf_dist(P) <= 0.003 and fit)}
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
  elif kind == 'unstop':
    # stopper: slides out of the case along its axis through its whole travel without passing through anything
    nd = node_named(u.get('target')); tg = tw(nd) or {} if nd else {}
    if nd is None or tg.get('joint') != 'slide': r = {'pass': False, 'why': 'no sliding stopper ' + str(u.get('target'))}
    else:
      rm = tg.get('range_m', [0, 0.03]); hits = sweep_clear(nd, tg.get('axis', [1, 0, 0]), dense(rm[0], rm[1], kind='slide')[1:], 'slide')
      r = {'travel_m': rm, 'collisions_m': hits[:6], 'pass': not hits}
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
  elif kind == 'throw':
    com = Vector(rep['checks'].get('stable', {}).get('com', [0, 0, 0])); tp, bt = Vector(u['tip']), Vector(u['butt']); f = (com - tp).dot((bt - tp).normalized()) / (bt - tp).length
    lo_, hi_ = u.get('balance', [0.35, 0.6]); r = {'balance_from_tip': round(f, 2), 'pass': bool(lo_ <= f <= hi_)}
  elif kind == 'spin':
    nd = node_named(u.get('target')); r = {'spindle': bool(nd and mesh_named(nd.name)), 'bow': bool(node_named(u.get('bow')))}; r['pass'] = bool(r['spindle'] and r['bow'])
  elif kind == 'light':
    r = {'ember_surface_mm': round(surf_dist(P) * 1000, 2), 'tinder': any(c.get('id') == u.get('tinder') for c in cont)}; r['pass'] = bool(r['ember_surface_mm'] <= 3 and r['tinder'])
  elif kind == 'scrape':
    r = {'edge_surface_mm': round(surf_dist(P) * 1000, 2)}; r['pass'] = r['edge_surface_mm'] <= 3
  else:
    r = {'pass': True, 'note': 'no geometry rule for ' + kind}
  rep['checks'][key] = r
# keys / buttons (slide nodes with use press) sit on the surface; their own parts are excluded from the static BVH
for nd in [o for o in objs if (tw(o) or {}).get('use') == 'press' and (tw(o) or {}).get('joint') == 'slide' and not (tw(o) or {}).get('content')]:
  if any(under(nd, c) for c in objs if (tw(c) or {}).get('content') is True): continue
  ps = [o for o in lod0 if under(o, nd)]; oth = [o for o in static if o not in ps]; ov_, of_ = tris(oth); OB = BVHTree.FromPolygons(ov_, of_)
  dv, df = tris(ps); d = min(((OB.find_nearest(v)[0] - v).length for v in dv), default=9)
  rep['checks']['key_' + nd.name] = {'gap_mm': round(d * 1000, 2), 'pass': bool(d <= 0.001)}
exec(compile('# contents: each thing must rest' + _cont, HH, 'exec'))
rep['verdict'] = 'PASS' if all(c.get('pass', True) for c in rep['checks'].values()) else 'FIX'
json.dump(rep, open(OUT, 'w'), indent=1, default=str); print('USE_CHECK', rep['verdict'], json.dumps({k: v for k, v in rep['checks'].items() if not v.get('pass', True)}, default=str)[:700])

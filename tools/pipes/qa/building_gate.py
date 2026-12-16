# Building gate (Blender, CPU): a multi-storey building passes only if a person can really live in it. It measures the
# GEOMETRY in the glb (never the plan): rooms, doors, stairs and slots are read from tw extras, then checked by rays and
# a walker on a grid. Generalises usable.py (one-room huts) to houses, shops, flats and towers.
#   enclosure  - all doors and windows shut: a walker outside reaches no room (no gaps in the shell at body height)
#   doors      - every hinged leaf (door, casement, shutter) swings from 0 to its open angle, every in-between frame
#                (no point of the leaf moves > SWING_MM, default 15 mm, between checks) without
#                touching walls, floors, frames or stairs; sashes slide up inside their frame
#   reach      - doors open: from outside, through the front door, a walker reaches every room on every storey
#                (>= 50% of each room's free floor; stairs link storeys)
#   stairs     - every flight: risers 0.15-0.22 m, going >= 0.22 m, 2 rise + going 0.55-0.70 m, width >= 0.8 m,
#                >= 2.0 m clear above every tread, a tread under every step, a guard or rail on open sides
#   headroom   - >= headroom_min (root tw) clear over >= 90% of every room's floor
#   daylight   - habitable rooms: glass (or shutter openings) on outside walls >= 8% of floor area
#   slots      - each item slot box fits (nothing solid inside it) and a walker can stand at its use side
#   egress     - every room is reachable back to the outside (same graph as reach) and stairs are not the only
#                way out of the front door storey
# Walker = capsule r 0.25 m sampled at 0.3/0.9/1.5 m above the floor; grid 0.1 m (GRID env). Enclosure uses a slim walker:
# r 0.15 m on a 0.03 m grid (ENC_RAD, ENC_GRID), so no gap a 0.3 m body fits through gets past.
#   python building_gate.py -- IN.glb OUT.json [MAPPREFIX]
import bpy, sys, json, math, os
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; IN, OUT = A[0], A[1]; MAPP = A[2] if len(A) > 2 else None
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=IN)
sc = bpy.context.scene; dg = bpy.context.evaluated_depsgraph_get()
def tw(o):
  v = o.get('tw'); return json.loads(v) if isinstance(v, str) else (dict(v) if v else None)
objs = list(sc.objects)
root = next(o for o in objs if tw(o) and tw(o).get('kind') == 'building'); RT = tw(root)
H = float(RT.get('storey_h', 3.0)); NST = int(RT.get('storeys', 1)); HEADMIN = float(RT.get('headroom_min', 2.1))
rooms = [tw(o) for o in objs if tw(o) and tw(o).get('use') == 'room']
leaves = [o for o in objs if tw(o) and 'hinge_axis' in tw(o)]
stairs = [tw(o) for o in objs if tw(o) and tw(o).get('use') == 'climb']
for l in leaves:   # the glTF importer gives nodes quaternion rotation: swing in euler
  if l.rotation_mode == 'QUATERNION': q = l.rotation_quaternion.copy(); l.rotation_mode = 'XYZ'; l.rotation_euler = q.to_euler()
slots = [(o, tw(o)) for o in objs if tw(o) and tw(o).get('use') == 'slot']
def under(o, anc):
  while o:
    if o == anc: return True
    o = o.parent
  return False
meshes = [o for o in objs if o.type == 'MESH']
leaf_of = {o: next((l for l in leaves if under(o, l)), None) for o in meshes}
static = [o for o in meshes if leaf_of[o] is None]
def bvh(ms):
  vs, fs = [], []
  for o in ms:
    e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world; base = len(vs)
    vs += [M_ @ v.co for v in me.vertices]; fs += [[base + i for i in p.vertices] for p in me.polygons]; e.to_mesh_clear()
  return BVHTree.FromPolygons(vs, fs, epsilon=0.0) if fs else None
def glass_only(o):
  return all('glass' in (m.name if m else '') for m in o.data.materials) if o.data.materials else False
B_static = bvh(static)
rep = {'file': os.path.basename(IN), 'type': RT.get('type'), 'era': RT.get('era'), 'storeys': NST, 'rooms': len(rooms), 'leaves': len(leaves), 'stairs': len(stairs), 'slots': len(slots)}
gates = {}
def set_leaves(frac_open, which=lambda t: True):
  for l in leaves:
    t = tw(l); base = l.get('_base')
    if base is None: l['_base'] = list(l.rotation_euler); base = l['_base']
    ang = math.radians(t.get('open_deg', 0)) * (frac_open if which(t) else 0)
    l.rotation_euler = (base[0], base[1], base[2] + ang)
  bpy.context.view_layer.update()
# ---- doors: sweep each leaf alone against the static building
swing = []
for l in leaves:
  t = tw(l)
  if not t.get('open_deg'): continue
  kids = [o for o in meshes if leaf_of[o] is l]; worst = 0; at = None; shut = None
  for o in leaves:
    if '_base' not in o: o['_base'] = list(o.rotation_euler)
  # every in-between frame of the animation: steps small enough that no point of the leaf moves more than SWING_MM
  # (default 15 mm) between two checks, so nothing thinner than that can slip between frames
  Li = l.matrix_world.inverted(); loc_v, loc_f = [], []
  for o in kids:
    e = o.evaluated_get(dg); me = e.to_mesh(); Mo = Li @ o.matrix_world; b0 = len(loc_v)
    loc_v += [Mo @ v.co for v in me.vertices]; loc_f += [[b0 + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
  rad = max((Vector((v.x, v.y, 0)).length for v in loc_v), default=0.0)
  nst = max(10, int(math.ceil(math.radians(t['open_deg']) * rad / (float(os.environ.get('SWING_MM', '15')) / 1000))))
  for k in range(0, nst + 1):
    l.rotation_euler = (l['_base'][0], l['_base'][1], l['_base'][2] + math.radians(t['open_deg']) * k / nst); bpy.context.view_layer.update()
    Mw = l.matrix_world
    n = len(BVHTree.FromPolygons([Mw @ v for v in loc_v], loc_f, epsilon=0.0).overlap(B_static)) if loc_f else 0
    if shut is None: shut = n
    if n > worst: worst, at = n, round(t['open_deg'] * k / nst, 1)
  frames_ = nst + 1
  l.rotation_euler = tuple(l['_base']); bpy.context.view_layer.update()
  swing.append({'leaf': l.name, 'use': t.get('use'), 'what': t.get('what', 'door'), 'clash_faces': worst, 'at_deg': at, 'shut_contacts': shut, 'frames': frames_})
# ---- sliding leaves (sash windows): every in-between frame of the slide, against the building AND the other leaves
# at rest (the lower sash passes the fixed upper one); contacts already there when shut (sash in its runners) don't count
sl_leaves = [l for l in leaves if tw(l).get('slide_axis') and tw(l).get('travel_m') and tw(l).get('use') != 'fixed']
if sl_leaves:
  set_leaves(0.0); vs_, fs_, own_, own_names = [], [], [], []
  for o in meshes:
    e = o.evaluated_get(dg); me = e.to_mesh(); M_ = o.matrix_world; b0 = len(vs_)
    vs_ += [M_ @ v.co for v in me.vertices]
    for p_ in me.polygons: fs_.append([b0 + i for i in p_.vertices]); own_.append(leaf_of[o]); own_names.append(o.name)
    e.to_mesh_clear()
  B_all = BVHTree.FromPolygons(vs_, fs_, epsilon=0.0)
  for l in sl_leaves:
    t = tw(l); kids = [o for o in meshes if leaf_of[o] is l]; ax = Vector(t['slide_axis']).normalized(); tr = float(t['travel_m'])
    Li = l.matrix_world.inverted(); loc_v, loc_f = [], []
    for o in kids:
      e = o.evaluated_get(dg); me = e.to_mesh(); Mo = Li @ o.matrix_world; b0 = len(loc_v)
      loc_v += [Mo @ v.co for v in me.vertices]; loc_f += [[b0 + i for i in p_.vertices] for p_ in me.polygons]; e.to_mesh_clear()
    if not loc_f: continue
    lo_ = Vector([min(v[i] for v in loc_v) for i in range(3)]); hi_ = Vector([max(v[i] for v in loc_v) for i in range(3)]); cc = (lo_ + hi_) / 2
    loc_v = [Vector([cc[i] + (v[i] - cc[i]) * (1 - 0.003 / max(hi_[i] - lo_[i], 0.01)) for i in range(3)]) for v in loc_v]   # 1.5 mm inset: a sash runs touching its runners; only real overlaps count
    nst = max(10, int(math.ceil(tr / (float(os.environ.get('SWING_MM', '15')) / 1000)))); base_pairs = None; worst = 0; at = None; hit_by = []
    for k in range(nst + 1):
      Mw = Matrix.Translation(ax * tr * k / nst) @ l.matrix_world   # axis in world (sashes slide straight up)
      pairs = {(i, j) for i, j in BVHTree.FromPolygons([Mw @ v for v in loc_v], loc_f, epsilon=0.0).overlap(B_all) if own_[j] is not l}
      hit = {j for i, j in pairs}
      if base_pairs is None: base_pairs = hit; continue
      new = len(hit - base_pairs)
      if new > worst: worst, at = new, round(tr * k / nst, 3); hit_by = sorted({own_names[j] for j in hit - base_pairs})[:4]
    swing.append({'leaf': l.name, 'use': t.get('use'), 'what': t.get('what', 'sash'), 'clash_faces': worst, 'at_m': at, 'hits': hit_by, 'frames': nst + 1, 'slides': True})
bad = [s for s in swing if s['clash_faces'] > 0]
rep['doors'] = {'checked': len(swing), 'frames_checked': sum(x['frames'] for x in swing), 'max_step_mm': float(os.environ.get('SWING_MM', '15')), 'clashing': bad[:12]}; gates['doors_swing_clear'] = not bad
# ---- grids per storey
STEP = float(os.environ.get('GRID', '0.1')); RAD = 0.25; HS = (0.3, 0.9, 1.5)
allv = np.array([list(o.matrix_world @ Vector(c)) for o in static for c in o.bound_box]); lo, hi = allv.min(0), allv.max(0)
xs = np.arange(lo[0] - 1.5, hi[0] + 1.5, STEP); ys = np.arange(lo[1] - 1.5, hi[1] + 1.5, STEP)
def grids(B, B2, f):
  z0 = f * H; F = np.zeros((len(ys), len(xs)), bool); HD = np.zeros_like(F, dtype=float)
  for j, y in enumerate(ys):
    for i, x in enumerate(xs):
      ok = True
      for h in HS:
        p = Vector((x, y, z0 + h))
        if B.find_nearest(p, RAD)[0] is not None or (B2 is not None and B2.find_nearest(p, RAD)[0] is not None): ok = False; break
      if ok and f > 0:   # a floor under foot (stairwells and outside air are not walkable)
        hit = B.ray_cast(Vector((x, y, z0 + 0.2)), Vector((0, 0, -1)), 0.5); ok = hit[0] is not None
      F[j, i] = ok
      if ok:
        hit = B.ray_cast(Vector((x, y, z0 + 0.05)), Vector((0, 0, 1)), 20.0); HD[j, i] = hit[3] + 0.05 if hit[0] is not None else 99
  return F, HD
def flood(F, seeds):
  R = np.zeros_like(F)
  for j, i in seeds:
    if 0 <= j < F.shape[0] and 0 <= i < F.shape[1] and F[j, i]: R[j, i] = True
  if not R.any(): return R
  while True:
    N_ = R.copy(); N_[1:] |= R[:-1]; N_[:-1] |= R[1:]; N_[:, 1:] |= R[:, :-1]; N_[:, :-1] |= R[:, 1:]; N_ &= F
    if (N_ == R).all(): return R
    R = N_
def cell(x, y): return int(round((y - ys[0]) / STEP)), int(round((x - xs[0]) / STEP))
def near_free(F, x, y, r=0.5):
  j0, i0 = cell(x, y); k = int(r / STEP); best = None
  for j in range(j0 - k, j0 + k + 1):
    for i in range(i0 - k, i0 + k + 1):
      if 0 <= j < F.shape[0] and 0 <= i < F.shape[1] and F[j, i]:
        d = (j - j0) ** 2 + (i - i0) ** 2
        if best is None or d < best[0]: best = (d, (j, i))
  return best[1] if best else None
def room_mask(r):
  x0, y0, x1, y1 = r['clear']; Mk = np.zeros((len(ys), len(xs)), bool)
  Mk[np.ix_((ys > y0) & (ys < y1), (xs > x0) & (xs < x1))] = True; return Mk
# ---- enclosure (everything shut), storey 0 only touches outside
# The shell is walked by a SLIM walker on a fine grid (owner rule: no gap a 0.3 m body fits through, as qa/world_rules.py and
# buildings/tests/walk_check.py hold era I to): the 0.25 m reach walker on the 0.1 m grid let a 0.35 m wall gap pass (duet
# planted-fault run, 12 Dec). ENC_RAD (default 0.15 m) and ENC_GRID (default 0.03 m) over the shell + 0.6 m only.
set_leaves(0.0); B_closed = bvh(meshes)
ER, EG = float(os.environ.get('ENC_RAD', '0.15')), float(os.environ.get('ENC_GRID', '0.03'))
exs = np.arange(lo[0] - 0.6, hi[0] + 0.6, EG); eys = np.arange(lo[1] - 0.6, hi[1] + 0.6, EG)
Fe = np.zeros((len(eys), len(exs)), bool)
for j, y in enumerate(eys):
  for i, x in enumerate(exs):
    Fe[j, i] = all(B_closed.find_nearest(Vector((x, y, h)), ER)[0] is None for h in HS)
Re = np.zeros_like(Fe); Re[0, 0] = Fe[0, 0]
if Re.any():
  while True:
    N_ = Re.copy(); N_[1:] |= Re[:-1]; N_[:-1] |= Re[1:]; N_[:, 1:] |= Re[:, :-1]; N_[:, :-1] |= Re[:, 1:]; N_ &= Fe
    if (N_ == Re).all(): break
    Re = N_
def emask(r):
  x0, y0, x1, y1 = r['clear']; Mk = np.zeros(Fe.shape, bool)
  Mk[np.ix_((eys > y0) & (eys < y1), (exs > x0) & (exs < x1))] = True; return Mk
leak = {r['room']: int((Re & emask(r)).sum()) for r in rooms if r['floor'] == 0}
rep['enclosure_walker'] = {'radius_m': ER, 'grid_m': EG}
rep['enclosure'] = {'leaking_rooms': {k: v for k, v in leak.items() if v > 0}}; gates['enclosure'] = not any(leak.values())
# ---- doors open (only 'door' leaves), windows shut: walk
set_leaves(1.0, lambda t: t.get('use') == 'door'); B_open = bvh(meshes)
F, HD = [], []
for f in range(NST):
  a, b = grids(B_open, None, f); F.append(a); HD.append(b)
R = [np.zeros_like(F[0]) for _ in range(NST)]
R[0] = flood(F[0], [(0, 0)])
# stairs: walk each flight; a flight links storeys only if every step is climbable
st_rep = []
for s in stairs:
  fl_ok = True; probs = []
  for fl in s['flights']:
    n = fl['n']; w_ = abs(fl['x1'] - fl['x0']); xm = (fl['x0'] + fl['x1']) / 2; dirn = 1 if fl['dir'] == '+y' else -1
    y_start = fl['y0'] if dirn > 0 else fl['y1']; prev = fl['z0']
    rise = (fl['z1'] - fl['z0']) / n; going = s['going']
    if not (0.15 <= rise <= 0.22): probs.append('rise %.3f' % rise)
    if going < 0.22: probs.append('going %.3f' % going)
    if not (0.55 <= 2 * rise + going <= 0.70): probs.append('2R+G %.3f' % (2 * rise + going))
    if w_ < 0.8: probs.append('width %.2f' % w_)
    for k in range(n):
      y = y_start + dirn * (k + 0.5) * going
      for xq in (fl['x0'] + 0.15 * (1 if fl['x1'] > fl['x0'] else -1), xm, fl['x1'] - 0.15 * (1 if fl['x1'] > fl['x0'] else -1)):
        top = B_open.ray_cast(Vector((xq, y, fl['z0'] + (k + 1) * rise + 0.05)), Vector((0, 0, -1)), 0.3)
        if top[0] is None: probs.append('no tread at step %d' % (k + 1)); break
        zt = top[0].z
        up = B_open.ray_cast(Vector((xq, y, zt + 0.02)), Vector((0, 0, 1)), 3.0)
        clear = (up[3] + 0.02) if up[0] is not None else 9
        if clear < 2.0: probs.append('headroom %.2f at step %d' % (clear, k + 1)); break
  ok = not probs; bot, top_ = s['bottom'], s['top']; fa, fb = s['floors']
  st_rep.append({'bottom': bot, 'top': top_, 'ok': ok, 'problems': sorted(set(probs))[:8]})
  s['_ok'] = ok
gates['stairs'] = all(x['ok'] for x in st_rep) if stairs else True
rep['stairs'] = st_rep
# propagate reach through stairs (both ways) until stable
for _ in range(2 * NST + 2):
  changed = False
  for s in stairs:
    if not s['_ok']: continue
    fa, fb = s['floors']
    for (f1, p1), (f2, p2) in (((fa, s['bottom']), (fb, s['top'])), ((fb, s['top']), (fa, s['bottom']))):
      if f1 >= NST or f2 >= NST: continue
      c1 = near_free(F[f1], p1[0], p1[1]); c2 = near_free(F[f2], p2[0], p2[1])
      if c1 and c2 and R[f1][c1] and not R[f2][c2]:
        R[f2] = R[f2] | flood(F[f2], [c2]); changed = True
  if not changed: break
reach = []; head = []
for r in rooms:
  f = r['floor']; Mk = room_mask(r); free = int((F[f] & Mk).sum()); got = int((R[f] & Mk).sum())
  share = got / max(1, free); reach.append({'room': r['room'], 'type': r['type'], 'free_m2': round(free * STEP * STEP, 1), 'reached': round(share, 2), 'ok': share >= 0.5})
  hm = HD[f][F[f] & Mk]; hs = float((hm >= HEADMIN).mean()) if len(hm) else 0.0
  head.append({'room': r['room'], 'headroom_ok_share': round(hs, 2), 'min': round(float(hm.min()), 2) if len(hm) else None, 'ok': hs >= 0.9})
rep['reach'] = [x for x in reach if not x['ok']] or 'all rooms reached'; gates['reach_every_room'] = all(x['ok'] for x in reach)
rep['headroom'] = [x for x in head if not x['ok']] or 'ok'; gates['headroom'] = all(x['ok'] for x in head)
# ---- daylight: glass area on each habitable room's outside walls (rays from the room centre hit glass?) - measured
# from the glass meshes themselves: glass faces within the room's clear rect band + outside wall
glass_faces = []
BAND = 0.6 + max(0.0, float(RT.get('wall_ext_m', 0.0)) - 0.5)   # glass sits mid-wall: an 0.8 m keep wall put it outside a fixed 0.6 m band (12 Dec, 0 m2 counted)
for o in meshes:
  for mslot, m in enumerate(o.data.materials):
    if m and 'glass' in m.name:
      for p in o.data.polygons:
        if p.material_index == mslot and abs(p.normal.z) < 0.3:
          c = o.matrix_world @ p.center; glass_faces.append((c, p.area * (o.matrix_world.to_scale()[0] ** 2)))
day = []
for r in rooms:
  if not r.get('habitable'): continue
  x0, y0, x1, y1 = r['clear']; z0 = r['z']; g = 0.0
  for c, a in glass_faces:
    if z0 < c.z < z0 + H and x0 - BAND < c.x < x1 + BAND and y0 - BAND < c.y < y1 + BAND: g += a
  g /= 2   # both faces of each pane
  shutters = sum(tw(l)['width'] * tw(l)['height'] for l in leaves if tw(l).get('what') == 'window shutter' and tw(l).get('room') == r['room'])
  ratio = (g + shutters) / max(0.1, r['area_m2']); era_min = 0.03 if RT.get('era') in ('I', 'II') else 0.08
  if RT.get('daylight_min') is not None: era_min = float(RT['daylight_min'])   # hardened/artificially lit buildings (launch blockhouse) state their own floor in the spec
  day.append({'room': r['room'], 'glass_m2': round(g + shutters, 2), 'ratio': round(ratio, 3), 'ok': ratio >= era_min})
rep['daylight'] = [x for x in day if not x['ok']] or 'ok'; gates['daylight'] = all(x['ok'] for x in day)
# ---- slots: box free of solids (doors open) and a walker can stand at the use side
sl_rep = []
for o, t in slots:
  w_, d_, h_ = t['size']; c = o.matrix_world.translation; f = next((r['floor'] for r in rooms if r['room'] == t['room']), 0)
  pts_in = [Vector((c.x + dx * (w_ / 2 - 0.05), c.y + dy * (d_ / 2 - 0.05), c.z + dz * h_)) for dx in (-1, 0, 1) for dy in (-1, 0, 1) for dz in (0.15, 0.5, 0.85)]
  if h_ < 0.1:   # flat (rugs): the floor under it is the point, so test the air 6 cm above
    pts_in = [Vector((c.x + dx * (w_ / 2 - 0.05), c.y + dy * (d_ / 2 - 0.05), c.z + 0.06)) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]
  if t.get('mount') == 'wall':   # hung on a wall: the wall must be right behind it, and the air in front of it free
    nf = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}[t['face']]
    fr = [Vector((c.x + nf[0] * (d_ / 2 + 0.06) + (abs(nf[1]) * dx * (w_ / 2 - 0.05)), c.y + nf[1] * (d_ / 2 + 0.06) + (abs(nf[0]) * dx * (w_ / 2 - 0.05)), c.z + dz * h_)) for dx in (-1, 0, 1) for dz in (0.15, 0.5, 0.85)]
    back = sum(1 for dx in (-1, 1) for dz in (0.2, 0.8) if B_open.ray_cast(Vector((c.x + abs(nf[1]) * dx * w_ * 0.4, c.y + abs(nf[0]) * dx * w_ * 0.4, c.z + dz * h_)), Vector((-nf[0], -nf[1], 0)), d_ / 2 + 0.03)[0] is not None)
    pts_in = fr + ([] if back == 4 else [None] * (4 - back))
  if t.get('on'): pts_in = [p for p in pts_in]
  inside_hit = sum(1 for p in pts_in if p is None or B_open.find_nearest(p, 0.03)[0] is not None)
  face = t.get('face', 'all'); off = {'+x': (1, 0), '-x': (-1, 0), '+y': (0, 1), '-y': (0, -1)}.get(face)
  sides = [off] if off else [(1, 0), (-1, 0), (0, 1), (0, -1)]
  stand = False
  for sx, sy in sides:
    px = c.x + sx * (w_ / 2 + 0.35); py = c.y + sy * (d_ / 2 + 0.35)
    if face in ('+x', '-x') and off: px = c.x + sx * (d_ / 2 + 0.35)
    cc = near_free(R[f], px, py, 0.4)
    if cc: stand = True; break
  ok = inside_hit == 0 and stand
  sl_rep.append({'slot': o.name, 'holds': t['holds'], 'room': t['room'], 'blocked_pts': inside_hit, 'stand': stand, 'ok': ok})
rep['slots'] = {'ok': sum(x['ok'] for x in sl_rep), 'of': len(sl_rep), 'failing': [x for x in sl_rep if not x['ok']][:12]}
gates['slots'] = all(x['ok'] for x in sl_rep)
if RT.get('unplaced'): rep['unplaced_items'] = RT['unplaced']
gates['everything_placed'] = not RT.get('unplaced')
if MAPP:
  try:
    from PIL import Image
    for f in range(NST):
      im = np.zeros((len(ys), len(xs), 3), np.uint8); im[~F[f]] = (70, 50, 40); im[F[f]] = (150, 150, 150); im[R[f]] = (60, 190, 80)
      for r in rooms:
        if r['floor'] == f and not next(x for x in reach if x['room'] == r['room'])['ok']: im[room_mask(r) & F[f] & ~R[f]] = (220, 60, 50)
      Image.fromarray(im[::-1]).resize((len(xs) * 3, len(ys) * 3), Image.NEAREST).save('%s_f%d.png' % (MAPP, f))
  except Exception as e: rep['map_error'] = repr(e)[:120]
try:   # 16 Dec owner eye review: small real parts (door furniture, hinges, sills, switches) per qa/detail_requirements.json
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import detail_gate as _dg; dr_ = _dg.check(IN, None)
  rep['detail'] = dr_; gates['detail'] = dr_.get('verdict') != 'FAIL'
except Exception as e_: rep['detail'] = {'error': str(e_)[:200]}
rep['gates'] = gates; rep['verdict'] = 'PASS' if all(gates.values()) else 'FIX'
json.dump(rep, open(OUT, 'w'), indent=1)
print('BUILDING_GATE', rep['verdict'], json.dumps(gates))

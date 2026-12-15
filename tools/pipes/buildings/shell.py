# Room shell finish (b3 room shell, 15 Dec): what a lived-in room's walls, floor and ceiling show in a real photo and a
# clean CG box does not. Wavecairn's re-score on eye-checked photos: "no room reads as a real photo yet ... the shell and
# render are the gap, not the items". Every piece has its own flag (env, default on; =0 gives the old shell):
#   SHELL_WALLS  plaster that is hand-laid (shallow hollows by era, a shadow line over the skirting), paint build-up and
#                grime in the corners and along the floor and ceiling lines, hand grime round door jambs and switches,
#                scuffs where benches, chairs and tables meet the wall, soot plumes over hearths and lamps, and on
#                open-hearth rooms smoke-darkened upper walls
#   SHELL_FLOOR  worn paths where people walk (door to door, door to the hearth, table, counter, bed), dirt along the
#                walls and round furniture feet
#   FLOOR_BOARDS timber floors (era II-V planks) laid as real boards: widths and butt joints vary, 3 mm gaps over a dark
#                void, boards a hair proud or low of each other
#   SHELL_CEIL   ceiling corners shaded, soot over heat, smoke pooled over open hearths, old plaster ceilings sag a few mm
#   CEIL_JOISTS  plank ceilings (era II-IV) carried on exposed oak joists across the short span (no cornice there)
#   SHELL_REVEAL window reveals shaded into their depth, grime on the reveal floor
# All colour goes into the vertex colour (glTF COLOR_0 multiplies the base colour in three.js and in Blender's importer),
# so the game shows it too; all of it is <= 1 (a darkening), never a brightening the exporter would clamp.
import os, math, random
import bmesh
from mathutils import Vector, noise as nz

def on(k, d='1'): return os.environ.get(k, d) == '1'
STEP = float(os.environ.get('SHELL_STEP', '0.12'))
ERAN = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}
HEAT = {'hearth': 0.55, 'fire_ring': 0.55, 'fireplace': 0.3, 'range_hearth': 0.32, 'stove': 0.12, 'oil_lamp': 0.14, 'candle_stand': 0.16, 'brazier': 0.4, 'forge': 0.6}
OPEN_FIRE = ('hearth', 'fire_ring', 'brazier', 'forge')   # no flue: smoke fills the room before it finds the roof
SEAT = {'bench': (0.85, 1.3, 0.16), 'settle': (0.9, 1.35, 0.12), 'log_stool': (0.35, 0.6, 0.08), 'dining_chair': (0.7, 0.98, 0.12), 'chair': (0.7, 0.98, 0.12),
        'armchair': (0.75, 1.05, 0.1), 'sofa': (0.75, 1.0, 0.08), 'office_chair': (0.6, 1.0, 0.08), 'trestle_table': (0.55, 0.8, 0.1), 'dining_table': (0.55, 0.8, 0.08),
        'table': (0.55, 0.8, 0.08), 'desk': (0.55, 0.8, 0.08), 'shop_counter': (0.15, 0.4, 0.12), 'workbench': (0.6, 0.95, 0.14), 'bed_double': (0.45, 0.9, 0.1),
        'bed_single': (0.45, 0.9, 0.1), 'straw_bed': (0.25, 0.75, 0.1), 'kitchen_table': (0.55, 0.8, 0.08)}   # (band low, band high above the floor, strength)
TIMBER_FLOORS = ('old_planks_02', 'plank_flooring', 'weathered_planks', 'wood_floor', 'wooden_planks')
TIMBER_CEILS = ('old_planks_02', 'weathered_planks', 'wooden_planks')

def era_n(era): return ERAN.get(era or 'VI', 6)
def sstep(a, b, x):
  t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def fbm(p, oct_=3):
  v, a, f = 0.0, 1.0, 1.0
  for _ in range(oct_): v += a * nz.noise(p * f); a *= 0.5; f *= 2.03
  return v / 1.75

# ---------------- build-time geometry (called from house.py instead of / after its own boxes)
def boards(box, group, rect, z, mat, seed, era, long_x):
  """timber floor over rect (plan x0,y0,x1,y1): boards along the room's long side, 3 mm gaps over a dark void"""
  x0, y0, x1, y1 = rect; rnd = random.Random(seed)
  en = era_n(era); wmin, wmax = (0.17, 0.28) if en <= 3 else (0.13, 0.2) if en == 4 else (0.11, 0.15)
  gap = 0.003 if en <= 4 else 0.002
  box(group, x0, y0, z - 0.005, x1, y1, z - 0.004, VOID[0])   # the dark void under the boards (joists' shadow)
  a0, a1, b0, b1 = (y0, y1, x0, x1) if long_x else (x0, x1, y0, y1)   # a: across the boards, b: along them
  a = a0; n = 0
  while a < a1 - 1e-6:
    w = rnd.uniform(wmin, wmax)
    if a1 - (a + w) < wmin * 0.6: w = a1 - a   # the last board fills the rest
    aw0, aw1 = a + (gap / 2 if a > a0 + 1e-6 else 0.0), a + w - (gap / 2 if a + w < a1 - 1e-6 else 0.0)
    b = b0; L = rnd.uniform(1.6, 3.8)
    b = b0 - rnd.uniform(0, L * 0.8)   # stagger the butt joints
    while b < b1 - 1e-6:
      bb0, bb1 = max(b0, b), min(b1, b + L)
      if bb1 - bb0 > 0.05:
        jb0 = bb0 + (gap / 2 if bb0 > b0 + 1e-6 else 0.0); jb1 = bb1 - (gap / 2 if bb1 < b1 - 1e-6 else 0.0)
        dz = -rnd.uniform(0.0, 0.0008) if en <= 4 else 0.0   # a hair low, never proud: furniture rests on the top plane
        if long_x: box(group, jb0, aw0, z - 0.003, jb1, aw1, z + 0.004 + dz, mat)
        else: box(group, aw0, jb0, z - 0.003, aw1, jb1, z + 0.004 + dz, mat)
      b += L; L = rnd.uniform(1.6, 3.8)
    a += w; n += 1
  return n
VOID = [None]

def joists(box, group, rect, zc, mat, holes, seed, era):
  """exposed oak joists under a plank ceiling, across the short span, ends 5 mm into the wall faces"""
  x0, y0, x1, y1 = rect; rnd = random.Random(seed); en = era_n(era)
  span_x = (x1 - x0) <= (y1 - y0)   # joists run along x when x is the short span
  bw, bd, sp_ = (0.11, 0.15, 0.5) if en <= 3 else (0.075, 0.13, 0.4)
  a0, a1 = (y0, y1) if span_x else (x0, x1)
  n = max(1, int((a1 - a0 - 0.2) / sp_)); off = (a1 - a0 - n * sp_) / 2 + sp_ / 2; out = 0
  for k in range(n):
    a = a0 + off + k * sp_ + rnd.uniform(-0.02, 0.02); d_ = bd + rnd.uniform(-0.012, 0.01); w_ = bw + rnd.uniform(-0.01, 0.01)
    r_ = (x0 - 0.005, a - w_ / 2, x1 + 0.005, a + w_ / 2) if span_x else (a - w_ / 2, y0 - 0.005, a + w_ / 2, y1 + 0.005)
    if any(r_[0] < h[2] + 0.3 and h[0] - 0.3 < r_[2] and r_[1] < h[3] + 0.3 and h[1] - 0.3 < r_[3] for h in holes): continue   # stairwell: no joist across it
    box(group, r_[0], r_[1], zc - d_, r_[2], r_[3], zc - 0.001, mat); out += 1
  return out

# ---------------- finish pass on the built shell (before house.finish_groups)
def _cut(bm, sel, step, axes, extra=()):
  """grid-cut the faces sel() picks along the given world axes (planes at multiples of step, plus extra (axis, t))"""
  for ax in axes:
    fs = [f for f in bm.faces if sel(f)]
    if not fs: return
    vs = {v for f in fs for v in f.verts}; lo, hi = min(v.co[ax] for v in vs), max(v.co[ax] for v in vs)
    ts = [k * step for k in range(int(math.floor(lo / step)) + 1, int(math.ceil(hi / step)))] + [t for a_, t in extra if a_ == ax and lo + 0.004 < t < hi - 0.004]
    for t in sorted(set(round(t, 4) for t in ts)):
      fs = [f for f in bm.faces if sel(f) and min(v.co[ax] for v in f.verts) < t - 1e-4 and max(v.co[ax] for v in f.verts) > t + 1e-4]
      if not fs: continue
      es = list({e for f in fs for e in f.edges}); vv = list({v for f in fs for v in f.verts})
      no = Vector((0, 0, 0)); no[ax] = 1.0; co = Vector((0, 0, 0)); co[ax] = t
      bmesh.ops.bisect_plane(bm, geom=fs + es + vv, plane_co=co, plane_no=no)

def finish(GROUPS, M, P, H, SL, OX, OY, era, seed, K):
  en = era_n(era); rooms = P['rooms']; rep = {}
  def room_at(q, z):
    f = int(math.floor((z + 0.02) / H))
    for r in rooms:
      if r['floor'] != f: continue
      x0, y0, x1, y1 = r['clear']
      if x0 - 0.03 <= q.x <= x1 + 0.03 and y0 - 0.03 <= q.y <= y1 + 0.03: return r
    return None
  heat = {}
  for sl in P['slots']:
    k = sl['kind']
    if k not in HEAT or (k in ('oil_lamp', 'candle_stand') and en >= 6): continue
    x0, y0, x1, y1, h = sl['box']; f = next((r['floor'] for r in rooms if r['id'] == sl['room']), 0)
    heat.setdefault(sl['room'], []).append((k, Vector(((x0 + x1) / 2, (y0 + y1) / 2)), f * H + sl.get('z', 0.0) + h, HEAT[k]))
  smoky = {rid for rid, hs in heat.items() if any(k in OPEN_FIRE for k, *_ in hs)}
  doors = [op for op in P['opens'] if op['sill'] <= 0.05 and op['kind'] in ('door', 'front_door', 'back_door', 'flat_door', 'balcony_door')]
  seats = {}
  for sl in P['slots']:
    if sl.get('on') or sl['kind'] not in SEAT: continue
    seats.setdefault(sl['room'], []).append(sl)
  wp = Vector((OX, OY, 0))

  def wall_k(p, n, r):
    """darkening (r, g, b multipliers) of a wall point p (world) in room r with inward normal n"""
    f = r['floor']; zf = f * H + 0.004; zc = (f + 1) * H - SL; h = p.z - zf; q = p - wp
    x0, y0, x1, y1 = r['clear']; along_x = abs(n.y) > abs(n.x)
    u, ul, uh = (q.x, x0, x1) if along_x else (q.y, y0, y1)
    pl = q.y if along_x else q.x
    s = 0.0; soot = 0.0
    am = 0.09 if en <= 4 else 0.045 if en == 5 else 0.02
    s += am * (0.5 + 0.5 * fbm(p * 0.9 + Vector((seed, 0, 0)))) + am * 0.4 * (0.5 + 0.5 * nz.noise(p * 3.7))   # limewash / paint patchiness
    dc = min(u - ul, uh - u); s += (0.16 if en <= 4 else 0.1) * math.exp(-max(0.0, dc) / 0.14)   # corners: paint build-up, dust
    s += 0.09 * math.exp(-max(0.0, zc - p.z) / 0.14)                                              # along the ceiling line
    s += (0.22 if en <= 3 else 0.14 if en <= 5 else 0.08) * math.exp(-max(0.0, h) / 0.09) + 0.06 * math.exp(-max(0.0, h) / 0.4)   # floor line
    if en >= 3: s += 0.16 * math.exp(-((h - 0.105) / 0.008) ** 2)                               # shadow line over the skirting top
    for op in doors:
      if op['floor'] != f or r['id'] not in op['rooms'] or op['orient'] != ('x' if along_x else 'y'): continue
      if abs(pl - op['c']) > 0.45: continue
      l, rr = op['at'] - op['w'] / 2, op['at'] + op['w'] / 2; d = (l - u) if u < l else (u - rr) if u > rr else 0.0
      if d <= 0 or d > 0.6: continue
      latch = (u > rr) == (op.get('hinge', 'lo') == 'lo')
      band = sstep(0.75, 0.95, h) * (1 - sstep(1.35, 1.6, h))
      g = (0.15 if en <= 3 else 0.1 if en <= 5 else 0.06) * (1.4 if latch else 0.8)
      s += g * band * math.exp(-d / 0.16) * (0.55 + 0.45 * nz.noise(Vector((u * 7.0, h * 5.0, seed))))
      if K.get('light') == 'electric' and latch: s += 0.07 * math.exp(-math.hypot(d - 0.15, h - 1.1) / 0.07)   # fingers round the switch
    for sl in seats.get(r['id'], []):
      bx0, by0, bx1, by1, hh = sl['box']; lo_b, hi_b, g = SEAT[sl['kind']]
      dpl = min(abs(pl - by0), abs(pl - by1)) if along_x else min(abs(pl - bx0), abs(pl - bx1))
      a0, a1 = (bx0, bx1) if along_x else (by0, by1)
      if dpl > 0.35 or u < a0 - 0.15 or u > a1 + 0.15: continue
      band = sstep(lo_b - 0.08, lo_b, h) * (1 - sstep(hi_b, hi_b + 0.12, h))
      streak = 0.45 + 0.55 * max(0.0, nz.noise(Vector((u * 9.0, h * 2.2, seed + 3))))   # horizontal rub marks
      s += g * band * streak * math.exp(-dpl / 0.25) * sstep(a0 - 0.15, a0 + 0.05, u) * (1 - sstep(a1 - 0.05, a1 + 0.15, u))
    for k, c, zs, st in heat.get(r['id'], []):
      dz = p.z - zs
      if dz < -0.2: continue
      ua, pa = (c.x, c.y) if along_x else (c.y, c.x)
      w = 0.22 + 0.42 * max(0.0, dz); dperp = abs(pl - pa)
      soot += st * math.exp(-((u - ua) / w) ** 2) * math.exp(-dperp / (0.6 if k in OPEN_FIRE else 0.35)) * sstep(-0.2, 0.5, dz) * (0.7 + 0.3 * fbm(p * 2.0))
      soot += st * 0.45 * math.exp(-max(0.0, zc - p.z) / 0.45) * math.exp(-(((q.x - c.x) ** 2 + (q.y - c.y) ** 2) / 2.2 ** 2))   # pooled under the ceiling
    if r['id'] in smoky: soot += 0.38 * sstep(zf + 0.9, zc, p.z) * (0.75 + 0.25 * fbm(p * 0.7))   # no flue: smoke-blackened upper walls
    s = min(0.7, s); soot = min(0.8, soot)
    return (max(0.05, (1 - s) * (1 - soot * 0.8)), max(0.05, (1 - s * 1.02) * (1 - soot * 0.83)), max(0.05, (1 - s * 1.1) * (1 - soot * 0.88)))

  def ceil_k(p, r):
    f = r['floor']; q = p - wp; x0, y0, x1, y1 = r['clear']
    d = min(q.x - x0, x1 - q.x, q.y - y0, y1 - q.y); s = 0.1 * math.exp(-max(0.0, d) / 0.18) + 0.05 * (0.5 + 0.5 * fbm(p * 0.8)); soot = 0.0
    for k, c, zs, st in heat.get(r['id'], []):
      dxy = math.hypot(q.x - c.x, q.y - c.y); rise = max(0.2, p.z - zs)
      soot += st * 0.9 * math.exp(-(dxy / (0.25 + 0.35 * rise)) ** 2) + (st * 0.45 * math.exp(-(dxy / 2.4) ** 2) if k in OPEN_FIRE else 0.0)
    if r['id'] in smoky: soot += 0.3 * (0.8 + 0.2 * fbm(p * 0.6))
    s = min(0.6, s); soot = min(0.85, soot)
    return (max(0.05, (1 - s) * (1 - soot * 0.8)), max(0.05, (1 - s) * (1 - soot * 0.83)), max(0.05, (1 - s * 1.05) * (1 - soot * 0.88)))

  wavy = {1: 0.007, 2: 0.007, 3: 0.005, 4: 0.003, 5: 0.002, 6: 0.0012, 7: 0.0007}[en]
  int_mats = [m for m in (M.get('int'), M.get('ext_in')) if m is not None]
  # ---- walls
  if on('SHELL_WALLS'):
    nw = 0
    for name, g in GROUPS.items():
      if '_walls_' not in name or 'daub' in name or g.get('local'): continue
      bm = g['bm']; idx = {i for i, m in enumerate(g['mats']) if m in int_mats}
      if not idx: continue
      bm.faces.ensure_lookup_table(); lay = bm.faces.layers.int.get('srect') or bm.faces.layers.int.new('srect'); rects = []
      for fc in bm.faces:
        fc[lay] = -1
        if fc.material_index not in idx: continue
        fc.normal_update(); n = fc.normal
        if abs(n.z) > 0.1: continue
        c = fc.calc_center_median(); r = room_at(c + n * 0.05 - wp, c.z)
        if r is None: continue
        ax = 0 if abs(n.y) > abs(n.x) else 1; us = [v.co[ax] for v in fc.verts]; zs_ = [v.co.z for v in fc.verts]
        rects.append((min(us), max(us), min(zs_), max(zs_), ax, n.copy(), r)); fc[lay] = len(rects) - 1
      if not rects: continue
      def sel_x(f_, lay=lay): return f_[lay] >= 0 and abs(f_.normal.y) > 0.9
      def sel_y(f_, lay=lay): return f_[lay] >= 0 and abs(f_.normal.x) > 0.9
      ex = []
      for r in rooms:
        zf = r['floor'] * H; x0, y0, x1, y1 = r['clear']
        ex += [(2, zf + 0.104), (2, zf + 0.112), (2, zf + 0.035), (2, (r['floor'] + 1) * H - SL - 0.04)]
        ex += [(0, x0 + OX + 0.04), (0, x1 + OX - 0.04), (1, y0 + OY + 0.04), (1, y1 + OY - 0.04)]
      _cut(bm, sel_x, STEP, (0, 2), ex); _cut(bm, sel_y, STEP, (1, 2), ex)
      col = bm.verts.layers.float_vector.get('shellc') or bm.verts.layers.float_vector.new('shellc')
      for v in bm.verts: v[col] = (1.0, 1.0, 1.0)
      moved = 0
      for v in {v for f_ in bm.faces if f_[lay] >= 0 for v in f_.verts}:
        fl = list(v.link_faces); mine = [f_ for f_ in fl if f_[lay] >= 0]
        R = rects[mine[0][lay]]; n = R[5]; r = R[6]
        v[col] = wall_k(v.co, n, r)
        if wavy > 0 and len(mine) == len(fl) and all(f_.normal.dot(n) > 0.99 for f_ in mine):
          dmin = min(min(v.co[rects[f_[lay]][4]] - rects[f_[lay]][0], rects[f_[lay]][1] - v.co[rects[f_[lay]][4]], v.co.z - rects[f_[lay]][2], rects[f_[lay]][3] - v.co.z) for f_ in mine)
          h = v.co.z - r['floor'] * H; fade = sstep(0.0, 0.07, dmin) * sstep(0.12, 0.2, h)   # the bottom 12 cm stays dead on the wall line
          # hollows only, never proud of the line: furniture set flush to a wall must not end up inside it, and a wall
          # sloping back right above a chest's skid read as the chest 'sunk' 2 cm into the wall (decor_rest, stone house)
          d = min(0.0, wavy * (0.75 * fbm(v.co * 1.2 + Vector((0, seed, 0))) + 0.25 * nz.noise(v.co * 4.3) - 0.55))
          v.co += n * d * fade; moved += 1
      nw += moved
    rep['walls_moved_verts'] = nw
  # ---- floors
  if on('SHELL_FLOOR'):
    import numpy as np
    heatmaps = {}
    for r in rooms:
      heatmaps[r['id']] = _traffic(P, r)
    for name, g in GROUPS.items():
      if not name.endswith('_floor'): continue
      bm = g['bm']; lay = bm.faces.layers.int.get('sfl') or bm.faces.layers.int.new('sfl')
      for fc in bm.faces:
        fc.normal_update(); fc[lay] = 1 if fc.normal.z > 0.9 else 0
      _cut(bm, lambda f_: f_[lay] == 1 and f_.normal.z > 0.9, 0.1, (0, 1))
      col = bm.verts.layers.float_vector.get('shellc') or bm.verts.layers.float_vector.new('shellc')
      timber = any(any(t in (m.get('src', '') or m.name) for t in TIMBER_FLOORS) for m in g['mats'])
      for v in bm.verts: v[col] = (1.0, 1.0, 1.0)
      for v in {v for f_ in bm.faces if f_[lay] == 1 for v in f_.verts}:
        q = v.co - wp; r = room_at(q, v.co.z)
        if r is None: continue
        tr, edge = _sample(heatmaps[r['id']], q)
        mott = 0.5 + 0.5 * fbm(v.co * 1.1 + Vector((seed, 5, 0)))
        if timber:   # worn: the finish goes, boards pale and grey; edges and under furniture keep the dark dirty finish
          k = 0.84 + 0.16 * tr - 0.12 * edge - 0.05 * mott
          v[col] = (max(0.05, min(1.0, k)), max(0.05, min(1.0, k * (0.995 + 0.01 * tr))), max(0.05, min(1.0, k * (0.98 + 0.03 * tr))))
        else:        # earth / stone: traffic packs and polishes it darker, dust lies light by the walls
          k = 0.98 - 0.2 * tr - 0.07 * mott + 0.03 * edge
          v[col] = (max(0.05, min(1.0, k)), max(0.05, min(1.0, k)), max(0.05, min(1.0, k * 0.99)))
    rep['floor_rooms'] = len(heatmaps)
  # ---- ceilings (+ joists)
  if on('SHELL_CEIL'):
    for name, g in GROUPS.items():
      if not (name.endswith('_ceiling') or name.endswith('_joists') or name.endswith('_cornice')): continue
      bm = g['bm']; lay = bm.faces.layers.int.get('scl') or bm.faces.layers.int.new('scl'); ceil_ = name.endswith('_ceiling')
      for fc in bm.faces:
        fc.normal_update(); fc[lay] = 1 if (fc.normal.z < -0.9 or not ceil_) else 0
      if ceil_: _cut(bm, lambda f_: f_[lay] == 1 and f_.normal.z < -0.9, 0.15, (0, 1))
      col = bm.verts.layers.float_vector.get('shellc') or bm.verts.layers.float_vector.new('shellc')
      for v in bm.verts: v[col] = (1.0, 1.0, 1.0)
      sag = {1: 0.008, 2: 0.008, 3: 0.007, 4: 0.005, 5: 0.003}.get(en, 0.0)
      for v in {v for f_ in bm.faces if f_[lay] == 1 for v in f_.verts}:
        q = v.co - wp; r = room_at(q, v.co.z - 0.3)
        if r is None: continue
        v[col] = ceil_k(v.co, r)
        if ceil_ and sag > 0 and all(f_[lay] == 1 for f_ in v.link_faces):
          x0, y0, x1, y1 = r['clear']; fx = (q.x - x0) / max(0.1, x1 - x0); fy = (q.y - y0) / max(0.1, y1 - y0)
          if 0.02 < fx < 0.98 and 0.02 < fy < 0.98:
            v.co.z -= sag * math.sin(math.pi * fx) * math.sin(math.pi * fy) * (0.8 + 0.2 * fbm(v.co * 0.9))
  # ---- reveals
  if on('SHELL_REVEAL'):
    for name, g in GROUPS.items():
      if not name.endswith('_reveals'): continue
      bm = g['bm']; col = bm.verts.layers.float_vector.get('shellc') or bm.verts.layers.float_vector.new('shellc')
      for v in bm.verts: v[col] = (1.0, 1.0, 1.0)
      # depth into the reveal from the room face: the frame end of each lining is darker (light reaches it once)
      for fc in bm.faces:
        fc.normal_update()
      for v in bm.verts:
        q = v.co - wp; best = None
        for r in rooms:
          x0, y0, x1, y1 = r['clear']; f = r['floor']
          if not (f * H - 0.1 <= v.co.z <= (f + 1) * H): continue
          dx = max(x0 - q.x, 0.0, q.x - x1); dy = max(y0 - q.y, 0.0, q.y - y1)
          if dx < 0.7 and dy < 0.7 and (dx > 0 or dy > 0): d = max(dx, dy); best = d if best is None else min(best, d)
        if best is None: continue
        k = 1.0 - 0.22 * sstep(0.0, 0.35, best); up = any(f_.normal.z > 0.9 for f_ in v.link_faces)
        if up: k *= 0.9   # dust and damp on the reveal floor
        v[col] = (k, k * 0.995, k * 0.985)
  return rep

def _traffic(P, r):
  """foot traffic over room r: shortest walks door-to-door and door-to-each-use-spot on a 0.1 m grid, blurred"""
  import numpy as np
  from collections import deque
  x0, y0, x1, y1 = r['clear']; ST = 0.1; f = r['floor']
  nx, ny = max(2, int((x1 - x0) / ST)), max(2, int((y1 - y0) / ST))
  X = x0 + (np.arange(nx) + 0.5) * ST; Y = y0 + (np.arange(ny) + 0.5) * ST
  free = np.ones((ny, nx), bool); furn = np.zeros((ny, nx), float)
  spots = []
  for sl in P['slots']:
    if sl['room'] != r['id'] or sl.get('on'): continue
    bx0, by0, bx1, by1, h = sl['box']
    if h < 0.05 or sl['kind'] in ('rug', 'hide_rug'): continue
    ix0, ix1 = np.searchsorted(X, bx0 - 0.12), np.searchsorted(X, bx1 + 0.12); iy0, iy1 = np.searchsorted(Y, by0 - 0.12), np.searchsorted(Y, by1 + 0.12)
    free[iy0:iy1, ix0:ix1] = False
    jx0, jx1 = np.searchsorted(X, bx0 - 0.25), np.searchsorted(X, bx1 + 0.25); jy0, jy1 = np.searchsorted(Y, by0 - 0.25), np.searchsorted(Y, by1 + 0.25)
    furn[jy0:jy1, jx0:jx1] = np.maximum(furn[jy0:jy1, jx0:jx1], 0.5); furn[iy0:iy1, ix0:ix1] = 1.0
    cx, cy = (bx0 + bx1) / 2, (by0 + by1) / 2; rx, ry = (x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy; L = math.hypot(rx, ry) or 1.0
    spots.append((cx + rx / L * (max(bx1 - bx0, by1 - by0) / 2 + 0.35), cy + ry / L * (max(bx1 - bx0, by1 - by0) / 2 + 0.35), 1.0 if sl['kind'] in ('hearth', 'range_hearth', 'shop_counter', 'trestle_table', 'workbench', 'stove', 'sink_unit', 'counter') else 0.5))
  doors = []
  for op in P['opens']:
    if op['floor'] != f or r['id'] not in op['rooms'] or op['sill'] > 0.05: continue
    if op['orient'] == 'x': doors.append((op['at'], y0 + 0.05 if abs(op['c'] - r['cell'][1]) < 1e-6 else y1 - 0.05))
    else: doors.append((x0 + 0.05 if abs(op['c'] - r['cell'][0]) < 1e-6 else x1 - 0.05, op['at']))
  for st in P['stairs']:
    if st['floor'] == f and x0 - 0.5 < st['bottom'][0] < x1 + 0.5 and y0 - 0.5 < st['bottom'][1] < y1 + 0.5: doors.append(tuple(st['bottom'][:2]))
    if st['floor'] + 1 == f and x0 - 0.5 < st['top'][0] < x1 + 0.5 and y0 - 0.5 < st['top'][1] < y1 + 0.5: doors.append(tuple(st['top'][:2]))
  def cell(px, py): return min(ny - 1, max(0, int((py - y0) / ST))), min(nx - 1, max(0, int((px - x0) / ST)))
  def near_free(j, i):
    if free[j, i]: return j, i
    best = None
    for jj in range(max(0, j - 6), min(ny, j + 7)):
      for ii in range(max(0, i - 6), min(nx, i + 7)):
        if free[jj, ii] and (best is None or (jj - j) ** 2 + (ii - i) ** 2 < best[0]): best = ((jj - j) ** 2 + (ii - i) ** 2, jj, ii)
    return (best[1], best[2]) if best else None
  acc = np.zeros((ny, nx), float)
  for dx_, dy_ in doors:
    s0 = near_free(*cell(dx_, dy_))
    if s0 is None: continue
    dist = np.full((ny, nx), -1, int); prev = {}; dist[s0] = 0; qq = deque([s0])
    while qq:
      j, i = qq.popleft()
      for dj, di in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
        jj, ii = j + dj, i + di
        if 0 <= jj < ny and 0 <= ii < nx and free[jj, ii] and dist[jj, ii] < 0: dist[jj, ii] = dist[j, i] + 1; prev[(jj, ii)] = (j, i); qq.append((jj, ii))
    tg = [(tx, ty, w) for tx, ty, w in spots] + [(ex, ey, 1.0) for ex, ey in doors if (ex, ey) != (dx_, dy_)]
    for tx, ty, w in tg:
      t0 = near_free(*cell(tx, ty))
      if t0 is None or dist[t0] < 0: continue
      c_ = t0
      while c_ in prev: acc[c_] += w; c_ = prev[c_]
      acc[c_] += w
  if acc.max() > 0:
    k = np.exp(-0.5 * (np.arange(-4, 5) * ST / 0.22) ** 2); k /= k.sum()
    for ax in (0, 1): acc = np.apply_along_axis(lambda a: np.convolve(a, k, mode='same'), ax, acc)
    acc = np.clip(acc / (np.percentile(acc[acc > 0], 95) + 1e-9), 0, 1)
  # dirt: along the walls (where the broom misses) and round furniture
  dw = np.minimum.outer(np.minimum(Y - y0, y1 - Y), np.ones(nx)); dw = np.minimum(dw, np.minimum(X - x0, x1 - X)[None, :])
  edge = np.clip(np.maximum(np.exp(-dw / 0.12), furn * 0.6), 0, 1)
  return (x0, y0, ST, acc, edge)

def _sample(hm, q):
  x0, y0, ST, acc, edge = hm; ny, nx = acc.shape
  fx = (q.x - x0) / ST - 0.5; fy = (q.y - y0) / ST - 0.5
  i0, j0 = int(math.floor(fx)), int(math.floor(fy)); tx, ty = fx - i0, fy - j0
  def at(a, j, i): return float(a[min(ny - 1, max(0, j)), min(nx - 1, max(0, i))])
  def bil(a): return (at(a, j0, i0) * (1 - tx) + at(a, j0, i0 + 1) * tx) * (1 - ty) + (at(a, j0 + 1, i0) * (1 - tx) + at(a, j0 + 1, i0 + 1) * tx) * ty
  return bil(acc), bil(edge)

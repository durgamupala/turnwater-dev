# World Clock invention -> minds build design (DESIGN.md). The open invention engine (agole tools/turnwater/clock/
# open_invention.py, v2) writes every invention's build at world.json open.places[].works[].build: parts with their
# stuff, role and engine dimensions (length, diameter, inner_radius, wall ...), joints with sized fasteners, nets, moves
# and claims. Its layout is a first placement only (P1 at the origin, the rest stacked on it); the owner of that engine
# said to re-place freely as long as the joints hold. This file:
#   1. turns engine dimensions into the shape dims shapes.py builds (a vessel also gets the floor it needs to hold
#      anything; a long wire is wound into a hank, keeping its length for the circuit);
#   2. lays the parts out so every joined pair really touches, each by its role (contents inside a vessel, a head over
#      its rim, an axle through its wheel, a pole lashed beside what it carries, the rest on top), and puts each joint
#      and fastener at the real contact with its axis through both parts;
#   3. keeps every engine number (sizes, fastener sizes, loads, claims). Nothing is resized to make it pass: if the
#      engine's peg is too short for the parts it joins, the gate says so and the invention thread hears about it.
#   python3 from_engine.py world.json OUTDIR [--only sound,light,electric,logic,records] [--all]
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
MINDS_NEEDS = ('wire', 'sound_dB', 'record_years', 'magnify', 'relay', 'memory_bits', 'logic_ops', 'signal', 'reach_km', 'horizon_km', 'foresee', 'volts')


COAT_MIN = 0.00002   # 20 um: one thin wash of paint (real coats 20-100 um)


def _rho(name):
  import materials as M
  return M.get(name)['density']


def dims(q):
  s = dict(q['shape']); k = s.pop('kind'); role = q.get('role')
  if k == 'rod_path':
    L, d = s['length'], s['diameter']
    if (role == 'wire' and L > 2.0) or (role in ('fibre', 'cord') and L > 0.3):   # a wound hank (a long wire keeps its length for the circuit; a cord is limp)
      rc = 0.06 if role == 'wire' else 0.02   # a cord is wound tight into a small skein
      turns = max(1.0, L / (2 * math.pi * rc)); layers = max(1, int(math.ceil(turns * d / 0.04)))
      tl = turns / layers
      return 'coil', dict(r_coil=rc, r_wire=d / 2, pitch=max(d, 0.04 / tl), turns=round(tl, 2), layers=layers), {'length_m': L}
    return 'rod_path', dict(points=[[-L / 2, 0, 0], [L / 2, 0, 0]], r=d / 2), {}
  if k == 'tube':
    # the engine's height is the inside depth: the wall runs on down round a floor as thick as the wall
    ri = s['inner_radius']; return 'tube', dict(r_in=ri, r_out=ri + s['wall'], h=s['height'] + s['wall']), {'floor_t': s['wall'], 'count': int(s.get('count') or 1)}
  if k in ('box', 'sheet') and s.get('cord_length') and 'diameter' in s:   # a knotted net: its whole cord, folded into a bundle
    L, d = s['cord_length'], s['diameter']; rc, H = 0.03, 0.2; tl = H / d; layers, run = 0, 0.0
    while run < L: run += 2 * math.pi * (rc + (layers + 0.5) * d) * tl; layers += 1   # wind layer on layer until it is all on
    return 'coil', dict(r_coil=rc, r_wire=d / 2, pitch=d, turns=round(tl, 2), layers=layers), {'length_m': L, 'net': [s['length'], s.get('width'), s.get('mesh')]}
  if k in ('box', 'sheet') and 'diameter' in s and 'width' not in s:   # a knotted net / cord of this length: bundled
    return dims(dict(q, shape=dict(kind='rod_path', length=s['length'], diameter=s['diameter']), role='wire' if s['length'] > 2.0 else role))
  if k in ('box', 'sheet') and role == 'coating' and q.get('mass_kg'):   # a coat as thick as the engine's mass spread over it (re-spread if it wraps round)
    t = q['mass_kg'] / (_rho(q['material']) * s['length'] * s['width'])
    return 'box', dict(x=s['length'], y=s['width'], z=max(t, COAT_MIN)), {}
  if k in ('box', 'sheet'): return 'box', dict(x=s['length'], y=s['width'], z=max(s['thickness'], 0.0005)), {}
  if k == 'ring': return 'tube', dict(r_out=s['radius'], r_in=s.get('bore', 0.05) / 2, h=s['thickness']), {'wheel': True}
  if k == 'sphere':   # the engine's approx_size is the side of a cube of its volume (mass / density): a ball of that volume
    a = s.get('approx_size', 0.1); return 'sphere', dict(r=round((3 * a ** 3 / (4 * math.pi)) ** (1 / 3), 4)), {}
  if k == 'lens':
    return 'lens', dict(r=s['diameter'] / 2, t=s['centre_thickness'], R1=s['face_radius'], R2=s['face_radius']), {}
  if k == 'coil':
    return 'coil', dict(r_coil=s['coil_diameter'] / 2, r_wire=s['wire_diameter'] / 2, pitch=s['length'] / s['turns'], turns=s['turns']), {}
  raise ValueError('engine shape %s has no minds shape yet' % k)


def half_h(kind, d, rot=None):
  if kind == 'box': return d['z'] / 2
  if kind in ('tube', 'cylinder'): return d['h'] / 2
  if kind == 'sphere': return d['r']
  if kind == 'lens': return d['r']          # stood on edge
  if kind == 'rod_path': return d['r']
  if kind == 'coil':
    if rot and any(rot): return d['r_coil'] + (2 * d.get('layers', 1) - 1) * d['r_wire']   # axis laid flat
    return d['turns'] * d['pitch'] / 2 + d['r_wire']                                     # a hank lying on its side
  return 0.05


def foot(kind, d):
  """Footprint half width on the ground, as laid out."""
  if kind == 'box': return max(d['x'], d['y']) / 2
  if kind in ('tube', 'cylinder'): return d.get('r_out', d.get('r', 0.05))
  if kind == 'sphere': return d['r']
  if kind == 'rod_path': return max(abs(c) for p in d['points'] for c in p[:2]) or d['r']
  if kind == 'coil': return d['r_coil']
  if kind == 'lens': return d['r']
  return 0.05


def snap(c, p, axis, steps=16):
  """Slide part c along -axis until it just touches p (SDF gap, never resizing): double the slide until they touch,
  then halve back to the first touch. A pair the grid cannot see (a 0.5 mm film over 2 m) keeps its layout."""
  import shapes as S
  ax = np.asarray(axis, float); start = np.asarray(c['at'], float)
  def at(t):
    c['at'] = list(start - ax * t); return S.gap(S.Part(c), S.Part(p), cap=60000)
  g, err, pt = at(0.0)
  if g <= 0.0005: return pt          # touching already (overlap within a joint is allowed): never lift it
  if g > 0.05 or err >= g: c['at'] = list(start); return None
  lo, hi = 0.0, g
  while at(hi)[0] > 0.0005:
    lo, hi = hi, hi * 2
    if hi > 0.4: c['at'] = list(start); return None
  for _ in range(steps):
    mid = (lo + hi) / 2
    if at(mid)[0] > 0.0005: lo = mid
    else: hi = mid
  g, err, pt = at(hi); return pt


def convert(b):
  parts = {}; order = []
  for q in b['parts']:
    kind, d, extra = dims(q)
    p = {'id': q['id'], 'material': q['material'], 'shape': dict(kind=kind, **d), 'at': [0, 0, 0], 'role': q.get('role'), 'engine_mass_kg': q.get('mass_kg')}
    if 'length_m' in extra: p['length_m'] = extra['length_m']
    if 'net' in extra: p['net_spread_m'] = extra['net']   # length, width, mesh when spread out (the bundle is how it is kept)
    for k in ('twisted', 'efficiency'):
      if k in q: p[k] = q[k]
    if kind == 'lens': p['rot'] = [0, 90, 0]
    if kind == 'coil' and q.get('role') == 'wire': p['rot'] = [0, 90, 0]
    p['_floor'] = extra.get('floor_t'); p['_count'] = extra.get('count', 1); parts[q['id']] = p; order.append(q['id'])
  joints = [dict(j) for j in b['joints']]; placed = {}; notes = []; slots = {}
  def top(pid):
    p = parts[pid]; return p['at'][2] + half_h(p['shape']['kind'], p['shape'], p.get('rot'))
  def place_root(pid):
    p = parts[pid]; p['at'] = [0.0, 0.0, half_h(p['shape']['kind'], p['shape'], p.get('rot'))]; placed[pid] = True
  def place(child, parent, j):
    c, p = parts[child], parts[parent]; ck, cs = c['shape']['kind'], c['shape']; pk, ps = p['shape']['kind'], p['shape']
    px, py, pz = p['at']; role = c.get('role')
    if role == 'coating' and ck == 'box' and pk in ('tube', 'cylinder'):   # paint wraps the host's outside, as thick as it is
      ro = ps.get('r_out', ps.get('r')); t = cs['z']
      if c.get('engine_mass_kg'):   # the same paint spread round the whole outside, not over the engine's flat L x W
        t = max(COAT_MIN, c['engine_mass_kg'] / (_rho(c['material']) * 2 * math.pi * ro * ps['h']))
      c['shape'] = dict(kind='tube', r_in=ro, r_out=ro + t, h=ps['h']); c['at'] = [px, py, pz]
      placed[child] = True; return [px + ro + t / 2, py, pz], [1, 0, 0], 'painted round it'
    if pk == 'tube' and p.get('_floor') and ck == 'sphere' and cs['r'] < ps['r_in'] and role in ('fuel', 'lump', None):
      floor_top = pz - ps['h'] / 2 + p['_floor']
      c['at'] = [px, py, floor_top + cs['r']]; at = [px, py, floor_top]; axis = [0, 0, 1]; how = 'inside'
    elif pk == 'tube' and ck == 'box' and min(cs['x'], cs['y']) >= 1.6 * ps['r_in']:
      c['at'] = [px, py, pz + ps['h'] / 2 + cs['z'] / 2]; at = [px + (ps['r_in'] + ps['r_out']) / 2, py, pz + ps['h'] / 2]; axis = [0, 0, 1]; how = 'over the rim'
    elif ck == 'rod_path' and pk == 'tube' and p.get('role') == 'ring':
      L = cs['points'][1][0] - cs['points'][0][0]; c['at'] = [px, py, pz]; c['rot'] = [0, 0, 0]
      cs['points'] = [[0, 0, -L / 2], [0, 0, L / 2]]; c['shape'] = cs; at = [px, py, pz]; axis = [0, 0, 1]; how = 'through the bore'
    elif ck == 'rod_path' and role in ('pole', 'mast', 'shaft', None) and pk in ('tube', 'box'):
      L = cs['points'][1][0] - cs['points'][0][0]; r = cs['r']
      side = (ps['r_out'] if pk == 'tube' else ps['x'] / 2) + r
      cs['points'] = [[0, 0, -L / 2], [0, 0, L / 2]]; c['shape'] = cs
      c['at'] = [px + side, py, L / 2]; at = [px + side - r, py, pz]; axis = [0, 1, 0]; how = 'stood beside, lashed'
    elif pk == 'rod_path' and ck != 'rod_path' or (pk == 'rod_path' and ck == 'rod_path' and role not in ('pole', 'mast')):
      # a shaft carries things on its ends (a head, a blade, a hook): next free end, touching it end-on
      ends = slots.setdefault(parent, [])
      sgn = 1 if len(ends) % 2 == 0 else -1; ends.append(sgn)
      L = ps['points'][1][0] - ps['points'][0][0]; ex = px + sgn * L / 2
      w = {'box': cs.get('x', 0) / 2, 'tube': cs.get('h', 0) / 2, 'sphere': cs.get('r', 0), 'rod_path': abs(cs['points'][0][0]) if ck == 'rod_path' else 0}.get(ck, 0.05)
      if ck == 'tube': c['rot'] = [0, 90, 0]
      c['at'] = [ex + sgn * w, py, pz]; at = [ex, py, pz]; axis = [1, 0, 0]; how = 'on the end of the shaft'
      if ck in ('box', 'sphere', 'rod_path'):   # rest it on the ground beside the shaft's line
        c['at'][2] = half_h(ck, cs, c.get('rot')); at[2] = min(pz, c['at'][2])
    elif ck == 'coil' and role in ('fibre', 'cord'):   # a skein of cord: laid flat on the ground beside what it is tied to
      ro = cs['r_coil'] + (2 * cs.get('layers', 1) - 1) * cs['r_wire'] + cs['r_wire']
      hy = {'box': ps.get('y', 0) / 2, 'tube': ps.get('r_out', 0), 'sphere': ps.get('r', 0)}.get(pk, 0.05)
      ch = half_h(ck, cs, None); c['at'] = [px, py - (hy + ro), ch]
      at = [px, py - hy, min(ch, pz)]; axis = [0, -1, 0]; how = 'against its side'
    else:   # first child on top; the next ones against the parent's sides (+x, -x, +y, -y), touching it
      ch = half_h(ck, cs, c.get('rot')); used = slots.setdefault(parent, []); k = len(used); used.append(child)
      dx = (cs['r_in'] + cs['r_out']) / 2 if ck == 'tube' else 0.0
      flat = pk == 'box' and ps['z'] < 0.02 and min(ps['x'], ps['y']) > 2.5 * 2 * max(ch, foot(ck, cs))
      if k == 0 or flat:
        ox, oy = (0.0, 0.0) if k == 0 else [(1, 0), (-1, 0), (0, 1), (0, -1)][(k - 1) % 4]
        ox, oy = ox * ps.get('x', 0) / 4, oy * ps.get('y', 0) / 4
        c['at'] = [px + ox, py + oy, top(parent) + ch]; at = [px + ox + dx, py + oy, top(parent)]; axis = [0, 0, 1]; how = 'on top'
      else:
        hx = {'box': ps.get('x', 0) / 2, 'tube': ps.get('r_out', 0), 'sphere': ps.get('r', 0), 'lens': ps.get('t', 0) / 2}.get(pk, 0.05)
        hy = {'box': ps.get('y', 0) / 2, 'tube': ps.get('r_out', 0), 'sphere': ps.get('r', 0), 'lens': ps.get('r', 0)}.get(pk, 0.05)
        cw = {'box': cs.get('x', 0) / 2, 'tube': cs.get('r_out', 0), 'sphere': cs.get('r', 0), 'lens': cs.get('t', 0) / 2,
              'rod_path': abs(cs['points'][0][0]) if ck == 'rod_path' else 0}.get(ck, 0.05)
        cy = {'box': cs.get('y', 0) / 2}.get(ck, cw)
        sx, sy = [(1, 0), (-1, 0), (0, 1), (0, -1)][(k - 1) % 4]
        c['at'] = [px + sx * (hx + cw), py + sy * (hy + cy), ch if ch <= top(parent) else max(pz, ch)]
        at = [px + sx * hx, py + sy * hy, max(pz, ch) if ck != 'box' else c['at'][2]]; axis = [sx, sy, 0]; how = 'against its side'
    placed[child] = True; return at, axis, how
  if not order: return None
  root = order[0]
  fp = {pid: foot(parts[pid]['shape']['kind'], parts[pid]['shape']) for pid in order}
  for pid in order:   # a wide thin sheet (a film, a mat) lies flat on the ground under the rest, never stood beside it
    s = parts[pid]['shape']
    if s['kind'] == 'box' and s['z'] < 0.02 and all(fp[pid] >= 2 * fp[o] for o in order if o != pid): root = pid
  if parts[root].get('role') == 'head':   # a drum skin is stretched over its body's mouth, never laid on the ground under it
    # (day-90 audit, 12 Dec): start from the body it is joined to, so the skin is placed over the rim
    body = [j['b'] if j['a'] == root else j['a'] for j in b['joints'] if root in (j['a'], j['b'])]
    body = [q for q in body if q in parts and parts[q].get('role') != 'head'] or [q for q in order if parts[q].get('role') != 'head']
    if body: root = body[0]
  place_root(root)
  todo = list(joints)
  while todo:   # joined child to an already placed part, from the root outwards (engine order among equals)
    nxt = next((j for j in todo if j['a'] in placed or j['b'] in placed), todo[0])
    todo.remove(nxt)
    a, b2 = nxt['a'], nxt['b']; j = nxt; pre = {x for x in placed}
    if a in placed and b2 not in placed: at, axis, how = place(b2, a, j)
    elif b2 in placed and a not in placed: at, axis, how = place(a, b2, j)
    elif a not in placed and b2 not in placed: place_root(a); at, axis, how = place(b2, a, j)
    else:
      A, B = parts[a], parts[b2]; at = list((np.asarray(A['at']) + np.asarray(B['at'])) / 2); axis = [0, 0, 1]; how = 'both placed already'
    if how in ('against its side', 'on top'):   # settle it until it really rests on its parent (a ring sinks round a ball)
      ch, pa = (b2, a) if b2 not in pre else (a, b2)
      pt = snap(parts[ch], parts[pa], axis)
      if pt is not None: at = list(pt)
    j['at'] = [round(float(v), 5) for v in at]; j['axis'] = axis; j['layout'] = how
    f = j.get('fastener') or {}
    if j['kind'] == 'lash': f['wraps'] = f.pop('count', 4) or 4
    if j['kind'] in ('glue', 'press', 'rests_in') and not f.get('material'): f.pop('material', None)
    j['fastener'] = {k: v for k, v in f.items() if v not in (None, 0, 0.0) or k == 'material'}
    if not j['fastener'].get('material'): j['fastener'].pop('material', None)
    if j.get('load_N') in (0, None): j.pop('load_N', None)
  for pid in order:   # parts with no joint: contents go in, the rest on top (the engine's own rule)
    if pid not in placed: place(pid, root, {})
  out_parts = []; extra_j = []
  for pid in order:
    p = parts[pid]; fl = p.pop('_floor')
    if fl:   # a vessel needs its floor: same stuff, made in one piece with the wall
      s = p['shape']; z0 = p['at'][2] - s['h'] / 2
      out_parts.append({'id': pid + '_floor', 'material': p['material'], 'shape': dict(kind='cylinder', r=s['r_in'] + 0.0005, h=fl), 'at': [p['at'][0], p['at'][1], z0 + fl / 2], 'role': 'floor'})
      extra_j.append({'id': pid + '_floor_J', 'kind': 'fused', 'a': pid, 'b': pid + '_floor', 'at': [p['at'][0] + s['r_in'], p['at'][1], z0 + fl / 2], 'layout': 'made in one piece'})
    p['at'] = [round(v, 5) for v in p['at']]; out_parts.append(p)
    n = p.pop('_count', 1)
    if n > 1:   # the engine's 'count' grown tubes bound side by side (a bone or reed only grows so wide): hex-packed, each
      # lashed to a touching neighbour, the engine's mass shared out (open_invention bundle 'side by side, bound')
      s = p['shape']; R = s['r_out']; em = p.get('engine_mass_kg'); fl_ = next((o for o in out_parts if o['id'] == pid + '_floor'), None)
      if em: p['engine_mass_kg'] = round(em / n, 4)
      lat = sorted(((i + j / 2) * 2 * R, j * math.sqrt(3) * R) for i in range(-6, 7) for j in range(-6, 7))
      lat = sorted(lat, key=lambda q: (round(math.hypot(*q), 6), math.atan2(q[1], q[0])))[:n]
      ids = [pid]
      for k, (dx, dy) in enumerate(lat[1:], 2):
        c = json.loads(json.dumps(p)); c['id'] = '%s_%d' % (pid, k); c['at'] = [p['at'][0] + dx, p['at'][1] + dy, p['at'][2]]; out_parts.append(c)
        if fl_:
          cf = json.loads(json.dumps(fl_)); cf['id'] = c['id'] + '_floor'; cf['at'] = [fl_['at'][0] + dx, fl_['at'][1] + dy, fl_['at'][2]]; out_parts.append(cf)
          extra_j.append({'id': cf['id'] + '_J', 'kind': 'fused', 'a': c['id'], 'b': cf['id'], 'at': [c['at'][0] + s['r_in'], c['at'][1], cf['at'][2]], 'layout': 'made in one piece'})
        nb = min(ids[:k - 1], key=lambda q: math.hypot(lat[ids.index(q)][0] - dx, lat[ids.index(q)][1] - dy)); m_ = lat[ids.index(nb)]
        extra_j.append({'id': c['id'] + '_bound', 'kind': 'lash', 'a': nb, 'b': c['id'], 'fastener': {'material': 'bast_fibre', 'd_m': 0.003, 'wraps': 3},
                        'at': [p['at'][0] + (m_[0] + dx) / 2, p['at'][1] + (m_[1] + dy) / 2, p['at'][2]], 'axis': [0, 0, 1], 'layout': 'bound side by side'})
        ids.append(c['id'])
  for j in joints:   # what lies inside a vessel rests on its floor (made in one piece with the wall)
    if j.get('layout') == 'inside':
      for k in ('a', 'b'):
        if j[k] + '_floor' in {o['id'] for o in out_parts}: j[k] = j[k] + '_floor'
    elif j.get('layout') == 'on top':   # a vessel set on top of something stands on its floor, not its wall: fasten there
      for k in ('a', 'b'):
        v = parts.get(j[k])
        if v and j[k] + '_floor' in {o['id'] for o in out_parts} and v['shape']['kind'] == 'tube':
          z0 = v['at'][2] - v['shape']['h'] / 2; o = parts[j['b' if k == 'a' else 'a']]
          import shapes as S
          film = o['shape']['kind'] == 'box' and o['shape']['z'] < 0.005   # a skin or film goes on the rim (laid flat later)
          if not film and abs(z0 - top(o['id'])) < 0.002 and S.gap(S.Part(v), S.Part(o), cap=60000)[0] > 0.0005:   # only if the wall misses it
            j[k] = j[k] + '_floor'; j['at'] = [v['at'][0], v['at'][1], z0]
  # drop the stack: whatever ends up lowest rests on the ground
  zmin = min(o['at'][2] - half_h(o['shape']['kind'], o['shape'], o.get('rot')) for o in out_parts)
  for o in out_parts: o['at'][2] = round(o['at'][2] - zmin, 5)
  for j in joints + extra_j: j['at'][2] = round(j['at'][2] - zmin, 5)
  claims = {}
  for k, v in (b.get('claims') or {}).items():   # engine claim names -> gate names
    claims[{'focal_m': 'P1.focal_m'}.get(k, k)] = v
  lens = [o['id'] for o in out_parts if o['shape']['kind'] == 'lens']
  if 'P1.focal_m' in claims and lens and lens[0] != 'P1': claims[lens[0] + '.focal_m'] = claims.pop('P1.focal_m')
  uses = []   # its own ways of use, from what its physics does (the engine does not list them yet)
  kinds = {n['kind'] for n in b.get('nets', [])}; need = b.get('for') or ''
  if 'sound' in kinds: uses.append({'use': 'strike' if any(o.get('role') in ('head', 'film') or o['material'] == 'hide' for o in out_parts) else 'blow'})
  if 'light' in kinds or 'magnify' in need: uses.append({'use': 'look'})
  if 'electric' in kinds or need == 'wire': uses.append({'use': 'connect'})
  if 'record' in need: uses += [{'use': 'write'}, {'use': 'read'}]
  if 'holds_L' in (b.get('claims') or {}): uses += [{'use': 'pour'}, {'use': 'store'}]
  if not uses: uses.append({'use': 'hold'})
  nets = []
  for n in b.get('nets', []):
    n = dict(n); n.setdefault('id', n['kind']); nets.append(n)
  return {'id': b['id'], 'era': b.get('era'), 'place': b.get('place'), 'name': b.get('name'), 'for': b.get('for'), 'mount': 'ground',
          'gaps_closed': b.get('gaps_closed'), 'parts': out_parts, 'joints': joints + extra_j, 'nets': nets, 'moves': b.get('moves', []),
          'logic': None if not b.get('logic') else {'engine': b['logic']}, 'claims': claims, 'uses': uses, 'type': 'invention', 'theory': b.get('theory'), 'engine_mass_kg': b.get('mass_kg'), 'source': 'world.json'}


def is_minds(w):
  b = w['build']; need = (w.get('for') or b.get('for') or '')
  return any(n['kind'] in ('sound', 'light', 'electric') for n in b.get('nets', [])) or bool(b.get('logic')) or any(k in need for k in MINDS_NEEDS)


if __name__ == '__main__':
  a = sys.argv[1:]; W = json.load(open(a[0])); out = a[1]; os.makedirs(out, exist_ok=True)
  places = W.get('open', W).get('places', W.get('places', []))
  n = 0
  for p in places:
    for w in p.get('works', []):
      if '--all' not in a and not is_minds(w): continue
      try: d = convert(w['build'])
      except Exception as e: print('CONVERT_FAIL', w['build'].get('id'), e); continue
      json.dump(d, open(os.path.join(out, d['id'] + '.json'), 'w'), indent=1); n += 1
    tm = p.get('thinking_machine')
    if tm: json.dump(tm, open(os.path.join(out, '%s-thinking_machine.json' % p.get('id')), 'w'), indent=1)
  print('FROM_ENGINE', n, 'designs ->', out)

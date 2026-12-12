# Physics and build-completeness gate for thinking machines, signal devices and networks (minds pipeline, 11 Dec).
# Owner rule: an invention is never judged by how much it looks like a real-world thing. It passes only if it is a
# COMPLETE build (every part exists, touches what it is joined to, every joint has a real fastener that fits) and it
# WORKS under the engines' physics: it stands, its joints hold, its circuits conduct end to end, its lenses focus
# where the parts are, its gears mesh, its logic computes the truth table it claims. Every claim the design makes
# must be computed here; a claim nothing can check is a FAIL ("unbacked claim"), never a pass.
#   python3 physics_gate.py DESIGN.json [--json OUT.json]
# Design format: DESIGN.md. Materials: materials.py (engines' matter.json + World Clock stuff). Gravity: Veyra's.
import json, math, os, sys, itertools
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'engine_data'))
import shapes as S, materials as M
import information as INFO
from engines import circuits as EC   # the engines' circuits engine (agole PR 25), vendored   # the engines' own gate table (Boole), vendored

TOL = 0.0015         # m: parts closer than this touch
CLAIM_TOL = 0.10     # claims must agree with the computed value within 10%
MAGNETS = ('lodestone', 'magnetite', 'iron', 'steel')   # stuff that holds a standing magnetism (iron and steel once stroked)
WIND_MS = 25.0       # m/s: design gust a thing left outdoors must stand (a strong gale, Beaufort 10 lower end; WMO 2012)
RHO_AIR = 1.2        # kg/m3 near the ground
FLAME_UP = 0.008     # m: a small flame's bright zone sits this far over its wick's tip (candle flame ~25 mm tall)
FASTENED = ('pin', 'bolt', 'rivet', 'peg', 'lash', 'hinge')
BONDED = ('glue', 'solder', 'weld', 'press', 'thread', 'wedge', 'mortar', 'fused', 'rests_in')
SURFACE_JOINTS = {'lash', 'glue', 'solder', 'weld', 'rests_in'}   # nothing cut: parts only meet
CONDUCTING_JOINTS = ('solder', 'weld', 'bolt', 'rivet', 'press', 'thread', 'fused', 'pin')


PAINT_BINDERS = ('fat', 'tallow', 'oil', 'honey', 'egg', 'blood', 'milk')   # bind pigment into a thin coat, not a load joint

# Numbers a design may set for itself, held to real limits (planted-fault review, 12 Dec): a design must never be able
# to talk its way past the physics by declaring a friendlier number than its parts give.
MAX_CORD_EFF = 0.6   # twisted yarn keeps at most ~half its fibres' strength (Hearle 1969: spun 0.45); more is not cord
MIN_EARTH_OHM = 5.0  # one plate set in the ground: 5-100 ohm (lower needs a field of plates, which is then built)
LEVER_RANGE = (0.25, 4.0)   # armature lever ratio a relay can have; outside it the build must show the lever
MIN_TEETH = 6        # fewer teeth cannot keep one pair in mesh (clock pinions start at 6)
SHAPE_DIMS = {'box': ('x', 'y', 'z'), 'cylinder': ('r', 'h'), 'tube': ('r_out', 'h'), 'sphere': ('r',), 'cone': ('h',),
              'lens': ('r', 't'), 'gear': ('r', 'h', 'teeth'), 'rod_path': ('r',), 'coil': ('r_coil', 'r_wire', 'pitch', 'turns'),
              'ring': ('r_out', 'h')}
FORCED_AIR = ('bellows', 'blower')
SUN_C = 70   # a dark surface in full sun reaches about 70 C (ASHRAE sol-air temperature): a binder that softens below it creeps off outdoors


def cord_eff(P, pid, add):
  """A cord's spinning efficiency: the part's own number if it gives one (held to real limits), else the engine's."""
  tw = P.spec.get('twisted'); e = P.spec.get('efficiency')
  if e is not None and not (0 < e <= MAX_CORD_EFF):
    add('stuff', False, '%s: cord efficiency %.2f is outside real limits (0-%.1f: twisting keeps at most about half the fibres\' strength)' % (pid, e, MAX_CORD_EFF))
    e = min(max(e, 0.0), MAX_CORD_EFF)
  return e or (0.08 if not tw else 0.45 if tw == 'spun' else 0.25)


# ISO 226:2003 threshold of hearing (dB SPL, free field) by frequency (Hz)
_ISO226 = [(20, 78.5), (25, 68.7), (31.5, 59.5), (40, 51.1), (50, 44.0), (63, 37.5), (80, 31.5), (100, 26.5), (125, 22.1),
           (160, 17.9), (200, 14.4), (250, 11.4), (315, 8.6), (400, 6.2), (500, 4.4), (630, 3.0), (800, 2.2), (1000, 2.4),
           (1250, 3.5), (1600, 1.7), (2000, -1.3), (2500, -4.2), (3150, -6.0), (4000, -5.4), (5000, -1.5), (6300, 6.0),
           (8000, 12.6), (10000, 13.9), (12500, 12.3)]


def _iso226(f):
  xs = [math.log(a) for a, _ in _ISO226]; ys = [b for _, b in _ISO226]
  return float(np.interp(math.log(max(20.0, min(12500.0, f))), xs, ys))


class Gate:
  def __init__(self, design):
    self.D = design; self.checks = []; self.parts = {}; self.mat = {}; self.claimed = dict(design.get('claims', {}))
    self.computed = {}

  def add(self, name, ok, msg, **kw):
    self.checks.append(dict(check=name, ok=bool(ok), msg=msg, **kw)); return ok

  # ---------------------------------------------------------------- 1. parts and stuff
  def grown(self):
    """Stuff that grows as a tube (bone, reed): a tube part of it is one grown bone or stem, cut and used as it grew,
    so it can be no wider, and its wall no thinner, than any that grows (extra.json grown_max_d_m, grown_max_bore).
    Day-90 audit (12 Dec): the World Clock built 10 cm bone tubes with 3 mm walls and a 37 cm reed, and all passed."""
    ok = True
    for pid, P in self.parts.items():
      m = self.mat[pid]
      if not m.get('hollow') or P.kind != 'tube' or P.spec.get('role') == 'floor': continue
      D = 2 * P.d['r_out']; K = P.d['r_in'] / P.d['r_out']; dmax = m.get('grown_max_d_m'); kmax = m.get('grown_max_bore')
      if dmax and D > dmax:
        ok &= self.add('grown', False, '%s: a %s tube %.0f mm across: %s does not grow that wide (at most about %.0f mm)' % (pid, m['name'], D * 1000, m['name'], dmax * 1000))
      elif kmax and K > kmax:
        ok &= self.add('grown', False, '%s: a %s tube %.0f mm across with a %.1f mm wall: %s does not grow that thin (bore at most %.0f%% of its width)'
                       % (pid, m['name'], D * 1000, (P.d['r_out'] - P.d['r_in']) * 1000, m['name'], kmax * 100))
    return ok

  def load_parts(self):
    ids = set()
    for p in self.D.get('parts', []):
      if p['id'] in ids: self.add('parts', False, 'two parts are called %s' % p['id']); continue
      ids.add(p['id'])
      sh = p.get('shape', {}); bad = [k for k in SHAPE_DIMS.get(sh.get('kind'), ()) if not (isinstance(sh.get(k), (int, float)) and sh[k] > 0)]
      if sh.get('kind') in ('tube', 'ring') and not bad and not (0 <= sh.get('r_in', 0) < sh['r_out']): bad.append('r_in')
      if sh.get('kind') == 'cone' and not bad and not (min(sh.get('r1', 0), sh.get('r2', 0)) >= 0 and max(sh.get('r1', 0), sh.get('r2', 0)) > 0): bad.append('r1/r2')
      if sh.get('kind') == 'gear' and not bad and (sh['teeth'] != int(sh['teeth']) or sh['teeth'] < MIN_TEETH):
        self.add('gears', False, 'part %s: a gear has a whole number of teeth, at least %d (has %s)' % (p['id'], MIN_TEETH, sh['teeth']))
      if 'length_m' in p and not (isinstance(p['length_m'], (int, float)) and p['length_m'] > 0): bad.append('length_m')
      if bad:
        self.add('parts', False, 'part %s: size %s must be a positive number (%s)' % (p['id'], '/'.join(bad), {k: sh.get(k, p.get(k)) for k in bad})); continue
      try: self.parts[p['id']] = S.Part(p)
      except Exception as e: self.add('parts', False, 'part %s has no buildable shape (%s)' % (p['id'], e)); continue
      m = M.get(p['material']); self.mat[p['id']] = m
      if not m['known'] or not m['density']:
        self.add('stuff', False, 'part %s: stuff "%s" is not in the engines\' material data' % (p['id'], p['material']))
    self.add('parts', len(self.parts) > 0, '%d parts' % len(self.parts))

  def mass(self):
    tot = 0.0; mom = np.zeros(3); per = {}
    for pid, P in self.parts.items():
      m = self.mat[pid]; kg = (m['density'] or 0) * P.volume(); per[pid] = kg; tot += kg; mom += kg * P.centroid
      cov = P.spec.get('covered')
      if cov:   # the thread wound over a wire: a thin tube of it along the wire's length
        cm = M.get(cov['material']); L, _ = S.length_and_area(P.kind, P.d); r = P.d['r'] if P.kind == 'rod_path' else P.d['r_wire']
        t = cov.get('t_m', 0.0003)
        if not cm['known']: self.add('stuff', False, '%s: covering %s is not in the engines' % (pid, cov['material']))
        ck = (cm['density'] or 0) * math.pi * ((r + t) ** 2 - r ** 2) * L; per[pid] += ck; tot += ck; mom += ck * P.centroid
    for j in self.D.get('joints', []):
      f = j.get('fastener')
      if f and f.get('material') and f.get('d_m'):
        fm = M.get(f['material']); kg = (fm['density'] or 0) * math.pi * (f['d_m'] / 2) ** 2 * f.get('l_m', f['d_m']) * f.get('count', 1)
        tot += kg; mom += kg * np.asarray(j['at'], float)
    self.part_kg = per; self.total_kg = tot; self.com = mom / max(tot, 1e-12); self.computed['mass_kg'] = tot
    self.add('mass', tot > 0, 'mass %.3f kg, centre of mass %s m' % (tot, np.round(self.com, 3).tolist()))

  # ---------------------------------------------------------------- 2. contact, joints, fasteners
  def contacts(self):
    self.touch = {}; pids = list(self.parts)
    joined = {(j['a'], j['b']) for j in self.D.get('joints', [])} | {(j['b'], j['a']) for j in self.D.get('joints', [])}
    for a, b in itertools.combinations(pids, 2):
      A, B = self.parts[a], self.parts[b]
      if np.any(np.minimum(A.hi, B.hi) + TOL < np.maximum(A.lo, B.lo)): continue
      g, err, pt = S.gap(A, B)
      if g <= TOL + err: self.touch[(a, b)] = self.touch[(b, a)] = (g, pt)
      # solid through solid: only where they are joined (a tenon in its mortise, a pin in its hole, a wire in a groove)
      wet = 'water' in (self.mat[a]['kind'], self.mat[b]['kind'])   # a liquid fills round what stands in it
      if not wet and g < -max(0.004, 0.15 * min(np.min(A.hi - A.lo), np.min(B.hi - B.lo))) and (a, b) not in joined:
        self.add('interpenetration', False, 'parts %s and %s pass through each other (%.1f mm) with no joint between them' % (a, b, -g * 1000))
      # joined only at the surface (tied, glued, soldered, set on): they meet, they do not sink into each other. Only
      # joinery that cuts a hole or socket (pins, bolts, axles, tenons, pressed cores) may put one part inside another
      kinds = {j['kind'] for j in self.D.get('joints', []) if {j['a'], j['b']} == {a, b}}
      if not wet and kinds and not (kinds - SURFACE_JOINTS) and g < -(0.003 + err):
        self.add('interpenetration', False, 'parts %s and %s are %s but sink %.1f mm into each other (nothing is cut for that)' % (a, b, '/'.join(sorted(kinds)), -g * 1000))

  def joints(self):
    ok_all = True
    for j in self.D.get('joints', []):
      jid = j.get('id', '%s-%s' % (j.get('a'), j.get('b'))); a, b = j.get('a'), j.get('b'); kind = j.get('kind')
      if a not in self.parts or b not in self.parts:
        ok_all &= self.add('joint', False, '%s joins a part that is not built (%s, %s)' % (jid, a, b)); continue
      A, B = self.parts[a], self.parts[b]; at = np.asarray(j['at'], float)
      if (a, b) not in self.touch:
        ok_all &= self.add('joint', False, '%s: %s and %s do not touch (gap %.1f mm)' % (jid, a, b, S.gap(A, B)[0] * 1000)); continue
      f = j.get('fastener') or {}; d = f.get('d_m', 0.0)
      reach = max(0.004, d)
      da, db = float(A.sdf(at)[0]), float(B.sdf(at)[0])
      if da > reach or db > reach:
        ok_all &= self.add('joint', False, '%s: joint point is %.1f / %.1f mm off the parts it joins' % (jid, da * 1000, db * 1000)); continue
      if kind in FASTENED:
        if not f.get('material') or d <= 0:
          ok_all &= self.add('fastener', False, '%s: a %s joint with no fastener (material, d_m)' % (jid, kind)); continue
        fm = M.get(f['material'])
        if not fm['known']: ok_all &= self.add('fastener', False, '%s: fastener stuff %s unknown' % (jid, f['material'])); continue
        if kind == 'lash':
          if fm['kind'] not in ('fibre', 'animal', 'plant') and f['material'] not in ('cord', 'leather', 'hide', 'bast_fibre', 'copper', 'bronze', 'iron'):
            ok_all &= self.add('fastener', False, '%s: lashing must be a cord, thong or soft wire, not %s' % (jid, f['material']))
          self.add('fastener', True, '%s: %s lashing d %.1f mm x %d wraps' % (jid, f['material'], d * 1000, f.get('wraps', 6)))
          continue
        ax = np.asarray(j.get('axis', (0, 0, 1)), float); ax /= np.linalg.norm(ax)
        span = float(np.linalg.norm(np.maximum(A.hi, B.hi) - np.minimum(A.lo, B.lo)))
        thru = f.get('through', [a, b])   # an axle is its own pin: only the wheel on it is drilled
        grip = sum(S.chord_inside(self.parts[q], at, ax, span) for q in thru)
        need = grip + (0.8 * d if kind == 'bolt' else 0)       # a bolt also needs room for its nut
        L = f.get('l_m', 0)
        if L + 1e-4 < need:
          ok_all &= self.add('fastener', False, '%s: %s %.0f mm long but must pass %.0f mm of stuff' % (jid, kind, L * 1000, need * 1000)); continue
        if grip < 1.5 * d and kind != 'hinge':
          ok_all &= self.add('fastener', False, '%s: %s grips only %.1f mm of the parts (needs >= 1.5 d = %.1f mm)' % (jid, kind, grip * 1000, 1.5 * d * 1000)); continue
        # edge distance: a ring of radius d around the pin, inside each part where the pin passes through it
        perp = np.cross(ax, [1, 0, 0] if abs(ax[0]) < 0.9 else [0, 1, 0]); perp /= np.linalg.norm(perp); perp2 = np.cross(ax, perp)
        ang = np.linspace(0, 2 * math.pi, 16, endpoint=False)
        for P, nm in [(self.parts[q], q) for q in thru]:
          t = np.linspace(-span, span, 801); line = at[None] + t[:, None] * ax[None]; ins = t[P.sdf(line) < 0]
          if len(ins) == 0:
            ok_all &= self.add('fastener', False, '%s: the %s does not pass through %s' % (jid, kind, nm)); break
          mid = at + ax * float(ins.mean())
          ring = mid[None] + d * (np.cos(ang)[:, None] * perp[None] + np.sin(ang)[:, None] * perp2[None])
          if (P.sdf(ring) > 0).any():
            ok_all &= self.add('fastener', False, '%s: a %.0f mm %s is too close to the edge of %s (breaks out)' % (jid, d * 1000, kind, nm)); break
        else:
          self.add('fastener', True, '%s: %s %s d %.1f mm, grips %.0f mm' % (jid, f['material'], kind, d * 1000, grip * 1000))
      elif kind in BONDED:
        ma, mb = self.mat[a], self.mat[b]
        if kind == 'solder':
          fm = M.get(f.get('material', 'tin'))
          if not fm['metal'] or not ma['metal'] or not mb['metal']:
            ok_all &= self.add('bond', False, '%s: solder joins metals only (%s, %s)' % (jid, ma['name'], mb['name'])); continue
          if not fm['melts_C'] or fm['melts_C'] >= 0.8 * min(ma['melts_C'] or 9999, mb['melts_C'] or 9999):
            ok_all &= self.add('bond', False, '%s: solder %s does not melt well below the parts' % (jid, fm['name'])); continue
        if kind == 'fused' and ma['name'] != mb['name']:   # melted into one piece (a vessel and its floor): one stuff
          ok_all &= self.add('bond', False, '%s: fused means made in one piece of one stuff (%s, %s): use a joint that holds unlike stuff' % (jid, ma['name'], mb['name'])); continue
        if kind == 'weld' and not (ma['metal'] and mb['metal'] and ma['name'] == mb['name']):
          ok_all &= self.add('bond', False, '%s: a weld joins one metal to itself (%s, %s)' % (jid, ma['name'], mb['name'])); continue
        if kind == 'glue':
          fm = M.get(f.get('material', ''))
          def thin(P): return (P.kind == 'tube' and P.d['r_out'] - P.d['r_in'] < 0.003) or min(S.half_extent_local(P.kind, P.d)) < 0.0015
          paint = any(self.parts[x].spec.get('role') in ('coating', 'film', 'pigment') and thin(self.parts[x]) for x in (a, b))
          oily = any(w in (fm['name'] or '') for w in PAINT_BINDERS)
          if not fm['binds'] and not (paint and oily):
            ok_all &= self.add('bond', False, '%s: glue %s does not bind (needs a binding stuff: resin, wax...)' % (jid, f.get('material'))); continue
          if not fm['binds']: self.add('bond', True, '%s: %s binds a paint layer (pigment in fat/oil, thin coat only)' % (jid, fm['name']))
        self.add('bond', True, '%s: %s %s-%s' % (jid, kind, a, b))
      else:
        ok_all &= self.add('joint', False, '%s: unknown joint kind %s' % (jid, kind))
    return ok_all

  # ---------------------------------------------------------------- 3. one assembly, resting parts, load on joints
  def _contact_area(self, a, b):
    """Area where two parts meet: grid points within one step of both surfaces form a slab ~2 steps thick over it."""
    A, B = self.parts[a], self.parts[b]; s = 0.001
    lo = np.maximum(A.lo, B.lo) - 2 * s; hi = np.minimum(A.hi, B.hi) + 2 * s
    if np.any(hi <= lo): return 0.0
    ext = hi - lo; s = max(s, float((np.prod(ext) / 400000) ** (1 / 3)))
    ax = [np.arange(lo[i], hi[i] + s / 2, s) for i in range(3)]
    g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
    n = int(np.count_nonzero((np.abs(A.sdf(g)) <= s) & (np.abs(B.sdf(g)) <= s)))
    return n * s ** 3 / (2 * s)

  def cords(self):
    """A cord, rope or fibre is limp: it cannot stand out straight in the air. A straight cord must be carried along
    its length (lying on something, or tied at both ends and pulled taut): no end may reach more than 10 cm past the
    last point that holds it (a touch or a joint). Coiled cords are coil parts and are judged as bundles."""
    ok = True
    for pid, P in self.parts.items():
      if P.kind != 'rod_path' or not (P.spec.get('twisted') or P.spec.get('role') in ('fibre', 'cord') or self.mat[pid]['name'] in ('cord', 'bast_fibre')):
        continue
      if P.lo[2] <= TOL + 1e-6: continue   # lying on the ground
      pts = np.asarray(S.path_points('rod_path', P.d), float) @ P.R.T + P.at
      hold = [np.asarray(pt, float) for (a, b), (g, pt) in self.touch.items() if a == pid and pt is not None]
      hold += [np.asarray(j['at'], float) for j in self.D.get('joints', []) if pid in (j.get('a'), j.get('b'))]
      if not hold: continue   # nothing holds it: assembly() already fails it
      over = max(min(float(np.linalg.norm(e - h)) for h in hold) for e in (pts[0], pts[-1]))
      if over > 0.10:
        ok &= self.add('cord', False, '%s (%s) sticks out %.2f m stiff past what holds it: a cord is limp (coil it, lay it along something, or tie both ends)' % (pid, self.mat[pid]['name'], over))
    return ok

  def assembly(self):
    loose = {p['id'] for p in self.D.get('parts', []) if p.get('loose')}
    # a loose part (water in a jar, a stone in a pile) is free, not weightless: it still lies on something or the ground
    held = {p for p in self.parts if p not in loose or self.parts[p].lo[2] <= TOL + 1e-6}
    grew = True
    while grew:   # two loose things touching only each other still lie on nothing
      grew = False
      for p in loose:
        if p in self.parts and p not in held and any(a == p and b in held for a, b in self.touch): held.add(p); grew = True
    adrift = [p for p in loose if p in self.parts and p not in held]
    if adrift: self.add('assembly', False, 'loose parts lying on nothing: %s' % ', '.join(sorted(adrift)))
    pids = [p for p in self.parts if p not in loose]
    self.ground = [p for p in pids if self.parts[p].lo[2] <= TOL + 1e-6]
    mount = self.D.get('mount', 'ground')
    if mount in ('hang', 'wall'):   # held from above or from a wall: by a named fixing, which is the 'ground' its load runs to
      hf = self.D.get('hangs_from') or {}
      if hf.get('part') not in self.parts:
        return self.add('support', False, 'mounted (%s) but names nothing it hangs from (hangs_from: a hook, peg or nail part and its fixing)' % mount)
      self.ground = [hf['part']]
    if mount == 'ground' and not self.ground:
      return self.add('support', False, 'nothing touches the ground (lowest part at %.3f m)' % min(self.parts[p].lo[2] for p in pids))
    jpairs = {}
    for j in self.D.get('joints', []):
      if j.get('a') in self.parts and j.get('b') in self.parts: jpairs.setdefault(frozenset((j['a'], j['b'])), []).append(j)
    # a part touching another with no joint between them must be RESTING on it (the touch is below its centre)
    edges = set(jpairs)
    for (a, b), (g, pt) in self.touch.items():
      if a in loose or b in loose or frozenset((a, b)) in jpairs or pt is None: continue
      upper = a if self.parts[a].mid[2] > self.parts[b].mid[2] else b
      P = self.parts[upper]
      if pt[2] <= P.lo[2] + 0.35 * (P.hi[2] - P.lo[2]): edges.add(frozenset((a, b)))
    adj = {p: set() for p in pids}
    for e in edges:
      x, y = tuple(e)
      if x in adj and y in adj: adj[x].add(y); adj[y].add(x)
    seen = set(); stack = list(self.ground or pids[:1])
    while stack:
      q = stack.pop()
      if q in seen: continue
      seen.add(q); stack.extend(adj[q] - seen)
    lost = [p for p in pids if p not in seen]
    ok = self.add('assembly', not lost, 'one assembly' if not lost else 'parts held by nothing: %s' % ', '.join(lost))
    # load on each joint: what falls if that pair's joints go (dynamic factor 2), shared by the pair's fasteners
    g = M.G_VEYRA
    for pair, js in jpairs.items():
      a2 = {p: set(n) for p, n in adj.items()}; x, y = tuple(pair)
      if x in a2 and y in a2: a2[x].discard(y); a2[y].discard(x)
      seen2 = set(); stack = list(self.ground or pids[:1])
      while stack:
        q = stack.pop()
        if q in seen2: continue
        seen2.add(q); stack.extend(a2[q] - seen2)
      falls = sum(self.part_kg[p] for p in pids if p not in seen2)
      for j in js:
        load = max(j.get('load_N') or 0.0, 2 * g * falls / len(js))   # a declared load may add margin, never lift weight off
        f = j.get('fastener') or {}; k = j['kind']; cap = None
        if k in ('pin', 'bolt', 'rivet', 'peg', 'hinge') and f.get('material'):
          fm = M.get(f['material']); cap = (fm['shear'] or 0) * math.pi * (f['d_m'] / 2) ** 2 * f.get('count', 1)
        elif k in ('glue', 'solder', 'fused') and falls > 0:   # a bond: the binder's (or the one stuff's) shear over the contact
          a_, b_ = tuple(pair); fm = M.get(f.get('material') or self.mat[a_]['name']) if k != 'fused' else self.mat[a_]
          paint = any(self.parts[x].spec.get('role') in ('coating', 'film', 'pigment') for x in (a_, b_)) and any(w in (fm['name'] or '') for w in PAINT_BINDERS)
          if paint: continue   # a paint coat holds only itself
          if k != 'fused' and self.D.get('mount', 'ground') != 'inside' and (fm['melts_C'] or 999) < SUN_C:
            ok &= self.add('joint_load', False, '%s: %s softens at %.0f C and a surface in the sun reaches %d C: it cannot carry %.0f N outdoors'
                           % (j.get('id', '?'), fm['name'], fm['melts_C'], SUN_C, load)); continue
          if not fm['shear']:
            ok &= self.add('joint_load', False, '%s: %s has no known strength: it cannot be trusted with %.0f N' % (j.get('id', '?'), fm['name'], load)); continue
          cap = fm['shear'] * self._contact_area(a_, b_)
        elif k == 'lash' and f.get('material'):
          fm = M.get(f['material']); cap = 0.5 * (fm['strength'] or 0) * math.pi * (f['d_m'] / 2) ** 2 * 2 * f.get('wraps', 6)   # friction-held wraps: half the cord's strength each leg
        if cap is not None and load > 0:
          ok &= self.add('joint_load', cap >= load, '%s: carries %.0f N, holds %.0f N' % (j.get('id', '?'), load, cap))
    return ok

  def stands(self):
    mount = self.D.get('mount', 'ground')
    if mount in ('hang', 'wall'):
      hf = self.D.get('hangs_from') or {}; f = hf.get('fastener') or {}; W = 2 * M.G_VEYRA * self.total_kg
      if not (f.get('material') and f.get('d_m')): return self.add('stands', False, 'hangs_from %s has no fixing (material, d_m)' % hf.get('part'))
      fm = M.get(f['material']); n = f.get('count', 1); cap = (fm['shear'] or 0) * math.pi * (f['d_m'] / 2) ** 2 * n
      ok = self.add('stands', cap >= W, 'hung on %d %s fixing(s) %.0f mm: holds %.0f N, the whole thing pulls %.0f N (x2)' % (n, fm['name'], f['d_m'] * 1000, cap, W))
      at = np.asarray(hf.get('at', self.parts[hf['part']].mid), float)
      if mount == 'hang':   # a hung thing swings until its centre of mass is under the point: it must already be
        ok &= self.add('stands', self.com[2] < at[2] and float(np.linalg.norm(self.com[:2] - at[:2])) <= 0.02,
                       'hangs with its centre of mass %.0f mm below and %.0f mm beside the hook' % ((at[2] - self.com[2]) * 1000, 1000 * float(np.linalg.norm(self.com[:2] - at[:2]))))
      elif n < 2:   # on a wall the weight's lever turns it about one fixing: two or more hold it square
        ok &= self.add('stands', False, 'on a wall with one fixing it swings round it: needs two or more')
      return ok
    if mount != 'ground': return self.add('stands', True, 'mounted (%s): no standing test' % mount)
    pts = []
    for p in self.ground:
      P = self.parts[p]; lo, hi = P.lo.copy(), P.hi.copy(); hi[2] = lo[2] + 0.003
      ax = [np.linspace(lo[i], hi[i], 40 if i < 2 else 3) for i in range(3)]
      g = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3); g = g[(P.sdf(g) <= 0.0015) & (g[:, 2] <= 0.003)]
      pts += g[:, :2].tolist()
    hull = S.hull2d(np.asarray(pts)) if pts else []; self._hull = hull
    if len(hull) < 3: return self.add('stands', False, 'touches the ground at a point or line only: it falls over')
    margin = S.inside_margin(hull, self.com[:2]); size = float(np.ptp(np.asarray(hull), axis=0).min())
    # what stands ON the ground parts must have its own centre of mass over where it touches them. Ground parts that
    # carry the same load together (the legs of a tripod) share it: their contacts with it count as one footprint.
    cords = {p for p, P in self.parts.items() if P.kind == 'rod_path' and (self.mat[p]['kind'] in ('fibre', 'plant', 'animal') or P.d['r'] <= 0.003)}   # cords and thin wire leads pull, never prop
    ab = {}
    for gp in self.ground:
      above, stack = set(), [gp]
      while stack:
        q = stack.pop()
        for (x, y), _ in self.touch.items():
          if x == q and y not in above and y not in self.ground and y not in cords and self.parts[y].mid[2] > self.parts[x].mid[2]: above.add(y); stack.append(y)
        for jt in self.D.get('joints', []):
          for x, y in ((jt['a'], jt['b']), (jt['b'], jt['a'])):
            if x == q and y in self.parts and y not in above and y not in self.ground and y not in cords and self.parts[y].mid[2] > self.parts[x].mid[2]: above.add(y); stack.append(y)
      if above: ab[gp] = above
    groups = []
    for gp in ab:   # ground parts sharing any load stand together
      hit = [gr for gr in groups if any(ab[gp] & ab[o] for o in gr)]
      merged = {gp}.union(*hit) if hit else {gp}
      groups = [gr for gr in groups if gr not in hit] + [merged]
    for gr in groups:
      above = set().union(*(ab[g_] for g_ in gr))
      kg = sum(self.part_kg[p] for p in above); c = sum(self.part_kg[p] * self.parts[p].centroid for p in above) / max(kg, 1e-12)
      cp = []
      for gp in gr:
        G = self.parts[gp]
        for p in above:
          if (gp, p) not in self.touch: continue
          P = self.parts[p]; lo = np.maximum(G.lo, P.lo) - TOL; hi = np.minimum(G.hi, P.hi) + TOL
          ax = [np.linspace(lo[i], hi[i], 24) for i in range(3)]; gg = np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
          step = float(np.max((hi - lo) / 23)) * 0.87
          gg = gg[(G.sdf(gg) <= TOL + step) & (P.sdf(gg) <= TOL + step)]; cp += gg[:, :2].tolist()
        cp += [jt['at'][:2] for jt in self.D.get('joints', []) if gp in (jt['a'], jt['b']) and ({jt['a'], jt['b']} - {gp}) & above]
      h2 = S.hull2d(np.asarray(cp)) if len(cp) >= 3 else []
      m2 = S.inside_margin(h2, c[:2]) if len(h2) >= 3 else -1
      if m2 < 0:
        self.add('stands', False, 'what stands on %s (%.0f kg) has its centre of mass %.0f mm outside where it touches it: it topples' % ('+'.join(sorted(gr)), kg, -m2 * 1000 if m2 > -1 else 0))
    return self.add('stands', margin > 0.02 * size, 'centre of mass %.0f mm inside its footprint (%.0f mm across)' % (margin * 1000, size * 1000))

  def wind(self):
    """A thing left outdoors must not blow over or slide in a gale (WIND_MS, or the design's site wind_ms): drag
    F = 1/2 rho V^2 Cd A on every part (its area seen by the wind; no shielding, so on the safe side), turned over its
    downwind footprint edge against its own weight (x1.5), and slid on the ground against friction 0.5 (x1.5).
    Only things left out (see below); hung and wall things are not tested. Added 12 Dec: masts, beacons and towers
    had no wind check at all."""
    # only what is left standing out in all weather: masts and lines (span, radio), signal beacons (sight), or a design
    # whose site says left_out. Hand things (a pot, a heliograph an operator packs away) are taken in from a storm.
    site = self.D.get('site') or {}
    left = site.get('left_out', any(n['kind'] in ('span', 'radio', 'sight', 'messenger') for n in self.D.get('nets', [])))
    if self.D.get('mount', 'ground') != 'ground' or site.get('indoors') or not left: return True
    V = float((self.D.get('site') or {}).get('wind_ms', WIND_MS)); q = 0.5 * RHO_AIR * V * V
    hull = getattr(self, '_hull', None)
    if hull is None or len(hull) < 3: return True
    W = self.total_kg * M.G_VEYRA; worst = None
    for k in range(8):
      a = k * math.pi / 4; u = np.array([math.cos(a), math.sin(a), 0.0]); F = Mo = 0.0
      for pid, P in self.parts.items():
        if P.kind == 'rod_path':
          pts = S.path_points(P.kind, P.d) @ P.R.T
          A = sum(np.linalg.norm(np.cross(pts[i + 1] - pts[i], u)) for i in range(len(pts) - 1)) * 2 * P.d['r']; Cd = 1.2
        else:
          e = P.hi - P.lo; side = abs(u[0]) * e[1] + abs(u[1]) * e[0]
          A = side * e[2] * (1.0 if P.kind in ('box', 'plate', 'sheet') else math.pi / 4); Cd = 1.2
        f = q * Cd * A; F += f; Mo += f * float(P.centroid[2])
      for n in self.D.get('nets', []):   # a strung line: half of each span's wire leans on this mast, at the wire's height
        if n['kind'] != 'span': continue
        for w in n.get('wires', []):
          if w not in self.parts: continue
          Wp = self.parts[w]; f = q * 1.2 * 2 * Wp.d['r'] * n['span_m'] / 2 * math.sqrt(max(0.0, 1 - (u[0] if n.get('toward', '+x')[1] == 'x' else u[1]) ** 2))
          F += f; Mo += f * float(Wp.hi[2])
      d = max(float(np.dot(np.asarray(p), u[:2])) for p in hull) - float(np.dot(self.com[:2], u[:2]))
      r = (W * d) / max(1.5 * Mo, 1e-9); s = 0.5 * W / max(1.5 * F, 1e-9)
      if worst is None or min(r, s) < worst[0]: worst = (min(r, s), k * 45, F, Mo, W * d)
    m, deg, F, Mo, R = worst
    return self.add('wind', m >= 1.0, 'a %.0f m/s gale from %d deg pushes %.0f N, turning %.0f N m against %.0f N m of weight (x1.5)%s'
                    % (V, deg, F, Mo, R, '' if m >= 1.0 else ': it blows over or slides'))

  # ---------------------------------------------------------------- 4. working physics: nets
  def windings(self):
    """A coil that carries current (a magnet, an induction coil, a tuned coil, an earphone) only works if each turn is
    kept off the next: bare wire wound turn against turn, or layer on layer, is one short lump of copper. Its wire must
    be covered (thread, varnish) with stuff that does not conduct, and the covered wire must fit its pitch.
    Hanks of spare wire (no cell, no magnet) are not windings. Job 48 audit (12 Dec): every relay, sounder, induction
    and earphone coil in the hand designs was bare copper at pitch = wire width with 3-40 layers, and all passed."""
    W = set()
    for n in self.D.get('nets', []):
      if n['kind'] == 'electric' and n.get('cells'): W |= {p for p in n.get('path', []) if p in self.parts and self.parts[p].kind == 'coil'}
      if n.get('drives'): W.add(n['drives'].get('coil'))
      if n['kind'] == 'radio':
        W |= {n.get('primary'), n.get('secondary'), (n.get('tank') or {}).get('coil'), (n.get('phone') or {}).get('coil')}
    W |= {e.get('coil') for e in ((self.D.get('logic') or {}).get('elements') or [])}
    ok = True
    for pid in sorted(w for w in W if w in self.parts and self.parts[w].kind == 'coil'):
      d = self.parts[pid].d; rw = d['r_wire']; L = d.get('layers', 1); cov = self.parts[pid].spec.get('covered')
      if not self.mat[pid]['conducts']: continue
      if not cov:
        g = d['pitch'] - 2 * rw
        if L > 1 or g < 0.5 * rw:
          ok &= self.add('winding', False, '%s: bare %s wire wound %s: every turn touches the next and the current takes the short way '
                         '(cover the wire with thread or varnish)' % (pid, self.mat[pid]['name'], '%d layers deep' % L if L > 1 else 'with %.2f mm between turns' % (g * 1000)))
        continue
      cm = M.get(cov['material']); t = cov.get('t_m', 0.0003)
      if cm['conducts']:
        ok &= self.add('winding', False, '%s: covered with %s, which conducts' % (pid, cm['name'])); continue
      if d['pitch'] < 2 * (rw + t) * 0.98:
        ok &= self.add('winding', False, '%s: %.2f mm covered wire wound at %.2f mm pitch: the turns would have to sit inside each other'
                       % (pid, 2 * (rw + t) * 1000, d['pitch'] * 1000)); continue
      ok &= self.add('winding', True, '%s: %d turns of %.2f mm %s, %s-covered %.2f mm, %.2f mm pitch'
                     % (pid, S.coil_turns(d), 2 * rw * 1000, self.mat[pid]['name'], cm['name'], t * 1000, d['pitch'] * 1000))
    return ok

  def _linked(self, a, b, conducting=False):
    if (a, b) in self.touch and not (conducting and (self.parts[a].spec.get('covered') or self.parts[b].spec.get('covered'))): return True
    for j in self.D.get('joints', []):
      if {j.get('a'), j.get('b')} == {a, b} and (not conducting or j['kind'] in CONDUCTING_JOINTS): return True
    return False

  def _wired(self, src, dst):
    """A conductor path from part src to part dst through wires (rod_path) and terminals only."""
    seen, stack = {src}, [src]
    while stack:
      q = stack.pop()
      for r in self.parts:
        if r in seen or (self.mat[r]['sigma'] or 0) < 1e2 or not self._linked(q, r, True): continue
        if r == dst: return True
        if self.parts[r].kind == 'rod_path' or r.startswith('term'): seen.add(r); stack.append(r)
    return False

  def electric(self, net):
    nid = net.get('id', 'electric'); path = net['path']; ok = True
    miss = [p for p in path if p not in self.parts]
    if miss: return self.add('circuit', False, '%s: path names parts that are not built: %s' % (nid, miss))
    cells = net.get('cells', []); cell_parts = {c[k] for c in cells for k in ('anode', 'cathode', 'electrolyte')}
    if not cells and not net.get('source'):   # a conductor on its own (a drawn wire, a plate): it must conduct, nothing more
      for p in path:
        if (self.mat[p]['sigma'] or 0) < 1e2: ok &= self.add('circuit', False, '%s: %s (%s) does not conduct' % (nid, p, self.mat[p]['name']))
      Rw = sum(self.parts[p].spec.get('length_m', S.length_and_area(self.parts[p].kind, self.parts[p].d)[0]) / ((self.mat[p]['sigma'] or 1e-30) * S.length_and_area(self.parts[p].kind, self.parts[p].d)[1]) for p in path)
      self.computed[nid + '.R_ohm'] = Rw
      return self.add('circuit', ok, '%s: conductor only (no cell in it yet), %.3f ohm end to end' % (nid, Rw))
    for x, y in zip(path, path[1:] + ([path[0]] if net.get('closed', True) else [])):
      if net.get('return') == 'earth' and self.parts[x].spec.get('line') and self.parts[y].spec.get('earth'):
        continue   # the line runs off to the far station; the ground carries the current back to this earth plate
      if not self._linked(x, y, True): ok &= self.add('circuit', False, '%s: open circuit between %s and %s (not touching, no conducting joint)' % (nid, x, y))
    R = 0.0; Rint = 0.0; emf = 0.0
    for p in path:
      m = self.mat[p]; P = self.parts[p]; L, A = S.length_and_area(P.kind, P.d)
      if P.spec.get('length_m', L) < L - 1e-6:   # a length may say the wire runs on off the build (a line), never that it is shorter than built
        ok &= self.add('circuit', False, '%s: %s says %.3f m of wire but %.3f m is built' % (nid, p, P.spec['length_m'], L))
      L = max(L, P.spec.get('length_m', L))
      if p in cell_parts: continue
      if (m['sigma'] or 0) < 1e2:
        ok &= self.add('circuit', False, '%s: %s (%s) does not conduct' % (nid, p, m['name'])); continue
      mult = 2 if P.spec.get('line') and net.get('return') == 'wire' else 1
      R += mult * L / (m['sigma'] * A)
    for c in cells:
      an, ca, el = self.mat[c['anode']], self.mat[c['cathode']], self.mat[c['electrolyte']]
      if an['potential_V'] is None or ca['potential_V'] is None:
        ok &= self.add('cell', False, '%s: electrode stuff has no electrode potential (%s, %s)' % (nid, an['name'], ca['name'])); continue
      if (el['sigma'] or 0) < 0.1: ok &= self.add('cell', False, '%s: %s is not an electrolyte' % (nid, el['name'])); continue
      if not (self._linked(c['anode'], c['electrolyte']) and self._linked(c['cathode'], c['electrolyte'])):
        ok &= self.add('cell', False, '%s: electrodes not both in the electrolyte' % nid); continue
      e = ca['potential_V'] - an['potential_V']; emf += e
      PA, PC = self.parts[c['anode']], self.parts[c['cathode']]
      gap_m = max(0.002, float(np.linalg.norm(PA.at - PC.at)) - 0.5 * (np.min(PA.hi - PA.lo) + np.min(PC.hi - PC.lo)))
      ext = np.sort(PA.hi - PA.lo); area = ext[1] * ext[2] * 0.5      # wetted face: about half the electrode's big face
      Rint += gap_m / (el['sigma'] * area)
      self.add('cell', e > 0, '%s: %s|%s|%s cell %.2f V (engine electrode potentials), %.2f ohm inside' % (nid, an['name'], el['name'], ca['name'], e, gap_m / (el['sigma'] * area)))
    if net.get('return') == 'earth':
      eo = net.get('earth_ohm', 25.0)
      if eo < MIN_EARTH_OHM: ok &= self.add('circuit', False, '%s: earth return %.1f ohm is below what one plate in the ground gives (>= %.0f ohm)' % (nid, eo, MIN_EARTH_OHM))
      R += max(eo, MIN_EARTH_OHM)
      ep = [p for p in path if self.parts[p].spec.get('earth')]
      if not ep or not any(self.parts[p].lo[2] <= TOL + 1e-6 and (self.mat[p]['sigma'] or 0) > 1e2 for p in ep):
        ok &= self.add('circuit', False, '%s: an earth return needs a conducting plate set in the ground' % nid)
    Rload = sum(self.parts[p].spec.get('ohm', 0) for p in path)
    I = 0.0
    if emf:   # solved by the engines' own circuit solver (circuits.Circuit, modified nodal analysis)
      ck = EC.Circuit().source('cells', 'p', 'gnd', emf, max(Rint, 1e-9)).resistor('wires', 'p', 'q', max(R, 1e-9)).resistor('load', 'q', 'gnd', max(Rload, 1e-9))
      I = float(ck.solve()['I']['wires'])
    self.computed.update({nid + '.emf_V': emf, nid + '.R_ohm': R + Rint + Rload, nid + '.current_A': I})
    dr = net.get('drives')
    if dr:   # an electromagnet pulling its armature across the air gap: F = mu0 (N I)^2 A / (2 g^2) (gap-dominated circuit)
      C, K, Aa = self.parts[dr['coil']], self.parts[dr['core']], self.parts[dr['armature']]
      g0, err, _ = S.gap(K, Aa); gap_m = max(1e-4, g0 + err); N = S.coil_turns(C.d); area = math.pi * K.d.get('r', 0.005) ** 2
      iron_len = float(np.max(K.hi - K.lo) + np.max(Aa.hi - Aa.lo))   # core + armature: the iron part of the loop
      F = EC.electromagnet(N, I, iron_len, gap_m, area)['pull_N']; lever = dr.get('lever', 1.0)
      if not LEVER_RANGE[0] <= lever <= LEVER_RANGE[1]:
        ok &= self.add('magnet', False, '%s: armature lever %.3g is outside what a relay can have (%.2f-%.0f)' % (nid, lever, *LEVER_RANGE)); lever = min(max(lever, LEVER_RANGE[0]), LEVER_RANGE[1])
      need = self.part_kg[dr['armature']] * M.G_VEYRA * lever
      self.computed[nid + '.pull_N'] = F
      if self.mat[dr['core']]['name'] not in ('iron', 'steel', 'lodestone'): ok &= self.add('magnet', False, '%s: core %s is not iron' % (nid, self.mat[dr['core']]['name']))
      ok &= self.add('magnet', F >= need, '%s: %d turns x %.3f A pull %.2f N across %.1f mm; the armature needs %.2f N' % (nid, N, I, F, gap_m * 1000, need))
      need_A = (iron_len / 2000.0 + gap_m) / N * math.sqrt(2 * need * 4e-7 * math.pi / area) / (4e-7 * math.pi)
      net = dict(net, detect_A=max(net.get('detect_A') or 0.0, need_A))   # a declared threshold may be stricter, never looser
    if net.get('detect_A'):       # how far the line could run before the far end stops hearing it
      line = [p for p in path if self.parts[p].spec.get('line')]
      if line:
        P = self.parts[line[0]]; m = self.mat[line[0]]; _, A = S.length_and_area(P.kind, P.d)
        per_m = (2 if net.get('return') == 'wire' else 1) / (m['sigma'] * A)
        Lcur = P.spec.get('length_m', S.length_and_area(P.kind, P.d)[0])
        rest = R + Rint + Rload - per_m * Lcur
        reach_m = max(0.0, (emf / net['detect_A'] - rest) / per_m)
        self.computed[nid + '.reach_km'] = reach_m / 1000
        ok &= self.add('signal', I >= net['detect_A'], '%s: %.3f A at the far end, receiver needs %.3f A; line could reach %.1f km' % (nid, I, net['detect_A'], reach_m / 1000))
    self.add('circuit', ok, '%s: %.2f V, %.2f ohm, %.4f A' % (nid, emf, R + Rint + Rload, I))
    return ok

  def light(self, net):
    nid = net.get('id', 'light'); path = net['path']; ok = True
    lenses = [p for p in path if self.parts.get(p) and self.parts[p].kind == 'lens']
    pos = None   # object distance chain along the path (thin lenses, Gaussian form)
    src = self.parts.get(path[0]); obj_inf = net.get('source_at_infinity', False)
    prev = src.at if src is not None else None; img = None
    if src is not None and src.kind != 'lens' and not obj_inf and self.mat[path[0]]['fuel_MJ'] and self.mat[path[0]]['kind'] in ('animal', 'plant', 'fuel'):
      # a flame lamp: wax, fat or oil burns steadily only up a wick of fibre set in it, and the light comes from the flame
      # over the wick's tip (its bright zone ~8 mm up for a candle-sized flame), not from the middle of the lump
      # (job 48 audit, 12 Dec: the light relay's lamp was a bare ball of beeswax and passed)
      wicks = [w for w in self.parts if w != path[0] and self.mat[w]['kind'] == 'fibre' and self.parts[w].kind == 'rod_path'
               and self._linked(w, path[0])]
      if not wicks:
        return self.add('optics', False, '%s: %s is a lump of %s with no wick: it gives no steady flame' % (nid, path[0], self.mat[path[0]]['name']))
      Wk = self.parts[wicks[0]]; prev = np.array([(Wk.lo[0] + Wk.hi[0]) / 2, (Wk.lo[1] + Wk.hi[1]) / 2, Wk.hi[2] + FLAME_UP])
      self.add('optics', True, '%s: flame on the %s wick %s, light from %s m' % (nid, self.mat[wicks[0]]['name'], wicks[0], np.round(prev, 4).tolist()))
    for p in lenses:
      P = self.parts[p]; m = self.mat[p]; d = P.d
      if not m['n']: ok &= self.add('optics', False, '%s: %s (%s) is not clear stuff with a known refractive index' % (nid, p, m['name'])); continue
      c1 = 1 / d['R1'] if d.get('R1') else 0.0; c2 = 1 / d['R2'] if d.get('R2') else 0.0
      f = 1 / ((m['n'] - 1) * (c1 + c2)) if (c1 + c2) else float('inf')     # lensmaker, thin (Hecht 2017)
      self.computed['%s.focal_m' % p] = f
      if img is None:
        u = float(np.linalg.norm(P.at - prev)) if not obj_inf else float('inf')
        if u < 1e-6: u = float('inf')                                      # no source part before it: light from far away
      else: u = float(np.linalg.norm(P.at - prev)) - img                  # the last image is the new object
      v = 1 / (1 / f - (0 if math.isinf(u) else 1 / u)) if not math.isinf(f) else float('inf')
      img = v; prev = P.at
    tgt = net.get('image_on')
    if tgt and img is not None:
      T = self.parts[tgt]; dist = float(np.linalg.norm(T.at - prev))
      self.computed[nid + '.image_m'] = img
      ok &= self.add('optics', abs(img - dist) <= max(0.005, 0.08 * dist), '%s: image forms %.0f mm behind the last lens, %s sits at %.0f mm' % (nid, img * 1000, tgt, dist * 1000))
    return self.add('optics', ok, '%s: %d lens(es)' % (nid, len(lenses)))

  def mechanical(self, net):
    nid = net.get('id', 'gears'); path = net['path']; ok = True; ratio = 1.0
    for x, y in zip(path, path[1:]):
      A, B = self.parts[x], self.parts[y]
      if A.kind != 'gear' or B.kind != 'gear':
        ok &= self._linked(x, y) or self.add('gears', False, '%s: %s and %s not coupled' % (nid, x, y)); continue
      za, zb = A.R[:, 2], B.R[:, 2]
      if abs(abs(za @ zb) - 1) < 1e-3:   # parallel axes: spur mesh
        cd = np.linalg.norm(np.cross(B.at - A.at, za)); want = A.d['r'] + B.d['r']
        ma, mb = 2 * A.d['r'] / A.d['teeth'], 2 * B.d['r'] / B.d['teeth']
        # centre distance within a quarter tooth size (more and the teeth skip or jam: backlash ~0.04-0.1 module)
        good = abs(cd - want) <= 0.25 * max(ma, mb) and abs(ma - mb) <= 0.05 * max(ma, mb)
        ok &= self.add('gears', good, '%s: %s-%s centres %.1f mm (pitch circles want %.1f), tooth size %.2f / %.2f mm' % (nid, x, y, cd * 1000, want * 1000, ma * 1000, mb * 1000))
        ratio *= B.d['teeth'] / A.d['teeth']
      else:
        same = abs(za @ (B.at - A.at)) < 1e-3 and np.linalg.norm(B.at - A.at) < 1e-3
        ok &= self.add('gears', same or self._linked(x, y), '%s: %s-%s on one shaft' % (nid, x, y))
      for gid in (x, y):
        if self.parts[gid].kind == 'gear' and not any(mv.get('part') == gid and mv.get('kind') == 'rotate' for mv in self.D.get('moves', [])):
          ok &= self.add('gears', False, '%s: gear %s cannot turn (no rotate move: it needs an axle)' % (nid, gid))
    self.computed[nid + '.ratio'] = ratio
    return ok

  def logic(self):
    L = self.D.get('logic')
    if not L: return True
    ok = True; inputs = L['inputs']; els = L['elements']
    for e in els:
      if e['gate'] not in INFO.GATES: ok &= self.add('logic', False, 'element %s: gate %s unknown' % (e['id'], e['gate']))
      if e.get('part') not in self.parts: ok &= self.add('logic', False, 'element %s has no physical part (%s)' % (e['id'], e.get('part')))
      elif not any(mv.get('part') == e['part'] for mv in self.D.get('moves', [])) and not self.parts[e['part']].spec.get('switch'):
        ok &= self.add('logic', False, 'element %s: part %s cannot switch (no move, not a switch)' % (e['id'], e['part']))
    # every logic connection is a real conductor: source's switched contact (or an input terminal) to the element's coil,
    # through wires and terminals only (never through another relay)
    ids = {e['id']: e for e in els}; terms = L.get('terminals', {}); wired = self._wired
    for e in els:
      if 'coil' not in e: ok &= self.add('wiring', False, 'element %s: no coil named (its inputs cannot be wired)' % e['id']); continue
      for i in e['inputs']:
        src = ids[i].get('contact') if i in ids else terms.get(i, 'term_' + i)
        if src not in self.parts or e['coil'] not in self.parts or not wired(src, e['coil']):
          ok &= self.add('wiring', False, 'element %s: input %s is not wired to its coil (%s -> %s)' % (e['id'], i, src, e['coil']))
    if L.get('sequence'):   # memory: the elements feed back; step the inputs and let the switches settle each time
      env = {e['id']: int(L.get('init', {}).get(e['id'], 0)) for e in els}
      for k, step in enumerate(L['sequence']):
        env.update(step['in'])
        for _ in range(20):   # one relay moves at a time (no two armatures pull in at the same instant)
          changed = False
          for e in els:
            v = INFO.gate(e['gate'], *[env[i] for i in e['inputs']])
            if v != env[e['id']]: env[e['id']] = v; changed = True
          if not changed: break
        else:
          return self.add('logic', False, 'step %d: the switches never settle (it oscillates)' % k)
        for o, v in step['out'].items():
          ok &= self.add('logic', env[o] == v, 'step %d %s: holds %d, claims %d' % (k, o, env[o], v))
      self.computed['logic.steps'] = len(L['sequence'])
      return ok
    rows = []
    for bits in itertools.product((0, 1), repeat=len(inputs)):
      env = dict(zip(inputs, bits)); pending = list(els); guard = 0
      while pending and guard < 1000:
        e = pending.pop(0); guard += 1
        if all(i in env for i in e['inputs']): env[e['id']] = INFO.gate(e['gate'], *[env[i] for i in e['inputs']])
        else: pending.append(e)
      if pending: return self.add('logic', False, 'logic has a loop or a missing input')
      rows.append({o: env[o] for o in L['outputs']})
    want = L.get('truth')
    if want:
      for o, col in want.items():
        got = [r[o] for r in rows]
        ok &= self.add('logic', got == col, 'output %s: computes %s, claims %s' % (o, ''.join(map(str, got)), ''.join(map(str, col))))
    else: ok &= self.add('logic', False, 'logic claims no truth table')
    self.computed['logic.rows'] = len(rows)
    return ok

  def _site(self, net, own_top=None):
    """Heights a signal design states about where it stands: the ground under it (stands_on_m) and the far end's eye
    (observer_h_m) or mast (far_mast_m). Ground height comes from the place: a flat place gives 0, a hill place at most
    300 m of local relief (hill country; not yet read from the world map). A watcher is a person (2 m at most); a far
    mast is a twin of this one (no taller than what is built here)."""
    nid = net.get('id', net['kind']); ok = True
    site = self.D.get('site') or {}; pl = next((q for q in M._OI.get('places', []) if q['id'] == site.get('place')), None)
    hmax = 0.0 if pl is None or pl.get('flat') else 300.0
    if net.get('stands_on_m', 0.0) > hmax:
      ok &= self.add('site', False, '%s: stands %.0f m up, but %s gives at most %.0f m of ground (flat place, no place, or over hill relief)'
                     % (nid, net['stands_on_m'], site.get('place') or 'no site', hmax))
    if net.get('observer_h_m', 1.6) > 2.0: ok &= self.add('site', False, '%s: the watcher\'s eye at %.1f m is no person standing' % (nid, net['observer_h_m']))
    if own_top is not None and net.get('far_mast_m', own_top) > own_top + 1e-6:
      ok &= self.add('site', False, '%s: the far mast %.1f m is taller than this station builds (%.1f m)' % (nid, net['far_mast_m'], own_top))
    return ok

  def sight(self, net):
    """Fire, smoke or light signals seen across the planet's curve: horizon reach sqrt(2 R h) for both ends."""
    nid = net.get('id', 'sight'); src = net['path'][0]; P = self.parts[src]; h = float(P.hi[2]) + net.get('stands_on_m', 0.0)
    m = self.mat[src]; self._site(net)
    if not ((m['fuel_MJ'] and not m['metal']) or P.spec.get('role') in ('fuel', 'flame', 'lamp')):
      return self.add('signal', False, '%s: %s (%s) neither burns nor shines: a fire or light signal needs fuel or a lamp' % (nid, src, m['name']))
    ho = net.get('observer_h_m', 1.6); R = M.R_VEYRA
    reach = math.sqrt(2 * R * h) + math.sqrt(2 * R * ho)
    self.computed[nid + '.reach_km'] = reach / 1000
    return self.add('signal', True, '%s: seen from %.1f km (top %.1f m on Veyra, R %.0f km)' % (nid, reach / 1000, h, R / 1000))

  def flash(self, net):
    """Sunlight thrown by a polished mirror (a heliograph): the beam spreads as wide as the sun looks (0.53 deg, Veyra has
    Earth's sun), so its intensity is E_sun x area x reflectance / beam solid angle; it is seen while its light at the
    eye beats a point the eye can find in daylight (Venus at her brightest, 1.75e-4 lux), dimmed by clean air
    (0.0116 /km), and while both ends are above each other's horizon on Veyra's curve."""
    nid = net.get('id', 'flash'); mid = net['mirror']; P = self.parts[mid]; m = self.mat[mid]; self._site(net)
    if not m['metal'] or not m['f0_rgb'] or P.spec.get('finish') != 'polished':
      return self.add('flash', False, '%s: %s is not a polished metal: it throws no beam' % (nid, m['name']))
    rho = sum(m['f0_rgb']) / 3
    if P.kind in ('box',): ext = np.sort([P.d['x'], P.d['y'], P.d['z']]); A = float(ext[1] * ext[2]); r = math.sqrt(A / math.pi)
    else: r = P.d.get('r', 0.0); A = math.pi * r * r
    if A <= 0: return self.add('flash', False, '%s: mirror %s (%s) has no flat face to throw the sun' % (nid, mid, P.kind))
    E_sun = 1.0e5; half = math.radians(0.53) / 2; omega = math.pi * half ** 2
    I = E_sun * A * rho / omega; beta = 0.0116e-3; thr = 1.75e-4
    d = math.sqrt(I / thr)
    for _ in range(40): d = math.sqrt(I * math.exp(-beta * d) / thr)   # fixed point with the air's dimming
    h = float(P.mid[2]) + net.get('stands_on_m', 0.0); ho = net.get('observer_h_m', 1.6); R = M.R_VEYRA
    hor = math.sqrt(2 * R * h) + math.sqrt(2 * R * ho)
    if not any(mv['part'] == mid for mv in self.D.get('moves', [])):
      return self.add('flash', False, '%s: the mirror cannot be turned to follow the sun and aim' % nid)
    reach = min(d, hor); self.computed[nid + '.reach_km'] = reach / 1000
    return self.add('flash', True, '%s: %.0f cm %s mirror (reflects %.0f%%), beam %.2g cd, light alone reaches %.0f km, horizon %.1f km: seen at %.1f km'
                    % (nid, 200 * r, m['name'], 100 * rho, I, d / 1000, hor / 1000, reach / 1000))

  def radio(self, net):
    """A spark radio station (one end of a radio link), every number from its parts:
    - the dipole (two metal arms meeting at a spark gap) rings at f = 0.95 c / (2 L) (half wave, thin-wire end effect);
    - the gap breaks down at Paschen's law for air at the engine's sea-level pressure (A 15, B 365 /cm/Torr, gamma 0.01);
    - an induction coil charges the dipole: the primary current (from the station's own cell circuit, engine MNA solve)
      stores W = L1 I^2 / 2 in the iron-cored primary (Wheeler solenoid x the rod core's effective permeability from its
      demagnetising factor); at the break a share k^2 = 0.5 of it (setting: loosely coupled open-core coil) charges the
      dipole's capacitance C = pi eps0 L / (ln(L/a) - 1); the spark fires only if that voltage reaches the gap's;
    - each spark rings out 1/2 C V^2, radiated in the share R_rad / (R_rad + R_gap + R_wire) (73 ohm half-wave dipole,
      spark arc 10 ohm setting, arms' skin-effect resistance computed); sparks per second = the hammer spring's own
      frequency (iron cantilever 3EI/l^3 with its hammer);
    - received power at distance d (Friis, dipole gain 1.64 both ends) must beat what a pyrite-whisker detector and
      earphone can be heard on: 1 nW (setting: 20x the 50 pW best modern crystal sets hear); and both masts must see over
      Veyra's curve for a radio ray (4/3 of R, standard refraction).
    - The receiving side: a coil and plate condenser tuned to the dipole within 5% (Wheeler + parallel plates, engine
      resonance), across the dipole feed, with a rectifying crystal contact and an earphone in series."""
    nid = net.get('id', 'radio'); ok = True; c = 299792458.0; eps0 = 8.8541878128e-12; mu0 = 4e-7 * math.pi
    need = [net['arms'][0], net['arms'][1], net['gap'][0], net['gap'][1], net['primary'], net['secondary'], net['core'], net['hammer_spring'],
            net['tank']['coil'], net['tank']['plates'][0], net['tank']['plates'][1], net['detector']['crystal'], net['detector']['whisker'],
            net['phone']['coil'], net['phone']['diaphragm']]
    miss = [p for p in need if p not in self.parts]
    if miss: return self.add('radio', False, '%s: names parts that are not built: %s' % (nid, miss))
    for p in need:
      if p in (net['core'], net['hammer_spring'], net['phone']['diaphragm'], net['detector']['crystal']): continue
      if not self.mat[p]['metal']: ok &= self.add('radio', False, '%s: %s (%s) is not a metal conductor' % (nid, p, self.mat[p]['name']))
    # 1. the dipole
    arm_ids = list(net['arms']) + list(net['gap'])
    lo = np.min([self.parts[p].lo for p in arm_ids], 0); hi = np.max([self.parts[p].hi for p in arm_ids], 0); Ld = float(np.max(hi - lo))
    a_r = self.parts[net['arms'][0]].d.get('r', 0.003)
    for p, q in ((net['arms'][0], net['gap'][0]), (net['arms'][1], net['gap'][1])):
      if not self._linked(p, q, True): ok &= self.add('radio', False, '%s: arm %s is not joined to its gap ball %s' % (nid, p, q))
    f = 0.95 * c / (2 * Ld); lam = c / f
    # 2. the gap
    ga, gb = self.parts[net['gap'][0]], self.parts[net['gap'][1]]
    if ga.kind == gb.kind == 'sphere': g = float(np.linalg.norm(ga.at - gb.at)) - ga.d['r'] - gb.d['r']   # exact for two balls
    else: g, err, _ = S.gap(ga, gb)
    if g <= 0: return self.add('radio', False, '%s: the gap balls touch: no spark gap' % nid)
    pd = 101325.0 * g; Vb = 273.8 * pd / (math.log(11.25 * pd) - math.log(math.log(1 + 1 / 0.01)))
    # 3. the induction coil
    I = self.computed.get(net['supply'] + '.current_A')
    if I is None: return self.add('radio', False, '%s: supply circuit %s not solved (list it before the radio net)' % (nid, net['supply']))
    if self.mat[net['core']]['name'] not in ('iron', 'steel', 'lodestone'): ok &= self.add('radio', False, '%s: coil core is not iron' % nid)
    K = self.parts[net['core']]; rc = K.d.get('r', 0.01); lc = float(np.max(K.hi - K.lo)); m_ = lc / (2 * rc)
    Nd = (math.log(2 * m_) - 1) / m_ ** 2; mu_eff = 1 / (1 / 2000.0 + Nd)
    Pd = self.parts[net['primary']].d; N1 = S.coil_turns(Pd); l1 = Pd['pitch'] * Pd['turns']
    L1 = mu0 * mu_eff * N1 ** 2 * math.pi * rc ** 2 / l1
    N2 = S.coil_turns(self.parts[net['secondary']].d)
    W = 0.5 * L1 * I * I; Cd = math.pi * eps0 * Ld / (math.log(Ld / a_r) - 1); V2 = math.sqrt(2 * 0.5 * W / Cd)
    if N2 < 10 * N1: ok &= self.add('radio', False, '%s: secondary %d turns on a %d-turn primary does not step up' % (nid, N2, N1))
    for b in net['gap']:
      if not self._wired(net['secondary'], b): ok &= self.add('wiring', False, '%s: secondary not wired to gap ball %s' % (nid, b))
    sup = next((n for n in self.D.get('nets', []) if n.get('id') == net['supply']), {})
    for p in (net['primary'], net['hammer_spring']):
      if p not in sup.get('path', []): ok &= self.add('radio', False, '%s: %s is not in the supply circuit' % (nid, p))
    if not any(mv.get('part') == net['hammer_spring'] for mv in self.D.get('moves', [])):
      ok &= self.add('radio', False, '%s: the hammer spring cannot move (no break, no spark)' % nid)
    fire = V2 >= Vb
    sd = self.parts[net['secondary']].d; nl = sd.get('layers', 1); cv = self.parts[net['secondary']].spec.get('covered')
    if nl > 1 and cv:   # wound back and forth: a layer's far end meets the next layer's start (reported for the designer)
      self.add('winding', True, '%s: secondary layers meet at up to %.0f V across %.2f mm of %s (%.1f kV/mm)'
               % (nid, 2 * V2 / nl, 2 * cv.get('t_m', 0.0003) * 1000, cv['material'], 2 * V2 / nl / (2 * cv.get('t_m', 0.0003) * 1000) / 1000))
    ok &= self.add('radio', fire, '%s: %.3f A in a %d-turn primary (mu_eff %.0f, %.2f mH) stores %.2f mJ; the %.1f pF dipole charges to %.1f kV, the %.1f mm gap needs %.1f kV'
                   % (nid, I, N1, mu_eff, L1 * 1e3, W * 1e3, Cd * 1e12, V2 / 1e3, g * 1e3, Vb / 1e3))
    # 4. the hammer's rate
    H = self.parts[net['hammer_spring']]; ext = np.sort(H.hi - H.lo); t_, b_, l_ = ext
    k_s = 3 * (self.mat[net['hammer_spring']]['E'] or 2e11) * b_ * t_ ** 3 / 12 / l_ ** 3
    m_tip = 0.24 * self.part_kg[net['hammer_spring']] + sum(self.part_kg[p] for p in net.get('hammer', []))
    rate = math.sqrt(k_s / m_tip) / (2 * math.pi)
    # 5. power out
    sig = self.mat[net['arms'][0]]['sigma']; delta = math.sqrt(2 / (2 * math.pi * f * mu0 * sig))
    Rw = 0.5 * Ld / (sig * 2 * math.pi * a_r * delta)
    eta = 73.1 / (73.1 + 10.0 + Rw); E = 0.5 * Cd * Vb * Vb; Prad = E * eta * rate if fire else 0.0
    # 6. the tuned receiver
    T = self.parts[net['tank']['coil']].d; Lt = mu0 * T['turns'] ** 2 * math.pi * T['r_coil'] ** 2 / (T['pitch'] * T['turns'] + 0.9 * T['r_coil'])
    pa, pb = (self.parts[x] for x in net['tank']['plates'])
    sep = np.maximum(pa.lo - pb.hi, pb.lo - pa.hi); k = int(np.argmax(sep)); gp = float(sep[k])   # face to face (flat plates side by side)
    ov = np.minimum(pa.hi, pb.hi) - np.maximum(pa.lo, pb.lo); Ao = float(np.prod([max(0.0, ov[i]) for i in range(3) if i != k]))
    # only the faces that overlap make the condenser (job 47 planted fault: a plate slid 20 mm off kept its full area)
    Ct = eps0 * Ao / max(gp, 1e-5); frx = EC.resonance_Hz(Lt, Ct)
    tuned = abs(frx - f) <= 0.05 * f
    ok &= self.add('radio', tuned, '%s: receiver %.2f uH with %.1f pF (%.2f mm plates) tunes to %.1f MHz; the dipole rings at %.1f MHz' % (nid, Lt * 1e6, Ct * 1e12, gp * 1e3, frx / 1e6, f / 1e6))
    tk = net['tank']['coil']
    for p in list(net['tank']['plates']) + list(net['gap']):
      if not self._wired(tk, p):
        ok &= self.add('wiring', False, '%s: receiver coil not wired to %s' % (nid, p))
    cr, wh = net['detector']['crystal'], net['detector']['whisker']
    if not self.mat[cr]['rectifies']: ok &= self.add('radio', False, '%s: %s does not rectify: the earphone hears nothing' % (nid, self.mat[cr]['name']))
    if not self._linked(cr, wh, True): ok &= self.add('radio', False, '%s: the whisker does not touch the crystal' % nid)
    if not any(mv.get('part') == wh for mv in self.D.get('moves', [])): ok &= self.add('radio', False, '%s: the whisker cannot be moved to find a live spot' % nid)
    ph = net['phone']['coil']
    if self.mat[net['phone']['diaphragm']]['name'] not in ('iron', 'steel'): ok &= self.add('radio', False, '%s: earphone diaphragm is not iron' % nid)
    # the diaphragm is held by a standing magnet and the coil's current only adds to or takes from that pull: without one
    # it moves at twice the frequency and barely (job 47 planted fault: a granite core passed)
    mg = net['phone'].get('magnet')
    if mg not in self.parts: ok &= self.add('radio', False, '%s: the earphone names no magnet (phone.magnet)' % nid)
    elif self.mat[mg]['name'] not in MAGNETS: ok &= self.add('radio', False, '%s: earphone magnet %s is %s, which holds no magnetism' % (nid, mg, self.mat[mg]['name']))
    elif not self._linked(mg, ph): ok &= self.add('radio', False, '%s: earphone magnet %s is not in its coil %s' % (nid, mg, ph))
    for s_, d_ in net['detector'].get('wires', []) + net['phone'].get('wires', []):
      if not self._wired(s_, d_): ok &= self.add('wiring', False, '%s: %s not wired to %s' % (nid, s_, d_))
    # 7. reach
    G = 1.64; Pth = 1e-9
    dfree = lam / (4 * math.pi) * G * math.sqrt(Prad / Pth) if Prad > 0 else 0.0
    h = float(hi[2]) + net.get('stands_on_m', 0.0); ho = net.get('far_mast_m', h); Re = 4 / 3 * M.R_VEYRA
    self._site(net, own_top=h)
    hor = math.sqrt(2 * Re * h) + math.sqrt(2 * Re * ho); reach = min(dfree, hor)
    self.computed.update({nid + '.f_MHz': f / 1e6, nid + '.gap_kV': Vb / 1e3, nid + '.sparks_per_s': rate,
                          nid + '.power_mW': Prad * 1e3, nid + '.reach_km': reach / 1000})
    ok &= self.add('radio', ok and reach > 0, '%s: %.1f m dipole at %.1f MHz, %.2f mJ a spark x %.0f/s (hammer spring) x %.0f%% radiated = %.1f mW; heard %.1f km by itself, horizon %.1f km: link %.1f km'
                   % (nid, Ld, f / 1e6, E * 1e3, rate, 100 * eta, Prad * 1e3, dfree / 1000, hor / 1000, reach / 1000))
    return ok

  def messenger(self, net):
    """A loft that homing birds fly back to with a message. The bird is the people's tamed bird (nature pipeline), given
    by its mass, wingspan and fat share; the loft is built. Flight from Pennycuick's model (Modelling the Flying Bird,
    2008: induced power with k 1.2 over the wing disc, body drag S_b = 0.00813 m^0.666 at C_Db 0.1, profile power
    1.2 x the absolute minimum power, muscle efficiency 0.23, plus basal 3.79 m^0.723 W): it cruises at the speed that
    carries it furthest per joule, and its fat (39 MJ/kg) runs out after reach_km. It flies by day: one day's flight
    is 12 h. Checked against life: a 0.4 kg bird of 0.65 m span cruises ~80 km/h and goes ~1000 km (racing pigeons:
    70-90 km/h, races up to about 1000 km).
    The bird must be a flying shape (span within 0.6-1.6 x 1.17 m^0.39, Rayner 1988), lean at home (fat <= 0.15),
    and fit through the loft's entrance (gap >= 1.3 x its body width), which lands it on a ledge."""
    nid = net.get('id', 'messenger'); b = net.get('bird') or {}; ok = True
    m, B, fat = float(b.get('mass_kg', 0)), float(b.get('span_m', 0)), float(b.get('fat_frac', 0.1))
    if not (0.02 <= m <= 15): return self.add('messenger', False, '%s: a bird of %.3g kg does not fly with a message' % (nid, m))
    Bn = 1.17 * m ** 0.39
    if not 0.6 * Bn <= B <= 1.6 * Bn: ok &= self.add('messenger', False, '%s: a %.2f kg bird with a %.2f m span is no flying shape (about %.2f m)' % (nid, m, B, Bn))
    if not 0 < fat <= 0.15: ok &= self.add('messenger', False, '%s: a loft bird carries %.0f%% fat; a lean home bird has at most 15%%' % (nid, fat * 100))
    lo, hi = (self.parts.get(x) for x in net.get('entrance', [None, None]))
    body = 2 * (3 * m / (4 * math.pi * 1000)) ** (1 / 3)
    if lo is None or hi is None: ok &= self.add('messenger', False, '%s: names no entrance (the two boards the birds come in between)' % nid)
    else:
      gap = float(hi.lo[2] - lo.hi[2])
      ok &= self.add('messenger', gap >= 1.3 * body, '%s: entrance %.0f mm high for a %.0f mm wide bird' % (nid, gap * 1000, body * 1000))
      ledge = net.get('ledge')
      if ledge not in self.parts or not self._linked(ledge, lo.id) or abs(self.parts[ledge].hi[2] - lo.hi[2]) > 0.03:
        ok &= self.add('messenger', False, '%s: no landing ledge at the entrance' % nid)
    if net.get('trap') and not any(mv.get('part') == net['trap'] for mv in self.D.get('moves', [])):
      ok &= self.add('messenger', False, '%s: the trap %s cannot swing in, so a bird that lands cannot get in' % (nid, net['trap']))
    g = M.G_VEYRA; rho = RHO_AIR; k = 1.2; Sb = 0.00813 * m ** 0.666; Cdb = 0.1; Ad = math.pi * B * B / 4
    Pam = 1.05 * k ** 0.75 * (m * g) ** 1.5 * (Sb * Cdb) ** 0.25 / (rho ** 0.5 * B ** 1.5); base = 3.79 * m ** 0.723
    def chem(V): return (k * (m * g) ** 2 / (2 * rho * V * Ad) + 0.5 * rho * V ** 3 * Sb * Cdb + 1.2 * Pam) / 0.23 + base
    Vs = [1.0 + 0.1 * i for i in range(600)]; V = max(Vs, key=lambda v: v / chem(v)); P = chem(V)
    rng = fat * m * 39e6 / P * V; day = V * 12 * 3600
    self.computed.update({nid + '.speed_kmh': V * 3.6, nid + '.reach_km': min(rng, day) / 1000})
    return ok & self.add('messenger', True, '%s: a %.2f kg bird, %.2f m span, cruises %.0f km/h on %.0f W; %.0f%% fat lasts %.0f km, a day of flight %.0f km'
                         % (nid, m, B, V * 3.6, P, fat * 100, rng / 1000, day / 1000))

  def span(self, net):
    """A line strung from this mast to the next one (a sky-cable): parabolic sag H = w S^2 / (8 f) on Veyra's g, the
    line's own strength (x2), each guy's cord strength (x2, the engine's cord formula) against its share of the pull,
    and the mast against Euler buckling (pinned ends, x2) under the guys' downward pull plus its own weight."""
    nid = net.get('id', 'span'); ok = True; g = M.G_VEYRA
    wires = [w for w in net['wires'] if w in self.parts]; mast = net['mast']; S_ = net['span_m']; f = net['sag_m']
    if not wires or mast not in self.parts: return self.add('span', False, '%s: names parts that are not built' % nid)
    H = 0.0
    for w in wires:
      P = self.parts[w]; m = self.mat[w]; _, A = S.length_and_area(P.kind, P.d)
      wl = m['density'] * A * g; h = wl * S_ ** 2 / (8 * f); T = math.hypot(h, wl * S_ / 2); H += h
      seen, stack = {w}, [w]
      while stack:   # held through whatever it is tied to (an insulator on a crossarm on the mast)
        q = stack.pop()
        for r_ in self.parts:
          if r_ not in seen and self._linked(q, r_): seen.add(r_); stack.append(r_)
      if mast not in seen:
        ok &= self.add('span', False, '%s: line %s is not held by the mast' % (nid, w))
      ok &= self.add('span', (m['strength'] or 0) * A >= 2 * T,
                     '%s: %s line %.1f mm, %.0f m span, %.2f m sag: %.0f N pull, holds %.0f N' % (nid, m['name'], 2000 * math.sqrt(A / math.pi), S_, f, T, (m['strength'] or 0) * A))
    self.computed[nid + '.tension_N'] = H
    M0 = self.parts[mast]; top = M0.hi[2]; axis = np.array([1.0, 0, 0]) * (1 if net.get('toward', '+x') == '+x' else -1)
    share = 0.0; guys = []
    for gid in net.get('guys', []):
      P = self.parts[gid]; pts = np.asarray(P.d['points'], float) @ P.R.T + P.at
      hi_end, lo_end = (pts[0], pts[-1]) if pts[0][2] > pts[-1][2] else (pts[-1], pts[0])
      u = (lo_end - hi_end) / np.linalg.norm(lo_end - hi_end); back = -float(u @ axis)
      if back <= 0: ok &= self.add('span', False, '%s: guy %s does not pull against the line' % (nid, gid)); continue
      guys.append((gid, u, back)); share += back
    if not guys: return self.add('span', False, '%s: a mast at the end of a line needs guys pulling back' % nid)
    down = 0.0
    for gid, u, back in guys:
      T = H / share; P = self.parts[gid]; m = self.mat[gid]
      eff = cord_eff(P, gid, self.add)
      cap = (m['strength'] or 0) * (eff if m['kind'] in ('fibre', 'plant', 'animal') else 1.0) * (0.5 if m['kind'] in ('fibre', 'plant', 'animal') else 1.0) * math.pi * P.d['r'] ** 2
      down += T * -u[2]
      ok &= self.add('span', cap >= 2 * T, '%s: guy %s (%s) takes %.0f N, holds %.0f N' % (nid, gid, m['name'], T, cap))
      foot = [q for q in self.ground if q != mast and self._linked(gid, q)]
      if not foot:   # tied through hardware (an iron eye pinned into the stone): the hardware's fastener must take the pull
        for x in self.parts:
          if x in (gid, mast) or x in self.ground or not self._linked(gid, x): continue
          for jt in self.D.get('joints', []):
            q = jt['b'] if jt['a'] == x else jt['a'] if jt['b'] == x else None
            if q in self.ground and q != mast and jt['kind'] in FASTENED and jt['kind'] != 'lash':
              f = jt.get('fastener') or {}; fm = M.get(f.get('material', '')) if f.get('material') else None
              cap_f = (fm['shear'] or 0) * math.pi * (f.get('d_m', 0) / 2) ** 2 * f.get('count', 1) if fm else 0.0
              ok &= self.add('span', cap_f >= 2 * T, '%s: guy %s tied to %s, %s %s into %s holds %.0f N against %.0f N (x2)' % (nid, gid, x, f.get('material'), jt['kind'], q, cap_f, 2 * T))
              foot = [q]; break
          if foot: break
      if not foot: ok &= self.add('span', False, '%s: guy %s is not tied to anything on the ground' % (nid, gid)); continue
      pull = T * math.hypot(u[0], u[1]); hold = 0.5 * self.part_kg[foot[0]] * g   # stone on soil, mu 0.5
      ok &= self.add('span', hold >= 2 * pull, '%s: anchor %s (%.0f kg) holds %.0f N of sideways pull against %.0f N' % (nid, foot[0], self.part_kg[foot[0]], hold, pull))
    m = self.mat[mast]; L = top - M0.lo[2]; r = M0.d.get('r', 0.05); I = math.pi * r ** 4 / 4
    Pcr = math.pi ** 2 * (m['E'] or 0) * I / L ** 2; load = down + self.part_kg[mast] * g
    self.computed[nid + '.mast_load_N'] = load
    ok &= self.add('span', Pcr >= 2 * load, '%s: mast %s %.1f m pressed with %.0f N, buckles at %.0f N' % (nid, m['name'], L, load, Pcr))
    return ok

  def sound(self, net):
    """A struck skin over an open body: sound power from the strike (setting: a 0.3 kg beater at 4 m/s, 2% of its
    energy radiated over 0.2 s, Rossing 2000 for drums), spread over the ground as a half sphere with air absorption
    ~1 dB/km at low drum pitches (ISO 9613-1, 20 C, 70% RH), heard to 35 dB over a quiet 30 dB open land."""
    nid = net.get('id', 'sound'); path = [p for p in net['path'] if p in self.parts]
    heads = [p for p in path if self.mat[p]['name'] in ('hide', 'leather', 'bark') or self.parts[p].spec.get('role') in ('head', 'film')]
    bodies = [p for p in path if self.parts[p].kind in ('tube', 'ring')]
    if not heads and len(bodies) == 1 and self.parts[bodies[0]].kind == 'tube':   # a blown pipe: edge tone on its open end
      Lw = 95.0; r = 10.0                                   # setting: ~3 mW from a blown pipe (Fletcher & Rossing 1998: 1-30 mW)
      for _ in range(300):
        r *= 1.03 if Lw - 8 - 20 * math.log10(r) - 0.004 * r > 35 else 0.995   # higher pitch: ~4 dB/km
      self.computed[nid + '.reach_km'] = r / 1000
      return self.add('sound', True, '%s: blown open pipe %s, ~95 dB sound power, heard %.1f km' % (nid, bodies[0], r / 1000))
    if not heads or not bodies:
      return self.add('sound', False, '%s: nothing to strike (needs a skin or film stretched over an open body; has %s)' % (nid, ', '.join(path)))
    h, b = heads[0], bodies[0]
    if not self._linked(h, b): return self.add('sound', False, '%s: the skin %s is not on the body %s' % (nid, h, b))
    if not any({j['a'], j['b']} == {h, b} and j['kind'] in ('lash', 'peg', 'glue') for j in self.D.get('joints', [])):
      return self.add('sound', False, '%s: the skin is not held taut (no lashing, pegs or glue to the rim)' % nid)
    # the skin is struck where it spans the body's open mouth: it lies on the top rim and covers the bore, off the
    # ground (day-90 audit, 12 Dec: two World Clock drums were laid out with the skin flat on the ground UNDER the body)
    H, B = self.parts[h], self.parts[b]
    if B.kind == 'tube':
      ax = float(np.linalg.norm(H.mid[:2] - B.mid[:2])); spans = min(H.hi[:2] - H.lo[:2]) / 2 >= B.d['r_in'] + ax
      on_rim = abs(H.lo[2] - B.hi[2]) <= 2 * TOL and H.lo[2] > TOL + 1e-6
      if not (on_rim and spans):
        return self.add('sound', False, '%s: the skin %s is not stretched over the open mouth of %s (skin from %.0f mm up, rim at %.0f mm)'
                        % (nid, h, b, H.lo[2] * 1000, B.hi[2] * 1000))
    E = 0.5 * 0.3 * 4.0 ** 2; W = 0.02 * E / 0.2; Lw = 10 * math.log10(W / 1e-12)
    r = 10.0
    for _ in range(200):
      Lp = Lw - 8 - 20 * math.log10(r) - 0.001 * r
      r *= 1.05 if Lp > 35 else 0.99
    self.computed[nid + '.reach_km'] = r / 1000
    return self.add('sound', True, '%s: %s skin over %s: about %.0f dB sound power, heard %.1f km over quiet land' % (nid, self.mat[h]['name'], self.mat[b]['name'], Lw, r / 1000))

  def crystal(self, net):
    """A logic board of crystal contacts (diode-resistor logic): the truth table is SOLVED, not declared. Every input key
    sets its line to the plus or minus bus; wound resistors pull gate nodes up; fine metal points on crystals pass
    current one way (Shockley diode + reverse leakage, the stuff's own contact data); the output node drives a relay coil.
    For every input row the engines' circuit solver (circuits.Circuit, Newton on the diodes) gives the coil current, and
    the coil's pull on its armature must lift it (claims 1) or stay under half of that (claims 0, so it surely drops).
    Each node is the conductors that really touch or are joined, and no two nodes may touch (a short)."""
    nid = net.get('id', 'crystal'); ok = True; nodes = net['nodes']
    for n, ps in nodes.items():
      for p in ps:
        if p not in self.parts: return self.add('crystal', False, '%s: node %s names %s, which is not built' % (nid, n, p))
    # element bodies: the parts the current passes THROUGH (not node conductors)
    cells = net.get('cells', []); cellp = {c[k] for c in cells for k in ('anode', 'cathode', 'electrolyte')}
    body = set(cellp) | {r['part'] for r in net.get('resistors', [])} | {d['crystal'] for d in net.get('diodes', [])}
    body |= {k['lever'] for k in net.get('keys', [])} | {net['output']['coil']}
    body |= {w for w, P in self.parts.items() if P.kind == 'rod_path' and any(self._linked(w, c, True) for c in cellp) and all(
      (c in cellp) for c in self.parts if c != w and self._linked(w, c, True))}   # links between cells
    cond = [p for p in self.parts if p not in body and (self.mat[p]['sigma'] or 0) >= 1e2]
    comp = {}
    for p in cond:
      if p in comp: continue
      comp[p] = p; st = [p]
      while st:
        q = st.pop()
        for r in cond:
          if r not in comp and self._linked(q, r, True): comp[r] = p; st.append(r)
    owner = {}
    for n, ps in nodes.items():
      cs = {comp.get(p, p) for p in ps}
      if len(cs) > 1: ok &= self.add('crystal', False, '%s: node %s is not one conductor (%s fall apart)' % (nid, n, ', '.join(ps)))
      for c in cs:
        if c in owner and owner[c] != n: ok &= self.add('crystal', False, '%s: nodes %s and %s touch (a short)' % (nid, owner[c], n))
        owner[c] = n
    def on(part, n): return any(self._linked(part, q, True) for q in nodes[n])
    def ohm(p):
      L, A = S.length_and_area(self.parts[p].kind, self.parts[p].d); return L / ((self.mat[p]['sigma'] or 1e-30) * A)
    # supply: cells in series between the minus and plus buses
    emf = 0.0; rint = 0.0
    for k, c in enumerate(cells):
      an, ca, el = self.mat[c['anode']], self.mat[c['cathode']], self.mat[c['electrolyte']]
      if an['potential_V'] is None or ca['potential_V'] is None or (el['sigma'] or 0) < 0.1 or not (
         self._linked(c['anode'], c['electrolyte']) and self._linked(c['cathode'], c['electrolyte'])):
        ok &= self.add('cell', False, '%s: cell %d is not two electrode stuffs standing in one electrolyte' % (nid, k)); continue
      emf += ca['potential_V'] - an['potential_V']
      PA, PC = self.parts[c['anode']], self.parts[c['cathode']]
      gap = max(0.002, float(np.linalg.norm(PA.at - PC.at)) - 0.5 * (np.min(PA.hi - PA.lo) + np.min(PC.hi - PC.lo)))
      ext = np.sort(PA.hi - PA.lo); rint += gap / (el['sigma'] * ext[1] * ext[2] * 0.5)
      if k + 1 < len(cells) and not self._wired(c['cathode'], cells[k + 1]['anode']):
        ok &= self.add('cell', False, '%s: cell %d is not wired to cell %d' % (nid, k, k + 1))
    if cells:
      if not on(cells[0]['anode'], net['minus']): ok &= self.add('crystal', False, '%s: first cell\'s %s is not on the minus bus' % (nid, cells[0]['anode']))
      if not on(cells[-1]['cathode'], net['plus']): ok &= self.add('crystal', False, '%s: last cell\'s %s is not on the plus bus' % (nid, cells[-1]['cathode']))
    ck = [('src', net['plus'], net['minus'], emf, rint)]
    for r in net.get('resistors', []):
      p = r['part']
      if self.mat[p]['name'] in ('copper', 'silver', 'gold'): ok &= self.add('crystal', False, '%s: resistor %s is wound of %s, which barely resists' % (nid, p, self.mat[p]['name']))
      for n in (r['a'], r['b']):
        if not on(p, n): ok &= self.add('crystal', False, '%s: resistor %s does not reach node %s' % (nid, p, n))
      ck.append(('R', p, r['a'], r['b'], ohm(p)))
    for d in net.get('diodes', []):
      cr = d['crystal']; m = self.mat[cr]; dd = m.get('diode')
      if not m['rectifies'] or not dd: ok &= self.add('crystal', False, '%s: %s (%s) passes current both ways: no one-way contact' % (nid, cr, m['name'])); continue
      if not self._linked(cr, d['whisker']): ok &= self.add('crystal', False, '%s: the point %s does not touch %s' % (nid, d['whisker'], cr))
      if (self.parts[d['whisker']].d.get('r') or 1) > 0.0005: ok &= self.add('crystal', False, '%s: %s is no fine point (wire over 1 mm thick)' % (nid, d['whisker']))
      if d['whisker'] not in nodes[d['anode']]: ok &= self.add('crystal', False, '%s: the point %s is not part of node %s' % (nid, d['whisker'], d['anode']))
      if not on(cr, d['cathode']): ok &= self.add('crystal', False, '%s: crystal %s is not set in node %s' % (nid, cr, d['cathode']))
      ck.append(('D', cr, d['anode'], d['cathode'], dd))
    for k in net.get('keys', []):
      lv = k['lever']; up, dn = k['up'], k['down']
      if not any(mv.get('part') == lv for mv in self.D.get('moves', [])): ok &= self.add('crystal', False, '%s: key %s cannot move' % (nid, lv))
      if not on(lv, k['node']): ok &= self.add('crystal', False, '%s: key %s is not on its line %s' % (nid, lv, k['node']))
      # the key's swing: its tip lands on a stud of the plus bus one way and of the minus bus the other
      piv = np.asarray(k['pivot'], float); L = self.parts[lv]
      he = np.asarray(S.half_extent_local(L.kind, L.d), float)
      cw = (np.array(list(itertools.product((-1, 1), repeat=3)), float) * he) @ L.R.T + L.at
      dd_ = np.linalg.norm(cw[:, :2] - piv[:2], axis=1); far = cw[np.argsort(dd_)[-4:]]
      tip_r = float(np.linalg.norm(far[:, :2].mean(0) - piv[:2]))   # the middle of the lever's far end
      ang = []
      for st, n in ((k['stud_up'], up), (k['stud_down'], dn)):
        if st not in nodes[n]: ok &= self.add('crystal', False, '%s: stud %s is not on node %s' % (nid, st, n)); continue
        Q = self.parts[st]; c = (Q.lo + Q.hi) / 2; dist = float(np.linalg.norm(c[:2] - piv[:2])); rs = float((Q.hi - Q.lo)[0]) / 2
        if abs(dist - tip_r) > rs + 0.003 or not (Q.hi[2] >= L.lo[2] - 0.0015 and Q.lo[2] <= L.hi[2]):
          ok &= self.add('crystal', False, '%s: key %s swings %.0f mm out, stud %s stands %.0f mm off: the key cannot land on it' % (nid, lv, tip_r * 1000, st, dist * 1000))
        ang.append(math.degrees(math.atan2(c[1] - piv[1], c[0] - piv[0])))
      mv = next((m_ for m_ in self.D.get('moves', []) if m_.get('part') == lv), None)
      if len(ang) == 2 and mv:
        sw = abs((ang[0] - ang[1] + 180) % 360 - 180); rg = mv.get('range', [0, 0])
        if sw > abs(rg[1] - rg[0]) + 1: ok &= self.add('crystal', False, '%s: key %s swings %.0f deg, its studs are %.0f deg apart' % (nid, lv, abs(rg[1] - rg[0]), sw))
    # output relay
    o = net['output']; C, K, Aa = self.parts[o['coil']], self.parts[o['core']], self.parts[o['armature']]
    for n in (o['node'], o['to']):
      if not on(o['coil'], n): ok &= self.add('crystal', False, '%s: relay coil does not reach node %s' % (nid, n))
    ck.append(('R', o['coil'], o['node'], o['to'], ohm(o['coil'])))
    g0, err, _ = S.gap(K, Aa); gap = max(1e-4, g0 + err); N = S.coil_turns(C.d); area = math.pi * K.d.get('r', 0.005) ** 2
    iron = float(np.max(K.hi - K.lo) + np.max(Aa.hi - Aa.lo)); lever = min(max(o.get('lever', 1.0), LEVER_RANGE[0]), LEVER_RANGE[1])
    need = self.part_kg[o['armature']] * M.G_VEYRA * lever
    rows = []; imax = {}
    inputs = [k['input'] for k in net.get('keys', [])]
    for bits in itertools.product((0, 1), repeat=len(inputs)):
      c = EC.Circuit(); sw = dict(zip(inputs, bits))
      for e in ck:
        if e[0] == 'src': c.source('src', e[1], e[2], e[3], max(e[4], 1e-9))
        elif e[0] == 'R': c.resistor(e[1], e[2], e[3], max(e[4], 1e-9))
        else:
          dd = e[4]; c.diode(e[1], e[2], e[3], dd['Is_A'], dd['n']); c.resistor(e[1] + ':leak', e[2], e[3], dd['leak_ohm'])
      for k in net.get('keys', []):
        on1 = sw[k['input']]; c.switch(k['lever'] + ':up', k['node'], k['up'], on1); c.switch(k['lever'] + ':dn', k['node'], k['down'], not on1)
      # the circuit solver takes 'gnd' as 0 V: name the minus bus so
      ren = lambda x: 'gnd' if x == net['minus'] else x
      c.parts = [(p[0], p[1], ren(p[2]), ren(p[3])) + tuple(p[4:]) for p in c.parts]
      r = c.solve(); I = abs(float(r['I'][o['coil']]))
      for d in net.get('diodes', []):
        if d['crystal'] in r['I']: imax[d['crystal']] = max(imax.get(d['crystal'], 0.0), abs(float(r['I'][d['crystal']])))
      F = EC.electromagnet(N, I, iron, gap, area)['pull_N']
      rows.append((bits, I, F, 1 if F >= need else 0 if F <= 0.5 * need else None))
    for cr, i in imax.items():
      mx = self.mat[cr]['diode']['max_A']
      if i > mx: ok &= self.add('crystal', False, '%s: %.1f mA through the point on %s burns it (holds %.0f mA)' % (nid, i * 1000, cr, mx * 1000))
    got = [r_[3] for r_ in rows]; want = net.get('truth')
    self.computed.update({nid + '.emf_V': emf, nid + '.rows': len(rows), nid + '.on_mA': max((r_[1] for r_ in rows if r_[3] == 1), default=0.0) * 1000,
                          nid + '.off_mA': max((r_[1] for r_ in rows if r_[3] != 1), default=0.0) * 1000})
    if any(g is None for g in got):
      bad = [r_ for r_ in rows if r_[3] is None]
      ok &= self.add('crystal', False, '%s: rows %s leave the relay half pulled (%.2f of %.2f N): no clear 0 or 1' % (nid, ', '.join(''.join(map(str, b[0])) for b in bad), bad[0][2], need))
    if not want: ok &= self.add('crystal', False, '%s: claims no truth table' % nid)
    else: ok &= self.add('crystal', got == want, '%s: solved %s, claims %s (relay on at %.2f mA, %d turns, %.1f V from %d cells)' % (
      nid, ''.join('?' if g is None else str(g) for g in got), ''.join(map(str, want)), min((r_[1] for r_ in rows if r_[3] == 1), default=0) * 1000, N, emf, len(cells)))
    return ok

  def ground_net(self, net):
    """Signalling through the ground itself (no wire between stations): cells and a buzzing armature drive a chopped
    current out along a lead to a far plate and back through the earth into the near plate. The current pair of
    length s is a dipole in a half-space of soil conductivity sigma; a twin station at r, its own plates the same
    distance apart, sees V = I s d / (pi sigma r^3) (collinear dipole-dipole, r >> s) and hears it in an earphone
    across its plates: P = V^2 R_ph / (R_src + R_ph)^2, x0.5 for the buzz's on-off, against the same 1 nW an earphone
    is heard on in the radio check. Plate resistance to earth: a plate of equal-area radius b on the soil, 1/(4 sigma b).
    Soil sigma: site.soil_S_m (default 0.01 S/m, moist loam; 5e-4 dry sand .. 0.5 salt marsh)."""
    nid = net.get('id', 'ground'); ok = True; path = net['path']
    sig = float((self.D.get('site') or {}).get('soil_S_m', 0.01))
    if not 5e-4 <= sig <= 0.5: return self.add('ground', False, '%s: soil conductivity %.3g S/m is outside real soils (5e-4 .. 0.5)' % (nid, sig))
    cells = net['cells']; cellp = {c[k] for c in cells for k in ('anode', 'cathode', 'electrolyte')}
    for x, y in zip(path, path[1:] + [path[0]]):
      if self.parts[x].spec.get('line') and self.parts[y].spec.get('earth'): continue   # out to the far plate, back through the soil
      if not self._linked(x, y, True): ok &= self.add('circuit', False, '%s: open circuit between %s and %s' % (nid, x, y))
    emf = 0.0; rint = 0.0
    for c in cells:
      an, ca, el = self.mat[c['anode']], self.mat[c['cathode']], self.mat[c['electrolyte']]
      if an['potential_V'] is None or ca['potential_V'] is None or (el['sigma'] or 0) < 0.1:
        ok &= self.add('cell', False, '%s: a cell is not two electrode stuffs in an electrolyte' % nid); continue
      emf += ca['potential_V'] - an['potential_V']
      PA, PC = self.parts[c['anode']], self.parts[c['cathode']]
      gap = max(0.002, float(np.linalg.norm(PA.at - PC.at)) - 0.5 * (np.min(PA.hi - PA.lo) + np.min(PC.hi - PC.lo)))
      ext = np.sort(PA.hi - PA.lo); rint += gap / (el['sigma'] * ext[1] * ext[2] * 0.5)
    Rw = 0.0; s = 0.0
    for p in path:
      if p in cellp: continue
      P = self.parts[p]; L, A = S.length_and_area(P.kind, P.d); L = max(L, P.spec.get('length_m', L))
      if (self.mat[p]['sigma'] or 0) < 1e2: ok &= self.add('circuit', False, '%s: %s does not conduct' % (nid, p)); continue
      Rw += L / (self.mat[p]['sigma'] * A)
      if P.spec.get('line'): s += P.spec.get('length_m', L)
    ep = [p for p in path if self.parts[p].spec.get('earth')]
    if not ep or not s: return self.add('ground', False, '%s: needs an earth plate on the soil and a lead out to a far plate' % nid)
    E = self.parts[ep[0]]
    if E.lo[2] > TOL + 1e-6: ok &= self.add('ground', False, '%s: earth plate %s is not on the soil' % (nid, ep[0]))
    ext = np.sort(E.hi - E.lo); b = math.sqrt(ext[1] * ext[2] / math.pi); Rg = 1 / (4 * sig * b)
    I = emf / max(rint + Rw + 2 * Rg, 1e-9)
    bz = net['buzzer']
    if not any(mv.get('part') == bz for mv in self.D.get('moves', [])): ok &= self.add('ground', False, '%s: buzzer %s cannot move: a steady current is not heard' % (nid, bz))
    ph = net['phone']; pc = ph['coil']; mg = ph.get('magnet')
    if not mg or mg not in self.parts or self.mat[mg]['name'] not in MAGNETS or not self._linked(mg, pc):
      ok &= self.add('ground', False, '%s: the earphone has no standing magnet by its coil' % nid)
    if not self._linked(ph['diaphragm'], ph.get('case', pc)) and not self._linked(ph['diaphragm'], mg or pc):
      ok &= self.add('ground', False, '%s: the earphone diaphragm is not held' % nid)
    for w in ph.get('wires', []):
      if not self._wired(w[0], w[1]) and not self._linked(w[0], w[1], True): ok &= self.add('ground', False, '%s: earphone not wired %s -> %s' % (nid, w[0], w[1]))
    L_, A_ = S.length_and_area(self.parts[pc].kind, self.parts[pc].d); Rph = L_ / (self.mat[pc]['sigma'] * A_)
    Rsrc = 2 * Rg + Rw; Pmin = 1e-9
    V = math.sqrt(Pmin * (Rsrc + Rph) ** 2 / Rph / 0.5)
    r = (I * s * s / (math.pi * sig * V)) ** (1 / 3)
    self.computed.update({nid + '.current_A': I, nid + '.reach_km': r / 1000, nid + '.plate_ohm': Rg})
    ok &= self.add('ground', r >= 1.5 * s, '%s: %.1f V drives %.0f mA out %.0f m of lead and back through %.3g S/m soil (plates %.0f ohm each); a twin station hears it to %.2f km%s' % (
      nid, emf, I * 1000, s, sig, Rg, r / 1000, '' if r >= 1.5 * s else ' (not past 1.5x its own plates: not a signal)'))
    return ok

  def knock(self, net):
    """Signalling through bare rock by knocking (no wire, no line of sight). A swung beam drops a log head end-on onto a
    stone anvil seated on the bedrock; a listener at a twin station hears the knock through a bowl pressed rim-down on
    the rock. Real physics only:
      - the head's speed comes from the moving parts' fall when the beam is let go from its lift (energy, point masses);
      - the log meets the stone end-on: a stress pulse of force rho c A v that lasts one round trip 2 L / c along the
        log (Saint-Venant rod impact, the anvil taken as much stiffer than the log); that stress must not crush either;
      - the anvil sits on the rock as a disc on an elastic half-space (Lysmer's analog: spring 4 G a / (1 - nu),
        dashpot 3.4 a^2 sqrt(G rho) / (1 - nu)); the energy the dashpot takes is what leaves as waves, and the anvil's
        velocity spectrum gives the frequency carried;
      - 67 % of it travels as a surface (Rayleigh) wave (Miller & Pursey 1955), spread over a ring of radius r one
        wavelength deep and one wavelength long, losing pi f r / (Q v_R) to the rock's own damping (Q: site.rock_Q);
      - the bowl turns the rock's surface velocity into sound, p = rho_air c_air omega A, heard when 10 dB over the
        ISO 226 threshold of hearing at that frequency (10 dB: a margin for a real listener outdoors, a setting).
    Pass: the twin station hears it at >= 100 m (a knock heard nearer than that would carry through the air anyway)."""
    nid = net.get('id', 'knock'); ok = True; g = 9.81
    site = self.D.get('site') or {}; rk = M.get(site.get('rock', 'granite'))
    if not rk['known'] or not rk['E'] or not rk['density'] or not rk.get('poisson'):
      return self.add('knock', False, '%s: the site has no bedrock with known stiffness (site.rock)' % nid)
    Q = float(site.get('rock_Q', 40))
    if not 10 <= Q <= 300: return self.add('knock', False, '%s: rock Q %.0f is outside real near-surface rock (10 .. 300)' % (nid, Q))
    hd, an = net['head'], net['anvil']; H, A_ = self.parts[hd], self.parts[an]
    if H.kind != 'cylinder' or H.spec.get('rot'): ok &= self.add('knock', False, '%s: the head %s must be an upright log meeting the anvil end-on' % (nid, hd))
    if (hd, an) not in self.touch: ok &= self.add('knock', False, '%s: the head %s does not rest on the anvil %s' % (nid, hd, an))
    if A_.lo[2] > TOL + 1e-6: ok &= self.add('knock', False, '%s: the anvil %s is not seated on the rock' % (nid, an))
    mv = next((m for m in self.D.get('moves', []) if m.get('part') == net['arm'] and m.get('kind') == 'rotate'), None)
    if not mv or 'about' not in mv: return self.add('knock', False, '%s: the beam %s has no pivot it swings on' % (nid, net['arm']))
    jn = {frozenset((j['a'], j['b'])) for j in self.D.get('joints', [])}   # fixed means joined, not just touching
    for p in net['moving']:
      if p != net['arm'] and frozenset((p, net['arm'])) not in jn: ok &= self.add('knock', False, '%s: %s is not fixed to the beam' % (nid, p))
    if not self._linked(net['arm'], net['pivot']): ok &= self.add('knock', False, '%s: the beam does not ride on its pivot %s' % (nid, net['pivot']))
    ax = np.asarray(mv['axis'], float); ax /= np.linalg.norm(ax); o = np.asarray(mv['about'], float)
    th = math.radians(float(net['lift_deg']))
    if th > math.radians(max(abs(x) for x in mv['range'])) + 1e-9: ok &= self.add('knock', False, '%s: lifted %.0f deg past the beam\'s swing' % (nid, net['lift_deg']))
    sgn = 1.0 if max(mv['range'], key=abs) > 0 else -1.0
    def rot(p, a):
      v = p - o; return o + v * math.cos(a) + np.cross(ax, v) * math.sin(a) + ax * np.dot(ax, v) * (1 - math.cos(a))
    Ep = 0.0; I = 0.0
    for p in net['moving']:
      m = self.part_kg[p]; c = self.parts[p].centroid; c1 = rot(c, sgn * th)
      Ep += m * g * (c1[2] - c[2]); v = c - o; I += m * float(np.dot(v, v) - np.dot(ax, v) ** 2)
      ex = self.parts[p].hi - self.parts[p].lo; I += m / 12 * float(np.dot(ex * ex, 1 - ax * ax))   # its own turning inertia (box of its bounds)
    if Ep <= 0: return self.add('knock', False, '%s: lifting the beam %.0f deg does not raise the head' % (nid, net['lift_deg']))
    w = math.sqrt(2 * Ep / I); vh = H.centroid - o; Rh = math.sqrt(max(float(np.dot(vh, vh) - np.dot(ax, vh) ** 2), 1e-9)); v = w * Rh
    # hauling: the heaviest pull is at the start of the lift; the rope pulls down at pull_at on the far side of the pivot
    tq = 0.0
    for p in net['moving']:
      d = self.parts[p].centroid - o; tq += self.part_kg[p] * g * float(np.dot(np.cross(d, np.array([0, 0, -1.0])), ax))
    pa = np.asarray(net['pull_at'], float); lev = abs(float(np.dot(np.cross(pa - o, np.array([0, 0, -1.0])), ax)))
    Ar = self.parts[net['arm']]
    if np.any(pa < Ar.lo - TOL) or np.any(pa > Ar.hi + TOL): ok &= self.add('knock', False, '%s: the hauling rope is not on the beam' % nid)
    pull = abs(tq) / max(lev, 1e-6); can = 250.0 * int(net.get('haulers', 1))
    ok &= self.add('knock', pull <= can, '%s: lifting takes a %.0f N pull at the rope (%d hauler(s) x 250 N sustained)' % (nid, pull, int(net.get('haulers', 1))))
    # the blow: end-on rod impact
    hm = self.mat[hd]; L = H.d['h']; Ah = math.pi * H.d['r'] ** 2; c = math.sqrt(hm['E'] / hm['density']); T = 2 * L / c
    F0 = hm['density'] * c * Ah * v; sig = F0 / Ah
    for p in (hd, an):
      st = self.mat[p]['strength'] or 0
      ok &= self.add('knock', sig <= st, '%s: the blow presses %.1f MPa on %s (%s holds %.0f MPa)' % (nid, sig / 1e6, p, self.mat[p]['name'], st / 1e6))
    # the anvil on the rock: Lysmer's analog, integrated through the pulse and its ring-down
    nu = rk['poisson']; rho = rk['density']; G = rk['E'] / (2 * (1 + nu))
    ext = A_.hi - A_.lo; a = math.sqrt(ext[0] * ext[1] / math.pi)
    K = 4 * G * a / (1 - nu); C = 3.4 * a * a * math.sqrt(G * rho) / (1 - nu); Ma = self.part_kg[an]
    dt = T / 400; n = int(40 * T / dt) + 20000; z = zd = Er = 0.0; zs = np.empty(n)
    for i in range(n):
      F = F0 if i * dt < T else 0.0
      zd += (F - K * z - C * zd) / Ma * dt; z += zd * dt; Er += C * zd * zd * dt; zs[i] = zd
    S2 = np.abs(np.fft.rfft(zs)) ** 2; fr = np.fft.rfftfreq(n, dt); f = float((fr * S2).sum() / S2.sum())
    vS = math.sqrt(G / rho); vR = vS * (0.862 + 1.14 * nu) / (1 + nu); W = 0.67 * Er; om = 2 * math.pi * f; lam = vR / f; al = math.pi * f / (Q * vR)
    pth = 2e-5 * 10 ** ((_iso226(f) + 10) / 20); Ath = pth / (RHO_AIR * 343.0 * om)
    def amp(r): return math.sqrt(2 * W / (rho * om * om * 2 * math.pi * r * lam * lam)) * math.exp(-al * r)
    lo_, hi_ = 1.0, 1e5
    if amp(lo_) < Ath: r = 0.0
    else:
      for _ in range(80):
        mid = math.sqrt(lo_ * hi_)
        if amp(mid) >= Ath: lo_ = mid
        else: hi_ = mid
      r = lo_
    bw = net.get('bowl')
    if not bw or self.parts[bw].lo[2] > TOL + 1e-6: ok &= self.add('knock', False, '%s: no listening bowl set rim-down on the rock' % nid)
    self.computed.update({nid + '.head_m_s': v, nid + '.wave_J': W, nid + '.freq_Hz': f, nid + '.reach_km': r / 1000})
    ok &= self.add('knock', r >= 100, '%s: a %.1f m/s blow (%.0f J lifted) sends %.2f J into the %s as waves at %.0f Hz; through rock of Q %.0f a twin station hears it to %.2f km%s' % (
      nid, v, Ep, W, rk['name'], f, Q, r / 1000, '' if r >= 100 else ' (not past 100 m: no farther than through the air)'))
    return ok

  def door(self, net):
    """A dimension door (one stated door rule, chosen by the owner 12 Dec). THE ONE INVENTED RULE, from
    dimensions.json 'door': a door opens over an aperture while the magnetic field energy density everywhere in it is at
    least U_door (J/m3). Everything else is real physics: the door is a coil wound round the aperture (the aperture is
    its bore); the weakest field is on the axis at its two faces, B = mu0 N I / (2 sqrt(L^2 + a^2)); the current comes
    from the supply through the coil's own resistance; the field takes 3 L/R to rise and must be held while the crossing
    thing passes; the copper heats by I^2 R over that time on its own heat capacity; the field presses the winding
    outward with B^2/2mu0 (hoop stress in the winding); each turn must hold the supply voltage across its cover."""
    import dimensions as DM
    nid = net.get('id', 'door'); ok = True; rule = DM.door_rule(); U = rule['U_J_m3']; MU0 = 4e-7 * math.pi
    c = net['coil']; C = self.parts[c]; m = self.mat[c]
    if (m['sigma'] or 0) < 1e6: return self.add('door', False, '%s: winding %s (%s) does not carry the current' % (nid, c, m['name']))
    if C.kind != 'coil': return self.add('door', False, '%s: %s is not a winding round the opening' % (nid, c))
    ri, ro = S.winding(C.d); N = S.coil_turns(C.d); Ld = C.d['pitch'] * C.d['turns']
    bore = net.get('former')
    a = ri - (0 if not bore else 0)   # the clear opening is the winding's inside; a former inside it narrows it
    if bore:
      F = self.parts[bore]; a = min(a, F.d.get('r_in', a))
    Lw, Aw = S.length_and_area(C.kind, C.d); R = Lw / (m['sigma'] * Aw)
    sup = net['supply']; V = float(sup['volts']); Rs = float(sup.get('ohm', 0.0))
    if sup.get('feeder'):
      fp = self.parts[sup['feeder']]; fl, fa = S.length_and_area(fp.kind, fp.d); Rs += 2 * fl / ((self.mat[sup['feeder']]['sigma'] or 1e-30) * fa)
      if not self._linked(sup['feeder'], c, True): ok &= self.add('door', False, '%s: feeder %s is not joined to the winding' % (nid, sup['feeder']))
    I = V / (R + Rs)
    B = MU0 * N * I / (2 * math.sqrt(Ld ** 2 + a ** 2)); Bneed = math.sqrt(2 * MU0 * U)
    ok &= self.add('door', B >= Bneed, '%s: %d turns x %.0f A give %.2f T at the door faces; the door rule needs %.2f T (%.2g J/m3)' % (nid, N, I, B, Bneed, U))
    Lind = MU0 * N ** 2 * math.pi * a ** 2 / (Ld + 0.9 * a)
    cr = net.get('crossing', {}); t_cross = (cr.get('length_m', 2.0) + Ld) / max(cr.get('speed_m_s', 1.0), 1e-3)
    t = 3 * Lind / (R + Rs) + t_cross
    mass = self.part_kg[c]; dT = I ** 2 * R * t / (mass * 385.0)
    cov = self.parts[c].spec.get('covered') or {}; Tmax = 150.0 if cov else 300.0
    ok &= self.add('door', dT <= Tmax, '%s: field rises in %.1f s and is held %.1f s for a %.1f m thing at %.1f m/s: winding heats %.0f K (cover stands %.0f K)' % (nid, 3 * Lind / (R + Rs), t_cross, cr.get('length_m', 2.0), cr.get('speed_m_s', 1.0), dT, Tmax))
    Pm = B ** 2 / (2 * MU0) * 4   # the winding sits in about twice the face field (inner surface of a short coil)
    tw = max(ro - ri, 1e-6); hoop = Pm * ri / tw; band = net.get('band')
    if band:
      Bd = self.parts[band]; tb = Bd.d['r_out'] - Bd.d['r_in']; hoop = Pm * ri / (tw + tb * (self.mat[band]['strength'] or 0) / max(m['strength'], 1))
    ok &= self.add('door', hoop <= 0.5 * m['strength'], '%s: field presses the winding out at %.1f MPa: hoop stress %.0f MPa, copper holds %.0f (x2)' % (nid, Pm / 1e6, hoop / 1e6, m['strength'] / 1e6))
    if cov:
      vt = V / max(N, 1); vb = cov.get('t_m', 0.0003) * 3e6   # dry fibre or paper insulation: about 3 kV per mm
      ok &= self.add('door', vt <= vb, '%s: %.1f V across each turn, its cover holds %.0f V' % (nid, vt, vb))
    # iron in the field: soft iron is pulled toward the winding with F = V M dB/dx (M = 3B/mu0 for a roundish
    # piece below saturation, at most iron's saturation 1.7e6 A/m), the field summed from the winding by Biot-Savart.
    # Every iron or steel part of the build must be held against it (a fastened joint whose shear holds 2F, or its own
    # weight if F is under half of it), and iron carried through must not be yanked (F <= half its weight).
    K = 8; rm = (ri + ro) / 2; th = np.linspace(0, 2 * math.pi, 65)[:-1]; Iseg = N * I / K
    loops = []
    for zk in np.linspace(-Ld / 2, Ld / 2, K):
      pts = np.stack([rm * np.cos(th), rm * np.sin(th), np.full_like(th, zk)], 1) @ C.R.T + C.at; loops.append(pts)
    def Bfield(p):
      b = np.zeros(3)
      for pts in loops:
        a_ = pts; b_ = np.roll(pts, -1, 0); dl = b_ - a_; mid = (a_ + b_) / 2; rv = p - mid; rr = np.linalg.norm(rv, axis=1)[:, None]
        b += MU0 * Iseg / (4 * math.pi) * np.sum(np.cross(dl, rv) / np.maximum(rr, 0.02) ** 3, 0)
      return b
    def pull_vec(p, vol):
      h = 0.01; Bm = float(np.linalg.norm(Bfield(p))); g = np.array([(np.linalg.norm(Bfield(p + h * e)) - np.linalg.norm(Bfield(p - h * e))) / (2 * h) for e in np.eye(3)])
      Mz = min(1.7e6, 3 * Bm / MU0); return vol * Mz * g, Bm   # soft iron moves up the field's strength
    def pull(p, vol):
      f_, b_ = pull_vec(p, vol); return float(np.linalg.norm(f_)), b_
    FERRO = ('iron', 'steel', 'magnetite', 'lodestone')
    worst = None
    for pid, Pp in self.parts.items():
      if self.mat[pid]['name'] not in FERRO or pid == c: continue
      vol = self.part_kg[pid] / max(self.mat[pid]['density'] or 7870, 1)
      # sample the part's own volume (a ring round the winding has its middle on the axis, where the field gradient is
      # nil, yet every piece of it is pulled: space thread, 12 Dec): net pull = vector sum; a ring or tube also takes
      # the radial pulls as hoop tension, sum |F| / 2 pi over its wall section
      g3 = [np.linspace(Pp.lo[i], Pp.hi[i], 5) for i in range(3)]
      qs = np.array([[x, y, z] for x in g3[0] for y in g3[1] for z in g3[2]]); qs = qs[Pp.sdf(qs) < 0]
      if Pp.kind in ('tube', 'ring'):   # a thin wall: sample round it (a bounding-box grid misses it)
        rr_ = (Pp.d['r_out'] + Pp.d['r_in']) / 2; t_ = np.linspace(0, 2 * math.pi, 25)[:-1]
        qs = np.array([[rr_ * math.cos(u), rr_ * math.sin(u), z] for u in t_ for z in (-Pp.d['h'] / 3, 0, Pp.d['h'] / 3)]) @ Pp.R.T + Pp.at
      if not len(qs): qs = np.asarray([Pp.mid], float)
      dv = vol / len(qs); Fv = np.zeros(3); Fsum = 0.0; Bm = 0.0
      for q in qs:
        f_, b_ = pull_vec(q, dv); Fv += f_; Fsum += float(np.linalg.norm(f_)); Bm = max(Bm, b_)
      F = float(np.linalg.norm(Fv))
      if Pp.kind in ('tube', 'ring'):
        wall = (Pp.d['r_out'] - Pp.d['r_in']) * Pp.d['h']; hs = Fsum / (2 * math.pi) / max(wall, 1e-9)
        ok &= self.add('door', hs <= 0.5 * (self.mat[pid]['strength'] or 0), '%s: the field pulls every piece of iron ring %s (%.0f kN all round): hoop stress %.1f MPa, it holds %.0f (x2)' % (nid, pid, Fsum / 1000, hs / 1e6, (self.mat[pid]['strength'] or 0) / 1e6))
      W = self.part_kg[pid] * M.G_VEYRA; held = 0.5 * W
      for j in self.D.get('joints', []):
        if pid in (j.get('a'), j.get('b')) and j['kind'] in ('bolt', 'pin', 'rivet', 'weld', 'thread', 'mortar'):
          f = j.get('fastener') or {}; d = f.get('d_m')
          sh = (math.pi * d ** 2 / 4 * (M.get(f['material'])['shear'] or 0)) if d and f.get('material') else (1e9 if j['kind'] in ('weld', 'mortar') else 0)
          held += sh / 2
      if worst is None or F / max(held, 1e-9) > worst[0]: worst = (F / max(held, 1e-9), pid, F, held, Bm)
      if F > held: ok &= self.add('door', False, '%s: the field (%.2f T there) pulls iron part %s with %.0f N; it is held for %.0f N' % (nid, Bm, pid, F, held))
    if worst: self.computed[nid + '.iron_pull_N'] = worst[2]
    # eddy currents (real induction). (a) A closed metal ring round the winding (a band) is a shorted turn: while the
    # field rises, EMF = pi r^2 dB/dt drives I = EMF / R_ring round it; it heats I^2 R over the rise on its own heat
    # capacity (c ~ 500 J/kgK for steels, 900 aluminium, 385 copper). (b) Metal carried through crosses the face
    # gradient at speed v: dB/dt = v |dB/dz|; a plate of thickness t heats sigma (dB/dt)^2 t^2 / 12 per m3 while in the
    # gradient (~ (L + 2a) / v), and that power is a drag F = P / v it must be pushed against.
    CP = {'copper': 385.0, 'aluminium': 900.0, 'aluminum': 900.0, 'bronze': 380.0, 'brass': 380.0}
    t_rise = 3 * Lind / (R + Rs); B0 = MU0 * N * I / math.sqrt(Ld ** 2 + 4 * a ** 2)   # centre field
    for pid, Pp in self.parts.items():
      mt = self.mat[pid]
      if pid == c or Pp.kind not in ('tube', 'ring') or (mt['sigma'] or 0) < 1e5: continue
      ax_ = Pp.R[:, 2] / np.linalg.norm(Pp.R[:, 2])
      if abs(float(ax_ @ (C.R[:, 2] / np.linalg.norm(C.R[:, 2])))) < 0.9 or np.linalg.norm(np.cross(Pp.at - C.at, C.R[:, 2])) > 0.05: continue   # not round the door
      rr_ = (Pp.d['r_out'] + Pp.d['r_in']) / 2; wall = (Pp.d['r_out'] - Pp.d['r_in']) * Pp.d['h']
      Rr = 2 * math.pi * rr_ / (mt['sigma'] * wall); emf = math.pi * a ** 2 * B0 / max(t_rise, 1e-6)
      Er = emf ** 2 / Rr * t_rise; dTr = Er / (self.part_kg[pid] * CP.get(mt['name'], 500.0))
      ok &= self.add('door', dTr <= 100, '%s: %s is a shorted turn round the door: %.0f V drives %.0f kA in it while the field rises; it heats %.0f K' % (nid, pid, emf, emf / Rr / 1000, dTr))
    v = max(cr.get('speed_m_s', 1.0), 1e-3)
    zs = np.linspace(-(Ld / 2 + 2 * a), Ld / 2 + 2 * a, 201)
    def Bax(z): return MU0 * N * I / (2 * Ld) * ((z + Ld / 2) / np.sqrt((z + Ld / 2) ** 2 + a ** 2) - (z - Ld / 2) / np.sqrt((z - Ld / 2) ** 2 + a ** 2))
    G = float(np.max(np.abs(np.gradient(Bax(zs), zs)))); dBdt = v * G; t_in = (Ld + 2 * a) / v; Fd = 0.0
    for k, mtl in enumerate(cr.get('metal', [])):
      mm = M.get(mtl['material']); s_ = mm['sigma'] or 0; vol_ = mtl['m3']
      w_ = 2 * math.pi * v / (Ld + 2 * a); skin = math.sqrt(2 / max(w_ * MU0 * max(s_, 1e-9), 1e-30)); t_ = min(mtl['t_m'], skin)   # thicker than the skin depth: only a skin carries eddies
      P_ = s_ * dBdt ** 2 * t_ ** 2 / 12 * vol_; dT_ = P_ * t_in / (vol_ * (mm['density'] or 7900) * CP.get(mm['name'], 500.0)); Fd += P_ / v
      ok &= self.add('door', dT_ <= 100, '%s: %s plate %.0f mm thick (eddies in %.0f mm) crossing at %.1f m/s (%.1f T/s) heats %.1f K' % (nid, mm['name'], mtl['t_m'] * 1000, t_ * 1000, v, dBdt, dT_))
    if cr.get('metal'):
      self.computed[nid + '.eddy_drag_N'] = Fd
      if cr.get('push_N') is not None:
        ok &= self.add('door', Fd <= cr['push_N'], '%s: eddy drag %.0f N on the crossing thing; it pushes %.0f N' % (nid, Fd, cr['push_N']))
    ik = cr.get('iron_kg', 0.0)
    if ik:
      zf = np.asarray(C.at, float) + C.R[:, 2] * (Ld / 2 + 0.3)   # 30 cm before the face, on the axis
      F, Bm = pull(zf, ik / 7870.0); W = ik * M.G_VEYRA
      ok &= self.add('door', F <= 0.5 * W, '%s: %.0f kg of iron carried through is pulled in with %.0f N at the face (it weighs %.0f N)' % (nid, ik, F, W))
    E = 0.5 * Lind * I ** 2
    self.computed.update({nid + '.B_T': B, nid + '.aperture_m': 2 * a, nid + '.power_MW': I ** 2 * (R + Rs) / 1e6, nid + '.energy_MJ': E / 1e6,
                          nid + '.hold_s': t_cross})
    return ok

  def capacities(self):
    """What vessels hold, what floats carry, what cords hold: the invent-pipeline claims, recomputed here."""
    vessels = [p for p, P in self.parts.items() if P.kind == 'tube' and any(q.spec.get('role') == 'floor' and self._linked(p, q.id) for q in self.parts.values())]
    if vessels:
      v = vessels[0]; P = self.parts[v]; fl = next(q for q in self.parts.values() if q.spec.get('role') == 'floor' and self._linked(v, q.id))
      self.computed['holds_L'] = math.pi * P.d['r_in'] ** 2 * (P.d['h'] - 2 * fl.d['h'] / 2) * 1000
      # a squat vessel floats upright on its sealed envelope down to the rim; a tall narrow tube (h > 2 x its width: grown
      # reeds bound in a bundle) tips over, lies in the water and floods at its open end, so it floats on its stuff alone
      def env_of(u):
        Q = self.parts[u]
        if Q.d['h'] <= 4 * Q.d['r_out']: return math.pi * Q.d['r_out'] ** 2 * Q.d['h']
        return sum(self.part_kg[w] / max(self.mat[w]['density'] or 1000, 1) for w in (u, u + '_floor') if w in self.part_kg)
      env = sum(env_of(u) for u in vessels)
      self.computed['float_kg'] = max(0.0, env * 1000 - self.total_kg)
    fuels = [p for p, P in self.parts.items() if P.spec.get('role') == 'fuel']
    if not fuels and 'fire_C' in self.claimed: fuels = [p for p in self.parts if self.mat[p].get('fuel_MJ') and self.mat[p]['kind'] != 'metal']
    if fuels:   # hottest working fire this build makes: fuel kind x enclosure x forced air (open_invention fire_setups, Rehder 2000)
      f0 = fuels[0]; nm = self.mat[f0]['name'] or ''; kd = self.mat[f0]['kind']
      fk = ('charcoal' if 'charcoal' in nm else 'dung' if 'dung' in nm else 'fat' if any(w in nm for w in ('fat', 'tallow', 'wax', 'oil')) or kd == 'animal'
            else 'wood')
      # walls round the fire count only if they stand its heat (open_invention 'heatproof'): a wooden tub round a charcoal
      # fire is fuel, not a furnace (day-90 audit, 12 Dec: an oak tub was credited with an enclosed 1100 C charcoal fire)
      holders = [v for v in self.parts if v != f0 and self.parts[v].kind == 'tube' and self.parts[v].spec.get('role') not in ('pipe', 'coating')
                 and (self._linked(v, f0) or self._linked(v + '_floor', f0))]
      if 'fire_C' in self.claimed:
        for v in holders:
          if self.mat[v].get('heatproof') is False:
            self.add('fire', False, 'the fire in %s burns, melts or cracks its own vessel (%s does not stand fire)' % (v, self.mat[v]['name']))
      encl = any(self.mat[v].get('heatproof') is True for v in holders)
      # forced air: a bellows or blower that can be worked (it moves) and blows into the fire's enclosure, straight or
      # through a tuyere pipe. A part merely named 'bellows' blows nothing.
      encl_ids = [v for v in holders if self.mat[v].get('heatproof') is True]
      tuyeres = [t for t, P in self.parts.items() if P.spec.get('role') == 'tuyere' and any(self._linked(t, v) for v in encl_ids)]
      moving = {mv.get('part') for mv in self.D.get('moves', [])}
      forced = any(P.spec.get('role') in FORCED_AIR and pid in moving and any(self._linked(pid, v) for v in encl_ids + tuyeres)
                   for pid, P in self.parts.items())
      named = [pid for pid, P in self.parts.items() if P.spec.get('role') in FORCED_AIR + ('tuyere',)]
      if named and not forced and encl:
        self.add('fire', False, 'parts named for forced air (%s) do not blow into the fire (a bellows must move and reach the enclosure or its tuyere)' % ', '.join(named))
      FS = M.FIRE_SETUPS; key = fk + ('|enclosed' if encl else '|open') + ('|forced' if forced and encl else '')
      t = FS.get(key) or FS.get(fk + '|open')
      if t: self.computed['fire_C'] = t
    cords = [p for p, P in self.parts.items() if P.kind in ('rod_path', 'coil') and self.mat[p]['kind'] in ('fibre', 'plant', 'animal')]
    if cords:   # breaking force of a cord: fibre strength x packing 0.5 x spinning efficiency (0.45 spun, 0.25 other twisted,
      # 0.08 an untwisted bundle; Hearle 1969), the engine's own formula; the part says whether it is twisted
      c = cords[0]; P = self.parts[c]
      eff = cord_eff(P, c, self.add)
      self.computed['cord_N'] = (self.mat[c]['strength'] or 0) * eff * 0.5 * math.pi * P.d.get('r', P.d.get('r_wire', 0)) ** 2

  # ---------------------------------------------------------------- 5. claims
  def claims(self):
    ok = True
    for k, v in self.claimed.items():
      if k in ('note',): continue
      if k not in self.computed: ok &= self.add('claim', False, 'unbacked claim %s = %s (nothing computes it)' % (k, v)); continue
      c = self.computed[k]
      good = abs(c - v) <= CLAIM_TOL * max(abs(v), 1e-9)
      ok &= self.add('claim', good, '%s: claims %.4g, physics gives %.4g' % (k, v, c))
    return ok

  def run(self):
    self.load_parts()
    if not self.parts: return self.result()
    self.grown(); self.mass(); self.contacts(); self.joints(); self.assembly(); self.stands(); self.wind(); self.cords(); self.windings()
    for net in self.D.get('nets', []):
      fn = {'electric': self.electric, 'light': self.light, 'mechanical': self.mechanical, 'sight': self.sight, 'sound': self.sound,
            'span': self.span, 'flash': self.flash, 'radio': self.radio, 'messenger': self.messenger, 'crystal': self.crystal, 'door': self.door, 'ground': self.ground_net, 'knock': self.knock}.get(net['kind'])
      if fn is None: self.add('net', False, 'net kind %s has no physics here yet' % net['kind'])
      else:
        try: fn(net)
        except KeyError as e: self.add('net', False, '%s: names %s, which is not built or not given' % (net.get('id', net['kind']), e))
    self.logic(); self.capacities(); self.claims()
    return self.result()

  def result(self):
    fails = [c for c in self.checks if not c['ok']]
    return dict(id=self.D.get('id'), verdict='PASS' if not fails else 'FAIL', mass_kg=round(getattr(self, 'total_kg', 0), 3),
                computed={k: (round(v, 6) if isinstance(v, float) else v) for k, v in self.computed.items()},
                fails=[c['msg'] for c in fails], checks=self.checks)


def check(design): return Gate(design).run()


if __name__ == '__main__':
  a = sys.argv[1:]; D = json.load(open(a[0])); r = check(D)
  print('PHYSICS', r['verdict'], D.get('id'), '%.2f kg' % r['mass_kg'], '; '.join(r['fails'])[:900])
  if '--json' in a: json.dump(r, open(a[a.index('--json') + 1], 'w'), indent=1)

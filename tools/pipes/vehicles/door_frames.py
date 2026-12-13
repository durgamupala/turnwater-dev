# Opening-panel frame tests (doors, tailgates, bonnets, hatches, airstairs): every panel the forms declare with
# mover(kind='door') is swung through its whole range at 60 fps AND at the in-between samples a fast frame would skip,
# so no point of the panel moves more than DOOR_STEP_M (1 cm) between two looks. exec'd by motion_check.py inside
# invent/craft.py, after the drive check and before the join (every part still its own object), and folds its verdict
# into the same raw_N.motion.json gate.
# Why on top of the drive check: the drive check swings all panels together, once, while the wheels roll, and it lets a
# panel keep touching anything it touched when shut for the whole swing. That hides a shut door sunk into a tyre, a
# lamp or the dash (the touch at rest is exempt for good), a panel that only clears because its neighbour opened with
# it, and a front door that would meet a tyre turned to full lock. The rules here:
#   gap     shut, a panel touches nothing (not the body, not a lamp, not a tyre) except hinge hardware on its hinge line
#           (within DOOR_HINGE_R of the axis); the shut gap to the body is measured and must be at least DOOR_GAP_MIN
#   alone   each panel swings by itself with everything else at rest: it hits nothing at any frame or in-between
#   together all panels swing at once (both halves of a centre-hinged bonnet, a car's doors opened together)
#   wheels  each panel swings with the steered wheels held at full lock either way and every sprung wheel at full bump
#   ground  no point of a panel goes under the ground (the vehicle's lowest point at rest) at any frame
#   hinge   the hinge line lies on the panel (within DOOR_HINGE_ON of it) and the range is a real one (5 to 180 deg)
#   stop    a swinging panel that rests shut comes to rest on its frame: pushed on past shut, its far edge meets the
#           frame (sill, jamb, seal face, the sheet it laps) within DOOR_STOP_M of travel. A door sitting proud of its
#           opening, one cut too small, a bonnet lifted off its seat or a panel hung off its opening has nothing to shut
#           against: the shut gap test above reads only the narrowest point (a proud door keeps 4 mm at its shut faces)
#           and saw none of them (planted-fault tests 12 Dec). A spec can name panels that really swing free (a gate
#           that meets nothing) in free_swing.
# Sliding panels (mover slide=(dx, dy, dz), open_deg 0: cabin and platform screen doors, Highward 12 Dec) move along
# their track instead of swinging. For them pivot is a point on the track's centre line (the rail the leaf hangs from)
# and the track line runs along slide: the same rules hold with the track line in place of the hinge line (a leaf may
# touch only its rail, within DOOR_HINGE_R of the track line; the track must reach the leaf, within DOOR_HINGE_ON) and
# a real range is 0.1 to 4 m of travel. In-between samples keep every point's travel under DOOR_STEP_M as for swings.
# Writes 'door_frames' into OUT[:-4] + '.motion.json' and prints DOORS <verdict>.
import json as _dj, math as _dm
import numpy as _dn
from mathutils import Matrix as _DX, Vector as _DV
from mathutils.bvhtree import BVHTree as _DB
HINGE_R = float(os.environ.get('DOOR_HINGE_R', '0.03'))      # hinge hardware may touch within this of the axis
HINGE_ON = float(os.environ.get('DOOR_HINGE_ON', '0.06'))    # the axis must pass this close to the panel
STEP_M = float(os.environ.get('DOOR_STEP_M', '0.01'))        # most any panel point may travel between two looks
GAP_MIN = float(os.environ.get('DOOR_GAP_MIN', '0.002'))     # shut gap to the body, off the hinge line
STOP_M = float(os.environ.get('DOOR_STOP_M', '0.012'))      # pushed past shut, the far edge meets its frame within this
FREE_SWING = set(F.get('free_swing', [])) if 'F' in globals() else set()
GROUND_TOL = 0.005


def _dfaces(objs):
  """world-space triangles of objs (ear-clipped, as motion_check does) as numpy arrays"""
  V = []; P = []
  for o in objs:
    bm_ = bmesh.new(); bm_.from_mesh(o.data); bm_.transform(o.matrix_world)
    bmesh.ops.triangulate(bm_, faces=bm_.faces[:], quad_method='BEAUTY', ngon_method='EAR_CLIP')
    b = len(V); V += [v.co[:] for v in bm_.verts]; P += [[b + v.index for v in f.verts] for f in bm_.faces]; bm_.free()
  return _dn.array(V, dtype=float).reshape(-1, 3), _dn.array(P, dtype=int).reshape(-1, 3)


def _dtree(V, P): return _DB.FromPolygons([tuple(v) for v in V], P.tolist()) if len(P) else None


def _drot(m, ang):
  p_ = _DV(m['pivot']); return _DX.Translation(p_) @ _DX.Rotation(ang, 4, _DV(m['axis']).normalized()) @ _DX.Translation(-p_)


def _dslide(m): return _dn.array(m['slide'], dtype=float) if m.get('slide') else None


PLUG_K = 0.25   # a plug door (airliner): the first quarter of its travel pushes it straight out of its opening (plug), then it swings


def _dpose(m, s):
  """the panel's pose at s of its travel from the built pose: s = 1 is a full swing (open_deg) or a full slide; a plug
  door (mover plug=(dx, dy, dz)) first moves out by plug, then swings about its hinge carried out with it"""
  sl = _dslide(m)
  if sl is not None: return _DX.Translation(_DV(tuple(sl * s)))
  if m.get('plug'):
    pl_ = _dn.array(m['plug'], dtype=float)
    if s <= PLUG_K: return _DX.Translation(_DV(tuple(pl_ * (s / PLUG_K))))
    return _DX.Translation(_DV(tuple(pl_))) @ _drot(m, _dm.radians(m['open_deg']) * (s - PLUG_K) / (1 - PLUG_K))
  return _drot(m, _dm.radians(m['open_deg']) * s)


def _daxis(m):
  """the line contact is allowed on: the hinge axis, or a sliding panel's track (along its slide)"""
  sl = _dslide(m); a_ = sl if sl is not None and _dn.linalg.norm(sl) > 1e-9 else _dn.array(m['axis'], dtype=float)
  return a_ / _dn.linalg.norm(a_)


def _dapply(M_, V):
  A = _dn.array(M_); return V @ A[:3, :3].T + A[:3, 3]


def _from_axis(m, X):
  p_ = _dn.array(m['pivot']); a_ = _daxis(m); d_ = X - p_
  return _dn.linalg.norm(d_ - _dn.outer(d_ @ a_, a_), axis=1)


def _seg_tri(p, q, T):
  """point where segment p-q passes through triangle T, or None (Moller-Trumbore)"""
  e1 = T[1] - T[0]; e2 = T[2] - T[0]; d = q - p; h = _dn.cross(d, e2); a = e1 @ h
  if abs(a) < 1e-12: return None
  f = 1.0 / a; s_ = p - T[0]; u = f * (s_ @ h)
  if u < -1e-9 or u > 1 + 1e-9: return None
  q_ = _dn.cross(s_, e1); v = f * (d @ q_)
  if v < -1e-9 or u + v > 1 + 1e-9: return None
  t = f * (e2 @ q_)
  return p + t * d if -1e-9 <= t <= 1 + 1e-9 else None


def _xpts(A, B):
  """where triangles A and B cross: the points where edges of one pass through the other. Coplanar touching (no
  crossing point) falls back to A's vertices that lie in B's plane, else A's centre (the cautious answer)"""
  P = []
  for T, U in ((A, B), (B, A)):
    for i in range(3):
      x = _seg_tri(T[i], T[(i + 1) % 3], U)
      if x is not None: P.append(x)
  if P: return _dn.array(P)
  n = _dn.cross(B[1] - B[0], B[2] - B[0]); nn = _dn.linalg.norm(n)
  if nn > 1e-12:
    on = [v for v in A if abs((v - B[0]) @ n) / nn < 1e-4]
    if on: return _dn.array(on)
  return A.mean(0, keepdims=True)


def _dwpose(w, st, bz):
  """a wheel's or steered part's pose as motion_check poses it: ride the suspension by bz along bump_dir (default up),
  then steer by st about the steering axis through steer_pivot (a raked head) or the wheel's centre (a car's kingpin)"""
  M_ = _DX.Identity(4)
  if bz and w.get('suspended', True): M_ = _DX.Translation(_DV(w.get('bump_dir') or (0, 0, 1)).normalized() * bz) @ M_
  if st and w.get('steer_axis'):
    p_ = _DV(w.get('steer_pivot') or w['centre'])
    M_ = _DX.Translation(p_) @ _DX.Rotation(st, 4, _DV(w['steer_axis']).normalized()) @ _DX.Translation(-p_) @ M_
  return M_


def _drun():
  bpy.context.view_layer.update()
  doors = [m for m in MOVERS if m['kind'] == 'door']
  wheels = [m for m in MOVERS if m['kind'] in ('wheel', 'steer')]   # a motorcycle's fork and bars steer with its wheel
  mov_ids = {id(o) for m in MOVERS for o in m['objs']}
  stat = [o for o in parts if id(o) not in mov_ids and o.type == 'MESH' and len(o.data.polygons)]
  allV = _dn.array([(o.matrix_world @ v.co)[:] for o in parts if o.type == 'MESH' for v in o.data.vertices])
  ground = float(allV[:, 2].min())
  SV = {o.name: _dfaces([o]) for o in stat}
  ST = {n: _dtree(*vp) for n, vp in SV.items()}
  SB = {n: (vp[0].min(0), vp[0].max(0)) for n, vp in SV.items() if len(vp[0])}
  DV = {m['name']: _dfaces(m['objs']) for m in doors}                       # each panel as built (its rest pose)
  WV = {m['name']: _dfaces(m['objs']) for m in wheels}
  faults = []; info = {}

  def shut_s(m): return 1.0 if m.get('rest') == 'open' else 0.0   # an airstair or a stowed screen door is built open

  def travel(m):
    """most any point of the panel moves over its whole travel (m): arc at the far edge, or the slide length"""
    sl = _dslide(m)
    if sl is not None: return float(_dn.linalg.norm(sl))
    r = float(_from_axis(m, DV[m['name']][0]).max()) if len(DV[m['name']][0]) else 0.0
    return abs(_dm.radians(m['open_deg'])) * r + (float(_dn.linalg.norm(m['plug'])) if m.get('plug') else 0.0)

  def cycle(m):
    """(frame, share of the travel from the built pose) for one cycle at 60 fps, with in-between samples wherever a
    frame would move any point of the panel more than STEP_M (motion_check's own sine timing)"""
    T = travel(m); out = []
    for f in range(FPS):
      a0 = _dm.sin(_dm.pi * f / FPS); a1 = _dm.sin(_dm.pi * (f + 1) / FPS)
      n = max(1, int(_dm.ceil(abs(a1 - a0) * T / STEP_M)))
      for k in range(n):
        ff = f + k / n; out.append((round(ff, 3), _dm.sin(_dm.pi * ff / FPS)))
    out.append((float(FPS), 0.0)); return out

  def near(m, ang, pad=0.05):
    """static parts whose box can meet the panel anywhere in its swing (a sphere about the hinge)"""
    X = DV[m['name']][0]; p_ = _dn.array(m['pivot']); R_ = float(_dn.linalg.norm(X - p_, axis=1).max()) + pad
    if _dslide(m) is not None: R_ += float(_dn.linalg.norm(_dslide(m)))   # a slider reaches its whole track
    if m.get('plug'): R_ += float(_dn.linalg.norm(m['plug']))   # a plug door is carried out of its opening first
    return [n for n, (lo, hi) in SB.items() if _dn.linalg.norm(_dn.clip(p_, lo, hi) - p_) <= R_]

  def hits(m, t_, Vm, Pm, o_, Vo, Po, M_):
    """overlap of the panel (tree t_ on Vm/Pm, turned by M_) with another set (tree o_ on Vo/Po). Where two triangles
    cross, the crossing points are found exactly (each one's edges through the other); contact counts only where every
    crossing point lies on the hinge line (within HINGE_R of the axis, in the panel's own frame: hinge pins, the rod of a
    centre-hinged bonnet). Returns (worst crossing distance from the hinge, where) or None"""
    if t_ is None or o_ is None: return None
    ov = t_.overlap(o_)
    if not ov: return None
    Minv = _dn.array(M_.inverted()); worst = (-1.0, None); shown = 0
    for a, b in ov[:400]:
      X = _xpts(Vm[Pm[a]], Vo[Po[b]])
      if not len(X): continue
      X0 = X @ Minv[:3, :3].T + Minv[:3, 3]; d = _from_axis(m, X0); i = int(_dn.argmax(d))
      if d[i] > worst[0]: worst = (float(d[i]), X[i])
      if d[i] > HINGE_R and os.environ.get('DOOR_DEBUG') == m['name'] and shown < 4:
        shown += 1; print('DOOR_DEBUG', m['name'], [tuple(round(x, 3) for x in Vm[q]) for q in Pm[a]], '|', [tuple(round(x, 3) for x in Vo[q]) for q in Po[b]])
    if worst[0] <= HINGE_R: return None
    return round(worst[0], 3), [round(float(x), 3) for x in worst[1]]

  def sweep(m, scenario, others, moving=None, ground_check=True):
    """swing m through its cycle against others {name: (V, P)} (fixed) and moving {name: (m2, V, P)} that swing in step"""
    V0, P0 = DV[m['name']]; seen = {}; m0 = DV[m['name']][0]
    ot = {n: _dtree(Vo, Po) for n, (Vo, Po) in others.items()}
    ob = {n: (Vo.min(0) - 0.01, Vo.max(0) + 0.01) for n, (Vo, Po) in others.items() if len(Vo)}
    for fr, ang in cycle(m):
      M_ = _dpose(m, ang); Vm = _dapply(M_, V0); lo_, hi_ = Vm.min(0), Vm.max(0)
      if ground_check and lo_[2] < ground - GROUND_TOL:
        seen.setdefault('ground', []).append((fr, round(float(ground - lo_[2]), 3), [round(float(x), 3) for x in Vm[_dn.argmin(Vm[:, 2])]]))
      t_ = None
      for n, o_ in ot.items():
        if n not in ob or (lo_ > ob[n][1]).any() or (hi_ < ob[n][0]).any(): continue   # boxes apart: no contact
        if t_ is None: t_ = _dtree(Vm, P0)
        h = hits(m, t_, Vm, P0, o_, *others[n], M_)
        if h: seen.setdefault(n, []).append((fr, h[0], h[1]))
      for n, (m2, V2, P2) in (moving or {}).items():
        u = fr / FPS; V2m = _dapply(_dpose(m2, _dm.sin(_dm.pi * u)), V2)
        if (lo_ > V2m.max(0) + 0.01).any() or (hi_ < V2m.min(0) - 0.01).any(): continue
        if t_ is None: t_ = _dtree(Vm, P0)
        h = hits(m, t_, Vm, P0, _dtree(V2m, P2), V2m, P2, M_)
        if h: seen.setdefault('panel:' + n, []).append((fr, h[0], h[1]))
    for n, L in seen.items():
      faults.append({'panel': m['name'], 'scenario': scenario, 'hits': n, 'frames': [x[0] for x in L[:6]], 'n_samples': len(L),
                     'first_frame': L[0][0], 'off_hinge_m': max(x[1] for x in L), 'at': L[0][2]})

  for m in doors:
    nm = m['name']; V0, P0 = DV[nm]; sl = _dslide(m); line = 'track line' if sl is not None else 'hinge line'
    # hinge (or track) on the panel, real range
    don = float(_from_axis(m, V0).min()) if len(V0) else 1e9
    info[nm] = {'open_deg': round(m['open_deg'], 2), 'rest': m.get('rest', 'shut'), 'hinge_to_panel_m': round(don, 4),
                'reach_m': round(float(_from_axis(m, V0).max()), 3) if len(V0) else 0.0, 'samples': len(cycle(m))}
    if sl is not None: info[nm]['slide_m'] = round(float(_dn.linalg.norm(sl)), 4)
    if don > HINGE_ON: faults.append({'panel': nm, 'scenario': 'hinge', 'hits': '%s %.3f m off the panel' % (line, don), 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': round(don, 3), 'at': m['pivot']})
    if sl is not None:
      if not 0.1 <= float(_dn.linalg.norm(sl)) <= 4.0: faults.append({'panel': nm, 'scenario': 'hinge', 'hits': 'slide %.3f m' % float(_dn.linalg.norm(sl)), 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': 0, 'at': m['pivot']})
    elif not 5 <= abs(m['open_deg']) <= 180: faults.append({'panel': nm, 'scenario': 'hinge', 'hits': 'range %.1f deg' % m['open_deg'], 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': 0, 'at': m['pivot']})
    # shut: touches nothing off the hinge (track) line, and the gap to the body is real
    Ms = _dpose(m, shut_s(m)); Vs = _dapply(Ms, V0)
    ts_ = _dtree(Vs, P0)
    for n in near(m, 0):
      h = hits(m, ts_, Vs, P0, ST[n], *SV[n], Ms)
      if h: faults.append({'panel': nm, 'scenario': 'gap', 'hits': n + ' (shut)', 'frames': [0 if m.get('rest') != 'open' else FPS // 2], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': h[0], 'at': h[1]})
    for w in wheels:
      h = hits(m, ts_, Vs, P0, _dtree(*WV[w['name']]), *WV[w['name']], Ms)
      if h: faults.append({'panel': nm, 'scenario': 'gap', 'hits': 'wheel:%s (shut)' % w['name'], 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': h[0], 'at': h[1]})
    # the shut gap to what the panel was cut from (the part most of its edge sits close to), off the hinge line
    far = _from_axis(m, V0) > HINGE_R + 0.02; best = None
    for n in (near(m, 0) if far.any() else []):
      if ST[n] is None: continue
      ds = [g for g in (ST[n].find_nearest(_DV(tuple(p)))[3] for p in Vs[far]) if g is not None]
      if not ds: continue
      close = sum(g < 0.03 for g in ds)
      if close and (best is None or close > best[1]): best = (n, close, min(ds))
    if best:
      info[nm]['shut_gap_m'] = round(best[2], 4); info[nm]['cut_from'] = best[0]
      if best[2] < GAP_MIN: faults.append({'panel': nm, 'scenario': 'gap', 'hits': '%s (shut gap %.1f mm)' % (best[0], best[2] * 1000), 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': 0, 'at': None})
    # stop: pushed on past shut (1 mm of far-edge travel a step), the panel meets its frame within STOP_M
    # (a sliding leaf likewise: pushed on past shut along its track, it must meet its stop or the doorway's edge; on by
    # default for vehicles, spec fit.slide_stops false to leave it off, Highward sliders opt in with slide_stops true)
    _sls = sl is not None and (F.get('slide_stops', F.get('forms') != 'highward') if 'F' in globals() else False) and m.get('rest', 'shut') != 'open' and nm not in FREE_SWING
    if (sl is None and m.get('rest', 'shut') != 'open' and nm not in FREE_SWING and abs(m['open_deg']) > 1e-6) or _sls:
      R_ = max(info[nm]['reach_m'], 0.05); per = (0.001 / float(_dn.linalg.norm(sl))) if sl is not None else (0.001 * PLUG_K / float(_dn.linalg.norm(m['plug']))) if m.get('plug') else 0.001 / R_ / abs(_dm.radians(m['open_deg'])); stop = None   # a plug door is pushed on inward: it seats against its stops
      for k in range(1, int(round(STOP_M * 1000)) + 1):
        Mk = _dpose(m, -k * per); Vk = _dapply(Mk, V0); tk = _dtree(Vk, P0)
        if any(hits(m, tk, Vk, P0, ST[n], *SV[n], Mk) for n in near(m, 0)): stop = k; break
      info[nm]['stop_mm'] = stop
      if stop is None: faults.append({'panel': nm, 'scenario': 'stop', 'hits': 'nothing to shut against (pushed on past shut, its far edge travels over %.0f mm without meeting its frame: proud, too small or off its opening)' % (STOP_M * 1000), 'frames': [0], 'n_samples': 1, 'first_frame': 0, 'off_hinge_m': 0, 'at': m['pivot']})
    # alone: everything else at rest (other panels shut, wheels straight)
    others = {n: SV[n] for n in near(m, 0)}
    others.update({'panel:' + m2['name']: DV[m2['name']] for m2 in doors if m2 is not m})
    others.update({'wheel:' + w['name']: WV[w['name']] for w in wheels})
    sweep(m, 'alone', others)
  # together: every panel swings in step (a centre-hinged bonnet's halves, all doors opened at once)
  if len(doors) > 1:
    for m in doors:
      sweep(m, 'together', {}, {m2['name']: (m2,) + DV[m2['name']] for m2 in doors if m2 is not m}, ground_check=False)
  # wheels: steered wheels held at full lock either way, every sprung wheel at full bump
  steered = [w for w in wheels if w.get('steer_axis')]
  poses = []
  if steered: poses += [('lock_left', STEER, 0.0), ('lock_right', -STEER, 0.0), ('lock_left_bump', STEER, BUMP), ('lock_right_bump', -STEER, BUMP)]
  elif wheels and BUMP: poses += [('bump', 0.0, BUMP)]
  for pname, st, bz in poses:
    WP = {}
    for w in wheels:
      M_ = _dwpose(w, _dm.radians(st), bz)
      WP['wheel:' + w['name']] = (_dapply(M_, WV[w['name']][0]), WV[w['name']][1])
    for m in doors: sweep(m, pname, WP, ground_check=False)
  merged = {}
  for x in faults:
    k = (x['panel'], x['hits'])
    if k not in merged: merged[k] = dict(x, scenarios=[x['scenario']])
    else:
      y = merged[k]; y['scenarios'] = sorted(set(y['scenarios'] + [x['scenario']])); y['n_samples'] += x['n_samples']; y['off_hinge_m'] = max(y['off_hinge_m'], x['off_hinge_m'])
  F_ = sorted(merged.values(), key=lambda x: (x['panel'], -x['n_samples']))
  rep = {'step_m': STEP_M, 'hinge_r_m': HINGE_R, 'gap_min_m': GAP_MIN, 'ground_z': round(ground, 4), 'steer_deg': STEER, 'bump_m': BUMP,
         'panels': info, 'faults': F_,
         'issues': ['%s hits %s (%s; first at frame %s, %.3f m off the hinge)' % (x['panel'], x['hits'], '/'.join(x['scenarios']), x['first_frame'], x['off_hinge_m']) for x in F_],
         'verdict': 'FAIL' if F_ else 'PASS'}
  mp = OUT[:-4] + '.motion.json'
  mo = {'faults': [], 'issues': [], 'verdict': 'PASS'}
  if os.path.exists(mp):
    with open(mp) as f_: mo = _dj.load(f_)
  mo['door_frames'] = rep
  mo['issues'] = [i for i in mo.get('issues', []) if not i.startswith('doors: ')] + ['doors: ' + i for i in rep['issues']]
  mo['verdict'] = 'FAIL' if (mo.get('faults') or F_) else 'PASS'
  with open(mp, 'w') as f_: _dj.dump(mo, f_, indent=1)
  print('DOORS', rep['verdict'], len(doors), 'panels', sum(v['samples'] for v in info.values()), 'samples each way', '; '.join(rep['issues'][:6]))
if [m for m in MOVERS if m['kind'] == 'door']: _drun()

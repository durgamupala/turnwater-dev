# Use-driven wear for works machines: the maths (pure numpy, no Blender), so it can be tuned and tested off the bake.
# works/wear.py bakes each atlas texel's world position, normal, pointiness and material class and calls apply().
#
# Every mark is placed from what the form declares about its use (works/forms.py FEAT, USE, MOVERS, LINKS) and from
# where the texel is in the world, never painted by hand or tiled:
#   polish  - hands on handles, cranks, latches, levers, wheel rims and seats; ropes on drums and over edges; rods in
#             their guides: wood darker, warmer and glossy (hand grease in the grain), iron and brass bright
#   feet    - treads, steps, decks and where people stand: abraded paler and matt in the middle
#   oil     - every rotating mover's journals (axis ends) with broken drips running down below them; grease where
#             coupled movers meet (gears, crank pins, levers); oil cups and bearing stones
#   water   - wicking round water surfaces and water holders, ground splash, rain ponding on ledges and in joints:
#             wood darkens and greens, iron rusts (and loses its metalness), copper goes green, stone darkens and grows algae
#   soot    - rising plumes over fire features (stoke holes, flues, tuyeres, fireboxes) and round parts already sooty
#   dust    - on upward ledges and in recesses of machines kept indoors (outdoors rain takes it); mud splash low down
#   edges   - by material: paint chipped through to metal, bare iron brighter (common/weathering.py still does the
#             generic crevice grime, edge lightening, colour variation, lichen and sun-greying after lod, one preset
#             per item; this pass adds what depends on use and on each part's own material)
# All patterns are in metres from the texel's world position, so a 30 m crane and a 0.3 m drill wear at one real scale.
import numpy as np

CL = {'other': 0, 'wood': 1, 'stone': 2, 'iron': 3, 'paint': 4, 'copper': 5, 'fibre': 6, 'leather': 7, 'water': 8, 'brick': 9, 'sooty': 10}
HAND = ('crank', 'handle', 'bar', 'latch', 'gate', 'door', 'wicket', 'brake', 'handwheel', 'lathe', 'rounce', 'ladder', 'grip', 'palms', 'drawbar', 'tail_pole',
        'screw', 'valve', 'cock', 'firebox_door', 'switch', 'estop', 'controls', 'sluice', 'hook', 'rope_coil', 'lock', 'tap_arch', 'bollard', 'tympan', 'flywheel',
        'heddle', 'cloth_beam', 'hammer', 'grinder', 'crossbar', 'bypass', 'wheelhead', 'anvil', 'emergency_phone', 'pulley')
FOOT = ('treads', 'step', 'foot_hold', 'walkway', 'deck', 'ladder')
FIRE = ('fire', 'flue', 'stoke', 'tuyere', 'ember', 'firebox', 'tinder', 'charge', 'furnace', 'hearth', 'chimney', 'grate')
WATER = ('sluice', 'spout', 'trough', 'quench', 'bucket', 'water', 'ford', 'race', 'flume', 'well')
OILF = ('oil_cup', 'bearing_stone')

def classify(name, metal, scans, clear=False):
  """material class from its name, metalness and the names of its source scans"""
  nm = name.lower(); scans = scans.lower()
  if 'water' in nm: return 'water'
  if clear or 'glass' in nm: return 'other'
  if 'soot' in nm or 'char' in nm: return 'sooty'
  if any(k in nm for k in ('brass', 'copper', 'bronze', 'gilt')): return 'copper'
  if metal >= 0.5: return 'iron'
  if any(k in nm for k in ('iron', 'steel', 'rail', 'crane', 'cast', 'paint', 'enamel', 'dyn_')) or 'metal' in scans: return 'paint'
  if any(k in nm for k in ('rope', 'cloth', 'sail', 'linen', 'hessian', 'yarn', 'warp', 'thread', 'cord', 'belt')) or 'hessian' in scans or 'linen' in scans: return 'fibre'
  if 'leather' in nm or 'hide' in nm or 'leather' in scans: return 'leather'
  if 'brick' in nm or 'brick' in scans or 'clay' in nm: return 'brick'
  if any(k in scans for k in ('rock', 'stone', 'wall', 'sandstone', 'concrete', 'asphalt')) or any(k in nm for k in ('stone', 'field_', 'sett', 'granite', 'slab', 'concrete')): return 'stone'
  if any(k in scans for k in ('wood', 'bark', 'thatch')): return 'wood'
  return 'other'

def noise(P, wl, seed, octv=4, aniso=(1.0, 1.0, 1.0), gain=0.5):
  """value-noise fbm in metres (wavelength wl at the first octave), 0..1"""
  out = np.zeros(len(P), np.float32); amp = 1.0; tot = 0.0; f = 1.0 / wl; A = np.array(aniso, np.float32)
  for o in range(octv):
    q = P * (A * f)[None, :] + np.float32(seed * 13.17 + o * 7.31)
    i = np.floor(q); t = q - i; t = t * t * (3 - 2 * t); i = i.astype(np.int64).astype(np.uint32)
    sd = np.uint32((seed * 2654435761 + o * 97) & 0xffffffff)
    def h(dx, dy, dz):
      x = ((i[:, 0] + np.uint32(dx)) * np.uint32(73856093)) ^ ((i[:, 1] + np.uint32(dy)) * np.uint32(19349663)) ^ ((i[:, 2] + np.uint32(dz)) * np.uint32(83492791)) ^ sd
      x = (x ^ (x >> np.uint32(13))) * np.uint32(1274126177); x = x ^ (x >> np.uint32(16))
      return (x & np.uint32(0xffff)).astype(np.float32) / 65535.0
    tx, ty, tz = t[:, 0], t[:, 1], t[:, 2]
    c0 = (h(0, 0, 0) * (1 - tx) + h(1, 0, 0) * tx) * (1 - ty) + (h(0, 1, 0) * (1 - tx) + h(1, 1, 0) * tx) * ty
    c1 = (h(0, 0, 1) * (1 - tx) + h(1, 0, 1) * tx) * (1 - ty) + (h(0, 1, 1) * (1 - tx) + h(1, 1, 1) * tx) * ty
    out += amp * (c0 * (1 - tz) + c1 * tz); tot += amp; amp *= gain; f *= 2.0
  return out / tot

def ss(x, a, b): x = np.clip((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x)

def seg_d(P, a, b):
  a = np.array(a, np.float32); b = np.array(b, np.float32); ab = b - a; L2 = max(float(ab @ ab), 1e-9)
  t = np.clip(((P - a) @ ab) / L2, 0, 1); return np.linalg.norm(P - (a[None, :] + t[:, None] * ab[None, :]), axis=1)

def reg_d(P, regs):
  """outside distance to a mover's regions (finite cylinders {'cyl': [p0, p1], 'r'} and boxes {'box': [lo, hi]})"""
  d = np.full(len(P), 1e9, np.float32)
  for r_ in regs:
    if 'cyl' in r_:
      a = np.array(r_['cyl'][0], np.float32); b = np.array(r_['cyl'][1], np.float32); ab = b - a; L = max(float(np.linalg.norm(ab)), 1e-6); u = ab / L
      s = (P - a) @ u; rad = np.linalg.norm((P - a) - s[:, None] * u[None, :], axis=1)
      dr = np.maximum(rad - r_['r'], 0); ds = np.maximum(np.maximum(-s, s - L), 0); d = np.minimum(d, np.sqrt(dr * dr + ds * ds))
    else:
      lo = np.array(r_['box'][0], np.float32); hi = np.array(r_['box'][1], np.float32)
      q = np.maximum(np.maximum(lo - P, P - hi), 0); d = np.minimum(d, np.linalg.norm(q, axis=1))
  return d

def gauss(P, c, r): return np.exp(-np.sum((P - np.array(c, np.float32)[None, :]) ** 2, axis=1) / (r * r))

def to_lin(c): return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def to_srgb(c): c = np.clip(c, 0, 1); return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)

def apply(P, NN, PT, CLS, AO, C, Rg, ctx):
  """P (N,3) metres, NN (N,3) unit normals, PT pointiness (0.5 flat), CLS class ids, AO 0..1, C linear albedo (N,3), Rg
  roughness. ctx: feat [{name, kind, pos}], use [(kind, x, y, z)], movers [{name, motion, axis, pivot, regions, rope,
  couple, journal_r}], links [{kind, regions}], indoor, water [[x,y,z]], fire [[x,y,z]], strength, seed.
  Returns C, Rg, metal multiplier, metal add, gloss (0..1, lowers the roughness floor and raises specular), stats."""
  n = len(P); k = float(ctx.get('strength', 1.0)); seed = int(ctx.get('seed', 1)); indoor = bool(ctx.get('indoor')); rng = np.random.RandomState(seed)
  z0 = float(P[:, 2].min()) + 0.01 if n else 0.0
  isc = lambda *ks: np.isin(CLS, [CL[x] for x in ks]).astype(np.float32)
  up = np.clip(NN[:, 2], 0, 1); side = 1 - np.abs(NN[:, 2]); cav = ss(0.75 - AO, 0.0, 0.45)
  fname = lambda f: (f.get('name') or '').lower()
  feats, uses, movers, links = ctx.get('feat', []), ctx.get('use', []), ctx.get('movers', []), ctx.get('links', [])
  # ---- polish: hands, seats, ropes, rods; feet
  POL = np.zeros(n, np.float32); FT = np.zeros(n, np.float32)
  for f in feats:
    nm_ = fname(f); c = f['pos']
    if any(h in nm_ for h in HAND) and f.get('kind') in ('control', 'openable', 'seat', 'holder'):
      if 'anvil' in nm_: POL = np.maximum(POL, gauss(P, c, 0.14) * up * 0.6)   # the face, worn bright by the work
      else: POL = np.maximum(POL, gauss(P, c, 0.16))
    if f.get('kind') == 'seat': POL = np.maximum(POL, gauss(P, c, 0.24) * up * 0.8)
    if any(h in nm_ for h in FOOT): FT = np.maximum(FT, gauss(P, c, 0.55) * up)
  for u in uses:   # where people stand, walk and kneel: trampled upward faces at foot height round the point
    kd, x_, y_, zf = u[0], u[1], u[2], u[3]; dh = np.hypot(P[:, 0] - x_, P[:, 1] - y_); dz = np.abs(P[:, 2] - zf)
    if zf > z0 + 0.05: FT = np.maximum(FT, np.exp(-(dh / 0.45) ** 2) * np.exp(-(dz / 0.12) ** 2) * up)
    if kd == 'sit': POL = np.maximum(POL, np.exp(-(dh / 0.25) ** 2) * np.exp(-(dz / 0.1) ** 2) * up * 0.8)
  for mv in movers:   # a wheel walked from inside (treadwheel): every tread comes round under the feet, so the whole inner rim is trodden
    big = [r_ for r_ in (mv.get('regions') or []) if 'cyl' in r_]
    if mv.get('motion') != 'rotate' or not big: continue
    big = max(big, key=lambda r_: r_['r']); R = float(big['r']); ax = np.array(mv['axis'], np.float32); pv = np.array(mv['pivot'], np.float32)
    pts = [f['pos'] for f in feats if any(h in fname(f) for h in FOOT)] + [u[1:4] for u in uses if u[0] in ('tread', 'walk')]
    def _rd(q): q = np.array(q, np.float32) - pv; return float(np.linalg.norm(q - (q @ ax) * ax))
    if R < 0.8 or not any(_rd(q) < R + 0.3 for q in pts): continue
    s = (P - pv) @ ax; v = (P - pv) - s[:, None] * ax[None, :]; rad = np.linalg.norm(v, axis=1); inward = -(v * NN).sum(1) / np.maximum(rad, 1e-6)
    s0, s1 = sorted(float((np.array(e, np.float32) - pv) @ ax) for e in big['cyl'])
    FT = np.maximum(FT, ss(inward, 0.5, 0.8) * ss(rad, R - 0.4, R - 0.2) * (1 - ss(rad, R + 0.02, R + 0.06)) * ss(s, s0 - 0.02, s0 + 0.05) * (1 - ss(s, s1 - 0.05, s1 + 0.02)) * 0.85)
  ROPE = np.zeros(n, np.float32)
  for l_ in links:
    if l_.get('kind') not in ('rope', 'cord', 'belt'): continue
    for r_ in l_.get('regions', []):
      if 'cyl' in r_: ROPE = np.maximum(ROPE, np.exp(-(np.maximum(seg_d(P, r_['cyl'][0], r_['cyl'][1]) - r_['r'], 0) / 0.025) ** 2))
  for mv in movers:
    ax = np.array(mv['axis'], np.float32); pv = np.array(mv['pivot'], np.float32)
    if mv.get('rope'):   # the rope's wound band on its drum, and its lay running off it
      rr = float(mv['rope'].get('r', 0.1)); la = mv['rope'].get('leave_at')
      s_l = float((np.array(la, np.float32) - pv) @ ax) if la is not None else 0.0
      s = (P - pv) @ ax; rad = np.linalg.norm((P - pv) - s[:, None] * ax[None, :], axis=1)
      ROPE = np.maximum(ROPE, np.exp(-((rad - rr) / 0.035) ** 2) * np.exp(-((s - s_l) / 0.16) ** 2))
    if mv.get('motion') == 'slide' and mv.get('regions') and all('cyl' in r_ and r_['r'] <= 0.06 for r_ in mv['regions']):   # a rod in its guide
      POL = np.maximum(POL, np.exp(-(reg_d(P, mv['regions']) / 0.006) ** 2) * 0.9)
  # ---- oil and grease
  OIL = np.zeros(n, np.float32); DRIP = np.zeros(n, np.float32); streak = noise(P, 0.5, seed + 31, 3, aniso=(14.0, 14.0, 1.0))
  byname = {m_['name']: m_ for m_ in movers}; ends = []
  for mv in movers:
    if mv.get('motion') != 'rotate' or not mv.get('regions'): continue
    ax = np.array(mv['axis'], np.float32); pv = np.array(mv['pivot'], np.float32); jr = float(mv.get('journal_r') or 0.04); ss_ = []
    for r_ in mv['regions']:
      pts = [r_['cyl'][0], r_['cyl'][1]] if 'cyl' in r_ else [[a_, b_, c_] for a_ in (r_['box'][0][0], r_['box'][1][0]) for b_ in (r_['box'][0][1], r_['box'][1][1]) for c_ in (r_['box'][0][2], r_['box'][1][2])]
      ss_ += [float((np.array(p_, np.float32) - pv) @ ax) for p_ in pts]
    s = (P - pv) @ ax; rad = np.linalg.norm((P - pv) - s[:, None] * ax[None, :], axis=1)
    for se in (min(ss_), max(ss_)):
      ends.append(pv + se * ax); OIL = np.maximum(OIL, np.exp(-(rad / (jr + 0.07)) ** 2) * np.exp(-((s - se) / 0.14) ** 2))
  for mv in movers:
    cp = mv.get('couple') or {}
    if cp.get('kind') in ('gear', 'slider_crank', 'lever', 'rocker', 'twist') and cp.get('to') in byname and mv.get('regions') and byname[cp['to']].get('regions'):
      d1 = reg_d(P, mv['regions']); d2 = reg_d(P, byname[cp['to']]['regions'])
      OIL = np.maximum(OIL, np.exp(-(np.maximum(d1, d2) / 0.05) ** 2) * (1.0 if cp['kind'] == 'gear' else 0.7))
  for f in feats:
    if any(h in fname(f) for h in OILF): OIL = np.maximum(OIL, gauss(P, f['pos'], 0.08)); ends.append(np.array(f['pos'], np.float32))
  for e in ends:   # oil runs down from each journal: narrow broken streaks on the faces below it
    dz = e[2] - P[:, 2]; dh = np.hypot(P[:, 0] - e[0], P[:, 1] - e[1])
    DRIP = np.maximum(DRIP, (dz > 0) * np.exp(-(dh / (0.04 + 0.08 * np.clip(dz, 0, 1))) ** 2) * np.exp(-np.clip(dz, 0, None) / 0.35) * ss(streak, 0.42, 0.68) * (0.3 + 0.7 * side))
  OIL = np.maximum(OIL, DRIP * 0.85)
  # ---- water
  WET = np.zeros(n, np.float32)
  wsrc = [f['pos'] for f in feats if any(h in fname(f) for h in WATER)] + list(ctx.get('water', []))
  for c in wsrc: WET = np.maximum(WET, gauss(P, c, 0.25))   # splash round a tub or bowl, not the whole machine
  wt = np.nonzero(CLS == CL['water'])[0]
  if len(wt):
    from scipy.spatial import cKDTree
    smp = P[wt[rng.choice(len(wt), min(len(wt), 20000), replace=False)]]; dw, _ = cKDTree(smp).query(P, k=1, distance_upper_bound=1.5)
    wz = float(smp[:, 2].max()); WET = np.maximum(WET, np.exp(-np.minimum(dw, 1.5) / 0.12) * np.where(P[:, 2] < wz + 0.05, 1.0, 0.35))
    for mv in movers:   # a wheel that dips into the water carries it all the way round: the whole wheel stays soaked
      big = [r_ for r_ in (mv.get('regions') or []) if 'cyl' in r_]
      if mv.get('motion') != 'rotate' or not big: continue
      big = max(big, key=lambda r_: r_['r']); R = float(big['r']); ax = np.array(mv['axis'], np.float32); pv = np.array(mv['pivot'], np.float32)
      if R < 0.8 or pv[2] - R > wz + 0.05 or np.hypot(*(smp[:, :2] - pv[None, :2]).T).min() > R + 0.5: continue
      sv = (P - pv) @ ax; rad = np.linalg.norm((P - pv) - sv[:, None] * ax[None, :], axis=1); s0, s1 = sorted(float((np.array(e, np.float32) - pv) @ ax) for e in big['cyl'])
      WET = np.maximum(WET, (1 - ss(rad, R + 0.02, R + 0.1)) * ss(sv, s0 - 0.1, s0 - 0.02) * (1 - ss(sv, s1 + 0.02, s1 + 0.1)) * 0.95)
  WET = np.clip(WET * (0.3 + 1.0 * noise(P, 0.35, seed + 41, 4)), 0, 1)
  if not indoor:   # damp drawn up from the ground to a wandering tide line (crisp top edge), rain on ledges and in joints
    hline = np.where(isc('stone', 'brick') > 0, 0.08 + 0.3 * noise(P, 0.45, seed + 43, 3), 0.03 + 0.12 * noise(P, 0.45, seed + 43, 3))   # masonry wicks damp far higher than timber or iron
    WET = np.maximum(WET, ss(hline - (P[:, 2] - z0), -0.015, 0.03) * (0.75 + 0.25 * noise(P, 0.1, seed + 44, 3)))
    WET = np.maximum(WET, up * cav * 0.9 * noise(P, 0.2, seed + 45, 3))
  # ---- soot
  SOOT = np.zeros(n, np.float32)
  fsrc = [f['pos'] for f in feats if any(h in fname(f) for h in FIRE)] + list(ctx.get('fire', []))
  for c in fsrc:
    d = P - np.array(c, np.float32)[None, :]; dzu = np.where(d[:, 2] > 0, d[:, 2] * 0.4, d[:, 2] * 2.5)
    SOOT = np.maximum(SOOT, np.exp(-(np.hypot(d[:, 0], d[:, 1]) ** 2 + dzu ** 2) / 0.4 ** 2))
  st = np.nonzero(CLS == CL['sooty'])[0]
  if len(st):
    from scipy.spatial import cKDTree
    smp = P[st[rng.choice(len(st), min(len(st), 20000), replace=False)]]; ds_, _ = cKDTree(smp).query(P, k=1, distance_upper_bound=0.8)
    SOOT = np.maximum(SOOT, np.exp(-np.minimum(ds_, 0.8) / 0.12) * 0.75)
  SOOT = np.clip(SOOT * (0.55 + 0.9 * noise(P, 0.25, seed + 51, 4)), 0, 1)
  # ---- dust, mud, edges, sun-greying, patina
  DUST = (cav * (0.35 + 0.65 * up) if indoor else up * ss(up, 0.85, 0.98) * cav * 0.5) * ss(noise(P, 0.3, seed + 61, 4), 0.25, 0.65)
  hz = P[:, 2] - z0   # mud: a dirty band at the foot, rain-splash speckles thinning out up to ~0.5 m
  MUD = (0.0 if indoor else 1.0) * np.maximum(ss(0.1 - hz, -0.04, 0.04) * ss(noise(P, 0.15, seed + 71, 4), 0.25, 0.55),
                                              (1 - ss(hz, 0.0, 0.5)) * ss(noise(P, 0.018, seed + 72, 2), 0.6, 0.68) * 0.9)
  EDGE = ss(PT, 0.52, 0.6) * ss(noise(P, 0.08, seed + 81, 3), 0.3, 0.55)
  RUB = np.clip(np.maximum(POL, ROPE), 0, 1); clean = 1 - 0.85 * np.maximum(RUB, FT * 0.5)   # what rubs is kept clean
  DUST *= clean; MUD *= clean; SOOT *= (1 - 0.6 * RUB)
  POL, ROPE, FT, OIL, WET, SOOT, DUST, MUD, EDGE = [np.clip(a * k, 0, 1).astype(np.float32) for a in (POL, ROPE, FT, OIL, WET, SOOT, DUST, MUD, EDGE)]
  Mm = np.ones(n, np.float32); Ma = np.zeros(n, np.float32); GL = np.zeros(n, np.float32)
  def mix(C, mask, col, a): a = (a * mask)[:, None]; return C * (1 - a) + np.array(col, np.float32)[None, :] * a
  wood, stone, iron, paint, cu, fib, lea, brick = isc('wood'), isc('stone', 'other'), isc('iron'), isc('paint'), isc('copper'), isc('fibre'), isc('leather'), isc('brick', 'sooty')
  n1 = noise(P, 0.12, seed + 91, 4); n2 = noise(P, 0.04, seed + 92, 3); lum = lambda C: (C @ np.array([0.2126, 0.7152, 0.0722], np.float32))[:, None]
  C = mix(C, 1, (0.20, 0.175, 0.14), DUST * 0.75); Rg = Rg * (1 - DUST) + 0.92 * DUST; Mm *= (1 - 0.8 * DUST)
  C = mix(C, 1, (0.075, 0.058, 0.04), MUD * 0.85); Rg = Rg * (1 - MUD) + 0.9 * MUD; Mm *= (1 - 0.9 * MUD)
  # water, by material
  C = C * (1 - 0.6 * WET * wood)[:, None]; C = mix(C, wood, (0.045, 0.06, 0.03), WET * ss(n1, 0.4, 0.7) * 0.6)
  Rg = np.where(wood > 0, Rg * (1 - 0.5 * WET) + 0.92 * 0.5 * WET, Rg)
  C = C * (1 - 0.45 * WET * (stone + brick))[:, None]; C = mix(C, stone + brick, (0.04, 0.058, 0.028), WET * ss(n1, 0.45, 0.75) * (P[:, 2] - z0 < 0.8) * 0.65)
  rstreak = ss(streak, 0.5, 0.72) * side * (0.0 if indoor else 0.6)
  # rust needs water: indoors only a little at worn edges; on paint only where it chipped (never a blotch on a dry painted flat)
  RU = np.clip(np.maximum(WET * ss(n1, 0.3, 0.6), rstreak * 0.7) + EDGE * (0.15 if indoor else 0.4) + DUST * (0.0 if indoor else 0.12), 0, 1) * np.clip(iron + 0.5 * paint, 0, 1)
  rust = np.where((n2 > 0.5)[:, None], np.array((0.20, 0.075, 0.028), np.float32)[None, :], np.array((0.085, 0.035, 0.016), np.float32)[None, :])
  a_ = (RU * 0.85)[:, None]; C = C * (1 - a_) + rust * a_; Rg = Rg * (1 - RU) + 0.88 * RU; Mm *= (1 - 0.9 * RU)
  C = mix(C, cu, (0.10, 0.20, 0.15), WET * ss(n1, 0.35, 0.65) * 0.75)   # verdigris
  C = C * (1 - 0.25 * WET * (fib + lea))[:, None]
  C = mix(C, 1, (0.016, 0.014, 0.012), SOOT * 0.92); Rg = Rg * (1 - SOOT) + 0.95 * SOOT; Mm *= (1 - 0.85 * SOOT)
  core = ss(OIL, 0.45, 0.85); rim = np.clip(OIL - core, 0, 1)   # oil: black and wet-glossy at the core, dust-caked round it
  C = mix(C, 1, (0.02, 0.016, 0.01), OIL * 0.9); Rg = Rg * (1 - core) + 0.32 * core; Rg = Rg * (1 - rim) + 0.72 * rim; GL = np.maximum(GL, core * 0.8)
  # worn edges (by material; weathering.py lightens edges in general)
  chip = EDGE * paint * ss(n2, 0.5, 0.65); C = mix(C, 1, (0.05, 0.045, 0.04), chip * 0.9); Ma = np.maximum(Ma, chip * 0.8)
  C = mix(C, iron, (0.16, 0.155, 0.15), EDGE * (1 - RU) * 0.55)
  # feet: abraded, paler and matt in the middle of the tread
  C = mix(C, wood + stone + brick, (0.16, 0.135, 0.105), FT * 0.55); Rg = Rg * (1 - FT * 0.5) + 0.75 * FT * 0.5
  # polish and rope wear, last: smooth, grain filled with hand grease (darker, warmer, glossy); bare iron and brass bright
  PW = np.maximum(POL, ROPE * 0.85)
  C = np.where((wood + lea + fib > 0)[:, None], C * (1 - 0.58 * PW)[:, None] * (1 + PW[:, None] * np.array([0.12, 0.0, -0.2], np.float32)[None, :]), C)
  C = mix(C, iron, (0.29, 0.28, 0.265), PW * 0.7)   # hand-worn iron: dark steel showing through, not chrome; Ma = np.maximum(Ma, PW * iron)
  pp = PW * ss(PW, 0.35, 0.75) * paint; C = mix(C, 1, (0.27, 0.26, 0.245), pp); Ma = np.maximum(Ma, pp)
  C = mix(C, cu, (0.62, 0.45, 0.22), PW * 0.75)
  C = C * (1 - 0.15 * PW * (stone + brick))[:, None]
  tgt = np.where(iron + paint + cu > 0, 0.32, 0.4); Rg = Rg * (1 - PW) + tgt * PW; GL = np.maximum(GL, PW)
  st_ = {nm: float(v.mean()) for nm, v in (('polish', POL), ('rope', ROPE), ('feet', FT), ('oil', OIL), ('wet', WET), ('soot', SOOT), ('dust', DUST), ('mud', MUD), ('edge', EDGE), ('rust', RU))}
  st_.update(fire=len(fsrc), water=len(wsrc) + (1 if len(wt) else 0), journals=len(ends))
  return np.clip(C, 0, 1), np.clip(Rg, 0.05, 1), np.clip(Mm, 0, 1), np.clip(Ma, 0, 1), np.clip(GL, 0, 1), st_

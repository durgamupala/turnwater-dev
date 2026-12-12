# Hot particles: flint/steel sparks, campfire embers, grinder sparks, metal-on-stone sparks.
# Physics per particle (SI): gravity, quadratic + Stokes air drag for its real size and density, optional buoyant
# plume carrying it (embers ride the fire's rising air), turbulence; temperature by lumped cooling (radiation
# eps*sigma*T^4 + convection h*(T - Ta)) over its real heat capacity, plus burning (iron sparks oxidise and can
# burst into forks). Colour = blackbody at its temperature (same table as vrender), brightness ~ visible radiance.
# The camera has a shutter: each frame integrates the particle's path over the exposure, so sparks are streaks whose
# length is speed x exposure, exactly as in real footage (judge.py compares).
# Writes the same layout as bake_gas.py: OUT/flip, OUT/shot, OUT/fx_meta.json (+ particles recipe for GPU particles).
#   python make_particles.py EFFECTS.json ID OUT [--quick]
import sys, os, json, math, numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from vrender import blackbody_table, expose
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2]); QUICK = '--quick' in a
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
if QUICK: P.update(E.get('quick', {})); R.update(E.get('quick_render', {}))
rng = np.random.default_rng(P.get('seed', 1209)); os.makedirs(OUT + '/flip', exist_ok=True); os.makedirs(OUT + '/shot', exist_ok=True)
SIG = 5.670e-8; g = 9.81; RHO_AIR = 1.2; MU = 1.8e-5; Ta = 290.0
fps = int(P.get('fps', 25)); n_fr = int(P.get('frames', 32)); shutter = float(P.get('shutter', 0.5))   # 180-degree shutter
sub = int(P.get('substeps', 16)); dt = 1.0 / fps / sub
Ts, BB = blackbody_table(); Yb = BB @ np.array([0.2126, 0.7152, 0.0722]); Tref = P.get('T_ref', 1300.0)
BBn = BB / Yb[np.searchsorted(Ts, Tref)]
def bb(T): i = np.clip((T - Ts[0]) / (Ts[1] - Ts[0]), 0, len(Ts) - 1.001); i0 = i.astype(int); f = (i - i0)[:, None]; return BBn[i0] * (1 - f) + BBn[i0 + 1] * f

# world rule, nothing below ground (owner 11 Dec), judged three independent ways so a fault in any one place shows:
#   state : every particle at birth and after every substep, warm-up and closed shutter included (the old check only
#           saw particles while the shutter was open, so an emitter buried in the ground passed if it fired then)
#   drawn : every streak end the shutter actually draws
#   image : the raw radiance the splat wrote into rows below the ground line (catches projection bugs the
#           positions can't see). An effect with no particle checked fails: a check that saw nothing proves nothing.
GTOL = 0.01
GW = {'n': 0, 'min': math.inf, 'below': 0, 'first': None, 'drawn_min': math.inf, 'img_px': 0}
def ground_watch(where, p, t):
  if not len(p): return
  z = p[:, 2]; GW['n'] += len(z); GW['min'] = min(GW['min'], float(z.min())); b = int((z < -GTOL).sum())
  if b:
    GW['below'] += b
    if GW['first'] is None: GW['first'] = {'where': where, 't_s': round(t, 4), 'z_m': round(float(z.min()), 4)}

def spawn(k, t, S=None):
  # emitter: a burst (strike) or continuous (embers), cone of directions, speed/size distributions from effects.json
  S = S or P['emit']; n = k
  d = np.array(S.get('dir', [0, 0, 1]), float); d /= np.linalg.norm(d)
  # random directions inside a cone around d
  ct = 1 - rng.random(n) * (1 - math.cos(math.radians(S.get('cone_deg', 40)))); st = np.sqrt(1 - ct ** 2); ph = rng.random(n) * 2 * math.pi
  u = np.cross(d, [0, 1, 0] if abs(d[1]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
  dirs = ct[:, None] * d + st[:, None] * (np.cos(ph)[:, None] * u + np.sin(ph)[:, None] * v)
  sp = np.exp(rng.normal(math.log(S['speed']), S.get('speed_sigma', 0.4), n))
  dia = np.exp(rng.normal(math.log(S['dia_m']), S.get('dia_sigma', 0.5), n))
  at = np.array(S.get('at', [0, 0, 0.1]), float); pos = at + rng.normal(0, S.get('spread_m', 0.01), (n, 3))
  if at[2] >= 0: pos[:, 2] = np.abs(pos[:, 2])   # a source on the ground (splash jet) throws from the surface, not from inside it
  if S.get('box'): b = np.array(S['box'], float); pos = b[0] + rng.random((n, 3)) * (b[1] - b[0])     # area emitter (rain from above)
  if S.get('ring_r'):
    # crown: a ring rising from the rim of the cavity, each drop thrown outward-up at elev_deg (splash crowns)
    a = rng.random(n) * 2 * math.pi; el = math.radians(S.get('elev_deg', 60)) + rng.normal(0, math.radians(S.get('cone_deg', 10)), n)
    pos = np.array(S.get('at', [0, 0, 0]), float) + np.stack([np.cos(a), np.sin(a), np.zeros(n)], 1) * S['ring_r']
    dirs = np.stack([np.cos(a) * np.cos(el), np.sin(a) * np.cos(el), np.sin(el)], 1)
  T0 = rng.normal(S['T0'], S.get('T0_sigma', 80), n); ground_watch('birth', pos, t)
  return {'p': pos, 'pp': pos.copy(), 'v': dirs * sp[:, None], 'd': dia, 'T': T0, 'age': np.zeros(n), 'born': np.full(n, t), 'burst': np.zeros(n, bool)}

def plume_vel(p, t):
  # rising air above a fire (McCaffrey-like: fast in the flame, slowing above), swirling with smooth noise
  Pl = P.get('plume')
  if not Pl: return np.zeros_like(p)
  z = np.maximum(p[:, 2], 0.01); r = np.hypot(p[:, 0], p[:, 1]); w = Pl['w_m'] * (1 + z / Pl.get('spread_h', 1.0))
  uz = Pl['u_max'] * np.exp(-(r / w) ** 2) * np.minimum(1.0, (z / Pl.get('accel_h', 0.4)) ** 0.5) * (1 + z / Pl.get('decay_h', 1.5)) ** -0.33
  ph = t * Pl.get('swirl_hz', 1.2) * 2 * math.pi
  ux = Pl.get('swirl', 0.4) * np.sin(z * 4.1 + ph + p[:, 1] * 3) * uz; uy = Pl.get('swirl', 0.4) * np.cos(z * 3.7 + ph * 1.3 + p[:, 0] * 3) * uz
  return np.stack([ux + P.get('wind', 0.0), uy, uz], 1)

def step(S, t):
  S['pp'] = S['p'].copy()
  rho = P.get('rho', 7000.0); cp = P.get('cp', 650.0); eps = P.get('eps', 0.9)
  d = S['d']; m = rho * math.pi / 6 * d ** 3; A = math.pi * d ** 2
  vrel = S['v'] - plume_vel(S['p'], t); sp = np.linalg.norm(vrel, axis=1) + 1e-9
  Re = RHO_AIR * sp * d / MU; Cd = 24 / np.maximum(Re, 1e-3) * (1 + 0.15 * Re ** 0.687)   # Schiller-Naumann sphere drag
  Fd = -0.5 * RHO_AIR * (Cd * (A / 4) * sp)[:, None] * vrel
  acc = Fd / m[:, None] + np.array([0, 0, -g]) + rng.normal(0, P.get('turb', 0.0), S['v'].shape)
  S['v'] = S['v'] + acc * dt; S['p'] = S['p'] + S['v'] * dt
  # heat: oxidation (burning metal sparks) minus radiation + convection (Ranz-Marshall Nusselt)
  Nu = 2 + 0.6 * Re ** 0.5 * 0.71 ** (1 / 3); h = Nu * 0.05 / d
  q = -eps * SIG * A * (S['T'] ** 4 - Ta ** 4) - h * A * (S['T'] - Ta) + P.get('burn_w_m2', 0.0) * A * (S['T'] > P.get('burn_above', 1e9)) * np.exp(-S['age'] / P.get('burn_tau', 0.3))
  S['T'] = np.maximum(Ta, S['T'] + q / (m * cp) * dt); S['age'] = S['age'] + dt
  # ground: sparks bounce once and lose most speed
  hit = S['p'][:, 2] < 0
  S['p'][hit, 2] = 0; S['v'][hit] *= np.array([0.3, 0.3, -0.25])
  # carbon bursts (iron sparks fork into smaller ones): real high-carbon steel spark behaviour
  if P.get('burst_rate', 0) > 0:
    b = (~S['burst']) & (rng.random(len(d)) < P['burst_rate'] * dt) & (S['T'] > 1400)
    if b.any():
      S['burst'][b] = True; idx = np.repeat(np.nonzero(b)[0], 4)
      new = {'p': S['p'][idx].copy(), 'pp': S['p'][idx].copy(), 'v': S['v'][idx] * 0.4 + rng.normal(0, 1.2, (len(idx), 3)), 'd': S['d'][idx] * 0.4, 'T': S['T'][idx] + 100,
             'age': S['age'][idx].copy(), 'born': S['born'][idx].copy(), 'burst': np.ones(len(idx), bool)}
      for k in S: S[k] = np.concatenate([S[k], new[k]])
  ground_watch('step', S['p'], t)
  alive = ((S['T'] > P.get('T_dead', 850)) | bool(P.get('lit'))) & (np.abs(S['p'][:, :2]).max(1) < 5)
  if P.get('tile_x'):                     # sheet effects (rain) wrap sideways so the card tiles across the sky
    w = P['view_m'][0]; S['p'][:, 0] = (S['p'][:, 0] + w / 2) % w - w / 2
  if P.get('lit'): alive &= ~hit          # water drops end at the ground (the splash is its own effect)
  for k in S: S[k] = S[k][alive]

# camera: ortho front view for the flipbook, same view for the shot over a backplate
ext = P.get('view_m', [1.0, 1.0]); base_z = P.get('view_z0', 0.0); res = int(R.get('cell', 256)); Wp = res; Hp = int(res * ext[1] / ext[0])
def splat(img, p0, p1, rad):
  if len(p0): GW['drawn_min'] = min(GW['drawn_min'], float(p0[:, 2].min()), float(p1[:, 2].min()))   # world rule: nothing drawn below ground
  # draw the exposure path p0->p1 (x,z in metres) as a line of radiance; brightness divided over the path length
  x0 = (p0[:, 0] / ext[0] + 0.5) * Wp; y0 = (1 - (p0[:, 2] - base_z) / ext[1]) * Hp; x1 = (p1[:, 0] / ext[0] + 0.5) * Wp; y1 = (1 - (p1[:, 2] - base_z) / ext[1]) * Hp
  x0 = np.where(np.abs(x1 - x0) > Wp / 2, x1, x0); y0 = np.where(x0 == x1, np.where(np.abs(x1 - x0) > 0, y1, y0), y0)   # wrapped: no streak across the card
  L = np.maximum(np.hypot(x1 - x0, y1 - y0), 1.0); ns = np.ceil(L).astype(int)
  for i in range(len(x0)):
    tt = np.linspace(0, 1, ns[i] + 1); xs = (x0[i] + (x1[i] - x0[i]) * tt).astype(int); ys = (y0[i] + (y1[i] - y0[i]) * tt).astype(int)
    if P.get('tile_x'): xs = xs % Wp                   # a streak leaving one side enters the other (seamless sheet)
    k = (xs >= 0) & (xs < Wp) & (ys >= 0) & (ys < Hp)
    np.add.at(img, (ys[k], xs[k]), rad[i] / (ns[i] + 1))

S = None; frames = []; t = 0.0
ZTOP = base_z + ext[1] * (1 - np.arange(Hp) / Hp); UNDER = ZTOP < -GTOL   # card rows wholly below ground (top edge under it)
def image_watch(img):
  if UNDER.any(): GW['img_px'] += int((img[UNDER].max(-1) > 0).sum())
emit = P['emit']; warm = float(P.get('warm_s', 0.0)); total = int((n_fr / fps + warm) * fps)
# continuous emitters loop EXACTLY: emit only during one period of n_fr frames, simulate until every particle is dead,
# then fold (frame i = sum of frames i, i+n, i+2n ...). The result is periodic by construction, no crossfade pop.
FOLD = bool(emit.get('rate'))
if FOLD: warm = 0.0; total = n_fr + int(P.get('life_s', 4.0) * fps)
for f in range(total):
  img = np.zeros((Hp, Wp, 3), np.float32)
  for s in range(sub):
    # emission: bursts at listed times, or a steady rate
    k = 0
    # gusts: real rain/snow comes in bursts (footage area CV 0.24-0.9, a steady emitter gave 0.03); whole cycles per
    # loop period so the fold stays exact
    gm = 1.0 + emit.get('gust', 0.0) * math.sin(2 * math.pi * emit.get('gust_cycles', 2) * (f + s / sub) / n_fr)
    if emit.get('rate') and (not FOLD or f < n_fr): k = rng.poisson(emit['rate'] * max(gm, 0.0) * dt)
    for em in [emit] + P.get('more_emits', []):
      kk_ = k if em is emit else 0
      for bt in em.get('bursts', []):
        if t - warm <= bt < t - warm + dt: kk_ += int(em['count'])
      if kk_:
        N = spawn(kk_, t, em); S = N if S is None else {kk: np.concatenate([S[kk], N[kk]]) for kk in S}
    if S is not None and len(S['d']):
      step(S, t)
      if s < sub * shutter and f >= int(warm * fps):
        # radiance of a sphere seen from afar ~ projected area x blackbody radiance (pixel-integrated)
        # lit drops: a falling drop is a tiny lens showing a bright, wide patch of sky, so it reads as a pale streak whose
        # brightness follows its cross-section, not its temperature
        rad = (np.array(P['lit_rgb'], np.float32)[None] if P.get('lit') else bb(S['T'])) * (S['d'][:, None] ** 2) * P.get('gain', 4e5) / sub
        splat(img, S['pp'], S['p'], rad)
    t += dt
  image_watch(img)
  if f >= int(warm * fps): frames.append(img)
  # FREEZE still (time power): the same particles at the middle of the clip seen with a ~1/100000 s shutter: no
  # streaks, each drop/spark a crisp point (what high-speed photographs of rain and sparks show)
  if S is not None and f == int(warm * fps) + int(P.get('freeze_at', 0.5) * n_fr) and len(S['d']):
    fz = np.zeros((Hp, Wp, 3), np.float32)
    rad = (np.array(P['lit_rgb'], np.float32)[None] if P.get('lit') else bb(S['T'])) * (S['d'][:, None] ** 2) * P.get('gain', 4e5) * shutter
    splat(fz, S['p'], S['p'], rad); image_watch(fz); FROZEN = fz; FROZEN_STATE = {'p': S['p'].round(4).tolist(), 'd': S['d'].round(6).tolist(), 'T': S['T'].round(1).tolist()}
if FOLD:
  fo = [np.zeros_like(frames[0]) for _ in range(n_fr)]
  for i, fr in enumerate(frames): fo[i % n_fr] += fr
  frames = fo
from scipy.ndimage import gaussian_filter
Y = np.concatenate([(fr @ np.array([0.2126, 0.7152, 0.0722], np.float32)).ravel() for fr in frames])
nz = Y[Y > 0]; EV = float(np.log2(R.get('meter_target', 3.0) / max(np.percentile(nz, R.get('meter_pct', 99.0)), 1e-12))) if nz.size else 0.0
bg = np.array(R.get('backplate_rgb', [0.02, 0.018, 0.016]), np.float32)
for i, fr in enumerate(frames):
  # lens + atmosphere: a little bloom around hot specks (real lenses flare around points this bright)
  fr = fr + gaussian_filter(fr, (R.get('bloom_px', 2.0), R.get('bloom_px', 2.0), 0), mode=('reflect', 'wrap', 'reflect') if P.get('tile_x') else 'reflect') * R.get('bloom', 0.6)   # tiling sheets: glare wraps too
  disp = expose(fr, EV, 1.0, R.get('crosstalk', 0.0)).astype(np.float32); al = np.clip(disp.max(-1) * R.get('alpha_gain', 1.2), 0, 1)   # water drops: mostly see-through
  Image.fromarray((np.dstack([disp, al]) * 255).astype(np.uint8), 'RGBA').save('%s/flip/%04d.png' % (OUT, i))
  Image.fromarray((np.clip(disp + (1 - al)[..., None] * bg, 0, 1) * 255).astype(np.uint8)).save('%s/shot/%04d.png' % (OUT, i))
if 'FROZEN' in globals():
  fz = FROZEN + gaussian_filter(FROZEN, (0.6, 0.6, 0)) * 0.6
  d_ = expose(fz, EV - 0.5, 1.0, R.get('crosstalk', 0.0)).astype(np.float32); al = np.clip(d_.max(-1) * 1.2, 0, 1)
  os.makedirs(OUT + '/game', exist_ok=True)
  Image.fromarray((np.dstack([d_, al]) * 255).astype(np.uint8), 'RGBA').save('%s/game/%s_frozen.png' % (OUT, ID))
  json.dump(FROZEN_STATE, open('%s/game/%s_frozen_state.json' % (OUT, ID), 'w'))
recipe = {'emit': emit, 'rho': P.get('rho'), 'cp': P.get('cp'), 'T_dead': P.get('T_dead', 850), 'burst_rate': P.get('burst_rate', 0),
          'drag': 'Schiller-Naumann sphere', 'cooling': 'eps*sigma*T^4 + Ranz-Marshall convection', 'colour': 'blackbody(T)', 'plume': P.get('plume')}
lo = min(GW['min'], GW['drawn_min'])
solids = {'min_z_m': round(lo, 4) if GW['n'] else None, 'drawn_min_z_m': round(GW['drawn_min'], 4) if GW['drawn_min'] < math.inf else None,
          'checked': GW['n'], 'below': GW['below'], 'first_below': GW['first'], 'image_px_below': GW['img_px'], 'tol_m': GTOL}
solids['pass'] = bool(GW['n'] > 0 and GW['below'] == 0 and lo >= -GTOL and GW['img_px'] == 0)
if not solids['pass']: print('WORLD_SOLIDS_FAIL', ID, json.dumps(solids), flush=True)
# ground_cut tells atlas.py the card's bottom edge is the ground (so it may touch); true only when the view starts at z=0
meta = {'world': {'solids': solids}, 'tile_x': bool(P.get('tile_x')), 'id': ID, 'kind': E['kind'], 'fps': fps, 'frames': len(frames), 'size_m': ext, 'pivot': 'bottom_centre', 'ground_cut': abs(base_z) < 1e-9,
        'blend': 'additive', 'loop': False, 'loop_exact': FOLD, 'ev': EV, 'particles': recipe, 'sim': P, 'render': R}
json.dump(meta, open(OUT + '/fx_meta.json', 'w'), indent=1); print('PARTICLES_DONE', ID, len(frames), 'frames ev %.1f' % EV, flush=True)

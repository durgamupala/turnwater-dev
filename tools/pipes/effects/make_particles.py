# Hot particles: flint/steel sparks, campfire embers, grinder sparks, metal-on-stone sparks.
# Physics per particle (SI): gravity, quadratic + Stokes air drag for its real size and density, optional buoyant
# plume carrying it (embers ride the fire's rising air), turbulence; temperature by lumped cooling (radiation
# eps*sigma*T^4 + convection h*(T - Ta)) over its real heat capacity, plus burning (iron sparks oxidise and can
# burst into forks). Colour = blackbody at its temperature (same table as vrender), brightness ~ visible radiance.
# The camera has a shutter: each frame integrates the particle's path over the exposure, so sparks are streaks whose
# length is speed x exposure, exactly as in real footage (judge.py compares).
# Writes the same layout as bake_gas.py: OUT/flip, OUT/shot, OUT/fx_meta.json (+ particles recipe for GPU particles).
#   python make_particles.py EFFECTS.json ID OUT [--quick]
import sys, os, json, math, copy, numpy as np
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

# loop rule (12 Dec): a steady emitter folded into a loop claimed loop_exact without looking. Now it is MEASURED:
#   pops   : light that leaves or enters the loop with no birth and no natural end (cooled below T_dead, a lit drop
#            reaching the ground). The fold drops every particle still alive when the sim stops, so an effect that does
#            not empty out loses them mid-loop (pop-out); particles born before recording starts appear from nowhere
#            (pop-in); the sim's 5 m bounds can delete a particle still in view. Judged on the display: a pop is
#            invisible only when it cannot change one 8-bit level of the atlas after exposure.
#   series : per loop frame, the emission rate, particles in the card and the light drawn; the seam must look like any
#            other frame (rate: its bend across the seam <= 1.2 x the largest bend elsewhere, it is deterministic;
#            count and light: step <= 1.2 x the 95th-percentile step, the atlas rule for spiky sparse effects)
#   world  : what moves the particles (plume swirl, wind) must repeat with the loop period, or particles from
#            different periods drawn in one frame sway against each other
#   image  : the displayed frame n-1 -> frame 0 step, judged as atlas.py judges it
FOLD = bool(P['emit'].get('rate')); LOOP_T = n_fr / fps
LP = {'rate': [], 'born': [], 'card': []}; POPS = {'kill': [], 'in': None, 'out': None}; LPN = {'out': 0, 'in': 0, 'kill': 0}
def swirl_hz(Pl, mult=1.0):
  hz = float(Pl.get('swirl_hz', 1.2)) * mult
  return max(1, round(hz * LOOP_T)) / LOOP_T if FOLD else hz   # whole swirl cycles per loop, so the plume repeats with it
def rad_of(S):
  if P.get('solid'):
    # opaque chips (stone flakes, grit): what is splatted is COVERAGE, the chip's projected area in pixels spread over the
    # open-shutter substeps, so a resting 1-pixel chip covers its pixel fully and a fast one smears into a faint streak
    pxm = P.get('view_m', [1.0, 1.0])[0] / int(R.get('cell', 256)); n_open = max(1, math.ceil(sub * float(P.get('shutter', 0.5))))
    c = np.minimum(1.0, math.pi / 4 * (S['d'] / pxm) ** 2) / n_open
    return np.repeat(c[:, None], 3, 1).astype(np.float32)
  return (np.array(P['lit_rgb'], np.float32)[None] if P.get('lit') else bb(S['T'])) * (S['d'][:, None] ** 2) * P.get('gain', 4e5) / sub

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
  ph = t * swirl_hz(Pl) * 2 * math.pi; ph2 = t * swirl_hz(Pl, 1.3) * 2 * math.pi   # the cross sway runs 1.3x faster; each snapped on its own
  ux = Pl.get('swirl', 0.4) * np.sin(z * 4.1 + ph + p[:, 1] * 3) * uz; uy = Pl.get('swirl', 0.4) * np.cos(z * 3.7 + ph2 + p[:, 0] * 3) * uz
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
  out = np.abs(S['p'][:, :2]).max(1) >= 5
  alive = ((S['T'] > P.get('T_dead', 850)) | bool(P.get('lit'))) & ~out
  kill = out & in_card(S['p'])            # deleted by the sim's bounds while still in view: a pop, not a natural end
  if kill.any(): POPS['kill'].append((S['p'][kill].copy(), rad_of({k: v[kill] for k, v in S.items()}))); LPN['kill'] += int(kill.sum())
  if P.get('tile_x'):                     # sheet effects (rain) wrap sideways so the card tiles across the sky
    w = P['view_m'][0]; S['p'][:, 0] = (S['p'][:, 0] + w / 2) % w - w / 2
  if P.get('lit') and not P.get('solid'): alive &= ~hit   # water drops end at the ground (the splash is its own effect); stone chips land and stay
  for k in S: S[k] = S[k][alive]

# camera: ortho front view for the flipbook, same view for the shot over a backplate
ext = P.get('view_m', [1.0, 1.0]); base_z = P.get('view_z0', 0.0); res = int(R.get('cell', 256)); Wp = res; Hp = int(res * ext[1] / ext[0])
TILT = math.radians(P.get('view_tilt_deg', 0.0))
def scr_h(p): return p[:, 2] * math.cos(TILT) - p[:, 1] * math.sin(TILT) if TILT else p[:, 2]
def in_card(p):
  h = scr_h(p); inz = (h >= base_z) & (h <= base_z + ext[1])
  return inz if P.get('tile_x') else inz & (np.abs(p[:, 0]) <= ext[0] / 2)
def splat(img, p0, p1, rad, watch=True):
  if len(p0) and watch: GW['drawn_min'] = min(GW['drawn_min'], float(p0[:, 2].min()), float(p1[:, 2].min()))   # world rule: nothing drawn below ground
  # draw the exposure path p0->p1 (x,z in metres) as a line of radiance; brightness divided over the path length
  # view_tilt_deg: camera looks slightly DOWN (debris that lands): screen height = z cos(t) - y sin(t), so chips settled at
  # different depths spread over a band of ground instead of all landing on one row (the flat-line look of a pure side view)
  x0 = (p0[:, 0] / ext[0] + 0.5) * Wp; y0 = (1 - (scr_h(p0) - base_z) / ext[1]) * Hp; x1 = (p1[:, 0] / ext[0] + 0.5) * Wp; y1 = (1 - (scr_h(p1) - base_z) / ext[1]) * Hp
  x0 = np.where(np.abs(x1 - x0) > Wp / 2, x1, x0); y0 = np.where(x0 == x1, np.where(np.abs(x1 - x0) > 0, y1, y0), y0)   # wrapped: no streak across the card
  L = np.maximum(np.hypot(x1 - x0, y1 - y0), 1.0); ns = np.ceil(L).astype(int)
  for i in range(len(x0)):
    tt = np.linspace(0, 1, ns[i] + 1); xs = (x0[i] + (x1[i] - x0[i]) * tt).astype(int); ys = (y0[i] + (y1[i] - y0[i]) * tt).astype(int)
    if P.get('tile_x'): xs = xs % Wp                   # a streak leaving one side enters the other (seamless sheet)
    if P.get('solid'): ys = np.where(ys == Hp, Hp - 1, ys)   # a chip resting exactly on the card's bottom edge lands in the last row (glowing sparks die there as before)
    k = (xs >= 0) & (xs < Wp) & (ys >= 0) & (ys < Hp)
    np.add.at(img, (ys[k], xs[k]), rad[i] / (ns[i] + 1))

S = None; frames = []; t = 0.0
ZTOP = base_z + ext[1] * (1 - np.arange(Hp) / Hp); UNDER = (ZTOP < -GTOL) & (TILT == 0)   # card rows wholly below ground (top edge under it); a tilted view sees the ground plane there, the 3D checks still hold
def image_watch(img):
  if UNDER.any(): GW['img_px'] += int((img[UNDER].max(-1) > 0).sum())
emit = P['emit']; warm = float(P.get('warm_s', 0.0)); total = int((n_fr / fps + warm) * fps)
# continuous emitters loop EXACTLY: emit only during one period of n_fr frames, simulate until every particle is dead,
# then fold (frame i = sum of frames i, i+n, i+2n ...). The result is periodic by construction, no crossfade pop.
FOLD = bool(emit.get('rate'))
if FOLD: warm = 0.0; total = n_fr + int(P.get('life_s', 4.0) * fps)
F_REC = int(warm * fps); T_REC = F_REC / fps
for f in range(total):
  img = np.zeros((Hp, Wp, 3), np.float32); rate_f = 0.0; born_f = 0
  for s in range(sub):
    # emission: bursts at listed times, or a steady rate
    k = 0
    # gusts: real rain/snow comes in bursts (footage area CV 0.24-0.9, a steady emitter gave 0.03); whole cycles per
    # loop period so the fold stays exact
    gm = 1.0 + emit.get('gust', 0.0) * math.sin(2 * math.pi * emit.get('gust_cycles', 2) * (f + s / sub) / n_fr)
    if emit.get('rate') and (not FOLD or f < n_fr): k = rng.poisson(emit['rate'] * max(gm, 0.0) * dt); rate_f += emit['rate'] * max(gm, 0.0) / sub
    for em in [emit] + P.get('more_emits', []):
      kk_ = k if em is emit else 0
      for bt in em.get('bursts', []):
        if t - warm <= bt < t - warm + dt: kk_ += int(em['count'])
      if kk_:
        born_f += kk_; N = spawn(kk_, t, em); S = N if S is None else {kk: np.concatenate([S[kk], N[kk]]) for kk in S}
    if S is not None and len(S['d']):
      step(S, t)
      if s < sub * shutter and f >= int(warm * fps):
        # radiance of a sphere seen from afar ~ projected area x blackbody radiance (pixel-integrated)
        # lit drops: a falling drop is a tiny lens showing a bright, wide patch of sky, so it reads as a pale streak whose
        # brightness follows its cross-section, not its temperature
        rad = rad_of(S)
        splat(img, S['pp'], S['p'], rad)
        if f == F_REC and FOLD:
          old = S['born'] < T_REC - 1e-9    # alive before recording began: in the loop they appear from nowhere
          if old.any():
            if POPS['in'] is None: POPS['in'] = np.zeros_like(img)
            splat(POPS['in'], S['pp'][old], S['p'][old], rad[old], watch=False); LPN['in'] = max(LPN['in'], int(old.sum()))
    t += dt
  image_watch(img)
  if f >= int(warm * fps):
    frames.append(img); LP['rate'].append(rate_f); LP['born'].append(born_f); LP['card'].append(int(in_card(S['p']).sum()) if S is not None else 0)
  # FREEZE still (time power): the same particles at the middle of the clip seen with a ~1/100000 s shutter: no
  # streaks, each drop/spark a crisp point (what high-speed photographs of rain and sparks show)
  if S is not None and f == int(warm * fps) + int(P.get('freeze_at', 0.5) * n_fr) and len(S['d']):
    fz = np.zeros((Hp, Wp, 3), np.float32)
    rad = (np.array(P['lit_rgb'], np.float32)[None] if P.get('lit') else bb(S['T'])) * (S['d'][:, None] ** 2) * P.get('gain', 4e5) * shutter
    splat(fz, S['p'], S['p'], rad); image_watch(fz); FROZEN = fz; FROZEN_STATE = {'p': S['p'].round(4).tolist(), 'd': S['d'].round(6).tolist(), 'T': S['T'].round(1).tolist()}
if FOLD and S is not None and len(S['d']):
  # pop-out: whatever is still alive when the sim stops is cut from the loop. Run ONE more frame of just those
  # particles (no emission) to see the light the loop loses at that moment. The world-rule record is left untouched.
  keep = copy.deepcopy(GW); nk = len(POPS['kill']); POPS['out'] = np.zeros((Hp, Wp, 3), np.float32); LPN['out'] = int(in_card(S['p']).sum())
  for s in range(sub):
    step(S, t)
    if s < sub * shutter and len(S['d']): splat(POPS['out'], S['pp'], S['p'], rad_of(S), watch=False)
    t += dt
  GW.clear(); GW.update(keep); del POPS['kill'][nk:]
if FOLD:
  fo = [np.zeros_like(frames[0]) for _ in range(n_fr)]
  for i, fr in enumerate(frames): fo[i % n_fr] += fr
  frames = fo
  for k in LP:
    v = np.zeros(n_fr)
    for i, x in enumerate(LP[k]): v[i % n_fr] += x
    LP[k] = v
from scipy.ndimage import gaussian_filter
Y = np.concatenate([(fr @ np.array([0.2126, 0.7152, 0.0722], np.float32)).ravel() for fr in frames])
nz = Y[Y > 0]; EV = float(np.log2(R.get('meter_target', 3.0) / max(np.percentile(nz, R.get('meter_pct', 99.0)), 1e-12))) if nz.size else 0.0
bg = np.array(R.get('backplate_rgb', [0.02, 0.018, 0.016]), np.float32)
def display(fr):
  if P.get('solid'):
    # no light of their own: RGB 0, A = coverage; the engine lights them as albedo x scene light (smoke_albedo in fx.json)
    return np.zeros_like(fr), np.clip(fr[..., 0], 0, 1)
  # lens + atmosphere: a little bloom around hot specks (real lenses flare around points this bright)
  fr = fr + gaussian_filter(fr, (R.get('bloom_px', 2.0), R.get('bloom_px', 2.0), 0), mode=('reflect', 'wrap', 'reflect') if P.get('tile_x') else 'reflect') * R.get('bloom', 0.6)   # tiling sheets: glare wraps too
  disp = expose(fr, EV, 1.0, R.get('crosstalk', 0.0)).astype(np.float32); al = np.clip(disp.max(-1) * R.get('alpha_gain', 1.2), 0, 1)   # water drops: mostly see-through
  return disp, al
RGBA = []
for i, fr in enumerate(frames):
  disp, al = display(fr); RGBA.append(np.dstack([disp, al]))
  Image.fromarray((np.dstack([disp, al]) * 255).astype(np.uint8), 'RGBA').save('%s/flip/%04d.png' % (OUT, i))
  lit = np.array(P['lit_rgb'], np.float32) * R.get('shot_light', 0.9) if P.get('solid') else 0.0   # solids: albedo x daylight in the shot
  Image.fromarray((np.clip(disp + al[..., None] * lit + (1 - al)[..., None] * bg, 0, 1) * 255).astype(np.uint8)).save('%s/shot/%04d.png' % (OUT, i))
if 'FROZEN' in globals():
  fz = FROZEN + gaussian_filter(FROZEN, (0.6, 0.6, 0)) * 0.6
  d_ = expose(fz, EV - 0.5, 1.0, R.get('crosstalk', 0.0)).astype(np.float32); al = np.clip(d_.max(-1) * 1.2, 0, 1)
  os.makedirs(OUT + '/game', exist_ok=True)
  Image.fromarray((np.dstack([d_, al]) * 255).astype(np.uint8), 'RGBA').save('%s/game/%s_frozen.png' % (OUT, ID))
  json.dump(FROZEN_STATE, open('%s/game/%s_frozen_state.json' % (OUT, ID), 'w'))
recipe = {'emit': emit, 'rho': P.get('rho'), 'cp': P.get('cp'), 'T_dead': P.get('T_dead', 850), 'burst_rate': P.get('burst_rate', 0),
          'drag': 'Schiller-Naumann sphere', 'cooling': 'eps*sigma*T^4 + Ranz-Marshall convection', 'colour': 'blackbody(T)', 'plume': P.get('plume')}
def levels(img):
  # the most an image moves any 8-bit value of the atlas (RGBA, as written): < 1 level = nothing a player can see
  if img is None: return 0.0
  d, a_ = display(img); return round(float(max(d.max(), a_.max()) * 255), 2)
def seam_rule(x, how):
  # the step across the seam (last loop frame -> first) against the ordinary steps between the other frames.
  # 'bend' (the deterministic emission rate): a smooth periodic rate bends gently everywhere; a jump or a kink at the
  # seam (gusts off whole cycles, a ramp that snaps back) is a spike in the second difference there. A coarse loop
  # (12 frames) can step further per frame than the jump itself, so steps alone can't see it.
  x = np.asarray(x, float); fl = 1e-6 * max(float(np.abs(x).mean()), 1e-12)   # an exactly constant series has no steps at all
  if how == 'bend':
    d2 = np.abs(np.roll(x, -1) - 2 * x + np.roll(x, 1)); seam = float(max(d2[0], d2[-1])); ref = float(d2[1:-1].max()) if len(x) > 3 else 0.0
  else:
    st = np.abs(np.diff(x)); seam = float(abs(x[0] - x[-1])); ref = float(np.percentile(st, 95)) if len(st) else 0.0
  return {'seam': round(seam, 6), 'ref_step': round(ref, 6), 'rule': how, 'ratio': round(seam / max(ref, fl), 2), 'pass': bool(seam <= 1.2 * ref + fl)}
loop_check = None
if FOLD:
  kill = None
  if POPS['kill']:
    kill = np.zeros((Hp, Wp, 3), np.float32)
    for pk, rk in POPS['kill']: splat(kill, pk, pk, rk * sub * shutter, watch=False)   # drawn where it was deleted, for a whole shutter
  pops = {'out': {'particles': LPN['out'], 'levels': levels(POPS['out'])}, 'in': {'particles': LPN['in'], 'levels': levels(POPS['in'])},
          'bounds_kill': {'particles': LPN['kill'], 'levels': levels(kill)}}
  for v in pops.values(): v['pass'] = bool(v['levels'] < 1.0)
  light = [float((fr @ np.array([0.2126, 0.7152, 0.0722], np.float32)).sum()) for fr in frames]
  series = {'rate': seam_rule(LP['rate'], 'bend'), 'card': seam_rule(LP['card'], 'p95'), 'light': seam_rule(light, 'p95')}
  img_steps = [float(np.abs(RGBA[i + 1] - RGBA[i]).mean()) for i in range(len(RGBA) - 1)]
  img_seam = float(np.abs(RGBA[0] - RGBA[-1]).mean()); img_ref = float(np.percentile(img_steps, 95)) if img_steps else 0.0
  image = {'seam': round(img_seam, 5), 'ref_step': round(img_ref, 5), 'ratio': round(img_seam / max(img_ref, 1e-9), 2), 'pass': bool(img_seam <= 1.2 * img_ref + 1e-9)}
  # world: the plume (and wind) sampled over the card at 16 times in one period must equal itself one period later
  zz, xx = np.meshgrid(np.linspace(base_z, base_z + ext[1], 9), np.linspace(-ext[0] / 2, ext[0] / 2, 9), indexing='ij')
  pr = np.stack([xx.ravel(), np.zeros(xx.size), zz.ravel()], 1); dv = 0.0; vmax = 0.0
  for tk in np.arange(16) * LOOP_T / 16:
    u0 = plume_vel(pr, tk); u1 = plume_vel(pr, tk + LOOP_T); dv = max(dv, float(np.abs(u1 - u0).max())); vmax = max(vmax, float(np.abs(u0).max()))
  world = {'max_diff_m_s': round(dv, 5), 'max_speed_m_s': round(vmax, 4), 'pass': bool(dv <= 0.01 * vmax + 1e-9)}
  if P.get('plume'): world['swirl_hz'] = [round(swirl_hz(P['plume']), 4), round(swirl_hz(P['plume'], 1.3), 4)]
  loop_check = {'period_s': round(LOOP_T, 4), 'frames': n_fr, 'pops': pops, 'series': series, 'image': image, 'world': world,
                'births': [int(b) for b in LP['born']], 'card_count': [int(c) for c in LP['card']]}
  loop_check['pass'] = bool(all(v['pass'] for v in pops.values()) and all(v['pass'] for v in series.values()) and image['pass'] and world['pass'])
  if not loop_check['pass']: print('LOOP_FAIL', ID, json.dumps({k: loop_check[k] for k in ('pops', 'series', 'image', 'world')}), flush=True)
lo = min(GW['min'], GW['drawn_min'])
solids = {'min_z_m': round(lo, 4) if GW['n'] else None, 'drawn_min_z_m': round(GW['drawn_min'], 4) if GW['drawn_min'] < math.inf else None,
          'checked': GW['n'], 'below': GW['below'], 'first_below': GW['first'], 'image_px_below': GW['img_px'], 'tol_m': GTOL}
solids['pass'] = bool(GW['n'] > 0 and GW['below'] == 0 and lo >= -GTOL and GW['img_px'] == 0)
if not solids['pass']: print('WORLD_SOLIDS_FAIL', ID, json.dumps(solids), flush=True)
# ground_cut tells atlas.py the card's bottom edge is the ground (so it may touch); true only when the view starts at z=0
meta = {'world': {'solids': solids}, 'solid': bool(P.get('solid')), 'smoke_albedo': float(np.mean(P['lit_rgb'])) if P.get('solid') else None, 'tile_x': bool(P.get('tile_x')), 'id': ID, 'kind': E['kind'], 'fps': fps, 'frames': len(frames), 'size_m': ext, 'pivot': 'bottom_centre', 'ground_cut': abs(base_z) < 1e-9,
        'blend': 'alpha' if P.get('solid') else 'additive', 'loop': False, 'loop_exact': bool(loop_check and loop_check['pass']), 'loop_check': loop_check, 'ev': EV, 'particles': recipe, 'sim': P, 'render': R}
json.dump(meta, open(OUT + '/fx_meta.json', 'w'), indent=1); print('PARTICLES_DONE', ID, len(frames), 'frames ev %.1f' % EV, flush=True)

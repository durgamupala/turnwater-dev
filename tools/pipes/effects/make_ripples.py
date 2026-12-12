# Ripples on still water (stone drop rings, rain on a pond) from the real dispersion of water waves, solved exactly in
# Fourier space on a periodic patch (so the result TILES both ways):
#   omega(k)^2 = g k + (sigma / rho) k^3      deep water, gravity + capillary (sigma 0.072 N/m)
# capillary ripples run fast and short ahead, gravity waves slow and long behind: the ring pattern real photos show.
# Each drop is a Gaussian dent at its time and place; height h(x, t) = sum over drops of the dent's spectrum carried by
# cos(omega t) with viscous damping exp(-2 nu k^2 t). Output for the game: a NORMAL-map flipbook (RG = slope, B = up,
# A = 1) plus height, and a shot: the normals reflecting a sky gradient with Fresnel (water over a dark bed), judged
# against real footage of ripples / rain on a pond.
#   python make_ripples.py EFFECTS.json ID OUT
import sys, os, json, math, numpy as np
from PIL import Image
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2])
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
rng = np.random.default_rng(P.get('seed', 1209))
for d in ('flip', 'shot', 'game'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
N = int(P.get('n', 256)); Lm = float(P.get('patch_m', 0.6)); dx = Lm / N; fps = int(P.get('fps', 25)); n_fr = int(P.get('frames', 32))
g, sig, rho, nu = 9.81, 0.072, 1000.0, 1.0e-6 * P.get('visc_boost', 20)   # boost: real ripples also lose energy to surfactant films
k1 = 2 * np.pi * np.fft.fftfreq(N, dx); KX, KY = np.meshgrid(k1, k1); K = np.hypot(KX, KY); W = np.sqrt(g * K + sig / rho * K ** 3)
drops = []
if P.get('mode') == 'rain':
  # rain: drops at random places and times, a Poisson rate per m2; looped exactly by repeating with the period
  rate = P.get('rate_m2_s', 400) * Lm * Lm; T = n_fr / fps
  for _ in range(rng.poisson(rate * T)): drops.append((rng.random() * Lm, rng.random() * Lm, rng.random() * T, P.get('dent_m', 0.004), P.get('dent_h', 0.0008)))
else:
  drops.append((Lm / 2, Lm / 2, 0.0, P.get('dent_m', 0.02), P.get('dent_h', 0.006)))
RAIN = P.get('mode') == 'rain'; T_LOOP = n_fr / fps
# rain loops by repeating its drops every period, so the loop is exact only if EVERY earlier period still ringing is in
# the sum. It summed 2: the first period left out is exactly the jump from the last frame into the first, and long
# waves barely damp (nu k^2 ~ 0), so rain_on_pond still jumped 1.5 normal levels with 12 periods summed (measured).
# Fix: the whole past in closed form, per wave number: sum_m cos(w (a + m T)) e^(-G (a + m T))
#   = Re[ e^((i w - G) a) / (1 - e^((i w - G) T)) ],   a = (t - t0) mod T
# On a periodic patch the long waves can't leave, so repeating drops would pump them up without end; in a real pond a
# ring crosses the patch and runs on into the rest of the water. That loss is G_leak = c_g(k) / patch (sim.leak, 1 =
# one crossing); the mean level (k = 0) is not a wave and is left out.
CG = np.where(K > 0, (g + 3 * sig / rho * K ** 2) / (2 * np.maximum(W, 1e-9)), 0.0)
GAM = 2 * nu * K ** 2 + (float(P.get('leak', 1.0)) * CG / Lm if RAIN else 0.0)
def spec_of(x0, y0, r, h0): return h0 * (2 * np.pi * r * r / (dx * dx)) * np.exp(-0.5 * (K * r) ** 2) * np.exp(-1j * (KX * x0 + KY * y0)) / (N * N)
def periodic(age):
  z = np.exp((1j * W - GAM) * T_LOOP); f = np.real(np.exp((1j * W - GAM) * age) / np.where(K > 0, 1 - z, 1.0)); f[K == 0] = 0.0; return f
def height(t):
  H = np.zeros((N, N), complex)
  for (x0, y0, t0, r, h0) in drops:
    if RAIN: H += spec_of(x0, y0, r, h0) * periodic((t - t0) % T_LOOP)
    elif t >= t0: H += spec_of(x0, y0, r, h0) * np.cos(W * (t - t0)) * np.exp(-GAM * (t - t0))
  return np.real(np.fft.ifft2(H * N * N))
def normals(h):
  gy, gx = np.gradient(h, dx); nz = 1 / np.sqrt(1 + gx * gx + gy * gy); return np.stack([-gx * nz, -gy * nz, nz], -1)
def levels(a, b): return float(np.abs(a - b).max() * 127.5)   # normals are stored as n * 0.5 + 0.5 in 8 bits
VIEW = float(R.get('view_deg', 20))
ENV = None
if R.get('env_hdri'):
  sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import backplate
  ENV = backplate._equirect(R['env_hdri']) ** 2.2   # tonemapped sRGB photo -> linear
sky_top = np.array(R.get('sky_top', [0.45, 0.55, 0.7])); sky_hor = np.array(R.get('sky_hor', [0.8, 0.82, 0.85])); bed = np.array(R.get('bed', [0.05, 0.06, 0.05]))
NR = []
for i in range(n_fr):
  h = height(i / fps); nrm = normals(h); NR.append(nrm)
  Image.fromarray((np.clip(nrm * 0.5 + 0.5, 0, 1) * 255).astype(np.uint8)).save('%s/flip/%04d.png' % (OUT, i))
  # shot: camera looks down at 35 deg; reflection of the sky by the tilted normal, Schlick Fresnel, bed beneath
  # perspective camera (fov), pitched down VIEW deg: far rows reflect the bank/horizon, near rows the sky above,
  # which is what every real pond shot shows; an ortho view mirrored one sky point everywhere (flat grey)
  Hh, Ww = nrm.shape[:2]; fv = math.tan(math.radians(R.get('fov_deg', 50)) / 2); pa = math.radians(VIEW)
  sx = (np.arange(Ww) / (Ww - 1) * 2 - 1)[None, :] * fv; sy = (np.arange(Hh) / (Hh - 1) * 2 - 1)[:, None] * fv * Hh / Ww
  # camera forward f = (0, cos, -sin) [looking +y, down]; screen up u = (0, sin, cos); row 0 = far (top of frame)
  vx = np.broadcast_to(sx, (Hh, Ww)); vy = math.cos(pa) + 0 * vx - sy * -math.sin(pa) * 0 + (-sy) * math.sin(pa)
  vz = -math.sin(pa) + (-sy) * math.cos(pa) + 0 * vx
  v = np.stack([vx, -np.abs(vy) * 0 + vy, vz], -1); v = v / np.linalg.norm(v, axis=-1, keepdims=True)
  v = v * np.array([1, -1, 1])   # rays travel away from the camera (the old convention: v points along -y)
  d = v - 2 * (nrm * v).sum(-1, keepdims=True) * nrm
  # what the surface mirrors: bright sky above a dark far bank (tree line). Ripples show in real footage mostly as
  # the bank's edge wobbling in the reflection, so the environment needs that edge, not a smooth gradient
  if ENV is not None:
    # a REAL environment (Poly Haven lakeside photo, CC0): the reflected ray looks it up, as the game's water shader
    # samples its sky probe. The synthetic gradient + bank read as a render (CLIP realness z -3.7)
    lon = np.arctan2(d[..., 0], d[..., 1]) + math.radians(R.get('env_yaw', 0)); lat = np.arcsin(np.clip(d[..., 2], -1, 1))
    eh, ew = ENV.shape[:2]; u = ((lon / (2 * math.pi) + 0.5) % 1) * (ew - 1); vv = np.clip((0.5 - lat / math.pi) * (eh - 1), 0, eh - 1)
    sky = ENV[vv.astype(int), u.astype(int)]
  else:
    up = np.clip(d[..., 2], 0, 1)[..., None]; sky = sky_hor * (1 - up) + sky_top * up
    bank = np.clip((R.get('bank_elev', 0.22) - d[..., 2]) / 0.02, 0, 1)[..., None]; sky = sky * (1 - bank) + np.array(R.get('bank', [0.04, 0.05, 0.03])) * bank
  ct = np.clip(-(nrm * v).sum(-1), 0, 1)[..., None]; F = 0.02 + 0.98 * (1 - ct) ** 5
  col = sky * F + bed * (1 - F)
  # foreshorten to the 35-degree view (rows squeezed) like footage of a pond surface
  im = Image.fromarray((np.clip(col ** (1 / 2.2), 0, 1) * 255).astype(np.uint8)).resize((N, int(N * math.sin(math.radians(VIEW)))), Image.LANCZOS)
  im.save('%s/shot/%04d.png' % (OUT, i))
loop_check = None
if RAIN:
  # MEASURED, not assumed: the field the sim makes one period on (what must follow the last frame) against frame 0,
  # as stored normal levels (< 1 level = nothing to see) and height, and the last -> first step against the ordinary
  # frame steps (atlas rule, 1.2 x p95)
  h0_ = height(0.0); hT = height(T_LOOP)
  steps = [float(np.abs(NR[i + 1] - NR[i]).mean()) for i in range(n_fr - 1)]; seam = float(np.abs(NR[0] - NR[-1]).mean())
  ref = float(np.percentile(steps, 95)) if steps else 0.0
  cont = {'levels_max': round(levels(normals(hT), NR[0]), 4), 'height_m_max': float('%.3g' % float(np.abs(hT - h0_).max())), 'height_m_range': float('%.3g' % float(np.ptp(h0_)))}
  cont['pass'] = bool(cont['levels_max'] < 1.0)
  image = {'seam': round(seam, 6), 'ref_step': round(ref, 6), 'ratio': round(seam / max(ref, 1e-12), 2), 'pass': bool(seam <= 1.2 * ref + 1e-9)}
  loop_check = {'period_s': round(T_LOOP, 4), 'frames': n_fr, 'continuation': cont, 'image': image, 'pass': bool(cont['pass'] and image['pass'])}
  if not loop_check['pass']: print('LOOP_FAIL', ID, json.dumps(loop_check), flush=True)
meta = {'id': ID, 'kind': 'splash' if P.get('mode') != 'rain' else 'rain', 'fps': fps, 'frames': n_fr, 'size_m': [Lm, Lm], 'pivot': 'centre', 'tile_x': True, 'tile_y': True,
        'blend': 'normal_map', 'loop': False, 'loop_exact': bool(loop_check and loop_check['pass']), 'loop_check': loop_check, 'drops': len(drops), 'dispersion': 'omega^2 = g k + sigma/rho k^3', 'sim': P, 'render': R}
json.dump(meta, open(os.path.join(OUT, 'fx_meta.json'), 'w'), indent=1); print('RIPPLES_DONE', ID, len(drops), 'drops', flush=True)

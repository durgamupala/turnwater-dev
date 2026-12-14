# Bake a gas effect with our solver (fluid.py) and render it (vrender.py):
#   OUT/flip/NNNN.png  straight RGBA flipbook frames (sRGB emission+scatter in RGB, coverage in A) for atlas.py
#   OUT/shot/NNNN.png  the same frames as a camera sees them over the effect's dark backplate (for measure.py)
#   OUT/fx_meta.json
#   python bake_gas.py EFFECTS.json ID OUT [--quick]      (torch: CUDA when available)
import sys, os, json, time, numpy as np, torch
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fluid import Gas
from vrender import Cam, expose
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2]); QUICK = '--quick' in a
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
if QUICK: P.update(E.get('quick', {})); R.update(E.get('quick_render', {}))
dev = 'cuda' if torch.cuda.is_available() else 'cpu'; torch.set_grad_enabled(False)
os.makedirs(OUT + '/flip', exist_ok=True); os.makedirs(OUT + '/shot', exist_ok=True)
g = Gas(P, dev, P.get('seed', 1209)); cam = Cam(R, dev); fps = int(P.get('fps', 25)); n = int(P.get('frames', 64))
ev = float(R.get('ev', 0.0)); cell = int(R.get('cell', 256)); t0 = time.time(); stats = []
bg = np.array(R.get('backplate_rgb', [0.02, 0.018, 0.016]), np.float32)
FR = []; PH = []; TW = []; LOST = []
LW = torch.tensor([0.2126, 0.7152, 0.0722], device=dev)
def frame(i, s):
  rgb, al = cam.render_ortho(s); FR.append((rgb, al))
  # emission-weighted soot temperature (what colour the glow has) and the smoke the domain has cut off so far
  Ev = (cam.bb(s.T) @ LW) * s.smoke; et = float(Ev.sum()); TW.append(float((Ev * s.T).sum()) / et if et > 0 else float('nan'))
  LOST.append((s.made, s.lost_side, s.lost_top, float(s.smoke.sum())))
  # physics record: heat release (burn rate x heat x air rho cp x cell volume) and luminous flame height per frame
  fl = s.flame * (s.T > 900); prof = fl.sum((1, 2)); zs = torch.nonzero(prof > prof.max() * 0.05)
  PH.append({'Q_kW': float(s.flame.sum()) * P.get('heat', 900.0) * 1.2 * 1005 * s.dx ** 3 / 1000, 'L_m': (float(zs.max()) + 1) * s.dx if len(zs) and float(prof.max()) > 0 else 0.0})
  stats.append({'umax': float(s.u.abs().max()), 'Tmax': float(s.T.max()), 'smoke': float(s.smoke.sum()), 'alpha_max': float(al.max())})
  if i % 10 == 0: print('frame', i, 'umax %.2f Tmax %.0f t %.1fs' % (stats[-1]['umax'], stats[-1]['Tmax'], time.time() - t0), flush=True)
cam.P['ambient_rgb'] = [0.0, 0.0, 0.0]
g.run(n / fps, fps, frame, warm=float(P.get('warm_s', 3.0)))
# meter like a camera over the whole clip: the brightest ~0.3% of all frames lands at target (cores clip, as in footage)
Ys = np.concatenate([(f[0] @ np.array([0.2126, 0.7152, 0.0722], np.float32)).ravel() for f in FR])
EV = ev + (float(np.log2(R.get('meter_target', 2.5) / max(float(np.percentile(Ys, R.get('meter_pct', 99.7))), 1e-9))) if R.get('auto_ev', True) else 0.0)
print('EXPOSURE ev %.2f' % EV, flush=True)
# ambient (sky/scene) light scattered by the smoke, in display-linear units the camera should see; added as its own
# term so it does not depend on the fire's absolute brightness
amb = np.array(R.get('ambient_display', [0.004, 0.004, 0.005]), np.float32) * R.get('albedo', 0.35) * np.array(R.get('tint', [1, 1, 1]), np.float32)
# soft window: the sim domain is finite, so smoke leaving the top/sides fades out over the last cells (in game the plume
# continues as the separate rising-smoke effect); without it the card shows a hard square edge (atlas edge_leak gate)
H0, W0 = FR[0][1].shape
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from backplate import resize_premult
def ramp(n, k):
  r = np.ones(n, np.float32); m = max(1, int(n * k)); t = np.linspace(0, 1, m, dtype=np.float32); r[:m] = t * t * (3 - 2 * t); return r
win = np.outer(ramp(H0, R.get('fade_top', 0.25)), ramp(W0, R.get('fade_side', 0.12)) * ramp(W0, R.get('fade_side', 0.12))[::-1])
GL = []; GRG = []
for i, (rgb, al) in enumerate(FR):
  rgb = rgb * win[..., None]; al = al * win
  # flipbook RGB = light the effect itself emits (flame + fire-lit smoke), A = coverage. Scene light on the smoke is the
  # engine's job (fx.json smoke_albedo x ambient), so the same atlas works by day and by night
  disp = expose(rgb, EV, R.get('shoulder', 1.0), R.get('crosstalk', 0.0), R.get('bloom', 0.0), R.get('bloom_px', 0.0) * rgb.shape[1] / 100.0).astype(np.float32)
  H, W = al.shape; sc = cell / max(H, W); size = (max(1, int(W * sc)), max(1, int(H * sc)))
  im = np.dstack([np.clip(disp, 0, 1), np.clip(al, 0, 1)[..., None]])
  dl = np.clip(disp, 0, 1); lum = dl @ np.array([0.2126, 0.7152, 0.0722], np.float32); gm = lum > 0.02
  GL.append(float(lum.mean())); GRG.append(float(dl[..., 0][gm].sum() / max(float(dl[..., 1][gm].sum()), 1e-6)) if gm.sum() >= 4 else float('nan'))
  # flipbook: RGB = what the effect adds (premultiplied), A = how much it hides behind it
  Image.fromarray((resize_premult(im, size) * 255 + 0.5).astype(np.uint8), 'RGBA').save('%s/flip/%04d.png' % (OUT, i))   # plain-channel resize (premultiplied data)
  # shot: composited over the backplate exactly like the engine will (premultiplied over)
  sh = disp + al[..., None] * amb + (1 - al)[..., None] * bg
  Image.fromarray((np.clip(sh, 0, 1) * 255).astype(np.uint8)).resize(size, Image.LANCZOS).save('%s/shot/%04d.png' % (OUT, i))
# ground_cut: the effect stands on the ground, so its card may touch the bottom edge. Ground-rooted kinds always do;
# any other gas effect does when its source reaches the ground (explosion_small: src_at z 0.3, src_r 0.45)
src_on_ground = P.get('source', 'logs') in ('logs', 'disc') or (P.get('source') == 'point' and P.get('src_at', [0, 0, 0.1])[2] - P.get('src_r', 0.1) <= g.dx)
GCUT = E.get('ground_cut', E['kind'] in ('fire', 'torch', 'smoke', 'steam', 'dust') or src_on_ground)
meta = {'id': ID, 'kind': E['kind'], 'fps': fps, 'frames': n, 'grid': list(g.shape), 'dx_m': g.dx, 'domain_m': P['domain_m'],
        'loop': E.get('loop', True), 'fill_min': E.get('atlas', {}).get('fill_min', 0.12), 'pivot': 'bottom_centre', 'ground_cut': bool(GCUT), 'size_m': [P['domain_m'][0], P['domain_m'][2]], 'device': dev, 'secs': round(time.time() - t0, 1),
        'blend': R.get('blend', 'premultiplied_emissive'), 'smoke_albedo': R.get('albedo', 0.35), 'light': 'emissive rgb + ambient*smoke_albedo*alpha', 'sim': P, 'render': R, 'stats': dict(stats[-1], umax_max=max(st['umax'] for st in stats)), 'ev': EV}
# domain: the share of the smoke the open boundary deleted (fluid.Gas lost_side / lost_top), out of all the smoke that
# was in the domain or deleted so far: lost / (lost + present), the worst frame. (Not lost / made: the advection is not
# conservative and the smoke total can grow past what was made.) The atlas edge_leak gate can't see a too-small domain:
# the solver's sponge and the soft window above fade the cloud to nothing at the border, so the card has no hard edge,
# just a cloud cut off flat. Judged for one-shot effects (loop false), whose whole event must fit the domain; looping
# plumes leave through the top by design (the rising-smoke effect carries on)
one_shot = E.get('loop', True) is False; dmax = float(E.get('atlas', {}).get('domain_lost_max', 0.02))
def lost_share(r): return (r[1] + r[2]) / (r[1] + r[2] + r[3]) if r[1] + r[2] + r[3] > 1e-12 else 0.0
shares = [lost_share(r) for r in LOST]; worst = int(np.argmax(shares)); W_ = LOST[worst]; tot = W_[1] + W_[2] + W_[3]
first = next((i for i, x in enumerate(shares) if x > dmax), None)
meta['domain'] = {'lost_share': round(shares[worst], 4), 'lost_side': round(W_[1] / tot, 4) if tot > 1e-12 else 0.0, 'lost_top': round(W_[2] / tot, 4) if tot > 1e-12 else 0.0,
                  'worst_frame': worst, 'first_over_frame': first, 'max': dmax, 'judged': one_shot, 'pass': bool(not one_shot or shares[worst] <= dmax)}
print('DOMAIN', json.dumps(meta['domain']), flush=True)
if E['kind'] == 'explosion':
  # fire -> smoke of the burst: measured on the flipbook light and the sim's soot temperature (measure.transition)
  sys.path.insert(0, HERE); import measure
  meta['transition'] = measure.transition(GL, GRG, TW, fps)
  meta['transition']['light'] = [round(x, 5) for x in GL]; meta['transition']['soot_T_K'] = [round(x) if np.isfinite(x) else None for x in TW]
  print('TRANSITION', json.dumps({k: v for k, v in meta['transition'].items() if k not in ('light', 'soot_T_K')}), flush=True)
if E['kind'] in ('fire', 'torch') and PH:
  # fire-science check (independent of footage): mean flame height vs Heskestad L = 0.235 Q^0.4 - 1.02 D, and the
  # puffing frequency of the flame vs the pool-fire law f = 1.5 / sqrt(D) (Cetegen & Ahmed); D = burning base width
  Q = float(np.mean([p['Q_kW'] for p in PH])); L = float(np.mean([p['L_m'] for p in PH])); D = P.get('ring', 0.5) if P.get('source') == 'logs' else 2 * P.get('bed_r', 0.25)
  Lh = max(0.05, 0.235 * Q ** 0.4 - 1.02 * D); sys.path.insert(0, HERE); import measure
  hz = measure.dominant_hz([p['L_m'] for p in PH], fps, lo=0.5)[0]; fh = 1.5 / D ** 0.5
  meta['physics'] = {'Q_kW': round(Q, 1), 'flame_h_m': round(L, 3), 'heskestad_m': round(Lh, 3), 'h_ratio': round(L / Lh, 2), 'puff_hz': round(hz, 2), 'puff_law_hz': round(fh, 2),
                     'pass': bool(0.6 <= L / Lh <= 1.6 and 0.5 * fh <= hz <= 2.0 * fh)}
  print('PHYSICS', json.dumps(meta['physics']), flush=True)
json.dump(meta, open(OUT + '/fx_meta.json', 'w'), indent=1); print('BAKE_DONE', ID, meta['secs'], 's', flush=True)

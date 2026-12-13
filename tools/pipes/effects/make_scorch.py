# Fire scar decal: the ground where a campfire burned (era I camps, every night's fire leaves one). Built from what the
# fire did to the ground, using real scans for every material, so it reads as a photographed place:
#   heat     peak ground temperature from the fire bed: inside the bed the burning fuel sits on the soil (bed_T, with
#            hot spots under the logs); outside it radiation from the flame, q = chi_r * Q / (4 pi R^2), R from the
#            flame's mid-height, balanced by re-radiation + convection -> T_peak(r). Real fire-severity bands follow it:
#              < 120 C unchanged; 120-280 litter browned and dried; 280-450 black char; 450-650 grey ash; > 650 white
#              ash (all carbon gone); soil under the hottest spots reddens (iron oxides, > 600 C)
#   fuel     log ends that did not burn: charcoal stubs (cracked black, alligatored) along the log lines, pointing in
#   relief   an ash mound a few cm high at the centre, charcoal lumps, a ring where ash was scuffed outward
#   scans    ground = Poly Haven forest ground (CC0); char = Poly Haven burned_ground_01 (a real burnt-ground scan);
#            ash = the char scan lifted toward the measured colour of wood ash (light grey, slightly warm)
#   python3 make_scorch.py EFFECTS.json ID OUT    -> OUT/game/ID_{albedo,normal,height}.png, OUT/shot/0000.png, fx_meta.json
import sys, os, json, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2])
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
rng = np.random.default_rng(P.get('seed', 1209))
for d in ('game', 'shot', 'flip'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
N = int(P.get('res', 512)); Lm = P.get('size_m', 1.8); px = Lm / N
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32); X = (xx - N / 2 + 0.5) * px; Y = (yy - N / 2 + 0.5) * px; r = np.hypot(X, Y)
SIG = 5.67e-8; Ta = P.get('T_air', 288.0)

# ---- heat: peak surface temperature (K) ----
a_bed = P.get('bed_r', 0.3)                                    # radius of the burning bed (m)
def noise(s): n = gaussian_filter(rng.standard_normal((N, N)), s / px); return n / max(float(n.std()), 1e-9)   # unit std at any scale
def wob(s, amp): return 1 + amp * noise(s)
# bed_wobble / log_heat / red (13 Dec): a round disc with a white-ash star along the logs and pink oxide bands read as a
# render (CPU photo pre-check z -6); real scars are ragged grey ash with no clear log pattern
rb = a_bed * np.clip(wob(0.12, P.get('bed_wobble', 0.18)), 0.5, 1.6)                                    # a real bed is not a circle: logs pushed in from different sides
logs = int(P.get('logs', 6)); ang0 = rng.random() * 2 * math.pi; lines = np.zeros((N, N), np.float32); stubs = np.zeros((N, N), np.float32)
for k in range(logs):
  th = ang0 + 2 * math.pi * k / logs + rng.normal(0, 0.25); ux, uy = math.cos(th), math.sin(th)
  t = X * ux + Y * uy; d = np.abs(-X * uy + Y * ux); rad = P.get('log_d', 0.09) / 2 * rng.uniform(0.7, 1.2)
  L_in, L_out = rng.uniform(0.02, 0.1), a_bed + rng.uniform(0.05, 0.3)      # burnt to the middle, a stub left outside
  lines = np.maximum(lines, np.clip(1 - d / rad, 0, 1) * ((t > L_in) & (t < a_bed + 0.05)))
  # stub: burnt end is narrow and ragged (charred away), outer end full width, round in section
  tap = np.clip((t - (a_bed - 0.04)) / max(L_out - a_bed + 0.04, 1e-3), 0, 1); rr = rad * (0.45 + 0.55 * tap) * (1 + 0.15 * noise(0.01))
  stubs = np.maximum(stubs, np.clip(1 - (d / rr) ** 2, 0, 1) ** 0.5 * np.clip((t - (a_bed - 0.04)) / 0.02, 0, 1) * np.clip((L_out - t) / 0.01, 0, 1) * (rng.random() < P.get('stub_share', 0.6)))
T_bed = P.get('bed_T', 950.0) * (1.1 - P.get('log_heat', 0.25) + P.get('log_heat', 0.25) * gaussian_filter(lines, 0.03 / px) / max(gaussian_filter(lines, 0.03 / px).max(), 1e-6))
Q = P.get('Q_kW', 60.0) * 1e3; chi = P.get('chi_r', 0.3); zf = P.get('flame_mid_m', 0.45)
q = chi * Q / (4 * math.pi * (r ** 2 + zf ** 2))               # radiant flux reaching the ground (W/m2)
eps, hc = 0.9, P.get('h_conv', 12.0)
T = np.full((N, N), Ta + 10.0)
for _ in range(40):                                            # q = eps sig (T^4 - Ta^4) + h (T - Ta), Newton steps
  f = eps * SIG * (T ** 4 - Ta ** 4) + hc * (T - Ta) - eps * q; df = 4 * eps * SIG * T ** 3 + hc; T = T - f / df
inside = np.where(r < rb, 1.0, np.exp(-(r - rb) / P.get('spill_m', 0.12)))   # embers spill and smoulder past the bed edge
T = np.maximum(T, Ta + (T_bed - Ta) * inside)
T = T + noise(0.03) * 40 * (T > 400)   # embers settle unevenly
Tc = T - 273.15

# ---- severity bands -> material weights ----
def band(lo, hi): return np.clip((Tc - lo) / (hi - lo), 0, 1)
brown = band(120, 280) * (1 - band(280, 450)); char = band(280, 450) * (1 - band(450, 650)); grey = band(450, 650) * (1 - band(650, 760)); white = band(650, 760)
red = P.get('red', 1.0) * band(600, 800) * np.clip(gaussian_filter(rng.random((N, N)), 0.05 / px) * 6 - 2.5, 0, 1)   # oxidised soil shows only through thin ash

# ---- scans ----
def _get(u):
  import urllib.request
  return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tw-pipes/1.0'}), timeout=120).read()
cd = os.path.expanduser('~/.cache/tw_scans'); os.makedirs(cd, exist_ok=True)
def scan(sid, key, tile_m):
  p = os.path.join(cd, '%s_%s_2k.jpg' % (sid, key))
  if not os.path.exists(p):
    info = json.loads(_get('https://api.polyhaven.com/files/' + sid)); open(p, 'wb').write(_get(info[key]['2k']['jpg']['url']))
  im = Image.open(p).convert('RGB'); n = im.size[0]; reps = max(1, math.ceil(Lm / tile_m))
  t = np.asarray(im, np.float32) / 255; t = np.tile(t, (reps, reps, 1)); m = int(n * Lm / tile_m)
  return np.asarray(Image.fromarray((t[:m, :m] * 255).astype(np.uint8)).resize((N, N), Image.BICUBIC), np.float32) / 255
G = R.get('ground_scan', 'forest_ground_04'); C = R.get('char_scan', 'burned_ground_01')
Ga = scan(G, 'Diffuse', R.get('ground_m', 2.0)) ** 2.2; Gn = scan(G, 'nor_gl', R.get('ground_m', 2.0)) * 2 - 1
Ca = scan(C, 'Diffuse', R.get('char_m', 2.0)) ** 2.2; Cn = scan(C, 'nor_gl', R.get('char_m', 2.0)) * 2 - 1
Gn[..., 1] *= -1; Cn[..., 1] *= -1
ash_rgb = np.array(R.get('ash_rgb', [0.42, 0.40, 0.37])) ** 2.2 * 2.2    # measured wood ash ~ L* 70, faintly warm (linear)
ash_w = np.array(R.get('white_ash_rgb', [0.62, 0.60, 0.57])) ** 2.2 * 2.2
lum = lambda c: (c @ np.array([0.2126, 0.7152, 0.0722]))[..., None]
# ash is powder: its own fine mottling, not the char scan's straw (the scan's bright strands read as glitter)
mot = (0.85 + 0.12 * noise(0.006) + 0.08 * noise(0.03))[..., None]
Ash = ash_rgb * mot * (0.8 + 0.2 * gaussian_filter(lum(Ca)[..., 0], 3)[..., None] / max(float(lum(Ca).mean()), 1e-4)); AshW = ash_w * mot
if R.get('ash_scan'):
  # ash_scan (13 Dec): a real powder scan (Poly Haven moon_dusted_*: grey dust with clods) for the ash grain; procedural
  # mottling read as a blurred cloud / salt with pepper in a Cycles render of the hearth (photo realness z -6.5)
  As = scan(R['ash_scan'], 'Diffuse', R.get('ash_m', 2.0)) ** 2.2; As = As / max(float(lum(As).mean()), 1e-4)
  Ash = ash_rgb * lum(As) ** R.get('ash_contrast', 1.0); AshW = ash_w * lum(As) ** R.get('ash_contrast', 1.0)
Brown = Ga * np.array([0.72, 0.6, 0.48])                                           # dried, scorched litter
Red = np.array([0.36, 0.13, 0.06]) * (0.7 + 0.6 * lum(Ga) / max(float(lum(Ga).mean()), 1e-4))
# char: the burnt-ground scan, its unburnt straw strands taken down to black (at 280-450 C litter is fully charred)
Char = (0.35 * Ca + 0.65 * lum(Ca)) * 0.5 * (0.8 + 0.4 * np.clip(noise(0.02), -1, 1)[..., None]) + 0.003
alb = Ga * (1 - brown - char - grey - white)[..., None] + Brown * brown[..., None] + Char * char[..., None] + Ash * grey[..., None] + AshW * white[..., None]
alb = alb * (1 - red[..., None]) + Red * red[..., None]
if R.get('shared_ash'):
  # tools/pipes/common/ash.py (shared with the hearth + campfire, 13 Dec): the burnt-ground scan kept at its own contrast,
  # moved in hue/mean per severity (soil -> char -> grey ash drifts -> white ash)
  sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'common')); import ash as ASH
  import bpy; ASH.bpy = bpy
  sev = np.clip(0.15 * brown + 0.3 * char + 0.62 * grey + 0.97 * white, 0, 1)
  sd = R.get('ash_scan_dir') or os.path.join(cd, 'burned_ground_01_dir')
  if not os.path.exists(os.path.join(sd, 'Diffuse_2k.jpg')):
    os.makedirs(sd, exist_ok=True); scan(C, 'Diffuse', 2.0)
    for k_ in ('Diffuse', 'nor_gl'):
      src_ = os.path.join(cd, '%s_%s_2k.jpg' % (C, k_))
      if os.path.exists(src_) and not os.path.exists(os.path.join(sd, k_ + '_2k.jpg')): os.symlink(src_, os.path.join(sd, k_ + '_2k.jpg'))
  a_alb, a_h, a_r = ASH.ash_maps(sev, px, P.get('seed', 1209), sd)
  wv = np.clip((brown + char + grey + white) * 2, 0, 1)[..., None]
  alb = alb * (1 - wv) + np.clip(a_alb, 0, 1) ** 2.2 * wv
cracks = np.clip(np.abs(noise(0.012)) * 3 - 2.2, 0, 1)                             # charcoal alligator cracking (glowing seams went dark)
stub_col = Ca * 0.4 * (1 - 0.6 * cracks[..., None]) + 0.004
alb = alb * (1 - stubs[..., None]) + stub_col * stubs[..., None]
# charcoal flecks + small lumps through the ash (real ash beds are speckled with unburnt bits, not a smooth cloud, 13 Dec)
fl = gaussian_filter((rng.random((N, N)) < P.get('flecks', 0.0)).astype(np.float32), 0.0015 / px)
fl = np.clip(fl / max(float(fl.max()), 1e-6) * 2.5, 0, 1) * np.clip(grey + white + char, 0, 1)
alb = alb * (1 - 0.85 * fl[..., None]) + 0.01 * fl[..., None]

# ---- relief ----
mound = P.get('ash_mound_m', 0.03) * np.clip(1 - (r / (a_bed * 0.9)) ** 2, 0, 1) ** 1.5 * wob(0.05, 0.3)
lumps = gaussian_filter((rng.random((N, N)) < 0.004 * (grey + char + white)).astype(np.float32), 0.008 / px) * 0.25
h = mound + lumps + stubs * P.get('log_d', 0.09) * 0.45
gy, gx = np.gradient(h, px); nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nrm = np.stack([-gx * nz, -gy * nz, nz], -1)
burnt = np.clip(char + grey + white, 0, 1)[..., None]
sn = Gn * (1 - burnt) + Cn * burnt
n_all = nrm + np.stack([sn[..., 0], sn[..., 1], np.zeros((N, N))], -1) * R.get('scan_normal', 0.8)
n_all /= np.linalg.norm(n_all, axis=-1, keepdims=True)

# ---- game textures (albedo is the full colour: the scar replaces the ground under it, edges fade into the terrain) ----
fade = np.clip((Lm / 2 - r) / (Lm * 0.12), 0, 1) * np.clip(np.maximum.reduce([brown + char + grey + white, stubs]) * 3, 0, 1)
Image.fromarray((np.dstack([np.clip(alb, 0, 1) ** (1 / 2.2), fade]) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'game', ID + '_albedo.png'))
Image.fromarray(((n_all * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, 'game', ID + '_normal.png'))
hm = (h - h.min()) / max(h.max() - h.min(), 1e-9); Image.fromarray((hm * 65535).astype(np.uint16)).save(os.path.join(OUT, 'game', ID + '_height.png'))

# ---- shot: daylight from a low sun over the real ground, a person looking down at the old fire ----
L = np.array(R.get('sun_dir', [-0.5, -0.4, 0.6])); L = L / np.linalg.norm(L)
def _shadow(hf, L, px, reach=0.15):
  # sun shadow of the relief (stubs, lumps, mound): without it the charcoal stubs read as flat cut-outs (13 Dec)
  hz = math.hypot(L[0], L[1]); tanE = L[2] / max(hz, 1e-6); dx, dy = L[0] / hz, L[1] / hz; lit = np.ones_like(hf)
  yy, xx = np.mgrid[0:hf.shape[0], 0:hf.shape[1]].astype(np.float32)
  for k in range(1, int(reach / px)):
    ys = np.clip(yy + dy * k, 0, hf.shape[0] - 1).astype(int); xs = np.clip(xx + dx * k, 0, hf.shape[1] - 1).astype(int)
    lit = np.minimum(lit, np.clip(1 - (hf[ys, xs] - (hf + k * px * tanE)) / 0.003, 0, 1))
  return gaussian_filter(lit, 1.0)
SH = _shadow(h, L, px) if R.get('cast_shadow', False) else 1.0
sh = (np.clip(n_all @ L, 0, 1) * SH)[..., None] * 0.9 + R.get('sky', 0.3)
img = np.clip(alb * sh * R.get('exposure', 1.0), 0, 1) ** (1 / 2.2)
if R.get('hearth_png'):
  # the cold hearth around the scar (fire_bed.py top-down: stone ring + charred logs, judge.context of this effect), laid
  # over the shot only: in the game the ring and logs are props standing on this decal (13 Dec: procedural stubs and a
  # bare ash disc stayed at photo realness z -6.5; real burnt-out campfires are rings of stones with charred sticks)
  hp = os.path.join(os.path.dirname(os.path.abspath(__file__)), R['hearth_png'])
  hb = np.asarray(Image.open(hp).convert('RGBA').resize((N, N), Image.LANCZOS), np.float32) / 255
  img = hb[..., :3] * hb[..., 3:] + img * (1 - hb[..., 3:])
Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(OUT, 'shot', '0000.png'))
Image.fromarray((np.dstack([img, np.ones((N, N))]) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'flip', '0000.png'))
share = {k: round(float(v.mean()), 4) for k, v in (('brown', brown), ('char', char), ('grey_ash', grey), ('white_ash', white), ('red_soil', red), ('stubs', stubs))}
meta = {'id': ID, 'kind': 'decal', 'fps': 1, 'frames': 1, 'size_m': [Lm, Lm], 'pivot': 'centre', 'blend': 'decal_albedo', 'loop': False,
        'peak_T_C': {'centre': round(float(Tc[N // 2, N // 2]), 0), 'r_1m': round(float(Tc[N // 2, min(N - 1, N // 2 + int(1.0 / px / 2))]), 0), 'max': round(float(Tc.max()), 0)},
        'band_share': share, 'sim': P, 'render': R}
json.dump(meta, open(os.path.join(OUT, 'fx_meta.json'), 'w'), indent=1); print('SCORCH_DONE', ID, json.dumps(share), flush=True)

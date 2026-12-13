# Footprints as decals (height, normal, albedo/wetness multiplier), shaped by how each ground really yields:
#   mud   : nearly incompressible -> the pressed volume comes back up as a rim around the print, toes squeeze ridges
#   sand  : dry grains slump to the angle of repose (~34 deg): soft walls, crumbled rim, no sharp detail
#   snow  : compacts (volume is lost, no rim), crisp walls, compacted floor reads brighter/smoother
# The foot shape is a bare era-I foot (heel, arch, ball, five toes) with pressure strongest at heel and ball.
# Output OUT/game/<id>_{height,normal,albedo}.png (tileable-free single decal, 0.32 x 0.16 m) + fx_meta.json + a shot
# (decal lit at a low sun on its ground's colour) for the footage/photo judge.
#   python make_footprint.py EFFECTS.json ID OUT
import sys, os, json, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, distance_transform_edt
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2])
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
rng = np.random.default_rng(P.get('seed', 1209))
for d in ('game', 'shot', 'flip'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
W, H = 512, 256; Lm = 0.32; px = Lm / W
# shot_m [w, h] (13 Dec): the photo bar compares with photos that show a print IN a stretch of ground at full camera
# resolution; a 512 px close crop blown up read as a blurred render. The shot then covers shot_m at px_mm per pixel
# (the print centred); the game decal is still the centre 0.32 x 0.16 m at 512 x 256.
GW, GH = W, H
if R.get('shot_m'):
  px = R.get('px_mm', 0.4) / 1000; W, H = int(R['shot_m'][0] / px) // 2 * 2, int(R['shot_m'][1] / px) // 2 * 2; Lm = W * px
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); X = (xx - W * 0.5) * px; Y = (yy - H * 0.5) * px
def ell(cx, cy, rx, ry, w=1.0): return w * np.clip(1 - ((X - cx) / rx) ** 2 - ((Y - cy) / ry) ** 2, 0, 1) ** 0.5
# pressure map of a bare foot, heel at -x, toes at +x (metres); arch carries little
press = np.maximum.reduce([ell(-0.085, 0.0, 0.035, 0.03, 1.0), ell(-0.03, 0.012, 0.045, 0.02, 0.45), ell(0.035, 0.0, 0.03, 0.04, 0.95),
                           ell(0.075, -0.022, 0.014, 0.013, 0.8), ell(0.082, -0.002, 0.011, 0.01, 0.7), ell(0.08, 0.016, 0.01, 0.009, 0.65),
                           ell(0.073, 0.031, 0.009, 0.008, 0.6), ell(0.064, 0.043, 0.008, 0.007, 0.55)])
# a real bare-foot print outline (right foot, heel at -x): the lateral border is one continuous band from heel to the
# little-toe joint, the medial arch is cut away, the ball is broad, toes are five separate pads close to the ball with
# the big toe largest. Drawn as polygons at 4x then blurred, so edges are soft like a pressed print.
from PIL import ImageDraw
SS = 4; im = Image.new('L', (W * SS, H * SS), 0); dr = ImageDraw.Draw(im)
def P2(x, y): return ((x / px + W * 0.5) * SS, (y / px + H * 0.5) * SS)
sole_pts = [(-0.118, 0.0), (-0.113, -0.022), (-0.098, -0.032), (-0.075, -0.034), (-0.04, -0.033), (-0.005, -0.036), (0.03, -0.041),
            (0.052, -0.040), (0.064, -0.022), (0.071, 0.0), (0.073, 0.02), (0.065, 0.036), (0.035, 0.044), (0.018, 0.043),
            (0.0, 0.03), (-0.02, 0.012), (-0.045, 0.008), (-0.07, 0.018), (-0.095, 0.03), (-0.112, 0.022)]   # y>0 medial side, arch cut in
dr.polygon([P2(x, y) for x, y in sole_pts], fill=255)
for (cx, cy, rx, ry) in ((0.099, 0.028, 0.018, 0.0135), (0.094, 0.006, 0.0095, 0.0085), (0.087, -0.010, 0.009, 0.008), (0.078, -0.023, 0.0085, 0.0075), (0.068, -0.034, 0.0075, 0.0065)):   # toes arc back from the big toe
  x0, y0 = P2(cx - rx, cy - ry); x1, y1 = P2(cx + rx, cy + ry); dr.ellipse([x0, y0, x1, y1], fill=255)
shape = np.asarray(im.resize((W, H), Image.LANCZOS), np.float32) / 255
shape = gaussian_filter(shape, P.get('wall_px', 2.4))   # smooth the polygon corners and soften the walls (wet mud slumps: wall_px 5)
# pressure inside the outline: heel and ball carry the body, lateral band moderate, toes firm at their tips
load = 0.35 + 0.65 * np.maximum(np.exp(-((X + 0.09) ** 2 + Y ** 2) / 0.0012), np.exp(-((X - 0.035) ** 2 + (Y - 0.005) ** 2) / 0.0012))
press = shape * np.clip(load, 0, 1)
soil = P.get('soil', 'mud'); depth = P.get('depth_m', 0.012)
foot = press > 0.05
dent = -depth * gaussian_filter(press, 1.0)
if soil == 'mud':
  # incompressible: volume pushed down comes up in a rim, a few mm wide, decaying away from the edge
  dist = distance_transform_edt(~foot) * px; vol = -dent.sum()
  rim = np.exp(-dist / P.get('rim_w', 0.006)) * (~foot); rim *= vol / max(rim.sum(), 1e-9) * P.get('rim_keep', 0.35)
  h = dent + rim + gaussian_filter(rng.standard_normal((H, W)), 1.2) * 0.0004 * (rim > 1e-5)
elif soil == 'sand':
  # dry sand: walls can't be steeper than the angle of repose; relax slopes until they are, grains crumble on the rim
  h = dent.copy(); tan = math.tan(math.radians(P.get('repose_deg', 34)))
  # granular slumping: sand can only slide INTO the print, never stand steeper than the angle of repose. The result is
  # the lowest surface above the pressed shape whose slope is <= tan(repose) everywhere: h(x) = max_y h0(y) - tan|x-y|
  # (a cone dilation), done by repeated 8-neighbour steps. Local blurring stalled at ~69 deg (tests.py)
  dist = distance_transform_edt(~foot) * px; rim = np.exp(-dist / 0.01) * (~foot) * (-dent.sum()) * 0.3; rim /= max(np.exp(-dist / 0.01)[~foot].sum(), 1)
  h = dent + rim; st = [(dy, dx_, tan * px * math.hypot(dy, dx_)) for dy in (-1, 0, 1) for dx_ in (-1, 0, 1) if dy or dx_]
  for _ in range(int(depth / (tan * px)) + 8):
    hp = np.pad(h, 1, mode='edge'); new = h.copy()
    for dy, dx_, c in st: new = np.maximum(new, hp[1 + dy:1 + dy + H, 1 + dx_:1 + dx_ + W] - c)
    if np.array_equal(new, h): break
    h = new
  # the 8-neighbour cone leaves flat facets (read as a low-poly render, photo realness z -6): smooth with a positive
  # unit kernel, which can never raise the slope bound, then grain texture well under the repose slope
  h = gaussian_filter(h, 4.0) + gaussian_filter(rng.standard_normal((H, W)), 1.5) * 0.00025
else:  # snow
  h = dent + gaussian_filter(rng.standard_normal((H, W)), 0.8) * 0.0003 * ~foot
gy, gx = np.gradient(h, px); nz = 1 / np.sqrt(1 + gx * gx + gy * gy); nrm = np.stack([-gx * nz, -gy * nz, nz], -1)
# albedo multiplier: compressed mud is darker and wetter (water squeezed to the surface), snow compacts brighter
comp = np.clip(-dent / depth, 0, 1)
alb = 1 - P.get('darken', 0.25) * comp if soil != 'snow' else 1 + 0.06 * comp
hm = (h - h.min()) / max(h.max() - h.min(), 1e-9)
Image.fromarray((hm * 65535).astype(np.uint16)).save(os.path.join(OUT, 'game', ID + '_height.png'))
Image.fromarray(((nrm * 0.5 + 0.5) * 255).astype(np.uint8)).save(os.path.join(OUT, 'game', ID + '_normal.png'))
Image.fromarray((np.clip(alb / 1.1, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'game', ID + '_albedo_mul.png'))
# shot: low sun raking across the print, on a real scanned ground (Poly Haven CC0, the material the game's terrain uses):
# a flat ground colour read as a 3D render to CLIP (realness z -8 for mud). Scan albedo x our albedo multiplier, scan
# normal + our height normal, wet sheen where mud was squeezed (water comes to the surface)
L = np.array(R.get('sun_dir', [-0.6, -0.3, 0.5])); L = L / np.linalg.norm(L); g = np.array(R.get('ground_rgb', [0.32, 0.26, 0.2]))
GA = np.ones((H, W, 3), np.float32) * g; n_all = nrm
if R.get('ground_scan'):
  import urllib.request
  def _get(u): return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'tw-pipes/1.0'}), timeout=120).read()
  cd = os.path.expanduser('~/.cache/tw_scans'); os.makedirs(cd, exist_ok=True); sid = R['ground_scan']; tile_m = R.get('scan_m', 2.0)
  def _map(key):
    # scan_res '4k' (13 Dec): a 0.32 m crop of a 2 m 2k scan is ~330 px blown up to 512 -> the print read soft/blurred
    rs = R.get('scan_res', '2k'); p = os.path.join(cd, '%s_%s_%s.jpg' % (sid, key, rs))
    if not os.path.exists(p):
      info = json.loads(_get('https://api.polyhaven.com/files/' + sid)); open(p, 'wb').write(_get(info[key][rs]['jpg']['url']))
    im = Image.open(p).convert('RGB'); n = im.size[0]; cw = int(n * Lm / tile_m); ch = cw // 2
    return np.asarray(im.crop((n // 3, n // 3, n // 3 + cw, n // 3 + ch)).resize((W, H), Image.LANCZOS), np.float32) / 255
  GA = _map('Diffuse') ** 2.2 * R.get('scan_gain', 1.0)
  if R.get('scan_contrast', 1.0) != 1.0:   # 13 Dec: wet mud photos are contrastier than the scan under our flat sky term
    gm = float(GA.mean()); GA = gm * (GA / gm) ** R['scan_contrast']
  sn = _map('nor_gl') * 2 - 1; sn[..., 1] *= -1                                  # GL normal (y up) -> our image rows (y down)
  # the sole flattens the ground it presses: scan relief fades with compression, floor albedo is the smoothed scan
  # 12 Dec owner gap sheet ("a shiny flat sole sitting on top of the soil"): a fully smoothed floor reads as an OBJECT
  # lying on the mud. Real prints keep the ground's own grain inside (mud smears, it is not ironed flat): keep_floor
  # sets how much relief and albedo detail survive the press (mud 0.6, snow 0.3, sand 0.5)
  kf = R.get('keep_floor', 0.6 if soil == 'mud' else 0.15)
  flat = np.clip(gaussian_filter(comp, 1.5) * 1.6, 0, 1)[..., None] * (1 - kf)
  GA_s = np.stack([gaussian_filter(GA[..., c], R.get('floor_blur', 6)) for c in range(3)], -1)   # floor_blur 6 px read as a blurred sticker on mud (13 Dec)
  n_all = nrm + np.stack([sn[..., 0], sn[..., 1], np.zeros_like(sn[..., 0])], -1) * R.get('scan_normal', 1.0) * (1 - 0.85 * flat)
  n_all /= np.linalg.norm(n_all, axis=-1, keepdims=True); GA = GA * (1 - flat) + GA_s * flat
# cast shadow: the print's wall shades its own floor under a low sun -- the main cue that it is a HOLE (without it the
# floor was lit like the ground around it and the print read as a flat thing on top). March each pixel toward the sun
# over the height field; blocked if the terrain along the ray rises above the ray.
def _shadow(hf, L, px, reach=0.06):
  hz = math.hypot(L[0], L[1]); tanE = L[2] / max(hz, 1e-6); dx, dy = L[0] / hz, L[1] / hz; lit = np.ones_like(hf)
  yy, xx = np.mgrid[0:hf.shape[0], 0:hf.shape[1]].astype(np.float32)
  for k in range(1, int(reach / px)):
    ys = np.clip(yy + dy * k, 0, hf.shape[0] - 1).astype(int); xs = np.clip(xx + dx * k, 0, hf.shape[1] - 1).astype(int)   # same axes as the normals (n = (-dh/dcol, -dh/drow, 1))
    lit = np.minimum(lit, np.clip(1 - (hf[ys, xs] - (hf + k * px * tanE)) / 0.0015, 0, 1))   # soft over 1.5 mm (sun disc + grain)
  return gaussian_filter(lit, 0.8)
SH = _shadow(h, L, px) if R.get('cast_shadow', True) else np.ones_like(h)
sh = (np.clip(n_all @ L, 0, 1) * SH)[..., None] * 0.9 + R.get('sky', 0.25) * (1 - 0.35 * comp[..., None])   # the floor also sees less sky
lin = GA * alb[..., None] * sh
if soil == 'mud' and R.get('wet_sheen', 0):
  V = np.array([0, 0, 1.0]); Hh = (L + V) / np.linalg.norm(L + V)
  # squeezed water collects only where the print is deepest (heel, ball), as small dull films, and only where the sun
  # reaches; a sheen over the whole sole read as a shiny plastic insole
  pool = np.clip((comp - R.get('pool_above', 0.75)) / 0.2, 0, 1); wet = gaussian_filter(pool, 1.5) * R['wet_sheen']
  lin = lin * (1 - 0.25 * wet[..., None]) + wet[..., None] * (np.clip(n_all @ Hh, 0, 1)[..., None] ** 60) * SH[..., None] * 0.4
img = np.clip(lin, 0, 1) ** (1 / 2.2)
Image.fromarray((img * 255).astype(np.uint8)).save(os.path.join(OUT, 'shot', '0000.png'))
dec = img
if (W, H) != (GW, GH):
  cw, ch = int(0.32 / px), int(0.16 / px); x0, y0 = (W - cw) // 2, (H - ch) // 2
  dec = np.asarray(Image.fromarray((img[y0:y0 + ch, x0:x0 + cw] * 255).astype(np.uint8)).resize((GW, GH), Image.LANCZOS), np.float32) / 255
Image.fromarray((np.dstack([dec, np.ones((GH, GW))]) * 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'flip', '0000.png'))
meta = {'id': ID, 'kind': 'decal', 'soil': soil, 'fps': 1, 'frames': 1, 'size_m': [0.32, 0.16], 'pivot': 'centre', 'blend': 'decal', 'loop': False,
        'depth_m': depth, 'height_range_m': [float(h.min()), float(h.max())], 'sim': P, 'render': R}
json.dump(meta, open(os.path.join(OUT, 'fx_meta.json'), 'w'), indent=1); print('FOOTPRINT_DONE', ID, soil, 'depth %.1f mm rim %.1f mm' % (-h.min() * 1000, h.max() * 1000))

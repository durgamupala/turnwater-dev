# Era I "frozen lightning": the player stops time an instant after a strike and walks up to the bolt. Close up, two
# things a far view never shows decide whether it reads as real:
#   1. the channel is tortuous at EVERY scale (lightning photographs: ~16 deg mean direction change per few metres,
#      down to decimetres), so the 3.75 m segments of make_lightning's bolt are refined by midpoint displacement
#      with that statistic, not drawn as straight sticks
#   2. the air around it holds the stroke's shock wave: a thin cylindrical shell at the Sedov-Taylor radius
#      (timelook.shock_radius_m), seen through the Freeze look as a refractive line (timelook.freeze_bolt)
#   python3 frozen_bolt.py EFFECTS.json BOLT_DIR OUT_DIR   (BOLT_DIR = make_lightning output)
# Writes OUT/frozen_<t>ms.jpg for the look's times, OUT/sheet.jpg and OUT/frozen.json (radii, channel stats).
import sys, os, json, math, numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import timelook as tl, backplate
SPEC, BD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True)
L = json.load(open(SPEC))['looks'].get('frozen_bolt', {})
bolt = json.load(open(os.path.join(BD, 'game', [f for f in os.listdir(os.path.join(BD, 'game')) if f.endswith('_bolt.json')][0])))
rng = np.random.default_rng(L.get('seed', 7))
view_h = L.get('view_h_m', 24.0); W, H = L.get('W', 480), L.get('H', 640); px = view_h / H
segs = bolt['segments']
# the strike point (lowest main node) is the frame's bottom centre
gx0 = min((s for s in segs if s.get('main')), key=lambda s: min(s['a'][2], s['b'][2])); x0, z0 = (gx0['a'][0], gx0['a'][2]) if gx0['a'][2] < gx0['b'][2] else (gx0['b'][0], gx0['b'][2])   # the bolt's last node may sit a cell above z = 0
def refine(a, b, depth):
  # midpoint displacement: offset ~ tan(16 deg)/2 * length, perpendicular in the image plane, halving each level
  if depth == 0: return [a, b]
  m = (a + b) / 2; v = b - a; Ln = np.linalg.norm(v[[0, 2]]) + 1e-9; nrm = np.array([-v[2], 0, v[0]]) / Ln
  m = m + nrm * rng.normal(0, math.tan(math.radians(L.get('tortuosity_deg', 16))) * 0.5 * Ln)
  return refine(a, m, depth - 1)[:-1] + refine(m, b, depth - 1)
lines = []
for s in segs:
  a = np.array(s['a'], float); b = np.array(s['b'], float); a[0] -= x0; b[0] -= x0; a[2] -= z0; b[2] -= z0
  if min(a[2], b[2]) > view_h * 1.05: continue
  pts = refine(a, b, int(L.get('levels', 5))); lines.append((pts, s['current'], s.get('main', False)))
def to_px(p): return (W / 2 + p[0] / px, H * 0.94 - p[2] / px)
SS = 3; core = Image.new('L', (W * SS, H * SS), 0); dr = ImageDraw.Draw(core)
for pts, cur, main in lines:
  wpx = max(1, int(SS * (L.get('core_m', 0.12) / px) * (cur ** 0.5) * (1 if main else 0.6) + 0.5))
  dr.line([(x * SS, y * SS) for x, y in map(to_px, pts)], fill=int(255 * min(1, 0.35 + cur)), width=wpx)
ch = np.asarray(core.resize((W, H), Image.LANCZOS), np.float32) / 255
C = L.get('context', {'hdri': 'rocky_ridge', 'pitch': 8, 'fov': 50, 'ev': -3.5})
plate = backplate.plate(C['hdri'], C.get('yaw', 0), C.get('pitch', 0), C.get('fov', 50), W, H)
plate = np.clip(((plate ** 2.2) * 2 ** C.get('ev', -3.5)) ** (1 / 2.2), 0, 1)
# the stroke lights the scene (a 30 000 K channel: bluish-white), glow falls off with distance from the channel
from scipy.ndimage import distance_transform_edt, gaussian_filter
dist = distance_transform_edt(ch < 0.3) * px
glow = 1.0 / (1 + (dist / L.get('glow_m', 3.0)) ** 2); col = tl.kelvin_rgb(L.get('channel_K', 28000))
lin = tl.lin(plate) * (1 + glow[..., None] * L.get('scene_gain', 6.0) * col) + gaussian_filter(ch, 1.2)[..., None] * col * 3 + ch[..., None] * 4
img = tl.srgb(np.clip(lin, 0, None) / (1 + np.clip(lin, 0, None) * 0.15))
res = {'px_m': px, 'view_h_m': view_h, 'segments': len(segs), 'times': {}}
outs = [img]; Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'stroke.jpg'), quality=92)
for t in L.get('times_ms', [0.2, 1.0, 4.0]):
  o, r = tl.freeze_bolt(img, ch, px, t, {**L, 'px_m': px, 'ground_row': H * 0.94}); outs.append(o)
  Image.fromarray((np.clip(o, 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'frozen_%gms.jpg' % t), quality=92)
  res['times'][str(t)] = {'shock_r_m': round(r * px, 3), 'shock_r_px': round(float(r), 1)}
Image.fromarray((np.clip(np.concatenate(outs, 1), 0, 1) * 255).astype(np.uint8)).save(os.path.join(OUT, 'sheet.jpg'), quality=90)
json.dump(res, open(os.path.join(OUT, 'frozen.json'), 'w'), indent=1); print('FROZEN_BOLT', json.dumps(res['times']))

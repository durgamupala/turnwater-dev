# Lightning: grown, not drawn. A dielectric-breakdown (Laplacian growth) leader steps down from the cloud: each new
# step goes to a neighbour cell with probability ~ phi^eta, phi = electric potential from the charge already in the
# channel (fast charge-sum approximation, Kim & Lin 2007). eta ~2-3 gives the fractal dimension of real bolts (~1.3-1.5
# in photos, judged by measure.rough on real footage). When the leader nears the ground the return stroke lights the
# connected path (main channel, full current); side branches glow by how much charge drained through them.
# Timeline per real 25 fps footage: a dim branched leader frame, the return-stroke frame (brightest, sky flash),
# 2-4 re-strokes down the main channel only (~40-80 ms apart), fading.
# Writes OUT/flip, OUT/shot, OUT/fx_meta.json and OUT/game/<id>_bolt.json (3D polyline with current per segment, so the
# game can FREEZE the bolt as geometry and let the player drag its tip: era I "frozen lightning").
#   python make_lightning.py EFFECTS.json ID OUT [--quick]
import sys, os, json, math, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from vrender import expose
a = sys.argv[1:]; SPEC = json.load(open(a[0])); ID = a[1]; OUT = os.path.abspath(a[2]); QUICK = '--quick' in a
E = next(e for e in SPEC['effects'] if e['id'] == ID); P = dict(E['sim']); R = dict(E.get('render', {}))
if QUICK: P.update(E.get('quick', {}))
rng = np.random.default_rng(P.get('seed', 1209))
for d in ('flip', 'shot', 'game'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
GW, GH = int(P.get('grid_w', 160)), int(P.get('grid_h', 320)); MG = int(GW * P.get('side_margin', 0.08)); eta = float(P.get('eta', 2.5)); R1 = 0.5

def grow():
  start = (int(GW / 2 + rng.normal(0, GW * 0.08)), 0)
  ch = {start: None}; order = [start]
  N8 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if dx or dy]
  cand = {}
  def add_cands(p):
    for dx, dy in N8:
      q = (p[0] + dx, p[1] + dy)
      if MG <= q[0] < GW - MG and 0 <= q[1] < GH and q not in ch and q not in cand:
        # potential: sum over channel of (1 - R1/r), plus a ground field pulling down (ambient field E0*y)
        pts = np.array(order, float); r = np.hypot(pts[:, 0] - q[0], pts[:, 1] - q[1]); cand[q] = [float((1 - R1 / r).sum()), p]
  def update(p):
    for q, v in cand.items(): v[0] += 1 - R1 / math.hypot(q[0] - p[0], q[1] - p[1])
  add_cands(start)
  while True:
    ks = list(cand.keys()); phi = np.array([cand[k][0] for k in ks])
    # normalise and add the cloud-to-ground field (the leader is drawn toward the ground)
    lo, hi = phi.min(), phi.max(); ph = (phi - lo) / (hi - lo + 1e-9)
    ph = ph * (1 - P.get('field', 0.35)) + P.get('field', 0.35) * np.array([k[1] / GH for k in ks])
    w = np.maximum(ph, 1e-6) ** eta; i = rng.choice(len(ks), p=w / w.sum()); q = ks[i]; parent = cand.pop(q)[1]
    ch[q] = parent; order.append(q); update(q); add_cands(q)
    if q[1] >= GH - 2: return ch, order, q

ch, order, hit = grow()
# charge drained through each cell = size of its subtree (leaves 1); main channel = path cloud -> ground
kids = {}
for c, p in ch.items():
  if p is not None: kids.setdefault(p, []).append(c)
sub = {}
for c in reversed(order): sub[c] = 1 + sum(sub[k] for k in kids.get(c, []))
main = set(); c = hit
while c is not None: main.add(c); c = ch[c]
mx = max(sub.values())
cur = {c: (1.0 if c in main else P.get('branch_gain', 0.6) * (sub[c] / mx) ** P.get('branch_pow', 0.5)) for c in ch}
# a branch carries too little charge to glow visibly below this (real photos show a handful of branches, not a tree)
cur = {c: (v if v >= P.get('visible', 0.05) else 0.0) for c, v in cur.items()}
# 3D: the bolt also wanders in depth (random walk along the path) so the frozen bolt is a real 3D shape
depth = {};
for c in order:
  p = ch[c]; depth[c] = 0.0 if p is None else depth[p] + rng.normal(0, 0.6)
H_m = float(P.get('height_m', 900.0)); s = H_m / GH
segs = [{'a': [(p[0] - GW / 2) * s, depth[p] * s, (GH - p[1]) * s], 'b': [(c[0] - GW / 2) * s, depth[c] * s, (GH - c[1]) * s], 'current': round(cur[c], 4), 'main': c in main}
        for c, p in ch.items() if p is not None and cur[c] > 0]
json.dump({'id': ID, 'height_m': H_m, 'segments': segs, 'eta': eta, 'cells': len(ch)}, open(os.path.join(OUT, 'game', ID + '_bolt.json'), 'w'))

# render: channel radiance per cell -> image, glow = atmospheric scattering (multi-scale), colour = hot plasma white with
# the violet-blue of excited nitrogen lines (photographs of strokes look white-violet), glow bluer than the core
res = int(R.get('cell', 512)); Wp = res; Hp = int(res * GH / GW)
# lattice growth leaves 45/90-degree stair steps that no real channel has (and that read as CGI): each node gets a
# sub-cell jitter, then is averaged with its parent and grandparent along the channel -> random-angle tortuous segments
_jr = np.random.default_rng(P.get('seed', 1209) + 7)
_j = {c: (c[0] + _jr.uniform(-0.45, 0.45), c[1] + _jr.uniform(-0.45, 0.45)) for c in ch}
POS = {}
for c in ch:
  a = [c]; q = ch[c]
  while q is not None and len(a) < 3: a.append(q); q = ch[q]
  POS[c] = (float(np.mean([_j[x][0] for x in a])), float(np.mean([_j[x][1] for x in a])))
def image(which, k):
  im = np.zeros((Hp, Wp), np.float32)
  for c, p in ch.items():
    if p is None or not which(c): continue
    n = 6; pp, cc = POS[p], POS[c]
    for t in np.linspace(0, 1, n):
      x = ((pp[0] + (cc[0] - pp[0]) * t) + 0.5) * Wp / GW; y = ((pp[1] + (cc[1] - pp[1]) * t) + 0.5) * Hp / GH
      xi, yi = int(x), int(y)
      if 0 <= xi < Wp and 0 <= yi < Hp: im[yi, xi] = max(im[yi, xi], cur[c] * k)
  core = gaussian_filter(im, R.get('core_px', 0.7) * res / 512) * 4
  glow = sum(gaussian_filter(im, r * res / 512) * w for r, w in ((3, 1.2), (10, 0.9), (30, 0.6)))
  return core, glow
core_rgb = np.array(R.get('core_rgb', [0.92, 0.9, 1.0]), np.float32); glow_rgb = np.array(R.get('glow_rgb', [0.55, 0.55, 1.0]), np.float32)
# stroke timeline (frames at fps): leader (dim, all branches), return stroke, re-strokes on the main channel, afterglow
fps = int(P.get('fps', 25)); tl = P.get('timeline', [['leader', 0.15], ['return', 1.0], ['dark', 0.05], ['restroke', 0.7], ['decay', 0.25], ['restroke', 0.45], ['decay', 0.12], ['off', 0], ['off', 0], ['off', 0]])
bg = np.array(R.get('backplate_rgb', [0.012, 0.014, 0.022]), np.float32)
frames = []
for kind, k in tl:
  if kind in ('off', 'dark'): img = np.zeros((Hp, Wp, 3), np.float32); flash = 0
  else:
    which = (lambda c: True) if kind in ('leader', 'return') else (lambda c: c in main or cur[c] > 0.5)
    co, gl = image(which, k); img = co[..., None] * core_rgb + gl[..., None] * glow_rgb * R.get('glow', 0.5); flash = k
  frames.append((img, flash))
EV = float(R.get('ev', 0.0))
for i, (img, flash) in enumerate(frames):
  disp = expose(img, EV, 1.0).astype(np.float32); al = np.clip(disp.max(-1) * 1.1, 0, 1)
  Image.fromarray((np.dstack([disp, al]) * 255).astype(np.uint8), 'RGBA').save('%s/flip/%04d.png' % (OUT, i))
  # the sky flashes: clouds lit by the stroke brighten the whole frame (the thing every real clip shows)
  sky = bg + np.array(R.get('flash_rgb', [0.16, 0.16, 0.2]), np.float32) * flash
  Image.fromarray((np.clip(disp + (1 - al)[..., None] * sky, 0, 1) * 255).astype(np.uint8)).save('%s/shot/%04d.png' % (OUT, i))
meta = {'id': ID, 'kind': 'lightning', 'fps': fps, 'frames': len(frames), 'size_m': [H_m * GW / GH, H_m], 'pivot': 'bottom_centre', 'ground_cut': True, 'top_cut': True,
        'blend': 'additive', 'loop': False, 'bolt': ID + '_bolt.json', 'cells': len(ch), 'main_cells': len(main), 'sim': P, 'render': R,
        'flash': [f for _, f in frames]}
json.dump(meta, open(os.path.join(OUT, 'fx_meta.json'), 'w'), indent=1); print('LIGHTNING_DONE', ID, len(ch), 'cells main', len(main), flush=True)

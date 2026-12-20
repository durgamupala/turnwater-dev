# Leaf-spray atlas for broadleaf.py from PHOTOGRAPHED sprays (GPU leafgen candidates, cands/<k>.png on white).
#   python3 broadleaf_photoatlas.py SPEC.json ID CANDS_DIR k1,k2,...[,kN] OUT.png [seed]
# Same contract as broadleaf_leaves.py (RGBA 2048, 2x2 cells, straight alpha with colour bled into the cut area, stem
# enters at the cell's bottom centre), but a cell spans the CARD (tree.cards.size_m metres) and a photographed spray is
# only leaf.photo_spray_m long, so each cell is a small bunch of 2-3 real sprays fanned from the bottom centre at their
# real size (one photo stretched over a 0.7 m card made 20 cm oak leaves). Sprays further back in a bunch are darker
# (inner shade). Colour graded toward real foliage the way leafcut.build_atlas does (luma ~0.30, sat <= 0.38).
import json, sys, os, math
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from leafcut import cutout
from PIL import ImageDraw
SPEC, ID, CD, KS, OUT = sys.argv[1:6]; SEED = int(sys.argv[6]) if len(sys.argv) > 6 else 7
S = json.load(open(SPEC))[ID]; L = S['leaf']; C = S['tree']['cards']; P = L.get('photo', {})
rng = np.random.default_rng(SEED); CELL = 1024; PX = CELL / C['size_m']

def sprig(k):
  rgb, al = cutout(os.path.join(CD, '%s.png' % k)); m = al > 0.5
  lum = (rgb[m] @ np.array([0.2126, 0.7152, 0.0722])).mean(); s = (rgb[m].max(1) - rgb[m].min(1)).mean()
  g = np.clip(P.get('luma', 0.30) / max(lum, 1e-3), 0.7, P.get('gain_max', 1.15)); ks = np.clip(P.get('sat', 0.38) / max(s, 1e-3), 0.7, 1.0)
  rgb = np.clip(((rgb - rgb.mean(2, keepdims=True)) * ks + rgb.mean(2, keepdims=True)) * g, 0, 1)
  ys, xs = np.where(m); im = Image.fromarray((np.dstack([rgb, al]) * 255).astype(np.uint8), 'RGBA').crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
  im = im.rotate(180) if P.get('stem') == 'top' else im   # the photos are posed: stem at the bottom (birch twigs hang from the top)
  # centre the stem foot (place() puts the bottom centre on the twig end; a lopsided spray floated off its twig)
  A_ = np.asarray(im)[..., 3] > 128; h_ = A_.shape[0]; xs_ = np.where(A_[int(h_ * 0.97):].any(0))[0]
  if len(xs_):
    fx = int(xs_.mean()); w_ = im.size[0]; nw = 2 * max(fx, w_ - fx); pad = Image.new('RGBA', (nw, h_), (0, 0, 0, 0)); pad.paste(im, (nw // 2 - fx, 0)); im = pad
  return im

def place(cell, im, length_m, ang, shade, at=None):
  w, h = im.size; sc = length_m * PX / h; im = im.resize((max(1, int(w * sc)), max(1, int(h * sc))), Image.LANCZOS)
  if shade < 1:
    a = np.asarray(im).astype(np.float32); a[..., :3] *= shade; im = Image.fromarray(a.astype(np.uint8), 'RGBA')
  # rotate about the stem end (bottom centre of the sprig image)
  w, h = im.size; big = Image.new('RGBA', (2 * h + w, 2 * h + w), (0, 0, 0, 0)); cx = big.size[0] // 2
  big.paste(im, (cx - w // 2, cx - h)); big = big.rotate(ang, resample=Image.BICUBIC, center=(cx, cx))
  ax, ay = at if at else (CELL // 2, CELL - 6); _comp(cell, big, int(ax) - cx, int(ay) - cx)

def _comp(dst, src, x, y):   # alpha_composite with negative offsets / clipping
  x0, y0 = max(0, x), max(0, y); x1, y1 = min(dst.size[0], x + src.size[0]), min(dst.size[1], y + src.size[1])
  if x1 <= x0 or y1 <= y0: return
  dst.alpha_composite(src.crop((x0 - x, y0 - y, x1 - x, y1 - y)), (x0, y0))

ims = [sprig(k) for k in KS.split(',')]
n_per = P.get('per_cell', [3, 5]); Lm = P.get('spray_m', 0.35); fan = P.get('fan_deg', 35); reach = P.get('reach', 0.45)
tw = tuple(int(x) for x in L.get('twig_srgb', [90, 78, 64])) + (255,)
atlas = Image.new('RGBA', (2048, 2048), (0, 0, 0, 0)); order = list(range(len(ims)))
for c in range(4):
  # one branchlet per cell: a twig from the bottom centre forking to n photographed sprays at their real size
  cell = Image.new('RGBA', (CELL, CELL), (0, 0, 0, 0)); n = int(rng.integers(n_per[0], n_per[1] + 1)); dr = ImageDraw.Draw(cell)
  angs = np.linspace(-fan, fan, n) + rng.normal(0, fan * 0.15, n) if n > 1 else np.zeros(1)
  sp = []
  for j in range(n):
    a = float(angs[j]); r = reach * CELL * (float(rng.uniform(0.35, 1.0)) if abs(a) < fan * 0.5 else float(rng.uniform(0.2, 0.7)))
    bx = CELL / 2 + r * math.sin(math.radians(-a)); by = CELL - 6 - r * math.cos(math.radians(a))
    sp.append((r, a, bx, by, order[(c * 3 + j) % len(order)]))
  sp.sort(key=lambda t: t[0])   # far sprays first: the near-base ones overlap them
  for j, (r, a, bx, by, i) in enumerate(sp):
    if r > 8: dr.line([(CELL / 2, CELL - 6), (bx, by)], fill=tw, width=max(2, int(0.006 * PX)))
  for j, (r, a, bx, by, i) in enumerate(sp):
    front = j >= len(sp) // 2; ln = Lm * float(rng.uniform(0.85, 1.15)); im = ims[i] if rng.random() < 0.5 else ims[i].transpose(Image.FLIP_LEFT_RIGHT)
    place(cell, im, min(ln, C['size_m'] * 0.95), a * 0.8 + float(rng.normal(0, 8)), 1.0 if front else 1 - L.get('inner_shade', 0.35) * 0.5, (bx, by))
  atlas.paste(cell, ((c % 2) * CELL, (1 - c // 2) * CELL))
A = np.asarray(atlas).astype(np.float32); al = A[..., 3:] / 255; rgb = A[..., :3]
blur = np.asarray(Image.fromarray((rgb * al).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)
wb = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(12))).astype(np.float32)[..., None] / 255
rgb = np.where(al > 0.02, rgb, np.clip(blur / np.maximum(wb, 1e-3), 0, 255))   # PIL alpha_composite keeps straight alpha
Image.fromarray(np.dstack([np.clip(rgb, 0, 255), A[..., 3]]).astype(np.uint8), 'RGBA').save(OUT)
cov = float((al > 0.5).mean()); print('PHOTOATLAS', ID, KS, 'cover', round(cov, 3), '->', OUT)
